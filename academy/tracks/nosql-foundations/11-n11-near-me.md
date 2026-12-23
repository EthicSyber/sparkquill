---
title: "N11: What's near me?"
group: "Part 4: NoSQL in applications"
summary: "Find the nearest scooter, the nearest place to leave it and the rules where you stand: points and areas in MongoDB, live positions in Redis, and the three mistakes that nearly everyone makes with maps."
---
## What you'll build

A city has shared scooters. The app has to answer three questions, and it has to answer them fast, because the person is standing in the rain:

```text
$ python nearby.py 10.7522 59.9139
scooters: scooter-0 (0 m), scooter-1 (125 m), scooter-2 (249 m), scooter-3 (374 m), scooter-4 (498 m)
rack:     Library 3760, 19 m
rack:     Station 17233, 51 m
rack:     Harbour 7896, 65 m
rules:    none
```

The nearest scooters, the nearest racks to leave one, and the rules for the place where you are. The same code finds shops, petrol stations, taxis or friends.

You need MongoDB and Redis from [N0](/tracks/nosql-foundations/n00-setup) and Python as in [N5](/tracks/nosql-foundations/n05-python-data-layer).

## What you'll learn

- Points and areas as **GeoJSON**, and the order of the two numbers
- Why distances in degrees give wrong answers
- **2dsphere** indexes, `$geoNear`, `$geoIntersects` and `$geoWithin`
- Conditions during the search and conditions after it
- **Redis geo** commands for things that move
- Forgetting what's out of date, when a member of a set can't expire
- Checking a clever search against a simple one

## Step 1: a globe isn't squared paper

A place has a **longitude** (how far east) and a **latitude** (how far north), both in degrees. The school formula for the distance between two points says: take the differences, square them, add them. It's tempting to do that with degrees.

In Oslo, one degree of latitude is 111 km. One degree of longitude is 56 km, because the lines meet at the pole. So the school formula thinks that something 1 km to the east is twice as far away as something 1 km to the north.

We asked for the nearest of 20,000 racks from 300 places in the city, both ways. With degrees, **80 of the 300 answers were wrong**. The rack it chose was 27 % farther away on average, and 89 % in the worst case. Nobody would report that as a bug. They'd just walk a little farther each time.

```python
"""Distances on a globe. A point is always (longitude, latitude), like in MongoDB, Redis and GeoJSON."""
from math import asin, cos, radians, sin, sqrt

EARTH = 6_378_100       # metres, the radius that MongoDB uses

type Point = tuple[float, float]


def distance(a: Point, b: Point) -> float:
    """Metres between two points along the surface (the haversine formula)."""
    lon1, lat1, lon2, lat2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH * asin(sqrt(h))


def geojson(point: Point) -> dict:
    lon, lat = point
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError(f"not a place on Earth: longitude {lon}, latitude {lat}")
    return {"type": "Point", "coordinates": [lon, lat]}
```

This is the **haversine** formula, and it treats the Earth as a ball. It isn't quite one, so the result can be off by up to half a percent. For scooters that doesn't matter.

> [!PITFALL]
> **Longitude comes first** in GeoJSON, MongoDB and Redis. People say "59.91 north, 10.75 east", and Google Maps and most phones put latitude first. If you swap them, nothing complains: 59.91 east, 10.75 north is a real place in the Arabian Sea. Your program then says "no scooters near you", and it's right.
>
> `geojson` can only catch the swap when a latitude is over 90. So give the two numbers names wherever you can, and look at a few points on a map.

## Step 2: racks and zones

A rack is an ordinary document with a point in it:

```js
{
  _id: 1, name: 'Theatre 1', places: 19, charger: false,
  at: { type: 'Point', coordinates: [ 10.691807, 59.885009 ] }
}
```

A zone has an area: a list of corners that ends where it began.

```python
def zones() -> list[dict]:
    """Areas with a rule. The first and the last corner of each ring are the same."""
    return [
        {"_id": "palace-park", "rule": "no-parking", "area": {"type": "Polygon", "coordinates": [[
            [10.7240, 59.9150], [10.7310, 59.9150], [10.7310, 59.9190], [10.7240, 59.9190], [10.7240, 59.9150]]]}},
        {"_id": "main-street", "rule": "slow", "area": {"type": "Polygon", "coordinates": [[
            [10.7330, 59.9125], [10.7500, 59.9105], [10.7505, 59.9115], [10.7335, 59.9145], [10.7330, 59.9125]]]}},
    ]
```

