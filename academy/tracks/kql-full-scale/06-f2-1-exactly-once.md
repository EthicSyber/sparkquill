---
title: "F2.1: Every batch exactly once"
group: "Level 2: Running (emberflume)"
summary: Take in batches from three sensors so that each line is stored exactly once, however often the program that sends them is stopped in the middle, and see why an estimate has no place in a test.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

In level 1, a file came on a quiet afternoon. **emberflume** never has a quiet afternoon. Three sensors send small batches of network events, day and night. In five lessons you build the database that takes them in, cleans them, counts them and raises alarms, and at the end you try hard to break it.

It begins with a promise: every line is stored exactly once. Here's what happens when the power fails again and again in the middle of the work, with three ways to do it:

```text
$ python -m lab.crash
note it, then send             3405 lines sent, 3224 stored
send, then note it             3405 lines sent, 3593 stored
send with a tag, then note it  3405 lines sent, 3405 stored
```

## What you'll learn

- Why "note it, then send" loses and "send, then note it" doubles
- Naming a batch, so that the engine itself refuses it the second time
- What the engine says when something went wrong, and how easy it is not to hear it
- What `dcount` really does
- Extents: how the engine stores what you send

## Step 1: three sensors

You need Python 3.11 or newer and a place where KQL runs, as in [level 1](/tracks/kql-full-scale/f1-1-six-logs). The project is a new one, and doesn't need the files of level 1. Use an empty database for it. If you have the emulator in a container called `kusto`, `docker rm -f kusto` and a fresh `docker run` give you one.

Make a folder `emberflume`, and copy the files from the end of this lesson into it. Then:

```text
$ python make_spool.py
558 batches with 9394 lines, about 9099 events
$ ls spool | head -4
0001-ferry-140000.jsonl
0002-north-140000.jsonl
0003-south-140000.jsonl
0004-ferry-140030.jsonl
```

The program invents four days of events and puts them into `spool/`, one file for each batch: a number, the name of the sensor, and the day and time when it arrived. There are 295 more lines than events, because sensors send some events twice, and a few lines are broken. `truth.json` says what really happened. Your queries never look at it. The tests do.

**north** and **south** are offices. **ferry** is a ship. On two of the four days it has no network for seven hours, and sends everything when it's back. Keep that ship in mind. It will make trouble in F2.4.

## Step 2: the table

```kql
// Every line as it came, with the batch that brought it and its place in there.
.create-merge table Raw (Batch: string, No: int, Line: string)

// The engine notes when each row came in. We'll need that from F2.4 on.
.alter table Raw policy ingestiontime true
```

As in level 1, the line stays as it came. The number of the line and the name of the batch are its address. `ingestiontime` makes the engine remember for each row **when it came in**. That's a different time from the one in the event, and in this level the difference is everything.

## Step 3: a name for every batch

```python
def send(name: str, lines: list[str]) -> None:
    """One batch goes into Raw completely or not at all, and never twice."""
    rows = [json.dumps({"Batch": name, "No": number, "Line": line}) for number, line in enumerate(lines, 1)]
    tag = f"""tags='["ingest-by:{name}"]', ingestIfNotExists='["{name}"]'"""
    answer = kusto(f".ingest inline into table Raw with (format='json', {tag}) <|\n" + "\n".join(rows))
    if answer[0]["HasErrors"]:
        raise FlumeError(f"{name} was refused")
```

Each piece of data in the engine can have tags. A tag that begins with `ingest-by:` names what came in. With `ingestIfNotExists` you say: if you've already got something with this name, do nothing. The check and the storing are one step, inside of the engine. No other program can get in between.

So the pump may send as often as it likes. It needs no memory of its own. That it moves a finished file to `done/` only saves work:

