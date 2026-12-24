---
title: "F1.3: Whose address was it at that moment?"
group: "Level 1: Solid (blazelens)"
summary: Turn leases and tunnels into stretches of time, join events to them by moment and not only by address, and measure how often the three usual shortcuts blame the wrong person.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, blue-team, sentinel]
---
## What you'll build

Five connections sent almost two gigabytes out of the company. Now they have a name next to them:

```text
$ python lens.py ask ask/upload.kql
At                   Source     Target           MB  Person  Client
-------------------  ---------  --------------  ---  ------  -------------
2026-12-10 14:43:00  10.8.0.10  198.51.100.200  361  mira    198.51.100.77
2026-12-10 14:49:00  10.8.0.10  198.51.100.200  372  mira    198.51.100.77
2026-12-10 14:55:00  10.8.0.10  198.51.100.200  410  mira    198.51.100.77
2026-12-10 15:01:00  10.8.0.10  198.51.100.200  417  mira    198.51.100.77
2026-12-10 15:07:00  10.8.0.10  198.51.100.200  413  mira    198.51.100.77
```

And you'll see how the three usual ways to answer this question blame somebody who has nothing to do with it.

## What you'll learn

- Making stretches of time out of single events, with `next()`
- Joining by address **and** by moment
- Measuring how wrong a shortcut is, in place of arguing about it
- Keeping what couldn't be matched
- The difference between an account and the person who used it

## Step 1: from events to stretches

The logs only say when something changed: "tunnel opened", "address returned". What you need is "from here to there, it was Omar's". One change begins a stretch, and the next change of the same address ends it:

```kql
let changes = Activity()
    | where Feed in ("vpn", "dhcp")
    | extend Address = iff(Feed == "vpn", Target, Source),
             Machine = iff(Feed == "dhcp", Target, ""),
             Holds = Kind in ("tunnel opened", "address given", "address kept")
    | lookup kind=leftouter (People() | project Machine = Laptop, Person) on Machine
    | extend Person = iff(Feed == "vpn", Account, Person)
    | project Address, At, No, Feed, Person, Machine, Holds, Client = iff(Feed == "vpn", Source, "");
changes
| order by Address asc, At asc, No asc
| extend Next = iff(next(Address) == Address, next(At), datetime(null))
| where Holds
| extend Till = case(Feed == "dhcp", min_of(coalesce(Next, At + lease), At + lease),
                     coalesce(Next, datetime(2100-01-01)))
| project Address, From = At, Till, Person, Machine, Client, Feed
```

`next()` looks at the next row, so the rows need an order. Within an address they go by time, and `No` decides when two have the same time. Three things in there are easy to miss:

- **The next row can belong to another address.** Then it's no end for this one. So `Next` is only filled in when the address is the same.
- **A lease runs out.** If a laptop is closed and never says goodbye, DHCP takes the address back after eight hours. So a stretch ends at the next change **or** when its time is up, whichever comes first.
- **A tunnel that's still open has no end.** It gets one that's far away. A null would be more honest, but every comparison with null fails, and the person who's connected right now would be the one you can't find.

```text
$ python lens.py ask ask/address.kql
From                 Till                 Person  Client
-------------------  -------------------  ------  -------------
2026-12-10 07:58:00  2026-12-10 13:10:00  omar    203.0.113.81
2026-12-10 13:55:00  2026-12-10 15:20:00  mira    198.51.100.77
2026-12-10 15:34:00  2026-12-10 19:02:00  lena    203.0.113.82
```

One address, one Thursday, three people. Between 13:10 and 13:55, and again between 15:20 and 15:34, it was nobody's.

## Step 2: join by moment

```kql
.create-or-alter function with (
    docstring = "Adds Person: who held the source address at that moment, or nothing"
)
Who(T: (No: long, At: datetime, Source: string)) {
    let held = T
        | join kind=inner (Holders() | project Address, From, Till, Person, Machine, Client)
            on $left.Source == $right.Address
        | where At >= From and At < Till
        | project No, Person, Machine, Client;
    T
    | join kind=leftouter held on No
    | project-away No1
}
```

