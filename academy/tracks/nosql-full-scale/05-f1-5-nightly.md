---
title: "F1.5: What the night does"
group: "Level 1: Solid (blazebook)"
summary: Find out how long each step takes with numbers that can be added up, compare every copy with its source while people work, and take away the right to change the past.
decks: [nosql]
labs: [bash-basics, linux-scheduled-tasks]
tags: [nosql, mongodb, python]
---
## What you'll build

After a year of runs, the interesting question is: **where do we lose time?** Every step knows when it was done, so the answer is in the data already.

```text
$ python -m blazebook nightly | tail -4
counted 2026-11-21
counted 2026-11-22
counted 2026-11-23
all copies are right
$ python -m blazebook report phishing 365
step         done  skipped  half within  9 of 10 within
s0          2,296        0        7 min          29 min
s1          2,296        0        7 min          29 min
s2          2,296        0        7 min          29 min
s3          2,296        0        7 min          29 min
s4          2,296        0        7 min          29 min
s5          2,296        0        7 min          29 min
```

(These are 3,000 made-up runs. All their steps are made the same way, so all rows look alike. In real life, one of them stands out.)

And when a copy doesn't agree with what it was copied from, the night says so:

```text
$ python -m blazebook nightly
R-000007: says 2 lines, the log has 1
```

## What you'll learn

- Numbers that can be added up, and one that can't: the median
- Counting each day once, even if the night runs twice
- Checking copies while people go on working
- Rights: the program itself can't change the past
- Shipping it, with the same tests on GitHub

## Step 1: how long did a step take?

A step has the time when it was done, but not when it was begun. Take the time since the step before it, or since the start for the first one. People tick in any order, so sort by time first:

```python
# For each step: how long after the one before it (or after the start) was it done?
STEP_TIMES = [
    {"$set": {"steps": {"$sortArray": {"input": "$steps", "sortBy": {"at": 1}}}}},
    {"$set": {"before": {"$concatArrays": [["$started"], "$steps.at"]}}},
    {"$unwind": {"path": "$steps", "includeArrayIndex": "i"}},
    {
        "$project": {
            "book": 1,
            "step": "$steps.id",
            "state": "$steps.state",
            "seconds": {
                "$dateDiff": {
                    "startDate": {"$arrayElemAt": ["$before", {"$toInt": "$i"}]},
                    "endDate": "$steps.at",
                    "unit": "second",
                }
            },
        }
    },
]
```

`$concatArrays` makes a second list that's shifted by one: the start, then the time of each step. Step number `i` was done at `steps[i].at`, and the one before it at `before[i]`.

## Break it: the average of medians

An average is a bad answer here. One run that lay around over the weekend adds two days to it. Take the **median**: half of all runs were faster, half were slower.

You don't want to read all runs each time somebody opens the report. So each night you'd store the median of the day, and the report takes the average of those. It sounds reasonable:

```text
$ python -m lab.medians
counting takes 9 ms a day

the median of all runs               5.6 min      529 ms
the average of the days' medians    10.6 min      582 ms
from the buckets                     5.1 min       21 ms

100,000 runs have become 2,736 small documents, 1.4 MB
```

The second number is about twice the first. On the 12th of every month there's a wave of mails, with thousands of runs that go fast. That day counts exactly as much as a quiet day with two hundred slow ones. **Medians can't be added up**, and neither can they be averaged. The same goes for "95 percent were faster than", which you'll see on nearly every dashboard.

## Step 2: numbers that can be added up

Counts can be added. So don't store the median. Store **how many** took one to two minutes, how many two to three, and so on. Those are buckets, and the median can be read from them later, for any stretch of days.

How wide is a bucket? Between 10 seconds and 15 there's a difference, between 3 hours and 3 hours and 5 seconds there isn't. So each one is about 1.4 times as wide as the one before:

```python
# Seconds go into buckets that grow by half a power of two each, so a bucket is never off by more than a fifth.
BUCKET = {"$toInt": {"$floor": {"$multiply": [2, {"$log": [{"$add": ["$seconds", 1]}, 2]}]}}}


def middle(bucket: int) -> float:
    return 2 ** ((bucket + 0.5) / 2) - 1
```

The third line of the measurement above comes from these buckets. It's a bit off, as each value is known only to about a fifth. For "which step is slow?" that's plenty. And it's many times faster, because it reads about a thousand tiny documents in place of 100,000 runs.

> [!NOTE]
> Prometheus and other monitoring programs do the same, and call it a histogram. MongoDB's own `$median` and `$percentile` need all the values at once, so they're right for one day and useless for adding up days.

## Step 3: each day once

```python
def count_day(db: Database, day: date) -> None:
    """Sum up the runs that were closed on this day. Running it again gives the same result."""
    key = {"day": datetime.combine(day, time(), UTC), "book": "$book", "step": "$step", "state": "$state"}
    db.runs.aggregate(
        [
            {"$match": {"state": "closed", "closed": edges(day)}},
            *STEP_TIMES,
            {"$group": {"_id": key | {"bucket": BUCKET}, "n": {"$sum": 1}}},
            {"$sort": {"_id.bucket": 1}},
            {
                "$group": {
                    "_id": {name: f"$_id.{name}" for name in key},
                    "buckets": {"$push": {"bucket": "$_id.bucket", "n": "$n"}},
                }
            },
            {"$merge": {"into": "days", "whenMatched": "replace"}},
        ]
    )
    db.counted.replace_one({"_id": key["day"]}, {"at": datetime.now(UTC)}, upsert=True)
```

`$merge` writes the result into the collection `days`. The key is made of the day, the book, the step and its state, and `whenMatched: "replace"` puts the new number in place of the old one. Run it twice, and you get the same. If it **added** to the old number, a night that starts twice would count everything twice.

Which day does a run belong to? Take the day it was **closed**. After that, nothing can change it, so a day that's over is finished for good. With the day it was started, last Monday's numbers would still move on Friday.

