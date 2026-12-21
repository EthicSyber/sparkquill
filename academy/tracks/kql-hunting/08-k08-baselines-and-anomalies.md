---
title: "K8: Baselines and anomalies"
group: "Part 4: Detection engineering"
summary: Find what's unusual without a fixed threshold - per-source and per-user baselines, make-series and series_decompose_anomalies, first-seen detections for countries, logon sources, login methods and processes, rarity across the estate, and the trap of a baseline that learned an attack.
---
## What you'll build

Every hunt so far knew what it was looking for: an address, a count of 20, a list of shell programs. That works for attacks you've already thought of. This module turns it around: learn what **normal** looks like from the data itself, and flag what doesn't fit.

The project, **k8-anomalies**, is eight hunts with no addresses, user names or file names written into them. Between them, they find every attack in the two weeks of data, from K1 to K5, and nothing else.

## What you'll learn

- `make-series` with `default = 0`, one series per source or per account
- `series_decompose_anomalies()`: its threshold, seasonality and trend, and why a minimum size still matters
- **first-seen** detections: something new for this account, server or device, after a learning period
- why a baseline can learn an attack, and how a per-entity history avoids the trap from K2
- **rarity** across the whole estate, and why "new" and "rare" together beat either alone
- which kinds of attack each method can and can't see

## Step 1: a series per source

A spike means "more than usual **for this thing at this time**". To measure it you need a count for every hour, including the hours with nothing in them, which `summarize ... by bin()` leaves out. `make-series` fills them with `default = 0`:

```kql
let failures = union
    (SigninLogs | where ResultType !in ("0", "50140") | project TimeGenerated, Source = "Entra ID"),
    (SecurityEvent | where EventID == 4625 | project TimeGenerated, Source = "Windows"),
    (Syslog | where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user") | project TimeGenerated, Source = "sshd");
failures
| make-series Failures = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h by Source
| extend Hours = array_length(Failures), Total = toint(series_stats_dynamic(Failures).sum), Busiest = toint(series_stats_dynamic(Failures).max)
| project Source, Hours, Total, Busiest
```

```text
Source   | Hours | Total | Busiest
---------+-------+-------+--------
Windows  |   336 |   244 |     220
Entra ID |   336 |   126 |      39
sshd     |   336 |   140 |      90
(3 rows)
```

One row per source, each with an array of 336 hourly counts. In the Azure Data Explorer web UI or Sentinel, add `| render timechart` to see them as lines; the spikes are obvious to the eye. The next step makes them obvious to a query.

## Step 2: series_decompose_anomalies

`series_decompose_anomalies()` splits a series into three parts: a **trend** (the general level, rising or falling), a **seasonal** pattern (the same shape every day, say), and what's left over. Leftovers far bigger than usual are anomalies. It returns three arrays: a flag per step (1 for a spike, -1 for a dip, 0 otherwise), a score, and the baseline it expected.

With the defaults, on Entra ID failures:

```kql
SigninLogs
| where ResultType !in ("0", "50140")
| make-series Failures = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Failures)
| mv-expand TimeGenerated to typeof(datetime), Failures to typeof(long), Flag to typeof(int), Score to typeof(real)
| where Flag != 0
| project TimeGenerated, Failures, Score = round(Score, 1)
```

```text
TimeGenerated        | Failures | Score
---------------------+----------+------
2026-12-01T16:00:00Z |        2 |   2.8
2026-12-03T08:00:00Z |        2 |   2.8
2026-12-08T09:00:00Z |        2 |   2.8
2026-12-08T17:00:00Z |        2 |   2.8
2026-12-09T03:00:00Z |       24 |  63.8
2026-12-10T21:00:00Z |        2 |   2.8
2026-12-11T12:00:00Z |        3 |   5.5
2026-12-11T22:00:00Z |       39 | 105.4
(8 rows)
```

Eight hours flagged. Two are attacks (24 and 39 failures); the rest are 2 or 3 failures in an hour that's usually quiet, which is technically unusual and practically nothing. Two changes fix that:

