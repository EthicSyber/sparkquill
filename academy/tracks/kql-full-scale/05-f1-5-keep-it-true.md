---
title: "F1.5: Keep it true"
group: "Level 1: Solid (blazelens)"
summary: Hand values to a query without putting them into its text, notice when somebody changes a function in the cluster, promise your columns to others, and find out what a question really reads.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, blue-team, sentinel]
---
## What you'll build

The project gets ready for other people. One command says whether the cluster still has what the files say, and whether everybody who relies on your functions still gets what they were promised:

```text
$ python lens.py check
17 functions, all as in the files, and all promises hold
```

And one script goes from nothing to a tested database, on your computer and on GitHub.

## What you'll learn

- Query parameters, and what happens without them
- Finding out that somebody has changed something by hand
- Promises to the people who use your functions
- What a query reads, and why that number is the one to watch
- A complete check on GitHub, with a real KQL engine

## Step 1: values travel next to the query

`Story` is for everybody now, so the name and the day come from outside:

```kql
declare query_parameters(who: string, day: datetime);
Story(who, day, day + 1d)
| project From = format_datetime(From, "HH:mm"),
          Till = format_datetime(Till, "HH:mm"), Place, What, Times, MB, Proof
```

```text
$ python lens.py ask ask/story.kql who=omar day=2026-12-12
From   Till   Place             What                         Times   MB  Proof
-----  -----  ----------------  ---------------------------  -----  ---  -----
09:00  15:13  vpn 203.0.113.81  connections out                 33  1.4   2566
09:43  12:04  203.0.113.81      api call ListObjects             5  0.0   2570
09:57  11:41  203.0.113.81      api call PutObject               3  0.0   2575
10:29  14:37  vpn 203.0.113.81  login as omar on srv-file01      3  0.0   2584
11:26  13:07  203.0.113.81      api call GetObject               4  0.0   2599
12:31  12:31  vpn 203.0.113.81  login as omar on web-01          1  0.0   2612
13:31  15:16  vpn 203.0.113.81  login as deploy on web-01        2  0.0   2625
14:44  15:17  203.0.113.81      api call PutObject               2  0.0   2636
16:06  16:45  vpn 203.0.113.81  connections out                  5  0.2   2643
```

`declare query_parameters` names the values and their types. They aren't put into the text. They travel in the same request, in a place of their own:

```python
request = {"db": DATABASE, "csl": text}
if values:
    request["properties"] = json.dumps({"Parameters": values})
```

## Break it: a name with a quote in it

Here's what most scripts do. They build the query from pieces:

```python
query = f'Story("{who}", datetime({day}), datetime({day}) + 1d)'
```

It works for `mira`. Now somebody types this as a name:

```text
x", now(), now()) | project No = Proof | union (Raw | project No, Line = substring(Line, 0, 50)) | top 3 by No asc //
```

The query that's sent is then:

```kql
Story("x", now(), now()) | project No = Proof | union (Raw | project No, Line = substring(Line, 0, 50)) | top 3 by No asc //", datetime(2026-12-10), datetime(2026-12-10) + 1d)
```

```text
No  Line
--  --------------------------------------------------
 1  CEF:0|Cinder|Gate|4.2|200|Connection denied|3|rt=1
 2  CEF:0|Cinder|Gate|4.2|200|Connection denied|3|rt=1
 3  Dec  7 01:55:46 web-01 sshd[18011]: Failed passwor
```

The question was about one person. The answer is out of the raw logs of everybody. If your script is behind a web page, a stranger can now read all that your script may read. With parameters, the same text is only a strange name:

```text
$ python lens.py ask ask/story.kql 'who=x", now(), now()) | union Raw //' day=2026-12-10
From  Till  Place  What  Times  MB  Proof
----  ----  -----  ----  -----  --  -----
```

> [!PITFALL]
> KQL queries can't delete anything, so people think that this is harmless. But they can read every table that your sign-in may read. And if your program also sends commands with a dot in front, text that you put together yourself can do much more.

## Step 2: did somebody change something?

