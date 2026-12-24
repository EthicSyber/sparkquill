---
title: "F1.4: Find it among 200,000"
group: "Level 1: Solid (blazebook)"
summary: Search by book, person and word in a millisecond, turn pages that don't slip, show each team only its own runs, and test that no question reads more than it shows.
decks: [nosql]
labs: [bash-basics, linux-pipes-and-text]
tags: [nosql, mongodb, python]
---
## What you'll build

```text
$ python -m blazebook find text=krakow
R-0002  0/4  Kai's laptop, Kraków airport  ben: called the airport
$ python -m blazebook find who=ben
R-0002  0/4  Kai's laptop, Kraków airport  ben: called the airport
$ python -m blazebook find text=oslo
R-0001  0/6  Mira clicked a link in Oslo   hana: started from phishing, version 1
$ USER_TEAMS=soc,network python -m blazebook find text=oslo
R-0003  0/6  The printer in Oslo sends mails  hana: started from phishing, version 1
R-0001  0/6  Mira clicked a link in Oslo   hana: started from phishing, version 1
$ python -m blazebook show R-0003
no: there's no run R-0003
```

The last answer isn't true: there is an R-0003. It belongs to another team, and you're not told.

## What you'll learn

- Indexes that answer a question completely: filter, order and page
- Why page 2,000 is slow, and pages that aren't
- Finding words, without a search engine
- One door for all questions, so nobody forgets who may see what
- A test that fails when a question reads too much

## Step 1: the index follows the question

People want to see the newest runs of their team, 20 at a time. An index is a sorted list, and it helps in three ways at once if you put the fields in the right order:

```python
# One index for each question that people ask all the time. Equal first, then the order, and _id to break ties.
INDEXES = {
    "board": ([("team", 1), ("started", 1), ("_id", 1)], {"partialFilterExpression": {"state": "open"}}),
    "newest": ([("team", 1), ("started", -1), ("_id", -1)], {}),
    "by_book": ([("team", 1), ("book", 1), ("started", -1), ("_id", -1)], {}),
    "by_person": ([("team", 1), ("people", 1), ("started", -1), ("_id", -1)], {}),
    "by_word": ([("team", 1), ("words", 1), ("started", -1), ("_id", -1)], {}),
}
```

**Equal first, then the order.** `newest` is sorted by team, and within each team by time. So the database jumps to `soc`, reads 20 entries, and is done. It doesn't sort anything. With `started` in front, it'd have to walk through the runs of all teams.

`board` has a special trick. Only one run in a thousand is open, and an index with a `partialFilterExpression` contains only those. It stays tiny forever.

`by_person` is on an array. `people` holds everybody who has written into this run, and MongoDB makes an entry in the index for each of them. The names are kept up to date in the same update that counts the line, so they can't be forgotten.

## Break it: turn to page 2,000

The usual way to turn pages is `skip`: leave out 39,980 runs, show 20. The usual way to search is a pattern on the title. `lab/finding.py` makes 200,000 runs and asks:

```text
$ python -m lab.finding
Page 2,000 of the list
skip                               20 found   40,000 keys       20 runs     11.5 ms
go on after the last one           20 found       21 keys       21 runs      1.8 ms

The newest 20 with a word in the title
a pattern, no index                20 found      117 keys      117 runs      1.3 ms
the same, for a rare word           0 found   50,067 keys   50,067 runs     77.3 ms
a text index                       20 found   33,398 keys   66,796 runs     63.9 ms
our words, whole                   20 found       20 keys       20 runs      1.7 ms
our words, the beginning           20 found      117 keys      117 runs      1.6 ms
a rare beginning                    2 found        3 keys        2 runs      1.2 ms
two words                          20 found       93 keys       93 runs      1.7 ms

Several teams at once
four teams                         20 found       23 keys       20 runs      1.2 ms

runs: 188 MB
  _id_         4.4 MB
  board        0.0 MB
  newest       7.4 MB
  by_book      3.3 MB
  by_person   17.3 MB
  by_word     50.7 MB
```