- **A higher threshold.** The default is 1.5; 3 is a common choice for security data.
- **A minimum size.** A score says how unusual; a count says how much. Require both.

All three sources, both changes:

```kql
// Hours with far more failed logins than usual, per source, with no fixed threshold
// (an anomaly score of 3 or more, and at least 10 failures, so tiny blips don't count)
let failures = union
    (SigninLogs | where ResultType !in ("0", "50140") | project TimeGenerated, Source = "Entra ID"),
    (SecurityEvent | where EventID == 4625 | project TimeGenerated, Source = "Windows"),
    (Syslog | where ProcessName == "sshd" and SyslogMessage has_any ("Failed password", "Invalid user") | project TimeGenerated, Source = "sshd");
failures
| make-series Failures = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h by Source
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Failures, 3)
| mv-expand TimeGenerated to typeof(datetime), Failures to typeof(long), Flag to typeof(int), Score to typeof(real), Baseline to typeof(real)
| where Flag == 1 and Failures >= 10
| project Source, Hour = TimeGenerated, Failures, Expected = round(Baseline, 1), Score = round(Score, 1)
| sort by Hour asc
```

```text
Source   | Hour                 | Failures | Expected | Score
---------+----------------------+----------+----------+------
Entra ID | 2026-12-09T03:00:00Z |       24 |      0.4 |  63.8
Entra ID | 2026-12-11T22:00:00Z |       39 |      0.4 | 105.4
Windows  | 2026-12-12T01:00:00Z |      220 |      0.7 |  10.2
sshd     | 2026-12-13T02:00:00Z |       90 |      0.4 | 246.8
(4 rows)
```

The spray, farah's brute force, the RDP attack and the SSH attack: four hours in two weeks, one per attack, with no threshold of "20" or "10 accounts" anywhere. `mv-expand` turns the arrays back into one row per hour so you can filter them.

> [!NOTE]
> The function's other arguments: `series_decompose_anomalies(series, threshold, seasonality, trend)`. Seasonality `-1` (the default) detects a daily or weekly cycle by itself, a number fixes it (24 for a daily cycle in hourly data), and `0` turns it off. Trend is `"avg"` (the default), `"linefit"` for a steady rise or fall, or `"none"`. Hourly sign-in data has a strong daily cycle, which is exactly why "3 failures at 03:00" can be unusual when "3 at 10:00" isn't.

## Step 3: a baseline per account

The same idea, one series per account, by day. Each account is compared with **itself**, so a person who often mistypes their password doesn't hide an account that never does:

```kql
// Accounts with a day of failures far above their own usual level
SigninLogs
| where ResultType !in ("0", "50140")
| make-series Failures = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1d by UserPrincipalName
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Failures, 3, -1, "linefit")
| mv-expand TimeGenerated to typeof(datetime), Failures to typeof(long), Flag to typeof(int), Score to typeof(real)
| where Flag == 1 and Failures >= 10
| project UserPrincipalName, Day = TimeGenerated, Failures, Score = round(Score, 1)
```

```text
UserPrincipalName | Day                  | Failures | Score
------------------+----------------------+----------+------
farah@example.org | 2026-12-11T00:00:00Z |       39 |  13.2
(1 row)
```

farah, on the day of the brute force. The 24 sprayed accounts don't appear, and that's the point of per-account baselines: in a spray, each account fails **once**, which is normal for any one account. A spray is only visible from the attacker's side, per address, which is why Step 2 counts per source.

## Step 4: first seen

Spikes need volume. A single sign-in from a stolen password has none. The other big family of anomaly hunts asks: **has this account ever done this before?**

The pattern has three parts:

1. For each account and value (here, each country), find when it was **first seen**.
2. For each account, find its **first event** of any kind.
3. Flag values first seen well after the account's first event: after a **learning period**, here 3 days.

