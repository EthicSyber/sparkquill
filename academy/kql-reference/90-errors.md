---
title: Errors and what they mean
group: Troubleshooting
summary: The KQL error messages you'll meet most - unresolved names, case mistakes, missing semicolons, type mismatches, dynamic values in groups and joins, unserialized rows, bad literals - each with the query that causes it and the fix.
---
KQL errors come in two kinds. A **syntax error** (`SYN...`) means the query couldn't be read at all: a missing bracket, semicolon or quote. A **semantic error** (`SEM...`) means it was read fine but doesn't make sense: a name that doesn't exist, or a type that doesn't fit. The message names the operator where it went wrong, which is the first place to look. Every message on this page is real.

## Failed to resolve column or scalar expression

The most common error of all: a name the engine can't find.

```kql
SigninLogs
| where IpAddress == "203.0.113.45"
```

```text
Semantic error: SEM0100: 'where' operator: Failed to resolve column or scalar expression named 'IpAddress'
```

**Causes:** a typo, the wrong case (`IpAddress` versus `IPAddress`: this table uses the second, `SecurityEvent` the first), or a column that an earlier step removed. After `summarize`, `project` or `join`, only the columns you kept are left:

```kql
SigninLogs
| summarize count() by UserPrincipalName
| sort by count
```

```text
Semantic error: SEM0100: 'order' operator: Failed to resolve scalar expression named 'count'
```

**Fix:** check the spelling with `getschema`, and name your aggregations (`Signins = count()`) so you know what to call them. The unnamed one here is `count_`.

## Failed to resolve table or column expression

The same problem with a table name, usually its case:

```kql
signinlogs
| count
```

```text
Semantic error: SEM0100: 'count' operator: Failed to resolve table or column expression named 'signinlogs'
```

## Unknown function

```kql
SigninLogs
| extend u = tolowercase(UserPrincipalName)
```

```text
Semantic error: SEM0260: Unknown function: 'tolowercase'.
```

**Fix:** the function is `tolower()`. Function names are case-sensitive too.

## Syntax error: Expected: ;

A `let` without its semicolon:

```kql
let ip = "203.0.113.45"
SigninLogs
| where IPAddress == ip
```

```text
Syntax error: SYN0002: Expected: ; [line:position=1:24]
```

## Missing expression

Something is unfinished, often a trailing `and`, a comma or an operator with nothing after it:

```kql
SigninLogs
| where ResultType == "0" and
| count
```

```text
Syntax error: SYN0002: Missing expression [line:position=2:30]
```

## Filter expression should be Boolean

`where` needs a true-or-false condition. Two classic causes: a single `=` instead of `==`, and a value with no comparison:

```kql
SigninLogs
| where UserPrincipalName = "kai@example.org"
```

```text
Semantic error: SEM0001: Filter expression should be Boolean
```

```kql
SigninLogs
| where ago(1d)
```

```text
Semantic error: SEM0001: Filter expression should be Boolean
```

**Fix:** `==` to compare, and `where TimeGenerated > ago(1d)`.

## Cannot compare values of types datetime and string

```kql
SigninLogs
| where TimeGenerated > "2026-12-09"
| count
```

```text
Semantic error: SEM0064: Cannot compare values of types datetime and string. Try adding explicit casts
```

**Fix:** write a datetime literal, `datetime(2026-12-09)`, or convert with `todatetime()`.

## could not be parsed as a literal of type 'datetime'

```kql
print datetime(2026-13-01)
```

```text
Syntax error: SYN0002: Syntax error: '2026-13-01' could not be parsed as a literal of type 'datetime' [line:position=1:7]
```

There's no month 13. Literals are checked before the query runs.

## Group key is of a 'dynamic' type

```kql
SigninLogs
| summarize count() by DeviceDetail.operatingSystem
```

```text
Semantic error: SEM0001: Summarize group key 'DeviceDetail_operatingSystem' is of a 'dynamic' type. Please use an explicit cast (for example, 'summarize ... by tostring(DeviceDetail_operatingSystem)') as grouping by a 'dynamic' type is not supported.
```

**Fix:** convert with `tostring()`, `toint()` and so on: `by OS = tostring(DeviceDetail.operatingSystem)`. The same goes for `join` keys.

## Inconsistent data types for the join keys

```kql
datatable(Port: string) ["443"]
| join kind=inner (datatable(Port: int) [443]) on Port
```

```text
Semantic error: SEM0714: Inconsistent data types for the join keys (Port, Port) (StringBuffer, I32)
```

**Fix:** convert one side so both keys have the same type: `extend Port = toint(Port)` before the join.

## The row set must be serialized

```kql
SecurityEvent
| where EventID == 4625
| extend Previous = prev(TimeGenerated)
```

```text
Semantic error: SEM0442: Function 'prev' cannot be invoked in current context. Details: the row set must be serialized.
```

**Fix:** `sort by` (or `serialize`) before using `prev()`, `next()`, `row_number()` or `row_cumsum()`. See [row order](/kql-reference/row-order-prev-and-next).

## The name needs to be bracketed

Some words are reserved by the language. Using one as a name gives:

```kql
let f = (from: datetime, to: datetime) { SigninLogs | where TimeGenerated between (from .. to) };
f(datetime(2026-12-09), datetime(2026-12-10))
| count
```

```text
Syntax error: SYN0002: The name 'to' needs to be bracketed as ['to'] to be used in this context. [line:position=1:92]
```

**Fix:** pick another name (`startTime`, `endTime`), or bracket it: `['to']`.

## Failed to resolve attribute as column entity

`project-away`, `project-rename` and friends complain about a column that doesn't exist:

```kql
SigninLogs
| project-away IpAddress
```

```text
Semantic error: SEM0719: project-away operator: Failed to resolve attribute as column entity: IpAddress
```

## Errors that aren't errors

Some mistakes don't fail; they give a wrong answer. Those are worse, so learn to spot them:

- **`take` instead of `top`**: "the 10 newest" comes back as any 10.
- **`has` on part of a word**: `has "http"` doesn't match `https://...` (see [filtering rows](/kql-reference/where-and-string-operators)).
- **The default join kind** (`innerunique`) silently drops repeated left keys. Write `kind=inner`.
- **`!=` and nulls**: `LogonType != 10` is true when `LogonType` is null.
- **A typo in a JSON field** (`DeviceDetail.operatingsystem`) returns empty values, not an error.
- **`ago()` on old data** returns nothing at all.

## Limits and timeouts

When a query reads or returns too much, the products stop it with a message about a time limit, a memory limit or a result-size limit (Defender advanced hunting, for example, stops at 10 minutes or 100,000 rows). The cure is almost never "ask for more": narrow the time window, filter earlier, summarize before joining, and `project` fewer columns. See [fast queries](/kql-reference/performance).
