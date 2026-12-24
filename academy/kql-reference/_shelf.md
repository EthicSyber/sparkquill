---
title: KQL reference
summary: Kusto Query Language for security work - filtering, summarizing, time, parsing, JSON, joins, functions, time series and threat hunting - with every query run on a real Kusto engine against a security dataset.
order: 8
tags: [kql, threat-hunting]
---
Six ways in:

- **Start here**: the [glossary](/kql-reference/glossary), a one-page [cheat sheet](/kql-reference/cheat-sheet), [how a KQL query reads](/kql-reference/how-a-query-reads), [where KQL runs](/kql-reference/where-kql-runs) (including two free ways to practise), and [the sample data](/kql-reference/sample-data) every example uses.
- **Querying** goes from [filtering rows](/kql-reference/where-and-string-operators) and [shaping columns](/kql-reference/project-and-extend) through [summarize](/kql-reference/summarize-and-aggregations), [time](/kql-reference/dates-times-and-bin), [parsing text](/kql-reference/parsing-strings) and [JSON](/kql-reference/dynamic-and-json) to [joins](/kql-reference/joins-lookup-and-union), [let and functions](/kql-reference/let-functions-and-materialize), [row order](/kql-reference/row-order-prev-and-next), [time series](/kql-reference/time-series-and-anomalies) and [charts](/kql-reference/render-charts).
- **Threat hunting** shows the patterns analysts use every day: [sign-in attacks](/kql-reference/hunting-sign-in-attacks), [processes and persistence](/kql-reference/hunting-processes-and-persistence), [network and beacons](/kql-reference/hunting-network-and-beacons), and turning a hunt into a [detection rule](/kql-reference/detection-rules).
- **Doing it well** covers [fast queries](/kql-reference/performance) and [safe queries](/kql-reference/safe-queries-and-parameters).
- **How to** pages solve one job from start to finish.
- **Troubleshooting**: [errors](/kql-reference/errors) decodes the messages you'll meet.

Every example runs against [the sample data](/kql-reference/sample-data): six tables shaped like the real Microsoft Sentinel and Defender tables, with two weeks of sign-ins, Windows events, endpoint activity and Linux logs, and a few attacks hidden inside. The output under each query is the real output from the Kusto engine (the Kusto emulator, build 2026.12), shown as a text table. To learn by investigating, follow the [KQL threat hunting](/tracks/kql-hunting) track.