```python
def pump() -> int:
    """Send what's there, in order. Whoever stops this program at any moment does no harm."""
    (HERE / "done").mkdir(exist_ok=True)
    count = 0
    for path in sorted((HERE / "spool").glob("*.jsonl")):
        send(path.stem, path.read_text(encoding="utf-8").splitlines())
        finish(path)
        count += 1
    return count


def finish(path: Path) -> None:
    path.replace(HERE / "done" / path.name)
```

> [!NOTE]
> The name must be the same every time, and stand for the same lines. A name with the current time in it is a new name on each try, and protects you from nothing.

## Break it: the power goes

There are two things to do for each batch: send it, and note that it's done. Without tags, you have to choose an order.

- **Note it, then send.** If the power goes in between, the batch is noted and was never sent. Lines are lost.
- **Send, then note it.** If the power goes in between, the batch is there, and nobody knows. It's sent again.

There's no third order. That's what the first two lines at the top show. The third way sends first, and lets the engine sort out what's double. `lab/crash.py` plays this with a power cut that comes from a seed, so you'll see the same numbers:

```python
steps = [lambda n=name: done.add(n), lambda n=name, x=lines: send(n, x)]
for step in steps if note_first else reversed(steps):
    step()
    if rng.random() < 0.05:
        raise PowerCut
```

`PowerCut` isn't an ordinary `Exception`. If it were one, a well-meant `except Exception` somewhere in the pump would catch it, and the test would be about a power cut that says goodbye politely.

## Step 4: did it work?

```text
$ python flume.py pump
558 batches sent
$ python flume.py pump
0 batches sent
$ python flume.py ask ask/arrived.kql
Sensor  Batches  Lines  LinesPerBatch
------  -------  -----  -------------
ferry       170   1905           11.2
north       195   3782           19.4
south       193   3707           19.2
```

Now look at this line in `send` once more:

```python
if answer[0]["HasErrors"]:
```

When the engine can't store a batch, it answers with status 200 and a row in which `HasErrors` is true. For your program, that's a success like any other, unless it reads the answer. In F2.2 you'll see how whole days can be lost this way.

## Break it: a test that estimates

The first version of the test for this lesson counted with `dcount`, as everybody does. While the project was being written, there were 1,107 batches, and the test said 1,104. Nothing was missing. Here's the same with the place of each line, which can't be there twice:

```kql
Raw
| extend Place = strcat(Batch, "#", No)
| summarize Estimated = dcount(Place), Counted = count_distinct(Place)
```

```text
$ python flume.py ask break/estimate.kql
Estimated  Counted
---------  -------
     9404     9394
```

`dcount` **estimates**. It needs very little memory for that, and usually it's off by a percent or two. In a chart, that's a good deal. In a test for "exactly once", it's the wrong tool, and in a rule with a sharp limit it can be, too. `count_distinct` really counts, and it's limited to 100 million different values.

> [!TIP]
> When do you take which? If a person looks at the number, `dcount`. If a program decides something with it, `count_distinct`, as long as there aren't too many.

```text
$ python flume.py test
2 tests, 0 failed
```

## Step 5: how it lies in there

```text
$ python flume.py ask ask/pieces.kql
Extents  Rows  RowsPerExtent
-------  ----  -------------
    558  9394           16.8
```

The engine stores data in pieces, called **extents**, and each command that brings data makes at least one. An extent is never changed afterwards. It's compressed, column by column, and has a small index and the smallest and largest value of its columns. In F2.2 you'll use that.

Pieces this small are bad. The engine has to look into each one. A real cluster puts small ones together in the background, and the emulator doesn't. Still, send as much at once as you can: Microsoft's own way of taking in data waits for up to five minutes, or until there's a gigabyte.

## Practice

**1.** You want bigger pieces, so the pump sends 20 files with one command and gives it 20 tags. What happens if the power goes, and there are 21 files when it's back?

