---
title: "K5: SSH on Linux"
group: "Part 3: Endpoints and servers"
summary: Hunt through Linux syslog for an SSH brute force against a web server - parsing free-text messages with parse and parse-where, invalid users versus wrong passwords, the login that finally worked, and what the account did with sudo.
status: outline
---
## What this module will cover

- Linux logs in the `Syslog` table: facilities, severities and `ProcessName`
- `parse`, `parse-where` and `parse kind=regex` to turn `sshd` messages into columns
- invalid users, wrong passwords and accepted keys: what each message means
- the successful password login after a run of failures, and `sudo` straight after it
- a reusable `SshEvents` function that every later hunt can build on

## Project

**k5-ssh-on-linux**: queries that parse `sshd` and `sudo` messages, find the brute force on `web-01`, the account it broke into and the first thing it did as root, with `expected.txt` and `check.sh`.

The full module will include explanations, helpful hints, practice exercises with hidden solutions, the project with a tested solution, a quick-reference table and self-check questions.