And if the night didn't run, because the server was down? Then nobody should have to remember that. It works out by itself which days are missing:

```python
def missing_days(db: Database, today: date) -> list[date]:
    """Every day before today with closed runs that hasn't been counted."""
    day = {"$dateTrunc": {"date": "$closed", "unit": "day"}}
    before = {"$match": {"state": "closed", "closed": {"$lt": datetime.combine(today, time(), UTC)}}}
    there = [row["_id"] for row in db.runs.aggregate([before, {"$group": {"_id": day}}, {"$sort": {"_id": 1}}])]
    done = set(db.counted.distinct("_id"))
    return [at.date() for at in there if at not in done]
```

## Step 4: is every copy right?

You've made copies on purpose: the last five lines, the people, the words, the count of lines. Transactions keep them right, as long as everybody uses this program. Then somebody repairs something by hand at night. So compare them:

```python
def check(db: Database) -> list[str]:
    """Compare every copy with its source. All of it as of one moment, while people go on working."""
    wrong = []
    with db.client.start_session(snapshot=True) as session:
        books = {(book["book"], book["version"]) for book in db.books.find({}, session=session)}
        per_run = {"_id": "$run", "n": {"$sum": 1}, "last": {"$max": "$n"}, "who": {"$addToSet": "$who"}}
        logs = {row["_id"]: row for row in db.log.aggregate([{"$group": per_run}], session=session)}
        for run in db.runs.find({}, session=session):
            name, log = run["_id"], logs.pop(run["_id"], {"n": 0, "last": 0, "who": []})
            if not run["lines"] == log["n"] == log["last"]:
                wrong.append(f"{name}: says {run['lines']} lines, the log has {log['n']}")
            tail = db.log.find({"run": name}, {"_id": 0, "run": 0, "key": 0}, session=session).sort("n", -1)
            if run["latest"] != tail.limit(SHOWN).to_list()[::-1]:
                wrong.append(f"{name}: the last lines aren't those of the log")
            if set(run["people"]) != set(log["who"]):
                wrong.append(f"{name}: the people aren't those of the log")
            if run["words"] != words_of(f"{name} {run['title']}"):
                wrong.append(f"{name}: the words aren't those of the title")
            if (run["book"], run["version"]) not in books:
                wrong.append(f"{name}: there's no version {run['version']} of {run['book']}")
        wrong += [f"{name}: there are lines, and no run" for name in sorted(logs)]
    return wrong
```

`snapshot=True` is what makes this possible during the day. All questions in this session see the database **as of one moment**. Without it, somebody writes a line between the first question and the second, the two don't agree, and you get a false alarm. After three false alarms, nobody reads the message any more. The test lets four people write while it checks thirty times, and doesn't accept a single one.

A snapshot goes back at most five minutes (`minSnapshotHistoryWindowInSeconds`), so the check has to be done by then. If it takes longer one day, check a part of the runs each night.

It only reports. It doesn't repair, because it can't know who's right. If the log has fewer lines than the run says, the "repair" could wipe out the only trace that something was deleted.

## Step 5: nobody changes the past

A log is worth something if nobody can change it afterwards. The program never does. But what about a mistake in next month's version, or somebody who gets hold of its password? Take the right away:

```python
# What the program may do while people use it. Books and lines are written once: nobody may change or remove them.
READ, ADD, CHANGE = ["find"], ["find", "insert"], ["find", "insert", "update"]
APP = {"books": ADD, "log": ADD, "runs": CHANGE, "shelf": CHANGE, "counters": CHANGE, "days": READ, "counted": READ}
```

`deploy` turns this into a role, and the user of the program gets this role and nothing else:

```python
rights = [{"resource": {"db": db.name, "collection": name}, "actions": may} for name, may in APP.items()]
known = db.command("rolesInfo", "app")["roles"]
db.command("updateRole" if known else "createRole", "app", privileges=rights, roles=[])
```

The program can add lines, and it can't change or delete one. `deploy` and `nightly` need more rights, so they run with a different user, from a place that isn't open to the web. The test tries everything that's forbidden:

```python
for forbidden in (
    lambda: app.log.update_one({}, {"$set": {"text": "nothing happened"}}),
    lambda: app.log.delete_many({}),
    lambda: app.books.update_one({}, {"$set": {"title": "x"}}),
    lambda: app.runs.drop(),
):
    with self.assertRaises(OperationFailure) as caught:
        forbidden()
    self.assertEqual(caught.exception.code, 13)
```

Rights only count if the server asks who you are. That's new in `compose.yml`: a user with a password, and the key file that MongoDB wants from every member of a replica set.

> [!WARNING]
> The password in `compose.yml` is for your own computer. For a real server, take a long one from a place for secrets, turn on TLS, and make the user for the program yourself, with the role `app`. [Ship it](/tracks/nosql-foundations/n09-ship-it) shows all of that, and how to test a backup.

## Step 6: every night, and on GitHub

`nightly` ends with 1 if something is wrong. So any timer that tells you about failed jobs will do, for example a systemd timer or a line for cron:

```text
10 1 * * *  cd /srv/blazebook && .venv/bin/python -m blazebook nightly
```

And the tests run with each push, against a real MongoDB from the same `compose.yml`:

```yaml
name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: "3.14" }
      - run: pip install -r requirements.txt
      - run: docker compose up -d --wait
      - run: python -m unittest
```

```text
$ python -m unittest 2>&1 | tail -3
Ran 35 tests in 10.633s

OK
```

## Practice

**1.** Your boss wants the **average** time as well. What do you add to `days`?

:::answer
The sum of the seconds. The number of runs is there already, in the buckets. Sums and counts can be added up over any days, and the average is one divided by the other. Storing the average of each day would be the same mistake as with the medians.
:::

**2.** A run is closed at 23:59:59 on one computer whose clock runs 5 minutes behind. The night of that day has been counted already. What happens?

