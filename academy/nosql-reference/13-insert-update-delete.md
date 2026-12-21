---
title: Insert, update and delete
group: MongoDB
summary: insertOne and insertMany, update operators ($set, $inc, $unset, $min, $max, $currentDate), updateMany, upserts, replaceOne, findOneAndUpdate, and deleting safely.
---
## Inserting

```js
db.products.insertOne({
  _id: 11, name: "Mouse mat", category: "accessories",
  price: Decimal128("7.50"), stock: 25, tags: ["cloth"]
})
```

```text
{ acknowledged: true, insertedId: 11 }
```

```js
db.products.insertMany([
  { _id: 12, name: "Monitor arm", category: "accessories", price: Decimal128("64.00"), stock: 4 },
  { _id: 13, name: "Microphone", category: "audio", price: Decimal128("79.00"), stock: 6 }
])
```

```text
{ acknowledged: true, insertedIds: { '0': 12, '1': 13 } }
```

Inserting a document whose `_id`, or any other field with a unique index, already exists fails. Product names are unique in the sample database:

```js
db.products.insertOne({ _id: 99, name: "Mouse mat", category: "accessories", price: Decimal128("7.50"), stock: 1 })
```

```text
MongoServerError: E11000 duplicate key error collection: shop.products index: name_1 dup key: { name: "Mouse mat" }
```

`insertMany` stops at the first error by default, keeping the documents before it. Pass `{ ordered: false }` to try every document and report all the failures at the end.

## Updating: operators, not whole documents

`updateOne(filter, update)` changes the first matching document; `updateMany` changes every match. The update is a document of **update operators**:

```js
db.products.updateOne({ _id: 2 }, { $set: { stock: 35, colour: "black" } })
```

```text
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 1,
  upsertedCount: 0
}
```

The reply says how many documents matched the filter and how many actually changed. `$set` creates a field that doesn't exist yet (`colour` here) and leaves every other field alone:

```js
db.products.findOne({ _id: 2 }, { tags: 0 })
```

```text
{
  _id: 2,
  name: 'Wireless mouse',
  category: 'peripherals',
  price: Decimal128('24.50'),
  stock: 35,
  colour: 'black'
}
```

| Operator | Does |
|---|---|
| `$set` | set fields (creates them if missing) |
| `$unset` | remove fields: `{ $unset: { colour: "" } }` |
| `$inc` | add to a number (use a negative to subtract) |
| `$mul` | multiply a number |
| `$min`, `$max` | set only if the new value is lower or higher |
| `$rename` | rename a field |
| `$currentDate` | set a field to the server's current time |
| `$setOnInsert` | set only when an upsert inserts |
| `$push`, `$addToSet`, `$pull`, `$pop` | change arrays: see [arrays and embedded documents](/nosql-reference/arrays-and-embedded-documents) |

### `$inc`: counting safely

Selling one mouse lowers the stock by one. `$inc` does it in one atomic step on the server, so two sales at the same moment both count:

```js
db.products.updateOne({ _id: 2 }, { $inc: { stock: -1 } });
db.products.findOne({ _id: 2 }).stock
```

```text
34
```

Reading the stock in your program, subtracting, and `$set`ting the result is a race: two requests both read 35 and both write 34, and one sale disappears.

To refuse a sale that would take stock below zero, put the check in the filter. If nothing matches, nothing changes:

```js
db.products.updateOne({ _id: 3, stock: { $gte: 1 } }, { $inc: { stock: -1 } })
```

```text
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 0,
  modifiedCount: 0,
  upsertedCount: 0
}
```

`matchedCount: 0` tells you the USB-C hub is sold out, and the stock never went negative.

### `updateMany`

```js
db.products.updateMany({ stock: 0 }, { $set: { on_order: true } })
```

```text
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 2,
  modifiedCount: 2,
  upsertedCount: 0
}
```

```js
db.products.updateMany({ category: "audio" }, { $mul: { price: Decimal128("0.9") } });
db.products.find({ category: "audio" }, { name: 1, price: 1, _id: 0 })
```

```text
[
  { name: 'Noise-cancelling headphones', price: Decimal128('179.100') },
  { name: 'Portable speaker', price: Decimal128('44.100') },
  { name: 'Microphone', price: Decimal128('71.100') }
]
```

