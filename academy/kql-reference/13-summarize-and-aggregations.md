---
title: summarize and aggregations
group: Querying
summary: Group rows and compute one value per group - count, countif, dcount, sum, avg, min and max, make_set and make_list, arg_max and arg_min for the latest row, percentiles - grouping by time with bin, and filtering groups afterwards.
---
`summarize` turns many rows into a few. You name what to compute (the **aggregations**) and what to group by. It returns one row per group, with only the group columns and the computed ones.

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count(), Accounts = dcount(TargetUserName) by Computer
| sort by Failures desc
```

```text
Computer                    | Failures | Accounts
----------------------------+----------+---------
SRV-DB01.corp.example.org   |      227 |       12
SRV-FILE01.corp.example.org |       10 |        4
SRV-DC01.corp.example.org   |        7 |        4
(3 rows)
```

Without `by`, you get a single row for the whole table:

```kql
SigninLogs
| summarize Signins = count(), Users = dcount(UserPrincipalName), IPs = dcount(IPAddress), First = min(TimeGenerated), Last = max(TimeGenerated)
```

```text
Signins | Users | IPs | First                | Last
--------+-------+-----+----------------------+---------------------
   1469 |    25 |  30 | 2026-12-01T07:11:13Z | 2026-12-15T01:54:25Z
(1 row)
```

## The aggregation functions you'll use most

| Function | Gives |
|---|---|
| `count()` | number of rows |
| `countif(condition)` | number of rows where the condition is true |
| `dcount(Column)` | number of different values (an estimate; see below) |
| `dcountif(Column, condition)` | `dcount` of the rows where the condition is true |
| `sum(Column)`, `avg(Column)` | total and average |
| `min(Column)`, `max(Column)` | smallest and largest; work on datetimes too |
| `make_set(Column)` | an array of the different values (up to 1,048,576 by default) |
| `make_list(Column)` | an array of all the values, repeats included |
| `arg_max(Column, *)` | the whole row where `Column` is largest |
| `arg_min(Column, *)` | the whole row where `Column` is smallest |
| `take_any(Column)` | any one value from the group |
| `percentile(Column, 95)` | the 95th percentile |
| `stdev(Column)`, `variance(Column)` | how spread out the values are |

Name every aggregation. Unnamed ones get names like `count_`, `dcount_TargetUserName` and `max_TimeGenerated`.

## countif: several counts in one pass

`countif` lets one `summarize` answer several questions at once, which is how you build a "success versus failure" table:

```kql
SigninLogs
| summarize Total = count(),
            Failed = countif(ResultType != "0"),
            Locked = countif(ResultType == "50053")
    by IPAddress
| where Failed > 10
| sort by Failed desc
```

```text
IPAddress     | Total | Failed | Locked
--------------+-------+--------+-------
198.51.100.23 |    38 |     38 |      8
198.51.100.10 |   312 |     28 |      0
203.0.113.45  |    29 |     24 |      0
198.51.100.20 |   280 |     20 |      0
198.51.100.30 |   293 |     13 |      0
(5 rows)
```

The `where` after `summarize` filters **groups**, not rows: here it keeps only the IP addresses with more than ten failures.

## make_set: what were the values?

`make_set` collects the different values into an array, so one row can tell you "this IP tried these accounts":

```kql
SecurityEvent
| where EventID == 4625 and IpAddress == "203.0.113.9"
| summarize Failures = count(), Accounts = make_set(TargetUserName)
```

```text
Failures | Accounts
---------+-------------------------------------------------------------------------------
     220 | ["administrator","admin","backupadmin","sql","user","test","scanner","backup"]