`seed.py`, in the solution, invents 20,000 racks. It uses a fixed seed, so you get the same ones as we did.

A **2dsphere** index makes MongoDB fast with places, and it knows that the Earth is round:

```python
def load(db: Database) -> None:
    db.racks.drop()
    db.zones.drop()
    db.racks.insert_many(seed.racks())
    db.zones.insert_many(seed.zones())
    db.racks.create_index([("at", GEOSPHERE)])
    db.racks.create_index([("charger", ASCENDING), ("at", GEOSPHERE)])
    db.zones.create_index([("area", GEOSPHERE)])
```

An ordinary index sorts values, and places can't be sorted: a point has neighbours on all sides. So this index divides the globe into squares, each square into four smaller ones and so on. Points that are close together are mostly in the same square. To find the nearest, it looks in the squares around you, and then a bit farther out.

It also checks what you store. An area whose edges cross, like a bow tie, is refused:

```text
Can't extract geo keys: ... Loop is not valid: ... Edges 0 and 2 cross.
```

## Step 3: the nearest

```python
def nearest(db: Database, here: Point, limit: int = 5, within: float = 1000, **conditions) -> list[dict]:
    """The nearest racks with their distance in metres. Conditions are checked during the search, not after it."""
    return list(db.racks.aggregate([
        {"$geoNear": {
            "near": geojson(here),
            "key": "at",
            "distanceField": "metres",
            "maxDistance": within,
            "query": conditions,
        }},
        {"$limit": limit},
        {"$project": {"name": 1, "metres": {"$round": "$metres"}, "charger": 1}},
    ]))
```

`$geoNear` must be the first stage of the pipeline. It returns the documents in order of distance and writes the distance into the field you name.

| | Time for each question |
|---|---|
| work out a distance for all 20,000 and sort | 33 ms |
| `$geoNear` with the index | 1.9 ms |

It looked at 82 racks instead of 20,000.

`maxDistance` is important. Without it, someone in Bergen is told about the nearest rack in Oslo, 306 km away. "Nothing near you" is a better answer.

### The condition goes inside

Some racks can charge a scooter, about one in twenty. How do you find the nearest five of those? This looks right:

```python
[rack for rack in nearest(db, here, limit=5) if rack["charger"]]
```

It takes the five nearest racks and *then* throws away the ones without a charger. From 300 places in the city, that found nothing in 221 cases. With the condition in `query`, where the search keeps going until it has five that fit, only 2 of the 300 were left without one, and there really is none within a kilometre.

> [!PITFALL]
> The same mistake exists in every kind of search: "the ten newest, and of those the ones that are mine". Filter first, then limit. If a list is sometimes shorter than it should be, look for this.

The second index in `load` starts with `charger`, so the search only walks through racks that have one.

## Step 4: what are the rules here?

Now the question is turned round. You have a point, and look for the **areas** that contain it:

```python
def rules_at(db: Database, here: Point) -> list[str]:
    """The rules of every zone that this point is in."""
    found = db.zones.find({"area": {"$geoIntersects": {"$geometry": geojson(here)}}})
    return sorted(zone["rule"] for zone in found)
```

`$geoIntersects` finds shapes that touch the one you give it. For a point, that means "I'm inside or on the edge". If zones overlap, you get them all.

```text
$ python nearby.py 10.7275 59.9170
scooters: none
rack:     Bridge 8632, 28 m
rack:     Bakery 3224, 92 m
rack:     Park 18840, 100 m
rules:    no-parking
```

> [!NOTE]
> GPS in a city can be wrong by 10 to 20 metres, more between tall buildings. A person 5 metres inside a zone may really be outside. Don't fine anybody because of one measurement. Wait for a few, and leave a margin.

## Step 5: things that move

8,000 scooters that report every ten seconds make 800 writes a second, and each one makes the one before it worthless. That's a job for Redis: it's in memory, and if it's lost, the next reports fill it again within ten seconds.

```python
def report(r: Redis, scooter: str, here: Point, now: float | None = None) -> None:
    with r.pipeline() as p:             # both or neither
        p.geoadd(POSITIONS, (*here, scooter))
        p.zadd(SEEN, {scooter: time.time() if now is None else now})
        p.execute()


def near(r: Redis, here: Point, within: float = 500, limit: int = 5) -> list[tuple[str, int]]:
    lon, lat = here
    found = r.geosearch(POSITIONS, longitude=lon, latitude=lat, radius=within, unit="m",
                        sort="ASC", count=limit, withdist=True)
    return [(name, round(metres)) for name, metres in found]
```

