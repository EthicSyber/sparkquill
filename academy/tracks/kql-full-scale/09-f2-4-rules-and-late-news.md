---
title: "F2.4: Rules, and news that comes late"
group: "Level 2: Running (emberflume)"
summary: Judge what has come in, and not what has just happened, so that seven hours without a network hide no attack, and raise each alarm exactly once although the program can stop at any moment.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

Rules that run all day. In the four days, five times somebody goes from door to door and tries SSH. All five are found, and each one is reported once, with 57 power cuts in between:

```text
$ python -m lab.crash
seed 7: 57 power cuts, 9099 events
  10.1.0.23 (24), 10.1.0.37 (30), 10.2.0.31 (15), 10.3.0.12 (18), 10.3.0.29 (12)
$ python flume.py ask ask/alerts.kql
Rule       Source     First                Last                 Count  Run
---------  ---------  -------------------  -------------------  -----  ---
DoorTryer  10.1.0.23  2026-12-14 09:58:12  2026-12-14 10:05:52     24    2
DoorTryer  10.2.0.31  2026-12-15 14:30:00  2026-12-15 14:38:10     15    6
DoorTryer  10.3.0.12  2026-12-16 03:12:00  2026-12-16 03:19:05     18    8
DoorTryer  10.1.0.37  2026-12-16 23:57:00  2026-12-17 00:06:40     30   11
DoorTryer  10.3.0.29  2026-12-17 11:06:00  2026-12-17 11:13:20     12   12
```

The usual kind of rule finds three of them.

## What you'll learn

- Two clocks: when it happened, and when you heard of it
- Cursors: a bookmark that no late event slips past
- Counting ten within ten minutes, with twins and with stragglers
- Planning a run before doing it, so that it can be finished by somebody else
- Not reporting the same attack twice

## Break it: look at the last half hour

This is how most rules are set up, in Sentinel too: every 30 minutes, look at the last 30 minutes. How much of each attack did such a rule get to see in time?

```kql
// The usual rule: every half hour, look at the last half hour. What did it get to see of each attack?
let lookback = 30m;
let seen = Events
    | where Action == "deny" and Port == 22
    | extend Slot = extract(@"(\d{6})$", 1, Batch)
    | extend Arrived = datetime(2026-12-01) + (toint(substring(Slot, 0, 2)) - 1) * 1d
                       + toint(substring(Slot, 2, 2)) * 1h + toint(substring(Slot, 4, 2)) * 1m + 30m
    | summarize Arrived = min(Arrived) by Id, Source, At
    | extend RunAt = bin(At, 30m) + 30m
    | extend InTime = Arrived <= RunAt;
Alerts
| project Source, First, Last, Count
| join kind=inner seen on Source
| where At between (First .. Last)
| summarize InTime = countif(InTime) by Source, First, Count, RunAt
| summarize Best = max(InTime) by Source, First, Count
| extend Alarm = iff(Best >= 10, "yes", "no")
| project Source, First, Count, SeenAtOnce = Best, Alarm
| order by First asc
```

```text
$ python flume.py ask break/lookback.kql
Source     First                Count  SeenAtOnce  Alarm
---------  -------------------  -----  ----------  -----
10.1.0.23  2026-12-14 09:58:12     24          18  yes
10.2.0.31  2026-12-15 14:30:00     15          15  yes
10.3.0.12  2026-12-16 03:12:00     18           0  no
10.1.0.37  2026-12-16 23:57:00     30          21  yes
10.3.0.29  2026-12-17 11:06:00     12           2  no
```

The two attacks on the ship are missing. In the first one, the ship was at sea. At 03:30 the rule looked at the last half hour, found nothing, and was content. The events came at eight, and by then the rule was looking at half past seven. In the second one, there was a network, but the ship's sensor needs half an hour as a rule. Only two of twelve events came in time.

Nobody gets an error. The rule ran, 192 times, without a problem.

"Then look back for eight hours, every half hour!" That finds this ship, and it finds each attack 16 times. And the next ship is away for nine hours.

> [!PITFALL]
> A rule over "the last 30 minutes" silently assumes that everything arrives at once. Measure it: `ingestion_time() - At`, for each source. The answer is often a surprise.

## Step 1: a bookmark

