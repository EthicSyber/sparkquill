---
title: "K12: Adding up small things"
group: "Part 4: Detection engineering"
summary: "A hundred odd little things happen in two weeks, and none of them is worth an alert. Give each one points, add them up for each person, and four names come out on top. All four accounts were really taken over."
decks: [kql]
---
## What you'll build

Somebody signs in from a new address. Somebody works late. A laptop runs a program it has never run before. Each of these happens every day, and nearly always it's nothing. A rule that alerts on them would drive you mad within a week, so nobody turns it on.

But if **all of them** happen to one person in one night?

This is called **risk scoring**, and big security products sell it as "user behaviour analytics". You'll build a small one with ten signals:

```text
Crossed               Person       Score  Signals
--------------------  -----------  -----  --------------------------------------------------------
2026-12-04T09:55:18Z  mira         25     ["new address", "new country"]
2026-12-09T03:22:52Z  kai          35     ["new address", "new client", "new country", "odd hour"]
2026-12-10T14:21:26Z  hana         40     ["Office started a shell"]
2026-12-12T01:21:59Z  backupadmin  55     ["log cleared", "server changed"]
```

Those are the four accounts that attackers got into, from [K2](/tracks/kql-hunting/k02-the-stolen-account), [K3](/tracks/kql-hunting/k03-a-server-break-in) and [K4](/tracks/kql-hunting/k04-from-phishing-to-beacon). Nobody innocent is on the list.

## What you'll learn

- The difference between a **signal** and an **alert**
- One shape for signals from different tables
- One name for one person, however each log spells it
- Why counting signals gives the wrong list
- A window that isn't cut in half at midnight
- An alert that says why
- What the numbers can't tell you

You need the lab from [K0](/tracks/kql-hunting/k00-setup).

## Step 1: signals, not alerts

A signal is something worth **remembering**. An alert is something worth **waking someone** for. If you mix them up, you get either silence or noise.

So give every signal the same four columns, whatever table it comes from: when, who, what kind, and one detail for the person who reads it later. Here's the start of `_signals.kql`:

```kql
// Signals: small things that are a little odd. One row each: Time, Person, Signal, Detail
let learn = 3d;
let person = (name: string) { tolower(extract(@"([^\\@]+)(@|$)", 1, name)) };
let SignIns = SigninLogs
    | extend Person = person(UserPrincipalName), Worked = ResultType == "0";
let Since = SignIns | summarize Start = min(TimeGenerated) by Person;
let NewAddress = SignIns
    | summarize Time = min(TimeGenerated) by Person, Detail = IPAddress
    | join kind=inner Since on Person
    | where Time > Start + learn
    | project Time, Person, Signal = "new address", Detail;
```

The first-seen idea is from [K8](/tracks/kql-hunting/k08-baselines-and-anomalies): an address counts as new if the person first used it after three days of normal use.

**One person, many spellings.** The sign-in log says `kai@example.org`. Windows says `CORP\backupadmin`. A laptop says just `hana`. If you don't bring them together, a person's points are spread over three names, and none of them stands out. The function `person` takes the part that isn't a domain, in small letters.

> [!PITFALL]
> This works because in this company the names match. In many they don't: `h.sato` on the laptop and `hana.sato@` in the cloud. Then you need a table that maps one to the other. Get it from the identity system, and don't guess.

The next one compares a person with their own week:

```kql
let OddHour = SignIns
    | where Worked
    | extend Hour = bin(TimeGenerated, 1h), HourOfDay = hourofday(TimeGenerated)
    | join kind=leftanti (
        SignIns
        | join kind=inner Since on Person
        | where TimeGenerated <= Start + 7d
        | distinct Person, HourOfDay = hourofday(TimeGenerated)
      ) on Person, HourOfDay
    | summarize Time = min(TimeGenerated) by Person, Hour
    | project Time, Person, Signal = "odd hour", Detail = format_datetime(Hour, "HH:mm");
```

There's no "outside 9 to 5" in it. Some people in this company work from another time zone, and nights are normal for them. The question is whether it's unusual **for them**. `leftanti` keeps the sign-ins at hours that the person never used in their first week.

