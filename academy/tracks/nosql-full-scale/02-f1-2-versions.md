---
title: "F1.2: A book that changes, runs that don't"
group: "Level 1: Solid (blazebook)"
summary: Keep every version of a book, give each run its own copy, let two people edit at once without losing work, and describe steps of different kinds.
decks: [nosql]
labs: [bash-basics]
tags: [nosql, mongodb, python]
---
## What you'll build

Books get better. After every incident somebody says "we should have asked that first". In this lesson anybody can change a book, and nothing that has already happened changes with it.

```text
$ python -m blazebook edit phishing > mine.json
```
```text
$ python -m blazebook publish mine.json
phishing is now at version 2
$ python -m blazebook changes phishing 1 2
~ reset: Reset the password, end all sessions
+ rules: Look for mail rules that forward everything
$ python -m blazebook shelf
lost-laptop  version 1  A laptop is lost or stolen
phishing     version 2  Somebody clicked a link
```

And if Ben has also been editing since this morning, and publishes after you:

```text
$ USER_NAME=ben python -m blazebook publish mine.json
no: hana has published version 2 of phishing in the meantime.
    Look at it with: changes phishing 1 2
```

## What you'll learn

- When to copy data on purpose, and what goes wrong if you don't
- Versions that never change, with one write for each
- Editing without locks: **optimistic concurrency**
- Documents of different kinds in one list, checked by the database and explained to people

## Break it: a run that points at its book

In F1.1 you copied the steps into the run. Isn't that wasteful? The steps are in the book already. A run could hold the name of the book and the numbers of the finished steps. `lab/borrowed.py` does that:

```text
$ python -m lab.borrowed
R-0001, 2026-06-04:
  [x] Reset the password
  [x] Block the address

In November somebody improves the book.

R-0001, 2026-06-04:
  [x] Reset the password
  [x] End all sessions
  [ ] Block the address
```

Read the second report again. It says that in June, somebody ended all sessions. **Nobody did.** The step didn't exist. And the address that was really blocked is now shown as open. There's no error anywhere. If a customer or a court asks what you did that night, you'll show them this.

So this copy isn't waste. Ask yourself: if the original changes, should this change too?

| Data | The original changes | So |
|---|---|---|
| the steps of a run | the run must stay as it was | copy, and never update |
| the last five lines | they have to follow the log | copy, and keep it right (F1.3) |
| the name of a colleague on the board | it should follow | point to it, or accept that it's old for a while |

The first kind is a **snapshot**. An invoice has the same: it keeps the price of the day, whatever the product costs today.

## Step 1: every version stays

Where do the old versions go? You could change the book, and move the old text to a second collection. Those are two writes, and a program can die between them. Here's a design with only one. **A version is a document, and it's never changed.** Whoever edits version 3 adds version 4. The newest version is the one with the highest number:

```python
def newest(db: Database, book: str) -> dict:
    found = db.books.find_one({"book": book}, sort={"version": -1})
    if found is None:
        raise Refused(f"there's no book {book}")
    return found
```

With an index on `book` and `version` (from high to low), this reads one entry and one document, no matter how many versions there are. The list of all books uses the same order and takes the first of each:

```python
def shelf(db: Database) -> list[dict]:
    """The newest version of every book."""
    first = {"_id": "$book", "version": {"$first": "$version"}, "title": {"$first": "$title"}}
    return list(db.books.aggregate([{"$sort": {"book": 1, "version": -1}}, {"$group": first}, {"$sort": {"_id": 1}}]))
```

A run now holds the book's name, the version **and** the copy of the steps. With the version you can say which text was used, and with the copy you don't have to look.

## Step 2: two people, one book

Hana and Ben both open version 2 in the morning. Hana publishes at eleven. Ben publishes at noon, and his text knows nothing of Hana's changes. If the program just saves it, her work is gone, and nobody gets an error. This is called a **lost update**.

You could lock the book while somebody edits. Then somebody goes on holiday with the editor open.

The better way: everybody may edit, and whoever saves has to say **which version they started from**. `edit` writes that number into the file. `publish` adds one and tries to insert. This index does the rest:

```python
db.books.create_index({"book": 1, "version": -1}, unique=True)
```

There can be only one version 3 of a book. The second one to arrive gets an error from the database, even if both arrive in the same millisecond:

