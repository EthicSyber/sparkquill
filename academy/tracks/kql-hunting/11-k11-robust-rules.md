---
title: "K11: Rules that notice they've gone blind"
group: "Part 4: Detection engineering"
summary: "A detection rule that finds nothing looks the same whether nothing happened or the logs changed under it. Break the logs on purpose, watch good rules go silent, and rebuild them so that they catch the attack anyway or tell you that they can't see."
decks: [kql]
---
## What you'll investigate

This time the suspect is your own work. The rules from [K6](/tracks/kql-hunting/k06-hunts-into-detections) catch the password spray and the SSH brute force, and the backtest proves it. Then somebody updates `web-01` to a newer Ubuntu, and there's another brute force. The rule finds nothing. There's no error and no alert, and nobody notices for months.

**No results** can mean "nothing happened" or "I can't see any more", and a rule doesn't tell you which. You'll build a small program that breaks the logs in ways that really happen, and runs the rules against each:

```text
ssh, when...                       first version   robust version
  nothing                          caught          caught
  sshd is now called sshd-session  missed          caught
  everything arrives 3 hours late  missed          caught, canary: SSH on web-01
  failures are worded differently  missed          missed, canary: SSH on web-01
  the log has stopped              missed          missed, canary: SSH on web-01
```

The first version is a perfectly good rule. It survives none of this, and it doesn't complain either.

## What you'll learn

- How logs change without telling you, and which changes make a rule fail **silently**
- One function per source that turns the log into the shape your rules need
- `column_ifexists` for columns that may be missing
- Addresses with ports and other disguises
- `ingestion_time()`, for logs that arrive late
- A **canary**: a harmless event that proves, every hour, that the rule could see an attack
- **Chaos testing**: breaking the data inside a query, without touching the table

You need the lab from [K0](/tracks/kql-hunting/k00-setup) and `pip install pyyaml`. The attacks are the ones from [K1](/tracks/kql-hunting/k01-password-spray-and-brute-force) and [K5](/tracks/kql-hunting/k05-ssh-on-linux).

## Step 1: how a rule goes blind

Here's the SSH rule, close to the one you know:

```kql
// SSH brute force: one address fails 20 or more times in ten minutes
// period: 1h
Syslog
| where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user")
| extend SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage)
| summarize Failures = count() by Computer, SourceIP, Window = bin(TimeGenerated, 10m)
| where Failures >= 20
| project Attacker = SourceIP, Computer, Failures
```

Since OpenSSH 9.8, the part of the server that handles logins is a program of its own, called `sshd-session`. On Ubuntu that arrived with an ordinary upgrade. The messages are the same, but `ProcessName == "sshd"` isn't true any more, so the rule reads an empty table and is content.

The spray rule has a similar weak spot:

```kql
// Password spray: one address fails for 10 or more accounts in an hour
// period: 1h
let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| where IPAddress !in (trusted)
| summarize Failures = count(), Users = dcount(UserPrincipalName), UserAgents = make_set(UserAgent, 5) by IPAddress
| where Users >= 10
| project Attacker = IPAddress, Failures, Users, UserAgents
```

It groups by `IPAddress`. Some products write an address **with its port**, as in `203.0.113.45:42887`. The port is different for every connection, so one attacker becomes hundreds of visitors with one failure each. You can try that without changing any data:

```kql
let start = datetime(2026-12-09 03:00);
SigninLogs
| extend IPAddress = strcat(IPAddress, ":", 40000 + hash(TimeGenerated, 20000))
| where TimeGenerated between (start .. 1h) and ResultType == "50126"
| summarize Users = dcount(UserPrincipalName) by IPAddress
| top 4 by IPAddress asc
```

```text
IPAddress          | Users
-------------------+------
203.0.113.45:40230 |     1
203.0.113.45:42887 |     1
203.0.113.45:43779 |     1
203.0.113.45:43829 |     1
(4 rows)
```

A missing column at least makes noise:

```kql
SigninLogs
| project-away UserAgent
| summarize make_set(UserAgent, 5) by IPAddress
```

```text
Semantic error: SEM0100: 'summarize' operator: Failed to resolve scalar expression named 'UserAgent'
```

But look at what failed. The rule doesn't need `UserAgent` to find a spray. It only wanted to show it on the alert, and now it doesn't run at all. Sentinel tries such a rule a few times, then switches it off and writes `AUTO DISABLED` in front of its name. Somebody has to see that.