```kql
// A successful sign-in from a country the account had never used, after its first 3 days
// (each account's own history is the baseline, so an early odd sign-in can't hide in it)
let learn = 3d;
let Signins = SigninLogs | where ResultType == "0";
Signins
| summarize FirstSeen = min(TimeGenerated), Signins = count(), IPs = array_sort_asc(make_set(IPAddress, 5)) by UserPrincipalName, Location
| join kind=inner (Signins | summarize AccountFirst = min(TimeGenerated) by UserPrincipalName) on UserPrincipalName
| where FirstSeen > AccountFirst + learn
| project UserPrincipalName, Location, FirstSeen, Signins, IPs
| sort by FirstSeen asc
```

```text
UserPrincipalName | Location | FirstSeen            | Signins | IPs
------------------+----------+----------------------+---------+------------------
mira@example.org  | BR       | 2026-12-04T09:55:18Z |       1 | ["203.0.113.200"]
kai@example.org   | NL       | 2026-12-09T03:22:52Z |       5 | ["203.0.113.45"]
(2 rows)
```

kai's sign-in from the Netherlands during the spray, and **mira's from Brazil**. Remember K2: its new-country hunt used the first week as a fixed baseline, mira's Brazilian sign-in happened in that week, so Brazil became "known" for mira and the hunt never flagged it. **A baseline learns whatever happened in it, attacks included.**

Here each account's history starts at its own first sign-in, and anything new after a short learning period counts. mira had been signing in from Britain for three days before the Brazilian sign-in, so it stands out. An attack can still hide in an account's first three days; that's the price of any learning period, and the reason to keep it short and to treat brand-new accounts with extra care.

> [!TIP]
> In production you'd compare the last day against a rolling history, say the previous 30 days, instead of the whole table. The shape is the same: `join kind=leftanti` of today's (account, value) pairs against the history's leaves only the new ones. The version here, with `FirstSeen > AccountFirst + learn`, gives the same answer over a fixed stretch of data and is easier to test.

## Step 5: the same pattern everywhere

Swap the account for a server and the country for a source address, and you have K3's break-in:

```kql
// A successful Windows logon from an address the server had never seen, after its first 3 days
let learn = 3d;
let Logons = SecurityEvent | where EventID == 4624;
Logons
| summarize FirstSeen = min(TimeGenerated), Logons = count(), Accounts = array_sort_asc(make_set(Account, 5)), LogonTypes = make_set(LogonType) by Computer, IpAddress
| join kind=inner (Logons | summarize ServerFirst = min(TimeGenerated) by Computer) on Computer
| where FirstSeen > ServerFirst + learn
| project Computer, IpAddress, FirstSeen, Logons, Accounts, LogonTypes
```

```text
Computer                  | IpAddress   | FirstSeen            | Logons | Accounts              | LogonTypes
--------------------------+-------------+----------------------+--------+-----------------------+-----------
SRV-DB01.corp.example.org | 203.0.113.9 | 2026-12-12T01:17:38Z |      1 | ["CORP\\backupadmin"] | [10]
(1 row)
```

Swap them for an SSH account and its login method, and you have K5's:

```kql
// An SSH account logging in a way it had never used, after its first 3 days
let learn = 3d;
let Logins = Syslog
    | where ProcessName == "sshd" and SyslogMessage startswith "Accepted "
    | extend Method = extract(@"^Accepted (\w+) for ", 1, SyslogMessage),
             User = extract(@" for (\S+) from ", 1, SyslogMessage),
             SourceIP = extract(@" from (\S+) port ", 1, SyslogMessage);
Logins
| summarize FirstSeen = min(TimeGenerated), Uses = count(), From = array_sort_asc(make_set(SourceIP, 5)) by Computer, User, Method
| join kind=inner (Logins | summarize AccountFirst = min(TimeGenerated) by Computer, User) on Computer, User
| where FirstSeen > AccountFirst + learn
| project Computer, User, Method, FirstSeen, Uses, From
```

```text
Computer | User   | Method   | FirstSeen            | Uses | From
---------+--------+----------+----------------------+------+------------------
web-01   | deploy | password | 2026-12-13T02:17:59Z |    1 | ["198.51.100.66"]
(1 row)
```

