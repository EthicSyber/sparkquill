---
title: Fast queries
group: Doing it well
summary: Why some KQL queries take seconds and others time out - filter on time first, prefer has and == over contains and regex, project early, summarize before joining, keep the small table where the engine expects it, materialize reused results, and how to see what a query cost.
---
On the sample data every query is instant. In a real workspace, `SigninLogs` can hold billions of rows, and the same query can take two seconds or time out depending on how it's written. The good news is that a handful of habits cover nearly everything.

## 1. Time filter first

Kusto stores data in chunks (extents) ordered by when it arrived. A time filter at the top lets the engine skip whole chunks without opening them. Make it the first `where`, on the table's own time column, with no function around the column:

```kql
// Good: the engine can skip data
SigninLogs
| where TimeGenerated between (datetime(2026-12-09) .. datetime(2026-12-10))
| where ResultType != "0"
| count
```

```text
Count
-----
   33
(1 row)
```

Avoid wrapping the column: `where startofday(TimeGenerated) == datetime(2026-12-09)` gives the same answer but makes the engine compute the function for every row before it can filter.

## 2. The cheapest filter next

After time, filter on the column that throws away the most rows, with the cheapest operator that works:

| Faster | Slower |
|---|---|
| `==`, `in` | `=~`, `in~` |
| `has`, `has_any`, `has_cs` | `contains`, `startswith`, `endswith` |
| `contains` | `matches regex` |
| a filter on a column | the same filter after `extend` or `parse` |

`has` uses the term index (see [filtering rows](/kql-reference/where-and-string-operators)); `contains` and regex read every value. When you need a regex, put a `has` in front of it to cut the rows down first.

## 3. Project early in long queries

Each row carries every column through the pipeline until you drop it. In a long query or before a join, `project` just what you need:

```kql
SecurityEvent
| where EventID == 4688
| project TimeGenerated, Computer, Account, CommandLine
| where CommandLine has_any ("whoami", "wevtutil", "schtasks")
| sort by TimeGenerated asc
```

```text
TimeGenerated        | Computer                  | Account          | CommandLine
---------------------+---------------------------+------------------+-----------------------------------------------------------------------------------------------------
2026-12-12T01:18:53Z | SRV-DB01.corp.example.org | CORP\backupadmin | whoami /all
2026-12-12T01:20:48Z | SRV-DB01.corp.example.org | CORP\backupadmin | schtasks /create /tn "Windows Update Helper" /tr "C:\ProgramData\updhelp.exe" /sc onlogon /ru SYSTEM
2026-12-12T01:21:58Z | SRV-DB01.corp.example.org | CORP\backupadmin | wevtutil cl Security
(3 rows)
```

## 4. Summarize before you join

Join small tables, not raw events. Summarize each side down to one row per key first:

```kql
let Fails = SecurityEvent | where EventID == 4625 | summarize Failures = count() by IpAddress;
let Wins = SecurityEvent | where EventID == 4624 | summarize Successes = count() by IpAddress;
Fails
| join kind=inner (Wins) on IpAddress
| where Failures > 50
| project IpAddress, Failures, Successes
```

```text
IpAddress   | Failures | Successes
------------+----------+----------
203.0.113.9 |      220 |         1
(1 row)
```

## 5. Put the small table on the left

For `join`, the engine works best with the **smaller** table on the left. For `lookup`, it's the reverse: the big table on the left and the small reference table on the right. If one side is tiny (a watchlist, a list of IPs), `in` or `lookup` is usually faster than `join`.

For joins between two big tables, hints help: `hint.shufflekey = IpAddress` spreads the work across the cluster by that key, and `hint.strategy = broadcast` copies a small right side to every node.

## 6. Don't compute the same thing twice

A `let` table is recomputed each time it's used. Use `materialize()` when one expensive result feeds two branches (see [let and functions](/kql-reference/let-functions-and-materialize)).

## 7. Count with the right tool

- `count` and `summarize count()` are cheap.
- `dcount()` is an estimate and cheap; exact distinct counts are expensive.
- `make_set()` and `make_list()` with no cap can build huge arrays: cap them (`make_set(User, 100)`).
- `take` is the cheapest way to look at a table; `sort` over a whole table is one of the most expensive things you can do.

## 8. Avoid search and union * in saved queries

`search "x"` and `union *` read every column of every table. They're for exploring, once. A saved query or rule should name its tables and columns.

## Seeing what a query cost

In the Azure Data Explorer web UI, the **Stats** tab under the results shows CPU time, memory peak and how much data was scanned. Log Analytics shows query details under the results too. In Defender advanced hunting, the query resources report shows which saved queries use the most. Change one thing at a time and compare.

## Limits you'll meet

Every product stops a query that runs too long or returns too much. Defender advanced hunting, for example, allows 10 minutes and 100,000 rows per query. When you hit a limit, the fix is nearly always one of the habits above, not a bigger limit.
