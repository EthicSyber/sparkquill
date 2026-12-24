---
title: "F3.4: One case"
group: "Level 3: Engine (sparktrail)"
summary: Let every rule write its findings in one form, link the ones that belong together into cases, and keep one busy machine from gluing the whole company into a single one.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

An evening on one page:

```text
$ python trail.py ask ask/story.kql
Story
----------------------------------------------------------------------
12-22 13:17  ws-21  powershell.exe -enc SQBFAFgA, on 1 of all machines
12-22 13:18  ws-21  calls 198.51.100.50 about every 626 s, 92 times
12-22 19:13  srv-03  a good login from ws-21 after 9 failed ones
12-22 19:16  srv-03  updater64, on 2 of all machines
12-22 19:51  srv-09  svc-deploy comes from srv-03 for the first time
12-22 19:53  srv-09  updater64, on 2 of all machines
12-22 20:40  srv-12  svc-deploy comes from srv-09 for the first time
12-22 20:45  srv-12  ntdsutil.exe, on 1 of all machines
12-22 20:54  srv-12  1161 MB to 198.51.100.60
```

Nobody wrote this story down. Six rules looked at three days, each of them for itself, and found 23 things. The engine saw that nine of them hang together.

## What you'll learn

- One form for the findings of all rules
- Cases as *connected components* of a graph
- Why some things mustn't connect anything
- When `prev()` looks at the wrong row

## Step 1: findings

Until now, each function has had its own columns. To link their results, you need one form for all: a time, a machine, a sentence for people, and a list of the **things** that it's about. A thing is a machine, an account, an address or a program.

```kql
// Every rule says what it found (What) and which machines, accounts and addresses it's about
// (Things). The events have to start a day earlier than the time you ask about, because "never
// before" needs a before.
.create-or-alter function with (docstring = "What the rules say, one line for each finding")
Findings(T: (Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string,
             Detail: string), since: datetime) {
    let Servers = T | where Kind == "login" | distinct Host;
    union
        (T
            | invoke BrokenIn()
            | join kind=inner (T | project Id, User) on Id
            | project At, Rule = "broken in", Host, Things = pack_array(Host, Peer, User),
                What = strcat("a good login from ", Peer, " after ", Failures, " failed ones")),
        (T
            | invoke Beats()
            | where Machines <= 2
            | project At = First, Rule = "beat", Host, Things = pack_array(Host, Peer),
                What = strcat("calls ", Peer, " about every ", Every, " s, ", Times, " times")),
        (T
            | where Kind in ("process", "service")
            | summarize arg_min(At, User) by Kind, Detail, Host
            | as FirstRuns
            | join kind=inner (
                FirstRuns | summarize Machines = count() by Kind, Detail | where Machines <= 3
                ) on Kind, Detail
            | project At, Rule = strcat("rare ", Kind), Host,
                Things = pack_array(Host, User, Detail),
                What = strcat(Detail, ", on ", Machines, " of all machines")),
        (T
            | where Kind == "login" and Peer in (Servers)
            | summarize At = min(At) by Peer, Host, User
            | project At, Rule = "new way", Host, Things = pack_array(Host, Peer, User),
                What = strcat(User, " comes from ", Peer, " for the first time")),
        (T
            | where Kind == "connection" and Detail endswith " MB"
            | extend Megabytes = tolong(extract("[0-9]+", 0, Detail))
            | summarize At = min(At), Sent = sum(Megabytes) by Host, User, Peer
            | where Sent >= 500
            | project At, Rule = "big upload", Host, Things = pack_array(Host, User, Peer),
                What = strcat(Sent, " MB to ", Peer))
    | where At >= since
    | order by At asc, Host asc, Rule asc, What asc
    | extend Id = row_number()
    | project Id, At, Rule, Host, Things, What
}
```

Three new and simple rules join the old ones:

- **rare process** and **rare service**: something that runs on three machines at most
- **new way**: an account goes from one server to another for the first time
- **big upload**: at least 500 MB to one address

Each of them alone would be a bad alarm. People do try out new programs. Look at the whole list:

```text
$ python trail.py ask ask/findings.kql
Id  At                   Rule          Host    What
--  -------------------  ------------  ------  --------------------------------------------------
 1  2026-12-22 09:01:00  broken in     srv-05  a good login from ws-33 after 7 failed ones
 2  2026-12-22 11:30:00  rare service  srv-07  backup-test, on 1 of all machines
 3  2026-12-22 13:17:51  rare process  ws-21   powershell.exe -enc SQBFAFgA, on 1 of all machines
 4  2026-12-22 13:18:20  beat          ws-21   calls 198.51.100.50 about every 626 s, 92 times
 5  2026-12-22 19:13:30  broken in     srv-03  a good login from ws-21 after 9 failed ones
 6  2026-12-22 19:16:00  rare service  srv-03  updater64, on 2 of all machines
 7  2026-12-22 19:51:00  new way       srv-09  svc-deploy comes from srv-03 for the first time
 8  2026-12-22 19:53:00  rare service  srv-09  updater64, on 2 of all machines
 9  2026-12-22 20:40:00  new way       srv-12  svc-deploy comes from srv-09 for the first time
10  2026-12-22 20:45:00  rare process  srv-12  ntdsutil.exe, on 1 of all machines
11  2026-12-22 20:54:00  big upload    srv-12  1161 MB to 198.51.100.60
12  2026-12-23 09:23:55  new way       srv-07  admin-kai comes from srv-02 for the first time
13  2026-12-23 09:29:21  new way       srv-11  admin-kai comes from srv-02 for the first time
14  2026-12-23 09:42:17  new way       srv-03  admin-kai comes from srv-02 for the first time
15  2026-12-23 10:03:00  rare process  ws-44   wireshark.exe, on 1 of all machines
16  2026-12-23 10:52:24  new way       srv-12  admin-kai comes from srv-02 for the first time
17  2026-12-23 11:11:32  new way       srv-05  admin-kai comes from srv-02 for the first time
18  2026-12-23 11:24:17  new way       srv-09  admin-kai comes from srv-02 for the first time
19  2026-12-23 12:30:56  new way       srv-08  admin-kai comes from srv-02 for the first time
20  2026-12-23 14:46:49  new way       srv-01  admin-kai comes from srv-02 for the first time
21  2026-12-23 15:23:42  new way       srv-10  admin-kai comes from srv-02 for the first time
22  2026-12-23 15:25:15  new way       srv-04  admin-kai comes from srv-02 for the first time
23  2026-12-23 15:48:47  new way       srv-06  admin-kai comes from srv-02 for the first time
```

23 lines for two days. In a real company, it would be 23,000, and nobody would read them. The sentence that you want to say isn't "a rare service", but "a rare service **on the server where somebody had just guessed a password**".

> [!NOTE]
> "For the first time" needs a time before. The three days include Monday, and the question is only about Tuesday and Wednesday. Without that day, every way would be new.

## Step 2: what hangs together?

Two findings belong together if they name the same thing, and if there are no more than twelve hours between them. And if A belongs to B, and B to C, then all three are one case, even if A and C have nothing in common. That's how you get from a laptop to `srv-12`, which it has never talked to.

In a graph, the findings are the nodes, and each shared thing is an edge. A **connected component** is everything that you can reach from one node:

```kql
// A finding names things: machines, accounts, addresses. Two findings with the same thing, close
// in time, belong together.
.create-or-alter function with (docstring = "Findings that hang together become one case")
Cases(F: (Id: long, At: datetime, Host: string, Things: dynamic),
      within: timespan = 12h, busy: long = 4) {
    let Named = F
        | mv-expand Thing = Things to typeof(string)
        | distinct Id, At, Host, Thing;
    let Everywhere = Named  // such things connect nothing
        | summarize Hosts = count_distinct(Host) by Thing
        | where Hosts > busy
        | project Thing;
    let Links = Named
        | where Thing !in (Everywhere)
        | order by Thing asc, At asc, Id asc
        // prev() has to come before any filter
        | extend From = prev(Id), Close = Thing == prev(Thing) and At - prev(At) <= within
        | where Close
        | project From, To = Id;
    Links
    | make-graph From --> To with (F | project Id) on Id
    | graph-mark-components with_component_id = Part
    | graph-to-table nodes
    | join kind=inner (F | project Id) on Id
    | summarize Findings = make_set(Id) by Part
    | extend Case = tolong(array_sort_asc(Findings)[0])
    | mv-expand Id = Findings to typeof(long)
    | project Case, Id
}
```

