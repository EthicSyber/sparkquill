---
title: "LX10: Hardening"
group: "Part 3: Networks, logs and defence"
summary: "Close what doesn't need to be open: SSH, the firewall, sudo and services, then check the result with a script and keep it that way."
status: outline
---
## What this module will cover

- Deciding what to protect, and from whom
- SSH: keys only, no root, few users
- A firewall with `ufw`
- Narrow sudo rules
- Fail2ban and `auditd`
- Checking a machine against a baseline

## Project

**hardcheck**: a script that tests a server against your rules and fails loudly when something drifts.
