---
title: "N2: The shop's sales report"
group: "Part 1: Documents"
summary: Turn the shop's orders into a monthly sales report with the aggregation pipeline - order totals from embedded items, $group by month, best sellers with $unwind, customer names with $lookup, category shares with $setWindowFields, and a summary collection kept fresh with $merge.
labs: [linux-pipes-and-text]
---
## What you'll build

The shop owner wants a report: sales per month, the best-selling products, the best customers, and how revenue splits across categories. The data is the [shop sample database](/nosql-reference/sample-database), where each order holds its items. By the end, one script prints this, and saves the monthly figures for a dashboard:

```text
SALES BY MONTH
  2026-01   2 orders    357.98
  2026-02   2 orders    317.46
  2026-03   3 orders    691.90
  2026-04   4 orders    464.48
BEST SELLERS
  27-inch monitor               3 sold    747.00
  Noise-cancelling headphones   2 sold    398.00
  Mechanical keyboard           3 sold    263.00
TOP CUSTOMERS
  Margaret Hamilton    1 orders    583.00
  Ada Lovelace         3 orders    367.47
  Alan Turing          2 orders    298.00
SHARE BY CATEGORY
  displays        747.00  40.8%
  audio           447.00  24.4%
  peripherals     420.90  23.0%
  accessories     216.92  11.8%
monthly_sales: 4 months saved
```

## What you'll learn

- The **aggregation pipeline**: documents flowing through stages
- `$match`, `$group` and accumulators (`$sum`, `$avg`, `$max`)
- Computing inside a document with `$map` and `$sum`
- `$unwind` to work with each array element on its own
- `$lookup` to bring in customers and products
- Grouping by month with `$dateToString`
- Shares of a total with `$setWindowFields`
- `$facet` for several answers in one query, and `$merge` to save results

You'll need the setup from [N0](/tracks/nosql-foundations/n00-setup), with the shop database loaded.

## Step 1: what an order looks like

Every question in the report is about money, and the money is inside the `items` array of each order:

```js
db.orders.findOne({ _id: 5 }, { items: 1, status: 1 })
```

```text
{
  _id: 5,
  status: 'shipped',
  items: [
    {
      product_id: 5,
      name: 'Laptop stand',
      qty: 1,
      unit_price: Decimal128('34.99')
    },
    {
      product_id: 6,
      name: 'Desk lamp',
      qty: 1,
      unit_price: Decimal128('29.00')
    },
    {
      product_id: 9,
      name: 'Cable organiser',
      qty: 3,
      unit_price: Decimal128('9.99')
    }
  ]
}
```

There's no `total` field. Storing one would duplicate information (and could disagree with the items), so the report computes it.

## Step 2: a total for each order

`find` can only return what's stored. The **aggregation pipeline** can compute: it's a list of stages, and documents flow through them in order. Here, one stage, `$project`, computes a total:

```js
db.orders.aggregate([
  { $match: { customer_id: 4 } },
  { $project: {
      total: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } }
  } }
])
```

```text
[
  { _id: 12, total: Decimal128('171.50') },
  { _id: 5, total: Decimal128('93.96') }
]
```

Read the expression from the inside out:

- `$map` goes through `items`, calling each element `i`, and makes a new array of `qty × unit_price`. Inside, `$$i` (two dollar signs) is the variable; `"$items"` (one dollar sign) is a field of the order.
- `$sum` adds that array up.

The prices are `Decimal128`, so the totals are exact: 34.99 + 29.00 + 3 × 9.99 is exactly 93.96.

## Step 3: sales by month

