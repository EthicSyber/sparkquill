---
title: "F3.5: Counting in a stretch of time"
group: "Level 3: Engine (embertongue)"
summary: Teach the rules to count events, names and bytes in a sliding window, translate that in three completely different ways, and run it hour after hour without missing an attack at the edge.
decks: [sql, kql, nosql]
labs: [linux-pipes-and-text]
tags: [sql, kql, mongodb, python, blue-team]
---
## What you'll build

Rules about many events together:

```text
rule: many-names
title: One address tries many names
severity: high
find: kind == "login_failed"
by: source
in: 5m
when: count() >= 10 and distinct(user) >= 8
```

```text
$ for r in rules/*s.rule rules/data*; do python -m embertongue find $r day.jsonl; done
203.0.113.45  from 03:02:28, 5 times
1 groups
198.51.100.23 adm-root  from 04:00:36, 16 times
1 groups
srv-files  from 04:17:40, 8 times
1 groups
$ python -m embertongue compare day.jsonl rules/*.rule
admin-from-outside: sql, kql, mongo and the judge agree on 1
data-goes-out: sql, kql, mongo and the judge agree on 1
many-names: sql, kql, mongo and the judge agree on 1
many-passwords: sql, kql, mongo and the judge agree on 1
odd-download: sql, kql, mongo and the judge agree on 1
```

## What you'll learn

- What "within five minutes" means exactly
- Window functions in SQL, a join over slots in KQL, `$setWindowFields` in MongoDB
- Counting different values, when some are missing
- Running a rule every hour without holes and without doubles

## Step 1: which five minutes?

"Ten failed logins within five minutes" sounds clear. But where do the five minutes begin? The simple answer is the clock: 03:00 to 03:05, 03:05 to 03:10. It's quick to write in every database (`date_trunc`, `bin`, `$dateTrunc`). And it has a big hole. An attacker who makes nine attempts at 03:04 and nine at 03:06 is never seen.

So the window **slides**. For each event, look back five minutes from there:

```text
 time ------------------------>
   x  x x    x  x x x   x
      [------------------]
      5 min back       this event
```

The judge writes that down word for word:

```python
for event in members:
    recent = [
        other
        for other in members
        if event["at"] - timedelta(seconds=rule.seconds) <= other["at"] <= event["at"]
    ]
    if holds(rule.when, recent) and (not span or span.since <= event["at"] < span.until):
        hits.append(event["at"])
```

Both ends belong to it. An event exactly five minutes ago counts, and one a millisecond earlier doesn't. Events at the same moment count for each other. It doesn't matter that much **how** you decide that. What matters is that it's written down, because each database has its own habit there.

This is quadratic, so it's terribly slow for large groups. The judge may be.

## Step 2: SQL counts in a frame

```text
$ python -m embertongue sql rules/many-names.rule | fold -s -w 95
WITH found AS (
    SELECT at, lower("source" COLLATE "C") AS key1,
           count(*) OVER recent AS count,
           array_agg(lower("user" COLLATE "C")) OVER recent AS distinct_user
    FROM events
    WHERE coalesce(lower("kind" COLLATE "C") = 'login_failed', false) AND "source" IS NOT NULL
    WINDOW recent AS (PARTITION BY lower("source" COLLATE "C") ORDER BY at
                      RANGE BETWEEN interval '300 seconds' PRECEDING AND CURRENT ROW)
), numbers AS (
    SELECT at, key1, count, (SELECT count(DISTINCT v) FROM unnest(distinct_user) v) AS
distinct_user
    FROM found
)
SELECT key1, count(*) AS hits, min(at) AS first
FROM numbers
WHERE (count >= 10 AND distinct_user >= 8)
GROUP BY key1
ORDER BY key1
```

`RANGE BETWEEN interval '300 seconds' PRECEDING AND CURRENT ROW` is our window. Two details:

- **`RANGE` and not `ROWS`.** `ROWS` counts lines. `RANGE` looks at the time, and `CURRENT ROW` then includes all events at the same moment.
- **`count(DISTINCT ...)` isn't allowed in a window.** PostgreSQL says so clearly. So `array_agg` collects the names in the frame, and the next step counts the different ones. `count(DISTINCT v)` leaves out NULL, just as the judge wants.

## Step 3: KQL joins with itself

KQL has no frame that slides over time in this way. The textbook answer is a join of the table with itself: every event with every other one of the same group, and then keep those that are close enough. With 100,000 failed logins from one address, that makes ten billion pairs.

The way out is to use **slots** as a rough filter. Cut the time into pieces of five minutes. Whatever lies at most five minutes back is in the same slot or in the one before, and never anywhere else:

```text
$ python -m embertongue kql rules/many-names.rule | fold -s -w 95
let Found = materialize(Events
| where translate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz", Kind) ==
"login_failed"
| where not(isempty(Source))
| project Id, At, Key1 = translate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz",
Source), OtherUser = translate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz",
User));
Found
| project Id, At, Key1, Slot = bin(At, 300s)
| join kind=inner (
    Found
    | mv-expand Slot = pack_array(bin(At, 300s), bin(At, 300s) + 300s) to typeof(datetime)
    | project-rename OtherAt = At
    | project-away Id
) on Key1, Slot
| where OtherAt between ((At - 300s) .. At)
| summarize Count = count(), DistinctUser = count_distinctif(OtherUser, isnotempty(OtherUser))
by Id, At, Key1
| where (Count >= 10 and DistinctUser >= 8)
| summarize Hits = count(), First = min(At) by Key1
| order by Key1 asc
```

Each event is put into its own slot **and** the following one with `mv-expand`. Then the join only has to look for the same slot. It finds a bit too much, and `where OtherAt between` makes it exact.

> [!WARNING]
> `join` without `kind=` isn't an ordinary join in KQL. It's `innerunique`, and it throws away events on the left side that have the same key. In our rules, five attempts in the same slot become one. Always write the kind.

And for counting there's `count_distinct`, not `dcount`. `dcount` estimates. That's fine for a chart and bad for a limit. More about that in the next lesson, because this mistake is hard to catch.

## Step 4: MongoDB, and a real bug

MongoDB has `$setWindowFields`, with a window in milliseconds. My first version counted the names like this, and it's the obvious way:

```python
{"$addToSet": {"$ifNull": ["$who.name", "$$REMOVE"]}}
```

`$$REMOVE` means "act as if it weren't there". Then `$size` counts the names. Two events, one with a name and one without, and this comes back for the second one:

```text
the set:   ['anna']
its $size: 2
```