:::answer
The run is missing in the numbers, for good, because its day counts as done. Two cures: let the night begin only at 1 o'clock, or let the **database** say what time it is, with `$$NOW` in a pipeline update. The second is better, since it doesn't trust anybody's clock but one.
:::

**3.** Which of these can be added up over days: the number of runs, the number of **different people** who helped, the slowest run, the share of skipped steps?

:::answer
The number of runs: yes. The slowest run: yes, the slowest of all days is the largest of the daily ones. The share: not by itself, but store the two counts it's made of, and add those. Different people: no. If Ben helped on Monday and on Tuesday, he'd count twice. You need the names, or a **HyperLogLog**, which you'll meet in F2.3.
:::

## The files

The server now asks for a password, and that only works from the beginning. So clear the database one last time: `docker compose down -v`, `docker compose up -d --wait`, `python -m blazebook deploy`.

:::solution compose.yml
```yaml
services:
  mongo:
    image: mongo:8
    environment: { MONGO_INITDB_ROOT_USERNAME: root, MONGO_INITDB_ROOT_PASSWORD: dev }
    # The servers of a replica set show each other a key. Ours is alone, but MongoDB asks for one all the same.
    entrypoint:
      - bash
      - -c
      - |
        [ -f /data/db/key ] || openssl rand -base64 300 > /data/db/key
        chown mongodb /data/db/key; chmod 400 /data/db/key
        exec docker-entrypoint.sh mongod --replSet rs0 --bind_ip_all --keyFile /data/db/key \
          --setParameter enableTestCommands=1 --setParameter transactionLifetimeLimitSeconds=5
    ports: ["127.0.0.1:27031:27017"]
    volumes: ["data:/data/db"]
    healthcheck:
      test: |
        mongosh --quiet -u root -p dev --eval '
          try { rs.status().ok } catch (e) { rs.initiate({ _id: "rs0", members: [{ _id: 0, host: "localhost:27017" }] }) }
          quit(db.hello().isWritablePrimary ? 0 : 1)'
      interval: 2s
      retries: 60
volumes:
  data:
```
:::

:::solution blazebook/__main__.py
```python
"""python -m blazebook COMMAND

deploy                      bring the database into shape
shelf                       all books
edit BOOK                   print a book, ready to be changed
publish FILE                publish a changed book as the next version
changes BOOK OLD NEW        what's different between two versions
start BOOK TITLE            start a run
board                       all open runs
find [book=B] [who=W] [text=T] [after_page=P]   runs, newest first
show RUN                    one run and its steps
tick RUN STEP [ANSWER]      a step is done
skip RUN STEP WHY           a step isn't needed
close RUN                   everything's done
retire BOOK                 no new runs from this book
write RUN TEXT              add a line to the log
log RUN                     read the log
report BOOK [DAYS]          how long each step takes
nightly                     count the days that are over, and check all copies
"""

import json
import os
import sys
from datetime import timedelta
from pathlib import Path

from . import books, nightly, runs
from .db import connect, deploy, now
from .view import View, token

MARK = {"open": " ", "done": "x", "skipped": "-"}


def read(file: str) -> dict:
    try:
        return json.loads(Path(file).read_text())
    except (OSError, ValueError) as error:
        raise books.Refused(f"{file} can't be read: {error}") from None


def print_run(run: dict) -> None:
    print(f"{run['_id']}  {run['title']}  ({run['state']}, {run['book']} version {run['version']})")
    for step in run["steps"]:
        by = f"  ({step['by']}{': ' + step['answer'] if 'answer' in step else ''})" if "by" in step else ""
        print(f"  [{MARK[step['state']]}] {step['id']:<7} {step['title']}{by}")


def print_list(found: list[dict]) -> None:
    for run in found:
        last = run["last"]
        print(f"{run['_id']}  {run['done']}/{run['of']}  {run['title']:<28}  {last['who']}: {last['text']}")


ABOUT_A_RUN = {"show", "tick", "skip", "close", "write", "log"}
PAGE = 20


def main(command: str = "", *args: str) -> None:
    db, who = connect(), os.environ.get("USER_NAME", "hana")
    teams = os.environ.get("USER_TEAMS", "soc").split(",")
    view = View(db, teams)
    if command in ABOUT_A_RUN and args:
        view.show(args[0])  # refuses if it's none of your business
    match command, *args:
        case ["deploy"]:
            deploy(db)
            print(f"ready, {len(books.shelf(db))} books")
        case ["shelf"]:
            for book in books.shelf(db):
                print(f"{book['_id']:<12} version {book['version']}  {book['title']}")
        case ["edit", book]:
            found = books.newest(db, book)
            draft = {key: found[key] for key in ("book", "version", "title", "steps")}
            print(json.dumps(draft, indent=2, ensure_ascii=False))
        case ["publish", file]:
            draft = read(file)
            print(f"{draft['book']} is now at version {books.publish(db, draft, who, now())}")
        case ["changes", book, old, new]:
            print("\n".join(books.changes(books.one(db, book, int(old)), books.one(db, book, int(new)))))
        case ["start", book, title]:
            print(runs.start(db, book, title, who, teams[0]))
        case ["board"]:
            print_list(view.board().to_list())
        case ["find", *what] if all(word.split("=")[0] in ("book", "who", "text", "after_page") for word in what):
            found = view.search(**dict(word.split("=", 1) for word in what), limit=PAGE).to_list()
            print_list(found)
            if len(found) == PAGE:
                print(f"more: after_page={token(found[-1])}")
        case ["show", run]:
            print_run(view.show(run))
        case ["tick", run, step, *answer]:
            runs.tick(db, run, step, who, " ".join(answer))
        case ["skip", run, step, why]:
            runs.skip(db, run, step, who, why)
        case ["close", run]:
            runs.close(db, run, who)
        case ["retire", book]:
            runs.retire(db, book)
        case ["write", run, text]:
            runs.write(db, run, who, text)
        case ["log", run]:
            for line in view.log(run):
                print(f"{line['n']:>4}  {line['who']:<6}  {line['text']}")
        case ["report", book, *days]:
            since = now().date() - timedelta(days=int(days[0]) if days else 90)
            print(f"{'step':<10}{'done':>7}{'skipped':>9}{'half within':>13}{'9 of 10 within':>16}")
            for name, step in nightly.report(db, book, since).items():
                print(
                    f"{name:<10}{step['done']:>7,}{step['skipped']:>9,}"
                    f"{step['half'] / 60:>9.0f} min{step['most'] / 60:>12.0f} min"
                )
        case ["nightly"]:
            for day in nightly.missing_days(db, now().date()):
                nightly.count_day(db, day)
                print(f"counted {day}")
            wrong = nightly.check(db)
            print("\n".join(wrong) or "all copies are right")
            sys.exit(1 if wrong else 0)
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except books.Refused as why:
    sys.exit(f"no: {why}")
```
:::

