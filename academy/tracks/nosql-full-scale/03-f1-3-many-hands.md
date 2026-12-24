---
title: "F1.3: Many hands on one run"
group: "Level 1: Solid (blazebook)"
summary: Kill the program between two writes and count what's missing, put them into a transaction, and find the kind of mistake that a transaction doesn't stop.
decks: [nosql]
labs: [bash-basics]
tags: [nosql, mongodb, python]
---
## What you'll build

It's the long night. Six people and three programs work on the same run. Somebody's laptop dies, the network is slow, and people click twice. In the morning every line has to be there, once.

In F1.1 a line was written with two updates, one after the other. `lab/crash.py` starts a program that writes lines, kills it, and starts it again, twenty times. Then it counts. First as it was, then as you'll build it now:

```text
$ python -m lab.crash
apart: the run says 7772 lines, the log has 7762
$ python -m lab.crash together
together: the run says 4229 lines, the log has 4229
```

The run speaks of lines that don't exist. That's a loss of evidence, and it's silent. The second program is slower, and you'll see why, but its two numbers are the same.

## What you'll learn

- Transactions in MongoDB, and what they cost
- Requests that can be sent twice
- **Write skew**: two transactions that are both right, and together wrong
- What to do when everybody wants the same document
- Testing with failures that you order from the server

## Step 1: both or nothing

Since version 4, MongoDB can change several documents as one. That needs a replica set, and ours is one, with a single member. In Python, a **session** holds the transaction together:

```python
def together[T](db: Database, work: Callable[[ClientSession], T]) -> T:
    """Everything that `work` writes, or nothing. It may run more than once, so it does nothing but database work."""
    with db.client.start_session() as session:
        return session.with_transaction(work)
```

`with_transaction` starts it, runs your function, and commits. If something collides, it does the whole thing **again**. So your function has to be harmless when it runs twice: nothing but database work in it. No mail, no `print`, no list that you append to.

Every call inside gets `session=session`. If you forget it in one place, that write happens at once and outside, and it stays when everything else is undone. No error tells you.

> [!PITFALL]
> Forgetting `session=` is the most common mistake with transactions in MongoDB. The test for it: order the server to refuse the last write, and look whether the first one is still there. You'll do that in step 5.

And if the program is killed in the middle? Then nobody commits. The server doesn't know that, and keeps the transaction open for a while, 60 seconds by default. As long as it's open, **nobody else can change this run**. Our transactions take a few milliseconds, so `compose.yml` now sets `transactionLifetimeLimitSeconds=5`. That's most of the time that the second program lost above: after each kill, the next one had to wait for the dead one's transaction to end. (For the experiment, the limit is even down to one second.)

## Step 2: clicking twice

Ben ticks a step. The database does it, but the answer gets lost on the way back, because he's on a train. His browser shows an error, and he clicks again. For a tick, he'd now read "ben has already done reset", which is confusing. For a line in the log, it would be there twice.

The cure: every action gets a **key** when it's born, and the key travels with it. The same key again means the same action again:

```python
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
```

It looks for the key first, in the same transaction. If it's there, the work has been done, and the old answer is given again. Who makes the key? Whoever starts the action: the browser when the button is drawn, or a program from what it reports. The alarm system uses the number of its alarm, `alert-77`. It can restart and send everything again.

```python
db.log.create_index({"run": 1, "key": 1}, unique=True)
```

The unique index is the safety net below it. All actions go through `act`, so ticking and skipping have the same protection for free:

```python
def tick(db: Database, run: str, step_id: str, who: str, answer: str = "", key: str = "") -> None:
    step = step_of(db, run, step_id)
    if step["kind"] == "ask" and not answer:
        raise Refused(f"{step_id} needs an answer: {step['title']}")
    if step["kind"] == "choose" and answer not in step["options"]:
        raise Refused(f"{step_id} needs one of: {', '.join(step['options'])}")
    more = {"answer": answer} if answer else {}
    text = f"done: {step_id}" + (f" ({answer})" if answer else "")
    act(db, run, who, text, key, lambda session: finish(db, run, step_id, who, "done", more, session))
```

