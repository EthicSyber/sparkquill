---
title: "K7: A hunting library"
group: "Part 4: Detection engineering"
summary: Stop copying the same filters between queries - stored functions with parameters and defaults, parser functions that give every source the same column names, a shared list of trusted addresses, and keeping the library in version control.
---
## What you'll build

Look back over K5 and K6 and count how often the same four lines appear: the `extract()` calls that turn an `sshd` message into a user and an address. They're in seven K5 queries and one K6 rule, and if `sshd` changes its wording, or you find a bug, you have eight places to fix. The office addresses are in two rules, and when a fourth office opens, someone will update one of them.

In this module you'll build a **library** of stored functions: the parsing, the lists and the hunts written once, with names, parameters and documentation, deployed to the database from files in Git. By the end, one function call finds every brute force in the data, on Entra ID, Windows and Linux at once (here without its two time columns):

```text
EventProduct | Dvc                       | SrcIpAddr     | Failures | Accounts | GotIn | LoggedInAs
-------------+---------------------------+---------------+----------+----------+-------+----------------
Entra ID     | Azure Portal              | 198.51.100.23 |       38 |        1 | false | []
Windows      | SRV-DB01.corp.example.org | 203.0.113.9   |      220 |        8 | true  | ["backupadmin"]
sshd         | web-01                    | 198.51.100.66 |       90 |        5 | true  | ["deploy"]
```

## What you'll learn

- `let` functions inside a query, and **stored functions** with `.create-or-alter function`
- parameters, **default values**, and calling with **named arguments**
- folders and docstrings, so people can find and understand a function
- **parser functions**: one schema over many tables, the idea behind Microsoft Sentinel's ASIM
- a shared list as a function, and how Sentinel **watchlists** do the same job
- `materialize()` inside a function, to compute something once and use it twice
- a library as a folder of files, with a deploy script and tests

## Step 1: from a let to a stored function

You've used `let` to name a value. A `let` can also name a **function**, with parameters in brackets and a body in braces:

```kql
let SshFailures = (host: string) {
    Syslog
    | where Computer == host and ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user")
    | extend SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage)
};
SshFailures("web-01")
| summarize Failures = count() by SourceIP
| top 3 by Failures
```

```text
SourceIP      | Failures
--------------+---------
198.51.100.66 |       90
203.0.113.111 |        6
203.0.113.116 |        5
(3 rows)
```

That function exists only while this query runs. To keep it, store it in the database with a **control command**. Commands start with a dot, and `.create-or-alter` creates the function or replaces it if it exists, so running it twice is safe:

```kql
.create-or-alter function with (folder = "Hunting/Parsers", docstring = "sshd login messages from Syslog as columns: Result, Method, User, SourceIP, Port")
SshEvents() {
    Syslog
    | where ProcessName == "sshd"
    | extend Result = case(SyslogMessage startswith "Accepted ", "success",
                           SyslogMessage startswith "Failed ", "failure",
                           SyslogMessage startswith "Invalid user ", "no such user",
                           "other"),
             Method = extract(@"^(?:Accepted|Failed) (\w+) for ", 1, SyslogMessage),
             User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage),
             Port = toint(extract(@" port (\d+)", 1, SyslogMessage))
    | project TimeGenerated, Computer, Result, Method, User, SourceIP, Port, SyslogMessage
}
```

- `folder` groups functions in the database's tree in the Azure Data Explorer web UI and in Sentinel.
- `docstring` is the description people see next to it. Write what it returns, not how.
- The body is any query. It ends without a semicolon.

Now any query can use it, like a table:

```kql
SshEvents()
| summarize Events = count() by Result, Method
| sort by Events desc
```

```text
Result       | Method    | Events
-------------+-----------+-------
no such user |           |     86
success      | publickey |     61
failure      | password  |     54
success      | password  |      1
(4 rows)
```

> [!NOTE]
> In the free cluster and the emulator, stored functions need database admin rights, which you have on your own database. In Microsoft Sentinel you save a query as a function from the Logs page ("Save as function"), and it works the same way: a name, a category and the query. The `.create-or-alter` text in this module is also exactly what Azure Data Explorer's deployment tools take.

## Step 2: parameters and defaults

A hunt that hard-codes "20 failures" and "10 minutes" can't be reused for "5 failures in an hour". Make them parameters, with the old values as defaults:

