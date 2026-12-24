---
title: "F2.5: A bad day"
group: "Level 2: Running (emberflume)"
summary: Repair a reader while data flows and bring back what it had rejected, ask the flume how it feels, tell a problem that passes from one that doesn't, and then survive a day on which everything goes wrong.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

A bad day, from a seed. The power fails, the engine is killed twice, and a colleague deploys a function that refuses everything:

```text
$ python -m lab.storm
seed 7: 24 power cuts, 2 restarts, 3 not now, 1 refused
    9099 events, 5 alerts: all as it should be
```

In the end, every event is there once, the sum of all bytes is right to the last one, and there are five alerts for five attacks.

## What you'll learn

- Repairing a reader, and reading again what it had rejected
- A health check that says nothing as long as all is well
- Two kinds of errors: "not now" and "no"
- How long to keep what
- Testing the whole thing, and not only its parts

## Step 1: how do you feel?

A flume that has stopped is quiet. So is one that has nothing to do. You can't tell them apart from outside, and it has to say so itself:

```kql
(print Check = "lines lost between Raw and the tables", Detail = strcat(raw, " lines, ", kept, " kept")
    | where raw != kept),
(Events
    | summarize Last = max(At) by Sensor
    | where Last < moment - 9h
    | project Check = "a sensor is silent", Detail = strcat(Sensor, " since ", format_datetime(Last, "yyyy-MM-dd HH:mm"))),
```

`Health()` is built like the tests: it returns what's **wrong**. Four questions are enough to begin with:

- Are there lines that are neither events nor rejected?
- Has a sensor been silent for longer than it ever should be? For the ship that's nine hours.
- Is there a batch that hardly anybody can read?
- Was a run of the rules planned, but never finished?

```text
$ python flume.py health 2026-12-17T23:59
all is well
```

It gets a time here, because our four days are in the past. Without one, it takes the present.

> [!PITFALL]
> Somebody has to ask. If the machine on which `health` runs is dead, there are no complaints either. So let another machine expect a sign of life, every ten minutes, and raise the alarm when it **doesn't** come.

## Step 2: the ship gets new software

Overnight, the ferry's sensor was updated. It now writes `drop` where it used to write `deny`. And somebody tries doors on board:

```text
$ python -m lab.firmware
14 lines from the ferry
$ python flume.py rules
run not needed
$ python flume.py health 2026-12-18T01:30
Check                         Detail
----------------------------  ---------------------------------
a batch that nobody can read  9001-ferry-180100: 14 of 14 lines
```

There's no alarm, because there are no events. All 14 lines have an "unknown action". But the health check has noticed, and nothing is lost.

The repair is one line in `Read()`, in `functions/10-clean.kql`:

```kql
              Action = iff(Event.action == "drop", "deny", tostring(Event.action)), Sent = tolong(Event.sent), Batch, No, Line
```

From now on, the ship is understood. And the 14 lines from before?

```python
def again() -> int:
    """What can be read now moves from Rejected to Events. Stopping between the two commands does no harm."""
    readable = """
        let Raw = Rejected | project Batch, No, Line;
        ToEvents()"""
    before = kusto("Events | count")[0]["Count"]
    kusto(f".append Events <| {readable} | join kind=leftanti Events on Batch, No")
    kusto(""".delete table Rejected records <| Rejected
        | where strcat(Batch, "#", No) in (Events | project strcat(Batch, "#", No))""")
    return kusto("Events | count")[0]["Count"] - before
```

It's the trick from F2.2, for the third time. `let Raw = Rejected` puts the rejected lines in the place of the table, and `ToEvents()` reads them with the repaired function. No second reader that would have to be kept the same.

```text
$ python flume.py deploy
deployed
$ python flume.py again
14 lines could be read now
$ python flume.py rules
run 15
$ echo 'Alerts | where Source == "10.3.0.21" | project Source, First, Last, Count, Run' | python flume.py ask -
Source     First                Last                 Count  Run
---------  -------------------  -------------------  -----  ---
10.3.0.21  2026-12-18 01:05:00  2026-12-18 01:11:30     14   15
$ python flume.py health 2026-12-18T01:30
all is well
```

Read this once more, slowly. Nobody told the rules that something old was coming. The events came in now, so they lie after the bookmark, and the next run judged them by the time that's written in them. A rule over the last half hour would never have seen them. **What works for late events also works for repaired ones.**

## Step 3: "not now" and "no"

`watch` is the program that runs day and night:

```python
def watch() -> None:
    """The day job. When something doesn't work, wait longer each time, and never give up."""
    wait = 1
    while True:
        try:
            if count := pump():
                print(f"{time.strftime('%H:%M:%S')}  {count} batches, run {rules() or 'not needed'}", flush=True)
            wait = 1
        except FlumeError as err:
            print(f"{time.strftime('%H:%M:%S')}  {err}. Next try in {wait} s", flush=True)
            wait = min(wait * 2, 300)
        time.sleep(wait)
```

When something fails, there are two kinds of reasons. The engine is just starting, or the network is gone: that passes, and the same command works in a minute. Or the engine says no, because a function doesn't fit its table: that doesn't pass, however often you ask.

`watch` tries again in both cases, and waits longer each time. In the second case that isn't clever, but it's harmless. The batches stay in `spool/`, and when somebody has repaired the function, it goes on by itself. What it must never do is skip a batch and take the next one.

In the first version of this project, the storm found a mistake here. While the engine was starting again, it did answer, with "cannot be executed temporarily", and the program took that for a "no". Now there's a class for it:

```python
class NotNow(FlumeError):
    """The engine is away or still starting. The same command may work in a moment."""
```

## Step 4: how long?

```kql
// Lines are kept for a month, events for a year. Counted from the day they came in.
.alter-merge table Raw policy retention softdelete = 30d recoverability = disabled

.alter-merge table Events policy retention softdelete = 365d recoverability = disabled

// The last week is kept on fast disks. What's older is still there, but slower to ask.
.alter table Events policy caching hot = 7d
```

You keep lines for as long as you may still have to repair a reader. You keep events for as long as somebody may ask. A month and a year are a good beginning, but there are rules for that: for some data a law says how long you have to keep it, and for data about people a law often says when it has to go. Ask before you choose.

Remember F2.1 as well: with the lines go their tags. So the month has to be longer than any sensor's memory.

> [!NOTE]
> The emulator accepts these commands and doesn't follow them. On a cluster, the data really goes.

## Step 5: the storm

Each part has been tested. Does the whole hold? `lab/storm.py` sends the four days, and rolls dice from a seed:

- Before and after each command that changes something, the power can fail.
- Twice, the engine is killed with `docker restart -t 0`. No goodbye, no tidying up.
- Once, a colleague deploys `ToEvents()` with a column too few. Somebody notices when the first batch is refused, and puts the files back.

In the end it compares with `truth.json`: the number of events, the sum of the bytes, and the list of attacks. If it isn't right, you have the seed, and can play the same day again until you understand it.

> [!NOTE]
> Give the storm the name of your container with `FLUME_BOX` if it isn't called `kusto`. On the free cluster, you can't kill the engine. Set `FLUME_BOX=` to nothing, and the rest works.

```text
$ python -m lab.storm 1 2
seed 1: 12 power cuts, 2 restarts, 4 not now, 1 refused
    9099 events, 5 alerts: all as it should be
seed 2: 20 power cuts, 2 restarts, 4 not now, 1 refused
    9099 events, 5 alerts: all as it should be
$ python flume.py test
15 tests, 0 failed
```

What did it **not** show? The disk never got full, and never lost anything. Only one pump was running. Two sensors never used the same number for different events. Write such a list next to every test of this kind. It's the list of what you still have to worry about.

## Practice

**1.** `again()` first adds to `Events` and then deletes from `Rejected`. Why in this order, and what does `leftanti` do?

:::answer
If the power goes in between, the lines are in both tables. That's no loss, and the next call repairs it: `leftanti` leaves out the lines that `Events` already has, and then the delete takes them out of `Rejected`. The other way round, a power cut would leave them in neither. `Raw` would still have them, but nobody would look there.
:::

**2.** During the repair, `health` says "lines lost between Raw and the tables" for a moment, with more kept than there are lines. Is that a mistake?

:::answer
It's the moment between the two commands: the lines are in both tables. If it's gone a minute later, all is well. A health check that wakes people should therefore ask twice, a few minutes apart, and only report what's still wrong the second time. If you wake somebody for something that's gone when they look, they'll soon stop looking.
:::

**3.** You want to change the type of `Port` in `Events` from `int` to `long`. The flume mustn't stop. How?

:::solution
A type can't be changed without losing what's in the column. So build a second table next to it, and swap:

```kql
.create table EventsNew (Id: string, At: datetime, Sensor: string, Source: string, Target: string, Port: long, Action: string, Sent: long, Batch: string, No: int)
```

