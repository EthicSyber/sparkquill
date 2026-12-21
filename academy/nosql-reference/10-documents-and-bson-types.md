---
title: Documents and BSON types
group: MongoDB
summary: What a document is, field names and _id, ObjectId, the BSON types (strings, numbers, Decimal128, dates, arrays, null), missing versus null, and the 16 MB limit.
---
A **document** is a set of field-value pairs, written like a JavaScript object. Values can be plain values, other documents, or arrays of either. MongoDB stores documents as **BSON** (binary JSON), which adds the types JSON lacks: dates, several kinds of number, binary data and ids.

```js
db.notes.insertOne({
  _id: 1,
  title: "First note",
  pinned: false,
  words: 120,
  created: ISODate("2026-12-01T09:30:00Z"),
  tags: ["mongodb", "learning"],
  author: { name: "Ada", city: "London" }
})
```

```text
{ acknowledged: true, insertedId: 1 }
```

```js
db.notes.findOne({ _id: 1 })
```

```text
{
  _id: 1,
  title: 'First note',
  pinned: false,
  words: 120,
  created: ISODate('2026-12-01T09:30:00.000Z'),
  tags: [ 'mongodb', 'learning' ],
  author: { name: 'Ada', city: 'London' }
}
```

## `_id`

Every document has an `_id`, unique within its collection. It can be any type except an array. If you leave it out, MongoDB (or rather the driver) adds an **ObjectId**:

```js
db.notes.insertOne({ title: "No id given" }).insertedId instanceof ObjectId
```

```text
true
```

An ObjectId is 12 bytes: a 4-byte timestamp of when it was made, then 5 random bytes and a 3-byte counter. So ids made later sort later, and you can read the creation time back out:

```js
ObjectId("6942f1a0aa11bb22cc33dd44").getTimestamp()
```

```text
ISODate('2025-12-17T18:08:32.000Z')
```

Use your own `_id` when the data has a natural unique key (an ISBN, a username), and let MongoDB make one otherwise.

## The types you'll use

| Type | In mongosh | Notes |
|---|---|---|
| string | `"text"` | UTF-8 |
| 32-bit integer | `NumberInt(5)`, or a whole number from most drivers | |
| 64-bit integer | `NumberLong("5")` | counts that may pass 2 billion |
| double | `5.5`, and any number typed in mongosh | binary floating point: `0.1 + 0.2` isn't exactly `0.3` |
| Decimal128 | `Decimal128("19.99")` | exact decimals: use it for **money** |
| boolean | `true`, `false` | |
| date | `ISODate("2026-12-01T09:30:00Z")`, `new Date()` | milliseconds since 1970, always UTC |
| null | `null` | an explicit "no value" |
| array | `["a", "b"]` | can hold any types, including documents |
| embedded document | `{ name: "Ada" }` | |
| ObjectId | `ObjectId("...")` | |
| binary | `BinData(...)`, `UUID("...")` | |

`$type` asks what type a field is, so you can find documents where a value was stored wrongly:

```js
db.products.find({ price: { $type: "decimal" } }).count()
```

```text
10
```

```js
db.mixed.insertMany([
  { _id: 1, qty: 5 },
  { _id: 2, qty: "5" },
  { _id: 3, qty: NumberLong("5") }
]);
db.mixed.find({ qty: 5 }, { _id: 1 })
```

```text
[ { _id: 1 }, { _id: 3 } ]
```

The string `"5"` doesn't match the number `5`, but the 64-bit `5` does: numbers of different types compare by value, strings and numbers never do. A form that sends every value as text is a common source of "missing" documents.

> [!PITFALL]
> In mongosh, a number you type is a **double**, even `5`. Drivers differ: Python's `5` becomes a 32-bit or 64-bit integer. Mixed number types usually compare fine, but they make `$type` queries and schema validation surprising. Pick one type per field and stick to it.

## Money: Decimal128, not doubles

```js
db.money.insertOne({ _id: 1, d: 0.1, dec: Decimal128("0.1") });
db.money.aggregate([{ $project: {
  _id: 0,
  double_sum: { $add: ["$d", 0.2] },
  decimal_sum: { $add: ["$dec", Decimal128("0.2")] }
} }])
```

```text
[ { double_sum: 0.30000000000000004, decimal_sum: Decimal128('0.3') } ]
```

A double can't store `0.1` exactly, so sums drift. `Decimal128` stores decimal digits, so `0.1 + 0.2` is `0.3`. The sample database stores every price as `Decimal128` for this reason. (Another common choice is to store whole cents as integers: `8900` for 89.00.)

## Dates

Dates are stored as UTC milliseconds. `ISODate("2026-12-01")` means midnight UTC. Store times in UTC and convert to a local time zone only for display; the aggregation operators take a `timezone` option when you need to group by local day:

```js
db.orders.aggregate([
  { $match: { _id: 9 } },
  { $project: {
      _id: 0,
      utc: { $dateToString: { date: "$ordered_at", format: "%Y-%m-%d %H:%M" } },
      london: { $dateToString: { date: "$ordered_at", format: "%Y-%m-%d %H:%M", timezone: "Europe/London" } },
      sydney: { $dateToString: { date: "$ordered_at", format: "%Y-%m-%d %H:%M", timezone: "Australia/Sydney" } }
  } }
])
```

```text
[
  {
    utc: '2026-04-02 22:48',
    london: '2026-04-02 23:48',
    sydney: '2026-04-03 09:48'
  }
]
```

Order 9 was placed late on 2 April in UTC, which was already 3 April in Sydney. A daily report that ignores time zones puts it on the wrong day.

> [!PITFALL]
> Don't store dates as strings such as `"02/04/2026"`. They sort wrongly, can't be compared with `$gte`, and nobody can tell 2 April from 4 February. If you must use strings, use ISO 8601 (`"2026-04-02"`), which at least sorts correctly.

## Missing versus null

A field can be **missing** (not in the document at all) or present with the value **null**. A query for `null` matches both; `$exists` tells them apart:

```js
db.people.insertMany([
  { _id: 1, name: "has a city", city: "Oslo" },
  { _id: 2, name: "city is null", city: null },
  { _id: 3, name: "no city field" }
]);
db.people.find({ city: null }, { name: 1, _id: 0 })
```

```text
[ { name: 'city is null' }, { name: 'no city field' } ]
```

```js
db.people.find({ city: { $exists: false } }, { name: 1, _id: 0 })
```

```text
[ { name: 'no city field' } ]
```

```js
db.people.find({ city: { $type: "null" } }, { name: 1, _id: 0 })
```

```text
[ { name: 'city is null' } ]
```

In the sample database, Radia Perlman has no `city` field at all, and an order has no `shipped_at` until it ships.

## Field names and limits

- Field names are case-sensitive: `Name` and `name` are different fields.
- Avoid `.` and a leading `$` in field names: they collide with dot notation and operators.
- A document can be at most **16 MB**, and nesting at most 100 levels deep. A document that keeps growing (every page view appended to an array, say) will eventually hit the limit; see [schema design](/nosql-reference/schema-design).
- Field order is kept as you wrote it, but don't rely on it for meaning.
