---
title: "K3: A server break-in"
group: "Part 3: Endpoints and servers"
summary: Investigate a remote-desktop break-in on a Windows server using the Security event log - failed and successful logons and logon types, the attacker's commands from process-creation events, a new administrator, a scheduled task, a cleared log - and build the timeline with union.
---
## What you'll investigate

Monday morning, the database team says `SRV-DB01` "feels slow" and there's a scheduled task called **Windows Update Helper** that nobody remembers creating. You have the server's Security event log in Sentinel. In this module you'll find out who got in, how, what they did in the four minutes they were there, and what they left behind.

The project, **k3-a-server-break-in**, is five queries ending in a single timeline of the attack.

## What you'll learn

- the Windows Security event IDs that matter for intrusions: 4624, 4625, 4688, 4720, 4732, 4698 and 1102
- logon types: 3 (network) and 10 (remote desktop)
- joining failures to the success that followed, on two columns
- reading an attacker's commands from process-creation events
- `split()` and `coalesce()` to tidy event details
- building one timeline from several kinds of event with `union`

## Step 1: what does normal look like?

Before chasing the task, get a feel for the server's logons. Successes and failures by logon type and source:

```kql
SecurityEvent
| where Computer == "SRV-DB01.corp.example.org" and EventID in (4624, 4625)
| summarize Events = count() by EventID, LogonType, IpAddress
| sort by Events desc, IpAddress asc
```

```text
EventID | LogonType | IpAddress   | Events
--------+-----------+-------------+-------
   4625 |        10 | 203.0.113.9 |    146
   4624 |         3 | 10.10.10.5  |     89
   4625 |         3 | 203.0.113.9 |     74
   4624 |         3 | 10.10.20.30 |     27
   4624 |         3 | 10.10.20.31 |     27
   4624 |         3 | 10.10.20.32 |     25
   4624 |        10 | 10.10.20.32 |     14
   4624 |        10 | 10.10.20.30 |     10
   4624 |        10 | 10.10.20.31 |      6
   4625 |         3 | 10.10.20.32 |      3
   4625 |         3 | 10.10.20.30 |      2
   4625 |         3 | 10.10.10.5  |      1
   4625 |         3 | 10.10.20.31 |      1
   4624 |        10 | 203.0.113.9 |      1
(14 rows)
```

Normal is: admins (`10.10.20.30` to `.32`) and the service accounts' host (`10.10.10.5`), on the internal network, with a few failures. One external address, **`203.0.113.9`**, has hundreds of failures, both network (3) and remote desktop (10) logons, and one success.

| LogonType | Means |
|---|---|
| 2 | at the keyboard |
| 3 | over the network (file shares, many tools; and the first step of an RDP connection with Network Level Authentication) |
| 5 | a service starting |
| 10 | remote desktop |

A remote-desktop logon from an internet address means **RDP is exposed to the internet**. That's the root cause, and it'll be the first fix.

## Step 2: the brute force

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count(), Accounts = dcount(TargetUserName), Names = make_set(TargetUserName, 10),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, IpAddress
| where Failures >= 20
| project Computer, IpAddress, Failures, Accounts, First, Last, Names
```

```text
Computer                  | IpAddress   | Failures | Accounts | First                | Last                 | Names
--------------------------+-------------+----------+----------+----------------------+----------------------+-------------------------------------------------------------------------------
SRV-DB01.corp.example.org | 203.0.113.9 |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z | ["administrator","admin","backupadmin","sql","user","test","scanner","backup"]
(1 row)
```

220 tries in about fourteen minutes, cycling through eight account names that exist on half the servers in the world: `administrator`, `admin`, `backup`, `sql`. One of them, `backupadmin`, is real.

## Step 3: the way in

Join the noisy source to any **successful** logon from it on the same server. The join is on two columns, because the same address could fail on one server and succeed on another:

```kql
let Attackers = SecurityEvent
    | where EventID == 4625
    | summarize Failures = count(), LastFailure = max(TimeGenerated) by Computer, IpAddress
    | where Failures >= 20;