- `mv-expand` makes one row for each thing in each finding.
- Not everybody has to be linked with everybody. Sorted by thing and time, a link to the **one before** is enough. For a thing with a thousand findings, that's 999 links instead of half a million.
- `graph-mark-components` gives each node the number of its part. These numbers mean nothing and can change, so the case gets the number of its first finding.

```text
$ python trail.py ask ask/cases.kql
Case  Rules  Findings  Starts               Ends                 Machines
----  -----  --------  -------------------  -------------------  --------
   3      6         9  2026-12-22 13:17:51  2026-12-22 20:54:00         4
   1      1         1  2026-12-22 09:01:00  2026-12-22 09:01:00         1
   2      1         1  2026-12-22 11:30:00  2026-12-22 11:30:00         1
  12      1         1  2026-12-23 09:23:55  2026-12-23 09:23:55         1
  13      1         1  2026-12-23 09:29:21  2026-12-23 09:29:21         1
  14      1         1  2026-12-23 09:42:17  2026-12-23 09:42:17         1
  15      1         1  2026-12-23 10:03:00  2026-12-23 10:03:00         1
  16      1         1  2026-12-23 10:52:24  2026-12-23 10:52:24         1
  17      1         1  2026-12-23 11:11:32  2026-12-23 11:11:32         1
  18      1         1  2026-12-23 11:24:17  2026-12-23 11:24:17         1
  19      1         1  2026-12-23 12:30:56  2026-12-23 12:30:56         1
  20      1         1  2026-12-23 14:46:49  2026-12-23 14:46:49         1
  21      1         1  2026-12-23 15:23:42  2026-12-23 15:23:42         1
  22      1         1  2026-12-23 15:25:15  2026-12-23 15:25:15         1
  23      1         1  2026-12-23 15:48:47  2026-12-23 15:48:47         1
```

One case has six **different** kinds of evidence, and the others have one each. `Stories` puts them in this order, and that's a good order for working through them. Ten findings of the same kind often come from one harmless habit. Six different ones hardly do.

## Break it: the glue

There's a line about things that are `Everywhere`. Here's what happens without it, and with a day between findings instead of twelve hours:

```kql
Events
| invoke Findings(datetime(2026-12-22))
| invoke Cases(within = 24h, busy = 1000)
| summarize Findings = count() by Case
| order by Findings desc
```

```text
Case  Findings
----  --------
   2        21
   1         1
  15         1
```

On Wednesday, `admin-kai` worked from `srv-02` instead of `srv-01`, and went to eleven servers from there. That's eleven findings, all with `admin-kai` and `srv-02` in them, so they hang together. Three of these servers had been visited by the attacker the evening before. Now 21 of 23 findings are one case. It contains the attack, but it says nothing any more.

Every network has machines, accounts and addresses that are connected with everything: the update server, the scanner, the backup account. They're the glue, and with enough of it, all of your findings are one single case, every day.

`busy = 4` says: a thing that turns up on more than four machines doesn't connect. The price is visible in the list of cases above. The eleven findings about `admin-kai` really do belong together, and now they're eleven cases.

> [!PITFALL]
> An attacker who's on more than four machines with the same account becomes "busy" too, and their case falls apart. So don't use the limit alone. An account like `admin-kai` can be on a list that a person keeps, and then the limit for all others can be higher.

## Step 3: the judge finds a neighbor

The first draft of `Cases` had these lines:

```kql
| order by Thing asc, At asc, Id asc
| where Thing == prev(Thing) and At - prev(At) <= within
| project From = prev(Id), To = Id;
```

It looks like the good version. Do you see it?

```text
$ python trail.py try break/5-neighbor.kql
deployed break/5-neighbor.kql
$ python trail.py judge
Beats: 2000 worlds, 1373 with something to find, 0 disagreements
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Cases: 2000 worlds, 2000 with something to find, 1376 disagreements
     1  02:35:00  a  ['a', 'e']
     2  03:04:00  a  ['a', 'b']
    engine: [(1, 1), (2, 2)]
    judge:  [(1, 1), (1, 2)]
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
```