## Step 2: break it on purpose

You don't have to wait for an upgrade to find out what your rules survive. In K6 you used a `let` with a table's own name to replace the table for one query. The same trick can **break** it:

```kql
let Syslog = Syslog
| extend ProcessName = replace_string(ProcessName, "sshd", "sshd-session");
```

Put that in front of a rule, and the rule sees a server after the upgrade. The real table isn't touched. So a break is a line of KQL, and they're kept in a file:

```yaml
# What can happen to a log. "change" is KQL that is put behind the table's name.
- table: SigninLogs
  rule: spray
  attacker: 203.0.113.45
  attack: 2026-12-09 03:39
  breaks:
    nothing: ""
    the result code is a number: "| extend ResultType = toint(ResultType)"
    the UserAgent column is gone: "| project-away UserAgent"
    addresses come with a port: '| extend IPAddress = strcat(IPAddress, ":", 40000 + hash(TimeGenerated, 20000))'
    everything arrives 3 hours late: "| extend Arrived = Arrived + 3h"
    the log has stopped: "| where TimeGenerated < datetime(2026-12-09)"

- table: Syslog
  rule: ssh
  attacker: 198.51.100.66
  attack: 2026-12-13 02:18
  breaks:
    nothing: ""
    sshd is now called sshd-session: '| extend ProcessName = replace_string(ProcessName, "sshd", "sshd-session")'
    everything arrives 3 hours late: "| extend Arrived = Arrived + 3h"
    failures are worded differently: |
      | extend SyslogMessage = replace_regex(SyslogMessage, @"^(?:Failed password for|Invalid user) (?:invalid user )?(\S+) from (\S+) port .*",
                                             @"authentication failure; user=\1 rhost=\2")
    the log has stopped: "| where TimeGenerated < datetime(2026-12-13)"
```

`chaos.py` (in the project solution) takes every break, plays twelve hourly runs around the known attack like a scheduler would, and says whether one of them caught it. For the spray, with the version from Step 1 in the first column:

```text
spray, when...                     first version   robust version
  nothing                          caught          caught
  the result code is a number      caught          caught
  the UserAgent column is gone     ERROR           caught
  addresses come with a port       missed          caught
  everything arrives 3 hours late  missed          caught, canary: Entra sign-ins
  the log has stopped              missed          missed, canary: Entra sign-ins
```

The second line is a nice surprise: KQL compares the number 50126 with the text `"50126"` in `in (...)` and says yes. That's worth knowing too. You test so that you worry about the right things.

> [!TIP]
> Where do ideas for breaks come from? From your own past. Each time a rule turns out to have been blind, add the reason as a break before you repair it, just as you'd write a test for a bug.

## Step 3: one place that knows the log

Every rule on `Syslog` contains the same knowledge: what the program is called, how a failure is worded, where the address is. When the log changes, you'd have to find all of them. So put that into **one function per source**, and let the rules only see its result:

```kql
//include _common.kql
// Failed SSH logins. The program is called sshd, or sshd-session since OpenSSH 9.8.
let SshFailures = () {
    Syslog
    | where ProcessName startswith "sshd"
    | where SyslogMessage has_any ("Failed password", "Invalid user")
    | extend User = extract(@"(?:for|user) (\S+) from ", 1, SyslogMessage),
             IP = PlainIP(extract(@" from (\S+) port ", 1, SyslogMessage)),
             Arrived = ingestion_time()
    | project Time = TimeGenerated, Arrived, Computer, User, IP
};
```

The rule itself is now about the attack, and says nothing about the log:

```kql
// SSH brute force: one address fails 20 or more times in ten minutes
// period: 7h
//include _ssh.kql
SshFailures
| summarize Failures = count(), LastArrived = max(Arrived) by Computer, IP, Window = bin(Time, 10m)
| where Failures >= 20
| where LastArrived > ago(1h)
| project Attacker = IP, Computer, Failures
```

`//include` isn't KQL. `chaos.py` puts the file in its place before it sends the query, and your deploy script from [K9](/tracks/kql-hunting/k09-ship-it) can do the same. In a workspace, a stored function as in [K7](/tracks/kql-hunting/k07-a-hunting-library) works just as well.

For the sign-ins, the function also has to live with columns that may be missing:

```kql
//include _common.kql
// Sign-ins in the shape our rules expect, whatever the table looks like this month
let SignIns = () {
    SigninLogs
    | extend Code = tostring(column_ifexists("ResultType", "")),
             IP = PlainIP(tostring(column_ifexists("IPAddress", ""))),
             User = tolower(tostring(column_ifexists("UserPrincipalName", ""))),
             Agent = tostring(column_ifexists("UserAgent", "")),
             Arrived = ingestion_time()
    | project Time = TimeGenerated, Arrived, Code, IP, User, Agent
};
```

`column_ifexists("UserAgent", "")` gives the column, or an empty text if there isn't one. `tostring` around it means that a changed type doesn't matter either.

> [!PITFALL]
> `column_ifexists` turns an error into an empty column. For something that's only shown on the alert, that's what you want. For `ResultType` it's dangerous: without it nothing can ever match, and the rule that used to fail with an error would now be silent. It's only acceptable here because Step 5 brings something that notices.

Addresses get cleaned up in one place as well:

```kql
// "203.0.113.45:51234" and "::ffff:203.0.113.45" are the same visitor as "203.0.113.45"
let PlainIP = (ip: string) {
    let v4 = extract(@"(?:^|:)(\d{1,3}(?:\.\d{1,3}){3})(?::\d+)?$", 1, ip);
    iff(isempty(v4), tolower(ip), v4)
};
```

```kql
print A = PlainIP("203.0.113.45"), B = PlainIP("203.0.113.45:51234"), C = PlainIP("::ffff:203.0.113.45"), D = PlainIP("2001:DB8::7")
```

```text
A            | B            | C            | D
-------------+--------------+--------------+------------
203.0.113.45 | 203.0.113.45 | 203.0.113.45 | 2001:db8::7
(1 row)
```

`::ffff:203.0.113.45` is how a program that speaks IPv6 writes an IPv4 address. It matters most for lists: with `IP !in (trusted)`, your own office under another spelling isn't trusted any more.

## Step 4: when the logs are late

A rule that looks at the last hour, every hour, sees every event once, **if the event is there in time**. When a server was offline or a connector was stuck, its logs come hours later, and their `TimeGenerated` lies in a period that no rule will look at again. An attacker who can delay the logs doesn't have to delete them.

Every row also has a time of arrival, which you get with `ingestion_time()`. So the robust rules ask two questions:

1. Look back **far**: `period: 7h` instead of one hour, by the time things happened. The attack is counted with everything that belongs to it.
2. Alert only if **something in the group is new**: `LastArrived > ago(1h)`.

```kql
| summarize Failures = count(), LastArrived = max(Arrived) by Computer, IP, Window = bin(Time, 10m)
| where Failures >= 20
| where LastArrived > ago(1h)
```

Without the last line you'd get the same alert at every run for seven hours. With it, there's one, in the run after the logs came in. If an attack arrives in two halves, there may be two, and that's a fair price.

Seven hours of lookback covers six hours of delay. How much do you need? Ask your own data. In a real workspace this shows how late each source usually is:

```kql
SigninLogs
| where TimeGenerated > ago(7d)
| extend Delay = ingestion_time() - TimeGenerated
| summarize percentiles(Delay, 50, 99), max(Delay)
```

