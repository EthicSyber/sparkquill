---
title: Joins, lookup and union
group: Querying
summary: Combine tables - join and its kinds (inner, leftouter, leftanti, leftsemi and the innerunique default that surprises everyone), joining on different column names, time-window joins, lookup for small reference tables, and union to stack tables.
---
Hunting often means connecting two sources: a failed-logon burst and the success that followed it, a process and the connection it made, a sign-in and a list of known-bad IPs. `join` matches rows from two tables on a shared value; `union` stacks tables on top of each other.

## join

```kql
let Spray = SigninLogs
    | where ResultType == "50126"
    | summarize Failures = count(), Users = dcount(UserPrincipalName) by IPAddress
    | where Users >= 10;
Spray
| join kind=inner (
    SigninLogs
    | where ResultType == "0"
    | project IPAddress, UserPrincipalName, SuccessTime = TimeGenerated
  ) on IPAddress
| summarize Successes = count(), FirstSuccess = min(SuccessTime) by IPAddress, UserPrincipalName, Failures, Users
```

```text
IPAddress    | UserPrincipalName | Failures | Users | Successes | FirstSuccess
-------------+-------------------+----------+-------+-----------+---------------------
203.0.113.45 | kai@example.org   |       23 |    23 |         5 | 2026-12-09T03:22:52Z
(1 row)
```

The table before `join` is the **left** side; the one in brackets is the **right** side. `on IPAddress` matches rows where the two `IPAddress` values are equal. The result has the columns of both sides; when a name is on both, the right one gets a `1` added (`IPAddress1`).

## The kinds of join

| kind= | Returns |
|---|---|
| `innerunique` (the default) | like inner, but **only one left row per key** is used |
| `inner` | every matching pair of rows |
| `leftouter` | every left row, with right columns filled where there's a match, empty where not |
| `rightouter`, `fullouter` | the same, keeping every right row, or every row of both |
| `leftanti` | left rows that have **no** match on the right |
| `rightanti` | right rows that have no match on the left |
| `leftsemi` | left rows that **have** a match (left columns only) |
| `rightsemi` | right rows that have a match (right columns only) |

### The innerunique trap

Without `kind=`, a join removes duplicate keys on the left side first, keeping one row per key chosen arbitrarily. That's fast and often fine for lookups, but it silently loses rows when the left side has repeated keys:

```kql
let Left = datatable(IP: string, Event: string) ["203.0.113.9", "failed", "203.0.113.9", "succeeded"];
let Right = datatable(IP: string, Owner: string) ["203.0.113.9", "unknown host"];
Left
| join (Right) on IP
```

```text
IP          | Event  | IP1         | Owner
------------+--------+-------------+-------------
203.0.113.9 | failed | 203.0.113.9 | unknown host
(1 row)
```

```kql
let Left = datatable(IP: string, Event: string) ["203.0.113.9", "failed", "203.0.113.9", "succeeded"];
let Right = datatable(IP: string, Owner: string) ["203.0.113.9", "unknown host"];
Left
| join kind=inner (Right) on IP
```

```text
IP          | Event     | IP1         | Owner
------------+-----------+-------------+-------------
203.0.113.9 | failed    | 203.0.113.9 | unknown host
203.0.113.9 | succeeded | 203.0.113.9 | unknown host
(2 rows)
```

**Always write `kind=`**, so you and the next reader know which join you meant.

## leftanti: "never seen before"

Anti-joins answer "what's new?": rows on the left with nothing matching on the right. For example, accounts that logged on with remote desktop in the second week but never in the first:

```kql
let Before = SecurityEvent
    | where TimeGenerated < datetime(2026-12-08) and EventID == 4624 and LogonType == 10
    | distinct Account;
SecurityEvent
| where TimeGenerated >= datetime(2026-12-08) and EventID == 4624 and LogonType == 10
| distinct Account, Computer
| join kind=leftanti (Before) on Account
```

