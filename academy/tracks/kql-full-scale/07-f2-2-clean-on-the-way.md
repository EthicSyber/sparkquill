---
title: "F2.2: Clean while it flows"
group: "Level 2: Running (emberflume)"
summary: Let the engine turn lines into events as they arrive, keep what can't be read in a table of its own, and find out what happens to the data when somebody breaks the function in the middle.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

Lines go into `Raw`, and in the same moment events come out in `Events`, with real types. Whatever can't be read lands in `Rejected`. The same question, for one hour, now reads this much:

```text
$ python flume.py cost ask/hour.kql
313 rows read, in 12 of 558 extents
$ echo 'Read() | where At between (datetime(2026-12-16 08:00) .. datetime(2026-12-16 08:59:59))' | python flume.py cost -
9394 rows read, in 558 of 558 extents
```

The first line asks the table with the events. The second one takes the lines apart anew.

## What you'll learn

- Update policies: a function that runs for every batch
- How the engine leaves out pieces that can't have an answer
- "All or nothing" for a batch, and what happens without it
- Why two swapped columns are worse than one that's missing
- Testing a function that reads from a table, without the table

## Step 1: from line to event

```kql
Read() {
    Raw
    | extend Event = parse_json(Line)
    | project Id = tostring(Event.id), At = todatetime(Event.at), Sensor = tostring(Event.sensor),
              Source = tostring(Event.src), Target = tostring(Event.dst), Port = toint(Event.port),
              Action = tostring(Event.action), Sent = tolong(Event.sent), Batch, No, Line
    | extend Wrong = case(isempty(Id), "no id, or not JSON",
                          isnull(At), "no time",
                          Action !in ("allow", "deny"), "unknown action",
                          "")
```

This is level 1 again: take apart, name, give types. `toint` helps with the sensor in the south, which writes `"port":"443"` as text. New is the column `Wrong`. A line isn't simply good or bad. It has a reason, and the reason is stored.

Then two small functions decide where it goes. `ToEvents()` takes the lines with nothing wrong, and `ToRejected()` takes the others. **Every line goes to exactly one of them**, and there's a test for that.

## Step 2: hang it into the flow

```kql
.alter table Events policy update @'[{"IsEnabled": true, "Source": "Raw", "Query": "ToEvents()", "IsTransactional": true, "PropagateIngestionProperties": false}]'

.alter table Rejected policy update @'[{"IsEnabled": true, "Source": "Raw", "Query": "ToRejected()", "IsTransactional": true, "PropagateIngestionProperties": false}]'
```

An **update policy** belongs to the table that gets filled. It says: whenever something comes into `Raw`, run this function, and put the result in here. The function reads `Raw`, but in this moment it only sees the new batch. So it's quick, however large `Raw` is.

```text
$ python flume.py ask ask/rejected.kql
Wrong               Lines  Example
------------------  -----  ---------------------------------------
no id, or not JSON      6  {"id":"f00213","at":"2026-12-15T16:33:2
no time                 6  {"id":"?","at":"soon","sensor":"ferry"}
```

12 lines out of more than 9,000. They were broken on the way, and now you can count them, and look at each.

## Step 3: why it reads so little

```kql
Events
| where At between (datetime(2026-12-16 08:00) .. datetime(2026-12-16 08:59:59))
| summarize Events = count(), Denied = countif(Action == "deny"), MB = round(sum(Sent) / 1e6, 1) by Sensor
| order by Sensor asc
```

```text
$ python flume.py ask ask/hour.kql
Sensor  Events  Denied   MB
------  ------  ------  ---
ferry       17       0  0.6
north       34       0  1.7
south       37       0  1.9
```

For each extent, the engine knows the earliest and the latest `At` in it. If the hour that you want isn't in between, it doesn't open it. Of 558 pieces, 12 were left. Nobody made an index, and nobody has to. **The time only has to be a column.** In `Raw`, it's somewhere in a text.

This works well because events come in roughly in the order in which they happen. If you load ten years in random order, each piece has a bit of everything, and nothing can be left out.

> [!TIP]
> So put the filter on time first in every query, on the bare column. `where At > ago(1h)` can leave out pieces. `where format_datetime(At, "HH") == "08"` can't, because the engine would have to compute it for every row.

