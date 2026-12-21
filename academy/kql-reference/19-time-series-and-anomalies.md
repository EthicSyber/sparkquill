---
title: Time series and anomalies
group: Querying
summary: make-series to count per time step with the empty steps filled in, series functions for statistics and trends, series_decompose_anomalies to flag spikes, and mv-expand to turn a series back into rows.
---
`summarize ... by bin(TimeGenerated, 1h)` counts per hour, but it leaves out the hours with nothing in them, and that matters when "nothing" is part of the story. `make-series` builds a proper **time series**: one array of values per group, with a value for every step, zeros included.

## make-series

```kql
SigninLogs
| make-series Failures = countif(ResultType != "0") default = 0
    on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1d
| project Failures
```

```text
Failures
-----------------------------------
[11,9,14,7,3,0,6,11,33,7,49,2,0,10]
(1 row)
```

The result is one row with two arrays: the counts (shown here) and a `TimeGenerated` array with the start of each step. `default = 0` fills the empty steps. Group with `by` to get one series per user, host or IP:

```kql
SigninLogs
| where UserPrincipalName in ("farah@example.org", "kai@example.org")
| make-series Failures = countif(ResultType != "0") default = 0
    on TimeGenerated from datetime(2026-12-08) to datetime(2026-12-13) step 1d
    by UserPrincipalName
| project UserPrincipalName, Failures
| sort by UserPrincipalName asc
```

```text
UserPrincipalName | Failures
------------------+-------------
farah@example.org | [0,1,1,39,0]
kai@example.org   | [0,2,0,0,0]
(2 rows)
```

## Series functions

Functions whose names start with `series_` work on the whole array at once.

```kql
SigninLogs
| make-series Signins = count() default = 0 on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1d
| extend s = series_stats_dynamic(Signins)
| project Min = s.min, Max = s.max, Avg = round(todouble(s.avg), 1), StDev = round(todouble(s.stdev), 1)
```

```text
Min | Max |   Avg | StDev
----+-----+-------+------
25  | 166 | 104.2 |  51.6
(1 row)
```

Others you'll meet: `series_fir()` for moving averages, `series_fit_line()` for a trend, `series_outliers()` for unusual points, `series_add()` and friends for arithmetic between two series.

## Finding spikes: series_decompose_anomalies

`series_decompose_anomalies()` splits a series into a baseline (including a daily or weekly pattern) and what's left over, and marks the points that stand out: `1` for a spike, `-1` for a dip, `0` for normal. The second argument is the sensitivity; 1.5 is the default, and higher numbers flag fewer points.

Hourly failed logons per server, with the anomalies listed as rows:

```kql
SecurityEvent
| where EventID == 4625
| make-series Failures = count() default = 0
    on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h
    by Computer
| extend (Anomalies, Score, Baseline) = series_decompose_anomalies(Failures, 3)
| mv-expand Hour = TimeGenerated to typeof(datetime), Failures to typeof(long), Anomalies to typeof(int), Score to typeof(double)
| where Anomalies == 1
| project Computer, Hour, Failures, Score = round(Score, 1)
| sort by Hour asc
```

```text
Computer                    | Hour                 | Failures | Score
----------------------------+----------------------+----------+------
SRV-DC01.corp.example.org   | 2026-12-01T06:00:00Z |        1 |   3.3
SRV-FILE01.corp.example.org | 2026-12-03T00:00:00Z |        2 |   5.9
SRV-DC01.corp.example.org   | 2026-12-07T06:00:00Z |        2 |   6.8
SRV-DC01.corp.example.org   | 2026-12-07T16:00:00Z |        1 |   3.3
SRV-DC01.corp.example.org   | 2026-12-07T18:00:00Z |        1 |   3.3
SRV-DC01.corp.example.org   | 2026-12-07T20:00:00Z |        1 |   3.3
SRV-DC01.corp.example.org   | 2026-12-11T21:00:00Z |        1 |   3.3
SRV-DB01.corp.example.org   | 2026-12-12T01:00:00Z |      220 |  10.2
(8 rows)
```

Statistically, one failed logon on a server that usually has none is "unusual", which is why the quiet domain controller shows up several times. In a real rule you add a floor, so only spikes big enough to matter are kept:

```kql
SecurityEvent
| where EventID == 4625
| make-series Failures = count() default = 0
    on TimeGenerated from datetime(2026-12-01) to datetime(2026-12-15) step 1h
    by Computer
| extend (Anomalies, Score, Baseline) = series_decompose_anomalies(Failures, 3)
| mv-expand Hour = TimeGenerated to typeof(datetime), Failures to typeof(long), Anomalies to typeof(int), Score to typeof(double)
| where Anomalies == 1 and Failures >= 20
| project Computer, Hour, Failures, Score = round(Score, 1)
```

```text
Computer                  | Hour                 | Failures | Score
--------------------------+----------------------+----------+------
SRV-DB01.corp.example.org | 2026-12-12T01:00:00Z |      220 |  10.2
(1 row)
```

`mv-expand` with several arrays expands them side by side, turning the series back into one row per step, which is the easy way to see *which* hours were flagged.

## When to use which

| Question | Use |
|---|---|
| counts per hour, empty hours don't matter | `summarize count() by bin(TimeGenerated, 1h)` |
| a chart over time with gaps shown as zero | `make-series ... default = 0` then `render timechart` |
| "is this hour unusual for this host?" | `make-series` + `series_decompose_anomalies()` |
| "has this user's activity changed?" | `make-series` per user + `series_fit_line()` |

## Things to know

- `make-series` needs `from`, `to` and `step` for predictable results. Without `from` and `to` it uses the first and last times in the data.
- The arrays can be long: 14 days at one-minute steps is 20,160 values per group. Pick the largest step that answers the question.
- Anomaly detection needs history. With only a day or two of data there's no baseline, and everything or nothing looks unusual.