(In the lab it's no use, because you loaded two weeks of logs in one go.)

## Step 5: the canary

Two breaks are left, and no clever query helps against them. If the log has stopped, there's nothing to find. If the failures are worded in a new way, no function knows the words. The rule **can't** catch these attacks. But it can stop pretending.

Miners used to take a canary into the mine. It showed them that the air was bad while they could still leave. Yours is an event you make yourself: a script that fails to log in, every hour, with a name that nobody has. On another machine, a cron line does it for SSH:

```text
7 * * * *  ssh -o BatchMode=yes -o ConnectTimeout=5 canary@web-01 true
```

`web-01` logs `Invalid user canary`, the agent sends it, the workspace stores it, and your function reads it. If it comes out at the other end, **every part** of that chain works. If it doesn't, an attack wouldn't have come out either. For Entra, a small script does the same with an account that isn't allowed to do anything, and a wrong password.

One rule watches all the canaries:

```kql
// Can our rules still see? Every hour a script fails to sign in on purpose, as canary.
// These failures must come out of the same functions that the rules use.
// period: 1d
//include _signins.kql
//include _ssh.kql
union
    (SignIns | where User startswith "canary" and Code == "50126"
        | summarize LastSeen = max(Time) | extend Source = "Entra sign-ins"),
    (SshFailures | where User == "canary" and Computer == "web-01"
        | summarize LastSeen = max(Time) | extend Source = "SSH on web-01")
| extend Quiet = now() - LastSeen
| where isnull(LastSeen) or Quiet > 2h
| project Source, LastSeen, Quiet
```

It uses the **same functions as the rules**. A check of its own, such as "does `Syslog` have rows from `web-01`?", would have been happy after the rename: lots of rows, and none of them understood.

There's a trap in counting what isn't there. Ask for failures per server, when nothing matches:

```kql
Syslog
| where ProcessName == "sshd-session"
| summarize Failures = count() by Computer
```

```text
Computer | Failures
(no rows)
```

There's no row that says 0, so a rule on `Failures == 0` never fires. Without `by`, there's always exactly one row:

```kql
Syslog
| where ProcessName == "sshd-session"
| summarize Failures = count(), LastSeen = max(TimeGenerated)
```

```text
Failures | LastSeen
---------+---------
       0 |
(1 row)
```

That's why `canary.kql` has one branch per source, each without a `by`, and why it tests `isnull(LastSeen)` as well: comparing an empty time with anything isn't true.

> [!NOTE]
> The canary doesn't need an exception in the rules. One failure an hour is far below every threshold. Do tell your colleagues about it, and use an address and a name that say what they are. Someone will find it in the logs at three in the morning.

## Step 6: read the result

```text
spray, when...                     first version   robust version
  nothing                          caught          caught
  the result code is a number      caught          caught
  the UserAgent column is gone     ERROR           caught
  addresses come with a port       missed          caught
  everything arrives 3 hours late  missed          caught, canary: Entra sign-ins
  the log has stopped              missed          missed, canary: Entra sign-ins

ssh, when...                       first version   robust version
  nothing                          caught          caught
  sshd is now called sshd-session  missed          caught
  everything arrives 3 hours late  missed          caught, canary: SSH on web-01
  failures are worded differently  missed          missed, canary: SSH on web-01
  the log has stopped              missed          missed, canary: SSH on web-01

breaks that the robust rules miss without a word: 0
```

Every line in the right column says `caught` or names a canary, and most of the left column is silence. `chaos.py` exits with an error if a robust rule ever misses an attack without a word, so it can run in CI next to the backtest.

Look at "everything arrives 3 hours late". The attack is caught **and** the canary complains. Both are right. The alert came three hours after the attack, and somebody should find out why.

> [!INTERVIEW]
> "How do you know that your detections work?" Most people answer with coverage: so many rules, so many MITRE techniques. A better answer has three parts. A backtest shows that the rule catches the attack in yesterday's logs. A chaos test shows what happens when the logs change. A canary shows that it works **right now**.

## Practice

**1.** Someone renames the server, and `web-01` becomes `web-01.corp.example.org` in the logs. Add that as a break for SSH. What do you expect, and what happens?

:::solution
```yaml
    the server has a longer name: '| extend Computer = strcat(Computer, ".corp.example.org")'
```

```text
  the server has a longer name     caught          caught, canary: SSH on web-01
```

The rule doesn't care about the name, but the canary rule looks for `web-01` and doesn't find it. Is that a false alarm? Not quite: anything else that knows this server by name, such as a list of important servers, is now wrong too. Someone should decide, and then change one line.
:::

**2.** Remove the line with `LastArrived > ago(1h)` from `robust/ssh.kql` and run `chaos.py`. Explain the number.

:::answer
```text
  nothing                          caught 7 times
  sshd is now called sshd-session  caught 7 times
  everything arrives 3 hours late  caught 4 times, canary: SSH on web-01
```

The rule looks back seven hours and runs every hour, so seven runs see the same attack. When the logs are three hours late, the first three of those runs come too early to see it, and four are left. A rule that repeats itself seven times is a rule people learn to ignore.
:::

**3.** The cron job that sends the canary breaks, and everything else is fine. What happens? Would you rather have it the other way round?

:::answer
You get an alert although the logs are fine. It's a false alarm, but a useful one: without the canary you'd be back to not knowing. A check that fails with an alert is called **fail-safe**. The other way round, a broken check that says "all good", is what this whole module is about.
:::

**4.** Which of your canaries would notice that the rule itself has been switched off?

:::answer
None. The canary shows that the data arrives and is understood, and it does that whether the rule runs or not. To test the whole way, an event has to **trigger** a rule: for example a real test spray once a week against accounts made for it, and someone who checks that the alert came. Sentinel can also write to the table `SentinelHealth` when a rule fails or is switched off, and that's worth a rule of its own.
:::

## Project solution

> [!PROJECT]
> **k11-robust-rules**: two rules in a first and a robust version, one function per source, a rule that watches the canaries, a file of breaks, and `chaos.py`, which tries them all in about ten seconds.

:::solution Project solution
```text
k11-robust-rules/
├── first/
│   ├── spray.kql
│   └── ssh.kql
├── robust/
│   ├── _common.kql
│   ├── _signins.kql
│   ├── _ssh.kql
│   ├── canary.kql
│   ├── spray.kql
│   └── ssh.kql
├── breaks.yaml
├── chaos.py
├── check.sh
└── expected.txt
```

The files in `first/`, `breaks.yaml`, and in `robust/` everything except the spray rule are shown in full in the steps above. `robust/spray.kql`:

```kql
// Password spray: one address fails for 10 or more accounts in an hour
// period: 7h
//include _signins.kql
let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SignIns
| where Code in ("50126", "50053", "50057")
| where IP !in (trusted)
| summarize Failures = count(), Users = dcount(User), Agents = make_set(Agent, 5), LastArrived = max(Arrived)
    by IP, Hour = bin(Time, 1h)
| where Users >= 10
| where LastArrived > ago(1h)
| project Attacker = IP, Failures, Users, Agents
```

`chaos.py`:

```python
"""chaos.py: run every rule against logs that have been broken on purpose.

    python chaos.py [CLUSTER_URL DATABASE]        needs azure-kusto-data and pyyaml

For each break it plays 12 hourly runs around a known attack, the way a scheduler would, and says
whether the rule caught it. Nothing in the database is changed: the broken table only exists
inside the query.
"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import yaml
from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.exceptions import KustoServiceError

HERE = Path(__file__).resolve().parent
CANARIES = {
    "SigninLogs": """print UserPrincipalName = "canary@example.org", IPAddress = "192.0.2.250", ResultType = "50126", UserAgent = "canary" """,
    "Syslog": """print Computer = "web-01", ProcessName = "sshd",
        SyslogMessage = "Failed password for invalid user canary from 192.0.2.250 port 40022 ssh2" """,
}


def read(path, seen):
    """A .kql file with its //include lines filled in, each file once."""
    if path in seen:
        return ""
    seen.add(path)
    return re.sub(r"^//include (\S+)$", lambda m: read(path.parent / m[1], seen), path.read_text(encoding="utf-8"), flags=re.M)


def at(moment):
    return f"datetime({moment:%Y-%m-%dT%H:%M:%SZ})"


def broken_table(table, change, start, end):
    """The table as a run at `end` would find it: with canaries, broken, and only what has arrived."""
    canary = f"{CANARIES[table]} | extend TimeGenerated = range({at(start)}, {at(end)}, 1h) | mv-expand TimeGenerated to typeof(datetime)"
    return f"""let {table} = union {table}, ({canary})
| extend Arrived = TimeGenerated + 2m
{change}
| where TimeGenerated > {at(start)} and TimeGenerated <= {at(end)} and Arrived <= {at(end)};
"""


def run(client, database, path, end, changes):
    """One scheduled run. The clock and the arrival time come from the simulation."""
    text = read(path, set())
    amount, unit = re.search(r"^// period: (\d+)([hd])$", text, re.M).groups()
    start = end - timedelta(hours=int(amount) * (24 if unit == "d" else 1))
    text = text.replace("ingestion_time()", "Arrived").replace("now()", at(end)).replace("ago(1h)", at(end - timedelta(hours=1)))
    tables = "".join(broken_table(table, change, start, end) for table, change in changes.items())
    return client.execute(database, tables + text).primary_results[0].to_dict()["data"]


def result(client, database, folder, case, change):
    attack = datetime.strptime(str(case["attack"]), "%Y-%m-%d %H:%M")
    ends = [attack.replace(minute=0) + timedelta(hours=n) for n in range(-4, 8)]
    changes = {"SigninLogs": "", "Syslog": ""} | {case["table"]: change}
    try:
        alerts = [row["Attacker"] for end in ends for row in run(client, database, HERE / folder / f"{case['rule']}.kql", end, changes)]
    except KustoServiceError:
        return "ERROR"
    answer = "caught" if case["attacker"] in alerts else "missed"
    if wrong := {a for a in alerts if a != case["attacker"]}:
        answer += f", {len(wrong)} wrong"
    elif len(alerts) > 1:
        answer += f" {len(alerts)} times"
    if (HERE / folder / "canary.kql").exists():
        warnings = {row["Source"] for end in ends for row in run(client, database, HERE / folder / "canary.kql", end, changes)}
        if warnings:
            answer += f", canary: {', '.join(sorted(warnings))}"
    return answer


def main():
    url, database = sys.argv[1:3] if len(sys.argv) > 2 else ("http://localhost:8080", "NetDefaultDB")
    local = url.startswith(("http://localhost", "http://127.0.0.1"))
    login = KustoConnectionStringBuilder.with_no_authentication if local else KustoConnectionStringBuilder.with_az_cli_authentication
    silent = 0
    with KustoClient(login(url)) as client:
        for case in yaml.safe_load((HERE / "breaks.yaml").read_text(encoding="utf-8")):
            print(f"{case['rule'] + ', when...':34} {'first version':15} robust version")
            for name, change in case["breaks"].items():
                first, robust = (result(client, database, folder, case, change) for folder in ("first", "robust"))
                print(f"  {name:32} {first:15} {robust}")
                silent += robust in ("missed", "ERROR")
            print()
    print(f"breaks that the robust rules miss without a word: {silent}")
    return silent > 0


if __name__ == "__main__":
    sys.exit(main())
```

`expected.txt` is the output in Step 6, and `check.sh`:

```bash
#!/bin/sh
# check.sh: do the rules still survive every break? PYTHON=... sh check.sh [CLUSTER_URL DATABASE]
set -eu
cd "$(dirname "$0")"
"${PYTHON:-python3}" chaos.py "$@" > actual.txt || { cat actual.txt; echo "✗ a break goes unnoticed"; exit 1; }
if diff -u expected.txt actual.txt; then
    echo "✓ every break is caught or reported"
else
    echo "✗ some results differ (see the diff above)"
    exit 1
fi
```

- `Arrived` stands in for `ingestion_time()`, because you can't choose when a row arrived. The simulation says two minutes after the event, unless a break says otherwise. In the same way, `now()` and `ago(1h)` become the time of the simulated run.
- The canaries are added to the table **before** the break, so they suffer like everything else.
- The rules are plain `.kql` with their period in a comment, to keep the example short. With the YAML files from K6, take the query and `queryPeriod` from there.
:::

## Quick reference

| What can happen | What helps |
|---|---|
| a program gets a new name | `startswith`, in one function per source |
| a column disappears | `column_ifexists("Name", "")`, plus a canary |
| a column changes its type | `tostring(...)` before comparing |
| capital letters differ | `tolower(...)`, `=~`, `in~` |
| addresses with ports or `::ffff:` | one function that cleans them |
| logs arrive late | a long lookback, and `max(ingestion_time()) > ago(1h)` |
| the wording changes, or the log stops | a canary that goes through the same function |
| zero rows must be a row | `summarize` without `by`, then `isnull(...)` |
| to break a table for one query | `let Syslog = Syslog \| extend ...;` |

## Self-check

**Q1.** A rule ran every hour for a year and never fired. Name two things you'd check before you're pleased.

:::answer
That it can fire at all: run it against an old or made-up attack. And that it still sees the logs: is there a recent event that its function understands? The canary answers the second one every hour.
:::

**Q2.** Why is an error better than an empty result?

:::answer
Someone can find an error. It shows up in the rule's health and in the end switches the rule off, with a new name that people notice. An empty result looks like good news.
:::

**Q3.** Why does the canary rule use `SshFailures` and not `Syslog`?

:::answer
Because the question isn't "are there logs?" but "would my rule understand them?". Only an event that takes the same road as an attack can answer that.
:::

**Q4.** The robust rule looks back seven hours. Why doesn't it raise seven alerts?

:::answer
It only reports a group in which something arrived during the last hour. After that run, the group is old news, unless more rows come in.
:::
