---
title: Indexes and explain
group: MongoDB
summary: Why queries get slow, single-field and compound indexes, the equality-sort-range rule, unique, partial, TTL and text indexes, reading explain output, and what indexes cost.
---
Without an index, MongoDB answers a query by reading **every document** in the collection (a `COLLSCAN`). With 12 orders nobody notices; with 10 million, every query takes seconds. An **index** is a sorted list of one or more fields' values, each pointing at its document, so the server can jump straight to the matches (an `IXSCAN`).

## A collection big enough to notice

This makes 100,000 login events for 500 users over 100 days. The values come from arithmetic rather than random numbers, so you get exactly the same data:

```js
const docs = [];
for (let i = 0; i < 100000; i++) {
  docs.push({
    user: "user" + (i * 7919 % 500),
    ok: i % 9 !== 0,
    ip: "198.51.100." + (i * 31 % 250),
    at: new Date(Date.UTC(2026, 8, 1) + i * 86400000 / 1000)
  });
}
db.events.insertMany(docs);
db.events.countDocuments()
```

```text
100000
```

## Reading `explain`

`explain("executionStats")` runs the query and reports how. The full output is long; these are the fields that matter:

```js
function plan(cursor) {
  const e = cursor.explain("executionStats");
  const stages = [];
  for (let s = e.queryPlanner.winningPlan.queryPlan ?? e.queryPlanner.winningPlan; s; s = s.inputStage) stages.push(s.stage);
  return { stages: stages.join(" <- "), returned: e.executionStats.nReturned,
           keysExamined: e.executionStats.totalKeysExamined, docsExamined: e.executionStats.totalDocsExamined };
}
plan(db.events.find({ user: "user42" }))
```

```text
{
  stages: 'COLLSCAN',
  returned: 200,
  keysExamined: 0,
  docsExamined: 100000
}
```

`COLLSCAN` and `docsExamined: 100000` for 200 results: the server read the whole collection. (The small `plan` helper only pulls those fields out of the explain document; in Compass, the Explain tab shows the same thing as a diagram.)

## Single-field indexes

```js
db.events.createIndex({ user: 1 })
```

```text
user_1
```

```js
plan(db.events.find({ user: "user42" }))
```

```text
{
  stages: 'FETCH <- IXSCAN',
  returned: 200,
  keysExamined: 200,
  docsExamined: 200
}
```

`IXSCAN` then `FETCH`: 200 index entries, 200 documents, nothing wasted. The `1` means ascending; for a single field the direction doesn't matter, because the index can be read either way.

## Compound indexes and the ESR rule

Real queries filter on one field and sort or range on another: "user42's failed logins, newest first". A **compound index** covers several fields in order. The rule for choosing that order is **E-S-R**: fields tested for **E**quality first, then the field you **S**ort by, then fields with a **R**ange.

```js
db.events.createIndex({ user: 1, ok: 1, at: -1 });
db.events.dropIndex("user_1")
```

```text
{ nIndexesWas: 3, ok: 1 }
```

```js
plan(db.events.find({ user: "user42", ok: false }).sort({ at: -1 }).limit(5))
```

```text
{
  stages: 'LIMIT <- FETCH <- IXSCAN',
  returned: 5,
  keysExamined: 5,
  docsExamined: 5
}
```

The server walked the index straight to `user42`'s failed logins, already in date order, and stopped after 5: no sort step, nothing extra read. Compare an index in the wrong order, with the date first:

```js
db.events.createIndex({ at: -1, user: 1 })
```

```text
at_-1_user_1
```

```js
plan(db.events.find({ user: "user42", ok: false }).sort({ at: -1 }).limit(5).hint({ at: -1, user: 1 }))
```

```text
{
  stages: 'LIMIT <- FETCH <- IXSCAN',
  returned: 5,
  keysExamined: 18982,
  docsExamined: 18982
}
```

