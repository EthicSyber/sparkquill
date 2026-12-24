---
title: Cgroups
group: The kernel
summary: Limiting and measuring memory, processor, disk and number of processes for a group, with systemd or by hand, and finding out who was throttled or killed.
---
A **cgroup** is a folder in `/sys/fs/cgroup` with processes in it. The files in the folder say what the group may use, and what it has used. systemd makes one for every service.

```text
$ cat /proc/self/cgroup
0::/user.slice/user-1000.slice/session-15.scope
$ cat /sys/fs/cgroup/cgroup.controllers
cpuset cpu io memory hugetlb pids rdma misc dmem
$ systemctl show ssh -p MemoryCurrent -p TasksCurrent
MemoryCurrent=9142272
TasksCurrent=1
$ systemd-cgls --no-pager | head -8 | cut -c 1-80
CGroup /:
-.slice
├─user.slice
│ ├─user-0.slice
│ │ ├─session-17.scope
│ │ │ ├─1906 sshd-session: root [priv]
│ │ │ └─1941 sshd-session: root@notty
│ │ └─user@0.service …
```

## With systemd

| In a unit | Limits |
|---|---|
| `MemoryMax=500M` | memory. Above it, the OOM killer comes |
| `MemoryHigh=400M` | from here on, the group is slowed down |
| `CPUQuota=150%` | one and a half processors |
| `CPUWeight=50` | the share when there isn't enough for all (default 100) |
| `TasksMax=100` | processes and threads |
| `IOReadBandwidthMax=/dev/sda 10M` | reading from a disk |

For a single command:

```text
$ sudo systemd-run --pipe --wait -p MemoryMax=50M -p MemorySwapMax=0 python3 -c 'x = b"x" * 200_000_000; print("done")' 2>&1 | grep -E 'done|result|code='
          Finished with result: oom-kill
Main processes terminated with: code=killed, status=9/KILL
$ sudo systemd-run --quiet --scope -p CPUQuota=20% bash -c 'end=$((SECONDS + 3)); while ((SECONDS < end)); do :; done; cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/cpu.stat | grep -E "usage|throttled"'
usage_usec 825879
nr_throttled 40
throttled_usec 3924162
```

`nr_throttled` counts how often the group had to wait, although a processor was free. If a service is slow while the machine is bored, look there.

## By hand

```text
$ sudo mkdir /sys/fs/cgroup/demo && echo 20 | sudo tee /sys/fs/cgroup/demo/pids.max
20
$ sudo bash -c 'echo $$ > /sys/fs/cgroup/demo/cgroup.procs; for i in $(seq 30); do sleep 2 & done 2>&1 | head -2; cat /sys/fs/cgroup/demo/pids.events' 2>&1 | cut -c 1-90 | head -4
bash: fork: retry: Resource temporarily unavailable
bash: fork: retry: Resource temporarily unavailable
max 3
$ sleep 3; sudo rmdir /sys/fs/cgroup/demo
```

| File | Is |
|---|---|
| `cgroup.procs` | who's in it. Writing a PID moves a process |
| `cgroup.subtree_control` | which controllers the folders below may use: `echo +memory` |
| `memory.max`, `memory.current`, `memory.peak` | limit, now, highest so far |
| `memory.events` | `oom_kill` counts processes that were killed |
| `cpu.max` | `20000 100000`: 20 ms in every 100 ms |
| `pids.max` | number of processes. Stops a fork bomb |
| `cpu.pressure`, `memory.pressure`, `io.pressure` | how long somebody had to wait |
| `cgroup.kill` | writing `1` kills everybody in it, at once |

A group can hold processes **or** hand controllers to groups below it, but not both. Only the root is an exception.

## Pressure

```text
$ cat /proc/pressure/cpu
some avg10=13.57 avg60=6.58 avg300=3.59 total=51808844
full avg10=0.00 avg60=0.00 avg300=0.00 total=0
```

`some avg10=12.5` says that in the last ten seconds, somebody was waiting for the processor 12.5% of the time. That says more than the load average, because it measures **waiting** and not only a number of processes.

> [!NOTE]
> This page describes version 2, the only one that systemd still supports. Old systems have version 1, with one tree for each controller, such as `/sys/fs/cgroup/memory/`.
