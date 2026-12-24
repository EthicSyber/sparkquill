---
title: "How to: find out who was on a server"
group: How to
summary: The first half hour on a machine that may have been broken into - what to save first, where to look for logins, processes, connections and things that start by themselves.
---
Something is strange, and you want to know if somebody has been here. The order matters: what disappears first is saved first.

> [!PITFALL]
> If it's a real incident at work, call the people who are responsible **before** you change anything. Don't restart the machine: memory, connections and `/tmp` would be gone. Don't delete what you find.

## 1. What disappears first

```text
$ mkdir -p ~/case && cd ~/case
$ date -u +%FT%TZ > when; uptime | cut -c 1-60
 19:37:14 up 9 min,  2 users,  load average: 0.63, 0.95, 0.7
$ sudo ss -tunap > connections; ps -eo pid,ppid,user,lstart,args --forest > processes; who -a > here; sudo lsof -nP +L1 > deleted 2>/dev/null
$ wc -l *
   12 connections
    0 deleted
    1 here
  127 processes
    1 when
  141 total
```

`lsof +L1` lists files that are open and have been deleted. A program that removed its own file is a strong sign.

If you can, copy the output straight to another machine: `... | ssh you@safe 'cat > file'`. For a virtual machine, take a snapshot **with memory** first.

## 2. Who has logged in?

```text
$ sudo journalctl -u ssh -g 'Accepted|Failed' --no-pager -o short-iso 2>/dev/null | tail -2 | cut -c 1-110
2026-12-24T19:37:03+00:00 sparkbox sshd-session[1813]: Accepted publickey for ubuntu from 10.0.2.2 port 51064
2026-12-24T19:37:09+00:00 sparkbox sshd-session[1860]: Accepted publickey for root from 10.0.2.2 port 51072 ss
$ sudo journalctl _COMM=sudo -g 'COMMAND=' --no-pager -o cat | awk -F 'COMMAND=' '{ print $2 }' | sort | uniq -c | sort -rn | head -3 | cut -c 1-90
      3 /usr/bin/systemctl daemon-reload
      2 /usr/bin/umount /mnt/data
      2 /usr/bin/mount /dev/loop0 /mnt/data
```

Look for logins at strange times, from strange addresses, and for a success after many failures. `sudo grep Accepted /var/log/auth.log*` reaches further back. Compare the fingerprint of each key with those you know: `ssh-keygen -lf ~/.ssh/authorized_keys`.

## 3. What runs?

```text
$ sudo ls -l /proc/[0-9]*/exe 2>/dev/null | grep -E '/tmp|/dev/shm|/var/tmp|\(deleted\)' || echo "nothing from a temporary folder"
nothing from a temporary folder
$ ps -eo pid,user,%cpu,args --sort=-%cpu | sed -n '2,3p' | cut -c 1-80
   1969 ubuntu    157 ps -eo pid,user,%cpu,args --sort=-%cpu
   1971 ubuntu    114 cut -c 1-80
```

A name in square brackets such as `[kworker/0:1]` should belong to the kernel. If `/proc/PID/exe` points to a file, somebody has given it that name.

## 4. What starts by itself?

| Place | Look with |
|---|---|
| services and timers | `systemctl list-unit-files --state=enabled`, `ls -lat /etc/systemd/system` |
| cron | `sudo ls -la /var/spool/cron/crontabs /etc/cron.*` |
| keys | `sudo find / -name 'authorized_keys*' -exec ls -l {} +` |
| logins | `.bashrc`, `.profile`, `/etc/profile.d`, `/etc/pam.d` |
| libraries for all programs | `/etc/ld.so.preload`. It normally doesn't exist |
| programs with extra rights | `sudo find / -xdev -perm -4000`, `sudo getcap -r /` |
| accounts | `awk -F: '$3 == 0' /etc/passwd` should print only root |

## 5. What has changed?

```text
$ sudo find /etc /usr/local /usr/bin -xdev -newerct '1 day ago' -type f -printf '%CY-%Cm-%Cd %CH:%CM %p\n' | sort | tail -3
2026-12-24 19:34 /etc/subgid-
2026-12-24 19:34 /etc/subuid
2026-12-24 19:34 /etc/subuid-
$ sudo dpkg --verify 2>/dev/null | grep -v ' c ' | grep -v missing | head -5
```

`-newerct` looks at the **ctime**, which `touch` can't set back. `dpkg --verify` finds programs that aren't what was installed.

## 6. And then?

If somebody was root here, the machine can't be cleaned. You'd never know if you've found everything. Save the disk, find out how they got in, build a **new** machine from a clean image, change all passwords and keys that were on the old one, and close the hole before it goes back to work.

To be ready the next time, you need to know what the machine looked like before. [sootprint](/tracks/linux-full-scale) does that every night, and [the log hunt](/tracks/linux-foundations/lx09-logs) shows how to work out an attack from the logs.
