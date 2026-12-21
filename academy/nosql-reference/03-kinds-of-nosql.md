---
title: Kinds of NoSQL
group: Start here
summary: Document, key-value, wide-column, graph, search and time-series databases, what each is good at, and how to choose between a relational database and a NoSQL one.
---
"NoSQL" isn't one thing. It's a name for every database that doesn't store data as tables of rows joined by keys. They differ from each other as much as they differ from a relational database, and each one is built for a particular shape of data and a particular kind of question.

## The main kinds

| Kind | Stores | Ask it | Good for | Examples |
|---|---|---|---|---|
| **Document** | JSON-like documents that nest objects and arrays | "orders over £100 with a monitor in them" | records that are read and written as a whole: profiles, orders, catalogues, content | MongoDB, Couchbase, Firestore |
| **Key-value** | a value under each unique key | "give me the value for `session:9f2c`" | caches, sessions, counters, rate limits, queues | Redis, Valkey, DynamoDB, etcd |
| **Wide-column** | rows grouped into partitions, spread over many machines | "the last 100 readings for sensor 42" | huge write-heavy data with known queries | Cassandra, ScyllaDB, Bigtable |
| **Graph** | nodes and the relationships between them | "friends of friends who also bought this" | networks, recommendations, fraud rings, attack paths | Neo4j, Amazon Neptune |
| **Search** | an inverted index of every word | "documents matching *ssh brute force*, best first" | full-text search, log search | Elasticsearch, OpenSearch |
| **Time-series** | timestamped measurements | "average CPU per minute for the last hour" | metrics and sensor data | InfluxDB, TimescaleDB, Prometheus |

This shelf covers the two you're most likely to meet first: **MongoDB**, the most widely used document database, and **Redis**, the most widely used key-value store. Many systems use both next to a relational database: PostgreSQL holds the orders, Redis caches the product pages, and a search engine powers the search box.

## Documents versus rows

Here is one order from the [sample database](/nosql-reference/sample-database). In a relational database it's one row in `orders` plus two rows in `order_items`, joined by `order_id`. In MongoDB it's one document:

```js
{
  _id: 1,
  customer_id: 1,
  ordered_at: ISODate('2026-01-05T09:12:00.000Z'),
  status: 'shipped',
  shipped_at: ISODate('2026-01-06T14:00:00.000Z'),
  items: [
    { product_id: 1, name: 'Mechanical keyboard', qty: 1, unit_price: Decimal128('89.00') },
    { product_id: 9, name: 'Cable organiser', qty: 2, unit_price: Decimal128('9.99') }
  ]
}
```

The order and its lines are read, written and deleted together, so storing them together means one read instead of a join, and one atomic write. That's the central idea of document design: **store together what you use together**. The cost is that questions which cut across documents, such as "total sold of each product", need the [aggregation pipeline](/nosql-reference/aggregation-pipeline) rather than a simple lookup.

## Choosing

Start with a relational database unless you have a reason not to. PostgreSQL and SQLite handle most applications well, they enforce structure for you, and SQL is the most widely known query language. Reach for something else when the data or the load clearly fits it:

| You have | Consider |
|---|---|
| records whose shape varies, or that are always read and written whole | a document database |
| data you can recompute, needed in under a millisecond: sessions, caches, counters | a key-value store in memory |
| billions of writes with simple, known queries, across data centres | a wide-column store |
| questions about paths and connections | a graph database |
| text to search by relevance | a search engine |
| many tables joined in ad-hoc ways, money moving between accounts, strict rules | a relational database |

> [!NOTE]
> The lines blur. PostgreSQL stores and indexes JSON documents (see [JSON in SQL](/sql-reference/json)); MongoDB has multi-document transactions, joins and schema validation; Redis has JSON and search modules. Pick by what the data and the questions look like, not by the label.

## What "schemaless" really means

A MongoDB collection accepts documents of any shape: nothing stops one product from having `price` and another `cost`. That's useful while a design is changing and when records genuinely differ (a monitor has a `size_in`, a keyboard has a `layout`). But your code still expects a shape, so the schema hasn't gone away; it has moved into your application. Good practice is to keep it explicit: decide the shape, check it with [schema validation](/nosql-reference/schema-validation), and change it on purpose.
