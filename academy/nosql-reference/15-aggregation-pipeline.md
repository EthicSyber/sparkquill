---
title: The aggregation pipeline
group: MongoDB
summary: Reports in MongoDB - $match, $group with $sum, $avg and $push, $project and $set, $sort and $limit, $unwind, $bucket, $facet, dates by month, and $out and $merge.
---
`find` returns documents as they are stored. For anything else, totals, averages, counts per group, reshaped documents, you use **`aggregate`**: a list of **stages**, each taking the documents from the stage before and passing new ones on.

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: { _id: "$status", orders: { $sum: 1 } } },
  { $sort: { orders: -1 } }
])
```

```text
[
  { _id: 'shipped', orders: 7 },
  { _id: 'paid', orders: 3 },
  { _id: 'pending', orders: 1 }
]
```

Read it top to bottom: keep the orders that weren't cancelled, group them by status counting one per order, sort the groups by count. `"$status"` with a dollar sign means "the value of the `status` field"; without the dollar it would be the text `status`.

## The stages you'll use most

| Stage | Does |
|---|---|
| `$match` | keep documents that match a filter (the same filters as `find`) |
| `$group` | one output document per distinct `_id`, with accumulators |
| `$project` | choose and compute fields; the output has only what you list |
| `$set` (`$addFields`) | add or replace fields, keeping all the others |
| `$unset` | remove fields |
| `$sort`, `$skip`, `$limit` | order and page |
| `$unwind` | one document per element of an array |
| `$count` | a single document with the number of documents |
| `$lookup` | join documents from another collection: see [$lookup and $unwind](/nosql-reference/lookup-and-unwind) |
| `$bucket` | group numbers into ranges |
| `$facet` | run several pipelines on the same input |
| `$out`, `$merge` | write the results to a collection |

## `$group` and accumulators

The `_id` of a `$group` is what to group by; every other field is an **accumulator**:

| Accumulator | Gives |
|---|---|
| `$sum: 1` | a count |
| `$sum: "$field"` | a total |
| `$avg`, `$min`, `$max` | average, smallest, largest |
| `$first`, `$last` | from the first or last document (sort before grouping) |
| `$push` | an array of every value |
| `$addToSet` | an array of distinct values |
| `$count: {}` | a count (same as `$sum: 1`) |

Products per category, with the cheapest price and the total stock:

```js
db.products.aggregate([
  { $group: {
      _id: "$category",
      products: { $sum: 1 },
      cheapest: { $min: "$price" },
      in_stock: { $sum: "$stock" }
  } },
  { $sort: { _id: 1 } }
])
```

```text
[
  {
    _id: 'accessories',
    products: 3,
    cheapest: Decimal128('9.99'),
    in_stock: 85
  },
  {
    _id: 'audio',
    products: 2,
    cheapest: Decimal128('49.00'),
    in_stock: 9
  },
  {
    _id: 'displays',
    products: 1,
    cheapest: Decimal128('249.00'),
    in_stock: 5
  },
  {
    _id: 'peripherals',
    products: 4,
    cheapest: Decimal128('24.50'),
    in_stock: 55
  }
]
```

`_id: null` puts every document in one group, for grand totals:

```js
db.products.aggregate([
  { $group: { _id: null, products: { $sum: 1 }, avg_price: { $avg: "$price" } } },
  { $project: { _id: 0, products: 1, avg_price: { $round: ["$avg_price", 2] } } }
])
```

```text
[ { products: 10, avg_price: Decimal128('78.44') } ]
```

Grouping by two fields uses a document as the `_id`:

```js
db.orders.aggregate([
  { $group: { _id: { customer: "$customer_id", status: "$status" }, n: { $sum: 1 } } },
  { $match: { "_id.customer": { $in: [1, 3] } } },
  { $sort: { "_id.customer": 1, "_id.status": 1 } }
])
```

```text
[
  { _id: { customer: 1, status: 'paid' }, n: 1 },
  { _id: { customer: 1, status: 'shipped' }, n: 2 },
  { _id: { customer: 3, status: 'cancelled' }, n: 1 },
  { _id: { customer: 3, status: 'shipped' }, n: 1 }
]
```

## `$unwind`: one document per array element

Order totals and product sales live inside the `items` arrays. `$unwind` turns an order with three items into three documents, one per item, each with the order's other fields:

```js
db.orders.aggregate([
  { $match: { _id: 1 } },
  { $unwind: "$items" },
  { $project: { _id: 1, product: "$items.name", qty: "$items.qty" } }
])
```

```text
[
  { _id: 1, product: 'Mechanical keyboard', qty: 1 },
  { _id: 1, product: 'Cable organiser', qty: 2 }
]
```

Then `$group` can add them up. Units sold and revenue per product, best sellers first:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $unwind: "$items" },
  { $group: {
      _id: "$items.name",
      units: { $sum: "$items.qty" },
      revenue: { $sum: { $multiply: ["$items.qty", "$items.unit_price"] } }
  } },
  { $sort: { revenue: -1 } },
  { $limit: 5 }
])
```