```kql
let Failures = (minFailures: int = 20, window: timespan = 10m) {
    SshEvents()
    | where Result != "success"
    | summarize Failures = count() by SourceIP, Window = bin(TimeGenerated, window)
    | where Failures >= minFailures
};
union
    (Failures() | extend Call = "Failures()"),
    (Failures(2, 1d) | extend Call = "Failures(2, 1d)"),
    (Failures(window = 14d, minFailures = 5) | extend Call = "Failures(window = 14d, minFailures = 5)")
| summarize Rows = count(), Sources = dcount(SourceIP) by Call
| sort by Call asc
```

```text
Call                                    | Rows | Sources
----------------------------------------+------+--------
Failures()                              |    1 |       1
Failures(2, 1d)                         |    3 |       3
Failures(window = 14d, minFailures = 5) |    2 |       2
(3 rows)
```

Three ways to call it:

- `Failures()` uses both defaults.
- `Failures(2, 1d)` passes both by position: a much lower bar, so the scanners start to appear.
- `Failures(window = 14d, minFailures = 5)` passes both **by name**, in any order. You can also name just one and keep the other's default. Named arguments make a call readable months later: `Beacons(maxJitter = 0.5)` says what `Beacons(20, 0.5)` doesn't.

Parameters with defaults must come after the ones without. Each has a type: `string`, `int`, `long`, `real`, `bool`, `datetime`, `timespan` or `dynamic`.

## Step 3: one schema over every source

Entra ID, Windows and `sshd` all record logins, but with different names for everything:

| | Entra ID (`SigninLogs`) | Windows (`SecurityEvent`) | sshd (`SshEvents()`) |
|---|---|---|---|
| who | `UserPrincipalName` | `TargetUserName` | `User` |
| from where | `IPAddress` | `IpAddress` | `SourceIP` |
| worked? | `ResultType == "0"` | `EventID == 4624` | `Result == "success"` |

A **parser function** translates each source into one set of column names, so a hunt written once runs on all of them. Microsoft Sentinel's **ASIM** (Advanced Security Information Model) does this for many sources and many kinds of event; this one borrows ASIM's names for authentication events (`EventResult`, `TargetUsername`, `SrcIpAddr`, `Dvc`):

```kql
.create-or-alter function with (folder = "Hunting/Parsers", docstring = "Every login from Entra ID, Windows and sshd, with the same columns (in the style of ASIM's authentication schema)")
AuthEvents(starttime: datetime = datetime(null), endtime: datetime = datetime(null)) {
    let inRange = (t: datetime) { (isnull(starttime) or t >= starttime) and (isnull(endtime) or t < endtime) };
    union
        (SigninLogs
            | where inRange(TimeGenerated)
            | project TimeGenerated, EventProduct = "Entra ID",
                      EventResult = iff(ResultType == "0", "Success", "Failure"), EventResultDetails = ResultType,
                      TargetUsername = tolower(UserPrincipalName), SrcIpAddr = IPAddress, Dvc = AppDisplayName),
        (SecurityEvent
            | where EventID in (4624, 4625) and inRange(TimeGenerated)
            | project TimeGenerated, EventProduct = "Windows",
                      EventResult = iff(EventID == 4624, "Success", "Failure"), EventResultDetails = tostring(EventID),
                      TargetUsername = tolower(TargetUserName), SrcIpAddr = IpAddress, Dvc = Computer),
        (SshEvents()
            | where Result != "other" and inRange(TimeGenerated)
            | project TimeGenerated, EventProduct = "sshd",
                      EventResult = iff(Result == "success", "Success", "Failure"), EventResultDetails = Result,
                      TargetUsername = tolower(User), SrcIpAddr = SourceIP, Dvc = Computer)
}
```

Three things worth copying:

- **Everything in one shape.** `EventResult` is always `Success` or `Failure`, and user names are lower case, whatever the source did.
- **The source's own detail is kept** in `EventResultDetails`, so nothing is lost by translating.
- **Optional time parameters**, applied inside each source **before** the `union`. `datetime(null)` as a default means "no limit". Filtering early matters on real data: the engine can skip whole blocks of each table instead of reading everything and throwing most of it away afterwards.

The `let inRange = (t: datetime) { ... };` inside is a function too: a **scalar** one, which returns a value instead of a table.

```kql
AuthEvents()
| summarize Events = count(), Accounts = dcount(TargetUsername), Sources = dcount(SrcIpAddr) by EventProduct, EventResult
| sort by EventProduct asc, EventResult asc
```

