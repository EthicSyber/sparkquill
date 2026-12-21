---
title: "N1: A recipe box"
group: "Part 1: Documents"
summary: Design and build a recipe collection in MongoDB - documents with embedded ingredient lists, insertMany, find with comparison and array operators, projections and sorting, updates with $set, $push and $addToSet, and a validator that keeps bad data out.
labs: [bash-basics]
---
## What you'll build

A recipe box: eight recipes, each one a document holding its ingredients, tags and ratings. By the end you'll have a script that builds the collection from nothing, with rules that refuse bad recipes, a script of questions it can answer, and a check that the answers stay right:

```text
$ sh check.sh
all answers match
$ mongosh --quiet recipes --eval 'db.recipes.find({ tags: "quick" }, { title: 1 })'
[
  { _id: 'pesto-pasta', title: 'Pesto pasta' },
  { _id: 'frittata', title: 'Leftovers frittata' },
  { _id: 'tacos', title: 'Fish tacos' }
]
```

N2 moves on to reports over the shop's orders.

## What you'll learn

- How to shape a document: what goes inside it and what gets its own field
- `insertMany`, and choosing your own `_id`
- `find` with `$lte`, `$in`, `$exists`, `$or` and several conditions at once
- Querying arrays: contains, `$all`, `$size`, `$elemMatch` and dot notation
- Projections, `sort` and `limit`
- `updateOne` and `updateMany` with `$set`, `$inc`, `$push`, `$addToSet` and `$pull`
- A `$jsonSchema` validator, and how its errors read

You'll need the setup from [N0](/tracks/nosql-foundations/n00-setup).

## Step 1: shape a recipe

In a relational database, a recipe would be a row in `recipes` plus rows in an `ingredients` table and a `tags` table, joined back together every time you show a recipe. In a document database you ask a different question: **what does the app read and write together?** A recipe card shows the title, the time, the ingredients and the tags, all at once. So they all go in one document:

```js
{
  _id: "shakshuka",                     // a readable, unique slug: also the URL, /recipes/shakshuka
  title: "Shakshuka",
  cuisine: "middle-eastern",
  minutes: 30,
  serves: 2,
  vegetarian: true,
  tags: ["breakfast", "one-pan", "spicy"],
  ratings: [5, 5],
  ingredients: [
    { item: "eggs", qty: 4 },           // no unit: just a count
    { item: "tomatoes", qty: 400, unit: "g" },
    { item: "peppers", qty: 2 },
    { item: "cumin", qty: 1, unit: "tsp" }
  ]
}
```

A few choices worth noticing:

- **`_id` is a slug** you choose. It's unique, readable, and doubles as the page's URL. Without one, MongoDB would make an `ObjectId`.
- **Ingredients are embedded documents in an array.** They belong to this recipe only, there are a handful of them, and they're always shown together.
- **Fields can be missing.** "eggs" has no `unit`; a new recipe has no `ratings` yet. Nothing breaks: queries just don't match a field that isn't there.
- **Numbers are numbers**, not text, so `minutes: { $lte: 30 }` works.

## Step 2: rules for the collection

A collection accepts anything unless you give it rules. Create it with a **validator**, so a recipe without ingredients, or with `minutes: "half an hour"`, is refused. The full version is in the project solution; the core of it:

```js
db.createCollection("recipes", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "title", "cuisine", "minutes", "serves", "ingredients"],
    properties: {
      _id:         { bsonType: "string", pattern: "^[a-z0-9-]+$" },
      minutes:     { bsonType: ["int", "double"], minimum: 1 },
      tags:        { bsonType: "array", items: { bsonType: "string" }, uniqueItems: true },
      ingredients: { bsonType: "array", minItems: 1 },
      ratings:     { bsonType: "array", items: { bsonType: ["int", "double"], minimum: 1, maximum: 5 } }
    }
  } }
})
```

`bsonType: ["int", "double"]` accepts either kind of number: numbers typed in mongosh are doubles, while drivers in most languages send whole numbers as integers. [Schema validation](/nosql-reference/schema-validation) lists every keyword.

