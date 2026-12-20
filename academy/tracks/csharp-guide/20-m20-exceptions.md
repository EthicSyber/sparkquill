---
title: "M20: Exceptions and error handling"
group: "Part 4: Robust code"
summary: How exceptions work, try/catch/finally, catch order, filters, rethrowing, custom exceptions, guard clauses, and exceptions vs Try vs Result.
status: outline
decks: [csharp]
---
## What this module will cover

- The call stack and how exceptions unwind it
- `try`/`catch`/`finally`, catch order, `when` filters
- `throw;` vs `throw ex;`, inner exceptions
- Choosing built-in exceptions; writing custom ones
- Guard clauses and the `ThrowIf` helpers
- Exceptions vs the Try pattern vs Result types
- Global handlers, logging, and never swallowing errors

## Project

**Order processor**: validate and process orders with guard clauses, custom exceptions (`OutOfStockException`, `PaymentDeclinedException`), retry with filters, and a final error report, plus a Result-based version to compare.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