:::answer
The new portion has the first 20 files and one more. The engine sees tags that it already has, and refuses the **whole** portion. The 21st file is never stored, and the pump thinks that all is well. A portion needs a name that belongs to the portion. For example, note first in a file which batches belong to portion 7, and only then send it as `portion-7`. After a power cut, portion 7 is still the same 20 files.
:::

**2.** A sensor sends a corrected batch under the same name. What does emberflume do?

:::solution
Nothing: it has something with that name. And that's right, because it can't know which version is the good one. If corrections are normal for you, make them visible, and let the sensor name them: `0100-south-142330-v2`. Then both are in `Raw`, and a query decides that only the highest version counts:

```kql
Raw
| extend Base = replace_regex(Batch, @"-v\d+$", ""), Version = coalesce(toint(extract(@"-v(\d+)$", 1, Batch)), 1)
| as All
| join kind=inner (All | summarize Version = max(Version) by Base) on Base, Version
```
:::

**3.** How long does the engine remember the tags?

:::answer
As long as the data is there. A tag belongs to an extent. When old data is deleted after a month, its tags go too, and a batch from back then would be taken in again. So the time you keep data has to be longer than the time after which a sensor may still send something old.
:::

## The files

:::solution make_spool.py
```python
"""Write four days of network events as batches, the way three sensors send them: late, twice, and sometimes broken.

    python make_spool.py          # writes spool/0001-....jsonl and truth.json

Two small files say what really happened. Only the tests may look at them.
"""

import json
import random
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime(2026, 12, 14, tzinfo=timezone.utc)
SENSORS = {"north": 2, "south": 5, "ferry": 30}  # minutes until an event usually arrives
rng = random.Random(1412)


def between(low: int, high: int) -> int:
    return low + int(rng.random() * (high - low + 1))


def pick(things):
    return things[int(rng.random() * len(things))]


def events() -> list[dict]:
    """What really happened, one event at a time."""
    found = []

    def add(sensor, at, src, dst, port, action, sent):
        found.append({"id": f"{sensor[0]}{len(found):05}", "at": at, "sensor": sensor, "src": src, "dst": dst,
                      "port": port, "action": action, "sent": sent})

    for _ in range(9_000):  # an ordinary life
        at = START + timedelta(seconds=between(0, 4 * 86_400 - 1))
        sensor = pick(["north", "north", "south", "south", "ferry"])
        net = {"north": "10.1.0", "south": "10.2.0", "ferry": "10.3.0"}[sensor]
        if rng.random() < 0.04:
            add(sensor, at, f"{net}.{between(10, 40)}", f"192.0.2.{between(5, 9)}", 22, "deny", 0)
        else:
            add(sensor, at, f"{net}.{between(10, 40)}", f"203.0.113.{between(1, 90)}", pick([443, 443, 80, 53]), "allow", between(200, 90_000))
    for day, hour, sensor, src, count, seconds in (  # somebody tries doors: many denials within a few minutes
        (0, 9.97, "north", "10.1.0.23", 24, 20),
        (1, 14.5, "south", "10.2.0.31", 15, 35),
        (2, 3.2, "ferry", "10.3.0.12", 18, 25),
        (2, 23.95, "north", "10.1.0.37", 30, 20),
        (3, 11.1, "ferry", "10.3.0.29", 12, 40),
    ):
        at = START + timedelta(days=day, hours=hour)
        for n in range(count):
            add(sensor, at + timedelta(seconds=n * seconds), src, f"192.0.2.{10 + n}", 22, "deny", 0)
    return sorted(found, key=lambda e: e["at"])


def arrival(event: dict) -> datetime:
    """The ferry has no network at sea. Twice in these days it's gone for seven hours, and then sends everything."""
    late = SENSORS[event["sensor"]] * (0.5 + rng.random())
    back = event["at"] + timedelta(minutes=late)
    if event["sensor"] == "ferry":
        for day in (0, 2):
            away, home = START + timedelta(days=day, hours=1), START + timedelta(days=day, hours=8)
            if away <= event["at"] < home:
                back = home + timedelta(minutes=between(0, 9))
    return back


def line(event: dict) -> str:
    row = dict(event, at=event["at"].strftime("%Y-%m-%dT%H:%M:%SZ"))
    if row["sensor"] == "south":
        row["port"] = str(row["port"])  # one sensor writes numbers as text
    return json.dumps(row, separators=(",", ":"))


def main() -> None:
    real = events()
    boxes: dict[tuple, list[str]] = {}
    for event in real:
        came = arrival(event)
        slot = came.replace(minute=came.minute // 30 * 30, second=0, microsecond=0)
        boxes.setdefault((slot, event["sensor"]), []).append(line(event))
        if rng.random() < 0.03:  # the sensor wasn't sure that it had arrived, and sends it again
            again = slot + timedelta(minutes=30 * between(1, 5))
            boxes.setdefault((again, event["sensor"]), []).append(line(event))
    for slot, sensor in sorted(boxes)[40::97]:  # lines that got broken on the way
        boxes[slot, sensor].insert(1, boxes[slot, sensor][0][: between(10, 60)])
        boxes[slot, sensor].append('{"id":"?","at":"soon","sensor":"' + sensor + '"}')
    shutil.rmtree("spool", ignore_errors=True)
    Path("spool").mkdir()
    for number, key in enumerate(sorted(boxes), 1):
        slot, sensor = key
        Path(f"spool/{number:04}-{sensor}-{slot:%d%H%M}.jsonl").write_text("\n".join(boxes[key]) + "\n", encoding="utf-8", newline="\n")
    truth = {
        "events": len(real), "sent": sum(e["sent"] for e in real), "lines": sum(map(len, boxes.values())),
        "batches": len(boxes), "scans": [["10.1.0.23", 24], ["10.2.0.31", 15], ["10.3.0.12", 18], ["10.1.0.37", 30], ["10.3.0.29", 12]],
    }
    Path("truth.json").write_text(json.dumps(truth, indent=1) + "\n", encoding="utf-8")
    print(f"{truth['batches']} batches with {truth['lines']} lines, about {truth['events']} events")


if __name__ == "__main__":
    main()
```
:::

