---
title: "N9: Ship it"
group: "Part 4: NoSQL in applications"
summary: Get the recipe box ready for production - users and roles, Redis ACLs, TLS, configuration from the environment, backups you've restored, monitoring, and CI that tests against real MongoDB and Redis containers.
status: outline
---
## What this module will cover

- Turning on authentication, least-privilege users for the app, and Redis ACLs
- TLS connections and connection strings kept out of code
- `mongodump` backups on a schedule, and a restore rehearsal
- Health checks, slow-query logs, and memory and eviction settings for Redis
- GitHub Actions with MongoDB and Redis service containers running the test suite

## Project

**recipebox, shipped**: the N5 tool with a locked-down configuration, a backup and restore script, and a CI workflow that runs every test against real servers.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