`GEOADD` with a name that's already there **moves** it. `GEOSEARCH` finds everything within a circle or a box. It took 0.3 ms with 20,000 scooters.

There's no special type behind it. It's a **sorted set**, the one from the [leaderboard](/tracks/nosql-foundations/n03-leaderboard-and-sessions):

```text
> TYPE scooters:positions
zset
```

The two numbers are woven into one, bit by bit, so that places near each other mostly get scores near each other. That's called a **geohash**. It costs a little accuracy, less than a metre. And it means that all commands for sorted sets work too: `ZREM` removes a scooter, `ZCARD` counts them.

## Step 6: scooters that fall silent

A scooter's battery dies, or someone throws it into a canal. Its last position stays in Redis for ever, and the app sends people to it.

"Then let it expire," you may think. But `EXPIRE` works on a whole key, and all scooters are in **one** key. A single member can't expire. So keep a second sorted set with the time of each scooter's last report, and take the old ones out of both:

```python
FORGET = """
local silent = redis.call('ZRANGE', KEYS[2], '-inf', '(' .. ARGV[1], 'BYSCORE', 'LIMIT', 0, 1000)
if #silent > 0 then
    redis.call('ZREM', KEYS[1], unpack(silent))
    redis.call('ZREM', KEYS[2], unpack(silent))
end
return silent
"""


def forget_silent(r: Redis, now: float | None = None) -> list[str]:
    """Take out scooters that haven't reported for a while. Returns which ones."""
    limit = (time.time() if now is None else now) - SILENT_AFTER
    return sorted(r.eval(FORGET, 2, POSITIONS, SEEN, limit))
```

It's a small script that runs inside Redis, so nothing can come in between. With separate commands, a scooter could report just after you've found it to be silent, and you'd remove one that's alive.

Run it every few seconds. `LIMIT 0 1000` makes sure that one run never takes long. If more than a thousand are silent, the next run gets the rest.

## Step 7: is it right?

A search with an index is clever, and clever things can be wrong in ways you don't see. But there's a simple way to find the nearest rack: measure the distance to **every** one. It's slow, and there's hardly anything in it that could be wrong. So let the two compete:

```python
def test_nearest_agrees_with_measuring_everything(db):
    everything = [(rack["_id"], tuple(rack["at"]["coordinates"])) for rack in seed.racks()]
    r = random.Random(1)
    for _ in range(50):
        here = (r.uniform(10.6, 10.9), r.uniform(59.85, 59.97))
        in_reach = sorted((distance(here, at), n) for n, at in everything if distance(here, at) <= 1000)
        found = places.nearest(db, here)
        assert [rack["_id"] for rack in found] == [n for _, n in in_reach[:5]]
```

Fifty random places, the same five racks in the same order. A slow and simple version is the best test you can have for a fast one.

```text
$ sh check.sh
the answers: as expected
........                                                                 [100%]
8 passed in 1.78s
```

> [!INTERVIEW]
> *"Design the 'cars near you' part of a taxi app."* Separate what moves from what stays. Positions: in memory, only the newest, with a way to forget. Then talk about size: one key for each city, so that they can be on different servers. And about privacy, which is the next step here.

## Step 8: positions are personal

Where a scooter is, is harmless. Where a *rented* scooter goes, is where a **person** goes: home, work, a doctor. A few points are enough to tell who somebody is.

- **Don't keep what you don't need.** This design has only the newest position. There's no history to steal.
- **Hide scooters that are being used.** Otherwise anybody can follow someone through the app. Take them out of `scooters:positions` when the ride starts.
- **Round what you log.** Three decimals are about 100 metres. That's enough to find out why a search was slow.

## Practice

**1.** A tester in London says that everything is far away from everything. The points look right: `[51.5072, -0.1276]`. What's wrong?

:::answer
They're the wrong way round. London is at longitude −0.1276 and latitude 51.5072, so it has to be `[-0.1276, 51.5072]`. As written, it's a place in the Indian Ocean, near the Seychelles. No error is possible, since both are valid numbers.
:::

**2.** Which racks are in a zone where parking isn't allowed? Write `racks_in(db, zone_id)`.