:::solution blazebook/db.py
```python
"""The connection, and bringing the database into shape."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from pymongo import MongoClient
from pymongo.database import Database

from . import books
from .shapes import SHAPES
from .words import words_of

URL = os.environ.get("BLAZEBOOK_DB", "mongodb://root:dev@127.0.0.1:27031/?directConnection=true")
STARTERS = Path(__file__).parent.parent / "books"


# One index for each question that people ask all the time. Equal first, then the order, and _id to break ties.
INDEXES = {
    "board": ([("team", 1), ("started", 1), ("_id", 1)], {"partialFilterExpression": {"state": "open"}}),
    "newest": ([("team", 1), ("started", -1), ("_id", -1)], {}),
    "by_book": ([("team", 1), ("book", 1), ("started", -1), ("_id", -1)], {}),
    "by_person": ([("team", 1), ("people", 1), ("started", -1), ("_id", -1)], {}),
    "by_day": ([("closed", 1)], {"partialFilterExpression": {"state": "closed"}}),
    "by_word": ([("team", 1), ("words", 1), ("started", -1), ("_id", -1)], {}),
}


# What the program may do while people use it. Books and lines are written once: nobody may change or remove them.
READ, ADD, CHANGE = ["find"], ["find", "insert"], ["find", "insert", "update"]
APP = {"books": ADD, "log": ADD, "runs": CHANGE, "shelf": CHANGE, "counters": CHANGE, "days": READ, "counted": READ}


def connect(name: str = "blazebook", url: str = URL) -> Database:
    return MongoClient(url, tz_aware=True, serverSelectionTimeoutMS=5000)[name]


def now() -> datetime:
    return datetime.now(UTC)


def deploy(db: Database) -> None:
    """Bring the database into shape. Running it again changes nothing."""
    there = db.list_collection_names()
    for name, shape in SHAPES.items():
        if name not in there:
            db.create_collection(name)
        db.command("collMod", name, validator={"$jsonSchema": shape})
    db.log.create_index({"run": 1, "n": 1}, unique=True)
    db.log.create_index({"run": 1, "key": 1}, unique=True)
    db.books.create_index({"book": 1, "version": -1}, unique=True)
    for name, (keys, options) in INDEXES.items():
        db.runs.create_index(keys, name=name, **options)
    fill(db)
    rights = [{"resource": {"db": db.name, "collection": name}, "actions": may} for name, may in APP.items()]
    known = db.command("rolesInfo", "app")["roles"]
    db.command("updateRole" if known else "createRole", "app", privileges=rights, roles=[])
    for file in sorted(STARTERS.glob("*.json")):
        draft = json.loads(file.read_text())
        if not db.books.find_one({"book": draft["book"]}):
            books.publish(db, draft, "deploy", now())


def fill(db: Database) -> None:
    """Give older runs the fields that came later."""
    for run in db.runs.find({"words": {"$exists": False}}, {"title": 1}):
        people = [name for name in db.log.distinct("who", {"run": run["_id"]}) if name]
        new = {"team": "soc", "people": people, "words": words_of(f"{run['_id']} {run['title']}")}
        db.runs.update_one({"_id": run["_id"]}, {"$set": new})
    old = {"state": "closed", "closed": {"$exists": False}}
    db.runs.update_many(old, [{"$set": {"closed": {"$max": "$steps.at"}}}])
```
:::