The mistake is the question. "What has happened in the last half hour?" can't be answered, because you don't know yet. "**What have I heard since I last looked?**" can always be answered.

For that, the engine has **cursors**. `cursor_current()` gives you a bookmark in the stream of what came in. `cursor_after(...)` and `cursor_before_or_at(...)` give you the rows between two of them. It doesn't matter what time is written in the event.

If the next run begins exactly where the last one ended, every row is judged once: none is left out, and none comes twice.

## Step 2: what's new, and what's around it

An attack can lie across the bookmark: six events before it, eight after. If the rule only counts what's new, it never gets to ten. So it works in two steps:

```kql
let fresh = Events
    | where cursor_after(after) and cursor_before_or_at(upto)
    | where Action == "deny" and Port == 22
    | summarize Early = min(At) - within, Late = max(At) + within by Source;
let around = Events
    | where cursor_before_or_at(upto)
    | where Action == "deny" and Port == 22
    | lookup kind=inner fresh on Source
    | where At between (Early .. Late)
    | summarize take_any(Source, At) by Id;
```

1. **`fresh`**: what's new? For each address, from when to when, with ten minutes more on both sides.
2. **`around`**: everything known in this stretch, old and new, by the time in the event. Here the twins go as well.

The bookmark says **where to look**, and the time in the event says **what belongs together**.

Then comes the count. Ten within ten minutes means: the tenth event back is no more than ten minutes ago.

```kql
| order by Source asc, At asc, Id asc
```

No `bin()`, and so no border that an attack could lie across.

## Step 3: one alarm for each attack

New events of the same attack can come in with the next batch, and the rule finds it again, a bit larger. So at the end it looks into `Alerts`: is there one for this address, at about this time? Then somebody knows already.

The alert keeps the numbers of the moment when it was raised. More events don't change it any more. Practice 2 is about that.

## Step 4: plan first, then do it

One run has three steps: get a bookmark, judge, store the bookmark. The power can go between any two. And if you stored the alerts, but not the bookmark? Then the next run takes a **new** bookmark, judges a different stretch, and finds different things.

So the plan is written down first:

```python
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
```

- If the last run was only **planned**, the next call does the same run again, with the same two bookmarks. It gets the same result.
- The alerts of this run and rule have a name, `run-7-Rule_DoorTryer`. If they're there already, nothing happens. That's the trick from F2.1.
- Only then it says **done**.

A run without alerts leaves no tag, because there's nothing to store. Then the retry simply finds nothing again.

> [!NOTE]
> This holds for one program at a time. Two that call `rules` in the same moment would both plan run 8. If you want two machines for safety, one of them has to be asleep. How machines agree on that is a subject of its own, and [level 4 of the databases track](/tracks/databases-full-scale) is about it.

## Step 5: try to break it

`lab/crash.py` sends everything in portions, and lets the rules judge after each. Before and after each command that changes something, the power can fail, and then all begins again from the plan.

```python
def shaky(text: str):
    """Sometimes the power goes just before a command, sometimes just after it. Queries don't change anything."""
    if text.startswith(".") and rng.random() < chance / 2:
        raise PowerCut
    rows = real(text)
    if text.startswith(".") and rng.random() < chance / 2:
        raise PowerCut
    return rows
```

"Just after" is the nasty one. The engine has done it, and the program will never know.

```text
$ python flume.py test
13 tests, 0 failed
```

One of the tests looks only at the bookmarks: each run has to begin where the one before ended. Then it's certain that nothing was left out, whatever the rules do.

## Practice

**1.** How late are the events of each sensor? Use the time in the name of the batch.

:::solution
```kql
Events
| extend Slot = extract(@"(\d{6})$", 1, Batch)
| extend Arrived = datetime(2026-12-01) + (toint(substring(Slot, 0, 2)) - 1) * 1d
                   + toint(substring(Slot, 2, 2)) * 1h + toint(substring(Slot, 4, 2)) * 1m + 30m
| extend Minutes = (Arrived - At) / 1m
| summarize take_any(Sensor, Minutes) by Id
| summarize percentiles(Minutes, 50, 95), Longest = max(Minutes) by Sensor
| project Sensor, Half = round(percentile_Minutes_50), MostOfThem = round(percentile_Minutes_95), Longest = round(Longest)
| order by Sensor asc
```