There's something in the set that you **can't see**. The missing value is in there as an entry of its own, and it disappears only when the answer is sent to you. With `$group` in place of the window, the size is 1. So an address with seven names and one event without a name has eight, and that's an alarm for nothing. And whoever looks at the set to find the reason sees seven names. This was with MongoDB 8.3.

I hadn't expected it. The comparison with the judge found it, with an event that had no user. Now everything is collected, and what's missing is taken out by hand:

```python
def told(call: Call) -> str | dict:
    """The number itself. $addToSet collects what's missing as well, so take that out before counting."""
    if call.name != "distinct":
        return f"${number(call)}"
    missing = "" if FIELDS[call.field] is str else None
    return {"$size": {"$setDifference": [f"${number(call)}", [missing]]}}
```

## Step 5: hour after hour

So far a rule looks at everything. In real life it runs, say, every hour, over the last hour. Then this happens:

```text
     02:58  6 failed logins
     ---- 03:00, a new run ----
     03:01  6 failed logins
```

The run before sees 6, and this one sees 6. Twelve in three minutes, and no alarm. So a rule must look **further back than it reports**:

```python
class Span:
    """Report what happened from `since` on and before `until`."""

    since: datetime
    until: datetime

    def first(self, rule: Rule) -> datetime:
        """To count, a rule has to look further back than it reports."""
        return self.since - timedelta(seconds=rule.seconds)
```

First take everything from `since` minus five minutes, and count. Then report only what lies within the hour. The test cuts a day into pieces, and the sum has to be the same as for the whole:

```python
def test_a_day_in_pieces_gives_the_same_as_a_day(self):
    events = [event(n, n * 47, kind="x", source="s", user=f"u{n % 5}") for n in range(1, 80)]
    rule, step, total = counting("count() >= 6 and distinct(user) >= 5"), timedelta(minutes=7), 0
    self.engine.fill(events)
    for n in range(10):
        span = Span(START + n * step, START + (n + 1) * step)
        self.assertEqual(difference(self.engine, rule, events, span), "")
        total += sum(row[-2] for row in self.engine.run(rule, span))
    self.assertEqual(total, self.engine.run(rule)[0][-2])
```

`since` belongs to it and `until` doesn't. That way each event falls into exactly one run.

```text
$ python -m unittest 2>&1 | tail -3
Ran 33 tests in 9.806s

OK
```

> [!TIP]
> In real life, events also arrive late. If a sensor was offline for ten minutes, its events come after your run. So let the rule run a few minutes behind, or let it look at the time of *arrival* too. Sentinel has `ingestion_time()` for that.

## Practice

**1.** A rule has `count() >= 10` in five minutes. How many attempts per hour can an attacker make without being seen, and what do you do about it?

:::answer
Nine in each five minutes makes 108 an hour, or 2,592 a day. No limit is safe from somebody who knows it. Combine a fast rule with a slow one, such as `count() >= 100` in 24 hours. `many-passwords` and `many-names` also show that the same events can be counted in two ways.
:::

**2.** Write a rule for one user who logs in successfully from three or more addresses within an hour.

:::solution
```text
rule: many-places
title: One user, many addresses
severity: medium
find: kind == "login_ok"
by: user
in: 1h
when: distinct(source) >= 3
```

On `day.jsonl` it finds nothing, and that's right: nobody there moves around. In a real company, expect a lot of noise. Phones that change from wifi to the mobile network trigger this all the time.
:::

**3.** Why does the judge leave out events whose key is missing? Wouldn't it be safer to put them in a group of their own?

:::answer
Then 500 events from 500 computers without a name would become one "user", and that would raise an alarm that means nothing. But the thought is right: events without a source are a sign of a broken sensor. That's a rule of its own: `find: kind == "login_failed" and source is missing`.
:::

## The files

:::solution rules/data-goes-out.rule
```text
rule: data-goes-out
title: A machine sends a lot of data in a short time
severity: medium
find: kind == "network"
by: host
in: 10m
when: sum(bytes) > 2000000000
```
:::

:::solution rules/many-names.rule
```text
rule: many-names
title: One address tries many names
severity: high
find: kind == "login_failed"
by: source
in: 5m
when: count() >= 10 and distinct(user) >= 8
```
:::

:::solution rules/many-passwords.rule
```text
rule: many-passwords
title: One name, many failed logins, and hardly any other name
severity: medium
find: kind == "login_failed"
by: source, user
in: 2m
when: count() >= 10
```
:::

:::solution embertongue/__main__.py
```python
"""python -m embertongue check RULE... | sql RULE | kql RULE | mongo RULE
python -m embertongue find RULE EVENTS.jsonl | compare EVENTS.jsonl RULE..."""

import json
import sys

from . import events, kql, mongo, sql
from .compare import difference
from .engines import wanted
from .meaning import results
from .parse import RuleError
from .rule import load


def main(command: str = "", *args: str) -> None:
    match command, args:
        case "check", [_, *_]:
            for path in args:
                rule = load(path)
                print(f"ok  {rule.name}: {rule.title}")
        case "find", [path, data]:
            stored, rule = {event["id"]: event for event in events.load(data)}, load(path)
            found = results(rule, list(stored.values()))
            for row in found[:10]:
                if rule.when:
                    print(f"{' '.join(map(str, row[:-2]))}  from {row[-1]:%H:%M:%S}, {row[-2]} times")
                    continue
                event = stored[row[0]]
                rest = "  ".join(
                    f"{name}={value}" for name, value in event.items() if name not in ("id", "at") and value is not None
                )
                print(f"{row[0]:>5}  {event['at']:%H:%M:%S}  {rest}")
            print(f"{len(found)} {'groups' if rule.when else 'events'}")
        case "sql", [path]:
            print(sql.query(load(path)))
        case "kql", [path]:
            print(kql.query(load(path)))
        case "mongo", [path]:
            print(json.dumps(mongo.query(load(path)), indent=2, ensure_ascii=False))
        case "compare", [data, _, *_]:
            stored, bad = events.load(data), 0
            engines = [make() for make in wanted()]
            for engine in engines:
                engine.fill(stored)
            for path in args[1:]:
                rule = load(path)
                troubles = [trouble for engine in engines if (trouble := difference(engine, rule, stored))]
                print(
                    "\n".join(troubles)
                    or f"{rule.name}: {', '.join(e.name for e in engines)} and the judge agree on {len(results(rule, stored))}"
                )
                bad |= bool(troubles)
            sys.exit(bad)
        case _:
            sys.exit(__doc__)


try:
    main(*sys.argv[1:])
except (RuleError, ValueError, OSError) as err:
    sys.exit(f"embertongue: {err}")
```
:::

