---
title: $lookup and $unwind
group: MongoDB
summary: Joining collections in the aggregation pipeline - $lookup by field, $unwind with and without empty arrays, pipelines inside $lookup, $graphLookup for trees, and when to embed instead.
---
Documents in different collections refer to each other by id: an order's `customer_id` is a customer's `_id`. `$lookup` brings the referenced documents into the pipeline, the way a join does in SQL.

## A simple lookup

```js
db.orders.aggregate([
  { $match: { _id: 6 } },
  { $lookup: { from: "customers", localField: "customer_id", foreignField: "_id", as: "customer" } },
  { $project: { status: 1, customer: 1 } }
])
```

```text
[
  {
    _id: 6,
    status: 'shipped',
    customer: [
      {
        _id: 3,
        name: 'Grace Hopper',
        email: 'grace@example.com',
        city: 'New York',
        country: 'US',
        joined: ISODate('2025-03-22T00:00:00.000Z')
      }
    ]
  }
]
```

`$lookup` always produces an **array** (`as: "customer"`), because in general many documents can match. When you know there's at most one, follow it with `$unwind` to turn the one-element array into a plain sub-document:

```js
db.orders.aggregate([
  { $match: { status: "paid" } },
  { $lookup: { from: "customers", localField: "customer_id", foreignField: "_id", as: "customer" } },
  { $unwind: "$customer" },
  { $project: { _id: 1, customer: "$customer.name", city: "$customer.city" } },
  { $sort: { _id: 1 } }
])
```

```text
[
  { _id: 7, customer: 'Margaret Hamilton', city: 'Boston' },
  { _id: 10, customer: 'Ada Lovelace', city: 'London' },
  { _id: 12, customer: 'Linus Torvalds', city: 'Portland' }
]
```

## Keeping documents with no match

`$unwind` drops documents whose array is empty or missing, which makes it an inner join. To keep them, like a `LEFT JOIN`, write `{ $unwind: { path: "$orders", preserveNullAndEmptyArrays: true } }`.

To count matches you don't need `$unwind` at all. Customers and how many orders each has, including customers who never ordered:

```js
db.customers.aggregate([
  { $lookup: { from: "orders", localField: "_id", foreignField: "customer_id", as: "orders" } },
  { $project: { _id: 0, name: 1, orders: { $size: "$orders" } } },
  { $sort: { orders: -1, name: 1 } }
])
```

```text
[
  { name: 'Ada Lovelace', orders: 3 },
  { name: 'Alan Turing', orders: 2 },
  { name: 'Grace Hopper', orders: 2 },
  { name: 'Linus Torvalds', orders: 2 },
  { name: 'Barbara Liskov', orders: 1 },
  { name: 'Ken Thompson', orders: 1 },
  { name: 'Margaret Hamilton', orders: 1 },
  { name: 'Radia Perlman', orders: 0 }
]
```

`$size` of the looked-up array gives the count directly, with 0 for Radia Perlman, who has never ordered. To find only the customers with no orders, match on the empty array:

```js
db.customers.aggregate([
  { $lookup: { from: "orders", localField: "_id", foreignField: "customer_id", as: "orders" } },
  { $match: { orders: { $size: 0 } } },
  { $project: { _id: 0, name: 1, email: 1 } }
])
```

```text
[ { name: 'Radia Perlman', email: 'radia@example.com' } ]
```

## Looking up into arrays

`localField` can be a path through an array. Each order's items hold `product_id`s; looking them up brings back each product's current stock:

```js
db.orders.aggregate([
  { $match: { _id: 12 } },
  { $lookup: { from: "products", localField: "items.product_id", foreignField: "_id", as: "products" } },
  { $project: { _id: 0, products: { $map: { input: "$products", as: "p", in: { name: "$$p.name", stock: "$$p.stock" } } } } }
])
```

```text
[
  {
    products: [
      { name: 'Mechanical keyboard', stock: 12 },
      { name: 'Wireless mouse', stock: 40 },
      { name: 'Desk lamp', stock: 7 }
    ]
  }
]
```

## A pipeline inside the lookup

For conditions beyond "this field equals that field", give `$lookup` its own pipeline. `let` passes values from the outer document, used inside as `$$name`. Each customer with only their *open* orders (paid or pending), newest first:

```js
db.customers.aggregate([
  { $match: { _id: { $in: [1, 4, 8] } } },
  { $lookup: {
      from: "orders",
      let: { cid: "$_id" },
      pipeline: [
        { $match: { $expr: { $eq: ["$customer_id", "$$cid"] }, status: { $in: ["paid", "pending"] } } },
        { $sort: { ordered_at: -1 } },
        { $project: { _id: 1, status: 1 } }
      ],
      as: "open_orders"
  } },
  { $project: { _id: 0, name: 1, open_orders: 1 } }
])
```

```text
[
  {
    name: 'Ada Lovelace',
    open_orders: [ { _id: 10, status: 'paid' } ]
  },
  {
    name: 'Linus Torvalds',
    open_orders: [ { _id: 12, status: 'paid' } ]
  },
  {
    name: 'Barbara Liskov',
    open_orders: [ { _id: 11, status: 'pending' } ]
  }
]
```

## Trees: `$graphLookup`

Each staff member has a `manager_id`. `$graphLookup` follows that link repeatedly, so one stage finds a whole chain of managers (or everyone under someone):

```js
db.staff.aggregate([
  { $match: { name: "Jonas Berg" } },
  { $graphLookup: {
      from: "staff", startWith: "$manager_id", connectFromField: "manager_id",
      connectToField: "_id", as: "chain", depthField: "level"
  } },
  { $project: { _id: 0, name: 1, chain: { $sortArray: { input: "$chain", sortBy: { level: 1 } } } } },
  { $project: { name: 1, reports_up_to: "$chain.name" } }
])
```

```text
[
  {
    name: 'Jonas Berg',
    reports_up_to: [ 'Mei Chen', 'Priya Shah', 'Sam Rivera' ]
  }
]
```

```js
db.staff.aggregate([
  { $match: { name: "Priya Shah" } },
  { $graphLookup: { from: "staff", startWith: "$_id", connectFromField: "_id", connectToField: "manager_id", as: "team" } },
  { $project: { _id: 0, name: 1, team_size: { $size: "$team" }, payroll: { $sum: "$team.salary" } } }
])
```

```text
[ { name: 'Priya Shah', team_size: 4, payroll: 414000 } ]
```

## Lookup or embed?

`$lookup` works, but every one is extra work on every query. If you look the same thing up on almost every read, that's a sign it belongs **inside** the document, which is why the sample database copies each product's name into the order's items. Use references (and `$lookup` in reports) when the other data is large, changes often, or is shared by many documents. [Schema design](/nosql-reference/schema-design) walks through the choice.

> [!TIP]
> Index the `foreignField`. A `$lookup` on an unindexed field scans the whole other collection once per input document. `_id` is always indexed; `customer_id` in `orders` is indexed in the sample database for this reason.

## Quick reference

| You want | Write |
|---|---|
| join by field | `$lookup: { from, localField, foreignField, as }` |
| one match as a sub-document | `$lookup` then `$unwind: "$as"` |
| keep documents with no match | `$unwind: { path: "$as", preserveNullAndEmptyArrays: true }` |
| count matches | `$size: "$as"` |
| find those with no match | `$match: { as: { $size: 0 } }` |
| join with conditions | `$lookup: { from, let, pipeline, as }` |
| follow a chain of links | `$graphLookup` |
