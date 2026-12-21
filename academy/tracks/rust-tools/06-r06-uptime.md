---
title: "R6: uptime, a website checker"
group: "Part 3: Networked and shipped"
summary: Check a list of websites concurrently with tokio and reqwest, measure response times, limit concurrency, and report as a table or JSON.
status: outline
---
## What this module will cover

- `async fn`, `.await`, and why Rust needs a runtime (tokio)
- One shared `reqwest::Client`, timeouts and redirects
- Running many checks at once with `JoinSet`, limited by a `Semaphore`
- Reading the site list from a TOML file with serde
- Measuring latency with `Instant`, and percentiles
- A `--watch` mode with `tokio::time::interval` and Ctrl+C handling with `tokio::signal`

## Project

**uptime**: `uptime sites.toml` checks every URL (expected status, optional text that must appear on the page, a timeout per site), prints a coloured table with response times, writes `--json` for other tools, and exits non-zero if any site is down, so it can run from cron or CI.

Like R1–R4, the full module will include explanations, hints, practice exercises with hidden solutions, the project with a step-by-step solution and tests, a quick-reference table and self-check questions.