Both find one row each, and both would have fired even if the attacker had guessed the password first time, with no brute force for a threshold to catch.

## Step 6: new and rare

Try the pattern on programs: a program a device had never run before.

```kql
let learn = 3d;
DeviceProcessEvents
| summarize FirstSeen = min(Timestamp) by DeviceName, FileName = tolower(FileName)
| join kind=inner (DeviceProcessEvents | summarize DeviceFirst = min(Timestamp) by DeviceName) on DeviceName
| where FirstSeen > DeviceFirst + learn
| summarize Devices = dcount(DeviceName), First = min(FirstSeen) by FileName
| sort by First asc
```

```text
FileName       | Devices | First
---------------+---------+---------------------
git.exe        |       4 | 2026-12-04T08:45:18Z
chrome.exe     |       4 | 2026-12-04T12:33:15Z
svchost.exe    |       1 | 2026-12-04T17:43:36Z
ms-teams.exe   |       3 | 2026-12-04T19:51:21Z
winword.exe    |       1 | 2026-12-07T10:59:19Z
code.exe       |       3 | 2026-12-07T17:14:08Z
powershell.exe |       1 | 2026-12-07T18:42:39Z
certutil.exe   |       1 | 2026-12-10T14:21:47Z
rundll32.exe   |       1 | 2026-12-10T14:22:10Z
reg.exe        |       1 | 2026-12-10T14:22:37Z
whoami.exe     |       1 | 2026-12-10T14:23:07Z
nltest.exe     |       1 | 2026-12-10T14:23:21Z
(12 rows)
```

Twelve programs. The last five are the attack on `ws-07`, but the first seven are ordinary: Chrome, Teams, Word, VS Code, git, a Windows service host, and PowerShell started from VS Code's terminal. They're programs people use now and then, which only look new because the laptop hadn't happened to run them in its first three days. First-seen per device is **noisy** on its own.

A second, independent signal helps: **rarity**. Chrome runs on most laptops; `certutil.exe` runs on one. Count how many devices run each parent and child pair across the whole estate, and keep the pairs seen on only one:

```kql
// Parent and child process pairs seen on only one device in the whole estate
DeviceProcessEvents
| summarize Devices = dcount(DeviceName), Times = count(), Device = take_any(DeviceName), First = min(Timestamp)
    by Parent = tolower(InitiatingProcessFileName), Child = tolower(FileName)
| where Devices == 1
| project First, Device, Parent, Child, Times
| sort by First asc
```

```text
First                | Device                 | Parent         | Child          | Times
---------------------+------------------------+----------------+----------------+------
2026-12-10T14:21:07Z | ws-07.corp.example.org | outlook.exe    | winword.exe    |     1
2026-12-10T14:21:26Z | ws-07.corp.example.org | winword.exe    | powershell.exe |     1
2026-12-10T14:21:47Z | ws-07.corp.example.org | powershell.exe | certutil.exe   |     1
2026-12-10T14:22:10Z | ws-07.corp.example.org | powershell.exe | rundll32.exe   |     1
2026-12-10T14:22:37Z | ws-07.corp.example.org | powershell.exe | reg.exe        |     1
2026-12-10T14:23:07Z | ws-07.corp.example.org | rundll32.exe   | whoami.exe     |     1
2026-12-10T14:23:21Z | ws-07.corp.example.org | rundll32.exe   | nltest.exe     |     1
(7 rows)
```

That's K4's whole process tree, from Outlook opening the document to the implant running `nltest`, found without knowing any of the names. Combine both signals, new on this device **and** rare everywhere, and the noise is gone:

```kql
// A program a device had never run (after its first 3 days) that no other device runs either
let learn = 3d;
let Procs = DeviceProcessEvents | extend FileName = tolower(FileName);
let Rare = Procs | summarize Devices = dcount(DeviceName) by FileName | where Devices == 1;
Procs
| summarize FirstSeen = min(Timestamp), Runs = count(), Parents = array_sort_asc(make_set(tolower(InitiatingProcessFileName), 3)) by DeviceName, FileName
| join kind=inner (Procs | summarize DeviceFirst = min(Timestamp) by DeviceName) on DeviceName
| where FirstSeen > DeviceFirst + learn
| join kind=inner Rare on FileName
| project DeviceName, FileName, FirstSeen, Runs, Parents
| sort by FirstSeen asc
```

