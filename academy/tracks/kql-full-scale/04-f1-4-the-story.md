---
title: "F1.4: The story of one day"
group: "Level 1: Solid (blazelens)"
summary: Cut a day into visits at its pauses and not at the full hour, press a hundred events into a page that a person can read, and find the one who was in two places at once.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, blue-team, threat-hunting]
---
## What you'll build

Mira's Thursday, from six logs, on one page:

```text
$ python lens.py ask ask/story.kql
From   Till   Place              What                                         Times      MB  Proof
-----  -----  -----------------  -------------------------------------------  -----  ------  -----
08:18  12:38  office             api call GetObject                               5     0.0   1511
08:27  12:36  office             connections out                                 23     1.0   1516
08:56  11:58  office             api call ListObjects                             3     0.0   1527
09:19  10:55  office             login as mira on srv-file01                      4     0.0   1547
09:24  09:24  office             api call PutObject                               1     0.0   1552
13:26  16:33  office             connections out                                 16     0.6   1736
13:29  15:43  office             login as mira on srv-file01                      3     0.0   1739
14:01  14:04  vpn 198.51.100.77  login failed as administrator on srv-file01      4     0.0   1756
14:01  14:05  vpn 198.51.100.77  login failed as svc-backup on srv-file01        10     0.0   1758
14:04  14:04  198.51.100.77      api call ListBuckets                             1     0.0   1766
14:06  14:06  vpn 198.51.100.77  login as svc-backup on srv-file01                1     0.0   1772
14:07  14:07  office             login failed as mira on srv-file01               1     0.0   1774
14:11  14:11  vpn 198.51.100.77  login as deploy on web-01                        1     0.0   1776
14:15  14:29  198.51.100.77      api call GetObject                              40     0.0   1780
14:32  14:32  198.51.100.77      api call CreateAccessKey                         1     0.0   1832
14:43  15:07  vpn 198.51.100.77  connections out                                  5  1975.9   1838
14:43  14:43  office             api call PutObject                               1     0.0   1839
14:53  16:16  office             api call ListObjects                             2     0.0   1846
15:28  15:28  office             api call GetObject                               1     0.0   1874
```

`office` is a laptop at a desk, `vpn 198.51.100.77` is a tunnel from that address, and a bare address is the open internet. `Proof` is the number of the first line that says so.

## What you'll learn

- Cutting time at the pauses, with `prev()` and `row_cumsum()`
- Why `bin()` is the wrong tool for this
- Pressing many events into few lines without leaving any out
- Comparing stretches of time with each other
- Writing down what the data shows, and what it doesn't

## Step 1: everything a person did

A person shows up in two ways: by the address they had, or by their own account from outside. The cloud sees no inside address, only `Mira@corp.example.org` from somewhere on the internet.

```kql
let staff = People() | project Person;
Activity(from, till)
| where Feed !in ("vpn", "dhcp")
| invoke Who()
| extend Person = case(isnotempty(Person), Person, Account in (staff), Account, "")
| where isnotempty(Person)
| extend Place = case(isnotempty(Client), strcat("vpn ", Client),
                      isnotempty(Machine) or Source == "192.0.2.10", "office",
                      Source)
```

The order in `case` is a decision. The address comes first, because an account can be typed in by anybody who knows the password. When `svc-backup` logs in from Mira's tunnel, that's one of the deeds of Mira's tunnel.

## Step 2: cut at the pauses

People work in stretches. They come, do things, and stop. A **visit** is a row of events with no long pause between them:

```kql
.create-or-alter function with (
    docstring = "Cuts what a person did into visits, at every pause longer than gap"
)
Visits(T: (No: long, At: datetime, Person: string, Place: string), gap: timespan = 45m) {
    T
    | order by Person asc, Place asc, At asc, No asc
    | extend Fresh = Person != prev(Person) or Place != prev(Place) or At - prev(At) > gap
    | extend Visit = row_cumsum(toint(Fresh))
    | project-away Fresh
}
```

Three steps, and you can use them for anything that comes in groups:

1. Put the rows in order. After `order by`, functions such as `prev()` may look at the row before.
2. Mark every row that begins something new: another person, another place, or a pause that's too long.
3. Count the marks from the top. All rows of a visit get the same number.