## Break it: somebody forgets a column

It's Friday. Somebody tidies up `ToEvents()` and drops `Sent`. The function by itself is fine. But the table expects eight columns and two for the address of the line. Three batches arrive:

```text
$ python -m lab.broken
a column forgotten, IsTransactional: false
    the pump says: late-0 was refused, late-1 was refused, late-2 was refused
    Raw: 3  Events: 0
a column forgotten, IsTransactional: true
    the pump says: late-0 was refused, late-1 was refused, late-2 was refused
    Raw: 0  Events: 0
two columns swapped
    the pump says: sent, sent, sent
    Raw: 3  Events: 3
    in Events: {'Source': '192.0.2.9', 'Target': '10.1.0.9'}
```

Look at the first two cases. Both times the pump is told that the batch was refused. The difference is in the table:

- **`IsTransactional: false`** (that's the default!): the lines are in `Raw`, and nothing is in `Events`. The pump tries again. But now the engine knows the name of the batch, says "I have that", and does nothing. The pump is content, the file goes to `done/`, and the events will **never** arrive. And if the pump hadn't read `HasErrors`, nobody would even have seen a message.
- **`IsTransactional: true`**: all or nothing. The batch isn't in `Raw` either. It stays in `spool/`, the pump tries again, and as soon as the function is repaired, everything flows, without a gap.

On Monday morning, the first one is a hole of three days that nobody can explain. The second one is a queue.

You'll find the reason in the engine's own list:

```text
$ python flume.py ask ask/failures.kql
Table   ErrorCode
------  ----------------------------------
Events  QuerySchemaDoesNotMatchTableSchema
```

## Break it: somebody swaps two columns

The third case is the worst one. `Source` and `Target` are swapped in the function. No error, no message, and in `Events` the attacker is now the victim.

An update policy matches columns **by position**, and checks only the types. The names in your function don't matter. Two texts next to each other can be swapped, and nobody notices.

So there has to be a test that sends a line through and looks at every value. Can you do that without touching the real table? Look at the message that the engine wrote about the failure in the first case. In there is the query that it really ran:

```text
let Raw = __table("Raw", 'All', 'AllButRowStore')
| where extent_id() in (guid(b320f146-d936-4226-9704-80b37c3ec79b));
ToEvents()
```

That's the whole trick of an update policy. A `let` with the name of the table is put in front, and the function takes it for the table. You can do the same:

```kql
// test: the reader, with lines that nobody sent yet
let Raw = datatable(Batch: string, No: int, Line: string, Expected: string) [
    "t", 1, '{"id":"a","at":"2026-12-14T00:00:00Z","sensor":"north","src":"10.1.0.1","dst":"192.0.2.1","port":"22","action":"deny","sent":0}', "",
    "t", 2, '{"id":"a","at":"2026-12-14T00:00:0', "no id, or not JSON",
    "t", 3, '{"id":"a","at":"soon","action":"deny"}', "no time",
    "t", 4, '{"id":"a","at":"2026-12-14T00:00:00Z","action":"maybe"}', "unknown action",
    "t", 5, '[]', "no id, or not JSON",
    "t", 6, '', "no id, or not JSON"];
Read()
| join kind=inner Raw on No
| where Wrong != Expected
```

```text
$ python flume.py test
6 tests, 0 failed
```

> [!PITFALL]
> `let Raw = ...` works because the function says `Raw`, and nothing else. If it said `table("Raw")` or `database("X").Raw`, it would read the real table, in the test and in the policy.

## Practice

**1.** The test above checks `Wrong` only. Extend it, so that it would have caught the swapped columns.

:::solution
Send one line through `ToEvents()`, with a different value in each field, and compare all of it, by position:

```kql
let Raw = datatable(Batch: string, No: int, Line: string) [
    "t", 1, '{"id":"a","at":"2026-12-14T00:00:00Z","sensor":"b","src":"c","dst":"d","port":"5","action":"deny","sent":6}'];
ToEvents()
| getschema
| project ColumnOrdinal, ColumnName, ColumnType
| join kind=fullouter (Events | getschema | project ColumnOrdinal, ColumnName, ColumnType) on ColumnOrdinal
| where ColumnName != ColumnName1 or ColumnType != ColumnType1
```

```text
ColumnOrdinal  ColumnName  ColumnType  ColumnOrdinal1  ColumnName1  ColumnType1
-------------  ----------  ----------  --------------  -----------  -----------
```

This compares the names in the function with the names in the table, place by place. No rows, so all is well. If two are swapped, you get two rows. It finds every swap, and not only the one that you thought of.
:::

**2.** Why not simply leave out `Raw`, and store only `Events`? It would save half of the space.

:::answer
For an hour, or for a month, you'll be glad to have it. When there's a mistake in `Read()`, you can repair the function and read the lines again. In F2.5 you do exactly that. The engine can throw away `Raw` by itself after some time, so it doesn't have to cost much.
:::

**3.** A new sensor sends 5,000 lines in a batch, and each of them is wrong. What happens in emberflume, and what would you like to happen?

:::answer
All 5,000 go to `Rejected`, and the pump reports success. Nothing is lost, but a whole sensor is blind, and nobody is told. Refusing the batch would be wrong too, because then a single bad line could stop everything. So take it in, and let somebody know: a check that compares the lines in `Rejected` with those of the batch. It comes in F2.5.
:::

## The files

:::solution flume.py
```python
"""emberflume: a log database that never stops.

    python flume.py deploy              create or update everything in the cluster
    python flume.py pump                send every batch in spool/, and move it to done/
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

:::solution functions/10-clean.kql
```kql
// From lines to events. This runs for every batch while it comes in, and sees only that batch.
.create-or-alter function with (docstring = "Every line of Raw as an event, with what's wrong with it, if anything")
Read() {
    Raw
    | extend Event = parse_json(Line)
    | project Id = tostring(Event.id), At = todatetime(Event.at), Sensor = tostring(Event.sensor),
              Source = tostring(Event.src), Target = tostring(Event.dst), Port = toint(Event.port),
              Action = tostring(Event.action), Sent = tolong(Event.sent), Batch, No, Line
    | extend Wrong = case(isempty(Id), "no id, or not JSON",
                          isnull(At), "no time",
                          Action !in ("allow", "deny"), "unknown action",
                          "")
}

.create-or-alter function with (docstring = "What goes into Events")
ToEvents() {
    Read()
    | where isempty(Wrong)
    | project Id, At, Sensor, Source, Target, Port, Action, Sent, Batch, No
}

.create-or-alter function with (docstring = "What goes into Rejected")
ToRejected() {
    Read()
    | where isnotempty(Wrong)
    | project Batch, No, Wrong, Line
}
```
:::

:::solution functions/20-policies.kql
```kql
// The two tables that are filled from Raw. If one of them can't be filled, the batch isn't taken in at all.
.create-merge table Events (Id: string, At: datetime, Sensor: string, Source: string, Target: string, Port: int, Action: string, Sent: long, Batch: string, No: int)

.create-merge table Rejected (Batch: string, No: int, Wrong: string, Line: string)

.alter table Events policy ingestiontime true

.alter table Events policy update @'[{"IsEnabled": true, "Source": "Raw", "Query": "ToEvents()", "IsTransactional": true, "PropagateIngestionProperties": false}]'

.alter table Rejected policy update @'[{"IsEnabled": true, "Source": "Raw", "Query": "ToRejected()", "IsTransactional": true, "PropagateIngestionProperties": false}]'
```
:::

:::solution ask/failures.kql
```kql
.show ingestion failures
| where Table in ("Raw", "Events", "Rejected")
| top 1 by FailedOn desc
| project Table, ErrorCode = replace_string(ErrorCode, "UpdatePolicy_", "")
```
:::

:::solution ask/hour.kql
```kql
Events
| where At between (datetime(2026-12-16 08:00) .. datetime(2026-12-16 08:59:59))
| summarize Events = count(), Denied = countif(Action == "deny"), MB = round(sum(Sent) / 1e6, 1) by Sensor
| order by Sensor asc
```
:::

:::solution ask/rejected.kql
```kql
Rejected
| summarize Lines = count(), Example = take_any(substring(Line, 0, 45)) by Wrong
| order by Lines desc
```
:::

:::solution lab/broken.py
```python
"""Somebody changes ToEvents(), and the next three batches arrive. What's left of them?

    python -m lab.broken          # needs the tables of this lesson, and puts everything back
"""

import json
import re

import flume

GOOD = (flume.HERE / "functions" / "10-clean.kql").read_text(encoding="utf-8")
FORGOTTEN = GOOD.replace("Action, Sent, Batch, No\n", "Action, Batch, No\n", 1)
SWAPPED = GOOD.replace("Sensor, Source, Target, Port, Action, Sent, Batch", "Sensor, Target, Source, Port, Action, Sent, Batch", 1)
POLICIES = (flume.HERE / "functions" / "20-policies.kql").read_text(encoding="utf-8")


def run(text: str) -> None:
    text = re.sub(r"^//.*\n", "", text, flags=re.M)
    for command in re.split(r"\n\n(?=\.)", text.strip()):
        flume.kusto(command)


def count(table: str) -> int:
    return flume.kusto(f"{table} | where Batch startswith 'late-' | count")[0]["Count"]


def try_it(title: str, function: str, policies: str) -> None:
    run(policies)
    run(function)
    said = []
    for n in range(3):
        event = {"id": f"z{n}", "at": "2026-12-18T00:00:00Z", "sensor": "north", "src": "10.1.0.9", "dst": "192.0.2.9"}
        event |= {"port": 22, "action": "deny", "sent": 0}
        try:
            flume.send(f"late-{n}", [json.dumps(event)])
            said.append("sent")
        except flume.FlumeError as err:
            said.append(str(err))
    print(f"{title}\n    the pump says: {', '.join(said)}\n    Raw: {count('Raw')}  Events: {count('Events')}")
    for row in flume.kusto("Events | where Batch == 'late-0' | project Source, Target"):
        print(f"    in Events: {row}")
    run(GOOD)
    run(POLICIES)
    for table in ("Raw", "Events"):
        flume.kusto(f".delete table {table} records <| {table} | where Batch startswith 'late-'")


if __name__ == "__main__":
    assert GOOD not in (FORGOTTEN, SWAPPED)
    try_it("a column forgotten, IsTransactional: false", FORGOTTEN, POLICIES.replace("true, \"Prop", "false, \"Prop"))
    try_it("a column forgotten, IsTransactional: true", FORGOTTEN, POLICIES)
    try_it("two columns swapped", SWAPPED, POLICIES)
```
:::

:::solution tests/events.kql
```kql
// test: every line became an event or was rejected
print Raw = toscalar(Raw | count), Events = toscalar(Events | count), Rejected = toscalar(Rejected | count)
| where Raw != Events + Rejected

// test: a port that's written as text is a number like the others
Events
| where isnull(Port)

// test: no line is both an event and rejected
Events
| join kind=inner Rejected on Batch, No

// test: the reader, with lines that nobody sent yet
let Raw = datatable(Batch: string, No: int, Line: string, Expected: string) [
    "t", 1, '{"id":"a","at":"2026-12-14T00:00:00Z","sensor":"north","src":"10.1.0.1","dst":"192.0.2.1","port":"22","action":"deny","sent":0}', "",
    "t", 2, '{"id":"a","at":"2026-12-14T00:00:0', "no id, or not JSON",
    "t", 3, '{"id":"a","at":"soon","action":"deny"}', "no time",
    "t", 4, '{"id":"a","at":"2026-12-14T00:00:00Z","action":"maybe"}', "unknown action",
    "t", 5, '[]', "no id, or not JSON",
    "t", 6, '', "no id, or not JSON"];
Read()
| join kind=inner Raw on No
| where Wrong != Expected
```
:::

Delete `break/estimate.kql`, `lab/crash.py`. It has done its job.

## Self-check

> [!CHECK]
> - What does the function see when an update policy calls it?
> - Why does a column with the time make questions cheaper?
> - What becomes of a batch if `IsTransactional` is false and the function is broken?
> - What does the engine compare when it puts columns into a table?

## Checkpoint

Clean events, as fast as they come. But 283 rows are there once too often, because the sensors weren't sure. If you add up the traffic now, the sum is wrong. That's F2.3.
