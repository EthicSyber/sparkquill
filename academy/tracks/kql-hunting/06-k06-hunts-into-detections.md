---
title: "K6: Hunts into detections"
group: "Part 4: Detection engineering"
summary: Turn the hunts from K1 to K5 into scheduled detection rules - lookback and frequency, one alert per attack, entity columns and custom details, thresholds you can defend, and a backtest that shows how often each rule would have fired.
status: outline
---
## What this module will cover

- what changes when a hunt becomes a Sentinel analytics rule or a Defender custom detection
- query frequency, lookback, late-arriving data and de-duplication
- one row per alert: summarizing by attacker, not by event
- entity mapping, custom details and alert titles built from columns
- backtesting a rule over two weeks of history, and tuning it before it goes live

## Project

**k6-detections**: five rule queries (spray, brute force, RDP success after failures, Office spawning a shell, beaconing) written as they'd be deployed, with a backtest query for each and the alert count it should produce.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
