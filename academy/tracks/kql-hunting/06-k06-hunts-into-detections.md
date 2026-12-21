---
title: "K6: Hunts into detections"
group: "Part 4: Detection engineering"
summary: Turn the hunts from K1 to K5 into scheduled detection rules - lookback and frequency, one alert per attack, entity columns and custom details, thresholds you can defend, and a backtest that shows how often each rule would have fired.
---
## What you'll build

Each investigation so far started with someone noticing something odd. The spray in K1 was found by a person reading a chart; the beacon in K4 by the network team, two days late. A **detection rule** asks the question for you, on a schedule, and raises an alert the moment the answer isn't empty.

In this module you'll turn six hunts from K1 to K5 into rules, written in the YAML format of the Microsoft Sentinel community repository, and build a **backtest**: a small program that runs each rule over the two weeks of history exactly the way Sentinel would, once an hour, and prints every alert it would have raised. Here's the result for all six:

```text
== beaconing.yaml ==
Beaconing to one address: every 1h over 6h, 288 runs, fired 2 time(s), 2 alert(s)
  run ending 2026-12-10 17:00  rundll32.exe on ws-07.corp.example.org beaconing to 198.51.100.77
  run ending 2026-12-11 18:00  rundll32.exe on ws-07.corp.example.org beaconing to 198.51.100.77

== office-spawns-shell.yaml ==
Office application started a shell: every 1h over 1h, 336 runs, fired 1 time(s), 1 alert(s)
  run ending 2026-12-10 15:00  WINWORD.EXE started a shell on ws-07.corp.example.org

== password-spray.yaml ==
Password spray from one address: every 1h over 1h, 336 runs, fired 1 time(s), 1 alert(s)
  run ending 2026-12-09 04:00  Password spray from 203.0.113.45 against 24 accounts

== rdp-success-after-failures.yaml ==
Windows logon after many failures from the same address: every 1h over 2h, 334 runs, fired 1 time(s), 1 alert(s)
  run ending 2026-12-12 02:00  Logon to SRV-DB01.corp.example.org from 203.0.113.9 after 220 failures

== signin-brute-force.yaml ==
Brute force against one account: every 1h over 1h, 336 runs, fired 1 time(s), 1 alert(s)
  run ending 2026-12-11 23:00  38 failed sign-ins for farah@example.org from 198.51.100.23

== ssh-brute-force.yaml ==
SSH brute force against a Linux server: every 1h over 1h, 336 runs, fired 1 time(s), 1 alert(s)
  run ending 2026-12-13 03:00  SSH brute force on web-01 from 198.51.100.66
```

Every attack in the data raises an alert, within an hour of starting, and nothing else does.

## What you'll learn

- what changes when a hunt becomes a scheduled rule: **query frequency**, **lookback** (query period) and late data
- one alert per attack: summarizing by attacker, not by event
- **entity mappings**, custom details and alert names built from columns
- picking a **threshold** from the data, with room on both sides
- **suppression**, and why a long lookback alerts again and again without it
- **backtesting**: replaying history through a rule before it goes live

The rules are Microsoft Sentinel analytics rules. Defender XDR's custom detections work the same way, with a schedule, a lookback and entity columns; [from hunt to detection rule](/kql-reference/detection-rules) in the reference compares the two.

## Step 1: a rule is a hunt with a schedule

Here's K1's password spray hunt as a rule file. Most of it is information for the system and for people; the query is the part you know:

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a01
name: Password spray from one address
description: |
  One address failed to sign in to 10 or more different accounts within an hour.
  The office addresses are excluded: many people mistype passwords there every day.
severity: Medium
queryFrequency: 1h
queryPeriod: 1h
triggerOperator: gt
triggerThreshold: 0
tactics: [CredentialAccess]
techniques: [T1110]
query: |
  let minUsers = 10;
  let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
  SigninLogs
  | where ResultType in ("50126", "50053", "50057")
  | where IPAddress !in (trusted)
  | summarize Failures = count(), Users = dcount(UserPrincipalName),
              SampleUsers = make_set(UserPrincipalName, 10), UserAgents = make_set(UserAgent, 5),
              FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
      by IPAddress
  | where Users >= minUsers
entityMappings:
  - entityType: IP
    fieldMappings:
      - identifier: Address
        columnName: IPAddress