:::solution flume.py
```python
"""emberflume: a log database that never stops.

    python flume.py deploy              create or update everything in the cluster
    python flume.py pump                send every batch in spool/, and move it to done/
    python flume.py ask FILE.kql        run a query and print the answer (- reads it from the keyboard)
    python flume.py test                run every test in tests/

It talks to the Kusto emulator on this computer. For a real cluster, set FLUME_CLUSTER and FLUME_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CLUSTER = os.environ.get("FLUME_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("FLUME_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class FlumeError(Exception):
    """Something the person at the keyboard can do something about."""


def token() -> dict:
    """The emulator asks for nothing. A cluster wants a token, and the Azure CLI has one."""
    if CLUSTER.startswith("http://"):
        return {}
    if not hasattr(token, "kept"):
        command = ["az", "account", "get-access-token", "--resource", CLUSTER, "--query", "accessToken", "-o", "tsv"]
        try:
            done = subprocess.run(command, capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError) as err:
            raise FlumeError("no token for the cluster: install the Azure CLI and run `az login`") from err
        token.kept = {"Authorization": "Bearer " + done.stdout.strip()}
    return token.kept


def kusto(text: str) -> list[dict]:
    """Send a query, or a command (which begins with a dot). Returns the rows."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    body = json.dumps({"db": DATABASE, "csl": text}).encode()
    head = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"} | token()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300) as answer:
            first = json.load(answer)["Tables"][0]
    except urllib.error.HTTPError as err:
        raise FlumeError(reason(err.read().decode())) from None
    except OSError as err:
        raise FlumeError(f"no answer from {CLUSTER}: {err}") from None
    names = [column["ColumnName"] for column in first["Columns"]]
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise FlumeError(reason(json.dumps(row)))
    kusto.names = names
    return [dict(zip(names, row)) for row in first["Rows"]]


def reason(text: str) -> str:
    """The useful sentence in a long error."""
    try:
        error = json.loads(text).get("error", {})
        return error.get("@message") or error.get("message") or text[:500]
    except (ValueError, AttributeError):
        return text[:500]


def deploy() -> None:
    """Every .kql file in name order. A file can have several commands, with an empty line between them."""
    for folder in ("tables", "functions"):
        for path in sorted((HERE / folder).glob("*.kql")):
            text = re.sub(r"^//.*\n", "", path.read_text(encoding="utf-8"), flags=re.M)
            for command in re.split(r"\n\n(?=\.)", text.strip()):
                try:
                    kusto(command)
                except FlumeError as err:
                    raise FlumeError(f"{folder}/{path.name}: {err}") from None
    print("deployed")


def send(name: str, lines: list[str]) -> None:
    """One batch goes into Raw completely or not at all, and never twice."""
    rows = [json.dumps({"Batch": name, "No": number, "Line": line}) for number, line in enumerate(lines, 1)]
    tag = f"""tags='["ingest-by:{name}"]', ingestIfNotExists='["{name}"]'"""
    answer = kusto(f".ingest inline into table Raw with (format='json', {tag}) <|\n" + "\n".join(rows))
    if answer[0]["HasErrors"]:
        raise FlumeError(f"{name} was refused")


def pump() -> int:
    """Send what's there, in order. Whoever stops this program at any moment does no harm."""
    (HERE / "done").mkdir(exist_ok=True)
    count = 0
    for path in sorted((HERE / "spool").glob("*.jsonl")):
        send(path.stem, path.read_text(encoding="utf-8").splitlines())
        finish(path)
        count += 1
    return count


def finish(path: Path) -> None:
    path.replace(HERE / "done" / path.name)


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    text = str(value)
    if re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:.]+Z", text):  # a time: to the second is enough for people
        return text[:19].replace("T", " ")
    return text


def table(rows: list[dict]) -> str:
    names = kusto.names
    grid = [names, *([cell(row[name]) for name in names] for row in rows)]
    wide = [max(len(line[n]) for line in grid) for n in range(len(names))]
    number = [bool(rows) and all(isinstance(row[name], (int, float)) for row in rows) for name in names]
    text = [
        "  ".join(v.rjust(w) if right else v.ljust(w) for v, w, right in zip(line, wide, number)).rstrip() for line in grid
    ]
    return "\n".join([text[0], "  ".join("-" * w for w in wide), *text[1:]])


def ask(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    print(table(kusto(text)))


def tests() -> list[tuple[str, str]]:
    """Every test: its name, and a query that returns what's wrong. No rows means that it passed."""
    truth = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
    found = []
    for path in sorted((HERE / "tests").glob("*.kql")):
        for part in re.split(r"^// test: ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
            name, query = part.split("\n", 1)
            query = re.sub(r"TRUTH\.(\w+)", lambda m: json.dumps(truth[m[1]]), query)
            found.append((f"{path.stem}: {name.strip()}", query.strip()))
    return found


def test() -> None:
    bad = 0
    for name, query in tests():
        try:
            rows = kusto(query)
            trouble = table(rows[:5]) if rows else ""
        except FlumeError as err:
            trouble = str(err)
        if trouble:
            bad += 1
            print(f"FAIL {name}\n" + re.sub("^", "     ", trouble, flags=re.M))
    print(f"{len(tests())} tests, {bad} failed")
    if bad:
        raise SystemExit(1)


def main(command: str = "", *rest: str) -> None:
    match command, rest:
        case "deploy", []:
            deploy()
        case "pump", []:
            print(f"{pump()} batches sent")
        case "ask", [path]:
            ask(path)
        case "test", []:
            test()
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (FlumeError, OSError) as err:
        raise SystemExit(f"flume: {err}") from None
```
:::

