---
title: "F4.4: What's gone should stay gone"
group: "Level 4: Expert (pyregrid)"
summary: Delete rows while a server isn't listening, watch them come back from the dead, and learn how long a tombstone has to stand and what it costs.
decks: [nosql]
labs: [linux-scheduled-tasks]
tags: [nosql, cassandra, python]
---
## What you'll build

An address turns out to belong to a customer, and they have a right to be forgotten. In all tables, on all servers, and also if a sensor sends something about them an hour later:

```text
$ python -m pyregrid when 198.51.100.7
2026-12-24 22:29  198.51.100.7      gate-oslo   login
2026-12-24 22:29  198.51.100.7      gate-oslo   login
2026-12-24 22:29  198.51.100.7      gate-oslo   login
seen 0 times by collectors
$ python -m pyregrid forget 198.51.100.7
3 sightings deleted
$ python -m pyregrid saw 198.51.100.7 gate-lyon e9 "login, sent an hour late"
confirmed
$ python -m pyregrid sweep
1 late sightings deleted
$ python -m pyregrid when 198.51.100.7
seen 0 times by collectors
```

And without anybody asking for it, everything goes away after 90 days.

## What you'll learn

- Why deleting is a kind of writing
- **Zombies**: how deleted rows come back, and spread
- `gc_grace_seconds`, and why **repair** isn't something you can skip
- What it costs to read past a hundred thousand tombstones
- To let time do the deleting

## Break it: the dead come back

You know tombstones from F3.3: an LSM engine can't take a row out of a sorted file, so it writes a mark that says "gone". In peatbed, a tombstone could go when it had reached the lowest level. With three copies on three servers, there's one more question: **have all of them heard about it?**

`lab/ghosts.py` deletes 200 rows while `north3` is cut off, for so long that there are no hints any more. One table keeps its tombstones for ten days, as usual. The other one for a second, because somebody wanted to save space:

```text
$ python -m lab.ghosts
rows found with QUORUM, after all 200 were deleted:

tombstones are kept   at first  again  once more
10 days                      0      0          0
1 second                   135    179        192
```

The rows were deleted with `QUORUM`, confirmed, and read with `QUORUM`. `W + R > N` holds. And they're back.

What happened? On `north1` and `north2`, the tombstones were cleared away together with the rows. So these two know **nothing** about the rows, not even that they were deleted. Then `north3` comes back and still has them. Two copies are compared: one says "here's a row", the other one says nothing at all. For Cassandra this looks like a server that has missed a write. So it helps, and copies the row over. That's why there are more of them with each question, until all three servers have them again. **Read repair spreads the dead.**

With tombstones that are kept, the comparison is "a row from three o'clock" against "deleted at four". The later one wins, and `north3` learns about it.

> [!WARNING]
> A server that was away for longer than `gc_grace_seconds` must not come back with its old data. Delete its files and let it fill up again from the others.

## Step 1: repair, or don't delete

So this is the deal: a tombstone is kept for ten days (`gc_grace_seconds = 864000`). Within these ten days **you** have to make sure that all copies have heard about it. Reading does it by chance, and hints only for three hours. Only a repair does it for certain. It compares all copies of all rows and brings what's missing:

```text
$ docker compose exec north1 nodetool repair -full pyregrid | tail -1
[2026-12-24 22:30:37,668] Repair completed successfully
```

It doesn't compare row by row. Each server makes a tree of checksums over its part, and only where they differ are rows sent. (Such a tree is called a Merkle tree.) Without differences, it's nearly only reading.

In a real cluster, each server repairs its own first part, one after the other, once a week. A line in the crontab of each does it, with a different day for each:

```text
0 2 * * 1  nodetool repair -pr -full pyregrid || mail -s "no repair" ops@example.org < /dev/null
```

Once a week leaves three days to notice that it failed, and to do it again. In `cassandra.yaml` of the newest 5.0 versions there's also `auto_repair`, which plans this by itself. It's switched off at first. Whichever you take, watch **when the last one was finished**, not whether one was started.

## Step 2: how to forget