:::solution embertongue/compare.py
```python
"""The machine that checks: the same rule and the same events for everybody, and the judge has the last word."""

from .meaning import results
from .rule import Rule, Span
from .tree import show


def describe(rule: Rule) -> str:
    text = show(rule.find)
    return f"{text}\n    by {', '.join(rule.by)} in {rule.seconds}s when {show(rule.when)}" if rule.when else text


def difference(engine, rule: Rule, events: list[dict], span: Span | None = None) -> str:
    """What this engine sees in another way than the judge, or an empty text."""
    want = results(rule, events, span)
    try:
        got = sorted(engine.run(rule, span))
    except Exception as err:
        return f"{engine.name} can't run it: {str(err).splitlines()[0][:150]}\n    {describe(rule)}"
    if got == want:
        return ""
    lines = [f"{engine.name} and the judge disagree about: {describe(rule)}"]
    stored = {event["id"]: event for event in events}
    for row in sorted(set(got) ^ set(want))[:3]:
        if rule.when:
            what = f"{row[:-2]} with {row[-2]} hits from {row[-1]:%H:%M:%S.%f}"
        else:
            fields = {
                name: value for name, value in stored[row[0]].items() if name not in ("id", "at") and value is not None
            }
            what = fields or "the event with nothing in it"
        lines.append(f"    {'only ' + engine.name if row in got else 'only the judge'} finds {what}")
    return "\n".join(lines)
```
:::

:::solution embertongue/engines.py
```python
"""The real databases. Each one can be filled with events, and can run a rule."""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime

import psycopg
import pymongo

from . import kql, mongo, sql
from .events import FIELDS, moment
from .rule import Rule, Span


def tidy(row) -> tuple:
    """All three speak of time in their own way. Afterwards, the same answer looks the same."""
    return tuple(moment(value) if isinstance(value, datetime) else value for value in row)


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

    def run(self, rule: Rule, span: Span | None = None) -> list[tuple]:
        return [tidy(row) for row in self.conn.execute(sql.query(rule, span))]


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

    def run(self, rule: Rule, span: Span | None = None) -> list[tuple]:
        rows = self.ask(kql.query(rule, span))
        return [tidy([*row[:-1], moment(row[-1])] if rule.when else row) for row in rows]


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

    def run(self, rule: Rule, span: Span | None = None) -> list[tuple]:
        rows = self.table.aggregate(mongo.query(rule, span), allowDiskUse=True)
        return [tidy([*row["_id"].values(), row["hits"], row["first"]] if rule.when else [row["_id"]]) for row in rows]


ENGINES = {engine.name: engine for engine in (Postgres, Kusto, Mongo)}


def wanted() -> list:
    """All of them, or only those that EMBERTONGUE_ENGINES names, such as "sql mongo"."""
    names = os.environ.get("EMBERTONGUE_ENGINES", "").split() or list(ENGINES)
    return [ENGINES[name] for name in names]
```
:::

:::solution embertongue/kql.py
```python
"""From the tree to KQL. In this world, tables and columns begin with a capital letter."""

import ipaddress
import json

from .events import FIELDS
from .meaning import small
from .rule import Rule, Span
from .sql import OCTET
from .tree import And, Call, Compare, Field, Missing, Node, Not, OneOf, Or, Within, calls

TABLE = "Events"
UPPER, LOWER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"


def column(name: str) -> str:
    return name.capitalize()


def value(v: str | int) -> str:
    """A constant. KQL reads text as JSON does, with \\ and \"."""
    return str(v) if isinstance(v, int) else json.dumps(small(v), ensure_ascii=False)


def field(f: Field) -> str:
    """`tolower` would also change É and İ. `translate` changes only what we name."""
    name = column(f.name)
    return f'translate("{UPPER}", "{LOWER}", {name})' if FIELDS[f.name] is str else name


def condition(node: Node) -> str:
    match node:
        case And(parts):
            return "(" + " and ".join(map(condition, parts)) + ")"
        case Or(parts):
            return "(" + " or ".join(map(condition, parts)) + ")"
        case Not(part):
            return f"not({condition(part)})"
        case Missing(left) if FIELDS[left.name] is str:
            return f"isempty({column(left.name)})"  # text is never null here, only empty
        case Missing(left):
            return f"isnull({column(left.name)})"
        case OneOf(left, values):
            return there(left, f"{field(left)} in ({', '.join(map(value, values))})")
        case Within(left, net):
            first, last = ipaddress.IPv4Network(net)[0], ipaddress.IPv4Network(net)[-1]
            as_number = f"parse_ipv4({column(left.name)})"
            return (
                f"({column(left.name)} matches regex {regex()} and {as_number} between ({int(first)} .. {int(last)}))"
            )
        case Compare(Call() as call, op, right):
            return f"{number(call)} {op} {right}"
        case Compare(left, op, right):
            sign = {"contains": "contains_cs", "startswith": "startswith_cs", "endswith": "endswith_cs"}.get(op, op)
            return there(left, f"{field(left)} {sign} {value(right)}")
    raise TypeError(node)


def there(left: Field, text: str) -> str:
    """A number that's missing gives null and not false, and `not` would leave it null."""
    return text if FIELDS[left.name] is str else f"(isnotnull({column(left.name)}) and {text})"


def regex() -> str:
    return rf'@"\A{OCTET}(\.{OCTET}){{3}}\z"'


def between(first, until) -> str:
    return f"At >= datetime({first.isoformat()}) and At < datetime({until.isoformat()})"


def number(call: Call) -> str:
    return column(call.name) + column(call.field)


def counted(call: Call) -> str:
    match call:
        case Call("count"):
            return "count()"
        case Call("sum", name):
            return f"coalesce(sum(Other{column(name)}), 0)"
        case Call("distinct", name):  # dcount() would only be an estimate
            there = "isnotempty" if FIELDS[name] is str else "isnotnull"
            return f"count_distinctif(Other{column(name)}, {there}(Other{column(name)}))"
    raise TypeError(call)


def query(rule: Rule, span: Span | None = None) -> str:
    where = f"{TABLE}\n"
    if span:
        where += f"| where {between(span.first(rule), span.until)}\n"
    where += f"| where {condition(rule.find)}\n"
    if not rule.when:
        return where + "| project Id\n| order by Id asc"
    keys = [f"Key{n}" for n in range(1, len(rule.by) + 1)]
    wanted = sorted(calls(rule.when), key=number)
    names = sorted({call.field for call in wanted if call.field})
    there = " and ".join(f"not({condition(Missing(Field(name)))})" for name in rule.by)
    length = f"{rule.seconds}s"
    comma = ", "
    return f"""let Found = materialize({where}| where {there}
| project Id, At, {comma.join([*(f"{key} = {field(Field(name))}" for name, key in zip(rule.by, keys, strict=True)), *(f"Other{column(name)} = {field(Field(name))}" for name in names)])});
Found{f" | where {between(span.since, span.until)}" if span else ""}
| project Id, At, {comma.join(keys)}, Slot = bin(At, {length})
| join kind=inner (
    Found
    | mv-expand Slot = pack_array(bin(At, {length}), bin(At, {length}) + {length}) to typeof(datetime)
    | project-rename OtherAt = At
    | project-away Id
) on {comma.join([*keys, "Slot"])}
| where OtherAt between ((At - {length}) .. At)
| summarize {comma.join(f"{number(call)} = {counted(call)}" for call in wanted)} by Id, At, {comma.join(keys)}
| where {condition(rule.when)}
| summarize Hits = count(), First = min(At) by {comma.join(keys)}
| order by {comma.join(f"{key} asc" for key in keys)}"""
```
:::

