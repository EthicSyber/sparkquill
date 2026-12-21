---
title: Sorting, take, top and distinct
group: Querying
summary: sort and order (descending by default), sorting on several columns and nulls, take and limit (no order promised), top, top-nested, distinct, count and sample.
---
## sort (or order): descending by default

`sort by` and `order by` are the same operator. Unlike most languages, the **default is descending**: biggest numbers and newest times first. Say `asc` when you want the other way.

```kql
SigninLogs
| where IPAddress == "203.0.113.45"
| summarize Attempts = count() by ResultType
| sort by Attempts
```

```text
ResultType | Attempts
-----------+---------
50126      |       23
0          |        5
50057      |        1
(3 rows)
```

Sort on several columns by listing them, each with its own direction. The second one breaks ties in the first:

```kql
SigninLogs
| where ResultType == "50126"
| summarize Failures = count() by UserPrincipalName
| sort by Failures desc, UserPrincipalName asc
| take 5
```

```text
UserPrincipalName | Failures
------------------+---------
farah@example.org |       34
ana@example.org   |        7
tariq@example.org |        7
hana@example.org  |        5
jo@example.org    |        5
(5 rows)
```

Always add a tie-breaker when you're going to cut the list with `take`: without one, rows with equal values can come back in any order.

Nulls come last when sorting descending and first when sorting ascending; add `nulls first` or `nulls last` to choose.

## take and limit: any N rows

`take 10` (or `limit 10`, the same thing) returns ten rows, as soon as it finds them. It doesn't sort, so the rows you get aren't the first, the newest or anything else in particular. That's exactly what you want for a quick look at a table, and wrong for anything else.

```kql
Syslog
| take 2
| project TimeGenerated, ProcessName, SyslogMessage
```

```text
TimeGenerated        | ProcessName | SyslogMessage
---------------------+-------------+------------------------------------------------------------------------------------------------------------------------
2026-12-01T01:19:34Z | sshd        | Accepted publickey for omar from 192.0.2.52 port 50095 ssh2: ED25519 SHA256:NqZMhK1XDscP1B2y7DLlG2H5GUWStjnhkYal2bIjbgo
2026-12-01T03:23:43Z | sshd        | Accepted publickey for omar from 192.0.2.52 port 63685 ssh2: ED25519 SHA256:Ng2KlfAJDmAnNUqVD5Jjw7jsaTPiIT3eFE7TOM4CTDi
(2 rows)
```

## top: sort and take in one step

`top 5 by Column` gives the five rows with the highest values (descending by default, like `sort`). It's faster than `sort | take` on a big table because it never sorts the whole thing.

```kql
DeviceProcessEvents
| summarize Starts = count() by FileName
| top 5 by Starts
```

```text
FileName    | Starts
------------+-------
msedge.exe  |     85
OUTLOOK.EXE |     84
git.exe     |     80
svchost.exe |     77
WINWORD.EXE |     75
(5 rows)
```

Same caveat: if two rows tie at the cut, either can make it. Add a tie-breaker with `| sort` afterwards if the order matters.

## top-nested: the top within each group

`top-nested` answers questions like "for each server, which source IP failed to log on most, and how often?":

```kql
SecurityEvent
| where EventID == 4625
| top-nested 3 of Computer by Failures = count(),
  top-nested 1 of IpAddress by FromThisIp = count()
| sort by Failures desc
```

```text
Computer                    | Failures | IpAddress   | FromThisIp
----------------------------+----------+-------------+-----------
SRV-DB01.corp.example.org   |      227 | 203.0.113.9 |        220
SRV-FILE01.corp.example.org |       10 | 10.10.10.5  |          6
SRV-DC01.corp.example.org   |        7 | 10.10.20.30 |          3
(3 rows)
```

## distinct: unique values

`distinct` returns each different combination of the columns you name, once:

```kql
SecurityEvent
| where EventID == 4624 and LogonType == 10
| distinct Computer, Account
| sort by Computer asc, Account asc
```

```text
Computer                    | Account
----------------------------+-----------------
SRV-DB01.corp.example.org   | CORP\ana
SRV-DB01.corp.example.org   | CORP\backupadmin
SRV-DB01.corp.example.org   | CORP\omar
SRV-DB01.corp.example.org   | CORP\sam
SRV-DC01.corp.example.org   | CORP\ana
SRV-DC01.corp.example.org   | CORP\omar
SRV-DC01.corp.example.org   | CORP\sam
SRV-FILE01.corp.example.org | CORP\ana
SRV-FILE01.corp.example.org | CORP\omar
SRV-FILE01.corp.example.org | CORP\sam
(10 rows)
```

If you also want counts, use `summarize count() by ...` instead: it does the same grouping and tells you how many of each.

## count: how many rows

`count` (the operator, without brackets) returns a single row with the number of rows that reached it:

```kql
DeviceNetworkEvents
| where RemoteUrl endswith ".example.net"
| count
```

```text
Count
-----
 1125
(1 row)
```

## sample: random rows

`sample 3` returns three rows chosen at random, which is better than `take` when you want to see what typical rows look like. Because it's random, its result changes every time you run it.