:::solution blazebook/nightly.py
```python
"""What the night does: count yesterday, and compare every copy with what it was copied from."""

from datetime import UTC, date, datetime, time, timedelta

from pymongo.database import Database

from .runs import SHOWN
from .words import words_of

# Seconds go into buckets that grow by half a power of two each, so a bucket is never off by more than a fifth.
BUCKET = {"$toInt": {"$floor": {"$multiply": [2, {"$log": [{"$add": ["$seconds", 1]}, 2]}]}}}


def middle(bucket: int) -> float:
    return 2 ** ((bucket + 0.5) / 2) - 1


def edges(day: date) -> dict:
    start = datetime.combine(day, time(), UTC)
    return {"$gte": start, "$lt": start + timedelta(days=1)}


# For each step: how long after the one before it (or after the start) was it done?
STEP_TIMES = [
    {"$set": {"steps": {"$sortArray": {"input": "$steps", "sortBy": {"at": 1}}}}},
    {"$set": {"before": {"$concatArrays": [["$started"], "$steps.at"]}}},
    {"$unwind": {"path": "$steps", "includeArrayIndex": "i"}},
    {
        "$project": {
            "book": 1,
            "step": "$steps.id",
            "state": "$steps.state",
            "seconds": {
                "$dateDiff": {
                    "startDate": {"$arrayElemAt": ["$before", {"$toInt": "$i"}]},
                    "endDate": "$steps.at",
                    "unit": "second",
                }
            },
        }
    },
]


def count_day(db: Database, day: date) -> None:
    """Sum up the runs that were closed on this day. Running it again gives the same result."""
    key = {"day": datetime.combine(day, time(), UTC), "book": "$book", "step": "$step", "state": "$state"}
    db.runs.aggregate(
        [
            {"$match": {"state": "closed", "closed": edges(day)}},
            *STEP_TIMES,
            {"$group": {"_id": key | {"bucket": BUCKET}, "n": {"$sum": 1}}},
            {"$sort": {"_id.bucket": 1}},
            {
                "$group": {
                    "_id": {name: f"$_id.{name}" for name in key},
                    "buckets": {"$push": {"bucket": "$_id.bucket", "n": "$n"}},
                }
            },
            {"$merge": {"into": "days", "whenMatched": "replace"}},
        ]
    )
    db.counted.replace_one({"_id": key["day"]}, {"at": datetime.now(UTC)}, upsert=True)


def missing_days(db: Database, today: date) -> list[date]:
    """Every day before today with closed runs that hasn't been counted."""
    day = {"$dateTrunc": {"date": "$closed", "unit": "day"}}
    before = {"$match": {"state": "closed", "closed": {"$lt": datetime.combine(today, time(), UTC)}}}
    there = [row["_id"] for row in db.runs.aggregate([before, {"$group": {"_id": day}}, {"$sort": {"_id": 1}}])]
    done = set(db.counted.distinct("_id"))
    return [at.date() for at in there if at not in done]


def percentile(buckets: dict[int, int], part: float) -> float:
    """The value that this part of all values stays under, from the buckets alone."""
    left = part * sum(buckets.values())
    for bucket in sorted(buckets):
        left -= buckets[bucket]
        if left <= 0:
            return middle(bucket)
    return 0.0


def report(db: Database, book: str, since: date) -> dict[str, dict]:
    """For each step: how often it was done and skipped, and how long it took."""
    rows = db.days.aggregate(
        [
            {"$match": {"_id.book": book, "_id.day": {"$gte": datetime.combine(since, time(), UTC)}}},
            {"$unwind": "$buckets"},
            {
                "$group": {
                    "_id": {"step": "$_id.step", "state": "$_id.state", "bucket": "$buckets.bucket"},
                    "n": {"$sum": "$buckets.n"},
                }
            },
        ]
    )
    steps: dict[str, dict] = {}
    for row in rows:
        step = steps.setdefault(row["_id"]["step"], {"done": {}, "skipped": {}})
        step[row["_id"]["state"]][row["_id"]["bucket"]] = row["n"]
    return {
        name: {
            "done": sum(step["done"].values()),
            "skipped": sum(step["skipped"].values()),
            "half": percentile(step["done"], 0.5),
            "most": percentile(step["done"], 0.9),
        }
        for name, step in sorted(steps.items())
    }


def check(db: Database) -> list[str]:
    """Compare every copy with its source. All of it as of one moment, while people go on working."""
    wrong = []
    with db.client.start_session(snapshot=True) as session:
        books = {(book["book"], book["version"]) for book in db.books.find({}, session=session)}
        per_run = {"_id": "$run", "n": {"$sum": 1}, "last": {"$max": "$n"}, "who": {"$addToSet": "$who"}}
        logs = {row["_id"]: row for row in db.log.aggregate([{"$group": per_run}], session=session)}
        for run in db.runs.find({}, session=session):
            name, log = run["_id"], logs.pop(run["_id"], {"n": 0, "last": 0, "who": []})
            if not run["lines"] == log["n"] == log["last"]:
                wrong.append(f"{name}: says {run['lines']} lines, the log has {log['n']}")
            tail = db.log.find({"run": name}, {"_id": 0, "run": 0, "key": 0}, session=session).sort("n", -1)
            if run["latest"] != tail.limit(SHOWN).to_list()[::-1]:
                wrong.append(f"{name}: the last lines aren't those of the log")
            if set(run["people"]) != set(log["who"]):
                wrong.append(f"{name}: the people aren't those of the log")
            if run["words"] != words_of(f"{name} {run['title']}"):
                wrong.append(f"{name}: the words aren't those of the title")
            if (run["book"], run["version"]) not in books:
                wrong.append(f"{name}: there's no version {run['version']} of {run['book']}")
        wrong += [f"{name}: there are lines, and no run" for name in sorted(logs)]
    return wrong
```
:::