## Step 3: load the recipes

Save the project's `recipes.js` (in the solution below) in a folder `n1-recipes`, and run it. It drops the `recipes` database, creates the collection with its validator, inserts eight recipes with one `insertMany`, and adds two indexes:

```bash
cd /work/n1 && mongosh --quiet recipes recipes.js && mongosh --quiet recipes --eval 'db.recipes.countDocuments()'
```

```text
8
```

From here on, the examples run in `mongosh recipes`.

## Step 4: find recipes

The filter is a document; every field in it must match. Quick meals, quickest first:

```js
db.recipes.find({ minutes: { $lte: 30 } }, { title: 1, minutes: 1 }).sort({ minutes: 1 })
```

```text
[
  { _id: 'pesto-pasta', title: 'Pesto pasta', minutes: 15 },
  { _id: 'pancakes', title: 'Fluffy pancakes', minutes: 20 },
  { _id: 'frittata', title: 'Leftovers frittata', minutes: 25 },
  { _id: 'shakshuka', title: 'Shakshuka', minutes: 30 },
  { _id: 'tacos', title: 'Fish tacos', minutes: 30 }
]
```

Several conditions in one filter must all be true. Vegetarian Indian or Italian recipes:

```js
db.recipes.find(
  { vegetarian: true, cuisine: { $in: ["indian", "italian"] } },
  { title: 1, cuisine: 1, _id: 0 }
)
```

```text
[
  { title: 'Pesto pasta', cuisine: 'italian' },
  { title: 'Red lentil dal', cuisine: 'indian' },
  { title: 'Leftovers frittata', cuisine: 'italian' }
]
```

`$or` when any of several conditions will do, here "very quick, or serves a crowd":

```js
db.recipes.find(
  { $or: [{ minutes: { $lte: 15 } }, { serves: { $gte: 6 } }] },
  { title: 1, minutes: 1, serves: 1, _id: 0 }
)
```

```text
[
  { title: 'Pesto pasta', minutes: 15, serves: 2 },
  { title: 'Slow beef stew', minutes: 180, serves: 6 }
]
```

And `findOne` by `_id` when you want one recipe, the way a recipe page would load it:

```js
db.recipes.findOne({ _id: "dal" }, { title: 1, ingredients: 1 })
```

```text
{
  _id: 'dal',
  title: 'Red lentil dal',
  ingredients: [
    { item: 'red lentils', qty: 250, unit: 'g' },
    { item: 'onions', qty: 1 },
    { item: 'tomatoes', qty: 200, unit: 'g' },
    { item: 'cumin', qty: 2, unit: 'tsp' }
  ]
}
```

## Step 5: search inside arrays

A condition on an array field matches if **any** element matches. Everything tagged `breakfast`:

```js
db.recipes.find({ tags: "breakfast" }, { title: 1 })
```

```text
[
  { _id: 'pancakes', title: 'Fluffy pancakes' },
  { _id: 'shakshuka', title: 'Shakshuka' }
]
```

`$all` needs every listed tag:

```js
db.recipes.find({ tags: { $all: ["dinner", "quick"] } }, { title: 1 })
```

```text
[
  { _id: 'pesto-pasta', title: 'Pesto pasta' },
  { _id: 'tacos', title: 'Fish tacos' }
]
```

Dot notation reaches into the ingredient documents. What can I make with the tomatoes in the cupboard?

```js
db.recipes.find({ "ingredients.item": "tomatoes" }, { title: 1 })
```

```text
[
  { _id: 'shakshuka', title: 'Shakshuka' },
  { _id: 'chicken-curry', title: 'Weeknight chicken curry' },
  { _id: 'dal', title: 'Red lentil dal' }
]
```

To put two conditions on **the same** ingredient, use `$elemMatch`. Recipes that use at least 4 eggs:

```js
db.recipes.find({ ingredients: { $elemMatch: { item: "eggs", qty: { $gte: 4 } } } }, { title: 1 })
```

```text
[
  { _id: 'shakshuka', title: 'Shakshuka' },
  { _id: 'frittata', title: 'Leftovers frittata' }
]
```

