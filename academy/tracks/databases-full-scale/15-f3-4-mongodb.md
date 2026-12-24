---
title: "F3.4: MongoDB, a query made of data"
group: "Level 3: Engine (embertongue)"
summary: Translate the tree to a MongoDB pipeline over nested documents, and meet a value that is less than nothing, a text that turns into a field, and minus one.
decks: [nosql]
labs: [linux-pipes-and-text]
tags: [nosql, mongodb, python, blue-team]
---
## What you'll build

The third translation. Now three databases that have little in common give the same answer:

```text
$ for r in rules/*.rule; do python -m embertongue compare day.jsonl $r; done
sql   agrees: 1 events
kql   agrees: 1 events
mongo agrees: 1 events
sql   agrees: 1 events
kql   agrees: 1 events
mongo agrees: 1 events
```

And this is what a rule looks like when a query isn't text, but data. Here's the first piece:

```text
$ python -m embertongue mongo rules/admin-from-outside.rule | head -24
[
  {
    "$match": {
      "$expr": {
        "$and": [
          {
            "$eq": [
              {
                "$toLower": {
                  "$ifNull": [
                    "$kind",
                    null
                  ]
                }
              },
              {
                "$literal": "login_ok"
              }
            ]
          },
          {
            "$eq": [
              {
                "$substrCP": [
```

## What you'll learn

- Building a query out of lists and dicts
- "Isn't there" and "null", which are two things in MongoDB
- How a constant can turn into a field, and how to stop it
- Calculating with addresses in a database that doesn't know any

## Step 1: another shape

```bash
docker compose up -d
pip install -r requirements.txt
```

If your computer can't run the KQL engine: `export EMBERTONGUE_ENGINES="sql mongo"`.

In MongoDB you don't put everything next to each other. What belongs together goes into one piece, such as `who.name` and `from.ip`. Our language shouldn't know about that, so there's a table:

```python
PATHS = {
    "kind": "kind",
    "user": "who.name",
    "host": "where.host",
    "source": "from.ip",
    "command": "what.command",
    "port": "to.port",
    "bytes": "to.bytes",
}
```

And what's missing isn't stored at all. There's no `user: null` in the document. There's just no `who`.

## Step 2: `$expr`, and why not the short form

You know queries such as `{"to.port": {"$gt": 1023}}` from the NoSQL track. They're short and can use every index. But they have a mind of their own: on a list they look at every item, and `$ne` also finds what's missing. For a translator it's better to use **expressions**, as in `$project`. They calculate a value from values, and nothing else:

```python
case Missing(left):
    return {"$eq": [raw(left), None]}
case OneOf(left, values):
    return {"$in": [field(left), {"$literal": [small(v) for v in values]}]}
case Within(left, net):
    return within(left, net)
```

## Step 3: isn't there, or null?

For an expression, a field that isn't there and a field with `null` are **two** things. `{"$eq": ["$who.name", null]}` is false when there's no `who`. So every field goes through `$ifNull` first, which makes one thing out of two:

```python
def raw(f: Field) -> dict:
    """The value, or null if it isn't there. Without $ifNull, a field that's missing is something else than null."""
    return {"$ifNull": [f"${PATHS[f.name]}", None]}


def field(f: Field) -> dict:
    """$toLower changes A to Z only, and turns null into an empty text."""
    return {"$toLower": raw(f)} if FIELDS[f.name] is str else raw(f)
```

`$toLower` is a piece of luck here. It changes A to Z only, just like the judge. The manual promises nothing for other letters, so we rely on the list of nasty values here, and it checks this with every run.

## Break it: less than nothing

```text
$ python -m lab.mistakes mongo
== no $ifNull: 44 of 768 conditions are wrong
mongo and the judge disagree about: user is missing
    only the judge finds the event with nothing in it
== $lt without a look at null: 20 of 768 conditions are wrong
mongo and the judge disagree about: port < 0
    only mongo finds the event with nothing in it
== no $literal: 20 of 768 conditions are wrong
mongo and the judge disagree about: user == "$a"
    only the judge finds {'user': '$a'}
== $regexMatch with the text as it is: 34 of 768 conditions are wrong
mongo and the judge disagree about: user contains "é"
    only mongo finds {'user': 'É'}
== endswith: found at length minus length: 122 of 768 conditions are wrong
mongo and the judge disagree about: user endswith "a"
    only mongo finds the event with nothing in it
```