## Break it: two right things

A book can be retired. Then nobody starts new runs from it, and it can only be retired when no run is open. Two rules:

- **retire**: look for open runs. If there are none, mark the book.
- **start**: look whether the book is marked. If not, add a run.

Each is a transaction. What could go wrong? `lab/skew.py` lets both run at the same time, one line after the other:

```text
$ python -m lab.skew
ben:  how many open runs of phishing? 0
hana: is phishing retired? False
ben:  retires it
hana: starts R-0007
retired: True   open runs: 1
```

A retired book with an open run. Both transactions looked, both saw that all was well, and both were right at that moment. MongoDB shows a transaction the data **as it was when it began** (a snapshot). It stops two transactions that write the **same** document. But Ben wrote to the shelf, and Hana wrote to the runs. They never touched.

This is **write skew**. You'll meet it wherever a rule spans two documents: at least one doctor on duty, no more bookings than rooms, one leader per team.

The cure is to make them touch. Whoever starts a run writes something small to the shelf, even if nobody needs it:

```text
$ python -m lab.skew touch
ben:  how many open runs of phishing? 0
hana: is phishing retired? False
ben:  retires it
hana: WriteConflict ['TransientTransactionError']
retired: True   open runs: 0
```

Now they collide. One of them gets a `WriteConflict`, and `TransientTransactionError` says: try again. `with_transaction` does that, and the second time, Hana sees that the book is retired. In our program the small thing is a counter of runs:

```python
# The $inc is there to touch the shelf: a retire() at the same moment then can't pass unseen.
shelf = db.shelf.find_one_and_update(
    {"_id": book_id}, {"$inc": {"runs": 1}}, upsert=True, return_document=ReturnDocument.AFTER, session=session
)
if shelf.get("retired"):
    raise Refused(f"{book_id} is retired")
```

The comment is important. Without it, somebody will remove this line next year, because "nobody uses that number".

> [!TIP]
> Often there's a simpler cure: put both things into one document. Closing a run needs all steps to be done. Steps are in the run, so one filter is enough, `{"steps.state": {"$ne": "open"}}`, and no other transaction can come between.

## Step 3: the price

`lab/hot.py` lets 1, 5 and 20 threads write lines as fast as they can. On the left they all write to **one** run, on the right each has its own:

```text
$ python -m lab.hot
hands                   one run                a run each
    1      224 per s,     7 ms      212 per s,     8 ms
    5      208 per s,   370 ms      491 per s,    18 ms
   20      124 per s,  2822 ms      434 per s,    88 ms
```

On the right, more hands do more work. On the left, they don't. A transaction that meets another one on the same document stops, waits a bit and starts over, and the unluckiest wait longest. A document that everybody wants is called **hot**.

Is it fast enough? In F1.1 you wrote 500 lines an hour into the table. Even the worst number here is that much **every few seconds**. So yes, and you can stop. That's why you wrote down the numbers: otherwise you'd spend a week on a problem that you don't have.

If a program really has to write a thousand lines, let it send them as one transaction with a thousand lines (practice 2).

## Step 4: close

```python
def close(db: Database, run: str, who: str) -> None:
    """Close a run. Every step has to be done or skipped."""

    def work(session: ClientSession) -> None:
        add_line(db, run, who, "closed", "close", session)
        done = db.runs.update_one(
            {"_id": run, "steps.state": {"$ne": "open"}}, {"$set": {"state": "closed"}}, session=session
        )
        if not done.matched_count:
            left = [step["id"] for step in show(db, run)["steps"] if step["state"] == "open"]
            raise Refused(f"{run} still has open steps: {', '.join(left)}")

    together(db, work)
```

The line "closed" is written first, and then it's checked whether the run may be closed at all. That looks wrong. But if the check fails, `Refused` leaves the transaction, and the line has never been there. Inside a transaction, the order is yours.

And `add_line` asks for a run that's **open**. After closing, nobody can add anything, not even somebody who was half a millisecond too late.

