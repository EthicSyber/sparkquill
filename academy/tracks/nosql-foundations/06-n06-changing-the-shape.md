---
title: "N6: Changing the shape"
group: "Part 4: NoSQL in applications"
summary: Change a live collection's schema safely - schema versions, migration scripts with updateMany and update pipelines, reading both shapes during a rollout, and tightening validation on existing data.
---
## What you'll build

MongoDB doesn't make every document in a collection have the same fields. That's often described as "schemaless", and it's half true: the database doesn't force one shape, but your **code** expects one. The day you rename a field, every document written before that day still has the old name, and every query and every line of code that reads it has to cope. In this module you'll change the shape of the [N1](/tracks/nosql-foundations/n01-recipe-box) recipe box three times, safely, with a way back each time.

The project is **recipe-migrations**: three numbered migrations and a runner that applies them in order, records what it did, refuses to run twice at once, and can undo every step:

```text
$ python3 reset.py recipes
recipes: 8 recipes, as N1 left them
$ python3 migrate.py recipes --status
0001_serves_to_servings.py   pending
0002_metric_units.py         pending
0003_ratings_collection.py   pending
$ python3 migrate.py recipes
up    0001_serves_to_servings.py
up    0002_metric_units.py
up    0003_ratings_collection.py
now at migration 3
$ python3 migrate.py recipes
database is up to date
```

## What you'll learn

- Why a collection without a fixed schema still needs a plan for change
- A **`schema_version`** field, and code that reads every version during a rollout
- **Update pipelines**: `updateMany` with aggregation stages, to compute the new shape from the old
- **Dry runs**: previewing a change with `aggregate` before writing it
- Finding documents that would fail a new validator **before** turning it on, with `$nor` and `$jsonSchema`
- `validationLevel` and `validationAction` during a rollout
- Renaming a field, normalising values, and moving an embedded array into its own collection
- Migrations that are safe to run again after a crash, because MongoDB can't roll them back for you

You need the setup from [N0](/tracks/nosql-foundations/n00-setup), Python 3.12+ with `pymongo` (from [N5](/tracks/nosql-foundations/n05-python-data-layer)), and the recipe box from N1.

## Step 1: what goes wrong without a plan

The project's `reset.py` rebuilds the recipe box exactly as N1 left it: eight recipes and N1's validator, which requires a field called `serves`:

```text
$ python3 reset.py recipes
recipes: 8 recipes, as N1 left them
```

Suppose you decide `servings` is a better name, and rename it in one recipe straight away:

```js
db.recipes.updateOne({ _id: "dal" }, [{ $set: { servings: "$serves" } }, { $unset: "serves" }])
```

```text
MongoServerError: Plan executor error during update :: caused by :: Document failed validation
```

The [validator](/nosql-reference/schema-validation) refused, which is the validator doing its job: `serves` is required. So you switch it to only **warn**:

```js
db.runCommand({ collMod: "recipes", validationAction: "warn" })
```

```text
{ ok: 1 }
```

```js
db.recipes.updateOne({ _id: "dal" }, [{ $set: { servings: "$serves" } }, { $unset: "serves" }])
```

```text
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 1,
  upsertedCount: 0
}
```

Now the collection has two shapes, and every query written for the old one quietly gives wrong answers. "Recipes for four or more" has lost the dal:

```js
db.recipes.find({ serves: { $gte: 4 } }, { _id: 1 }).toArray()
```

```text
[
  { _id: 'beef-stew' },
  { _id: 'chicken-curry' },
  { _id: 'pancakes' },
  { _id: 'tacos' }
]
```

No error, just a missing recipe. With `validationAction: "warn"` the server writes the problem to its log instead of refusing it:

```js
db.adminCommand({ getLog: "global" }).log.map(JSON.parse)
  .filter(entry => entry.msg === "Document would fail validation")
  .map(entry => ({ msg: entry.msg, missing: entry.attr.errInfo.details.schemaRulesNotSatisfied[0].missingProperties }))
  .slice(-1)
```

```text
[ { msg: 'Document would fail validation', missing: [ 'serves' ] } ]
```

A schema change needs what a SQL migration has ([S5](/tracks/sql-foundations/s05-migrations-and-a-data-layer) is the same idea for SQL): a **numbered, recorded step** that changes every document and the validator together, and code that copes with both shapes while that happens. Put the recipe box back as it was before going on:

```text
$ python3 reset.py recipes
recipes: 8 recipes, as N1 left them
```

## Step 2: a version on every document

Each migration stamps the documents it changes with a **`schema_version`**. N1's documents have none, so they count as version 1. Then:

- a migration finds the documents it still has to change by their version (`{ schema_version: 2 }`), so it never changes one twice,
- code that reads documents can tell which shape it has,
- a query for "anything not yet migrated" is one `find`.

The three migrations in this module, and the versions they move documents between:

| Migration | Change | Documents |
|---|---|---|
| `0001_serves_to_servings` | rename `serves` to `servings` | 1 → 2 |
| `0002_metric_units` | store weights in g and volumes in ml (kg → g, l → ml) | 2 → 3 |
| `0003_ratings_collection` | move the `ratings` array into its own collection, keep a summary | 3 → 4 |

Migration numbers and document versions are two different counters: migration 3 leaves documents at version 4.

## Step 3: the runner

`migrate.py` is a Python cousin of S5's SQL runner. Each migration is a file `migrations/NNNN_name.py` with two functions, `up(db)` and `down(db)`. The runner:

- applies pending migrations in order, and **records** each one in a `schema_migrations` collection with a SHA-256 checksum of its file,
- refuses to run if an applied migration's file has since been **edited** (history is fixed: change things with a new migration),
- undoes migrations newest first with `--to N`,
- takes a **lock** first, so two deploys can't migrate the same database at once.

The lock is a document with a fixed `_id`. `_id` is always unique, so only one `insert_one` can succeed; the second runner gets a duplicate-key error and stops:

```python
class Lock:
    """Only one runner at a time: a document with a fixed _id can only be inserted once."""

    def __init__(self, db):
        self.coll = db.migration_lock

    def __enter__(self):
        try:
            self.coll.insert_one({"_id": "lock", "by": socket.gethostname(), "pid": os.getpid(),
                                  "since": datetime.now(timezone.utc)})
        except DuplicateKeyError:
            holder = self.coll.find_one({"_id": "lock"})
            raise MigrationError(f"another migration is running (pid {holder['pid']} on {holder['by']}, "
                                 f"since {holder['since']:%Y-%m-%d %H:%M} UTC); if it crashed, delete "
                                 "the document in migration_lock") from None

    def __exit__(self, *exc):
        self.coll.delete_one({"_id": "lock"})
```