:::hint
`$geoIntersects` found areas for a point. You need points for an area.
:::

:::solution
```python
def racks_in(db: Database, zone_id: str) -> list[str]:
    """The racks inside a zone. There shouldn't be any where parking isn't allowed."""
    zone = db.zones.find_one({"_id": zone_id})
    found = db.racks.find({"at": {"$geoWithin": {"$geometry": zone["area"]}}}, {"name": 1})
    return sorted(rack["name"] for rack in found)
```

For the `palace-park` zone it finds 30 racks. Somebody has to move those, or the zone is drawn wrongly. A check like this belongs in the program that loads new zones.
:::

**3.** Someone may only leave a scooter at a rack that has room. Where would you store how many places are taken, in MongoDB or in Redis? And what about the search?

:::answer
It changes with every ride but must not be lost, so MongoDB is a good place: a `free` field in the rack, changed with `$inc`. The search then gets `free: {"$gt": 0}` as one more condition **inside** `$geoNear`. Two people can still ride to the last place at the same time. So change it with a condition as well, and look at `modified_count` to see whether you got the place:

```python
db.racks.update_one({"_id": rack, "free": {"$gt": 0}}, {"$inc": {"free": -1}})
```

[N10](/tracks/nosql-foundations/n10-box-office) is all about that.
:::

## Project solution

`geo.py` is in step 1, and `scooters.py` is nearly complete in steps 5 and 6.

:::solution requirements.txt, seed.py and places.py
```text
pymongo>=4.10
redis>=5.2
pytest>=9
```

```python
"""Invented racks and zones in a real place: the middle of Oslo. The same ones every time."""
import random

from geo import geojson

CENTRE = (10.7522, 59.9139)         # longitude first
NAMES = ["Harbour", "Market", "Library", "Station", "Park", "Museum", "Bakery", "School", "Bridge", "Theatre"]


def racks(count: int = 20_000) -> list[dict]:
    """Places to leave a scooter, thickest in the middle of the city."""
    r = random.Random(2026)
    return [{
        "_id": n,
        "name": f"{r.choice(NAMES)} {n}",
        "at": geojson((round(r.gauss(CENTRE[0], 0.08), 6), round(r.gauss(CENTRE[1], 0.04), 6))),
        "places": r.randint(4, 20),
        "charger": r.random() < 0.05,
    } for n in range(count)]


def zones() -> list[dict]:
    """Areas with a rule. The first and the last corner of each ring are the same."""
    return [
        {"_id": "palace-park", "rule": "no-parking", "area": {"type": "Polygon", "coordinates": [[
            [10.7240, 59.9150], [10.7310, 59.9150], [10.7310, 59.9190], [10.7240, 59.9190], [10.7240, 59.9150]]]}},
        {"_id": "main-street", "rule": "slow", "area": {"type": "Polygon", "coordinates": [[
            [10.7330, 59.9125], [10.7500, 59.9105], [10.7505, 59.9115], [10.7335, 59.9145], [10.7330, 59.9125]]]}},
    ]
```

```python
"""Things that stay where they are: racks and zones, in MongoDB."""
from pymongo import ASCENDING, GEOSPHERE
from pymongo.database import Database

import seed
from geo import Point, geojson


def load(db: Database) -> None:
    db.racks.drop()
    db.zones.drop()
    db.racks.insert_many(seed.racks())
    db.zones.insert_many(seed.zones())
    db.racks.create_index([("at", GEOSPHERE)])
    db.racks.create_index([("charger", ASCENDING), ("at", GEOSPHERE)])
    db.zones.create_index([("area", GEOSPHERE)])


def nearest(db: Database, here: Point, limit: int = 5, within: float = 1000, **conditions) -> list[dict]:
    """The nearest racks with their distance in metres. Conditions are checked during the search, not after it."""
    return list(db.racks.aggregate([
        {"$geoNear": {
            "near": geojson(here),
            "key": "at",
            "distanceField": "metres",
            "maxDistance": within,
            "query": conditions,
        }},
        {"$limit": limit},
        {"$project": {"name": 1, "metres": {"$round": "$metres"}, "charger": 1}},
    ]))


def rules_at(db: Database, here: Point) -> list[str]:
    """The rules of every zone that this point is in."""
    found = db.zones.find({"area": {"$geoIntersects": {"$geometry": geojson(here)}}})
    return sorted(zone["rule"] for zone in found)
```
:::

