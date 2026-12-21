---
title: The sample database
group: Start here
summary: The small shop database every MongoDB example on this shelf uses - customers, products, orders with their items inside, and staff - with the script that creates it.
---
Every MongoDB example on this shelf runs against the same small **shop** database: customers who place orders for products, and the staff who run the shop. It's small enough to check answers by eye and has the awkward cases real data has: a customer with no city, a customer who has never ordered, products that are sold out, an order that was cancelled, and a keyboard sold at a discount.

## The collections

| Collection | Holds | Shape |
|---|---|---|
| `customers` | 8 customers | `_id`, `name`, `email` (unique), `city` (missing for one customer), `country`, `joined` (a date) |
| `products` | 10 products in 4 categories | `_id`, `name` (unique), `category`, `price` (`Decimal128`), `stock`, `tags` (an array, missing on one product), `specs` (a sub-document on two products) |
| `orders` | 12 orders | `_id`, `customer_id`, `ordered_at`, `status`, `shipped_at` (only once shipped), `items`: an array of `{ product_id, name, qty, unit_price }` |
| `staff` | 9 people | `_id`, `name`, `role`, `manager_id` (who they report to; `null` for the CEO), `salary` |

Each order **embeds** its items, because an order and its lines are always read and written together. Each item keeps the product's `name` and the `unit_price` the customer paid, because a product can be renamed or repriced later and an old order must not change. (Order 7 bought a keyboard for 85.00 during a sale.) Customers are **referenced** by `customer_id` instead, because a customer has many orders and changes their details independently. [Schema design](/nosql-reference/schema-design) explains when to embed and when to reference.

## Look around

```js
db.getCollectionNames().sort()
```

```text
[ 'customers', 'orders', 'products', 'staff' ]
```

```js
db.customers.findOne({ _id: 6 })
```

```text
{
  _id: 6,
  name: 'Radia Perlman',
  email: 'radia@example.com',
  country: 'US',
  joined: ISODate('2025-08-18T00:00:00.000Z')
}
```

```js
db.products.findOne({ _id: 1 })
```

```text
{
  _id: 1,
  name: 'Mechanical keyboard',
  category: 'peripherals',
  price: Decimal128('89.00'),
  stock: 12,
  tags: [ 'wired', 'rgb' ],
  specs: { layout: 'ISO', switches: 'brown' }
}
```

```js
db.orders.findOne({ _id: 7 })
```

```text
{
  _id: 7,
  customer_id: 5,
  ordered_at: ISODate('2026-03-17T15:55:00.000Z'),
  status: 'paid',
  items: [
    {
      product_id: 4,
      name: '27-inch monitor',
      qty: 2,
      unit_price: Decimal128('249.00')
    },
    {
      product_id: 1,
      name: 'Mechanical keyboard',
      qty: 1,
      unit_price: Decimal128('85.00')
    }
  ]
}
```

```js
db.orders.countDocuments()
```

```text
12
```

## Create it yourself

Save the script below as `shop.js`, then run it with `mongosh`. It drops the `shop` database first, so you can run it again whenever you want a clean copy.

```bash
mongosh shop shop.js
# with Docker:
docker cp shop.js mongo:/shop.js && docker exec mongo mongosh shop /shop.js
```

