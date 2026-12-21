---
title: Projection, sorting and paging
group: MongoDB
summary: Choosing fields with projections, computed fields, sorting on one or more fields, limit and skip, and fast keyset paging for big collections.
---
## Projection: which fields come back

The second argument to `find` lists fields to include (`1`) or exclude (`0`). `_id` is included unless you exclude it:

```js
db.customers.find({ country: "UK" }, { name: 1, city: 1 })
```

```text
[
  { _id: 1, name: 'Ada Lovelace', city: 'London' },
  { _id: 2, name: 'Alan Turing', city: 'Manchester' }
]
```

```js
db.customers.find({ country: "UK" }, { name: 1, city: 1, _id: 0 })
```

```text
[
  { name: 'Ada Lovelace', city: 'London' },
  { name: 'Alan Turing', city: 'Manchester' }
]
```

Or list fields to leave out, and get everything else:

```js
db.products.find({ _id: 4 }, { tags: 0, specs: 0 })
```

```text
[
  {
    _id: 4,
    name: '27-inch monitor',
    category: 'displays',
    price: Decimal128('249.00'),
    stock: 5
  }
]
```

You can't mix includes and excludes in one projection, except for excluding `_id`. Dot notation reaches into sub-documents:

```js
db.products.find({ specs: { $exists: true } }, { name: 1, "specs.resolution": 1, _id: 0 })
```

```text
[
  { name: 'Mechanical keyboard', specs: {} },
  { name: '27-inch monitor', specs: { resolution: '3840x2160' } }
]
```

The keyboard has `specs` but no `specs.resolution`, so it comes back with an empty `specs: {}` rather than without the field.

Projections can also compute values with aggregation expressions:

```js
db.orders.find(
  { customer_id: 1 },
  { _id: 1, lines: { $size: "$items" }, first_item: { $first: "$items.name" } }
).sort({ _id: 1 })
```

```text
[
  { _id: 1, lines: 2, first_item: 'Mechanical keyboard' },
  { _id: 3, lines: 2, first_item: 'Noise-cancelling headphones' },
  { _id: 10, lines: 1, first_item: 'Laptop stand' }
]
```

> [!TIP]
> Ask only for the fields you need. A list page that shows names and prices shouldn't pull every product's full description and specs over the network.

## Sorting

`sort` takes fields with `1` (ascending) or `-1` (descending), applied in order:

```js
db.products.find({}, { name: 1, category: 1, price: 1, _id: 0 }).sort({ category: 1, price: -1 })
```

```text
[
  {
    name: 'Laptop stand',
    category: 'accessories',
    price: Decimal128('34.99')
  },
  {
    name: 'Desk lamp',
    category: 'accessories',
    price: Decimal128('29.00')
  },
  {
    name: 'Cable organiser',
    category: 'accessories',
    price: Decimal128('9.99')
  },
  {
    name: 'Noise-cancelling headphones',
    category: 'audio',
    price: Decimal128('199.00')
  },
  {
    name: 'Portable speaker',
    category: 'audio',
    price: Decimal128('49.00')
  },
  {
    name: '27-inch monitor',
    category: 'displays',
    price: Decimal128('249.00')
  },
  {
    name: 'Mechanical keyboard',
    category: 'peripherals',
    price: Decimal128('89.00')
  },
  {
    name: 'Webcam',
    category: 'peripherals',
    price: Decimal128('59.90')
  },
  {
    name: 'USB-C hub',
    category: 'peripherals',
    price: Decimal128('39.99')
  },
  {
    name: 'Wireless mouse',
    category: 'peripherals',
    price: Decimal128('24.50')
  }
]
```

Strings sort by their bytes, so every capital letter comes before every lowercase one. For human ordering, pass a **collation**:

```js
db.letters.insertMany([{ w: "zebra" }, { w: "Apple" }, { w: "banana" }, { w: "Cherry" }]);
db.letters.find({}, { _id: 0 }).sort({ w: 1 }).toArray().map((d) => d.w)
```

