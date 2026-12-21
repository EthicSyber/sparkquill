---
title: "N5: A data layer in Python"
group: "Part 4: NoSQL in applications"
summary: Put the recipe box behind a small, tested Python data layer with pymongo, add a Redis cache in front of it, and make every query safe from NoSQL injection.
---
## What you'll build

So far you've worked in `mongosh` and `redis-cli`. Real programs talk to the databases through a **driver**, and the code that does it decides whether the program is safe, fast and testable. In this module you'll put the [N1](/tracks/nosql-foundations/n01-recipe-box) recipe box behind a Python **data layer**: one module that owns every query, checks every value that comes in from outside, and keeps a Redis cache in front of the slowest question.

The project is **recipebox**, a command-line tool built on that layer:

```text
$ python3 -m recipebox setup
collection, validator and indexes are in place
$ python3 -m recipebox load recipes.json
loaded 8 recipes
$ python3 -m recipebox search --max-minutes 30 --vegetarian
  15 min  pesto-pasta      Pesto pasta  (v)
  20 min  pancakes         Fluffy pancakes  (v)
  25 min  frittata         Leftovers frittata  (v)
  30 min  shakshuka        Shakshuka  (v)
(4 found)
$ python3 -m recipebox top
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
(from the database)
$ python3 -m recipebox top
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
(from the cache)
```

The second `top` came from Redis, without asking MongoDB at all.

## What you'll learn

- One shared **`MongoClient`** and Redis client per program, configured from **environment variables**
- How BSON types (`Decimal128`, dates, `ObjectId`) arrive in Python, and how to send them back
- A function for each job the program needs, so nothing else ever builds a filter
- **NoSQL injection**: how a value becomes an operator, and the type checks that stop it
- Writes that report useful errors: duplicate keys, missing documents
- **Cache-aside** with Redis, with a time limit and **invalidation** on write
- **Tests** against real MongoDB and Redis, with a fresh database for every test

You need the setup from [N0](/tracks/nosql-foundations/n00-setup) (MongoDB 8 and Redis 8 running, `mongosh` and `redis-cli`), Python 3.12+, and the recipe box from N1.

## Step 1: a project and a virtual environment

Make a folder for the project and a **virtual environment** in it, so the two libraries it needs are installed for this project only:

```text
$ mkdir recipebox && cd recipebox
$ python3 -m venv .venv
$ .venv/bin/pip install pymongo redis
$ .venv/bin/python -c "import pymongo, redis; print(pymongo.version, redis.__version__)"
4.20.3 8.2.1
```

**pymongo** is MongoDB's official Python driver; **redis** (redis-py) is the official Redis client. Activate the environment with `source .venv/bin/activate` so that `python3` means `.venv/bin/python` from now on (or type the full path each time).

The finished project looks like this:

```text
recipebox/
├── recipebox/
│   ├── __init__.py
│   ├── __main__.py      lets you run it as python3 -m recipebox
│   ├── cli.py           the command line: parses arguments, prints results
│   └── store.py         the data layer: every query lives here
├── tests/
│   ├── __init__.py
│   └── test_store.py
├── recipes.json         the starting recipes from N1
├── new-recipe.json      a recipe to add
├── sneaky-recipe.json   a recipe with an operator hidden in it
├── session.sh, expected.txt, check.sh
```

`recipes.json` holds N1's eight recipes, one per line. Export them from your N1 database, or copy the file from the project solution:

```text
$ mongosh --quiet recipes --eval 'EJSON.stringify(db.recipes.find().sort({_id: 1}).toArray(), null, 2, {relaxed: true})' > recipes.json
```

## Step 2: one client, configured from outside

