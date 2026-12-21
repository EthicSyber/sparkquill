---
title: Finding documents
group: MongoDB
summary: find and findOne, equality and comparison operators, $in, $and, $or and $not, $exists and $type, regular expressions, querying sub-documents, counting and distinct.
---
`find(filter, projection)` returns every document that matches the **filter**; `findOne` returns the first one, or `null`. The filter is itself a document: each field you list must match.

```js
db.products.find({ category: "audio" }, { name: 1, stock: 1, _id: 0 })
```

```text
[
  { name: 'Noise-cancelling headphones', stock: 9 },
  { name: 'Portable speaker', stock: 0 }
]
```

An empty filter `{}` matches everything. The second argument, the **projection**, picks which fields come back; [projection, sorting and paging](/nosql-reference/projection-sort-and-paging) covers it, and most examples here use it to keep the output short.

## Several conditions: AND

List several fields and a document must match all of them:

```js
db.products.find({ category: "peripherals", stock: 0 }, { name: 1, _id: 0 })
```

```text
[ { name: 'USB-C hub' } ]
```

## Comparison operators

| Operator | Means |
|---|---|
| `$eq`, `$ne` | equal, not equal |
| `$gt`, `$gte` | greater than, greater than or equal |
| `$lt`, `$lte` | less than, less than or equal |
| `$in`, `$nin` | equal to any value in a list, or none of them |

Operators go in a document in place of the value:

```js
db.products.find({ price: { $lt: Decimal128("30") } }, { name: 1, price: 1, _id: 0 })
```

```text
[
  { name: 'Wireless mouse', price: Decimal128('24.50') },
  { name: 'Desk lamp', price: Decimal128('29.00') },
  { name: 'Cable organiser', price: Decimal128('9.99') }
]
```

Two conditions on the same field share one document, which makes a range:

```js
db.orders.find(
  { ordered_at: { $gte: ISODate("2026-03-01"), $lt: ISODate("2026-04-01") } },
  { status: 1, ordered_at: 1 }
)
```

```text
[
  {
    _id: 6,
    ordered_at: ISODate('2026-03-03T13:30:00.000Z'),
    status: 'shipped'
  },
  {
    _id: 7,
    ordered_at: ISODate('2026-03-17T15:55:00.000Z'),
    status: 'paid'
  },
  {
    _id: 8,
    ordered_at: ISODate('2026-03-28T10:10:00.000Z'),
    status: 'shipped'
  }
]
```

`$gte` the first of the month and `$lt` the first of the next is the safe way to ask for "March": it can't miss the last second of 31 March the way `$lte: ISODate("2026-03-31")` would.

```js
db.orders.find({ status: { $in: ["paid", "pending"] } }, { status: 1, customer_id: 1 })
```

```text
[
  { _id: 7, customer_id: 5, status: 'paid' },
  { _id: 10, customer_id: 1, status: 'paid' },
  { _id: 11, customer_id: 8, status: 'pending' },
  { _id: 12, customer_id: 4, status: 'paid' }
]
```

> [!PITFALL]
> `$ne` and `$nin` also match documents where the field is **missing**. `db.customers.find({ city: { $ne: "Boston" } })` returns Radia Perlman, who has no city. Add `$exists: true` if you only want documents that have the field.

## OR, NOR and NOT

`$or` takes a list of filters and matches a document if any of them do:

```js
db.products.find(
  { $or: [{ stock: 0 }, { category: "displays" }] },
  { name: 1, stock: 1, category: 1, _id: 0 }
)
```

```text
[
  { name: 'USB-C hub', category: 'peripherals', stock: 0 },
  { name: '27-inch monitor', category: 'displays', stock: 5 },
  { name: 'Portable speaker', category: 'audio', stock: 0 }
]
```

`$and` is only needed when you must repeat a field or combine two `$or`s; otherwise listing fields already means AND. `$nor` matches documents where none of the filters match, and `$not` negates one operator expression:

```js
db.products.find({ stock: { $not: { $gt: 10 } } }, { name: 1, stock: 1, _id: 0 })
```

