---
title: Versions and tools
group: Start here
summary: MongoDB and Redis versions and licences, Valkey, the shells and GUIs, and how to run both locally with Docker or a package manager.
---
## The servers on this shelf

| | MongoDB | Redis |
|---|---|---|
| What it is | a document database server | an in-memory key-value server that can also save to disk |
| Shell | `mongosh` (JavaScript) | `redis-cli` |
| Default port | 27017 | 6379 |
| Current version | 8.3 (8.0 is the long-term major release) | 8.x |
| Licence | Community Server: SSPL (source-available) | Redis 8: AGPLv3, or Redis's own source-available licences |
| Examples checked on | 8.3 | 8 (some also on 7.0) |

**Valkey** is a fork of Redis 7.2 made in 2024, when Redis briefly stopped being open source. It's run by the Linux Foundation under the BSD licence, and many cloud providers offer it in place of Redis. Every Redis command on this shelf works the same on Valkey.

> [!NOTE]
> Licences matter if you ship a product: the SSPL and AGPL have conditions for offering the database as a service. For learning, for internal tools and for most applications that simply *use* a database, they don't change anything.

## Run them locally

The easiest way, the same on macOS, Linux and Windows, is **Docker**:

```bash
docker run -d --name mongo -p 127.0.0.1:27017:27017 mongo:8
docker run -d --name redis -p 127.0.0.1:6379:6379 redis:8

docker exec -it mongo mongosh          # a shell inside the MongoDB container
docker exec -it redis redis-cli        # the same for Redis
```

The `127.0.0.1:` in `-p` matters: without it Docker publishes the port on every network interface, so anyone on your network (or the internet, on a cloud server) can reach a database that has no password. See [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis).

Without Docker:

| | macOS (Homebrew) | Ubuntu / Debian |
|---|---|---|
| MongoDB | `brew tap mongodb/brew && brew install mongodb-community` then `brew services start mongodb-community` | MongoDB's own apt repository (Ubuntu doesn't package it) |
| mongosh | `brew install mongosh` | from MongoDB's apt repository |
| Redis | `brew install redis` then `brew services start redis` | `sudo apt install redis-server` (or Redis's own apt repository for version 8) |

## Tools

| Tool | What it is |
|---|---|
| **mongosh** | The MongoDB shell. A JavaScript prompt, so you can use variables, loops and functions. |
| **MongoDB Compass** | MongoDB's free desktop app: browse documents, build aggregation pipelines visually, read query plans. |
| **mongoimport / mongoexport** | Load and save JSON and CSV. See [import and export](/nosql-reference/how-to-import-and-export). |
| **mongodump / mongorestore** | Binary backups of a whole database. |
| **redis-cli** | The Redis shell, also handy in scripts: `redis-cli GET key`. |
| **Redis Insight** | Redis's free desktop app for browsing keys and watching commands. |
| **Atlas** | MongoDB's hosted service, with a free tier: no server to run. |

From code, use the official drivers: `pymongo` and `redis` (redis-py) in Python, `mongodb` and `redis` (node-redis) in JavaScript, `MongoDB.Driver` and `StackExchange.Redis` in C#. See [query MongoDB from Python](/nosql-reference/how-to-query-mongodb-from-python) and [cache with Redis from Python](/nosql-reference/how-to-cache-with-redis-from-python).
