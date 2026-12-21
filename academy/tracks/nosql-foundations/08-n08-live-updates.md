---
title: "N8: Live updates"
group: "Part 4: NoSQL in applications"
summary: React to changes as they happen - MongoDB change streams, Redis streams with consumer groups for a job queue that can't lose work, retries, acknowledgements and idempotent handlers.
status: outline
---
## What this module will cover

- MongoDB change streams: watching inserts and updates, resume tokens after a restart
- Redis streams: `XADD`, consumer groups, `XREADGROUP`, `XACK`
- Recovering stuck jobs with `XAUTOCLAIM`, and dead-letter handling
- At-least-once delivery, and making handlers safe to run twice
- Pub/sub for live notifications, and when it's the wrong tool

## Project

**alertd**: a worker that watches the SSH log for new failed-login bursts via a change stream, queues alerts in a Redis stream, and delivers each exactly once to the console, surviving restarts.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