SecurityEvent
| where EventID == 4624
| join kind=inner (Attackers) on Computer, IpAddress
| where TimeGenerated > LastFailure - 1h
| project TimeGenerated, Computer, Account, LogonType, IpAddress, Failures, LastFailure
```

```text
TimeGenerated        | Computer                  | Account          | LogonType | IpAddress   | Failures | LastFailure
---------------------+---------------------------+------------------+-----------+-------------+----------+---------------------
2026-12-12T01:17:38Z | SRV-DB01.corp.example.org | CORP\backupadmin |        10 | 203.0.113.9 |      220 | 2026-12-12T01:17:27Z
(1 row)
```

Eleven seconds after the last failure, `CORP\backupadmin` logged on over remote desktop from the attacker's address. The password was guessable, and the account could log on remotely. Two more fixes.

## Step 4: what did they run?

Event 4688 records every new process with its command line (when command-line auditing is turned on, which it should be). Everything `backupadmin` started after the logon:

```kql
let host = "SRV-DB01.corp.example.org";
let logon = datetime(2026-12-12 01:17:38);
SecurityEvent
| where Computer == host and EventID == 4688
| where TimeGenerated between (logon .. logon + 2h) and SubjectUserName == "backupadmin"
| project TimeGenerated, ParentProcessName = tostring(split(ParentProcessName, "\\")[-1]), CommandLine
| sort by TimeGenerated asc
```

```text
TimeGenerated        | ParentProcessName | CommandLine
---------------------+-------------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:18:18Z | explorer.exe      | cmd.exe
2026-12-12T01:18:53Z | cmd.exe           | whoami /all
2026-12-12T01:19:14Z | cmd.exe           | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:48Z | cmd.exe           | net localgroup administrators svc-backup2 /add
2026-12-12T01:20:48Z | cmd.exe           | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | cmd.exe           | wevtutil cl Security
(6 rows)
```

`split(path, "\\")[-1]` takes the last part of a Windows path: the file name. Read the commands as a story:

| Command | Attacker's goal | ATT&CK |
|---|---|---|
| `whoami /all` | who am I, which groups and privileges? | T1033 |
| `net user svc-backup2 ... /add` | a new account of their own | T1136.001 |
| `net localgroup administrators svc-backup2 /add` | make it an administrator | T1098 |
| `schtasks /create ... /ru SYSTEM` | run their program as SYSTEM at every logon | T1053.005 |
| `wevtutil cl Security` | wipe the server's Security log | T1070.001 |

Notice the new account's password, `Winter2026!`, sitting in the command line. Anything typed on a command line ends up in the logs, which helps defenders here and hurts them when admins do it.

## Step 5: what changed?

The same story from the other side: the events Windows writes when accounts, groups and tasks change. Check every server, not just this one:

```kql
SecurityEvent
| where EventID in (4720, 4732, 4698, 1102)
| project TimeGenerated, Computer, EventID, Event = tostring(split(Activity, " - ")[1]), By = SubjectUserName,
          Detail = coalesce(MemberName, TargetAccount, TaskName)
| sort by TimeGenerated asc
```

```text
TimeGenerated        | Computer                  | EventID | Event                                                 | By          | Detail
---------------------+---------------------------+---------+-------------------------------------------------------+-------------+-----------------------
2026-12-12T01:19:15Z | SRV-DB01.corp.example.org |    4720 | A user account was created.                           | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:19:49Z | SRV-DB01.corp.example.org |    4732 | A member was added to a security-enabled local group. | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:20:49Z | SRV-DB01.corp.example.org |    4698 | A scheduled task was created.                         | backupadmin | \Windows Update Helper
2026-12-12T01:21:59Z | SRV-DB01.corp.example.org |    1102 | The audit log was cleared.                            | backupadmin |
(4 rows)
```

Each event keeps its detail in a different column, so `coalesce()` picks the first one that isn't empty. Nothing happened on the other servers.

The cleared log is the attacker trying to hide, and it failed: Sentinel had already collected the events, so clearing the server's own log removed nothing from your query. The 1102 event is written after the log is cleared, which is why it survives on the server too.

## Step 6: the timeline

Put it all in one list. Each part of the `union` filters its own events and projects them into the same three columns. The 220 failures become one summary row, so they don't bury everything else:

```kql
let host = "SRV-DB01.corp.example.org";
let attacker = "203.0.113.9";
let start = datetime(2026-12-12 01:00);
let stop = datetime(2026-12-12 02:00);
let Events = SecurityEvent | where Computer == host and TimeGenerated between (start .. stop);
union
    (Events | where EventID == 4625 and IpAddress == attacker
        | summarize Time = min(TimeGenerated), N = count(), Last = max(TimeGenerated)
        | project Time, Step = "brute force", Detail = strcat(N, " failed logons until ", format_datetime(Last, "HH:mm:ss"))),
    (Events | where EventID == 4624 and IpAddress == attacker
        | project Time = TimeGenerated, Step = "logon", Detail = strcat(Account, " by remote desktop")),
    (Events | where EventID == 4688 and SubjectUserName == "backupadmin"
        | project Time = TimeGenerated, Step = "command", Detail = CommandLine),
    (Events | where EventID in (4720, 4732, 4698, 1102)
        | project Time = TimeGenerated, Step = "change", Detail = strcat(tostring(split(Activity, " - ")[1]), " ", coalesce(MemberName, TargetAccount, TaskName)))