customDetails:
  Failures: Failures
  Users: Users
alertDetailsOverride:
  alertDisplayNameFormat: Password spray from {{IPAddress}} against {{Users}} accounts
```

| Field | Means |
|---|---|
| `id` | a GUID that never changes, so updates replace the same rule |
| `severity` | `Informational`, `Low`, `Medium` or `High` |
| `queryFrequency` | how often the rule runs |
| `queryPeriod` | the **lookback**: how far back each run looks |
| `triggerOperator`, `triggerThreshold` | when the results become an alert: here, more than 0 rows |
| `tactics`, `techniques` | where it sits in MITRE ATT&CK, so coverage can be counted |
| `entityMappings` | which columns are an IP address, an account, a host |
| `customDetails` | extra columns shown on the alert |
| `alertDetailsOverride` | an alert name built from the row |

Notice what the query **doesn't** have: a time filter. Sentinel limits every table to the lookback before the query runs. A hunt over two weeks and a rule over the last hour can be the same query.

## Step 2: one run, by hand

You can do what Sentinel does in plain KQL. A `let` with a table's own name replaces the table for the rest of the query, so this limits `SigninLogs` to one hour, the run that ended at 04:00 on 9 December, and then runs the rule's query unchanged:

```kql
let SigninLogs = SigninLogs | where TimeGenerated > datetime(2026-12-09 03:00) and TimeGenerated <= datetime(2026-12-09 04:00);
let minUsers = 10;
let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| where IPAddress !in (trusted)
| summarize Failures = count(), Users = dcount(UserPrincipalName),
            SampleUsers = make_set(UserPrincipalName, 10), UserAgents = make_set(UserAgent, 5),
            FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
    by IPAddress
| where Users >= minUsers
```

```text
IPAddress    | Failures | Users | SampleUsers                                                                                                                                                                                 | UserAgents                 | FirstSeen            | LastSeen
-------------+----------+-------+---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------+----------------------------+----------------------+---------------------
203.0.113.45 |       24 |    24 | ["ana@example.org","ben@example.org","chloe@example.org","dev@example.org","elif@example.org","farah@example.org","gus@example.org","hana@example.org","ivan@example.org","jo@example.org"] | ["python-requests/2.32.5"] | 2026-12-09T03:11:14Z | 2026-12-09T03:38:54Z
(1 row)
```

One row, so one alert. The run an hour earlier finds nothing:

```kql
let SigninLogs = SigninLogs | where TimeGenerated > datetime(2026-12-09 02:00) and TimeGenerated <= datetime(2026-12-09 03:00);
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Users = dcount(UserPrincipalName) by IPAddress
| where Users >= 10
```

```text
IPAddress | Users
(no rows)
```

`>` at the start and `<=` at the end make the windows meet without overlapping, so no event is counted in two runs. That's the whole idea of the backtest: do this for every hour.

> [!NOTE]
> Logs don't arrive instantly: an event at 03:59 might reach the workspace at 04:03, after the 04:00 run has looked. Sentinel allows for some delay itself. For a rule where a missed event matters, make the lookback a little longer than the frequency (say, 70 minutes every hour) and accept that an event near the edge can be seen twice.

## Step 3: one alert per attack

An alert is something a person has to open and read. A rule that returns one row per failed sign-in would turn K1's spray into 24 alerts. Every rule here **summarizes by the attacker**: the spray `by IPAddress`, the SSH brute force `by Computer, SourceIP`.

The brute-force rule needs a little more care, because its threshold is "20 failures in **ten minutes**", but it runs every hour. It counts per ten-minute bin first, keeps the busy bins, then adds them up per account and address, so an attack that spans two bins is still one row:

```kql
let SigninLogs = SigninLogs | where TimeGenerated > datetime(2026-12-11 22:00) and TimeGenerated <= datetime(2026-12-11 23:00);
let minFailures = 20;
SigninLogs
| where ResultType in ("50126", "50053")
| summarize Failures = count(), Lockouts = countif(ResultType == "50053"),
            FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
    by UserPrincipalName, IPAddress, Location, Window = bin(TimeGenerated, 10m)
| where Failures >= minFailures
| summarize Failures = sum(Failures), Lockouts = sum(Lockouts),
            FirstSeen = min(FirstSeen), LastSeen = max(LastSeen)
    by UserPrincipalName, IPAddress, Location
