---
title: "F2.3: The same event twice"
group: "Level 2: Running (emberflume)"
summary: Sensors send again when they aren't sure. Let the engine keep each event once and add up the hours while the data comes in, with one materialized view on top of another.
decks: [kql]
labs: [linux-pipes-and-text]
tags: [kql, python, blue-team]
---
## What you'll build

```text
$ python flume.py ask break/twice.kql
From        Rows     MB
----------  ----  -----
Events      9382  397.7
EventsOnce  9099  386.0
Hourly      9099  386.0
```

The table has 283 events too many, and 11.7 MB of traffic that never happened. `EventsOnce` has each one once. And `Hourly` already knows the sums, before anybody asks.

## What you'll learn

- Why "exactly once" for batches isn't "exactly once" for events
- Materialized views: a `summarize` that keeps itself up to date
- What a view reads when you ask it
- A view on a view, and which one is allowed at the bottom
- How far back to look for a twin

## Step 1: why there are twins at all

You made sure that no batch is stored twice. And still there are twins. Look at one:

```kql
Events
| summarize Times = count(), Batches = make_set(Batch) by Id
| where Times > 1
| top 3 by Id asc
```

```text
Id      Times  Batches
------  -----  ------------------------------------------
f00247      2  ["0358-ferry-161530", "0352-ferry-161430"]
f00470      2  ["0163-ferry-150500", "0160-ferry-150430"]
f01002      2  ["0085-ferry-141600", "0073-ferry-141400"]
```

The sensor sent the event, got no answer in time, and put it into a later batch as well. That batch has its own name, and is stored, as it should be. **Only the sensor knows that it's the same event**, and it tells you with the `id`. Without such a number from the sender, you can't tell a twin from two events that happen to look alike.

## Step 2: a view that keeps up

```kql
.create-or-alter materialized-view with (docstring = "Every event once", lookback = 3d) EventsOnce on table Events {
    Events
    | summarize take_any(*) by Id
```

A **materialized view** is a `summarize` whose result is stored. When you ask it, the engine takes the stored part, adds what came in since then, and gives you the complete answer. You never see an old state. In the background, it works the new part in from time to time.

`take_any(*) by Id` means: for each `Id` one row, whichever. That's fine, because twins are equal. Is that so? You assume it here, and a test checks it:

```kql
// test: twins are equal in everything that matters
Events
| summarize Kinds = count_distinct(strcat(At, Source, Target, Port, Action, Sent)) by Id
| where Kinds > 1
```

## Step 3: hours on top of that

```kql
.create-or-alter materialized-view with (docstring = "Traffic of each address and hour") Hourly on materialized-view EventsOnce {
    EventsOnce
    | summarize Events = count(), Denied = countif(Action == "deny"), Sent = sum(Sent), Targets = dcount(Target)
        by Sensor, Source, Hour = bin(At, 1h)
```

The second view reads the first one. That's allowed in one case only: the lower one has to be a `take_any(*)` that removes twins. It's made for exactly this.

```text
$ python flume.py ask ask/busiest.kql
Source      MB  Events
---------  ---  ------
10.2.0.11  2.0      41
10.2.0.19  1.9      36
10.1.0.27  1.9      41
10.1.0.24  1.8      35
10.1.0.15  1.8      40
```

Not every function can be used in a view. The engine has to be able to put two partial results together. Two sums can be added. With `dcount` it works too, since it keeps a small sketch and not only a number. With a median of two halves, you can't get the median of the whole.

## Break it: sums over the wrong table

What if `Hourly` stood on `Events`, and you clean up the twins later? You can't. A sum of 90,000 bytes doesn't know any more that 45,000 of them came twice. **Remove twins first, then add up.** After the sum it's too late, and no later repair helps, except to begin again from the events.

The same goes for a rule that counts. Ten denied connections are an alarm. Five that were each sent twice are not. In F2.4 you'll see that the rule removes twins by itself, before it counts.

## Step 4: how far back?

`lookback = 3d` says: when a new event comes in, look for its twin in the last three days. Without a lookback, the engine compares with everything that was ever there. That's always right, and gets slower every day.

So the number is a promise about the sensors: nobody sends the same event again after more than three days. Is that true? Nobody knows, so a test looks at it:

```kql
// test: no twin comes later than the view looks back
Events
| summarize First = min(ingestion_time()), Last = max(ingestion_time()) by Id
| where Last - First > 3d
```

> [!NOTE]
> The engine counts these three days from the time when rows came **in**. In this exercise you send four days within a minute, so the test can't fail here. In a real flume, it's the one that tells you when the ship was in the harbour for a week.