:::solution embertongue/meaning.py
```python
"""What a rule means. This is the judge: slow, simple, and short enough to check by reading it."""

import ipaddress
import re
import string
from collections import defaultdict
from datetime import timedelta

from .rule import Rule, Span
from .tree import And, Call, Compare, Missing, Node, Not, OneOf, Or, Within

SMALL = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)
IPV4 = re.compile(r"(?:(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])(?:\.(?!$)|$)){4}")


def small(value):
    """Text is compared without regard to A or a. Only for A to Z: beyond that, languages and databases disagree."""
    return value.translate(SMALL) if isinstance(value, str) else value


def holds(node: Node, event: dict | list[dict]) -> bool:
    """Is it true for this event, or for this list of events? There's only yes and no. A missing value makes every comparison a no."""
    match node:
        case And(parts):
            return all(holds(part, event) for part in parts)
        case Or(parts):
            return any(holds(part, event) for part in parts)
        case Not(part):
            return not holds(part, event)
    have = number(node.left, event) if isinstance(node.left, Call) else small(event[node.left.name])
    if isinstance(node, Missing):
        return have is None
    if have is None:
        return False
    match node:
        case OneOf(_, values):
            return have in {small(value) for value in values}
        case Within(_, net):
            return bool(IPV4.fullmatch(have)) and ipaddress.IPv4Address(have) in ipaddress.IPv4Network(net)
        case Compare(_, op, right):
            right = small(right)
            match op:
                case "==":
                    return have == right
                case "<":
                    return have < right
                case "<=":
                    return have <= right
                case ">":
                    return have > right
                case ">=":
                    return have >= right
                case "contains":
                    return right in have
                case "startswith":
                    return have.startswith(right)
                case "endswith":
                    return have.endswith(right)
    raise TypeError(node)


def number(call: Call, events: list[dict]) -> int:
    values = [small(event[call.field]) for event in events if call.field and event[call.field] is not None]
    match call.name:
        case "count":
            return len(events)
        case "distinct":
            return len(set(values))
        case "sum":
            return sum(values)
    raise TypeError(call)


def results(rule: Rule, events: list[dict], span: Span | None = None) -> list[tuple]:
    """What the rule reports. Without `when`: the id of each event. With it: for each group how many events completed the
    number that `when` asks for, and the time of the first of them."""
    found = [event for event in events if holds(rule.find, event)]
    if not rule.when:
        return sorted((event["id"],) for event in found if not span or span.since <= event["at"] < span.until)
    groups = defaultdict(list)
    for event in found:
        if all(event[name] is not None for name in rule.by):
            groups[tuple(small(event[name]) for name in rule.by)].append(event)
    result = []
    for key, members in groups.items():
        hits = []
        for event in members:
            recent = [
                other
                for other in members
                if event["at"] - timedelta(seconds=rule.seconds) <= other["at"] <= event["at"]
            ]
            if holds(rule.when, recent) and (not span or span.since <= event["at"] < span.until):
                hits.append(event["at"])
        if hits:
            result.append((*key, len(hits), min(hits)))
    return sorted(result)
```
:::

:::solution embertongue/mongo.py
```python
"""From the tree to a MongoDB pipeline. The documents are nested, as they'd come from a sensor."""

import ipaddress

from .events import FIELDS
from .meaning import small
from .rule import Rule, Span
from .tree import And, Call, Compare, Field, Missing, Node, Not, OneOf, Or, Within, calls

COLLECTION = "events"
SIGNS = {"==": "$eq", "<": "$lt", "<=": "$lte", ">": "$gt", ">=": "$gte"}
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
        case Compare(Call() as call, op, right):
            return {SIGNS[op]: [f"${number(call)}", right]}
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
            return {"$and": [{"$ne": [raw(left), None]}, {SIGNS[op]: [field(left), value(right)]}]}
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


def between(first, until) -> dict:
    """Outside of $expr, so that MongoDB can use an index."""
    return {"$match": {"at": {"$gte": first, "$lt": until}}}


def number(call: Call) -> str:
    return f"{call.name}_{call.field}".rstrip("_")


def counted(call: Call, seconds: int) -> dict:
    recent = {"window": {"range": [-seconds * 1000, 0], "unit": "millisecond"}}
    match call:
        case Call("count"):
            return {"$sum": 1} | recent
        case Call("sum", name):
            return {"$sum": raw(Field(name))} | recent
        case Call("distinct", name):
            return {"$addToSet": field(Field(name))} | recent
    raise TypeError(call)


def told(call: Call) -> str | dict:
    """The number itself. $addToSet collects what's missing as well, so take that out before counting."""
    if call.name != "distinct":
        return f"${number(call)}"
    missing = "" if FIELDS[call.field] is str else None
    return {"$size": {"$setDifference": [f"${number(call)}", [missing]]}}


def query(rule: Rule, span: Span | None = None) -> list[dict]:
    steps = [between(span.first(rule), span.until)] if span else []
    steps.append({"$match": {"$expr": condition(rule.find)}})
    if not rule.when:
        return [*steps, {"$project": {"_id": 1}}, {"$sort": {"_id": 1}}]
    keys = {f"key{n}": field(Field(name)) for n, name in enumerate(rule.by, 1)}
    wanted = sorted(calls(rule.when), key=number)
    return [
        *steps,
        {"$match": {"$expr": {"$and": [{"$ne": [raw(Field(name)), None]} for name in rule.by]}}},
        {
            "$setWindowFields": {
                "partitionBy": keys,
                "sortBy": {"at": 1},
                "output": {number(call): counted(call, rule.seconds) for call in wanted},
            }
        },
        *([between(span.since, span.until)] if span else []),
        {"$set": {number(call): told(call) for call in wanted}},
        {"$match": {"$expr": condition(rule.when)}},
        {"$group": {"_id": keys, "hits": {"$sum": 1}, "first": {"$min": "$at"}}},
        {"$sort": {"_id": 1}},
    ]
```
:::