```python
def publish(db: Database, draft: dict, who: str, at: datetime) -> int:
    """Make the draft the next version. draft["version"] is the one it was made from."""
    if wrong := problems(draft):
        raise Refused("\n    ".join(["this book can't be published:", *wrong]))
    book, version = draft["book"], draft["version"] + 1
    if version > 1:
        one(db, book, version - 1)
    try:
        db.books.insert_one(draft | {"version": version, "by": who, "at": at})
    except DuplicateKeyError:
        other = one(db, book, version)
        raise Refused(
            f"{other['by']} has published version {version} of {book} in the meantime.\n"
            f"    Look at it with: changes {book} {version - 1} {version}"
        ) from None
    return version
```

Look at what Ben is told: who was faster, and how to see the difference. "Conflict, please try again" would be true too, but he couldn't do anything with it.

> [!NOTE]
> This is **optimistic concurrency**: hope that nobody else is there, and check at the end. It fits whenever clashes are rare. A web page does the same with a hidden field, and an API with the headers `ETag` and `If-Match`.

The test sends twenty editors at once, and asks for exactly one winner.

`one(...)` in front of the insert has its own reason. Without it, somebody could publish version 7 when there are only two, and leave a hole.

## Step 3: four kinds of steps

A list of things to tick is too simple. Some steps ask a question, and the answer belongs into the run. Some have a choice. Some just wait:

```json
{ "id": "when", "kind": "ask", "title": "What did they click, and when?" }
{ "id": "typed", "kind": "choose", "title": "Did they type a password?", "options": ["yes", "no", "not sure"] }
{ "id": "look", "kind": "wait", "title": "Look for new logins", "minutes": 60 }
```

In tables this is awkward: one wide table where most columns are empty, or a table per kind and a join. In a document each step simply has the fields of its kind. The word for it is **polymorphic**. The field `kind` says how to read the rest.

But "each step has its own fields" must not become "each step has any fields". One table in Python says what belongs to which kind:

```python
# Each kind of step has its own fields, besides the three that all of them have.
KINDS = {
    "do": {},
    "ask": {},
    "choose": {"options": many(TEXT, 10) | {"minItems": 2, "uniqueItems": True}},
    "wait": {"minutes": {"bsonType": "int", "minimum": 1}},
}
DONE = {"state": {"enum": ["open", "done", "skipped"]}, "by": TEXT, "at": WHEN, "answer": TEXT}
```

And `oneOf` turns it into a rule for the database: a step has to fit **exactly one** of these shapes.

```python
def steps(more: dict) -> dict:
    """A list of steps. Each one has to fit exactly one of the kinds."""
    kinds = [
        record({"id": TEXT, "title": TEXT, "kind": {"enum": [kind]}} | own | more, ("by", "at", "answer"))
        for kind, own in KINDS.items()
    ]
    return many({"oneOf": kinds}, 100) | {"minItems": 1}
```

## Step 4: an error that helps

MongoDB refuses a wrong book, but the message is for programmers. `Document failed validation`, and then a page of nested details with four attempts to match four kinds. So check in Python first, in the words of the person who edits:

```text
$ python -m blazebook publish wrong.json
no: this book can't be published:
    step 2 (typed): options is missing
    step 3 (reset): the kind has to be one of do, ask, choose, wait
    step 7 (look): a step of kind wait has no options
```

It lists **everything** that's wrong, not just the first thing. Nobody likes to correct a file five times.

Then why keep the rule in the database? Because this check only runs when somebody uses this program. A script, a colleague with `mongosh` and next year's program go past it.

Two places with the same rule drift apart, so a test holds them together. It takes wrong steps and asks both:

```python
def test_the_program_and_the_database_refuse_the_same(self):
    wrong = [
        {"id": "x", "kind": "dance", "title": "x"},
        {"id": "x", "kind": "do"},
        {"id": "x", "kind": "choose", "title": "x"},
        {"id": "x", "kind": "do", "title": "x", "options": ["a", "b"]},
        {"id": "x", "kind": "wait", "title": "x"},
    ]
    for step in wrong:
        draft = self.draft() | {"steps": [step]}
        with self.subTest(step=step):
            self.assertEqual(len(books.problems(draft)), 1)
            with self.assertRaises(WriteError):
                self.db.books.insert_one(draft | {"version": 2, "by": "ben", "at": now()})
    self.assertEqual(books.problems(self.draft()), [])
```