(1 row)
```

Give a second argument to cap the size: `make_set(TargetUserName, 10)`. `array_length(Accounts)` tells you how many there are, and `array_sort_asc(Accounts)` sorts them.

## arg_max: the latest row per group

A very common question is "what's the most recent event for each user, host or IP?". `arg_max(TimeGenerated, *)` returns, for each group, the row with the latest time, with all its columns (`*`), or just the ones you list:

```kql
SigninLogs
| where ResultType == "0"
| summarize arg_max(TimeGenerated, IPAddress, AppDisplayName, Location) by UserPrincipalName
| sort by UserPrincipalName asc
| take 5
```

```text
UserPrincipalName | TimeGenerated        | IPAddress     | AppDisplayName               | Location
------------------+----------------------+---------------+------------------------------+---------
ana@example.org   | 2026-12-14T17:19:31Z | 192.0.2.10    | Office 365 Exchange Online   | GB
ben@example.org   | 2026-12-15T01:42:39Z | 192.0.2.13    | Office 365 SharePoint Online | US
chloe@example.org | 2026-12-14T11:12:15Z | 192.0.2.16    | Microsoft Teams              | DE
dev@example.org   | 2026-12-14T16:06:21Z | 192.0.2.19    | Office 365 SharePoint Online | GB
elif@example.org  | 2026-12-15T00:01:11Z | 198.51.100.20 | Office 365 Exchange Online   | US
(5 rows)
```

`arg_min` does the same for the earliest row.

## Group by time: bin

`bin(TimeGenerated, 1h)` rounds each time down to the start of its hour, so grouping by it counts events per hour. Any timespan works: `5m`, `1h`, `1d`.

```kql
SigninLogs
| where TimeGenerated between (datetime(2026-12-09 02:00) .. datetime(2026-12-09 06:00))
| summarize Signins = count(), Failed = countif(ResultType != "0") by Hour = bin(TimeGenerated, 1h)
| sort by Hour asc
```

```text
Hour                 | Signins | Failed
---------------------+---------+-------
2026-12-09T03:00:00Z |      25 |     24
2026-12-09T04:00:00Z |       4 |      0
(2 rows)
```

Hours with no rows at all don't appear: `summarize` only returns groups that exist. When you need every hour, zeros included, use `make-series` (see [time series](/kql-reference/time-series-and-anomalies)).

## dcount is an estimate

`dcount` uses a fast estimating algorithm (HyperLogLog). With the default settings the error is typically under 1%, which is plenty for "how many accounts did this IP try?". Add a second argument (0 to 4) for more accuracy at the cost of memory: `dcount(IPAddress, 4)`. If you need an exact answer, use `count_distinct(IPAddress)`, which is slower, or `summarize by IPAddress | count`.

## Group by several columns or by a computed value

You can group by as many columns as you like, and by expressions:

```kql
DeviceNetworkEvents
| summarize Connections = count() by Day = startofday(Timestamp), Process = InitiatingProcessFileName
| where Process == "rundll32.exe"
| sort by Day asc
```

```text
Day                  | Process      | Connections
---------------------+--------------+------------
2026-12-10T00:00:00Z | rundll32.exe |         115
2026-12-11T00:00:00Z | rundll32.exe |         289
2026-12-12T00:00:00Z | rundll32.exe |         108
(3 rows)
```

## Percentiles

`percentile()` and `percentiles()` describe a spread better than an average does, because a few huge values don't drag them around:

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count() by IpAddress
| summarize percentiles(Failures, 50, 90, 99), Max = max(Failures)
```

```text
percentile_Failures_50 | percentile_Failures_90 | percentile_Failures_99 | Max
-----------------------+------------------------+------------------------+----
                     6 |                    220 |                    220 | 220
(1 row)
```

## Summarize twice

The output of `summarize` is a normal table, so you can summarize it again. The query above counts failures per IP first, then describes those counts. Another example: "how many users have signed in from more than one country?"

```kql
SigninLogs
| where ResultType == "0"
| summarize Countries = dcount(Location) by UserPrincipalName
| summarize Users = count() by Countries
| sort by Countries asc
```

```text
Countries | Users
----------+------
        1 |    22
        2 |     2
(2 rows)
```
