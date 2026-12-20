---
title: "M15: Generics"
group: "Part 3: Collections and functional C#"
summary: Generic methods and classes, type inference, constraints, generic interfaces, variance, and why generics avoid boxing.
status: outline
---
## What this module will cover

- Writing generic methods and classes
- Constraints: `class`, `struct`, `new()`, interfaces, base types, `notnull`
- Generic interfaces and generic math (`INumber<T>`)
- Covariance and contravariance (`in`/`out`)
- Boxing costs and how generics avoid them

## Project

**Generic repository**: `Repository<T> where T : IEntity` with Add, Find, Update, Remove, reused for books, members and loans.

Like Part 1, the full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a step-by-step solution, a quick-reference table and self-check questions.