```

```text
UserPrincipalName | IPAddress     | Location | Failures | Lockouts | FirstSeen            | LastSeen
------------------+---------------+----------+----------+----------+----------------------+---------------------
farah@example.org | 198.51.100.23 | SG       |       38 |        8 | 2026-12-11T22:00:09Z | 2026-12-11T22:04:14Z
(1 row)
```

## Step 4: entities, details and names

**Entities** are what make an alert more than text. Mapping `IPAddress` as an IP entity lets Sentinel link this alert to every other alert and incident with the same address, show it on a map, and offer it to automation ("block this IP"). Map every entity a rule has: the account, the host, the address, the file.

**Custom details** put the numbers on the alert itself, and **the alert name** comes from the row: "Password spray from 203.0.113.45 against 24 accounts" tells an analyst more in a queue of fifty alerts than "Password spray" does.

All three refer to columns by name, and a typo in one doesn't fail anywhere until the rule fires. So the backtest checks, on every run, that each entity column, custom detail and `{{placeholder}}` in the alert name exists in the results:

```python
def check_columns(rule, columns):
    wanted = [f["columnName"] for e in rule["entityMappings"] for f in e["fieldMappings"]]
    wanted += list((rule.get("customDetails") or {}).values())
    name_format = (rule.get("alertDetailsOverride") or {}).get("alertDisplayNameFormat", "")
    wanted += re.findall(r"\{\{(\w+)\}\}", name_format)
    missing = sorted(set(wanted) - set(columns))
    if missing:
        raise RuleError(f"the results have no column {', '.join(missing)}")
```

> [!TIP]
> Cap every list in an alert: `make_set(UserPrincipalName, 10)`, not `make_set(UserPrincipalName)`. Alerts have size limits, and a spray against 5,000 accounts shouldn't break the alert that reports it.

## Step 5: a threshold you can defend

Why 10 accounts for a spray? Not because it sounds right: look at what normal looks like. Every address, every hour, over the whole two weeks, counted by how many different accounts failed from it:

```kql
SigninLogs
| where ResultType in ("50126", "50053", "50057")
| summarize Users = dcount(UserPrincipalName) by IPAddress, Hour = bin(TimeGenerated, 1h)
| summarize Hours = count() by Users
| sort by Users asc
```

```text
Users | Hours
------+------
    1 |    65
   24 |     1
(2 rows)
```

In 65 address-hours, one account failed: someone mistyping their own password. In one, 24 did. Anything from 2 to 24 would catch this spray and nothing else here; 10 leaves room on both sides: for a slower spray that only manages a dozen accounts an hour, and for a shared address where two or three people mistype at once. Real data has more noise in between, which is why you run this before choosing, and write the reason in the rule's description.

## Step 6: suppression

The beaconing rule has to look back further than the others. A beacon every five minutes needs about two hours to reach 20 connections, so its lookback is 6 hours, while it still runs every hour. Every run sees the same beacon again:

```text
no suppression: 336 runs, 45 alerts, from 10 Dec 17:00 to 12 Dec 13:00
suppressed for 1d: 288 runs, 2 alerts, from 10 Dec 17:00 to 11 Dec 18:00
```

Without suppression, one infected laptop raises **45 alerts**, one an hour until the beacon stops. With `suppressionEnabled: true` and `suppressionDuration: 1d`, the rule stops running for a day after it fires, so the same beacon raises one alert a day: enough to show it's still going.

The Windows logon rule uses the same idea for a different reason. Its lookback is 2 hours, so that a brute force that starts at 00:50 and succeeds at 01:10 is seen in one run; the next run would see it again, and a 2-hour suppression stops that.

> [!WARNING]
> Suppression stops the **whole rule**, not just the alert for that entity. While the beaconing rule is quiet, a second infected laptop would wait too. For a rule where that matters, leave suppression off and let Sentinel's **alert grouping** fold repeats into one incident instead.

## Step 7: the backtest

`backtest.py` is about 150 lines. For each rule it steps through the history one `queryFrequency` at a time and builds the query the same way as Step 2, with one `let` per table the rule uses:

```python
def windowed(rule, end):
    """The rule's query, with each table it uses limited to the lookback ending at `end`."""
    start = end - rule["period"]
    lets = [f"let {t} = {t} | where {TABLES[t]} > datetime({start:%Y-%m-%dT%H:%M:%SZ}) "
            f"and {TABLES[t]} <= datetime({end:%Y-%m-%dT%H:%M:%SZ});" for t in rule["tables"]]
    return "\n".join(lets) + "\n" + rule["query"]