> [!PITFALL]
> `{ "ingredients.item": "eggs", "ingredients.qty": { $gte: 4 } }` without `$elemMatch` asks for a recipe where *some* ingredient is eggs and *some* ingredient (maybe the tomatoes, at 400) has a quantity of at least 4. Pancakes, with 2 eggs and 300 ml of milk, would match. [Arrays and embedded documents](/nosql-reference/arrays-and-embedded-documents) has the details.

```js
db.recipes.find({ "ingredients.item": "eggs", "ingredients.qty": { $gte: 4 } }, { title: 1 })
```

```text
[
  { _id: 'pancakes', title: 'Fluffy pancakes' },
  { _id: 'shakshuka', title: 'Shakshuka' },
  { _id: 'frittata', title: 'Leftovers frittata' }
]
```

## Step 6: choose fields, sort and limit

The projection picks fields; `sort` and `limit` order and trim. The three highest-serving recipes:

```js
db.recipes.find({}, { title: 1, serves: 1, _id: 0 }).sort({ serves: -1, title: 1 }).limit(3)
```

```text
[
  { title: 'Slow beef stew', serves: 6 },
  { title: 'Fish tacos', serves: 4 },
  { title: 'Fluffy pancakes', serves: 4 }
]
```

Projections can compute values too. The average rating, with `$avg` over the array:

```js
db.recipes.find(
  { ratings: { $exists: true } },
  { _id: 0, title: 1, votes: { $size: "$ratings" }, average: { $round: [{ $avg: "$ratings" }, 1] } }
).sort({ average: -1, votes: -1 }).limit(4)
```

```text
[
  { title: 'Shakshuka', votes: 2, average: 5 },
  { title: 'Pesto pasta', votes: 1, average: 4 },
  { title: 'Fluffy pancakes', votes: 3, average: 4.7 },
  { title: 'Weeknight chicken curry', votes: 4, average: 4 }
]
```

## Step 7: update recipes

Updates use operators, so you change exactly the fields you name. Someone rates the frittata, which had no ratings yet; `$push` creates the array:

