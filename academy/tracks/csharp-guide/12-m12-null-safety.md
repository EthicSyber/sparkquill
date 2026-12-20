---
title: "M12: Null safety"
group: "Part 2: Object-oriented C#"
summary: Nullable reference types and value types, null operators, flow analysis, nullable attributes and designing APIs without null surprises.
status: outline
---
## What this module will cover

- `T?` for reference types vs `Nullable<T>`
- `?.`, `??`, `??=`, `is null`, `!`
- How the compiler's flow analysis works
- `[NotNullWhen]` and friends
- The Try pattern and Null Object pattern
- Turning warnings into errors

## Project

**Contacts lookup**: contacts with optional phone, email and address; search by name with `TryFind`; print what's present without a single null warning.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