Both findings are about `a`, there are 29 minutes between them, and they aren't linked. `prev()` looks at the row before **at the place where it stands**. In the last line, that's after the `where`, and the row that it wants was thrown away by this very `where`. So the finding was linked with some other row, or with none.

The rule is short: **use `prev()` and `next()` in an `extend`, before you filter**. The good version has exactly that:

```kql
| order by Thing asc, At asc, Id asc
// prev() has to come before any filter
| extend From = prev(Id), Close = Thing == prev(Thing) and At - prev(At) <= within
| where Close
| project From, To = Id;
```

```text
$ python trail.py deploy
deployed
$ python trail.py judge
Beats: 2000 worlds, 1373 with something to find, 0 disagreements
BrokenIn: 2000 worlds, 89 with something to find, 0 disagreements
Cases: 2000 worlds, 2000 with something to find, 0 disagreements
Reach: 2000 worlds, 1296 with something to find, 0 disagreements
```

With real data, you'd hardly have noticed. The attack would have come out in two or three pieces, and you'd have believed that there are two or three attackers.

The judge for this one is ten lines long. Everybody begins as a case of their own. Then it goes through all pairs, and the smaller number wins, until nothing changes any more:

```python
case = {e["Id"]: e["Id"] for e in events}  # everybody starts alone
changed = True
```

```text
$ python trail.py test
15 tests, 0 failed
```

## Practice

**1.** Read the story at the top again. On which machine did it begin, and what don't you know about that?

:::answer
It began on `ws-21`, on Tuesday at 13:17, with an encoded command in PowerShell. You don't know how it got there. Just before, somebody opened Word on this laptop, as you'll see in `Events`. But Word runs on every laptop, so no rule said a word about it. A story like this is where your work begins: go to the first line, and look at everything that happened in the five minutes before.
:::

**2.** `Findings` has a rule for guessed passwords and one for uploads, but nobody looks at the time of day. Add a rule `at night` for logins on servers between 22:00 and 5:00. What do you put into `Things`?

:::solution
```kql
        (T
            | where Kind == "login" and hourofday(At) !between (5 .. 21)
            | project At, Rule = "at night", Host, Things = pack_array(Host, Peer, User),
                What = strcat(User, " logs in from ", Peer, " at night")),
```

The machines on both sides and the account. Don't put the rule's own name in, and nothing like "night". That would be a thing that all these findings have in common, and it would glue them together.
:::

**3.** The order of cases counts different rules, and all of them count the same. Is that right?

:::answer
It's simple, and everybody can check it. A password database that was copied weighs more than a rare program, of course, so many products give points. But where do the points come from? Usually from a feeling, and then somebody turns the numbers until yesterday's case is on top. Begin with counting. In F4.4 you'll see how to find out whether something else is better.
:::

## The files

:::solution functions/40-findings.kql
```kql
// Every rule says what it found (What) and which machines, accounts and addresses it's about
// (Things). The events have to start a day earlier than the time you ask about, because "never
// before" needs a before.
.create-or-alter function with (docstring = "What the rules say, one line for each finding")
Findings(T: (Id: long, At: datetime, Host: string, User: string, Kind: string, Peer: string,
             Detail: string), since: datetime) {
    let Servers = T | where Kind == "login" | distinct Host;
    union
        (T
            | invoke BrokenIn()
            | join kind=inner (T | project Id, User) on Id
            | project At, Rule = "broken in", Host, Things = pack_array(Host, Peer, User),
                What = strcat("a good login from ", Peer, " after ", Failures, " failed ones")),
        (T
            | invoke Beats()
            | where Machines <= 2
            | project At = First, Rule = "beat", Host, Things = pack_array(Host, Peer),
                What = strcat("calls ", Peer, " about every ", Every, " s, ", Times, " times")),
        (T
            | where Kind in ("process", "service")
            | summarize arg_min(At, User) by Kind, Detail, Host
            | as FirstRuns
            | join kind=inner (
                FirstRuns | summarize Machines = count() by Kind, Detail | where Machines <= 3
                ) on Kind, Detail
            | project At, Rule = strcat("rare ", Kind), Host,
                Things = pack_array(Host, User, Detail),
                What = strcat(Detail, ", on ", Machines, " of all machines")),
        (T
            | where Kind == "login" and Peer in (Servers)
            | summarize At = min(At) by Peer, Host, User
            | project At, Rule = "new way", Host, Things = pack_array(Host, Peer, User),
                What = strcat(User, " comes from ", Peer, " for the first time")),
        (T
            | where Kind == "connection" and Detail endswith " MB"
            | extend Megabytes = tolong(extract("[0-9]+", 0, Detail))
            | summarize At = min(At), Sent = sum(Megabytes) by Host, User, Peer
            | where Sent >= 500
            | project At, Rule = "big upload", Host, Things = pack_array(Host, User, Peer),
                What = strcat(Sent, " MB to ", Peer))
    | where At >= since
    | order by At asc, Host asc, Rule asc, What asc
    | extend Id = row_number()
    | project Id, At, Rule, Host, Things, What
}
```
:::