It's late, a function has a mistake, and the web page of the cluster has a nice editor. Somebody repairs it right there. Two weeks later you deploy your files, and the repair is gone. Play it: in the cluster, change `> gap` to `> 30m` in `Visits`, and leave a small helper behind:

```kql
.create-or-alter function TempFix2() { Raw | take 10 }
```


```text
$ python lens.py check
TempFix2 is in the cluster, but in no file
Visits was changed in the cluster or in the files
```

`.show functions` gives you the text of every function as the cluster has it. `check` compares that with the files, in both directions:

```python
there = {name: (squeeze(p), body.strip()) for name, p, body in kusto(".show functions | project Name, Parameters, Body")[1]}
here = files()
trouble += [f"{name} is in the files, but not in the cluster" for name in here if name not in there]
trouble += [f"{name} is in the cluster, but in no file" for name in there if name not in here]
trouble += [f"{name} was changed in the cluster or in the files" for name in here if name in there and here[name] != there[name]]
```

It doesn't say who's right. Perhaps the repair is good, and then it belongs into a file, with a test. But you know about it **before** you deploy. Run it every night, and it tells you in the morning. Here the repair was none. So the helper goes, with `.drop function TempFix2`, and the files win:

```text
$ python lens.py deploy | tail -1
ok  functions/43-two-places.kql
$ python lens.py check
17 functions, all as in the files, and all promises hold
```

> [!TIP]
> `deploy` never deletes a function that has no file. `check` names it, and you decide. A tool that cleans up by itself will one day clean up something that a colleague needed.

## Step 3: promises

Somebody has built a dashboard on `Activity()`. They don't tell you. You rename `Source` to `From`, all of your tests pass because you changed them too, and on Monday the dashboard is empty.

So what you promise to others is in a file of its own:

```text
Unread: No:long, Feed:string, Line:string
People: Person:string, FullName:string, Laptop:string
Activity: No:long, At:datetime, Feed:string, Kind:string, Account:string, Source:string, Target:string, Bytes:long, Detail:string
Holders: Address:string, From:datetime, Till:datetime, Person:string, Machine:string, Client:string, Feed:string
Deeds: No:long, At:datetime, Feed:string, Kind:string, Account:string, Source:string, Target:string, Bytes:long, Detail:string, Person:string, Machine:string, Client:string, Place:string
TwoPlaces: Person:string, From:datetime, Till:datetime, Place:string, OtherPlace:string
```

`check` compares it with what the functions really return. When you change a column on purpose, run `python lens.py promise`, and the change is in your commit, where a reviewer sees it: this line is different now, who depends on it?

- **A new column at the end** is almost always harmless.
- **A column that's gone or renamed** breaks those who use it, and they'll notice.
- **A column that means something else now**, with the same name and type, breaks them too, and nobody notices. No tool finds that. Give it a new name.

## Step 4: what does a question read?

```text
$ python lens.py cost ask/story.kql who=mira day=2026-12-10
27800 rows read, 10.0 times all of Raw
$ python lens.py cost ask/two-places.kql
11120 rows read, 4.0 times all of Raw
```

You asked for one day, and the engine read the whole week, ten times over. Where does that come from?

- **Ten times:** `Story` needs four of the six logs, and each one reads `Raw` by itself. `Who()` uses its table `T` twice, so all four are read again. `Holders()` needs the other two. That's 4 + 4 + 2. A function looks like a table, but it's a piece of text that's put into your query as often as you name it.
- **The whole week:** the time is inside of the text. The engine has to read a line before it can know that it's from Tuesday.

The engine reports this number itself, for every query. Watch it, and not the seconds. Seconds depend on who else is using the cluster, and on what's still in memory. The rows that are read depend only on your query and on how the data is stored. On a cluster that's paid by the hour, they're also what you pay for.

With 2,780 lines none of this matters. With 2,780 million it's the difference between an answer and none, and no trick in the query helps, because the data itself lies wrong. You need a table with a real time column, and that has to be filled while the lines come in. This is where level 2 begins.

## Step 5: from nothing, every time

```bash
#!/usr/bin/env bash
# From nothing to a tested database: the same steps on your computer and on GitHub.
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python lens.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python make_logs.py
python lens.py deploy
python lens.py load data/logs.jsonl
python lens.py test
python lens.py check
```