:::solution tables/01-raw.kql
```kql
// Every line as it came, with the batch that brought it and its place in there.
.create-merge table Raw (Batch: string, No: int, Line: string)

// The engine notes when each row came in. We'll need that from F2.4 on.
.alter table Raw policy ingestiontime true
```
:::

:::solution ask/arrived.kql
```kql
Raw
| extend Sensor = tostring(split(Batch, "-")[1])
| summarize Batches = count_distinct(Batch), Lines = count(), LinesPerBatch = round(count() * 1.0 / count_distinct(Batch), 1) by Sensor
| order by Sensor asc
```
:::

:::solution ask/pieces.kql
```kql
.show table Raw extents
| summarize Extents = count(), Rows = sum(RowCount), RowsPerExtent = round(sum(RowCount) * 1.0 / count(), 1)
```
:::

:::solution break/estimate.kql
```kql
Raw
| extend Place = strcat(Batch, "#", No)
| summarize Estimated = dcount(Place), Counted = count_distinct(Place)
```
:::

:::solution lab/crash.py
```python
"""Stop the pump at the worst moment, again and again: a batch has arrived, but nobody has noted it yet.

    python -m lab.crash          # empties the table Raw!
"""

import json
import random

import flume

BATCHES = 200


class PowerCut(BaseException):
    """Not an Exception, so that no `except` in the pump can catch it. A power cut asks nobody."""


def without_a_tag(name, lines):
    rows = "\n".join(json.dumps({"Batch": name, "No": n, "Line": line}) for n, line in enumerate(lines, 1))
    flume.kusto(f".ingest inline into table Raw with (format='json') <|\n{rows}")


def storm(send, note_first: bool) -> tuple[int, int]:
    """Pump the first batches with a power cut in every tenth of them. Returns lines sent and lines stored."""
    rng = random.Random(5)
    batches = {p.stem: p.read_text(encoding="utf-8").splitlines() for p in sorted((flume.HERE / "spool").glob("*"))[:BATCHES]}
    done = set()
    flume.kusto(".drop table Raw ifexists")
    flume.deploy()
    while len(done) < len(batches):
        try:
            for name, lines in batches.items():
                if name in done:
                    continue
                steps = [lambda n=name: done.add(n), lambda n=name, x=lines: send(n, x)]
                for step in steps if note_first else reversed(steps):
                    step()
                    if rng.random() < 0.05:
                        raise PowerCut
        except PowerCut:
            pass  # the machine starts again, and so does the pump
    return sum(map(len, batches.values())), flume.kusto("Raw | count")[0]["Count"]


if __name__ == "__main__":
    flume.print = lambda *_: None
    for title, send, first in (
        ("note it, then send", without_a_tag, True),
        ("send, then note it", without_a_tag, False),
        ("send with a tag, then note it", flume.send, False),
    ):
        sent, stored = storm(send, first)
        print(f"{title:30} {sent} lines sent, {stored} stored")
```
:::

:::solution tests/raw.kql
```kql
// test: every line of every batch is there, once
Raw
| summarize Lines = count(), Batches = count_distinct(Batch)
| where Lines != TRUTH.lines or Batches != TRUTH.batches

// test: no line of a batch is there twice, and none is missing in the middle
Raw
| summarize Lines = count(), Different = count_distinct(No), Last = max(No) by Batch
| where Lines != Different or Lines != Last
```
:::

:::solution .gitignore
```text
spool/
done/
truth.json
__pycache__/
```
:::

## Self-check

> [!CHECK]
> - What goes wrong in each of the two orders without tags?
> - Which name is no good for a batch?
> - What does a failed command look like to a program that doesn't read the answer?
> - When is `dcount` the wrong choice?

## Checkpoint

Every line is there, once. But they're still lines, and each question would have to take all of them apart again. In F2.2 they're cleaned while they come in.
