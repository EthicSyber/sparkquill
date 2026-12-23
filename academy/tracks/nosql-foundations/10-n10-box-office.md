---
title: "N10: A box office that can't sell a seat twice"
group: "Part 4: NoSQL in applications"
summary: "Sell theatre seats from MongoDB to a crowd that all wants the same row, and keep every promise when answers get lost, Redis hangs and the database is killed - then let Hypothesis play the customers and look for the order of clicks you didn't think of."
decks: [nosql]
---
## What you'll build

The show starts in an hour. There are 88 seats on people's receipts, and seven of them have been sold to somebody else as well. That's what a simple booking program does on a busy evening, and in this module you'll build one that doesn't:

```text
$ python3 crowd.py naive
seats on receipts: 88, seats sold in the database: 81, receipts for somebody else's seat: 7
$ python3 crowd.py careful
seats on receipts: 84, seats sold in the database: 84, receipts for somebody else's seat: 0
```

(The careful one stops at 84 of 96 because these customers want two seats next to each other, and after a while only single seats are left.)

Then you'll make life hard for it. You'll lose answers on the way back, hang Redis, and kill the database in the middle of a sale. A customer who was told "it's yours" must still have the seat afterwards.

## What you'll learn

- Why checking first and writing afterwards goes wrong, and how one update does both
- Two MongoDB rules about missing fields that can sell the wrong seat
- Holding something for a few minutes without a clean-up job
- Requests that are safe to send again, and testing them with a connection that breaks on purpose
- What "saved" means: write concern and the journal, tested with `docker kill`
- Using Redis so that nobody notices when it's down
- **Stateful testing**: Hypothesis tries steps in every order and compares with a simple model

You need the replica set `mongo-rs` from [N8](/tracks/nosql-foundations/n08-live-updates), the `redis` container from [N0](/tracks/nosql-foundations/n00-setup), and the Python environment from [N5](/tracks/nosql-foundations/n05-python-data-layer) with two more packages:

```bash
docker start mongo-rs redis
pip install pytest hypothesis
```

## Step 1: look, decide, write

A show is one document, with a field for each seat. The obvious way to sell some:

```python
"""naive.py: look, decide, write. Fine for one customer."""


def buy(db, show, order, seats):
    seatmap = db.shows.find_one({"_id": show})["seats"]
    if any("order" in seatmap.get(seat, {}) for seat in seats):
        return "taken"
    db.shows.update_one({"_id": show}, {"$set": {f"seats.{seat}": {"order": order} for seat in seats}})
    return "sold"
```

`crowd.py` (in the project solution) sends in eight customers at a time. Each remembers the receipts they got, and at the end the receipts are compared with the database. Three evenings:

```text
seats on receipts: 88, seats sold in the database: 81, receipts for somebody else's seat: 7
seats on receipts: 94, seats sold in the database: 86, receipts for somebody else's seat: 8
seats on receipts: 96, seats sold in the database: 83, receipts for somebody else's seat: 13
```

Two customers read the show at the same moment, and both see that C5 is free. Both write their name on it. The second one wins, and the first has a receipt for nothing. Nobody gets an error.

## Step 2: check and write in one step

MongoDB changes one document at a time, and an update looks for its document and changes it in one step. So put the condition **into the filter**. "Give me C5 and C6 if both are free" is one update. If it matches nothing, the answer was no.

It works for several seats at once because they're all in the same document. That's the most useful habit in document design: **what has to change together lives together**. With one document per seat you'd need a transaction for the same thing.

What does "free" look like in a filter? It's tempting to leave free seats empty and ask for `"seats.C5.order": null`. Try it with a seat that doesn't exist:

```js
db.shows.insertOne({ _id: "hamlet", seats: { A1: {}, A2: { order: "ana" } } })
db.shows.updateOne({ _id: "hamlet", "seats.Z99.order": null }, { $set: { "seats.Z99": { order: "ben" } } })
db.shows.findOne()
```

```text
{
  _id: 'hamlet',
  seats: { A1: {}, A2: { order: 'ana' }, Z99: { order: 'ben' } }
}
```

You've just sold a seat that the theatre doesn't have. In a filter, `null` means "null **or missing**".

> [!PITFALL]
> There's a second one like it. A seat that's held has a time, `until`, when the hold runs out. A2 above has been sold and has no `until`. Is its time up?
>
> ```js
> db.shows.countDocuments({ $expr: { $lt: ["$seats.A2.until", "$$NOW"] } })
> ```
>
> ```text
> 1
> ```
>
> Yes, says MongoDB. Inside `$expr`, a missing value is smaller than everything else. So "the hold has run out" is also true for every sold seat. A normal filter (`{ until: { $lt: ... } }`) doesn't do that.

The cure for both is to say things out loud. Every seat gets a **state**, `free`, `held` or `sold`, and no filter asks for something that isn't there.

## Step 3: hold, then pay

Paying takes a minute, and meanwhile nobody else should get the seats. So a sale has two steps: **hold** the seats for five minutes, then **pay**. This is the filter for one seat:

```python
def may_hold(seat, order):
    """The seat is free, or already held by this order, or held by someone who ran out of time."""
    s = f"seats.{seat}"
    return {"$or": [
        {f"{s}.state": "free"},
        {f"{s}.state": "held", f"{s}.order": order},
        {f"{s}.state": "held", "$expr": {"$lt": [f"${s}.until", "$$NOW"]}},
    ]}
```

and this is the whole hold:

```python
def hold(db, show, order, seats, minutes=5):
    """Keep seats for a few minutes. Returns "held", "sold" (you already paid) or "taken"."""
    show, order, seats = clean(show, order, seats)
    until = {"$dateAdd": {"startDate": "$$NOW", "unit": "minute", "amount": minutes}}
    done = db.shows.update_one(
        {"_id": show, "$and": [may_hold(seat, order) for seat in seats]},
        [{"$set": {f"seats.{seat}": {"state": "held", "order": order, "until": until} for seat in seats}}])
    if done.matched_count:
        return "held"
    return "sold" if owns(db, show, order, seats) else "taken"
```