Compare the columns in the middle. They say how much the database **read** to show 20 runs.

- `skip` doesn't jump. It reads everything that it leaves out. Every page is slower than the one before.
- A pattern is fast as long as there are many hits: it walks through the newest runs until it has 20. For a word that isn't there, it reads **all** runs of the team. This is the trap, because in your tests the word is always there.
- The text index finds all runs with the word, of all teams. Then it reads each one, throws most of them away, and sorts the rest.
- Our words read as much as they show, or close to it.

A few milliseconds, who cares? The rare word costs some 80 ms of work for the server. With fifty people searching, that's four seconds of work every second. And next year there'll be twice as many runs.

## Step 2: pages that don't slip

`skip` has a second problem. While you read page 1, three new runs come in. Everything moves down by three, and page 2 begins with three runs that you've already seen.

So don't count. Remember where you stopped, and go on from there:

```python
def after(token: str) -> dict:
    """The filter for everything that comes after this point, newest first."""
    try:
        started, run = urlsafe_b64decode(token).decode().split(" ")
        at = datetime.fromisoformat(started)
    except ValueError:
        raise Refused("this isn't the end of a page") from None
    return {"started": {"$lte": at}, "$or": [{"started": {"$lt": at}}, {"_id": {"$lt": run}}]}
```

Two runs can start in the same millisecond. That's why the order has `_id` as a second field, and so does this filter. Without it, a page that ends between two equal times would lose one.

`{"started": {"$lte": at}}` looks unnecessary, since the `$or` says it already. It's for the index: with it, the database knows where to jump. The `$or` then throws out at most the few that are equal.

The point where a page ended goes to the browser as one word, `token(...)`. People shouldn't build on what's inside. The price: you can go to the next page, but not to page 700. Nobody has ever wanted page 700. They want to search.

## Step 3: words

The text index of MongoDB is made for long texts, and it ranks what fits best. We want something simpler: runs whose title has all these words, newest first. For that, one more field is enough, with the words of the title:

```python
"""How a text becomes words that an index can find."""

import re
import unicodedata

MOST = 30


def words_of(text: str) -> list[str]:
    """Small letters, no accents, every word once: "Café Wi-Fi" is cafe, wi, fi."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return list(dict.fromkeys(re.findall(r"[^\W_]+", plain.casefold())))[:MOST]
```

Small letters, no accents, each word once. **The same function** is used when a run is stored and when somebody searches. If you change it, all the stored words have to be made again. In F1.5 a check will notice if somebody forgets.

```python
if text:
    words = words_of(text)
    if not words:
        raise Refused(f"there's no word in {text!r}")
    whole, last = words[:-1], words[-1]
    begins = {"words": {"$regex": f"^{re.escape(last)}"}}
    wanted["$and"] = [{"words": word} for word in whole] + [begins]
```

The last word may be unfinished, since people are still typing. A pattern that's tied to the beginning (`^us`) can use the index, because everything that begins with `us` stands together in it. A pattern without `^` can't. `re.escape` is there so that a `.` stays a dot.

The number of the run is in the words as well. So people can type `0002` into the same field, and find it.

> [!NOTE]
> This finds beginnings of words. It doesn't know that "laptops" and "laptop" belong together, and it doesn't forgive typing errors. If you need that, take a search engine, for example MongoDB Search, which runs in Atlas and on your own servers. Look at the price first: that's one more server, and its data is always a moment behind.

## Step 4: one door

The network team shouldn't read what happened in personnel. Every question needs `team` in its filter, and one day somebody forgets it. Then the list is right, and the search shows everything.

So there's one door:

```python
class View:
    def __init__(self, db: Database, teams: list[str]):
        self.db, self.teams = db, sorted(teams)

    def runs(self, wanted: dict, sort: list[tuple[str, int]], limit: int, fields: dict | None = None) -> Cursor:
        """The door. Nothing else in this class may touch db.runs."""
        mine = {"team": self.teams[0] if len(self.teams) == 1 else {"$in": self.teams}}
        return self.db.runs.find(wanted | mine, fields).sort(sort).limit(limit)
```

