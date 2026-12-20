---
title: "A5: Middleware and the request pipeline"
group: "Part 1: The web and APIs"
summary: How the pipeline works, built-in middleware and its order, writing custom middleware, short-circuiting, and endpoint filters.
status: outline
---
## What this module will cover

- The pipeline as nested functions
- Order: exception handling, HTTPS, static files, routing, CORS, auth, endpoints
- Writing inline and class-based middleware
- Endpoint filters
- Request timing and correlation IDs

## Project

**Request inspector**: middleware that adds a correlation ID, times every request and logs slow ones.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
