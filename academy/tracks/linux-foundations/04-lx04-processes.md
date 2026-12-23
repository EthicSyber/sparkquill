---
title: "LX4: Processes"
group: "Part 2: A running system"
summary: "A machine is slow, its disk is full of a file nobody can find, and one program refuses to stop. Track all of it down with ps, top, /proc and lsof, then write a script that spots it next time."
labs: [linux-processes, linux-incident-triage]
---
## What you'll build

`procwatch.sh`, a script that says what a machine is busy with and points out what's odd: a program running from a temporary folder, deleted files that still fill the disk, and finished processes nobody cleaned up. First you'll find all of these by hand, on a machine where four programs misbehave on purpose.

## What you'll learn

- What a process is, and how to read `ps` and `top`
- What the load average and the memory numbers really say
- Signals: asking a program to stop, and what to do when it won't
- `/proc` and `lsof`: where a program came from and which files it has open
- Running things in the background, and keeping them running after you log out

## Step 1: start the trouble

Make a folder `~/procs` and save this as `make_trouble.sh`. It only affects your practice machine, and `bash make_trouble.sh stop` puts everything back.

```bash
#!/bin/bash
# make_trouble.sh - start four badly behaved programs to practise on. "bash make_trouble.sh stop" ends them.
set -eu
dir=~/trouble hide=/tmp/.cache-x

if [ "${1:-start}" = stop ]; then
    pkill -KILL -f 'trouble/(app|stubborn)' || true
    pkill -KILL -f "$hide/updater" || true
    rm -rf "$dir" "$hide"
    echo "all quiet"
    exit
fi

mkdir -p "$dir" "$hide"

# 1 and 2: an app that fills its log and never collects a finished child
cat > "$dir/app.py" <<'PY'
import os, subprocess, time
log = open(os.path.expanduser("~/trouble/app.log"), "w")
log.write("request ok\n" * 20_000_000)
log.flush()
subprocess.Popen(["true"])        # it ends at once, and nobody asks how it went
time.sleep(100_000)
PY
nohup python3 "$dir/app.py" > /dev/null 2>&1 &

# 3: a script that ignores polite requests to stop
cat > "$dir/stubborn.sh" <<'SH'
trap '' TERM
while true; do sleep 5; done
SH
nohup bash "$dir/stubborn.sh" > /dev/null 2>&1 &

# 4: something busy, started from a hidden folder in /tmp
cp /bin/bash "$hide/updater"
nohup "$hide/updater" -c 'while true; do :; done' > /dev/null 2>&1 &

sleep 3
rm -f "$dir/app.log"              # somebody "freed" the disk by deleting the big log
echo "trouble started"
```

```text
$ cd ~/procs
$ bash make_trouble.sh
trouble started
```

## Step 2: what is running?

A **process** is a running program. Each has a number (its **PID**), an owner, and a parent that started it. `ps` lists them. `aux` means all users, with details, including those without a terminal:

```text
$ ps aux | head -n 4
USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
root           1  4.1  0.0  23588 14428 ?        Ss   01:16   0:00 /sbin/init
root          41  0.9  0.0  33848 13180 ?        S<s  01:16   0:00 /usr/lib/systemd/systemd-journald
systemd+      53  0.5  0.0  22308 13884 ?        Ss   01:16   0:00 /usr/lib/systemd/systemd-resolved
$ ps aux --sort=-%cpu | head -n 4
USER         PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND
ubuntu       214 94.9  0.0   4948  3532 pts/0    R    01:16   0:03 /tmp/.cache-x/updater -c while true; do :; done
ubuntu       210 12.4  0.0  17784 11796 pts/0    S    01:16   0:00 python3 /home/ubuntu/trouble/app.py
root           1  4.0  0.0  23588 14428 ?        Ss   01:16   0:00 /sbin/init
```

| Column | Meaning |
|---|---|
| `USER`, `PID` | whose it is, and its number |
| `%CPU` | share of **one** processor since it started; 200 means two processors' worth |
| `%MEM`, `RSS` | memory it uses, as a share and in KB |
| `STAT` | state: `R` running, `S` waiting for something, `D` waiting for a disk, `T` stopped, `Z` zombie |
| `TIME` | processor time used so far |
| `COMMAND` | how it was started. In `[brackets]` it's part of the kernel |