| sort by Time asc, Step desc
```

```text
Time                 | Step        | Detail
---------------------+-------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:03:05Z | brute force | 220 failed logons until 01:17:27
2026-12-12T01:17:38Z | logon       | CORP\backupadmin by remote desktop
2026-12-12T01:18:18Z | command     | cmd.exe
2026-12-12T01:18:53Z | command     | whoami /all
2026-12-12T01:19:14Z | command     | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:15Z | change      | A user account was created. SRV-DB01\svc-backup2
2026-12-12T01:19:48Z | command     | net localgroup administrators svc-backup2 /add
2026-12-12T01:19:49Z | change      | A member was added to a security-enabled local group. SRV-DB01\svc-backup2
2026-12-12T01:20:48Z | command     | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:20:49Z | change      | A scheduled task was created. \Windows Update Helper
2026-12-12T01:21:58Z | command     | wevtutil cl Security
2026-12-12T01:21:59Z | change      | The audit log was cleared.
(12 rows)
```

From first guess to cleared log: under 19 minutes, four of them inside the server. The `let Events = ...` at the top means the server and time filters are written once and shared by every part.

What's still unknown: what `C:\ProgramData\updhelp.exe` is, and whether it ran. The task runs at logon as SYSTEM, so the next admin to log on would have started it. That's for the endpoint team (and Defender's process events, if the server has Defender for Endpoint). Meanwhile, the response: disable `svc-backup2` and `backupadmin`, delete the task and quarantine the file, take RDP off the internet (use a VPN or Azure Bastion), and give admin accounts long unique passwords and MFA.

## Practice

**1.** Did `203.0.113.9` try any other server?

:::solution
```kql
SecurityEvent
| where IpAddress == "203.0.113.9"
| summarize Events = count() by Computer, EventID
```

```text
Computer                  | EventID | Events
--------------------------+---------+-------
SRV-DB01.corp.example.org |    4625 |    220
SRV-DB01.corp.example.org |    4624 |      1
(2 rows)
```

Only `SRV-DB01`. (A real scanner would usually hit everything that answers on port 3389.)
:::

**2.** Count the failures per minute during the attack. What's the highest rate?

:::solution
```kql
SecurityEvent
| where EventID == 4625 and IpAddress == "203.0.113.9"
| summarize Failures = count() by Minute = bin(TimeGenerated, 1m)
| summarize Minutes = count(), Highest = max(Failures), Average = round(avg(Failures), 1)
```

```text
Minutes | Highest | Average
--------+---------+--------
     15 |      18 |    14.7
