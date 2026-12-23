---
title: "LX6: Services and timers"
group: "Part 2: A running system"
summary: Run your own program as a systemd service that starts at boot, restarts after a crash and can touch only what it needs, and schedule jobs with timers.
status: outline
---
## What this module will cover

- `systemctl` and what a unit file says
- Writing a service with its own user
- Restarting after a crash, and dependencies
- Sandboxing: `ProtectSystem`, `PrivateTmp` and friends
- Timers compared with cron
- Finding out why a service won't start

## Project

A status page that runs as a locked-down service, and the LX5 backup on a nightly timer.
