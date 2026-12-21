---
title: "K0: Set up your hunting lab"
group: "Part 1: Getting started"
summary: Get a free place to run KQL - the free Azure Data Explorer cluster on any computer, or the Kusto emulator in Docker - load two weeks of security logs, run your first queries, and set up kqlcheck, the small tool every project in this track uses to check its answers.
---
## What you'll build

A hunting lab of your own: a Kusto database holding two weeks of logs from a small, made-up company, and a folder where you'll keep your hunting queries with a script that checks them. By the end you'll have run your first KQL and know your way around the data.

The project, **k0-first-look**, is three queries that describe the data: how many rows each table has, what time span it covers, and which apps people sign in to.

## What you'll learn

- the two free ways to run KQL, and which one suits your computer
- loading the sample data
- `take`, `count`, `where`, `project`, `summarize` and `sort`: enough to start looking around
- how to build a query one line at a time
- `kqlcheck` and `check.sh`: running a folder of queries and comparing with the expected output

## Step 1: pick your engine

| You have | Use |
|---|---|
| a Mac with an Apple chip (M1 to M5), a Chromebook, or anything else | **the free Azure Data Explorer cluster**, in your browser |
| Linux or Windows on an Intel or AMD processor, with Docker | either; **the Kusto emulator** works offline and needs no account |

Both run the same Kusto engine and give the same results. [Where KQL runs](/kql-reference/where-kql-runs) has the details.

### The free cluster