(`hint` forces a particular index, for comparisons like this one.) It had to walk the index from the newest event backwards and fetch each document to check its user and `ok`, reading 18,982 entries to find five matches. Same query, same data, nearly 4,000 times the work.

A compound index also serves queries on its **leading fields**: `{ user: 1, ok: 1, at: -1 }` helps a query on `user` alone, and on `user` and `ok`, but not on `ok` or `at` alone.

```js
db.events.dropIndex({ at: -1, user: 1 })
```

```text
{ nIndexesWas: 3, ok: 1 }
```

## Covered queries

If the index holds every field the query filters on and returns, the server never opens the documents at all:

```js
plan(db.events.find({ user: "user42", ok: false }, { _id: 0, user: 1, at: 1 }).sort({ at: -1 }).limit(5))
```

```text
{
  stages: 'LIMIT <- PROJECTION_COVERED <- IXSCAN',
  returned: 5,
  keysExamined: 5,
  docsExamined: 0
}
```

`docsExamined: 0`: a **covered query**, answered from the index alone. Note `_id: 0`: `_id` isn't in the index, so returning it would mean fetching the document.

## Other kinds of index

| Kind | Create with | Use it for |
|---|---|---|
| unique | `createIndex({ email: 1 }, { unique: true })` | refuse duplicates: usernames, emails |
| partial | `{ partialFilterExpression: { ok: false } }` | index only the documents you query: smaller and faster |
| sparse | `{ sparse: true }` | skip documents that lack the field |
| TTL | `createIndex({ at: 1 }, { expireAfterSeconds: 86400 })` | delete documents automatically a set time after a date |
| multikey | any index on an array field | `tags: "x"` queries; made automatically |
| text | `createIndex({ name: "text", description: "text" })` | word search with `$text` |
| wildcard | `createIndex({ "specs.$**": 1 })` | sub-documents whose fields vary |
| 2dsphere | `createIndex({ location: "2dsphere" })` | "near me" queries on coordinates |

A partial index on the failed logins alone holds one entry per failed login instead of one per event:

```js
db.events.createIndex({ ip: 1, at: -1 }, { partialFilterExpression: { ok: false }, name: "failed_by_ip" });
db.events.countDocuments({ ok: false })
```

```text
11112
```

So the index has 11,112 entries rather than 100,000. A partial index is only used when the query includes its condition (`ok: false` here).

A **TTL index** makes the server delete each document once its date field is older than the limit, checked about once a minute. It's the standard way to expire sessions, password-reset tokens and old logs:

```js
db.sessions.createIndex({ created: 1 }, { expireAfterSeconds: 3600 })
```

```text
created_1
```

## What indexes cost

Every index makes reads faster and writes slower: each insert, update and delete must also update every index on the collection, and indexes take memory and disk. So:

- Index the fields your important queries filter and sort on, using ESR order.
- One compound index often replaces several single-field ones; drop indexes made redundant by a compound index that starts with the same fields.
- Check which indexes are used: `db.events.aggregate([{ $indexStats: {} }])` counts how often each one has been used since the server started.
- Watch for slow queries: the profiler (`db.setProfilingLevel(1, { slowms: 100 })`) records every query slower than 100 ms in `db.system.profile`.

```js
db.events.getIndexes().map((i) => i.name)
```

```text
[ '_id_', 'user_1_ok_1_at_-1', 'failed_by_ip' ]
```

## Quick reference

| You want | Write |
|---|---|
| see how a query runs | `.explain("executionStats")` |
| it scans everything | stage `COLLSCAN`, `docsExamined` ≈ collection size |
| it uses an index | stage `IXSCAN`, `keysExamined` ≈ `nReturned` |
| filter + sort | compound index, Equality, Sort, Range order |
| no duplicates | `{ unique: true }` |
| expire documents | `{ expireAfterSeconds: n }` on a date field |
| list / drop | `getIndexes()`, `dropIndex(name)` |
