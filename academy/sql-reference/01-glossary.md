---
title: Glossary
group: Start here
summary: The words you'll meet in SQL and database docs, from ACID and aggregate to view and window function, each in a sentence or two.
---
Terms are grouped by topic. Each links to the page that covers it in depth.

## Databases and tables

| Term | Meaning |
|---|---|
| **database** | An organised store of data, managed by a **database engine** (SQLite, PostgreSQL, SQL Server, MySQL). |
| **relational database** | One that stores data in **tables** that refer to each other by key. SQL is its language. |
| **RDBMS** | Relational database management system: the engine software. |
| **table** (relation) | A named set of **rows** that all have the same **columns**. |
| **row** (record, tuple) | One item in a table: one customer, one order. |
| **column** (field, attribute) | One property every row has, with a name and a **type**. |
| **schema** | The structure: tables, columns, types and constraints. In PostgreSQL also a namespace that holds tables (`public` by default). |
| **DDL** | Data definition language: `CREATE`, `ALTER`, `DROP`. Changes the schema. |
| **DML** | Data manipulation language: `SELECT`, `INSERT`, `UPDATE`, `DELETE`. Reads and changes rows. |
| **query** | A statement that asks for data, usually a `SELECT`. |
| **result set** | The rows and columns a query returns: itself a table. |

## Keys and constraints

| Term | Meaning |
|---|---|
| **primary key** | The column (or columns) that identifies each row uniquely; never null. See [tables, types and constraints](/sql-reference/tables-types-and-constraints). |
| **surrogate key** | A meaningless id, usually a number the database generates (`id`). |
| **natural key** | An id that exists in the real world: an ISBN, an email address. |
| **foreign key** | A column that holds another table's primary key, and a **constraint** that it must exist there. |
| **composite key** | A key made of several columns: `(order_id, product_id)`. |
| **constraint** | A rule the database enforces: `NOT NULL`, `UNIQUE`, `CHECK`, `PRIMARY KEY`, `FOREIGN KEY`. |
| **referential integrity** | Every foreign key points at a row that exists. |
| **cascade** | A foreign key option: when the parent row is deleted or updated, do the same to its children. |

## Querying

| Term | Meaning |
|---|---|
| **predicate** | A condition that's true, false or unknown: `price > 50`. |
| **projection** | Choosing columns (the `SELECT` list). |
| **filter** | Choosing rows (`WHERE`, `HAVING`). |
| **NULL** | "No value" or "unknown". Not zero, not empty. See [NULL](/sql-reference/null). |
| **three-valued logic** | SQL conditions can be true, false or **unknown** (when NULL is involved). |
| **join** | Combining rows from two tables where a condition matches. See [joins](/sql-reference/joins). |
| **inner / outer join** | Inner keeps only matches; outer (left, right, full) also keeps rows with no match, filling the gaps with NULL. |
| **aggregate** | A function over many rows that returns one value: `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`. |
| **grouping** | `GROUP BY`: one result row per distinct value, with aggregates per group. |
| **subquery** | A query inside another query. |
| **correlated subquery** | A subquery that refers to the outer query's current row, so it runs once per row (in principle). |
| **CTE** | Common table expression: a named subquery in a `WITH` clause. **Recursive** CTEs walk trees and graphs. |
| **window function** | A function that looks at a set of related rows (the **window**) without collapsing them: running totals, ranks. See [window functions](/sql-reference/window-functions). |
| **view** | A saved query that you can select from like a table. |
| **materialised view** | A view whose result is stored, and refreshed on demand. |
| **cardinality** | How many rows; or, for a column, how many distinct values. |

## Changing data safely

| Term | Meaning |
|---|---|
| **transaction** | A group of statements that succeed or fail together. See [transactions](/sql-reference/transactions). |
| **ACID** | Atomicity (all or nothing), consistency (constraints hold), isolation (transactions don't see each other's half-done work), durability (committed data survives a crash). |
| **commit / rollback** | Make a transaction's changes permanent / throw them away. |
| **isolation level** | How much concurrent transactions can see of each other: read committed, repeatable read, serializable. |
| **lock** | What a database uses to stop two transactions changing the same thing at once. |
| **deadlock** | Two transactions each waiting for a lock the other holds; the database kills one. |
| **upsert** | Insert, or update if the row already exists: `INSERT ... ON CONFLICT DO UPDATE`. |
| **migration** | A versioned script that changes the schema, kept in source control. See [migrations and backups](/sql-reference/migrations-and-backups). |

## Performance

| Term | Meaning |
|---|---|
| **index** | A separate, sorted structure that finds rows by a column's value without reading the whole table. See [indexes and query plans](/sql-reference/indexes-and-query-plans). |
| **B-tree** | The usual kind of index: sorted, good for `=`, `<`, `>`, `BETWEEN` and `ORDER BY`. |
| **covering index** | An index that contains every column a query needs, so the table itself isn't read. |
| **query plan** | How the engine will run a query, shown by `EXPLAIN`. |
| **sequential scan / full table scan** | Reading every row. Fine for small tables, slow for big ones. |
| **selectivity** | What fraction of rows a condition keeps. Indexes help most on selective conditions. |
| **N+1 problem** | One query for a list, then one more per item: slow. Use a join instead. |
| **normalisation** | Designing tables so each fact is stored once. See [schema design](/sql-reference/schema-design). |
| **denormalisation** | Storing a fact more than once on purpose, for speed. |

## Security

| Term | Meaning |
|---|---|
| **SQL injection** | An attack where user input changes the meaning of a query. See [SQL injection and parameters](/sql-reference/sql-injection-and-parameters). |
| **parameterised query** (prepared statement, bind variables) | A query with placeholders (`?`, `$1`, `@name`) whose values are sent separately, so they can never become SQL. |
| **least privilege** | Give each application account only the permissions it needs. |
| **role** | PostgreSQL's name for a user or group that can own objects and hold permissions. |