```js
db.recipes.updateOne({ _id: "frittata" }, { $push: { ratings: 4 } })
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

Add a tag only if it isn't there already, with `$addToSet`:

```js
db.recipes.updateOne({ _id: "shakshuka" }, { $addToSet: { tags: "one-pan" } });
db.recipes.updateOne({ _id: "shakshuka" }, { $addToSet: { tags: "brunch" } });
db.recipes.findOne({ _id: "shakshuka" }).tags
```

```text
[ 'breakfast', 'one-pan', 'spicy', 'brunch' ]
```

The first call changed nothing (`one-pan` was already there); the second added `brunch`. Change several fields at once with `$set`, and several documents at once with `updateMany`. Every recipe that takes 15 minutes or less is `quick`:

```js
db.recipes.updateMany({ minutes: { $lte: 15 } }, { $addToSet: { tags: "quick" } })
```

```text
{
  acknowledged: true,
  insertedId: null,
  matchedCount: 1,
  modifiedCount: 0,
  upsertedCount: 0
}
```

One recipe matched, the pesto pasta, but it was already tagged `quick`, so `modifiedCount` is 0. Running an update twice is harmless when it's written with `$addToSet` or `$set`; with `$push` or `$inc` it would add twice.

The validator checks every update too. A rating of 6 is outside 1 to 5:

```js
db.recipes.updateOne({ _id: "tacos" }, { $push: { ratings: 6 } })
```

```text
MongoServerError: Plan executor error during update :: caused by :: Document failed validation
```

And deleting: `deleteOne({ _id: ... })` removes one recipe. As with SQL's `DELETE`, run the same filter with `find` first to see what will go.

## Practice

**1.** List the titles of recipes that take more than 30 minutes, slowest first.

:::solution
```js
db.recipes.find({ minutes: { $gt: 30 } }, { title: 1, minutes: 1, _id: 0 }).sort({ minutes: -1 })
```

```text
[
  { title: 'Slow beef stew', minutes: 180 },
  { title: 'Weeknight chicken curry', minutes: 45 },
  { title: 'Red lentil dal', minutes: 35 }
]
```
:::

**2.** Which recipes use onions *and* tomatoes?

:::hint
Two conditions on `ingredients.item` can't share one key in the same document. `$all` works on dot-notation paths too.
:::

:::solution
```js
db.recipes.find({ "ingredients.item": { $all: ["onions", "tomatoes"] } }, { title: 1 })
```

```text
[
  { _id: 'chicken-curry', title: 'Weeknight chicken curry' },
  { _id: 'dal', title: 'Red lentil dal' }
]
```
:::

**3.** The pesto pasta now serves 3, and needs 250 g of pasta. Change both. (The pasta is the ingredient whose `item` is `"pasta"`.)

:::hint
Match the ingredient in the filter (`"ingredients.item": "pasta"`), then `$set` both `serves` and `"ingredients.$.qty"`. The `$` stands for the element the filter matched.
:::

:::solution
```js
db.recipes.updateOne(
  { _id: "pesto-pasta", "ingredients.item": "pasta" },
  { $set: { serves: 3, "ingredients.$.qty": 250 } }
);
db.recipes.findOne({ _id: "pesto-pasta" }, { serves: 1, ingredients: { $slice: 1 } })
```

```text
{
  _id: 'pesto-pasta',
  serves: 3,
  ingredients: [ { item: 'pasta', qty: 250, unit: 'g' } ]
}
```
:::

**4.** Try to add a recipe with no ingredients. What does the validator say?

:::solution
```js
db.recipes.insertOne({ _id: "toast", title: "Toast", cuisine: "british", minutes: 3, serves: 1, ingredients: [] })
```

```text
MongoServerError: Document failed validation
```

It's refused: `ingredients` must have at least one item (`minItems: 1`).
:::

## Project solution

> [!PROJECT]
> Write `recipes.js`, which builds the collection from nothing (validator, eight recipes, indexes), and `questions.js`, which answers these five questions and prints the results:
>
> 1. Recipes ready in 30 minutes or less, quickest first
> 2. Vegetarian dinners
> 3. Recipes that use eggs, and how many each needs
> 4. Recipes that haven't been rated yet
> 5. How many recipes there are of each cuisine
>
> Then save the output as `expected.txt` and write `check.sh`, which rebuilds the data, re-runs the questions and compares.

:::hint
Start `recipes.js` with `db.dropDatabase()` so every run starts clean. In `questions.js`, sort every list, so the output is the same on every run and `diff` only complains when an answer really changes.
:::

:::solution Project solution
`recipes.js`:

```js
// recipes.js: build the recipe box from nothing. Run: mongosh --quiet recipes recipes.js
db.dropDatabase();

db.createCollection("recipes", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["_id", "title", "cuisine", "minutes", "serves", "ingredients"],
    properties: {
      _id:         { bsonType: "string", pattern: "^[a-z0-9-]+$" },
      title:       { bsonType: "string", minLength: 1 },
      cuisine:     { bsonType: "string" },
      minutes:     { bsonType: ["int", "double"], minimum: 1 },
      serves:      { bsonType: ["int", "double"], minimum: 1 },
      vegetarian:  { bsonType: "bool" },
      tags:        { bsonType: "array", items: { bsonType: "string" }, uniqueItems: true },
      ingredients: { bsonType: "array", minItems: 1, items: {
        bsonType: "object", required: ["item"],
        properties: { item: { bsonType: "string" }, qty: { bsonType: ["int", "double"] }, unit: { bsonType: "string" } }
      } },
      ratings:     { bsonType: "array", items: { bsonType: ["int", "double"], minimum: 1, maximum: 5 } }
    }
  } }
});

