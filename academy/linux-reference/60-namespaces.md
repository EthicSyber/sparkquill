---
title: Namespaces
group: The kernel
summary: The eight kinds of private views that make a container - with unshare, nsenter and lsns - and how to look into a running container from outside.
---
A namespace gives a process its own view of one part of the system. The kernel doesn't know the word "container". It knows processes, and which namespaces they're in.

| Namespace | What's private | `unshare` |
|---|---|---|
| mount | which file systems are where | `--mount` |
| PID | process numbers | `--pid --fork` |
| network | interfaces, addresses, routes, firewall, ports | `--net` |
| UTS | the host name | `--uts` |
| IPC | shared memory | `--ipc` |
| user | user and group numbers, and what root may do | `--user --map-root-user` |
| cgroup | which part of the cgroup tree is visible | `--cgroup` |
| time | the clock that counts since the start | `--time` |

```text
$ sudo unshare --uts --pid --fork --mount-proc bash -c 'hostname inside; hostname; ps -eo pid,args; echo "I am $$"'
inside
    PID COMMAND
      1 bash -c hostname inside; hostname; ps -eo pid,args; echo "I am $$"
      4 ps -eo pid,args
I am 1
$ hostname
sparkbox
$ sudo unshare --net ip -br link
lo               DOWN           00:00:00:00:00:00 <LOOPBACK>
```

The new process has the number 1, and sees no others. From outside, it's a normal process with a normal number.

`--mount-proc` is important. `ps` reads `/proc`, and without a new one, it would show all processes of the machine.

## Root without being root

```text
$ unshare --user --map-root-user bash -c 'id -u; cat /proc/self/uid_map; touch /etc/x'
0
         0       1000          1
touch: cannot touch '/etc/x': Permission denied
```

Inside, the number is 0. Outside, it's still you, and you may do no more than before. That's how `podman` works without root. Ubuntu limits this for unknown programs with AppArmor, since the feature has opened up many holes in the kernel. If you get "Operation not permitted", `sysctl kernel.apparmor_restrict_unprivileged_userns` shows whether that's the reason.

## Look inside from outside

```text
$ sudo unshare --net --uts sleep 300 & sleep 1
$ pid=$(pgrep -xf 'sleep 300')
$ sudo ls -l /proc/$pid/ns | awk '{ print $9, $10, $11 }' | grep -E 'net|uts'
net -> net:[4026532249]
uts -> uts:[4026532248]
$ sudo ls -l /proc/1/ns/net | awk '{ print $11 }'
net:[4026531833]
$ sudo nsenter -t $pid --net ip -br link
lo               DOWN           00:00:00:00:00:00 <LOOPBACK>
$ sudo lsns -t net -o NS,NPROCS,PID,COMMAND | cut -c 1-80
        NS NPROCS   PID COMMAND
4026531833    128     1 /sbin/init
4026532249      1  1976 sleep 300
$ sudo kill $pid; wait 2>/dev/null
```

Two processes with the same number in the brackets are in the same namespace. `nsenter -t PID --net` runs a program **of the host** in the network of the container. So you can use `tcpdump` in a container that doesn't have it:

```bash
sudo nsenter -t "$(docker inspect -f '{{.State.Pid}}' web)" --net tcpdump -ni any
```

## Networks with names

```text
$ sudo ip netns add lab && sudo ip link add veth0 type veth peer name eth0 netns lab
$ sudo ip addr add 10.9.0.1/24 dev veth0 && sudo ip link set veth0 up
$ sudo ip -n lab addr add 10.9.0.2/24 dev eth0 && sudo ip -n lab link set eth0 up
$ ping -c 1 10.9.0.2 | sed -n 2p
64 bytes from 10.9.0.2: icmp_seq=1 ttl=64 time=4.53 ms
$ sudo ip netns del lab
```

A `veth` is a cable with two ends. That's a whole network for testing, without a second machine.

[Level 3 of Linux full scale](/tracks/linux-full-scale) puts all of this together into a container runtime.