:::solution blazebook/runs.py
```python
"""A run is one use of a book: these steps, ticked by these people, on this day."""

from collections.abc import Callable
from uuid import uuid4

from pymongo import ReturnDocument
from pymongo.client_session import ClientSession
from pymongo.database import Database

from .books import Refused, newest
from .db import now
from .words import words_of

SHOWN = 5  # how many lines of the log are copied into the run
PEOPLE = 200  # how many names a run remembers


def together[T](db: Database, work: Callable[[ClientSession], T]) -> T:
    """Everything that `work` writes, or nothing. It may run more than once, so it does nothing but database work."""
    with db.client.start_session() as session:
        return session.with_transaction(work)


def next_number(db: Database, name: str) -> int:
    row = db.counters.find_one_and_update(
        {"_id": name}, {"$inc": {"last": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return row["last"]


def start(db: Database, book_id: str, title: str, who: str, team: str = "soc") -> str:
    book = newest(db, book_id)
    run = f"R-{next_number(db, 'runs'):04}"
    steps = [step | {"state": "open"} for step in book["steps"]]
    head = {"_id": run, "book": book_id, "version": book["version"], "title": title, "state": "open", "started": now()}
    head |= {"team": team, "words": words_of(f"{run} {title}"), "people": []}

    def work(session: ClientSession) -> None:
        # The $inc is there to touch the shelf: a retire() at the same moment then can't pass unseen.
        shelf = db.shelf.find_one_and_update(
            {"_id": book_id}, {"$inc": {"runs": 1}}, upsert=True, return_document=ReturnDocument.AFTER, session=session
        )
        if shelf.get("retired"):
            raise Refused(f"{book_id} is retired")
        db.runs.insert_one(head | {"steps": steps, "lines": 0, "latest": []}, session=session)
        add_line(db, run, who, f"started from {book_id}, version {book['version']}", "start", session)

    together(db, work)
    return run


def retire(db: Database, book_id: str) -> None:
    """Take a book off the shelf. Nobody may be in the middle of it."""
    newest(db, book_id)

    def work(session: ClientSession) -> None:
        busy = [run["_id"] for run in db.runs.find({"book": book_id, "state": "open"}, session=session)]
        if busy:
            raise Refused(f"{book_id} is in use: {', '.join(busy)}")
        db.shelf.update_one({"_id": book_id}, {"$set": {"retired": True}}, upsert=True, session=session)

    together(db, work)


def add_line(db: Database, run: str, who: str, text: str, key: str, session: ClientSession) -> int:
    """Add a line to the log, and keep a copy of the last few in the run."""
    line = {"at": now(), "who": who, "text": text}
    after = db.runs.find_one_and_update(
        {"_id": run, "state": "open"},
        [
            {
                "$set": {
                    "lines": {"$add": ["$lines", 1]},
                    "people": {"$slice": [{"$setUnion": ["$people", [{"$literal": who}]]}, PEOPLE]},
                }
            },
            {
                "$set": {
                    "latest": {"$slice": [{"$concatArrays": ["$latest", [{"n": "$lines"} | literal(line)]]}, -SHOWN]}
                }
            },
        ],
        projection={"lines": 1},
        return_document=ReturnDocument.AFTER,
        session=session,
    )
    if after is None:
        raise Refused(f"{run} is closed" if db.runs.find_one({"_id": run}) else f"there's no run {run}")
    db.log.insert_one({"run": run, "n": after["lines"], "key": key} | line, session=session)
    return after["lines"]


def literal(values: dict) -> dict:
    """In a pipeline, a text that starts with $ would be read as a field."""
    return {key: {"$literal": value} for key, value in values.items()}


def act(
    db: Database, run: str, who: str, text: str, key: str, change: Callable[[ClientSession], None] | None = None
) -> int:
    """Change a run and write it down, together and once. The same key again returns the number of the line it has."""
    key = key or uuid4().hex

    def work(session: ClientSession) -> int:
        if seen := db.log.find_one({"run": run, "key": key}, session=session):
            return seen["n"]
        if change:
            change(session)
        return add_line(db, run, who, text, key, session)

    return together(db, work)


def write(db: Database, run: str, who: str, text: str, key: str = "") -> int:
    return act(db, run, who, text, key)


def step_of(db: Database, run: str, step_id: str) -> dict:
    for step in show(db, run)["steps"]:
        if step["id"] == step_id:
            return step
    raise Refused(f"{run} has no step {step_id}")


def finish(db: Database, run: str, step_id: str, who: str, state: str, more: dict, session: ClientSession) -> None:
    """Take a step from open to done or skipped. Only one person can."""
    values = {"state": state, "by": who, "at": now()} | more
    done = db.runs.update_one(
        {"_id": run, "state": "open", "steps": {"$elemMatch": {"id": step_id, "state": "open"}}},
        {"$set": {f"steps.$.{name}": value for name, value in values.items()}},
        session=session,
    )
    if not done.matched_count:
        step = step_of(db, run, step_id)
        raise Refused(f"{step['by']} has already done {step_id}" if "by" in step else f"{run} is closed")


def tick(db: Database, run: str, step_id: str, who: str, answer: str = "", key: str = "") -> None:
    step = step_of(db, run, step_id)
    if step["kind"] == "ask" and not answer:
        raise Refused(f"{step_id} needs an answer: {step['title']}")
    if step["kind"] == "choose" and answer not in step["options"]:
        raise Refused(f"{step_id} needs one of: {', '.join(step['options'])}")
    more = {"answer": answer} if answer else {}
    text = f"done: {step_id}" + (f" ({answer})" if answer else "")
    act(db, run, who, text, key, lambda session: finish(db, run, step_id, who, "done", more, session))


def skip(db: Database, run: str, step_id: str, who: str, why: str, key: str = "") -> None:
    more = {"answer": why}
    text = f"skipped: {step_id} ({why})"
    act(db, run, who, text, key, lambda session: finish(db, run, step_id, who, "skipped", more, session))


def close(db: Database, run: str, who: str) -> None:
    """Close a run. Every step has to be done or skipped."""

    def work(session: ClientSession) -> None:
        add_line(db, run, who, "closed", "close", session)
        done = db.runs.update_one(
            {"_id": run, "steps.state": {"$ne": "open"}},
            {"$set": {"state": "closed", "closed": now()}},
            session=session,
        )
        if not done.matched_count:
            left = [step["id"] for step in show(db, run)["steps"] if step["state"] == "open"]
            raise Refused(f"{run} still has open steps: {', '.join(left)}")

    together(db, work)


def show(db: Database, run: str) -> dict:
    """For the functions in this file. People read through a View, which asks who they are."""
    found = db.runs.find_one({"_id": run})
    if found is None:
        raise Refused(f"there's no run {run}")
    return found
```
:::

