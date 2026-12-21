---
title: "K8: Baselines and anomalies"
group: "Part 4: Detection engineering"
summary: Find what's unusual without a fixed threshold - per-user and per-host baselines, make-series and series_decompose_anomalies, first-seen detections for processes, countries and parent-child pairs, and the traps of baselines that learned an attack.
status: outline
---
## What this module will cover

- `make-series` with `default = 0` per user, host and process
- `series_decompose_anomalies()` with seasonality and a minimum size, and `anomalychart`
- first-seen detections with `leftanti` joins against a rolling history
- rare parent and child process pairs across the estate
- why baselines need cleaning: the mira lesson from K2, made systematic

## Project

**k8-anomalies**: anomaly and first-seen hunts that find this data's attacks without hard-coded addresses or names, with `expected.txt` and `check.sh`.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
