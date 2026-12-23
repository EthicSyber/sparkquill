---
title: "LX4: Processes"
group: "Part 2: A running system"
summary: See what is running and what it costs, find the process behind a busy machine or an open file, and stop it properly.
status: outline
---
## What this module will cover

- `ps`, `pgrep`, `top` and `htop`: reading CPU, memory and state
- Parents and children, zombies and orphans
- Signals: asking a process to stop, and forcing it
- Background jobs, `nohup` and `tmux`
- `/proc` and `lsof`: which files a process has open
- `nice` and limits, so one program can't take the machine down

## Project

**procwatch**: a script that reports the busiest processes, deleted files still taking up space, and anything running from a temporary folder.
