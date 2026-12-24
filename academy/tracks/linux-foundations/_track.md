---
title: "Linux from the ground up"
summary: "Learn Linux by looking after a real machine: tidy an inherited server, dig answers out of logs, share files safely, run services, find an attacker's tracks and lock the door."
project: 13 projects → a server you built, checked and can rebuild
school: Linux
order: 80
decks: [sysrecon-linux, shells-use-cases]
quiz: linux-foundations-quiz
labs: [bash-basics, linux-permissions, linux-processes, linux-bash-scripting, linux-disk-space, linux-networking, linux-log-hunt, linux-hardening]
tags: [administration, scripting, hardening, linux, bash]
---
## How this track works

You learn Linux here by **looking after a machine**. Every module gives you a situation, such as a messy folder, a slow server or a log full of failed logins, and the commands that deal with it. No experience is needed: it starts at the very first prompt.

Every module has:

- **what you'll build** and **what you'll learn**
- the work, step by step, with the real output of every command
- practice tasks with hidden solutions
- a project with a `check.sh` or a test that shows your result is right (from LX1 on)
- a quick-reference table and a self-check

The outputs come from a real Ubuntu 26.04 machine. Your dates, process numbers and sizes will be different.

> [!TIP]
> Type the commands instead of pasting them. Your fingers learn the options, and typing mistakes teach you to read error messages.

## Why learn Linux

Most servers, nearly all cloud machines and containers, and many of the devices around you run Linux. If you write software, it will probably run there. If you work in security, most of what you defend, investigate or test is a Linux machine, and the tools of the trade expect you to be at home in its shell.

## The path

| Module | Project | You'll learn |
|---|---|---|
| LX0 | A Linux machine of your own | virtual machines, the prompt, `apt`, `nano`, snapshots |
| LX1 | The inherited server | paths, `ls`, `less`, `find`, `du`, copying and deleting, links, `tar` |
| LX2 | A web log report | pipes and redirects, `grep`, `sort`, `uniq`, `sed`, `awk` |
| LX3 | A shared team folder | users, groups, `sudo`, `chmod`, setgid, the sticky bit, ACLs |
| LX4 | A process watcher | `ps`, `top`, signals, jobs, `/proc`, limits |
| LX5 | A backup script | `set -euo pipefail`, functions, tests, loops, traps, ShellCheck |
| LX6 | A web service and a nightly job | systemd units, `systemctl`, `journalctl`, timers, sandboxing |
| LX7 | A second disk | `lsblk`, `mkfs`, `mount`, `fstab`, `df`, `apt`, unattended updates |
| LX8 | A connection check-up | `ip`, `ss`, DNS, `curl`, `tcpdump`, SSH keys and tunnels |
| LX9 | An SSH attack, from the logs | `journalctl`, `/var/log`, rotation, building a timeline |
| LX10 | A hardened server and a checker | SSH settings, `ufw`, sudo rules, Fail2ban, auditd |
| LX11 | A small server, start to finish | nginx, TLS, one setup script, backups, a restore drill |
| LX12 | A release you can pull the plug on | switching in one step, health checks and going back, `BASH_ENV`, a `DEBUG` trap, `kill -9` before every command |

All thirteen modules are written.

## Related

- The [Linux reference](/linux-reference/) for looking things up while you build
- [Linux full scale](/tracks/linux-full-scale) is the next step: large projects that grow over several lessons
- The **Linux system recon** and **Shells** quiz decks, and the Terminal Labs linked on each module
- [Log practice in the data dashboard](/data-dashboard#ssh-attack): an SSH attack to explore as charts