KQL's `join` compares with `==` only. So it joins by address first. That gives you every event with **every** holder that the address ever had, and `where` keeps the one of that moment. `From` is included and `Till` isn't, as in F1.2. When one tunnel closes and another one opens in the same second, the address belongs to the new one.

The second join is there so that nothing gets lost. An event from an address that nobody held comes back with an empty `Person`. An `inner` join would drop it, and the most interesting events of all are the ones that belong to nobody.

`T` says which columns `Who` needs. All others that you hand over pass through.

## Break it: three shortcuts

"But it's always the same laptop." "Just take the latest one." You'll hear that, so let's measure. All four ways get the same events, and the last one is `Who()`:

```kql
// Four ways to say whose address it was, and how often each one is wrong
let known = Activity()
    | where ipv4_is_private(Source) and Feed != "dhcp"
    | invoke Who()
    | project No, At, Source, Fact = Person;
let newest = Holders()
    | summarize arg_max(From, Person) by Address
    | project Source = Address, Guess = Person;
let daily = Holders()
    | summarize arg_max(From, Person) by Address, Day = startofday(From)
    | project Source = Address, Day, Guess = Person;
union
    (known
        | join kind=inner (Holders() | project Source = Address, Guess = Person) on Source
        | extend Way = "1 address only"),
    (known | lookup newest on Source | extend Way = "2 newest holder"),
    (known | extend Day = startofday(At) | lookup daily on Source, Day
        | extend Way = "3 last holder of the day"),
    (known | extend Guess = Fact, Way = "4 holder at that moment")
| summarize Rows = count(), Wrong = countif(Guess != Fact) by Way
| order by Way asc
```

```text
$ python lens.py ask break/four-ways.kql
Way                        Rows  Wrong
------------------------  -----  -----
1 address only            13990   9517
2 newest holder            1825   1100
3 last holder of the day   1825     62
4 holder at that moment    1825      0
```

- **By address only.** 1,825 events become 13,990 rows. Every event is there once for each holder. It's easy to see here, but after a `summarize` you only see that some numbers are rather high.
- **The newest holder.** More than half are wrong. This is what you get when you look at the VPN's status page today and ask about last Thursday.
- **The last holder of the day.** Only 62 are wrong, out of 1,825. That's more than 96 percent right! Now look at **which** ones:

```kql
let daily = Holders()
    | summarize arg_max(From, Person) by Address, Day = startofday(From)
    | project Source = Address, Day, Person;
Activity()
| where Kind == "connection" and Bytes > 100000000
| extend Day = startofday(At)
| lookup daily on Source, Day
| summarize MB = sum(Bytes) / 1000000 by Source, Person
```

```text
Source     Person    MB
---------  ------  ----
10.8.0.10  lena    1975
```

Lena. She connected at 15:34, 27 minutes after the last upload, and got the address that had just become free. Now there's a report with her name in it, and somebody asks her for her laptop.

> [!PITFALL]
> The mistakes of a shortcut don't lie evenly over your data. Addresses change hands when something unusual happens, and that's exactly when you ask. "96 percent right" says nothing about the case on your desk.

## Step 3: the account and the person

```text
$ python lens.py ask ask/other-name.kql
Person  Account     Target      Client         Logins  First                Last
------  ----------  ----------  -------------  ------  -------------------  -------------------
omar    deploy      web-01                          4  2026-12-07 14:57:17  2026-12-11 16:43:25
theo    deploy      web-01      203.0.113.83        3  2026-12-08 09:20:17  2026-12-11 15:05:54
omar    deploy      web-01      203.0.113.81       12  2026-12-08 11:10:50  2026-12-13 12:33:37
theo    deploy      web-01                          4  2026-12-09 13:25:41  2026-12-10 16:29:18
mira    svc-backup  srv-file01  198.51.100.77       1  2026-12-10 14:06:12  2026-12-10 14:06:12
mira    deploy      web-01      198.51.100.77       1  2026-12-10 14:11:12  2026-12-10 14:11:12
```

`Account` is the name that was used. `Person` is who held the address. Usually they're the same. Where they aren't, it gets interesting.