- `$and` asks for every seat. Either all of them match and all are taken, or nothing changes.
- `$$NOW` is the **database's** clock. If the web servers compared times with their own clocks, one that runs six minutes fast would give away seats that others are still paying for.
- Nothing has to clean up old holds. A hold that has run out is simply one that the next customer may take.
- The square brackets around `$set` make it an **update pipeline**, which is what allows `$$NOW` and `$dateAdd` in it.

> [!WARNING]
> In a pipeline, a text that starts with `$` is a field name. If `order` came straight from the customer, an order called `$seats.A1.order` would copy someone else's number. Here `clean` has already turned it into a real UUID. For text you can't check like that, write `{"$literal": text}`.

Paying is an update too, and it only works on seats that this order is holding:

```python
def pay(db, show, order, seats):
    """Turn held seats into sold ones. Returns "sold", or "lost" if someone else has one now."""
    show, order, seats = clean(show, order, seats)
    mine = [{f"seats.{seat}.state": "held", f"seats.{seat}.order": order} for seat in seats]
    done = db.shows.update_one(
        {"_id": show, "$and": mine},
        {"$set": {f"seats.{seat}": {"state": "sold", "order": order} for seat in seats}})
    return "sold" if done.matched_count or owns(db, show, order, seats) else "lost"
```

There's a decision hidden in it. What if someone pays after six minutes? The filter doesn't look at `until`, so the payment counts **as long as nobody else has taken a seat**. Refusing would be correct as well, but the customer has just typed in a card number. If one seat of two is gone, the answer is `lost` for both, and they get their money back. Whatever you choose, choose it on purpose and write a test for it.

## Step 4: say no early, and once more at the end

```python
def clean(show, order, seats):
    """Check everything that came from outside, before any of it goes near a query."""
    if not isinstance(show, str) or not SHOW.fullmatch(show):
        raise BadRequest("unknown show")
    try:
        order = str(uuid.UUID(order))
    except (ValueError, TypeError, AttributeError):
        raise BadRequest("the order number must be a UUID") from None
    if not isinstance(seats, list) or not 1 <= len(seats) <= MAX_SEATS:
        raise BadRequest(f"choose 1 to {MAX_SEATS} seats")
    if any(seat not in ALL_SEATS for seat in seats) or len(set(seats)) != len(seats):
        raise BadRequest("unknown or repeated seat")
    return show, order, seats
```

The seat names end up **inside field names**, as in `seats.C5.state`. So they're compared with a list of all seats, not cleaned up or escaped. What's on the list is fine, and everything else is refused, whether it's a mistake or an attack ([NoSQL injection](/nosql-reference/nosql-injection)). The checks for the type matter too: from JSON, `seats` could be a text, a number or an object.

That protects the program. But next month someone writes a small script for refunds, and it doesn't call `clean`. So the collection has a validator ([N1](/tracks/nosql-foundations/n01-recipe-box)) that knows the three shapes a seat can have:

```python
def shape(state, **fields):
    return {"additionalProperties": False, "required": ["state", *fields],
            "properties": {"state": {"enum": [state]}, **fields}}


SEAT = {"bsonType": "object", "oneOf": [
    shape("free"),
    shape("held", order=ORDER, until={"bsonType": "date"}),
    shape("sold", order=ORDER),
]}
```

A seat that's sold without an order, held without a time, or called Z99 is now impossible, whoever writes it:

```python
@pytest.mark.parametrize("change", [
    {"$set": {"seats.Z99": {"state": "free"}}},
    {"$set": {"seats.A1": {"state": "sold"}}},
    {"$set": {"seats.A1.state": "held"}},
    {"$set": {"seats.A1": {"state": "held", "order": ANA, "until": "tomorrow"}}},
    {"$unset": {"seats.A1": ""}},
])
def test_the_database_refuses_a_broken_show(db, change):
    with pytest.raises(WriteError, match="failed validation"):
        db.shows.update_one({"_id": "hamlet"}, change)
```

## Step 5: when the answer gets lost

The customer presses Pay and sees an error. Did it work? The connection may have broken before the update or after it, and from the outside both look the same. Test the worse one: MongoDB does the work, and the answer never arrives. `badline.py` sits between the program and MongoDB, passes everything on, and hangs up at just that moment:

```python
def down(self, far, near, cut):
    try:
        while data := far.recv(65536):
            if cut.is_set():
                near.shutdown(socket.SHUT_RDWR)
                return
            near.sendall(data)
```

Lose one answer:

```python
def test_one_lost_answer_goes_unnoticed(db):
    line = BadLine()
    bad = config.database(db.name, f"mongodb://127.0.0.1:{line.port}/?directConnection=true")
    line.cuts = 1
    assert store.hold(bad, "hamlet", ANA, ["A1"]) == "held"
    assert line.updates == 2                                        # the driver sent it again
```

The program didn't notice anything. **Retryable writes** are on by default: the driver sends the update again with the same number, and MongoDB answers "I've done that one" without doing it twice. This needs a replica set. On a standalone server, like the `mongo` container from N0, the driver doesn't try.

Now lose all of them, until the driver gives up:

```python
def test_after_an_error_the_customer_can_press_again(db):
    line = BadLine()
    bad = config.database(db.name, f"mongodb://127.0.0.1:{line.port}/?directConnection=true", timeoutMS=300)
    store.hold(bad, "hamlet", ANA, ["A1"])
    line.cuts = 1000
    with pytest.raises(PyMongoError):
        store.pay(bad, "hamlet", ANA, ["A1"])
    line.cuts = 0
    assert store.pay(bad, "hamlet", ANA, ["A1"]) == "sold"
```