```text
EventProduct | EventResult | Events | Accounts | Sources
-------------+-------------+--------+----------+--------
Entra ID     | Failure     |    162 |       25 |      25
Entra ID     | Success     |   1307 |       24 |      29
Windows      | Failure     |    244 |       13 |       5
Windows      | Success     |    565 |        6 |       5
sshd         | Failure     |    140 |        9 |      19
sshd         | Success     |     62 |        3 |       4
(6 rows)
```

## Step 4: a shared list

The trusted office addresses belong in one place. A function that returns a `datatable` is the simplest:

```kql
.create-or-alter function with (folder = "Hunting/Lists", docstring = "Addresses we expect many sign-ins and failures from, and why")
TrustedAddresses() {
    datatable (Address: string, Reason: string) [
        "198.51.100.10", "office, GB",
        "198.51.100.20", "office, US",
        "198.51.100.30", "office, DE"
    ]
}
```

Use a function's results as a list with brackets around the subquery:

```kql
SigninLogs
| where ResultType != "0"
| summarize Failures = count() by Trusted = IPAddress in ((TrustedAddresses() | project Address))
```

```text
Trusted | Failures
--------+---------
false   |      101
true    |       61
(2 rows)
```

> [!TIP]
> In Microsoft Sentinel, lists like this are **watchlists**: a CSV you upload and edit in the portal, read with `_GetWatchlist("TrustedAddresses")`, whose key column is called `SearchKey`. The advantage is that people who don't write KQL can update it. Put the call inside a function like this one, and no hunt needs to know where the list lives.

## Step 5: the hunts

With the parser and the list in place, a brute-force hunt for every product is short. It needs the events twice, once for the failures and once to check whether the attacker then got in, so `materialize()` computes them once and keeps the result for the rest of the query:

```kql
.create-or-alter function with (folder = "Hunting/Detections", docstring = "One source failing many times against one system in a short window, and whether it then got in")
BruteForce(minFailures: int = 20, window: timespan = 10m) {
    let events = materialize(AuthEvents() | where SrcIpAddr !in ((TrustedAddresses() | project Address)));
    events
    | where EventResult == "Failure"
    | summarize Failures = count(), Users = make_set(TargetUsername, 20), FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
        by EventProduct, Dvc, SrcIpAddr, Window = bin(TimeGenerated, window)
    | where Failures >= minFailures
    | summarize Failures = sum(Failures), Accounts = array_length(make_set(Users)), FirstSeen = min(FirstSeen), LastSeen = max(LastSeen)
        by EventProduct, Dvc, SrcIpAddr
    | join kind=leftouter (
        events | where EventResult == "Success" | summarize FirstSuccess = min(TimeGenerated), LoggedInAs = make_set(TargetUsername, 5)
            by EventProduct, SrcIpAddr
      ) on EventProduct, SrcIpAddr
    | extend GotIn = isnotnull(FirstSuccess) and FirstSuccess > FirstSeen
    | project EventProduct, Dvc, SrcIpAddr, Failures, Accounts, FirstSeen, LastSeen, GotIn,
              LoggedInAs = iff(GotIn, LoggedInAs, dynamic([]))
    | sort by FirstSeen asc
}
```

```kql
BruteForce()
```

```text
EventProduct | Dvc                       | SrcIpAddr     | Failures | Accounts | FirstSeen            | LastSeen             | GotIn | LoggedInAs
-------------+---------------------------+---------------+----------+----------+----------------------+----------------------+-------+----------------
Entra ID     | Azure Portal              | 198.51.100.23 |       38 |        1 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z | false | []
Windows      | SRV-DB01.corp.example.org | 203.0.113.9   |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z | true  | ["backupadmin"]
sshd         | web-01                    | 198.51.100.66 |       90 |        5 | 2026-12-13T02:14:02Z | 2026-12-13T02:17:56Z | true  | ["deploy"]
(3 rows)
```

Every brute force from K1, K3 and K5 in one result, and the two that succeeded. The spray from K1 needs a different shape, many **accounts** from one address, so it's a function of its own:

```kql
.create-or-alter function with (folder = "Hunting/Detections", docstring = "One source failing against many different accounts in a window")
Spray(minAccounts: int = 10, window: timespan = 1h) {
    AuthEvents()
    | where EventResult == "Failure"
    | where SrcIpAddr !in ((TrustedAddresses() | project Address))
    | summarize Failures = count(), Accounts = dcount(TargetUsername), FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
        by EventProduct, SrcIpAddr, Window = bin(TimeGenerated, window)
    | where Accounts >= minAccounts
}
```

