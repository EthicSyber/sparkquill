---
title: Charts with render
group: Querying
summary: Turn a result into a chart with render - timechart, columnchart, barchart, piechart and anomalychart - and how to shape the data first so the chart says what you mean.
---
A picture often shows in a second what a table hides: the spike at 3 a.m., the server that's ten times noisier than the rest. `render` is always the **last** line of a query and tells the tool how to draw the result. The query itself is unchanged, so the numbers under the chart are exactly the table you'd get without it.

## The chart types

| render | Draws | Shape your data as |
|---|---|---|
| `timechart` | lines over time | a datetime column, then one or more number columns (or a series) |
| `columnchart` | vertical bars | a label column, then numbers |
| `barchart` | horizontal bars | a label column, then numbers |
| `piechart` | shares of a whole | a label column, then one number |
| `areachart`, `linechart`, `scatterchart` | as named | like timechart, or two numbers |
| `anomalychart` | a timechart with anomalies marked | the output of `series_decompose_anomalies` |

## A time chart

The table below is what the chart is drawn from: failed sign-ins per hour around the attack on 9 December.

```kql
SigninLogs
| where TimeGenerated between (datetime(2026-12-08 00:00) .. datetime(2026-12-10 00:00))
| summarize Failed = countif(ResultType != "0"), Succeeded = countif(ResultType == "0") by bin(TimeGenerated, 6h)
| sort by TimeGenerated asc
| render timechart
```

```text
TimeGenerated        | Failed | Succeeded
---------------------+--------+----------
2026-12-08T00:00:00Z |      0 |         7
2026-12-08T06:00:00Z |      3 |        39
2026-12-08T12:00:00Z |      5 |        49
2026-12-08T18:00:00Z |      3 |        25
2026-12-09T00:00:00Z |     24 |        18
2026-12-09T06:00:00Z |      4 |        33
2026-12-09T12:00:00Z |      2 |        56
2026-12-09T18:00:00Z |      3 |        20
(8 rows)
```

In the web UI this draws two lines, one per number column, with the failure line jumping in the six hours from midnight on 9 December, the window that holds the attack at 03:00.

Use `make-series` instead of `summarize` when you want empty time steps drawn as zero rather than skipped (see [time series](/kql-reference/time-series-and-anomalies)).

## Bars and pies

Sort the data in the order you want the bars, and keep the number of bars readable:

```kql
DeviceProcessEvents
| summarize Starts = count() by FileName
| top 8 by Starts
| sort by Starts desc, FileName asc
| render barchart
```

```text
FileName     | Starts
-------------+-------
msedge.exe   |     85
OUTLOOK.EXE  |     84
git.exe      |     80
svchost.exe  |     77
WINWORD.EXE  |     75
chrome.exe   |     74
ms-teams.exe |     74
Code.exe     |     72
(8 rows)
```

A pie chart is for parts of a whole with a handful of slices; more than five or six and a bar chart reads better.

## Options

`render` takes options in a `with (...)` clause:

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count() by Computer, bin(TimeGenerated, 1d)
| render columnchart with (kind = stacked, title = "Failed logons per day", ytitle = "Failures")
```

Useful ones: `title`, `xtitle`, `ytitle`, `kind` (`stacked`, `stacked100`, `unstacked` for column and bar charts), `ycolumns` to pick which numbers to plot, `series` to pick the column that splits lines, and `ysplit = panels` to give each line its own panel.

## Where charts work

The Azure Data Explorer web UI, Kusto.Explorer, Log Analytics, Sentinel and Defender advanced hunting all draw `render` charts. Workbooks and dashboards use the same queries; [K10](/tracks/kql-hunting/k10-security-dashboard) builds one. When you send a query from code (Python, for example), `render` is ignored except for a small description of the chart that comes back with the results, so it's safe to leave it in.
