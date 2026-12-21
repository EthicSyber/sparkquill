---
title: JSON in SQL
group: Changing data and schema
summary: Storing JSON in SQLite (text with JSON functions) and PostgreSQL (jsonb), reading fields with -> and ->>, expanding arrays into rows, building JSON from queries, and indexing it.
---
Both engines can store JSON and reach inside it. It suits data whose shape varies or that you read and write as a whole: settings, event payloads, API responses. Data you filter, join and constrain belongs in real columns (see [schema design](/sql-reference/schema-design)).

## Storing it

Customer preferences, a different set of keys for each customer:

```sql
CREATE TABLE prefs (customer_id integer PRIMARY KEY REFERENCES customers(id), data jsonb NOT NULL);
```

```sql
CREATE TABLE prefs (customer_id INTEGER PRIMARY KEY REFERENCES customers(id), data TEXT NOT NULL CHECK (json_valid(data))) STRICT;
```

```sql
INSERT INTO prefs VALUES
 (1, '{"theme": "dark", "newsletter": true, "tags": ["maths", "engines"]}'),
 (2, '{"theme": "light", "newsletter": false, "tags": ["crypto"]}'),
 (3, '{"newsletter": true, "tags": ["compilers", "navy", "maths"], "address": {"city": "New York", "zip": "10001"}}');
```

PostgreSQL's `jsonb` parses and validates on the way in, and stores a binary form that's fast to query. SQLite stores JSON as `TEXT` (or, since 3.45, a binary form with `jsonb()`); the `CHECK (json_valid(data))` rejects text that isn't JSON:

```sql
INSERT INTO prefs VALUES (4, '{theme: dark}');
```

```text
Error: CHECK constraint failed: json_valid(data)
```

## Reading fields: -> and ->>

`->` returns JSON; `->>` returns a plain SQL value (text, number). Both work in PostgreSQL and in SQLite 3.38+:

```sql
SELECT customer_id,
       data ->> 'theme' AS theme,
       data -> 'address' ->> 'city' AS city
FROM prefs
ORDER BY customer_id;
```

```text
 customer_id | theme |   city
-------------+-------+----------
           1 | dark  | NULL
           2 | light | NULL
           3 | NULL  | New York
(3 rows)
```

A missing key gives NULL. Paths can go deeper: PostgreSQL also has `data #>> '{address,city}'`, and SQLite `json_extract(data, '$.address.city')`.

Filtering on a field:

```sql
SELECT customer_id FROM prefs WHERE (data ->> 'newsletter')::boolean ORDER BY customer_id;
```

```text
 customer_id
-------------
           1
           3
(2 rows)
```

```sql
SELECT customer_id FROM prefs WHERE data ->> 'newsletter' ORDER BY customer_id;
```

```text
 customer_id
-------------
           1
           3
(2 rows)
```

PostgreSQL's `->>` always returns text, so `'true'` needs a cast. SQLite's `->>` returns JSON `true` as the integer 1.

## Arrays into rows

Each tag as its own row, so you can group and count them:

```sql
SELECT tag, COUNT(*) AS customers
FROM prefs, jsonb_array_elements_text(data -> 'tags') AS tag
GROUP BY tag
ORDER BY customers DESC, tag;
```

```text
    tag    | customers
-----------+-----------
 maths     |         2
 compilers |         1
 crypto    |         1
 engines   |         1
 navy      |         1
(5 rows)
```

```sql
SELECT t.value AS tag, COUNT(*) AS customers
FROM prefs, json_each(prefs.data, '$.tags') AS t
GROUP BY t.value
ORDER BY customers DESC, tag;
```

```text
    tag    | customers
-----------+-----------
 maths     |         2
 compilers |         1
 crypto    |         1
 engines   |         1
 navy      |         1
(5 rows)
```

"Does the array contain this?" PostgreSQL has a containment operator, `@>`:

