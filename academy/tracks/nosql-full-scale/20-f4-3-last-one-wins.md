---
title: "F4.3: The last one wins"
group: "Level 4: Expert (pyregrid)"
summary: Watch decisions disappear because somebody else was a moment later, or had a wrong clock, and count things without a counter so that a repeated write does no harm.
decks: [nosql]
labs: [linux-pipes-and-text]
tags: [nosql, cassandra, python]
---
## What you'll build

People decide what an address means, and each decision has to stay. Whoever decides something without having seen the latest state hears about it:

```text
$ python -m pyregrid decide 203.0.113.9 suspicious mira "port scan" 0
version 1
$ python -m pyregrid decide 203.0.113.9 malicious mira "40 logins" 1
version 2
$ python -m pyregrid decide 203.0.113.9 harmless jon "it's our own scanner" 1
not written: mira has decided in the meantime: malicious
$ python -m pyregrid verdict 203.0.113.9
  2  2026-12-24 22:27  malicious  mira    40 logins
  1  2026-12-24 22:27  suspicious mira    port scan
```

And there's a program that takes what a sensor sends, as fast as it comes, and counts it:

```text
$ python -m lab.fake 10000 > made-up.log; head -1 made-up.log
{"indicator": "203.0.113.9", "at": "2026-12-24T11:28:43+00:00", "event": "e0", "note": "port scan"}
$ python -m pyregrid collect gate-oslo < made-up.log
10000 confirmed, 0 kept in spool/
$ python -m pyregrid when 203.0.113.9 | tail -1
seen 3332 times by collectors
```

## What you'll learn

- What "last write wins" really means, and whose clock decides
- **Lightweight transactions**: write only if nobody was faster
- Why a counter can't be repeated
- A **total that may be written twice**, and that two regions can add up later

## Break it: three ways to lose something

```text
$ python -m lab.together
8 analysts, 15 decisions each, so it should be version 120:
  read and write back   version  26   0.6 s
  decide                version 120   6.2 s, too late 104 times

One computer's clock is an hour fast, and it writes version 1:
  after writing version 2:        it's 1
  after version 3, IF it's 1:     it's 1, and the answer was applied=True
  after deleting it:              it's 1

800 sightings to count, and a line breaks:
  seen + 1      815   (46 tries failed)
  own totals    800   (116 tries failed)
```

**First: together.** Eight people read the version, add one and write it back. That's 120 changes, and only a small part of them is left. You know this from F1.3 and F2.1. What's new is that nobody gets an error, at any consistency level. `QUORUM` makes sure that everybody sees what's there. It doesn't make sure that nobody comes in between.

**Second: the clock.** When two copies differ, Cassandra takes the one with the higher timestamp. And the timestamp comes from the **program** that writes, from the clock of its computer. If that's an hour fast, its row is "newer" than everything that others write in the next hour. They get a confirmation, and nothing happens. Not even deleting helps.

The third line is the nastiest. Here somebody asks Cassandra to check first, the check is right, the answer is `applied=True`, and still the old value stays. The check looks at the value. The write goes by the time.

> [!PITFALL]
> Run NTP on every computer that writes, and watch it. In most databases a wrong clock is ugly. Here it decides which data survives.

**Third: the counter.** Cassandra has a type `counter`, and `seen = seen + 1` works from many programs at once. But then a line breaks, and there's a timeout. Has it been counted? If you try again, it may be counted twice. If you don't, perhaps not at all. This is F4.2 again: twice isn't the same as once.

## Step 1: never change, only add

A lost decision is only possible because a decision is written **over** another one. So don't. Each decision is a row of its own, with the next number:

```sql
CREATE TABLE IF NOT EXISTS verdicts (
    indicator text,
    version int,
    verdict text,
    who text,
    why text,
    at timestamp,
    change uuid,
    PRIMARY KEY (indicator, version)
) WITH CLUSTERING ORDER BY (version DESC);
```

Then only one question is left: who gets the next number? For this there's `IF NOT EXISTS`:

```python
def decide(session: Session, indicator: str, verdict: str, who: str, why: str, after: int) -> Verdict:
    """`after` is the version you've seen, or 0 if there was none. If there's a newer one by now, look at it first."""
    mine = Verdict(after + 1, verdict, who, why, datetime.now(UTC), uuid4())
    text = "INSERT INTO verdicts (indicator, version, verdict, who, why, at, change) VALUES (?, ?, ?, ?, ?, ?, ?)"
    answer = ask(session, text + " IF NOT EXISTS", [indicator, *mine]).one()
    if answer.applied or answer.change == mine.change:  # ours already, from a try whose answer got lost
        return mine
    raise Overtaken(history(session, indicator, 1)[0])
```

