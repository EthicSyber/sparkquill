---
title: "M10: Properties and encapsulation"
group: "Part 2: Object-oriented C#"
summary: Properties and accessors, validation, computed properties, init and required, readonly, static members and static classes.
status: outline
---
## What this module will cover

- Fields vs properties, and why public fields are a trap
- `get`/`set`/`init`/`private set`/`required` and the `field` keyword
- Validation in setters and constructors (guard clauses)
- Computed properties
- `readonly` fields, `const` vs `static readonly`
- Static classes and members; when static is a smell

## Project

**Bank account**: an `Account` class whose balance can never go negative or be set from outside; deposits, withdrawals, transfers between accounts, and a transaction log.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