:::solution embertongue/parse.py
```python
"""From text to a tree, with a message that points at the place when something's wrong."""

import ipaddress
import json
import re

from .events import FIELDS, MOST
from .tree import And, Call, Compare, Field, Missing, Node, Not, OneOf, Or, Within

TOKEN = re.compile(
    r"""\s*(?:(?P<text>"(?:[^"\\]|\\.)*")|(?P<number>\d+)|(?P<word>[a-z_]+)|(?P<sign>==|!=|<=|>=|[<>(),]))"""
)
TEXT_OPS = {"==", "!=", "contains", "startswith", "endswith"}
NUMBER_OPS = {"==", "!=", "<", "<=", ">", ">="}


class RuleError(Exception):
    def __init__(self, message: str, text: str = "", place: int = 0) -> None:
        super().__init__(f"{message}\n    {text}\n    {' ' * place}^" if text else message)


class Parser:
    def __init__(self, text: str, about_many: bool = False) -> None:
        self.about_many = about_many  # `when` is about many events, `find` about one
        self.text, self.at, self.tokens = " ".join(text.split("\n")), 0, []
        place = 0
        while self.text[place:].strip():
            found = TOKEN.match(self.text, place)
            if not found:
                place += len(self.text[place:]) - len(self.text[place:].lstrip())
                raise RuleError("I can't read this", self.text, place)
            self.tokens.append((found.lastgroup, found[found.lastgroup], found.start(found.lastgroup)))
            place = found.end()
        self.tokens.append(("end", "the end", len(self.text)))

    def wrong(self, message: str, back: int = 0) -> RuleError:
        return RuleError(message, self.text, self.tokens[self.at - back][2])

    def next(self, *wanted: str) -> bool:
        """Is this the next token? Then step over it."""
        if self.tokens[self.at][0] in ("word", "sign") and self.tokens[self.at][1] in wanted:
            self.at += 1
            return True
        return False

    def need(self, wanted: str) -> None:
        if not self.next(wanted):
            raise self.wrong(f"expected {wanted!r}, and found {self.tokens[self.at][1]!r}")

    def whole(self) -> Node:
        node = self.any_of()
        if self.tokens[self.at][0] != "end":
            raise self.wrong("expected 'and', 'or' or the end")
        return node

    # From loose to tight: or, and, not, one comparison. Each level asks the one below for its parts.
    def any_of(self) -> Node:
        parts = [self.all_of()]
        while self.next("or"):
            parts.append(self.all_of())
        return parts[0] if len(parts) == 1 else Or(tuple(parts))

    def all_of(self) -> Node:
        parts = [self.negated()]
        while self.next("and"):
            parts.append(self.negated())
        return parts[0] if len(parts) == 1 else And(tuple(parts))

    def negated(self) -> Node:
        if self.next("not"):
            return Not(self.negated())
        if self.next("("):
            node = self.any_of()
            self.need(")")
            return node
        return self.comparison()

    def comparison(self) -> Node:
        left, kind = self.call() if self.about_many else self.left()
        if self.about_many:
            return self.compared(left, int)
        if self.next("is"):
            if self.next("missing"):
                return Missing(left)
            self.need("there")
            return Not(Missing(left))
        if self.next("in"):
            self.need("(")
            values = [self.value(kind)]
            while self.next(","):
                values.append(self.value(kind))
            self.need(")")
            return OneOf(left, tuple(values))
        if kind is str and self.next("within"):
            return Within(left, self.net())
        return self.compared(left, kind)

    def compared(self, left: Field | Call, kind: type) -> Node:
        ops = TEXT_OPS if kind is str else NUMBER_OPS
        if not self.next(*ops):
            raise self.wrong(f"expected one of {', '.join(sorted(ops))}")
        op = self.tokens[self.at - 1][1]
        right = self.value(kind)
        return Not(Compare(left, "==", right)) if op == "!=" else Compare(left, op, right)

    def call(self) -> tuple[Call, type]:
        """count(), or distinct(...) of any field, or sum(...) of a number."""
        for name, kinds in ("count", ()), ("distinct", (str, int)), ("sum", (int,)):
            if self.next(name):
                self.need("(")
                field = ""
                if kinds:
                    found, kind = self.left()
                    if kind not in kinds:
                        raise self.wrong("sum needs a number", back=1)
                    field = found.name
                self.need(")")
                return Call(name, field), int
        raise self.wrong("expected count(), distinct(...) or sum(...)")

    def left(self) -> tuple[Field, type]:
        group, text, _ = self.tokens[self.at]
        if group != "word" or text not in FIELDS:
            raise self.wrong(f"expected a field: {', '.join(FIELDS)}")
        self.at += 1
        return Field(text), FIELDS[text]

    def value(self, kind: type) -> str | int:
        group, text, _ = self.tokens[self.at]
        if (group, kind) not in (("text", str), ("number", int)):
            raise self.wrong("expected text in double quotes" if kind is str else "expected a whole number")
        self.at += 1
        if kind is int:
            if int(text) > MOST:
                raise self.wrong(f"the largest number is {MOST}", back=1)
            return int(text)
        try:
            value = json.loads(text, strict=False)
            value.encode()
        except ValueError:
            raise self.wrong("this text has a broken escape in it", back=1) from None
        if not value or "\0" in value:
            raise self.wrong("empty text is the same as missing: say 'is missing'", back=1)
        return value

    def net(self) -> str:
        text = self.value(str)
        try:
            return str(ipaddress.IPv4Network(text))
        except ValueError:
            raise self.wrong('expected a network such as "10.0.0.0/8"', back=1) from None


def parse(text: str, about_many: bool = False) -> Node:
    return Parser(text, about_many).whole()
```
:::

