---
title: Errors and what they mean
group: Troubleshooting
summary: The MongoDB and Redis error messages you'll meet most - duplicate keys, validation, projections, update conflicts, transactions, connections and authentication, WRONGTYPE, NOAUTH, NOPERM and OOM - with the cause and the fix for each.
---
Each entry shows the real message, then what causes it and how to fix it.

## MongoDB

### E11000 duplicate key error

```js
db.customers.insertOne({ _id: 9, name: "Ada Again", email: "ada@example.com", country: "UK" })
```

```text
MongoServerError: E11000 duplicate key error collection: shop.customers index: email_1 dup key: { email: "ada@example.com" }
```

A unique index (here the one on `email`) already has that value. The message names the index and the value. Fix the data, or catch the error in your code: it's the reliable way to enforce "no two accounts with one email". On an upsert, it usually means the filter didn't match but the insert collided with an existing document: check that the filter and the unique index use the same fields.

### Document failed validation

```js
db.runCommand({ collMod: "products", validator: { $jsonSchema: { required: ["name", "price"] } } })
```

```text
{ ok: 1 }
```

```js
db.products.insertOne({ _id: 30, name: "No price" })
```

```text
MongoServerError: Document failed validation
```

The collection has a [schema validator](/nosql-reference/schema-validation) and the document breaks it. In mongosh the message is followed by "Additional information" listing each failed rule; in a driver, read `errInfo` on the exception.

### Cannot do exclusion on field ... in inclusion projection

```js
db.products.find({}, { name: 1, tags: 0 })
```

```text
MongoServerError: Cannot do exclusion on field tags in inclusion projection
```

A projection either lists fields to include (`1`) or fields to exclude (`0`), not both. The one exception is `_id: 0`, which is allowed in an inclusion projection.

### unknown operator

```js
db.products.find({ price: { $greaterThan: 50 } })
```

```text
MongoServerError: unknown operator: $greaterThan
```

A misspelled or invented operator. Check the name against [finding documents](/nosql-reference/find-and-query-operators): it's `$gt`.

### Replacement document must not contain atomic operators

```js
db.products.replaceOne({ _id: 1 }, { $set: { stock: 3 } })
```

```text
MongoInvalidArgumentError: Replacement document must not contain atomic operators
```

`replaceOne` takes a whole new document, not operators. (mongosh and the drivers catch this before it reaches the server; an older server-side version of the message says "The dollar ($) prefixed field ... is not allowed".) Use `updateOne` for `$set`, `$inc` and friends. The opposite mistake, `updateOne({ _id: 1 }, { stock: 3 })` without an operator, is refused with "Update document requires atomic operators".

### Updating the path ... would create a conflict

```js
db.products.updateOne({ _id: 1 }, { $set: { stock: 5 }, $inc: { stock: 1 } })
```

```text
MongoServerError: Updating the path 'stock' would create a conflict at 'stock'
```

Two operators in one update touch the same field. Combine them into one, or run two updates.

### Performing an update on the path '_id' would modify the immutable field '_id'

```js
db.products.updateOne({ _id: 1 }, { $set: { _id: 100 } })
```

```text
MongoServerError: Plan executor error during update :: caused by :: Performing an update on the path '_id' would modify the immutable field '_id'
```

A document's `_id` can't change. Insert a copy with the new `_id` and delete the old one (in a transaction, if both must happen).

### This MongoDB deployment does not support retryable writes

```js
const session = db.getMongo().startSession();
session.startTransaction();
session.getDatabase("shop").products.updateOne({ _id: 1 }, { $inc: { stock: -1 } });
```

```text
MongoServerError: This MongoDB deployment does not support retryable writes. Please add retryWrites=false to your connection string.
```

[Transactions](/nosql-reference/transactions-and-write-concern), and the retryable writes that sessions use, need a replica set; a standalone server can't do either. Some drivers word it "Transaction numbers are only allowed on a replica set member or mongos". For development, start `mongod` with `--replSet rs0` and run `rs.initiate()` once; a one-member replica set is enough.

### Connection refused, server selection timed out

```text
MongoNetworkError: connect ECONNREFUSED 127.0.0.1:27017
```

Nothing is listening on that host and port: the server isn't running, or it's on another port or address. `ECONNREFUSED` is quick; a **timeout** instead usually means a firewall is silently dropping the connection, or the server's `bindIp` doesn't include the address you're using. With a replica set, the client also needs to reach every member by the host names in the replica set configuration.

### Authentication failed, requires authentication

```text
MongoServerError: Authentication failed.
MongoServerError: Command find requires authentication
```

The first: wrong user name or password, or the wrong **authentication database** (`authSource`): a user created in `shop` must log in against `shop`. The second: access control is on and the client didn't log in at all. A related message, "not authorized on shop to execute command", means the user logged in but its roles don't allow that command.

## Redis

### WRONGTYPE Operation against a key holding the wrong kind of value

```text
> HSET user:1 name Ada
(integer) 1
> GET user:1
(error) WRONGTYPE Operation against a key holding the wrong kind of value
```

Every key has one type, and each command works on one type: `GET` is for strings, `HGET` for hashes. `TYPE user:1` tells you what a key holds. Usually two parts of a program are using the same key name for different things; give each a distinct prefix.

### ERR value is not an integer or out of range

```text
> SET price "19.99"
OK
> INCR price
(error) ERR value is not an integer or out of range
```

`INCR` and friends only work on strings that hold a whole number. Use `INCRBYFLOAT` for decimals, or store whole cents.

### ERR unknown command, wrong number of arguments

```text
> HGETAL user:1
(error) ERR unknown command 'HGETAL', with args beginning with: 'user:1'
> SET onlykey
(error) ERR wrong number of arguments for 'set' command
```

A typo, or a command your server version doesn't have yet (check `INFO server` for the version).

### NOAUTH Authentication required, WRONGPASS

```text
(error) NOAUTH Authentication required.
(error) WRONGPASS invalid username-password pair or user is disabled.
```

The server has a password and the client didn't send one, or sent the wrong one. Put the user and password in the connection URL (`redis://user:password@host:6379/0`) or call `AUTH user password`.

### NOPERM

```text
> ACL SETUSER reader on >reader-pass ~report:* +get
OK
> AUTH reader reader-pass
OK
> GET report:daily
(nil)
> SET report:daily "x"
(error) NOPERM User reader has no permissions to run the 'set' command
> GET secret:key
(error) NOPERM No permissions to access a key
```

The ACL user isn't allowed that command or that key. `ACL LOG` on the server shows what was refused and why; grant only what the application really needs.

### OOM command not allowed when used memory > 'maxmemory'

```text
(error) OOM command not allowed when used memory > 'maxmemory'.
```

Redis has reached its `maxmemory` limit and its policy is `noeviction`, so it refuses writes. For a cache, set `maxmemory-policy allkeys-lru` so old keys are removed instead. For data you can't lose, give Redis more memory, and look for keys without TTLs that should have them (`redis-cli --bigkeys` finds the biggest).

### MISCONF Redis is configured to save RDB snapshots, but it's currently unable to persist to disk

The disk is full or Redis can't write its snapshot file, so it refuses writes to avoid silently losing data. Free disk space or fix the directory's permissions; the server log says what failed.
