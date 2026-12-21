---
title: "N6: Changing the shape"
group: "Part 4: NoSQL in applications"
summary: Change a live collection's schema safely - schema versions, migration scripts with updateMany and update pipelines, reading both shapes during a rollout, and tightening validation on existing data.
status: outline
---
## What this module will cover

- Why "schemaless" still needs a plan for change
- A `schema_version` field, and code that reads old and new shapes
- Numbered migration scripts that rewrite documents with update pipelines
- Finding documents that would fail a new validator before turning it on
- `validationLevel: "moderate"` and `validationAction: "warn"` during a rollout
- Renaming fields, splitting a field, and moving an embedded array into its own collection

## Project

**recipe-migrations**: three migrations for the recipe box (ingredient units normalised, ratings moved to a summary, tags lower-cased), each reversible, with a runner that records what has been applied.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