db.recipes.insertMany([
  { _id: "pancakes", title: "Fluffy pancakes", cuisine: "american", minutes: 20, serves: 4, vegetarian: true,
    tags: ["breakfast", "sweet"], ratings: [5, 4, 5],
    ingredients: [{ item: "flour", qty: 200, unit: "g" }, { item: "milk", qty: 300, unit: "ml" },
                  { item: "eggs", qty: 2 }, { item: "baking powder", qty: 2, unit: "tsp" }] },
  { _id: "shakshuka", title: "Shakshuka", cuisine: "middle-eastern", minutes: 30, serves: 2, vegetarian: true,
    tags: ["breakfast", "one-pan", "spicy"], ratings: [5, 5],
    ingredients: [{ item: "eggs", qty: 4 }, { item: "tomatoes", qty: 400, unit: "g" },
                  { item: "peppers", qty: 2 }, { item: "cumin", qty: 1, unit: "tsp" }] },
  { _id: "chicken-curry", title: "Weeknight chicken curry", cuisine: "indian", minutes: 45, serves: 4, vegetarian: false,
    tags: ["dinner", "spicy"], ratings: [4, 3, 4, 5],
    ingredients: [{ item: "chicken thighs", qty: 600, unit: "g" }, { item: "onions", qty: 2 },
                  { item: "tomatoes", qty: 400, unit: "g" }, { item: "garam masala", qty: 2, unit: "tbsp" }] },
  { _id: "pesto-pasta", title: "Pesto pasta", cuisine: "italian", minutes: 15, serves: 2, vegetarian: true,
    tags: ["dinner", "quick"], ratings: [4],
    ingredients: [{ item: "pasta", qty: 200, unit: "g" }, { item: "basil", qty: 1, unit: "bunch" },
                  { item: "parmesan", qty: 50, unit: "g" }, { item: "pine nuts", qty: 30, unit: "g" }] },
  { _id: "beef-stew", title: "Slow beef stew", cuisine: "british", minutes: 180, serves: 6, vegetarian: false,
    tags: ["dinner", "batch-cook"], ratings: [5, 4],
    ingredients: [{ item: "beef", qty: 1, unit: "kg" }, { item: "carrots", qty: 4 },
                  { item: "onions", qty: 2 }, { item: "stock", qty: 1, unit: "l" }] },
  { _id: "dal", title: "Red lentil dal", cuisine: "indian", minutes: 35, serves: 4, vegetarian: true,
    tags: ["dinner", "batch-cook", "vegan"], ratings: [5, 4, 4],
    ingredients: [{ item: "red lentils", qty: 250, unit: "g" }, { item: "onions", qty: 1 },
                  { item: "tomatoes", qty: 200, unit: "g" }, { item: "cumin", qty: 2, unit: "tsp" }] },
  { _id: "frittata", title: "Leftovers frittata", cuisine: "italian", minutes: 25, serves: 3, vegetarian: true,
    tags: ["one-pan", "quick"],
    ingredients: [{ item: "eggs", qty: 6 }, { item: "potatoes", qty: 300, unit: "g" }, { item: "parmesan", qty: 30, unit: "g" }] },
  { _id: "tacos", title: "Fish tacos", cuisine: "mexican", minutes: 30, serves: 4, vegetarian: false,
    tags: ["dinner", "quick"], ratings: [3, 4],
    ingredients: [{ item: "white fish", qty: 500, unit: "g" }, { item: "tortillas", qty: 8 },
                  { item: "limes", qty: 2 }, { item: "cabbage", qty: 0.25 }] }
]);

db.recipes.createIndex({ title: 1 }, { unique: true });
db.recipes.createIndex({ tags: 1 });
```

`questions.js`:

```js
// questions.js: the recipe box's questions. Run: mongosh --quiet recipes questions.js
const show = (title, value) => { console.log(`## ${title}`); printjson(value); };

show("1. Ready in 30 minutes or less, quickest first",
  db.recipes.find({ minutes: { $lte: 30 } }, { _id: 0, title: 1, minutes: 1 }).sort({ minutes: 1, title: 1 }).toArray());

show("2. Vegetarian dinners",
  db.recipes.find({ vegetarian: true, tags: "dinner" }, { _id: 1 }).sort({ _id: 1 }).toArray().map((r) => r._id));

