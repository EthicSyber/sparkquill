---
title: Schema validation
group: MongoDB
summary: Making a collection enforce its shape with $jsonSchema - required fields, types, enums, ranges and patterns, validation level and action, and adding rules to an existing collection.
---
A collection accepts any document unless you tell it otherwise. **Schema validation** attaches rules that every insert and update must pass, so a typo in a field name or a price sent as text is refused by the database instead of breaking a report months later.

## A validator

```js
db.createCollection("members", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["name", "email", "plan", "joined"],
    properties: {
      name:   { bsonType: "string", minLength: 1, maxLength: 100 },
      email:  { bsonType: "string", pattern: "^[^@\\s]+@[^@\\s]+$" },
      plan:   { enum: ["free", "pro", "team"] },
      seats:  { bsonType: "int", minimum: 1, maximum: 500 },
      joined: { bsonType: "date" },
      tags:   { bsonType: "array", items: { bsonType: "string" }, uniqueItems: true }
    }
  } }
})
```

```text
{ ok: 1 }
```

| Keyword | Means |
|---|---|
| `required` | these fields must be present |
| `bsonType` | the BSON type: `"string"`, `"int"`, `"long"`, `"double"`, `"decimal"`, `"date"`, `"bool"`, `"object"`, `"array"`, or a list of several |
| `enum` | one of these values |
| `minimum`, `maximum` | number range |
| `minLength`, `maxLength`, `pattern` | string length and regex |
| `items`, `minItems`, `maxItems`, `uniqueItems` | rules for array elements |
| `properties` | rules for named fields (nested for sub-documents) |
| `additionalProperties: false` | refuse fields not listed in `properties` |

A document that follows the rules goes in:

```js
db.members.insertOne({ _id: 1, name: "Ada", email: "ada@example.com", plan: "pro", seats: NumberInt(3), joined: ISODate("2026-12-01") })
```

```text
{ acknowledged: true, insertedId: 1 }
```

One that breaks them is refused, and the error says why:

```js
db.members.insertOne({ _id: 2, name: "Alan", email: "alan-at-example.com", plan: "gold", joined: "2026-12-01" })
```

```text
MongoServerError: Document failed validation
```

In an interactive mongosh session the message is followed by "Additional information": a nested document listing every rule that failed. Programs read the same thing from the error's `errInfo`:

```js
try {
  db.members.insertOne({ _id: 2, name: "Alan", email: "alan-at-example.com", plan: "gold", joined: "2026-12-01" });
} catch (e) {
  e.errInfo.details.schemaRulesNotSatisfied[0].propertiesNotSatisfied
    .map((p) => `${p.propertyName}: ${p.details[0].reason} (${JSON.stringify(p.details[0].consideredValue)})`)
}
```

```text
[
  'email: regular expression did not match ("alan-at-example.com")',
  'plan: value was not found in enum ("gold")',
  'joined: type did not match ("2026-12-01")'
]
```

The `email` failed its `pattern`, `plan` wasn't in the `enum`, and `joined` was a string, not a date. One bad document, three problems, all reported at once.

> [!PITFALL]
> `bsonType: "int"` refuses a mongosh number such as `3`, because mongosh numbers are doubles. Use `NumberInt(3)`, or allow several types: `bsonType: ["int", "long", "double"]`. Drivers in most languages send whole numbers as integers, so this mostly bites in the shell.

Updates are checked too, against the document as it would be after the update:

```js
db.members.updateOne({ name: "Ada" }, { $set: { seats: NumberInt(0) } })
```

```text
MongoServerError: Plan executor error during update :: caused by :: Document failed validation
```

## Level and action

| Option | Values |
|---|---|
| `validationLevel` | `"strict"` (default): check every insert and update. `"moderate"`: check inserts, and updates to documents that are already valid, so old invalid documents can still be changed. `"off"` |
| `validationAction` | `"error"` (default): refuse. `"warn"`: allow, but write a warning to the server log |

`"warn"` is useful when you add rules to a collection that already has data: watch the log, fix the stragglers, then switch to `"error"`.

## Adding rules to an existing collection

`collMod` sets or replaces the validator on a collection that already exists. Find the documents that would fail first, with the same schema in a query:

```js
const schema = { $jsonSchema: {
  bsonType: "object",
  required: ["name", "category", "price", "stock"],
  properties: {
    price: { bsonType: "decimal", minimum: 0 },
    stock: { bsonType: ["int", "long", "double"], minimum: 0 },
    tags:  { bsonType: "array", items: { bsonType: "string" } }
  }
} };
db.products.find({ $nor: [schema] }, { name: 1 }).toArray()
```

```text
[]
```

No product breaks the rules, so it's safe to turn them on:

```js
const schema = { $jsonSchema: {
  bsonType: "object",
  required: ["name", "category", "price", "stock"],
  properties: {
    price: { bsonType: "decimal", minimum: 0 },
    stock: { bsonType: ["int", "long", "double"], minimum: 0 },
    tags:  { bsonType: "array", items: { bsonType: "string" } }
  }
} };
db.runCommand({ collMod: "products", validator: schema, validationLevel: "strict" })
```

```text
{ ok: 1 }
```

```js
db.products.updateOne({ _id: 2 }, { $inc: { stock: -100 } })
```

```text
MongoServerError: Plan executor error during update :: caused by :: Document failed validation
```

Now stock can't go below zero, whichever program writes it.

## Validation isn't everything

A validator checks each document on its own. It can't check that `customer_id` points at a customer that exists (there are no foreign keys), and it doesn't replace checking input in your application, where you can give users a friendly message. Use both: the application for helpful errors, the validator as the last line of defence.

`db.getCollectionInfos({ name: "products" })[0].options.validator` shows a collection's current rules.
