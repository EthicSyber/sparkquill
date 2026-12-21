---
title: "S7: A million rows"
group: "Part 4: Scale and safety"
summary: Generate a million-row order history, find the slow queries, read their plans, and fix them with the right indexes, query rewrites and batching.
status: outline
---
## What this module will cover

- Generating realistic data in bulk with `generate_series` and recursive CTEs
- Timing queries, `EXPLAIN ANALYZE` and `.eqp`
- Multi-column, covering, partial and expression indexes
- Rewrites: sargable conditions, keyset paging, set-based updates
- Batching inserts with transactions and `COPY`

## Project

**shop-at-scale**: a benchmark script that runs ten report queries on a million orders, records the timings before and after each fix, and checks the answers didn't change.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