```

The Defender tables call their time column `Timestamp`, not `TimeGenerated`, which is what the `TABLES` dictionary records. The backtest also refuses a lookback shorter than the frequency, since events between runs would never be checked.

Run it whenever a rule changes, and compare with the alerts you expect. That's `check.sh`, and it's how you know that tuning one rule didn't quietly break another. In [K9](/tracks/kql-hunting/k09-ship-it) it runs in CI on every change.

## Practice

**1.** Write a rule for "the Security log was cleared" (`EventID 1102`), which an attacker does to cover their tracks. What should the entities be?

:::solution
The query, one row per server and account:

```kql
SecurityEvent
| where EventID == 1102
| summarize Times = count(), FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated) by Computer, SubjectUserName
```

```text
Computer                  | SubjectUserName | Times | FirstSeen            | LastSeen
--------------------------+-----------------+-------+----------------------+---------------------
SRV-DB01.corp.example.org | backupadmin     |     1 | 2026-12-12T01:21:59Z | 2026-12-12T01:21:59Z
(1 row)
```

In the rule: `severity: High`, every hour over the last hour, `tactics: [DefenseEvasion]`, `techniques: [T1070.001]`, a Host entity on `Computer` and an Account entity on `SubjectUserName`. Clearing the log is rare enough that every occurrence deserves a look, so there's no threshold.
:::

**2.** Make the spray rule say whether any sprayed account then signed in successfully **from the same address**. Which run would show it?

:::solution
```kql
let SigninLogs = SigninLogs | where TimeGenerated > datetime(2026-12-09 03:00) and TimeGenerated <= datetime(2026-12-09 04:00);
let minUsers = 10;
let trusted = dynamic(["198.51.100.10", "198.51.100.20", "198.51.100.30"]);
let Sprays = SigninLogs
    | where ResultType in ("50126", "50053", "50057") and IPAddress !in (trusted)
    | summarize Failures = count(), Users = dcount(UserPrincipalName) by IPAddress
    | where Users >= minUsers;
Sprays
| join kind=leftouter (SigninLogs | where ResultType == "0" | summarize Compromised = make_set(UserPrincipalName, 10) by IPAddress) on IPAddress
| project IPAddress, Failures, Users, Compromised
```

```text
IPAddress    | Failures | Users | Compromised
-------------+----------+-------+--------------------
203.0.113.45 |       24 |    24 | ["kai@example.org"]
(1 row)
```

The same run, ending 04:00: `kai` signed in from the spraying address within the hour. A non-empty `Compromised` should raise the severity, which Sentinel can do from a column with `alertDetailsOverride.alertSeverityColumnName`.
:::

**3.** A colleague suggests running the spray rule every 5 minutes with a 5-minute lookback, "to catch it sooner". What goes wrong?

:::answer
The spray took nearly half an hour, at about one sign-in a minute. No 5-minute window would ever see 10 accounts, so the rule would never fire. Shorter runs need a lower threshold or a longer lookback; a 5-minute frequency with a 1-hour lookback would catch it as soon as the tenth account failed, with suppression to stop it repeating.
:::

## Project solution

> [!PROJECT]
> **k6-detections**: six rules as they'd be deployed, a backtest that replays two weeks through them, and `check.sh`.

```text
k6-detections/
├── backtest.py
├── check.sh
├── expected.txt
└── rules/
    ├── beaconing.yaml
    ├── office-spawns-shell.yaml
    ├── password-spray.yaml
    ├── rdp-success-after-failures.yaml
    ├── signin-brute-force.yaml
    └── ssh-brute-force.yaml