`$group` collapses many documents into one per group. Its `_id` says what to group by, and the other fields are **accumulators** that combine the group's values. Grouping by the month of `ordered_at`:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: {
      _id: { $dateToString: { date: "$ordered_at", format: "%Y-%m" } },
      orders: { $sum: 1 },
      revenue: { $sum: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } },
      biggest: { $max: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } }
  } },
  { $sort: { _id: 1 } }
])
```

```text
[
  {
    _id: '2026-01',
    orders: 2,
    revenue: Decimal128('357.98'),
    biggest: Decimal128('249.00')
  },
  {
    _id: '2026-02',
    orders: 2,
    revenue: Decimal128('317.46'),
    biggest: Decimal128('223.50')
  },
  {
    _id: '2026-03',
    orders: 3,
    revenue: Decimal128('691.90'),
    biggest: Decimal128('583.00')
  },
  {
    _id: '2026-04',
    orders: 4,
    revenue: Decimal128('464.48'),
    biggest: Decimal128('199.00')
  }
]
```

`$sum: 1` counts documents; `$sum` of an expression adds it up; `$max` keeps the largest. The `$match` first drops the cancelled order, so it doesn't count as revenue.

The order-total expression is now written three times. In a script you'd keep it in a variable, which is exactly what the project does:

```js
const orderTotal = { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } };
// ... revenue: { $sum: orderTotal }, biggest: { $max: orderTotal }
```

> [!TIP]
> Build a pipeline one stage at a time, running it after each stage to see what the next one will receive. MongoDB Compass's aggregation builder shows the output of every stage side by side.

## Step 4: best sellers

To count units per product, each item needs to be its own document. `$unwind` does that: an order with three items becomes three documents, each carrying one item and the rest of the order:

```js
db.orders.aggregate([
  { $match: { _id: 5 } },
  { $unwind: "$items" },
  { $project: { status: 1, item: "$items.name", qty: "$items.qty" } }
])
```

```text
[
  { _id: 5, status: 'shipped', item: 'Laptop stand', qty: 1 },
  { _id: 5, status: 'shipped', item: 'Desk lamp', qty: 1 },
  { _id: 5, status: 'shipped', item: 'Cable organiser', qty: 3 }
]
```

Then `$group` by the product's name:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $unwind: "$items" },
  { $group: {
      _id: "$items.name",
      units: { $sum: "$items.qty" },
      revenue: { $sum: { $multiply: ["$items.qty", "$items.unit_price"] } }
  } },
  { $sort: { revenue: -1, _id: 1 } },
  { $limit: 3 }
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
  }
]
```

The keyboard sold 3 units for 263.00, not 3 × 89.00 = 267.00: one was sold at 85.00 during a sale. Using the `unit_price` stored in each order, rather than today's product price, is what makes the report match what customers paid.

## Step 5: customer names with `$lookup`

Orders store `customer_id`, not the customer's name. `$lookup` brings in the matching customer documents, as an array; `$unwind` turns the one-element array into a plain sub-document:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: {
      _id: "$customer_id",
      orders: { $sum: 1 },
      spent: { $sum: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } }
  } },
  { $sort: { spent: -1 } },
  { $limit: 3 },
  { $lookup: { from: "customers", localField: "_id", foreignField: "_id", as: "customer" } },
  { $unwind: "$customer" },
  { $project: { _id: 0, name: "$customer.name", orders: 1, spent: 1 } }
])
```

```text
[
  { orders: 1, spent: Decimal128('583.00'), name: 'Margaret Hamilton' },
  { orders: 3, spent: Decimal128('367.47'), name: 'Ada Lovelace' },
  { orders: 2, spent: Decimal128('298.00'), name: 'Alan Turing' }
]
```

Notice the order of the stages: group and limit **first**, then look up three customers. Looking up all eleven orders' customers before grouping would give the same answer with more work. [$lookup and $unwind](/nosql-reference/lookup-and-unwind) covers more join patterns.

## Step 6: share of revenue by category

The items don't store the product's category, so look up each item's product. Then, to turn revenue into a percentage, every group needs the grand total. `$setWindowFields` with no partition adds a field computed over **all** the documents, without collapsing them:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $unwind: "$items" },
  { $lookup: { from: "products", localField: "items.product_id", foreignField: "_id", as: "product" } },
  { $unwind: "$product" },
  { $group: { _id: "$product.category", revenue: { $sum: { $multiply: ["$items.qty", "$items.unit_price"] } } } },
  { $setWindowFields: { output: { all: { $sum: "$revenue" } } } },
  { $project: { revenue: 1, share: { $round: [{ $multiply: [{ $divide: ["$revenue", "$all"] }, 100] }, 1] } } },
  { $sort: { revenue: -1 } }
])
```