A `MongoClient` is not a single connection. It's a **pool** of connections, plus threads that watch the servers, and it's built to be made once and shared by the whole program (it's safe to use from many threads). Making a new client for every query is a common mistake: each one opens new connections, and a busy program runs out of them. The Redis client keeps a pool too.

Where the servers are is **configuration**, not code. It comes from environment variables, with defaults for your own machine:

```python
class Store:
    """One MongoDB database and its Redis cache. Make one per program and share it: MongoClient
    and the Redis client each keep a pool of connections, and are safe to use from many threads."""

    def __init__(self, mongo_uri=None, db_name=None, redis_url=None):
        mongo_uri = mongo_uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
        db_name = db_name or os.environ.get("RECIPEBOX_DB", "recipebox")
        redis_url = redis_url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        # tz_aware: dates come back as aware datetimes in UTC, not naive ones
        self.client = MongoClient(mongo_uri, tz_aware=True, serverSelectionTimeoutMS=3000, appname="recipebox")
        self.db = self.client[db_name]
        self.recipes = self.db.recipes
        self.cache = redis.Redis.from_url(redis_url, decode_responses=True, socket_timeout=2)
        self.top_key = f"recipebox:{db_name}:top"     # one key per database, so tests can't collide
```

- **`MONGODB_URI`** is a [connection string](/nosql-reference/how-to-query-mongodb-from-python). In production it holds the host names, the user name and the password, which is exactly why it must never be written into the code. (N9 sets that up.)
- **`serverSelectionTimeoutMS=3000`**: if no server answers within 3 seconds, fail with a clear error instead of the default 30-second wait.
- **`appname`** shows up in the server's logs and in `db.currentOp()`, so you can tell which program a connection belongs to.
- **`decode_responses=True`**: Redis stores bytes; this turns replies into `str`.
- Making a `MongoClient` doesn't connect yet. The first query does, so a wrong address shows up there.

Running the same tool against another database is just a different environment: `RECIPEBOX_DB=recipebox_test python3 -m recipebox search`. The tests use that.

## Step 3: BSON types in Python

MongoDB stores [BSON](/nosql-reference/documents-and-bson-types), which has types JSON lacks. pymongo turns each into a Python type, and you need to know which. A short script against the shop sample database:

```python
"""n5_types.py: how BSON types arrive in Python, and how to send them back."""
from datetime import datetime, timezone
from decimal import Decimal

from bson import Decimal128, ObjectId
from pymongo import MongoClient

naive = MongoClient("mongodb://localhost:27017").shop
aware = MongoClient("mongodb://localhost:27017", tz_aware=True).shop

product = naive.products.find_one({"_id": 1}, {"name": 1, "price": 1})
print("price:", repr(product["price"]))
price = product["price"].to_decimal()                     # Decimal128 -> Decimal, for arithmetic
print("three of them:", price * 3)
print("back to BSON:", repr(Decimal128(price * 3)))
print("as a float:", float(Decimal("0.1")) + float(Decimal("0.2")), "(why money is never a float)")

order = naive.orders.find_one({}, {"ordered_at": 1}, sort=[("_id", 1)])
print("naive date:", repr(order["ordered_at"]))
order = aware.orders.find_one({}, {"ordered_at": 1}, sort=[("_id", 1)])
print("aware date:", repr(order["ordered_at"]))
print("as ISO text:", order["ordered_at"].astimezone(timezone.utc).isoformat())

oid = ObjectId()
print("new ObjectId:", len(str(oid)), "hex characters, made in", oid.generation_time.year)
print("from text:", ObjectId(str(oid)) == oid, "| bad text:", ObjectId.is_valid("dal"))
print("now, for storing:", datetime.now(timezone.utc).tzinfo)
```

```text
price: Decimal128('89.00')
three of them: 267.00
back to BSON: Decimal128('267.00')
as a float: 0.30000000000000004 (why money is never a float)
naive date: datetime.datetime(2026, 1, 5, 9, 12)
aware date: datetime.datetime(2026, 1, 5, 9, 12, tzinfo=FixedOffset(datetime.timedelta(0), 'UTC'))
as ISO text: 2026-01-05T09:12:00+00:00
new ObjectId: 24 hex characters, made in 2026
from text: True | bad text: False
now, for storing: UTC
```

- **`Decimal128`** is how the shop stores money. Convert with `.to_decimal()` to calculate, and wrap the result in `Decimal128(...)` to store it. Never convert money to `float`: the last line shows why.
- **Dates** come back as `datetime`. Without `tz_aware=True` they are **naive** (no time zone), even though MongoDB always stores UTC, and a naive datetime is easy to compare wrongly with local time. Turn it on, and store `datetime.now(timezone.utc)`, never `datetime.now()`.
- **`ObjectId`** is the default `_id`. The recipe box uses readable string ids instead (`"dal"`), so text from outside is checked as a slug; a program using ObjectIds checks with `ObjectId.is_valid()` and converts with `ObjectId(text)`.

## Step 4: a function for every job

The rest of the program never sees a filter. It calls `store.search(...)`, `store.get(...)`, `store.add(...)`, and the data layer builds the query from values it has checked. Here's `search`:

```python
    def search(self, text=None, tag=None, ingredient=None, max_minutes=None, vegetarian=None, limit=20):
        """Recipes matching every condition given, quickest first."""
        query = {}
        if text is not None:
            # re.escape: the user's text is matched literally, never as a pattern
            query["title"] = {"$regex": re.escape(_text(text, "search text", 50)), "$options": "i"}
        if tag is not None:
            query["tags"] = _slug(tag, "tag")
        if ingredient is not None:
            query["ingredients.item"] = _text(ingredient, "ingredient", 60).lower()
        if max_minutes is not None:
            query["minutes"] = {"$lte": _int(max_minutes, "max minutes", 1, 24 * 60)}
        if vegetarian is not None:
            if not isinstance(vegetarian, bool):
                raise RecipeError("vegetarian must be true or false")
            query["vegetarian"] = vegetarian
        projection = {"title": 1, "minutes": 1, "vegetarian": 1}
        cursor = self.recipes.find(query, projection).sort([("minutes", 1), ("_id", 1)])
        return list(cursor.limit(_int(limit, "limit", 1, 100)))
```

Each argument that's given adds one condition; together they're ANDed, the same as N1's `find()` filters. Sorting by `minutes` and then `_id` makes the order **deterministic**: two recipes that both take 30 minutes always come out in the same order, which matters for paging and for tests.

The CLI only turns arguments into calls and results into text:

```text
$ python3 -m recipebox search --ingredient eggs
  20 min  pancakes         Fluffy pancakes  (v)
  25 min  frittata         Leftovers frittata  (v)
  30 min  shakshuka        Shakshuka  (v)
(3 found)
$ python3 -m recipebox show dal
Red lentil dal (indian, 35 min, serves 4)
  - red lentils: 250 g
  - onions: 1
  - tomatoes: 200 g
  - cumin: 2 tsp
  tags: dinner, batch-cook, vegan
```

## Step 5: NoSQL injection

Here's the danger the data layer exists to stop. Imagine a web version of the recipe box: the browser sends JSON like `{"id": "dal"}`, and a handler passes the value straight into a filter:

```python
"""n5_naive.py: what goes wrong when a value from outside goes straight into a filter."""
import json

from pymongo import MongoClient

recipes = MongoClient("mongodb://localhost:27017").recipebox.recipes


def show_recipe(body):
    """A naive "show recipe" handler: body is the JSON a web form sent, e.g. {"id": "dal"}."""
    request = json.loads(body)
    recipe = recipes.find_one({"_id": request["id"]})
    return recipe["title"] if recipe else "not found"


def rate_recipe(body):
    """A naive "rate" handler: {"id": "dal", "stars": 5}."""
    request = json.loads(body)
    result = recipes.update_many({"_id": request["id"]}, {"$push": {"ratings": request["stars"]}})
    return f"{result.modified_count} recipe(s) rated"


print(show_recipe('{"id": "dal"}'))
print(show_recipe('{"id": {"$ne": null}}'))
print(show_recipe('{"id": {"$regex": "^c"}}'))
print(rate_recipe('{"id": {"$ne": null}, "stars": 1}'))
recipes.update_many({}, {"$pull": {"ratings": 1}})     # undo the damage for the rest of this page
```

```text
Red lentil dal
Slow beef stew
Weeknight chicken curry
8 recipe(s) rated
```

JSON can carry objects, so `"id"` can arrive as `{"$ne": null}`, and MongoDB reads an object in a filter as **operators**. "The recipe whose id is not null" matches every recipe; the first one is returned. In the second handler, `update_many` with the same trick gave **every** recipe a one-star rating. Nothing was "escaped wrong": the attacker simply sent a different **type** than the code expected. This is [NoSQL injection](/nosql-reference/nosql-injection), and it's the MongoDB form of SQL injection.

The fix is to check the **type and shape** of every value from outside before it goes near a query. Each check in `store.py` returns a clean value of the right type, or raises `RecipeError`:

```python
def _int(value, name, lo, hi):
    # bool is a subclass of int in Python: True would pass as 1 without this check
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise RecipeError(f"{name} must be a whole number from {lo} to {hi}")
    return value


def _slug(value, name):
    if not isinstance(value, str) or not ID.match(value):
        raise RecipeError(f"{name} must be lowercase letters, digits and dashes, like 'red-lentil-dal'")
    return value
```

A dict is not a `str`, so `{"$ne": null}` never gets past `_slug`. Three details are easy to miss:

- **`bool` is an `int`** in Python (`isinstance(True, int)` is `True`), so a check for numbers has to refuse it first, or `"stars": true` becomes a one-star rating.
- **Text used in a `$regex` must be escaped** with `re.escape`. Unescaped, `.*` matches everything, and a pattern like `(a+)+$` can make the server work for a very long time (a **ReDoS**, regular-expression denial of service).
- **Whole documents** from outside are rebuilt field by field (`check_recipe`), and unknown fields are refused, so nobody can slip in `"ratings": [5, 5, 5, 5, 5]` or a `$` key.

```text
$ python3 -m recipebox search ".*"
(0 found)
$ cat sneaky-recipe.json
{
  "_id": "toast",
  "title": "Toast",
  "cuisine": "british",
  "minutes": {"$gt": 0},
  "serves": 1,
  "ingredients": [{"item": "bread", "qty": 2}]
}
$ python3 -m recipebox add sneaky-recipe.json
recipebox: minutes must be a whole number from 1 to 1440
```

> [!TIP]
> The collection's validator from N1 is a second line of defence: even if a bug let a bad value through, MongoDB would refuse a document that breaks the schema. Checks in code give clear messages; the validator guarantees the rule for every program that writes. Keep both.

## Step 6: writes, and the errors they can raise

Adding a recipe checks it, stamps it with the time in UTC, and turns MongoDB's duplicate-key error into a message about the recipe:

```python
    def add(self, data):
        recipe = check_recipe(data)
        recipe["added_at"] = datetime.now(timezone.utc)
        try:
            self.recipes.insert_one(recipe)
        except DuplicateKeyError as err:
            field = "title" if "title" in (err.details or {}).get("keyValue", {}) else "id"
            raise RecipeError(f"a recipe with that {field} already exists") from None
        return recipe["_id"]
```

The `_id` is always unique, and `setup()` added a unique index on `title`, so both are checked by the database itself: two programs adding the same recipe at the same moment can't both succeed, which a "find first, then insert" check in code can't promise. The error's `keyValue` says which one clashed.

Rating uses `update_one` and checks **`matched_count`**: an update that matches nothing isn't an error to MongoDB, but it is to the user.

```python
    def rate(self, recipe_id, stars):
        result = self.recipes.update_one({"_id": _slug(recipe_id, "recipe id")},
                                         {"$push": {"ratings": _int(stars, "stars", 1, 5)}})
        if result.matched_count == 0:
            raise RecipeError(f"no recipe {recipe_id!r}")
        self.cache.delete(self.top_key)      # the cached ranking is now wrong: drop it
```

```text
$ python3 -m recipebox add new-recipe.json
added miso-soup
$ python3 -m recipebox add new-recipe.json
recipebox: a recipe with that id already exists
$ python3 -m recipebox rate no-such-dish 4
recipebox: no recipe 'no-such-dish'
$ python3 -m recipebox rate dal 6
recipebox: stars must be a whole number from 1 to 5
```

`setup()` creates the collection with the N1 validator and the indexes, and is safe to run again: if the collection exists it updates the validator with `collMod`, and `create_index` does nothing when the index is already there.

## Step 7: a cache in front of the slow question

"Which recipes are rated best?" has to read every rating and average them. With eight recipes that's instant; with a million it isn't, and the answer barely changes from minute to minute. That's what a cache is for. The pattern is **cache-aside** ([caching patterns](/nosql-reference/caching-patterns)):

1. Look in Redis. If the answer is there, use it.
2. If not, ask MongoDB, store the answer in Redis **with an expiry time**, and use it.
3. When the data changes, **delete** the cached answer, so the next request rebuilds it.

```python
    def top_rated(self, n=3):
        """(rows, source): the n best-rated recipes, from the cache when it has them."""
        _int(n, "n", 1, TOP_SIZE)
        cached = self.cache.get(self.top_key)
        if cached is not None:
            return json.loads(cached)[:n], "cache"
        rows = list(self.recipes.aggregate([
            {"$match": {"ratings.0": {"$exists": True}}},
            {"$project": {"title": 1, "votes": {"$size": "$ratings"}, "stars": {"$round": [{"$avg": "$ratings"}, 2]}}},
            {"$sort": {"stars": -1, "votes": -1, "_id": 1}},
            {"$limit": TOP_SIZE},
        ]))
        self.cache.set(self.top_key, json.dumps(rows), ex=TOP_TTL)
        return rows[:n], "database"
```

It caches the top 10 once, and `top_rated(n)` slices it, so `top 3` and `top 5` share one key. `"ratings.0": {"$exists": true}` means "has at least one rating". The value is stored as JSON text; everything in it is a string or a number, so it survives the round trip.

```text
$ python3 -m recipebox top
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
(from the cache)
$ redis-cli TTL recipebox:recipebox:top
(integer) 290
$ python3 -m recipebox rate pesto-pasta 5
rated pesto-pasta: 5
$ redis-cli EXISTS recipebox:recipebox:top
(integer) 0
$ python3 -m recipebox top 5
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
 4.50  (2 votes)  Pesto pasta
 4.33  (3 votes)  Red lentil dal
(from the database)
```

The rating deleted the key, so the next `top` went back to MongoDB and saw it. The expiry (`ex=300`, five minutes) is the safety net: if some other program changes ratings without deleting the key, the cache is wrong for at most five minutes.

> [!PITFALL]
> Invalidate **after** the write succeeds, never before. Delete first and another request can rebuild the cache from the old data in the moment before your write lands, and the stale answer then lives for the whole TTL. Even in the right order there's a small window for a race; the TTL limits how long any mistake can last.

## Step 8: tests against the real servers

The data layer's whole job is talking to MongoDB and Redis, so its tests do too. A fake would test what you *think* the servers do. Each test gets a **fresh database** with a random name and its own cache key, and removes both afterwards:

```python
class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(db_name="recipebox_test_" + uuid.uuid4().hex[:8])
        self.store.setup()
        self.store.load([dict(r) for r in RECIPES])

    def tearDown(self):
        self.store.client.drop_database(self.store.db.name)
        self.store.cache.delete(self.store.top_key)
        self.store.close()
```

So the tests never touch your real `recipebox` database, and could even run in parallel. The test for injection feeds the data layer the values an attacker would send:

```python
    def test_operators_from_outside_are_refused(self):
        for bad in ({"$ne": None}, {"$gt": ""}, ["dal"], None, 7):
            with self.subTest(bad=bad), self.assertRaises(RecipeError):
                self.store.get(bad)
```

```text
$ python3 -m unittest
.......
----------------------------------------------------------------------
Ran 7 tests in 0.247s

OK
```

## Practice

**1.** Add a `--cuisine` filter to `search`, checked like the other values, and a test that `{"$ne": "x"}` is refused.

:::solution
In `store.py`, a new keyword argument (at the end, so existing calls don't change) and one more condition:

```python
    def search(self, text=None, tag=None, ingredient=None, max_minutes=None, vegetarian=None, limit=20,
               cuisine=None):
        ...
        if cuisine is not None:
            query["cuisine"] = _slug(cuisine, "cuisine")
```

In `cli.py`, `p.add_argument("--cuisine")` and pass `cuisine=args.cuisine`. A test:

```python
    def test_search_by_cuisine(self):
        self.assertEqual(self.ids(self.store.search(cuisine="indian")), ["dal", "chicken-curry"])
        with self.assertRaises(RecipeError):
            self.store.search(cuisine={"$ne": "x"})
```

```text
['dal', 'chicken-curry']
refused: cuisine must be lowercase letters, digits and dashes, like 'red-lentil-dal'
```
:::

**2.** Add `ingredient_counts(n=5)`: the ingredients used by most recipes, cached for an hour. Which writes have to clear the cache?

:::hint
`$unwind` the ingredients, then `$group` by item. Use a second cache key next to `top_key`.
:::

:::solution
```python
    def ingredient_counts(self, n=5):
        """[(item, recipes)]: the n ingredients used by most recipes, cached for an hour."""
        key = self.top_key.replace(":top", ":ingredients")
        cached = self.cache.get(key)
        if cached is None:
            rows = [(r["_id"], r["recipes"]) for r in self.recipes.aggregate([
                {"$unwind": "$ingredients"},
                {"$group": {"_id": "$ingredients.item", "recipes": {"$sum": 1}}},
                {"$sort": {"recipes": -1, "_id": 1}},
            ])]
            self.cache.set(key, json.dumps(rows), ex=3600)
        else:
            rows = json.loads(cached)
        return [tuple(r) for r in rows[:_int(n, "n", 1, 100)]]
```

```text
[('eggs', 3), ('onions', 3), ('tomatoes', 3), ('cumin', 2), ('parmesan', 2)]
```

`add()` and `load()` change which ingredients exist, so they must delete the key; `rate()` doesn't touch ingredients, so it needn't. JSON has no tuples, so the cached pairs come back as lists, and the last line turns them back into tuples: with the conversion, the answer looks the same whether it came from the cache or the database.
:::

**3.** Without `re.escape`, what would `search(".*")` return, and why is `search("(a+)+$")` worse than a wrong answer?

:::answer
`.*` is a pattern that matches any title, so it would return every recipe (up to the limit): the user would be searching with regular expressions, which they never asked for. `(a+)+$` is a pattern with nested repetition: on a title with a long run of "a"s that doesn't end the right way, the regex engine can try an enormous number of ways to match before giving up, and the server spends that time on one query. Escaped, both are just text to look for.
:::

## Project solution

> [!PROJECT]
> Build **recipebox**: a data layer (`store.py`) that owns every MongoDB and Redis call and checks every value from outside, a CLI with `setup`, `load`, `search`, `show`, `add`, `rate` and `top`, a Redis cache for the top-rated list with a TTL and invalidation, tests against real servers, and a `check.sh` that runs the tests and a scripted session.

:::solution Project solution
`recipebox/store.py`:

```python
"""The recipe box's data layer: every read and write of MongoDB and Redis goes through here.

Nothing outside this module builds a filter or a key. Every value from outside (the command
line, a JSON file, one day a web form) is checked for its type and shape before it reaches a
query, so a value can never turn into a query operator.
"""
import json
import os
import re
from datetime import datetime, timezone

import redis
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

ID = re.compile(r"^[a-z0-9-]{1,60}$")       # recipe ids and tags: lowercase words joined by dashes
TOP_TTL = 300                               # seconds a cached "top rated" list may be served
TOP_SIZE = 10                               # the cache holds the top 10; top_rated(n) slices it

VALIDATOR = {"$jsonSchema": {
    "bsonType": "object",
    "required": ["_id", "title", "cuisine", "minutes", "serves", "ingredients"],
    "properties": {
        "_id": {"bsonType": "string", "pattern": "^[a-z0-9-]+$"},
        "title": {"bsonType": "string", "minLength": 1},
        "cuisine": {"bsonType": "string"},
        "minutes": {"bsonType": ["int", "double"], "minimum": 1},
        "serves": {"bsonType": ["int", "double"], "minimum": 1},
        "vegetarian": {"bsonType": "bool"},
        "tags": {"bsonType": "array", "items": {"bsonType": "string"}, "uniqueItems": True},
        "ingredients": {"bsonType": "array", "minItems": 1, "items": {
            "bsonType": "object", "required": ["item"],
            "properties": {"item": {"bsonType": "string"}, "qty": {"bsonType": ["int", "double"]},
                           "unit": {"bsonType": "string"}}}},
        "ratings": {"bsonType": "array", "items": {"bsonType": ["int", "double"], "minimum": 1, "maximum": 5}},
        "added_at": {"bsonType": "date"},
    },
}}


class RecipeError(Exception):
    """A request the recipe box refuses: bad input, a missing recipe, a duplicate."""


# ---- checks: each returns a clean value of the right type, or raises RecipeError ----

def _text(value, name, max_len=100):
    if not isinstance(value, str) or not value.strip() or len(value) > max_len:
        raise RecipeError(f"{name} must be text of 1 to {max_len} characters")
    return value.strip()


def _int(value, name, lo, hi):
    # bool is a subclass of int in Python: True would pass as 1 without this check
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise RecipeError(f"{name} must be a whole number from {lo} to {hi}")
    return value


def _number(value, name, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        raise RecipeError(f"{name} must be a number from {lo} to {hi}")
    return value


def _slug(value, name):
    if not isinstance(value, str) or not ID.match(value):
        raise RecipeError(f"{name} must be lowercase letters, digits and dashes, like 'red-lentil-dal'")
    return value


def check_recipe(data):
    """A new recipe as a clean dict with only the known fields, or RecipeError."""
    if not isinstance(data, dict):
        raise RecipeError("a recipe must be a JSON object")
    unknown = set(data) - {"_id", "title", "cuisine", "minutes", "serves", "vegetarian", "tags", "ingredients"}
    if unknown:
        raise RecipeError(f"unknown fields: {', '.join(sorted(unknown))}")
    recipe = {
        "_id": _slug(data.get("_id"), "_id"),
        "title": _text(data.get("title"), "title"),
        "cuisine": _slug(data.get("cuisine"), "cuisine"),
        "minutes": _int(data.get("minutes"), "minutes", 1, 24 * 60),
        "serves": _int(data.get("serves"), "serves", 1, 100),
        "vegetarian": data.get("vegetarian", False),
        "tags": [_slug(t, "a tag") for t in data.get("tags", [])] if isinstance(data.get("tags", []), list) else None,
        "ingredients": [],
    }
    if not isinstance(recipe["vegetarian"], bool):
        raise RecipeError("vegetarian must be true or false")
    if recipe["tags"] is None or len(set(recipe["tags"])) != len(recipe["tags"]):
        raise RecipeError("tags must be a list of different tags")
    items = data.get("ingredients")
    if not isinstance(items, list) or not items:
        raise RecipeError("ingredients must be a list with at least one ingredient")
    for item in items:
        if not isinstance(item, dict) or set(item) - {"item", "qty", "unit"}:
            raise RecipeError("each ingredient is an object with item, and optionally qty and unit")
        clean = {"item": _text(item.get("item"), "an ingredient's item", 60)}
        if "qty" in item:
            clean["qty"] = _number(item["qty"], "qty", 0.01, 10000)
        if "unit" in item:
            clean["unit"] = _text(item["unit"], "unit", 20)
        recipe["ingredients"].append(clean)
    return recipe


# ---- the store ----

class Store:
    """One MongoDB database and its Redis cache. Make one per program and share it: MongoClient
    and the Redis client each keep a pool of connections, and are safe to use from many threads."""

    def __init__(self, mongo_uri=None, db_name=None, redis_url=None):
        mongo_uri = mongo_uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
        db_name = db_name or os.environ.get("RECIPEBOX_DB", "recipebox")
        redis_url = redis_url or os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        # tz_aware: dates come back as aware datetimes in UTC, not naive ones
        self.client = MongoClient(mongo_uri, tz_aware=True, serverSelectionTimeoutMS=3000, appname="recipebox")
        self.db = self.client[db_name]
        self.recipes = self.db.recipes
        self.cache = redis.Redis.from_url(redis_url, decode_responses=True, socket_timeout=2)
        self.top_key = f"recipebox:{db_name}:top"     # one key per database, so tests can't collide

    def close(self):
        self.client.close()
        self.cache.close()

    def setup(self):
        """Create the collection with its validator and indexes; safe to run again."""
        if "recipes" in self.db.list_collection_names():
            self.db.command("collMod", "recipes", validator=VALIDATOR)
        else:
            self.db.create_collection("recipes", validator=VALIDATOR)
        self.recipes.create_index([("title", ASCENDING)], unique=True)
        self.recipes.create_index([("tags", ASCENDING)])
        self.recipes.create_index([("ingredients.item", ASCENDING)])

    def load(self, recipes):
        """Insert a list of recipes from a trusted file (the starting data), replacing the collection."""
        self.recipes.delete_many({})
        self.recipes.insert_many(recipes)
        self.cache.delete(self.top_key)
        return len(recipes)

    def get(self, recipe_id):
        recipe = self.recipes.find_one({"_id": _slug(recipe_id, "recipe id")})
        if recipe is None:
            raise RecipeError(f"no recipe {recipe_id!r}")
        return recipe

    def search(self, text=None, tag=None, ingredient=None, max_minutes=None, vegetarian=None, limit=20):
        """Recipes matching every condition given, quickest first."""
        query = {}
        if text is not None:
            # re.escape: the user's text is matched literally, never as a pattern
            query["title"] = {"$regex": re.escape(_text(text, "search text", 50)), "$options": "i"}
        if tag is not None:
            query["tags"] = _slug(tag, "tag")
        if ingredient is not None:
            query["ingredients.item"] = _text(ingredient, "ingredient", 60).lower()
        if max_minutes is not None:
            query["minutes"] = {"$lte": _int(max_minutes, "max minutes", 1, 24 * 60)}
        if vegetarian is not None:
            if not isinstance(vegetarian, bool):
                raise RecipeError("vegetarian must be true or false")
            query["vegetarian"] = vegetarian
        projection = {"title": 1, "minutes": 1, "vegetarian": 1}
        cursor = self.recipes.find(query, projection).sort([("minutes", 1), ("_id", 1)])
        return list(cursor.limit(_int(limit, "limit", 1, 100)))

    def add(self, data):
        recipe = check_recipe(data)
        recipe["added_at"] = datetime.now(timezone.utc)
        try:
            self.recipes.insert_one(recipe)
        except DuplicateKeyError as err:
            field = "title" if "title" in (err.details or {}).get("keyValue", {}) else "id"
            raise RecipeError(f"a recipe with that {field} already exists") from None
        return recipe["_id"]

    def rate(self, recipe_id, stars):
        result = self.recipes.update_one({"_id": _slug(recipe_id, "recipe id")},
                                         {"$push": {"ratings": _int(stars, "stars", 1, 5)}})
        if result.matched_count == 0:
            raise RecipeError(f"no recipe {recipe_id!r}")
        self.cache.delete(self.top_key)      # the cached ranking is now wrong: drop it

    def top_rated(self, n=3):
        """(rows, source): the n best-rated recipes, from the cache when it has them."""
        _int(n, "n", 1, TOP_SIZE)
        cached = self.cache.get(self.top_key)
        if cached is not None:
            return json.loads(cached)[:n], "cache"
        rows = list(self.recipes.aggregate([
            {"$match": {"ratings.0": {"$exists": True}}},
            {"$project": {"title": 1, "votes": {"$size": "$ratings"}, "stars": {"$round": [{"$avg": "$ratings"}, 2]}}},
            {"$sort": {"stars": -1, "votes": -1, "_id": 1}},
            {"$limit": TOP_SIZE},
        ]))
        self.cache.set(self.top_key, json.dumps(rows), ex=TOP_TTL)
        return rows[:n], "database"
```

`recipebox/cli.py`:

```python
"""recipebox: search, add and rate recipes.

    python3 -m recipebox setup                      create the collection, validator and indexes
    python3 -m recipebox load recipes.json          replace every recipe with the ones in a file
    python3 -m recipebox search [TEXT] [--tag T] [--ingredient I] [--max-minutes N] [--vegetarian]
    python3 -m recipebox show ID
    python3 -m recipebox add recipe.json            add one recipe from a JSON file
    python3 -m recipebox rate ID STARS              STARS is 1 to 5
    python3 -m recipebox top [N]                    the N best-rated recipes (default 3)

MONGODB_URI, RECIPEBOX_DB and REDIS_URL choose the servers and the database.
"""
import argparse
import json
import sys

from pymongo.errors import PyMongoError
from redis.exceptions import RedisError

from .store import RecipeError, Store


def main(argv=None):
    parser = argparse.ArgumentParser(prog="recipebox", description="Search, add and rate recipes.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup")
    sub.add_parser("load").add_argument("file")
    p = sub.add_parser("search")
    p.add_argument("text", nargs="?")
    p.add_argument("--tag")
    p.add_argument("--ingredient")
    p.add_argument("--max-minutes", type=int)
    p.add_argument("--vegetarian", action="store_true", default=None)
    sub.add_parser("show").add_argument("id")
    sub.add_parser("add").add_argument("file")
    p = sub.add_parser("rate")
    p.add_argument("id")
    p.add_argument("stars", type=int)
    sub.add_parser("top").add_argument("n", nargs="?", type=int, default=3)
    args = parser.parse_args(argv)

    store = Store()
    try:
        if args.command == "setup":
            store.setup()
            print("collection, validator and indexes are in place")
        elif args.command == "load":
            with open(args.file, encoding="utf-8") as f:
                print(f"loaded {store.load(json.load(f))} recipes")
        elif args.command == "search":
            rows = store.search(args.text, args.tag, args.ingredient, args.max_minutes, args.vegetarian)
            for r in rows:
                veg = "  (v)" if r.get("vegetarian") else ""
                print(f"{r['minutes']:>4} min  {r['_id']:<16} {r['title']}{veg}")
            print(f"({len(rows)} found)")
        elif args.command == "show":
            r = store.get(args.id)
            print(f"{r['title']} ({r['cuisine']}, {r['minutes']} min, serves {r['serves']})")
            for i in r["ingredients"]:
                amount = " ".join(str(x) for x in (i.get("qty"), i.get("unit")) if x is not None)
                print(f"  - {i['item']}" + (f": {amount}" if amount else ""))
            if r.get("tags"):
                print("  tags: " + ", ".join(r["tags"]))
        elif args.command == "add":
            with open(args.file, encoding="utf-8") as f:
                print(f"added {store.add(json.load(f))}")
        elif args.command == "rate":
            store.rate(args.id, args.stars)
            print(f"rated {args.id}: {args.stars}")
        elif args.command == "top":
            rows, source = store.top_rated(args.n)
            for r in rows:
                print(f"{r['stars']:>5.2f}  ({r['votes']} votes)  {r['title']}")
            print(f"(from the {source})")
        return 0
    except RecipeError as err:
        print(f"recipebox: {err}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as err:
        print(f"recipebox: that file isn't valid JSON: {err}", file=sys.stderr)
        return 1
    except (PyMongoError, RedisError) as err:
        print(f"recipebox: database problem: {err}", file=sys.stderr)
        return 2
    finally:
        store.close()
```

`recipebox/__init__.py`:

```python
"""recipebox: the N1 recipe box as a command-line tool, with a tested data layer and a Redis cache."""
from .store import RecipeError, Store, check_recipe

__all__ = ["RecipeError", "Store", "check_recipe"]
```

`recipebox/__main__.py`:

```python
import sys

from .cli import main

sys.exit(main())
```

`tests/test_store.py` (and an empty `tests/__init__.py`):

```python
"""Tests for the data layer, against real MongoDB and Redis servers.

Each test gets a fresh database with a random name (and its own cache key), and drops it
afterwards, so tests never see each other's data or anything of yours.
Run: python3 -m unittest      (MONGODB_URI and REDIS_URL as for the tool)
"""
import json
import unittest
import uuid
from datetime import datetime
from pathlib import Path

from recipebox import RecipeError, Store

RECIPES = json.loads((Path(__file__).parent.parent / "recipes.json").read_text(encoding="utf-8"))
NEW = {"_id": "miso-soup", "title": "Miso soup", "cuisine": "japanese", "minutes": 10, "serves": 2,
       "vegetarian": True, "tags": ["quick", "soup"],
       "ingredients": [{"item": "miso", "qty": 2, "unit": "tbsp"}, {"item": "tofu", "qty": 150, "unit": "g"}]}


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(db_name="recipebox_test_" + uuid.uuid4().hex[:8])
        self.store.setup()
        self.store.load([dict(r) for r in RECIPES])

    def tearDown(self):
        self.store.client.drop_database(self.store.db.name)
        self.store.cache.delete(self.store.top_key)
        self.store.close()

    def ids(self, rows):
        return [r["_id"] for r in rows]

    def test_search_combines_conditions_quickest_first(self):
        rows = self.store.search(ingredient="eggs", vegetarian=True, max_minutes=25)
        self.assertEqual(self.ids(rows), ["pancakes", "frittata"])

    def test_search_text_is_literal_and_case_insensitive(self):
        self.assertEqual(self.ids(self.store.search("PASTA")), ["pesto-pasta"])
        self.assertEqual(self.store.search("pan("), [])          # not a broken regex
        self.assertEqual(self.store.search(".*"), [])            # not "match everything"

    def test_operators_from_outside_are_refused(self):
        for bad in ({"$ne": None}, {"$gt": ""}, ["dal"], None, 7):
            with self.subTest(bad=bad), self.assertRaises(RecipeError):
                self.store.get(bad)
        with self.assertRaises(RecipeError):
            self.store.search(tag={"$exists": True})
        with self.assertRaises(RecipeError):
            self.store.search(max_minutes="30")
        with self.assertRaises(RecipeError):
            self.store.rate("dal", True)                          # bool is not a number of stars

    def test_add_checks_and_stores_a_date(self):
        self.assertEqual(self.store.add(NEW), "miso-soup")
        saved = self.store.get("miso-soup")
        self.assertIsInstance(saved["added_at"], datetime)
        self.assertEqual(saved["added_at"].utcoffset().total_seconds(), 0)
        with self.assertRaisesRegex(RecipeError, "id already exists"):
            self.store.add(NEW)
        with self.assertRaisesRegex(RecipeError, "title already exists"):
            self.store.add({**NEW, "_id": "miso-soup-2"})
        with self.assertRaisesRegex(RecipeError, "unknown fields: ratings"):
            self.store.add({**NEW, "_id": "x", "title": "X", "ratings": [5, 5, 5]})
        with self.assertRaisesRegex(RecipeError, "minutes"):
            self.store.add({**NEW, "_id": "y", "title": "Y", "minutes": {"$gt": 0}})

    def test_rate_missing_recipe(self):
        with self.assertRaisesRegex(RecipeError, "no recipe"):
            self.store.rate("no-such-recipe", 4)

    def test_top_rated_is_cached_and_a_rating_clears_it(self):
        rows, source = self.store.top_rated(2)
        self.assertEqual((self.ids(rows), source), (["shakshuka", "pancakes"], "database"))
        self.assertEqual(self.store.top_rated(2)[1], "cache")
        self.assertGreater(self.store.cache.ttl(self.store.top_key), 0)
        for _ in range(3):
            self.store.rate("pesto-pasta", 5)                     # 4, 5, 5, 5: 4.75
        rows, source = self.store.top_rated(2)
        self.assertEqual((self.ids(rows), source), (["shakshuka", "pesto-pasta"], "database"))

    def test_setup_twice_is_fine(self):
        self.store.setup()
        self.assertIn("title_1", self.store.recipes.index_information())


if __name__ == "__main__":
    unittest.main()
```

`recipes.json`:

```json
[
  {"_id": "beef-stew", "title": "Slow beef stew", "cuisine": "british", "minutes": 180, "serves": 6, "vegetarian": false, "tags": ["dinner", "batch-cook"], "ratings": [5, 4], "ingredients": [{"item": "beef", "qty": 1, "unit": "kg"}, {"item": "carrots", "qty": 4}, {"item": "onions", "qty": 2}, {"item": "stock", "qty": 1, "unit": "l"}]},
  {"_id": "chicken-curry", "title": "Weeknight chicken curry", "cuisine": "indian", "minutes": 45, "serves": 4, "vegetarian": false, "tags": ["dinner", "spicy"], "ratings": [4, 3, 4, 5], "ingredients": [{"item": "chicken thighs", "qty": 600, "unit": "g"}, {"item": "onions", "qty": 2}, {"item": "tomatoes", "qty": 400, "unit": "g"}, {"item": "garam masala", "qty": 2, "unit": "tbsp"}]},
  {"_id": "dal", "title": "Red lentil dal", "cuisine": "indian", "minutes": 35, "serves": 4, "vegetarian": true, "tags": ["dinner", "batch-cook", "vegan"], "ratings": [5, 4, 4], "ingredients": [{"item": "red lentils", "qty": 250, "unit": "g"}, {"item": "onions", "qty": 1}, {"item": "tomatoes", "qty": 200, "unit": "g"}, {"item": "cumin", "qty": 2, "unit": "tsp"}]},
  {"_id": "frittata", "title": "Leftovers frittata", "cuisine": "italian", "minutes": 25, "serves": 3, "vegetarian": true, "tags": ["one-pan", "quick"], "ingredients": [{"item": "eggs", "qty": 6}, {"item": "potatoes", "qty": 300, "unit": "g"}, {"item": "parmesan", "qty": 30, "unit": "g"}]},
  {"_id": "pancakes", "title": "Fluffy pancakes", "cuisine": "american", "minutes": 20, "serves": 4, "vegetarian": true, "tags": ["breakfast", "sweet"], "ratings": [5, 4, 5], "ingredients": [{"item": "flour", "qty": 200, "unit": "g"}, {"item": "milk", "qty": 300, "unit": "ml"}, {"item": "eggs", "qty": 2}, {"item": "baking powder", "qty": 2, "unit": "tsp"}]},
  {"_id": "pesto-pasta", "title": "Pesto pasta", "cuisine": "italian", "minutes": 15, "serves": 2, "vegetarian": true, "tags": ["dinner", "quick"], "ratings": [4], "ingredients": [{"item": "pasta", "qty": 200, "unit": "g"}, {"item": "basil", "qty": 1, "unit": "bunch"}, {"item": "parmesan", "qty": 50, "unit": "g"}, {"item": "pine nuts", "qty": 30, "unit": "g"}]},
  {"_id": "shakshuka", "title": "Shakshuka", "cuisine": "middle-eastern", "minutes": 30, "serves": 2, "vegetarian": true, "tags": ["breakfast", "one-pan", "spicy"], "ratings": [5, 5], "ingredients": [{"item": "eggs", "qty": 4}, {"item": "tomatoes", "qty": 400, "unit": "g"}, {"item": "peppers", "qty": 2}, {"item": "cumin", "qty": 1, "unit": "tsp"}]},
  {"_id": "tacos", "title": "Fish tacos", "cuisine": "mexican", "minutes": 30, "serves": 4, "vegetarian": false, "tags": ["dinner", "quick"], "ratings": [3, 4], "ingredients": [{"item": "white fish", "qty": 500, "unit": "g"}, {"item": "tortillas", "qty": 8}, {"item": "limes", "qty": 2}, {"item": "cabbage", "qty": 0.25}]}
]
```

`new-recipe.json`:

```json
{
  "_id": "miso-soup",
  "title": "Miso soup",
  "cuisine": "japanese",
  "minutes": 10,
  "serves": 2,
  "vegetarian": true,
  "tags": ["quick", "soup"],
  "ingredients": [
    {"item": "miso", "qty": 2, "unit": "tbsp"},
    {"item": "tofu", "qty": 150, "unit": "g"},
    {"item": "spring onions", "qty": 2}
  ]
}
```

`sneaky-recipe.json`:

```json
{
  "_id": "toast",
  "title": "Toast",
  "cuisine": "british",
  "minutes": {"$gt": 0},
  "serves": 1,
  "ingredients": [{"item": "bread", "qty": 2}]
}
```

`session.sh`:

```bash
#!/bin/sh
# session.sh - set up a fresh recipe box, use it, and remove it again.
# Uses the database recipebox_session; set PYTHON to an interpreter with pymongo and redis.
set -u
cd "$(dirname "$0")"
export RECIPEBOX_DB=recipebox_session
py=${PYTHON:-python3}
rb() { "$py" -m recipebox "$@" 2>&1; }
echo "== setup";                          rb setup; rb load recipes.json
echo "== quick vegetarian recipes";       rb search --max-minutes 30 --vegetarian
echo "== anything with eggs";             rb search --ingredient eggs
echo "== title search, as typed";         rb search 'PAN'
echo "== a pattern is just text";         rb search '.*'
echo "== show dal";                       rb show dal
echo "== add miso soup";                  rb add new-recipe.json
echo "== and again";                      rb add new-recipe.json
echo "== a file with an operator in it";  rb add sneaky-recipe.json
echo "== top 3, twice";                   rb top; rb top
echo "== three 5-star ratings for pesto"; rb rate pesto-pasta 5 > /dev/null; rb rate pesto-pasta 5 > /dev/null; rb rate pesto-pasta 5
echo "== top 3 again";                    rb top
echo "== bad ratings";                    rb rate pesto-pasta 6; rb rate no-such-dish 4
"$py" -c "from recipebox import Store; s = Store(); s.client.drop_database(s.db.name); s.cache.delete(s.top_key); s.close()"
```

`expected.txt`:

```text
== setup
collection, validator and indexes are in place
loaded 8 recipes
== quick vegetarian recipes
  15 min  pesto-pasta      Pesto pasta  (v)
  20 min  pancakes         Fluffy pancakes  (v)
  25 min  frittata         Leftovers frittata  (v)
  30 min  shakshuka        Shakshuka  (v)
(4 found)
== anything with eggs
  20 min  pancakes         Fluffy pancakes  (v)
  25 min  frittata         Leftovers frittata  (v)
  30 min  shakshuka        Shakshuka  (v)
(3 found)
== title search, as typed
  20 min  pancakes         Fluffy pancakes  (v)
(1 found)
== a pattern is just text
(0 found)
== show dal
Red lentil dal (indian, 35 min, serves 4)
  - red lentils: 250 g
  - onions: 1
  - tomatoes: 200 g
  - cumin: 2 tsp
  tags: dinner, batch-cook, vegan
== add miso soup
added miso-soup
== and again
recipebox: a recipe with that id already exists
== a file with an operator in it
recipebox: minutes must be a whole number from 1 to 1440
== top 3, twice
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
(from the database)
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (2 votes)  Slow beef stew
(from the cache)
== three 5-star ratings for pesto
rated pesto-pasta: 5
== top 3 again
 5.00  (2 votes)  Shakshuka
 4.75  (4 votes)  Pesto pasta
 4.67  (3 votes)  Fluffy pancakes
(from the database)
== bad ratings
recipebox: stars must be a whole number from 1 to 5
recipebox: no recipe 'no-such-dish'
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - run the tests and the scripted session against real MongoDB and Redis.
#   PYTHON=.venv/bin/python sh check.sh       (MONGODB_URI and REDIS_URL if not the defaults)
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
if ! out=$("$py" -m unittest -q 2>&1); then
    echo "$out" >&2
    exit 1
fi
echo "tests: $(echo "$out" | grep '^Ran'), all passed"
PYTHON=$py sh session.sh > actual.txt
if diff -u expected.txt actual.txt; then
    echo "session: output matches"
    rm actual.txt
else
    echo "session: output differs (see above)" >&2
    exit 1
fi
```

```text
$ PYTHON=.venv/bin/python sh check.sh
tests: Ran 7 tests in 0.219s, all passed
session: output matches
```

`session.sh` uses its own database, `recipebox_session`, and drops it at the end, so your own recipes are never touched.
:::

> [!CHALLENGE]
> Put a small web API in front of the data layer (Python's `http.server`, or a framework such as Flask or FastAPI): `GET /recipes?tag=quick`, `GET /recipes/<id>`, `POST /recipes` and `POST /recipes/<id>/ratings`. Then attack it: send `{"$ne": null}`, `true` and arrays wherever a value goes, and check every one gets a clean 400 error and never a 500.

## Quick reference

| Task | Python |
|---|---|
| connect (once per program) | `MongoClient(os.environ["MONGODB_URI"], tz_aware=True, serverSelectionTimeoutMS=3000)` |
| Redis client | `redis.Redis.from_url(url, decode_responses=True)` |
| find one / many | `coll.find_one(filter)`, `list(coll.find(filter, projection).sort(...).limit(n))` |
| insert, catch duplicates | `coll.insert_one(doc)`; `except DuplicateKeyError as err: err.details["keyValue"]` |
| update, check it matched | `result = coll.update_one(f, u)`; `result.matched_count` |
| money | `Decimal128(Decimal("9.99"))`, `value.to_decimal()` |
| now, for storing | `datetime.now(timezone.utc)` |
| text into `$regex` | `re.escape(text)` |
| refuse operators | check `isinstance(value, str)` (or `int`, and not `bool`) before using it |
| cache-aside | `GET`; on a miss, query and `SET key value EX seconds`; `DEL` after writes |
| test database | a random name per test, dropped in `tearDown` |

## Self-check

1. Why make one `MongoClient` for the whole program instead of one per query?

:::answer
A client is a pool of connections plus background monitoring. Creating one per query opens new connections every time (slow, and a busy program can run the server out of connections) and throws the pool away. One shared client reuses connections, and it's safe to share between threads.
:::

2. A login handler does `users.find_one({"name": body["name"], "password": body["password"]})` with the JSON from a form. What can an attacker send, and what are the two things wrong?

:::answer
`{"name": "admin", "password": {"$ne": null}}`: "the user called admin whose password is not null" matches, and the attacker is logged in as admin without knowing the password. First fix: check that both values are strings before they go near a filter. Second: passwords must never be stored or compared as plain text. Store a slow, salted hash (for example with `argon2-cffi` or `bcrypt`), fetch the user by the checked name alone, and verify the password against the hash in code.
:::

3. Why does `_int` refuse `True` explicitly?

:::answer
In Python `bool` is a subclass of `int`, so `isinstance(True, int)` is `True` and `True == 1`. Without the extra check, JSON `true` would pass as the number 1.
:::

4. The top-rated list is cached for five minutes. A rating is added through a different program that doesn't know about the cache. What do users see, and for how long?

:::answer
The old ranking, until the cached key expires: at most five minutes after it was stored. That's why every cached value gets a TTL. Invalidation on write makes the cache right immediately for writes that go through the data layer, and the TTL limits the damage from writes that don't.
:::

5. Why do the tests run against real MongoDB and Redis instead of mocks?

:::answer
The data layer's job is to send the right queries and handle the real replies: filters, sorting, unique indexes, validators, TTLs. A mock only returns what the test author expected, so it can't catch a wrong filter or a misunderstanding of how the server behaves. With a fresh database per test, real servers are fast and safe to use.
:::
