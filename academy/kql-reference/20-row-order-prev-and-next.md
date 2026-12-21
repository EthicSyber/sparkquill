---
title: Row order, prev and next
group: Querying
summary: When rows have an order and when they don't, serialize, comparing a row with the one before it using prev and next, gaps between events, row_number and running totals with row_cumsum, and sessions.
---
Most KQL operators don't care about row order, and most results come back in no particular order. But some questions are about **sequence**: how long since the previous event, what happened next, is this the first time? For those, you sort the rows and then look at neighbours.

## Serialized rows

`prev()`, `next()`, `row_number()` and `row_cumsum()` need **serialized** rows: rows with a fixed order. `sort` (or `order`) produces them, and so does `serialize`, which freezes whatever order the rows are in. `where`, `project` and `extend` keep the order; `summarize` and `join` throw it away.

```kql
SecurityEvent
| where EventID == 4625
| extend Previous = prev(TimeGenerated)
```

```text
Semantic error: SEM0442: Function 'prev' cannot be invoked in current context. Details: the row set must be serialized.
```

## prev and next

`prev(Column)` is the value in the row before; `next(Column)` the row after. Give a number to look further: `prev(Column, 2)`. For the first row, `prev()` is empty.

Gaps between one process's network connections show whether it's talking on a timer, the classic sign of malware calling home:

```kql
DeviceNetworkEvents
| where DeviceName == "ws-07.corp.example.org" and InitiatingProcessFileName == "rundll32.exe"
| sort by Timestamp asc
| extend Gap = Timestamp - prev(Timestamp)
| project Timestamp, RemoteIP, Gap
| take 5
```

```text
Timestamp            | RemoteIP      | Gap
---------------------+---------------+---------
2026-12-10T14:22:17Z | 198.51.100.77 |
2026-12-10T14:27:29Z | 198.51.100.77 | 00:05:12
2026-12-10T14:32:58Z | 198.51.100.77 | 00:05:29
2026-12-10T14:37:52Z | 198.51.100.77 | 00:04:54
2026-12-10T14:42:51Z | 198.51.100.77 | 00:04:59
(5 rows)
```

Then summarize the gaps. A real person browsing gives gaps all over the place; a timer gives gaps that hardly vary:

```kql
DeviceNetworkEvents
| where InitiatingProcessFileName in ("rundll32.exe", "msedge.exe", "chrome.exe", "OUTLOOK.EXE")
| sort by DeviceName asc, InitiatingProcessFileName asc, Timestamp asc
| extend Gap = iff(DeviceName == prev(DeviceName) and InitiatingProcessFileName == prev(InitiatingProcessFileName), (Timestamp - prev(Timestamp)) / 1s, real(null))
| where isnotnull(Gap)
| summarize Connections = count(), AvgGapSec = round(avg(Gap)), StDevSec = round(stdev(Gap)) by DeviceName, InitiatingProcessFileName
| where Connections > 40
| sort by StDevSec asc, DeviceName asc
| take 4
```

```text
DeviceName             | InitiatingProcessFileName | Connections | AvgGapSec | StDevSec
-----------------------+---------------------------+-------------+-----------+---------
ws-07.corp.example.org | rundll32.exe              |         511 |       300 |       17
ws-06.corp.example.org | msedge.exe                |          49 |     23354 |    48706
ws-12.corp.example.org | msedge.exe                |          47 |     24542 |    49049
ws-07.corp.example.org | OUTLOOK.EXE               |          50 |     22875 |    49194
(4 rows)
```

Notice the `iff(... == prev(...))` test: when the rows for several devices are sorted together, the first row of each device must not be compared with the last row of the one before.

## row_number and row_cumsum

`row_number()` numbers the rows from 1. `row_number(1, DeviceName != prev(DeviceName))` starts again at 1 whenever the condition is true, which numbers the rows within each group. `row_cumsum()` keeps a running total:

```kql
SecurityEvent
| where EventID == 4625 and IpAddress == "203.0.113.9"
| summarize Failures = count() by Minute = bin(TimeGenerated, 1m)
| sort by Minute asc
| extend N = row_number(), Total = row_cumsum(Failures)
| take 5
```

```text
Minute               | Failures | N | Total
---------------------+----------+---+------
2026-12-12T01:03:00Z |       15 | 1 |    15
2026-12-12T01:04:00Z |       14 | 2 |    29
2026-12-12T01:05:00Z |       17 | 3 |    46
2026-12-12T01:06:00Z |       16 | 4 |    62
2026-12-12T01:07:00Z |       14 | 5 |    76
(5 rows)
```

## The first time something happens

"The first event per group" doesn't need row order at all; `arg_min()` does it in a `summarize` (see [summarize](/kql-reference/summarize-and-aggregations)). Reach for `prev()` when you need the relationship between neighbouring events, such as the time between them or a change of value.

## Sessions

`row_window_session()` groups events into sessions: a new session starts when the gap since the previous event is longer than a limit, or the session has gone on too long:

```kql
SigninLogs
| where UserPrincipalName == "kai@example.org" and TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10))
| sort by TimeGenerated asc
| extend Session = row_window_session(TimeGenerated, 8h, 30m)
| summarize Signins = count(), IPs = make_set(IPAddress) by Session
| sort by Session asc
```

```text
Session              | Signins | IPs
---------------------+---------+-------------------------------
2026-12-09T01:26:54Z |       2 | ["198.51.100.20","192.0.2.40"]
2026-12-09T03:22:52Z |       1 | ["203.0.113.45"]
2026-12-09T04:14:51Z |       4 | ["203.0.113.45"]
2026-12-09T16:54:38Z |       4 | ["198.51.100.20","192.0.2.40"]
2026-12-09T23:20:33Z |       1 | ["192.0.2.40"]
2026-12-09T23:51:42Z |       1 | ["192.0.2.40"]
(6 rows)
```

The two arguments are the longest a session may last (8 hours) and the longest gap inside one (30 minutes).

## scan: patterns across rows

For sequences like "a failure, then a success within ten minutes, from the same IP", the `scan` operator matches a pattern of steps across sorted rows. It's powerful but more involved; a `join` on the key with a time filter (see [joins](/kql-reference/joins-lookup-and-union)) is usually easier to read for two-step patterns.