```text
[
  {
    _id: 'displays',
    revenue: Decimal128('747.00'),
    share: Decimal128('40.8')
  },
  {
    _id: 'audio',
    revenue: Decimal128('447.00'),
    share: Decimal128('24.4')
  },
  {
    _id: 'peripherals',
    revenue: Decimal128('420.90'),
    share: Decimal128('23.0')
  },
  {
    _id: 'accessories',
    revenue: Decimal128('216.92'),
    share: Decimal128('11.8')
  }
]
```

The shares add up to 100%, and the revenues to 1,831.82, the same as the months in Step 3: a quick way to check two pipelines against each other.

## Step 7: several answers at once

`$facet` runs several pipelines over the same input and returns one document with a field per pipeline. A dashboard can fetch its numbers in one round trip:

```js
db.orders.aggregate([
  { $facet: {
      by_status: [{ $sortByCount: "$status" }],
      first_and_last: [{ $group: { _id: null, first: { $min: "$ordered_at" }, last: { $max: "$ordered_at" } } }, { $project: { _id: 0 } }],
      average_items: [{ $group: { _id: null, avg: { $avg: { $size: "$items" } } } }, { $project: { _id: 0, avg: { $round: ["$avg", 2] } } }]
  } }
])
```

```text
[
  {
    by_status: [
      { _id: 'shipped', count: 7 },
      { _id: 'paid', count: 3 },
      { _id: 'pending', count: 1 },
      { _id: 'cancelled', count: 1 }
    ],
    first_and_last: [
      {
        first: ISODate('2026-01-05T09:12:00.000Z'),
        last: ISODate('2026-04-22T17:35:00.000Z')
      }
    ],
    average_items: [ { avg: 1.67 } ]
  }
]
```

## Step 8: save the monthly figures

