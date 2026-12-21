---
title: "P7: Tasks REST API"
group: "Part 3: Building services"
summary: A typed REST API with FastAPI and Pydantic, backed by SQLite, with validation, error handling, automatic docs and tests.
status: outline
---
## What this module will cover

- REST basics: resources, methods, status codes
- FastAPI routes, path and query parameters, request bodies
- Pydantic models for input and output, validation errors
- Dependencies for the database session and an API key
- SQLModel (or sqlite3) for storage
- Testing every endpoint with `TestClient`
- Comparing it with the ASP.NET Core Books API

## Project

**Tasks API**: create, list, filter, update and delete tasks, with interactive docs at `/docs`, and a test suite that runs in under a second.

References: [FastAPI](/python-reference/fastapi), [pytest](/python-reference/pytest).