Omar and Theo use the shared account `deploy` on the web server. That's their job, and it happens all week, from the office and from home. The last two lines are new: somebody in **Mira's** tunnel logs in as `svc-backup` on the file server, and five minutes later as `deploy` on the web server. And her tunnel comes from 198.51.100.77. Her other ones come from 203.0.113.80.

> [!NOTE]
> `Person` says whose tunnel it was. It doesn't say who sat in front of the keyboard. That's still an open question, and F1.4 answers it.

## Step 4: tests for something that should always hold

You can't check 67 stretches by hand. But you know what must be true for all of them, whatever the data is:

```kql
// test: nobody shares an address
Holders()
| order by Address asc, From asc
| extend Before = iff(prev(Address) == Address, prev(Till), datetime(null))
| where Before > From

// test: every stretch has a beginning, an end and a person
Holders()
| where not(From < Till) or isempty(Person)
```

And adding a name must not change the number of events, nor their bytes. That's the test that catches a join that multiplies rows:

```text
$ python lens.py test
20 tests, 0 failed
```

## Practice

**1.** `Who()` joins every event with all holders of its address. Here that's 13,990 rows, and it doesn't matter. In a company with 5,000 laptops and a year of leases it does. How do you make it smaller?

:::solution
Cut the time into days, and put the day into the join as well. A stretch can lie over midnight, so it gets a row for each day that it touches:

```kql
let holders = Holders()
    | extend Day = range(startofday(From), startofday(Till - 1tick), 1d)
    | mv-expand Day to typeof(datetime);
T
| extend Day = startofday(At)
| join kind=inner holders on $left.Source == $right.Address, Day
| where At >= From and At < Till
```

Now an event only meets the holders of its own day. The answer stays the same, since `where` still decides. A tunnel that "ends" in the year 2100 would get 27,000 rows, so give open ones the end of the time you're asking about.
:::

**2.** Which events come from an inside address that nobody held?

:::solution
```kql
Activity()
| where ipv4_is_private(Source) and Feed != "dhcp"
| invoke Who()
| where isempty(Person)
| count
```

```text
Count
-----
    0
```

None, in this week. There's a test for it now. If a row ever turns up there, then somebody has given themselves an address without asking DHCP, or one of the logs has a hole.
:::

**3.** Two servers' clocks differ by three seconds. The VPN says that a tunnel opened at 13:55:00, and the firewall saw its first packet at 13:54:58. What does `Who()` say, and what would you do?

:::answer
Nobody, for that one connection. You could begin every stretch a few seconds earlier, but then two holders overlap whenever an address changes hands quickly, and an event can match twice. If you want a tolerance, use it only as a second try: for events that found nobody, look for a stretch that begins within the next five seconds, and write next to it that it's a guess. Better still, repair the clocks.
:::

## The files

:::solution functions/31-holders.kql
```kql
.create-or-alter function with (docstring = "Who held which inside address, from when to when. Up to but not including Till")
Holders(lease: timespan = 8h) {
    let changes = Activity()
        | where Feed in ("vpn", "dhcp")
        | extend Address = iff(Feed == "vpn", Target, Source),
                 Machine = iff(Feed == "dhcp", Target, ""),
                 Holds = Kind in ("tunnel opened", "address given", "address kept")
        | lookup kind=leftouter (People() | project Machine = Laptop, Person) on Machine
        | extend Person = iff(Feed == "vpn", Account, Person)
        | project Address, At, No, Feed, Person, Machine, Holds, Client = iff(Feed == "vpn", Source, "");
    changes
    | order by Address asc, At asc, No asc
    | extend Next = iff(next(Address) == Address, next(At), datetime(null))
    | where Holds
    | extend Till = case(Feed == "dhcp", min_of(coalesce(Next, At + lease), At + lease),
                         coalesce(Next, datetime(2100-01-01)))
    | project Address, From = At, Till, Person, Machine, Client, Feed
}
```
:::

