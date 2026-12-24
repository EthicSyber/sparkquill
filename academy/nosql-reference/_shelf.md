---
title: NoSQL reference
summary: Document databases with MongoDB and key-value stores with Redis - queries, updates, the aggregation pipeline, schema design, indexes, caching, rate limits and NoSQL injection - with every example run on a real server.
order: 7
tags: [nosql, mongodb, redis]
---
Five ways in:

- **Start here**: the [glossary](/nosql-reference/glossary), a one-page [cheat sheet](/nosql-reference/cheat-sheet), [kinds of NoSQL](/nosql-reference/kinds-of-nosql) and when to choose one, [versions and tools](/nosql-reference/versions-and-tools), and [the sample database](/nosql-reference/sample-database) every MongoDB example uses.
- **MongoDB** goes from [documents and types](/nosql-reference/documents-and-bson-types) and [finding documents](/nosql-reference/find-and-query-operators) through [updates](/nosql-reference/insert-update-delete) and [the aggregation pipeline](/nosql-reference/aggregation-pipeline) to [indexes](/nosql-reference/indexes-and-explain) and [schema design](/nosql-reference/schema-design).
- **Redis** covers [keys, strings and expiry](/nosql-reference/redis-basics), [the data types](/nosql-reference/redis-data-types), [caching](/nosql-reference/caching-patterns), [counters and rate limits](/nosql-reference/counters-and-rate-limits), and [streams and pub/sub](/nosql-reference/streams-and-pubsub).
- **Safety** covers [NoSQL injection](/nosql-reference/nosql-injection) and [locking down MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis), two of the most common ways real databases leak.
- **How to** pages solve one job from start to finish, and [errors](/nosql-reference/errors) decodes the messages you'll meet.

Every MongoDB example runs in `mongosh` against the [shop sample database](/nosql-reference/sample-database), reloaded fresh for each page, and every Redis example runs in `redis-cli`. The output under each one is the real output from MongoDB 8.3 and Redis 8. To learn by building things, follow the [NoSQL from the ground up](/tracks/nosql-foundations) track.
