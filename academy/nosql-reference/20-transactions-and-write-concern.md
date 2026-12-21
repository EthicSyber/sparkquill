---
title: Transactions and write concern
group: MongoDB
summary: Why single-document writes are already atomic, multi-document transactions with a session, retrying on transient errors, write concern and read concern, and when a transaction is the wrong tool.
---
## One document: always atomic

Every write to **one document** is atomic, however many fields and array elements it changes. Placing an order in the sample design is one `insertOne` of a document that holds the order and all its items, so it can never be half-written. This is the main reason documents embed what belongs together: most changes touch one document and need no transaction.

```js
db.products.updateOne(
  { _id: 1, stock: { $gte: 2 } },
  { $inc: { stock: -2 }, $push: { tags: "bestseller" } }
);
db.products.findOne({ _id: 1 }, { stock: 1, tags: 1 })
```

```text
{ _id: 1, stock: 10, tags: [ 'wired', 'rgb', 'bestseller' ] }
```

The stock check, the decrement and the new tag happen together or not at all, and no other write can slip in between the check and the change.

## Several documents: transactions

Sometimes one action really must change several documents: take stock from **products** *and* insert into **orders**. If the program crashes between the two, you have stock missing and no order. A **transaction** makes the writes all-or-nothing.

Transactions need a **replica set** (or a sharded cluster). A single-node replica set is fine for development: start `mongod` with `--replSet rs0` and run `rs.initiate()` once. The examples in this section run on one.

```js
const session = db.getMongo().startSession();
const s = session.getDatabase("shop");
let result;
session.startTransaction({ writeConcern: { w: "majority" } });
try {
  const r = s.products.updateOne({ _id: 7, stock: { $gte: 1 } }, { $inc: { stock: -1 } });
  if (r.modifiedCount !== 1) throw new Error("out of stock");
  s.orders.insertOne({
    _id: 13, customer_id: 6, ordered_at: ISODate("2026-12-01T10:00:00Z"), status: "paid",
    items: [{ product_id: 7, name: "Noise-cancelling headphones", qty: 1, unit_price: Decimal128("199.00") }]
  });
  session.commitTransaction();
  result = "committed";
} catch (e) {
  session.abortTransaction();
  result = "aborted: " + e.message;
} finally {
  session.endSession();
}
result
```

```text
committed
```

```js
({ stock: db.products.findOne({ _id: 7 }).stock, order: db.orders.countDocuments({ _id: 13 }) })
```

```text
{ stock: 8, order: 1 }
```

Now try to sell a USB-C hub, which is out of stock. The update matches nothing, the code throws, and the transaction is aborted, so the order insert inside it never happens:

```js
const session = db.getMongo().startSession();
const s = session.getDatabase("shop");
let result;
session.startTransaction();
try {
  s.orders.insertOne({ _id: 14, customer_id: 6, ordered_at: ISODate("2026-12-01T10:05:00Z"), status: "paid", items: [] });
  const r = s.products.updateOne({ _id: 3, stock: { $gte: 1 } }, { $inc: { stock: -1 } });
  if (r.modifiedCount !== 1) throw new Error("out of stock");
  session.commitTransaction();
  result = "committed";
} catch (e) {
  session.abortTransaction();
  result = "aborted: " + e.message;
} finally {
  session.endSession();
}
result
```

```text
aborted: out of stock
```

```js
db.orders.countDocuments({ _id: 14 })
```

```text
0
```

The order was inserted *inside* the transaction, before the stock check failed, and the abort removed it. Outside the transaction, nobody ever saw it.

### Retrying

A transaction can fail with a **transient** error (labelled `TransientTransactionError`), for example when two transactions change the same document at once. The right response is to run the whole transaction again. The drivers' `withTransaction` helper (`session.with_transaction(...)` in Python) does the retry loop for you; use it in application code.

> [!PITFALL]
> Keep transactions short. By default a transaction is aborted after 60 seconds, and while it runs it holds locks on the documents it wrote. Don't wait for user input or call a slow API inside one.

## Write concern: when does a write count?

On a replica set, a write goes to the primary and is then copied to the others. **Write concern** says how many servers must have it before your program hears "done":

| Write concern | Means |
|---|---|
| `{ w: 1 }` | the primary has it |
| `{ w: "majority" }` | most of the replica set has it: it survives the primary failing (the default since MongoDB 5.0) |
| `{ w: 0 }` | don't wait at all (fast, and you never learn about errors) |
| `j: true` | also wait until it's in the on-disk journal |

```js
db.audit.insertOne({ at: ISODate("2026-12-01T10:00:00Z"), action: "price change" }, { writeConcern: { w: "majority", wtimeout: 5000 } }).acknowledged
```

```text
true
```

`wtimeout` stops the program from waiting forever if a majority can't be reached; the write may still happen later, so treat a timeout as "unknown", not "failed".

## Read concern and read preference

**Read concern** says how settled the data you read must be: `"local"` (the default, whatever this server has), `"majority"` (only data a majority has confirmed, so it can't be rolled back), or `"snapshot"` inside transactions.

**Read preference** says *which* server to read from: `primary` (the default, always up to date), or `secondaryPreferred` to spread reads across copies, at the cost of sometimes reading slightly old data.

## When not to use a transaction

- If the data fits in one document, redesign so it does. A single-document write is faster and simpler.
- For counters and stock levels, a conditional `$inc` (as above) is already safe.
- For a long business process (order, then payment, then shipping), use separate steps that each record their status, not one long transaction.
