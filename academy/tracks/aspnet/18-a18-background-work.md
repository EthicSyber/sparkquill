---
title: "A18: Background work"
group: "Part 5: Production"
summary: Hosted services, BackgroundService, PeriodicTimer, queues with Channel<T>, and graceful shutdown.
status: outline
---
## What this module will cover

- `IHostedService` and `BackgroundService`
- Scheduled work with `PeriodicTimer`
- Background queues with `Channel<T>`
- Scoped services in background work
- Graceful shutdown

## Project

**Email queue**: endpoints enqueue messages; a background worker sends them with retries.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