```text
Account          | Computer
-----------------+--------------------------
CORP\backupadmin | SRV-DB01.corp.example.org
(1 row)
```

## Different column names

When the shared value has a different name on each side, use `$left` and `$right`:

```kql
DeviceProcessEvents
| where FileName =~ "powershell.exe" and ProcessCommandLine has "-enc"
| project DeviceName, PsTime = Timestamp
| join kind=inner (
    DeviceNetworkEvents
    | where InitiatingProcessFileName =~ "powershell.exe"
    | project Device = DeviceName, NetTime = Timestamp, RemoteIP, RemoteUrl
  ) on $left.DeviceName == $right.Device
| where NetTime between (PsTime .. PsTime + 1m)
| project PsTime, NetTime, DeviceName, RemoteIP, RemoteUrl
```

```text
PsTime               | NetTime              | DeviceName             | RemoteIP      | RemoteUrl
---------------------+----------------------+------------------------+---------------+-----------------------
2026-12-10T14:21:26Z | 2026-12-10T14:21:28Z | ws-07.corp.example.org | 198.51.100.77 | cdn-update.example.net
(1 row)
```

Joins only match on equality. To match "within a minute", join on the device (or the user, or the IP), then filter on the time difference, as above. Joining on a time bucket (`bin(Timestamp, 1m)`) is faster on big tables but misses pairs that fall either side of a bucket edge.

## lookup: add columns from a small table

`lookup` is a join made for enriching a big table with a small reference table, such as a list of known IPs. It's a `leftouter` join by default, never loses left rows, and is optimised for a small right side:

```kql
let KnownIPs = datatable(IPAddress: string, Label: string) [
    "198.51.100.10", "London office",
    "198.51.100.20", "Seattle office",
    "198.51.100.30", "Berlin office"
];
SigninLogs
| where ResultType == "0"
| summarize Signins = count() by IPAddress
| lookup kind=leftouter KnownIPs on IPAddress
| extend Label = iff(isempty(Label), "not an office", Label)
| summarize Signins = sum(Signins), IPs = dcount(IPAddress) by Label
| sort by Signins desc
```

```text
Label          | Signins | IPs
---------------+---------+----
not an office  |     483 |  26
London office  |     284 |   1
Berlin office  |     280 |   1
Seattle office |     260 |   1
(4 rows)
```

## union: stack tables

`union` puts the rows of several tables into one result. Columns with the same name and type line up; the rest are empty for rows that don't have them. With plain table names, `union withsource = Table SigninLogs, Syslog` adds a column naming the table each row came from (the [sample data](/kql-reference/sample-data) page uses it to count rows). With subqueries, label the rows yourself:

```kql
union
    (SecurityEvent | where EventID == 1102 | project Time = TimeGenerated, Host = Computer, What = "audit log cleared"),
    (DeviceRegistryEvents | where RegistryValueName == "OneDriveSync" | project Time = Timestamp, Host = DeviceName, What = "Run key set"),
    (Syslog | where ProcessName == "sudo" | project Time = TimeGenerated, Host = Computer, What = SyslogMessage)
| sort by Time asc
```

```text
Time                 | Host                      | What
---------------------+---------------------------+-------------------------------------------------------------------------------------
2026-12-10T14:22:37Z | ws-07.corp.example.org    | Run key set
2026-12-12T01:21:59Z | SRV-DB01.corp.example.org | audit log cleared
2026-12-13T02:18:39Z | web-01                    | deploy : TTY=pts/0 ; PWD=/home/deploy ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
(3 rows)
```

Projecting the same column names in each part, as here, is the way to build an incident timeline from many sources. See [how to build an incident timeline](/kql-reference/how-to-build-an-incident-timeline).

## Making joins fast

- **Filter both sides first.** A join's cost depends on how many rows reach it.
- **Put the smaller table on the left** for a normal join (or use `lookup` with the small table on the right).
- **Project only the columns you need** inside the brackets.
- On very big tables, a `summarize` that groups by the key can replace a self-join and is usually faster.