```

The backtest needs `pyyaml` as well as `azure-kusto-data`: `pip install azure-kusto-data pyyaml`.

`rules/password-spray.yaml` is in Step 1. The others:

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a02
name: Brute force against one account
description: |
  20 or more failed sign-ins (wrong password or locked out) for one account from one
  address within ten minutes.
severity: Medium
queryFrequency: 1h
queryPeriod: 1h
triggerOperator: gt
triggerThreshold: 0
tactics: [CredentialAccess]
techniques: [T1110.001]
query: |
  let minFailures = 20;
  SigninLogs
  | where ResultType in ("50126", "50053")
  | summarize Failures = count(), Lockouts = countif(ResultType == "50053"),
              FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
      by UserPrincipalName, IPAddress, Location, Window = bin(TimeGenerated, 10m)
  | where Failures >= minFailures
  | summarize Failures = sum(Failures), Lockouts = sum(Lockouts),
              FirstSeen = min(FirstSeen), LastSeen = max(LastSeen)
      by UserPrincipalName, IPAddress, Location
entityMappings:
  - entityType: Account
    fieldMappings:
      - identifier: FullName
        columnName: UserPrincipalName
  - entityType: IP
    fieldMappings:
      - identifier: Address
        columnName: IPAddress
customDetails:
  Failures: Failures
  Lockouts: Lockouts
alertDetailsOverride:
  alertDisplayNameFormat: "{{Failures}} failed sign-ins for {{UserPrincipalName}} from {{IPAddress}}"
```

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a03
name: Windows logon after many failures from the same address
description: |
  A successful logon (4624) on a server from an address that failed to log on to it
  20 or more times in the same period. Usually a brute force that worked.
severity: High
queryFrequency: 1h
queryPeriod: 2h
triggerOperator: gt
triggerThreshold: 0
suppressionEnabled: true
suppressionDuration: 2h
tactics: [CredentialAccess, InitialAccess]
techniques: [T1110, T1078]
query: |
  let minFailures = 20;
  let Failures = SecurityEvent
      | where EventID == 4625
      | summarize Failures = count(), FirstFailure = min(TimeGenerated), LastFailure = max(TimeGenerated)
          by Computer, IpAddress
      | where Failures >= minFailures;
  SecurityEvent
  | where EventID == 4624
  | join kind=inner (Failures) on Computer, IpAddress
  | where TimeGenerated > FirstFailure
  | summarize LogonTime = min(TimeGenerated), Accounts = make_set(Account, 5), LogonTypes = make_set(LogonType)
      by Computer, IpAddress, Failures, FirstFailure, LastFailure
entityMappings:
  - entityType: Host
    fieldMappings:
      - identifier: FullName
        columnName: Computer
  - entityType: IP
    fieldMappings:
      - identifier: Address
        columnName: IpAddress
customDetails:
  Failures: Failures
  Accounts: Accounts
alertDetailsOverride:
  alertDisplayNameFormat: Logon to {{Computer}} from {{IpAddress}} after {{Failures}} failures
```

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a04
name: Office application started a shell
description: |
  Word, Excel, PowerPoint, Outlook or OneNote started a command shell, script host or
  a program often used to run downloaded code. Usually a malicious document.
severity: High
queryFrequency: 1h
queryPeriod: 1h
triggerOperator: gt
triggerThreshold: 0
tactics: [Execution, InitialAccess]
techniques: [T1204.002, T1566.001]
query: |
  let office = dynamic(["winword.exe", "excel.exe", "powerpnt.exe", "outlook.exe", "onenote.exe"]);
  let shells = dynamic(["powershell.exe", "pwsh.exe", "cmd.exe", "wscript.exe", "cscript.exe", "mshta.exe", "rundll32.exe", "regsvr32.exe"]);
  DeviceProcessEvents
  | where InitiatingProcessFileName in~ (office) and FileName in~ (shells)
  | summarize Time = min(Timestamp), Children = make_set(FileName, 5),
              CommandLine = take_any(ProcessCommandLine)
      by DeviceName, AccountName, Parent = InitiatingProcessFileName
entityMappings:
  - entityType: Host
    fieldMappings:
      - identifier: FullName
        columnName: DeviceName
  - entityType: Account
    fieldMappings:
      - identifier: Name
        columnName: AccountName
customDetails:
  Parent: Parent
  Children: Children
alertDetailsOverride:
  alertDisplayNameFormat: "{{Parent}} started a shell on {{DeviceName}}"
```

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a05
name: Beaconing to one address
description: |
  A process on one device connected to one address at least 20 times, with gaps that
  barely vary (jitter under 0.2): a program calling home on a timer.
