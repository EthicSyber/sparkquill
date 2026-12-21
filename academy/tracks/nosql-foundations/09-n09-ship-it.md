---
title: "N9: Ship it"
group: "Part 4: NoSQL in applications"
summary: Get the recipe box ready for production - settings from the environment, TLS, least-privilege users in MongoDB and Redis, Redis memory limits, backups you've restored, monitoring, and CI that tests against real locked-down servers.
---
## What you'll build

The recipe box from [N5](/tracks/nosql-foundations/n05-python-data-layer) works, but only on a laptop where anyone can connect to anything: no passwords, no encryption, one all-powerful connection, and no backups. In this module you'll ship it. When you're done:

- Every setting comes from the **environment**, and the app **refuses to start** in production with an unsafe one.
- MongoDB and Redis accept only **TLS** connections, and only from **users** who've signed in.
- Each user can do **only its own job**: the app can't delete recipes or drop the database, and its Redis user can't touch keys outside `recipebox:*`.
- Redis is a **size-limited cache** that evicts old entries instead of running out of memory.
- A **backup** runs as a user that can't change anything, and every backup is **restored** to prove it works.
- **CI** runs every test against real servers set up exactly that way.

Here's part of the finished project's scripted session:

```text
== what the app may not do
recipebox: MongoDB refused: this user may not run delete
recipebox: MongoDB refused: this user may not run listCollections
== Redis: the app's user stays in its own keys
NOPERM No permissions to access a key
NOPERM User recipebox has no permissions to run the 'flushall' command
NOPERM User recipebox has no permissions to run the 'keys' command
== no TLS, no connection
Error: Connection reset by peer
MongoServerSelectionError: connection <monitor> to 127.0.0.1:27017 closed
== back up, as the backup user, and rehearse the restore
backed up to backups/session/recipebox-<time>.archive.gz (1 kept)
restore test passed: 1 collection(s), 8 documents, indexes and validators all match
```

## What you'll learn

- Keeping configuration and secrets **out of code**, and checking them before anything connects
- **TLS** for MongoDB and Redis: a certificate authority, server certificates, and clients that verify them
- MongoDB **authentication**, built-in roles, and a **custom role** with exactly the actions the app needs
- Redis **ACLs**: users, key patterns, command categories, and switching off the `default` user
- Redis **`maxmemory`** and **eviction policies**, and which one fits a cache and which one fits a queue
- **`mongodump`** and **`mongorestore`**, and a restore rehearsal after every backup
- **Health checks**, MongoDB's **slow query log**, and Redis's **`SLOWLOG`**
- A **GitHub Actions** workflow that starts the servers, runs the tests and shows the logs when something fails

You need the setup from [N0](/tracks/nosql-foundations/n00-setup) (Docker), the recipe box from [N5](/tracks/nosql-foundations/n05-python-data-layer), and `openssl`, which macOS and Linux already have. The finished project is in **Project solution** at the end: build along, or read the steps and run that.

> [!NOTE]
> Everything here runs on your own computer, in two new containers, `recipebox-mongo` and `recipebox-redis`, on ports 27117 and 6479. Your N0 containers stay as they are.

## Step 1: settings from the environment

In N5, `Store()` read `MONGODB_URI` and `REDIS_URL` and fell back to `localhost`. That's right for a laptop and dangerous on a server: a missing variable quietly connects to the wrong place, or to nothing, and you find out from the first user. So the settings move into one small module that reads them, checks them, and fails with **every** problem at once:

```python
def load(environ=None):
    env = os.environ if environ is None else environ
    production = env.get("RECIPEBOX_ENV", "development") == "production"
    problems = []
    ...
    if production:
        if mongo_uri and not urlsplit(mongo_uri).username:
            problems.append("MONGODB_URI has no user name: production servers need authentication")
        if mongo_uri and not _tls_on(mongo_uri):
            problems.append("MONGODB_URI doesn't turn on TLS (add tls=true)")
        ...
    if problems:
        raise ConfigError("unsafe or missing settings:\n  - " + "\n  - ".join(problems))
    return Config(mongo_uri, redis_url, db_name, ca_file, production)
```

`load` takes the environment as an argument, so the tests can try any combination without touching the real one. In development it still falls back to the N0 containers, so nothing changes on your laptop. Here's production refusing the N5 settings:

```text
$ RECIPEBOX_ENV=production MONGODB_URI=mongodb://localhost:27117 REDIS_URL=redis://localhost:6479 python3 -m recipebox health
recipebox: unsafe or missing settings:
  - MONGODB_URI has no user name: production servers need authentication
  - MONGODB_URI doesn't turn on TLS (add tls=true)
  - REDIS_URL has no password: production servers need authentication
  - REDIS_URL must use rediss:// (Redis over TLS)
```

Two more habits keep secrets where they belong:

- **Passwords never appear in output.** `Config` has its own `__repr__` that shows `***` in place of each password, so a log line or a traceback that prints the settings can't leak them. The `config` command uses the same `redact()`.
- **Secrets live in files that git ignores.** The scripts in this module write the passwords to `secrets.env` and the connection settings to `app.env`, `owner.env`, `admin.env` and `backup.env`, all with mode `600` and all in `.gitignore`. On a real server they'd come from your platform's secret store instead; the app doesn't care, because it only reads environment variables.

> [!PITFALL]
> A connection string often contains `&` (`?tls=true&authSource=recipebox`), which the shell reads as "run in the background". In an `.env` file you load with `.`, quote each value: `MONGODB_URI='mongodb://...&authSource=recipebox'`.

> [!TIP]
> Choose passwords that are only letters and digits, like the 48 hex digits `openssl rand -hex 24` makes. They're just as strong, and they never need escaping in a URL, where `@`, `:` and `/` would.

## Step 2: TLS everywhere

Without TLS, anyone on the network path can read every query, every result and every password as it goes past. With TLS, the client also checks the server's **certificate**, so it can't be tricked into talking to an impostor.

A certificate is trusted because a **certificate authority** (CA) signed it. Real servers get certificates from a CA your platform or organisation runs; for your laptop and CI, `ops/make-certs.sh` makes a tiny private one:

```bash
openssl req -x509 -newkey rsa:3072 -nodes -days 30 -subj "/CN=recipebox dev CA" \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -keyout ca.key -out ca.pem
```

and then a certificate for `localhost` signed by it (`server.crt`, its key `server.key`, and both together in `server.pem`, the form MongoDB wants).

> [!PITFALL]
> Python 3.13 and later check certificates strictly. A CA certificate without `basicConstraints` and `keyUsage`, which older guides make, fails with `CA cert does not include key usage extension`. The `-addext` lines above fix that.

The servers are told to use TLS, and **only** TLS:

```bash
docker run -d --name recipebox-mongo -p 127.0.0.1:27117:27017 -v "$PWD/certs:/certs:ro" ... \
    mongo:8 --tlsMode requireTLS --tlsCertificateKeyFile /certs/server.pem --tlsCAFile /certs/ca.pem \
    --tlsAllowConnectionsWithoutCertificates
```

`--tlsAllowConnectionsWithoutCertificates` means clients prove who they are with a password, not with a certificate of their own. For Redis, it's a few lines of `redis.conf`, where `port 0` turns the plain-text port off completely:

```text
port 0
tls-port 6379
tls-cert-file /certs/server.crt
tls-key-file /certs/server.key
tls-ca-cert-file /certs/ca.pem
tls-auth-clients no
```