```text
$ python -m blazebook close R-0001
no: R-0001 still has open steps: last, lock, keys, police
$ python -m blazebook retire lost-laptop
no: lost-laptop is in use: R-0001
```

## Step 5: order a failure

How do you test an answer that gets lost? Pulling cables isn't precise enough. MongoDB has a switch for its own tests, `failCommand`. In `compose.yml`, `enableTestCommands=1` turns it on. **Never do that on a real server.**

```python
def test_the_answer_to_a_commit_gets_lost(self):
    lost = {"failCommands": ["commitTransaction"], "closeConnection": True}
    self.db.client.admin.command("configureFailPoint", "failCommand", mode={"times": 1}, data=lost)
    runs.tick(self.db, self.run_id, "reset", "ben")
    self.assertEqual(self.lines()[1:], ["done: reset"])
```

The server gets the commit, and hangs up without an answer. The driver doesn't know whether it worked. It asks again, and since a commit can be repeated safely, there's one line and not two.

And here the insert into the log is refused, and the tick has to disappear as well:

```python
def test_if_the_log_cannot_be_written_nothing_happens(self):
    fail = {"failCommands": ["insert"], "errorCode": 13}
    self.db.client.admin.command("configureFailPoint", "failCommand", mode={"times": 1}, data=fail)
    with self.assertRaises(OperationFailure):
        runs.tick(self.db, self.run_id, "reset", "ben")
    self.assertEqual(runs.step_of(self.db, self.run_id, "reset")["state"], "open")
    self.assertEqual(runs.show(self.db, self.run_id)["lines"], 1)
```

```text
$ python -m unittest 2>&1 | tail -3
Ran 23 tests in 5.670s

OK
```

## Practice

**1.** Hana's program begins a transaction, ticks a step, and then the laptop goes to sleep. What do others see, and for how long?

:::answer
They see the step as open, since nothing was committed. Whoever wants to **change** this run gets a write conflict and tries again. MongoDB ends the transaction by itself, with our setting after about five seconds. So nothing is broken, but the run is blocked until then. With the default it'd be a minute. That's one more reason to do nothing slow inside a transaction, and never to wait for a person in one.
:::

**2.** Write `write_many(db, run, who, texts, key)`, which adds a list of lines in one transaction, and only once per key.

:::solution
```python
def write_many(db: Database, run: str, who: str, texts: list[str], key: str) -> int:
    def work(session: ClientSession) -> int:
        if db.log.find_one({"run": run, "key": f"{key}/0"}, session=session):
            return 0
        for n, text in enumerate(texts):
            add_line(db, run, who, text, f"{key}/{n}", session)
        return len(texts)

    return together(db, work)
```

It's enough to look for the first line, because either all of them are there or none. For thousands of lines, raise the count once with `{"$inc": {"lines": len(texts)}}`, and add the lines with `insert_many`.
:::

**3.** People want to add a step during a run ("call the bank"). Can that collide with somebody who closes the run at the same moment?

:::answer
No, as long as the update has `"state": "open"` in its filter. Both change the same document, so one of them comes first. If the new step comes first, the run has an open step and can't be closed. If the closing comes first, the filter doesn't fit any more, and the person is told that the run is closed.
:::

## The files

`log` has a new field that isn't optional, so begin once more with an empty database (`docker compose down -v`).