```python
def forget(session: Session, indicator: str) -> int:
    """How many sightings were there? First of all, the plan is written down, in case we die on the way."""
    month = datetime.now(UTC).date().replace(day=1)
    _run(session, "INSERT INTO forgotten (month, indicator) VALUES (?, ?)", [month, indicator])
    return _remove(session, indicator)


def _remove(session: Session, indicator: str) -> int:
    """Look at every single day. `days` may not know all of them when something is arriving just now."""
    today = datetime.now(UTC).date()
    where, days = "WHERE indicator = ? AND day IN ?", [today - timedelta(days=n) for n in range(-1, KEPT)]
    rows = _run(session, f"SELECT sensor, at, event FROM by_indicator {where}", [indicator, days]).all()
    for sensor, at, event in rows:
        one = [sensor, hour_of(at), at, event]
        _run(session, "DELETE FROM by_sensor WHERE sensor = ? AND hour = ? AND at = ? AND event = ?", one)
    _run(session, f"DELETE FROM by_indicator {where}", [indicator, days])
    for table in ("days", "totals", "verdicts"):
        _run(session, f"DELETE FROM {table} WHERE indicator = ?", [indicator])
    return len(rows)
```

Four thoughts are in these lines:

- First the **plan** is written down, then something is deleted. If the program dies in between, the plan is there, and it can be done again. You know that order from F3.2 and from the outbox.
- `by_sensor` has another key, so each of its rows has to be found through `by_indicator`. The price of storing something twice is deleting it twice.
- A whole partition goes with a single tombstone, not with one for each row.
- It doesn't trust `days`. A late sighting may be in one table already and not yet in the other one. So it goes through all 91 days. That costs a few milliseconds.

Then there's what arrives late. A gate was offline, and its spool still has a sighting of this customer. It's written **after** the deletion, so it wins. Nobody can prevent that beforehand. But it can be cleaned up afterwards, if somebody remembers what was to be forgotten:

```python
def sweep(session: Session) -> int:
    """Forget everything again that was to be forgotten in this month or the last one. Run it every hour."""
    this = datetime.now(UTC).date().replace(day=1)
    return sum(
        _remove(session, indicator)
        for month in (this, (this - timedelta(days=1)).replace(day=1))
        for (indicator,) in _run(session, "SELECT indicator FROM forgotten WHERE month = ?", [month]).all()
    )
```

Every hour, everything on the list is deleted again. Mostly that finds nothing. The list goes away by itself, too, after 90 days, since it holds exactly what we should forget.

## Step 3: let time do it

The best way to delete is not to have to. Each row gets its end when it's born:

```sql
ALTER TABLE by_indicator WITH default_time_to_live = 7776000
    AND compaction = {'class': 'TimeWindowCompactionStrategy', 'compaction_window_unit': 'DAYS', 'compaction_window_size': 1};
```

`default_time_to_live` is given in seconds and counts for rows that are written from now on. The ones from before stay for ever.

The second part is about the files. Usually files of similar size are merged, and then old and new rows are mixed, and a file always has something in it that still counts. `TimeWindowCompactionStrategy` keeps each day in its own files. After 90 days, all rows in such a file are over, and the file is **deleted as a whole**. Nothing is read, nothing merged. It's the same trick as partitions for each month in a relational database.

It only works if rows are written in order of time and deleted seldom. A log is like that.

## Step 4: a list of things to do

Here's a mistake that sooner or later everybody makes with Cassandra. Somebody needs a list of jobs: new ones are put at the end, the next one is taken from the front, and what's done is deleted. How long does it take to find the next one?

```text
$ python -m lab.todo
done and deleted   the next one   the next one after the last
               0         5.9 ms                        5.4 ms
           1,000        13.7 ms                        3.9 ms
          10,000        39.9 ms                        5.5 ms
          50,000        54.0 ms                        2.9 ms
         100,000        97.4 ms                        3.0 ms
         101,000        refused                        4.8 ms
```

There's **one** row in this table. In the middle column, the servers have to read past all tombstones first, since each could belong to the row that they're looking for. And at more than 100,000, they refuse. That limit protects them: a few of these questions at the same time, and their memory is full.

On the right, the same question says where to begin: `n > ?`, with the last one that was done. Then nobody has to walk past the graves.

So: Cassandra isn't a queue. If you need one, F1.3 and Redis are better at it. If it has to be here, remember where you were, or give each hour its own partition and never look at the old ones again.

```text
$ python -m unittest 2>&1 | tail -3
Ran 16 tests in 13.986s

OK
```

## Practice

**1.** A colleague sets `gc_grace_seconds` to 0 for `by_indicator`. "We never delete there, everything goes by TTL." Are they right?

:::answer
For rows that end by themselves, it would nearly be fine: every copy knows the end of its own row and doesn't need a message. But `forget` deletes in this table. Then the dead can come back, as in the experiment. There's a second trap: hints aren't kept for longer than `gc_grace_seconds` either. With 0, a server that was away for a minute gets none.
:::