:::solution embertongue/rule.py
```python
"""A rule file: `name: value` on each line. A line that begins with a space belongs to the one before."""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .events import FIELDS
from .parse import RuleError, parse
from .tree import Node

SEVERITIES = ("low", "medium", "high")
NEEDED, COUNTING = {"rule", "title", "severity", "find"}, {"by", "in", "when"}
UNITS = {"s": 1, "m": 60, "h": 3600}


@dataclass(frozen=True)
class Rule:
    name: str
    title: str
    severity: str
    find: Node
    by: tuple[str, ...] = ()  # these three come together, or not at all
    seconds: int = 0
    when: Node | None = None


@dataclass(frozen=True)
class Span:
    """Report what happened from `since` on and before `until`."""

    since: datetime
    until: datetime

    def first(self, rule: Rule) -> datetime:
        """To count, a rule has to look further back than it reports."""
        return self.since - timedelta(seconds=rule.seconds)


def read(text: str) -> Rule:
    parts: dict[str, str] = {}
    last = ""
    for line in text.split("\n"):
        if not line.strip() or line.startswith("#"):
            continue
        if line[0].isspace() and last:
            parts[last] += " " + line.strip()
            continue
        last, colon, value = line.partition(":")
        if not colon or last in parts:
            raise RuleError(f"{line!r}: expected 'name: value', and each name once")
        parts[last] = value.strip()
    needed = NEEDED | COUNTING if COUNTING & parts.keys() else NEEDED
    for word, names in ("missing", needed - parts.keys()), ("unknown", parts.keys() - needed):
        if names:
            raise RuleError(f"{word}: {', '.join(sorted(names))}")
    if parts["severity"] not in SEVERITIES:
        raise RuleError(f"severity has to be one of {', '.join(SEVERITIES)}")
    rule = Rule(parts["rule"], parts["title"], parts["severity"], parse(parts["find"]))
    if "when" not in parts:
        return rule
    by = tuple(name.strip() for name in parts["by"].split(","))
    if set(by) - FIELDS.keys() or len(set(by)) < len(by):
        raise RuleError(f"by: expected fields, each one once: {', '.join(FIELDS)}")
    length = re.fullmatch(r"([1-9][0-9]{0,4})([smh])", parts["in"])
    if not length:
        raise RuleError("in: expected a length such as 30s, 5m or 2h")
    return Rule(
        rule.name,
        rule.title,
        rule.severity,
        rule.find,
        by,
        int(length[1]) * UNITS[length[2]],
        parse(parts["when"], about_many=True),
    )


def load(path: str | Path) -> Rule:
    try:
        return read(Path(path).read_text(encoding="utf-8"))
    except RuleError as err:
        raise RuleError(f"{path}: {err}") from None
```
:::

:::solution embertongue/sql.py
```python
"""From the tree to SQL for PostgreSQL. The table has a column for each field."""

import ipaddress

from .events import FIELDS
from .meaning import small
from .rule import Rule, Span
from .tree import And, Call, Compare, Field, Missing, Node, Not, OneOf, Or, Within, calls

TABLE = "events"
OCTET = "(25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])"


def value(v: str | int) -> str:
    """A constant. The only thing that's special in standard SQL text is the quote."""
    return str(v) if isinstance(v, int) else "'" + small(v).replace("'", "''") + "'"


def field(f: Field) -> str:
    """Text in small letters. With COLLATE "C" that means A to Z, whatever language the server is set to."""
    name = f'"{f.name}"'
    return f'lower({name} COLLATE "C")' if FIELDS[f.name] is str else name


def condition(node: Node) -> str:
    """Always true or false, and never NULL. That's what `coalesce` at each comparison is for."""
    match node:
        case And(parts):
            return "(" + " AND ".join(map(condition, parts)) + ")"
        case Or(parts):
            return "(" + " OR ".join(map(condition, parts)) + ")"
        case Not(part):
            return f"NOT {condition(part)}"
        case Missing(left):
            return f'("{left.name}" IS NULL)'
        case OneOf(left, values):
            return f"coalesce({field(left)} IN ({', '.join(map(value, values))}), false)"
        case Within(left, net):
            return within(left, net)
        case Compare(Call() as call, op, right):
            return f"{number(call)} {op.replace('==', '=')} {right}"
        case Compare(left, "==", right):
            return f"coalesce({field(left)} = {value(right)}, false)"
        case Compare(left, "contains", right):
            return f"coalesce(strpos({field(left)}, {value(right)}) > 0, false)"
        case Compare(left, "startswith", right):
            return f"coalesce(starts_with({field(left)}, {value(right)}), false)"
        case Compare(left, "endswith", right):
            return f"coalesce(right({field(left)}, {len(right)}) = {value(right)}, false)"
        case Compare(left, op, right):
            return f"coalesce({field(left)} {op} {value(right)}, false)"
    raise TypeError(node)


def within(left: Field, net: str) -> str:
    """Only what looks like an address is turned into one. CASE makes sure of the order."""
    looks_right = rf"'^{OCTET}(\.{OCTET}){{3}}$'"
    return f'CASE WHEN "{left.name}" ~ {looks_right} THEN "{left.name}"::inet <<= \'{ipaddress.IPv4Network(net)}\'::inet ELSE false END'


def between(first, until) -> str:
    return f"at >= '{first.isoformat()}' AND at < '{until.isoformat()}'"


def number(call: Call) -> str:
    """The name of the column that holds this number."""
    return f"{call.name}_{call.field}".rstrip("_")


def counted(call: Call) -> str:
    """The number for the events in the frame. DISTINCT isn't allowed there, so collect the values and count them later."""
    match call:
        case Call("count"):
            return "count(*) OVER recent"
        case Call("sum", name):
            return f'coalesce(sum("{name}") OVER recent, 0)'
        case Call("distinct", name):
            return f"array_agg({field(Field(name))}) OVER recent"
    raise TypeError(call)


def query(rule: Rule, span: Span | None = None) -> str:
    where = condition(rule.find)
    if not rule.when:
        return f"SELECT id\nFROM {TABLE}\nWHERE {where}{f' AND {between(span.since, span.until)}' if span else ''}\nORDER BY id"
    keys = [f"key{n}" for n in range(1, len(rule.by) + 1)]
    wanted = sorted(calls(rule.when), key=number)
    there = "".join(f' AND "{name}" IS NOT NULL' for name in rule.by)
    again = [
        f"(SELECT count(DISTINCT v) FROM unnest({number(c)}) v) AS {number(c)}" if c.name == "distinct" else number(c)
        for c in wanted
    ]
    comma = ",\n           "
    return f"""WITH found AS (
    SELECT at, {comma.join(f"{field(Field(name))} AS {key}" for name, key in zip(rule.by, keys, strict=True))},
           {comma.join(f"{counted(call)} AS {number(call)}" for call in wanted)}
    FROM {TABLE}
    WHERE {where}{there}{f" AND {between(span.first(rule), span.until)}" if span else ""}
    WINDOW recent AS (PARTITION BY {", ".join(field(Field(name)) for name in rule.by)} ORDER BY at
                      RANGE BETWEEN interval '{rule.seconds} seconds' PRECEDING AND CURRENT ROW)
), numbers AS (
    SELECT at, {", ".join([*keys, *again])}
    FROM found{f" WHERE {between(span.since, span.until)}" if span else ""}
)
SELECT {", ".join(keys)}, count(*) AS hits, min(at) AS first
FROM numbers
WHERE {condition(rule.when)}
GROUP BY {", ".join(keys)}
ORDER BY {", ".join(keys)}"""
```
:::

