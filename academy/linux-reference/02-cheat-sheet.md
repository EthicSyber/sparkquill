---
title: Cheat sheet
group: Start here
summary: One page of the commands you'll use most, sorted by what you want to do, with links to the full pages.
---
Anything in capital letters is for you to replace. `man COMMAND` has every option, and `/` searches in it.

## Look around

| Command | What you get |
|---|---|
| `pwd`, `cd DIR`, `cd -` | where you are, go there, go back |
| `ls -lah` | all files with rights, owner and readable sizes |
| `tree -L 2` | the folders as a tree, two levels deep |
| `file NAME` | what's really in a file |
| `stat NAME` | everything the inode knows |
| `type NAME` | what the shell would run: alias, function, built-in or file |

## Files

| Command | What it does |
|---|---|
| `cp -a SRC DST` | copies with rights, times and links |
| `mv -n`, `cp -n` | never writes over anything |
| `rm -ri DIR` | asks before each file |
| `mkdir -p A/B/C` | makes all of them, and is quiet if they're there |
| `ln -s TARGET LINK` | a symbolic link |
| `find . -name '*.log' -mtime -1` | log files changed within a day ([more](/linux-reference/find-and-xargs)) |
| `tar czf A.tgz DIR`, `tar xzf A.tgz` | pack, unpack ([more](/linux-reference/archives-and-copies)) |

## Text

| Command | What it does |
|---|---|
| `less FILE` | read (`/` to search, `G` for the end, `F` to follow, `q` to leave) |
| `grep -rn WORD DIR` | where a word is, with line numbers ([more](/linux-reference/grep-and-regular-expressions)) |
| `cut -d: -f1 FILE` | the first field of each line |
| `sort \| uniq -c \| sort -rn` | how often each line occurs, most frequent first |
| `awk '{ s += $5 } END { print s }'` | the sum of a column ([more](/linux-reference/awk)) |
| `sed -i 's/OLD/NEW/' FILE` | replaces in a file ([more](/linux-reference/sed)) |
| `diff -u OLD NEW` | what has changed |

## Processes and services

| Command | What it does |
|---|---|
| `ps aux --sort=-%mem \| head` | who uses the most memory |
| `pgrep -a NAME`, `pkill NAME` | find or stop by name |
| `kill PID`, `kill -9 PID` | please stop, stop at once |
| `systemctl status UNIT` | how a service is, with its last messages |
| `journalctl -u UNIT -f` | follow its messages |
| `systemctl --failed` | everything that has failed |

## Disk and memory

| Command | What it does |
|---|---|
| `df -h`, `df -i` | free space, free inodes |
| `du -xh / \| sort -h \| tail` | the largest folders of this disk |
| `free -h` | memory: look at **available**, not at free |
| `lsblk -f` | disks, partitions and file systems |

## Network

| Command | What it does |
|---|---|
| `ip -br a`, `ip r` | addresses, routes |
| `ss -tlnp` | who listens for connections (with `sudo` for the names) |
| `dig +short NAME` | the address of a name |
| `curl -v URL` | a request, with everything that happens |
| `ssh -L 8080:localhost:80 HOST` | port 80 over there as 8080 here |

## Users and rights

| Command | What it does |
|---|---|
| `id`, `who`, `w` | who am I, who's here, what are they doing |
| `sudo -l` | what I may do as root |
| `chmod 640 F`, `chown U:G F` | rights and owner |
| `getfacl F` | rights beyond owner and group |

## A script that stops at mistakes

```bash
#!/bin/bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
```

`-e` stops at a failed command, `-u` at a variable that isn't set, and `pipefail` lets a pipe fail when any part of it does. It has [holes that you should know](/linux-reference/functions-and-errors).