**2.** A server was off for twelve days, and somebody starts it again. What do you do, if you notice at once? And what if you notice after a day?

:::answer
At once: stop it, delete its data, and let it fill up from the others, as a replacement for itself. Then no old row was ever read. After a day it's too late for that, because read repair has already spread some of them. Now `sweep` helps for what's on the list, and the list goes back up to two months. For everything else that was deleted by hand, there's no way to tell the dead from the living. That's why it's worth having a list.
:::

**3.** `sweep` goes through this month and the last one. Is that enough?

:::answer
For everything that arrives up to a month late, always. What can come later than that? A spool on a gate that was in a cupboard for half a year. If that's possible in your company, don't make the list longer, but let `send` throw away what's older than 30 days. A limit at the entrance is easier to keep than one for clearing up.
:::

## The files

:::solution schema/003-forgetting.cql
```sql
-- Everything goes away by itself after 90 days. Files hold one day each, and a file whose rows are all over is thrown
-- away as a whole.
ALTER TABLE by_indicator WITH default_time_to_live = 7776000
    AND compaction = {'class': 'TimeWindowCompactionStrategy', 'compaction_window_unit': 'DAYS', 'compaction_window_size': 1};

ALTER TABLE by_sensor WITH default_time_to_live = 7776000
    AND compaction = {'class': 'TimeWindowCompactionStrategy', 'compaction_window_unit': 'DAYS', 'compaction_window_size': 1};

ALTER TABLE days WITH default_time_to_live = 7776000;

-- What was to be forgotten, so that we can do it again when something arrives late.
CREATE TABLE IF NOT EXISTS forgotten (
    month date,
    indicator text,
    PRIMARY KEY (month, indicator)
) WITH default_time_to_live = 7776000;
```
:::

:::solution pyregrid/__main__.py
```python
"""python -m pyregrid COMMAND

deploy                               make the tables
saw INDICATOR SENSOR EVENT [NOTE]    write down what a sensor has seen, just now
collect SENSOR                       read sightings from standard input, one JSON object in each line
send                                 send again what the servers couldn't confirm
when INDICATOR                       when was this seen last, and by whom?
sensor NAME                          what has this sensor seen in this hour?
verdict INDICATOR                    what do we think of it, and since when?
decide INDICATOR VERDICT WHO WHY AFTER
                                     AFTER is the version that you have seen (0 if there's none)
forget INDICATOR                     delete everything about it
sweep                                delete again what has arrived late (run it every hour)
"""

import sys
from datetime import UTC, datetime

from . import sightings, spool, verdicts
from .collect import collect
from .db import connect, deploy
from .forget import forget, sweep
from .sightings import Sighting
from .totals import total


def show(one: Sighting) -> None:
    print(f"{one.at:%Y-%m-%d %H:%M}  {one.indicator:<18}{one.sensor:<12}{one.note}")


def main(command: str = "", *args: str) -> None:
    if command == "deploy":
        return deploy()
    now = datetime.now(UTC)
    match command, *args:
        case ["saw", indicator, sensor, event, *note]:
            sure = spool.add(connect, Sighting(indicator, now, sensor, event, *note))
            print("confirmed" if sure else "not confirmed, kept in spool/")
        case ["collect", sensor]:
            print("{} confirmed, {} kept in spool/".format(*collect(connect(), sensor, sys.stdin)))
        case ["send"]:
            print(spool.send(connect()), "sent")
        case ["when", indicator]:
            session = connect()
            for one in sightings.latest(session, indicator):
                show(one)
            print("seen", total(session, indicator), "times by collectors")
        case ["sensor", name]:
            for one in sightings.of_sensor(connect(), name, now):
                show(one)
        case ["verdict", indicator]:
            for v in verdicts.history(connect(), indicator):
                print(f"{v.version:>3}  {v.at:%Y-%m-%d %H:%M}  {v.verdict:<11}{v.who:<8}{v.why}")
        case ["decide", indicator, verdict, who, why, after]:
            try:
                print("version", verdicts.decide(connect(), indicator, verdict, who, why, int(after)).version)
            except verdicts.Overtaken as other:
                sys.exit(f"not written: {other}")
        case ["forget", indicator]:
            print(forget(connect(), indicator), "sightings deleted")
        case ["sweep"]:
            print(sweep(connect()), "late sightings deleted")
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution pyregrid/forget.py
```python
"""Forgetting an indicator everywhere: in all tables, on all servers, and also when something arrives late."""