1. Go to [aka.ms/kustofree](https://aka.ms/kustofree) and sign in with a Microsoft account (an Outlook.com or Hotmail address works; you can make one for free).
2. Select **Create cluster**. Name the cluster and its first database (call the database `Hunting`), accept the terms, and wait a minute or two.
3. Open **Query** in the menu on the left, select the `Hunting` database, type `print "hello"` and press **Shift+Enter**.

No credit card is needed. The cluster holds up to 100 GB, which is thousands of times more than you'll use here, and lasts a year.

### The emulator

With Docker installed and running:

```bash
docker run -d --name kusto -e ACCEPT_EULA=Y -m 4G -p 8080:8080 \
  mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
```

The image is about 5 GB, so the first run takes a while. The engine is ready when `docker logs kusto` stops printing new lines, usually after a minute. It has one database, `NetDefaultDB`, and no sign-in.

## Step 2: get the files

Everything for this track is in the SparkQuill repository: the data in `datasets/kql/`, and the project folders and `kqlcheck.py` in this lesson and the ones after it. Make a folder for your work:

```text
kql-hunting/
├── kqlcheck.py          (from Step 5)
├── k0-first-look/       (this lesson's project)
└── ...
```

Then set up Python (3.10 or newer) with Microsoft's Kusto client, which both `load_kql.py` and `kqlcheck.py` need:

```bash
cd kql-hunting
python3 -m venv .venv
. .venv/bin/activate          # on Windows: .venv\Scripts\activate
pip install azure-kusto-data
```

## Step 3: load the data

### Into the emulator

```bash
cd path/to/sparkquill/datasets/kql
python load_kql.py
```

```text
SigninLogs              1469 rows
SecurityEvent           1011 rows
DeviceProcessEvents      763 rows
DeviceNetworkEvents     2341 rows
DeviceRegistryEvents      13 rows
Syslog                   217 rows
```

### Into the free cluster

1. In the query window, run each `.create-merge table` command from `datasets/kql/schema.kql` on its own (click inside it, Shift+Enter). Six commands make six empty tables.
2. For each table: right-click the `Hunting` database, choose **Get data**, then **Local file**. Pick the **existing** table with the same name, add its CSV file, and select **Next**.
3. On **Inspect**, open the advanced options, tick **First row header**, choose the existing mapping, and select **Finish**.

When all six are in, every count in the table above should match.

## Step 4: first queries

Look before you count. `take` shows a few rows, any rows, which is all you need to see what a table holds:

```kql
SigninLogs
| take 3
| project TimeGenerated, UserPrincipalName, AppDisplayName, IPAddress, ResultType
```

```text
TimeGenerated        | UserPrincipalName | AppDisplayName             | IPAddress     | ResultType
---------------------+-------------------+----------------------------+---------------+-----------
2026-12-10T10:20:29Z | chloe@example.org | Office 365 Exchange Online | 192.0.2.16    | 50140
2026-12-10T10:25:18Z | uma@example.org   | Office 365 Exchange Online | 198.51.100.30 | 0
2026-12-10T10:39:03Z | jo@example.org    | Office 365 Exchange Online | 192.0.2.37    | 0
(3 rows)
```

`ResultType` is `"0"` for a successful sign-in and an error code otherwise. How many sign-ins failed?

```kql
SigninLogs
| where ResultType != "0"
| count
```

```text
Count
-----
  162
(1 row)
```

Now build a query one line at a time, running it after each line. Start with the failures:

```kql
SigninLogs
| where ResultType != "0"
| take 3
| project TimeGenerated, UserPrincipalName, IPAddress, ResultType, ResultDescription
```

```text
TimeGenerated        | UserPrincipalName | IPAddress     | ResultType | ResultDescription
---------------------+-------------------+---------------+------------+---------------------------------------------------------------------------------------
2026-12-10T10:20:29Z | chloe@example.org | 192.0.2.16    | 50140      | This error occurred due to 'Keep me signed in' interrupt when the user was signing in.
2026-12-10T10:43:10Z | jo@example.org    | 198.51.100.10 | 50126      | Error validating credentials due to invalid username or password.
2026-12-10T12:01:28Z | dev@example.org   | 198.51.100.10 | 50126      | Error validating credentials due to invalid username or password.
(3 rows)
```

Then count them per error code, instead of looking at rows:

```kql
SigninLogs
| where ResultType != "0"
| summarize Failures = count() by ResultType, ResultDescription
```

```text
ResultType | ResultDescription                                                                                    | Failures
-----------+------------------------------------------------------------------------------------------------------+---------
50126      | Error validating credentials due to invalid username or password.                                    |      117
50140      | This error occurred due to 'Keep me signed in' interrupt when the user was signing in.               |       36
50053      | The account is locked, you've tried to sign in too many times with an incorrect user ID or password. |        8
50057      | The user account is disabled.                                                                        |        1
(4 rows)
```

And sort, biggest first:

```kql
SigninLogs
| where ResultType != "0"
| summarize Failures = count() by ResultType, ResultDescription
| sort by Failures desc
```

```text
ResultType | ResultDescription                                                                                    | Failures
-----------+------------------------------------------------------------------------------------------------------+---------
50126      | Error validating credentials due to invalid username or password.                                    |      117
50140      | This error occurred due to 'Keep me signed in' interrupt when the user was signing in.               |       36
50053      | The account is locked, you've tried to sign in too many times with an incorrect user ID or password. |        8
50057      | The user account is disabled.                                                                        |        1
(4 rows)
```

That's the rhythm of every investigation in this track: filter, look, summarize, sort, and only then ask the next question. Error `50126` (wrong password) is normal in small numbers, and `50140` isn't a real failure at all: it's the "Stay signed in?" question interrupting the sign-in. `50053` (locked out) and `50057` (disabled account) are already worth a second look, and you'll come back to them in K1.

> [!TIP]
> In the web UI, the editor suggests table names, columns and operators as you type, and **Shift+Enter** runs the query your cursor is in. Several queries can live in one window if they're separated by blank lines.

## Step 5: kqlcheck

Every project in this track is a folder of `.kql` files (one query each), an `expected.txt` with the output they should give, and a `check.sh` that runs them and compares. The runner is `kqlcheck.py`, which lives in the top `kql-hunting` folder:

```python
"""Run every .kql file in a folder, in name order, and print each result as a text table.

    python kqlcheck.py hunts                    # the Kusto emulator at http://localhost:8080
    python kqlcheck.py hunts CLUSTER_URL DATABASE   # a real cluster, signed in with `az login`

Each file holds one query. Output for each starts with "== file name ==".
Needs: pip install azure-kusto-data
"""
import json
import sys
from pathlib import Path

from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.exceptions import KustoServiceError


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    if isinstance(value, float):
        text = repr(value)
        return text[:-2] if text.endswith(".0") else text
    return str(value)


def table_text(table) -> str:
    cols = [c.column_name for c in table.columns]
    rows = [[cell(v) for v in row] for row in table.raw_rows]
    if not rows:
        return " | ".join(cols) + "\n(no rows)"
    widths = [max(len(c), *(len(r[i]) for r in rows)) for i, c in enumerate(cols)]
    numeric = [c.column_type in ("int", "long", "real", "decimal") for c in table.columns]

    def line(values):
        return " | ".join(v.rjust(widths[i]) if numeric[i] else v.ljust(widths[i]) for i, v in enumerate(values)).rstrip()

    out = [line(cols), "-+-".join("-" * w for w in widths)]
    out += [line(r) for r in rows]
    out.append(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")
    return "\n".join(out)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    folder = Path(sys.argv[1])
    url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8080"
    database = sys.argv[3] if len(sys.argv) > 3 else "NetDefaultDB"
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        kcsb = KustoConnectionStringBuilder.with_no_authentication(url)
    else:
        kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(url)
    failed = 0
    with KustoClient(kcsb) as client:
        for path in sorted(folder.glob("*.kql")):
            print(f"== {path.name} ==")
            try:
                result = client.execute(database, path.read_text(encoding="utf-8"))
                print(table_text(result.primary_results[0]))
            except KustoServiceError as e:
                failed += 1
                print(f"ERROR: {e}")
            print()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

It prints each result in the same text-table form as the lessons. Against the emulator it needs nothing else. Against the free cluster, it uses the Azure CLI's sign-in: install the Azure CLI (`brew install azure-cli` on a Mac), run `az login --allow-no-subscriptions`, and pass your cluster's URL (on the cluster's **Overview** page; it looks like `https://kvc-....kusto.windows.net`) and database name to `check.sh`.

## Practice

**1.** How many different users appear in `SigninLogs`? (Hint: `summarize Users = dcount(UserPrincipalName)`.)

:::solution
```kql
SigninLogs
| summarize Users = dcount(UserPrincipalName)
```

```text
Users
-----
   25
(1 row)
```
:::

**2.** Which computers are in `SecurityEvent`, and how many events does each have? Biggest first.

:::solution
```kql
SecurityEvent
| summarize Events = count() by Computer
| sort by Events desc
```

```text
Computer                    | Events
----------------------------+-------
SRV-DB01.corp.example.org   |    496
SRV-FILE01.corp.example.org |    268
SRV-DC01.corp.example.org   |    247
(3 rows)
```
:::

**3.** Show the five most recent lines from `Syslog`, newest first, with only the time, process and message. (`take` won't do: it doesn't sort.)

:::solution
```kql
Syslog
| top 5 by TimeGenerated
| project TimeGenerated, ProcessName, SyslogMessage
```

```text
TimeGenerated        | ProcessName | SyslogMessage
---------------------+-------------+--------------------------------------------------------------------------------------------------------------------------
2026-12-14T22:10:46Z | sshd        | Accepted publickey for deploy from 192.0.2.50 port 44868 ssh2: ED25519 SHA256:BmEaUCdZezagrPdyQOhE2nJ9G40yTKdJcjc37oPfArx
2026-12-14T17:46:59Z | sshd        | Invalid user oracle from 203.0.113.111 port 62775
2026-12-14T16:18:00Z | sshd        | Accepted publickey for omar from 192.0.2.52 port 41456 ssh2: ED25519 SHA256:yF68l83HoZltGIhQDt5PVORY8f6AWOY0A8VKdEbNQfG
2026-12-14T14:22:55Z | sshd        | Accepted publickey for omar from 192.0.2.52 port 64103 ssh2: ED25519 SHA256:KZoNn9jm8CnEXtOk3SQyFPZjy6eEbshdxNPdt9fBdlU
2026-12-14T13:17:06Z | sshd        | Accepted publickey for ana from 192.0.2.10 port 40325 ssh2: ED25519 SHA256:I6OmDgi11bkcXWCugk9kkTZJK8KbPFLKu02WrkO0lbZ
(5 rows)
```
:::

**4.** In `DeviceProcessEvents`, which program was started most often, and on how many devices?

:::solution
```kql
DeviceProcessEvents
| summarize Starts = count(), Devices = dcount(DeviceName) by FileName
| top 3 by Starts
```

```text
FileName    | Starts | Devices
------------+--------+--------
msedge.exe  |     85 |      12
OUTLOOK.EXE |     84 |      12
git.exe     |     80 |      12
(3 rows)
```
:::

## Project solution

> [!PROJECT]
> **k0-first-look**: three queries that describe the data, and a `check.sh` that proves they still give the right answers.

```text
kql-hunting/
├── kqlcheck.py
└── k0-first-look/
    ├── check.sh
    ├── expected.txt
    └── hunts/
        ├── 01-row-counts.kql
        ├── 02-time-range.kql
        └── 03-sign-ins-per-app.kql
```

`hunts/01-row-counts.kql` uses `union withsource=`, which stacks tables and adds a column naming the table each row came from:

```kql
// How many rows does each table hold?
union withsource = Table SigninLogs, SecurityEvent, DeviceProcessEvents, DeviceNetworkEvents, DeviceRegistryEvents, Syslog
| summarize Rows = count() by Table
| sort by Table asc
```

```text
Table                | Rows
---------------------+-----
DeviceNetworkEvents  | 2341
DeviceProcessEvents  |  763
DeviceRegistryEvents |   13
SecurityEvent        | 1011
SigninLogs           | 1469
Syslog               |  217
(6 rows)
```

`hunts/02-time-range.kql` has to cope with Defender's time column being called `Timestamp`, so each table is projected into the same two columns first:

```kql
// When does each table start and end?
union
    (SigninLogs | project Table = "SigninLogs", Time = TimeGenerated),
    (SecurityEvent | project Table = "SecurityEvent", Time = TimeGenerated),
    (DeviceProcessEvents | project Table = "DeviceProcessEvents", Time = Timestamp),
    (Syslog | project Table = "Syslog", Time = TimeGenerated)
| summarize First = min(Time), Last = max(Time) by Table
| sort by Table asc
```

```text
Table               | First                | Last
--------------------+----------------------+---------------------
DeviceProcessEvents | 2026-12-01T07:58:31Z | 2026-12-15T01:29:52Z
SecurityEvent       | 2026-12-01T00:52:29Z | 2026-12-14T23:57:10Z
SigninLogs          | 2026-12-01T07:11:13Z | 2026-12-15T01:54:25Z
Syslog              | 2026-12-01T01:19:34Z | 2026-12-14T22:10:46Z
(4 rows)
```

`hunts/03-sign-ins-per-app.kql` works out a failure percentage. `100.0` (not `100`) makes the division use decimals:

```kql
// Which apps do people sign in to, and how often does it fail?
SigninLogs
| summarize Signins = count(), Failed = countif(ResultType != "0"), Users = dcount(UserPrincipalName) by AppDisplayName
| extend FailedPct = round(100.0 * Failed / Signins, 1)
| sort by Signins desc
```

```text
AppDisplayName               | Signins | Failed | Users | FailedPct
-----------------------------+---------+--------+-------+----------
Office 365 Exchange Online   |     539 |     58 |    25 |      10.8
Microsoft Teams              |     440 |     33 |    24 |       7.5
Office 365 SharePoint Online |     259 |     18 |    24 |       6.9
Microsoft 365 Copilot        |     124 |     10 |    24 |       8.1
Azure Portal                 |     107 |     43 |    22 |      40.2
(5 rows)
```

`check.sh`:

```bash
#!/bin/sh
# Run every hunt and compare with the expected output.
# Usage: ./check.sh                        (the Kusto emulator on localhost:8080)
#        ./check.sh CLUSTER_URL DATABASE   (a real cluster; run `az login` first)
cd "$(dirname "$0")" || exit 1
"${PYTHON:-python3}" ../kqlcheck.py hunts "$@" > actual.txt
if diff -u expected.txt actual.txt; then
    echo "✓ every hunt matches expected.txt"
else
    echo "✗ some results differ (see the diff above)"
    exit 1
fi
```

`expected.txt`:

```text
== 01-row-counts.kql ==
Table                | Rows
---------------------+-----
DeviceNetworkEvents  | 2341
DeviceProcessEvents  |  763
DeviceRegistryEvents |   13
SecurityEvent        | 1011
SigninLogs           | 1469
Syslog               |  217
(6 rows)

== 02-time-range.kql ==
Table               | First                | Last
--------------------+----------------------+---------------------
DeviceProcessEvents | 2026-12-01T07:58:31Z | 2026-12-15T01:29:52Z
SecurityEvent       | 2026-12-01T00:52:29Z | 2026-12-14T23:57:10Z
SigninLogs          | 2026-12-01T07:11:13Z | 2026-12-15T01:54:25Z
Syslog              | 2026-12-01T01:19:34Z | 2026-12-14T22:10:46Z
(4 rows)

== 03-sign-ins-per-app.kql ==
AppDisplayName               | Signins | Failed | Users | FailedPct
-----------------------------+---------+--------+-------+----------
Office 365 Exchange Online   |     539 |     58 |    25 |      10.8
Microsoft Teams              |     440 |     33 |    24 |       7.5
Office 365 SharePoint Online |     259 |     18 |    24 |       6.9
Microsoft 365 Copilot        |     124 |     10 |    24 |       8.1
Azure Portal                 |     107 |     43 |    22 |      40.2
(5 rows)
```

Run it:

```bash
cd k0-first-look
./check.sh                                  # emulator
./check.sh https://kvc-xxxx.westeurope.kusto.windows.net Hunting   # free cluster
```

```text
✓ every hunt matches expected.txt
```

> [!CHALLENGE]
> The Azure Portal has a 40% failure rate, far above the other apps. Write a query that breaks the portal's failures down by user and IP address. Is it one person who can't remember a password, or something else? (You'll meet the answer properly in K1.)

## Quick reference

| You want | Write |
|---|---|
| a few rows, to look | `T \| take 10` |
| how many rows | `T \| count` |
| keep some rows | `T \| where Column == "value"` |
| keep some columns | `T \| project A, B` |
| count per group | `T \| summarize N = count() by A` |
| different values | `dcount(A)` |
| biggest first | `sort by N desc` or `top 5 by N` |
| several tables at once | `union withsource = Table A, B` |
| run the project | `./check.sh` |

## Self-check

1. Why does `take 5` not give you "the five newest rows"?
2. What does `ResultType == "0"` mean in `SigninLogs`, and why is the `0` in quotes?
3. Which time column do the `Device...` tables use?
4. What does `check.sh` compare, and what does it mean when it prints a diff?

:::answer
1. `take` returns any five rows, in no particular order. Use `top 5 by TimeGenerated` or `sort` then `take`.
2. A successful sign-in. `ResultType` is a string column, so the value is the string `"0"`.
3. `Timestamp`. The Sentinel tables (`SigninLogs`, `SecurityEvent`, `Syslog`) use `TimeGenerated`.
4. The output of every query in `hunts/` against `expected.txt`. A diff means a query now gives a different answer: either the query changed or the data did.
:::