(1 row)
```
:::

**3.** Which accounts have **ever** logged on to any server by remote desktop (`LogonType == 10`)? Is `backupadmin` one you'd expect?

:::solution
```kql
SecurityEvent
| where EventID == 4624 and LogonType == 10
| summarize Logons = count(), Servers = make_set(Computer), From = make_set(IpAddress) by Account
| sort by Logons desc
```

```text
Account          | Logons | Servers                                                                                 | From
-----------------+--------+-----------------------------------------------------------------------------------------+----------------
CORP\sam         |     38 | ["SRV-DB01.corp.example.org","SRV-DC01.corp.example.org","SRV-FILE01.corp.example.org"] | ["10.10.20.32"]
CORP\omar        |     32 | ["SRV-DC01.corp.example.org","SRV-DB01.corp.example.org","SRV-FILE01.corp.example.org"] | ["10.10.20.31"]
CORP\ana         |     26 | ["SRV-DB01.corp.example.org","SRV-DC01.corp.example.org","SRV-FILE01.corp.example.org"] | ["10.10.20.30"]
CORP\backupadmin |      1 | ["SRV-DB01.corp.example.org"]                                                           | ["203.0.113.9"]
(4 rows)
```

The three admins log on from their own workstations. `backupadmin` has one remote-desktop logon, ever, from the internet.
:::

**4.** Write a detection for "a local account was created and added to the Administrators group within ten minutes". Use `join` on the account name. (Hint: the new account's name is in `TargetAccount` for 4720 and in `MemberName` for 4732.)

:::solution
```kql
let Created = SecurityEvent | where EventID == 4720 | project Computer, NewAccount = TargetAccount, CreatedAt = TimeGenerated, By = SubjectUserName;
let Promoted = SecurityEvent | where EventID == 4732 and TargetAccount has "Administrators" | project Computer, NewAccount = MemberName, PromotedAt = TimeGenerated;
Created
| join kind=inner (Promoted) on Computer, NewAccount
| where PromotedAt between (CreatedAt .. CreatedAt + 10m)
| project Computer, NewAccount, By, CreatedAt, PromotedAt
```

```text
Computer                  | NewAccount           | By          | CreatedAt            | PromotedAt
--------------------------+----------------------+-------------+----------------------+---------------------
SRV-DB01.corp.example.org | SRV-DB01\svc-backup2 | backupadmin | 2026-12-12T01:19:15Z | 2026-12-12T01:19:49Z
(1 row)
```
:::

## Project solution

> [!PROJECT]
> **k3-a-server-break-in**: the investigation as five queries, with `expected.txt` and `check.sh`.

```text
k3-a-server-break-in/
├── check.sh
├── expected.txt
└── hunts/
    ├── 01-failed-logons-by-source.kql
    ├── 02-success-after-failures.kql
    ├── 03-what-they-ran.kql
    ├── 04-persistence-and-cover-up.kql
    └── 05-timeline.kql
```

```kql
// Failed Windows logons (4625) per server and source, with the account names tried
SecurityEvent
| where EventID == 4625
| summarize Failures = count(), Accounts = dcount(TargetUserName), Names = make_set(TargetUserName, 10),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by Computer, IpAddress
| where Failures >= 20
| project Computer, IpAddress, Failures, Accounts, First, Last, Names
```

```text
Computer                  | IpAddress   | Failures | Accounts | First                | Last                 | Names
--------------------------+-------------+----------+----------+----------------------+----------------------+-------------------------------------------------------------------------------
SRV-DB01.corp.example.org | 203.0.113.9 |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z | ["administrator","admin","backupadmin","sql","user","test","scanner","backup"]
(1 row)
```

```kql
// A successful logon from an address that failed many times first
let Attackers = SecurityEvent
    | where EventID == 4625
    | summarize Failures = count(), LastFailure = max(TimeGenerated) by Computer, IpAddress
    | where Failures >= 20;
SecurityEvent
| where EventID == 4624
| join kind=inner (Attackers) on Computer, IpAddress
| where TimeGenerated > LastFailure - 1h
| project TimeGenerated, Computer, Account, LogonType, IpAddress, Failures, LastFailure
```

```text
TimeGenerated        | Computer                  | Account          | LogonType | IpAddress   | Failures | LastFailure
---------------------+---------------------------+------------------+-----------+-------------+----------+---------------------
2026-12-12T01:17:38Z | SRV-DB01.corp.example.org | CORP\backupadmin |        10 | 203.0.113.9 |      220 | 2026-12-12T01:17:27Z
(1 row)
```

```kql
// Processes started by the account after the suspicious logon
let host = "SRV-DB01.corp.example.org";
let logon = datetime(2026-12-12 01:17:38);
SecurityEvent
| where Computer == host and EventID == 4688
| where TimeGenerated between (logon .. logon + 2h) and SubjectUserName == "backupadmin"
| project TimeGenerated, ParentProcessName = tostring(split(ParentProcessName, "\\")[-1]), CommandLine
| sort by TimeGenerated asc
```

```text
TimeGenerated        | ParentProcessName | CommandLine
---------------------+-------------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:18:18Z | explorer.exe      | cmd.exe
2026-12-12T01:18:53Z | cmd.exe           | whoami /all
2026-12-12T01:19:14Z | cmd.exe           | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:48Z | cmd.exe           | net localgroup administrators svc-backup2 /add
2026-12-12T01:20:48Z | cmd.exe           | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | cmd.exe           | wevtutil cl Security
(6 rows)
```

```kql
// New accounts, new admins, scheduled tasks and cleared logs, on any server
SecurityEvent
| where EventID in (4720, 4732, 4698, 1102)
| project TimeGenerated, Computer, EventID, Event = tostring(split(Activity, " - ")[1]), By = SubjectUserName,
          Detail = coalesce(MemberName, TargetAccount, TaskName)