:::solution embertongue/tree.py
```python
"""A condition as a tree. The parser builds it, and everything else walks over it."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    name: str


@dataclass(frozen=True)
class Call:
    """A number about many events: count(), distinct(user) or sum(bytes)."""

    name: str
    field: str = ""


@dataclass(frozen=True)
class Compare:
    left: Field | Call
    op: str  # ==  <  <=  >  >=  contains  startswith  endswith
    right: str | int


@dataclass(frozen=True)
class OneOf:
    left: Field
    values: tuple[str | int, ...]


@dataclass(frozen=True)
class Within:
    left: Field
    net: str  # 10.0.0.0/8


@dataclass(frozen=True)
class Missing:
    left: Field


@dataclass(frozen=True)
class Not:
    part: "Node"


@dataclass(frozen=True)
class And:
    parts: tuple["Node", ...]


@dataclass(frozen=True)
class Or:
    parts: tuple["Node", ...]


Node = Compare | OneOf | Within | Missing | Not | And | Or


def calls(node: Node) -> set[Call]:
    """All the calls in a condition."""
    match node:
        case Compare(Call() as call):
            return {call}
        case Not(part):
            return calls(part)
        case And(parts) | Or(parts):
            return set().union(*map(calls, parts))
    return set()


def show(node: Node) -> str:
    """The tree as text again. Parsing it gives the same tree."""
    import json

    def value(v: str | int) -> str:
        return json.dumps(v, ensure_ascii=False)

    def inner(part: Node) -> str:
        return f"({show(part)})" if isinstance(part, And | Or) else show(part)

    match node:
        case Compare(Call(name, field), op, right):
            return f"{name}({field}) {op} {right}"
        case Compare(left, op, right):
            return f"{left.name} {op} {value(right)}"
        case OneOf(left, values):
            return f"{left.name} in ({', '.join(map(value, values))})"
        case Within(left, net):
            return f"{left.name} within {value(net)}"
        case Missing(left):
            return f"{left.name} is missing"
        case Not(part):
            return f"not {inner(part)}"
        case And(parts):
            return " and ".join(map(inner, parts))
        case Or(parts):
            return " or ".join(map(inner, parts))
```
:::

:::solution tests/test_engines.py
```python
import unittest
from datetime import timedelta

from embertongue import nasty
from embertongue.compare import difference
from embertongue.engines import Kusto, Mongo, Postgres, wanted
from embertongue.rule import Rule, Span, read

from . import START, event


def finding(text: str) -> Rule:
    return read(f"rule: r\ntitle: t\nseverity: low\nfind: {text}")


def counting(when: str, by: str = "source", length: str = "5m") -> Rule:
    return read(f'rule: r\ntitle: t\nseverity: low\nfind: kind == "x"\nby: {by}\nin: {length}\nwhen: {when}')


class Engine:
    """Every engine has to pass the same tests."""

    make = None

    @classmethod
    def setUpClass(cls) -> None:
        if cls.make not in wanted():
            raise unittest.SkipTest("not wanted")
        cls.engine = cls.make()

    def agree(self, rules: list[Rule], events: list[dict], span: Span | None = None) -> None:
        self.engine.fill(events)
        found = [difference(self.engine, rule, events, span) for rule in rules]
        self.assertEqual([text for text in found if text][:5], [])

    def test_every_operator_with_every_nasty_value(self):
        self.agree([finding(text) for text in nasty.conditions()], nasty.events())

    def test_and_or_not_with_missing_values(self):
        texts = (
            'not (user == "a" and port > 1)',
            'not (user == "a" or port > 1)',
            'not not user == "a"',
            'user is there and not (user == "a" or not port is missing)',
            '(user == "a" or port == 1) and not (host == "a" and bytes > 1)',
        )
        self.agree([finding(text) for text in texts], nasty.events())

    def test_the_edge_of_the_window(self):
        for last, hits in (300, 1), (300.001, 0), (300.0019, 0), (300.0009, 1):
            events = [event(1, 0, kind="x", source="s"), event(2, last, kind="x", source="s")]
            self.engine.fill(events)
            rows = self.engine.run(counting("count() >= 2"))
            self.assertEqual(sum(row[-2] for row in rows), hits, last)

    def test_events_in_the_same_millisecond_count_for_each_other(self):
        self.agree(
            [counting("count() >= 3"), counting("count() == 3")],
            [event(n, 5, kind="x", source="s") for n in range(1, 4)],
        )

    def test_groups_ignore_case_and_leave_out_what_is_missing(self):
        events = [
            event(n, n, kind="x", source=source, user=user)
            for n, (source, user) in enumerate(
                [("a", "U"), ("A", "u"), (None, "u"), ("a", None), ("é", "u"), ("É", "u")], 1
            )
        ]
        self.agree([counting("count() >= 1", by) for by in ("source", "source, user", "user")], events)

    def test_missing_values_are_no_name_and_no_bytes(self):
        events = [
            event(n, n, kind="x", source="s", user=user, bytes=size)
            for n, (user, size) in enumerate([(None, None), ("a", None), ("A", 5), ("b", 0)], 1)
        ]
        whens = (
            "distinct(user) == 0",
            "distinct(user) >= 2",
            "sum(bytes) == 0",
            "sum(bytes) >= 5",
            "distinct(bytes) == 2",
            "not distinct(port) > 0",
        )
        self.agree([counting(when) for when in whens], events)

    def test_a_day_in_pieces_gives_the_same_as_a_day(self):
        events = [event(n, n * 47, kind="x", source="s", user=f"u{n % 5}") for n in range(1, 80)]
        rule, step, total = counting("count() >= 6 and distinct(user) >= 5"), timedelta(minutes=7), 0
        self.engine.fill(events)
        for n in range(10):
            span = Span(START + n * step, START + (n + 1) * step)
            self.assertEqual(difference(self.engine, rule, events, span), "")
            total += sum(row[-2] for row in self.engine.run(rule, span))
        self.assertEqual(total, self.engine.run(rule)[0][-2])

    def test_a_span_for_a_rule_that_does_not_count(self):
        events = [event(n, n, kind="x") for n in range(10)]
        self.agree([finding('kind == "x"')], events, Span(START + timedelta(seconds=3), START + timedelta(seconds=6)))


class Sql(Engine, unittest.TestCase):
    make = Postgres


class Kql(Engine, unittest.TestCase):
    make = Kusto


class MongoDB(Engine, unittest.TestCase):
    make = Mongo
```
:::