```text
[
  { _id: '27-inch monitor', units: 3, revenue: Decimal128('747.00') },
  {
    _id: 'Noise-cancelling headphones',
    units: 2,
    revenue: Decimal128('398.00')
  },
  {
    _id: 'Mechanical keyboard',
    units: 3,
    revenue: Decimal128('263.00')
  },
  { _id: 'Wireless mouse', units: 4, revenue: Decimal128('98.00') },
  { _id: 'Desk lamp', units: 3, revenue: Decimal128('87.00') }
]
```

Totals per order don't need `$unwind`, because array expressions can work inside one document. `$map` makes a line total for each item and `$sum` adds the array:

```js
db.orders.aggregate([
  { $match: { customer_id: 1 } },
  { $project: {
      ordered: { $dateToString: { date: "$ordered_at", format: "%Y-%m-%d" } },
      total: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } }
  } },
  { $sort: { ordered: 1 } }
])
```

```text
[
  { _id: 1, ordered: '2026-01-05', total: Decimal128('108.98') },
  { _id: 3, ordered: '2026-02-02', total: Decimal128('223.50') },
  { _id: 10, ordered: '2026-04-15', total: Decimal128('34.99') }
]
```

Inside `$map`, `$$i` (two dollar signs) is the variable for the current element.

## Grouping by month