## Step 5: ticking with an answer

`tick` looks at the kind first. A question needs an answer, and a choice needs one of its options. What's done and what's skipped go through the same small function:

```python
def finish(db: Database, run: str, step_id: str, who: str, state: str, more: dict) -> None:
    """Take a step from open to done or skipped. Only one person can."""
    values = {"state": state, "by": who, "at": now()} | more
    done = db.runs.update_one(
        {"_id": run, "steps": {"$elemMatch": {"id": step_id, "state": "open"}}},
        {"$set": {f"steps.$.{name}": value for name, value in values.items()}},
    )
    if not done.matched_count:
        step = step_of(db, run, step_id)
        raise Refused(f"{step['by']} has already done {step_id}")
```

A skipped step needs a reason, which is stored as its answer. "We didn't do this" and "we forgot this" look the same afterwards, unless somebody wrote it down.

```text
$ python -m blazebook tick R-0001 typed
no: typed needs one of: yes, no, not sure
$ python -m blazebook tick R-0001 typed yes
$ python -m blazebook skip R-0001 look "her account is locked"
$ python -m blazebook show R-0001
R-0001  Mira clicked a link  (open, phishing version 1)
  [ ] when    What did they click, and when?
  [x] typed   Did they type a password?  (hana: yes)
  [ ] reset   Reset the password and end all sessions
  [ ] mail    Find everybody else who got the same mail
  [ ] block   Block the address at the proxy
  [-] look    Look for new logins  (hana: her account is locked)
$ python -m unittest 2>&1 | tail -3
Ran 16 tests in 2.612s

OK
```

## Practice

**1.** `changes` finds out that a step was moved, but it says only "the order is different". Why does it compare steps by `id` and not by their place in the list?

:::answer
If somebody adds a step at the top, every other step has a new place. Compared by place, all of them would look changed. An id that never changes is what makes "the same step" mean something. It's also why `borrowed.py` told nonsense: its ids were the places.
:::

**2.** Somebody finds a typing error in version 4 and wants to correct it "without making a new version for nothing". What do you say?

:::answer
Make a new version. As soon as one document may be changed "only this once", nobody can be sure any more that version 4 is what the runs of version 4 were made from. Versions cost nothing: a book is two kilobytes.
:::

**3.** Write `back_to(db, book, version, who)`, which makes an old version the newest one again, without deleting anything.

:::solution
```python
def back_to(db: Database, book: str, version: int, who: str, at: datetime) -> int:
    old, last = one(db, book, version), newest(db, book)
    draft = {"book": book, "version": last["version"], "title": old["title"], "steps": old["steps"]}
    return publish(db, draft, who, at)
```

It publishes the old text as a new version. The versions in between stay, and so does the fact that somebody went back.
:::

## The files

The fields of a book have changed, so begin with an empty database: `docker compose down -v`, `docker compose up -d --wait`, and then `python -m blazebook deploy`. From F1.4 on, you'll keep your data and change it in place.

:::solution books/lost-laptop.json
```json
{
  "book": "lost-laptop",
  "version": 0,
  "title": "A laptop is lost or stolen",
  "steps": [
    { "id": "last", "kind": "ask", "title": "When and where was it last seen?" },
    { "id": "lock", "kind": "do", "title": "Lock it from the management console" },
    { "id": "keys", "kind": "do", "title": "Replace the keys and certificates that were on it" },
    { "id": "police", "kind": "ask", "title": "What's the number of the police report?" }
  ]
}
```
:::

:::solution books/phishing.json
```json
{
  "book": "phishing",
  "version": 0,
  "title": "Somebody clicked a link",
  "steps": [
    { "id": "when", "kind": "ask", "title": "What did they click, and when?" },
    { "id": "typed", "kind": "choose", "title": "Did they type a password?", "options": ["yes", "no", "not sure"] },
    { "id": "reset", "kind": "do", "title": "Reset the password and end all sessions" },
    { "id": "mail", "kind": "do", "title": "Find everybody else who got the same mail" },
    { "id": "block", "kind": "do", "title": "Block the address at the proxy" },
    { "id": "look", "kind": "wait", "title": "Look for new logins", "minutes": 60 }
  ]
}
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

:::solution blazebook/books.py
```python
"""Books and their versions. A version never changes: whoever edits a book publishes the next one."""

