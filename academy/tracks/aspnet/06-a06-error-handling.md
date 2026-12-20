---
title: "A6: Error handling and ProblemDetails"
group: "Part 1: The web and APIs"
summary: Exceptions in web apps, the developer exception page, UseExceptionHandler, IExceptionHandler, ProblemDetails (RFC 9457), status code pages, and mapping domain errors.
status: outline
decks: [http-status-codes]
---
## What this module will cover

- What happens when an endpoint throws
- Development vs production error pages
- `AddProblemDetails` and consistent error bodies
- `IExceptionHandler` to map domain exceptions to status codes
- Result types instead of exceptions for expected failures
- Never leak stack traces or secrets

## Project

**Order API**: domain exceptions (`NotFound`, `Conflict`, `ValidationFailed`) mapped to the right status codes and ProblemDetails.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