With `IF`, a write is a **lightweight transaction**. The servers agree among themselves with a protocol called Paxos: first a majority promises not to accept anything older, then they look at what's there, then they accept the new row, and then it's written. That's several trips between the servers in place of one. In the measurement above, 120 decisions took seconds and not a fraction of one, also because people were in each other's way all the time. For a decision that somebody makes, that's nothing. For each sighting it'd be far too much.

`after` is the version that the person had on the screen. If there's a newer one, the program doesn't try again by itself. Jon should read what Mira has written, and then decide.

## Step 2: what if the answer gets lost?

Here, too, a timeout can mean that it's written or not. This time you can find out. Each decision has a random number, `change`. If you ask for the same row again, there are three possible answers:

- It's written now: `applied`.
- It exists, and it has **my** number: it was written the first time. Good.
- It exists, and it has another number: somebody else was faster.

So "I don't know" becomes "yes" or "no", if you only ask again. `ask` does that:

```python
def ask(session: Session, text: str, values: list, tries: int = 8) -> ResultSet:
    """When many people want the same row, a question can fail because the others were in the way. Then ask again.

    Only for questions that may be asked twice! For an INSERT, that means: look whose row it is.
    """
    question: BoundStatement = prepared(session, text).bind(values)
    question.consistency_level = ConsistencyLevel.SERIAL if text.startswith("SELECT") else ConsistencyLevel.QUORUM
    while True:
        tries -= 1
        try:
            return session.execute(question)
        except (WriteTimeout, ReadTimeout):  # it may be there or not
            if not tries:
                raise
            time.sleep(random.uniform(0, 0.1))  # not all at the same moment again
```

For reading it says `SERIAL`. That's a read which takes part in the protocol. If somebody has begun a decision and died in the middle, it completes it first. With `QUORUM` you could read version 3 now, and a moment later version 4 turns up that's older than your question.

> [!WARNING]
> Never write to the same row sometimes with `IF` and sometimes without. The protocol has its own clock, and an ordinary write with a wrong time goes past it. You saw how that looks in the second experiment.

## Step 3: counting without a counter

What can be repeated without harm? "One more" can't. "**I've** seen 17 so far" can. You may say that five times, and it's still 17. So each program that counts gets a row of its own, and always writes its whole total:

```python
class Totals:
    def __init__(self, session: Session):
        self.session, self.writer = session, uuid4()
        self.seen: Counter[str] = Counter()
        self.changed: set[str] = set()

    def add(self, indicator: str, count: int = 1) -> None:
        """Only in memory. Call `write` every second or so."""
        self.seen[indicator] += count
        self.changed.add(indicator)

    def write(self) -> None:
        """Not "one more" but "17 so far". So it does no harm to say it twice, and a lost one is made good by the next."""
        insert = prepared(self.session, "INSERT INTO totals (indicator, writer, seen) VALUES (?, ?, ?)")
        for name in list(self.changed):
            self.changed.discard(name)
            try:
                self.session.execute(insert, [name, self.writer, self.seen[name]])
            except Exception:
                self.changed.add(name)
                raise
```

Whoever wants to know adds up the rows:

```python
def total(session: Session, indicator: str) -> int:
    return session.execute(prepared(session, "SELECT sum(seen) FROM totals WHERE indicator = ?"), [indicator]).one()[0]
```

In the measurement, more of these writes failed than of the counter's, and it's exactly 800 all the same.

There's something else about it. No two programs ever write the same row, so there's no conflict, wherever they are. In F4.5, both regions will count while they can't reach each other, and afterwards the sum is right. Such a thing has a name: a **CRDT**, a data type that comes to the same result in whatever order you put the pieces together. This one is called a *grow-only counter*.

What does it cost? If the program dies, up to a second of counting is lost, though the sightings themselves aren't. So a total is a quick answer, and the rows are the truth. If they ever have to agree, count the rows.

## Step 4: a program that doesn't wait

Until now, `saw` waited for each sighting to be confirmed. At a few milliseconds each, that's a few hundred a second. The collector keeps up to a hundred on their way:

```python
for line in lines:
    fields = json.loads(line)
    one = Sighting(**fields | {"sensor": sensor, "at": datetime.fromisoformat(fields["at"])})
    on_the_way.append((one, add_async(session, one)))
    totals.add(one.indicator)
    settle(OPEN)
    if time.monotonic() - written > 1:
        write_totals()
        written = time.monotonic()
settle(0)
any(write_totals() for _ in range(5))  # after the last one, there's no next one, so try harder
return result[0], result[1]
```

`settle(OPEN)` waits only if there are too many. Without this limit, a slow cluster would mean that the program collects more and more in memory until it's killed. It's the same thought as `maxmemory` in F2.5: every queue needs an end.

```text
$ python -m unittest 2>&1 | tail -3
Ran 13 tests in 7.387s

OK
```

## Practice

**1.** An address has 5,000 decisions, because a script "confirms" it every minute. What gets slow?

:::answer
Not much. The newest comes first in the partition, and `history` reads 20 of them. But each `decide` costs the servers a round of Paxos, once a minute for nothing. The script should look first and only write if it has something new to say. If it wants to leave a sign of life, that belongs in a table of its own, without `IF`.
:::

**2.** Two programs with the same `writer` number count at the same time. What comes out?

:::answer
Nonsense. Each writes its own total into the same row, and the last one wins. That's why the number is made anew at each start, with `uuid4()`. The price is that an address gets one more row in `totals` for each restart. If that gets too many, a nightly job can add up the rows of programs that have long ended, write the sum under one number, and delete them. In that order, a crash in between counts double, so note down first which rows belong to it.
:::

**3.** Somebody wants a decision and a note in another table to be written together, both or none. Does `IF NOT EXISTS` help?

:::answer
No. A lightweight transaction is for **one partition**. If both can live in the same partition, put them into one batch with a condition, and it's all or nothing. If not, write the decision first, since it's the one that can fail, and the note afterwards, in such a way that it can be repeated. That's the outbox from F1.3. For Cassandra 6, transactions over several partitions have been announced.
:::

## The files

:::solution schema/002-verdicts.cql
```sql
-- What do we think of this address? Nothing is ever changed here. Each decision is a new row with the next number.
CREATE TABLE IF NOT EXISTS verdicts (
    indicator text,
    version int,
    verdict text,
    who text,
    why text,
    at timestamp,
    change uuid,
    PRIMARY KEY (indicator, version)
) WITH CLUSTERING ORDER BY (version DESC);

-- How often was it seen? Each program that counts has a row of its own, with its own total.
CREATE TABLE IF NOT EXISTS totals (
    indicator text,
    writer uuid,
    seen bigint,
    PRIMARY KEY (indicator, writer)
);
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
"""

import sys
from datetime import UTC, datetime

from . import sightings, spool, verdicts
from .collect import collect
from .db import connect, deploy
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
        case _:
            sys.exit(__doc__)


main(*sys.argv[1:])
```
:::

:::solution pyregrid/collect.py
```python
"""Takes what a sensor sends, line by line, and never waits for one sighting before it sends the next."""

import json
import time
from collections import deque
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from cassandra.cluster import Session

from . import spool
from .sightings import Sighting, add_async
from .totals import Totals

OPEN = 100  # so many sightings may be on their way at once; more would only wait in a longer queue


def collect(session: Session, sensor: str, lines: Iterable[str], place: Path = spool.PLACE) -> tuple[int, int]:
    """How many were confirmed, and how many are waiting in the spool?"""
    totals, on_the_way, result = Totals(session), deque(), [0, 0]
    written = time.monotonic()

    def settle(leave: int) -> None:
        while len(on_the_way) > leave:
            one, answers = on_the_way.popleft()
            try:
                for answer in answers:
                    answer.result()
                result[0] += 1
            except spool.NOT_CONFIRMED:
                spool.keep(one, place)
                result[1] += 1

    def write_totals() -> bool:
        try:
            totals.write()
            return True
        except spool.NOT_CONFIRMED:
            return False  # never mind: the next one says the same and more

    for line in lines:
        fields = json.loads(line)
        one = Sighting(**fields | {"sensor": sensor, "at": datetime.fromisoformat(fields["at"])})
        on_the_way.append((one, add_async(session, one)))
        totals.add(one.indicator)
        settle(OPEN)
        if time.monotonic() - written > 1:
            write_totals()
            written = time.monotonic()
    settle(0)
    any(write_totals() for _ in range(5))  # after the last one, there's no next one, so try harder
    return result[0], result[1]
```
:::