:::solution compose.yml
```yaml
services:
  mongo:
    image: mongo:8
    command: --replSet rs0 --bind_ip_all --setParameter enableTestCommands=1 --setParameter transactionLifetimeLimitSeconds=5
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
show RUN                    one run and its steps
tick RUN STEP [ANSWER]      a step is done
skip RUN STEP WHY           a step isn't needed
close RUN                   everything's done
retire BOOK                 no new runs from this book
write RUN TEXT              add a line to the log
log RUN                     read the log
"""

import json
import os
import sys
from pathlib import Path

from . import books, runs
from .db import connect, deploy, now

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


def main(command: str = "", *args: str) -> None:
    db, who = connect(), os.environ.get("USER_NAME", "hana")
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
            print(runs.start(db, book, title, who))
        case ["board"]:
            for run in runs.board(db):
                last = run["last"]
                print(f"{run['_id']}  {run['done']}/{run['of']}  {run['title']:<28}  {last['who']}: {last['text']}")
        case ["show", run]:
            print_run(runs.show(db, run))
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
            for line in runs.log(db, run):
                print(f"{line['n']:>4}  {line['who']:<6}  {line['text']}")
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

URL = os.environ.get("BLAZEBOOK_DB", "mongodb://127.0.0.1:27031/?directConnection=true")
STARTERS = Path(__file__).parent.parent / "books"


def connect(name: str = "blazebook") -> Database:
    return MongoClient(URL, tz_aware=True, serverSelectionTimeoutMS=5000)[name]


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
    for file in sorted(STARTERS.glob("*.json")):
        draft = json.loads(file.read_text())
        if not db.books.find_one({"book": draft["book"]}):
            books.publish(db, draft, "deploy", now())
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

SHOWN = 5  # how many lines of the log are copied into the run


def together[T](db: Database, work: Callable[[ClientSession], T]) -> T:
    """Everything that `work` writes, or nothing. It may run more than once, so it does nothing but database work."""
    with db.client.start_session() as session:
        return session.with_transaction(work)


def next_number(db: Database, name: str) -> int:
    row = db.counters.find_one_and_update(
        {"_id": name}, {"$inc": {"last": 1}}, upsert=True, return_document=ReturnDocument.AFTER
    )
    return row["last"]


def start(db: Database, book_id: str, title: str, who: str) -> str:
    book = newest(db, book_id)
    run = f"R-{next_number(db, 'runs'):04}"
    steps = [step | {"state": "open"} for step in book["steps"]]
    head = {"_id": run, "book": book_id, "version": book["version"], "title": title, "state": "open", "started": now()}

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
            {"$set": {"lines": {"$add": ["$lines", 1]}}},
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
            {"_id": run, "steps.state": {"$ne": "open"}}, {"$set": {"state": "closed"}}, session=session
        )
        if not done.matched_count:
            left = [step["id"] for step in show(db, run)["steps"] if step["state"] == "open"]
            raise Refused(f"{run} still has open steps: {', '.join(left)}")

    together(db, work)


def board(db: Database) -> list[dict]:
    """All open runs, with their progress and the last thing that happened."""
    done = {"$filter": {"input": "$steps", "cond": {"$ne": ["$$this.state", "open"]}}}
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
        }
    ),
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT, "key": TEXT} | LINE),
    "shelf": record({"_id": TEXT, "runs": NUMBER, "retired": {"bsonType": "bool"}}, ("runs", "retired")),
}
```
:::

