---
title: "KQL threat hunting"
summary: Learn the Kusto Query Language by investigating real-looking attacks in Microsoft Sentinel and Defender style data - a password spray, a stolen account, a server break-in and a phishing email that became a beacon - then turn your hunts into detections, with every query's output checked.
project: 13 projects → hunting queries, timelines, detection rules and a dashboard you can re-run and test
school: KQL
order: 70
decks: [kql]
quiz: kql-hunting-quiz
tags: [kql, threat-hunting, sentinel]
---
## How this track works

This track teaches KQL **investigation by investigation**. Each module starts with something suspicious in two weeks of logs from a small company, and you follow it with queries until you know what happened. When a module uses a new part of the language, it links to the [KQL reference](/kql-reference/glossary) so you can read the details there and come back.

Every module has:

- **What you'll investigate** and **what you'll learn**
- the investigation, step by step, with the real output of every query
- practice tasks with hidden solutions
- the project: a folder of hunting queries, the output they should give, and a `check.sh` that runs them all and compares
- a quick-reference table and a self-check

> [!TIP]
> Read [how a KQL query reads](/kql-reference/how-a-query-reads) first; it's short. It explains the pipe and the habit of building a query one line at a time, which the whole track relies on.

## Why learn KQL

KQL is the language of Microsoft's security tools: Microsoft Sentinel, Defender XDR advanced hunting, Azure Monitor and Azure Data Explorer all speak it. Security operations jobs that use Microsoft tools ask for it, the SC-200 certification tests it, and it's one of the fastest ways to answer "what happened?" across millions of log lines. It's also a pleasant language: read-only, so you can't break anything, and built around the pipe, so a query reads like the steps of an investigation.

## The path

| Module | Investigation | You'll learn |
|---|---|---|
| K0 | Set up your hunting lab | the free cluster or the emulator, loading data, `take`, `count`, `where`, `summarize`, `kqlcheck` |
| K1 | Password spray and brute force | `SigninLogs`, error codes, `dcount`, `make_set`, time windows, thresholds |
| K2 | The stolen account | `join`, `prev()`, impossible travel, `toscalar`, following an account after compromise |
| K3 | A server break-in | `SecurityEvent` IDs, logon types, a timeline with `union`, `coalesce`, persistence |
| K4 | From phishing to beacon | Defender tables, process trees, decoding PowerShell, beacon timing, scoping the blast radius |
| K5 | SSH on Linux | `Syslog`, `parse`, `parse-where`, regex, `sudo` after a brute force |
| K6 | Hunts into detections | scheduled rules as files, lookback and frequency, entities, suppression, a backtest on history |
| K7 | A hunting library | stored functions, parameters, parsers, a deploy script and tests |
| K8 | Baselines and anomalies | `make-series`, `series_decompose_anomalies`, first-seen and rare, with no names in the query |
| K9 | Ship it | an incident report with evidence queries, rules deployed as an ARM template, CI against the emulator, a review checklist |
| K10 | A security dashboard | parameters, `SecurityAlert` and `SecurityIncident`, a Sentinel workbook built from files, data health |
| K11 | Rules that notice they've gone blind | `column_ifexists`, one function per source, `ingestion_time()`, canaries, breaking the logs on purpose |
| K12 | Adding up small things | weak signals, one name for each person, points, a sliding 24-hour window, alerts that say why |

All thirteen modules are written.

## Related

- [KQL full scale](/tracks/kql-full-scale) is the next step: large KQL projects that grow over several lessons
- [Databases full scale](/tracks/databases-full-scale) is a next step: large database projects that grow over several lessons
- [KQL reference](/kql-reference/glossary): every operator and hunting pattern, with real output
- [The sample data](/kql-reference/sample-data) and [where KQL runs](/kql-reference/where-kql-runs)
- [SQL from the ground up](/tracks/sql-foundations) and [NoSQL from the ground up](/tracks/nosql-foundations): the same kind of SSH hunt in SQL and MongoDB
- The **KQL** quiz deck, linked on each module
