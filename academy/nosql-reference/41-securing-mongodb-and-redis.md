---
title: Securing MongoDB and Redis
group: Safety
summary: Why exposed databases get wiped or ransomed, binding to localhost, turning on authentication, least-privilege users and roles in MongoDB, Redis ACLs, TLS, dangerous commands, backups, and a checklist.
---
Every week, scanners find MongoDB and Redis servers on the internet with no password, copy or delete the data, and leave a ransom note. Tens of thousands of databases have been hit this way. Almost every case comes down to the same two settings: the server listened on a public address, and it didn't ask for a password.

A fresh local install of either server trusts anyone who can reach its port. That's convenient on your own laptop and dangerous anywhere else.

## 1. Listen only where you need to

| Server | Setting | Safe value |
|---|---|---|
| MongoDB | `net.bindIp` in `mongod.conf` | `127.0.0.1` (the default for packaged installs), or the private address the app servers use |
| Redis | `bind` in `redis.conf` | `127.0.0.1 -::1` (the default) |
| Docker | `-p` when starting the container | `-p 127.0.0.1:27017:27017`, never `-p 27017:27017` on a server |

Then a firewall (a cloud security group, `ufw`) allows the port only from the application servers. The database port should never be open to the whole internet.

> [!WARNING]
> Docker's port publishing writes its own firewall rules, which can bypass `ufw` on Linux. A container started with `-p 6379:6379` on a cloud server is reachable from the internet even if `ufw` says the port is closed. Publish to `127.0.0.1`, or don't publish the port at all and put the app on the same Docker network.

## 2. Turn on authentication

**MongoDB:** create an administrator, then turn on access control (`security.authorization: enabled` in `mongod.conf`, or `--auth`), and restart. From then on every client must log in. The official Docker image does this for you when you set `MONGO_INITDB_ROOT_USERNAME` and `MONGO_INITDB_ROOT_PASSWORD`.

**Redis:** Redis 6 and later have users with **ACLs**. At minimum, set a strong password on the default user (`requirepass`), and better, give each application its own user.

Keep passwords out of code: read them from environment variables or a secrets manager, and use long random values (`openssl rand -base64 32`).

## 3. Least privilege: one user per application

The application should connect as a user that can do only what it needs: read and write its own database, not drop databases or create users.

```js
db.getSiblingDB("shop").createUser({
  user: "shop_app",
  pwd: "use-a-long-random-password-here",
  roles: [{ role: "readWrite", db: "shop" }]
});
db.getSiblingDB("shop").createUser({
  user: "shop_reports",
  pwd: "another-long-random-password",
  roles: [{ role: "read", db: "shop" }]
});
db.getSiblingDB("shop").getUsers().users.map((u) => ({ user: u.user, roles: u.roles.map((r) => r.role) }))
```

```text
[
  { user: 'shop_app', roles: [ 'readWrite' ] },
  { user: 'shop_reports', roles: [ 'read' ] }
]
```

| MongoDB role | Allows |
|---|---|
| `read` | read every collection in one database |
| `readWrite` | read and write, create indexes |
| `dbAdmin` | indexes, stats, validation (not data) |
| `userAdmin` | manage users in one database |
| `root` | everything, everywhere: for people, never for apps |

Custom roles (`db.createRole`) can narrow it further, down to particular actions on particular collections.

In Redis, an ACL user gets a password, a set of allowed commands and a set of allowed keys:

```text
> ACL SETUSER cache_app on >cache-app-long-random-password ~cache:* +get +set +del +expire +ttl
OK
> AUTH cache_app cache-app-long-random-password
OK
> SET cache:product:1 "{...}" EX 60
OK
> GET cache:product:1
"{...}"
> SET session:9f2c "user:42"
(error) NOPERM No permissions to access a key
> FLUSHALL
(error) NOPERM User cache_app has no permissions to run the 'flushall' command
```

Logged in as `cache_app`, the client could use `cache:` keys, but writing a `session:` key and running `FLUSHALL` were refused: `~cache:*` limits keys and `+get +set ...` limits commands. (`ACL LIST` shows every user and its rules; `ACL LOG` records refused attempts, which is worth monitoring.)

## 4. Encrypt connections

Inside one machine or a private network that you control, plain connections are common. Anywhere traffic crosses a network you don't fully control, use **TLS**: `net.tls` settings in MongoDB, `tls-port` and certificate settings in Redis, and `tls=true` / `rediss://` URLs in the client. Hosted services (MongoDB Atlas, cloud Redis) require it.

## 5. Dangerous commands

| Server | Command | Risk |
|---|---|---|
| Redis | `FLUSHALL`, `FLUSHDB` | delete everything instantly |
| Redis | `CONFIG SET` | change settings, including where Redis writes files: a classic route from an open Redis to taking over the machine |
| Redis | `KEYS *`, `DEBUG` | block or crash a busy server |
| MongoDB | `dropDatabase`, `db.collection.drop()` | delete everything in one call |
| MongoDB | server-side JavaScript (`$where`, `$function`) | code from requests running in the database |

With ACLs, simply don't grant these to application users (`-@dangerous` removes a whole category in Redis). Redis's `protected-mode` (on by default) also refuses connections from other machines when no password is set.

## 6. Backups you have tested

A backup you've never restored is a hope, not a backup. `mongodump` / `mongorestore` (or filesystem snapshots, or Atlas backups) for MongoDB; RDB snapshot files for Redis data you can't rebuild. Keep copies somewhere the database server can't delete, and restore one into a scratch server every so often to prove it works.

## Checklist

- [ ] The server listens only on localhost or a private network; the firewall allows only app servers.
- [ ] Docker ports are published to `127.0.0.1` or not at all.
- [ ] Authentication is on; there's no user without a password.
- [ ] Each application has its own least-privilege user; nobody's app uses `root`.
- [ ] Passwords are long, random and outside the code.
- [ ] TLS on any connection that crosses a network you don't control.
- [ ] Dangerous commands aren't available to application users.
- [ ] Backups run automatically, are stored elsewhere, and have been restored at least once.
- [ ] Versions are current: security fixes arrive in patch releases.