severity: High
queryFrequency: 1h
queryPeriod: 6h
triggerOperator: gt
triggerThreshold: 0
suppressionEnabled: true
suppressionDuration: 1d
tactics: [CommandAndControl]
techniques: [T1071, T1573]
query: |
  DeviceNetworkEvents
  | sort by DeviceName asc, InitiatingProcessFileName asc, RemoteIP asc, Timestamp asc
  | extend SameFlow = DeviceName == prev(DeviceName) and InitiatingProcessFileName == prev(InitiatingProcessFileName) and RemoteIP == prev(RemoteIP)
  | extend GapSec = iff(SameFlow, (Timestamp - prev(Timestamp)) / 1s, real(null))
  | where isnotnull(GapSec)
  | summarize Connections = count(), AvgGap = avg(GapSec), StDev = stdev(GapSec), FirstSeen = min(Timestamp), LastSeen = max(Timestamp)
      by DeviceName, InitiatingProcessFileName, RemoteIP
  | where Connections >= 20
  | extend Jitter = round(StDev / AvgGap, 2), AvgGapSec = round(AvgGap)
  | where Jitter < 0.2
  | project DeviceName, InitiatingProcessFileName, RemoteIP, Connections, AvgGapSec, Jitter, FirstSeen, LastSeen
entityMappings:
  - entityType: Host
    fieldMappings:
      - identifier: FullName
        columnName: DeviceName
  - entityType: IP
    fieldMappings:
      - identifier: Address
        columnName: RemoteIP
customDetails:
  Process: InitiatingProcessFileName
  AvgGapSec: AvgGapSec
  Jitter: Jitter
alertDetailsOverride:
  alertDisplayNameFormat: "{{InitiatingProcessFileName}} on {{DeviceName}} beaconing to {{RemoteIP}}"
```

```yaml
id: 6b1f0b6e-3c51-4f4e-9d0a-5a1c2f0e7a06
name: SSH brute force against a Linux server
description: |
  One address with 20 or more failed SSH logins (wrong password or unknown user) on one
  server within ten minutes. Succeeded is true if the same address then logged in.
severity: Medium
queryFrequency: 1h
queryPeriod: 1h
triggerOperator: gt
triggerThreshold: 0
tactics: [CredentialAccess]
techniques: [T1110.001]
query: |
  let minFailures = 20;
  let Ssh = Syslog
      | where ProcessName == "sshd"
      | extend SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage),
               User = extract(@" (?:for|user) (\S+) from ", 1, SyslogMessage),
               Success = SyslogMessage startswith "Accepted ";
  Ssh
  | where not(Success) and isnotempty(SourceIP)
  | summarize Failures = count(), Users = make_set(User, 10), FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated)
      by Computer, SourceIP, Window = bin(TimeGenerated, 10m)
  | where Failures >= minFailures
  | summarize Failures = sum(Failures), FirstSeen = min(FirstSeen), LastSeen = max(LastSeen), Users = make_set(Users, 10)
      by Computer, SourceIP
  | join kind=leftouter (Ssh | where Success | summarize LoggedInAs = make_set(User, 5) by Computer, SourceIP) on Computer, SourceIP
  | extend Succeeded = array_length(LoggedInAs) > 0
  | project Computer, SourceIP, Failures, Users, FirstSeen, LastSeen, Succeeded, LoggedInAs
entityMappings:
  - entityType: Host
    fieldMappings:
      - identifier: HostName
        columnName: Computer
  - entityType: IP
    fieldMappings:
      - identifier: Address
        columnName: SourceIP
customDetails:
  Failures: Failures
  Succeeded: Succeeded
alertDetailsOverride:
  alertDisplayNameFormat: SSH brute force on {{Computer}} from {{SourceIP}}
```

`backtest.py`:

```python
"""Backtest scheduled detection rules: run each rule the way Microsoft Sentinel would, once per
query frequency over a stretch of history, and print every alert it would have raised.

    python backtest.py rules                       # the Kusto emulator at http://localhost:8080
    python backtest.py rules CLUSTER_URL DATABASE  # a real cluster, signed in with `az login`

Each rule is a YAML file in the format of the Sentinel community repository. Like Sentinel,
the backtest limits every table to the rule's lookback (queryPeriod) before the query runs, so
the query itself has no time filter. It also checks each rule: required fields, durations,
and that every entity column and alert-name placeholder exists in the results.

Set FROM and TO (ISO dates, UTC) to change the stretch of history: by default the sample
data's two weeks, 2026-12-01 to 2026-12-15.
Needs: pip install azure-kusto-data pyyaml
"""
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.exceptions import KustoServiceError

