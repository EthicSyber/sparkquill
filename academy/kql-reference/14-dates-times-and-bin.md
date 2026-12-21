---
title: Dates, times and bin
group: Querying
summary: datetime and timespan values, UTC, ago and now, time windows with between, bin and startofday, parts of a date, differences between times, formatting, and converting to a local time zone.
---
Every log row has a time, and almost every hunting question is about time: when did it start, how long did it last, what happened just before? KQL has two time types:

- **`datetime`**: a point in time, always stored in **UTC**, to the tenth of a microsecond.
- **`timespan`**: a length of time.

## Writing times

```kql
print
    Fixed  = datetime(2026-12-09 03:10:00),
    DateOnly = datetime(2026-12-09),
    Iso    = datetime(2026-12-09T03:10:00Z),
    Later  = datetime(2026-12-09 03:10:00) + 90m,
    Length = 1d + 2h + 30m
```

```text
Fixed                | DateOnly             | Iso                  | Later                | Length
---------------------+----------------------+----------------------+----------------------+-----------
2026-12-09T03:10:00Z | 2026-12-09T00:00:00Z | 2026-12-09T03:10:00Z | 2026-12-09T04:40:00Z | 1.02:30:00
(1 row)
```

Timespan literals: `100ms`, `30s`, `5m`, `2h`, `7d`, or `time(1.02:30:00)` (one day, two hours, thirty minutes). There's no month or year literal, because months and years don't have a fixed length.

## Time windows

In live data, the usual first line of a query is "the last N hours or days":

```kql
SigninLogs
| where TimeGenerated > ago(1d)
| count
```

```text
Count
-----
    0
(1 row)
```

`ago(1d)` means `now() - 1d`. The sample data ends early on 15 December 2026, so that query finds nothing today. For fixed data, use a fixed window instead. `between` includes both ends:

```kql
SigninLogs
| where TimeGenerated between (datetime(2026-12-09 03:00) .. datetime(2026-12-09 04:00))
| summarize count() by ResultType
| sort by ResultType asc
```

```text
ResultType | count_
-----------+-------
0          |      1
50057      |      1
50126      |     23
(3 rows)
```

When the window ends exactly on a boundary, the end is included, so back-to-back windows can count a row twice. Use `>=` and `<` when you split time into pieces:

```kql
SigninLogs
| where TimeGenerated >= datetime(2026-12-09) and TimeGenerated < datetime(2026-12-10)
| count
```

```text
Count
-----
  160
(1 row)
```

## bin, startofday and friends: rounding

`bin(TimeGenerated, 1h)` rounds down to the hour. It's how you count things per hour, per day or per five minutes:

```kql
SecurityEvent
| where EventID == 4625 and Computer startswith "SRV-DB01"
| summarize Failures = count() by Bucket = bin(TimeGenerated, 5m)
| where Failures > 5
| sort by Bucket asc
```

```text
Bucket               | Failures
---------------------+---------
2026-12-12T01:00:00Z |       29
2026-12-12T01:05:00Z |       79
2026-12-12T01:10:00Z |       76
2026-12-12T01:15:00Z |       36
(4 rows)
```

Calendar versions, for when a "day" or "month" should follow the calendar: `startofday()`, `startofweek()` (Sunday), `startofmonth()`, `startofyear()`, and the matching `endofday()` and so on.

## Parts of a date

```kql
print t = datetime(2026-12-09 03:10:44)
| extend Hour = hourofday(t), Weekday = dayofweek(t), Month = monthofyear(t), Day = dayofmonth(t), Minute = datetime_part("minute", t)
```

```text
t                    | Hour | Weekday    | Month | Day | Minute
---------------------+------+------------+-------+-----+-------
2026-12-09T03:10:44Z |    3 | 3.00:00:00 |    12 |   9 |     10
(1 row)
```

`dayofweek()` returns a **timespan**: the number of days since Sunday, so Wednesday is `3.00:00:00`. Compare it with `3d`, or convert it to a number with `toint(dayofweek(t) / 1d)`.