show("3. Recipes that use eggs, with how many",
  db.recipes.find({ "ingredients.item": "eggs" }, { _id: 1, "ingredients.$": 1 }).sort({ _id: 1 }).toArray()
    .map((r) => `${r._id}: ${r.ingredients[0].qty} eggs`));

show("4. Not rated yet",
  db.recipes.find({ $or: [{ ratings: { $exists: false } }, { ratings: { $size: 0 } }] }, { _id: 1 }).toArray().map((r) => r._id));

show("5. Recipes by cuisine",
  db.recipes.distinct("cuisine").map((c) => `${c}: ${db.recipes.countDocuments({ cuisine: c })}`));
```

`check.sh`:

```bash
#!/bin/sh
# check.sh: rebuild the recipe box and compare every answer with expected.txt
set -e
cd "$(dirname "$0")"
mongosh --quiet recipes recipes.js
mongosh --quiet recipes questions.js > actual.txt
diff -u expected.txt actual.txt
echo "all answers match"
```

Create `expected.txt` once, from a run you've checked by eye: `mongosh --quiet recipes questions.js > expected.txt`. Then:

```bash
cd /work/n1 && sh check.sh
```

```text
all answers match
```

`expected.txt`:

```text
## 1. Ready in 30 minutes or less, quickest first
[
  {
    title: 'Pesto pasta',
    minutes: 15
  },
  {
    title: 'Fluffy pancakes',
    minutes: 20
  },
  {
    title: 'Leftovers frittata',
    minutes: 25
  },
  {
    title: 'Fish tacos',
    minutes: 30
  },
  {
    title: 'Shakshuka',
    minutes: 30
  }
]
## 2. Vegetarian dinners
[
  'dal',
  'pesto-pasta'
]
## 3. Recipes that use eggs, with how many
[
  'frittata: 6 eggs',
  'pancakes: 2 eggs',
  'shakshuka: 4 eggs'
]
## 4. Not rated yet
[
  'frittata'
]
## 5. Recipes by cuisine
[
  'american: 1',
  'british: 1',
  'indian: 2',
  'italian: 2',
  'mexican: 1',
  'middle-eastern: 1'
]
```
:::

## Quick reference

| Task | mongosh |
|---|---|
| add many | `db.c.insertMany([{...}, {...}])` |
| find with a condition | `db.c.find({ minutes: { $lte: 30 } })` |
| one of several values | `{ cuisine: { $in: ["indian", "italian"] } }` |
| either condition | `{ $or: [{...}, {...}] }` |
| array contains | `{ tags: "dinner" }` |
| array contains all | `{ tags: { $all: ["a", "b"] } }` |
| inside embedded documents | `{ "ingredients.item": "eggs" }` |
| one element, two conditions | `{ ingredients: { $elemMatch: { item: "eggs", qty: { $gte: 4 } } } }` |
| fields, order, count | `find(f, { title: 1 }).sort({ minutes: 1 }).limit(3)` |
| change fields | `updateOne(f, { $set: { serves: 3 } })` |
| add to an array | `$push` (always), `$addToSet` (if new) |
| rules for a collection | `createCollection(name, { validator: { $jsonSchema: {...} } })` |

## Self-check

1. Why are the ingredients inside each recipe rather than in their own collection?

:::answer
They belong to one recipe, there are only a few, and the app always shows them with the recipe. Embedding them means one read loads the whole recipe card, and one write saves it atomically.
:::

2. What's the difference between `{ tags: "quick" }` and `{ tags: ["quick"] }`?

:::answer
The first matches any recipe whose `tags` array contains `"quick"`. The second only matches a `tags` array that is exactly `["quick"]`, with nothing else in it.
:::

3. Why does the validator allow both `"int"` and `"double"` for `minutes`?

:::answer
Numbers typed in mongosh are doubles, while drivers in most languages send whole numbers as integers. Allowing both means either kind of client can write valid recipes.
:::

4. When do you need `$elemMatch`?

:::answer
When two or more conditions must hold for the same array element. Separate conditions on `"ingredients.item"` and `"ingredients.qty"` can each be satisfied by a different ingredient.
:::