The rest of the file has eight more in the same shape. The last line puts them all together with `union`.

## Step 2: how often does each one fire?

```kql
// How often does each signal fire?
//include _signals.kql
Signals
| summarize Times = count(), People = dcount(Person), Days = dcount(startofday(Time)) by Signal
| sort by Times desc, Signal asc
```

```text
Signal                  Times  People  Days
----------------------  -----  ------  ----
new address             26     24      3
new client              25     24      2
new program             22     12      4
odd hour                20     7       8
rare program            5      1       1
server changed          3      1       1
new country             2      2       2
Office started a shell  1      1       1
failed sign-ins         1      1       1
log cleared             1      1       1
```

106 signals in two weeks, for 25 people. The first four kinds are noise most of the time: 24 people got a "new address" because of a single password spray. The others are rare.

(`//include` isn't KQL. `run.py` puts the other file in its place, like the runner in [K11](/tracks/kql-hunting/k11-robust-rules).)

## Step 3: just count them?

```kql
// The first idea: whoever has the most signals is the most suspicious
//include _signals.kql
Signals
| summarize Signals = count() by Person
| sort by Signals desc, Person asc
| take 7
```

```text
Person       Signals
-----------  -------
hana         17
mira         10
kai          9
farah        7
nate         5
backupadmin  4
ben          4
```

hana is on top, and that's right. But `backupadmin`, who created an account on a server and then **cleared the log**, is level with ben and dev, who did nothing at all. nate is ahead of both, for working at unusual hours.

Two things are wrong:

- **Not every signal says the same amount.** Clearing a log is worth more than ten late evenings.
- **Repeats count.** mira signed in at 16:00 five times, and the first week happened not to have that hour in it. That's one odd thing and not five.

## Step 4: points

```kql
//include _signals.kql
// What each signal is worth. An alert needs 25 points within 24 hours.
let Points = datatable(Signal: string, Points: long) [
    "new address", 5,
    "new client", 5,
    "new program", 5,
    "odd hour", 5,
    "failed sign-ins", 10,
    "rare program", 15,
    "server changed", 15,
    "new country", 20,
    "Office started a shell", 40,
    "log cleared", 40
];
let Worth = Signals | lookup kind=leftouter Points on Signal | extend Points = coalesce(Points, 0);
```

Where do the numbers come from? From a simple question about each signal: *how often does this happen when nothing is wrong?*

- **5** for things that happen every day to somebody.
- **10 to 20** for things that happen now and then, and always have to be explained.
- **40** for things that have hardly any innocent explanation. A Word document that starts PowerShell is one.

And the line is at 25. So one 40 is enough. A new country needs one more small thing. The small ones need five **different** kinds.

`coalesce(Points, 0)` is for a new signal that somebody adds to one file and forgets in the other. It then counts for nothing, but it does show up in step 6, where you'd notice.

## Step 5: any 24 hours

"Points per day" would be easy: `summarize ... by bin(Time, 1d)`. But an attack that starts at 23:30 and goes on until 1:00 would be cut in two at midnight, with half the points on each side. Attackers do like nights.

So look back 24 hours **from each signal**:

```kql
// The most points within any 24 hours, for each person. Every kind of signal counts once.
//include _points.kql
Worth
| distinct Person, End = Time
| join kind=inner (Worth | project Person, Time, Signal, Points) on Person
| where Time between (End - 24h .. End)
| summarize Points = max(Points) by Person, End, Signal
| summarize Score = sum(Points), Signals = array_sort_asc(make_set(Signal)) by Person, End
| summarize arg_max(Score, End, Signals) by Person
| project Person, Score, Until = End, Signals
| sort by Score desc, Person asc
| take 9
```

```text
Person       Score  Until                 Signals
-----------  -----  --------------------  ---------------------------------------------------------------------
hana         65     2026-12-10T22:46:25Z  ["Office started a shell", "new program", "odd hour", "rare program"]
backupadmin  55     2026-12-12T01:21:59Z  ["log cleared", "server changed"]
kai          35     2026-12-09T04:14:51Z  ["new address", "new client", "new country", "odd hour"]
mira         25     2026-12-04T09:55:18Z  ["new address", "new country"]
farah        20     2026-12-11T22:00:09Z  ["failed sign-ins", "new address", "new client"]
nate         15     2026-12-09T03:26:15Z  ["new address", "new client", "odd hour"]
priya        15     2026-12-09T03:28:39Z  ["new address", "new client", "odd hour"]
vic          15     2026-12-09T03:35:41Z  ["new address", "new client", "odd hour"]
ana          10     2026-12-09T03:11:14Z  ["new address", "new client"]
```

Read it in steps:

1. Every signal is a possible **end** of a window. The `join` puts all signals of the same person next to it, and `where` keeps those from the 24 hours before.
2. The first `summarize` takes each **kind** of signal once. That's `max(Points)` by signal, so five rare programs count like one.
3. The second adds up the different kinds.
4. `arg_max` keeps the best window for each person, with the time and the signals that belong to it.

The four on top are the four real break-ins. Then there's a gap, and then the noise.

farah is just below the line with 20, and that's right as well. Somebody tried 38 passwords on that account ([K1](/tracks/kql-hunting/k01-password-spray-and-brute-force)) and **didn't get in**. K1's own rule reports that attack. This list answers a different question: who has probably been taken over?

> [!NOTE]
> The `join` compares each person's signals with each other. That's cheap for 106 rows, and for 100,000 as well, as long as no single person has thousands. Service accounts sometimes do. Leave out accounts with a huge number of signals, and look at those separately: something is wrong with them or with a rule.

## Step 6: why?

"kai: 35" is no use to the person who gets the alert. A score has to come with its reasons, or people will stop believing it:

```kql
// Everything that led to one person's score, in order
//include _points.kql
Worth
| where Person == "kai" and Time between (datetime(2026-12-08T04:14:51Z) .. 24h)
| sort by Time asc, Signal asc
| project Time, Signal, Points, Detail
```

```text
Time                  Signal       Points  Detail
--------------------  -----------  ------  ----------------------
2026-12-08T20:53:07Z  odd hour     5       20:00
2026-12-09T03:22:52Z  new address  5       203.0.113.45
2026-12-09T03:22:52Z  new client   5       python-requests/2.32.5
2026-12-09T03:22:52Z  new country  20      NL
2026-12-09T03:22:52Z  odd hour     5       03:00
2026-12-09T04:14:51Z  odd hour     5       04:00
```

This tells a story. At 03:22 a program written in Python signed in as kai, from the Netherlands, at an hour when kai has never worked. You'd phone kai after reading that. The first line, from the evening before, is just kai working late. The 24-hour window takes that in too, and it doesn't add anything because "odd hour" counts once.

And the alert, one for each person, at the moment when the line was crossed:

```kql
// One alert for each person who crosses the line: when it happened, and what had been seen by then
//include _points.kql
let line = 25;
Worth
| distinct Person, End = Time
| join kind=inner (Worth | project Person, Time, Signal, Points) on Person
| where Time between (End - 24h .. End)
| summarize Points = max(Points) by Person, End, Signal
| summarize Score = sum(Points), Signals = array_sort_asc(make_set(Signal)) by Person, End
| where Score >= line
| summarize arg_min(End, Score, Signals) by Person
| project Crossed = End, Person, Score, Signals
| sort by Crossed asc
```

```text
Crossed               Person       Score  Signals
--------------------  -----------  -----  --------------------------------------------------------
2026-12-04T09:55:18Z  mira         25     ["new address", "new country"]
2026-12-09T03:22:52Z  kai          35     ["new address", "new client", "new country", "odd hour"]
2026-12-10T14:21:26Z  hana         40     ["Office started a shell"]
2026-12-12T01:21:59Z  backupadmin  55     ["log cleared", "server changed"]
```

`arg_min(End, ...)` takes the **first** window over the line. For hana, that's 14:21:26, the second when Word started PowerShell. It's 21 seconds before the first download.

## Step 7: what the numbers can't tell you

Four names, all of them right, and no false alarm. Be careful with that.

- **There was a fifth.** In [K5](/tracks/kql-hunting/k05-ssh-on-linux) somebody got into the account `deploy` on a Linux server. It isn't on this list and it never could be, because no signal reads `Syslog`. A score of 0 can mean "nothing odd" or "nobody's looking". Write down what your signals **don't** cover. The challenge below closes this gap.
- **We knew the answers.** The points were chosen by people who had already solved K1 to K5. With your own data, you'll be wrong at first. Let it run for some weeks without alerting anyone, look at the top of the list every morning, and correct the points.
- **It's only as good as its signals.** An attacker with a stolen password, from the same country, in working hours and with a normal browser gets 5 or 10 points. For that you need other signals, such as new devices or unusual downloads.
- **A score isn't a probability.** 50 isn't "twice as likely" as 25. It's an order in which to look at things.
- **It's about people.** This list says who works at night and from where. Your company should decide who may see it and how long it's kept, and people should know that it exists. In many countries that's the law.

> [!INTERVIEW]
> *"Your team gets 500 alerts a day and looks at 50. What do you do?"* One good answer is this lesson: turn the weak alerts into signals, add them up by person or by machine, and alert on the sum. Then say what you'd measure, for example how many alerts led to real work before and after.

## Practice

**1.** Points could come from the data: the rarer a signal, the more it's worth. There are 320 pairs of a person and a day in the sign-in log. Give each signal the base-2 logarithm of "320 divided by the number of person-days with this signal". Does that make a better list?

:::hint
Replace the table in `_points.kql` with a query on `Signals`. `dcount(strcat(Person, startofday(Time)))` counts person-days.
:::

:::solution
```kql
let PeopleDays = 320.0;
let Points = Signals
    | summarize Days = dcount(strcat(Person, startofday(Time))) by Signal
    | project Signal, Points = tolong(round(log2(PeopleDays / Days)));
let Worth = Signals | lookup kind=leftouter Points on Signal;
```

```text
Person      | Score
------------+------
hana        |    24
kai         |    19
backupadmin |    16
farah       |    16
mira        |    12
nate        |    12
priya       |    12
```

It's quick, and nobody has to argue about numbers. But farah is now level with `backupadmin`, and mira, whose account was really stolen, is level with two people who did nothing. **Rare isn't the same as bad.** The data knows how unusual a cleared log is. It doesn't know what it means. Use the logarithm as a first suggestion, and then let somebody with experience correct it.
:::

**2.** A patient attacker does one small thing every two days and never gets over the line. Change the score so that older signals still count, but less and less.

:::hint
A **half-life**: after 3 days, a signal is worth half. `exp2(-x)` halves for every 1 in `x`.
:::

:::solution
```kql
let halflife = 3d;
Worth
| distinct Person, End = Time
| join kind=inner (Worth | project Person, Time, Signal, Points) on Person
| where Time <= End
| summarize Points = max(Points * exp2(-((End - Time) / halflife))) by Person, End, Signal
| summarize Score = round(sum(Points), 1) by Person, End
| summarize arg_max(Score, End) by Person
| project Person, Score, Until = End
| sort by Score desc, Person asc
| take 8
```

```text
Person      | Score | Until
------------+-------+---------------------
hana        |  67.1 | 2026-12-10T14:21:47Z
backupadmin |    55 | 2026-12-12T01:21:59Z
kai         |  38.9 | 2026-12-09T03:22:52Z
mira        |    25 | 2026-12-04T09:55:18Z
farah       |  21.9 | 2026-12-11T22:00:09Z
```

There's no window any more, only a weight that shrinks. The order is the same and the scores go up a little, since old things still count. In a real table with years of data, add `Time > End - 30d`, so that the `join` stays small.
:::

**3.** mira is on a business trip in Brazil, and it's in the calendar. Should you take the "new country" signal out for mira?

:::answer
Not the signal, but perhaps its points for these days, and only for Brazil. Keep a list with a person, a country and an **end date**, and join it in `_points.kql`. An exception without an end stays for ever. And one for "mira, any country" would hide the attacker who signs in from somewhere else during the trip.
:::

## Project solution

> [!PROJECT]
> **k12-risk**: ten signals from three tables, a table of points, five hunts, and a check.

:::solution Project solution
```text
k12-risk/
├── hunts/
│   ├── _signals.kql
│   ├── _points.kql
│   ├── 01-how-often.kql
│   ├── 02-just-counting.kql
│   ├── 03-score.kql
│   ├── 04-why.kql
│   └── 05-alerts.kql
├── run.py
├── check.sh
└── expected.txt
```

`_points.kql` and the five hunts are shown in full above. `hunts/_signals.kql`:

```kql
// Signals: small things that are a little odd. One row each: Time, Person, Signal, Detail
let learn = 3d;
let person = (name: string) { tolower(extract(@"([^\\@]+)(@|$)", 1, name)) };
let SignIns = SigninLogs
    | extend Person = person(UserPrincipalName), Worked = ResultType == "0";
let Since = SignIns | summarize Start = min(TimeGenerated) by Person;
let NewAddress = SignIns
    | summarize Time = min(TimeGenerated) by Person, Detail = IPAddress
    | join kind=inner Since on Person
    | where Time > Start + learn
    | project Time, Person, Signal = "new address", Detail;
let NewCountry = SignIns
    | where Worked
    | summarize Time = min(TimeGenerated) by Person, Detail = Location
    | join kind=inner Since on Person
    | where Time > Start + learn
    | project Time, Person, Signal = "new country", Detail;
let NewClient = SignIns
    | summarize Time = min(TimeGenerated) by Person, Detail = UserAgent
    | join kind=inner Since on Person
    | where Time > Start + learn
    | project Time, Person, Signal = "new client", Detail;
let Failures = SignIns
    | where ResultType !in ("0", "50140")
    | summarize Time = min(TimeGenerated), Tries = count() by Person, bin(TimeGenerated, 1h)
    | where Tries >= 2
    | project Time, Person, Signal = "failed sign-ins", Detail = strcat(Tries, " in an hour");
let OddHour = SignIns
    | where Worked
    | extend Hour = bin(TimeGenerated, 1h), HourOfDay = hourofday(TimeGenerated)
    | join kind=leftanti (
        SignIns
        | join kind=inner Since on Person
        | where TimeGenerated <= Start + 7d
        | distinct Person, HourOfDay = hourofday(TimeGenerated)
      ) on Person, HourOfDay
    | summarize Time = min(TimeGenerated) by Person, Hour
    | project Time, Person, Signal = "odd hour", Detail = format_datetime(Hour, "HH:mm");
let Programs = DeviceProcessEvents
    | extend Person = person(AccountName), Program = tolower(FileName), Parent = tolower(InitiatingProcessFileName);
let DeviceSince = DeviceProcessEvents | summarize Start = min(Timestamp) by DeviceName;
let NewProgram = Programs
    | summarize Time = min(Timestamp), Person = take_any(Person) by DeviceName, Program
    | join kind=inner DeviceSince on DeviceName
    | where Time > Start + learn
    | project Time, Person, Signal = "new program", Detail = Program;
let RareProgram = Programs
    | summarize Devices = dcount(DeviceName), Time = min(Timestamp), Person = take_any(Person) by Program
    | where Devices == 1
    | project Time, Person, Signal = "rare program", Detail = Program;
let OfficeShell = Programs
    | where Parent in ("winword.exe", "excel.exe", "outlook.exe") and Program in ("powershell.exe", "cmd.exe", "wscript.exe")
    | project Time = Timestamp, Person, Signal = "Office started a shell", Detail = strcat(Parent, " > ", Program);
let ServerChanges = SecurityEvent
    | where EventID in (4720, 4732, 4698, 1102)
    | project Time = TimeGenerated, Person = person(Account), Signal = iff(EventID == 1102, "log cleared", "server changed"), Detail = Activity;
let Signals = union NewAddress, NewCountry, NewClient, Failures, OddHour, NewProgram, RareProgram, OfficeShell, ServerChanges;
```

`run.py`:

```python
"""run.py [CLUSTER_URL DATABASE]: run every hunt in hunts/ and print its result. Needs azure-kusto-data."""
import json
import re
import sys
from pathlib import Path

from azure.kusto.data import KustoClient, KustoConnectionStringBuilder

HERE = Path(__file__).resolve().parent


def read(path, seen):
    """A .kql file with its //include lines filled in, each file once."""
    if path in seen:
        return ""
    seen.add(path)
    return re.sub(r"^//include (\S+)$", lambda m: read(path.parent / m[1], seen), path.read_text(encoding="utf-8"), flags=re.M)


def show(value):
    return json.dumps(value) if isinstance(value, list) else str(value)


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    database = sys.argv[2] if len(sys.argv) > 2 else "NetDefaultDB"
    client = KustoClient(KustoConnectionStringBuilder.with_no_authentication(url))
    for path in sorted(HERE.glob("hunts/[0-9]*.kql")):
        table = client.execute(database, read(path, set())).primary_results[0]
        rows = [[c.column_name for c in table.columns], *([show(v) for v in row] for row in table.raw_rows)]
        widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
        rows.insert(1, ["-" * w for w in widths])
        print(f"== {path.stem}")
        for row in rows:
            print("  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip())
        print()


main()
```

`check.sh`:

```bash
#!/bin/sh
# check.sh: do the hunts still give the expected answers? PYTHON=... sh check.sh [CLUSTER_URL DATABASE]
set -eu
cd "$(dirname "$0")"
"${PYTHON:-python3}" run.py "$@" > actual.txt
if diff -u expected.txt actual.txt; then
    echo "✓ all five hunts give the expected answers"
else
    echo "✗ some results differ (see the diff above)"
    exit 1
fi
```

`expected.txt` is the output of `python run.py`, and it's what you see under each hunt. Make it yourself once you've compared it with this page:

```text
$ python run.py > expected.txt
$ sh check.sh
✓ all five hunts give the expected answers
```
:::

> [!CHALLENGE]
> Close the gap: add signals for the Linux servers, so that `deploy` appears on the list too. K5 has the queries for reading sshd's messages, and K8 has one for "signed in with a method that this account had never used". `deploy` is an account that several people use. Who should get the alert? Decide on the points **before** you look at who else the new signals find.

## Quick reference

| Need | Use |
|---|---|
| Signals from many tables | the same columns from each, then `union` |
| A name without its domain | `extract(@"([^\\@]+)(@\|$)", 1, name)` |
| First time for this person | `summarize min(Time) by Person, Detail` |
| Things without a match | `join kind=leftanti` |
| A small table inside a query | `datatable(Signal: string, Points: long) [...]` |
| Add a column from a small table | `lookup kind=leftouter` |
| The last 24 hours before each row | `join` with itself, then `where Time between (End - 24h .. End)` |
| The row with the highest value | `summarize arg_max(Score, *) by Person` |
| Halve with age | `exp2(-(age / halflife))` |

## Self-check

**Q1.** Why isn't "signed in from a new address" an alert?

:::answer
It happens all the time for harmless reasons: a hotel, a new phone, a new office. By itself it says almost nothing. Together with other things that are unusual for the same person, it helps.
:::

**Q2.** Why does each kind of signal count only once in a window?

:::answer
Otherwise something harmless that repeats, such as ten late sign-ins, would outweigh something serious that happens once. Different kinds of evidence say more than the same one again.
:::

**Q3.** What goes wrong if you add up points by calendar day?

:::answer
An attack around midnight is split between two days, and neither half may reach the line. Looking back from each signal has no such edge.
:::

**Q4.** farah was attacked and gets no alert here. Is that a mistake?

:::answer
No. The attacker never got in, and this list is about accounts that have probably been taken over. The attack itself is the job of K1's brute-force rule. Two rules with different questions are better than one that tries to answer both.
:::
