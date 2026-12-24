---
title: "F1.1: Start from the questions"
group: "Level 1: Solid (blazebook)"
summary: Design documents from the questions people ask, measure three designs against each other, and let the database refuse what doesn't fit.
decks: [nosql]
labs: [bash-basics]
tags: [nosql, mongodb, python, blue-team]
---
## What you'll build

Somebody clicked a link in a mail and typed their password. It's Friday evening. What do you do first, what next, and who has already done it? Good teams have a **runbook** for this: a list of steps, written on a calm day.

**blazebook** keeps those books, and it keeps every **run**: one use of a book, with the steps ticked off and a log of everything that happened.

```text
$ python -m blazebook start phishing "Mira clicked a link"
R-0001
$ python -m blazebook tick R-0001 ask
$ USER_NAME=ben python -m blazebook write R-0001 "she typed her password at 17:40"
$ USER_NAME=ben python -m blazebook tick R-0001 reset
$ python -m blazebook board
R-0001  2/5  Mira clicked a link           ben: done: reset
$ python -m blazebook show R-0001
R-0001  Mira clicked a link  (open, 4 lines)
  [x] ask     Ask what they clicked, and when  (hana)
  [x] reset   Reset the password and end all sessions  (ben)
  [ ] mail    Find everybody else who got the same mail
  [ ] block   Block the address at the proxy
  [ ] tell    Tell the person how it ended
```

By the end of this level, twenty people can work on one run without losing a line, and the program finds any run among 200,000 in about a millisecond. In this lesson you decide **what a document is**. Everything later depends on it.

## What you'll learn

- Designing documents from a list of questions, with numbers next to them
- Three designs for the same data, measured
- Keeping a small copy where it's needed all the time
- A schema that the database checks, field by field

You need Docker and Python 3.12 or newer. You should have used `find`, `updateOne` and a small aggregation before: [the recipe box](/tracks/nosql-foundations/n01-recipe-box) and [the sales report](/tracks/nosql-foundations/n02-sales-report) are enough. The program is written in Python, and you should be able to read it.

## Step 1: write down the questions

With a relational database, you'd begin with the things: books, steps, runs, lines. In a document database you begin with the **questions**, because one document should answer one question. So here they are, with a guess how often each one is asked in a busy hour:

