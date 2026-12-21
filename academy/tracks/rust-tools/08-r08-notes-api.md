---
title: "R8: A notes API"
group: "Part 3: Networked and shipped"
summary: Build a small REST API with axum and SQLite, with JSON in and out, shared state, error responses, an API key, and integration tests.
status: outline
---
## What this module will cover

- **axum** routing, handlers and extractors (`Path`, `Query`, `Json`, `State`)
- SQLite with **rusqlite** behind `spawn_blocking`, or **sqlx** with async queries
- An error type that turns into proper HTTP responses (`IntoResponse`)
- Validation, pagination and search
- A middleware that checks an API key in constant time
- Integration tests that call the router directly with `tower::ServiceExt::oneshot`

## Project

**notes API**: `GET/POST /notes`, `GET/PATCH/DELETE /notes/{id}`, `GET /notes?search=rust&page=2`, JSON errors with the right status codes, an `X-Api-Key` header for writes, and a `/health` endpoint. The C# ASP.NET track builds the same kind of API in A8, so you can compare the two.

Like R1–R4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions.