from datetime import UTC, datetime, timedelta

from cassandra.cluster import Session

from .db import prepared
from .sightings import hour_of

KEPT = 91  # days, and then the servers throw it away themselves (schema/003)


def forget(session: Session, indicator: str) -> int:
    """How many sightings were there? First of all, the plan is written down, in case we die on the way."""
    month = datetime.now(UTC).date().replace(day=1)
    _run(session, "INSERT INTO forgotten (month, indicator) VALUES (?, ?)", [month, indicator])
    return _remove(session, indicator)


def _remove(session: Session, indicator: str) -> int:
    """Look at every single day. `days` may not know all of them when something is arriving just now."""
    today = datetime.now(UTC).date()
    where, days = "WHERE indicator = ? AND day IN ?", [today - timedelta(days=n) for n in range(-1, KEPT)]
    rows = _run(session, f"SELECT sensor, at, event FROM by_indicator {where}", [indicator, days]).all()
    for sensor, at, event in rows:
        one = [sensor, hour_of(at), at, event]
        _run(session, "DELETE FROM by_sensor WHERE sensor = ? AND hour = ? AND at = ? AND event = ?", one)
    _run(session, f"DELETE FROM by_indicator {where}", [indicator, days])
    for table in ("days", "totals", "verdicts"):
        _run(session, f"DELETE FROM {table} WHERE indicator = ?", [indicator])
    return len(rows)


def sweep(session: Session) -> int:
    """Forget everything again that was to be forgotten in this month or the last one. Run it every hour."""
    this = datetime.now(UTC).date().replace(day=1)
    return sum(
        _remove(session, indicator)
        for month in (this, (this - timedelta(days=1)).replace(day=1))
        for (indicator,) in _run(session, "SELECT indicator FROM forgotten WHERE month = ?", [month]).all()
    )


def _run(session: Session, text: str, values: list):
    return session.execute(prepared(session, text), values)
```
:::

:::solution tests/test_forget.py
```python
from datetime import UTC, datetime, timedelta

from pyregrid.forget import forget, sweep
from pyregrid.sightings import Sighting, add, latest, of_sensor
from pyregrid.totals import Totals, total
from pyregrid.verdicts import decide, history

from .base import Case


class Forget(Case):
    def setUp(self):
        super().setUp()
        self.now = datetime.now(UTC).replace(microsecond=0)
        self.many = [
            Sighting(f"{self.mine}/{who}", self.now - timedelta(days=n), f"{self.mine}/gate", f"{who}{n}")
            for who in ("me", "other")
            for n in range(3)
        ]
        for one in self.many:
            add(self.session, one)

    def everything(self, who: str) -> list[Sighting]:
        found = latest(self.session, f"{self.mine}/{who}")
        by_sensor = [
            one
            for day in range(3)
            for one in of_sensor(self.session, f"{self.mine}/gate", self.now - timedelta(days=day))
        ]
        self.assertEqual([one for one in by_sensor if one.indicator == f"{self.mine}/{who}"], found)
        return found

    def test_it_is_gone_everywhere_and_the_others_stay(self):
        me = f"{self.mine}/me"
        totals = Totals(self.session)
        totals.add(me)
        totals.write()
        decide(self.session, me, "harmless", "mira", "a customer", 0)
        self.assertEqual(forget(self.session, me), 3)
        self.assertEqual(self.everything("me"), [])
        self.assertEqual((total(self.session, me), history(self.session, me)), (0, []))
        self.assertEqual(len(self.everything("other")), 3)
        self.assertEqual(forget(self.session, me), 0)

    def test_what_arrives_late_goes_with_the_next_sweep(self):
        forget(self.session, f"{self.mine}/me")
        add(self.session, self.many[0])
        self.assertEqual(len(self.everything("me")), 1)
        sweep(self.session)
        self.assertEqual(self.everything("me"), [])

    def test_everything_has_an_end(self):
        text = "SELECT ttl(note) FROM by_indicator WHERE indicator = %s AND day = %s"
        left = self.session.execute(text, [f"{self.mine}/me", self.now.date()]).one()[0]
        self.assertTrue(89 * 86400 < left <= 90 * 86400)
```
:::

:::solution lab/ghosts.py
```python
"""python -m lab.ghosts: 200 rows are deleted while north3 can't hear it. Are they still gone afterwards?"""

import time

from cassandra import ConsistencyLevel
from cassandra.cluster import Session

from pyregrid.db import KEYSPACE, connect

from .servers import compose, cut, heal, wait_until