:::solution scooters.py and nearby.py
```python
"""Things that move: scooters, in Redis. Only the newest position of each is kept."""
import time

from redis import Redis

from geo import Point

POSITIONS = "scooters:positions"        # where each one is
SEEN = "scooters:seen"                  # when each one last said so
SILENT_AFTER = 120                      # seconds


def report(r: Redis, scooter: str, here: Point, now: float | None = None) -> None:
    with r.pipeline() as p:             # both or neither
        p.geoadd(POSITIONS, (*here, scooter))
        p.zadd(SEEN, {scooter: time.time() if now is None else now})
        p.execute()


def near(r: Redis, here: Point, within: float = 500, limit: int = 5) -> list[tuple[str, int]]:
    lon, lat = here
    found = r.geosearch(POSITIONS, longitude=lon, latitude=lat, radius=within, unit="m",
                        sort="ASC", count=limit, withdist=True)
    return [(name, round(metres)) for name, metres in found]


FORGET = """
local silent = redis.call('ZRANGE', KEYS[2], '-inf', '(' .. ARGV[1], 'BYSCORE', 'LIMIT', 0, 1000)
if #silent > 0 then
    redis.call('ZREM', KEYS[1], unpack(silent))
    redis.call('ZREM', KEYS[2], unpack(silent))
end
return silent
"""


def forget_silent(r: Redis, now: float | None = None) -> list[str]:
    """Take out scooters that haven't reported for a while. Returns which ones."""
    limit = (time.time() if now is None else now) - SILENT_AFTER
    return sorted(r.eval(FORGET, 2, POSITIONS, SEEN, limit))
```

```python
"""nearby.py LONGITUDE LATITUDE: what's around here?   nearby.py --load: fill the databases first"""
import sys

from pymongo import MongoClient
from redis import Redis

import places
import scooters
from seed import CENTRE


def main() -> int:
    db = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000).nearby
    r = Redis(decode_responses=True)
    if sys.argv[1:] == ["--load"]:
        places.load(db)
        r.delete(scooters.POSITIONS, scooters.SEEN)
        for n in range(8):
            scooters.report(r, f"scooter-{n}", (CENTRE[0] + n * 0.002, CENTRE[1] - n * 0.0005))
        print(f"{db.racks.count_documents({})} racks, {db.zones.count_documents({})} zones, 8 scooters")
        return 0
    try:
        lon, lat = map(float, sys.argv[1:])
        rules = places.rules_at(db, (lon, lat))
    except ValueError as e:
        print(f"{e}\n{__doc__}", file=sys.stderr)
        return 2
    print("scooters:", ", ".join(f"{name} ({m} m)" for name, m in scooters.near(r, (lon, lat))) or "none")
    for rack in places.nearest(db, (lon, lat), limit=3):
        print(f"rack:     {rack['name']}, {rack['metres']:.0f} m{', charger' if rack['charger'] else ''}")
    print("rules:   ", ", ".join(rules) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```
:::

