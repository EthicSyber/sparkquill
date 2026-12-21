---
title: Schema design
group: MongoDB
summary: Designing documents around how the data is used - embed or reference, one-to-few, one-to-many and many-to-many, extended references, bounded arrays, the bucket pattern, and versioning a schema.
---
In a relational database you design tables from the data itself and normalise it: every fact in one place. In a document database you design from **how the application uses the data**: which things are read together, which are written together, which grow. The rule that sums it up:

> [!TIP]
> **Data that is used together is stored together.**

## Embed or reference?

**Embed** (put it inside the parent document) when:

- it's read with the parent almost every time (an order's items, an address on a customer)
- it belongs to one parent and makes no sense alone
- it's bounded: a few, or a few hundred, never millions
- it should be written atomically with the parent: a single-document write is always all-or-nothing

**Reference** (store an id, keep it in its own collection) when:

- it's large, or grows without limit (every comment ever, every log line)
- it's shared by many parents (a product appears in many orders)
- it changes on its own schedule and every copy would need updating
- it's often queried on its own

The sample database does both: items are **embedded** in orders, customers are **referenced** by `customer_id`.

## One-to-few: embed

A customer's two or three addresses:

```js
db.accounts.insertOne({
  _id: 1, name: "Ada Lovelace",
  addresses: [
    { label: "home", city: "London", postcode: "N1 9GU" },
    { label: "work", city: "London", postcode: "EC2A 4NE" }
  ]
});
db.accounts.findOne({ "addresses.label": "work" }, { name: 1, "addresses.$": 1 })
```

```text
{
  _id: 1,
  name: 'Ada Lovelace',
  addresses: [ { label: 'work', city: 'London', postcode: 'EC2A 4NE' } ]
}
```

One read returns the customer and every address. No join, no second query.

## One-to-many: reference from the "many" side

A customer has many orders, and the list grows forever. Embedding every order in the customer would make the customer document grow without limit. Instead each order stores `customer_id`, with an index on it:

```js
db.orders.find({ customer_id: 1 }, { status: 1, ordered_at: 1 }).sort({ ordered_at: -1 })
```

```text
[
  {
    _id: 10,
    ordered_at: ISODate('2026-04-15T07:30:00.000Z'),
    status: 'paid'
  },
  {
    _id: 3,
    ordered_at: ISODate('2026-02-02T11:05:00.000Z'),
    status: 'shipped'
  },
  {
    _id: 1,
    ordered_at: ISODate('2026-01-05T09:12:00.000Z'),
    status: 'shipped'
  }
]
```

Storing an array of order ids in the customer as well is possible, but then two documents must be updated for every new order, and the array still grows.

## Extended reference: copy the fields you read

A reference plus a copy of the few fields you always display saves a `$lookup` on every read. Each order item keeps `name` and `unit_price` next to `product_id`:

```js
db.orders.findOne({ _id: 2 }).items
```

```text
[
  {
    product_id: 4,
    name: '27-inch monitor',
    qty: 1,
    unit_price: Decimal128('249.00')
  }
]
```

The order page shows the product's name without looking it up. The trade-off is that copies can go stale. For an order that's what you *want*: the order records the name and price at the time of purchase. For data that must stay current, either update the copies when the source changes (`updateMany` on `items.product_id`) or don't copy it.

## Many-to-many

Products have many tags, and tags have many products. When one side is small and simple, an array of values on the other side is enough, like `tags` on products. When both sides are big documents in their own right (students and courses, say), store an array of ids on the side you usually query from, or use a third collection of pairs, the same as a join table:

```js
db.enrolments.insertMany([
  { student: "ada", course: "sql-101", enrolled: ISODate("2026-09-01") },
  { student: "ada", course: "nosql-101", enrolled: ISODate("2026-09-01") },
  { student: "alan", course: "nosql-101", enrolled: ISODate("2026-09-02") }
]);
db.enrolments.createIndex({ student: 1, course: 1 }, { unique: true });
db.enrolments.find({ course: "nosql-101" }, { _id: 0, student: 1 })
```

```text
[ { student: 'ada' }, { student: 'alan' } ]
```

## Growing data: the bucket pattern

Sensor readings, page views and log lines arrive forever. One document per event works, but billions of tiny documents each carry their own field names and index entries. The **bucket pattern** groups events into one document per source per time period, capped at a fixed size:

```js
for (const [t, v] of [["09:00", 21.5], ["09:01", 21.6], ["09:02", 21.4]]) {
  db.readings.updateOne(
    { sensor: "lab-1", day: "2026-12-01", count: { $lt: 1000 } },
    { $push: { values: { t, v } }, $inc: { count: 1, sum: v } },
    { upsert: true }
  );
}
db.readings.findOne({}, { _id: 0 })
```

```text
{
  sensor: 'lab-1',
  day: '2026-12-01',
  count: 3,
  sum: 64.5,
  values: [
    { t: '09:00', v: 21.5 },
    { t: '09:01', v: 21.6 },
    { t: '09:02', v: 21.4 }
  ]
}
```

The `count: { $lt: 1000 }` in the filter starts a new bucket once one is full, and the running `sum` and `count` make the daily average a simple division. (For metrics, MongoDB's built-in **time series collections**, `db.createCollection("metrics", { timeseries: { timeField: "at", metaField: "sensor" } })`, do this bucketing for you.)

## Polymorphic documents

Documents in one collection can have different shapes, as long as they share the fields you query on. The monitor has `specs.size_in`, the keyboard `specs.layout`; both have `name`, `category` and `price`. Keep a field that says what kind of document it is (`category` here) so code knows which fields to expect.

## Changing the schema later

There's no `ALTER TABLE`; old documents keep their old shape until something rewrites them. Common approaches:

- **Version field**: store `schema_version: 2`, and let the code handle both versions while old documents are upgraded as they're read and written.
- **Migration script**: an `updateMany` that rewrites every old document at once, run like a SQL migration and kept in version control.

```js
db.products.updateMany(
  { schema_version: { $exists: false } },
  [{ $set: { schema_version: 2, in_stock: { $gt: ["$stock", 0] } } }]
);
db.products.find({}, { _id: 0, name: 1, in_stock: 1, schema_version: 1 }).limit(3)
```

```text
[
  { name: 'Mechanical keyboard', schema_version: 2, in_stock: true },
  { name: 'Wireless mouse', schema_version: 2, in_stock: true },
  { name: 'USB-C hub', schema_version: 2, in_stock: false }
]
```

Either way, add [schema validation](/nosql-reference/schema-validation) so new documents can't be written in the old shape.

## Checklist

1. List the application's main screens and API calls, and what each one reads and writes.
2. Make the most frequent reads a single-document read: embed what they need.
3. Reference anything unbounded, shared or independently changing.
4. Copy (extended reference) the few fields you'd otherwise look up on every read, and decide how copies stay current.
5. Index for the queries from step 1 (see [indexes and explain](/nosql-reference/indexes-and-explain)).
6. Write the shape down as a validator.