:::solution functions/50-cases.kql
```kql
// A finding names things: machines, accounts, addresses. Two findings with the same thing, close
// in time, belong together.
.create-or-alter function with (docstring = "Findings that hang together become one case")
Cases(F: (Id: long, At: datetime, Host: string, Things: dynamic),
      within: timespan = 12h, busy: long = 4) {
    let Named = F
        | mv-expand Thing = Things to typeof(string)
        | distinct Id, At, Host, Thing;
    let Everywhere = Named  // such things connect nothing
        | summarize Hosts = count_distinct(Host) by Thing
        | where Hosts > busy
        | project Thing;
    let Links = Named
        | where Thing !in (Everywhere)
        | order by Thing asc, At asc, Id asc
        // prev() has to come before any filter
        | extend From = prev(Id), Close = Thing == prev(Thing) and At - prev(At) <= within
        | where Close
        | project From, To = Id;
    Links
    | make-graph From --> To with (F | project Id) on Id
    | graph-mark-components with_component_id = Part
    | graph-to-table nodes
    | join kind=inner (F | project Id) on Id
    | summarize Findings = make_set(Id) by Part
    | extend Case = tolong(array_sort_asc(Findings)[0])
    | mv-expand Id = Findings to typeof(long)
    | project Case, Id
}
```
:::

:::solution functions/60-stories.kql
```kql
.create-or-alter function with (docstring = "One line for each case, the strongest first")
Stories(F: (Id: long, At: datetime, Rule: string, Host: string, Things: dynamic, What: string)) {
    F
    | invoke Cases()
    | join kind=inner F on Id
    | order by Case asc, At asc, Id asc
    | extend Line = strcat(format_datetime(At, "MM-dd HH:mm"), "  ", Host, "  ", What)
    | summarize Rules = count_distinct(Rule), Findings = count(), Starts = min(At), Ends = max(At),
        Machines = make_set(Host), Story = make_list(Line) by Case
    | order by Rules desc, Findings desc, Case asc
}
```
:::

:::solution judge/the_cases.py
```python
"""Cases: findings that name the same thing within the time belong together, and so does everything that hangs on them. A
thing that turns up on more than `busy` machines says nothing."""

NAME = "Cases"
COLUMNS = "Id: long, At: datetime, Host: string, Things: dynamic"
QUERY = "T | invoke Cases(within = 1h, busy = 2) | join kind=inner T on Id | project Host, Case, Id"


def world(rng) -> list[dict]:
    events = []
    for number in range(1, rng.randint(3, 9)):
        host = rng.choice("abcde")
        things = [host] + rng.sample("abcdexyz", rng.randint(0, 2))
        events.append({"Id": number, "At": rng.randint(0, 200) * 60, "Host": host, "Things": things})
    return events


def rename(name: str, value, world: str):
    if name == "Id":
        return int(world[:-1]) * 100 + value
    if name == "Things":
        return [world + thing for thing in value]
    return world + value if name == "Host" else value


def read(row: dict) -> tuple[str, tuple]:
    return row["Host"].split("/")[0], (row["Case"] % 100, row["Id"] % 100)


def judge(events: list[dict], within: int = 3600, busy: int = 2) -> set[tuple]:
    hosts: dict[str, set[str]] = {}
    for e in events:
        for thing in e["Things"]:
            hosts.setdefault(thing, set()).add(e["Host"])
    case = {e["Id"]: e["Id"] for e in events}  # everybody starts alone
    changed = True
    while changed:
        changed = False
        for a in events:
            for b in events:
                shared = [t for t in a["Things"] if t in b["Things"] and len(hosts[t]) <= busy]
                if shared and abs(a["At"] - b["At"]) <= within and case[a["Id"]] < case[b["Id"]]:
                    case[b["Id"]] = case[a["Id"]]  # the smaller number wins, until nothing changes any more
                    changed = True
    return {(number, id) for id, number in case.items()}
```
:::

