---
title: "How to: import and export JSON and CSV"
group: How to
summary: Loading CSV and JSON into MongoDB with mongoimport (types, headers, upserts), exporting with mongoexport, choosing fields and filters, and backups with mongodump and mongorestore.
---
MongoDB's **Database Tools** move data in and out from the command line: `mongoimport` and `mongoexport` for JSON and CSV, `mongodump` and `mongorestore` for binary backups. They're a separate download from the server (`brew install mongodb-database-tools`), and they're included in the official Docker image.

The examples run in a folder `/work` inside the MongoDB container, against the [sample database](/nosql-reference/sample-database).

## Import a CSV file

A supplier sends new products as CSV:

```bash
cat > supplier.csv <<'CSV'
_id,name,category,price,stock
21,Ergonomic mouse,peripherals,44.90,15
22,Monitor light bar,accessories,39.00,8
23,"Headset stand, aluminium",accessories,19.50,0
CSV
cat supplier.csv
```

```text
_id,name,category,price,stock
21,Ergonomic mouse,peripherals,44.90,15
22,Monitor light bar,accessories,39.00,8
23,"Headset stand, aluminium",accessories,19.50,0
```

CSV has no types, so `mongoimport` guesses: anything that looks like a number becomes one. `39.00` would be stored as the double `39`, not the exact `Decimal128` the rest of the collection uses, and a code such as `00142` would lose its leading zeros. Say what each column is instead: put a type on each header and pass `--columnsHaveTypes`:

```bash
cat > supplier-typed.csv <<'CSV'
_id.int32(),name.string(),category.string(),price.decimal(),stock.int32()
21,Ergonomic mouse,peripherals,44.90,15
22,Monitor light bar,accessories,39.00,8
23,"Headset stand, aluminium",accessories,19.50,0
CSV
mongoimport --db shop --collection products --type csv --headerline --columnsHaveTypes --file supplier-typed.csv
```

```text
connected to: mongodb://localhost/
3 document(s) imported successfully. 0 document(s) failed to import.
```

```js
db.products.find({ _id: { $gte: 21 } })
```

```text
[
  {
    _id: 21,
    name: 'Ergonomic mouse',
    category: 'peripherals',
    price: Decimal128('44.90'),
    stock: 15
  },
  {
    _id: 22,
    name: 'Monitor light bar',
    category: 'accessories',
    price: Decimal128('39.00'),
    stock: 8
  },
  {
    _id: 23,
    name: 'Headset stand, aluminium',
    category: 'accessories',
    price: Decimal128('19.50'),
    stock: 0
  }
]
```

The quoted name with a comma in it came through whole, and the prices are `Decimal128`, like the rest of the collection.

## Import JSON

`mongoimport` reads one JSON document per line by default, or a JSON array with `--jsonArray`. Use **Extended JSON** for types JSON doesn't have: `{"$date": "..."}` for dates, `{"$numberDecimal": "..."}` for decimals.

```bash
cat > restock.json <<'JSON'
{"_id": 3, "stock": 25, "restocked": {"$date": "2026-12-01T08:00:00Z"}}
{"_id": 10, "stock": 12, "restocked": {"$date": "2026-12-01T08:00:00Z"}}
JSON
mongoimport --db shop --collection products --mode merge --file restock.json
```

```text
connected to: mongodb://localhost/
2 document(s) imported successfully. 0 document(s) failed to import.
```

`--mode merge` updates the matching documents (by `_id`), changing only the fields in the file; the default mode, `insert`, would have failed on the existing ids, and `--mode upsert` replaces whole documents.

```js
db.products.find({ _id: { $in: [3, 10] } }, { name: 1, stock: 1, restocked: 1 })
```

```text
[
  {
    _id: 3,
    name: 'USB-C hub',
    stock: 25,
    restocked: ISODate('2026-12-01T08:00:00.000Z')
  },
  {
    _id: 10,
    name: 'Portable speaker',
    stock: 12,
    restocked: ISODate('2026-12-01T08:00:00.000Z')
  }
]
```

## Export

`mongoexport` writes JSON (one document per line) or CSV. `--query` filters, `--fields` chooses fields (required for CSV), `--sort` orders:

```bash
mongoexport --db shop --collection products --type csv \
  --fields _id,name,category,price,stock --query '{"stock": {"$lt": 5}}' --sort '{"_id": 1}' --out low-stock.csv --quiet
cat low-stock.csv
```

```text
_id,name,category,price,stock
8,Webcam,peripherals,59.90,3
23,"Headset stand, aluminium",accessories,19.50,0
```

```bash
mongoexport --db shop --collection orders --query '{"_id": 2}' --quiet
```

```text
{"_id":2,"customer_id":2,"ordered_at":{"$date":"2026-01-09T18:40:00Z"},"status":"shipped","shipped_at":{"$date":"2026-01-11T10:30:00Z"},"items":[{"product_id":4,"name":"27-inch monitor","qty":1,"unit_price":{"$numberDecimal":"249.00"}}]}
```

JSON export uses Extended JSON, so dates and decimals keep their types if you import the file again. Add `--jsonFormat canonical` to also keep 32-bit versus 64-bit integers exact, or `--jsonArray --pretty` for a human-readable file.

To export the result of an aggregation (a report, rather than raw documents), `$merge` or `$out` it into a collection first, then export that collection; or write the CSV from a script.

## Back up and restore

`mongoexport` is for moving data between programs. For **backups**, use `mongodump`, which keeps every BSON type exactly and saves the indexes too:

```bash
mongodump --db shop --gzip --archive=shop-backup.gz --quiet && test -s shop-backup.gz && echo "backup written"
```

```text
backup written
```

```bash
mongorestore --gzip --archive=shop-backup.gz --nsFrom 'shop.*' --nsTo 'shop_copy.*' --quiet
mongosh --quiet shop_copy --eval 'db.getCollectionNames().sort()'
```

```text
[ 'customers', 'orders', 'products', 'staff' ]
```

`--nsFrom` and `--nsTo` restored the backup under a new name, the safe way to check a backup without touching the original. Add `--drop` to replace collections that already exist.

> [!TIP]
> Treat dump files like the database itself: they contain every customer's data. Encrypt them, store them somewhere the database server can't delete, and restore one now and then to prove it works.
