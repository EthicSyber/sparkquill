---
title: "How to: find out why a server is slow"
group: How to
summary: Ten commands in a fixed order that show within a minute whether it's the processor, the memory, the disk or the network, and which process is to blame.
---
"The server is slow" can mean four things: it computes, it has no memory left, it waits for the disk, or it waits for somebody else. Find out **which one** first, and only then who.

## The first minute

```text
$ uptime
 19:40:42 up 13 min,  2 users,  load average: 0.94, 0.91, 0.77
$ cat /proc/pressure/{cpu,memory,io} | grep some
some avg10=9.50 avg60=5.19 avg300=3.18 total=52866174
some avg10=0.00 avg60=0.00 avg300=0.00 total=0
some avg10=0.00 avg60=0.26 avg300=0.59 total=4858276
$ vmstat 1 3 | cut -c 1-99
procs -----------memory---------- ---swap-- -----io---- -system-- -------cpu-------
 r  b   swpd   free   buff  cache   si   so    bi    bo   in   cs us sy id wa st gu
 1  0      0 1163388  35388 1588004    0    0  1846   153  967    1 10  8 81  0  0  0
 0  0      0 1163452  35388 1588004    0    0     0     0  466  166  1  2 97  0  0  0
 0  0      0 1163452  35388 1588004    0    0     0     0  469  175  0  2 98  0  0  0
$ free -m
               total        used        free      shared  buff/cache   available
Mem:            2901         424        1136           4        1585        2476
Swap:              0           0           0
```

| Look at | If it's high |
|---|---|
| `cpu some avg10` | processes wait for the processor |
| `memory some avg10` | the kernel is busy finding free memory |
| `io some avg10` | processes wait for the disk |
| `vmstat`: `r` | ready to run. More than processors (`nproc`) is too much |
| `vmstat`: `b` | blocked, usually by a disk |
| `vmstat`: `si`, `so` | swapping. Anything but 0 for a long time is bad |
| `vmstat`: `us`, `sy`, `wa`, `st` | programs, kernel, waiting for disks, **stolen** by other machines on the same host |

If `/proc/pressure` isn't there, the kernel runs without it. The rest still works.

The first line of `vmstat` is the average since the start. Ignore it. In `free`, **available** counts and not **free**: Linux uses spare memory for files, and gives it back when it's needed.

## Processor

```text
$ (while :; do :; done) & busy=$!; sleep 2
$ ps -eo pid,user,%cpu,stat,args --sort=-%cpu | head -3 | cut -c 1-80
    PID USER     %CPU STAT COMMAND
   2602 ubuntu    101 R    bash -l
   2607 ubuntu    100 R+   ps -eo pid,user,%cpu,stat,args --sort=-%cpu
$ top -b -n 1 -d 1 | sed -n '7,9p'
    PID USER      PR  NI    VIRT    RES    SHR S  %CPU  %MEM     TIME+ COMMAND
   2602 ubuntu    20   0    6112   2992   1444 R  92.9   0.1   0:03.35 bash
   2613 ubuntu    20   0    8220   5600   3548 R  28.6   0.2   0:00.15 top
$ kill $busy; wait 2>/dev/null
```

`ps` shows the average over the life of a process, and `top` what's happening now. `sudo perf top -p PID` shows in which function it spends its time.

## Memory

- `ps -eo pid,rss,args --sort=-rss | head`: who has the most.
- `journalctl -k -g 'out of memory|oom'`: was somebody killed?
- `systemctl show UNIT -p MemoryCurrent -p MemoryMax`: is a [cgroup](/linux-reference/cgroups) at its limit, although the machine has plenty?

## Disk

- `iostat -xz 1` (package `sysstat`): `r_await` and `w_await` are the milliseconds for one request. More than 10 on an SSD is a lot.
- `sudo iotop -oPa`: who reads and writes.
- `ps -eo pid,stat,wchan,args | awk '$2 ~ /D/'`: who's waiting right now.
- `df -h; df -i`: a full disk slows many programs down before it stops them.

## None of them?

Then it's **waiting for somebody else**: a database, a name server, another service.

```text
$ python3 -c 'import time; time.sleep(2)' & sleep 1; sudo strace -T -p $! 2>&1 | grep nanosleep | cut -c 1-99
clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, {tv_sec=814, tv_nsec=985857080}, NULL) = 0 <0.92769
[1]+  Done                       python3 -c 'import time; time.sleep(2)'
$ ss -tn state established | head -3
Recv-Q Send-Q Local Address:Port Peer Address:Port
0      0          10.0.2.15:22       10.0.2.2:47628
0      0          10.0.2.15:22       10.0.2.2:47612
```

- `strace -f -T -p PID` shows each system call, with the time that it took at the end of the line.
- `time dig example.org`: DNS that needs five seconds makes everything slow.
- `ss -ti` shows `retrans`: packets that had to be sent again.

## Write it down

Note what you saw and when, before you restart anything. A restart often helps, and it destroys every trace of the reason. `sar` (package `sysstat`) keeps the numbers of the last days, so that you can compare with a good one.