The whole runner is in the project solution.

### No transaction to save you

There's one big difference from SQL. In S5, each migration ran inside a transaction, so a failure halfway left nothing behind. MongoDB has [transactions](/nosql-reference/transactions-and-write-concern) too, but only on a replica set, they can't include `collMod` or index builds, and a migration that touches a million documents is far too big for one. So a MongoDB migration has to be safe in a different way: **idempotent**, meaning that running it again after a crash finishes the job instead of doing it twice. Every `up` and `down` in this project only touches documents still at the old version, and the tests run each one twice to prove it.

## Step 4: rename a field, and the validator with it

Migration 0001 is the rename from Step 1, done properly:

```python
def up(db):
    set_validator(db, "recipes", EITHER)
    db.recipes.update_many(
        {"schema_version": {"$exists": False}},          # only documents not migrated yet
        [{"$set": {"servings": "$serves", "schema_version": 2}}, {"$unset": "serves"}])
    if failing(db, "recipes", NEW):
        raise RuntimeError("some recipes don't fit the new schema; the validator still accepts both")
    set_validator(db, "recipes", NEW)
```

The order matters:

1. **Relax** the validator to accept either shape: `EITHER = {"oneOf": [OLD, NEW]}`. While the migration runs, and while old copies of the program are still running, both shapes are valid.
2. **Change** the documents. The second argument to `update_many` is a list, which makes it an **update pipeline**: aggregation stages that can compute the new value from the document's own fields (`"$serves"`). The plain operator `$rename` would also work for a simple rename, but a pipeline can do anything an aggregation can, which the next two migrations need.
3. **Check** that nothing would fail the new schema (`failing` counts documents that don't match it).
4. **Tighten** the validator to the new shape only.

Each migration holds its own copy of the schemas it moves between (`OLD`, `NEW`). It doesn't import them from the app, because the app's schema will keep changing, and a migration must mean the same thing in a year as it does today. The two helpers it does use live in `mtools.py`, which never changes:

```python
"""mtools: small helpers that migrations may use. Keep this file stable: a migration that has
run must still mean the same thing years later, so migrations never import the app's own code."""


def set_validator(db, name, schema, level="strict", action="error"):
    """Replace a collection's validator. level "moderate" skips documents that already break it."""
    db.command("collMod", name, validator={"$jsonSchema": schema},
               validationLevel=level, validationAction=action)


def failing(db, name, schema):
    """How many documents in the collection would break this schema."""
    return db[name].count_documents({"$nor": [{"$jsonSchema": schema}]})
```

`down()` is the same in reverse: relax, rename back, tighten to the old schema.

## Step 5: compute new values, with a dry run first

Migration 0002 converts kg to g and l to ml, so that amounts can be compared and added up. Before changing anything, **preview** the change: the same expression in an `aggregate` with `$project` shows what the documents *would* become and writes nothing. Here it is on the beef stew, the one recipe with kg and l:

```text
$ python3 migrate.py recipes --to 1
up    0001_serves_to_servings.py
now at migration 1
```

```js
db.recipes.aggregate([
  { $match: { _id: "beef-stew" } },
  { $project: { _id: 0, ingredients: { $map: { input: "$ingredients", as: "i", in: { $switch: {
      branches: [
        { case: { $eq: ["$$i.unit", "kg"] },
          then: { item: "$$i.item", qty: { $multiply: ["$$i.qty", 1000] }, unit: "g", as_written: { qty: "$$i.qty", unit: "kg" } } },
        { case: { $eq: ["$$i.unit", "l"] },
          then: { item: "$$i.item", qty: { $multiply: ["$$i.qty", 1000] }, unit: "ml", as_written: { qty: "$$i.qty", unit: "l" } } }
      ],
      default: "$$i" } } } } } }
]).toArray()
```

```text
[
  {
    ingredients: [
      {
        item: 'beef',
        qty: 1000,
        unit: 'g',
        as_written: { qty: 1, unit: 'kg' }
      },
      { item: 'carrots', qty: 4 },
      { item: 'onions', qty: 2 },
      {
        item: 'stock',
        qty: 1000,
        unit: 'ml',
        as_written: { qty: 1, unit: 'l' }
      }
    ]
  }
]
```

**`$map`** rebuilds the array one element at a time, and **`$switch`** picks the first branch whose `case` is true, or the `default`. Each converted ingredient keeps the amount the recipe was written with in `as_written`, which is what makes `down()` exact: without it, a `down` couldn't tell "1000 g" that was always 1000 g from "1000 g" that used to be "1 kg".

The new validator allows only five units. Before turning it on, ask which documents would fail it. `$nor` with `$jsonSchema` finds documents that **don't** match a schema:

```js
db.recipes.find(
  { $nor: [{ $jsonSchema: { properties: { ingredients: { items: { properties: {
      unit: { enum: ["g", "ml", "tsp", "tbsp", "bunch"] } } } } } } }] },
  { title: 1 }
).toArray()
```

```text
[ { _id: 'beef-stew', title: 'Slow beef stew' } ]
```

Only the stew, and the migration converts it. If a recipe used cups, this query would have found it before the validator started refusing every update to it. Run 0002 and look:

```text
$ python3 migrate.py recipes --to 2
up    0002_metric_units.py
now at migration 2
```

```js
db.recipes.findOne({ _id: "beef-stew" }, { ingredients: 1, schema_version: 1 })
```

```text
{
  _id: 'beef-stew',
  ingredients: [
    {
      item: 'beef',
      qty: 1000,
      unit: 'g',
      as_written: { qty: 1, unit: 'kg' }
    },
    { item: 'carrots', qty: 4 },
    { item: 'onions', qty: 2 },
    {
      item: 'stock',
      qty: 1000,
      unit: 'ml',
      as_written: { qty: 1, unit: 'l' }
    }
  ],
  schema_version: 3
}
```

> [!TIP]
> `validationLevel: "moderate"` is another tool for a rollout: the validator then checks inserts and updates to documents that are **already valid**, and leaves documents that were already broken alone until someone fixes them. It's useful for tightening a rule on a big collection where you'll clean up old documents gradually. These migrations don't need it, because each one fixes every document before tightening.

## Step 6: move an array into its own collection

N1 stores ratings as an array inside each recipe. That's fine for a handful; for a popular recipe it means the document grows with every visitor, forever, and every read of the recipe drags all its ratings along. Migration 0003 applies the **subset and computed patterns** from [schema design](/nosql-reference/schema-design): each rating becomes its own document in a `ratings` collection, and the recipe keeps a small running summary, `rating: { count, sum }`, which a new rating updates with one atomic `$inc`.

Ratings move one recipe at a time, and this is where idempotency gets interesting:

```python
def move_ratings(db, recipe):
    """Copy one recipe's ratings out, then swap the array for a summary. Returns None when done,
    or the recipe as it is now if a rating arrived in between (the caller tries again)."""
    stars = recipe.get("ratings", [])
    if stars:
        try:
            db.ratings.insert_many([{"recipe_id": recipe["_id"], "n": n, "stars": s}
                                    for n, s in enumerate(stars, 1)], ordered=False)
        except BulkWriteError as err:                # a rerun after a crash: those are already there
            if any(e["code"] != 11000 for e in err.details["writeErrors"]):
                raise
    # only if the array is still exactly what was copied: a rating added meanwhile isn't lost
    unchanged = {"_id": recipe["_id"], "schema_version": 3,
                 "ratings": stars if "ratings" in recipe else {"$exists": False}}
    result = db.recipes.update_one(unchanged, {
        "$set": {"rating": {"count": len(stars), "sum": int(sum(stars))}, "schema_version": 4},
        "$unset": {"ratings": ""}})
    if result.matched_count == 1:
        return None
    return db.recipes.find_one({"_id": recipe["_id"], "schema_version": 3}, {"ratings": 1})
```

Two kinds of trouble, two defences:

- **A crash between the two writes.** The ratings were copied but the recipe still has its array. On the rerun, the unique index on `(recipe_id, n)` makes the copies duplicates; `ordered=False` lets the rest through, and the code ignores exactly that error (11000, duplicate key). Then the swap happens.
- **A visitor rates the recipe in between.** The program is still running during the migration, so a rating can be pushed onto the array after it was read. The swap only matches if the array is still **exactly** what was copied; otherwise nothing changes, the recipe is read again, and the new rating is copied too. Without that condition, the rating would be silently deleted by `$unset`.

This "update only if it's still what I read" check is called **optimistic concurrency**. It's how you change one document safely without a transaction.

```text
$ python3 migrate.py recipes
up    0003_ratings_collection.py
now at migration 3
```

```js
[db.recipes.findOne({ _id: "dal" }, { rating: 1, schema_version: 1 }),
 db.ratings.find({ recipe_id: "dal" }, { _id: 0 }).sort({ n: 1 }).toArray()]
```

```text
[
  { _id: 'dal', schema_version: 4, rating: { count: 3, sum: 13 } },
  [
    { recipe_id: 'dal', n: 1, stars: 5 },
    { recipe_id: 'dal', n: 2, stars: 4 },
    { recipe_id: 'dal', n: 3, stars: 4 }
  ]
]
```

## Step 7: code that reads both shapes

In a real deployment the migration and the new code don't arrive at the same instant. Old code may still be running while documents change under it, and new code may start before the last document is migrated. So during a rollout, **reading code accepts every shape**:

```python
def summary(recipe):
    """(servings, votes, average) for a recipe of any schema version from 1 to 4."""
    servings = recipe["servings"] if "servings" in recipe else recipe["serves"]    # v2+ / v1
    if "rating" in recipe:                                                         # v4
        votes, total = recipe["rating"]["count"], recipe["rating"]["sum"]
    else:                                                                          # v1-v3
        votes, total = len(recipe.get("ratings", [])), sum(recipe.get("ratings", []))
    return servings, votes, round(total / votes, 2) if votes else None
```

and **writing code checks which shape it's writing to**. `rate()` tries the new shape first, and falls back to the array:

```python
    # v4 and later: count the vote atomically; the new count numbers the rating document
    after = db.recipes.find_one_and_update(
        {"_id": recipe_id, "rating": {"$exists": True}},      # the shape, not a version number
        {"$inc": {"rating.count": 1, "rating.sum": stars}},
        projection={"rating": 1}, return_document=True)
    if after is not None:
        db.ratings.insert_one({"recipe_id": recipe_id, "n": after["rating"]["count"], "stars": stars})
        return
    # v1-v3: the ratings array
    if db.recipes.update_one({"_id": recipe_id}, {"$push": {"ratings": stars}}).matched_count == 0:
        raise KeyError(recipe_id)
```

It tests for the **shape** (`rating` exists), not `schema_version: 4`. A version check would break the day migration 0004 moves documents to version 5, even though the ratings didn't change. `find_one_and_update` with `return_document=True` returns the recipe **after** the `$inc`, so two visitors rating at the same moment get counts 3 and 4, never both 3.

`show.py` reads every recipe with `summary()`, and the numbers are the same at every version (the tests check this for all eight recipes at every step):

```text
$ python3 show.py recipes
v4  beef-stew      serves 6  4.50 from 2 votes
v4  chicken-curry  serves 4  4.00 from 4 votes
v4  dal            serves 4  4.33 from 3 votes
v4  frittata       serves 3  no ratings yet
v4  pancakes       serves 4  4.67 from 3 votes
v4  pesto-pasta    serves 2  4.00 from 1 vote
v4  shakshuka      serves 2  5.00 from 2 votes
v4  tacos          serves 4  3.50 from 2 votes
```

Once every document is migrated and every running copy of the program is new, the old branches can be deleted in a later release. Until then, they're the difference between a rollout and an outage.

## Step 8: going back

`--to 0` undoes all three, newest first, and the tests prove that the documents and the validator end up **exactly** as they started:

```text
$ python3 migrate.py recipes --to 0
down  0003_ratings_collection.py
down  0002_metric_units.py
down  0001_serves_to_servings.py
now at migration 0
$ python3 show.py recipes
v1  beef-stew      serves 6  4.50 from 2 votes
v1  chicken-curry  serves 4  4.00 from 4 votes
v1  dal            serves 4  4.33 from 3 votes
v1  frittata       serves 3  no ratings yet
v1  pancakes       serves 4  4.67 from 3 votes
v1  pesto-pasta    serves 2  4.00 from 1 vote
v1  shakshuka      serves 2  5.00 from 2 votes
v1  tacos          serves 4  3.50 from 2 votes
```

A `down()` is worth writing even if you hope never to use it, because writing it forces the question "is any information lost?". 0002 would have lost the original units without `as_written`; 0003 keeps each rating's position `n` so the arrays come back in the same order. When a change really can't be undone (deleting a field nobody needs, say), make `down()` raise an error that says so, and take a backup first ([N9](/tracks/nosql-foundations/n09-ship-it)).

## Practice

**1.** Write migration 0004: give every recipe an `added_at` date (1 March 2026 for the existing ones), allowed by the validator, with a `down()`.

:::hint
Read the current validator from `listCollections`, add the property, and allow version 4 or 5 while the documents change.
:::

:::solution
`migrations/0004_added_at.py`:

```python
"""0004: every recipe gets added_at, the date it joined the box. Existing ones get the day the
box started, 1 March 2026. The validator doesn't require it yet; the code that adds recipes
sets it from now on. Version 4 -> 5."""
from datetime import datetime, timezone

from mtools import set_validator

START = datetime(2026, 3, 1, tzinfo=timezone.utc)


def validator(db):
    return db.command("listCollections", filter={"name": "recipes"})["cursor"]["firstBatch"][0]["options"]["validator"]["$jsonSchema"]


def up(db):
    schema = validator(db)
    schema["properties"]["added_at"] = {"bsonType": "date"}
    schema["properties"]["schema_version"] = {"enum": [4, 5]}
    set_validator(db, "recipes", schema)
    db.recipes.update_many({"schema_version": 4}, {"$set": {"added_at": START, "schema_version": 5}})
    schema["properties"]["schema_version"] = {"enum": [5]}
    set_validator(db, "recipes", schema)


def down(db):
    schema = validator(db)
    schema["properties"]["schema_version"] = {"enum": [4, 5]}
    set_validator(db, "recipes", schema)
    db.recipes.update_many({"schema_version": 5}, {"$unset": {"added_at": ""}, "$set": {"schema_version": 4}})
    del schema["properties"]["added_at"]
    schema["properties"]["schema_version"] = {"enum": [4]}
    set_validator(db, "recipes", schema)
```

```text
$ python3 migrate.py recipes
up    0001_serves_to_servings.py
up    0002_metric_units.py
up    0003_ratings_collection.py
up    0004_added_at.py
now at migration 4
$ mongosh --quiet recipes --eval 'db.recipes.findOne({_id: "dal"}, {added_at: 1, schema_version: 1})'
{
  _id: 'dal',
  schema_version: 5,
  added_at: ISODate('2026-03-01T00:00:00.000Z')
}
$ python3 migrate.py recipes --to 3
down  0004_added_at.py
now at migration 3
```

Reading the live validator (rather than copying the whole schema in) keeps this migration short; it's safe here because the runner always applies 0003 first, so the validator 0004 reads is always 0003's. One test needs updating: the round trip now ends at version 5. Every other test, and `rate()`, keep working, because `rate()` checks for the `rating` field instead of version 4. Had it checked `schema_version: 4`, rating a version-5 recipe would have fallen through to `$push` and been refused by the validator.
:::

**2.** You want a new rule: no recipe takes more than 120 minutes. Which recipes would break it, and how would you bring the rule in?

:::solution
```js
db.recipes.find({ $nor: [{ $jsonSchema: { properties: { minutes: { maximum: 120 } } } }] }, { title: 1, minutes: 1 }).toArray()
```

```text
[ { _id: 'beef-stew', title: 'Slow beef stew', minutes: 180 } ]
```

Only the slow beef stew. You can't fix that with a formula: it really does take three hours. So the choices are about the **data**, not the validator: remove the stew, or decide the rule is wrong (perhaps "active minutes" is a new field, and `minutes` stays as it is). If you did add the rule with `validationLevel: "moderate"`, the stew would stay, and every update to it would go unchecked, a document the rules quietly don't cover. Find the failures first, then decide.
:::

**3.** Why does `up()` in 0001 select `{"schema_version": {"$exists": false}}`, and what would go wrong with `{}`?

:::answer
After a crash halfway, some documents already have `servings` and no `serves`. With `{}`, the rerun would also "rename" those: `$set: { servings: "$serves" }` with no `serves` field removes `servings` (a pipeline `$set` to a missing field drops it), and the recipe loses its servings for good. Selecting only documents without a version means each document is changed exactly once, however many times the migration runs.
:::

## Project solution

> [!PROJECT]
> Build **recipe-migrations**: a runner (`migrate.py`) with a lock, a checksum record and `--to` for going back; three migrations that each relax the validator, change the documents with update pipelines or one document at a time, check, and tighten; `app.py` that reads and writes every shape; and tests that prove each step is reversible, safe to rerun, and doesn't lose a rating that arrives mid-migration.

:::solution Project solution
```text
recipe-migrations/
├── app.py
├── check.sh
├── expected.txt
├── migrate.py
├── migrations/
│   ├── 0001_serves_to_servings.py
│   ├── 0002_metric_units.py
│   └── 0003_ratings_collection.py
├── mtools.py               (in Step 4)
├── recipes.json            (from N5)
├── reset.py
├── session.sh
├── show.py
└── tests/
    ├── __init__.py         (empty)
    └── test_migrations.py
```

`migrate.py`:

```python
"""migrate.py: change the shape of the recipe box's documents, one numbered step at a time.

    python3 migrate.py DB                 apply every pending migration
    python3 migrate.py DB --to 2          go up or down to migration 2 (0 undoes everything)
    python3 migrate.py DB --status        list what's applied and what's pending

Each migration is migrations/NNNN_what_it_does.py with two functions, up(db) and down(db).
Applied migrations are recorded in the schema_migrations collection with a checksum, so a file
edited after it ran is refused. MongoDB can't wrap a migration in one transaction the way a SQL
database can, so every up() and down() must be safe to run again after a crash: each one only
touches documents that haven't been migrated yet.
"""
import argparse
import hashlib
import importlib.util
import os
import re
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"^(\d{4})_([a-z0-9_]+)\.py$")


class MigrationError(Exception):
    pass


def find_migrations(folder=HERE / "migrations"):
    found = {}
    for path in sorted(Path(folder).glob("*.py")):
        m = NAME.match(path.name)
        if not m:
            raise MigrationError(f"{path.name}: name it NNNN_what_it_does.py")
        version = int(m.group(1))
        if version in found:
            raise MigrationError(f"{path.name}: version {version} is used twice")
        found[version] = (version, m.group(2), path)
    return [found[v] for v in sorted(found)]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Lock:
    """Only one runner at a time: a document with a fixed _id can only be inserted once."""

    def __init__(self, db):
        self.coll = db.migration_lock

    def __enter__(self):
        try:
            self.coll.insert_one({"_id": "lock", "by": socket.gethostname(), "pid": os.getpid(),
                                  "since": datetime.now(timezone.utc)})
        except DuplicateKeyError:
            holder = self.coll.find_one({"_id": "lock"})
            raise MigrationError(f"another migration is running (pid {holder['pid']} on {holder['by']}, "
                                 f"since {holder['since']:%Y-%m-%d %H:%M} UTC); if it crashed, delete "
                                 "the document in migration_lock") from None

    def __exit__(self, *exc):
        self.coll.delete_one({"_id": "lock"})


def applied(db):
    return {d["_id"]: d for d in db.schema_migrations.find()}


def migrate(db, target=None, out=print):
    migrations = find_migrations()
    if target is None:
        target = migrations[-1][0] if migrations else 0
    with Lock(db):
        done = applied(db)
        for version, name, path in migrations:            # refuse edited history first
            if version in done and done[version]["checksum"] != checksum(path):
                raise MigrationError(f"{path.name} was edited after it was applied")
        changed = 0
        for version, name, path in migrations:            # up, oldest first
            if version <= target and version not in done:
                load(path).up(db)
                db.schema_migrations.insert_one({"_id": version, "name": name, "checksum": checksum(path),
                                                 "applied_at": datetime.now(timezone.utc)})
                out(f"up    {path.name}")
                changed += 1
        for version, name, path in reversed(migrations):  # down, newest first
            if version > target and version in done:
                load(path).down(db)
                db.schema_migrations.delete_one({"_id": version})
                out(f"down  {path.name}")
                changed += 1
        out("database is up to date" if changed == 0 else f"now at migration {target}")


def status(db, out=print):
    done = applied(db)
    for version, name, path in find_migrations():
        state = "applied" if version in done else "pending"
        out(f"{path.name:<28} {state}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Apply or undo the recipe box's migrations.")
    parser.add_argument("db")
    parser.add_argument("--to", type=int, help="the version to end at (default: the newest)")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"), tz_aware=True)
    db = client[args.db]
    try:
        status(db) if args.status else migrate(db, args.to)
        return 0
    except MigrationError as err:
        print(f"migrate: {err}", file=sys.stderr)
        return 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
```

`migrations/0001_serves_to_servings.py`:

```python
"""0001: rename serves to servings, and start counting schema versions.

Documents from N1 have no schema_version: they are version 1. This makes them version 2.
"""
from mtools import failing, set_validator

BASE = {
    "_id": {"bsonType": "string", "pattern": "^[a-z0-9-]+$"},
    "title": {"bsonType": "string", "minLength": 1},
    "cuisine": {"bsonType": "string"},
    "minutes": {"bsonType": ["int", "double"], "minimum": 1},
    "vegetarian": {"bsonType": "bool"},
    "tags": {"bsonType": "array", "items": {"bsonType": "string"}, "uniqueItems": True},
    "ingredients": {"bsonType": "array", "minItems": 1, "items": {
        "bsonType": "object", "required": ["item"],
        "properties": {"item": {"bsonType": "string"}, "qty": {"bsonType": ["int", "double"]},
                       "unit": {"bsonType": "string"}}}},
    "ratings": {"bsonType": "array", "items": {"bsonType": ["int", "double"], "minimum": 1, "maximum": 5}},
}
COUNT = {"bsonType": ["int", "double"], "minimum": 1}
OLD = {"bsonType": "object", "required": ["_id", "title", "cuisine", "minutes", "serves", "ingredients"],
       "properties": {**BASE, "serves": COUNT}}
NEW = {"bsonType": "object", "required": ["_id", "title", "cuisine", "minutes", "servings", "ingredients",
                                          "schema_version"],
       "properties": {**BASE, "servings": COUNT, "schema_version": {"bsonType": "int", "minimum": 2}}}
EITHER = {"oneOf": [OLD, NEW]}           # accepted while the rollout is half done


def up(db):
    set_validator(db, "recipes", EITHER)
    db.recipes.update_many(
        {"schema_version": {"$exists": False}},          # only documents not migrated yet
        [{"$set": {"servings": "$serves", "schema_version": 2}}, {"$unset": "serves"}])
    if failing(db, "recipes", NEW):
        raise RuntimeError("some recipes don't fit the new schema; the validator still accepts both")
    set_validator(db, "recipes", NEW)


def down(db):
    set_validator(db, "recipes", EITHER)
    db.recipes.update_many(
        {"schema_version": 2},
        [{"$set": {"serves": "$servings"}}, {"$unset": ["servings", "schema_version"]}])
    set_validator(db, "recipes", OLD)
```

`migrations/0002_metric_units.py`:

```python
"""0002: store every weight in g and every volume in ml, so amounts can be compared and added.

kg becomes g and l becomes ml. The amount as the recipe wrote it is kept in as_written, so
the change can be undone exactly. Version 2 -> 3. From now on, unit must be one of UNITS.
"""
from mtools import failing, set_validator

UNITS = ["g", "ml", "tsp", "tbsp", "bunch"]
NUMBER = {"bsonType": ["int", "double"]}


def schema(version, units):
    ingredient = {"item": {"bsonType": "string"}, "qty": NUMBER, "unit": {"bsonType": "string"}}
    if units:
        ingredient["unit"] = {"enum": UNITS}
        ingredient["as_written"] = {"bsonType": "object", "required": ["qty", "unit"],
                                    "properties": {"qty": NUMBER, "unit": {"bsonType": "string"}}}
    return {"bsonType": "object",
            "required": ["_id", "title", "cuisine", "minutes", "servings", "ingredients", "schema_version"],
            "properties": {
                "_id": {"bsonType": "string", "pattern": "^[a-z0-9-]+$"},
                "title": {"bsonType": "string", "minLength": 1},
                "cuisine": {"bsonType": "string"},
                "minutes": {"bsonType": ["int", "double"], "minimum": 1},
                "servings": {"bsonType": ["int", "double"], "minimum": 1},
                "vegetarian": {"bsonType": "bool"},
                "tags": {"bsonType": "array", "items": {"bsonType": "string"}, "uniqueItems": True},
                "ingredients": {"bsonType": "array", "minItems": 1, "items": {
                    "bsonType": "object", "required": ["item"], "properties": ingredient}},
                "ratings": {"bsonType": "array", "items": {"bsonType": ["int", "double"], "minimum": 1, "maximum": 5}},
                "schema_version": {"enum": [version]},
            }}


OLD, NEW = schema(2, units=False), schema(3, units=True)
CONVERT = {"kg": ("g", 1000), "l": ("ml", 1000)}


def up(db):
    set_validator(db, "recipes", {"oneOf": [OLD, NEW]})
    branches = [{"case": {"$eq": ["$$i.unit", old]},
                 "then": {"item": "$$i.item", "qty": {"$multiply": ["$$i.qty", factor]}, "unit": new,
                          "as_written": {"qty": "$$i.qty", "unit": old}}}
                for old, (new, factor) in CONVERT.items()]
    db.recipes.update_many({"schema_version": 2}, [{"$set": {
        "ingredients": {"$map": {"input": "$ingredients", "as": "i",
                                 "in": {"$switch": {"branches": branches, "default": "$$i"}}}},
        "schema_version": 3}}])
    left = failing(db, "recipes", NEW)
    if left:
        raise RuntimeError(f"{left} recipe(s) still use a unit not in {UNITS}; the validator accepts both shapes")
    set_validator(db, "recipes", NEW)


def down(db):
    set_validator(db, "recipes", {"oneOf": [OLD, NEW]})
    db.recipes.update_many({"schema_version": 3}, [{"$set": {
        "ingredients": {"$map": {"input": "$ingredients", "as": "i", "in": {"$cond": [
            {"$ifNull": ["$$i.as_written", False]},
            {"item": "$$i.item", "qty": "$$i.as_written.qty", "unit": "$$i.as_written.unit"},
            "$$i"]}}},
        "schema_version": 2}}])
    set_validator(db, "recipes", OLD)
```

`migrations/0003_ratings_collection.py`:

```python
"""0003: move each recipe's ratings array into a ratings collection, one document per rating,
and keep a running total on the recipe: rating: {count, sum}. Version 3 -> 4.

An array that grows with every visitor makes a document bigger forever; a summary of two
numbers stays small, and $inc keeps it right with one atomic update per new rating.
"""
from pymongo.errors import BulkWriteError

from mtools import set_validator

UNITS = ["g", "ml", "tsp", "tbsp", "bunch"]
NUMBER = {"bsonType": ["int", "double"]}


def schema(version):
    props = {
        "_id": {"bsonType": "string", "pattern": "^[a-z0-9-]+$"},
        "title": {"bsonType": "string", "minLength": 1},
        "cuisine": {"bsonType": "string"},
        "minutes": {"bsonType": ["int", "double"], "minimum": 1},
        "servings": {"bsonType": ["int", "double"], "minimum": 1},
        "vegetarian": {"bsonType": "bool"},
        "tags": {"bsonType": "array", "items": {"bsonType": "string"}, "uniqueItems": True},
        "ingredients": {"bsonType": "array", "minItems": 1, "items": {
            "bsonType": "object", "required": ["item"],
            "properties": {"item": {"bsonType": "string"}, "qty": NUMBER, "unit": {"enum": UNITS},
                           "as_written": {"bsonType": "object", "required": ["qty", "unit"],
                                          "properties": {"qty": NUMBER, "unit": {"bsonType": "string"}}}}}},
        "schema_version": {"enum": [version]},
    }
    required = ["_id", "title", "cuisine", "minutes", "servings", "ingredients", "schema_version"]
    if version == 3:
        props["ratings"] = {"bsonType": "array", "items": {"bsonType": ["int", "double"], "minimum": 1, "maximum": 5}}
        return {"bsonType": "object", "required": required, "properties": props}
    props["rating"] = {"bsonType": "object", "required": ["count", "sum"],
                       "properties": {"count": {"bsonType": "int", "minimum": 0}, "sum": {"bsonType": "int", "minimum": 0}}}
    return {"bsonType": "object", "required": required + ["rating"], "properties": props,
            "not": {"required": ["ratings"]}}


OLD, NEW = schema(3), schema(4)


def up(db):
    set_validator(db, "recipes", {"oneOf": [OLD, NEW]})
    db.ratings.create_index([("recipe_id", 1), ("n", 1)], unique=True)
    for recipe in db.recipes.find({"schema_version": 3}, {"ratings": 1}):
        while recipe is not None:
            recipe = move_ratings(db, recipe)
    set_validator(db, "recipes", NEW)


def move_ratings(db, recipe):
    """Copy one recipe's ratings out, then swap the array for a summary. Returns None when done,
    or the recipe as it is now if a rating arrived in between (the caller tries again)."""
    stars = recipe.get("ratings", [])
    if stars:
        try:
            db.ratings.insert_many([{"recipe_id": recipe["_id"], "n": n, "stars": s}
                                    for n, s in enumerate(stars, 1)], ordered=False)
        except BulkWriteError as err:                # a rerun after a crash: those are already there
            if any(e["code"] != 11000 for e in err.details["writeErrors"]):
                raise
    # only if the array is still exactly what was copied: a rating added meanwhile isn't lost
    unchanged = {"_id": recipe["_id"], "schema_version": 3,
                 "ratings": stars if "ratings" in recipe else {"$exists": False}}
    result = db.recipes.update_one(unchanged, {
        "$set": {"rating": {"count": len(stars), "sum": int(sum(stars))}, "schema_version": 4},
        "$unset": {"ratings": ""}})
    if result.matched_count == 1:
        return None
    return db.recipes.find_one({"_id": recipe["_id"], "schema_version": 3}, {"ratings": 1})


def down(db):
    set_validator(db, "recipes", {"oneOf": [OLD, NEW]})
    for recipe in db.recipes.find({"schema_version": 4}, {"rating": 1}):
        stars = [r["stars"] for r in db.ratings.find({"recipe_id": recipe["_id"]}).sort("n", 1)]
        change = {"$set": {"schema_version": 3}, "$unset": {"rating": ""}}
        if stars:
            change["$set"]["ratings"] = stars
        db.recipes.update_one({"_id": recipe["_id"], "schema_version": 4}, change)
    db.ratings.drop()
    set_validator(db, "recipes", OLD)
```

`app.py`:

```python
"""app.py: the recipe box code that has to work while the migrations roll out.

During a rollout some documents have the old shape and some the new, so reading code accepts
every version, and writing code checks which shape it's writing to.
"""


def summary(recipe):
    """(servings, votes, average) for a recipe of any schema version from 1 to 4."""
    servings = recipe["servings"] if "servings" in recipe else recipe["serves"]    # v2+ / v1
    if "rating" in recipe:                                                         # v4
        votes, total = recipe["rating"]["count"], recipe["rating"]["sum"]
    else:                                                                          # v1-v3
        votes, total = len(recipe.get("ratings", [])), sum(recipe.get("ratings", []))
    return servings, votes, round(total / votes, 2) if votes else None


def rate(db, recipe_id, stars):
    """Add a rating, in whichever shape this recipe has."""
    if isinstance(stars, bool) or not isinstance(stars, int) or not 1 <= stars <= 5:
        raise ValueError("stars must be a whole number from 1 to 5")
    # v4 and later: count the vote atomically; the new count numbers the rating document
    after = db.recipes.find_one_and_update(
        {"_id": recipe_id, "rating": {"$exists": True}},      # the shape, not a version number
        {"$inc": {"rating.count": 1, "rating.sum": stars}},
        projection={"rating": 1}, return_document=True)
    if after is not None:
        db.ratings.insert_one({"recipe_id": recipe_id, "n": after["rating"]["count"], "stars": stars})
        return
    # v1-v3: the ratings array
    if db.recipes.update_one({"_id": recipe_id}, {"$push": {"ratings": stars}}).matched_count == 0:
        raise KeyError(recipe_id)
```

`reset.py`:

```python
"""reset.py DB: rebuild the recipe box as N1 left it (no migrations applied), from recipes.json."""
import json
import os
import sys
from pathlib import Path

from pymongo import MongoClient

N1_SCHEMA = {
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
    },
}


def reset(db):
    db.client.drop_database(db.name)
    db.create_collection("recipes", validator={"$jsonSchema": N1_SCHEMA})
    db.recipes.insert_many(json.loads((Path(__file__).parent / "recipes.json").read_text(encoding="utf-8")))
    db.recipes.create_index("title", unique=True)
    db.recipes.create_index("tags")


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "recipes"
    reset(MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"))[name])
    print(f"{name}: 8 recipes, as N1 left them")
```

`show.py`:

```python
"""show.py DB: every recipe's version, servings and rating, read with app.summary()."""
import os
import sys

from pymongo import MongoClient

from app import summary

db = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"))[sys.argv[1]]
for r in db.recipes.find().sort("_id", 1):
    servings, votes, avg = summary(r)
    print(f"v{r.get('schema_version', 1)}  {r['_id']:<14} serves {servings}  "
          + (f"{avg:.2f} from {votes} vote{"s" if votes > 1 else ""}" if votes else "no ratings yet"))
```

`tests/test_migrations.py`:

```python
"""Tests for the migrations and the runner, against a real MongoDB, on a fresh database each."""
import unittest
import uuid
from datetime import datetime

from pymongo import MongoClient
from pymongo.errors import WriteError

import app
import migrate
from mtools import set_validator
from reset import N1_SCHEMA, reset

CLIENT = MongoClient("mongodb://localhost:27017", tz_aware=True)


def quiet(*args):
    pass


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.db = CLIENT["migrations_test_" + uuid.uuid4().hex[:8]]
        reset(self.db)
        self.start = self.recipes()

    def tearDown(self):
        CLIENT.drop_database(self.db.name)

    def recipes(self):
        return list(self.db.recipes.find().sort("_id", 1))

    def module(self, version):
        path = next(p for v, n, p in migrate.find_migrations() if v == version)
        return migrate.load(path)

    def test_up_and_down_give_back_exactly_what_was_there(self):
        migrate.migrate(self.db, out=quiet)
        self.assertEqual(self.db.recipes.find_one({"_id": "dal"})["schema_version"], 4)
        migrate.migrate(self.db, target=0, out=quiet)
        self.assertEqual(self.recipes(), self.start)          # dicts: same fields and values
        self.assertNotIn("ratings", self.db.list_collection_names())
        options = self.db.command("listCollections", filter={"name": "recipes"})["cursor"]["firstBatch"][0]["options"]
        self.assertEqual(options["validator"], {"$jsonSchema": N1_SCHEMA})

    def test_every_up_and_down_can_run_twice(self):
        for version in (1, 2, 3):
            m = self.module(version)
            m.up(self.db)
            once = self.recipes()
            m.up(self.db)
            self.assertEqual(self.recipes(), once, f"up {version}")
        for version in (3, 2, 1):
            m = self.module(version)
            m.down(self.db)
            once = self.recipes()
            m.down(self.db)
            self.assertEqual(self.recipes(), once, f"down {version}")
        self.assertEqual(self.recipes(), self.start)

    def test_a_crash_halfway_through_0003_is_finished_by_a_rerun(self):
        migrate.migrate(self.db, target=2, out=quiet)
        # as if the last run died after copying dal's ratings but before updating dal
        self.db.ratings.create_index([("recipe_id", 1), ("n", 1)], unique=True)
        self.db.ratings.insert_many([{"recipe_id": "dal", "n": n, "stars": s} for n, s in enumerate([5, 4, 4], 1)])
        migrate.migrate(self.db, out=quiet)
        self.assertEqual(self.db.ratings.count_documents({"recipe_id": "dal"}), 3)
        self.assertEqual(self.db.recipes.find_one({"_id": "dal"})["rating"], {"count": 3, "sum": 13})

    def test_a_rating_added_while_0003_runs_is_not_lost(self):
        migrate.migrate(self.db, target=2, out=quiet)
        m = self.module(3)
        set_validator(self.db, "recipes", {"oneOf": [m.OLD, m.NEW]})          # as up() does first
        dal = self.db.recipes.find_one({"_id": "dal"}, {"ratings": 1})     # what 0003 read...
        app.rate(self.db, "dal", 1)                                        # ...then a visitor rated it
        dal = m.move_ratings(self.db, dal)
        self.assertEqual(dal["ratings"], [5, 4, 4, 1])                     # not swapped: try again
        self.assertIsNone(m.move_ratings(self.db, dal))
        self.assertEqual(self.db.recipes.find_one({"_id": "dal"})["rating"], {"count": 4, "sum": 14})

    def test_the_validator_follows_each_version(self):
        stew = self.db.recipes.find_one({"_id": "beef-stew"})
        migrate.migrate(self.db, target=1, out=quiet)
        with self.assertRaises(WriteError):                   # the old field name is refused
            self.db.recipes.insert_one({**stew, "_id": "stew-2", "title": "Stew 2"})
        migrate.migrate(self.db, target=2, out=quiet)
        new = self.db.recipes.find_one({"_id": "beef-stew"})
        new["ingredients"][0] = {"item": "beef", "qty": 1, "unit": "kg"}
        with self.assertRaises(WriteError):                   # kg is no longer a unit
            self.db.recipes.insert_one({**new, "_id": "stew-3", "title": "Stew 3"})

    def test_summary_reads_every_version_the_same(self):
        expected = [(r["_id"], app.summary(r)) for r in self.start]
        for target in (1, 2, 3):
            migrate.migrate(self.db, target=target, out=quiet)
            self.assertEqual([(r["_id"], app.summary(r)) for r in self.recipes()], expected, f"version {target}")

    def test_rate_works_before_and_after(self):
        app.rate(self.db, "frittata", 4)                      # v1: pushes onto the array
        migrate.migrate(self.db, out=quiet)
        app.rate(self.db, "frittata", 5)                      # v4: $inc and a rating document
        self.assertEqual(app.summary(self.db.recipes.find_one({"_id": "frittata"})), (3, 2, 4.5))
        self.assertEqual([r["n"] for r in self.db.ratings.find({"recipe_id": "frittata"}).sort("n", 1)], [1, 2])

    def test_runner_refuses_edited_history_and_a_second_runner(self):
        migrate.migrate(self.db, target=1, out=quiet)
        self.db.schema_migrations.update_one({"_id": 1}, {"$set": {"checksum": "0" * 64}})
        with self.assertRaisesRegex(migrate.MigrationError, "edited after it was applied"):
            migrate.migrate(self.db, out=quiet)
        self.db.schema_migrations.delete_one({"_id": 1})
        self.db.migration_lock.insert_one({"_id": "lock", "by": "other-host", "pid": 4242,
                                           "since": datetime(2026, 3, 1, 9, 30)})
        with self.assertRaisesRegex(migrate.MigrationError, "another migration is running"):
            migrate.migrate(self.db, out=quiet)


if __name__ == "__main__":
    unittest.main()
```

`session.sh`:

```bash
#!/bin/sh
# session.sh - migrate a fresh copy of the recipe box up and down, reading it with app.summary().
# Uses the database recipes_session; set PYTHON to an interpreter with pymongo.
set -u
cd "$(dirname "$0")"
py=${PYTHON:-python3}
db=recipes_session
"$py" reset.py "$db"
echo "== status";             "$py" migrate.py "$db" --status
echo "== the recipes now";    "$py" show.py "$db"
echo "== one step";           "$py" migrate.py "$db" --to 1
echo "== the rest";           "$py" migrate.py "$db"
echo "== again";              "$py" migrate.py "$db"
echo "== the recipes now";    "$py" show.py "$db"
echo "== a new rating";       "$py" -c "from pymongo import MongoClient; import app; app.rate(MongoClient()['$db'], 'frittata', 4)"
                              "$py" show.py "$db" | grep frittata
echo "== all the way back";   "$py" migrate.py "$db" --to 0
                              "$py" show.py "$db" | grep frittata
"$py" -c "from pymongo import MongoClient; MongoClient().drop_database('$db')"
```

`expected.txt`:

```text
recipes_session: 8 recipes, as N1 left them
== status
0001_serves_to_servings.py   pending
0002_metric_units.py         pending
0003_ratings_collection.py   pending
== the recipes now
v1  beef-stew      serves 6  4.50 from 2 votes
v1  chicken-curry  serves 4  4.00 from 4 votes
v1  dal            serves 4  4.33 from 3 votes
v1  frittata       serves 3  no ratings yet
v1  pancakes       serves 4  4.67 from 3 votes
v1  pesto-pasta    serves 2  4.00 from 1 vote
v1  shakshuka      serves 2  5.00 from 2 votes
v1  tacos          serves 4  3.50 from 2 votes
== one step
up    0001_serves_to_servings.py
now at migration 1
== the rest
up    0002_metric_units.py
up    0003_ratings_collection.py
now at migration 3
== again
database is up to date
== the recipes now
v4  beef-stew      serves 6  4.50 from 2 votes
v4  chicken-curry  serves 4  4.00 from 4 votes
v4  dal            serves 4  4.33 from 3 votes
v4  frittata       serves 3  no ratings yet
v4  pancakes       serves 4  4.67 from 3 votes
v4  pesto-pasta    serves 2  4.00 from 1 vote
v4  shakshuka      serves 2  5.00 from 2 votes
v4  tacos          serves 4  3.50 from 2 votes
== a new rating
v4  frittata       serves 3  4.00 from 1 vote
== all the way back
down  0003_ratings_collection.py
down  0002_metric_units.py
down  0001_serves_to_servings.py
now at migration 0
v1  frittata       serves 3  4.00 from 1 vote
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - run the tests and the scripted session against a real MongoDB.
#   PYTHON=.venv/bin/python sh check.sh
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
if ! out=$("$py" -m unittest -q 2>&1); then
    echo "$out" >&2
    exit 1
fi
echo "tests: $(echo "$out" | grep '^Ran'), all passed"
PYTHON=$py sh session.sh > actual.txt 2>&1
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
tests: Ran 8 tests in 0.613s, all passed
session: output matches
```
:::

> [!CHALLENGE]
> Make the migrations work on a big collection: generate 100,000 recipes, add a `--batch` option so `0003` moves ratings for 1,000 recipes at a time with `bulk_write`, print progress, and measure how long each migration takes. Then kill the runner halfway through 0003 (Ctrl-C), delete the lock, run it again, and check with `show.py` that every rating survived.

## Quick reference

| Task | MongoDB |
|---|---|
| update with computed values | `updateMany(filter, [{ $set: { new: "$old" } }, { $unset: "old" }])` |
| rename a field | `{ $rename: { old: "new" } }`, or a pipeline as above |
| rebuild an array | `$map: { input: "$arr", as: "x", in: ... }` |
| choose by condition | `$switch: { branches: [{ case, then }], default }`, `$cond: [if, then, else]` |
| preview a change | the same expressions in `aggregate([{ $match }, { $project }])` |
| documents that break a schema | `find({ $nor: [{ $jsonSchema: schema }] })` |
| change the validator | `collMod` with `validator`, `validationLevel`, `validationAction` |
| accept two shapes | `{ oneOf: [OLD, NEW] }` |
| only once per document | filter on `schema_version` |
| only if unchanged | put the values you read into the update's filter |
| a lock | insert a document with a fixed `_id` |

## Self-check

1. MongoDB doesn't enforce a schema by default. Why do schema changes still need migrations?

:::answer
Because the code and the queries do assume a shape. After a field is renamed, old documents still have the old name, and every query that uses it silently misses them, as the dal did in Step 1. A migration changes the old documents so that there's one shape again (or a known set of versions).
:::

2. Why does each migration relax the validator to `oneOf: [OLD, NEW]` before changing documents?

:::answer
With only the old schema, every update that produces the new shape is refused; with only the new one, old documents can't even be updated by the running program. Accepting both during the change lets the migration and the still-running old code work, and the migration tightens it to the new schema once every document fits.
:::

3. SQL migrations run in a transaction. What do these MongoDB migrations do instead, and why?

:::answer
They're idempotent: each one only changes documents still at the old version, and ignores work that a crashed run already did (like the duplicate ratings), so running it again finishes the job. MongoDB's transactions need a replica set, can't include validator changes or index builds, and can't sensibly hold millions of document changes.
:::

4. During migration 0003, a visitor rates the dal between the moment its ratings were copied and the moment the array is removed. What stops that rating from being lost?

:::answer
The update that swaps the array for the summary only matches if `ratings` is still exactly the array that was copied. The new rating changed the array, so the update matches nothing; the code reads the recipe again, copies the ratings (the earlier ones are duplicates and are skipped), and tries the swap again.
:::

5. Why does `rate()` look for the `rating` field instead of checking `schema_version: 4`?

:::answer
Because what it needs is the shape (a summary to `$inc`), not a particular version number. A later migration that changes something unrelated will move documents to version 5 with the same `rating` field, and a version check would then wrongly send ratings down the old `$push` path, which the validator refuses.
:::