| sort by TimeGenerated asc
```

```text
TimeGenerated        | Computer                  | EventID | Event                                                 | By          | Detail
---------------------+---------------------------+---------+-------------------------------------------------------+-------------+-----------------------
2026-12-12T01:19:15Z | SRV-DB01.corp.example.org |    4720 | A user account was created.                           | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:19:49Z | SRV-DB01.corp.example.org |    4732 | A member was added to a security-enabled local group. | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:20:49Z | SRV-DB01.corp.example.org |    4698 | A scheduled task was created.                         | backupadmin | \Windows Update Helper
2026-12-12T01:21:59Z | SRV-DB01.corp.example.org |    1102 | The audit log was cleared.                            | backupadmin |
(4 rows)
```

```kql
// The whole break-in as one timeline
let host = "SRV-DB01.corp.example.org";
let attacker = "203.0.113.9";
let start = datetime(2026-12-12 01:00);
let stop = datetime(2026-12-12 02:00);
let Events = SecurityEvent | where Computer == host and TimeGenerated between (start .. stop);
union
    (Events | where EventID == 4625 and IpAddress == attacker
        | summarize Time = min(TimeGenerated), N = count(), Last = max(TimeGenerated)
        | project Time, Step = "brute force", Detail = strcat(N, " failed logons until ", format_datetime(Last, "HH:mm:ss"))),
    (Events | where EventID == 4624 and IpAddress == attacker
        | project Time = TimeGenerated, Step = "logon", Detail = strcat(Account, " by remote desktop")),
    (Events | where EventID == 4688 and SubjectUserName == "backupadmin"
        | project Time = TimeGenerated, Step = "command", Detail = CommandLine),
    (Events | where EventID in (4720, 4732, 4698, 1102)
        | project Time = TimeGenerated, Step = "change", Detail = strcat(tostring(split(Activity, " - ")[1]), " ", coalesce(MemberName, TargetAccount, TaskName)))
| sort by Time asc, Step desc
```

```text
Time                 | Step        | Detail
---------------------+-------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:03:05Z | brute force | 220 failed logons until 01:17:27
2026-12-12T01:17:38Z | logon       | CORP\backupadmin by remote desktop
2026-12-12T01:18:18Z | command     | cmd.exe
2026-12-12T01:18:53Z | command     | whoami /all
2026-12-12T01:19:14Z | command     | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:15Z | change      | A user account was created. SRV-DB01\svc-backup2
2026-12-12T01:19:48Z | command     | net localgroup administrators svc-backup2 /add
2026-12-12T01:19:49Z | change      | A member was added to a security-enabled local group. SRV-DB01\svc-backup2
2026-12-12T01:20:48Z | command     | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:20:49Z | change      | A scheduled task was created. \Windows Update Helper
2026-12-12T01:21:58Z | command     | wevtutil cl Security
2026-12-12T01:21:59Z | change      | The audit log was cleared.
(12 rows)
```

`expected.txt`:

```text
== 01-failed-logons-by-source.kql ==
Computer                  | IpAddress   | Failures | Accounts | First                | Last                 | Names
--------------------------+-------------+----------+----------+----------------------+----------------------+-------------------------------------------------------------------------------
SRV-DB01.corp.example.org | 203.0.113.9 |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z | ["administrator","admin","backupadmin","sql","user","test","scanner","backup"]
(1 row)

== 02-success-after-failures.kql ==
TimeGenerated        | Computer                  | Account          | LogonType | IpAddress   | Failures | LastFailure
---------------------+---------------------------+------------------+-----------+-------------+----------+---------------------
2026-12-12T01:17:38Z | SRV-DB01.corp.example.org | CORP\backupadmin |        10 | 203.0.113.9 |      220 | 2026-12-12T01:17:27Z
(1 row)