`wanted | mine` puts the team in **last**. If `wanted` has a `team` in it, from a clever request, ours replaces it. And a run that isn't yours gets the same answer as one that doesn't exist. "You may not see R-0003" would tell you that it's there.

The log is a trap. Its lines don't know which team they belong to, so `log` asks for the run first. In `__main__.py`, everything that changes a run does the same.

How do you make sure that the next question also uses the door? The test looks at the class itself. It fails as soon as there's a method that it doesn't know:

```python
public = {name for name, _ in inspect.getmembers(View, inspect.isfunction) if name[0] != "_"}
self.assertEqual(public, asked.keys() | refuses.keys(), "a new question needs a test here")
```

## Step 5: a test that reads the plan

Everything's fast in a test with ten runs. A missing index shows up a year later, on a Monday. But you don't have to measure time. The database can say how much it reads, and that's the same on every computer:

```python
def test_no_question_reads_much_more_than_it_shows(self):
    two = View(self.db, ["soc", "network"])
    end = token(self.view.search(limit=700).to_list()[-1])
    questions = {
        "board": self.view.board(),
        "board of two teams": two.board(),
        "newest": self.view.search(),
        "a later page": self.view.search(after_page=end),
        "newest of two teams": two.search(),
        "by book": self.view.search(book="phishing"),
        "by person": self.view.search(who="hana3"),
        "by word": self.view.runs({"words": "usb"}, [("started", -1), ("_id", -1)], 20),
    }
    for name, cursor in questions.items():
        with self.subTest(name):
            plan = cursor.clone().explain()
            stages, found = str(plan["queryPlanner"]["winningPlan"]), len(cursor.to_list())
            self.assertGreater(found, 0)
            self.assertNotIn("COLLSCAN", stages)
            self.assertNotIn("'SORT'", stages)
            self.assertLessEqual(plan["executionStats"]["totalDocsExamined"], 2 * found)
```

No `COLLSCAN` (it reads the whole collection), no `SORT` (it sorts in memory), and not more than twice as many documents as it shows. If you add a question without an index, this test tells you today.

"Newest of two teams" is interesting. The index is sorted within a team, not across teams. MongoDB reads both lists side by side and always takes the newer one, like merging two sorted piles of paper. The plan calls it `SORT_MERGE`, and it needs no sorting.

## Step 6: the runs you already have

Until now, you began with an empty database. That's over. Old runs have no `team`, no `people` and no `words`, and a run without a team is seen by nobody. `deploy` fills them in:

```python
def fill(db: Database) -> None:
    """Give runs from before F1.4 the fields that they're found by."""
    for run in db.runs.find({"words": {"$exists": False}}, {"title": 1}):
        people = [name for name in db.log.distinct("who", {"run": run["_id"]}) if name]
        new = {"team": "soc", "people": people, "words": words_of(f"{run['_id']} {run['title']}")}
        db.runs.update_one({"_id": run["_id"]}, {"$set": new})
```

It looks for runs without `words` and does only those, so it can stop halfway and go on later. Each run gets all its new fields in one update. Its rules are the new ones already, so the database would refuse a run that's only half filled.

```text
$ python -m unittest 2>&1 | tail -3
Ran 29 tests in 9.182s

OK
```

## Practice

**1.** You want to find runs by book **and** person. Do you need an index for it?

:::answer
Not necessarily. The database takes `by_person`, reads that person's runs from the newest on, and leaves out the ones with other books. With two books, it reads about twice as many as it shows. If there are 80 books, it reads 80 times as many, and then an index on team, people, book and time pays off. Look at the plan before you add one: every index makes every write a bit slower, and `by_word` is already a third as large as the data.
:::

**2.** A colleague writes `{"words": {"$regex": "^" + text}}`, without `words_of` and without `re.escape`. Name two things that go wrong.