| Question | How often | What it needs |
|---|---|---|
| Which runs are open, how far are they, what happened last? | 3,000 (a screen on the wall, and everybody's browser) | all open runs, their steps, one line each |
| How far is **this** run? | 1,000 | one run, its steps, the last few lines |
| Add a line to the log | 500 (programs write lines too) | one run |
| Tick a step | 50 | one step in one run |
| Read the whole log | 10 | up to thousands of lines, in order |
| Change a book | 0 (once a week) | one book |

Two things stand out. The steps are read together with their run every single time. And the log is read as a whole almost never, but it's the only part that **grows without an end**.

## Step 2: three designs

There are three ways to store this:

- **One document.** The run holds its steps and its whole log.
- **All apart.** Runs, steps and lines each have a collection, as you'd have tables.
- **Mixed.** The run holds its steps and a copy of the last five lines. The whole log is in a collection of its own.

`lab/models.py` builds all three with the same 50 open runs. Most have 200 lines, and one of them, the long night, has 20,000. Then it asks for the board, and adds a line to the long run:

```text
$ python -m lab.models
                 the board    add a line to the long run
one document        6.4 ms                       14.1 ms
all apart           4.6 ms                        1.3 ms
mixed               1.3 ms                        3.0 ms
the long run is 6.5 MB in one document
after 50,040 lines: Resulting document after update is larger than 16777216
```

Your numbers will differ, but look at who's fast at what.

**One document** has to read 20,000 lines in order to show one. Adding a line gets slower as well, because MongoDB writes the changed document again as a whole. And then it's over: a document can't be larger than 16 MB. From that moment nobody can add a line to this run. It happens in your longest and worst incident, and never in a test.

**All apart** never gets into this trouble. But the board needs two more lookups for each run, and it's the question that's asked most.

**Mixed** answers the board from one small document per run. It pays with a second write for every line. There are six times as many boards as lines, so that's a good trade.

> [!TIP]
> The rule behind it: **keep together what's read together, unless it grows without an end.** The mixed design has a name, the **subset pattern**: the few newest or most important ones live in the parent, all of them live elsewhere.

## Step 3: a run

A run is started from a book. It gets a copy of the steps, each one open:

```python
def start(db: Database, book_id: str, title: str, who: str) -> str:
    book = db.books.find_one({"_id": book_id})
    if book is None:
        raise Refused(f"there's no book {book_id}")
    run = f"R-{next_number(db, 'runs'):04}"
    steps = [step | {"state": "open"} for step in book["steps"]]
    head = {"_id": run, "book": book_id, "title": title, "state": "open", "started": now()}
    db.runs.insert_one(head | {"steps": steps, "lines": 0, "latest": []})
    write(db, run, who, f"started from {book_id}")
    return run
```

The number comes from a counter document. `$inc` with `upsert=True` creates the counter the first time, and two people who start a run at the same moment get two different numbers:

```python
def next_number(db: Database, name: str) -> int:
    row = db.counters.find_one_and_update(
        {"_id": name}, {"$inc": {"last": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return row["last"]
```

`R-0001` is nicer to say on the phone than `6b2d6a062b308e782f66bd32`. That's a good enough reason for a counter. For things that nobody has to say aloud, take the `ObjectId`.

## Step 4: a line in two places

```python
def write(db: Database, run: str, who: str, text: str) -> int:
    """Add a line to the log, and keep a copy of the last few in the run."""
    line = {"at": now(), "who": who, "text": text}
    after = db.runs.find_one_and_update(
        {"_id": run},
        [
            {"$set": {"lines": {"$add": ["$lines", 1]}}},
            {
                "$set": {
                    "latest": {"$slice": [{"$concatArrays": ["$latest", [{"n": "$lines"} | literal(line)]]}, -SHOWN]}
                }
            },
        ],
        projection={"lines": 1},
        return_document=ReturnDocument.AFTER,
    )
    if after is None:
        raise Refused(f"there's no run {run}")
    db.log.insert_one({"run": run, "n": after["lines"]} | line)
    return after["lines"]
```

The first write changes the run: it counts the line and keeps the copy of the last five. The new count comes back and becomes the line's number, so every line of a run has its own. The second write adds the line to the log.

This update is a **pipeline**, a list of stages, because the line needs the new count that was made one stage before. In a pipeline a text that begins with `$` is the name of a field. If somebody writes `$title` into the log, you'd store the title of the run. That's what this is for:

```python
def literal(values: dict) -> dict:
    """In a pipeline, a text that starts with $ would be read as a field."""
    return {key: {"$literal": value} for key, value in values.items()}
```

What if the program dies between the two writes? Then the run says there are 7 lines, and the log has 6. Keep that in mind. You'll kill the program in F1.3 and count.

## Step 5: what has to change together

```python
def tick(db: Database, run: str, step: str, who: str) -> None:
    done = db.runs.update_one(
        {"_id": run, "steps": {"$elemMatch": {"id": step, "state": "open"}}},
        {"$set": {"steps.$.state": "done", "steps.$.by": who, "steps.$.at": now()}},
    )
    if not done.matched_count:
        raise Refused(f"{run} has no open step {step}")
    write(db, run, who, f"done: {step}")
```

The filter asks for a run that has **one step** with this id that's also still open. `$elemMatch` says that both must be true for the same step. In the update, `$` stands for the step that was found. Two people who tick the same step at the same moment can't both succeed: MongoDB changes one document at a time, and for the second one the filter doesn't fit any more.

This works because the steps are inside the run. It's the second reason to keep things together, and just as good as the first: **one document changes as a whole or not at all.**

## Step 6: the database says no

MongoDB takes any document you give it. That's nice for an hour. Then a program writes `stat` in place of `state`, and nobody notices until a run is missing from the board.

So say what a run is. A small function does the repeating part:

```python
def record(fields: dict, optional: tuple[str, ...] = ()) -> dict:
    """A document with exactly these fields. What isn't optional has to be there."""
    needed = [name for name in fields if name not in optional]
    return {"bsonType": "object", "required": needed, "properties": fields, "additionalProperties": False}
```

`additionalProperties: False` is the important part. Without it, wrong names are welcome. Now a run reads almost like a description:

```python
LINE = {"n": NUMBER, "at": WHEN, "who": TEXT, "text": TEXT}
STEP = record({"id": TEXT, "title": TEXT, "state": {"enum": ["open", "done"]}, "by": TEXT, "at": WHEN}, ("by", "at"))
SHAPES = {
    "runs": record(
        {
            "_id": TEXT,
            "book": TEXT,
            "title": TEXT,
            "state": {"enum": ["open", "closed"]},
            "started": WHEN,
            "steps": {"bsonType": "array", "maxItems": 100, "items": STEP},
            "lines": NUMBER,
            "latest": {"bsonType": "array", "maxItems": 5, "items": record(LINE)},
        }
    ),
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT} | LINE),
```

`maxItems` is there on purpose. **Every array in a document should have a limit.** If you can't name one, the array belongs in its own collection.

`deploy` puts all this into the database. It creates what's missing and sets the rules again each time, so you can run it as often as you like:

```python
def deploy(db: Database) -> None:
    """Bring the database into shape. Running it again changes nothing."""
    there = db.list_collection_names()
    for name, shape in SHAPES.items():
        if name not in there:
            db.create_collection(name)
        db.command("collMod", name, validator={"$jsonSchema": shape})
    db.log.create_index({"run": 1, "n": 1}, unique=True)
```

```text
$ python -m unittest 2>&1 | tail -3
Ran 8 tests in 1.191s

OK
```

## Practice

**1.** The security team wants to attach files to a run, screenshots mostly, of about 2 MB each. Where do they go?

:::answer
Not into the run. Eight of them fill the document, and every board would read them. Keep a short list in the run (name, size, who, and a limit of perhaps 50), and store the files somewhere made for files: an object store, or GridFS, which cuts a file into pieces and keeps those in a collection.
:::

**2.** The board should show how many minutes ago the last line was written. Do you need to change the document?

:::answer
No. The copy in `latest` has its time (`at`), and the board already returns the last one. Subtract it from now when you print. Don't store the number of minutes: it'd be wrong a minute later.
:::

**3.** Write `reopen_step(db, run, step, who)`, for a step that was ticked by mistake. Only a step that's done can be opened again.

:::solution
```python
def reopen_step(db: Database, run: str, step: str, who: str) -> None:
    done = db.runs.update_one(
        {"_id": run, "steps": {"$elemMatch": {"id": step, "state": "done"}}},
        {"$set": {"steps.$.state": "open"}, "$unset": {"steps.$.by": 1, "steps.$.at": 1}},
    )
    if not done.matched_count:
        raise Refused(f"{run} has no finished step {step}")
    write(db, run, who, f"opened again: {step}")
```

The line in the log matters. Without it, a tick would just disappear, and later nobody could say why.
:::

## The files

Make a new folder with these files in it. Then `pip install -r requirements.txt` (in a virtual environment) and `docker compose up -d --wait`. The database listens only on your own computer, and has no password until F1.5.

:::solution compose.yml
```yaml
services:
  mongo:
    image: mongo:8
    command: --replSet rs0 --bind_ip_all
    ports: ["127.0.0.1:27031:27017"]
    volumes: ["data:/data/db"]
    healthcheck:
      test: |
        mongosh --quiet --eval '
          try { rs.status().ok } catch (e) { rs.initiate({ _id: "rs0", members: [{ _id: 0, host: "localhost:27017" }] }) }
          quit(db.hello().isWritablePrimary ? 0 : 1)'
      interval: 2s
      retries: 30
volumes:
  data:
```
:::

:::solution requirements.txt
```text
pymongo>=4.10
```
:::

:::solution .gitignore
```text
__pycache__/
.venv/
```
:::

:::solution books/lost-laptop.json
```json
{
  "_id": "lost-laptop",
  "title": "A laptop is lost or stolen",
  "steps": [
    { "id": "last", "title": "Find out when and where it was last seen" },
    { "id": "lock", "title": "Lock it from the management console" },
    { "id": "keys", "title": "Replace the keys and certificates that were on it" },
    { "id": "police", "title": "Get the number of the police report" }
  ]
}
```
:::

:::solution books/phishing.json
```json
{
  "_id": "phishing",
  "title": "Somebody clicked a link",
  "steps": [
    { "id": "ask", "title": "Ask what they clicked, and when" },
    { "id": "reset", "title": "Reset the password and end all sessions" },
    { "id": "mail", "title": "Find everybody else who got the same mail" },
    { "id": "block", "title": "Block the address at the proxy" },
    { "id": "tell", "title": "Tell the person how it ended" }
  ]
}
```
:::

`blazebook/__init__.py` is empty.

:::solution blazebook/__main__.py
```python
"""python -m blazebook deploy | start BOOK TITLE | board | show RUN | tick RUN STEP | write RUN TEXT | log RUN"""

import os
import sys

from . import runs
from .db import connect, deploy


def main(command: str = "", *args: str) -> None:
    db, who = connect(), os.environ.get("USER_NAME", "hana")
    match command, *args:
        case ["deploy"]:
            deploy(db)
            print(f"ready, {db.books.count_documents({})} books")
        case ["start", book, title]:
            print(runs.start(db, book, title, who))
        case ["board"]:
            for run in runs.board(db):
                last = run["last"]
                print(f"{run['_id']}  {run['done']}/{run['of']}  {run['title']:<28}  {last['who']}: {last['text']}")
        case ["show", run]:
            found = runs.show(db, run)
            print(f"{run}  {found['title']}  ({found['state']}, {found['lines']} lines)")
            for step in found["steps"]:
                by = f"  ({step['by']})" if "by" in step else ""
                print(f"  [{'x' if step['state'] == 'done' else ' '}] {step['id']:<7} {step['title']}{by}")
        case ["tick", run, step]:
            runs.tick(db, run, step, who)
        case ["write", run, text]:
            runs.write(db, run, who, text)
        case ["log", run]:
            for line in runs.log(db, run):
                print(f"{line['n']:>4}  {line['who']:<6}  {line['text']}")
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except runs.Refused as why:
    sys.exit(f"no: {why}")
```
:::

:::solution blazebook/db.py
```python
"""The connection, and what the database has to look like."""

import json
import os
from pathlib import Path

from pymongo import MongoClient
from pymongo.database import Database

URL = os.environ.get("BLAZEBOOK_DB", "mongodb://127.0.0.1:27031/?directConnection=true")
BOOKS = Path(__file__).parent.parent / "books"

TEXT = {"bsonType": "string", "minLength": 1, "maxLength": 4000}
NUMBER = {"bsonType": "int", "minimum": 0}
WHEN = {"bsonType": "date"}


def record(fields: dict, optional: tuple[str, ...] = ()) -> dict:
    """A document with exactly these fields. What isn't optional has to be there."""
    needed = [name for name in fields if name not in optional]
    return {"bsonType": "object", "required": needed, "properties": fields, "additionalProperties": False}


LINE = {"n": NUMBER, "at": WHEN, "who": TEXT, "text": TEXT}
STEP = record({"id": TEXT, "title": TEXT, "state": {"enum": ["open", "done"]}, "by": TEXT, "at": WHEN}, ("by", "at"))
SHAPES = {
    "runs": record(
        {
            "_id": TEXT,
            "book": TEXT,
            "title": TEXT,
            "state": {"enum": ["open", "closed"]},
            "started": WHEN,
            "steps": {"bsonType": "array", "maxItems": 100, "items": STEP},
            "lines": NUMBER,
            "latest": {"bsonType": "array", "maxItems": 5, "items": record(LINE)},
        }
    ),
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT} | LINE),
}


def connect(name: str = "blazebook") -> Database:
    return MongoClient(URL, tz_aware=True, serverSelectionTimeoutMS=5000)[name]


def deploy(db: Database) -> None:
    """Bring the database into shape. Running it again changes nothing."""
    there = db.list_collection_names()
    for name, shape in SHAPES.items():
        if name not in there:
            db.create_collection(name)
        db.command("collMod", name, validator={"$jsonSchema": shape})
    db.log.create_index({"run": 1, "n": 1}, unique=True)
    for file in sorted(BOOKS.glob("*.json")):
        book = json.loads(file.read_text())
        db.books.replace_one({"_id": book["_id"]}, book, upsert=True)
```
:::

:::solution blazebook/runs.py
```python
"""A run is one use of a book: these steps, ticked by these people, on this day."""

from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.database import Database

SHOWN = 5  # how many lines of the log are copied into the run


class Refused(Exception):
    """You can't do that, and the text says why."""


def now() -> datetime:
    return datetime.now(UTC)


def next_number(db: Database, name: str) -> int:
    row = db.counters.find_one_and_update(
        {"_id": name}, {"$inc": {"last": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return row["last"]


def start(db: Database, book_id: str, title: str, who: str) -> str:
    book = db.books.find_one({"_id": book_id})
    if book is None:
        raise Refused(f"there's no book {book_id}")
    run = f"R-{next_number(db, 'runs'):04}"
    steps = [step | {"state": "open"} for step in book["steps"]]
    head = {"_id": run, "book": book_id, "title": title, "state": "open", "started": now()}
    db.runs.insert_one(head | {"steps": steps, "lines": 0, "latest": []})
    write(db, run, who, f"started from {book_id}")
    return run


def write(db: Database, run: str, who: str, text: str) -> int:
    """Add a line to the log, and keep a copy of the last few in the run."""
    line = {"at": now(), "who": who, "text": text}
    after = db.runs.find_one_and_update(
        {"_id": run},
        [
            {"$set": {"lines": {"$add": ["$lines", 1]}}},
            {
                "$set": {
                    "latest": {"$slice": [{"$concatArrays": ["$latest", [{"n": "$lines"} | literal(line)]]}, -SHOWN]}
                }
            },
        ],
        projection={"lines": 1},
        return_document=ReturnDocument.AFTER,
    )
    if after is None:
        raise Refused(f"there's no run {run}")
    db.log.insert_one({"run": run, "n": after["lines"]} | line)
    return after["lines"]


def literal(values: dict) -> dict:
    """In a pipeline, a text that starts with $ would be read as a field."""
    return {key: {"$literal": value} for key, value in values.items()}


def tick(db: Database, run: str, step: str, who: str) -> None:
    done = db.runs.update_one(
        {"_id": run, "steps": {"$elemMatch": {"id": step, "state": "open"}}},
        {"$set": {"steps.$.state": "done", "steps.$.by": who, "steps.$.at": now()}},
    )
    if not done.matched_count:
        raise Refused(f"{run} has no open step {step}")
    write(db, run, who, f"done: {step}")


def board(db: Database) -> list[dict]:
    """All open runs, with their progress and the last thing that happened."""
    done = {"$filter": {"input": "$steps", "cond": {"$eq": ["$$this.state", "done"]}}}
    return list(
        db.runs.aggregate(
            [
                {"$match": {"state": "open"}},
                {"$sort": {"started": 1, "_id": 1}},
                {
                    "$project": {
                        "title": 1,
                        "done": {"$size": done},
                        "of": {"$size": "$steps"},
                        "last": {"$last": "$latest"},
                    }
                },
            ]
        )
    )


def show(db: Database, run: str) -> dict:
    found = db.runs.find_one({"_id": run})
    if found is None:
        raise Refused(f"there's no run {run}")
    return found


def log(db: Database, run: str, after: int = 0, limit: int = 100) -> list[dict]:
    """The log in order, one page at a time: ask again with the number of the last line you got."""
    return list(db.log.find({"run": run, "n": {"$gt": after}}).sort("n", 1).limit(limit))
```
:::

`tests/__init__.py` is empty.

:::solution tests/test_runs.py
```python
import unittest

from pymongo.errors import WriteError

from blazebook import runs
from blazebook.db import connect, deploy


class Case(unittest.TestCase):
    def setUp(self):
        self.db = connect("blazebook_test")
        self.db.client.drop_database(self.db.name)
        self.addCleanup(self.db.client.close)
        deploy(self.db)


class Runs(Case):
    def test_a_run_has_the_steps_of_its_book(self):
        run = runs.show(self.db, runs.start(self.db, "phishing", "Hana clicked", "hana"))
        self.assertEqual([step["id"] for step in run["steps"]], ["ask", "reset", "mail", "block", "tell"])
        self.assertEqual({step["state"] for step in run["steps"]}, {"open"})

    def test_numbers_go_up(self):
        got = [runs.start(self.db, "phishing", "again", "hana") for _ in range(3)]
        self.assertEqual(got, ["R-0001", "R-0002", "R-0003"])

    def test_a_step_is_ticked_once(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        runs.tick(self.db, run, "ask", "ben")
        with self.assertRaises(runs.Refused):
            runs.tick(self.db, run, "ask", "farah")
        self.assertEqual(runs.show(self.db, run)["steps"][0]["by"], "ben")

    def test_what_is_not_there_is_refused(self):
        for wrong in (
            lambda: runs.start(self.db, "nothing", "x", "hana"),
            lambda: runs.write(self.db, "R-9999", "hana", "x"),
            lambda: runs.show(self.db, "R-9999"),
        ):
            self.assertRaises(runs.Refused, wrong)

    def test_the_run_keeps_the_last_five_lines_and_the_log_keeps_all(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        for n in range(8):
            runs.write(self.db, run, "gate", f"line {n}")
        latest = runs.show(self.db, run)["latest"]
        self.assertEqual([line["text"] for line in latest], [f"line {n}" for n in range(3, 8)])
        whole = runs.log(self.db, run)
        self.assertEqual([line["n"] for line in whole], list(range(1, 10)))
        self.assertEqual([line["n"] for line in runs.log(self.db, run, after=4, limit=2)], [5, 6])
        copy = [{key: line[key] for key in ("n", "at", "who", "text")} for line in whole[-5:]]
        self.assertEqual(copy, latest)

    def test_a_dollar_sign_is_only_text(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        runs.write(self.db, run, "$title", "$lines")
        line = runs.show(self.db, run)["latest"][-1]
        self.assertEqual((line["who"], line["text"]), ("$title", "$lines"))


class Shapes(Case):
    def refused(self, change: dict) -> None:
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        with self.assertRaises(WriteError) as caught:
            self.db.runs.update_one({"_id": run}, change)
        self.assertEqual(caught.exception.code, 121)

    def test_the_database_refuses_what_is_no_run(self):
        self.refused({"$set": {"state": "finished"}})
        self.refused({"$set": {"steps.0.state": "maybe"}})
        self.refused({"$set": {"stat": "closed"}})
        self.refused({"$set": {"started": "2026-12-04"}})
        self.refused({"$unset": {"title": 1}})
        self.refused({"$push": {"latest": {"$each": [{"n": 1}]}}})

    def test_deploy_twice_changes_nothing(self):
        before = self.db.command("listCollections")["cursor"]["firstBatch"]
        deploy(self.db)
        self.assertEqual(self.db.command("listCollections")["cursor"]["firstBatch"], before)
```
:::

`lab/__init__.py` is empty.

:::solution lab/models.py
```python
"""Three ways to store the same runs, and what each question costs.  python -m lab.models"""

import time

from bson import encode
from pymongo.errors import DocumentTooLarge, WriteError

from blazebook.db import connect

LINE = {"n": 0, "at": "2026-12-04T09:00:00Z", "who": "gate", "text": "x" * 250}
STEPS = [{"id": f"s{n}", "title": "Do the next thing on the list", "state": "open"} for n in range(12)]
OPEN, LONG = 50, 20_000


def fill(db) -> None:
    """Fifty open runs with 200 lines each, and one long night with 20,000."""
    for n in range(OPEN):
        lines = [LINE | {"n": i} for i in range(LONG if n == 0 else 200)]
        db.one.insert_one({"_id": n, "state": "open", "steps": STEPS, "log": lines})
        db.split_runs.insert_one({"_id": n, "state": "open"})
        db.split_steps.insert_many([step | {"_id": f"{n}/{step['id']}", "run": n} for step in STEPS])
        db.split_log.insert_many([line | {"run": n} for line in lines])
        db.mixed.insert_one({"_id": n, "state": "open", "steps": STEPS, "latest": lines[-5:]})
    db.split_steps.create_index("run")
    db.split_log.create_index({"run": 1, "n": -1})


NEWEST = [{"$sort": {"n": -1}}, {"$limit": 1}]
LAST_OF = {
    "$lookup": {"from": "split_log", "localField": "_id", "foreignField": "run", "pipeline": NEWEST, "as": "last"}
}
STEPS_OF = {"$lookup": {"from": "split_steps", "localField": "_id", "foreignField": "run", "as": "steps"}}
BOARD = {
    "one document": lambda db: db.one.aggregate([{"$project": {"steps": 1, "last": {"$last": "$log"}}}]),
    "all apart": lambda db: db.split_runs.aggregate([STEPS_OF, LAST_OF]),
    "mixed": lambda db: db.mixed.aggregate([{"$project": {"steps": 1, "last": {"$last": "$latest"}}}]),
}


def add_mixed(db) -> None:
    db.mixed.update_one({"_id": 0}, {"$push": {"latest": {"$each": [LINE], "$slice": -5}}})
    db.split_log.insert_one(LINE | {"run": 0})


ADD = {
    "one document": lambda db: db.one.update_one({"_id": 0}, {"$push": {"log": LINE}}),
    "all apart": lambda db: db.split_log.insert_one(LINE | {"run": 0}),
    "mixed": add_mixed,
}


def cost(db, question, times: int = 40) -> float:
    """The middle one of many tries, in milliseconds."""
    took = []
    for _ in range(times):
        start = time.perf_counter()
        answer = question(db)
        if hasattr(answer, "to_list"):
            answer.to_list()
        took.append((time.perf_counter() - start) * 1000)
    return sorted(took)[times // 2]


def main() -> None:
    db = connect("blazebook_lab")
    db.client.drop_database(db.name)
    fill(db)
    print(f"{'':<14}{'the board':>12}{'add a line to the long run':>30}")
    for name, board in BOARD.items():
        print(f"{name:<14}{cost(db, board):>9.1f} ms{cost(db, ADD[name]):>27.1f} ms")
    print(f"the long run is {len(encode(db.one.find_one({'_id': 0}))) / 1e6:.1f} MB in one document")
    try:
        while True:
            db.one.update_one({"_id": 0}, {"$push": {"log": {"$each": [LINE] * 5000}}})
    except (WriteError, DocumentTooLarge) as error:
        lines = db.one.aggregate([{"$match": {"_id": 0}}, {"$project": {"n": {"$size": "$log"}}}]).next()["n"]
        print(f"after {lines:,} lines: {str(error).split(', full')[0].split(':: ')[-1]}")
    db.client.drop_database(db.name)


main()
```
:::

## Self-check

> [!CHECK]
> - What do you write down before you design a document?
> - When does a list belong inside its parent, and when not?
> - Why is a limit of 16 MB more dangerous than it sounds?
> - What does `additionalProperties: False` catch?

## Checkpoint

You have runs, a board and a log, and a database that knows what they look like. But somebody will improve the phishing book next month. What happens to the runs that were made with the old one? That's F1.2.
