---
title: Cheat sheet
group: Start here
summary: One page of the KQL you'll use most - filter, shape, summarize, time, strings, JSON, joins and let - with a one-line example of each and links to the full pages.
---
Every line here runs against [the sample data](/kql-reference/sample-data). Names of tables, columns, operators and functions are case-sensitive.

## The shape of a query

```kql
SigninLogs                                              // 1. start from a table
| where TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10))
| where ResultType != "0"                               // 2. keep the rows you want
| summarize Failures = count() by UserPrincipalName     // 3. group and count
| sort by Failures desc, UserPrincipalName asc          // 4. biggest first
| take 3                                                // 5. keep three
```

```text
UserPrincipalName | Failures
------------------+---------
chloe@example.org |        2
hana@example.org  |        2
jo@example.org    |        2
(3 rows)
```

Each `|` passes the table on to the next step. Put the time filter first: it's the cheapest way to make any query faster.

## Filter rows: `where`

| You want | Write |
|---|---|
| exact, case-sensitive | `where Computer == "web-01"` |
| exact, any case | `where Computer =~ "WEB-01"` |
| not equal | `!=`, `!~` |
| one of several | `where EventID in (4624, 4625)`, `in~ ("a", "b")` |
| a whole word (fast) | `where CommandLine has "whoami"` |
| any of several words | `where CommandLine has_any ("whoami", "nltest")` |
| a substring (slower) | `where UserAgent contains "python"` |
| starts or ends with | `startswith`, `endswith` |
| a regular expression | `where SyslogMessage matches regex @"port \d{5}"` |
| a range | `where RemotePort between (1 .. 1023)` |
| empty or not | `isempty(TaskName)`, `isnotempty(TaskName)` |
| missing number | `isnull(LogonType)`, `isnotnull(LogonType)` |
| combine | `and`, `or`, `not(...)` |

Put `!` in front of most string operators to negate them: `!has`, `!contains`, `!startswith`, `!in`. More on [filtering rows](/kql-reference/where-and-string-operators).

## Shape columns

| Operator | Does |
|---|---|
| `project A, B, C = expr` | keep only these columns (and compute new ones) |
| `project-away A, B` | drop these columns |
| `project-rename New = Old` | rename |
| `extend C = expr` | add a column, keep the rest |
| `take 10` / `limit 10` | any 10 rows, no order promised |
| `sort by A desc` / `order by` | sort (**descending by default**) |
| `top 10 by A` | sort and take in one step |
| `distinct A, B` | unique combinations |
| `count` | number of rows |
| `getschema` | the columns and their types |

## Summarize

```kql
SecurityEvent
| where EventID == 4625
| summarize Attempts = count(), Accounts = dcount(TargetUserName), First = min(TimeGenerated), Last = max(TimeGenerated) by IpAddress
| sort by Attempts desc
| take 3
```

```text
IpAddress   | Attempts | Accounts | First                | Last
------------+----------+----------+----------------------+---------------------
203.0.113.9 |      220 |        8 | 2026-12-12T01:03:05Z | 2026-12-12T01:17:27Z
10.10.10.5  |       10 |        2 | 2026-12-01T09:26:08Z | 2026-12-11T21:41:27Z
10.10.20.32 |        6 |        1 | 2026-12-02T03:57:39Z | 2026-12-13T10:37:11Z
(3 rows)
```

Common aggregations: `count()`, `countif(cond)`, `dcount(col)`, `sum()`, `avg()`, `min()`, `max()`, `make_set(col)`, `make_list(col)`, `arg_max(TimeGenerated, *)` (the whole latest row), `percentile(col, 95)`. Group by time with `by bin(TimeGenerated, 1h)`. More on [summarize](/kql-reference/summarize-and-aggregations).

## Time

| You want | Write |
|---|---|
| a fixed time (UTC) | `datetime(2026-12-09 03:10:00)` |
| now, or a time ago | `now()`, `ago(1h)`, `ago(7d)` |
| a length of time | `30s`, `5m`, `1h`, `7d` |
| round down to a bucket | `bin(TimeGenerated, 1h)` |
| start of the day | `startofday(TimeGenerated)` |
| hour of the day | `hourofday(TimeGenerated)` |
| difference | `datetime_diff("minute", b, a)` or `b - a` (a timespan) |
| format | `format_datetime(TimeGenerated, "yyyy-MM-dd HH:mm")` |

More on [dates and times](/kql-reference/dates-times-and-bin).

## Strings and parsing

`strcat()`, `tolower()`, `toupper()`, `strlen()`, `substring()`, `split()`, `replace_string()`, `trim()`, `extract(regex, group, text)`, `parse`, `parse_url()`, `base64_decode_tostring()`. More on [parsing strings](/kql-reference/parsing-strings).

```kql
Syslog
| where SyslogMessage startswith "Failed password"
| parse SyslogMessage with "Failed password for " User " from " SourceIP " port " Port:int " ssh2"
| summarize Attempts = count() by User, SourceIP
| sort by Attempts desc, User asc
| take 3
```

```text
User     | SourceIP      | Attempts
---------+---------------+---------
deploy   | 198.51.100.66 |       18
root     | 198.51.100.66 |       18
www-data | 198.51.100.66 |       18
(3 rows)
```

## JSON (`dynamic`)

`DeviceDetail.operatingSystem` or `DeviceDetail["operatingSystem"]` reads a field; wrap it in `tostring()` before comparing or grouping. `parse_json(text)` turns JSON text into dynamic; `mv-expand` makes a row per array element. More on [dynamic and JSON](/kql-reference/dynamic-and-json).

## Join, lookup, union

| Operator | Does |
|---|---|
| `A \| join kind=inner (B) on Key` | rows that match on both sides |
| `kind=leftouter` | every row of A, matched where possible |
| `kind=leftanti` | rows of A with no match in B |
| `lookup (B) on Key` | add B's columns to A (a small B, like a list) |
| `union A, B` | rows of A, then rows of B |

The default join kind is `innerunique`, which keeps only one row per key from the left side. Say `kind=inner` when you mean inner. More on [joins](/kql-reference/joins-lookup-and-union).

## Let

```kql
let SprayIP = "203.0.113.45";
let window = 1h;
SigninLogs
| where IPAddress == SprayIP and ResultType == "0"
| summarize Signins = count(), First = min(TimeGenerated) by UserPrincipalName, bin(TimeGenerated, window)
```

```text
UserPrincipalName | TimeGenerated        | Signins | First
------------------+----------------------+---------+---------------------
kai@example.org   | 2026-12-09T03:00:00Z |       1 | 2026-12-09T03:22:52Z
kai@example.org   | 2026-12-09T04:00:00Z |       4 | 2026-12-09T04:14:51Z
(2 rows)
```

More on [let and functions](/kql-reference/let-functions-and-materialize).