The same script runs on GitHub for every push, with the emulator as a service. GitHub's Linux machines have the right processor for it, so it also works for you if your Mac can't run it.

```yaml
name: check
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    services:
      kusto:
        image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
        env: { ACCEPT_EULA: "Y" }
        ports: ["8080:8080"]
        options: --memory 4g
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: bash check.sh
```

```text
$ bash check.sh | tail -3
2780 lines in Raw
24 tests, 0 failed
17 functions, all as in the files, and all promises hold
```

> [!NOTE]
> The script was tested on Linux. The file for GitHub Actions wasn't run on GitHub.

## Practice

**1.** You want to add a column `Country` to `Activity()`. In which order do you work?

:::answer
First the test for the shape, so that it fails. Then the function, with the column **at the end** of all six pieces. Then `python lens.py deploy` and `test`. Then `python lens.py check`: it says "no longer true" and "not promised yet" for every function that passes the columns through, so also for `Deeds`. That's the list of what your change touches. If it's what you wanted, run `promise`, and commit all of it together.
:::

**2.** Not everybody should be able to change functions. What do you need, and where?

:::solution
In your own cluster or a full one, two roles are enough:

```kql
.add database blazelens viewers ('aadgroup=analysts@corp.example.org')
```

```kql
.add database blazelens admins ('aadgroup=detection-team@corp.example.org')
```

Viewers can run queries and call functions, and nothing else. Deploying is best done by an account of its own that only GitHub uses. Then the way to change something goes through a file and a review, and the night check has nothing to find. The emulator has no users, so you can't try that there.
:::

**3.** `cost` compares with the size of `Raw`. Write down a limit for each question in `ask/`, and let `check.sh` refuse one that reads more. Is that a good idea?

:::answer
Yes, because this number is the same on every run. A test on seconds would fail on a slow morning. Somebody who adds a seventh log sees at once that every question got more expensive. Choose the limit just above today's value, and when you raise it, say why in the commit.
:::

## The files