A dashboard shouldn't recompute every order on every page view. `$merge` writes a pipeline's output into a collection, replacing documents with the same `_id` and inserting new ones, so running it again (say, every night) brings the summary up to date:

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: {
      _id: { $dateToString: { date: "$ordered_at", format: "%Y-%m" } },
      orders: { $sum: 1 },
      revenue: { $sum: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } }
  } },
  { $merge: { into: "monthly_sales", whenMatched: "replace", whenNotMatched: "insert" } }
]);
db.monthly_sales.find().sort({ _id: 1 })
```

```text
[
  { _id: '2026-01', orders: 2, revenue: Decimal128('357.98') },
  { _id: '2026-02', orders: 2, revenue: Decimal128('317.46') },
  { _id: '2026-03', orders: 3, revenue: Decimal128('691.90') },
  { _id: '2026-04', orders: 4, revenue: Decimal128('464.48') }
]
```

Each month's `_id` is its `"YYYY-MM"` text, so re-running replaces the month instead of adding a duplicate.

## Practice

**1.** What's the average order value, ignoring cancelled orders? Round it to 2 decimal places.

:::hint
Group with `_id: null` (everything in one group) and `$avg` the order total.
:::

:::solution
```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },
  { $group: { _id: null, avg: { $avg: { $sum: { $map: { input: "$items", as: "i", in: { $multiply: ["$$i.qty", "$$i.unit_price"] } } } } } } },
  { $project: { _id: 0, average_order: { $round: ["$avg", 2] } } }
])
```

```text
[ { average_order: Decimal128('166.53') } ]
```
:::

**2.** For each status, how many orders and how many items in total?

:::solution
```js
db.orders.aggregate([
  { $group: { _id: "$status", orders: { $sum: 1 }, items: { $sum: { $sum: "$items.qty" } } } },
  { $sort: { orders: -1, _id: 1 } }
])
```

```text
[
  { _id: 'shipped', orders: 7, items: 16 },
  { _id: 'paid', orders: 3, items: 8 },
  { _id: 'cancelled', orders: 1, items: 2 },
  { _id: 'pending', orders: 1, items: 1 }
]
```

`"$items.qty"` on an array of documents gives an array of every item's `qty`, which `$sum` adds up.
:::

**3.** Which customers have never placed an order? (Start from `customers`.)

:::hint
`$lookup` the orders for each customer and keep those whose array is empty.
:::

:::solution
```js
db.customers.aggregate([
  { $lookup: { from: "orders", localField: "_id", foreignField: "customer_id", as: "orders" } },
  { $match: { orders: { $size: 0 } } },
  { $project: { _id: 0, name: 1 } }
])
```

```text
[ { name: 'Radia Perlman' } ]
```
:::

**4.** Which products appear in more than one order? Show each name and the number of orders.

:::solution
```js
db.orders.aggregate([
  { $unwind: "$items" },
  { $group: { _id: "$items.name", orders: { $addToSet: "$_id" } } },
  { $project: { orders: { $size: "$orders" } } },
  { $match: { orders: { $gt: 1 } } },
  { $sort: { orders: -1, _id: 1 } }
])
```

```text
[
  { _id: 'Cable organiser', orders: 3 },
  { _id: 'Mechanical keyboard', orders: 3 },
  { _id: 'Wireless mouse', orders: 3 },
  { _id: '27-inch monitor', orders: 2 },
  { _id: 'Desk lamp', orders: 2 },
  { _id: 'Laptop stand', orders: 2 },
  { _id: 'Noise-cancelling headphones', orders: 2 }
]
```

`$addToSet` collects each order's `_id` once, so an order with two of the same product still counts once.
:::

## Project solution

> [!PROJECT]
> Write `report.js`, which prints the four sections of the report (sales by month, the three best sellers, the three best customers, and the share of revenue by category) as aligned text, and saves the monthly figures to `monthly_sales` with `$merge`. Keep a copy of `shop.js` next to it, save a checked run as `expected.txt`, and write `check.sh` to rebuild the database and compare.

:::hint
Keep the repeated pieces in variables: `orderTotal`, and `notCancelled` for the `$match` stage. `.forEach` on the result of `aggregate` lets you print one line per document. `padStart` and `padEnd` line up columns.
:::

:::solution Project solution
`report.js`:

```js
// report.js: the shop's sales report. Run: mongosh --quiet shop report.js
const lineTotal = { $multiply: ["$$i.qty", "$$i.unit_price"] };
const orderTotal = { $sum: { $map: { input: "$items", as: "i", in: lineTotal } } };
const notCancelled = { $match: { status: { $ne: "cancelled" } } };
const money = (d) => Number(d.toString()).toFixed(2).padStart(9);

console.log("SALES BY MONTH");
db.orders.aggregate([
  notCancelled,
  { $group: { _id: { $dateToString: { date: "$ordered_at", format: "%Y-%m" } },
              orders: { $sum: 1 }, revenue: { $sum: orderTotal } } },
  { $sort: { _id: 1 } }
]).forEach((m) => console.log(`  ${m._id}  ${String(m.orders).padStart(2)} orders ${money(m.revenue)}`));

console.log("BEST SELLERS");
db.orders.aggregate([
  notCancelled,
  { $unwind: "$items" },
  { $group: { _id: "$items.name", units: { $sum: "$items.qty" },
              revenue: { $sum: { $multiply: ["$items.qty", "$items.unit_price"] } } } },
  { $sort: { revenue: -1, _id: 1 } },
  { $limit: 3 }
]).forEach((p) => console.log(`  ${p._id.padEnd(28)} ${String(p.units).padStart(2)} sold ${money(p.revenue)}`));