:::answer
Somebody types `Oslo` with a capital letter and finds nothing, since the stored words are small. And somebody types `.*`, or a pattern that takes the database seconds to work through. It's the same kind of mistake as [NoSQL injection](/nosql-reference/nosql-injection): text from outside has become a part of the question.
:::

**3.** The board shows at most 200 runs. Add what's needed so that it says "and 14 more" if there are more.

:::solution
```python
def open_runs(self) -> int:
    mine = {"team": {"$in": self.teams}, "state": "open"}
    return self.db.runs.count_documents(mine, limit=1000)
```

In a real program, let `runs()` build the filter in a function of its own, `self.mine(wanted)`, and use it in both places, so there's still one door. The `limit` keeps the count cheap: after 1,000 nobody cares for the exact number. And the test will complain about the new method until you've added it.
:::

## The files

This time your data stays. Run `python -m blazebook deploy`, and your old runs belong to the team `soc`.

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
"""

import json
import os
import sys
from pathlib import Path

from . import books, runs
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

URL = os.environ.get("BLAZEBOOK_DB", "mongodb://127.0.0.1:27031/?directConnection=true")
STARTERS = Path(__file__).parent.parent / "books"


# One index for each question that people ask all the time. Equal first, then the order, and _id to break ties.
INDEXES = {
    "board": ([("team", 1), ("started", 1), ("_id", 1)], {"partialFilterExpression": {"state": "open"}}),
    "newest": ([("team", 1), ("started", -1), ("_id", -1)], {}),
    "by_book": ([("team", 1), ("book", 1), ("started", -1), ("_id", -1)], {}),
    "by_person": ([("team", 1), ("people", 1), ("started", -1), ("_id", -1)], {}),
    "by_word": ([("team", 1), ("words", 1), ("started", -1), ("_id", -1)], {}),
}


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
    for name, (keys, options) in INDEXES.items():
        db.runs.create_index(keys, name=name, **options)
    fill(db)
    for file in sorted(STARTERS.glob("*.json")):
        draft = json.loads(file.read_text())
        if not db.books.find_one({"book": draft["book"]}):
            books.publish(db, draft, "deploy", now())


def fill(db: Database) -> None:
    """Give runs from before F1.4 the fields that they're found by."""
    for run in db.runs.find({"words": {"$exists": False}}, {"title": 1}):
        people = [name for name in db.log.distinct("who", {"run": run["_id"]}) if name]
        new = {"team": "soc", "people": people, "words": words_of(f"{run['_id']} {run['title']}")}
        db.runs.update_one({"_id": run["_id"]}, {"$set": new})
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
            {"_id": run, "steps.state": {"$ne": "open"}}, {"$set": {"state": "closed"}}, session=session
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
        }
    ),
    "log": record({"_id": {"bsonType": "objectId"}, "run": TEXT, "key": TEXT} | LINE),
    "shelf": record({"_id": TEXT, "runs": NUMBER, "retired": {"bsonType": "bool"}}, ("runs", "retired")),
}
```
:::

:::solution blazebook/view.py
```python
"""Reading, as somebody. Every question goes through one door, and the door knows your teams."""

import re
from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime

from pymongo.cursor import Cursor
from pymongo.database import Database

from .books import Refused
from .words import words_of

IN_LIST = {
    "title": 1,
    "book": 1,
    "state": 1,
    "started": 1,
    "of": {"$size": "$steps"},
    "done": {"$size": {"$filter": {"input": "$steps", "cond": {"$ne": ["$$this.state", "open"]}}}},
    "last": {"$last": "$latest"},
}
NEWEST = [("started", -1), ("_id", -1)]
OLDEST = [("started", 1), ("_id", 1)]


def token(run: dict) -> str:
    """Where a page ended, as a word that fits into a link."""
    return urlsafe_b64encode(f"{run['started'].isoformat()} {run['_id']}".encode()).decode()