1. Give `EventsNew` an update policy with a new function. From now on, both tables are filled.
2. Fill in the old events: `.append EventsNew <| Events | join kind=leftanti EventsNew on Batch, No | extend Port = tolong(Port)`. Do it day by day if there are many.
3. Compare the two: number of rows, sum of bytes.
4. `.rename tables EventsOld = Events, Events = EventsNew` swaps both names in one step.

What you forget the first time: views, policies and bookmarks belong to the old table. The views have to be built anew, and since every row has come in again, the rules will judge it all again. Plan a run by hand for it, as in F2.4.
:::

## The files

One of them is `functions/60-keep.kql`, and `functions/10-clean.kql` isn't in the list. Its repair in step 2 is yours to type.

:::solution flume.py
```python
"""emberflume: a log database that never stops.

    python flume.py deploy              create or update everything in the cluster
    python flume.py pump                send every batch in spool/, and move it to done/
    python flume.py rules               let every rule judge what came in since its last run
    python flume.py watch               pump and judge, again and again, until Ctrl+C
    python flume.py again               read the rejected lines once more, after a repair
    python flume.py health [TIME]       what's wrong right now?
    python flume.py ask FILE.kql        run a query and print the answer (- reads it from the keyboard)
    python flume.py cost FILE.kql       how many rows a query reads
    python flume.py test                run every test in tests/

It talks to the Kusto emulator on this computer. For a real cluster, set FLUME_CLUSTER and FLUME_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CLUSTER = os.environ.get("FLUME_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("FLUME_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class FlumeError(Exception):
    """Something the person at the keyboard can do something about."""


class NotNow(FlumeError):
    """The engine is away or still starting. The same command may work in a moment."""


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
    first = post(text)[0]
    kusto.names = [column["ColumnName"] for column in first["Columns"]]
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise FlumeError(reason(json.dumps(row)))
    return [dict(zip(kusto.names, row)) for row in first["Rows"]]


def post(text: str) -> list[dict]:
    """The whole answer, with everything that the engine says about it."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    body = json.dumps({"db": DATABASE, "csl": text}).encode()
    head = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"} | token()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300) as answer:
            return json.load(answer)["Tables"]
    except urllib.error.HTTPError as err:
        text = err.read().decode()
        raise (NotNow if err.code >= 500 or "temporarily" in text else FlumeError)(reason(text)) from None
    except OSError as err:
        raise NotNow(f"no answer from {CLUSTER}: {err}") from None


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
                    raise type(err)(f"{folder}/{path.name}: {err}") from None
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


def rules() -> int:
    """One run of all rules. Whoever stops this between two lines does no harm: the next call finishes the same run."""
    last = kusto("Runs | order by Run desc, Step asc | take 1")  # "done" comes before "planned"
    if last and last[0]["Step"] == "planned":
        run, after, until = last[0]["Run"], last[0]["After"], last[0]["Until"]
    else:
        run, after = (last[0]["Run"] + 1, last[0]["Until"]) if last else (1, "")
        until = kusto("print Until = cursor_current()")[0]["Until"]
        if not kusto(f"Events | where cursor_after('{after}') and cursor_before_or_at('{until}') | take 1"):
            return 0
        note(run, "planned", after, until)
    for rule in kusto(".show functions | where Name startswith 'Rule_' | project Name | order by Name asc"):
        name = rule["Name"]
        once = f"run-{run}-{name}"
        kusto(
            f""".append Alerts with (tags='["ingest-by:{once}"]', ingestIfNotExists='["{once}"]') <|
            {name}('{after}', '{until}')
            | project Run = tolong({run}), Rule = '{name.removeprefix("Rule_")}', Source, First, Last, Count, Proof"""
        )
    note(run, "done", after, until)
    return run


def note(run: int, step: str, after: str, until: str) -> None:
    kusto(f".append Runs <| print Run = tolong({run}), Step = '{step}', After = '{after}', Until = '{until}'")


def watch() -> None:
    """The day job. When something doesn't work, wait longer each time, and never give up."""
    wait = 1
    while True:
        try:
            if count := pump():
                print(f"{time.strftime('%H:%M:%S')}  {count} batches, run {rules() or 'not needed'}", flush=True)
            wait = 1
        except FlumeError as err:
            print(f"{time.strftime('%H:%M:%S')}  {err}. Next try in {wait} s", flush=True)
            wait = min(wait * 2, 300)
        time.sleep(wait)


def again() -> int:
    """What can be read now moves from Rejected to Events. Stopping between the two commands does no harm."""
    readable = """
        let Raw = Rejected | project Batch, No, Line;
        ToEvents()"""
    before = kusto("Events | count")[0]["Count"]
    kusto(f".append Events <| {readable} | join kind=leftanti Events on Batch, No")
    kusto(""".delete table Rejected records <| Rejected
        | where strcat(Batch, "#", No) in (Events | project strcat(Batch, "#", No))""")
    return kusto("Events | count")[0]["Count"] - before


def health(moment: str = "") -> None:
    rows = kusto(f"Health({f'datetime({moment})' if moment else ''})")
    print(table(rows) if rows else "all is well")
    if rows:
        raise SystemExit(1)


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


def cost(path: str) -> None:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    told = re.search(r'"input_dataset_statistics":(\{.*?\}),"dataset_statistics"', json.dumps(post(text)).replace("\\", "").replace(" ", ""))
    read = json.loads(told[1])
    print(f"{read['rows']['scanned']} rows read, in {read['extents']['scanned']} of {read['extents']['total']} extents")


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
        case "rules", []:
            print(f"run {rules() or 'not needed'}")
        case "watch", []:
            watch()
        case "again", []:
            print(f"{again()} lines could be read now")
        case "health", [] | [_]:
            health(*rest)
        case "ask", [path]:
            ask(path)
        case "cost", [path]:
            cost(path)
        case "test", []:
            test()
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (FlumeError, OSError) as err:
        raise SystemExit(f"flume: {err}") from None
    except KeyboardInterrupt:
        print("stopped")
```
:::