**`$lt` without a look at null.** MongoDB has an order for *all* values, across types: null first, then numbers, then text. So null is smaller than 0, and `port < 10` is true for an event without a port. SQL says "don't know" there, KQL says null, and MongoDB says **yes**. Three databases, three answers. Do you see now why the judge came first?

**No `$literal`.** In an expression, a text that begins with `$` is the name of a field. The rule `user == "$a"` doesn't compare with the text `$a`, but with the field `a`:

```python
def value(v: str | int) -> dict:
    """A constant. $literal, because a text that begins with $ would be read as the name of a field."""
    return {"$literal": small(v)}
```

This one is more than a mistake. If the constant comes from outside, somebody can read fields that way that they shouldn't see. It's the MongoDB version of the quote in SQL, and once again there's **one** function for every constant.

**`$regexMatch` with the text as it is.** A dot in the rule then means "any character". `\` at the end makes the query fail, and the option `i` ignores case in all languages.

**`endswith`: found at length minus length.** This one is the best trap of all, because it looks like proper mathematics. Where does `b` begin in `ab`? At 1, and that's 2 minus 1. Now take an event without a user: its text is empty, so the length is 0. For a constant with one character, 0 minus 1 makes −1. And what does `$indexOfCP` say when it doesn't find anything? **−1**. They're equal, so it's a match. 122 conditions are wrong, and all of them in the direction "finds too much".

> [!WARNING]
> A function that says "not found" with an ordinary number is a trap for everybody who calculates with it. Check for it first, or pick another way. We cut off the end and compare it, and only if the text is long enough.

## Step 4: addresses by hand

MongoDB has no type for addresses. But an address is just a number with four digits in base 256. So take it apart at the dots, and go through the parts with `$reduce`: what you have, times 256, plus the next part.

```python
first, last = ipaddress.IPv4Network(net)[0], ipaddress.IPv4Network(net)[-1]
parts = {"$map": {"input": {"$split": [raw(left), "."]}, "in": {"$toLong": "$$this"}}}
number = {
    "$reduce": {"input": parts, "initialValue": 0, "in": {"$add": [{"$multiply": ["$$value", 256]}, "$$this"]}}
}
```

`$cond` around it does the same as `CASE` in SQL. It first looks at whether this can be an address at all, and only then converts it. Otherwise `$toLong` ends the whole query at the first `n/a`.

The pattern `SHAPE` in `mongo.py` ends in an odd way, with `(?!\n)$`. In MongoDB's dialect, `$` also fits **before** a line break at the end. The event with `"10.0.0.1\n"` in the nasty list found that out.

## Step 5: three lines for 768 questions

```python
class MongoDB(Engine, unittest.TestCase):
    make = Mongo
```

```text
$ python -m unittest 2>&1 | tail -3
Ran 15 tests in 7.137s

OK
```

## Practice

**1.** Put the three answers side by side: what do SQL, KQL and MongoDB say to `port < 10` when there's no port, and what do they say to the opposite of it?

:::answer
| | `port < 10` | the opposite |
|---|---|---|
| SQL | NULL, not found | NULL, not found |
| KQL | null, not found | null, not found |
| MongoDB, in `$expr` | **true, found** | false, not found |
| the judge | false, not found | **true, found** |

None of the three says by itself what the judge says.
:::

**2.** `$expr` with `$toLower` can't use an index. How could `user == "anna"` use one all the same?

:::solution
Store the small form as well when you write, and make an index on that:

```python
place["name"], place["name_small"] = event["user"], small(event["user"])
```

Then `{"who.name_small": "anna"}` is a simple search that uses the index. The price is that everybody who writes has to do it in the same way. It's best to have one single place that writes. In PostgreSQL the database does that for you, with an index on an expression.
:::

**3.** Your documents have a list of addresses in `from.ips`, and the rule is supposed to look at each one. What would you have to change first: the translation or the language?

:::answer
The language. What does `source == "10.0.0.1"` mean for a list: one of them, or all of them? And `not source == "10.0.0.1"`? MongoDB's short form has an answer to that, and it surprises people regularly. First decide it in the judge, for example with `any source == ...`, and then translate it.
:::

## The files

:::solution compose.yml
```yaml
services:
  postgres:
    image: postgres:19
    environment: { POSTGRES_PASSWORD: dev }
    ports: ["127.0.0.1:5539:5432"]
  kql: # Microsoft's own engine, as a free emulator. It needs a processor of the Intel kind (amd64)
    image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
    environment: { ACCEPT_EULA: "Y" }
    mem_limit: 4g
    ports: ["127.0.0.1:8089:8080"]
  mongo:
    image: mongo:8
    ports: ["127.0.0.1:27019:27017"]