:::solution ask/cases.kql
```kql
Events
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| project Case, Rules, Findings, Starts, Ends, Machines = array_length(Machines)
```
:::

:::solution ask/findings.kql
```kql
Events
| invoke Findings(datetime(2026-12-22))
| project Id, At, Rule, Host, What
```
:::

:::solution ask/story.kql
```kql
Events
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| take 1
| mv-expand Story to typeof(string)
| project Story
```
:::

:::solution break/5-neighbor.kql
```kql
.create-or-alter function with (docstring = "Findings that hang together become one case")
Cases(F: (Id: long, At: datetime, Host: string, Things: dynamic),
      within: timespan = 12h, busy: long = 4) {
    let Named = F
        | mv-expand Thing = Things to typeof(string)
        | distinct Id, At, Host, Thing;
    let Everywhere = Named  // such things connect nothing
        | summarize Hosts = count_distinct(Host) by Thing
        | where Hosts > busy
        | project Thing;
    let Links = Named
        | where Thing !in (Everywhere)
        | order by Thing asc, At asc, Id asc
        | where Thing == prev(Thing) and At - prev(At) <= within
        | project From = prev(Id), To = Id;
    Links
    | make-graph From --> To with (F | project Id) on Id
    | graph-mark-components with_component_id = Part
    | graph-to-table nodes
    | join kind=inner (F | project Id) on Id
    | summarize Findings = make_set(Id) by Part
    | extend Case = tolong(array_sort_asc(Findings)[0])
    | mv-expand Id = Findings to typeof(long)
    | project Case, Id
}
```
:::

:::solution tests/40-cases.kql
```kql
// test: a chain of findings is one case
datatable(Id: long, At: datetime, Host: string, Things: dynamic) [
    1, datetime(2026-01-01 01:00), "a", dynamic(["a", "x"]),
    2, datetime(2026-01-01 02:00), "b", dynamic(["b", "x"]),
    3, datetime(2026-01-01 03:00), "c", dynamic(["c", "b"]),
    4, datetime(2026-01-01 03:00), "d", dynamic(["d"])]
| invoke Cases()
| where Case != iff(Id <= 3, 1, 4)

// test: what is everywhere connects nothing
range Id from 1 to 9 step 1
| extend Host = strcat("ws-", Id)
| project Id, At = datetime(2026-01-01), Host, Things = pack_array(Host, "srv-everywhere")
| invoke Cases()
| where Case != Id

// test: the same machine again, days later, is another case
datatable(Id: long, At: datetime, Host: string, Things: dynamic) [
    1, datetime(2026-01-01), "a", dynamic(["a"]),
    2, datetime(2026-01-03), "a", dynamic(["a"])]
| invoke Cases()
| where Case != Id

// test: every finding is in exactly one case
let F = Events | invoke Findings(datetime(2026-12-22));
F
| join kind=leftouter (F | invoke Cases() | summarize Cases = count() by Id) on Id
| where Cases != 1

// test: the attack is one case, and nothing innocent is in it
Events
| invoke Findings(datetime(2026-12-22))
| invoke Stories()
| take 1
| where Findings != 9 or tostring(array_sort_asc(Machines)) != '["srv-03","srv-09","srv-12","ws-21"]'
```
:::

Delete `break/4-percentile.kql`. It has done its job.

## Self-check

> [!CHECK]
> - What belongs into `Things`, and what doesn't?
> - How can two findings be in one case and have nothing in common?
> - What does a busy server do to the cases?
> - Where must `prev()` stand?

## Checkpoint

The engine tells a story. In F3.5 it meets a hundred companies, and one very small one that brings it to a halt.