:::solution tables/02-rules.kql
```kql
// A run is planned first, then done. Both tables only ever grow.
.create-merge table Runs (Run: long, Step: string, After: string, Until: string)

.alter table Runs policy ingestiontime true

.create-merge table Alerts (Run: long, Rule: string, Source: string, First: datetime, Last: datetime, Count: long, Proof: dynamic)
```
:::

:::solution functions/50-health.kql
```kql
.create-or-alter function with (docstring = "What's wrong with the flume right now. No rows means that it's well")
Health(at: datetime = datetime(null)) {
    let moment = coalesce(at, now());
    let raw = toscalar(Raw | count);
    let kept = toscalar(Events | count) + toscalar(Rejected | count);
    union
        (print Check = "lines lost between Raw and the tables", Detail = strcat(raw, " lines, ", kept, " kept")
            | where raw != kept),
        (Events
            | summarize Last = max(At) by Sensor
            | where Last < moment - 9h
            | project Check = "a sensor is silent", Detail = strcat(Sensor, " since ", format_datetime(Last, "yyyy-MM-dd HH:mm"))),
        (Rejected
            | join kind=inner (Raw | summarize Lines = count() by Batch) on Batch
            | summarize Bad = count(), Lines = take_any(Lines) by Batch
            | where Bad > 5 and Bad * 10 > Lines
            | project Check = "a batch that nobody can read", Detail = strcat(Batch, ": ", Bad, " of ", Lines, " lines")),
        (Runs
            | summarize Steps = count(), Planned = min(ingestion_time()) by Run
            | where Steps == 1 and Planned < now() - 1h
            | project Check = "a run of the rules never ended", Detail = strcat("run ", Run))
}
```
:::

:::solution functions/60-keep.kql
```kql
// Lines are kept for a month, events for a year. Counted from the day they came in.
.alter-merge table Raw policy retention softdelete = 30d recoverability = disabled

.alter-merge table Events policy retention softdelete = 365d recoverability = disabled

// The last week is kept on fast disks. What's older is still there, but slower to ask.
.alter table Events policy caching hot = 7d
```
:::

:::solution lab/firmware.py
```python
"""The ferry gets new software overnight. It now writes "drop" where it used to write "deny". And somebody tries doors.

    python -m lab.firmware
"""

import json
from datetime import datetime, timedelta

import flume

START = datetime(2026, 12, 18, 1, 5)

if __name__ == "__main__":
    lines = []
    for n in range(14):
        event = {"id": f"f9{n:04}", "at": f"{START + timedelta(seconds=30 * n):%Y-%m-%dT%H:%M:%SZ}", "sensor": "ferry"}
        event |= {"src": "10.3.0.21", "dst": f"192.0.2.{20 + n}", "port": 22, "action": "drop", "sent": 0}
        lines.append(json.dumps(event, separators=(",", ":")))
    flume.send("9001-ferry-180100", lines)
    print(f"{len(lines)} lines from the ferry")
```
:::