```text
Sensor  Half  MostOfThem  Longest
------  ----  ----------  -------
ferry   47.0       312.0    448.0
north   17.0        31.0    181.0
south   20.0        34.0    179.0
```

For the ship, half of the events say nothing about the worst ones. When you set a lookback for a rule, look at the longest delay, not at the average.
:::

**2.** An attack goes on for an hour. The alert says "10 connections", because it was raised after the first portion. The analyst thinks that it's harmless. What do you change?

:::answer
Don't change the alert. Somebody may be working with it. Store a second row that says "it goes on", with the new numbers, or compute the present state only when it's looked at: a function `AlertsNow()` takes each alert, and counts the events of its address from `First` on. Then the number is always fresh, and what was reported when can still be seen.
:::

**3.** You write a second rule, and want it to judge the last month as well. How?

:::solution
Call it once by hand, with an empty bookmark as the beginning, and the last planned one as the end. It then sees everything that the other rules have already seen:

```kql
let upto = toscalar(Runs | where Step == "done" | summarize arg_max(Run, Until) | project Until);
Events
| where cursor_after("") and cursor_before_or_at(upto)
| count
```

```text
Count
-----
 9382
```

From the next run on, it's one of the others. If you change a rule, it's the same. But look at the result before you store it as alerts, or a month of old news comes down on the people on duty.
:::

## The files

:::solution flume.py
```python
"""emberflume: a log database that never stops.

    python flume.py deploy              create or update everything in the cluster
    python flume.py pump                send every batch in spool/, and move it to done/
    python flume.py rules               let every rule judge what came in since its last run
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
        raise FlumeError(reason(err.read().decode())) from None
    except OSError as err:
        raise FlumeError(f"no answer from {CLUSTER}: {err}") from None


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
```
:::

:::solution tables/02-rules.kql
```kql
// A run is planned first, then done. Both tables only ever grow.
.create-merge table Runs (Run: long, Step: string, After: string, Until: string)

.create-merge table Alerts (Run: long, Rule: string, Source: string, First: datetime, Last: datetime, Count: long, Proof: dynamic)
```
:::

:::solution functions/40-rules.kql
```kql
// A rule is a function with a name that begins with Rule_. It gets two cursors: judge what came in between.
.create-or-alter function with (docstring = "Ten or more denied SSH connections from one address within ten minutes")
Rule_DoorTryer(after: string, upto: string) {
    let many = 10;
    let within = 10m;
    let fresh = Events
        | where cursor_after(after) and cursor_before_or_at(upto)
        | where Action == "deny" and Port == 22
        | summarize Early = min(At) - within, Late = max(At) + within by Source;
    let around = Events
        | where cursor_before_or_at(upto)
        | where Action == "deny" and Port == 22
        | lookup kind=inner fresh on Source
        | where At between (Early .. Late)
        | summarize take_any(Source, At) by Id;
    around
    | order by Source asc, At asc, Id asc
    | extend Tenth = iff(prev(Source, many - 1) == Source, prev(At, many - 1), datetime(null))
    | extend Begins = At - Tenth <= within
    | where Begins
    | summarize First = min(Tenth), Last = max(At), Count = count() + many - 1 by Source
    | join kind=leftouter (Alerts
        | where Rule == "DoorTryer"
        | project Source, Known = First, KnownLast = Last) on Source
    | summarize Told = countif(First <= KnownLast + within and Last >= Known - within) by Source, First, Last, Count
    | where Told == 0
    | project Source, First, Last, Count, Proof = bag_pack("port", 22, "action", "deny")
}
```
:::

:::solution ask/alerts.kql
```kql
Alerts
| project Rule, Source, First, Last, Count, Run
| order by First asc
```
:::

