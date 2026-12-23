---
title: "LX11: Ship it"
group: "Part 3: Networks, logs and defence"
summary: "Build a small web server from one script: a site behind nginx with HTTPS, a firewall, backups you have restored, and a health check."
status: outline
---
## What this module will cover

- One script from a fresh machine to a running site
- nginx in front of your own service, with HTTPS
- Backups, and practising the restore
- A health check on a timer
- What to write down for the next person

## Project

A complete server built by `setup.sh`, tested by `check.sh`, and rebuilt from its backup.
