---
title: "S3: The first detection rule"
group: "Arc 1: Events and parsing"
summary: Loops, counters and const thresholds: detect brute force against one account.
status: outline
decks: [pentest-plus]
labs: [linux-incident-triage]
---
## What this lesson will cover

- Walk the parsed events in order and count consecutive failures per user.
- `const int FailureThreshold = 5` and a time window with `TimeSpan`.
- Flag 'success after failures' as HIGH severity.
- Why tuning thresholds is a business decision (false positives vs missed attacks).