```
:::

:::solution requirements.txt
```text
psycopg[binary]>=3.2
pymongo>=4.9
```
:::

:::solution embertongue/__main__.py
```python
"""python -m embertongue check RULE... | find RULE EVENTS.jsonl | sql RULE | kql RULE | mongo RULE
python -m embertongue compare EVENTS.jsonl RULE"""

import json
import sys

from . import events, kql, mongo, sql
from .compare import difference
from .engines import wanted
from .parse import RuleError
from .rule import load, run


def main(command: str = "", *args: str) -> None:
    match command, args:
        case "check", [_, *_]:
            for path in args:
                rule = load(path)
                print(f"ok  {rule.name}: {rule.title}")
        case "find", [path, data]:
            stored = {event["id"]: event for event in events.load(data)}
            found = run(load(path), list(stored.values()))
            for number in found[:10]:
                event = stored[number]
                rest = "  ".join(
                    f"{name}={value}" for name, value in event.items() if name not in ("id", "at") and value is not None
                )
                print(f"{number:>5}  {event['at']:%H:%M:%S}  {rest}")
            print(f"{len(found)} events")
        case "sql", [path]:
            print(sql.query(load(path).find))
        case "kql", [path]:
            print(kql.query(load(path).find))
        case "mongo", [path]:
            print(json.dumps(mongo.query(load(path).find), indent=2, ensure_ascii=False))
        case "compare", [data, path]:
            stored, rule, bad = events.load(data), load(path), 0
            for engine in (make() for make in wanted()):
                engine.fill(stored)
                trouble = difference(engine, rule.find, stored)
                print(trouble or f"{engine.name:5} agrees: {len(engine.find(rule.find))} events")
                bad |= bool(trouble)
            sys.exit(bad)
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except (RuleError, ValueError, OSError) as err:
    sys.exit(f"embertongue: {err}")
```
:::

:::solution embertongue/engines.py
```python
"""The real databases. Each one can be filled with events, and can run a rule."""

import json
import os
import urllib.error
import urllib.request

import psycopg
import pymongo

from . import kql, mongo, sql
from .events import FIELDS
from .tree import Node


class Postgres:
    name = "sql"

    def __init__(self, url: str = "") -> None:
        self.conn = psycopg.connect(
            url or os.environ.get("EMBERTONGUE_SQL", "postgresql://postgres:dev@127.0.0.1:5539/postgres"),
            autocommit=True,
        )

    def fill(self, events: list[dict]) -> None:
        columns = ", ".join(f'"{name}" {"text" if kind is str else "bigint"}' for name, kind in FIELDS.items())
        self.conn.execute(
            f"DROP TABLE IF EXISTS {sql.TABLE}; CREATE TABLE {sql.TABLE} (id bigint PRIMARY KEY, at timestamptz NOT NULL, {columns})"
        )
        with self.conn.cursor().copy(f"COPY {sql.TABLE} FROM STDIN") as copy:
            for event in events:
                copy.write_row([event["id"], event["at"], *(event[name] for name in FIELDS)])

    def translate(self, find: Node) -> str:
        return sql.query(find)

    def find(self, find: Node) -> list[int]:
        return [row[0] for row in self.conn.execute(self.translate(find))]