# Each table and its time column. Defender's tables call it Timestamp.
TABLES = {"SigninLogs": "TimeGenerated", "SecurityEvent": "TimeGenerated", "Syslog": "TimeGenerated",
          "DeviceProcessEvents": "Timestamp", "DeviceNetworkEvents": "Timestamp",
          "DeviceRegistryEvents": "Timestamp"}
REQUIRED = ["id", "name", "description", "severity", "queryFrequency", "queryPeriod",
            "triggerOperator", "triggerThreshold", "tactics", "query", "entityMappings"]
SEVERITIES = {"Informational", "Low", "Medium", "High"}


class RuleError(Exception):
    pass


def duration(text):
    """'10m', '1h', '1d' as a timedelta. Sentinel allows 5 minutes to 14 days."""
    m = re.fullmatch(r"(\d+)([mhd])", str(text))
    if not m:
        raise RuleError(f"{text!r} is not a duration like 10m, 1h or 1d")
    value = timedelta(**{{"m": "minutes", "h": "hours", "d": "days"}[m.group(2)]: int(m.group(1))})
    if not timedelta(minutes=5) <= value <= timedelta(days=14):
        raise RuleError(f"{text} is outside 5m to 14d")
    return value


def load_rule(path):
    rule = yaml.safe_load(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if k not in rule]
    if missing:
        raise RuleError(f"missing {', '.join(missing)}")
    if rule["severity"] not in SEVERITIES:
        raise RuleError(f"severity must be one of {', '.join(sorted(SEVERITIES))}")
    if rule["triggerOperator"] != "gt":
        raise RuleError("this backtest only supports triggerOperator: gt")
    rule["frequency"] = duration(rule["queryFrequency"])
    rule["period"] = duration(rule["queryPeriod"])
    if rule["period"] < rule["frequency"]:
        raise RuleError("queryPeriod is shorter than queryFrequency: events between runs would never be checked")
    rule["suppression"] = duration(rule["suppressionDuration"]) if rule.get("suppressionEnabled") else None
    rule["tables"] = [t for t in TABLES if re.search(rf"\b{t}\b", rule["query"])]
    if not rule["tables"]:
        raise RuleError("the query uses none of the known tables")
    return rule


def windowed(rule, end):
    """The rule's query, with each table it uses limited to the lookback ending at `end`."""
    start = end - rule["period"]
    lets = [f"let {t} = {t} | where {TABLES[t]} > datetime({start:%Y-%m-%dT%H:%M:%SZ}) "
            f"and {TABLES[t]} <= datetime({end:%Y-%m-%dT%H:%M:%SZ});" for t in rule["tables"]]
    return "\n".join(lets) + "\n" + rule["query"]


def check_columns(rule, columns):
    wanted = [f["columnName"] for e in rule["entityMappings"] for f in e["fieldMappings"]]
    wanted += list((rule.get("customDetails") or {}).values())
    name_format = (rule.get("alertDetailsOverride") or {}).get("alertDisplayNameFormat", "")
    wanted += re.findall(r"\{\{(\w+)\}\}", name_format)
    missing = sorted(set(wanted) - set(columns))
    if missing:
        raise RuleError(f"the results have no column {', '.join(missing)}")


def alert_name(rule, row):
    name_format = (rule.get("alertDetailsOverride") or {}).get("alertDisplayNameFormat")
    if not name_format:
        return rule["name"]
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(row[m.group(1)]), name_format)