:::solution lab/storm.py
```python
"""A bad day, from a seed: power cuts, an engine that restarts, and a colleague who deploys something broken.

    python -m lab.storm [SEED ...]          # empties the database!

FLUME_BOX is the name of the emulator's container. Without Docker, set it to nothing, and the engine stays up.
"""

import json
import os
import random
import subprocess
import sys
import time

import flume

BOX = os.environ.get("FLUME_BOX", "kusto")


class PowerCut(BaseException):
    """Not an Exception, so that no `except` can catch it. A power cut asks nobody."""


def empty() -> None:
    for view in ("Hourly", "EventsOnce"):
        flume.kusto(f".drop materialized-view {view} ifexists")
    for table in ("Raw", "Events", "Rejected", "Runs", "Alerts"):
        flume.kusto(f".drop table {table} ifexists")
    flume.deploy()


def break_the_reader() -> None:
    """A column too few: from now on, no batch is taken in."""
    text = (flume.HERE / "functions" / "10-clean.kql").read_text(encoding="utf-8")
    command = next(part for part in text.split("\n\n") if "\nToEvents()" in part)
    flume.kusto(command.replace("Action, Sent, Batch, No", "Action, Batch, No"))


def storm(seed: int, together: int = 40) -> dict[str, int]:
    empty()
    rng = random.Random(seed)
    batches = [(p.stem, p.read_text(encoding="utf-8").splitlines()) for p in sorted((flume.HERE / "spool").glob("*"))]
    portions = [batches[at : at + together] for at in range(0, len(batches), together)]
    restarts = set(rng.sample(range(len(portions)), 2)) if BOX else set()
    colleague = rng.randrange(len(portions))
    seen = {"power cuts": 0, "restarts": 0, "not now": 0, "refused": 0}
    repaired = True
    real = flume.kusto

    def shaky(text: str):
        if text.startswith(".") and rng.random() < 0.01:
            raise PowerCut
        rows = real(text)
        if text.startswith(".") and rng.random() < 0.01:
            raise PowerCut
        return rows

    for number, portion in enumerate(portions):
        if number in restarts:
            subprocess.run(["docker", "restart", "-t", "0", BOX], check=True, capture_output=True)
            seen["restarts"] += 1
        if number == colleague:
            try:
                break_the_reader()
            except flume.NotNow:
                pass  # the engine is just starting: the colleague gives up
        while True:
            try:
                if not repaired:
                    flume.deploy()  # somebody has looked at it, and puts the files back
                    repaired = True
                flume.kusto = shaky
                for name, lines in portion:
                    flume.send(name, lines)
                flume.rules()
                break
            except PowerCut:
                seen["power cuts"] += 1
            except flume.NotNow:
                seen["not now"] += 1
                time.sleep(1)
            except flume.FlumeError:
                seen["refused"] += 1
                repaired = False
            finally:
                flume.kusto = real
    return seen


if __name__ == "__main__":
    flume.print = lambda *_: None
    for seed in map(int, sys.argv[1:] or ["7"]):
        seen = storm(seed)
        truth = json.loads((flume.HERE / "truth.json").read_text(encoding="utf-8"))
        have = flume.kusto("EventsOnce | summarize Events = count(), Sent = sum(Sent)")[0]
        alerts = [[a["Source"], a["Count"]] for a in flume.kusto("Alerts | order by First asc")]
        right = have == {"Events": truth["events"], "Sent": truth["sent"]} and sorted(alerts) == sorted(truth["scans"])
        what = ", ".join(f"{n} {name}" for name, n in seen.items())
        print(f"seed {seed}: {what}\n    {have['Events']} events, {len(alerts)} alerts: {'all as it should be' if right else 'WRONG'}")
        if not right:
            raise SystemExit(1)
```
:::

:::solution tests/health.kql
```kql
// test: on the evening of the last day, all is well
Health(datetime(2026-12-17 23:59))

// test: two days later, everybody notices the silence
print Silent = toscalar(Health(datetime(2026-12-19 23:59)) | where Check == "a sensor is silent" | count)
| where Silent != 3
```
:::

Delete `break/lookback.kql`, `lab/crash.py`. It has done its job.

## Self-check

> [!CHECK]
> - Why does a repaired line get judged by the rules, without anybody telling them?
> - Which errors pass by themselves, and which don't?
> - What decides how long you keep the lines?
> - What did the storm not show?

## Checkpoint

Level 2 is finished. You have a database that runs: it takes in, cleans, counts and judges, it can be repaired while it runs, and you've seen it come through a day that no real one will match.

The rule that you wrote knows one trick: ten of the same within ten minutes. Attacks have more than one step. In level 3 you build what links them.