:::solution test_nearby.py
```python
import random

import pytest
from pymongo import MongoClient
from redis import Redis

import places
import scooters
import seed
from geo import distance, geojson

OSLO = seed.CENTRE


@pytest.fixture(scope="module")
def db():
    client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000)
    places.load(client.nearby_test)
    yield client.nearby_test
    client.drop_database("nearby_test")


@pytest.fixture
def r():
    r = Redis(db=9, decode_responses=True)
    r.flushdb()
    yield r
    r.flushdb()


def test_distance():
    bergen = (5.3221, 60.3913)
    assert 304_000 < distance(OSLO, bergen) < 308_000
    assert distance(OSLO, OSLO) == 0


def test_longitude_and_latitude_swapped_are_noticed_if_they_can_be():
    with pytest.raises(ValueError):
        geojson((59.9, 95.0))


def test_nearest_agrees_with_measuring_everything(db):
    everything = [(rack["_id"], tuple(rack["at"]["coordinates"])) for rack in seed.racks()]
    r = random.Random(1)
    for _ in range(50):
        here = (r.uniform(10.6, 10.9), r.uniform(59.85, 59.97))
        in_reach = sorted((distance(here, at), n) for n, at in everything if distance(here, at) <= 1000)
        found = places.nearest(db, here)
        assert [rack["_id"] for rack in found] == [n for _, n in in_reach[:5]]


def test_conditions_belong_to_the_search(db):
    found = places.nearest(db, OSLO, within=2000, charger=True)
    assert len(found) == 5 and all(rack["charger"] for rack in found)


def test_rules(db):
    assert places.rules_at(db, (10.7275, 59.9170)) == ["no-parking"]
    assert places.rules_at(db, OSLO) == []


def test_only_the_newest_position_counts(r):
    scooters.report(r, "a", OSLO)
    scooters.report(r, "a", (OSLO[0] + 0.1, OSLO[1]))
    assert scooters.near(r, OSLO) == []
    assert [name for name, _ in scooters.near(r, (OSLO[0] + 0.1, OSLO[1]))] == ["a"]


def test_silent_scooters_are_forgotten(r):
    scooters.report(r, "old", OSLO, now=1000)
    scooters.report(r, "new", OSLO, now=1100)
    assert scooters.forget_silent(r, now=1000 + scooters.SILENT_AFTER) == []
    assert scooters.forget_silent(r, now=1050 + scooters.SILENT_AFTER) == ["old"]
    assert [name for name, _ in scooters.near(r, OSLO)] == ["new"]


def test_redis_and_our_formula_agree(r):
    x = random.Random(2)
    for n in range(200):
        at = (x.uniform(10.6, 10.9), x.uniform(59.85, 59.97))
        scooters.report(r, f"s{n}", at)
        (_, metres), = [hit for hit in scooters.near(r, OSLO, within=50_000, limit=999) if hit[0] == f"s{n}"]
        assert abs(metres - distance(OSLO, at)) < 30
```
:::

:::solution check.sh and expected.txt
```bash
#!/bin/sh
# check.sh: fill both databases, compare three answers with expected.txt, then run the tests
set -eu
cd "$(dirname "$0")"
out=$(mktemp)
trap 'rm -f "$out"' EXIT
{
    python nearby.py --load
    python nearby.py 10.7522 59.9139
    python nearby.py 10.7275 59.9170
} > "$out"
diff expected.txt "$out"
echo "the answers: as expected"
python -m pytest -q
```

```text
20000 racks, 2 zones, 8 scooters
scooters: scooter-0 (0 m), scooter-1 (125 m), scooter-2 (249 m), scooter-3 (374 m), scooter-4 (498 m)
rack:     Library 3760, 19 m
rack:     Station 17233, 51 m
rack:     Harbour 7896, 65 m
rules:    none
scooters: none
rack:     Bridge 8632, 28 m
rack:     Bakery 3224, 92 m
rack:     Park 18840, 100 m
rules:    no-parking
```
:::

> [!CHALLENGE]
> The map in the app shows a rectangle, not a circle. Write `in_view(west, south, east, north)` for racks (`$geoWithin`) and for scooters (`GEOSEARCH ... BYBOX`). When somebody looks at the whole city, that's 20,000 racks. What should the server send then?

## Quick reference

| Need | Use |
|---|---|
| A point | `{type: "Point", coordinates: [longitude, latitude]}` |
| An index for places | `createIndex({at: "2dsphere"})` |
| The nearest, with the distance | `$geoNear` as the first stage, with `maxDistance` |
| Only some of them | `query` inside `$geoNear` |
| Which areas am I in? | `$geoIntersects` with a point |
| What's in this area? | `$geoWithin` with a polygon |
| Store or move a position in Redis | `GEOADD key longitude latitude name` |
| What's around here? | `GEOSEARCH key FROMLONLAT x y BYRADIUS 500 m ASC WITHDIST` |
| Remove one | `ZREM key name` |

## Self-check

**Q1.** Why can't you sort racks by the difference in degrees?

:::answer
A degree of longitude is shorter than a degree of latitude everywhere except at the equator. In Oslo it's half as long. So things to the east and west look farther away than they are.
:::

**Q2.** Why are the racks in MongoDB and the scooters in Redis?

:::answer
Racks change rarely, have more fields, and must not be lost. Positions change every few seconds, only the newest counts, and they come back by themselves if they're lost.
:::

**Q3.** You want the five nearest racks with a charger. What's wrong with taking the nearest five and leaving out those without one?

:::answer
Most of the time none of the nearest five has a charger, so you get an empty list although there's one around the corner. The condition must be part of the search.
:::

**Q4.** Why does the program need a second sorted set for the scooters?

:::answer
A single member of a set can't expire, only the whole key. The second set has the time of the last report as its score, so the silent ones can be found and removed.
:::