```text
DeviceName             | FileName     | FirstSeen            | Runs | Parents
-----------------------+--------------+----------------------+------+-------------------
ws-07.corp.example.org | certutil.exe | 2026-12-10T14:21:47Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | rundll32.exe | 2026-12-10T14:22:10Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | reg.exe      | 2026-12-10T14:22:37Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | whoami.exe   | 2026-12-10T14:23:07Z |    1 | ["rundll32.exe"]
ws-07.corp.example.org | nltest.exe   | 2026-12-10T14:23:21Z |    1 | ["rundll32.exe"]
(5 rows)
```

> [!PITFALL]
> Rarity depends on the estate. In a company of twelve laptops, "seen on one device" is rare; in a company of 50,000, a program on 30 machines can still be an attack, and a legitimate tool can be on only one. Scale the rarity bar with the estate: `Devices <= 3`, or a share of devices instead of a count.

## Step 7: new and busy

Last, the network: an address a device had never talked to, that it then talked to a lot:

```kql
// A device talking to an address it had never used (after its first 3 days), and talking a lot
let learn = 3d;
let minConnections = 20;
DeviceNetworkEvents
| summarize FirstSeen = min(Timestamp), Connections = count(), Processes = array_sort_asc(make_set(InitiatingProcessFileName, 5)) by DeviceName, RemoteIP
| join kind=inner (DeviceNetworkEvents | summarize DeviceFirst = min(Timestamp) by DeviceName) on DeviceName
| where FirstSeen > DeviceFirst + learn and Connections >= minConnections
| project DeviceName, RemoteIP, FirstSeen, Connections, Processes
```

```text
DeviceName             | RemoteIP      | FirstSeen            | Connections | Processes
-----------------------+---------------+----------------------+-------------+-------------------------------------------------
ws-07.corp.example.org | 198.51.100.77 | 2026-12-10T14:21:28Z |         514 | ["certutil.exe","powershell.exe","rundll32.exe"]
(1 row)
```

The beacon, found without measuring a single gap between connections.

So eight hunts, and no address, user name or program name in any of them:

| Attack | Found by |
|---|---|
| K1 password spray | failure spike (Entra ID) |
| K1 brute force on farah | failure spike, and farah's own daily anomaly |
| K2 stolen accounts | new country: kai and mira |
| K3 RDP break-in | failure spike (Windows), new logon source on the server |
| K4 phishing to beacon | rare process pairs, new and rare programs, new busy destination |
| K5 SSH break-in | failure spike (sshd), new SSH login method |

Every attack was caught by at least one hunt, and the most important ones by two different methods. That's the real lesson: no single method sees everything, so use several that fail in different ways.

## Practice

**1.** Try a spike hunt on network connections per device per hour, with the same threshold and a minimum of 10. Does it find the beacon? Why or why not?

:::solution
```kql
DeviceNetworkEvents
| make-series Connections = count() default = 0 on Timestamp from datetime(2026-12-01) to datetime(2026-12-15) step 1h by DeviceName
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Connections, 3)
| mv-expand Timestamp to typeof(datetime), Connections to typeof(long), Flag to typeof(int)
| where Flag == 1 and Connections >= 10
| summarize Hours = count(), Peak = max(Connections) by DeviceName
```

```text
DeviceName | Hours | Peak
(no rows)
```

Nothing. The beacon adds 12 connections an hour, every hour, for two days: a **step up**, not a spike, and a steady one. The decomposition's trend follows it, so no single hour stands out. Spike detection finds bursts; it misses anything slow and steady, which is how a careful attacker behaves. That's why Step 7 asks "new?" instead of "more?".
:::