```js
// The shop sample database for the NoSQL reference (MongoDB).
// Load it with: mongosh shop shop.js   (it drops and recreates every collection)
const D = (s) => Decimal128(s);
db.dropDatabase();

db.customers.insertMany([
  { _id: 1, name: "Ada Lovelace",      email: "ada@example.com",      city: "London",     country: "UK", joined: ISODate("2025-01-14") },
  { _id: 2, name: "Alan Turing",       email: "alan@example.com",     city: "Manchester", country: "UK", joined: ISODate("2025-02-03") },
  { _id: 3, name: "Grace Hopper",      email: "grace@example.com",    city: "New York",   country: "US", joined: ISODate("2025-03-22") },
  { _id: 4, name: "Linus Torvalds",    email: "linus@example.com",    city: "Portland",   country: "US", joined: ISODate("2025-05-09") },
  { _id: 5, name: "Margaret Hamilton", email: "margaret@example.com", city: "Boston",     country: "US", joined: ISODate("2025-06-30") },
  { _id: 6, name: "Radia Perlman",     email: "radia@example.com",                        country: "US", joined: ISODate("2025-08-18") },
  { _id: 7, name: "Ken Thompson",      email: "ken@example.com",      city: "Berkeley",   country: "US", joined: ISODate("2025-11-02") },
  { _id: 8, name: "Barbara Liskov",    email: "barbara@example.com",  city: "Boston",     country: "US", joined: ISODate("2026-01-25") }
]);

db.products.insertMany([
  { _id: 1,  name: "Mechanical keyboard", category: "peripherals", price: D("89.00"),  stock: 12, tags: ["wired", "rgb"], specs: { layout: "ISO", switches: "brown" } },
  { _id: 2,  name: "Wireless mouse",      category: "peripherals", price: D("24.50"),  stock: 40, tags: ["wireless"] },
  { _id: 3,  name: "USB-C hub",           category: "peripherals", price: D("39.99"),  stock: 0,  tags: ["usb-c"] },
  { _id: 4,  name: "27-inch monitor",     category: "displays",    price: D("249.00"), stock: 5,  tags: ["4k", "usb-c"], specs: { size_in: 27, resolution: "3840x2160" } },
  { _id: 5,  name: "Laptop stand",        category: "accessories", price: D("34.99"),  stock: 18, tags: [] },
  { _id: 6,  name: "Desk lamp",           category: "accessories", price: D("29.00"),  stock: 7,  tags: ["led"] },
  { _id: 7,  name: "Noise-cancelling headphones", category: "audio", price: D("199.00"), stock: 9, tags: ["wireless", "anc"] },
  { _id: 8,  name: "Webcam",              category: "peripherals", price: D("59.90"),  stock: 3,  tags: ["usb-c", "1080p"] },
  { _id: 9,  name: "Cable organiser",     category: "accessories", price: D("9.99"),   stock: 60 },
  { _id: 10, name: "Portable speaker",    category: "audio",       price: D("49.00"),  stock: 0,  tags: ["wireless"] }
]);

const P = {}; db.products.find().forEach((p) => { P[p._id] = p.name; });
const item = (product_id, qty, unit_price) => ({ product_id, name: P[product_id], qty, unit_price: D(unit_price) });

db.orders.insertMany([
  { _id: 1,  customer_id: 1, ordered_at: ISODate("2026-01-05T09:12:00Z"), status: "shipped",   shipped_at: ISODate("2026-01-06T14:00:00Z"), items: [item(1, 1, "89.00"), item(9, 2, "9.99")] },
  { _id: 2,  customer_id: 2, ordered_at: ISODate("2026-01-09T18:40:00Z"), status: "shipped",   shipped_at: ISODate("2026-01-11T10:30:00Z"), items: [item(4, 1, "249.00")] },
  { _id: 3,  customer_id: 1, ordered_at: ISODate("2026-02-02T11:05:00Z"), status: "shipped",   shipped_at: ISODate("2026-02-03T09:15:00Z"), items: [item(7, 1, "199.00"), item(2, 1, "24.50")] },
  { _id: 4,  customer_id: 3, ordered_at: ISODate("2026-02-14T20:22:00Z"), status: "cancelled", items: [item(3, 2, "39.99")] },
  { _id: 5,  customer_id: 4, ordered_at: ISODate("2026-02-20T08:01:00Z"), status: "shipped",   shipped_at: ISODate("2026-02-24T16:45:00Z"), items: [item(5, 1, "34.99"), item(6, 1, "29.00"), item(9, 3, "9.99")] },
  { _id: 6,  customer_id: 3, ordered_at: ISODate("2026-03-03T13:30:00Z"), status: "shipped",   shipped_at: ISODate("2026-03-04T11:00:00Z"), items: [item(8, 1, "59.90")] },
  { _id: 7,  customer_id: 5, ordered_at: ISODate("2026-03-17T15:55:00Z"), status: "paid",      items: [item(4, 2, "249.00"), item(1, 1, "85.00")] },
  { _id: 8,  customer_id: 2, ordered_at: ISODate("2026-03-28T10:10:00Z"), status: "shipped",   shipped_at: ISODate("2026-03-30T12:20:00Z"), items: [item(2, 2, "24.50")] },
  { _id: 9,  customer_id: 7, ordered_at: ISODate("2026-04-02T22:48:00Z"), status: "shipped",   shipped_at: ISODate("2026-04-06T09:00:00Z"), items: [item(10, 1, "49.00"), item(9, 1, "9.99")] },
  { _id: 10, customer_id: 1, ordered_at: ISODate("2026-04-15T07:30:00Z"), status: "paid",      items: [item(5, 1, "34.99")] },
  { _id: 11, customer_id: 8, ordered_at: ISODate("2026-04-21T12:00:00Z"), status: "pending",   items: [item(7, 1, "199.00")] },
  { _id: 12, customer_id: 4, ordered_at: ISODate("2026-04-22T17:35:00Z"), status: "paid",      items: [item(1, 1, "89.00"), item(2, 1, "24.50"), item(6, 2, "29.00")] }
]);

db.staff.insertMany([
  { _id: 1, name: "Sam Rivera",  role: "CEO",              manager_id: null, salary: 180000 },
  { _id: 2, name: "Priya Shah",  role: "CTO",              manager_id: 1,    salary: 165000 },
  { _id: 3, name: "Tom Becker",  role: "Head of Sales",    manager_id: 1,    salary: 120000 },
  { _id: 4, name: "Mei Chen",    role: "Engineering lead", manager_id: 2,    salary: 135000 },
  { _id: 5, name: "Jonas Berg",  role: "Engineer",         manager_id: 4,    salary: 105000 },
  { _id: 6, name: "Aisha Khan",  role: "Engineer",         manager_id: 4,    salary: 110000 },
  { _id: 7, name: "Leo Martins", role: "Sales rep",        manager_id: 3,    salary: 72000 },
  { _id: 8, name: "Nora Quinn",  role: "Sales rep",        manager_id: 3,    salary: 75000 },
  { _id: 9, name: "Omar Haddad", role: "Support",          manager_id: 2,    salary: 64000 }
]);

db.customers.createIndex({ email: 1 }, { unique: true });
db.products.createIndex({ name: 1 }, { unique: true });
db.orders.createIndex({ customer_id: 1, ordered_at: -1 });
```

> [!TIP]
> Prices are `Decimal128`, MongoDB's exact decimal type, so `9.99 * 3` is exactly `29.97`. A plain JavaScript number is a binary floating-point value, and money stored that way gathers rounding errors. See [documents and BSON types](/nosql-reference/documents-and-bson-types).