:::solution pyregrid/totals.py
```python
"""Counting without a counter. Each program writes its own total, and whoever wants to know adds them up."""

from collections import Counter
from uuid import uuid4

from cassandra.cluster import Session

from .db import prepared


class Totals:
    def __init__(self, session: Session):
        self.session, self.writer = session, uuid4()
        self.seen: Counter[str] = Counter()
        self.changed: set[str] = set()

    def add(self, indicator: str, count: int = 1) -> None:
        """Only in memory. Call `write` every second or so."""
        self.seen[indicator] += count
        self.changed.add(indicator)

    def write(self) -> None:
        """Not "one more" but "17 so far". So it does no harm to say it twice, and a lost one is made good by the next."""
        insert = prepared(self.session, "INSERT INTO totals (indicator, writer, seen) VALUES (?, ?, ?)")
        for name in list(self.changed):
            self.changed.discard(name)
            try:
                self.session.execute(insert, [name, self.writer, self.seen[name]])
            except Exception:
                self.changed.add(name)
                raise


def total(session: Session, indicator: str) -> int:
    return session.execute(prepared(session, "SELECT sum(seen) FROM totals WHERE indicator = ?"), [indicator]).one()[0]
```
:::

:::solution pyregrid/verdicts.py
```python
"""What we think of an address. Two people must never decide the same thing at the same time without noticing."""

import random
import time
from datetime import UTC, datetime
from typing import NamedTuple
from uuid import UUID, uuid4

from cassandra import ConsistencyLevel, ReadTimeout, WriteTimeout
from cassandra.cluster import ResultSet, Session
from cassandra.query import BoundStatement

from .db import prepared


class Verdict(NamedTuple):
    version: int
    verdict: str
    who: str
    why: str
    at: datetime
    change: UUID


class Overtaken(Exception):
    """Somebody else has decided in the meantime. `now` is what they said."""

    def __init__(self, now: Verdict):
        super().__init__(f"{now.who} has decided in the meantime: {now.verdict}")
        self.now = now


def ask(session: Session, text: str, values: list, tries: int = 8) -> ResultSet:
    """When many people want the same row, a question can fail because the others were in the way. Then ask again.

    Only for questions that may be asked twice! For an INSERT, that means: look whose row it is.
    """
    question: BoundStatement = prepared(session, text).bind(values)
    question.consistency_level = ConsistencyLevel.SERIAL if text.startswith("SELECT") else ConsistencyLevel.QUORUM
    while True:
        tries -= 1
        try:
            return session.execute(question)
        except (WriteTimeout, ReadTimeout):  # it may be there or not
            if not tries:
                raise
            time.sleep(random.uniform(0, 0.1))  # not all at the same moment again


def history(session: Session, indicator: str, count: int = 20) -> list[Verdict]:
    """The newest first. SERIAL also completes a decision that somebody has begun and not finished."""
    text = "SELECT version, verdict, who, why, at, change FROM verdicts WHERE indicator = ? LIMIT ?"
    return [Verdict(*row) for row in ask(session, text, [indicator, count])]


def decide(session: Session, indicator: str, verdict: str, who: str, why: str, after: int) -> Verdict:
    """`after` is the version you've seen, or 0 if there was none. If there's a newer one by now, look at it first."""
    mine = Verdict(after + 1, verdict, who, why, datetime.now(UTC), uuid4())
    text = "INSERT INTO verdicts (indicator, version, verdict, who, why, at, change) VALUES (?, ?, ?, ?, ?, ?, ?)"
    answer = ask(session, text + " IF NOT EXISTS", [indicator, *mine]).one()
    if answer.applied or answer.change == mine.change:  # ours already, from a try whose answer got lost
        return mine
    raise Overtaken(history(session, indicator, 1)[0])
```
:::