:::solution blazebook/shapes.py
```python
"""What each kind of document looks like, as MongoDB checks it."""

TEXT = {"bsonType": "string", "minLength": 1, "maxLength": 4000}
NUMBER = {"bsonType": "int", "minimum": 0}
WHEN = {"bsonType": "date"}


def record(fields: dict, optional: tuple[str, ...] = ()) -> dict:
    """A document with exactly these fields. What isn't optional has to be there."""
    needed = [name for name in fields if name not in optional]
    return {"bsonType": "object", "required": needed, "properties": fields, "additionalProperties": False}


def many(items: dict, most: int) -> dict:
    return {"bsonType": "array", "maxItems": most, "items": items}


# Each kind of step has its own fields, besides the three that all of them have.
KINDS = {
    "do": {},
    "ask": {},
    "choose": {"options": many(TEXT, 10) | {"minItems": 2, "uniqueItems": True}},
    "wait": {"minutes": {"bsonType": "int", "minimum": 1}},
}
DONE = {"state": {"enum": ["open", "done", "skipped"]}, "by": TEXT, "at": WHEN, "answer": TEXT}


def steps(more: dict) -> dict:
    """A list of steps. Each one has to fit exactly one of the kinds."""
    kinds = [
        record({"id": TEXT, "title": TEXT, "kind": {"enum": [kind]}} | own | more, ("by", "at", "answer"))
        for kind, own in KINDS.items()
    ]
    return many({"oneOf": kinds}, 100) | {"minItems": 1}


LINE = {"n": NUMBER, "at": WHEN, "who": TEXT, "text": TEXT}
SHAPES = {
    "books": record(
        {
            "_id": {"bsonType": "objectId"},
            "book": {"bsonType": "string", "pattern": "^[a-z0-9-]{1,40}$"},
            "version": NUMBER,
            "title": TEXT,
            "steps": steps({}),
            "by": TEXT,
            "at": WHEN,
        }
    ),
    "runs": record(
        {
            "_id": TEXT,
            "book": TEXT,
            "version": NUMBER,
            "title": TEXT,
            "state": {"enum": ["open", "closed"]},
            "started": WHEN,
            "steps": steps(DONE),
            "lines": NUMBER,
            "latest": many(record(LINE), 5),
            "team": TEXT,
            "people": many(TEXT, 200),
            "words": many(TEXT, 30),
            "closed": WHEN,
        },
        ("closed",),
    ),
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT, "key": TEXT} | LINE),
    "shelf": record({"_id": TEXT, "runs": NUMBER, "retired": {"bsonType": "bool"}}, ("runs", "retired")),
}
```
:::

:::solution tests/test_nightly.py
```python
import threading
from datetime import UTC, date, datetime, timedelta

from pymongo.errors import OperationFailure

from blazebook import nightly, runs
from blazebook.db import connect

from .base import Case

DAY = date(2026, 12, 3)


class Night(Case):
    def closed_run(self, minutes: list[int], day: date = DAY) -> str:
        """A run whose steps were done after so many minutes each."""
        run = runs.start(self.db, "lost-laptop", "Ben's laptop", "ben")
        for step in ("last", "lock", "keys", "police"):
            runs.tick(self.db, run, step, "ben", "x")
        runs.close(self.db, run, "ben")
        at = datetime(day.year, day.month, day.day, 9, tzinfo=UTC)
        times: dict = {"started": at}
        for n, more in enumerate(minutes):
            at += timedelta(minutes=more)
            times[f"steps.{n}.at"] = at
        self.db.runs.update_one({"_id": run}, {"$set": times | {"closed": at}})
        return run

    def test_a_day_is_counted_once(self):
        for minutes in ([1, 10, 30, 60], [1, 10, 30, 600], [1, 20, 30, 60]):
            self.closed_run(minutes)
        for _ in range(2):
            nightly.count_day(self.db, DAY)
        got = nightly.report(self.db, "lost-laptop", DAY)
        self.assertEqual({name: step["done"] for name, step in got.items()}, dict.fromkeys(got, 3))
        for name, minutes in {"last": 1, "lock": 10, "keys": 30, "police": 60}.items():
            self.assertAlmostEqual(got[name]["half"] / 60, minutes, delta=minutes * 0.2)
        self.assertAlmostEqual(got["police"]["most"] / 60, 600, delta=120)

    def test_days_that_were_left_out(self):
        for day in (1, 3, 4):
            self.closed_run([1, 1, 1, 1], date(2026, 12, day))
        nightly.count_day(self.db, DAY)
        self.assertEqual(nightly.missing_days(self.db, date(2026, 12, 4)), [date(2026, 12, 1)])

    def test_a_bucket_is_never_far_off(self):
        for seconds in range(5, 100_000, 7):
            got = self.bucket(seconds)
            self.assertLess(abs(nightly.middle(got) - seconds) / seconds, 0.21, seconds)

    @staticmethod
    def bucket(seconds: int) -> int:
        """The same rule as in the pipeline, without floating point."""
        bucket = 0
        while 2 ** (bucket + 1) <= (seconds + 1) ** 2:
            bucket += 1
        return bucket


class Check(Case):
    def setUp(self):
        super().setUp()
        self.ours = runs.start(self.db, "phishing", "Hana clicked", "hana")
        runs.tick(self.db, self.ours, "reset", "ben")

    def test_it_finds_every_kind_of_damage(self):
        self.assertEqual(nightly.check(self.db), [])
        one = {"run": self.ours, "n": 2}
        for name, change in {
            "the people": lambda: self.db.runs.update_one({}, {"$push": {"people": "nobody"}}),
            "the words": lambda: self.db.runs.update_one({}, {"$set": {"title": "Farah clicked"}}),
            "the last lines": lambda: self.db.log.update_one(one, {"$set": {"text": "nothing happened"}}),
            "says 2 lines, the log has 1": lambda: self.db.log.delete_one(one),
            "there's no version": lambda: self.db.books.delete_one({"book": "phishing"}),
            "no run": lambda: self.db.runs.delete_one({}),
        }.items():
            with self.subTest(name):
                change()
                self.assertIn(name, "\n".join(nightly.check(self.db)))

    def test_no_false_alarm_while_people_work(self):
        stop = threading.Event()

        def work(n: int) -> None:
            while not stop.is_set():
                runs.write(self.db, self.ours, f"p{n}", "one more")

        crowd = [threading.Thread(target=work, args=[n]) for n in range(4)]
        [thread.start() for thread in crowd]
        found = [nightly.check(self.db) for _ in range(30)]
        stop.set()
        [thread.join() for thread in crowd]
        self.assertEqual(found, [[]] * 30)


class Rights(Case):
    def test_the_program_cannot_change_the_past(self):
        users = self.db.client.admin
        role = [{"role": "app", "db": self.db.name}]
        users.command("createUser", "test_app", pwd="x", roles=role)
        self.addCleanup(users.command, "dropUser", "test_app")
        app = connect(self.db.name, "mongodb://test_app:x@127.0.0.1:27031/?directConnection=true")
        self.addCleanup(app.client.close)
        run = runs.start(app, "phishing", "Hana clicked", "hana")
        runs.tick(app, run, "reset", "ben")
        for forbidden in (
            lambda: app.log.update_one({}, {"$set": {"text": "nothing happened"}}),
            lambda: app.log.delete_many({}),
            lambda: app.books.update_one({}, {"$set": {"title": "x"}}),
            lambda: app.runs.drop(),
        ):
            with self.assertRaises(OperationFailure) as caught:
                forbidden()
            self.assertEqual(caught.exception.code, 13)
```
:::