def after(token: str) -> dict:
    """The filter for everything that comes after this point, newest first."""
    try:
        started, run = urlsafe_b64decode(token).decode().split(" ")
        at = datetime.fromisoformat(started)
    except ValueError:
        raise Refused("this isn't the end of a page") from None
    return {"started": {"$lte": at}, "$or": [{"started": {"$lt": at}}, {"_id": {"$lt": run}}]}


class View:
    def __init__(self, db: Database, teams: list[str]):
        self.db, self.teams = db, sorted(teams)

    def runs(self, wanted: dict, sort: list[tuple[str, int]], limit: int, fields: dict | None = None) -> Cursor:
        """The door. Nothing else in this class may touch db.runs."""
        mine = {"team": self.teams[0] if len(self.teams) == 1 else {"$in": self.teams}}
        return self.db.runs.find(wanted | mine, fields).sort(sort).limit(limit)

    def board(self) -> Cursor:
        """The open runs, the oldest first."""
        return self.runs({"state": "open"}, OLDEST, 200, IN_LIST)

    def search(self, *, book: str = "", who: str = "", text: str = "", after_page: str = "", limit: int = 20) -> Cursor:
        """Runs, newest first. What you leave out doesn't matter."""
        wanted: dict = {"book": book} if book else {}
        if who:
            wanted["people"] = who
        if text:
            words = words_of(text)
            if not words:
                raise Refused(f"there's no word in {text!r}")
            whole, last = words[:-1], words[-1]
            begins = {"words": {"$regex": f"^{re.escape(last)}"}}
            wanted["$and"] = [{"words": word} for word in whole] + [begins]
        if after_page:
            wanted |= after(after_page)
        return self.runs(wanted, NEWEST, limit, IN_LIST)

    def show(self, run: str) -> dict:
        found = list(self.runs({"_id": run}, [("_id", 1)], 1))
        if not found:
            raise Refused(f"there's no run {run}")
        return found[0]

    def log(self, run: str, after: int = 0, limit: int = 100) -> list[dict]:
        """The log in order, one page at a time: ask again with the number of the last line you got."""
        self.show(run)  # the lines don't know their team, so ask for the run first
        return list(self.db.log.find({"run": run, "n": {"$gt": after}}).sort("n", 1).limit(limit))
```
:::

:::solution blazebook/words.py
```python
"""How a text becomes words that an index can find."""

import re
import unicodedata

MOST = 30