> [!TIP]
> KQL has `row_window_session()`, which does steps 2 and 3 in one call. It also wants a longest length for a visit. Written out, you can see what happens, and you can add your own reasons for a cut, such as `Place`.

## Break it: cut by the clock

`bin(At, 1h)` is shorter, and it's what most people reach for. The stay in Mira's tunnel lasted for 85 minutes:

```kql
// One evening of work, cut by the clock and cut by its pauses
let evening = Deeds(datetime(2026-12-10 13:30), datetime(2026-12-10 16:00))
    | where Person == "mira" and Place startswith "vpn";
union
    (evening | summarize Pieces = dcount(bin(At, 1h)) | extend Way = "bin(At, 1h)"),
    (evening | summarize Pieces = dcount(bin(At, 10m)) | extend Way = "bin(At, 10m)"),
    (evening | invoke Visits() | summarize Pieces = dcount(Visit) | extend Way = "Visits()")
| project Way, Pieces
| order by Way asc
```

```text
$ python lens.py ask break/bins.kql
Way           Pieces
------------  ------
Visits()           1
bin(At, 10m)       5
bin(At, 1h)        2
```

One stay becomes two with hours, and five with ten minutes. The full hour means nothing to an attacker. If a rule says "ten failed logins within an hour", then five at 13:58 and five at 14:02 are no alarm. `bin()` is right for charts, where every column has to be equally wide. It's wrong for the question "what belongs together?"

## Step 3: few lines, nothing left out

```kql
| extend What = case(Kind == "connection", "connections out",
                     Kind startswith "api", strcat(Kind, " ", tostring(split(Detail, " ")[0])),
                     strcat(Kind, " as ", Account, " on ", Target))
| summarize From = min(At), Till = max(At), Times = count(), MB = round(sum(Bytes) / 1e6, 1),
            Proof = min(No) by Visit, Place, What
| order by From asc, What asc
| project From, Till, Place, What, Times, MB, Proof
```

40 downloads of 40 files are **one** thing that a person needs to know: "GetObject, 40 times, from 14:15 to 14:29". So the names of the files fall away, and what kind of thing it was stays.

Every short version hides something. So a test adds up `Times`, and compares it with the number of deeds. You may summarize, but you may not lose anything.

## Step 4: in two places at once

Read the page at the top again. At 14:07 somebody at Mira's desk mistypes her password on the file server. In the minutes around it, somebody in a tunnel from 198.51.100.77 gets in there as `svc-backup`. You can see it when you look at the right person on the right day. But the machine should find it, for everybody:

```kql
let stays = Holders()
    | extend Place = iff(Feed == "vpn", strcat("vpn ", Client), "office")
    | project Person, Place, From, Till;
stays
| join kind=inner stays on Person
| where strcmp(Place, Place1) < 0 and From < Till1 and From1 < Till
| summarize From = min(max_of(From, From1)),
            Till = max(min_of(Till, Till1))
    by Person, Place, OtherPlace = Place1, Began = From1
```

The table is joined with itself. Two stretches overlap when each one begins before the other one ends. That's the whole condition: `From < Till1 and From1 < Till`. People often write down four cases and forget one. And `strcmp(...) < 0` keeps each pair once, in place of "a with b" and "b with a".

```text
$ python lens.py ask ask/two-places.kql
Person  From                 Till                 Place   OtherPlace
------  -------------------  -------------------  ------  -----------------
mira    2026-12-10 13:55:00  2026-12-10 15:20:00  office  vpn 198.51.100.77
```

One line in a week, for eight people. No threshold, no list of bad addresses. It's simply not possible.

## Step 5: what do we know?

Now it can be written down, and each sentence has a line number behind it:

- On the 10th of December at 13:55 UTC, a tunnel was opened from 198.51.100.77 with Mira's password. Her laptop was in the office.
- From 14:01, there were 14 failed logins on the file server, and at 14:06 a good one as `svc-backup`, with remote desktop (line 1772).
- At 14:11 a login on the web server as `deploy`, **with a password**. Omar and Theo always use a key.
- From 14:15, 40 reports were downloaded from the cloud, and at 14:32 a new access key was made (line 1832).
- Between 14:43 and 15:07, 1,975.9 MB went to 198.51.100.200.