console.log("TOP CUSTOMERS");
db.orders.aggregate([
  notCancelled,
  { $group: { _id: "$customer_id", orders: { $sum: 1 }, spent: { $sum: orderTotal } } },
  { $sort: { spent: -1 } },
  { $limit: 3 },
  { $lookup: { from: "customers", localField: "_id", foreignField: "_id", as: "c" } },
  { $unwind: "$c" }
]).forEach((c) => console.log(`  ${c.c.name.padEnd(20)} ${c.orders} orders ${money(c.spent)}`));

console.log("SHARE BY CATEGORY");
db.orders.aggregate([
  notCancelled,
  { $unwind: "$items" },
  { $lookup: { from: "products", localField: "items.product_id", foreignField: "_id", as: "p" } },
  { $unwind: "$p" },
  { $group: { _id: "$p.category", revenue: { $sum: { $multiply: ["$items.qty", "$items.unit_price"] } } } },
  { $setWindowFields: { output: { all: { $sum: "$revenue" } } } },
  { $project: { revenue: 1, share: { $round: [{ $multiply: [{ $divide: ["$revenue", "$all"] }, 100] }, 1] } } },
  { $sort: { revenue: -1 } }
]).forEach((c) => console.log(`  ${c._id.padEnd(12)} ${money(c.revenue)} ${String(c.share).padStart(5)}%`));

db.orders.aggregate([
  notCancelled,
  { $group: { _id: { $dateToString: { date: "$ordered_at", format: "%Y-%m" } },
              orders: { $sum: 1 }, revenue: { $sum: orderTotal } } },
  { $merge: { into: "monthly_sales", whenMatched: "replace", whenNotMatched: "insert" } }
]);
console.log(`monthly_sales: ${db.monthly_sales.countDocuments()} months saved`);
```

`check.sh`:

```bash
#!/bin/sh
# check.sh: rebuild the shop and compare the report with expected.txt
set -e
cd "$(dirname "$0")"
mongosh --quiet shop shop.js
mongosh --quiet shop report.js > actual.txt
diff -u expected.txt actual.txt
echo "all answers match"
```

```bash
cd /work/n2 && sh check.sh
```

```text
all answers match
```

`Number(d.toString()).toFixed(2)` only formats the `Decimal128` for display. The sums themselves were done exactly, as decimals, by the server.
:::

## Quick reference

| Task | Stage |
|---|---|
| keep some documents | `{ $match: { status: { $ne: "cancelled" } } }` |
| total inside one document | `{ $sum: { $map: { input: "$items", as: "i", in: ... } } }` |
| one result per group | `{ $group: { _id: "$field", n: { $sum: 1 }, t: { $sum: "$x" } } }` |
| group by month | `_id: { $dateToString: { date: "$d", format: "%Y-%m" } }` |
| one document per array element | `{ $unwind: "$items" }` |
| join another collection | `{ $lookup: { from, localField, foreignField, as } }` |
| a grand total next to each row | `{ $setWindowFields: { output: { all: { $sum: "$x" } } } }` |
| several answers at once | `{ $facet: { a: [...], b: [...] } }` |
| save results | `{ $merge: { into: "summary", whenMatched: "replace" } }` |

## Self-check

1. Why does the report use each item's `unit_price` rather than looking up the product's current price?

:::answer
Prices change. The report must show what customers actually paid, which is the price stored in the order at the time, like the keyboard sold at 85.00 during a sale.
:::

2. What does `$unwind` do to an order with three items?

:::answer
It turns it into three documents, each with the order's other fields and one of the items in place of the array.
:::

3. Why group and limit before `$lookup` in the top-customers pipeline?

:::answer
So the lookup only runs for the three customers that will be shown, instead of once for every order. The answer is the same; the work is much less.
:::

4. Why does running the `$merge` pipeline twice not create duplicate months?

:::answer
Each output document's `_id` is the month, and `whenMatched: "replace"` replaces the existing document with that `_id` instead of inserting another.
:::
