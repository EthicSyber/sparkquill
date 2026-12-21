---
title: "K9: Ship it"
group: "Part 4: Detection engineering"
summary: Finish the job like a professional - an incident report built from timeline queries, a detection pack in Git with tests, deployment to Sentinel as code, and a review checklist for every new rule.
status: outline
---
## What this module will cover

- an incident report: summary, timeline, affected accounts and hosts, and the queries behind each claim
- a detection repository: one folder per rule, with the query, its metadata and its backtest
- deploying analytics rules as Bicep or ARM templates, and testing them in CI against the emulator
- a review checklist: performance, false positives, entities, documentation, owner
- where to go next: SC-200, the Sentinel and Defender community queries, and the KQL reference

## Project

**kql-hunting, shipped**: the four investigations written up as one incident report, the K6 detections as a tested repository with a CI workflow that runs every rule against the emulator.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