A program called `updater` is using a whole processor. Most processes are in state `S`: a healthy machine spends its day waiting.

You can choose the columns with `-o`, and `pgrep` finds PIDs by name. (`-f` searches the whole command line, not only the program's name.)

```text
$ pgrep -a updater
214 /tmp/.cache-x/updater -c while true; do :; done
$ pgrep -af trouble
210 python3 /home/ubuntu/trouble/app.py
212 bash /home/ubuntu/trouble/stubborn.sh
$ ps -o pid,ppid,user,stat,etime,args -p "$(pgrep updater)"
    PID    PPID USER     STAT     ELAPSED COMMAND
    214       1 ubuntu   R          00:03 /tmp/.cache-x/updater -c while true; do :; done
```

`PPID` is the parent, and `ELAPSED` is how long it has been running. `pstree -p` draws the whole family. At the top is PID 1, `systemd`, which the kernel starts at boot and which starts everything else.

## Step 3: watch it live

`top` shows the same information, refreshed every few seconds. `-b -n 1` prints it once, which is handy in scripts:

```text
$ top -b -n 1 | head -n 5
top - 01:16:46 up 24 min,  0 users,  load average: 1.76, 0.68, 0.47
Tasks:  17 total,   2 running,  14 sleeping,   0 stopped,   1 zombie
%Cpu(s): 34.2 us,  2.6 sy,  0.0 ni, 63.2 id,  0.0 wa,  0.0 hi,  0.0 si,  0.0 st
MiB Mem :  16087.1 total,  14602.1 free,    933.3 used,    862.6 buff/cache
MiB Swap:      0.0 total,      0.0 free,      0.0 used.  15153.8 avail Mem
$ nproc
4
$ free -h
               total        used        free      shared  buff/cache   available
Mem:            15Gi       926Mi        14Gi        22Mi       862Mi        14Gi
Swap:             0B          0B          0B
```

While `top` is open: `M` sorts by memory, `P` by processor, `k` stops a process, `1` shows each processor, `q` quits. `htop` is a friendlier version (`sudo apt install htop`).

Two of these numbers are often misread:

- **Load average** counts the processes that want to run (or are stuck waiting for a disk), averaged over 1, 5 and 15 minutes. Compare it with `nproc`, the number of processors. A load of 4 on 4 processors is a machine fully used; 4 on one processor is a queue. Rising from right to left means it's getting worse.
- **Free memory** should be low. Linux uses spare memory to keep copies of files (`buff/cache`) and gives it back when programs need it. The number that matters is **available**.

## Step 4: who are you, updater?

A name proves nothing: anyone can call a program `updater`. The folder `/proc/PID` holds the kernel's own answers about a process:

```text
$ pid=$(pgrep updater)
$ ls -l /proc/$pid/exe /proc/$pid/cwd
lrwxrwxrwx 1 ubuntu ubuntu 0 Dec 23 01:16 /proc/214/cwd -> /home/ubuntu/procs
lrwxrwxrwx 1 ubuntu ubuntu 0 Dec 23 01:16 /proc/214/exe -> /tmp/.cache-x/updater
$ tr '\0' ' ' < /proc/$pid/cmdline; echo
/tmp/.cache-x/updater -c while true; do :; done
$ grep -E '^(Name|State|PPid|Uid)' /proc/$pid/status
Name:   updater
State:  R (running)
PPid:   1
Uid:    1000    1000    1000    1000
```

`exe` is the program file itself. This one runs from `/tmp/.cache-x`: a **hidden** folder, inside a folder that **anyone** can write to. Real software lives in `/usr`, `/opt` or a known home folder. On a server, treat this as a break-in until you've shown otherwise.

> [!TIP]
> In a real investigation, don't kill it yet. First save the evidence: `sudo cp /proc/PID/exe /root/sample` copies the program even if its file has been deleted. Note the command line, the parent, the user, the start time and its network connections (`sudo ss -tunap | grep PID`).

## Step 5: ask it to stop

`kill` sends a **signal** to a process. The name is misleading, because most signals are messages:

| Signal | Number | Means | Can the program refuse? |
|---|---|---|---|
| `TERM` | 15 | please finish; this is what plain `kill` sends | yes |
| `INT` | 2 | what Ctrl+C sends | yes |
| `HUP` | 1 | your terminal closed; many services reload their settings | yes |
| `STOP`, `CONT` | 19, 18 | pause, carry on | `STOP`: no |
| `KILL` | 9 | removed by the kernel at once | no |

```text
$ kill "$pid"
$ sleep 1
$ pgrep updater || echo 'gone'
gone
```

You may only signal your own processes. For anyone else's, use `sudo`. Now the other one:

```text
$ pid=$(pgrep -f stubborn.sh)
$ kill "$pid"
$ sleep 1
$ pgrep -af stubborn.sh
212 bash /home/ubuntu/trouble/stubborn.sh
```

It's still there: the script contains `trap '' TERM`, which ignores the request. Only `KILL` is left, because the program never gets to see that one:

```text
$ kill -KILL "$pid"
$ sleep 1
$ pgrep -f stubborn.sh || echo 'gone'
gone
```

> [!PITFALL]
> Don't start with `kill -9`. A program that gets `TERM` can save its data, remove its lock files and close its connections. With `KILL` it can't do any of that. Ask first, wait a few seconds, then force it.

`pkill NAME` finds and signals in one step. Run `pgrep -a NAME` first and read what it matches.

## Step 6: the disk is full of nothing

Somebody saw a huge `app.log` and deleted it, but the space didn't come back. Look for files that are **deleted but still open**:

```text
$ ls ~/trouble
app.py  stubborn.sh
$ lsof -nP +L1
COMMAND PID   USER FD   TYPE DEVICE  SIZE/OFF NLINK   NODE NAME
python3 210 ubuntu 3w   REG   0,67 220000000     0 942135 /home/ubuntu/trouble/app.log (deleted)
```

Deleting removes a file's *name*. The contents stay on disk as long as some process has the file open, and here `python3` still does: 220 MB that `ls` and `du` can't see. There are two ways to get the space back: restart the program, or empty the file through the process that holds it:

```text
$ pid=$(pgrep -f app.py)
$ ls -l /proc/$pid/fd | grep deleted
l-wx------ 1 ubuntu ubuntu 64 Dec 23 01:16 3 -> /home/ubuntu/trouble/app.log (deleted)
$ : > /proc/$pid/fd/3
$ lsof -nP +L1
COMMAND PID   USER FD   TYPE DEVICE SIZE/OFF NLINK   NODE NAME
python3 210 ubuntu 3w   REG   0,67        0     0 942135 /home/ubuntu/trouble/app.log (deleted)
```

`fd` lists the files a process has open; `3` is the number in the listing. `:` does nothing, and `>` empties the target. That's why the right way to shrink a log in use is `truncate -s 0 app.log`, not `rm`.

`lsof` answers other questions too. `lsof /srv/file` shows who has a file open, `sudo lsof -i :80` who is on a network port, and `lsof -u maya` everything of one user.

## Step 7: a zombie

```text
$ ps -eo pid,ppid,stat,args | awk '$3 ~ /^Z/'
    217     210 Z    [true] <defunct>
```

A **zombie** is a process that has finished. It uses no processor and no memory. Only its line in the table remains, until its parent asks how it ended, and this parent never asks. You can't kill it, since it's already dead. If there are only a few, ignore them. If they pile up, the *parent* has a bug: stop that, and the zombies go with it.

```text
$ kill "$pid"
$ sleep 1
$ ps -eo stat | grep -c Z
0
```

> [!TIP]
> `ps aux | grep updater` also finds the `grep` itself, because its command line contains the word. `ps aux | grep '[u]pdater'` doesn't: the pattern still matches `updater`, but the text `[u]pdater` doesn't match the pattern. `pgrep` never lists itself.

## Step 8: jobs of your own

End a command with `&` and it runs in the background while you carry on:

```text
$ sleep 60 &
$ jobs
[1]+  Running                    sleep 60 &
$ kill %1; wait
```

| You press or type | It does |
|---|---|
| Ctrl+Z | pauses the program in front of you |
| `bg`, `fg` | carries on in the background, brings it back to the front |
| `jobs`, `kill %1` | lists your jobs, stops number 1 |
| `nohup CMD &` | keeps running after you log out; output goes to `nohup.out` |
| `timeout 10 CMD` | stops it if it takes more than 10 seconds |
| `nice -n 10 CMD` | runs it politely, giving way to everything else |

For long work over SSH, use `tmux` (`sudo apt install tmux`). Type `tmux`, start your job, press Ctrl+B then D to leave, and it goes on without you. `tmux attach` brings it back, even after your connection dropped. A program that should *always* run belongs in a service, which is [LX6](/tracks/linux-foundations/lx06-services-and-timers).

## Practice

Start the trouble again first.

**1.** Show the three processes that use the most memory, with only their memory, PID and name.

:::hint
`ps -eo` takes a list of columns. `rss` is the memory in KB, and `comm` the short name.
:::

:::solution
```text
$ ps -eo rss,pid,comm --sort=-rss | head -n 4
  RSS     PID COMMAND
31480     108 unattended-upgr
29264      86 networkd-dispat
14428       1 systemd
```
:::

**2.** Pause `updater`, check its state, then let it carry on.

:::solution
```text
$ pkill -STOP updater
$ ps -o pid,stat,comm -p "$(pgrep updater)"
    PID STAT COMMAND
    559 T    updater
$ pkill -CONT updater
$ ps -o pid,stat,comm -p "$(pgrep updater)"
    PID STAT COMMAND
    559 R    updater
```

`T` is stopped. Pausing is a good first move on something suspicious: it does no more harm, and all the evidence stays in place.
:::

**3.** Which process has `~/trouble/stubborn.sh` open?

:::solution
```text
$ lsof ~/trouble/stubborn.sh
COMMAND PID   USER  FD   TYPE DEVICE SIZE/OFF   NODE NAME
bash    557 ubuntu 255r   REG   0,67       42 942093 /home/ubuntu/trouble/stubborn.sh
```

Bash reads a script as it runs it, so it keeps the file open. That's also why editing a running script can have strange effects.
:::

## Project solution

> [!PROJECT]
> Write `procwatch.sh`. It prints the load and the number of processors, the three busiest processes and the three biggest, then warns about programs running from `/tmp`, `/var/tmp` or `/dev/shm`, programs whose own file was deleted, deleted files over 10 MB that are still open, and zombies. It ends with status 1 if it warned about anything, so other programs can use the answer.

:::hint
`readlink /proc/PID/exe` prints the program's path. Loop over `/proc/[0-9]*`. When the file is gone, the kernel adds ` (deleted)` to the path.
:::

:::hint A second hint, about lsof
`lsof -F psn` prints one item per line, each starting with a letter: `p` for the PID, `s` for the size and `n` for the name. That's easy to read with `awk`, unlike the usual columns.
:::

:::solution Project solution
`procwatch.sh`:

```bash
#!/bin/bash
# procwatch.sh - what is this machine busy with, and is anything odd? Run it with sudo to see every process.
# Ends with status 1 if it found something to look at.
found=0
warn() { echo "  ! $*"; found=1; }

echo "== Load"
read -r one five fifteen _ < /proc/loadavg
echo "  $one $five $fifteen on $(nproc) processors"

echo "== Busiest"
ps -eo pcpu,pid,user,comm --sort=-pcpu --no-headers | head -n 3
echo "== Biggest in memory"
ps -eo rss,pid,user,comm --sort=-rss --no-headers | head -n 3 | awk '{ printf "%4d MB %7d %-10s %s\n", $1 / 1024, $2, $3, $4 }'

echo "== Checks"
# programs that run from a folder anyone can write to, or whose file is gone
for dir in /proc/[0-9]*; do
    exe=$(readlink "$dir/exe" 2> /dev/null) || continue
    case $exe in
        /tmp/* | /var/tmp/* | /dev/shm/*) warn "pid ${dir#/proc/} runs from $exe" ;;
        *' (deleted)') warn "pid ${dir#/proc/} runs a deleted file: $exe" ;;
    esac
done

# deleted files that still take up space (over 10 MB)
while read -r pid size name; do
    warn "pid $pid holds $((size / 1000000)) MB in a deleted file: $name"
done < <(lsof -nP +L1 -F psn 2> /dev/null | awk '
    /^p/ { pid = substr($0, 2) }
    /^s/ { size = substr($0, 2) }
    /^n/ { if (size > 10000000) print pid, size, substr($0, 2) }')

# zombies: finished, but never collected by their parent
while read -r pid ppid name; do
    warn "pid $pid ($name) is a zombie, its parent is pid $ppid"
done < <(ps -eo stat,pid,ppid,comm --no-headers | awk '$1 ~ /^Z/ { print $2, $3, $4 }')

if [ "$found" -eq 0 ]; then echo "  nothing odd"; fi
exit "$found"
```

```text
$ bash make_trouble.sh
trouble started
$ sudo bash procwatch.sh
== Load
  2.09 0.81 0.52 on 4 processors
== Busiest
99.3     648 ubuntu   updater
11.9     644 ubuntu   python3
 1.0       1 root     systemd
== Biggest in memory
  30 MB     108 root       unattended-upgr
  28 MB      86 root       networkd-dispat
  16 MB      41 root       systemd-journal
== Checks
  ! pid 648 runs from /tmp/.cache-x/updater
  ! pid 644 holds 220 MB in a deleted file: /home/ubuntu/trouble/app.log (deleted)
  ! pid 651 (true) is a zombie, its parent is pid 644
$ bash make_trouble.sh stop
all quiet
```

`check.sh` starts the trouble, looks for each warning, stops it all, and makes sure the script then stays quiet:

```bash
#!/bin/bash
# check.sh - does procwatch.sh notice the trouble, and stay quiet without it?
bad=0
want() { if grep -q -- "$2" <<< "$1"; then echo "ok    finds: $2"; else echo "FAIL  no line with: $2"; bad=1; fi; }

bash make_trouble.sh > /dev/null
out=$(sudo bash procwatch.sh) && { echo "FAIL  status should be 1 with trouble running"; bad=1; }
want "$out" 'runs from /tmp/.cache-x/updater'
want "$out" '220 MB in a deleted file'
want "$out" 'is a zombie'

bash make_trouble.sh stop > /dev/null
sleep 1
if out=$(sudo bash procwatch.sh); then echo "ok    quiet when all is well"; else echo "FAIL  still complains:"; echo "$out"; bad=1; fi
if [ "$bad" -eq 0 ]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ bash check.sh
ok    finds: runs from /tmp/.cache-x/updater
ok    finds: 220 MB in a deleted file
ok    finds: is a zombie
ok    quiet when all is well
all checks passed
```

The last test matters as much as the others. A check that complains when nothing is wrong soon gets ignored. After an update you may see a warning about a deleted program file: a service is still running the old version and needs a restart.
:::

## Quick reference

| Job | Command |
|---|---|
| everything, busiest first | `ps aux --sort=-%cpu \| head` |
| find a PID | `pgrep -a NAME`, `pgrep -af TEXT` |
| live view, load, memory | `top`, `uptime`, `free -h` |
| where a program came from | `ls -l /proc/PID/exe /proc/PID/cwd` |
| ask it to stop, then force it | `kill PID`, `kill -KILL PID` |
| pause, carry on | `kill -STOP PID`, `kill -CONT PID` |
| deleted files still using space | `sudo lsof +L1` |
| who has this file, this port | `lsof FILE`, `sudo lsof -i :80` |
| background, survive logging out | `CMD &`, `nohup CMD &`, `tmux` |

## Self-check

1. The load average is 3.5. Is the machine overloaded?

:::answer
It depends on the number of processors (`nproc`). On 8 it's less than half busy; on 1, processes are queueing. The trend across the three numbers matters too.
:::

2. Why try `kill PID` before `kill -KILL PID`?

:::answer
`TERM` lets the program finish properly: save, clean up, close connections. `KILL` ends it on the spot, which can leave half-written files and stale locks.
:::

3. You delete a 10 GB log, but `df` shows no change. What happened?

:::answer
A process still has the file open, so its contents stay on disk without a name. Find it with `sudo lsof +L1`, then restart the program or empty the file through `/proc/PID/fd/N`.
:::

4. How do you find out which program file a process is really running?

:::answer
`ls -l /proc/PID/exe`. The name in `ps` can be anything the program likes; the `exe` link comes from the kernel.
:::

## Checkpoint

You can find out what a machine is doing and why, and end it cleanly. The [process lab](/labs/linux-processes) has another slow server for you, and [incident triage](/labs/linux-incident-triage) adds an intruder. `procwatch.sh` used functions, loops and tests, and [LX5](/tracks/linux-foundations/lx05-bash-scripts) explains them properly.