:::solution lens.py
```python
"""blazelens: many log formats, one picture.

    python lens.py deploy             create the tables and functions
    python lens.py load FILE.jsonl    fill the table Raw with the lines of a file
    python lens.py ask FILE.kql [name=value ...]   run a query and print the answer (- reads it from the keyboard)
    python lens.py cost FILE.kql [name=value ...]  how much a query reads
    python lens.py test               run every test in tests/
    python lens.py check              is the cluster the same as the files, and does every promise still hold?
    python lens.py promise            write down the columns that every function returns now

It talks to the Kusto emulator on this computer. For a real cluster, set LENS_CLUSTER and LENS_DATABASE and run `az login`.
"""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CLUSTER = os.environ.get("LENS_CLUSTER", "http://127.0.0.1:8080").rstrip("/")
DATABASE = os.environ.get("LENS_DATABASE", "NetDefaultDB")
HERE = Path(__file__).parent


class LensError(Exception):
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
            raise LensError("no token for the cluster: install the Azure CLI and run `az login`") from err
        token.kept = {"Authorization": "Bearer " + done.stdout.strip()}
    return token.kept


def kusto(text: str, **values: str) -> tuple[list[str], list[list]]:
    """Send a query, or a command (which begins with a dot). Returns the names of the columns, and the rows."""
    first = send(text, values)[0]
    for row in first["Rows"]:
        if isinstance(row, dict):  # a query that fails half-way says so in place of a row
            raise LensError(reason(json.dumps(row)))
    return [column["ColumnName"] for column in first["Columns"]], first["Rows"]


def send(text: str, values: dict[str, str]) -> list[dict]:
    """The whole answer. The values travel next to the query, never inside it."""
    kind = "mgmt" if text.lstrip().startswith(".") else "query"
    request = {"db": DATABASE, "csl": text}
    if values:
        request["properties"] = json.dumps({"Parameters": values})
    body = json.dumps(request).encode()
    head = {"Content-Type": "application/json; charset=utf-8", "Accept": "application/json"} | token()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{CLUSTER}/v1/rest/{kind}", body, head), timeout=300) as answer:
            return json.load(answer)["Tables"]
    except urllib.error.HTTPError as err:
        raise LensError(reason(err.read().decode())) from None
    except OSError as err:
        raise LensError(f"no answer from {CLUSTER}: {err}") from None


def reason(text: str) -> str:
    """The useful sentence in a long error."""
    try:
        error = json.loads(text).get("error", {})
        return error.get("@message") or error.get("message") or text[:500]
    except (ValueError, AttributeError):
        return text[:500]


def without_comments(text: str) -> str:
    """A command has to begin with its dot, so the comment lines above it go."""
    return re.sub(r"\A(\s*//[^\n]*\n)+", "", text)


def deploy() -> None:
    for folder in ("tables", "functions"):
        for path in sorted((HERE / folder).glob("*.kql")):
            try:
                kusto(without_comments(path.read_text(encoding="utf-8")))
            except LensError as err:
                raise LensError(f"{folder}/{path.name}: {err}") from None
            print(f"ok  {folder}/{path.name}")


def load(path: str) -> None:
    rows = Path(path).read_text(encoding="utf-8").splitlines()
    kusto(".clear table Raw data")
    for first in range(0, len(rows), 1000):
        kusto(".ingest inline into table Raw with (format='json') <|\n" + "\n".join(rows[first : first + 1000]))
    print(f"{kusto('Raw | count')[1][0][0]} lines in Raw")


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


def table(names: list[str], rows: list[list]) -> str:
    grid = [names, *([cell(value) for value in row] for row in rows)]
    wide = [max(len(line[n]) for line in grid) for n in range(len(names))]
    number = [bool(rows) and all(isinstance(row[n], (int, float)) for row in rows) for n in range(len(names))]
    text = [
        "  ".join(v.rjust(w) if right else v.ljust(w) for v, w, right in zip(line, wide, number)).rstrip() for line in grid
    ]
    return "\n".join([text[0], "  ".join("-" * w for w in wide), *text[1:]])


def question(path: str, words: tuple[str, ...]) -> tuple[str, dict[str, str]]:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    if any("=" not in word for word in words):
        raise LensError("give each value as name=value")
    return text, dict(word.split("=", 1) for word in words)


def ask(path: str, *words: str) -> None:
    text, values = question(path, words)
    print(table(*kusto(text, **values)))


def cost(path: str, *words: str) -> None:
    text, values = question(path, words)
    status = next(t for t in send(text, values) if any(c["ColumnName"] == "StatusDescription" for c in t["Columns"]))
    at = [c["ColumnName"] for c in status["Columns"]].index("StatusDescription")
    told = next(json.loads(row[at]) for row in status["Rows"] if "input_dataset_statistics" in str(row[at]))
    read = told["input_dataset_statistics"]["rows"]["scanned"]
    have = kusto("Raw | count")[1][0][0]
    print(f"{read} rows read, {read / have:.1f} times all of Raw")


def files() -> dict[str, tuple[str, str]]:
    """The functions as the files have them: name -> parameters and body."""
    found = {}
    for path in sorted((HERE / "functions").glob("*.kql")):
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^(\w+)(\(.*?\)) (\{\n.*\n\})\s*\Z", text, re.M | re.S)
        if not m:
            raise LensError(f"{path.name}: no function in it that I can read")
        found[m[1]] = (squeeze(m[2]), m[3].strip())
    return found


def squeeze(text: str) -> str:
    return re.sub(r"\s+", "", text)


def promises() -> str:
    """One line for each function that can be called without a value: its columns and their types."""
    lines = []
    for name, (parameters, _) in files().items():
        wants = [p for p in re.sub(r"\([^()]*\)", "", parameters[1:-1]).split(",") if p and "=" not in p]
        if not wants:
            rows = kusto(f"{name}() | getschema | project strcat(ColumnName, ':', ColumnType)")[1]
            lines.append(f"{name}: " + ", ".join(row[0] for row in rows))
    return "\n".join(lines) + "\n"


def check() -> None:
    trouble = []
    there = {name: (squeeze(p), body.strip()) for name, p, body in kusto(".show functions | project Name, Parameters, Body")[1]}
    here = files()
    trouble += [f"{name} is in the files, but not in the cluster" for name in here if name not in there]
    trouble += [f"{name} is in the cluster, but in no file" for name in there if name not in here]
    trouble += [f"{name} was changed in the cluster or in the files" for name in here if name in there and here[name] != there[name]]
    if not trouble:
        now, before = promises().splitlines(), (HERE / "promises.txt").read_text(encoding="utf-8").splitlines()
        trouble += [f"no longer true: {line}" for line in before if line not in now]
        trouble += [f"not promised yet: {line}" for line in now if line not in before]
    print("\n".join(trouble) or f"{len(here)} functions, all as in the files, and all promises hold")
    if trouble:
        raise SystemExit(1)


def tests() -> list[tuple[str, str]]:
    """Every test: its name, and a query that returns what's wrong. No rows means that it passed."""
    found = []
    for path in sorted((HERE / "tests").glob("*.kql")):
        for part in re.split(r"^// test: ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
            name, query = part.split("\n", 1)
            found.append((f"{path.stem}: {name.strip()}", query.strip()))
    return found


def test() -> None:
    bad = 0
    for name, query in tests():
        try:
            names, rows = kusto(query)
            trouble = table(names, rows[:5]) if rows else ""
        except LensError as err:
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
        case "load", [path]:
            load(path)
        case "ask", [path, *words]:
            ask(path, *words)
        case "cost", [path, *words]:
            cost(path, *words)
        case "check", []:
            check()
        case "promise", []:
            (HERE / "promises.txt").write_text(promises(), encoding="utf-8")
        case "test", []:
            test()
        case _:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (LensError, OSError) as err:
        raise SystemExit(f"lens: {err}") from None
```
:::