The client side is a setting each: `tls=true` in the MongoDB URI, `rediss://` (two s's) for Redis, and the CA to trust. `Store` passes `RECIPEBOX_CA_FILE` to both:

```python
tls = {"tlsCAFile": config.ca_file} if config.ca_file else {}
self.client = MongoClient(config.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=3000,
                          appname="recipebox", **tls)
...
ssl = {"ssl_ca_certs": config.ca_file} if config.ca_file and config.redis_url.startswith("rediss://") else {}
self.cache = redis.Redis.from_url(config.redis_url, decode_responses=True, socket_timeout=2, **ssl)
```

Leave `RECIPEBOX_CA_FILE` unset when your servers' certificates come from a public CA, which your system already trusts.

> [!WARNING]
> Never "fix" a certificate error by turning verification off (`tlsAllowInvalidCertificates=true`, `ssl_cert_reqs=None`). The connection is still encrypted, but to whoever answered, which is exactly what an attacker in the middle wants. Fix the certificate, or the CA you trust.

## Step 3: a user for each job

`ops/start.sh` makes the certificates (once), random passwords (once), the two containers, and the users. Run it:

```text
$ sh ops/start.sh
certificates made in certs/ (valid for 30 days)
users: recipebox_app, recipebox_backup, recipebox_owner
MongoDB on 127.0.0.1:27117 and Redis on 127.0.0.1:6479: TLS only, users in place
```

### MongoDB: roles

The `mongo` image creates a `root` user from `MONGO_INITDB_ROOT_USERNAME` and `MONGO_INITDB_ROOT_PASSWORD` the first time it starts, and turns authentication on. `root` can do anything, so it's used for one thing only: creating the real users, in `ops/mongo-users.js`.

What does the app actually do? It finds, inserts and updates documents in one collection. So that's all its **custom role** allows:

```javascript
upsertRole("recipebox_app", {
  privileges: [{ resource: { db: "recipebox", collection: "recipes" }, actions: ["find", "insert", "update"] }],
  roles: [],
});
upsertUser("recipebox_app", process.env.RECIPEBOX_APP_PASSWORD, ["recipebox_app"]);
```

Creating the collection, its validator and indexes, loading data and running migrations ([N6](/tracks/nosql-foundations/n06-changing-the-shape)) are jobs for people and deploy scripts, so they get a separate user with the built-in `dbOwner` role on `recipebox`. Backups get a third, with the built-in `backup` role, which can read what `mongodump` needs and change nothing.

| User | Roles | Used by |
|---|---|---|
| `root` | `root` | creating the other users, restores |
| `recipebox_owner` | `dbOwner` on `recipebox` | setup, loading data, migrations |
| `recipebox_app` | `recipebox_app`: find, insert, update on `recipebox.recipes` | the app |
| `recipebox_backup` | `backup` | the nightly backup |

So the owner sets things up, and the app gets on with its work:

```text
$ set -a; . ./owner.env; set +a
$ python3 -m recipebox setup
collection, validator and indexes are in place
$ python3 -m recipebox load recipes.json
loaded 8 recipes
```

```text
$ set -a; . ./app.env; set +a
$ python3 -m recipebox health
mongodb: ok, signed in as recipebox_app
redis:   ok, signed in as recipebox, memory limit 64.00M, policy allkeys-lru
$ python3 -m recipebox rate dal 5
rated dal: 5
$ python3 -m recipebox load recipes.json
recipebox: MongoDB refused: this user may not run delete
$ python3 -m recipebox setup
recipebox: MongoDB refused: this user may not run listCollections
```

The app can rate a recipe, but `load` (which deletes every recipe first) and `setup` are refused. If someone finds a way to make the app run a query of their choosing, that's now the most they can do.

> [!NOTE]
> The tests create and drop a database of their own each, so `check.sh` runs them as `root`. That's fine for a throwaway test server, and it's why the tests never run against production.

### Redis: ACLs

Redis users live in an **ACL file**. `start.sh` writes `ops/redis/users.acl` with each password as a SHA-256 hash, so the file never holds a password in clear:

```text
user default off
user recipebox on #<sha256 of the password> ~recipebox:* resetchannels -@all +get +set +del +ping +info +acl|whoami +client|setinfo
user ops on #<sha256 of the password> ~* &* +@all
```

Read the `recipebox` line left to right:

| Rule | Means |
|---|---|
| `on` | the user may sign in |
| `#...` | the password's SHA-256 hash (`>password` would give it in clear) |
| `~recipebox:*` | only keys that match this pattern |
| `resetchannels` | no pub/sub channels |
| `-@all` | start from no commands at all |
| `+get +set +del ...` | then allow exactly these |

`user default off` matters most: the `default` user is who you are before you sign in, and out of the box it can do everything.

```text
$ set -a; . ./secrets.env; set +a
$ docker exec -e REDISCLI_AUTH="$REDIS_APP_PASSWORD" recipebox-redis redis-cli --tls --cacert /certs/ca.pem --user recipebox SET other:key 1
NOPERM No permissions to access a key
$ docker exec -e REDISCLI_AUTH="$REDIS_APP_PASSWORD" recipebox-redis redis-cli --tls --cacert /certs/ca.pem --user recipebox FLUSHALL
NOPERM User recipebox has no permissions to run the 'flushall' command
$ docker exec recipebox-redis redis-cli --tls --cacert /certs/ca.pem PING
NOAUTH Authentication required.
```

`REDISCLI_AUTH` passes the password through the environment, so it doesn't appear in your shell history or in `ps`. The last command signs in as nobody, which means the `default` user, and that user is off.

> [!TIP]
> To work out which commands an app needs, run its tests against a Redis with `MONITOR` running in another terminal, or start strict and add what the errors name. `ACL LOG` lists every recent refusal.

## Step 4: Redis as a cache that can't fill up

A Redis with no limit grows until the machine runs out of memory. Two settings decide what happens first:

- **`maxmemory`**: how big it may get (`64mb` here).
- **`maxmemory-policy`**: what to do when it's full.

Here's the difference, with a 4 MB Redis and 20 MB of cache entries:

```python
"""What a full Redis does, with each memory policy: fill a 4 MB Redis with 20,000 cache
entries of 1 KB (about 20 MB) and see what's left."""
import os

import redis

r = redis.Redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)
before = r.config_get("maxmemory*")
value = "x" * 1000
try:
    for policy in ("allkeys-lru", "noeviction"):
        r.flushall()
        r.config_set("maxmemory", "4mb")
        r.config_set("maxmemory-policy", policy)
        evicted_before = r.info("stats")["evicted_keys"]
        refused = 0
        for n in range(20_000):
            try:
                r.set(f"cache:{n}", value)
            except redis.exceptions.OutOfMemoryError as err:
                refused += 1
                if refused == 1:
                    first_error = str(err)
        evicted = r.info("stats")["evicted_keys"] - evicted_before
        print(f"{policy}: {r.dbsize()} keys kept, {evicted} evicted, {refused} writes refused")
        print(f"  newest still there: {r.exists('cache:19999') == 1}, oldest still there: {r.exists('cache:0') == 1}")
        if refused:
            print(f"  the error: {first_error}")
finally:
    r.flushall()
    r.config_set("maxmemory", before["maxmemory"])
    r.config_set("maxmemory-policy", before["maxmemory-policy"])
```

```text
allkeys-lru: 1753 keys kept, 18247 evicted, 0 writes refused
  newest still there: True, oldest still there: False
noeviction: 1759 keys kept, 0 evicted, 18241 writes refused
  newest still there: False, oldest still there: True
  the error: command not allowed when used memory > 'maxmemory'.
```

| Policy | When full | Fits |
|---|---|---|
| `allkeys-lru` | evicts the least recently used key, any key | a pure cache, like the recipe box's |
| `volatile-lru` | evicts least recently used keys **that have a TTL** | a cache mixed with data that must stay |
| `allkeys-lfu`, `volatile-ttl`, ... | other ways to choose | special cases |
| `noeviction` (the default) | refuses writes | data you can't lose: sessions, queues |

The recipe box's Redis only holds a cache that can be rebuilt from MongoDB, so `allkeys-lru` is right, and `save ""` and `appendonly no` turn off saving to disk too.

> [!WARNING]
> Never give `allkeys-lru` to a Redis that holds work, like [N8](/tracks/nosql-foundations/n08-live-updates)'s alert stream or [N3](/tracks/nosql-foundations/n03-leaderboard-and-sessions)'s sessions: it would silently delete them under pressure. Give work its own Redis with `noeviction` and persistence, and watch its memory instead.

## Step 5: backups you've restored

`ops/backup.sh` dumps the database as the `recipebox_backup` user:

```bash
mongotool mongodump --db recipebox --archive --gzip > "$file.partial"
mv "$file.partial" "$file"
```

- `--archive --gzip` writes one compressed file to standard output.
- Writing to `.partial` and renaming at the end means a dump that dies half-way can never be mistaken for a backup.
- Only the newest 7 are kept (`KEEP`).
- `mongotool` uses `mongodump` from your `PATH` if you've installed the MongoDB Database Tools, and otherwise the copy inside the `recipebox-mongo` container.

> [!PITFALL]
> The database tools spell the CA option `--sslCAFile`, not `--tlsCAFile` like the server and the drivers. `--tlsCAFile` fails with `unknown option`.

A backup you haven't restored is only a hope: the file might be empty, cut short, or missing a collection. So `ops/restore-test.sh` restores the newest one into a **scratch database** (`--nsFrom 'recipebox.*' --nsTo 'recipebox_restore_test.*'`), and `ops/compare.py` checks it against the live one: every document, every index, the validator. Then it drops the scratch copy.

```text
$ sh ops/backup.sh
backed up to backups/recipebox-20261221T103652Z.archive.gz (1 kept)
$ sh ops/restore-test.sh
restore test passed: 1 collection(s), 8 documents, indexes and validators all match
```

On a server, run both every night, for example with `cron`:

```text
15 3 * * *  cd /srv/recipebox && sh ops/backup.sh && sh ops/restore-test.sh || mail -s "recipebox backup FAILED" ops@example.com
```

And copy the files **somewhere else**: a backup on the same disk as the database disappears with it.

When the bad day comes, `ops/restore.sh` puts a backup back. It replaces every collection, so everything written since that backup is lost, which is why it wants `--replace-recipebox` typed out in full.

> [!NOTE]
> For a busy replica set, `mongodump --oplog` (of the whole server) also captures writes made while the dump runs, and `mongorestore --oplogReplay` replays them, so the restore is consistent to one moment. Managed MongoDB services take disk snapshots and offer restoring to any point in time, which is better again.

## Step 6: watching it run

The `health` command checks both servers using only the app's own permissions, so it also proves the app's users and passwords still work:

```text
$ set -a; . ./app.env; set +a
$ python3 -m recipebox health; echo "exit code: $?"
mongodb: ok, signed in as recipebox_app
redis:   ok, signed in as recipebox, memory limit 64.00M, policy allkeys-lru
exit code: 0
```

It exits with code 2 if anything fails, which is what a container health check, a load balancer or a monitoring system needs.

**Slow queries.** MongoDB writes every operation slower than `slowms` (100 ms by default) to its log as a `Slow query` entry, with the filter, the plan and how many documents it examined: exactly what [N7](/tracks/nosql-foundations/n07-a-million-events) taught you to read. To see one, set `slowms` to 0 for a moment, so everything counts as slow:

```js
db.setProfilingLevel(0, { slowms: 0 })
db.orders.find({ status: "shipped" }).itcount()
const entry = db.adminCommand({ getLog: "global" }).log.map(JSON.parse).filter(l => l.msg === "Slow query" && l.attr.ns === "shop.orders").pop();
({ filter: entry.attr.command.filter, plan: entry.attr.planSummary, examined: entry.attr.docsExamined, returned: entry.attr.nreturned })
```

```text
{
  filter: { status: 'shipped' },
  plan: 'COLLSCAN',
  examined: 12,
  returned: 7
}
```

Put it back to 100 ms with `db.setProfilingLevel(0, { slowms: 100 })` when you're done.

The semicolon after `.pop()` matters: without it, JavaScript joins the next line, which starts with `(`, onto this one as a function call. Level 0 means "don't record anything in `system.profile`, but still log slow operations". On a server, `docker logs recipebox-mongo | grep '"Slow query"'` finds them, and a log collector can alert on them.

**Redis** keeps its own list of slow commands, and `INFO` has the numbers to watch:

```text
> CONFIG SET slowlog-log-slower-than 0
OK
> SET recipebox:demo hello
OK
> SLOWLOG LEN
(integer) 2
> CONFIG SET slowlog-log-slower-than 10000
OK
> SLOWLOG RESET
OK
```

| Watch | Where | Worry when |
|---|---|---|
| `used_memory` against `maxmemory` | `INFO memory` | a work Redis gets near its limit |
| `evicted_keys` | `INFO stats` | it climbs fast: the cache is too small |
| `keyspace_hits`, `keyspace_misses` | `INFO stats` | the hit rate drops |
| `rejected_connections` | `INFO stats` | anything above 0 |
| slow commands | `SLOWLOG GET 10` | they appear at all |

## Step 7: CI against real servers

The tests need real servers, set up like production, so CI runs the same `ops/start.sh` you do:

```yaml
# Run every test and the scripted session against real, locked-down MongoDB and Redis:
# TLS only, authentication on, the same users and limits as production.
name: ci

on:
  push:
  pull_request:
  schedule:
    - cron: "17 4 * * 1"          # Mondays: catch a new mongo:8 or redis:8 image that breaks something

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    strategy:
      fail-fast: false
      matrix:
        python: ["3.12", "3.14"]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: ${{ matrix.python }}
      - run: python -m pip install -r requirements.txt
      # The same script you run at home: certificates, passwords, users, both servers.
      - run: sh ops/start.sh
      - run: PYTHON=python sh check.sh
      - name: Server logs, if something failed
        if: failure()
        run: |
          docker logs --tail 50 recipebox-mongo
          docker logs --tail 50 recipebox-redis
      - if: always()
        run: sh ops/stop.sh
```

- The matrix runs the oldest and newest Python you support.
- The weekly `schedule` catches a new `mongo:8` or `redis:8` image that breaks something, before your next change does.
- `if: failure()` prints the servers' logs only when something went wrong, and `if: always()` cleans up either way.
- `permissions: contents: read` gives the workflow's token no more than it needs, the same rule as the database users.

> [!NOTE]
> GitHub Actions also has `services:`, which start containers next to the job. They suit a server with default settings, but they can't take command-line arguments, and TLS needs them for MongoDB and a config file for Redis. Running one script locally and in CI also means CI tests exactly what you run.

## Practice

**1.** Add a `recipebox_reader` user for a reporting tool: it may read every collection in `recipebox`, and nothing else.

:::hint
You don't need a custom role this time: one of the built-in roles is exactly "read every collection in one database".
:::

:::solution
Add to `ops/mongo-users.js`, and `RECIPEBOX_READER_PASSWORD` to the list in `start.sh`:

```javascript
upsertUser("recipebox_reader", process.env.RECIPEBOX_READER_PASSWORD, [{ role: "read", db: "recipebox" }]);
```

`read` allows `find`, `aggregate`, `count` and friends on every collection in the database, including ones added later. If the reports should see only `recipes`, use a custom role with `find` on that collection, like `recipebox_app`.
:::

**2.** Make `backup.sh` refuse to keep a backup smaller than 1 KB: an empty database dumps to a few hundred bytes, and that's not a backup anyone wants to rotate the last good one out for.

:::solution
Check before the `mv`, and leave the old backups alone if it fails:

```bash
size=$(wc -c < "$file.partial")
if [ "$size" -lt 1024 ]; then
    echo "backup is only $size bytes: refusing to keep it" >&2
    exit 1
fi
```

The `trap` already removes `.partial` on the way out, and rotation never runs, so the last good backups survive. A better check is still the restore test, which knows how many documents to expect.
:::

**3.** The development CA is valid for 30 days. What happens on day 31, and how would you notice before it does in production?

:::answer
Every TLS connection fails, because clients refuse an expired certificate: the app, the backups, everything at once. (For your laptop, delete `certs/` and run `start.sh` again.) In production, check the expiry date ahead of time: `openssl x509 -in server.crt -noout -checkend 1209600` exits with 1 if the certificate expires within 14 days, which a daily job or the health check can alert on. Better still, use certificates that renew themselves, which most platforms and ACME clients do.
:::

## Project solution

The finished project:

:::solution Project solution
```text
recipebox/
├── .github/workflows/ci.yml
├── ops/
│   ├── make-certs.sh        a dev CA and a localhost certificate
│   ├── start.sh             servers, passwords, users, the .env files
│   ├── stop.sh
│   ├── mongo-users.js       roles and users
│   ├── redis/redis.conf     TLS, ACL file, memory limit
│   ├── mongotool.sh         runs mongodump/mongorestore from PATH or the container
│   ├── backup.sh
│   ├── restore-test.sh
│   ├── restore.sh
│   └── compare.py
├── recipebox/
│   ├── __init__.py
│   ├── __main__.py          (as in N5)
│   ├── cli.py
│   ├── config.py
│   └── store.py
├── tests/
│   ├── __init__.py          (empty)
│   ├── test_config.py
│   └── test_store.py        (as in N5)
├── recipes.json, new-recipe.json, sneaky-recipe.json   (as in N5)
├── requirements.txt
├── .gitignore
├── session.sh
├── expected.txt
└── check.sh
```

`recipebox/config.py`:

```python
"""Where the recipe box's settings come from: the environment, and nowhere else.

No address, user name or password is written in the code. Each setting is an environment
variable; on your own computer the defaults point at the N0 containers. With
RECIPEBOX_ENV=production, settings that would be unsafe on a real server are refused before
anything connects, and every problem is reported at once, not one per attempt.

    MONGODB_URI        mongodb://user:password@host:port/?tls=true&authSource=recipebox
    REDIS_URL          rediss://user:password@host:port/0
    RECIPEBOX_DB       the database name (default recipebox)
    RECIPEBOX_CA_FILE  the certificate authority that signed the servers' certificates
    RECIPEBOX_ENV      development (default) or production
"""
import os
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit


class ConfigError(Exception):
    """The settings are missing or unsafe. The message lists every problem found."""


@dataclass(frozen=True)
class Config:
    mongo_uri: str
    redis_url: str
    db_name: str
    ca_file: str | None
    production: bool

    def __repr__(self):
        # never print a password, even in a traceback or a debug log
        return (f"Config(mongo_uri={redact(self.mongo_uri)!r}, redis_url={redact(self.redis_url)!r}, "
                f"db_name={self.db_name!r}, ca_file={self.ca_file!r}, production={self.production})")


def redact(url):
    """The URL with its password replaced by ***, safe to show in a message."""
    parts = urlsplit(url)
    if parts.password is None:
        return url
    netloc = parts.netloc.replace(":" + parts.password + "@", ":***@", 1)
    return parts._replace(netloc=netloc).geturl()


def _tls_on(uri):
    if uri.startswith("mongodb+srv://"):
        return True                                   # +srv turns TLS on unless told otherwise
    query = {k.lower(): v for k, v in parse_qs(urlsplit(uri).query).items()}
    return any(query.get(k) == ["true"] for k in ("tls", "ssl"))


def load(environ=None):
    """The settings from environ (default: os.environ), or ConfigError listing what's wrong."""
    env = os.environ if environ is None else environ
    mode = env.get("RECIPEBOX_ENV", "development")
    if mode not in ("development", "production"):
        raise ConfigError(f"RECIPEBOX_ENV must be development or production, not {mode!r}")
    production = mode == "production"
    problems = []

    def setting(name, default):
        value = env.get(name)
        if value:
            return value
        if production:
            problems.append(f"{name} must be set")
            return ""
        return default

    mongo_uri = setting("MONGODB_URI", "mongodb://localhost:27017")
    redis_url = setting("REDIS_URL", "redis://localhost:6379/0")
    db_name = env.get("RECIPEBOX_DB") or "recipebox"
    ca_file = env.get("RECIPEBOX_CA_FILE") or None

    if mongo_uri and not mongo_uri.startswith(("mongodb://", "mongodb+srv://")):
        problems.append("MONGODB_URI must start with mongodb:// or mongodb+srv://")
    if redis_url and not redis_url.startswith(("redis://", "rediss://")):
        problems.append("REDIS_URL must start with redis:// or rediss://")
    if ca_file and not os.path.isfile(ca_file):
        problems.append(f"RECIPEBOX_CA_FILE {ca_file!r} is not a file")
    if production:
        if mongo_uri and not urlsplit(mongo_uri).username:
            problems.append("MONGODB_URI has no user name: production servers need authentication")
        if mongo_uri and not _tls_on(mongo_uri):
            problems.append("MONGODB_URI doesn't turn on TLS (add tls=true)")
        if redis_url and not urlsplit(redis_url).password:
            problems.append("REDIS_URL has no password: production servers need authentication")
        if redis_url and not redis_url.startswith("rediss://"):
            problems.append("REDIS_URL must use rediss:// (Redis over TLS)")
    if problems:
        raise ConfigError("unsafe or missing settings:\n  - " + "\n  - ".join(problems))
    return Config(mongo_uri, redis_url, db_name, ca_file, production)
```

`recipebox/store.py`, the parts that changed since N5 (the checks, `setup`, `search`, `add`, `rate` and `top_rated` are as they were):

```python
from .config import load as load_config

class Store:
    def __init__(self, config=None, db_name=None):
        config = config or load_config()
        db_name = db_name or config.db_name
        tls = {"tlsCAFile": config.ca_file} if config.ca_file else {}
        # tz_aware: dates come back as aware datetimes in UTC, not naive ones
        self.client = MongoClient(config.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=3000,
                                  appname="recipebox", **tls)
        self.db = self.client[db_name]
        self.recipes = self.db.recipes
        ssl = {"ssl_ca_certs": config.ca_file} if config.ca_file and config.redis_url.startswith("rediss://") else {}
        self.cache = redis.Redis.from_url(config.redis_url, decode_responses=True, socket_timeout=2, **ssl)
        self.top_key = f"recipebox:{db_name}:top"     # one key per database, so tests can't collide

    def health(self):
        """A list of (name, ok, detail) for each server: can we reach it, and who are we there?
        Uses only what the app's own users may do, so it checks the real permissions too."""
        checks = []
        try:
            status = self.db.command("connectionStatus")["authInfo"]
            users = [u["user"] for u in status["authenticatedUsers"]] or ["nobody (no authentication)"]
            self.recipes.find_one({}, {"_id": 1})
            checks.append(("mongodb", True, f"signed in as {', '.join(users)}"))
        except Exception as err:          # a health check reports every failure, whatever it is
            checks.append(("mongodb", False, str(err).split(",")[0]))
        try:
            self.cache.ping()
            info = self.cache.info("memory")
            limit = info.get("maxmemory_human", "?") if info.get("maxmemory") else "no limit"
            checks.append(("redis", True, f"signed in as {self.cache.acl_whoami()}, "
                                          f"memory limit {limit}, policy {info.get('maxmemory_policy')}"))
        except Exception as err:
            checks.append(("redis", False, str(err)))
        return checks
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
    python3 -m recipebox config                     the settings in use, passwords hidden
    python3 -m recipebox health                     can each server be reached, and as whom?

Settings come from the environment: see recipebox/config.py.
"""
import argparse
import json
import re
import sys

from pymongo.errors import OperationFailure, PyMongoError
from redis.exceptions import NoPermissionError, RedisError

from .config import ConfigError, redact
from .config import load as load_config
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
    sub.add_parser("config")
    sub.add_parser("health")
    args = parser.parse_args(argv)

    try:
        config = load_config()
    except ConfigError as err:
        print(f"recipebox: {err}", file=sys.stderr)
        return 2
    if args.command == "config":
        print(f"mode:     {'production' if config.production else 'development'}")
        print(f"mongodb:  {redact(config.mongo_uri)}")
        print(f"redis:    {redact(config.redis_url)}")
        print(f"database: {config.db_name}")
        print(f"CA file:  {config.ca_file or '(system default)'}")
        return 0
    store = Store(config)
    try:
        if args.command == "health":
            checks = store.health()
            for name, ok, detail in checks:
                print(f"{name + ':':<9}{'ok' if ok else 'FAILED'}, {detail}")
            return 0 if all(ok for _, ok, _ in checks) else 2
        elif args.command == "setup":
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
    except OperationFailure as err:
        if err.code == 13:                # Unauthorized: this user isn't allowed to do that
            command = re.search(r"command \{ (\w+):", str(err))
            print(f"recipebox: MongoDB refused: this user may not run "
                  f"{command.group(1) if command else 'that command'}", file=sys.stderr)
        else:
            print(f"recipebox: database problem: {err}", file=sys.stderr)
        return 2
    except NoPermissionError as err:
        print(f"recipebox: Redis refused: {err}", file=sys.stderr)
        return 2
    except (PyMongoError, RedisError) as err:
        print(f"recipebox: database problem: {err}", file=sys.stderr)
        return 2
    finally:
        store.close()
```

`recipebox/__init__.py`:

```python
"""recipebox: the recipe box, ready for production: settings from the environment, TLS, least-privilege users."""
from .config import Config, ConfigError
from .config import load as load_config
from .store import RecipeError, Store, check_recipe

__all__ = ["Config", "ConfigError", "RecipeError", "Store", "check_recipe", "load_config"]
```

`tests/test_config.py`:

```python
"""Tests for the settings: no servers needed."""
import unittest

from recipebox import ConfigError, load_config
from recipebox.config import redact

GOOD = {
    "RECIPEBOX_ENV": "production",
    "MONGODB_URI": "mongodb://recipebox_app:s3cret@db.example.com:27017/?tls=true&authSource=recipebox",
    "REDIS_URL": "rediss://recipebox:t0ps3cret@cache.example.com:6379/0",
}


class ConfigTest(unittest.TestCase):
    def test_development_defaults_are_the_local_containers(self):
        config = load_config({})
        self.assertFalse(config.production)
        self.assertEqual(config.mongo_uri, "mongodb://localhost:27017")
        self.assertEqual(config.redis_url, "redis://localhost:6379/0")
        self.assertEqual(config.db_name, "recipebox")

    def test_production_accepts_safe_settings(self):
        config = load_config(GOOD)
        self.assertTrue(config.production)
        self.assertEqual(config.redis_url, GOOD["REDIS_URL"])

    def test_production_needs_every_setting(self):
        with self.assertRaises(ConfigError) as caught:
            load_config({"RECIPEBOX_ENV": "production"})
        self.assertIn("MONGODB_URI must be set", str(caught.exception))
        self.assertIn("REDIS_URL must be set", str(caught.exception))

    def test_production_lists_every_unsafe_setting_at_once(self):
        with self.assertRaises(ConfigError) as caught:
            load_config({"RECIPEBOX_ENV": "production", "MONGODB_URI": "mongodb://db.example.com",
                         "REDIS_URL": "redis://cache.example.com:6379/0"})
        message = str(caught.exception)
        for problem in ("MONGODB_URI has no user name", "MONGODB_URI doesn't turn on TLS",
                        "REDIS_URL has no password", "REDIS_URL must use rediss://"):
            self.assertIn(problem, message)

    def test_tls_false_is_not_tls(self):
        uri = GOOD["MONGODB_URI"].replace("tls=true", "tls=false")
        with self.assertRaisesRegex(ConfigError, "TLS"):
            load_config({**GOOD, "MONGODB_URI": uri})

    def test_srv_turns_tls_on(self):
        uri = "mongodb+srv://recipebox_app:s3cret@cluster0.example.com/?authSource=recipebox"
        self.assertEqual(load_config({**GOOD, "MONGODB_URI": uri}).mongo_uri, uri)

    def test_mistakes_are_caught_in_any_mode(self):
        with self.assertRaisesRegex(ConfigError, "development or production"):
            load_config({"RECIPEBOX_ENV": "prod"})
        with self.assertRaisesRegex(ConfigError, "is not a file"):
            load_config({"RECIPEBOX_CA_FILE": "/no/such/ca.pem"})
        with self.assertRaisesRegex(ConfigError, "must start with"):
            load_config({"MONGODB_URI": "localhost:27017"})

    def test_passwords_never_show(self):
        config = load_config(GOOD)
        for text in (repr(config), str(config), redact(config.mongo_uri), redact(config.redis_url)):
            self.assertNotIn("s3cret", text)
            self.assertNotIn("t0ps3cret", text)
        self.assertEqual(redact(GOOD["REDIS_URL"]), "rediss://recipebox:***@cache.example.com:6379/0")


if __name__ == "__main__":
    unittest.main()
```

`ops/make-certs.sh`:

```bash
#!/bin/sh
# make-certs.sh - a private certificate authority and server certificates for localhost.
# For your own computer and CI only: real servers get certificates from your platform or
# a CA your organisation runs. The private keys here are readable by everyone, because the
# servers in the containers run as their own users; never do that with a real key.
set -eu
cd "$(dirname "$0")/.."
mkdir -p certs
cd certs
[ -f ca.pem ] && [ -f server.pem ] && exit 0
# A CA certificate must say it is one (basicConstraints) and what its key may do (keyUsage):
# Python 3.13 and later refuse a CA without them.
openssl req -x509 -newkey rsa:3072 -nodes -days 30 -subj "/CN=recipebox dev CA" \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -keyout ca.key -out ca.pem 2>/dev/null
openssl req -newkey rsa:3072 -nodes -subj "/CN=localhost" -keyout server.key -out server.csr 2>/dev/null
cat > server.ext <<'EXT'
subjectAltName=DNS:localhost,IP:127.0.0.1
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EXT
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 30 \
    -extfile server.ext -out server.crt 2>/dev/null
cat server.key server.crt > server.pem          # MongoDB wants the key and certificate in one file
chmod 644 server.key server.pem
rm -f server.csr server.ext ca.srl
echo "certificates made in certs/ (valid for 30 days)"
```

`ops/start.sh`:

```bash
#!/bin/sh
# start.sh - run MongoDB and Redis the way production does: TLS only, authentication on,
# a user per job, Redis as a size-limited cache. For your own computer and for CI.
#
# Makes, the first time: certs/ (make-certs.sh), secrets.env (random passwords), and
# app.env, owner.env, admin.env, backup.env (the settings each kind of user connects with;
# load one with: set -a; . ./app.env; set +a).
# All of them are in .gitignore. Ports: MongoDB 127.0.0.1:27117, Redis 127.0.0.1:6479.
set -eu
cd "$(dirname "$0")/.."
sh ops/make-certs.sh

if [ ! -f secrets.env ]; then
    umask 077
    for name in MONGO_ROOT RECIPEBOX_OWNER RECIPEBOX_APP RECIPEBOX_BACKUP REDIS_APP REDIS_OPS; do
        echo "${name}_PASSWORD=$(openssl rand -hex 24)"
    done > secrets.env
    umask 022
fi
set -a; . ./secrets.env; set +a

# Redis users: passwords stored as SHA-256 hashes, so the file doesn't hold them in clear.
hash() { printf '%s' "$1" | openssl dgst -sha256 | sed 's/.* //'; }
{
    echo "user default off"
    echo "user recipebox on #$(hash "$REDIS_APP_PASSWORD") ~recipebox:* resetchannels -@all +get +set +del +ping +info +acl|whoami +client|setinfo"
    echo "user ops on #$(hash "$REDIS_OPS_PASSWORD") ~* &* +@all"
} > ops/redis/users.acl
chmod 644 ops/redis/users.acl

docker rm -f recipebox-mongo recipebox-redis > /dev/null 2>&1 || true
docker run -d --name recipebox-mongo -p 127.0.0.1:27117:27017 -v "$PWD/certs:/certs:ro" -v "$PWD/ops:/ops:ro" \
    -e MONGO_INITDB_ROOT_USERNAME=root -e MONGO_INITDB_ROOT_PASSWORD="$MONGO_ROOT_PASSWORD" \
    mongo:8 --tlsMode requireTLS --tlsCertificateKeyFile /certs/server.pem --tlsCAFile /certs/ca.pem \
    --tlsAllowConnectionsWithoutCertificates > /dev/null
docker run -d --name recipebox-redis -p 127.0.0.1:6479:6379 -v "$PWD/certs:/certs:ro" \
    -v "$PWD/ops/redis:/usr/local/etc/redis:ro" redis:8 redis-server /usr/local/etc/redis/redis.conf > /dev/null

tls="tls=true&tlsCAFile=/certs/ca.pem"
for i in $(seq 60); do
    if docker exec recipebox-mongo mongosh --quiet "mongodb://root:$MONGO_ROOT_PASSWORD@localhost:27017/admin?$tls" \
        --eval 'db.hello().isWritablePrimary' 2> /dev/null | grep -q true; then
        break
    fi
    [ "$i" = 60 ] && { echo "MongoDB didn't start; see: docker logs recipebox-mongo" >&2; exit 1; }
    sleep 1
done
docker exec -e RECIPEBOX_APP_PASSWORD -e RECIPEBOX_OWNER_PASSWORD -e RECIPEBOX_BACKUP_PASSWORD \
    recipebox-mongo mongosh --quiet "mongodb://root:$MONGO_ROOT_PASSWORD@localhost:27017/admin?$tls" --file /ops/mongo-users.js

ca="$PWD/certs/ca.pem"
mongo="localhost:27117/?tls=true&authSource=recipebox"
redis="localhost:6479/0"
common="RECIPEBOX_ENV=production\nRECIPEBOX_CA_FILE='$ca'\n"
printf "${common}MONGODB_URI='mongodb://recipebox_app:%s@$mongo'\nREDIS_URL='rediss://recipebox:%s@$redis'\n" \
    "$RECIPEBOX_APP_PASSWORD" "$REDIS_APP_PASSWORD" > app.env
printf "${common}MONGODB_URI='mongodb://recipebox_owner:%s@$mongo'\nREDIS_URL='rediss://ops:%s@$redis'\n" \
    "$RECIPEBOX_OWNER_PASSWORD" "$REDIS_OPS_PASSWORD" > owner.env
printf "${common}MONGODB_URI='mongodb://root:%s@localhost:27117/?tls=true&authSource=admin'\nREDIS_URL='rediss://ops:%s@$redis'\n" \
    "$MONGO_ROOT_PASSWORD" "$REDIS_OPS_PASSWORD" > admin.env
printf "MONGODB_URI='mongodb://recipebox_backup:%s@$mongo'\nRECIPEBOX_CA_FILE='$ca'\n" \
    "$RECIPEBOX_BACKUP_PASSWORD" > backup.env
chmod 600 app.env owner.env admin.env backup.env
echo "MongoDB on 127.0.0.1:27117 and Redis on 127.0.0.1:6479: TLS only, users in place"
```

`ops/stop.sh`:

```bash
#!/bin/sh
# stop.sh - remove the two containers (and everything in them).
docker rm -f recipebox-mongo recipebox-redis > /dev/null 2>&1
echo "stopped"
```

`ops/mongo-users.js`:

```javascript
// mongo-users.js - the recipe box's MongoDB users, each with only what it needs.
// Run once as the root user (start.sh does). Passwords come from the environment.
// Safe to run again: existing users get their roles and passwords updated.
const db_ = db.getSiblingDB("recipebox");

function upsertRole(name, spec) {
  if (db_.getRole(name)) db_.updateRole(name, spec);
  else db_.createRole({ role: name, ...spec });
}
function upsertUser(name, password, roles) {
  if (db_.getUser(name)) db_.updateUser(name, { pwd: password, roles });
  else db_.createUser({ user: name, pwd: password, roles });
}

// The app: read, add and rate recipes. It can't delete, drop or change the schema.
upsertRole("recipebox_app", {
  privileges: [{ resource: { db: "recipebox", collection: "recipes" }, actions: ["find", "insert", "update"] }],
  roles: [],
});
upsertUser("recipebox_app", process.env.RECIPEBOX_APP_PASSWORD, ["recipebox_app"]);

// The owner: setup, loading data, migrations. Used by people and deploy scripts, never the app.
upsertUser("recipebox_owner", process.env.RECIPEBOX_OWNER_PASSWORD, ["dbOwner"]);

// Backups: read everything that mongodump needs, change nothing.
upsertUser("recipebox_backup", process.env.RECIPEBOX_BACKUP_PASSWORD, [{ role: "backup", db: "admin" }]);

print("users: " + db_.getUsers().users.map(u => u.user).sort().join(", "));
```

`ops/redis/redis.conf`:

```text
# Redis for the recipe box. Comments must be on lines of their own in this file.

# Only TLS: no plain-text port at all.
port 0
tls-port 6379
tls-cert-file /certs/server.crt
tls-key-file /certs/server.key
tls-ca-cert-file /certs/ca.pem
# Clients prove who they are with a user name and password, not a certificate.
tls-auth-clients no

# Users and what each may do. The "default" user is switched off there.
aclfile /usr/local/etc/redis/users.acl

# A cache: never grow past 64 MB, evict the least recently used keys to make room,
# and keep nothing on disk, because everything in it can be rebuilt from MongoDB.
maxmemory 64mb
maxmemory-policy allkeys-lru
save ""
appendonly no

# Log commands that take longer than 10 ms (see them with SLOWLOG GET).
slowlog-log-slower-than 10000
```

`ops/mongotool.sh`:

```bash
# mongotool.sh - sourced by backup.sh and restore-test.sh.
# mongotool NAME ARGS...: run mongodump or mongorestore against $MONGODB_URI, trusting
# $RECIPEBOX_CA_FILE. Uses the tool on your PATH if there is one; otherwise the copy inside
# the recipebox-mongo container (the mongo image ships with both), reaching the server there.
# (The database tools spell the CA option --sslCAFile; the server and drivers say tlsCAFile.)
mongotool() {
    tool=$1; shift
    if command -v "$tool" > /dev/null; then
        "$tool" --quiet --uri "$MONGODB_URI" --sslCAFile "$RECIPEBOX_CA_FILE" "$@"
    else
        inside=$(printf '%s' "$MONGODB_URI" | sed 's/localhost:27117/localhost:27017/')
        docker exec -i "${MONGO_CONTAINER:-recipebox-mongo}" \
            "$tool" --quiet --uri "$inside" --sslCAFile /certs/ca.pem "$@"
    fi
}
```

`ops/backup.sh`:

```bash
#!/bin/sh
# backup.sh - dump the recipebox database to $BACKUP_DIR/recipebox-<UTC time>.archive.gz and
# keep the newest $KEEP (defaults: backups/ and 7). Runs as the backup user, which can read but not change anything.
#   sh ops/backup.sh         (reads backup.env; run it from cron or a scheduled CI job)
set -eu
cd "$(dirname "$0")/.."
set -a; . ./backup.env; set +a
. ops/mongotool.sh
dir=${BACKUP_DIR:-backups}
mkdir -p "$dir"
file="$dir/recipebox-$(date -u +%Y%m%dT%H%M%SZ).archive.gz"
# Write to a temporary name first: a dump that fails half-way must never look like a backup.
trap 'rm -f "$file.partial"' EXIT
mongotool mongodump --db recipebox --archive --gzip > "$file.partial"
mv "$file.partial" "$file"
ls -1t "$dir"/recipebox-*.archive.gz | tail -n +$((${KEEP:-7} + 1)) | xargs rm -f
echo "backed up to $file ($(ls "$dir"/recipebox-*.archive.gz | wc -l | tr -d ' ') kept)"
```

`ops/restore-test.sh`:

```bash
#!/bin/sh
# restore-test.sh - prove the newest backup can be restored: load it into a scratch database
# (recipebox_restore_test), compare it with the live one, and drop it again.
# A backup that has never been restored is only a hope. Run this after every backup.
#   sh ops/restore-test.sh   (reads admin.env: restoring needs more rights than the backup user has)
set -eu
cd "$(dirname "$0")/.."
set -a; . ./admin.env; set +a
. ops/mongotool.sh
dir=${BACKUP_DIR:-backups}
latest=$(ls -1t "$dir"/recipebox-*.archive.gz 2> /dev/null | head -n 1)
[ -n "$latest" ] || { echo "no backups in $dir/" >&2; exit 1; }
mongotool mongorestore --archive --gzip --drop \
    --nsFrom 'recipebox.*' --nsTo 'recipebox_restore_test.*' < "$latest"
PYTHONPATH=. "${PYTHON:-python3}" ops/compare.py recipebox recipebox_restore_test --drop-second
```

`ops/restore.sh`:

```bash
#!/bin/sh
# restore.sh FILE --replace-recipebox - put a backup back: replaces every collection in the
# live recipebox database with the one in FILE. Anything written since that backup is lost,
# so the flag must be typed out in full. Rehearse with restore-test.sh first.
set -eu
cd "$(dirname "$0")/.."
file=${1:-}
if [ -z "$file" ] || [ "${2:-}" != "--replace-recipebox" ]; then
    echo "usage: sh ops/restore.sh BACKUP_FILE --replace-recipebox" >&2
    exit 2
fi
[ -f "$file" ] || { echo "no such file: $file" >&2; exit 1; }
set -a; . ./admin.env; set +a
. ops/mongotool.sh
mongotool mongorestore --archive --gzip --drop --nsInclude 'recipebox.*' < "$file"
echo "restored recipebox from $(basename "$file")"
```

`ops/compare.py`:

```python
"""compare.py DB1 DB2 [--drop-second]: does DB2 hold exactly what DB1 does? Compares every
collection's documents, indexes and validator. Settings from the environment (admin.env)."""
import sys

from recipebox import Store, load_config


def snapshot(db):
    out = {}
    for name in sorted(db.list_collection_names()):
        info = db.command("listCollections", filter={"name": name})["cursor"]["firstBatch"][0]
        indexes = sorted((i["name"], tuple(i["key"].items()), i.get("unique", False))
                         for i in db[name].list_indexes())
        out[name] = {"validator": info.get("options", {}).get("validator"), "indexes": indexes,
                     "documents": list(db[name].find().sort("_id", 1))}
    return out


def main(argv):
    first, second = argv[1], argv[2]
    store = Store(load_config())
    try:
        a, b = snapshot(store.client[first]), snapshot(store.client[second])
        problems = [f"{what} differ in {name}" for name in sorted(set(a) | set(b))
                    for what in ("documents", "indexes", "validator")
                    if a.get(name, {}).get(what) != b.get(name, {}).get(what)]
        if "--drop-second" in argv:
            store.client.drop_database(second)
        if problems:
            print("restore test FAILED: " + "; ".join(problems))
            return 1
        docs = sum(len(c["documents"]) for c in a.values())
        print(f"restore test passed: {len(a)} collection(s), {docs} documents, "
              "indexes and validators all match")
        return 0
    finally:
        store.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

`requirements.txt`:

```text
pymongo==4.20.3
redis==8.2.1
```

`.gitignore`:

```text
__pycache__/
.venv/
certs/
backups/
*.env
ops/redis/users.acl
actual.txt
```

`session.sh`:

```bash
#!/bin/sh
# session.sh - the locked-down recipe box, step by step. Needs the servers from ops/start.sh.
# Resets the recipebox database in those containers. Set PYTHON to an interpreter with
# pymongo and redis.
set -u
cd "$(dirname "$0")"
py=${PYTHON:-python3}
as() { (set -a; . "./$1.env"; set +a; shift; "$py" -m recipebox "$@" 2>&1); }
set -a; . ./secrets.env; set +a
# redis-cli inside the Redis container, over TLS, as a user (password from the environment)
rcli() { pass=$1; user=$2; shift 2
         docker exec -e REDISCLI_AUTH="$pass" recipebox-redis \
             redis-cli --tls --cacert /certs/ca.pem --user "$user" "$@" 2>&1 | grep -v '^$'; }
msh() { docker exec recipebox-mongo mongosh --quiet "$1" --eval "$2" 2>&1 | head -n 1; }
tls="tls=true&tlsCAFile=/certs/ca.pem&authSource=recipebox"

echo "== the app's settings, passwords hidden"; as app config | sed "s#$PWD/##"
echo "== production refuses unsafe settings"
env RECIPEBOX_ENV=production MONGODB_URI=mongodb://localhost:27117 REDIS_URL=redis://localhost:6479 \
    "$py" -m recipebox health 2>&1
echo "== schema and data, as the owner";   as owner setup; as owner load recipes.json
echo "== health, as the app";              as app health
echo "== the app at work";                 as app search --max-minutes 30 --vegetarian; as app rate dal 5; as app top
echo "== what the app may not do";         as app load recipes.json; as app setup
echo "== Redis: the app's user stays in its own keys"
rcli "$REDIS_APP_PASSWORD" recipebox SET other:key 1
rcli "$REDIS_APP_PASSWORD" recipebox FLUSHALL
rcli "$REDIS_APP_PASSWORD" recipebox KEYS '*'
echo "== wrong passwords and the default user"
# (sort: redis-cli writes the two lines to different outputs, which can arrive in either order)
rcli wrong-password recipebox PING | sort
rcli "" default PING | sort | head -n 1
msh "mongodb://recipebox_app:wrong-password@localhost:27017/recipebox?$tls" 'db.recipes.countDocuments()'
echo "== no TLS, no connection"
docker exec recipebox-redis redis-cli PING 2>&1
msh "mongodb://localhost:27017/?serverSelectionTimeoutMS=2000" 'db.runCommand({ ping: 1 })'
echo "== back up, as the backup user, and rehearse the restore"
export BACKUP_DIR=backups/session PYTHON="$py"
sh ops/backup.sh | sed 's/[0-9]\{8\}T[0-9]\{6\}Z/<time>/'
sh ops/restore-test.sh
echo "== the backup user can read but not write"
msh "mongodb://recipebox_backup:$RECIPEBOX_BACKUP_PASSWORD@localhost:27017/recipebox?$tls" \
    'db.recipes.insertOne({ _id: "x" })' | sed 's/ on recipebox to execute.*//'
echo "== a bad day: the owner deletes every recipe"
msh "mongodb://recipebox_owner:$RECIPEBOX_OWNER_PASSWORD@localhost:27017/recipebox?$tls" \
    'db.recipes.deleteMany({}).deletedCount'
as app search pasta
echo "== put the backup back"
sh ops/restore.sh "$(ls "$BACKUP_DIR"/*.archive.gz)" --replace-recipebox | sed 's/[0-9]\{8\}T[0-9]\{6\}Z/<time>/'
as app search pasta
rm -rf "$BACKUP_DIR"
```

`expected.txt`:

```text
== the app's settings, passwords hidden
mode:     production
mongodb:  mongodb://recipebox_app:***@localhost:27117/?tls=true&authSource=recipebox
redis:    rediss://recipebox:***@localhost:6479/0
database: recipebox
CA file:  certs/ca.pem
== production refuses unsafe settings
recipebox: unsafe or missing settings:
  - MONGODB_URI has no user name: production servers need authentication
  - MONGODB_URI doesn't turn on TLS (add tls=true)
  - REDIS_URL has no password: production servers need authentication
  - REDIS_URL must use rediss:// (Redis over TLS)
== schema and data, as the owner
collection, validator and indexes are in place
loaded 8 recipes
== health, as the app
mongodb: ok, signed in as recipebox_app
redis:   ok, signed in as recipebox, memory limit 64.00M, policy allkeys-lru
== the app at work
  15 min  pesto-pasta      Pesto pasta  (v)
  20 min  pancakes         Fluffy pancakes  (v)
  25 min  frittata         Leftovers frittata  (v)
  30 min  shakshuka        Shakshuka  (v)
(4 found)
rated dal: 5
 5.00  (2 votes)  Shakshuka
 4.67  (3 votes)  Fluffy pancakes
 4.50  (4 votes)  Red lentil dal
(from the database)
== what the app may not do
recipebox: MongoDB refused: this user may not run delete
recipebox: MongoDB refused: this user may not run listCollections
== Redis: the app's user stays in its own keys
NOPERM No permissions to access a key
NOPERM User recipebox has no permissions to run the 'flushall' command
NOPERM User recipebox has no permissions to run the 'keys' command
== wrong passwords and the default user
AUTH failed: WRONGPASS invalid username-password pair or user is disabled.
NOAUTH Authentication required.
AUTH failed: WRONGPASS invalid username-password pair or user is disabled.
MongoServerError: Authentication failed.
== no TLS, no connection
Error: Connection reset by peer
MongoServerSelectionError: connection <monitor> to 127.0.0.1:27017 closed
== back up, as the backup user, and rehearse the restore
backed up to backups/session/recipebox-<time>.archive.gz (1 kept)
restore test passed: 1 collection(s), 8 documents, indexes and validators all match
== the backup user can read but not write
MongoServerError: not authorized
== a bad day: the owner deletes every recipe
8
(0 found)
== put the backup back
restored recipebox from recipebox-<time>.archive.gz
  15 min  pesto-pasta      Pesto pasta  (v)
(1 found)
```

`check.sh`:

```bash
#!/bin/sh
# check.sh - run the tests and the scripted session against the locked-down servers.
#   sh ops/start.sh                          (once: starts them and writes the .env files)
#   PYTHON=.venv/bin/python sh check.sh
set -eu
cd "$(dirname "$0")"
py=${PYTHON:-python3}
if [ ! -f admin.env ]; then
    echo "no admin.env: run sh ops/start.sh first" >&2
    exit 1
fi
# The tests make and drop a database each, so they run as the administrator. The app never does.
if ! out=$(set -a; . ./admin.env; set +a; "$py" -m unittest -q 2>&1); then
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

Start the servers once, then check:

```text
$ PYTHON=.venv/bin/python sh check.sh
tests: Ran 15 tests in 0.385s, all passed
session: output matches
```
:::

> [!CHALLENGE]
> Ship it for real: put the recipe box's MongoDB and Redis on a managed service (most have a free tier), set `RECIPEBOX_ENV=production` and the settings from its dashboard, and run `python3 -m recipebox health`. Then point `backup.sh` at it, restore into a local container, and compare. Which of this module's steps did the service do for you, and which are still yours?

## Quick reference

| Task | How |
|---|---|
| settings | environment variables only; check them all before connecting |
| MongoDB TLS, server | `--tlsMode requireTLS --tlsCertificateKeyFile server.pem --tlsCAFile ca.pem` |
| MongoDB TLS, client | `?tls=true` and `tlsCAFile=...` |
| Redis TLS | `port 0`, `tls-port 6379`, `tls-cert-file`, `tls-key-file`; client `rediss://` and `ssl_ca_certs` |
| a MongoDB role | `db.createRole({ role, privileges: [{ resource: { db, collection }, actions }], roles: [] })` |
| a MongoDB user | `db.createUser({ user, pwd, roles })`, signing in with `authSource=<that db>` |
| built-in roles | `read`, `readWrite`, `dbOwner` (one database); `backup`, `restore`, `root` |
| a Redis user | `user NAME on #SHA256 ~keypattern -@all +cmd ...` in the ACL file |
| switch off anonymous Redis | `user default off` |
| see Redis refusals | `ACL LOG` |
| cap Redis memory | `maxmemory 64mb` and `maxmemory-policy allkeys-lru` (cache) or `noeviction` (work) |
| back up | `mongodump --db NAME --archive --gzip > file` |
| rehearse a restore | `mongorestore --archive --gzip --nsFrom 'db.*' --nsTo 'scratch.*' < file` |
| slow queries | `db.setProfilingLevel(0, { slowms: 100 })`; `"Slow query"` in the log |
| slow Redis commands | `SLOWLOG GET 10` |

## Self-check

1. Why does the app refuse to start in production without TLS, instead of warning and carrying on?

:::answer
A warning in a log nobody reads changes nothing, and the app would run for months sending passwords and data in clear. Refusing to start turns a silent risk into a failed deploy that someone has to fix before any data moves, and listing every problem at once means one fix, not five attempts.
:::

2. The app's MongoDB role allows `find`, `insert` and `update` on one collection. What's the benefit, if the app's code never deletes anything anyway?

:::answer
The role limits what the app's **credentials** can do, not what its code means to do. If there's a bug, an injection, or the password leaks, the damage stops at reading, adding and changing recipes: nobody can delete them, drop the database, read other databases, or create users with it.
:::

3. What does `user default off` protect against?

:::answer
The `default` user is who every connection is before it signs in. Out of the box it has no password and every permission, so anything that can reach the port can read, change or `FLUSHALL` everything. Switching it off means every connection must sign in as a named user, whose ACL then applies.
:::

4. Why is `allkeys-lru` right for the recipe box's Redis, but wrong for N8's alert queue?

:::answer
Everything in the recipe box's Redis is a cache that can be rebuilt from MongoDB, so evicting the least recently used entries under pressure costs a little speed and nothing else. N8's stream holds work that exists nowhere else: evicting it would silently lose alerts. Work belongs in a Redis with `noeviction` (writes fail loudly instead) and persistence on.
:::

5. Why restore every backup, every time?

:::answer
A backup can fail in ways that only show when you restore it: an empty or cut-off file, a missing collection, wrong permissions, a tool version that can't read it. A restore test turns "we have backups" from a hope into a fact, every night, while the last good backup is still there.
:::
