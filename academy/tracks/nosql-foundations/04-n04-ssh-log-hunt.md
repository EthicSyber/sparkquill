---
title: "N4: Hunting in an SSH log"
group: "Part 3: Hunting and safety"
summary: Load three days of SSH login events into MongoDB as JSON lines and write detections with the aggregation pipeline - failures by address, brute force in five-minute windows, a slow password spray, machine-speed timing with window functions, and the successful login that follows a run of failures - then make them fast and save one as a view.
labs: [linux-pipes-and-text]
---
## What you'll build

A server's SSH log is a record of everyone who tried to get in. You'll generate three days of it as JSON, load it into MongoDB, and write `hunt.js`, a set of detections that find:

- the addresses with the most failed logins
- **brute force**: hundreds of guesses in a few minutes
- a **password spray**: one guess at a time, many usernames, spread over days
- attempts at machine speed, from the time between them
- the finding that matters most: **a successful login right after a run of failures**

Each detection is one aggregation pipeline. The finished script prints:

```text
1. MOST FAILED LOGINS BY ADDRESS
  203.0.113.45     240  6 usernames
  198.51.100.7      88  16 usernames
  198.51.100.23     38  1 username
  192.0.2.11         3  1 username
2. BRUTE FORCE: 20+ FAILURES IN A 5-MINUTE WINDOW
  203.0.113.45    2026-03-02T02:10   33
  203.0.113.45    2026-03-02T02:15  146
  203.0.113.45    2026-03-02T02:20   61
  198.51.100.23   2026-03-03T01:05   20
3. PASSWORD SPRAY: 10+ USERNAMES, FEW TRIES EACH
  198.51.100.7    16 usernames  at most 8 tries each  over 47.8 h
4. MACHINE SPEED: MEDIAN GAP BETWEEN FAILURES UNDER 10 SECONDS
  203.0.113.45    median 2 s  over 240 failures
  198.51.100.23   median 7 s  over 38 failures
5. SUCCESS RIGHT AFTER 10+ FAILURES FROM THE SAME ADDRESS (10 MINUTES)
  2026-03-03T01:07:24  deploy  198.51.100.23  password  after 38 failures
```

## What you'll learn

- Generating repeatable test data, and importing **JSON lines** with `mongoimport`
- `$group` with thresholds in a following `$match`, as detection rules
- Counting distinct values with `$addToSet` and `$size`, and grouping twice
- Time windows with `$dateTrunc` and `binSize`
- Comparing each event with the one before it: `$setWindowFields` and `$shift`
- `$lookup` with its own pipeline to ask "what happened just before this event?"
- An index that makes those lookups fast, checked with `explain`, and a **view** that saves a detection

You'll need the setup from [N0](/tracks/nosql-foundations/n00-setup) and the pipeline skills from [N2](/tracks/nosql-foundations/n02-sales-report).

## Step 1: make the log