```sql
SELECT customer_id FROM prefs WHERE data @> '{"tags": ["maths"]}' ORDER BY customer_id;
```

```text
 customer_id
-------------
           1
           3
(2 rows)
```

In SQLite, use `EXISTS (SELECT 1 FROM json_each(data, '$.tags') WHERE value = 'maths')`.

## Building JSON from rows

Turn query results into JSON, for example to hand an API response straight to a client:

```sql
SELECT c.name, jsonb_agg(jsonb_build_object('order', o.id, 'status', o.status) ORDER BY o.id) AS orders
FROM customers AS c JOIN orders AS o ON o.customer_id = c.id
WHERE c.id IN (1, 3)
GROUP BY c.id, c.name
ORDER BY c.id;
```

```text
     name     |                                                  orders
--------------+---------------------------------------------------------------------------------------------------------
 Ada Lovelace | [{"order": 1, "status": "shipped"}, {"order": 3, "status": "shipped"}, {"order": 10, "status": "paid"}]
 Grace Hopper | [{"order": 4, "status": "cancelled"}, {"order": 6, "status": "shipped"}]
(2 rows)
```

```sql
SELECT c.name, json_group_array(json_object('order', o.id, 'status', o.status) ORDER BY o.id) AS orders
FROM customers AS c JOIN orders AS o ON o.customer_id = c.id
WHERE c.id IN (1, 3)
GROUP BY c.id, c.name
ORDER BY c.id;
```

```text
     name     |                                            orders
--------------+----------------------------------------------------------------------------------------------
 Ada Lovelace | [{"order":1,"status":"shipped"},{"order":3,"status":"shipped"},{"order":10,"status":"paid"}]
 Grace Hopper | [{"order":4,"status":"cancelled"},{"order":6,"status":"shipped"}]
(2 rows)
```

(`ORDER BY` inside an aggregate needs SQLite 3.44 or later. Without it, the order of the array isn't guaranteed.)

## Changing JSON

```sql
UPDATE prefs SET data = jsonb_set(data, '{theme}', '"dark"') WHERE customer_id = 2;
UPDATE prefs SET data = data - 'newsletter' WHERE customer_id = 3;
SELECT customer_id, data FROM prefs WHERE customer_id IN (2, 3) ORDER BY customer_id;
```

```text
 customer_id |                                            data
-------------+-------------------------------------------------------------------------------------------
           2 | {"tags": ["crypto"], "theme": "dark", "newsletter": false}
           3 | {"tags": ["compilers", "navy", "maths"], "address": {"zip": "10001", "city": "New York"}}
(2 rows)
```

```sql
UPDATE prefs SET data = json_set(data, '$.theme', 'dark') WHERE customer_id = 2;
UPDATE prefs SET data = json_remove(data, '$.newsletter') WHERE customer_id = 3;
SELECT customer_id, data FROM prefs WHERE customer_id IN (2, 3) ORDER BY customer_id;
```

```text
 customer_id |                                        data
-------------+-----------------------------------------------------------------------------------
           2 | {"theme":"dark","newsletter":false,"tags":["crypto"]}
           3 | {"tags":["compilers","navy","maths"],"address":{"city":"New York","zip":"10001"}}
(2 rows)
```

`jsonb` doesn't keep key order or spacing: it stores keys sorted by length, then alphabetically, and prints with a space after each `:` and `,`. SQLite keeps the keys in the order they were written, and its JSON functions return compact text with no spaces. Both are the same JSON; don't compare JSON as text.

## Indexing JSON

| Query | PostgreSQL | SQLite |
|---|---|---|
| one field, `=` or range | expression index `ON prefs ((data ->> 'theme'))` | expression index `ON prefs (data ->> 'theme')` |
| containment `@>`, key exists `?` | `CREATE INDEX ON prefs USING gin (data)` | (none: use a generated column with an index) |

If a field is queried all the time, promote it to a real column, possibly a [generated column](/sql-reference/tables-types-and-constraints) computed from the JSON.