class Kusto:
    name = "kql"

    def __init__(self, url: str = "") -> None:
        self.url = url or os.environ.get("EMBERTONGUE_KQL", "http://127.0.0.1:8089")
        self.ask("print 1")

    def ask(self, text: str, kind: str = "query") -> list[list]:
        body = json.dumps({"db": "NetDefaultDB", "csl": text}).encode()
        request = urllib.request.Request(
            f"{self.url}/v1/rest/{kind}", body, {"Content-Type": "application/json; charset=utf-8"}
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as answer:
                return json.load(answer)["Tables"][0]["Rows"]
        except urllib.error.HTTPError as err:
            raise RuntimeError(err.read().decode()[:2000]) from None

    def fill(self, events: list[dict]) -> None:
        kinds = {"id": "long", "at": "datetime"} | {
            name: "string" if kind is str else "long" for name, kind in FIELDS.items()
        }
        columns = ", ".join(f"{kql.column(name)}: {kind}" for name, kind in kinds.items())
        self.ask(f".drop table {kql.TABLE} ifexists", "mgmt")
        self.ask(f".create table {kql.TABLE} ({columns})", "mgmt")
        for first in range(0, len(events), 5000):
            rows = [
                json.dumps({kql.column(name): value for name, value in event.items()}, default=str)
                for event in events[first : first + 5000]
            ]
            text = "\n".join(rows)
            self.ask(f".ingest inline into table {kql.TABLE} with (format='json') <|\n{text}", "mgmt")

    def translate(self, find: Node) -> str:
        return kql.query(find)

    def find(self, find: Node) -> list[int]:
        return [row[0] for row in self.ask(self.translate(find))]


class Mongo:
    name = "mongo"

    def __init__(self, url: str = "") -> None:
        address = url or os.environ.get("EMBERTONGUE_MONGO", "mongodb://127.0.0.1:27019")
        self.table = pymongo.MongoClient(address, tz_aware=True, serverSelectionTimeoutMS=5000)["embertongue"][
            mongo.COLLECTION
        ]

    def fill(self, events: list[dict]) -> None:
        self.table.drop()
        self.table.insert_many(map(mongo.document, events))

    def translate(self, find: Node) -> list[dict]:
        return mongo.query(find)

    def find(self, find: Node) -> list[int]:
        return [row["_id"] for row in self.table.aggregate(self.translate(find))]


ENGINES = {engine.name: engine for engine in (Postgres, Kusto, Mongo)}


def wanted() -> list:
    """All of them, or only those that EMBERTONGUE_ENGINES names, such as "sql mongo"."""
    names = os.environ.get("EMBERTONGUE_ENGINES", "").split() or list(ENGINES)
    return [ENGINES[name] for name in names]
```
:::

:::solution embertongue/mongo.py
```python
"""From the tree to a MongoDB pipeline. The documents are nested, as they'd come from a sensor."""

import ipaddress

from .events import FIELDS
from .meaning import small
from .tree import And, Compare, Field, Missing, Node, Not, OneOf, Or, Within

COLLECTION = "events"
PATHS = {
    "kind": "kind",
    "user": "who.name",
    "host": "where.host",
    "source": "from.ip",
    "command": "what.command",
    "port": "to.port",
    "bytes": "to.bytes",
}
SHAPE = r"^(?:(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])(?:\.(?!$)|(?!\n)$)){4}"


def document(event: dict) -> dict:
    """An event as we store it. What's missing isn't there at all."""
    result = {"_id": event["id"], "at": event["at"]}
    for name, path in PATHS.items():
        if event[name] is not None:
            *outer, last = path.split(".")
            place = result
            for part in outer:
                place = place.setdefault(part, {})
            place[last] = event[name]
    return result


def raw(f: Field) -> dict:
    """The value, or null if it isn't there. Without $ifNull, a field that's missing is something else than null."""
    return {"$ifNull": [f"${PATHS[f.name]}", None]}


def field(f: Field) -> dict:
    """$toLower changes A to Z only, and turns null into an empty text."""
    return {"$toLower": raw(f)} if FIELDS[f.name] is str else raw(f)


def value(v: str | int) -> dict:
    """A constant. $literal, because a text that begins with $ would be read as the name of a field."""
    return {"$literal": small(v)}


def condition(node: Node) -> dict:
    match node:
        case And(parts):
            return {"$and": [condition(part) for part in parts]}
        case Or(parts):
            return {"$or": [condition(part) for part in parts]}
        case Not(part):
            return {"$not": [condition(part)]}
        case Missing(left):
            return {"$eq": [raw(left), None]}
        case OneOf(left, values):
            return {"$in": [field(left), {"$literal": [small(v) for v in values]}]}
        case Within(left, net):
            return within(left, net)
        case Compare(left, "==", right):
            return {"$eq": [field(left), value(right)]}
        case Compare(left, "contains", right):
            return {"$gte": [{"$indexOfCP": [field(left), value(right)]}, 0]}
        case Compare(left, "startswith", right):
            return {"$eq": [{"$substrCP": [field(left), 0, len(right)]}, value(right)]}
        case Compare(left, "endswith", right):
            start = {"$subtract": [{"$strLenCP": field(left)}, len(right)]}
            return {
                "$and": [
                    {"$gte": [start, 0]},
                    {"$eq": [{"$substrCP": [field(left), {"$max": [start, 0]}, len(right)]}, value(right)]},
                ]
            }
        case Compare(left, op, right):
            # null is smaller than every number, so `port < 10` would be true for an event without a port
            sign = {"<": "$lt", "<=": "$lte", ">": "$gt", ">=": "$gte"}[op]
            return {"$and": [{"$ne": [raw(left), None]}, {sign: [field(left), value(right)]}]}
    raise TypeError(node)


def within(left: Field, net: str) -> dict:
    """MongoDB doesn't know addresses. So take the four parts, make one number of them, and compare."""
    first, last = ipaddress.IPv4Network(net)[0], ipaddress.IPv4Network(net)[-1]
    parts = {"$map": {"input": {"$split": [raw(left), "."]}, "in": {"$toLong": "$$this"}}}
    number = {
        "$reduce": {"input": parts, "initialValue": 0, "in": {"$add": [{"$multiply": ["$$value", 256]}, "$$this"]}}
    }
    return {
        "$cond": [
            {"$regexMatch": {"input": raw(left), "regex": SHAPE}},
            {
                "$let": {
                    "vars": {"n": number},
                    "in": {"$and": [{"$gte": ["$$n", int(first)]}, {"$lte": ["$$n", int(last)]}]},
                }
            },
            False,
        ]
    }


def query(find: Node) -> list[dict]:
    return [{"$match": {"$expr": condition(find)}}, {"$project": {"_id": 1}}, {"$sort": {"_id": 1}}]
```
:::

:::solution tests/test_engines.py
```python
import unittest

from embertongue import nasty
from embertongue.compare import difference
from embertongue.engines import Kusto, Mongo, Postgres, wanted
from embertongue.parse import parse


class Engine:
    """Every engine has to pass the same tests."""

    make = None

    @classmethod
    def setUpClass(cls) -> None:
        if cls.make not in wanted():
            raise unittest.SkipTest("not wanted")
        cls.engine, cls.events = cls.make(), nasty.events()
        cls.engine.fill(cls.events)

    def test_every_operator_with_every_nasty_value(self):
        found = [difference(self.engine, parse(text), self.events) for text in nasty.conditions()]
        self.assertEqual([text for text in found if text][:5], [])

    def test_and_or_not_with_missing_values(self):
        for text in (
            'not (user == "a" and port > 1)',
            'not (user == "a" or port > 1)',
            'not not user == "a"',
            'user is there and not (user == "a" or not port is missing)',
            '(user == "a" or port == 1) and not (host == "a" and bytes > 1)',
        ):
            self.assertEqual(difference(self.engine, parse(text), self.events), "")


class Sql(Engine, unittest.TestCase):
    make = Postgres


class Kql(Engine, unittest.TestCase):
    make = Kusto


class MongoDB(Engine, unittest.TestCase):
    make = Mongo
```
:::

:::solution lab/mistakes.py
```python
"""Translations that look right. For each one, the first thing that shows it isn't. python -m lab.mistakes sql|kql|mongo"""

import re
import sys
from unittest import mock

from embertongue import kql, mongo, nasty, sql
from embertongue.compare import difference
from embertongue.engines import ENGINES
from embertongue.events import FIELDS
from embertongue.meaning import small
from embertongue.parse import parse
from embertongue.tree import Compare, Field, Within


def other(module, op: str, new):
    """`condition` as it is, except for one operator."""
    old = module.condition
    return lambda node: (
        new(module, node.left, node.right)
        if isinstance(node, Compare) and node.op == op and isinstance(node.left, Field)
        else old(node)
    )


def range_function(node, old=kql.condition):
    if isinstance(node, Within):
        return f"ipv4_is_in_range({kql.column(node.left.name)}, '{node.net}')"
    return old(node)


MISTAKES = {
    "sql": [
        (
            "no coalesce",
            sql,
            "condition",
            lambda node, old=sql.condition: old(node).replace("coalesce(", "(").replace(", false)", ")"),
        ),
        (
            "lower() without COLLATE",
            sql,
            "field",
            lambda f: f'lower("{f.name}")' if FIELDS[f.name] is str else f'"{f.name}"',
        ),
        (
            "LIKE '%...%'",
            sql,
            "condition",
            other(sql, "contains", lambda m, f, v: f"coalesce({m.field(f)} LIKE '%' || {m.value(v)} || '%', false)"),
        ),
        ("quotes not doubled", sql, "value", lambda v: str(v) if isinstance(v, int) else f"'{small(v)}'"),
        ("cast without a look", sql, "within", lambda f, net: f"coalesce(\"{f.name}\"::inet <<= '{net}', false)"),
    ],
    "kql": [
        ("numbers without isnotnull", kql, "there", lambda left, text: text),
        (
            "=~ for ==",
            kql,
            "condition",
            other(
                kql,
                "==",
                lambda m, f, v: m.there(f, f"{m.column(f.name)} {'=~' if isinstance(v, str) else '=='} {m.value(v)}"),
            ),
        ),
        (
            "tolower()",
            kql,
            "field",
            lambda f: f"tolower({kql.column(f.name)})" if FIELDS[f.name] is str else kql.column(f.name),
        ),
        (
            "has for contains",
            kql,
            "condition",
            other(kql, "contains", lambda m, f, v: f"{m.column(f.name)} has {m.value(v)}"),
        ),
        ("ipv4_is_in_range", kql, "condition", range_function),
    ],
    "mongo": [
        ("no $ifNull", mongo, "raw", lambda f: f"${mongo.PATHS[f.name]}"),
        (
            "$lt without a look at null",
            mongo,
            "condition",
            other(mongo, "<", lambda m, f, v: {"$lt": [m.field(f), m.value(v)]}),
        ),
        ("no $literal", mongo, "value", small),
        (
            "$regexMatch with the text as it is",
            mongo,
            "condition",
            other(mongo, "contains", lambda m, f, v: {"$regexMatch": {"input": m.raw(f), "regex": v, "options": "i"}}),
        ),
        (
            "endswith: found at length minus length",
            mongo,
            "condition",
            other(
                mongo,
                "endswith",
                lambda m, f, v: {
                    "$eq": [
                        {"$indexOfCP": [m.field(f), m.value(v)]},
                        {"$subtract": [{"$strLenCP": m.field(f)}, len(v)]},
                    ]
                },
            ),
        ),
    ],
}


if __name__ == "__main__":
    name = sys.argv[1]
    engine, events = ENGINES[name](), nasty.events()
    engine.fill(events)
    for title, module, function, wrong in MISTAKES[name]:
        with mock.patch.object(module, function, wrong):
            troubles = [trouble for text in nasty.conditions() if (trouble := difference(engine, parse(text), events))]
        print(f"== {title}: {len(troubles)} of {len(nasty.conditions())} conditions are wrong")
        if troubles:
            print(re.sub(r"\n(?=\S)", "\n    ", troubles[0]))
```
:::

## Self-check

> [!CHECK]
> - Which two kinds of "nothing" does MongoDB have, and which function makes one out of them?
> - Why is `$literal` a question of security too?
> - How can −1 be equal to −1, and a user without a name end in "a"?
> - Why do the conditions use `$expr`, although the short form can use more indexes?

## Checkpoint

Three languages, one meaning, for one event at a time. But one failed login isn't an attack. A hundred within five minutes are. In F3.5 the rules learn to count.