from datetime import datetime

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from .shapes import KINDS

COMMON = {"id", "kind", "title"}


class Refused(Exception):
    """You can't do that, and the text says why."""


def newest(db: Database, book: str) -> dict:
    found = db.books.find_one({"book": book}, sort={"version": -1})
    if found is None:
        raise Refused(f"there's no book {book}")
    return found


def one(db: Database, book: str, version: int) -> dict:
    found = db.books.find_one({"book": book, "version": version})
    if found is None:
        raise Refused(f"there's no version {version} of {book}")
    return found


def shelf(db: Database) -> list[dict]:
    """The newest version of every book."""
    first = {"_id": "$book", "version": {"$first": "$version"}, "title": {"$first": "$title"}}
    return list(db.books.aggregate([{"$sort": {"book": 1, "version": -1}}, {"$group": first}, {"$sort": {"_id": 1}}]))


def problems(draft: dict) -> list[str]:
    """What a person has to correct before this can be published."""
    wrong, seen = [], set()
    for n, step in enumerate(draft["steps"], 1):
        where = f"step {n} ({step.get('id', 'no id')})"
        if step.get("kind") not in KINDS:
            wrong.append(f"{where}: the kind has to be one of {', '.join(KINDS)}")
            continue
        fields = COMMON | KINDS[step["kind"]].keys()
        wrong += [f"{where}: {name} is missing" for name in sorted(fields - step.keys())]
        wrong += [f"{where}: a step of kind {step['kind']} has no {name}" for name in sorted(step.keys() - fields)]
        if step.get("id") in seen:
            wrong.append(f"{where}: there's another step with this id")
        seen.add(step.get("id"))
    return wrong


def publish(db: Database, draft: dict, who: str, at: datetime) -> int:
    """Make the draft the next version. draft["version"] is the one it was made from."""
    if wrong := problems(draft):
        raise Refused("\n    ".join(["this book can't be published:", *wrong]))
    book, version = draft["book"], draft["version"] + 1
    if version > 1:
        one(db, book, version - 1)
    try:
        db.books.insert_one(draft | {"version": version, "by": who, "at": at})
    except DuplicateKeyError:
        other = one(db, book, version)
        raise Refused(
            f"{other['by']} has published version {version} of {book} in the meantime.\n"
            f"    Look at it with: changes {book} {version - 1} {version}"
        ) from None
    return version


def changes(old: dict, new: dict) -> list[str]:
    """What's different, step by step. Steps are the same if their id is the same."""
    before, after = ({step["id"]: step for step in book["steps"]} for book in (old, new))
    lines = [f"- {id}: {step['title']}" for id, step in before.items() if id not in after]
    for id, step in after.items():
        if id not in before:
            lines.append(f"+ {id}: {step['title']}")
        elif step != before[id]:
            lines.append(f"~ {id}: {step['title']}")
    if [id for id in before if id in after] != [id for id in after if id in before]:
        lines.append("the order is different")
    return lines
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

from pymongo import ReturnDocument
from pymongo.database import Database

from .books import Refused, newest
from .db import now

SHOWN = 5  # how many lines of the log are copied into the run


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
    db.runs.insert_one(head | {"steps": steps, "lines": 0, "latest": []})
    write(db, run, who, f"started from {book_id}, version {book['version']}")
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


def step_of(db: Database, run: str, step_id: str) -> dict:
    for step in show(db, run)["steps"]:
        if step["id"] == step_id:
            return step
    raise Refused(f"{run} has no step {step_id}")


def finish(db: Database, run: str, step_id: str, who: str, state: str, more: dict) -> None:
    """Take a step from open to done or skipped. Only one person can."""
    values = {"state": state, "by": who, "at": now()} | more
    done = db.runs.update_one(
        {"_id": run, "steps": {"$elemMatch": {"id": step_id, "state": "open"}}},
        {"$set": {f"steps.$.{name}": value for name, value in values.items()}},
    )
    if not done.matched_count:
        step = step_of(db, run, step_id)
        raise Refused(f"{step['by']} has already done {step_id}")


