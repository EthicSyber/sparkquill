---
title: "LX8: Networking"
group: "Part 3: Networks, logs and defence"
summary: "Work out why two machines can't talk, one layer at a time, and use SSH properly: keys, a config file, copying files and tunnels."
status: outline
---
## What this module will cover

- Addresses, routes and `ip`
- Which program listens on which port: `ss`
- DNS with `dig` and `resolvectl`
- `curl` and `nc` for testing a service
- SSH keys, `~/.ssh/config`, `rsync` and tunnels
- Watching packets with `tcpdump`

## Project

**netcheck**: a script that tests address, route, DNS, port and HTTP in order, and names the first thing that's broken.