:::solution tests/test_collect.py
```python
import json
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pyregrid.collect import collect
from pyregrid.sightings import latest
from pyregrid.totals import total

from .base import Case


class Collect(Case):
    def test_all_lines_arrive_and_are_counted(self):
        noon = datetime(2026, 12, 24, 12, tzinfo=UTC)
        lines = [
            json.dumps({"indicator": f"{self.mine}/{n % 3}", "at": f"{noon + timedelta(seconds=n)}", "event": f"e{n}"})
            for n in range(300)
        ]
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(collect(self.session, "gate", lines, Path(folder)), (300, 0))
        self.assertEqual(total(self.session, f"{self.mine}/1"), 100)
        found = latest(self.session, f"{self.mine}/1", 200)
        self.assertEqual([one.event for one in found], [f"e{n}" for n in range(298, 0, -3)])
```
:::

:::solution tests/test_verdicts.py
```python
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from cassandra import WriteTimeout

from pyregrid.totals import Totals, total
from pyregrid.verdicts import Overtaken, decide, history

from .base import Case


class Verdicts(Case):
    def test_one_after_the_other(self):
        first = decide(self.session, self.mine, "suspicious", "mira", "scans", 0)
        second = decide(self.session, self.mine, "malicious", "jon", "in the login log", first.version)
        self.assertEqual(
            [(v.version, v.verdict) for v in history(self.session, self.mine)], [(2, "malicious"), (1, "suspicious")]
        )
        self.assertEqual(history(self.session, self.mine)[0].change, second.change)

    def test_whoever_is_too_late_hears_about_it(self):
        decide(self.session, self.mine, "malicious", "mira", "", 0)
        with self.assertRaises(Overtaken) as caught:
            decide(self.session, self.mine, "harmless", "jon", "", 0)
        self.assertEqual(caught.exception.now.who, "mira")

    def test_only_one_of_ten_wins(self):
        def one(n: int) -> bool:
            try:
                return bool(decide(self.session, self.mine, "malicious", f"analyst {n}", "", 0))
            except Overtaken:
                return False

        with ThreadPoolExecutor(10) as pool:
            self.assertEqual(sum(pool.map(one, range(10))), 1)

    def test_an_answer_that_got_lost(self):
        """It was written, and we never heard of it. The second try finds our own change and says yes."""
        real, calls = self.session.execute, []

        def deaf(statement, values=None):
            answer = real(statement, values)
            calls.append(statement)
            if len(calls) == 1:
                raise WriteTimeout("lost", write_type=0)
            return answer

        with patch.object(self.session, "execute", deaf):
            decide(self.session, self.mine, "malicious", "mira", "", 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(history(self.session, self.mine)), 1)


class Counting(Case):
    def test_two_programs_and_a_repetition(self):
        a, b = Totals(self.session), Totals(self.session)
        a.add(self.mine, 5)
        b.add(self.mine)
        for one in (a, b, a):
            one.write()
        self.assertEqual(total(self.session, self.mine), 6)
        a.add(self.mine)
        self.assertEqual(total(self.session, self.mine), 6)
        a.write()
        self.assertEqual(total(self.session, self.mine), 7)
        self.assertEqual(total(self.session, self.mine + "/nothing"), 0)
```
:::

:::solution lab/fake.py
```python
"""python -m lab.fake COUNT: made-up sightings, one JSON object in each line."""

import json
import random
import sys
from datetime import UTC, datetime, timedelta

r, now = random.Random(7), datetime.now(UTC)
for n in range(int(sys.argv[1])):
    who = "203.0.113.9" if r.random() < 1 / 3 else f"2001:db8::{r.randrange(5000):x}"
    at = now - timedelta(seconds=r.randrange(3 * 86400))
    print(json.dumps({"indicator": who, "at": at.isoformat(timespec="seconds"), "event": f"e{n}", "note": "port scan"}))
```
:::