def tick(db: Database, run: str, step_id: str, who: str, answer: str = "") -> None:
    step = step_of(db, run, step_id)
    if step["kind"] == "ask" and not answer:
        raise Refused(f"{step_id} needs an answer: {step['title']}")
    if step["kind"] == "choose" and answer not in step["options"]:
        raise Refused(f"{step_id} needs one of: {', '.join(step['options'])}")
    finish(db, run, step_id, who, "done", {"answer": answer} if answer else {})
    write(db, run, who, f"done: {step_id}" + (f" ({answer})" if answer else ""))


def skip(db: Database, run: str, step_id: str, who: str, why: str) -> None:
    finish(db, run, step_id, who, "skipped", {"answer": why})
    write(db, run, who, f"skipped: {step_id} ({why})")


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
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT} | LINE),
}
```
:::

:::solution tests/base.py
```python
import unittest

from blazebook.db import connect, deploy


class Case(unittest.TestCase):
    def setUp(self):
        self.db = connect("blazebook_test")
        self.db.client.drop_database(self.db.name)
        self.addCleanup(self.db.client.close)
        deploy(self.db)
```
:::

:::solution tests/test_books.py
```python
import copy
import threading

from pymongo.errors import WriteError

from blazebook import books, runs
from blazebook.db import now

from .base import Case


