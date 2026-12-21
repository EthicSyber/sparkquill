---
title: NoSQL injection
group: Safety
summary: How untrusted JSON turns a MongoDB filter into an attack ($ne, $regex, $where), how to stop it by checking types and shapes, regex and server-side JavaScript risks, and injection into Redis keys.
---
MongoDB has no SQL to inject into, but it has its own version of the same bug. A filter is a document, and an operator such as `$ne` is just a key in that document. If a program builds a filter from user input **without checking what shape the input is**, the user can send an operator instead of a value and change what the query means.

## The attack

An API checks an API key by looking it up. The request body is JSON, parsed and passed straight into the filter:

```python
"""NoSQL injection: an API-key check that trusts the shape of JSON input, and the fix."""
import json

from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27017")["shop"]
db.api_keys.drop()
db.api_keys.insert_many([
    {"key": "k-7f3a9c1e5b", "owner": "reporting-job", "scope": "read"},
    {"key": "k-0d4e8b2a6f", "owner": "admin-console", "scope": "admin"},
])


def find_key_unsafe(body: str):
    data = json.loads(body)                       # the request body, as sent by the client
    return db.api_keys.find_one({"key": data["key"]}, {"_id": 0, "owner": 1, "scope": 1})


def find_key_safe(body: str):
    data = json.loads(body)
    key = data.get("key")
    if not isinstance(key, str) or not key.startswith("k-") or len(key) != 12:
        return None                               # wrong shape: refuse before querying
    return db.api_keys.find_one({"key": key}, {"_id": 0, "owner": 1, "scope": 1})


requests = [
    '{"key": "k-7f3a9c1e5b"}',                    # a real key
    '{"key": "wrong"}',                           # a wrong key
    '{"key": {"$ne": "x"}}',                      # an operator instead of a string
    '{"key": {"$regex": "^k-0"}}',                # guessing a key one character at a time
]
for body in requests:
    print(f"{body:32} unsafe: {find_key_unsafe(body)}")
    print(f"{'':32} safe:   {find_key_safe(body)}")
```

```text
{"key": "k-7f3a9c1e5b"}          unsafe: {'owner': 'reporting-job', 'scope': 'read'}
                                 safe:   {'owner': 'reporting-job', 'scope': 'read'}
{"key": "wrong"}                 unsafe: None
                                 safe:   None
{"key": {"$ne": "x"}}            unsafe: {'owner': 'reporting-job', 'scope': 'read'}
                                 safe:   None
{"key": {"$regex": "^k-0"}}      unsafe: {'owner': 'admin-console', 'scope': 'admin'}
                                 safe:   None
```

The unsafe version expects `data["key"]` to be a string. Nothing makes it one. When the attacker sends `{"$ne": "x"}`, the filter becomes `{ key: { $ne: "x" } }`, "any key that isn't x", and the first key in the collection comes back. With `$regex` the attacker can guess a key one character at a time, and here `^k-0` landed on the admin key.

The same thing happens with login forms (`{"password": {"$ne": null}}`), with web frameworks that turn `?user[$ne]=x` in a query string into a nested object, and with any filter built from a request body.

## The fix: check types and shapes

1. **Check the type of every value before it goes into a filter.** If a field should be a string, refuse anything that isn't a string. This one check stops operator injection.
2. **Check the format** where you know it: length, allowed characters, a pattern for ids.
3. **Use a schema library** for request bodies (Pydantic in Python, Zod in JavaScript, data annotations in C#) so wrong types are refused before your code runs.
4. **Never pass a whole request object as a filter or an update.** `db.users.updateOne({ _id }, { $set: req.body })` lets a user set `role: "admin"`. List the fields you accept.
5. For secrets such as API keys and passwords, don't query by the secret at all: look the user up by a public id, then compare a **hash** of the secret in your code with a constant-time comparison.

## Regex from user input

A search box that builds `{ name: { $regex: userText } }` has two problems: the user can match everything with `.*`, and a pattern such as `(a+)+$` can make the server spend seconds on each document. Escape the text so every character is literal, and anchor it if you can:

```js
const escapeRegex = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const userText = ".*";
({
  unescaped: db.products.countDocuments({ name: { $regex: userText } }),
  escaped: db.products.countDocuments({ name: { $regex: "^" + escapeRegex(userText), $options: "i" } })
})
```

```text
{ unescaped: 10, escaped: 0 }
```

Unescaped, `.*` matched every product. Escaped, it looks for names that literally start with `.*`, and there are none. (`re.escape` does the same job in Python.) For real search, use a text index or a search engine instead.

## Server-side JavaScript

`$where`, `$function` and `$accumulator` run JavaScript inside the database, and any of them built from user input is code injection on the server. Server-side JavaScript is deprecated since MongoDB 8.0; don't use it, and turn it off with `security.javascriptEnabled: false` in the server's config file if nothing needs it.

## Redis

Redis client libraries send each argument separately, so a value can't break out into a second command the way text pasted into a command line could. The risks are in how you **build key names**:

```text
> SET session:ada:role "user"
OK
> SET session:ada:role:admin "attacker-controlled"
OK
> SCAN 0 MATCH session:ada:* COUNT 100
1) "0"
2) 1) "session:ada:role:admin"
   2) "session:ada:role"
```

If a username can contain `:` or `*`, a user called `ada:role` collides with another user's keys, and a pattern built from input (`session:` + name + `:*`) can match far more than intended. Check names against an allowed pattern (letters, digits, `-`, `_`), or use an id you generated instead of user-supplied text. And never build Lua scripts by gluing input into the script text: pass it in `KEYS` and `ARGV`.

## Checklist

- [ ] Every value from a request is type-checked before it reaches a filter.
- [ ] Request bodies are validated against a schema.
- [ ] Updates set only the fields you list, never `req.body` as a whole.
- [ ] Regexes from input are escaped (or not allowed).
- [ ] No `$where`, `$function` or `$accumulator` with input; server-side JavaScript off.
- [ ] Redis key names from input are checked against an allowed pattern.
- [ ] The database user the app connects as can only do what the app needs (see [securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis)).