:::solution break/lookback.kql
```kql
// The usual rule: every half hour, look at the last half hour. What did it get to see of each attack?
let lookback = 30m;
let seen = Events
    | where Action == "deny" and Port == 22
    | extend Slot = extract(@"(\d{6})$", 1, Batch)
    | extend Arrived = datetime(2026-12-01) + (toint(substring(Slot, 0, 2)) - 1) * 1d
                       + toint(substring(Slot, 2, 2)) * 1h + toint(substring(Slot, 4, 2)) * 1m + 30m
    | summarize Arrived = min(Arrived) by Id, Source, At
    | extend RunAt = bin(At, 30m) + 30m
    | extend InTime = Arrived <= RunAt;
Alerts
| project Source, First, Last, Count
| join kind=inner seen on Source
| where At between (First .. Last)
| summarize InTime = countif(InTime) by Source, First, Count, RunAt
| summarize Best = max(InTime) by Source, First, Count
| extend Alarm = iff(Best >= 10, "yes", "no")
| project Source, First, Count, SeenAtOnce = Best, Alarm
| order by First asc
```
:::

:::solution lab/crash.py
```python
"""Pump and judge in turns, with a power cut every now and then, and compare with one quiet run.

    python -m lab.crash          # empties the database!
"""

import json
import random
import sys

import flume


class PowerCut(BaseException):
    """Not an Exception, so that no `except` can catch it. A power cut asks nobody."""


def empty() -> None:
    for view in ("Hourly", "EventsOnce"):
        flume.kusto(f".drop materialized-view {view} ifexists")
    for table in ("Raw", "Events", "Rejected", "Runs", "Alerts"):
        flume.kusto(f".drop table {table} ifexists")
    flume.deploy()


def storm(seed: int, chance: float, together: int = 40) -> int:
    """Everything in spool/, in portions, with a judgment after each one. Returns the number of power cuts."""
    empty()
    rng, cuts = random.Random(seed), 0
    batches = [(p.stem, p.read_text(encoding="utf-8").splitlines()) for p in sorted((flume.HERE / "spool").glob("*"))]
    real = flume.kusto

    def shaky(text: str):
        """Sometimes the power goes just before a command, sometimes just after it. Queries don't change anything."""
        if text.startswith(".") and rng.random() < chance / 2:
            raise PowerCut
        rows = real(text)
        if text.startswith(".") and rng.random() < chance / 2:
            raise PowerCut
        return rows

    flume.kusto, at = shaky, 0
    try:
        while at < len(batches):
            try:
                for name, lines in batches[at : at + together]:
                    flume.send(name, lines)
                flume.rules()
                at += together
            except PowerCut:
                cuts += 1
    finally:
        flume.kusto = real
    return cuts


if __name__ == "__main__":
    flume.print = lambda *_: None
    for seed in map(int, sys.argv[1:] or ["7"]):
        cuts = storm(seed, 0.03)
        alerts = flume.kusto("Alerts | project Source, Count | order by Source asc")
        found = ", ".join(f"{a['Source']} ({a['Count']})" for a in alerts)
        print(f"seed {seed}: {cuts} power cuts, {flume.kusto('EventsOnce | count')[0]['Count']} events\n  {found}")
        assert len(alerts) == len(json.loads((flume.HERE / "truth.json").read_text())["scans"])
```
:::

:::solution tests/rules.kql
```kql
// test: every attack that happened has one alert, with the right number
let actual = print Pair = dynamic(TRUTH.scans)
    | mv-expand Pair
    | project Source = tostring(Pair[0]), Expected = tolong(Pair[1]);
Alerts
| summarize Alerts = count(), Count = max(Count) by Source
| join kind=fullouter actual on Source
| where Alerts != 1 or Count < 10 or isempty(Source) or isempty(Source1)

// test: runs have no holes between them
Runs
| where Step == "planned"
| order by Run asc
| where Run != prev(Run) + 1 and Run != 1 or After != prev(Until) and Run != 1

// test: every run was planned and finished once
Runs
| summarize Planned = countif(Step == "planned"), Done = countif(Step == "done") by Run
| where Planned != 1 or Done != 1
```
:::

Delete `break/twice.kql`. It has done its job.

## Self-check

> [!CHECK]
> - Which question can a rule always answer, and which one can't it?
> - Why does the rule also look at old events?
> - What happens if the power goes after the alerts, and before "done"?
> - What does the test on the bookmarks prove?

## Checkpoint

Nothing is late any more, only new. The flume takes in, cleans, counts and judges, and you can pull the plug on it. In F2.5 everything goes wrong at once, and in the middle of it you change the engine that's running.