:::solution tests/test_together.py
```python
import threading

from pymongo.errors import OperationFailure

from blazebook import books, runs

from .base import Case


def crowd(count: int, work) -> list:
    """Run work(n) in many threads at once. Returns what each one got, or the Refused it raised."""
    got = [None] * count

    def one(n: int) -> None:
        try:
            got[n] = work(n)
        except books.Refused as why:
            got[n] = why

    threads = [threading.Thread(target=one, args=[n]) for n in range(count)]
    [thread.start() for thread in threads]
    [thread.join() for thread in threads]
    return got


class Together(Case):
    def setUp(self):
        super().setUp()
        self.run_id = runs.start(self.db, "phishing", "Hana clicked", "hana")

    def lines(self) -> list[str]:
        return [line["text"] for line in runs.log(self.db, self.run_id)]

    def test_if_the_log_cannot_be_written_nothing_happens(self):
        fail = {"failCommands": ["insert"], "errorCode": 13}
        self.db.client.admin.command("configureFailPoint", "failCommand", mode={"times": 1}, data=fail)
        with self.assertRaises(OperationFailure):
            runs.tick(self.db, self.run_id, "reset", "ben")
        self.assertEqual(runs.step_of(self.db, self.run_id, "reset")["state"], "open")
        self.assertEqual(runs.show(self.db, self.run_id)["lines"], 1)

    def test_the_answer_to_a_commit_gets_lost(self):
        lost = {"failCommands": ["commitTransaction"], "closeConnection": True}
        self.db.client.admin.command("configureFailPoint", "failCommand", mode={"times": 1}, data=lost)
        runs.tick(self.db, self.run_id, "reset", "ben")
        self.assertEqual(self.lines()[1:], ["done: reset"])

    def test_the_same_key_counts_once(self):
        got = crowd(10, lambda n: runs.write(self.db, self.run_id, "gate", "door open", key="alert-77"))
        self.assertEqual(got, [2] * 10)
        runs.tick(self.db, self.run_id, "reset", "ben", key="click-1")
        runs.tick(self.db, self.run_id, "reset", "ben", key="click-1")
        self.assertEqual(self.lines()[1:], ["door open", "done: reset"])

    def test_twenty_people_tick_one_step(self):
        got = crowd(20, lambda n: runs.tick(self.db, self.run_id, "reset", f"p{n}"))
        self.assertEqual(sum(why is None for why in got), 1)
        self.assertEqual(self.lines()[1:], ["done: reset"])

    def test_no_number_is_missing_and_the_copy_is_right(self):
        crowd(20, lambda n: runs.write(self.db, self.run_id, f"p{n}", f"line {n}"))
        whole = runs.log(self.db, self.run_id)
        self.assertEqual([line["n"] for line in whole], list(range(1, 22)))
        self.assertEqual([line["text"] for line in runs.show(self.db, self.run_id)["latest"]], self.lines()[-5:])

    def finish_all(self) -> None:
        for step in runs.show(self.db, self.run_id)["steps"]:
            runs.skip(self.db, self.run_id, step["id"], "ben", "a drill")

    def test_close(self):
        with self.assertRaisesRegex(books.Refused, "still has open steps: when"):
            runs.close(self.db, self.run_id, "ben")
        self.assertEqual(len(self.lines()), 1)
        self.finish_all()
        runs.close(self.db, self.run_id, "ben")
        for late in (
            lambda: runs.write(self.db, self.run_id, "ben", "one more thing"),
            lambda: runs.close(self.db, self.run_id, "farah"),
        ):
            with self.assertRaisesRegex(books.Refused, "is closed"):
                late()

    def test_a_retired_book_has_no_open_run(self):
        with self.assertRaisesRegex(books.Refused, "in use: R-0001"):
            runs.retire(self.db, "phishing")
        for n in range(15):
            book = f"drill-{n}"
            draft = {"book": book, "version": 0, "title": "x", "steps": [{"id": "a", "kind": "do", "title": "x"}]}
            books.publish(self.db, draft, "ben", runs.now())
            start = lambda who, book=book: runs.start(self.db, book, "x", f"p{who}")
            crowd(4, lambda n, start=start, book=book: start(n) if n else runs.retire(self.db, book))
            retired = bool(self.db.shelf.count_documents({"_id": book, "retired": True}))
            self.assertNotEqual(retired, bool(self.db.runs.count_documents({"book": book, "state": "open"})), book)
```
:::

:::solution lab/crash.py
```python
"""Kill a program again and again while it writes, then count.  python -m lab.crash [together]"""

import signal
import subprocess
import sys
import time

from blazebook import runs
from blazebook.db import connect, deploy, now

NAME = "blazebook_lab"


def in_two_steps(db, run: str, who: str, text: str) -> None:
    """How it was until F1.2: first the run, then the log."""
    line = {"at": now(), "who": who, "text": text}
    n = db.runs.find_one_and_update({"_id": run}, {"$inc": {"lines": 1}})["lines"] + 1
    db.log.insert_one({"run": run, "n": n, "key": str(n)} | line)


def main(how: str = "apart") -> None:
    db = connect(NAME)
    if how.startswith("writer-"):
        write = runs.write if how == "writer-together" else in_two_steps
        while True:
            write(db, "R-0001", "gate", "one more")
    db.client.drop_database(NAME)
    db.client.admin.command("setParameter", 1, transactionLifetimeLimitSeconds=1)
    deploy(db)
    runs.start(db, "phishing", "A long night", "hana")
    for n in range(20):
        writer = subprocess.Popen([sys.executable, "-m", "lab.crash", f"writer-{how}"])
        time.sleep(1.5 + n * 0.0007)
        writer.send_signal(signal.SIGKILL)
        writer.wait()
    time.sleep(3)
    db.client.admin.command("setParameter", 1, transactionLifetimeLimitSeconds=5)
    said, there = runs.show(db, "R-0001")["lines"], db.log.count_documents({"run": "R-0001"})
    print(f"{how}: the run says {said} lines, the log has {there}")
    db.client.drop_database(NAME)


main(*sys.argv[1:])
```
:::

