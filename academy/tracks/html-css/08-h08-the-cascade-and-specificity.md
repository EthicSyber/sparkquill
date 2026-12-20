---
title: "H8: The cascade, specificity and inheritance"
group: "Part 2: CSS foundations"
summary: How the browser decides which rule wins: origin and importance, specificity, order, inheritance, initial and inherit, and why !important is a last resort.
status: outline
decks: [web-dev]
---
## What this module will cover

- The cascade in order: origin and `!important`, cascade layers (H20), specificity, then source order
- Calculating specificity as (IDs, classes, types), with worked examples
- Why ID selectors make CSS hard to override
- Inheritance: which properties inherit (text) and which don't (boxes)
- `inherit`, `initial`, `unset` and `revert`
- `:is()` and `:where()` (zero specificity) as tools
- Debugging "my style doesn't apply" with crossed-out rules in DevTools

## Project

**Specificity detective**: a page with ten conflicting rules. Predict the winner for each element on paper, check in DevTools, then refactor it to class-only selectors with no `!important`.

The full module will include live examples, helpful hints, practice exercises with hidden solutions, the project with a solution, a quick-reference table and self-check questions.