Hour of the day is useful for "activity at odd hours":

```kql
SigninLogs
| where ResultType == "0"
| summarize Signins = count() by Hour = hourofday(TimeGenerated)
| where Hour < 5
| sort by Hour asc
```

```text
Hour | Signins
-----+--------
   0 |      41
   1 |      52
   3 |       1
   4 |       4
(4 rows)
```

Be careful what you call "odd": hours 0 and 1 in UTC are late afternoon in Seattle, where a third of this company works. The five at 03:00 and 04:00 are the ones worth a look. Convert to the user's own time zone (below) before you decide.

## Differences between times

Subtracting two datetimes gives a timespan. `datetime_diff()` gives a whole number of a unit you choose:

```kql
SecurityEvent
| where Computer startswith "SRV-DB01" and IpAddress == "203.0.113.9"
| summarize First = min(TimeGenerated), Last = max(TimeGenerated)
| extend Took = Last - First, Minutes = datetime_diff("minute", Last, First), Seconds = (Last - First) / 1s
```

```text
First                | Last                 | Took     | Minutes | Seconds
---------------------+----------------------+----------+---------+--------
2026-12-12T01:03:05Z | 2026-12-12T01:17:38Z | 00:14:33 |      14 |     873
(1 row)
```

Dividing a timespan by `1s`, `1m` or `1h` turns it into a plain number of seconds, minutes or hours, which you can compare, average or chart.

## Formatting

Times are shown as UTC in ISO 8601 form. To show them another way, use `format_datetime()`, and to turn a time into a string for joining with text, `tostring()`:

```kql
print t = datetime(2026-12-09 03:10:44)
| extend Short = format_datetime(t, "yyyy-MM-dd HH:mm"), Us = format_datetime(t, "MM/dd/yyyy hh:mm tt"), Text = tostring(t)
```

```text
t                    | Short            | Us                  | Text
---------------------+------------------+---------------------+-----------------------------
2026-12-09T03:10:44Z | 2026-12-09 03:10 | 12/09/2026 03:10 AM | 2026-12-09T03:10:44.0000000Z
(1 row)
```

## Time zones

Kusto stores and compares everything in UTC, which is what you want for logs from around the world. To show a local time, convert at the end with `datetime_utc_to_local()`, giving an IANA time zone name:

```kql
print Utc = datetime(2026-12-09 03:10:44)
| extend Seattle = datetime_utc_to_local(Utc, "America/Los_Angeles"), London = datetime_utc_to_local(Utc, "Europe/London"), Berlin = datetime_utc_to_local(Utc, "Europe/Berlin")
```

```text
Utc                  | Seattle              | London               | Berlin
---------------------+----------------------+----------------------+---------------------
2026-12-09T03:10:44Z | 2026-12-08T19:10:44Z | 2026-12-09T03:10:44Z | 2026-12-09T04:10:44Z
(1 row)
```

The result is still a `datetime`, just shifted, so keep comparisons and `bin()` in UTC and convert only for display. `datetime_local_to_utc()` goes the other way.

## Converting text to a time

`todatetime()` reads the common formats. It returns null when it can't, so check for nulls before you trust the result:

```kql
print a = todatetime("2026-12-09 03:10:44"), b = todatetime("2026-12-09T03:10:44Z"), c = todatetime("Dec  9 03:10:44"), d = unixtime_seconds_todatetime(1796785844)
```

```text
a                    | b                    | c | d
---------------------+----------------------+---+---------------------
2026-12-09T03:10:44Z | 2026-12-09T03:10:44Z |   | 2026-12-09T03:10:44Z
(1 row)
```

Syslog-style dates like `Dec  9 03:10:44` have no year and aren't understood; [parse](/kql-reference/parsing-strings) them into parts first. Unix timestamps have their own functions: `unixtime_seconds_todatetime()` and `unixtime_milliseconds_todatetime()`.
