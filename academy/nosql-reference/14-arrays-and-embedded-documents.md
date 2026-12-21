---
title: Arrays and embedded documents
group: MongoDB
summary: Querying arrays (contains, $all, $size, $elemMatch), arrays of documents, changing arrays with $push, $addToSet, $pull and the positional operators, and keeping arrays bounded.
---
Arrays are what make documents different from rows. A product's `tags` and an order's `items` live inside the document, so you read and change them without a join. The query and update rules for arrays are worth learning carefully, because a few of them surprise everyone.

## Does the array contain a value?

A plain equality on an array field matches if **any element** equals the value:

```js
db.products.find({ tags: "usb-c" }, { name: 1, tags: 1, _id: 0 })
```

```text
[
  { name: 'USB-C hub', tags: [ 'usb-c' ] },
  { name: '27-inch monitor', tags: [ '4k', 'usb-c' ] },
  { name: 'Webcam', tags: [ 'usb-c', '1080p' ] }
]
```

The other operators work the same way, element by element: `{ tags: { $in: ["4k", "anc"] } }` matches any product with either tag.

```js
db.products.find({ tags: { $all: ["wireless", "anc"] } }, { name: 1, _id: 0 })
```

```text
[ { name: 'Noise-cancelling headphones' } ]
```

`$all` needs every listed value, in any order. `$size` matches an exact length:

```js
db.products.find({ tags: { $size: 0 } }, { name: 1, _id: 0 })
```

```text
[ { name: 'Laptop stand' } ]
```

The cable organiser has no `tags` field at all, so `$size: 0` doesn't match it. Missing and empty are different; see [documents and BSON types](/nosql-reference/documents-and-bson-types).

> [!PITFALL]
> `{ tags: ["wireless"] }` with brackets matches only an array that is *exactly* `["wireless"]`, in that order, with nothing else. To ask "contains", leave the brackets off.

## Arrays of documents

Dot notation reaches into every element of an array of documents. Which orders contain a keyboard?

```js
db.orders.find({ "items.product_id": 1 }, { status: 1 })
```

```text
[
  { _id: 1, status: 'shipped' },
  { _id: 7, status: 'paid' },
  { _id: 12, status: 'paid' }
]
```

Two conditions on the same array are a trap. This asks for orders where *some* item is the keyboard and *some* item (maybe a different one) has a quantity of 2 or more:

```js
db.orders.find({ "items.product_id": 1, "items.qty": { $gte: 2 } }, { _id: 1 })
```

```text
[ { _id: 1 }, { _id: 7 }, { _id: 12 } ]
```

Orders 1, 7 and 12 each have one keyboard plus a *different* item with a quantity of 2 or more (cable organisers, monitors, desk lamps), so they all match, even though nobody bought two keyboards. To make both conditions apply to **the same element**, use `$elemMatch`:

```js
db.orders.find({ items: { $elemMatch: { product_id: 1, qty: { $gte: 2 } } } }, { _id: 1 }).toArray()
```

```text
[]
```

Now both conditions must hold for one item, and nothing matches.

### Returning only the matching elements

The projection `"items.$": 1` returns just the first element that matched the filter; `$elemMatch` in a projection does the same with its own condition. To get all matching elements, use `$filter`:

```js
db.orders.find(
  { _id: 5 },
  { items: { $filter: { input: "$items", cond: { $gte: ["$$this.qty", 2] } } } }
)
```

```text
[
  {
    _id: 5,
    items: [
      {
        product_id: 9,
        name: 'Cable organiser',
        qty: 3,
        unit_price: Decimal128('9.99')
      }
    ]
  }
]
```

## Changing arrays

| Operator | Does |
|---|---|
| `$push` | add to the end (duplicates allowed) |
| `$addToSet` | add only if not already there |
| `$pull` | remove every element that matches |
| `$pop` | remove the first (`-1`) or last (`1`) element |
| `$push` with `$each`, `$sort`, `$slice` | add several, keep sorted, keep the last *n* |