**2.** K2's challenge asked for a stricter "known country": one seen on at least three different days. Using the first-seen pattern, list each account's countries with the number of days each was used, and which would still count as new.

:::solution
```kql
SigninLogs
| where ResultType == "0"
| summarize Days = dcount(startofday(TimeGenerated)), FirstSeen = min(TimeGenerated) by UserPrincipalName, Location
| where Days < 3
| sort by FirstSeen asc
```

```text
UserPrincipalName | Location | Days | FirstSeen
------------------+----------+------+---------------------
mira@example.org  | BR       |    1 | 2026-12-04T09:55:18Z
kai@example.org   | NL       |    1 | 2026-12-09T03:22:52Z
(2 rows)
```

Only the two from Step 4, each used on a single day. With this data the two rules agree. On real data the stricter one flags more: a country someone visits for two days is "new" both times.
:::

**3.** An attacker took over an account **before** your two weeks of data start, and has used it from the same foreign address every day since. Which hunts in this module could find them?

:::answer
Hardly any. To the first-seen hunts, the attacker's country is part of the account's normal history from the first day, and there's no spike. What's left is comparing the account with **other** accounts (a country no one else in the company signs in from), with known facts (HR says this person works in Britain), or with threat intelligence about the address. A baseline only knows what it saw; it can't tell you that what it saw was wrong.
:::

## Project solution

> [!PROJECT]
> **k8-anomalies**: eight hunts with no fixed names or addresses, which between them find every attack in the data, with `expected.txt` and `check.sh`.

```text
k8-anomalies/
├── check.sh
├── expected.txt
└── hunts/
    ├── 01-failure-spikes.kql
    ├── 02-user-failure-anomalies.kql
    ├── 03-new-country-per-user.kql
    ├── 04-new-logon-source-per-server.kql
    ├── 05-new-ssh-method.kql
    ├── 06-rare-parent-child.kql
    ├── 07-new-rare-process.kql
    └── 08-new-busy-destination.kql
```

The eight hunts are in the steps above, and `check.sh` is the same as in K1 to K5. `expected.txt`:

```text
== 01-failure-spikes.kql ==
Source   | Hour                 | Failures | Expected | Score
---------+----------------------+----------+----------+------
Entra ID | 2026-12-09T03:00:00Z |       24 |      0.4 |  63.8
Entra ID | 2026-12-11T22:00:00Z |       39 |      0.4 | 105.4
Windows  | 2026-12-12T01:00:00Z |      220 |      0.7 |  10.2
sshd     | 2026-12-13T02:00:00Z |       90 |      0.4 | 246.8
(4 rows)

== 02-user-failure-anomalies.kql ==
UserPrincipalName | Day                  | Failures | Score
------------------+----------------------+----------+------
farah@example.org | 2026-12-11T00:00:00Z |       39 |  13.2
(1 row)

== 03-new-country-per-user.kql ==
UserPrincipalName | Location | FirstSeen            | Signins | IPs
------------------+----------+----------------------+---------+------------------
mira@example.org  | BR       | 2026-12-04T09:55:18Z |       1 | ["203.0.113.200"]
kai@example.org   | NL       | 2026-12-09T03:22:52Z |       5 | ["203.0.113.45"]
(2 rows)

== 04-new-logon-source-per-server.kql ==
Computer                  | IpAddress   | FirstSeen            | Logons | Accounts              | LogonTypes
--------------------------+-------------+----------------------+--------+-----------------------+-----------
SRV-DB01.corp.example.org | 203.0.113.9 | 2026-12-12T01:17:38Z |      1 | ["CORP\\backupadmin"] | [10]
(1 row)

== 05-new-ssh-method.kql ==
Computer | User   | Method   | FirstSeen            | Uses | From
---------+--------+----------+----------------------+------+------------------
web-01   | deploy | password | 2026-12-13T02:17:59Z |    1 | ["198.51.100.66"]
(1 row)

== 06-rare-parent-child.kql ==
First                | Device                 | Parent         | Child          | Times
---------------------+------------------------+----------------+----------------+------
2026-12-10T14:21:07Z | ws-07.corp.example.org | outlook.exe    | winword.exe    |     1
2026-12-10T14:21:26Z | ws-07.corp.example.org | winword.exe    | powershell.exe |     1
2026-12-10T14:21:47Z | ws-07.corp.example.org | powershell.exe | certutil.exe   |     1
2026-12-10T14:22:10Z | ws-07.corp.example.org | powershell.exe | rundll32.exe   |     1
2026-12-10T14:22:37Z | ws-07.corp.example.org | powershell.exe | reg.exe        |     1
2026-12-10T14:23:07Z | ws-07.corp.example.org | rundll32.exe   | whoami.exe     |     1
2026-12-10T14:23:21Z | ws-07.corp.example.org | rundll32.exe   | nltest.exe     |     1
(7 rows)

== 07-new-rare-process.kql ==
DeviceName             | FileName     | FirstSeen            | Runs | Parents
-----------------------+--------------+----------------------+------+-------------------
ws-07.corp.example.org | certutil.exe | 2026-12-10T14:21:47Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | rundll32.exe | 2026-12-10T14:22:10Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | reg.exe      | 2026-12-10T14:22:37Z |    1 | ["powershell.exe"]
ws-07.corp.example.org | whoami.exe   | 2026-12-10T14:23:07Z |    1 | ["rundll32.exe"]
ws-07.corp.example.org | nltest.exe   | 2026-12-10T14:23:21Z |    1 | ["rundll32.exe"]
(5 rows)

== 08-new-busy-destination.kql ==
DeviceName             | RemoteIP      | FirstSeen            | Connections | Processes
-----------------------+---------------+----------------------+-------------+-------------------------------------------------
ws-07.corp.example.org | 198.51.100.77 | 2026-12-10T14:21:28Z |         514 | ["certutil.exe","powershell.exe","rundll32.exe"]
(1 row)
```

