---
title: "KQL full scale: from solid to expert"
summary: Large KQL projects that grow lesson by lesson - one picture from six kinds of log, a log database that never stops, an engine that links events into attacks, and a drill that attacks your own rules.
project: Four full-scale KQL projects, each one harder than the last
school: KQL
order: 71
decks: [kql]
quiz: kql-full-scale-quiz
tags: [kql, blue-team, sentinel]
---
## Who this is for

You can write a KQL query with `summarize` and a `join`, and you've hunted through a few logs. But the logs at work are messier, the same person has five names in them, the data never stops coming, and nobody can tell you whether your rule would really catch the attack that it was written for.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one project that grows for five lessons**:

| Level | The project | You leave able to |
|---|---|---|
| 1 Solid | **blazelens**, one picture from six kinds of log | turn messy logs into data that you can trust, test it, and share it |
| 2 Running | **emberflume**, a log database that takes in lines day and night | run a KQL database: take in, clean, count and alert, without losing or doubling anything |
| 3 Engine | **sparktrail**, an engine that links events into attacks | write functions that others build on: sequences, graphs and cases, each checked against a second implementation |
| 4 Expert | **firedrill**, a drill that attacks your own rules | say what a detection catches, what it misses and what it costs, and let a machine search for the hole |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the stolen account](/tracks/kql-hunting/k02-the-stolen-account) and [a hunting library](/tracks/kql-hunting/k07-a-hunting-library) in the KQL threat hunting track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or has changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a database that you can build from nothing with a few commands, and with tests that pass. Commit after each lesson. When something fails, you can then see what you changed.

## What you need

A place where KQL runs, and Python 3.11 or newer without any packages. On Linux, Windows or an Intel Mac, that's the Kusto emulator in Docker. It needs about 5 GB of disk. On a Mac with an M chip, use the [free cluster](/kql-reference/where-kql-runs).

All output comes from the emulator, on Linux. The lessons weren't run on the free cluster. All data is invented.

## Level 1: blazelens

| Lesson | The lens can now... | You'll learn |
|---|---|---|
| F1.1 | read six kinds of log, and list what it couldn't read | `parse`, `parse-kv`, time zones, functions that take a table, log injection |
| F1.2 | show everything in one shape | `union` and types, one spelling for an account, tests that hold a shape |
| F1.3 | say whose address it was at that moment | stretches of time with `next()`, joins by moment, measuring a shortcut |
| F1.4 | tell the day of a person on one page | visits with `row_cumsum`, overlaps, two places at once |
| F1.5 | be used and changed by others | query parameters, drift, promises, rows read, CI with a KQL engine |

## Level 2: emberflume

| Lesson | The flume can now... | You'll learn |
|---|---|---|
| F2.1 | take in batches, each one exactly once | `ingest-by` tags, errors that look like success, `dcount` against `count_distinct`, extents |
| F2.2 | clean lines while they come in | update policies, all or nothing, columns by position, reading less |
| F2.3 | keep each event once, and add up the hours | materialized views, one view on another, lookback |
| F2.4 | judge what came in, however late it is | cursors, sliding windows, planning a run, one alarm for each attack |
| F2.5 | survive a bad day, and be repaired while it runs | reading again, health checks, errors that pass, a storm from a seed |

You need Docker for the emulator if you want to kill the engine in the last lesson. Everything else also works with a cluster.

## Level 3: sparktrail

| Lesson | The engine can now... | You'll learn |
|---|---|---|
| F3.1 | find a guessed password in the order of events | `scan` and its steps, a judge that's slow and simple, invented worlds, shrinking a failure |
| F3.2 | follow somebody from machine to machine | `make-graph`, `graph-match`, ways that keep to the clock |
| F3.3 | find a program that calls home, even if it's never on time | gaps, the median and the distance from it, why `percentile` isn't enough |
| F3.4 | turn 23 findings into one story | connected components, busy things that glue everything together, `prev()` before a filter |
| F3.5 | work through millions of events, and be checked on every change | ways that explode, earliest arrival, rows read, what `rare` means, CI |

Everything also works with a cluster. The judge sends big queries, so it's faster with an engine on your own computer.

## Level 4: firedrill

| Lesson | The drill can now... | You'll learn |
|---|---|---|
| F4.1 | say what each rule catches, and how often it cries wolf | invented companies with a known truth, recall and precision, why accuracy fails |
| F4.2 | search for the cheapest way past your rules | evasion, signs that are cheap or expensive to change, where a rule ends |
| F4.3 | show what's left when events arrive twice, late or never | harmless and harmful faults, metamorphic tests, one place for cleaning |
| F4.4 | choose limits that keep to a budget | the curve, tuning and checking on different worlds, exceptions with an end, rare attacks |
| F4.5 | stop a bad change before it goes live | planted mistakes, tests that are green for the wrong reason, promises, a gate |

## Related

- [KQL threat hunting](/tracks/kql-hunting) starts from zero
- [Databases full scale](/tracks/databases-full-scale): its third level translates one detection rule to SQL, KQL and MongoDB
- [KQL reference](/kql-reference/glossary): every operator and hunting pattern, with real output