```text
$ python flume.py test
10 tests, 0 failed
```

## Practice

**1.** How large is the part of the events that are sent twice, for each sensor?

:::solution
```kql
Events
| summarize Rows = count(), Events = count_distinct(Id) by Sensor
| extend TwicePercent = round(100.0 * (Rows - Events) / Events, 1)
| order by Sensor asc
```

```text
Sensor  Rows  Events  TwicePercent
------  ----  ------  ------------
ferry   1901    1841           3.3
north   3778    3665           3.1
south   3703    3593           3.1
```

About three in a hundred, for all of them. If one of them jumps to 30, then its connection is bad, long before it breaks.
:::

**2.** `Hourly` has a column `Targets`, made with `dcount`. Somebody wants the number of targets per **day**, and adds up the 24 hours. What's wrong?

:::solution
An address that was contacted in ten different hours is counted ten times. Different values can't be added up. Keep the sketch, and not the number:

```kql
| summarize Targets = hll(Target) by Sensor, Source, Hour = bin(At, 1h)
```

Then `summarize dcount_hll(hll_merge(Targets)) by bin(Hour, 1d)` puts the sketches of the hours together, and gets the number for the day.
:::

**3.** You have to change the definition of `Hourly`: it needs a column with the port. What about the four days that are already in there?

:::answer
You can't add something to what's been summed up already. `.create-or-alter` refuses a change of the columns after `by`. So you make a new view with another name and `backfill = true`. It then reads the old events too, and that can take a while. When it's ready, you move the questions over, and drop the old one. As long as you still have the events, every view can be built again. That's why you keep them.
:::

## The files

:::solution functions/30-views.kql
```kql
// The sensors send some events twice. EventsOnce has each of them once.
// It looks three days back for a twin. That has to be longer than any sensor waits before it sends again.
.create-or-alter materialized-view with (docstring = "Every event once", lookback = 3d) EventsOnce on table Events {
    Events
    | summarize take_any(*) by Id
}

.create-or-alter materialized-view with (docstring = "Traffic of each address and hour") Hourly on materialized-view EventsOnce {
    EventsOnce
    | summarize Events = count(), Denied = countif(Action == "deny"), Sent = sum(Sent), Targets = dcount(Target)
        by Sensor, Source, Hour = bin(At, 1h)
}
```
:::

:::solution ask/busiest.kql
```kql
Hourly
| where Hour >= datetime(2026-12-16) and Hour < datetime(2026-12-17)
| summarize MB = round(sum(Sent) / 1e6, 1), Events = sum(Events) by Source
| top 5 by MB desc
```
:::

:::solution ask/views.kql
```kql
.show materialized-views
| project Name, SourceTable, IsHealthy = tobool(IsHealthy), IsEnabled = tobool(IsEnabled)
| order by Name asc
```
:::

:::solution break/twice.kql
```kql
// The same questions, to the table and to the view
union
    (Events | summarize Rows = count(), MB = round(sum(Sent) / 1e6, 1) | extend From = "Events"),
    (EventsOnce | summarize Rows = count(), MB = round(sum(Sent) / 1e6, 1) | extend From = "EventsOnce"),
    (Hourly | summarize Rows = sum(Events), MB = round(sum(Sent) / 1e6, 1) | extend From = "Hourly")
| project From, Rows, MB
| order by From asc
```
:::

:::solution tests/views.kql
```kql
// test: every event once, and none forgotten
EventsOnce
| summarize Rows = count(), Ids = count_distinct(Id), Sent = sum(Sent)
| where Rows != Ids or Rows != TRUTH.events or Sent != TRUTH.sent

// test: the hours add up to the events
Hourly
| summarize Rows = sum(Events), Sent = sum(Sent)
| where Rows != TRUTH.events or Sent != TRUTH.sent

// test: twins are equal in everything that matters
Events
| summarize Kinds = count_distinct(strcat(At, Source, Target, Port, Action, Sent)) by Id
| where Kinds > 1

// test: no twin comes later than the view looks back
Events
| summarize First = min(ingestion_time()), Last = max(ingestion_time()) by Id
| where Last - First > 3d
```
:::

Delete `lab/broken.py`. It has done its job.

## Self-check

> [!CHECK]
> - How can an event be there twice if each batch is stored once?
> - What does a materialized view read when you ask it?
> - Which kind of view may stand below another one?
> - What do you promise with `lookback`?

## Checkpoint

The numbers are right now, and they're ready before you ask. But nobody is asking at three in the morning. In F2.4, rules do that, and the ship is at sea.
