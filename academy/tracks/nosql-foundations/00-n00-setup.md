---
title: "N0: Set up your workshop"
group: "Part 1: Documents"
summary: Run MongoDB and Redis in Docker on macOS, Linux or Windows, connect with mongosh and redis-cli, load the shop sample database, and run your first queries and commands.
labs: [bash-basics]
---
## What you'll learn

- Run **MongoDB** (a document database) and **Redis** (an in-memory key-value store) in Docker containers
- Connect with their shells, `mongosh` and `redis-cli`, and find your way around
- Load the shop sample database the [NoSQL reference](/nosql-reference/sample-database) uses
- Run scripts from files, so your work can be saved and re-run
- Pick a graphical tool for browsing data

## Checklist

- [ ] `docker --version` works and Docker is running
- [ ] a MongoDB container and a Redis container are running, published only to `127.0.0.1`
- [ ] `mongosh` connects, and `db.orders.countDocuments()` in the `shop` database returns 12
- [ ] `redis-cli ping` answers `PONG`
- [ ] a folder for this track, for example `~/nosql-projects`, ideally a git repository

## Why Docker?

MongoDB and Redis are **servers**: programs that run in the background and wait for connections. Installing servers directly works, but versions and settings differ on every operating system. A **container** runs the official server in a small isolated Linux environment, the same on macOS, Windows and Linux, and you can delete it and start fresh in seconds.

## Install Docker

- **macOS and Windows:** install Docker Desktop from docker.com, start it, and wait until it says it's running. (On Windows it uses WSL 2; the installer sets it up.)
- **Linux:** install Docker Engine from your distribution's instructions on docs.docker.com, then add yourself to the `docker` group so you don't need `sudo` for every command.

```bash
docker --version
docker run --rm hello-world      # downloads a tiny test image and prints a greeting
```

## Start MongoDB and Redis

```bash
docker run -d --name mongo -p 127.0.0.1:27017:27017 -v mongo-data:/data/db mongo:8
docker run -d --name redis -p 127.0.0.1:6379:6379 -v redis-data:/data redis:8
docker ps
```

What the options mean:

| Option | Does |
|---|---|
| `-d` | run in the background |
| `--name mongo` | a name to refer to the container by |
| `-p 127.0.0.1:27017:27017` | make the server reachable on your machine's port 27017, **from your machine only** |
| `-v mongo-data:/data/db` | keep the data in a Docker volume, so it survives the container being removed |
| `mongo:8` | the official MongoDB image, version 8 |

> [!WARNING]
> Always publish database ports to `127.0.0.1` as above. A bare `-p 27017:27017` listens on every network interface, and these containers have no password. Exposed, password-less MongoDB and Redis servers are found and wiped by scanners within hours. [Securing MongoDB and Redis](/nosql-reference/securing-mongodb-and-redis) explains more.

Stop and start them later with `docker stop mongo redis` and `docker start mongo redis`. Docker Desktop also shows them in its window.

## Connect with the shells

The images include the shells, so you can use them without installing anything else:

```bash
docker exec -it mongo mongosh
docker exec -it redis redis-cli
```

To type `mongosh` and `redis-cli` directly instead, install them on your machine: `brew install mongosh redis` on macOS (the `redis` package includes `redis-cli`), or MongoDB's download page and `sudo apt install redis-tools` on Linux. The rest of this track writes plain `mongosh` and `redis-cli`; prefix them with `docker exec -it mongo` or `docker exec -it redis` if you use the containers' copies.

### A first look in mongosh

`mongosh` is a JavaScript prompt connected to the database. Try these:

```js
db.version()
```

```text
8.3.18
```

A database is created the first time you write to it, so there's nothing to set up first:

```js
db.greetings.insertOne({ _id: 1, message: "my first document", tags: ["learning", "mongodb"] })
```

```text
{ acknowledged: true, insertedId: 1 }
```

```js
db.greetings.find()
```

```text
[
  {
    _id: 1,
    message: 'my first document',
    tags: [ 'learning', 'mongodb' ]
  }
]
```

```js
show dbs
```

```text
admin    76.00 KiB
config  240.00 KiB
local    40.00 KiB
shop     92.00 KiB
test      8.00 KiB
```