```kql
Spray()
```

```text
EventProduct | SrcIpAddr    | Window               | Failures | Accounts | FirstSeen            | LastSeen
-------------+--------------+----------------------+----------+----------+----------------------+---------------------
Entra ID     | 203.0.113.45 | 2026-12-09T03:00:00Z |       24 |       24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z
(1 row)
```

> [!PITFALL]
> `materialize()` keeps its result in memory for the length of the query. That's what you want for a filtered set used twice, and wrong for a whole large table: materialize the smallest thing that's needed more than once.

## Step 6: endpoint and network helpers

Two more from K4, turned into tools you can point at any device or tune with a parameter. `ProcessTree` draws the tree under one process, two levels deep, with indentation:

```kql
.create-or-alter function with (folder = "Hunting/Endpoint", docstring = "A process, its children and its grandchildren, started within `within` of `at` on one device")
ProcessTree(device: string, pid: long, at: datetime, within: timespan = 1h) {
    let procs = materialize(
        DeviceProcessEvents
        | where DeviceName == device and Timestamp between ((at - 5m) .. (at + within))
        | project Timestamp, ProcessId, ParentId = InitiatingProcessId, FileName, ProcessCommandLine);
    let root = procs | where ProcessId == pid | extend Depth = 0;
    let children = procs | where ParentId == pid | extend Depth = 1;
    let grandchildren = procs | join kind=inner (children | project ChildId = ProcessId) on $left.ParentId == $right.ChildId
        | project-away ChildId | extend Depth = 2;
    union root, children, grandchildren
    | extend Tree = strcat(strrep("    ", Depth), FileName, " (", ProcessId, ")")
    | sort by Timestamp asc
    | project Timestamp, Tree, ProcessCommandLine
}
```

```kql
ProcessTree("ws-07.corp.example.org", 20981, datetime(2026-12-10 14:21))
| project Timestamp, Tree
```

```text
Timestamp            | Tree
---------------------+---------------------------
2026-12-10T14:21:26Z | powershell.exe (20981)
2026-12-10T14:21:47Z |     certutil.exe (21007)
2026-12-10T14:22:10Z |     rundll32.exe (21034)
2026-12-10T14:22:37Z |     reg.exe (21059)
2026-12-10T14:23:07Z |         whoami.exe (21093)
2026-12-10T14:23:21Z |         nltest.exe (21101)
(6 rows)
```

And K4's beacon hunt, with its two thresholds as parameters:

```kql
.create-or-alter function with (folder = "Hunting/Network", docstring = "Process-to-address flows with many connections at regular intervals (low jitter)")
Beacons(minConnections: int = 20, maxJitter: real = 0.2) {
    DeviceNetworkEvents
    | sort by DeviceName asc, InitiatingProcessFileName asc, RemoteIP asc, Timestamp asc
    | extend SameFlow = DeviceName == prev(DeviceName) and InitiatingProcessFileName == prev(InitiatingProcessFileName) and RemoteIP == prev(RemoteIP)
    | extend GapSec = iff(SameFlow, (Timestamp - prev(Timestamp)) / 1s, real(null))
    | where isnotnull(GapSec)
    | summarize Connections = count(), AvgGap = avg(GapSec), StDev = stdev(GapSec), FirstSeen = min(Timestamp), LastSeen = max(Timestamp)
        by DeviceName, InitiatingProcessFileName, RemoteIP
    | where Connections >= minConnections
    | extend Jitter = round(StDev / AvgGap, 2), AvgGapSec = round(AvgGap)
    | where Jitter < maxJitter
    | project DeviceName, InitiatingProcessFileName, RemoteIP, Connections, AvgGapSec, Jitter, FirstSeen, LastSeen
}
```

```kql
Beacons()
| project DeviceName, InitiatingProcessFileName, RemoteIP, Connections, AvgGapSec, Jitter
```

```text
DeviceName             | InitiatingProcessFileName | RemoteIP      | Connections | AvgGapSec | Jitter
-----------------------+---------------------------+---------------+-------------+-----------+-------
ws-07.corp.example.org | rundll32.exe              | 198.51.100.77 |         511 |       300 |   0.06
(1 row)
```

The library is in the database now. `.show functions` lists it:

```kql
.show functions
| project Name, Folder, Parameters
```

```text
Name             | Folder             | Parameters
-----------------+--------------------+---------------------------------------------------------------------
SshEvents        | Hunting/Parsers    | ()
AuthEvents       | Hunting/Parsers    | (starttime:datetime=datetime(null), endtime:datetime=datetime(null))
TrustedAddresses | Hunting/Lists      | ()
BruteForce       | Hunting/Detections | (minFailures:int=20, window:timespan=10m)
Spray            | Hunting/Detections | (minAccounts:int=10, window:timespan=1h)
ProcessTree      | Hunting/Endpoint   | (device:string, pid:long, at:datetime, within:timespan=1h)
Beacons          | Hunting/Network    | (minConnections:int=20, maxJitter:real=0.2)
(7 rows)
```

## Step 7: the library in Git

Functions in a database are easy to change and hard to review: who changed `TrustedAddresses`, when, and why? Keep the source of truth in files, one function per file, and deploy from there:

```text
k7-library/
├── check.sh
├── deploy.py
├── expected.txt
├── functions/
│   ├── 01-TrustedAddresses.kql
│   ├── 02-SshEvents.kql
│   ├── 03-AuthEvents.kql
│   ├── 04-BruteForce.kql
│   ├── 05-Spray.kql
│   ├── 06-ProcessTree.kql
│   └── 07-Beacons.kql
└── tests/
    ├── 01-auth-events.kql
    ├── ...
    └── 06-beacons.kql
```

- The files are **numbered** because a function can only be created once the functions it calls exist: `BruteForce` needs `AuthEvents`, which needs `SshEvents`.
- `deploy.py` runs each file as a command, in order. `.create-or-alter` makes that safe to repeat.
- Each file in `tests/` is a query that calls the library, and `expected.txt` holds what they return. `check.sh` deploys and runs them, so a change that alters a result shows up as a diff before anyone relies on it.

```text
deployed TrustedAddresses
deployed SshEvents
deployed AuthEvents
deployed BruteForce
deployed Spray
deployed ProcessTree
deployed Beacons
```

## Practice

**1.** Write `AccountSummary(user: string)`: one row per product for one account, with successes, failures, sources and the last time seen. Try it on `deploy`.

:::solution
```kql
let AccountSummary = (user: string) {
    AuthEvents()
    | where TargetUsername == tolower(user)
    | summarize Successes = countif(EventResult == "Success"), Failures = countif(EventResult == "Failure"),
                Sources = array_sort_asc(make_set(SrcIpAddr)), LastSeen = max(TimeGenerated)
        by EventProduct
};
AccountSummary("deploy")
```

```text
EventProduct | Successes | Failures | Sources                        | LastSeen
-------------+-----------+----------+--------------------------------+---------------------
sshd         |        19 |       18 | ["192.0.2.50","198.51.100.66"] | 2026-12-14T22:10:46Z
(1 row)
```

The second source is the attacker. To keep it, put the same body in a `.create-or-alter function` file numbered after `AuthEvents`.
:::

**2.** Give `Spray()` a third parameter, `includeTrusted: bool = false`, for the day you want to check the offices too. How do you write the filter?

:::solution
```kql
let Spray2 = (minAccounts: int = 10, window: timespan = 1h, includeTrusted: bool = false) {
    AuthEvents()
    | where EventResult == "Failure"
    | where includeTrusted or SrcIpAddr !in ((TrustedAddresses() | project Address))
    | summarize Failures = count(), Accounts = dcount(TargetUsername) by EventProduct, SrcIpAddr, Window = bin(TimeGenerated, window)
    | where Accounts >= minAccounts
};
Spray2(minAccounts = 2, includeTrusted = true)
| sort by EventProduct asc, SrcIpAddr asc
```

```text
EventProduct | SrcIpAddr     | Window               | Failures | Accounts
-------------+---------------+----------------------+----------+---------
Entra ID     | 203.0.113.45  | 2026-12-09T03:00:00Z |       24 |       24
Windows      | 10.10.10.5    | 2026-12-03T00:00:00Z |        2 |        2
Windows      | 203.0.113.9   | 2026-12-12T01:00:00Z |      220 |        8
sshd         | 198.51.100.66 | 2026-12-13T02:00:00Z |       90 |        5
(4 rows)
```