```js
db.products.updateOne({ _id: 5 }, { $push: { tags: "aluminium" } });
db.products.updateOne({ _id: 5 }, { $addToSet: { tags: "aluminium" } });
db.products.findOne({ _id: 5 }).tags
```

```text
[ 'aluminium' ]
```

`$addToSet` saw `"aluminium"` was already there and did nothing.

```js
db.products.updateOne({ _id: 2 }, { $pull: { tags: "wireless" } });
db.products.findOne({ _id: 2 }).tags
```

```text
[]
```

`$push` creates the array if the field is missing, so the cable organiser can get its first tag:

```js
db.products.updateOne({ _id: 9 }, { $push: { tags: { $each: ["velcro", "reusable"] } } });
db.products.findOne({ _id: 9 }).tags
```

```text
[ 'velcro', 'reusable' ]
```

### Changing one element: positional operators

To change the element that matched the filter, use `$` in the path:

```js
db.orders.updateOne(
  { _id: 12, "items.product_id": 6 },
  { $set: { "items.$.qty": 3 } }
);
db.orders.findOne({ _id: 12 }).items.map((i) => `${i.name} x${i.qty}`)
```

```text
[ 'Mechanical keyboard x1', 'Wireless mouse x1', 'Desk lamp x3' ]
```

`$[]` means every element, and `$[name]` with `arrayFilters` means every element that passes a test:

```js
db.orders.updateOne(
  { _id: 5 },
  { $set: { "items.$[cheap].note": "budget" } },
  { arrayFilters: [{ "cheap.unit_price": { $lt: Decimal128("30") } }] }
);
db.orders.findOne({ _id: 5 }).items.map((i) => [i.name, i.note ?? "-"])
```

```text
[
  [ 'Laptop stand', '-' ],
  [ 'Desk lamp', 'budget' ],
  [ 'Cable organiser', 'budget' ]
]
```

Removing an element by a condition on its fields is a `$pull` with a filter:

```js
db.orders.updateOne({ _id: 12 }, { $pull: { items: { product_id: 2 } } });
db.orders.findOne({ _id: 12 }).items.length
```

```text
2
```

## Keep arrays bounded

An array that grows forever (every login appended to a user, every reading to a sensor) makes the document bigger on every write, and eventually it hits the 16 MB document limit. Two fixes:

- **Cap it**: `$push` with `$slice` keeps only the newest *n* elements.
- **Move it out**: put the growing data in its own collection, one document per event, with a reference back. See [schema design](/nosql-reference/schema-design).

```js
db.users.insertOne({ _id: "ada", recent_logins: [] });
for (let day = 1; day <= 7; day++) {
  db.users.updateOne(
    { _id: "ada" },
    { $push: { recent_logins: { $each: [ISODate(`2026-12-0${day}T08:00:00Z`)], $slice: -3 } } }
  );
}
db.users.findOne().recent_logins
```

```text
[
  ISODate('2026-12-05T08:00:00.000Z'),
  ISODate('2026-12-06T08:00:00.000Z'),
  ISODate('2026-12-07T08:00:00.000Z')
]
```

Seven logins went in; only the newest three are kept.

## Quick reference

| You want | Write |
|---|---|
| contains a value | `{ tags: "x" }` |
| contains all | `{ tags: { $all: ["x", "y"] } }` |
| exact length | `{ tags: { $size: 2 } }` |
| one element matches several conditions | `{ items: { $elemMatch: { a: 1, b: { $gt: 2 } } } }` |
| add / add if new | `$push`, `$addToSet` |
| remove matching | `$pull` |
| change the matched element | `"items.$.field"` |
| change elements that pass a test | `"items.$[x].field"` with `arrayFilters` |
| keep the last n | `$push: { arr: { $each: [v], $slice: -n } }` |