And what we **don't** know: how the password got out, whether the reports are what was sent, and what happened on the file server between 14:06 and 14:43. No log here can tell.

> [!PITFALL]
> The access key is still valid. Changing Mira's password doesn't change that, and neither does closing the tunnel. When you tell a story in order, look at each line and ask: is this over?

```text
$ python lens.py test
24 tests, 0 failed
```

## Practice

**1.** Check the sentence about the keys: who logs in on the web server with a password?

:::solution
```kql
Activity()
| where Feed == "sshd" and Kind == "login"
| invoke Who()
| summarize Logins = count() by Person, Account, Detail
| order by Person asc, Account asc
```

```text
Person  Account  Detail     Logins
------  -------  ---------  ------
mira    deploy   password        1
omar    deploy   publickey      16
omar    omar     publickey       7
theo    deploy   publickey       7
theo    theo     publickey       6
```

One single login with a password in the whole week. This would make a rule, and a better answer still is to turn passwords off on that server.
:::

**2.** A visit ends after a pause of 45 minutes. Why 45? Find out whether the number matters.

:::solution
Try several, and count the visits:

```kql
union
    (Deeds() | invoke Visits(15m) | summarize Visits = dcount(Visit) | extend Gap = "15 minutes"),
    (Deeds() | invoke Visits(30m) | summarize Visits = dcount(Visit) | extend Gap = "30 minutes"),
    (Deeds() | invoke Visits(45m) | summarize Visits = dcount(Visit) | extend Gap = "45 minutes"),
    (Deeds() | invoke Visits(60m) | summarize Visits = dcount(Visit) | extend Gap = "60 minutes"),
    (Deeds() | invoke Visits(90m) | summarize Visits = dcount(Visit) | extend Gap = "90 minutes")
| project Gap, Visits
| order by Gap asc
```

```text
Gap         Visits
----------  ------
15 minutes     574
30 minutes     227
45 minutes     133
60 minutes     108
90 minutes      85
```

It matters. There's no pause length at which the number stands still, since these people work without a clear rhythm. So a rule must not depend on the number of visits. `Story` only uses them to put lines together, and there any of these would do.
:::

**3.** `TwoPlaces()` found one case. Which honest situations would it report too, and what would you do about them?

:::answer
Somebody opens a tunnel in the office, out of habit. Or a laptop stays on the desk with a valid lease while its owner has gone home and works on another machine. The first one has the office's own address as `Client`, 192.0.2.10, so you can say in the query that this is no other place. The second one is real, and you can't tell it apart from an attack with this data. Then a person has to ask.
:::

## The files

:::solution functions/40-visits.kql
```kql
.create-or-alter function with (
    docstring = "Cuts what a person did into visits, at every pause longer than gap"
)
Visits(T: (No: long, At: datetime, Person: string, Place: string), gap: timespan = 45m) {
    T
    | order by Person asc, Place asc, At asc, No asc
    | extend Fresh = Person != prev(Person) or Place != prev(Place) or At - prev(At) > gap
    | extend Visit = row_cumsum(toint(Fresh))
    | project-away Fresh
}
```
:::

:::solution functions/41-deeds.kql
```kql
.create-or-alter function with (docstring = "Everything a person did, from inside or outside, under their own name or another")
Deeds(from: datetime = datetime(2000-01-01), till: datetime = datetime(2100-01-01)) {
    let staff = People() | project Person;
    Activity(from, till)
    | where Feed !in ("vpn", "dhcp")
    | invoke Who()
    | extend Person = case(isnotempty(Person), Person, Account in (staff), Account, "")
    | where isnotempty(Person)
    | extend Place = case(isnotempty(Client), strcat("vpn ", Client),
                          isnotempty(Machine) or Source == "192.0.2.10", "office",
                          Source)
}
```
:::