`includeTrusted or ...` skips the list check when the flag is set. Counting the offices adds nothing here: with the bar lowered to two accounts, the result is the spray, the Windows and SSH brute forces (which tried several accounts each), and `10.10.10.5`, an internal address where two accounts failed in the hour after midnight on 3 December. That last one is worth a glance, and it shows why two is far too low a threshold for a spray.
:::

**3.** A colleague edits `AuthEvents` in the portal to fix a bug, and the next deploy from Git puts the bug back. How do you stop that happening?

:::answer
Make the files the only way changes reach the database: fix the bug in the file, review it like code, and let the deploy (by hand or from CI, as in [K9](/tracks/kql-hunting/k09-ship-it)) update the database. People can still try things in the portal with a `let` function, which changes nothing stored. Where your platform allows it, give most people read rights only, so they can't edit stored functions at all.
:::

## Project solution

> [!PROJECT]
> **k7-library**: seven stored functions, a deploy script, six test queries, `expected.txt` and `check.sh`.

The seven function files are in the steps above. The rest:

`deploy.py`:

```python
"""Create or update every stored function in functions/, in name order.

    python deploy.py                       # the Kusto emulator at http://localhost:8080
    python deploy.py CLUSTER_URL DATABASE  # a real cluster, signed in with `az login`

Each file holds one `.create-or-alter function` command, so running this twice is safe.
Files are numbered so that a function is created before the functions that call it.
Needs: pip install azure-kusto-data
"""
import re
import sys
from pathlib import Path

from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.exceptions import KustoServiceError

HERE = Path(__file__).resolve().parent


def main() -> int:
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    database = sys.argv[2] if len(sys.argv) > 2 else "NetDefaultDB"
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        kcsb = KustoConnectionStringBuilder.with_no_authentication(url)
    else:
        kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(url)
    with KustoClient(kcsb) as client:
        for path in sorted((HERE / "functions").glob("*.kql")):
            command = path.read_text(encoding="utf-8")
            name = re.search(r"^(\w+)\s*\(", command, re.M)
            if not command.startswith(".create-or-alter function") or not name:
                print(f"{path.name}: not a .create-or-alter function command", file=sys.stderr)
                return 1
            try:
                client.execute_mgmt(database, command)
            except KustoServiceError as err:
                print(f"{path.name}: {err}", file=sys.stderr)
                return 1
            print(f"deployed {name.group(1)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`check.sh`:

```bash
#!/bin/sh
# Deploy every function, then run every test query and compare with the expected output.
# Usage: ./check.sh                        (the Kusto emulator on localhost:8080)
#        ./check.sh CLUSTER_URL DATABASE   (a real cluster; run `az login` first)
cd "$(dirname "$0")" || exit 1
"${PYTHON:-python3}" deploy.py "$@" || exit 1
"${PYTHON:-python3}" ../kqlcheck.py tests "$@" > actual.txt
if diff -u expected.txt actual.txt; then
    echo "✓ every test matches expected.txt"
else
    echo "✗ some results differ (see the diff above)"
    exit 1
fi
```

The tests:

```kql
// The parser covers all three sources, with no row left without a result, account or address
AuthEvents()
| summarize Events = count(), Accounts = dcount(TargetUsername), Sources = dcount(SrcIpAddr),
            Blank = countif(isempty(TargetUsername) or isempty(SrcIpAddr))
    by EventProduct, EventResult
| sort by EventProduct asc, EventResult asc
```

```text
EventProduct | EventResult | Events | Accounts | Sources | Blank
-------------+-------------+--------+----------+---------+------
Entra ID     | Failure     |    162 |       25 |      25 |     0
Entra ID     | Success     |   1307 |       24 |      29 |     0
Windows      | Failure     |    244 |       13 |       5 |     0
Windows      | Success     |    565 |        6 |       5 |     0
sshd         | Failure     |    140 |        9 |      19 |     0
sshd         | Success     |     62 |        3 |       4 |     0
(6 rows)
```

```kql
// The time parameters keep only rows inside [starttime, endtime)
AuthEvents(datetime(2026-12-13), datetime(2026-12-14))
| summarize Events = count(), First = min(TimeGenerated), Last = max(TimeGenerated)
```

```text
Events | First                | Last
-------+----------------------+---------------------
   162 | 2026-12-13T00:25:32Z | 2026-12-13T23:59:14Z