== 03-what-they-ran.kql ==
TimeGenerated        | ParentProcessName | CommandLine
---------------------+-------------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:18:18Z | explorer.exe      | cmd.exe
2026-12-12T01:18:53Z | cmd.exe           | whoami /all
2026-12-12T01:19:14Z | cmd.exe           | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:48Z | cmd.exe           | net localgroup administrators svc-backup2 /add
2026-12-12T01:20:48Z | cmd.exe           | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | cmd.exe           | wevtutil cl Security
(6 rows)

== 04-persistence-and-cover-up.kql ==
TimeGenerated        | Computer                  | EventID | Event                                                 | By          | Detail
---------------------+---------------------------+---------+-------------------------------------------------------+-------------+-----------------------
2026-12-12T01:19:15Z | SRV-DB01.corp.example.org |    4720 | A user account was created.                           | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:19:49Z | SRV-DB01.corp.example.org |    4732 | A member was added to a security-enabled local group. | backupadmin | SRV-DB01\svc-backup2
2026-12-12T01:20:49Z | SRV-DB01.corp.example.org |    4698 | A scheduled task was created.                         | backupadmin | \Windows Update Helper
2026-12-12T01:21:59Z | SRV-DB01.corp.example.org |    1102 | The audit log was cleared.                            | backupadmin |
(4 rows)

== 05-timeline.kql ==
Time                 | Step        | Detail
---------------------+-------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:03:05Z | brute force | 220 failed logons until 01:17:27
2026-12-12T01:17:38Z | logon       | CORP\backupadmin by remote desktop
2026-12-12T01:18:18Z | command     | cmd.exe
2026-12-12T01:18:53Z | command     | whoami /all
2026-12-12T01:19:14Z | command     | net user svc-backup2 Winter2026! /add
2026-12-12T01:19:15Z | change      | A user account was created. SRV-DB01\svc-backup2
2026-12-12T01:19:48Z | command     | net localgroup administrators svc-backup2 /add
2026-12-12T01:19:49Z | change      | A member was added to a security-enabled local group. SRV-DB01\svc-backup2
2026-12-12T01:20:48Z | command     | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:20:49Z | change      | A scheduled task was created. \Windows Update Helper
2026-12-12T01:21:58Z | command     | wevtutil cl Security
2026-12-12T01:21:59Z | change      | The audit log was cleared.
(12 rows)
```

> [!CHALLENGE]
> `03-what-they-ran.kql` has the logon time typed in by hand. Rewrite it so it finds the logon itself: use `toscalar()` to get the time of the first successful logon from `203.0.113.9`, and the account from the same row. Then the query works for the next break-in with only the IP changed.

## Quick reference

| Event ID | Means | Useful columns |
|---|---|---|
| 4624 / 4625 | logon succeeded / failed | `Account`, `TargetUserName`, `LogonType`, `IpAddress` |
| 4688 | process created | `NewProcessName`, `CommandLine`, `ParentProcessName`, `SubjectUserName` |
| 4720 | user account created | `TargetAccount` |
| 4732 | member added to a local group | `MemberName`, `TargetAccount` (the group) |
| 4698 | scheduled task created | `TaskName` |
| 1102 | Security log cleared | `Account` |

| Task | KQL |
|---|---|
| file name from a Windows path | `tostring(split(Path, "\\")[-1])` |
| first non-empty of several columns | `coalesce(A, B, C)` |
| join on two columns | `join kind=inner (T) on Computer, IpAddress` |
| one row for a noisy step | `summarize Time = min(TimeGenerated), N = count()` inside the `union` |

## Self-check

1. What does a logon type 10 from an internet address tell you about the server?
2. Why does the success-after-failures join use both `Computer` and `IpAddress`?
3. The attacker cleared the Security log. Why could you still see everything?
4. Why is the new account's password in the logs, and what does that mean for admins?
5. Name three fixes that would have stopped this attack.

:::answer
1. Remote desktop is reachable from the internet.
2. An address could fail on one server and succeed on another; joining on both makes sure the success is on the server that was attacked.
3. Sentinel copies events as they happen, so the events were already in the workspace. Clearing the server's local log doesn't touch them.
4. Process-creation events (4688) record the full command line, including anything typed into it. Admins should never put passwords on a command line.
5. Any of: don't expose RDP to the internet (VPN, Bastion), require MFA for admin logons, use long unique passwords, lock out after repeated failures, don't allow remote logon for accounts that don't need it.
:::