:::solution functions/42-story.kql
```kql
.create-or-alter function with (docstring = "What one person did, one line for each visit and kind of thing, in order")
Story(who: string, from: datetime, till: datetime, gap: timespan = 45m) {
    Deeds(from, till)
    | where Person == who
    | invoke Visits(gap)
    | extend What = case(Kind == "connection", "connections out",
                         Kind startswith "api", strcat(Kind, " ", tostring(split(Detail, " ")[0])),
                         strcat(Kind, " as ", Account, " on ", Target))
    | summarize From = min(At), Till = max(At), Times = count(), MB = round(sum(Bytes) / 1e6, 1),
                Proof = min(No) by Visit, Place, What
    | order by From asc, What asc
    | project From, Till, Place, What, Times, MB, Proof
}
```
:::

:::solution functions/43-two-places.kql
```kql
.create-or-alter function with (docstring = "Times when one person was in two places at once")
TwoPlaces() {
    let stays = Holders()
        | extend Place = iff(Feed == "vpn", strcat("vpn ", Client), "office")
        | project Person, Place, From, Till;
    stays
    | join kind=inner stays on Person
    | where strcmp(Place, Place1) < 0 and From < Till1 and From1 < Till
    | summarize From = min(max_of(From, From1)),
                Till = max(min_of(Till, Till1))
        by Person, Place, OtherPlace = Place1, Began = From1
    | project Person, From, Till, Place, OtherPlace
}
```
:::

:::solution ask/story.kql
```kql
Story("mira", datetime(2026-12-10), datetime(2026-12-11))
| project From = format_datetime(From, "HH:mm"),
          Till = format_datetime(Till, "HH:mm"), Place, What, Times, MB, Proof
```
:::

:::solution ask/two-places.kql
```kql
TwoPlaces()
```
:::

:::solution break/bins.kql
```kql
// One evening of work, cut by the clock and cut by its pauses
let evening = Deeds(datetime(2026-12-10 13:30), datetime(2026-12-10 16:00))
    | where Person == "mira" and Place startswith "vpn";
union
    (evening | summarize Pieces = dcount(bin(At, 1h)) | extend Way = "bin(At, 1h)"),
    (evening | summarize Pieces = dcount(bin(At, 10m)) | extend Way = "bin(At, 10m)"),
    (evening | invoke Visits() | summarize Pieces = dcount(Visit) | extend Way = "Visits()")
| project Way, Pieces
| order by Way asc
```
:::

:::solution tests/story.kql
```kql
// test: visits are cut where the pause is, and not a second earlier
datatable(No: long, At: datetime, Person: string, Place: string, Expected: long) [
    1, datetime(2026-12-10 09:00), "a", "office", 1,
    2, datetime(2026-12-10 09:45), "a", "office", 1,
    3, datetime(2026-12-10 10:30:01), "a", "office", 2,
    4, datetime(2026-12-10 10:31), "a", "tunnel", 3,
    5, datetime(2026-12-10 10:32), "a", "office", 2,
    6, datetime(2026-12-10 10:33), "b", "office", 4]
| invoke Visits()
| where Visit != Expected

// test: the order of the rows doesn't matter
let deeds = Deeds(datetime(2026-12-10), datetime(2026-12-11));
let one = deeds | order by No desc | invoke Visits() | project No, Visit;
let two = deeds | order by Source asc, No asc | invoke Visits() | project No, Visit;
one | join kind=fullouter two on No
| where Visit != Visit1 or No != No1

// test: the story leaves nothing out
let day = datetime(2026-12-10);
let deeds = toscalar(Deeds(day, day + 1d) | where Person == "mira" | count);
let told = toscalar(Story("mira", day, day + 1d) | summarize sum(Times));
print Deeds = deeds, Told = told
| where Deeds != Told or Told == 0

// test: only one person was in two places
TwoPlaces()
| where Person != "mira" or From != datetime(2026-12-10 13:55) or Till != datetime(2026-12-10 15:20)
```
:::

Delete `break/four-ways.kql`. It has done its job.

## Self-check

> [!CHECK]
> - What are the three steps that cut rows into visits?
> - When do two stretches of time overlap?
> - For what is `bin()` right, and for what isn't it?
> - Which line in the story isn't over yet?

## Checkpoint

You have the whole attack, on one page, with proof. Now other people want to use this. They'll change functions in the web page of the cluster, type names with quotes in them, and add columns. In F1.5 you make sure that it stays true.
