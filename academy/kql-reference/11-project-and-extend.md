---
title: Shaping columns
group: Querying
summary: project to choose and compute columns, project-away, project-rename, project-reorder and project-keep, extend to add columns, iff, case and coalesce, and getschema to see what you have.
---
A security table can have dozens of columns, and most of them don't matter for the question you're asking. The `project` family chooses which columns come out of a step; `extend` adds new ones.

## project: choose and compute

`project` keeps only the columns you list, in that order. You can compute new columns in the same step with `Name = expression`:

```kql
DeviceProcessEvents
| where FileName == "certutil.exe"
| project Timestamp, Device = DeviceName, FileName, Length = strlen(ProcessCommandLine)
```

```text
Timestamp            | Device                 | FileName     | Length
---------------------+------------------------+--------------+-------
2026-12-10T14:21:47Z | ws-07.corp.example.org | certutil.exe |    105
(1 row)
```

## project-away, project-rename, project-reorder, project-keep

| Operator | Does |
|---|---|
| `project-away A, B` | drops these columns, keeps the rest |
| `project-rename New = Old` | renames, keeps everything |
| `project-reorder A, B` | moves these to the front, keeps the rest after them |
| `project-keep A, B` | keeps these, like `project`, but in the table's own order |

All of them accept wildcards: `project-away Initiating*` drops every column whose name starts with `Initiating`.

```kql
DeviceRegistryEvents
| where RegistryValueName == "OneDriveSync"
| project-away ActionType, RegistryKey, Initiating*
| project-rename Value = RegistryValueData
```

```text
Timestamp            | DeviceName             | RegistryValueName | Value
---------------------+------------------------+-------------------+-------------------------------------------------------
2026-12-10T14:22:37Z | ws-07.corp.example.org | OneDriveSync      | rundll32.exe C:\Users\hana\AppData\Roaming\a.dll,Start
(1 row)
```

## extend: add a column, keep the rest

`extend` is `project` without the dropping: every existing column stays, and the new ones go on the end. Use it to compute something you'll filter or group on next.

```kql
SigninLogs
| where TimeGenerated between (datetime(2026-12-11 22:00) .. datetime(2026-12-11 22:10))
| extend Failed = ResultType != "0", Hour = hourofday(TimeGenerated)
| summarize Rows = count() by UserPrincipalName, Failed, Hour
```

```text
UserPrincipalName | Failed | Hour | Rows
------------------+--------+------+-----
farah@example.org | true   |   22 |   38
kai@example.org   | false  |   22 |    1
(2 rows)
```

A column you create with `extend` can be used from the next line on, but not inside the same `extend`:

```kql
print x = 1
| extend a = x + 1, b = a * 10
```

```text
Semantic error: SEM0100: 'extend' operator: Failed to resolve scalar expression named 'a'
```

When one new column depends on another, give each its own `extend`.

## Conditions: iff, case, coalesce

`iff(condition, then, else)` picks one of two values. `case()` takes pairs of condition and value, then a default. `coalesce()` returns the first value that isn't null or empty.

```kql
SecurityEvent
| where EventID in (4624, 4625)
| extend Result = iff(EventID == 4624, "success", "failure"),
         How = case(LogonType == 10, "remote desktop",
                    LogonType == 3,  "network",
                    isnull(LogonType), "unknown",
                    strcat("type ", LogonType))
| summarize Events = count() by Result, How
| sort by Result asc, Events desc
```

```text
Result  | How            | Events
--------+----------------+-------
failure | remote desktop |    150
failure | network        |     94
success | network        |    468
success | remote desktop |     97
(4 rows)
```

## Constant columns and renaming on the way

`project` can also make a column from a constant, which is useful when you'll `union` tables later and want to label each one:

```kql
SecurityEvent
| where EventID == 1102
| project TimeGenerated, Host = Computer, What = "audit log cleared", Who = Account
```

```text
TimeGenerated        | Host                      | What              | Who
---------------------+---------------------------+-------------------+-----------------
2026-12-12T01:21:59Z | SRV-DB01.corp.example.org | audit log cleared | CORP\backupadmin
(1 row)
```

## getschema: what columns are there?

`getschema` returns one row per column: its name, position and type. Run it on any table you haven't seen before, or after a few steps to check what your query has produced so far:

```kql
DeviceNetworkEvents
| getschema
| project ColumnName, ColumnType
```

```text
ColumnName                | ColumnType
--------------------------+-----------
Timestamp                 | datetime
DeviceName                | string
ActionType                | string
LocalIP                   | string
RemoteIP                  | string
RemotePort                | int
RemoteUrl                 | string
InitiatingProcessFileName | string
(8 rows)
```

## Tips

- **Project early in long queries.** Dropping columns you don't need makes every later step cheaper, especially joins.
- **Name computed columns.** Without a name you get `Column1` or a made-up name such as `strlen_ProcessCommandLine`.
- **Names with spaces or odd characters** need brackets and quotes: `['Failed logons'] = count()`. It's easier to stick to letters, digits and underscores.