def backtest(client, database, rule, start, stop):
    runs = fired = 0
    alerts = []
    quiet_until = start
    end = start + rule["frequency"]
    while end <= stop:
        if end > quiet_until:
            runs += 1
            table = client.execute(database, windowed(rule, end)).primary_results[0]
            columns = [c.column_name for c in table.columns]
            check_columns(rule, columns)
            rows = [dict(zip(columns, r)) for r in table.raw_rows]
            if len(rows) > rule["triggerThreshold"]:
                fired += 1
                alerts += [(end, alert_name(rule, row)) for row in rows]
                if rule["suppression"]:
                    quiet_until = end + rule["suppression"]
        end += rule["frequency"]
    return runs, fired, alerts


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    folder = Path(sys.argv[1])
    url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8080"
    database = sys.argv[3] if len(sys.argv) > 3 else "NetDefaultDB"
    start = datetime.fromisoformat(os.environ.get("FROM", "2026-12-01")).replace(tzinfo=timezone.utc)
    stop = datetime.fromisoformat(os.environ.get("TO", "2026-12-15")).replace(tzinfo=timezone.utc)
    if url.startswith(("http://localhost", "http://127.0.0.1")):
        kcsb = KustoConnectionStringBuilder.with_no_authentication(url)
    else:
        kcsb = KustoConnectionStringBuilder.with_az_cli_authentication(url)
    failed = 0
    with KustoClient(kcsb) as client:
        for path in sorted(folder.glob("*.yaml")):
            print(f"== {path.name} ==")
            try:
                rule = load_rule(path)
                runs, fired, alerts = backtest(client, database, rule, start, stop)
                print(f"{rule['name']}: every {rule['queryFrequency']} over {rule['queryPeriod']}, "
                      f"{runs} runs, fired {fired} time(s), {len(alerts)} alert(s)")
                for end, name in alerts:
                    print(f"  run ending {end:%Y-%m-%d %H:%M}  {name}")
            except (RuleError, KustoServiceError, yaml.YAMLError) as err:
                failed += 1
                print(f"ERROR: {err}")
            print()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

`check.sh`:

```bash
#!/bin/sh
# Backtest every rule over the sample data and compare with the expected alerts.
# Usage: ./check.sh                        (the Kusto emulator on localhost:8080)
#        ./check.sh CLUSTER_URL DATABASE   (a real cluster; run `az login` first)
cd "$(dirname "$0")" || exit 1
"${PYTHON:-python3}" backtest.py rules "$@" > actual.txt
if diff -u expected.txt actual.txt; then
    echo "✓ every rule raises exactly the expected alerts"
else
    echo "✗ some alerts differ (see the diff above)"
    exit 1
fi
```

`expected.txt` is the output at the top of this module.

> [!CHALLENGE]
> Add the impossible-travel hunt from K2 as a seventh rule. It needs two successful sign-ins in different countries less than three hours apart, so think about the lookback first. Backtest it: does it alert on mira, and how many times?

## Quick reference

| Task | How |
|---|---|
| a rule's time filter | none in the query: the lookback (`queryPeriod`) is applied to every table |
| one run, by hand | `let Table = Table \| where TimeGenerated > start and TimeGenerated <= end;` |
| one alert per attack | `summarize ... by` the attacker (address, account, host) |
| "N in 10 minutes", run hourly | count `by bin(TimeGenerated, 10m)`, filter, then `summarize` again |
| entity columns | plain columns, named in `entityMappings` |
| alert name | `alertDisplayNameFormat: Text {{Column}}` |
| choose a threshold | count what normal looks like over history first |
| stop repeats | lookback = frequency, or `suppressionEnabled` and `suppressionDuration` |
| before it goes live | backtest over weeks of history and count the alerts |

## Self-check

1. Why doesn't a rule's query have a time filter?
2. What happens if the lookback is shorter than the frequency, and what if it's much longer?
3. Why does every rule summarize by the attacker?
4. How did you choose 10 accounts as the spray threshold?
5. What does suppression do, and what's its downside?

:::answer
1. Sentinel limits every table to the rule's lookback before running the query, so the same query works as a two-week hunt and as an hourly rule.
2. Shorter: events that arrive between the end of one lookback and the start of the next are never checked. Much longer: every run sees the same events again, and the rule alerts repeatedly unless it's suppressed.
3. An alert is work for a person. One row per attacker turns one attack into one alert, with the counts as details, instead of hundreds of alerts for the same thing.
4. By counting, over the whole history, how many accounts fail per address per hour. Normal is one; the spray was 24. 10 sits well inside the gap, and the reason is written in the rule.
5. It stops the rule running for a while after it fires, so a long-lasting attack doesn't alert every hour. The downside: it stops the whole rule, so a second, different attack in that time isn't alerted either.
:::