:::solution lab/many.py
```python
"""Years of runs, made up.  many(db, 200_000)"""

import random
from datetime import UTC, datetime, timedelta

from blazebook.words import words_of

TEAMS = ["soc", "network", "helpdesk", "servers"]
PEOPLE = [f"{name}{n}" for n in range(10) for name in ("hana", "ben", "farah", "kai", "mira")]
WHAT = ["clicked a link", "lost a laptop", "sees strange mails", "can't log in", "found a USB stick", "got a call"]
WHERE = ["Lisbon", "Oslo", "Kraków", "Osaka", "Quito"]


def one(n: int, dice: random.Random, start: datetime) -> dict:
    who, team = dice.choice(PEOPLE), dice.choice(TEAMS)
    title = f"{dice.choice(PEOPLE)} {dice.choice(WHAT)} in {dice.choice(WHERE)}"
    day = dice.choice([12, *range(1, 29)] if n % 3 else [12])
    started = start.replace(month=n % 12 + 1, day=day) + timedelta(minutes=dice.randrange(900))
    line = {"n": 1, "at": started, "who": who, "text": "started"}
    quick = started.day == 12  # one big wave of mails a month, and by the tenth everybody knows what to do
    at, steps = started, []
    for i in range(6):
        at += timedelta(seconds=dice.lognormvariate(4.5 if quick else 6.5, 1))
        steps.append({"id": f"s{i}", "kind": "do", "title": "Do the next thing on the list", "state": "done"})
        steps[-1] |= {"by": who, "at": at}
    return {
        "_id": f"R-{n:06}",
        "book": dice.choice(["phishing", "lost-laptop"]),
        "version": 1,
        "title": title,
        "state": "closed",
        "started": started,
        "closed": at,
        "steps": steps,
        "lines": 1,
        "latest": [line],
        "team": team,
        "people": dice.sample(PEOPLE, 3),
        "words": words_of(f"R-{n:06} {title}"),
    }


def many(db, count: int) -> None:
    dice, start = random.Random(7), datetime(2025, 1, 1, tzinfo=UTC)
    for first in range(1, count + 1, 5000):
        db.runs.insert_many([one(n, dice, start) for n in range(first, first + 5000)], ordered=False)
```
:::

:::solution lab/medians.py
```python
"""How long does step s0 take in a year? Four ways to answer.  python -m lab.medians"""

import time
from datetime import date, timedelta

from blazebook.db import connect, deploy
from blazebook.nightly import STEP_TIMES, count_day, report

from .many import many

FIRST = date(2025, 1, 1)
MEDIAN = {"$median": {"input": "$seconds", "method": "approximate"}}
STEP = [{"$match": {"book": "phishing"}}, *STEP_TIMES, {"$match": {"step": "s0"}}]


def ask(name: str, question) -> None:
    begin = time.perf_counter()
    answer = question()
    print(f"{name:<34}{answer / 60:>6.1f} min{(time.perf_counter() - begin) * 1000:>9.0f} ms")


db = connect("blazebook_lab")
db.client.drop_database(db.name)
deploy(db)
many(db, 100_000)
begin = time.perf_counter()
for n in range(366):
    count_day(db, FIRST + timedelta(days=n))
print(f"counting takes {(time.perf_counter() - begin) / 366 * 1000:.0f} ms a day\n")

day = {"$dateTrunc": {"date": "$closed", "unit": "day"}}
per_day = [{"$match": {"book": "phishing"}}, {"$set": {"_id": day}}, *STEP_TIMES, {"$match": {"step": "s0"}}]
ask("the median of all runs", lambda: db.runs.aggregate([*STEP, {"$group": {"_id": 0, "m": MEDIAN}}]).next()["m"])
ask(
    "the average of the days' medians",
    lambda: db.runs.aggregate(
        [*per_day, {"$group": {"_id": "$_id", "m": MEDIAN}}, {"$group": {"_id": 0, "m": {"$avg": "$m"}}}]
    ).next()["m"],
)
ask("from the buckets", lambda: report(db, "phishing", FIRST)["s0"]["half"])
size = db.command("collStats", "days")
print(
    f"\n{db.runs.count_documents({}):,} runs have become {size['count']:,} small documents, {size['size'] / 1e6:.1f} MB"
)
db.client.drop_database(db.name)
```
:::

:::solution .github/workflows/test.yml
```yaml
name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: { python-version: "3.14" }
      - run: pip install -r requirements.txt
      - run: docker compose up -d --wait
      - run: python -m unittest
```
:::

Not needed any more: `lab/finding.py`.

## Self-check

> [!CHECK]
> - Why can't you average medians, and what do you store in their place?
> - What makes it safe to count a day twice?
> - What does `snapshot=True` prevent?
> - Why does the check report, and not repair?

## Checkpoint

That's level 1. You designed documents from questions, kept old versions and copies right, found one run among 200,000, and proved each of it with a test. blazebook is a tool for people, and people are slow.

In [level 2](/tracks/nosql-full-scale), the visitors are programs. They come ten thousand times a second, and each time you have a millisecond to decide.
