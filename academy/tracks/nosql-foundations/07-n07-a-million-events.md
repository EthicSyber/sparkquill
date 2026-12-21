---
title: "N7: A million events"
group: "Part 4: NoSQL in applications"
summary: Scale the SSH hunt to a million events - generate them, find the slow queries with explain and the profiler, design compound indexes with the ESR rule, and compare one document per event with the bucket pattern and time series collections.
status: outline
---
## What this module will cover

- Generating a million realistic events quickly with `insertMany` in batches
- The profiler and `explain("executionStats")` to find slow queries
- Compound indexes in Equality, Sort, Range order, and covered queries
- Partial and TTL indexes for "only failures" and "only the last 30 days"
- The bucket pattern versus MongoDB's time series collections
- Measuring: before-and-after timings for every change

## Project

**hunt-at-scale**: the N4 detections running on a million events, each with the index it needs and a recorded `explain` showing it's used.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