> [!CHALLENGE]
> Turn two of these into K6 rules and backtest them. The first-seen hunts need a long history but should only alert on today: give the rule a 14-day lookback, and keep only rows whose `FirstSeen` is within the last hour. How often does each fire?

## Quick reference

| Task | KQL |
|---|---|
| a count for every step | `make-series N = count() default = 0 on T from start to end step 1h by Key` |
| series back to rows | `mv-expand T to typeof(datetime), N to typeof(long)` |
| spikes | `extend (Flag, Score, Baseline) = series_decompose_anomalies(N, 3)` |
| spike and big enough | `where Flag == 1 and N >= 10` |
| draw it | `render timechart` or `render anomalychart` |
| first seen per entity | `summarize FirstSeen = min(T) by Entity, Value` |
| after a learning period | join each entity's first event; `where FirstSeen > EntityFirst + 3d` |
| new today, against history | `Today \| join kind=leftanti (History \| distinct Entity, Value) on Entity, Value` |
| rare across the estate | `summarize Devices = dcount(DeviceName) by Thing \| where Devices <= N` |

## Self-check

1. Why does `make-series` need `default = 0`?
2. Why combine an anomaly score with a minimum count?
3. Why didn't the per-account failure hunt find the spray?
4. How did the first-seen hunt find mira when K2's hunt couldn't?
5. Why is "new on this device" weaker on its own than "new on this device and rare everywhere"?

:::answer
1. Hours with no events would otherwise be missing from the series, and the quiet hours are exactly what tells the function what "usual" is.
2. The score says how unusual an hour is compared with its usual level; the count says whether it's big enough to matter. Two failures at 03:00 can be very unusual and still not worth anyone's time.
3. Each sprayed account failed once, which is normal for any account. The spray is only unusual from the attacker's side: many accounts from one address.
4. It compares each account with its own history from its first sign-in, after a 3-day learning period. K2 used a fixed first week as the baseline, and mira's Brazilian sign-in was inside it, so it was learned as normal.
5. Devices start using ordinary programs all the time, so "new" alone is noisy. An attacker's tools are usually rare across the estate as well, and requiring both removes the ordinary programs.
:::