A 10% discount on every audio product. Notice the new prices carry more decimal places; round them for display, or with `$round` in an update pipeline.

> [!WARNING]
> `updateMany({}, ...)` and `deleteMany({})` with an empty filter change **every document**. Run the same filter with `find` or `countDocuments` first and check the number.

### Updates computed from the document: pipelines

An update can also be an aggregation pipeline in square brackets, so new values can use the document's own fields:

```js
db.products.updateMany(
  { category: "audio" },
  [{ $set: { price: { $round: ["$price", 2] } } }]
);
db.products.find({ category: "audio" }, { name: 1, price: 1, _id: 0 })
```

```text
[
  { name: 'Noise-cancelling headphones', price: Decimal128('179.10') },
  { name: 'Portable speaker', price: Decimal128('44.10') },
  { name: 'Microphone', price: Decimal128('71.10') }
]
```

## Upserts

An **upsert** updates the matching document, or inserts one if nothing matches. It's how you write "create or update" in one atomic step:

```js
db.page_views.updateOne(
  { _id: "/products/keyboard" },
  { $inc: { views: 1 }, $setOnInsert: { first_seen: ISODate("2026-12-01T00:00:00Z") } },
  { upsert: true }
)
```

```text
{
  acknowledged: true,
  insertedId: '/products/keyboard',
  matchedCount: 0,
  modifiedCount: 0,
  upsertedCount: 1
}
```

```js
db.page_views.updateOne(
  { _id: "/products/keyboard" },
  { $inc: { views: 1 }, $setOnInsert: { first_seen: ISODate("2026-12-02T00:00:00Z") } },
  { upsert: true }
);
db.page_views.findOne()
```

```text
{
  _id: '/products/keyboard',
  first_seen: ISODate('2026-12-01T00:00:00.000Z'),
  views: 2
}
```

The first call inserted the document (`upsertedCount: 1`); the second matched it, added one, and left `first_seen` alone.

> [!PITFALL]
> Upsert on a field without a unique index can create duplicates: two requests that arrive together can both find nothing and both insert. Put a unique index on the field you upsert by (here it's `_id`, which is always unique).

## Replacing a whole document

`replaceOne` swaps the whole document (keeping `_id`). Any field you leave out is gone:

```js
db.products.replaceOne({ _id: 11 }, { name: "Mouse mat", category: "accessories", price: Decimal128("6.99"), stock: 25 });
db.products.findOne({ _id: 11 })
```

```text
{
  _id: 11,
  name: 'Mouse mat',
  category: 'accessories',
  price: Decimal128('6.99'),
  stock: 25
}
```

The `tags` field has disappeared. Prefer `$set` unless you really mean to replace everything.

## Update and get the document back

`findOneAndUpdate` changes one document and returns it, before or after the change. It's the way to take the next item from a queue or hand out the next number:

```js
db.counters.insertOne({ _id: "invoice", seq: 1000 });
db.counters.findOneAndUpdate({ _id: "invoice" }, { $inc: { seq: 1 } }, { returnDocument: "after" })
```

```text
{ _id: 'invoice', seq: 1001 }
```

## Deleting

```js
db.products.deleteOne({ _id: 13 })
```

```text
{ acknowledged: true, deletedCount: 1 }
```

```js
db.products.deleteMany({ _id: { $in: [11, 12] } })
```

```text
{ acknowledged: true, deletedCount: 2 }
```

Deleting can't be undone. In applications, many teams **soft-delete** instead: `$set: { deleted_at: new Date() }`, and filter `deleted_at: { $exists: false }` everywhere else, with a [TTL index](/nosql-reference/indexes-and-explain) to remove the documents for good later.

## Quick reference

| You want | Write |
|---|---|
| add one | `insertOne(doc)` |
| change fields | `updateOne(f, { $set: {...} })` |
| add 1 | `updateOne(f, { $inc: { n: 1 } })` |
| change many | `updateMany(f, update)` |
| create or update | `updateOne(f, update, { upsert: true })` |
| change and return | `findOneAndUpdate(f, update, { returnDocument: "after" })` |
| remove | `deleteOne(f)`, `deleteMany(f)` |