Group by a date's year and month with `$dateTrunc` (or `$dateToString`):

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $set: { total: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } } },
  { $group: {
      _id: { $dateTrunc: { date: "$ordered_at", unit: "month" } },
      orders: { $sum: 1 },
      revenue: { $sum: "$total" }
  } },
  { $sort: { _id: 1 } },
  { $project: { _id: 0, month: { $dateToString: { date: "$_id", format: "%Y-%m" } }, orders: 1, revenue: 1 } }
])
```

```text
[
  { orders: 2, revenue: Decimal128('357.98'), month: '2026-01' },
  { orders: 2, revenue: Decimal128('317.46'), month: '2026-02' },
  { orders: 3, revenue: Decimal128('691.90'), month: '2026-03' },
  { orders: 4, revenue: Decimal128('464.48'), month: '2026-04' }
]
```

## Conditions inside a pipeline

`$cond` is if/then/else; `$switch` picks from several cases:

```js
db.products.aggregate([
  { $project: {
      _id: 0, name: 1, stock: 1,
      level: { $switch: {
        branches: [
          { case: { $eq: ["$stock", 0] }, then: "sold out" },
          { case: { $lt: ["$stock", 10] }, then: "low" }
        ],
        default: "ok"
      } }
  } },
  { $match: { level: { $ne: "ok" } } }
])
```

```text
[
  { name: 'USB-C hub', stock: 0, level: 'sold out' },
  { name: '27-inch monitor', stock: 5, level: 'low' },
  { name: 'Desk lamp', stock: 7, level: 'low' },
  { name: 'Noise-cancelling headphones', stock: 9, level: 'low' },
  { name: 'Webcam', stock: 3, level: 'low' },
  { name: 'Portable speaker', stock: 0, level: 'sold out' }
]
```

## Ranges: `$bucket`

```js
db.products.aggregate([
  { $bucket: {
      groupBy: "$price",
      boundaries: [0, 25, 50, 100, 1000],
      default: "other",
      output: { products: { $sum: 1 }, names: { $push: "$name" } }
  } }
])
```

```text
[
  {
    _id: 0,
    products: 2,
    names: [ 'Wireless mouse', 'Cable organiser' ]
  },
  {
    _id: 25,
    products: 4,
    names: [ 'USB-C hub', 'Laptop stand', 'Desk lamp', 'Portable speaker' ]
  },
  { _id: 50, products: 2, names: [ 'Mechanical keyboard', 'Webcam' ] },
  {
    _id: 100,
    products: 2,
    names: [ '27-inch monitor', 'Noise-cancelling headphones' ]
  }
]
```

Each bucket's `_id` is its lower bound: `25` means 25 up to (not including) 50.

## Several reports at once: `$facet`

```js
db.products.aggregate([
  { $facet: {
      by_category: [{ $sortByCount: "$category" }],
      sold_out: [{ $match: { stock: 0 } }, { $project: { _id: 0, name: 1 } }],
      total: [{ $count: "products" }]
  } }
])
```

```text
[
  {
    by_category: [
      { _id: 'peripherals', count: 4 },
      { _id: 'accessories', count: 3 },
      { _id: 'audio', count: 2 },
      { _id: 'displays', count: 1 }
    ],
    sold_out: [ { name: 'USB-C hub' }, { name: 'Portable speaker' } ],
    total: [ { products: 10 } ]
  }
]
```

## Saving the results

`$merge` writes the output into a collection, inserting or updating by `_id`. Run it on a schedule and the summary collection stays current without recomputing on every page view:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: { _id: "$customer_id", orders: { $sum: 1 }, last_order: { $max: "$ordered_at" } } },
  { $merge: { into: "customer_stats", whenMatched: "replace" } }
]);
db.customer_stats.find().sort({ orders: -1, _id: 1 }).limit(3)
```

```text
[
  {
    _id: 1,
    orders: 3,
    last_order: ISODate('2026-04-15T07:30:00.000Z')
  },
  {
    _id: 2,
    orders: 2,
    last_order: ISODate('2026-03-28T10:10:00.000Z')
  },
  {
    _id: 4,
    orders: 2,
    last_order: ISODate('2026-04-22T17:35:00.000Z')
  }
]
```

`$out` replaces the target collection completely instead.

## Making pipelines fast

- Put `$match` (and `$sort` if you can) **first**: they're the only stages that can use an index, and everything after them has fewer documents to handle.
- `$project` away big fields early if later stages don't need them.
- A `$group` or `$sort` that needs more than 100 MB of memory spills to disk, which is slow; a `$match` first usually avoids it.
- `db.orders.explain().aggregate([...])` shows whether the first stages used an index. See [indexes and explain](/nosql-reference/indexes-and-explain).

## Quick reference

| You want | Pipeline |
|---|---|
| count per value | `$group: { _id: "$f", n: { $sum: 1 } }` or `$sortByCount: "$f"` |
| total of a field | `$group: { _id: null, t: { $sum: "$f" } }` |
| per array element | `$unwind: "$arr"` then `$group` |
| total inside a document | `$sum: { $map: { input: "$arr", ... } }` |
| per month | `_id: { $dateTrunc: { date: "$d", unit: "month" } }` |
| if/else | `$cond: [test, a, b]` |
| ranges | `$bucket` |
| several reports | `$facet` |
| save results | `$merge`, `$out` |