class Books(Case):
    def draft(self) -> dict:
        found = books.newest(self.db, "phishing")
        return {key: found[key] for key in ("book", "version", "title", "steps")}

    def test_a_run_keeps_the_version_it_started_with(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        draft = self.draft()
        del draft["steps"][0]
        self.assertEqual(books.publish(self.db, draft, "ben", now()), 2)
        old, new = runs.show(self.db, run), runs.show(self.db, runs.start(self.db, "phishing", "Again", "hana"))
        self.assertEqual((old["version"], len(old["steps"])), (1, 6))
        self.assertEqual((new["version"], len(new["steps"])), (2, 5))

    def test_of_many_editors_one_wins(self):
        draft, won, lost = self.draft(), [], []

        def edit(who: str) -> None:
            try:
                books.publish(self.db, draft | {"title": f"by {who}"}, who, now())
                won.append(who)
            except books.Refused as why:
                lost.append(str(why))

        crowd = [threading.Thread(target=edit, args=[f"editor{n}"]) for n in range(20)]
        [thread.start() for thread in crowd]
        [thread.join() for thread in crowd]
        self.assertEqual((len(won), len(lost)), (1, 19))
        self.assertEqual(books.newest(self.db, "phishing")["title"], f"by {won[0]}")
        self.assertTrue(all(why.startswith(won[0]) for why in lost))

    def test_no_version_is_left_out(self):
        with self.assertRaises(books.Refused):
            books.publish(self.db, self.draft() | {"version": 7}, "ben", now())

    def test_the_program_and_the_database_refuse_the_same(self):
        wrong = [
            {"id": "x", "kind": "dance", "title": "x"},
            {"id": "x", "kind": "do"},
            {"id": "x", "kind": "choose", "title": "x"},
            {"id": "x", "kind": "do", "title": "x", "options": ["a", "b"]},
            {"id": "x", "kind": "wait", "title": "x"},
        ]
        for step in wrong:
            draft = self.draft() | {"steps": [step]}
            with self.subTest(step=step):
                self.assertEqual(len(books.problems(draft)), 1)
                with self.assertRaises(WriteError):
                    self.db.books.insert_one(draft | {"version": 2, "by": "ben", "at": now()})
        self.assertEqual(books.problems(self.draft()), [])

    def test_the_same_id_twice(self):
        draft = self.draft()
        draft["steps"].append(draft["steps"][0])
        self.assertEqual(books.problems(draft), ["step 7 (when): there's another step with this id"])

    def test_changes(self):
        old, new = self.draft(), copy.deepcopy(self.draft())
        new["steps"][2]["title"] = "Reset it"
        new["steps"][3:5] = [new["steps"][4], {"id": "call", "kind": "do", "title": "Call them"}]
        self.assertEqual(
            books.changes(old, new),
            ["- mail: Find everybody else who got the same mail", "~ reset: Reset it", "+ call: Call them"],
        )
        new["steps"].reverse()
        self.assertIn("the order is different", books.changes(old, new))
        self.assertEqual(books.changes(old, old), [])

    def test_the_shelf_shows_the_newest(self):
        books.publish(self.db, self.draft() | {"title": "Better"}, "ben", now())
        got = [(book["_id"], book["version"], book["title"]) for book in books.shelf(self.db)]
        self.assertEqual(got, [("lost-laptop", 1, "A laptop is lost or stolen"), ("phishing", 2, "Better")])
```
:::

:::solution tests/test_runs.py
```python
from pymongo.errors import WriteError

from blazebook import runs
from blazebook.books import Refused
from blazebook.db import deploy

from .base import Case


class Runs(Case):
    def test_a_run_has_the_steps_of_its_book(self):
        run = runs.show(self.db, runs.start(self.db, "phishing", "Hana clicked", "hana"))
        self.assertEqual([step["id"] for step in run["steps"]], ["when", "typed", "reset", "mail", "block", "look"])
        self.assertEqual({step["state"] for step in run["steps"]}, {"open"})

    def test_numbers_go_up(self):
        got = [runs.start(self.db, "phishing", "again", "hana") for _ in range(3)]
        self.assertEqual(got, ["R-0001", "R-0002", "R-0003"])

    def test_a_step_is_ticked_once(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        runs.tick(self.db, run, "reset", "ben")
        with self.assertRaises(Refused):
            runs.tick(self.db, run, "reset", "farah")
        self.assertEqual(runs.show(self.db, run)["steps"][2]["by"], "ben")

    def test_questions_need_answers(self):
        run = runs.start(self.db, "phishing", "Hana clicked", "hana")
        for step, answer in (("when", ""), ("typed", ""), ("typed", "maybe"), ("nothing", "yes")):
            with self.subTest(step=step, answer=answer), self.assertRaises(Refused):
                runs.tick(self.db, run, step, "ben", answer)
        runs.tick(self.db, run, "typed", "ben", "yes")
        runs.skip(self.db, run, "look", "ben", "it was a test")
        steps = {step["id"]: step for step in runs.show(self.db, run)["steps"]}
        self.assertEqual((steps["typed"]["answer"], steps["look"]["state"]), ("yes", "skipped"))

    def test_what_is_not_there_is_refused(self):
        for wrong in (
            lambda: runs.start(self.db, "nothing", "x", "hana"),
            lambda: runs.write(self.db, "R-9999", "hana", "x"),
            lambda: runs.show(self.db, "R-9999"),
        ):
            self.assertRaises(Refused, wrong)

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

:::solution lab/borrowed.py
```python
"""A run that only points at its book, and what happens to it later.  python -m lab.borrowed"""

from blazebook.db import connect


def report(db, run_id: str) -> None:
    run = db.runs.find_one({"_id": run_id})
    book = db.books.find_one({"_id": run["book"]})
    print(f"{run_id}, {run['day']}:")
    for step in book["steps"]:
        print(f"  [{'x' if step['id'] in run['done'] else ' '}] {step['title']}")


db = connect("blazebook_lab")
db.client.drop_database(db.name)
db.books.insert_one(
    {"_id": "phishing", "steps": [{"id": 1, "title": "Reset the password"}, {"id": 2, "title": "Block the address"}]}
)
db.runs.insert_one({"_id": "R-0001", "day": "2026-06-04", "book": "phishing", "done": [1, 2]})
report(db, "R-0001")

print("\nIn November somebody improves the book.\n")
new = [
    {"id": 1, "title": "Reset the password"},
    {"id": 2, "title": "End all sessions"},
    {"id": 3, "title": "Block the address"},
]
db.books.update_one({"_id": "phishing"}, {"$set": {"steps": new}})
report(db, "R-0001")
db.client.drop_database(db.name)
```
:::

Not needed any more: `lab/models.py`.

## Self-check

> [!CHECK]
> - Which question tells you whether a copy may ever change?
> - How can one insert replace a lock?
> - Why does `oneOf` need `additionalProperties: False` in each kind?
> - Why check in the program **and** in the database?

## Checkpoint

A book can change every day now, and the past stays what it was. But a run still has two people's hands on it, and every line is written in two places. In F1.3 you'll pull the plug between them.
