---
title: Cheat sheet
group: Start here
summary: MongoDB's mongosh and Redis's redis-cli on one page - connecting, finding, updating, aggregating, indexing, and the Redis commands you use every day.
---
## mongosh: getting around

```bash
mongosh                                   # connect to localhost:27017
mongosh "mongodb://localhost:27017/shop"  # straight into the shop database
mongosh shop --eval 'db.products.countDocuments()'   # run one command and exit
```

```js
show dbs                     // list databases
use shop                     // switch (created on first write)
show collections             // list collections in this database
db.products.findOne()        // look at one document to see its shape
it                           // after a find: show the next 20 results
exit                         // leave
```

## Finding

```js
db.products.find({ category: "audio" })                    // field equals value
db.products.find({ stock: { $gt: 10 } })                   // $gt $gte $lt $lte $ne
db.products.find({ category: { $in: ["audio", "displays"] } })
db.products.find({ stock: 0, category: "peripherals" })    // AND: several fields
db.products.find({ $or: [{ stock: 0 }, { stock: { $lt: 5 } }] })
db.customers.find({ city: { $exists: false } })            // field is missing
db.products.find({ tags: "wireless" })                     // array contains a value
db.products.find({ "specs.layout": "ISO" })                // dot notation into a sub-document
db.orders.find({ items: { $elemMatch: { product_id: 1, qty: { $gte: 1 } } } })
db.products.find({}, { name: 1, price: 1, _id: 0 })        // projection: which fields
db.products.find().sort({ price: -1 }).skip(0).limit(5)    // sort, page
db.orders.countDocuments({ status: "paid" })
db.products.distinct("category")
```

## Changing

```js
db.products.insertOne({ _id: 11, name: "Mouse mat", category: "accessories", price: Decimal128("7.50"), stock: 25 })
db.products.insertMany([{ ... }, { ... }])
db.products.updateOne({ _id: 2 }, { $set: { stock: 35 } })
db.products.updateMany({ stock: 0 }, { $set: { on_order: true } })
db.products.updateOne({ _id: 2 }, { $inc: { stock: -1 } })               // add or subtract
db.products.updateOne({ _id: 5 }, { $push: { tags: "aluminium" } })      // add to an array
db.products.updateOne({ _id: 5 }, { $addToSet: { tags: "aluminium" } })  // add if not already there
db.products.updateOne({ _id: 5 }, { $pull: { tags: "aluminium" } })      // remove from an array
db.products.updateOne({ _id: 5 }, { $unset: { specs: "" } })             // remove a field
db.products.updateOne({ name: "Mouse mat" }, { $set: { stock: 30 } }, { upsert: true })
db.products.replaceOne({ _id: 11 }, { name: "Mouse mat", ... })          // whole document
db.products.deleteOne({ _id: 11 })
db.products.deleteMany({ stock: 0 })
db.products.findOneAndUpdate({ _id: 2 }, { $inc: { stock: -1 } }, { returnDocument: "after" })
```

## Aggregating

```js
db.orders.aggregate([
  { $match: { status: { $ne: "cancelled" } } },            // like find's filter
  { $unwind: "$items" },                                   // one document per array element
  { $group: { _id: "$items.name", sold: { $sum: "$items.qty" } } },
  { $sort: { sold: -1 } },
  { $limit: 3 }
])
```

| Stage | Does |
|---|---|
| `$match` | keep matching documents |
| `$project` / `$set` | choose, rename or compute fields |
| `$group` | one output per `_id` value, with `$sum`, `$avg`, `$min`, `$max`, `$push`, `$count` |
| `$sort`, `$skip`, `$limit` | order and page |
| `$unwind` | one document per array element |
| `$lookup` | join documents from another collection |
| `$count` | how many documents reached this stage |
| `$facet` | several pipelines over the same input |

## Indexes

```js
db.orders.createIndex({ customer_id: 1, ordered_at: -1 })   // 1 ascending, -1 descending
db.customers.createIndex({ email: 1 }, { unique: true })
db.sessions.createIndex({ created: 1 }, { expireAfterSeconds: 3600 })   // TTL: delete after an hour
db.orders.getIndexes()
db.orders.find({ customer_id: 1 }).explain("executionStats")
db.orders.dropIndex("customer_id_1_ordered_at_-1")
```

## redis-cli

```bash
redis-cli                      # connect to localhost:6379
redis-cli -h host -p 6380      # another server or port
redis-cli --scan --pattern 'user:*'   # list keys safely (never KEYS * on a busy server)
```

| Command | Does |
|---|---|
| `SET key value [EX seconds] [NX]` | store a string; `EX` expires it, `NX` only if it doesn't exist |
| `GET key` / `DEL key` / `EXISTS key` | read, delete, check |
| `INCR key` / `INCRBY key n` | add to a number, atomically |
| `EXPIRE key seconds` / `TTL key` / `PERSIST key` | set, read and remove a time to live |
| `HSET key f v [f v ...]` / `HGET` / `HGETALL` / `HINCRBY` | hashes: fields inside one key |
| `LPUSH` / `RPUSH` / `LPOP` / `RPOP` / `LRANGE key 0 -1` | lists |
| `SADD` / `SREM` / `SMEMBERS` / `SISMEMBER` / `SINTER` | sets |
| `ZADD key score member` / `ZINCRBY` / `ZRANGE key 0 -1 REV WITHSCORES` | sorted sets |
| `XADD` / `XRANGE` / `XREADGROUP` / `XACK` | streams |
| `TYPE key` / `SCAN 0 MATCH pattern` | inspect |
| `MULTI` ... `EXEC` | run several commands as one unit |

```text
> SET greeting "hello" EX 60
OK
> TTL greeting
(integer) 60
> INCR page:views
(integer) 1
> HSET user:1 name Ada city London
(integer) 2
> HGETALL user:1
1) "name"
2) "Ada"
3) "city"
4) "London"
> ZADD scores 120 ada 95 alan 140 grace
(integer) 3
> ZRANGE scores 0 -1 REV WITHSCORES
1) "grace"
2) "140"
3) "ada"
4) "120"
5) "alan"
6) "95"
```
