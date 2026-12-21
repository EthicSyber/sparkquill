---
title: Glossary
group: Start here
summary: The words you'll meet when you read or write KQL - from table and operator to term index, dynamic and ingestion - each in a sentence or two, with links to the pages that go deeper.
---
**KQL (Kusto Query Language).** A read-only language for exploring large amounts of log and telemetry data. You start from a table and pass it through a chain of steps separated by `|`. Microsoft built it for Azure Data Explorer, and the same language runs in Microsoft Sentinel, Microsoft Defender XDR advanced hunting, Azure Monitor Log Analytics and Microsoft Fabric. See [how a KQL query reads](/kql-reference/how-a-query-reads).

**Kusto.** The engine that runs KQL. The name is a nod to the ocean explorer Jacques Cousteau. You'll see it in names like Kusto.Explorer and the Kusto emulator.

**Cluster.** A Kusto server (or a group of servers) that holds databases. In Azure Data Explorer you create and pay for clusters; Sentinel and Log Analytics hide the cluster from you.

**Database.** A container for tables and functions inside a cluster. In Log Analytics the equivalent is a **workspace**.

**Table.** A set of rows that all have the same columns, each with a fixed type. KQL tables are append-mostly: logs arrive, and you query them; you don't update rows one by one.

**Column, row.** As in a spreadsheet: a row is one record (one sign-in, one process start), a column is one field of it. Names are **case-sensitive**: `IPAddress` and `IpAddress` are different columns.

**Tabular operator.** A step that takes a table and returns a table: `where`, `project`, `extend`, `summarize`, `sort`, `take`, `join`. Operators are joined with the **pipe** `|`.

**Scalar function.** A function that works on single values inside an expression: `tolower(Name)`, `strlen(CommandLine)`, `bin(TimeGenerated, 1h)`, `ago(7d)`.

**Aggregation function.** A function used inside `summarize` that turns many rows into one value: `count()`, `dcount()`, `make_set()`, `arg_max()`. See [summarize](/kql-reference/summarize-and-aggregations).

**Statement.** One piece of a query, separated from the next by `;`. A query is zero or more `let` statements followed by one tabular expression.

**`let`.** Gives a name to a value, a table or a function for the rest of the query. See [let and functions](/kql-reference/let-functions-and-materialize).

**Control command.** A command that starts with a dot, such as `.create table` or `.show tables`. Commands manage the database; queries only read. Sentinel and Defender don't let you run them.

**Data types.** `string`, `int` (32-bit), `long` (64-bit), `real` (a double), `decimal`, `bool`, `datetime`, `timespan`, `guid` and `dynamic`. See [dates and times](/kql-reference/dates-times-and-bin) and [dynamic and JSON](/kql-reference/dynamic-and-json).

**`datetime`.** A point in time, always in **UTC**. Written as `datetime(2026-12-09 03:10:00)`.

**`timespan`.** A length of time: `5m`, `1h`, `7d`, `30s`, or `time(00:05:00)`. Subtracting two datetimes gives a timespan.

**`dynamic`.** A value that holds JSON: an object, an array or a single value. Many log columns are dynamic, such as `DeviceDetail` in sign-in logs.

**Null.** A missing value. Numbers, datetimes and dynamics can be null; a `string` is never null, only empty (`""`). Test with `isnull()`/`isnotnull()` or `isempty()`/`isnotempty()`.

**Term.** A run of letters and digits inside a string. `"cmd.exe /c whoami"` has the terms `cmd`, `exe`, `c` and `whoami`. Kusto keeps an index of every term three characters or longer, which is why `has` (find a whole term) is much faster than `contains` (find any substring). See [filtering rows](/kql-reference/where-and-string-operators).

**Ingestion.** Loading data into a table. In Sentinel this happens for you through data connectors; in Azure Data Explorer you ingest from files, storage or streams.

**`TimeGenerated` / `Timestamp`.** The time column of a log table. Sentinel and Log Analytics tables call it `TimeGenerated`; Defender XDR advanced hunting tables call it `Timestamp`. The sample data uses both, the way the real tables do.

**Hunting query.** A query an analyst runs to look for attacker activity that no alert has flagged yet.

**Analytics rule / detection rule.** A saved query that runs on a schedule and raises an alert when it returns rows. See [detection rules](/kql-reference/detection-rules).

**Entity.** A thing an alert is about: an account, a host, an IP address, a file hash, a URL. Rules map query columns to entities so incidents can be linked.

**Time series.** A list of values at regular time steps, such as "sign-ins per hour". KQL builds them with `make-series` and has functions to find spikes in them. See [time series](/kql-reference/time-series-and-anomalies).

**Emulator.** The Kusto emulator: the real Kusto engine in a Docker container, free, for local development and learning. See [where KQL runs](/kql-reference/where-kql-runs).
