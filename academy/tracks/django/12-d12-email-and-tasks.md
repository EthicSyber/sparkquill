---
title: "D12: Email and work in the background"
group: "Part 2: Emberdesk, built to last"
summary: "Send email without making anyone wait, retry when it fails, and never send it for a change that was taken back."
status: outline
---
What this lesson will cover:

- Django's Tasks framework, and a worker that runs them
- `transaction.on_commit`, and the bug you get without it
- retries that don't send the same email twice
- a daily summary on a schedule
