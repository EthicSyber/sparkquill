---
title: Processes and signals
group: The system
summary: ps, top and /proc, process states, signals and the right order to stop something, background jobs, priorities and limits, and strace.
---
```text
$ sleep 300 &
$ ps -o pid,ppid,user,stat,etime,rss,args -p $!
    PID    PPID USER     STAT     ELAPSED   RSS COMMAND
   1161    1148 ubuntu   S          00:00  8180 sleep 300
$ ps -eo pid,user,%cpu,%mem,args --sort=-%mem | head -4 | cut -c 1-90
    PID USER     %CPU %MEM COMMAND
    338 root      2.4  1.0 /usr/bin/python3 /usr/bin/networkd-dispatcher --run-startup-tri
    217 root      1.5  0.5 /usr/lib/systemd/systemd-journald
      1 root      3.8  0.5 /sbin/init
$ pgrep -a sleep
1161 sleep 300
```

## States

| `STAT` | Means |
|---|---|
| `R` | running, or ready to run |
| `S` | sleeping until something happens |
| `D` | waiting for a disk or the network. It can't be killed now |
| `T` | stopped, with Ctrl+Z for example |
| `Z` | ended, and the parent hasn't asked for the status |

Extra letters: `s` leader of a session, `l` several threads, `+` in the foreground, `<` and `N` high and low priority.

## Signals

| Signal | Number | Means |
|---|---|---|
| `TERM` | 15 | please stop. The default of `kill` |
| `INT` | 2 | Ctrl+C |
| `HUP` | 1 | the terminal is gone. Many services read their settings again |
| `QUIT` | 3 | Ctrl+\\, with a core dump |
| `KILL` | 9 | the kernel ends it. It can't clean up |
| `STOP`, `CONT` | 19, 18 | pause, go on |
| `USR1`, `USR2` | 10, 12 | whatever the program decides |

First `TERM`, wait some seconds, and only then `KILL`. `timeout -k 5 60 cmd` does exactly this after 60 seconds.

```text
$ kill %1; wait %1; echo "status $?"
status 143
$ timeout 0.5 sleep 5; echo "status $?"
status 124
```

143 is 128 + 15, so it died of `TERM`. `timeout` answers with 124.

A process in the state `D` ignores even `KILL` until the disk answers. A zombie is dead already. Its **parent** has to be repaired or ended.

## Jobs

`cmd &` starts in the background, Ctrl+Z pauses, `bg` and `fg` continue, `jobs` lists. To let something run after you've logged out, use `systemd-run --user cmd` or `tmux`. `nohup cmd &` works, too.

## What's it doing?

```text
$ sleep 300 & pid=$!
$ sudo ls -l /proc/$pid/cwd /proc/$pid/exe | awk '{ print $9, $10, $11 }'
/proc/1187/cwd -> /home/ubuntu
/proc/1187/exe -> /usr/lib/cargo/bin/coreutils/sleep
$ sudo cat /proc/$pid/wchan; echo
hrtimer_nanosleep
$ sudo timeout 2 strace -p $pid 2>&1 | head -3
strace: Process 1187 attached
restart_syscall(<... resuming interrupted clock_nanosleep ...>strace: Process 1187 detached
 <detached ...>
$ strace -c -f ls / 2>&1 >/dev/null | head -5
% time     seconds  usecs/call     calls    errors syscall
------ ----------- ----------- --------- --------- ------------------
 28.48    0.009391         293        32           mmap
 16.35    0.005391        5391         1           execve
 11.60    0.003824         318        12         1 openat
$ kill $pid
```

| Question | Command |
|---|---|
| Which files are open? | `sudo lsof -p PID`, `ls -l /proc/PID/fd` |
| Who has this file open? | `sudo fuser -v FILE`, `sudo lsof FILE` |
| Which settings did it get? | `sudo tr '\0' '\n' < /proc/PID/environ` |
| Which files does it look for? | `strace -f -e trace=%file cmd` |
| What does it send? | `strace -f -e trace=%network -s 200 cmd` |

## Priority and limits

`nice -n 10 cmd` is polite to others, and `renice` changes it later. `ionice -c 3 cmd` uses the disk only when nobody else does. `ulimit -n` shows how many files a process may open. For services, `LimitNOFILE=` in the unit counts, and not `ulimit`. For firm limits, use a [cgroup](/linux-reference/cgroups).