(1 row)
```

```kql
// Every brute force in the data, on every product, with the defaults
BruteForce()
```

```text
EventProduct | Dvc                       | SrcIpAddr     | Failures | Accounts | FirstSeen            | LastSeen             | GotIn | LoggedInAs
-------------+---------------------------+---------------+----------+----------+----------------------+----------------------+-------+----------------
Entra ID     | Azure Portal              | 198.51.100.23 |       38 |        1 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z | false | []
Windows      | SRV-DB01.corp.example.org | 203.0.113.9   |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z | true  | ["backupadmin"]
sshd         | web-01                    | 198.51.100.66 |       90 |        5 | 2026-12-13T02:14:02Z | 2026-12-13T02:17:56Z | true  | ["deploy"]
(3 rows)
```

```kql
// The spray, and nothing from the trusted office addresses
Spray()
```

```text
EventProduct | SrcIpAddr    | Window               | Failures | Accounts | FirstSeen            | LastSeen
-------------+--------------+----------------------+----------+----------+----------------------+---------------------
Entra ID     | 203.0.113.45 | 2026-12-09T03:00:00Z |       24 |       24 | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z
(1 row)
```

```kql
// The tree under the hidden PowerShell started by Word on ws-07
ProcessTree("ws-07.corp.example.org", 20981, datetime(2026-12-10 14:21))
| project Timestamp, Tree
```

```text
Timestamp            | Tree
---------------------+---------------------------
2026-12-10T14:21:26Z | powershell.exe (20981)
2026-12-10T14:21:47Z |     certutil.exe (21007)
2026-12-10T14:22:10Z |     rundll32.exe (21034)
2026-12-10T14:22:37Z |     reg.exe (21059)
2026-12-10T14:23:07Z |         whoami.exe (21093)
2026-12-10T14:23:21Z |         nltest.exe (21101)
(6 rows)
```

```kql
// The beacon, and how many flows a looser setting lets through
union
    (Beacons() | project Setting = "defaults", DeviceName, InitiatingProcessFileName, RemoteIP, Jitter),
    (Beacons(minConnections = 5, maxJitter = 1.0) | summarize Flows = count() | project Setting = "minConnections = 5, maxJitter = 1.0", RemoteIP = strcat(Flows, " flows"))
| sort by Setting desc
```

```text
Setting                             | DeviceName             | InitiatingProcessFileName | RemoteIP      | Jitter
------------------------------------+------------------------+---------------------------+---------------+-------
minConnections = 5, maxJitter = 1.0 |                        |                           | 80 flows      |
defaults                            | ws-07.corp.example.org | rundll32.exe              | 198.51.100.77 |   0.06
(2 rows)
```

> [!CHALLENGE]
> Rewrite the K6 rules to use the library: the SSH rule becomes a few lines on `BruteForce()`. Then think about the catch: a rule that calls a stored function breaks if someone changes the function. How would you make the backtest catch that?

## Quick reference

| Task | KQL |
|---|---|
| a function for one query | `let F = (p: type = default) { query };` |
| a scalar function | `let f = (x: int) { x * 2 };` |
| store a function | `.create-or-alter function with (folder = "...", docstring = "...") F(p: type) { query }` |
| list functions | `.show functions` |
| remove one | `.drop function F` |
| call with defaults | `F()` |
| call by name | `F(window = 1h)` |
| "no limit" default | `starttime: datetime = datetime(null)`, then `isnull(starttime) or ...` |
| use a function as a list | `where x in ((F() \| project Column))` |
| compute once, use twice | `let t = materialize(query);` |
| a Sentinel watchlist | `_GetWatchlist("Name") \| project SearchKey` |

## Self-check

1. What's the difference between a `let` function and a stored function?
2. Why do the function files have numbers in their names?
3. What does a parser function like `AuthEvents()` give you that three separate hunts don't?
4. Why does `AuthEvents` filter by time inside each source, not after the `union`?
5. Why does `BruteForce` use `materialize()`?

:::answer
1. A `let` function exists only while one query runs. A stored function is saved in the database, so every query, rule and person can call it by name.
2. A function can only be created after the functions it calls exist, and `deploy.py` creates them in name order.
3. One set of column names for every source, so each hunt is written once and covers all of them, and a new source only needs a new branch in the parser.
4. So each table is filtered as it's read. On real data that lets the engine skip whole blocks of old data, instead of reading all of it and filtering afterwards.
5. It needs the same filtered events twice: once for the failures and once for the successes. `materialize()` computes them once and reuses the result.
:::