:::solution lab/together.py
```python
"""python -m lab.together: eight analysts change one verdict, a clock is wrong, and a line breaks while we count."""

import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from cassandra.cluster import Session

from pyregrid.db import connect, deploy
from pyregrid.spool import NOT_CONFIRMED
from pyregrid.totals import Totals, total
from pyregrid.verdicts import Overtaken, decide, history

from .servers import cut, heal

PEOPLE, EACH = 8, 15


def plain(session: Session, name: str) -> None:
    """Read, think, write back, as anybody would do it."""
    read = session.prepare("SELECT version FROM lab_plain WHERE indicator = ?")
    write = session.prepare("INSERT INTO lab_plain (indicator, version) VALUES (?, ?)")
    for _ in range(EACH):
        row = session.execute(read, [name]).one()
        session.execute(write, [name, row.version + 1 if row else 1])


def careful(session: Session, name: str) -> int:
    """Decide, and if somebody was faster, look again. How often were we too late?"""
    late = 0
    for _ in range(EACH):
        while True:
            now = history(session, name, 1)
            try:
                decide(session, name, "malicious", "", "", now[0].version if now else 0)
                break
            except Overtaken:
                late += 1
    return late


def analysts(session: Session) -> None:
    name = str(uuid4())
    with ThreadPoolExecutor(PEOPLE) as pool:
        start = time.monotonic()
        list(pool.map(lambda _: plain(session, name), range(PEOPLE)))
        print(f"  read and write back   version {version(session, name):>3}   {time.monotonic() - start:.1f} s")
        start = time.monotonic()
        late = sum(pool.map(lambda _: careful(session, name), range(PEOPLE)))
        took, last = time.monotonic() - start, history(session, name, 1)[0].version
        print(f"  decide                version {last:>3}   {took:.1f} s, too late {late} times")


def version(session: Session, name: str) -> int | None:
    row = session.execute("SELECT version FROM lab_plain WHERE indicator = %s", [name]).one()
    return row.version if row else None


def wrong_clock(session: Session) -> None:
    name, soon = str(uuid4()), int((time.time() + 3600) * 1_000_000)
    session.execute(f"INSERT INTO lab_plain (indicator, version) VALUES (%s, 1) USING TIMESTAMP {soon}", [name])
    session.execute("INSERT INTO lab_plain (indicator, version) VALUES (%s, 2)", [name])
    print("  after writing version 2:        it's", version(session, name))
    answer = session.execute("UPDATE lab_plain SET version = 3 WHERE indicator = %s IF version = 1", [name]).one()
    print(
        f"  after version 3, IF it's 1:     it's {version(session, name)}, and the answer was applied={answer.applied}"
    )
    session.execute("DELETE FROM lab_plain WHERE indicator = %s", [name])
    print("  after deleting it:              it's", version(session, name))


def counting(session: Session) -> None:
    """Twenty programs for each way, each counts to 40, and north1 loses its line for a while. What fails is repeated."""
    name, again = str(uuid4()), {"seen + 1": 0, "own totals": 0}
    more = session.prepare("UPDATE lab_counter SET seen = seen + 1 WHERE indicator = ?")

    def program(way: str) -> None:
        own = Totals(session)
        for _ in range(40):
            own.add(name)
            while True:
                try:
                    if way == "seen + 1":
                        session.execute(more, [name])
                    else:
                        own.write()
                    break
                except NOT_CONFIRMED:
                    again[way] += 1
            time.sleep(0.05)

    with ThreadPoolExecutor(40) as pool:
        work = pool.map(program, list(again) * 20)
        time.sleep(1)
        cut("north1")
        time.sleep(12)
        heal("north1")
        list(work)
    found = session.execute("SELECT seen FROM lab_counter WHERE indicator = %s", [name]).one().seen
    print(f"  seen + 1      {found}   ({again['seen + 1']} tries failed)")
    print(f"  own totals    {total(session, name)}   ({again['own totals']} tries failed)")


def main() -> None:
    deploy()
    session = connect()
    session.execute("CREATE TABLE IF NOT EXISTS lab_plain (indicator text PRIMARY KEY, version int)", timeout=30)
    session.execute("CREATE TABLE IF NOT EXISTS lab_counter (indicator text PRIMARY KEY, seen counter)", timeout=30)
    print(f"{PEOPLE} analysts, {EACH} decisions each, so it should be version {PEOPLE * EACH}:")
    analysts(session)
    print("\nOne computer's clock is an hour fast, and it writes version 1:")
    wrong_clock(session)
    print("\n800 sightings to count, and a line breaks:")
    counting(session)


if __name__ == "__main__":
    main()
```
:::

## Self-check

> [!CHECK]
> - Whose clock decides which write wins?
> - Why can `decide` find out what happened after a timeout, and a counter can't?
> - What's special about reading with `SERIAL`?
> - Why may a program write its total as often as it likes?

## Checkpoint

What people decide is safe, and what's counted is right, even if the answers get lost. What's missing is the opposite of writing. In [F4.4](/tracks/nosql-full-scale/f4-4-what-is-gone) something is to be **forgotten**. That's the hardest job in a system with three copies, because the dead come back.