Real auth logs contain real addresses and usernames, so this module generates its own. Every address comes from the blocks reserved for documentation (RFC 5737: `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), so none belongs to anyone. The generator is a mongosh script; `--nodb` runs it without connecting to a server. Save it as `make_auth_log.js`:

```js
// make_auth_log.js: write auth.jsonl, three days of SSH login events for one server, with attacks mixed in.
// Every IP address is from the ranges reserved for documentation (RFC 5737), so none is real.
// The output is the same on every run.  Usage: mongosh --quiet --nodb make_auth_log.js
const fs = require("fs");

let seed = 2026;                               // a small seeded random generator (mulberry32),
function random() {                            // so every run makes exactly the same log
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
const int = (lo, hi) => lo + Math.floor(random() * (hi - lo + 1));
const pick = (list) => list[int(0, list.length - 1)];

const START = Date.UTC(2026, 2, 1);            // 1 March 2026, 00:00 UTC
const MIN = 60 * 1000, HOUR = 60 * MIN, DAY = 24 * HOUR;
const events = [];
const add = (ms, user, ip, result, method = "password") => events.push({ ts: ms, user, ip, result, method });

// Normal work: staff log in with keys from the office, on working days and hours.
const staff = { alice: "192.0.2.10", bob: "192.0.2.11", deploy: "192.0.2.20" };
for (let day = 0; day < 3; day++) {
  for (const [user, ip] of Object.entries(staff)) {
    for (let n = int(2, 4); n > 0; n--) {
      add(START + day * DAY + int(8, 17) * HOUR + int(0, 59) * MIN + int(0, 59) * 1000, user, ip, "success", "publickey");
    }
  }
  add(START + day * DAY + 9 * HOUR + int(0, 59) * MIN, "bob", "192.0.2.11", "failure");   // a mistyped password
}

// A brute-force burst: one address, common usernames, a guess every 1-3 seconds for about ten minutes.
let t = START + DAY + 2 * HOUR + 14 * MIN;
for (let n = 0; n < 240; n++) {
  add(t, pick(["root", "admin", "test", "ubuntu", "oracle", "pi"]), "203.0.113.45", "failure");
  t += int(1, 3) * 1000;
}

// A slow password spray: a different username every 20-45 minutes, for two days.
const names = ["admin", "backup", "git", "jenkins", "postgres", "support", "www-data", "ftp", "user",
               "guest", "mysql", "nagios", "tomcat", "minecraft", "steam", "vagrant"];
for (t = START + 3 * HOUR; t < START + 2 * DAY + 3 * HOUR; t += int(20, 45) * MIN) {
  add(t, pick(names), "198.51.100.7", "failure");
}

// The one that matters: failures against a real account, then a password login that works.
t = START + 2 * DAY + HOUR + 3 * MIN;
for (let n = 0; n < 38; n++) {
  add(t, "deploy", "198.51.100.23", "failure");
  t += int(4, 9) * 1000;
}
add(t + 6000, "deploy", "198.51.100.23", "success", "password");

events.sort((a, b) => a.ts - b.ts || a.ip.localeCompare(b.ip));
const lines = events.map((e) => JSON.stringify({ ts: { $date: new Date(e.ts).toISOString() }, user: e.user, ip: e.ip, result: e.result, method: e.method }));
fs.writeFileSync("auth.jsonl", lines.join("\n") + "\n");
console.log(`wrote auth.jsonl: ${events.length} events`);
```

```bash
cd /work/n4 && mongosh --quiet --nodb make_auth_log.js && head -3 auth.jsonl
```

```text
wrote auth.jsonl: 397 events
{"ts":{"$date":"2026-03-01T03:00:00.000Z"},"user":"git","ip":"198.51.100.7","result":"failure","method":"password"}
{"ts":{"$date":"2026-03-01T03:45:00.000Z"},"user":"mysql","ip":"198.51.100.7","result":"failure","method":"password"}
{"ts":{"$date":"2026-03-01T04:14:00.000Z"},"user":"git","ip":"198.51.100.7","result":"failure","method":"password"}
```

The random generator is seeded, so your `auth.jsonl` is identical to the one this page used and your answers will match. Each line is one JSON document. The timestamp is written as `{"$date": "..."}`, **Extended JSON**, so it's imported as a real date rather than as text.

## Step 2: load it

`mongoimport` reads one document per line by default. `--drop` replaces the collection, so you can re-run it:

```bash
cd /work/n4 && mongoimport --db hunt --collection logins --drop --file auth.jsonl
```

```text
connected to: mongodb://localhost/
dropping: `hunt.logins`
397 document(s) imported successfully. 0 document(s) failed to import.
```

From here on, the examples run in `mongosh hunt`. A first look:

```js
db.logins.findOne({}, { _id: 0 })
```

```text
{
  ts: ISODate('2026-03-01T03:00:00.000Z'),
  user: 'git',
  ip: '198.51.100.7',
  result: 'failure',
  method: 'password'
}
```

```js
db.logins.aggregate([
  { $group: { _id: { result: "$result", method: "$method" }, n: { $sum: 1 } } },
  { $sort: { n: -1 } }
])
```

```text
[
  { _id: { result: 'failure', method: 'password' }, n: 369 },
  { _id: { result: 'success', method: 'publickey' }, n: 27 },
  { _id: { result: 'success', method: 'password' }, n: 1 }
]
```

397 events: 369 failed password attempts, 27 key-based logins by staff, and one successful *password* login. That one should already look interesting.

> [!NOTE]
> The collection is called `logins`, not `auth`. In mongosh, `db.auth` is already taken: it's the method that logs you in, so `db.auth.find()` fails with "is not a function". The same goes for a collection called `hello` or `stats`. `db.getCollection("auth")` reaches a collection with an awkward name.

## Step 3: who fails the most?

Group the failures by address, count them, and collect the distinct usernames each address tried:

```js
db.logins.aggregate([
  { $match: { result: "failure" } },
  { $group: { _id: "$ip", failures: { $sum: 1 }, users: { $addToSet: "$user" } } },
  { $project: { failures: 1, usernames: { $size: "$users" } } },
  { $sort: { failures: -1, _id: 1 } }
])
```

```text
[
  { _id: '203.0.113.45', failures: 240, usernames: 6 },
  { _id: '198.51.100.7', failures: 88, usernames: 16 },
  { _id: '198.51.100.23', failures: 38, usernames: 1 },
  { _id: '192.0.2.11', failures: 3, usernames: 1 }
]
```

Four addresses, four different stories. `192.0.2.11` is Bob mistyping his password once a day. The others aren't staff. Counting alone doesn't say *how* each attacked; the next steps look at time.

## Step 4: bursts in time windows

Brute force is many guesses in a short time. `$dateTrunc` rounds each timestamp down to the start of its window; `binSize: 5` makes the windows five minutes long. Group by address **and** window, then keep the busy ones:

```js
db.logins.aggregate([
  { $match: { result: "failure" } },
  { $group: {
      _id: { ip: "$ip", window: { $dateTrunc: { date: "$ts", unit: "minute", binSize: 5 } } },
      n: { $sum: 1 }
  } },
  { $match: { n: { $gte: 20 } } },
  { $sort: { "_id.window": 1 } }
])
```

```text
[
  {
    _id: { ip: '203.0.113.45', window: ISODate('2026-03-02T02:10:00.000Z') },
    n: 33
  },
  {
    _id: { ip: '203.0.113.45', window: ISODate('2026-03-02T02:15:00.000Z') },
    n: 146
  },
  {
    _id: { ip: '203.0.113.45', window: ISODate('2026-03-02T02:20:00.000Z') },
    n: 61
  },
  {
    _id: {
      ip: '198.51.100.23',
      window: ISODate('2026-03-03T01:05:00.000Z')
    },
    n: 20
  }
]
```

`203.0.113.45` made 240 guesses in about twelve minutes. `198.51.100.23` also crossed the line, with 20 in one window: remember that address.

The threshold of 20 is a choice. Lower, and you catch slower attacks along with more innocent typos; higher, and quieter attackers slip under it. Real detection rules are tuned against real traffic.

## Step 5: the slow spray

`198.51.100.7` never shows up as a burst, but it failed 88 times against 16 usernames. Group **twice**: first by address and username (how many tries each user got), then by address (how many users, and the most tries any one got):

```js
db.logins.aggregate([
  { $match: { result: "failure" } },
  { $group: { _id: { ip: "$ip", user: "$user" }, tries: { $sum: 1 }, first: { $min: "$ts" }, last: { $max: "$ts" } } },
  { $group: {
      _id: "$_id.ip",
      users: { $sum: 1 },
      most_per_user: { $max: "$tries" },
      first: { $min: "$first" },
      last: { $max: "$last" }
  } },
  { $match: { users: { $gte: 10 }, most_per_user: { $lte: 10 } } },
  { $project: { users: 1, most_per_user: 1, hours: { $round: [{ $divide: [{ $subtract: ["$last", "$first"] }, 3600000] }, 1] } } }
])
```

```text
[ { _id: '198.51.100.7', users: 16, most_per_user: 8, hours: 47.8 } ]
```

Sixteen usernames, never more than eight tries each, over two days: a **password spray**. Trying a few common passwords against many accounts, slowly, stays under per-account lockouts and per-minute alarms. Subtracting two dates gives milliseconds, so dividing by 3,600,000 gives hours.

## Step 6: machine speed

People type a password every few seconds at best, and not for minutes on end. To measure the gap between one failure and the previous one from the same address, `$setWindowFields` looks at neighbouring documents: `partitionBy` keeps each address separate, `sortBy` orders them by time, and `$shift` with `by: -1` copies a field from the document before:

```js
db.logins.aggregate([
  { $match: { result: "failure", ip: "198.51.100.23" } },
  { $setWindowFields: {
      partitionBy: "$ip",
      sortBy: { ts: 1 },
      output: { prev: { $shift: { output: "$ts", by: -1 } } }
  } },
  { $project: { _id: 0, ts: 1, gap_s: { $divide: [{ $subtract: ["$ts", "$prev"] }, 1000] } } },
  { $limit: 4 }
])
```

```text
[
  { ts: ISODate('2026-03-03T01:03:00.000Z'), gap_s: null },
  { ts: ISODate('2026-03-03T01:03:05.000Z'), gap_s: 5 },
  { ts: ISODate('2026-03-03T01:03:10.000Z'), gap_s: 5 },
  { ts: ISODate('2026-03-03T01:03:16.000Z'), gap_s: 6 }
]
```

The first event has no previous one, so its `prev` is `null` and so is its gap. Summarise the gaps per address with `$median` (MongoDB 7.0 and later), which isn't thrown off by one long pause the way an average is:

```js
db.logins.aggregate([
  { $match: { result: "failure" } },
  { $setWindowFields: { partitionBy: "$ip", sortBy: { ts: 1 },
                        output: { prev: { $shift: { output: "$ts", by: -1 } } } } },
  { $match: { prev: { $ne: null } } },
  { $group: {
      _id: "$ip",
      gaps: { $sum: 1 },
      median_s: { $median: { input: { $divide: [{ $subtract: ["$ts", "$prev"] }, 1000] }, method: "approximate" } }
  } },
  { $sort: { median_s: 1 } }
])
```

```text
[
  { _id: '203.0.113.45', gaps: 239, median_s: 2 },
  { _id: '198.51.100.23', gaps: 37, median_s: 7 },
  { _id: '198.51.100.7', gaps: 87, median_s: 1980 },
  { _id: '192.0.2.11', gaps: 2, median_s: 85860 }
]
```

Two addresses guess every few seconds: scripts. The spray waits half an hour between guesses, and Bob's typos are a day apart.

## Step 7: the success after the failures

Failed logins are noise on any server with SSH open to the internet. A **successful** login from an address that has just been failing is an incident. For each success, count the failures from the same address in the 10 minutes before it. `$lookup` with a `pipeline` runs a small query per success, with `let` passing in that success's address and time (used inside as `$$ip` and `$$at`):

```js
db.logins.aggregate([
  { $match: { result: "success" } },
  { $lookup: {
      from: "logins",
      let: { ip: "$ip", at: "$ts" },
      pipeline: [
        { $match: { $expr: { $and: [
            { $eq: ["$ip", "$$ip"] },
            { $eq: ["$result", "failure"] },
            { $lt: ["$ts", "$$at"] },
            { $gte: ["$ts", { $dateSubtract: { startDate: "$$at", unit: "minute", amount: 10 } }] }
        ] } } },
        { $count: "n" }
      ],
      as: "before"
  } },
  { $set: { failures_before: { $ifNull: [{ $first: "$before.n" }, 0] } } },
  { $match: { failures_before: { $gte: 10 } } },
  { $project: { _id: 0, before: 0 } }
])
```

```text
[
  {
    ts: ISODate('2026-03-03T01:07:24.000Z'),
    user: 'deploy',
    ip: '198.51.100.23',
    result: 'success',
    method: 'password',
    failures_before: 38
  }
]
```

At 01:07 on 3 March, after 38 failed guesses at the `deploy` account's password, `198.51.100.23` logged in **with a password**, from an address that isn't the office, to an account that normally uses keys. That's the finding to act on: disable the account, look at what the session did, and find out how the password leaked. (And turn off password logins for SSH, so the next guesser can't succeed.)

## Step 8: make it fast, and save it

The lookup in Step 7 searches for failures by address and time, once for every success. With 397 events it's instant; with 397 million it would scan the collection once per success. An index on `{ ip: 1, ts: 1 }` lets each search jump straight to one address's events in time order:

```js
plan(db.logins.find({ ip: "198.51.100.23", ts: { $gte: ISODate("2026-03-03T00:57:00Z") } }))
```

```text
{
  stages: 'COLLSCAN',
  returned: 39,
  keysExamined: 0,
  docsExamined: 397
}
```

```js
db.logins.createIndex({ ip: 1, ts: 1 })
```

```text
ip_1_ts_1
```

```js
plan(db.logins.find({ ip: "198.51.100.23", ts: { $gte: ISODate("2026-03-03T00:57:00Z") } }))
```

```text
{
  stages: 'FETCH <- IXSCAN',
  returned: 39,
  keysExamined: 39,
  docsExamined: 39
}
```

From reading all 397 documents to reading exactly the 39 that match. (`plan` is the small helper from [indexes and explain](/nosql-reference/indexes-and-explain) that pulls the useful numbers out of `explain`.)

A **view** saves a pipeline under a name, so the detection can be queried like a collection, by a dashboard or by someone who doesn't know the pipeline:

```js
db.createView("failure_bursts", "logins", [
  { $match: { result: "failure" } },
  { $group: { _id: { ip: "$ip", window: { $dateTrunc: { date: "$ts", unit: "minute", binSize: 5 } } }, n: { $sum: 1 } } },
  { $match: { n: { $gte: 20 } } },
  { $project: { _id: 0, ip: "$_id.ip", window: "$_id.window", n: 1 } }
])
```

```text
{ ok: 1 }
```

```js
db.failure_bursts.find({ ip: "203.0.113.45" }).sort({ window: 1 })
```

```text
[
  {
    n: 33,
    ip: '203.0.113.45',
    window: ISODate('2026-03-02T02:10:00.000Z')
  },
  {
    n: 146,
    ip: '203.0.113.45',
    window: ISODate('2026-03-02T02:15:00.000Z')
  },
  {
    n: 61,
    ip: '203.0.113.45',
    window: ISODate('2026-03-02T02:20:00.000Z')
  }
]
```

A view stores no data: it runs its pipeline each time it's read, so it always reflects the latest events.

## Practice

**1.** Which usernames did the brute-force address `203.0.113.45` try, and how often each?

:::solution
```js
db.logins.aggregate([
  { $match: { ip: "203.0.113.45" } },
  { $sortByCount: "$user" }
])
```

```text
[
  { _id: 'test', count: 50 },
  { _id: 'pi', count: 46 },
  { _id: 'admin', count: 41 },
  { _id: 'root', count: 37 },
  { _id: 'ubuntu', count: 37 },
  { _id: 'oracle', count: 29 }
]
```
:::

**2.** How many failed logins were there per hour of the day (0 to 23), across all three days? Which hours are busiest?

:::hint
`$hour` gives the hour of a date, in UTC.
:::

:::solution
```js
db.logins.aggregate([
  { $match: { result: "failure" } },
  { $group: { _id: { $hour: "$ts" }, failures: { $sum: 1 } } },
  { $sort: { failures: -1 } },
  { $limit: 3 }
])
```

```text
[
  { _id: 2, failures: 243 },
  { _id: 1, failures: 41 },
  { _id: 9, failures: 7 }
]
```

The brute force dominates 02:00 and the attack on `deploy` 01:00, which is a reminder that busy hours say more about attackers' schedules than about your users.
:::

**3.** Did any address that failed also succeed *at any time*, not just within 10 minutes? List address, failures and successes.

:::hint
Group by address, counting failures and successes separately with `$cond` inside `$sum`.
:::

:::solution
```js
db.logins.aggregate([
  { $group: {
      _id: "$ip",
      failures: { $sum: { $cond: [{ $eq: ["$result", "failure"] }, 1, 0] } },
      successes: { $sum: { $cond: [{ $eq: ["$result", "success"] }, 1, 0] } }
  } },
  { $match: { failures: { $gt: 0 }, successes: { $gt: 0 } } },
  { $sort: { _id: 1 } }
])
```

```text
[
  { _id: '192.0.2.11', failures: 3, successes: 7 },
  { _id: '198.51.100.23', failures: 38, successes: 1 }
]
```

Bob's address is there too: his typos were followed by his normal key logins. The 10-minute window and the 10-failure threshold in Step 7 are what separate an attack from a user who mistyped once.
:::

## Project solution

> [!PROJECT]
> Put the generator and the five detections together: `make_auth_log.js`, and `hunt.js`, which prints each detection's findings as aligned text under a numbered heading. Save a checked run as `expected.txt`, and write `check.sh` to regenerate the log, re-import it, create the index, and compare.

:::hint
Keep `{ $match: { result: "failure" } }` in a variable; four of the five pipelines start with it. Sort every result list so the output is the same on every run.
:::

:::solution Project solution
`hunt.js`:

```js
// hunt.js: detections over the SSH log. Run: mongosh --quiet hunt hunt.js
const failures = { $match: { result: "failure" } };
const row = (cols) => console.log("  " + cols.join("  "));

console.log("1. MOST FAILED LOGINS BY ADDRESS");
db.logins.aggregate([
  failures,
  { $group: { _id: "$ip", failures: { $sum: 1 }, users: { $addToSet: "$user" } } },
  { $sort: { failures: -1, _id: 1 } }
]).forEach((r) => row([r._id.padEnd(14), String(r.failures).padStart(4), `${r.users.length} username${r.users.length === 1 ? "" : "s"}`]));

console.log("2. BRUTE FORCE: 20+ FAILURES IN A 5-MINUTE WINDOW");
db.logins.aggregate([
  failures,
  { $group: { _id: { ip: "$ip", window: { $dateTrunc: { date: "$ts", unit: "minute", binSize: 5 } } }, n: { $sum: 1 } } },
  { $match: { n: { $gte: 20 } } },
  { $sort: { "_id.window": 1 } }
]).forEach((r) => row([r._id.ip.padEnd(14), r._id.window.toISOString().slice(0, 16), String(r.n).padStart(3)]));

console.log("3. PASSWORD SPRAY: 10+ USERNAMES, FEW TRIES EACH");
db.logins.aggregate([
  failures,
  { $group: { _id: { ip: "$ip", user: "$user" }, tries: { $sum: 1 }, first: { $min: "$ts" }, last: { $max: "$ts" } } },
  { $group: { _id: "$_id.ip", users: { $sum: 1 }, most_per_user: { $max: "$tries" },
              first: { $min: "$first" }, last: { $max: "$last" } } },
  { $match: { users: { $gte: 10 }, most_per_user: { $lte: 10 } } },
  { $project: { users: 1, most_per_user: 1, hours: { $round: [{ $divide: [{ $subtract: ["$last", "$first"] }, 3600000] }, 1] } } }
]).forEach((r) => row([r._id.padEnd(14), `${r.users} usernames`, `at most ${r.most_per_user} tries each`, `over ${r.hours} h`]));

console.log("4. MACHINE SPEED: MEDIAN GAP BETWEEN FAILURES UNDER 10 SECONDS");
db.logins.aggregate([
  failures,
  { $setWindowFields: { partitionBy: "$ip", sortBy: { ts: 1 },
                        output: { prev: { $shift: { output: "$ts", by: -1 } } } } },
  { $match: { prev: { $ne: null } } },
  { $group: { _id: "$ip", gaps: { $sum: 1 },
              median_s: { $median: { input: { $divide: [{ $subtract: ["$ts", "$prev"] }, 1000] }, method: "approximate" } } } },
  { $match: { median_s: { $lt: 10 } } },
  { $sort: { median_s: 1 } }
]).forEach((r) => row([r._id.padEnd(14), `median ${r.median_s} s`, `over ${r.gaps + 1} failures`]));

console.log("5. SUCCESS RIGHT AFTER 10+ FAILURES FROM THE SAME ADDRESS (10 MINUTES)");
db.logins.aggregate([
  { $match: { result: "success" } },
  { $lookup: {
      from: "logins",
      let: { ip: "$ip", at: "$ts" },
      pipeline: [
        { $match: { $expr: { $and: [
            { $eq: ["$ip", "$$ip"] },
            { $eq: ["$result", "failure"] },
            { $lt: ["$ts", "$$at"] },
            { $gte: ["$ts", { $dateSubtract: { startDate: "$$at", unit: "minute", amount: 10 } }] }
        ] } } },
        { $count: "n" }
      ],
      as: "before"
  } },
  { $set: { failures_before: { $ifNull: [{ $first: "$before.n" }, 0] } } },
  { $match: { failures_before: { $gte: 10 } } }
]).forEach((r) => row([r.ts.toISOString().slice(0, 19), r.user, r.ip, r.method, `after ${r.failures_before} failures`]));
```

`check.sh`:

```bash
#!/bin/sh
# check.sh: regenerate the log, reload it and compare the hunt with expected.txt
set -e
cd "$(dirname "$0")"
mongosh --quiet --nodb make_auth_log.js
mongoimport --quiet --db hunt --collection logins --drop --file auth.jsonl
mongosh --quiet hunt --eval 'db.logins.createIndex({ ip: 1, ts: 1 })' > /dev/null
mongosh --quiet hunt hunt.js > actual.txt
diff -u expected.txt actual.txt
echo "all answers match"
```

```bash
cd /work/n4 && sh check.sh
```

```text
wrote auth.jsonl: 397 events
all answers match
```
:::

> [!CHALLENGE]
> Add a sixth detection: an address that tried **both** a burst and a spray-like spread of usernames (more than 5 usernames within any one 5-minute window). Which addresses does it find, and is it a better or worse signal than detections 2 and 3?

## Quick reference

| Task | Pipeline |
|---|---|
| import JSON lines | `mongoimport --db d --collection c --drop --file f.jsonl` |
| count and threshold | `$group` then `$match: { n: { $gte: 20 } }` |
| distinct values per group | `$addToSet` then `$size` |
| time windows | `$dateTrunc: { date: "$ts", unit: "minute", binSize: 5 }` |
| previous event's value | `$setWindowFields` with `$shift: { output: "$ts", by: -1 }` |
| median | `$median: { input: ..., method: "approximate" }` |
| "what happened before this?" | `$lookup` with `let` and a `pipeline` |
| save a detection | `db.createView(name, source, pipeline)` |

## Self-check

1. Why did the password spray never show up as a burst?

:::answer
It made one guess every 20 to 45 minutes, so no 5-minute window ever had more than one failure from it. Only grouping over the whole period, by distinct usernames, reveals it.
:::

2. Why use `$median` rather than `$avg` for the gap between attempts?

:::answer
One long pause (an attacker's script restarting, say) would drag an average up a lot, while the median, the middle gap, still reflects the typical speed.
:::

3. What makes the login at 01:07 on 3 March more serious than 240 failed guesses?

:::answer
It succeeded. Failures mean someone tried; a success right after 38 failures means they probably got in, with a password, to a real account that normally logs in with a key.
:::

4. What does the `{ ip: 1, ts: 1 }` index change about the Step 7 pipeline?

:::answer
Each lookup can jump straight to one address's events in time order instead of scanning every event, so the work grows with the number of matches rather than the size of the collection.
:::