The first `pay` ended in an error although the seat was sold. What saves the customer is that the second `pay` says `sold`, not "this seat isn't held". That's the line with `owns`: when an update finds nothing to do, look whether **this order** has already done it. So every step can be repeated, by the driver, by the program or by an impatient finger.

The order number has to come from the browser, and stay the same until the sale is finished. A new number for each attempt would make every attempt a new customer.

> [!TIP]
> `timeoutMS` in `config.py` is one limit for the whole operation, with all its retries. Without it, a program can wait for a very long time for a database that isn't coming back.

## Step 6: what "saved" means

`powercut.py` sells seats as fast as it can, kills MongoDB with `docker kill`, starts it again, and looks for every receipt. First with the standalone server and the settings it uses if you don't say anything:

```text
$ python3 powercut.py mongo 27017 careless
receipts given: 2808, not in the database: 39
```

Thirty-nine people have a receipt for a seat that the database has never heard of. A standalone server answers as soon as a change is in **memory**. It writes its journal, the log it recovers from, to disk about ten times a second. What came in between is gone.

So `config.py` says what it wants:

```python
def database(name="boxoffice", uri=None, **options):
    uri = uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27018/?replicaSet=rs0")
    options = {"serverSelectionTimeoutMS": 3000, "timeoutMS": 5000, "tz_aware": True,
               "w": "majority", "journal": True} | options       # "saved" means: on the disk
    return MongoClient(uri, **options)[name]
```

`w: "majority"` means that most members of the replica set have the change, and `journal=True` that it's in the journal on disk. The same test again, on both servers:

```text
$ python3 powercut.py mongo 27017
receipts given: 1989, not in the database: 0
$ python3 powercut.py mongo-rs 27018
receipts given: 1958, not in the database: 0
```

It costs something: about a third fewer sales in the same three seconds. For the seat map or a page counter that would be a bad trade. For money it's a good one. A replica set already uses these settings by default. Writing them down protects you on the day that someone runs the program against another server.

> [!NOTE]
> `docker kill` stops the program without warning, but the operating system lives on and still writes its own buffers to disk. A real power cut is harder. With more than one member, `majority` also covers the case that one machine never comes back.

## Step 7: Redis may be missing

Everyone who opens the page looks at the seat map, and only a few buy. So the map comes from Redis and may be two seconds old. That's fine as long as two things are true: the sale never trusts the map, and the page works without it.

"Works without it" is more than catching an error. Redis can be up and not answer. How long do ten visitors wait, one after the other, while Redis hangs (`docker pause redis`)? Without any settings, redis-py waits 5 seconds for each answer. With `socket_timeout=0.1` it's better:

```text
Redis is fine                    first     13 ms, all ten     15 ms
hangs: only socket_timeout=0.1   first    203 ms, all ten   2032 ms
hangs: no retries, and a pause   first    102 ms, all ten    111 ms
```

In the second line everyone waits twice, once to read and once to write. In the third, the first visitor finds out that Redis has a problem, and for five seconds nobody else asks. This is called a **circuit breaker**, and it's a few lines:

```python
    def ask(self, question):
        """Ask Redis, unless it has just failed: then leave it alone for a while."""
        if time.monotonic() < self.skip_until:
            return None
        try:
            return question()
        except redis.RedisError:
            self.skip_until = time.monotonic() + PAUSE_SECONDS
            return None
```

It also gives Redis a chance to recover, instead of a pile of questions as soon as it wakes up. `retry=None` belongs to it too: when nobody answers on the port at all, redis-py tries again ten times by default, and that took 3.7 seconds here.

And what comes out of the cache is checked like any other input. An old version of the program may have put it there:

```python
    def free(self, show):
        key = f"boxoffice:free:{show}"
        cached = self.ask(lambda: self.cache.get(key))
        try:
            seats = json.loads(cached)
            if isinstance(seats, list) and all(seat in store.ALL_SEATS for seat in seats):
                return seats
        except (TypeError, ValueError):
            pass                                        # nothing there, or not JSON
        seats = store.free_seats(self.db, show)
        self.ask(lambda: self.cache.set(key, json.dumps(seats), ex=FRESH_SECONDS))
        return seats
```

> [!INTERVIEW]
> "Why not hold the seats in Redis, with `SET seat order NX EX 300`? It's built for this." It is, and it's fast. But by default Redis only saves a snapshot now and then. Even with its append-only file it usually writes to disk once a second, and it copies to its replicas without waiting for them. After a crash or a switch to a replica, a hold can be gone while its owner is still paying. That's fine if the database has the last word anyway. As the only thing between two customers, it isn't. **Redis may know things. It shouldn't be the only one who knows them.**

## Step 8: let Hypothesis play the customers

You've tested each rule. What about their combinations? Ana holds two seats, her time runs out, Ben takes one, Ana pays, Ben pays, Ana presses again... There are more of these than you'll ever write down.

