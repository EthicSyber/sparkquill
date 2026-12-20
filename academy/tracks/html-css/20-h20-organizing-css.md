---
title: "H20: Organizing CSS"
group: "Part 5: Real pages"
summary: A modern reset, file structure, naming conventions (BEM and utility classes), cascade layers for control, avoiding specificity wars, and when frameworks like Tailwind or Bootstrap help.
status: outline
---
## What this module will cover

- A small modern reset and base styles
- Structuring files: tokens, base, layout, components, utilities
- Naming: BEM (`card__title--featured`) and why it keeps specificity flat
- Utility classes, and the utility-first approach (Tailwind) compared
- Cascade layers (`@layer reset, base, components, utilities;`) to control order
- CSS in Blazor: scoped `.razor.css` files (ASP.NET A16)
- Linting with Stylelint, and formatting with Prettier

## Project

**Refactor your styles**: reorganize your UI kit's CSS into layered files with consistent naming, and prove it with a page where a utility class always wins without `!important`.

The full module will include live examples, helpful hints, practice exercises with hidden solutions, the project with a solution, a quick-reference table and self-check questions.