:::solution functions/32-who.kql
```kql
.create-or-alter function with (
    docstring = "Adds Person: who held the source address at that moment, or nothing"
)
Who(T: (No: long, At: datetime, Source: string)) {
    let held = T
        | join kind=inner (Holders() | project Address, From, Till, Person, Machine, Client)
            on $left.Source == $right.Address
        | where At >= From and At < Till
        | project No, Person, Machine, Client;
    T
    | join kind=leftouter held on No
    | project-away No1
}
```
:::

:::solution ask/address.kql
```kql
// Everybody who held one address on the day it happened
Holders()
| where Address == "10.8.0.10" and From >= datetime(2026-12-10) and From < datetime(2026-12-11)
| project From, Till, Person, Client
| order by From asc
```
:::

:::solution ask/other-name.kql
```kql
// Logins with an account that isn't the person's own
Activity()
| where Kind == "login"
| invoke Who()
| where Person != Account
| summarize Logins = count(), First = min(At), Last = max(At) by Person, Account, Target, Client
| order by First asc
```
:::

:::solution ask/upload.kql
```kql
// Who sent more than 100 MB out in one go?
Activity()
| where Kind == "connection" and Bytes > 100000000
| invoke Who()
| project At, Source, Target, MB = Bytes / 1000000, Person, Client
| order by At asc
```
:::

:::solution break/four-ways.kql
```kql
// Four ways to say whose address it was, and how often each one is wrong
let known = Activity()
    | where ipv4_is_private(Source) and Feed != "dhcp"
    | invoke Who()
    | project No, At, Source, Fact = Person;
let newest = Holders()
    | summarize arg_max(From, Person) by Address
    | project Source = Address, Guess = Person;
let daily = Holders()
    | summarize arg_max(From, Person) by Address, Day = startofday(From)
    | project Source = Address, Day, Guess = Person;
union
    (known
        | join kind=inner (Holders() | project Source = Address, Guess = Person) on Source
        | extend Way = "1 address only"),
    (known | lookup newest on Source | extend Way = "2 newest holder"),
    (known | extend Day = startofday(At) | lookup daily on Source, Day
        | extend Way = "3 last holder of the day"),
    (known | extend Guess = Fact, Way = "4 holder at that moment")
| summarize Rows = count(), Wrong = countif(Guess != Fact) by Way
| order by Way asc
```
:::

:::solution tests/holders.kql
```kql
// test: nobody shares an address
Holders()
| order by Address asc, From asc
| extend Before = iff(prev(Address) == Address, prev(Till), datetime(null))
| where Before > From

// test: every stretch has a beginning, an end and a person
Holders()
| where not(From < Till) or isempty(Person)

// test: asking who changes nothing else
let before = Activity() | summarize Rows = count(), Sum = sum(Bytes);
let after = Activity() | invoke Who() | summarize Rows = count(), Sum = sum(Bytes);
before | extend Side = "before" | union (after | extend Side = "after")
| summarize count() by Rows, Sum
| where count_ != 2

// test: the moment a tunnel closes, it belongs to nobody
let close = toscalar(Holders() | where Address == "10.8.0.10" and Client == "198.51.100.77" | project Till);
datatable(No: long, Seconds: int, Expected: string) [1, -1, "mira", 2, 0, "", 3, 60, ""]
| extend At = close + Seconds * 1s, Source = "10.8.0.10"
| invoke Who()
| where Person != Expected

// test: every inside address had a holder whenever it did something
Activity()
| where ipv4_is_private(Source) and Feed != "dhcp"
| invoke Who()
| where isempty(Person)

// test: on file shares, people use their own account
Activity()
| where Kind == "login" and Detail == "file share"
| invoke Who()
| where Person != Account
```
:::

## Self-check

> [!CHECK]
> - What ends the stretch of a DHCP lease, and what ends the one of a tunnel?
> - Why does `Who()` have a second join?
> - What's wrong with "96 percent of the names are right"?
> - What do `Account` and `Person` each tell you?

## Checkpoint

Every event from inside has a person now. It was Mira's tunnel. But on that Thursday, Mira's laptop had an address in the office, too. In F1.4 you put her whole day on one page, and it can't be the day of one person.