[Hypothesis](https://hypothesis.readthedocs.io/) can invent them. You give it the possible steps as **rules**, and a **model**: the same box office as three simple Python variables, without a database, and without anyone else in the shop. It tries the steps in random order, and after each one the database must agree with the model.

```python
class Customers(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        db.shows.delete_many({})
        store.open_show(db, SHOW)
        self.sold, self.held, self.expired = {}, {}, set()      # the model

    @rule(order=orders, wanted=seats)
    def hold(self, order, wanted):
        answer = store.hold(db, SHOW, order, wanted)
        if all(self.sold.get(seat) == order for seat in wanted):
            assert answer == "sold"
        elif all(seat not in self.sold and (self.held.get(seat, order) == order or seat in self.expired)
                 for seat in wanted):
            assert answer == "held"
            self.held |= {seat: order for seat in wanted}
            self.expired -= set(wanted)
        else:
            assert answer == "taken"

    @rule(order=orders, wanted=seats)
    def pay(self, order, wanted):
        answer = store.pay(db, SHOW, order, wanted)
        if all(self.sold.get(seat) == order for seat in wanted):
            assert answer == "sold"
        elif all(self.held.get(seat) == order for seat in wanted):
            assert answer == "sold"
            for seat in wanted:
                self.sold[seat] = self.held.pop(seat)
        else:
            assert answer == "lost"

    @rule()
    def five_minutes_pass(self):
        run_out(db)
        self.expired |= set(self.held)

    @invariant()
    def the_database_agrees(self):
        seatmap = db.shows.find_one({"_id": SHOW})["seats"]
        assert {k: s["order"] for k, s in seatmap.items() if s["state"] == "sold"} == self.sold
        assert {k: s["order"] for k, s in seatmap.items() if s["state"] == "held"} == self.held


TestCustomers = Customers.TestCase
TestCustomers.settings = settings(max_examples=60, stateful_step_count=20, deadline=None)
```

Three orders and three seats are enough. With fewer customers they get in each other's way more often, and that's where the bugs are. "Five minutes pass" doesn't wait, of course: `run_out` sets the times in the database back.

Does it find anything? Remove `"state": "held"` from the last line of `may_hold`, so that it only compares the time, and run it:

```text
AssertionError: assert 'held' == 'taken'
Failing test case: <state machine>
state = Customers()
state.the_database_agrees()
state.hold(order='00000000-0000-4000-8000-000000000002', wanted=['A1'])
state.the_database_agrees()
state.pay(order='00000000-0000-4000-8000-000000000002', wanted=['A1'])
state.the_database_agrees()
state.hold(order='00000000-0000-4000-8000-000000000000', wanted=['A1'])
state.teardown()
```

One customer buys A1, and the next one can hold it. That's the pitfall from Step 2, found in less than a second, with the shortest story that shows it. You can paste it into a test as it is.

## Practice

**1.** The limit is six seats, but nothing stops an order from calling `hold` three times. Write a test that shows it, then fix it. The limit must also hold if two of the calls arrive at the same moment.

:::hint
A check in Python before the update would be "look, decide, write" again. The condition belongs in the filter. `$objectToArray` turns the seats into a list, `$filter` keeps this order's seats, and `$size` counts them. Leave out the seats in the request itself, or a repeated request would count them twice.
:::

:::solution
```python
def not_too_many(order, seats):
    """After this step the order has at most MAX_SEATS seats, counting the ones it has already."""
    others = {"$filter": {"input": {"$objectToArray": "$seats"}, "as": "seat", "cond": {"$and": [
        {"$eq": ["$$seat.v.order", order]}, {"$not": {"$in": ["$$seat.k", seats]}}]}}}
    return {"$expr": {"$lte": [{"$size": others}, MAX_SEATS - len(seats)]}}
```

In `hold`, the filter becomes `"$and": [not_too_many(order, seats), *(may_hold(seat, order) for seat in seats)]`. The test:

```python
def test_six_seats_and_not_one_more(db):
    assert store.hold(db, "hamlet", ANA, store.ALL_SEATS[:6]) == "held"
    assert store.hold(db, "hamlet", ANA, store.ALL_SEATS[:6]) == "held"
    assert store.hold(db, "hamlet", ANA, ["H12"]) == "taken"
```

The second line checks that a repeated request is still fine. "Taken" isn't a very good word for the third. A fourth answer, `too many`, would be kinder.
:::

**2.** A customer changes their mind. Write `release`, which gives held seats back at once, and add it to the rules in `test_any_order.py`.

:::solution
```python
def release(db, show, order, seats):
    """Give held seats back. Returns "free", or "kept" if one of them isn't held by this order."""
    show, order, seats = clean(show, order, seats)
    mine = [{f"seats.{seat}.state": "held", f"seats.{seat}.order": order} for seat in seats]
    done = db.shows.update_one({"_id": show, "$and": mine},
                               {"$set": {f"seats.{seat}": {"state": "free"} for seat in seats}})
    return "free" if done.matched_count else "kept"
```

```python
    @rule(order=orders, wanted=seats)
    def release(self, order, wanted):
        answer = store.release(db, SHOW, order, wanted)
        if all(self.held.get(seat) == order for seat in wanted):
            assert answer == "free"
            for seat in wanted:
                del self.held[seat]
        else:
            assert answer == "kept"
```

A sold seat can't be released, because it isn't `held`. Giving back a ticket is a refund, and that's a different step with its own rules. Notice that you added one rule, and Hypothesis now tries it before and after all the others.
:::

**3.** Someone suggests that `pay` shouldn't need a list of seats: it could read the show, find the seats that this order holds, and sell those. It would work in every test you write by hand. What goes wrong?

:::answer
Ana holds A1 and A2, goes for a coffee, and Ben takes A1. Now Ana pays for two seats. `pay` looks up her seats, finds only A2, sells it, and answers `sold`. She has paid for two and has one. The list in the request is what the customer **saw and agreed to**, and the database must either do exactly that or refuse. (Try it. Hypothesis needs less than a second to object.)
:::

## Project solution

> [!PROJECT]
> **boxoffice**: hold and pay as single updates, input checks and a validator behind them, a seat map that survives without Redis, tests with a connection that breaks on purpose, a model that Hypothesis compares with the real thing, and three programs that try to break it: a crowd, a kill and a hanging Redis.

:::solution Project solution
```text
boxoffice/
├── boxoffice/
│   ├── __init__.py          (empty)
│   ├── config.py
│   ├── schema.py
│   ├── seatmap.py
│   └── store.py
├── tests/
│   ├── __init__.py          (empty)
│   ├── test_any_order.py
│   ├── test_seatmap.py
│   └── test_store.py
├── badline.py
├── check.sh
├── crowd.py
├── naive.py
├── powercut.py
└── slowredis.py
```

`boxoffice/config.py`:

```python
"""Connections, in one place. Every wait has an end."""
import os

import redis
from pymongo import MongoClient


def database(name="boxoffice", uri=None, **options):
    uri = uri or os.environ.get("MONGODB_URI", "mongodb://localhost:27018/?replicaSet=rs0")
    options = {"serverSelectionTimeoutMS": 3000, "timeoutMS": 5000, "tz_aware": True,
               "w": "majority", "journal": True} | options       # "saved" means: on the disk
    return MongoClient(uri, **options)[name]


def cache(**options):
    url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    return redis.Redis.from_url(url, decode_responses=True, **options)
```

`boxoffice/store.py`:

```python
"""The box office. One document per show holds every seat, so one update can take several seats
at once, or none of them."""
import re
import uuid

ROWS, SEATS_PER_ROW = "ABCDEFGH", 12
ALL_SEATS = [f"{row}{n}" for row in ROWS for n in range(1, SEATS_PER_ROW + 1)]
MAX_SEATS = 6
SHOW = re.compile(r"[a-z0-9-]{1,40}")


class BadRequest(ValueError):
    """The request makes no sense. The message is safe to show to the customer."""


def clean(show, order, seats):
    """Check everything that came from outside, before any of it goes near a query."""
    if not isinstance(show, str) or not SHOW.fullmatch(show):
        raise BadRequest("unknown show")
    try:
        order = str(uuid.UUID(order))
    except (ValueError, TypeError, AttributeError):
        raise BadRequest("the order number must be a UUID") from None
    if not isinstance(seats, list) or not 1 <= len(seats) <= MAX_SEATS:
        raise BadRequest(f"choose 1 to {MAX_SEATS} seats")
    if any(seat not in ALL_SEATS for seat in seats) or len(set(seats)) != len(seats):
        raise BadRequest("unknown or repeated seat")
    return show, order, seats


def open_show(db, show):
    db.shows.insert_one({"_id": show, "seats": {seat: {"state": "free"} for seat in ALL_SEATS}})


def may_hold(seat, order):
    """The seat is free, or already held by this order, or held by someone who ran out of time."""
    s = f"seats.{seat}"
    return {"$or": [
        {f"{s}.state": "free"},
        {f"{s}.state": "held", f"{s}.order": order},
        {f"{s}.state": "held", "$expr": {"$lt": [f"${s}.until", "$$NOW"]}},
    ]}


def hold(db, show, order, seats, minutes=5):
    """Keep seats for a few minutes. Returns "held", "sold" (you already paid) or "taken"."""
    show, order, seats = clean(show, order, seats)
    until = {"$dateAdd": {"startDate": "$$NOW", "unit": "minute", "amount": minutes}}
    done = db.shows.update_one(
        {"_id": show, "$and": [may_hold(seat, order) for seat in seats]},
        [{"$set": {f"seats.{seat}": {"state": "held", "order": order, "until": until} for seat in seats}}])
    if done.matched_count:
        return "held"
    return "sold" if owns(db, show, order, seats) else "taken"


def pay(db, show, order, seats):
    """Turn held seats into sold ones. Returns "sold", or "lost" if someone else has one now."""
    show, order, seats = clean(show, order, seats)
    mine = [{f"seats.{seat}.state": "held", f"seats.{seat}.order": order} for seat in seats]
    done = db.shows.update_one(
        {"_id": show, "$and": mine},
        {"$set": {f"seats.{seat}": {"state": "sold", "order": order} for seat in seats}})
    return "sold" if done.matched_count or owns(db, show, order, seats) else "lost"


def owns(db, show, order, seats):
    sold = [{f"seats.{seat}.state": "sold", f"seats.{seat}.order": order} for seat in seats]
    return db.shows.count_documents({"_id": show, "$and": sold}) == 1


def free_seats(db, show):
    """Seats that nobody has bought or is holding right now."""
    rows = db.shows.aggregate([
        {"$match": {"_id": show}},
        {"$project": {"seat": {"$objectToArray": "$seats"}}},
        {"$unwind": "$seat"},
        {"$match": {"$or": [{"seat.v.state": "free"},
                            {"seat.v.state": "held", "$expr": {"$lt": ["$seat.v.until", "$$NOW"]}}]}},
        {"$project": {"_id": "$seat.k"}}])
    return sorted((row["_id"] for row in rows), key=ALL_SEATS.index)
```

`boxoffice/schema.py`:

```python
"""The last line of defence: what a show may look like, whoever writes it."""
from .store import ALL_SEATS

ORDER = {"bsonType": "string", "pattern": "^[0-9a-f-]{36}$"}


def shape(state, **fields):
    return {"additionalProperties": False, "required": ["state", *fields],
            "properties": {"state": {"enum": [state]}, **fields}}


SEAT = {"bsonType": "object", "oneOf": [
    shape("free"),
    shape("held", order=ORDER, until={"bsonType": "date"}),
    shape("sold", order=ORDER),
]}

SHOWS = {"$jsonSchema": {
    "bsonType": "object", "additionalProperties": False, "required": ["_id", "seats"],
    "properties": {
        "_id": {"bsonType": "string"},
        "seats": {"bsonType": "object", "additionalProperties": False,
                  "required": ALL_SEATS, "properties": {seat: SEAT for seat in ALL_SEATS}},
    }}}


def create(db):
    db.create_collection("shows", validator=SHOWS)
```

`boxoffice/seatmap.py`:

```python
"""The seat map on the website, cached in Redis for two seconds. It's only a picture: the sale
itself never looks at it. So when Redis is slow, gone or full of nonsense, we do without."""
import json
import time

import redis

from . import config, store

FRESH_SECONDS = 2
PAUSE_SECONDS = 5


class SeatMap:
    def __init__(self, db, cache=None):
        self.db = db
        self.cache = cache or config.cache(socket_connect_timeout=0.1, socket_timeout=0.1, retry=None)
        self.skip_until = 0.0

    def free(self, show):
        key = f"boxoffice:free:{show}"
        cached = self.ask(lambda: self.cache.get(key))
        try:
            seats = json.loads(cached)
            if isinstance(seats, list) and all(seat in store.ALL_SEATS for seat in seats):
                return seats
        except (TypeError, ValueError):
            pass                                        # nothing there, or not JSON
        seats = store.free_seats(self.db, show)
        self.ask(lambda: self.cache.set(key, json.dumps(seats), ex=FRESH_SECONDS))
        return seats

    def ask(self, question):
        """Ask Redis, unless it has just failed: then leave it alone for a while."""
        if time.monotonic() < self.skip_until:
            return None
        try:
            return question()
        except redis.RedisError:
            self.skip_until = time.monotonic() + PAUSE_SECONDS
            return None
```

`badline.py`:

```python
"""badline.py: a stand-in for a bad connection. It passes everything on to MongoDB, but for the
next few updates it hangs up after MongoDB has done the work and before the answer is back."""
import socket
import threading


class BadLine:
    def __init__(self, target=("localhost", 27018)):
        self.target, self.cuts, self.updates = target, 0, 0
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                near, _ = self.server.accept()
            except OSError:
                return
            far = socket.create_connection(self.target)
            cut = threading.Event()
            threading.Thread(target=self.up, args=(near, far, cut), daemon=True).start()
            threading.Thread(target=self.down, args=(far, near, cut), daemon=True).start()

    def up(self, near, far, cut):
        try:
            while data := near.recv(65536):
                if b"\x02update\x00" in data:       # the start of an update command
                    self.updates += 1
                    if self.cuts:
                        self.cuts -= 1
                        cut.set()
                far.sendall(data)
        except OSError:
            pass
        far.close()

    def down(self, far, near, cut):
        try:
            while data := far.recv(65536):
                if cut.is_set():
                    near.shutdown(socket.SHUT_RDWR)
                    return
                near.sendall(data)
        except OSError:
            pass
```

`tests/test_store.py`:

```python
"""One rule at a time, against a real MongoDB."""
import uuid

import pytest
from pymongo.errors import PyMongoError, WriteError

from badline import BadLine
from boxoffice import config, schema, store

ANA, BEN = str(uuid.uuid4()), str(uuid.uuid4())


@pytest.fixture
def db():
    db = config.database("boxoffice_test")
    db.client.drop_database(db.name)
    schema.create(db)
    store.open_show(db, "hamlet")
    yield db
    db.client.drop_database(db.name)


def run_out(db):
    """Every hold runs out now."""
    for name, seat in db.shows.find_one()["seats"].items():
        if seat["state"] == "held":
            db.shows.update_one({}, [{"$set": {f"seats.{name}.until": {"$subtract": ["$$NOW", 1]}}}])


def test_all_the_seats_or_none(db):
    assert store.hold(db, "hamlet", ANA, ["A1", "A2"]) == "held"
    assert store.hold(db, "hamlet", BEN, ["A2", "A3"]) == "taken"
    assert "A3" in store.free_seats(db, "hamlet")


def test_every_step_can_be_repeated(db):
    assert [store.hold(db, "hamlet", ANA, ["A1"]) for _ in range(2)] == ["held", "held"]
    assert [store.pay(db, "hamlet", ANA, ["A1"]) for _ in range(2)] == ["sold", "sold"]
    assert store.hold(db, "hamlet", ANA, ["A1"]) == "sold"


def test_a_hold_runs_out(db):
    store.hold(db, "hamlet", ANA, ["A1", "A2"])
    run_out(db)
    assert store.free_seats(db, "hamlet") == store.ALL_SEATS
    assert store.hold(db, "hamlet", BEN, ["A1"]) == "held"
    assert store.pay(db, "hamlet", ANA, ["A1", "A2"]) == "lost"      # both or nothing


def test_a_late_payment_counts_if_nobody_took_the_seat(db):
    store.hold(db, "hamlet", ANA, ["A1"])
    run_out(db)
    assert store.pay(db, "hamlet", ANA, ["A1"]) == "sold"


def test_sold_seats_never_run_out(db):
    store.hold(db, "hamlet", ANA, ["A1"])
    store.pay(db, "hamlet", ANA, ["A1"])
    assert store.hold(db, "hamlet", BEN, ["A1"]) == "taken"


@pytest.mark.parametrize("show, order, seats", [
    ("hamlet", ANA, ["Z99"]), ("hamlet", ANA, []), ("hamlet", ANA, ["A1"] * 2), ("hamlet", ANA, "A1"),
    ("hamlet", ANA, [{"$gt": ""}]), ("hamlet", ANA, store.ALL_SEATS), ("hamlet", ANA, None),
    ("hamlet", "1", ["A1"]), ("hamlet", None, ["A1"]), ("hamlet", {"$ne": ""}, ["A1"]),
    ({"$ne": ""}, ANA, ["A1"]), ("", ANA, ["A1"]),
])
def test_nonsense_is_refused(db, show, order, seats):
    before = db.shows.find_one()
    for step in store.hold, store.pay:
        with pytest.raises(store.BadRequest):
            step(db, show, order, seats)
    assert db.shows.find_one() == before


@pytest.mark.parametrize("change", [
    {"$set": {"seats.Z99": {"state": "free"}}},
    {"$set": {"seats.A1": {"state": "sold"}}},
    {"$set": {"seats.A1.state": "held"}},
    {"$set": {"seats.A1": {"state": "held", "order": ANA, "until": "tomorrow"}}},
    {"$unset": {"seats.A1": ""}},
])
def test_the_database_refuses_a_broken_show(db, change):
    with pytest.raises(WriteError, match="failed validation"):
        db.shows.update_one({"_id": "hamlet"}, change)


def test_one_lost_answer_goes_unnoticed(db):
    line = BadLine()
    bad = config.database(db.name, f"mongodb://127.0.0.1:{line.port}/?directConnection=true")
    line.cuts = 1
    assert store.hold(bad, "hamlet", ANA, ["A1"]) == "held"
    assert line.updates == 2                                        # the driver sent it again


def test_after_an_error_the_customer_can_press_again(db):
    line = BadLine()
    bad = config.database(db.name, f"mongodb://127.0.0.1:{line.port}/?directConnection=true", timeoutMS=300)
    store.hold(bad, "hamlet", ANA, ["A1"])
    line.cuts = 1000
    with pytest.raises(PyMongoError):
        store.pay(bad, "hamlet", ANA, ["A1"])
    line.cuts = 0
    assert store.pay(bad, "hamlet", ANA, ["A1"]) == "sold"
```

`tests/test_any_order.py`:

```python
"""Hypothesis plays the customers: any steps, in any order, compared with a model in plain Python."""
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

from boxoffice import config, schema, store
from tests.test_store import run_out

SHOW = "hamlet"
orders = st.sampled_from([f"00000000-0000-4000-8000-00000000000{n}" for n in range(3)])
seats = st.lists(st.sampled_from(["A1", "A2", "A3"]), min_size=1, max_size=3, unique=True)
db = config.database("boxoffice_rules")
db.client.drop_database(db.name)
schema.create(db)


class Customers(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        db.shows.delete_many({})
        store.open_show(db, SHOW)
        self.sold, self.held, self.expired = {}, {}, set()      # the model

    @rule(order=orders, wanted=seats)
    def hold(self, order, wanted):
        answer = store.hold(db, SHOW, order, wanted)
        if all(self.sold.get(seat) == order for seat in wanted):
            assert answer == "sold"
        elif all(seat not in self.sold and (self.held.get(seat, order) == order or seat in self.expired)
                 for seat in wanted):
            assert answer == "held"
            self.held |= {seat: order for seat in wanted}
            self.expired -= set(wanted)
        else:
            assert answer == "taken"

    @rule(order=orders, wanted=seats)
    def pay(self, order, wanted):
        answer = store.pay(db, SHOW, order, wanted)
        if all(self.sold.get(seat) == order for seat in wanted):
            assert answer == "sold"
        elif all(self.held.get(seat) == order for seat in wanted):
            assert answer == "sold"
            for seat in wanted:
                self.sold[seat] = self.held.pop(seat)
        else:
            assert answer == "lost"

    @rule()
    def five_minutes_pass(self):
        run_out(db)
        self.expired |= set(self.held)

    @invariant()
    def the_database_agrees(self):
        seatmap = db.shows.find_one({"_id": SHOW})["seats"]
        assert {k: s["order"] for k, s in seatmap.items() if s["state"] == "sold"} == self.sold
        assert {k: s["order"] for k, s in seatmap.items() if s["state"] == "held"} == self.held


TestCustomers = Customers.TestCase
TestCustomers.settings = settings(max_examples=60, stateful_step_count=20, deadline=None)
```

`tests/test_seatmap.py`:

```python
"""The seat map may be two seconds old. It may never be the reason that nobody can buy a ticket."""
import pytest
import redis

from boxoffice import config, seatmap, store
from tests.test_store import ANA, db                    # noqa: F401 (db is a fixture)

KEY = "boxoffice:free:hamlet"


@pytest.fixture
def cache():
    cache = config.cache()
    cache.delete(KEY)
    yield cache
    cache.delete(KEY)


def test_it_comes_from_the_cache_for_a_moment(db, cache):
    view = seatmap.SeatMap(db)
    assert view.free("hamlet") == store.ALL_SEATS
    store.hold(db, "hamlet", ANA, ["A1"])
    assert view.free("hamlet") == store.ALL_SEATS       # two seconds old, and that's fine
    assert 0 < cache.ttl(KEY) <= seatmap.FRESH_SECONDS


@pytest.mark.parametrize("junk", ["", "{", "null", "7", '["Z99"]', '[["A1"]]', '{"A1": 1}'])
def test_junk_in_the_cache_is_ignored(db, cache, junk):
    cache.set(KEY, junk)
    assert seatmap.SeatMap(db).free("hamlet") == store.ALL_SEATS


def test_without_redis_the_map_still_works(db):
    nobody = redis.Redis(port=1, retry=None)            # nobody listens on port 1
    view = seatmap.SeatMap(db, nobody)
    assert view.free("hamlet") == store.ALL_SEATS
    assert view.skip_until > 0
```

`crowd.py` (`naive.py` is in Step 1):

```python
"""crowd.py naive|careful: eight customers at a time, until the show is sold out.
Each keeps the receipts they were given. Afterwards the receipts are compared with the database."""
import random
import sys
import threading
import uuid

import naive
from boxoffice import config, schema, store


def buy_naive(db, order, seats):
    return naive.buy(db, "hamlet", order, seats)


def buy_careful(db, order, seats):
    answer = store.hold(db, "hamlet", order, seats)
    return store.pay(db, "hamlet", order, seats) if answer == "held" else answer


def customers(db, buy, receipts, start):
    start.wait()
    for _ in range(100):
        first = random.randrange(len(store.ALL_SEATS) - 1)
        order, seats = str(uuid.uuid4()), store.ALL_SEATS[first:first + 2]
        if buy(db, order, seats) == "sold":
            receipts.append((order, seats))


def audit(db, receipts):
    seatmap = db.shows.find_one({"_id": "hamlet"})["seats"]
    promised = [(seat, order) for order, seats in receipts for seat in seats]
    wrong = [seat for seat, order in promised if seatmap[seat].get("order") != order]
    sold = sum("order" in seat for seat in seatmap.values())
    print(f"seats on receipts: {len(promised)}, seats sold in the database: {sold}, "
          f"receipts for somebody else's seat: {len(wrong)}")
    return not wrong and len(promised) == sold


if __name__ == "__main__":
    way = sys.argv[1]
    db = config.database("crowd")
    db.client.drop_database("crowd")
    if way == "careful":
        schema.create(db)
        store.open_show(db, "hamlet")
    else:
        db.shows.insert_one({"_id": "hamlet", "seats": {seat: {} for seat in store.ALL_SEATS}})
    receipts, start = [], threading.Barrier(8)
    threads = [threading.Thread(target=customers, args=(db, {"naive": buy_naive, "careful": buy_careful}[way],
                                                        receipts, start)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    ok = audit(db, receipts)
    db.client.drop_database("crowd")
    sys.exit(not ok)
```

`powercut.py` kills and restarts the container you name, so only give it one you use for practice:

```python
"""powercut.py CONTAINER PORT [careless]: sell seats, kill MongoDB without warning, start it again,
and look for every receipt that customers were given."""
import subprocess
import sys
import threading
import time
import uuid

from pymongo.errors import PyMongoError

from boxoffice import config, store


def docker(*args):
    subprocess.run(["docker", *args], check=True, stdout=subprocess.DEVNULL)


container, port = sys.argv[1:3]
options = {"w": 1, "journal": False} if "careless" in sys.argv else {}
uri = f"mongodb://localhost:{port}/?directConnection=true"
db = config.database("powercut", uri, timeoutMS=2000, **options)
db.client.drop_database("powercut")
receipts = []


def customers():
    try:
        while True:
            show = order = str(uuid.uuid4())           # a show for every customer
            store.open_show(db, show)
            store.hold(db, show, order, ["A1"])
            if store.pay(db, show, order, ["A1"]) == "sold":
                receipts.append((show, order))
    except PyMongoError:
        return                                          # the server is gone


threads = [threading.Thread(target=customers) for _ in range(8)]
for t in threads:
    t.start()
time.sleep(3)
docker("kill", container)                               # SIGKILL: no goodbye, no saving
for t in threads:
    t.join()
docker("start", container)
db = config.database("powercut", uri, serverSelectionTimeoutMS=30000, timeoutMS=30000)
while not db.client.admin.command("hello")["isWritablePrimary"]:
    time.sleep(0.2)
lost = [show for show, order in receipts if not store.owns(db, show, order, ["A1"])]
print(f"receipts given: {len(receipts)}, not in the database: {len(lost)}")
db.client.drop_database("powercut")
```

`slowredis.py`:

```python
"""slowredis.py: how long ten visitors wait for the seat map while Redis is hanging."""
import subprocess
import time

import redis

from boxoffice import config, schema, seatmap, store

db = config.database("slowredis")
db.client.drop_database("slowredis")
schema.create(db)
store.open_show(db, "hamlet")


def ten_visits(name, view):
    waits = []
    for _ in range(10):
        start = time.perf_counter()
        assert view.free("hamlet") == store.ALL_SEATS
        waits.append((time.perf_counter() - start) * 1000)
    print(f"{name:32} first {waits[0]:6.0f} ms, all ten {sum(waits):6.0f} ms")


careful = seatmap.SeatMap(db)
only_timeout = seatmap.SeatMap(db, config.cache(socket_timeout=0.1))
ten_visits("Redis is fine", careful)
subprocess.run(["docker", "pause", "redis"], check=True, stdout=subprocess.DEVNULL)
try:
    seatmap.PAUSE_SECONDS = 0
    ten_visits("hangs: only socket_timeout=0.1", only_timeout)
    seatmap.PAUSE_SECONDS = 5
    ten_visits("hangs: no retries, and a pause", careful)
finally:
    subprocess.run(["docker", "unpause", "redis"], check=True, stdout=subprocess.DEVNULL)
    db.client.drop_database("slowredis")
```

`check.sh` runs the tests and three sales. It leaves the two programs that stop containers to you:

```bash
#!/bin/bash
# check.sh: every test, then three crowds at a real sale
set -euo pipefail
cd "$(dirname "$0")"
python3 -m pytest -q
for _ in 1 2 3; do python3 crowd.py careful; done
echo "all good"
```

```text
$ bash check.sh
..................................                                       [100%]
34 passed in 8.42s
seats on receipts: 86, seats sold in the database: 86, receipts for somebody else's seat: 0
seats on receipts: 82, seats sold in the database: 82, receipts for somebody else's seat: 0
seats on receipts: 82, seats sold in the database: 82, receipts for somebody else's seat: 0
all good
```
:::

## Quick reference

| Need | Use |
|---|---|
| check and change in one step | the condition in the filter, then look at `matched_count` |
| all or nothing for several things | keep them in one document |
| not match missing fields | a `state` field, and ask for a value |
| compare with the database's clock | `"$$NOW"`, in `$expr` or an update pipeline |
| hold something for a while | an `until` time, and let the next one take it |
| safe to repeat | an id from the caller, and check whether it's done already |
| survive a crash | `w="majority", journal=True` |
| never wait for ever | `timeoutMS` for MongoDB, `socket_timeout` for Redis |
| live without the cache | catch the error, ask the database, and don't ask Redis for a while |
| find odd orders of steps | `RuleBasedStateMachine` and a model |

## Self-check

**Q1.** Two customers send the same update for seat C5 at the same moment. Why does only one get it?

:::answer
MongoDB changes one document at a time. The second update looks for a show where C5 is free, and by then there isn't one. It matches nothing, and `matched_count` is 0.
:::

**Q2.** Why does the filter ask for `state: "free"` and not for "no order yet"?

:::answer
"No order" is also true for a seat that doesn't exist, because `null` in a filter matches missing fields. A state that's written down can't be confused with something that was forgotten.
:::

**Q3.** `pay` ends with a timeout. What do you tell the customer?

:::answer
That you don't know yet, and that pressing again is safe. Then send the same order again. `sold` can mean "just now" or "the first time", and both are good news.
:::

**Q4.** Redis is down, and the sale goes on. What gets worse?

:::answer
Every visitor's seat map now comes from MongoDB, so it has more to do, and pages are a little slower. Nothing gets sold wrongly, because the sale never asked Redis. If MongoDB couldn't carry that load, you'd have to know it before the big evening: try it with Redis switched off.
:::