:::solution lab/hot.py
```python
"""Many hands on one run, or on many.  python -m lab.hot"""

import threading
import time

from blazebook import runs
from blazebook.db import connect, deploy

SECONDS = 4


def crowd(db, hands: int, names: list[str]) -> tuple[int, float]:
    """How many lines a second, and the slowest one of a hundred."""
    took, end = [], time.perf_counter() + SECONDS

    def work(n: int) -> None:
        while (begin := time.perf_counter()) < end:
            runs.write(db, names[n % len(names)], f"hand{n}", "one more")
            took.append(time.perf_counter() - begin)

    threads = [threading.Thread(target=work, args=[n]) for n in range(hands)]
    [thread.start() for thread in threads]
    [thread.join() for thread in threads]
    return round(len(took) / SECONDS), sorted(took)[len(took) * 99 // 100] * 1000


db = connect("blazebook_lab")
db.client.drop_database(db.name)
deploy(db)
names = [runs.start(db, "phishing", f"run {n}", "hana") for n in range(20)]
print(f"{'hands':>5}  {'one run':>24}  {'a run each':>24}")
for hands in (1, 5, 20):
    one, each = crowd(db, hands, names[:1]), crowd(db, hands, names)
    print(f"{hands:>5}" + "".join(f"  {rate:>7} per s, {slow:>5.0f} ms" for rate, slow in (one, each)))
for name in names:
    assert runs.show(db, name)["lines"] == db.log.count_documents({"run": name})
db.client.drop_database(db.name)
```
:::

:::solution lab/skew.py
```python
"""Two transactions that are both right, and together wrong.  python -m lab.skew [touch]"""

import sys

from pymongo.errors import OperationFailure

from blazebook.db import connect


def main(touch: str = "") -> None:
    db = connect("blazebook_lab")
    db.client.drop_database(db.name)
    db.shelf.insert_one({"_id": "phishing"})
    db.create_collection("runs")
    with db.client.start_session() as ben, db.client.start_session() as hana:
        ben.start_transaction()
        hana.start_transaction()
        print("ben:  how many open runs of phishing?", db.runs.count_documents({"book": "phishing"}, session=ben))
        print("hana: is phishing retired?", "retired" in db.shelf.find_one({"_id": "phishing"}, session=hana))
        try:
            db.shelf.update_one({"_id": "phishing"}, {"$set": {"retired": True}}, session=ben)
            print("ben:  retires it")
            if touch:
                db.shelf.update_one({"_id": "phishing"}, {"$inc": {"runs": 1}}, session=hana)
            db.runs.insert_one({"_id": "R-0007", "book": "phishing"}, session=hana)
            print("hana: starts R-0007")
            hana.commit_transaction()
        except OperationFailure as error:
            print("hana:", error.details["codeName"], error.details["errorLabels"])
        ben.commit_transaction()
    print("retired:", db.shelf.find_one()["retired"], "  open runs:", db.runs.count_documents({}))
    db.client.drop_database(db.name)


main(*sys.argv[1:])
```
:::

Not needed any more: `lab/borrowed.py`.

## Self-check

> [!CHECK]
> - Why may the function inside `with_transaction` run twice, and what does that forbid?
> - Who makes the key of an action, and when?
> - Two transactions, no error, and the rule is broken: how?
> - When is a hot document a problem, and when not?

## Checkpoint

Every line is there once, and the rules hold when everybody works at the same time. After two years, there are 200,000 runs. "Didn't we have that in Oslo once?" In F1.4 you'll find it.