COUNT, TABLES = 200, {"lab_patient": 864000, "lab_hasty": 1}  # so many seconds a tombstone is kept


def each(session: Session, text: str) -> list:
    statement = session.prepare(text)
    statement.consistency_level = ConsistencyLevel.QUORUM
    return [session.execute(statement, [f"row {n}"]).one() for n in range(COUNT)]


def nodetool(*args: str) -> None:
    for name in ("north1", "north2"):
        compose("exec", "-T", name, "nodetool", *args)


def alive(session: Session, table: str) -> int:
    return sum(row is not None for row in each(session, f"SELECT id FROM {table} WHERE id = ?"))


def main() -> None:
    session = connect()
    for table, grace in TABLES.items():
        session.execute(f"DROP TABLE IF EXISTS {table}", timeout=30)
        session.execute(f"CREATE TABLE {table} (id text PRIMARY KEY) WITH gc_grace_seconds = {grace}", timeout=30)
        each(session, f"INSERT INTO {table} (id) VALUES (?)")
    nodetool("disablehandoff")  # as if north3 were away for longer than three hours: nobody writes hints any more
    cut("north3")
    try:
        wait_until("north1", "north3", up=False)
        wait_until("north2", "north3", up=False)
        for table in TABLES:
            each(session, f"DELETE FROM {table} WHERE id = ?")
        time.sleep(2)
        for table in TABLES:  # tidying up happens now and then by itself. We don't want to wait for it.
            nodetool("flush", KEYSPACE, table)
            nodetool("compact", KEYSPACE, table)
    finally:
        heal("north3")
        nodetool("enablehandoff")
    wait_until("north1", "north3", up=True)
    wait_until("north3", "north1", up=True)
    print("rows found with QUORUM, after all 200 were deleted:\n")
    print(f"{'tombstones are kept':<21}{'at first':>9}{'again':>7}{'once more':>11}")
    for table, name in zip(TABLES, ("10 days", "1 second"), strict=True):
        found = [alive(session, table) for _ in range(3)]
        print(f"{name:<21}{found[0]:>9}{found[1]:>7}{found[2]:>11}")


if __name__ == "__main__":
    main()
```
:::

:::solution lab/todo.py
```python
"""python -m lab.todo: a list of things to do, in one partition. What's done is deleted. How long does "next" take?"""

import time
from itertools import batched

from cassandra import ReadFailure
from cassandra.cluster import Session
from cassandra.query import BatchStatement, BatchType

from pyregrid.db import connect


def next_one(session: Session, after: int = 0) -> str:
    question = session.prepare("SELECT n FROM lab_todo WHERE list = 'a' AND n > ? LIMIT 1")
    took = []
    for _ in range(9):
        start = time.perf_counter()
        try:
            session.execute(question, [after]).one()
        except ReadFailure:
            return "refused"
        took.append(time.perf_counter() - start)
    return f"{sorted(took)[4] * 1000:.1f} ms"


def main() -> None:
    session = connect()
    session.execute("DROP TABLE IF EXISTS lab_todo", timeout=30)
    session.execute("CREATE TABLE lab_todo (list text, n int, PRIMARY KEY (list, n))", timeout=30)
    session.execute("INSERT INTO lab_todo (list, n) VALUES ('a', 1000000)")
    delete, done = session.prepare("DELETE FROM lab_todo WHERE list = 'a' AND n = ?"), 0
    print(f"{'done and deleted':>16}{'the next one':>15}{'the next one after the last':>30}")
    for goal in (0, 1_000, 10_000, 50_000, 100_000, 101_000):
        for some in batched(range(done + 1, goal + 1), 250):
            batch = BatchStatement(BatchType.UNLOGGED)  # all in one partition, so it's one change for the servers
            for n in some:
                batch.add(delete, [n])
            session.execute(batch)
        done = goal
        print(f"{done:>16,}{next_one(session):>15}{next_one(session, after=done):>30}")
    session.execute("DROP TABLE lab_todo", timeout=30)


if __name__ == "__main__":
    main()
```
:::

## Self-check

> [!CHECK]
> - Why do two servers that know nothing lose against one that's wrong?
> - What has to happen within `gc_grace_seconds`?
> - Why does `forget` write something first?
> - When is a file with old rows deleted as a whole?

## Checkpoint

pyregrid can remember, decide, count and forget. It's still in one building. If that has no power, it's all closed. In [F4.5](/tracks/nosql-full-scale/f4-5-two-regions) there's a second one, a few thousand kilometres away, and the line between them breaks.