:::solution ask/story.kql
```kql
declare query_parameters(who: string, day: datetime);
Story(who, day, day + 1d)
| project From = format_datetime(From, "HH:mm"),
          Till = format_datetime(Till, "HH:mm"), Place, What, Times, MB, Proof
```
:::

:::solution promises.txt
```text
Unread: No:long, Feed:string, Line:string
People: Person:string, FullName:string, Laptop:string
Activity: No:long, At:datetime, Feed:string, Kind:string, Account:string, Source:string, Target:string, Bytes:long, Detail:string
Holders: Address:string, From:datetime, Till:datetime, Person:string, Machine:string, Client:string, Feed:string
Deeds: No:long, At:datetime, Feed:string, Kind:string, Account:string, Source:string, Target:string, Bytes:long, Detail:string, Person:string, Machine:string, Client:string, Place:string
TwoPlaces: Person:string, From:datetime, Till:datetime, Place:string, OtherPlace:string
```
:::

:::solution check.sh
```bash
#!/usr/bin/env bash
# From nothing to a tested database: the same steps on your computer and on GitHub.
set -euo pipefail
cd "$(dirname "$0")"
for try in $(seq 60); do
  if echo 'print 1' | python lens.py ask - >/dev/null 2>&1; then break; fi
  if [ "$try" = 60 ]; then echo "the engine doesn't answer" >&2; exit 1; fi
  sleep 2
done
python make_logs.py
python lens.py deploy
python lens.py load data/logs.jsonl
python lens.py test
python lens.py check
```
:::

:::solution .github/workflows/check.yml
```yaml
name: check
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    services:
      kusto:
        image: mcr.microsoft.com/azuredataexplorer/kustainer-linux:latest
        env: { ACCEPT_EULA: "Y" }
        ports: ["8080:8080"]
        options: --memory 4g
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with: { python-version: "3.13" }
      - run: bash check.sh
```
:::

Delete `break/bins.kql`. It has done its job.

## Self-check

> [!CHECK]
> - Where does a query parameter travel, and what can't it become?
> - What does `check` tell you that `deploy` doesn't?
> - Which kind of change does no promise file catch?
> - Why are rows read a better measure than seconds?

## Checkpoint

Level 1 is finished. Six logs that agree on nothing have become one shape, one story and one proof, and other people can rely on it. You arrived able to write a query, and you leave with a small body of KQL that has structure, tests and promises.

But all of it reads everything, every time, and the file came on a quiet afternoon. In level 2, the lines never stop coming.