`show dbs` lists the databases and their size on disk. `admin`, `config` and `local` are MongoDB's own; the others are yours (the `shop` one appears once you load the sample database below). You just created a database called `test`, a **collection** called `greetings`, and a **document** in it. `use shop` switches to another database, `show collections` lists collections, and `exit` leaves.

### A first look in redis-cli

```text
> PING
PONG
> SET greeting "hello from redis"
OK
> GET greeting
"hello from redis"
> SET visits 0
OK
> INCR visits
(integer) 1
> INCR visits
(integer) 2
> KEYS *
1) "greeting"
2) "visits"
```

`KEYS *` is fine on your own empty server; on a real one, use `SCAN` (see [Redis basics](/nosql-reference/redis-basics)). `quit` leaves.

## Load the shop sample database

The NoSQL reference and several modules use a small shop: customers, products, orders and staff. Download (or copy) [`shop.js` from the sample database page](/nosql-reference/sample-database), save it in your track folder, and load it:

```bash
cd ~/nosql-projects
docker cp shop.js mongo:/shop.js
docker exec mongo mongosh shop /shop.js
```

With a local `mongosh`, it's just `mongosh shop shop.js`. Then check it:

```js
db.orders.countDocuments()
```

```text
12
```

```js
db.products.find({ stock: 0 }, { name: 1, _id: 0 })
```

```text
[ { name: 'USB-C hub' }, { name: 'Portable speaker' } ]
```

The script drops the `shop` database first, so you can re-run it whenever you want a clean copy.

## Scripts in files

Typing at the prompt is good for exploring. For work you want to keep, write a `.js` file and run it. In a script, values aren't printed automatically: use `printjson(...)` or `console.log(...)`.

```bash
cat > first.js <<'JS'
const sold = db.orders.countDocuments({ status: { $ne: "cancelled" } });
console.log("orders not cancelled:", sold);
printjson(db.customers.findOne({ _id: 1 }, { name: 1, city: 1, _id: 0 }));
JS
mongosh --quiet shop first.js
```

```text
orders not cancelled: 11
{
  name: 'Ada Lovelace',
  city: 'London'
}
```

`--quiet` hides the connection banner. For Redis, a file of commands can be piped in: `redis-cli < commands.txt`.

## A graphical tool

- **MongoDB Compass** (free, from mongodb.com): browse collections, edit documents, build aggregation pipelines stage by stage, and read query plans. Connect to `mongodb://localhost:27017`.
- **Redis Insight** (free, from redis.io): browse keys as a tree, see TTLs, and watch commands live.
- **VS Code**: the official "MongoDB for VS Code" extension runs `mongosh` scripts from the editor.

None are needed for this track; they're useful for looking around.

## Practice

**1.** In the `shop` database, how many products are in the `audio` category?

:::solution
```js
db.products.countDocuments({ category: "audio" })
```

```text
2
```
:::

**2.** In Redis, store your name under the key `me` so that it disappears after 60 seconds, and check how long it has left.

:::hint
`SET` takes an `EX` option; `TTL` shows the seconds left.
:::

:::solution
```text
> SET me "Ada" EX 60
OK
> TTL me
(integer) 60
```
:::

**3.** Remove the `test` database you made earlier.

:::solution
```js
db.dropDatabase()
```

```text
{ ok: 1, dropped: 'test' }
```
:::

## Quick reference

| Task | Command |
|---|---|
| start / stop the servers | `docker start mongo redis`, `docker stop mongo redis` |
| MongoDB shell | `mongosh` (or `docker exec -it mongo mongosh`) |
| switch database | `use shop` |
| list | `show dbs`, `show collections` |
| run a script | `mongosh --quiet shop script.js` |
| Redis shell | `redis-cli` (or `docker exec -it redis redis-cli`) |
| is Redis up? | `redis-cli ping` |

## Self-check

1. Why publish the containers' ports to `127.0.0.1` rather than to every interface?

:::answer
These servers accept connections without a password. Published to every interface, anyone who can reach your machine on the network (or the internet, on a cloud server) could read, change or delete the data.
:::

2. What did `db.greetings.insertOne(...)` create, apart from the document?

:::answer
The `test` database and the `greetings` collection, both created automatically by the first write. MongoDB has no `CREATE TABLE` step.
:::

3. Why does a mongosh script need `printjson` when the prompt doesn't?

:::answer
The interactive prompt prints the value of each expression you type. A script runs from top to bottom without printing anything unless you ask it to.
:::