def words_of(text: str) -> list[str]:
    """Small letters, no accents, every word once: "Café Wi-Fi" is cafe, wi, fi."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return list(dict.fromkeys(re.findall(r"[^\W_]+", plain.casefold())))[:MOST]
```
:::

:::solution tests/base.py
```python
import unittest

from blazebook.db import connect, deploy
from blazebook.view import View


class Case(unittest.TestCase):
    def setUp(self):
        self.db = connect("blazebook_test")
        self.db.client.drop_database(self.db.name)
        self.addCleanup(self.db.client.close)
        deploy(self.db)
        self.view = View(self.db, ["soc"])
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
        whole = self.view.log(run)
        self.assertEqual([line["n"] for line in whole], list(range(1, 10)))
        self.assertEqual([line["n"] for line in self.view.log(run, after=4, limit=2)], [5, 6])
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
        return [line["text"] for line in self.view.log(self.run_id)]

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
        whole = self.view.log(self.run_id)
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

:::solution tests/test_view.py
```python
import inspect
import unittest

from blazebook import runs
from blazebook.books import Refused
from blazebook.db import fill
from blazebook.view import View, token
from blazebook.words import words_of
from lab.many import many

from .base import Case


class Words(unittest.TestCase):
    def test_words(self):
        self.assertEqual(words_of("Kraków: WI-FI, wi-fi and R-0001!"), ["krakow", "wi", "fi", "and", "r", "0001"])
        self.assertEqual(words_of("$where .* _"), ["where"])


class Teams(Case):
    def setUp(self):
        super().setUp()
        self.ours = runs.start(self.db, "phishing", "Hana clicked", "hana", "soc")
        self.theirs = runs.start(self.db, "phishing", "Ben clicked", "ben", "network")

    def test_every_question_shows_only_your_teams(self):
        asked = {
            "board": lambda view: view.board(),
            "search": lambda view: view.search(text="clicked"),
            "runs": lambda view: view.runs({"book": "phishing"}, [("_id", 1)], 9),
        }
        for name, ask in asked.items():
            with self.subTest(name):
                self.assertEqual([run["_id"] for run in ask(self.view)], [self.ours])
                self.assertEqual(len(ask(View(self.db, ["soc", "network"])).to_list()), 2)
        self.assertEqual(self.view.runs({"team": "network"}, [("_id", 1)], 9).to_list()[0]["_id"], self.ours)
        refuses = {"show": lambda: self.view.show(self.theirs), "log": lambda: self.view.log(self.theirs)}
        for name, ask in refuses.items():
            with self.subTest(name), self.assertRaisesRegex(Refused, "there's no run R-0002"):
                ask()
        public = {name for name, _ in inspect.getmembers(View, inspect.isfunction) if name[0] != "_"}
        self.assertEqual(public, asked.keys() | refuses.keys(), "a new question needs a test here")

    def test_find_by_everything(self):
        def found(**what) -> list[str]:
            return [run["_id"] for run in self.view.search(**what)]

        runs.write(self.db, self.ours, "kai", "I'm in")
        for what in ({"who": "kai"}, {"text": "HANA cli"}, {"text": "r-0001"}, {"book": "phishing"}, {}):
            with self.subTest(what):
                self.assertEqual(found(**what), [self.ours])
        for what in ({"who": "ka"}, {"text": "cli hana"}, {"text": "ana"}, {"book": "lost-laptop"}):
            with self.subTest(what):
                self.assertEqual(found(**what), [])
        for wrong in ({"text": "?!"}, {"after_page": "xyz"}):
            with self.assertRaises(Refused):
                self.view.search(**wrong)

    def test_old_runs_are_filled_in(self):
        before = self.db.runs.find_one({"_id": self.ours})
        self.db.command("collMod", "runs", validationLevel="off")
        self.db.runs.update_one({"_id": self.ours}, {"$unset": {"team": 1, "people": 1, "words": 1}})
        self.db.command("collMod", "runs", validationLevel="strict")
        fill(self.db)
        self.assertEqual(self.db.runs.find_one({"_id": self.ours}), before)


class Many(Case):
    def setUp(self):
        super().setUp()
        many(self.db, 5000)
        self.db.runs.update_many({"_id": {"$lt": "R-000041"}}, {"$set": {"state": "open"}})

    def test_pages_show_every_run_once(self):
        self.db.runs.update_many({}, [{"$set": {"started": {"$dateTrunc": {"date": "$started", "unit": "day"}}}}])
        whole, seen, end = self.db.runs.find_one({"team": "soc"}), [], ""
        there = self.db.runs.count_documents({"team": "soc"})
        while page := self.view.search(after_page=end, limit=100).to_list():
            seen += [run["_id"] for run in page]
            end = token(page[-1])
            self.db.runs.insert_one(whole | {"started": runs.now(), "_id": f"R-9{len(seen):05}"})
        self.assertEqual((len(seen), len(set(seen))), (there, there))

    def test_no_question_reads_much_more_than_it_shows(self):
        two = View(self.db, ["soc", "network"])
        end = token(self.view.search(limit=700).to_list()[-1])
        questions = {
            "board": self.view.board(),
            "board of two teams": two.board(),
            "newest": self.view.search(),
            "a later page": self.view.search(after_page=end),
            "newest of two teams": two.search(),
            "by book": self.view.search(book="phishing"),
            "by person": self.view.search(who="hana3"),
            "by word": self.view.runs({"words": "usb"}, [("started", -1), ("_id", -1)], 20),
        }
        for name, cursor in questions.items():
            with self.subTest(name):
                plan = cursor.clone().explain()
                stages, found = str(plan["queryPlanner"]["winningPlan"]), len(cursor.to_list())
                self.assertGreater(found, 0)
                self.assertNotIn("COLLSCAN", stages)
                self.assertNotIn("'SORT'", stages)
                self.assertLessEqual(plan["executionStats"]["totalDocsExamined"], 2 * found)
```
:::

:::solution lab/finding.py
```python
"""Ways to find a run among 200,000.  python -m lab.finding"""

import re
import time

from blazebook.db import connect, deploy
from blazebook.view import NEWEST, View, token

from .many import many


def cost(name: str, cursor) -> list[dict]:
    """Run it a few times, and ask the database how much it had to read."""
    stats = cursor.clone().explain()["executionStats"]
    took = []
    for _ in range(5):
        begin = time.perf_counter()
        rows = cursor.clone().to_list()
        took.append((time.perf_counter() - begin) * 1000)
    read = f"{stats['totalKeysExamined']:>8,} keys {stats['totalDocsExamined']:>8,} runs"
    print(f"{name:<34}{len(rows):>3} found {read} {sorted(took)[2]:>8.1f} ms")
    return rows


db = connect("blazebook_lab")
db.client.drop_database(db.name)
deploy(db)
many(db, 200_000)
soc = {"team": "soc"}

print("Page 2,000 of the list")
cost("skip", db.runs.find(soc).sort(NEWEST).skip(39_980).limit(20))
view = View(db, ["soc"])
end = db.runs.find(soc).sort(NEWEST).skip(39_979).next()
cost("go on after the last one", view.search(after_page=token(end)))

print("\nThe newest 20 with a word in the title")
cost("a pattern, no index", db.runs.find(soc | {"title": re.compile("usb", re.IGNORECASE)}).sort(NEWEST).limit(20))
cost(
    "the same, for a rare word",
    db.runs.find(soc | {"title": re.compile("zebra", re.IGNORECASE)}).sort(NEWEST).limit(20),
)
db.runs.create_index([("title", "text")])
cost("a text index", db.runs.find(soc | {"$text": {"$search": "usb"}}).sort(NEWEST).limit(20))
db.runs.drop_index("title_text")
cost("our words, whole", view.runs({"words": "usb"}, NEWEST, 20))
cost("our words, the beginning", view.search(text="us"))
cost("a rare beginning", view.search(text="00012"))
cost("two words", view.search(text="krakow usb"))

print("\nSeveral teams at once")
cost("four teams", View(db, ["soc", "network", "helpdesk", "servers"]).search())
sizes = db.command("collStats", "runs")
print(f"\nruns: {sizes['size'] / 1e6:.0f} MB")
for name, size in sizes["indexSizes"].items():
    print(f"  {name:<10}{size / 1e6:>6.1f} MB")
db.client.drop_database(db.name)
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
    started = start + timedelta(minutes=5 * n // 3)
    line = {"n": 1, "at": started, "who": who, "text": "started"}
    steps = [{"id": f"s{i}", "kind": "do", "title": "Do the next thing on the list", "state": "done"} for i in range(6)]
    return {
        "_id": f"R-{n:06}",
        "book": dice.choice(["phishing", "lost-laptop"]),
        "version": 1,
        "title": title,
        "state": "closed" if dice.random() < 0.999 else "open",
        "started": started,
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

Not needed any more: `lab/crash.py`, `lab/hot.py`, `lab/skew.py`.

## Self-check

> [!CHECK]
> - In which order do the fields go into an index, and why?
> - What does `skip(39980)` do?
> - Why is a search for a word that isn't there the slowest?
> - How does a test find a missing index with only 5,000 runs?

## Checkpoint

You can find everything, and only what you may see. But there are more and more copies now: the last lines, the people, the words. What if one of them is wrong? In F1.5 the night looks after that, and finds out which steps take longest.