:::solution tests/test_language.py
```python
import unittest

from embertongue.events import clean, moment
from embertongue.meaning import holds
from embertongue.parse import RuleError, parse
from embertongue.rule import read
from embertongue.tree import And, Call, Compare, Field, Not, Or, show

from . import event

A, B, C = (Compare(Field("port"), "==", n) for n in (1, 2, 3))


class Reading(unittest.TestCase):
    def test_and_binds_tighter_than_or_and_not_tightest(self):
        self.assertEqual(parse("port == 1 or port == 2 and port == 3"), Or((A, And((B, C)))))
        self.assertEqual(parse("(port == 1 or port == 2) and port == 3"), And((Or((A, B)), C)))
        self.assertEqual(parse("not port == 1 and port == 2"), And((Not(A), B)))

    def test_shown_and_read_again_it_is_the_same(self):
        for text in (
            'user contains "a\\"b\\\\n" or not (port in (1, 2) and user is missing)',
            'source within "10.0.0.0/8" and (host endswith "é" or host is there)',
        ):
            self.assertEqual(parse(show(parse(text))), parse(text))

    def test_mistakes_are_shown_where_they_are(self):
        for text, message, place in (
            ("prot == 1", "expected a field", 0),
            ('port == "1"', "whole number", 8),
            ("port == 1 port", "expected 'and'", 10),
            ('user == ""', "is missing", 8),
            ("user = 1", "can't read", 5),
            ("(port == 1", r"expected '\)'", 10),
            ('source within "10.0.0.1/8"', "network", 14),
            ("user < 5", "expected one of", 5),
            ('user == "\\ud800"', "broken escape", 8),
        ):
            with self.subTest(text), self.assertRaisesRegex(RuleError, message) as caught:
                parse(text)
            self.assertEqual(str(caught.exception).split("\n")[-1], " " * (4 + place) + "^")

    def test_a_rule_file(self):
        rule = read("# hello\nrule: r\ntitle: a: b\nseverity: low\nfind: port == 1\n  or port == 2\n")
        self.assertEqual((rule.title, rule.find), ("a: b", Or((A, B))))
        rule = read(
            "rule: r\ntitle: t\nseverity: low\nfind: port == 1\nby: source, user\nin: 5m\nwhen: count() >= 3 and not sum(bytes) == 0"
        )
        self.assertEqual((rule.by, rule.seconds), (("source", "user"), 300))
        self.assertEqual(rule.when, And((Compare(Call("count"), ">=", 3), Not(Compare(Call("sum", "bytes"), "==", 0)))))
        self.assertEqual(parse(show(rule.when), about_many=True), rule.when)
        for bad in (
            "by: color",
            "by: user, user",
            "in: 5",
            "in: 0m",
            "when: port > 1",
            "when: sum(user) > 1",
            "when: count() > ",
        ):
            name = bad.split(":")[0]
            text = {"by": "by: user", "in": "in: 5m", "when": "when: count() > 1"} | {name: bad}
            with self.subTest(bad), self.assertRaises(RuleError):
                read("rule: r\ntitle: t\nseverity: low\nfind: port == 1\n" + "\n".join(text.values()))
        for text in "rule: r", "rule: r\nrule: r", "nonsense", "rule: r\ntitle: t\nseverity: red\nfind: port == 1":
            with self.assertRaises(RuleError):
                read(text)


class Meaning(unittest.TestCase):
    def check(self, text: str, want: bool, **fields) -> None:
        self.assertIs(holds(parse(text), event(**fields)), want, f"{text} for {fields}")

    def test_missing_is_never_equal_and_not_just_turns_it_round(self):
        self.check('user == "anna"', False)
        self.check('user != "anna"', True)
        self.check("port < 10", False)
        self.check("not port < 10", True)
        self.check("user is missing", True, user="")

    def test_text_ignores_case_from_a_to_z_and_nothing_else(self):
        self.check('user == "ANNA"', True, user="anna")
        self.check('user in ("x", "Anna")', True, user="aNNA")
        self.check('user == "É"', False, user="é")
        self.check('command contains "HTTP"', True, command="see https://x")
        self.check('user endswith "longer than it"', False, user="it")

    def test_networks(self):
        self.check('source within "10.0.0.0/8"', True, source="10.255.0.1")
        for odd in "11.0.0.1", "10.0.0.256", "10.0.0", "010.0.0.1", "10.0.0.1 ", "10.0.0.1\n", "::ffff:10.0.0.1", "n/a":
            self.check('source within "10.0.0.0/8"', False, source=odd)
        self.check('source within "0.0.0.0/0"', True, source="203.0.113.7")


class Cleaning(unittest.TestCase):
    def test_bad_values_are_refused(self):
        for bad in (
            {"port": "80"},
            {"port": -1},
            {"port": True},
            {"user": 5},
            {"user": "a\0"},
            {"user": "\ud800"},
            {"bytes": 2**41},
        ):
            with self.assertRaises(ValueError, msg=bad):
                event(**bad)

    def test_times_are_utc_and_whole_milliseconds(self):
        self.assertEqual(moment("2026-12-14T12:00:00.123987+02:00").isoformat(), "2026-12-14T10:00:00.123000+00:00")
        with self.assertRaises(ValueError):
            clean({"id": 1, "at": "2026-12-14T12:00:00"})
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
from embertongue.rule import read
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
            troubles = [
                trouble
                for text in nasty.conditions()
                if (trouble := difference(engine, read(f"rule: r\ntitle: t\nseverity: low\nfind: {text}"), events))
            ]
        print(f"== {title}: {len(troubles)} of {len(nasty.conditions())} conditions are wrong")
        if troubles:
            print(re.sub(r"\n(?=\S)", "\n    ", troubles[0]))
```
:::

## Self-check

> [!CHECK]
> - What does an attack look like that windows by the clock miss?
> - Why does each event go into two slots in KQL?
> - Which kind of join do you get in KQL if you don't say one?
> - Why does a rule have to look further back than it reports?

## Checkpoint

The language is complete. But the bug in step 4 leaves a bad feeling: what else is there that I haven't thought of? In F3.6 you build a machine that doesn't need to be thought for.
