---
title: How a KQL query reads
group: Start here
summary: Tables flow through a pipe from one operator to the next, top to bottom. How to read and write a query step by step, case sensitivity, comments, statements, and the habits that make queries easy to read.
---
A KQL query is a **pipeline**. It starts with a table, and each `|` hands the result of one step to the next. You read it from top to bottom, and at every step you can stop and look at what you have.

```kql
SecurityEvent
| where EventID == 4625
| summarize Failures = count() by Computer
| sort by Failures desc
```

```text
Computer                    | Failures
----------------------------+---------
SRV-DB01.corp.example.org   |      227
SRV-FILE01.corp.example.org |       10
SRV-DC01.corp.example.org   |        7
(3 rows)
```

Read it out loud: *take the Windows security events, keep the failed logons (event 4625), count them per computer, biggest first.*

## Build it one step at a time

The best way to write KQL is the way you read it: add one line, run, look, add the next. Start by looking at a few rows of the table:

```kql
SecurityEvent
| take 3
| project TimeGenerated, Computer, EventID, Account, IpAddress
```

```text
TimeGenerated        | Computer                  | EventID | Account         | IpAddress
---------------------+---------------------------+---------+-----------------+-----------
2026-12-14T19:43:30Z | SRV-DB01.corp.example.org |    4624 | CORP\svc-backup | 10.10.10.5
2026-12-14T19:51:04Z | SRV-DB01.corp.example.org |    4624 | CORP\svc-sql    | 10.10.10.5
2026-12-14T20:50:21Z | SRV-DB01.corp.example.org |    4624 | CORP\svc-sql    | 10.10.10.5
(3 rows)
```

`take 3` returns any three rows, so the ones you see can change from run to run. Then filter:

```kql
SecurityEvent
| where EventID == 4625
| count
```

```text
Count
-----
  244
(1 row)
```

Then group, then sort. If a step gives a surprising answer, delete the lines after it and look at what it returned.

## Every step returns a table

Each operator takes a table and returns a new one. Nothing is changed in the database: KQL queries are **read-only**. That makes it safe to experiment, and it means you can't "undo" a step by mistake, only remove it from the query.

The table that comes out of a step can have different columns from the one that went in. After `summarize ... by Computer`, the only columns left are `Computer` and the ones you computed:

```kql
SecurityEvent
| summarize Failures = count() by Computer
| where EventID == 4625
```

```text
Semantic error: SEM0100: 'where' operator: Failed to resolve column or scalar expression named 'EventID'
```

The fix is to filter **before** you summarize, as in the first query on this page.

## Case matters

Table names, column names, operator names and function names are **case-sensitive**:

```kql
securityevent
| count
```

```text
Semantic error: SEM0100: 'count' operator: Failed to resolve table or column expression named 'securityevent'
```

Values are a different story: `==` compares case-sensitively and `=~` does not, and word operators like `has` and `contains` ignore case unless you add `_cs`. See [filtering rows](/kql-reference/where-and-string-operators).

## Comments and layout

`//` starts a comment that runs to the end of the line. There are no block comments. Spaces and line breaks between steps don't matter, so put each operator on its own line, starting with `|`:

```kql
// Failed logons per computer
SecurityEvent
| where EventID == 4625            // failed logon
| summarize Failures = count() by Computer
```

```text
Computer                    | Failures
----------------------------+---------
SRV-DB01.corp.example.org   |      227
SRV-FILE01.corp.example.org |       10
SRV-DC01.corp.example.org   |        7
(3 rows)
```

Starting each line with the pipe makes it easy to comment out one step while you experiment.

## Statements

A query can have several **statements**, separated by `;`. All of them except the last are `let` statements that give names to values, and the last one is the query that returns the result:

```kql
let threshold = 50;
SecurityEvent
| where EventID == 4625
| summarize Failures = count() by IpAddress
| where Failures > threshold
```

```text
IpAddress   | Failures
------------+---------
203.0.113.9 |      220
(1 row)
```

Forgetting the `;` after a `let` is the most common syntax error in KQL. See [let and functions](/kql-reference/let-functions-and-materialize).

## Several queries in one window

A query window in the Azure Data Explorer web UI or Log Analytics can hold several queries, separated by blank lines. Put the cursor anywhere in the one you want and press **Shift+Enter** to run just that one. Inside a single query, never leave a blank line between steps, or the tool treats the rest as a different query.

## Starting without a table

`print` makes a one-row table from expressions, which is handy for testing a function. `datatable` builds a small table inline, and `range` makes a column of numbers or times:

```kql
print Now = datetime(2026-12-09 03:14:00), Bucket = bin(datetime(2026-12-09 03:14:00), 1h), Lower = tolower("WEB-01")
```

```text
Now                  | Bucket               | Lower
---------------------+----------------------+-------
2026-12-09T03:14:00Z | 2026-12-09T03:00:00Z | web-01
(1 row)
```

```kql
datatable(User: string, Score: int) ["ana", 3, "ben", 5]
| extend Double = Score * 2
```

```text
User | Score | Double
-----+-------+-------
ana  |     3 |      6
ben  |     5 |     10
(2 rows)
```

```kql
range Hour from datetime(2026-12-09 00:00) to datetime(2026-12-09 03:00) step 1h
```

```text
Hour
--------------------
2026-12-09T00:00:00Z
2026-12-09T01:00:00Z
2026-12-09T02:00:00Z
2026-12-09T03:00:00Z
(4 rows)
```

## Habits that help

- **Filter on time first**, then on the most selective column. Every real log table is big.
- **Name your computed columns** (`Failures = count()`) instead of living with `count_`.
- **Sort at the end.** `sort` and `top` are the last steps in most queries.
- **Never trust `take` for order.** Use `top` or `sort` when order matters.
- **Use `let` for the values you'll change**: the time window, a threshold, a list of IP addresses.
