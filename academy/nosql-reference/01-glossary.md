---
title: Glossary
group: Start here
summary: The words you'll meet in MongoDB, Redis and NoSQL docs, from aggregation and BSON to TTL and write concern, each in a sentence or two.
---
Terms are grouped by topic. Each links to the page that covers it in depth.

## NoSQL in general

| Term | Meaning |
|---|---|
| **NoSQL** | "Not only SQL": databases that don't store data as tables of rows and columns. See [kinds of NoSQL](/nosql-reference/kinds-of-nosql). |
| **document database** | Stores **documents**: JSON-like records that can nest objects and arrays. MongoDB is the best known. |
| **key-value store** | Stores values under unique **keys**, like a giant dictionary. Redis is the best known. |
| **wide-column store** | Rows whose columns can differ per row, spread across many machines (Cassandra, ScyllaDB). |
| **graph database** | Stores **nodes** and the **edges** between them, for "who knows whom" questions (Neo4j). |
| **schemaless** | The database doesn't force every record into the same shape. Your application still expects one, so "schema-flexible" is more accurate. |
| **denormalise** | Store a copy of data where it's read (a product's name inside each order) instead of looking it up every time. |
| **horizontal scaling** | Handling more load by adding machines, rather than a bigger machine (**vertical scaling**). |
| **CAP theorem** | When the network splits, a distributed database must choose between answering (**availability**) and never giving a stale answer (**consistency**). |
| **eventual consistency** | Copies of the data agree *eventually*; a read right after a write may see the old value. |

## MongoDB

| Term | Meaning |
|---|---|
| **document** | One record: a set of field-value pairs such as `{ name: "Ada", city: "London" }`. See [documents and BSON types](/nosql-reference/documents-and-bson-types). |
| **field** | One name-value pair in a document. Values can be documents or arrays. |
| **collection** | A named group of documents, like a table without fixed columns. |
| **database** | A named group of collections (`shop`). |
| **BSON** | Binary JSON: how MongoDB stores documents. It adds types JSON lacks, such as dates, 64-bit integers and `Decimal128`. |
| **`_id`** | Every document's unique key. MongoDB makes an `ObjectId` if you don't supply one. |
| **ObjectId** | A 12-byte id that includes its creation time, so ids sort roughly by age. |
| **embedded document** | A document inside another, such as an order's `items`. See [arrays and embedded documents](/nosql-reference/arrays-and-embedded-documents). |
| **dot notation** | `"specs.layout"` or `"items.qty"`: how a query reaches inside nested fields. |
| **filter** (query) | The document that says which documents match: `{ status: "paid" }`. See [finding documents](/nosql-reference/find-and-query-operators). |
| **query operator** | A `$` keyword inside a filter: `$gt`, `$in`, `$exists`, `$regex`. |
| **projection** | Which fields to return: `{ name: 1, _id: 0 }`. See [projection, sorting and paging](/nosql-reference/projection-sort-and-paging). |
| **cursor** | What `find` returns: a pointer to the results that fetches them in batches. |
| **update operator** | `$set`, `$inc`, `$push` and friends: how an update changes fields without replacing the document. See [insert, update, delete](/nosql-reference/insert-update-delete). |
| **upsert** | Update the matching document, or insert one if none matches. |
| **aggregation pipeline** | A list of **stages** (`$match`, `$group`, `$sort`...) that documents flow through. See [the aggregation pipeline](/nosql-reference/aggregation-pipeline). |
| **`$lookup`** | The pipeline stage that joins in documents from another collection. See [$lookup and $unwind](/nosql-reference/lookup-and-unwind). |
| **index** | A sorted structure that lets a query find documents without scanning the whole collection. See [indexes and explain](/nosql-reference/indexes-and-explain). |
| **COLLSCAN / IXSCAN** | In a query plan: reading every document, or using an index. |
| **schema validation** | Rules (a `$jsonSchema`) a collection enforces on every insert and update. See [schema validation](/nosql-reference/schema-validation). |
| **replica set** | A group of servers holding copies of the same data, with one **primary** taking writes. Needed for transactions. |
| **sharding** | Splitting a collection across many servers by a **shard key**. |
| **write concern** | How many servers must confirm a write before it counts as done. See [transactions and write concern](/nosql-reference/transactions-and-write-concern). |
| **mongosh** | The MongoDB shell: a JavaScript prompt connected to the database. |
| **Atlas** | MongoDB's hosted cloud service. |

## Redis

| Term | Meaning |
|---|---|
| **key** | The name a value is stored under, such as `user:42`. See [Redis basics](/nosql-reference/redis-basics). |
| **string** | Redis's simplest value: text, a number or bytes, up to 512 MB. |
| **hash** | A key holding field-value pairs, like a small document. See [Redis data types](/nosql-reference/redis-data-types). |
| **list** | An ordered list of strings; push and pop at either end. |
| **set** | Unique strings with no order. |
| **sorted set** | Unique strings, each with a score, kept in score order: leaderboards and time windows. |
| **stream** | An append-only log of entries that consumers read and acknowledge. See [streams and pub/sub](/nosql-reference/streams-and-pubsub). |
| **TTL** | Time to live: how long until a key expires and disappears. |
| **eviction** | Removing keys when memory is full, by a policy such as least recently used. |
| **cache-aside** | Look in the cache first; on a miss, read the database and store the answer. See [caching patterns](/nosql-reference/caching-patterns). |
| **atomic** | Done as one step nobody can interrupt. Every single Redis command is atomic. |
| **pipeline** | Sending many commands at once without waiting for each reply. |
| **persistence** | Saving memory to disk: **RDB** snapshots and the **AOF** append-only file. |
| **Valkey** | An open-source fork of Redis run by the Linux Foundation, compatible with the same commands. |

## Safety

| Term | Meaning |
|---|---|
| **NoSQL injection** | Untrusted input that changes what a query means, such as a JSON body sending `{ "$ne": null }` as a password. See [NoSQL injection](/nosql-reference/nosql-injection). |
| **authentication** | Proving who you are before you get in. Off by default in a local MongoDB and Redis. |
| **bind address** | Which network interfaces a server listens on. `127.0.0.1` means "this machine only". See [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis). |
| **ACL** | Access control list: which users may run which commands on which data. |