```text
[
  { name: 'USB-C hub', stock: 0 },
  { name: '27-inch monitor', stock: 5 },
  { name: 'Desk lamp', stock: 7 },
  { name: 'Noise-cancelling headphones', stock: 9 },
  { name: 'Webcam', stock: 3 },
  { name: 'Portable speaker', stock: 0 }
]
```

## Exists and type

```js
db.products.find({ tags: { $exists: false } }, { name: 1, _id: 0 })
```

```text
[ { name: 'Cable organiser' } ]
```

```js
db.orders.countDocuments({ shipped_at: { $exists: false } })
```

```text
5
```

`$type` matches by BSON type (`"string"`, `"double"`, `"int"`, `"long"`, `"decimal"`, `"date"`, `"array"`, `"object"`, `"null"`). See [documents and BSON types](/nosql-reference/documents-and-bson-types).

## Text patterns: `$regex`

```js
db.customers.find({ email: { $regex: "^a" } }, { name: 1, email: 1, _id: 0 })
```

```text
[
  { name: 'Ada Lovelace', email: 'ada@example.com' },
  { name: 'Alan Turing', email: 'alan@example.com' }
]
```

```js
db.products.find({ name: { $regex: "MOUSE", $options: "i" } }, { name: 1, _id: 0 })
```

```text
[ { name: 'Wireless mouse' } ]
```

A pattern anchored with `^` and case-sensitive can use an index; anything else reads every document. For searching words in text, use a text index or a search engine rather than regexes (see [indexes and explain](/nosql-reference/indexes-and-explain)).

> [!WARNING]
> Never build a regex from user input without escaping it. A pattern such as `(a+)+$` can take seconds to fail on a long string, and `.*` matches everything. See [NoSQL injection](/nosql-reference/nosql-injection).

## Inside sub-documents: dot notation

Put the path in quotes, joined with dots:

```js
db.products.find({ "specs.layout": "ISO" }, { name: 1, specs: 1, _id: 0 })
```

```text
[
  {
    name: 'Mechanical keyboard',
    specs: { layout: 'ISO', switches: 'brown' }
  }
]
```

Matching a whole sub-document instead (`{ specs: { layout: "ISO" } }`) only matches if the sub-document is *exactly* that, with the same fields in the same order, so it misses the keyboard, which also has `switches`. Use dot notation.

Arrays have their own rules (`tags: "wireless"` matches if *any* element is `"wireless"`); see [arrays and embedded documents](/nosql-reference/arrays-and-embedded-documents).

## Comparing two fields: `$expr`

A normal filter compares a field with a value. To compare two fields of the same document, use `$expr` with an aggregation expression:

```js
db.orders.find(
  { $expr: { $gt: [{ $size: "$items" }, 2] } },
  { customer_id: 1, item_count: { $size: "$items" } }
)
```

```text
[
  { _id: 5, customer_id: 4, item_count: 3 },
  { _id: 12, customer_id: 4, item_count: 3 }
]
```

## Counting and distinct values

```js
db.orders.countDocuments({ status: "shipped" })
```

```text
7
```

```js
db.products.distinct("category")
```

```text
[ 'accessories', 'audio', 'displays', 'peripherals' ]
```

```js
db.orders.distinct("customer_id", { status: { $ne: "cancelled" } })
```

```text
[
  1, 2, 3, 4,
  5, 7, 8
]
```

`estimatedDocumentCount()` reads the collection's size from metadata: instant on a huge collection, but it can't take a filter.

## findOne and a missing document

```js
db.customers.findOne({ email: "nobody@example.com" })
```

```text
null
```

`findOne` returns `null` when nothing matches, so check for it before you use the result. `find` returns an empty list instead.

## Quick reference

| You want | Filter |
|---|---|
| equals | `{ status: "paid" }` |
| not equal | `{ status: { $ne: "paid" } }` |
| range | `{ price: { $gte: a, $lt: b } }` |
| one of | `{ status: { $in: [...] } }` |
| either condition | `{ $or: [{...}, {...}] }` |
| field missing | `{ field: { $exists: false } }` |
| starts with | `{ name: { $regex: "^Mech" } }` |
| nested field | `{ "specs.layout": "ISO" }` |
| two fields compared | `{ $expr: { $gt: ["$a", "$b"] } }` |