```text
[ 'Apple', 'Cherry', 'banana', 'zebra' ]
```

```js
db.letters.find({}, { _id: 0 }).sort({ w: 1 }).collation({ locale: "en" }).toArray().map((d) => d.w)
```

```text
[ 'Apple', 'banana', 'Cherry', 'zebra' ]
```

> [!PITFALL]
> Without `sort`, MongoDB returns documents in whatever order is cheapest, which can change as data changes. If the order matters, sort, and include a unique field (usually `_id`) last so ties always come out the same way.

## Limit and skip

```js
db.products.find({}, { name: 1, price: 1, _id: 0 }).sort({ price: -1 }).limit(3)
```

```text
[
  { name: '27-inch monitor', price: Decimal128('249.00') },
  { name: 'Noise-cancelling headphones', price: Decimal128('199.00') },
  { name: 'Mechanical keyboard', price: Decimal128('89.00') }
]
```

`skip(n)` jumps past the first `n` results, which gives simple page numbers:

```js
const pageSize = 4, page = 2;
db.products.find({}, { name: 1 }).sort({ _id: 1 }).skip((page - 1) * pageSize).limit(pageSize)
```

```text
[
  { _id: 5, name: 'Laptop stand' },
  { _id: 6, name: 'Desk lamp' },
  { _id: 7, name: 'Noise-cancelling headphones' },
  { _id: 8, name: 'Webcam' }
]
```

That's fine for small collections. But the server still walks past every skipped document, so page 10,000 is slow, and if a document is added while someone pages, items shift between pages.

## Keyset paging

For big collections, remember the last value you showed and ask for the documents after it. With an index on the sort field this is equally fast on every page:

```js
db.orders.find({}, { ordered_at: 1 }).sort({ ordered_at: -1, _id: -1 }).limit(3)
```

```text
[
  { _id: 12, ordered_at: ISODate('2026-04-22T17:35:00.000Z') },
  { _id: 11, ordered_at: ISODate('2026-04-21T12:00:00.000Z') },
  { _id: 10, ordered_at: ISODate('2026-04-15T07:30:00.000Z') }
]
```

The last order on that page is order 10, placed at `2026-04-15T07:30`. The next page starts after it. Because two orders could share a time, the filter compares the time first and breaks ties with `_id`:

```js
const last = { at: ISODate("2026-04-15T07:30:00Z"), id: 10 };
db.orders.find(
  { $or: [
      { ordered_at: { $lt: last.at } },
      { ordered_at: last.at, _id: { $lt: last.id } }
  ] },
  { ordered_at: 1 }
).sort({ ordered_at: -1, _id: -1 }).limit(3)
```

```text
[
  { _id: 9, ordered_at: ISODate('2026-04-02T22:48:00.000Z') },
  { _id: 8, ordered_at: ISODate('2026-03-28T10:10:00.000Z') },
  { _id: 7, ordered_at: ISODate('2026-03-17T15:55:00.000Z') }
]
```

The client sends back the last `ordered_at` and `_id` it saw (often packed into one opaque "cursor" string), never a page number.

## Counting matches for a pager

```js
db.products.countDocuments({ category: "peripherals" })
```

```text
4
```

On a large collection, counting every match for "page 3 of 512" costs as much as reading them. Many sites show "next" and "previous" only, or count once and cache the number.

## Quick reference

| You want | Write |
|---|---|
| some fields | `find(f, { a: 1, b: 1 })` |
| without `_id` | `find(f, { a: 1, _id: 0 })` |
| all but some | `find(f, { big: 0 })` |
| newest first | `.sort({ created: -1, _id: -1 })` |
| first 10 | `.limit(10)` |
| page n (small data) | `.skip((n - 1) * size).limit(size)` |
| page after a value (big data) | filter `{ field: { $lt: last } }` plus the same sort |
