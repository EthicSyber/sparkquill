---
title: Capabilities and seccomp
group: The kernel
summary: The pieces of root's power, how a process gets and loses them, files with capabilities, no_new_privs, filtering system calls, and finding out what a program really needs.
---
Root isn't one right but about forty. A process that needs a single one shouldn't have the others.

| Capability | Allows |
|---|---|
| `CAP_NET_BIND_SERVICE` | ports below 1024 |
| `CAP_NET_ADMIN` | addresses, routes, firewall |
| `CAP_NET_RAW` | raw packets, as in `ping` and `tcpdump` |
| `CAP_DAC_OVERRIDE` | ignores the rights of files |
| `CAP_CHOWN`, `CAP_FOWNER` | owner and mode of any file |
| `CAP_SETUID`, `CAP_SETGID` | becoming anybody |
| `CAP_KILL` | signals to processes of others |
| `CAP_SYS_PTRACE` | looking into other processes |
| `CAP_SYS_ADMIN` | mounting, namespaces and a hundred other things. Nearly root |
| `CAP_SYS_MODULE` | loading code into the kernel. That's root |

```text
$ grep Cap /proc/self/status
CapInh: 0000000000000000
CapPrm: 0000000000000000
CapEff: 0000000000000000
CapBnd: 000001ffffffffff
CapAmb: 0000000000000000
$ sudo grep CapEff /proc/self/status
CapEff: 000001ffffffffff
$ capsh --decode=0000000000000400
0x0000000000000400=cap_net_bind_service
$ getcap /usr/bin/ping
/usr/bin/ping cap_net_raw=ep
```

| Set | Means |
|---|---|
| Effective | what counts now |
| Permitted | what it may switch on |
| Inheritable, Ambient | what a program started by it gets |
| Bounding | the most that anybody below can ever get |

## Give one, take the rest

```text
$ cp "$(readlink -f "$(command -v python3)")" ~/py; sudo sysctl -qw net.ipv4.ip_unprivileged_port_start=1024
$ ~/py -c 'import socket; socket.create_server(("", 81)); print("ok")' 2>&1 | tail -1
PermissionError: [Errno 13] Permission denied (while attempting to bind on address ('', 81))
$ sudo setcap cap_net_bind_service=ep ~/py
$ ~/py -c 'import socket; socket.create_server(("", 81)); print("ok")'
ok
$ rm ~/py
```

On a disk that's mounted with `nosuid`, such as `/tmp` on many systems, the kernel ignores capabilities of files.

> [!PITFALL]
> That was only an example. With this capability on a general program such as Python, **everybody** can use it. In a service, write `AmbientCapabilities=CAP_NET_BIND_SERVICE` and `CapabilityBoundingSet=CAP_NET_BIND_SERVICE`.

Even root can start something that has less:

```text
$ sudo setpriv --bounding-set=-all,+chown --inh-caps=-all bash -c 'grep CapEff /proc/self/status; head -1 /etc/shadow; ip link set lo down'
CapEff: 0000000000000001
root:*:20780:0:99999:7:::
RTNETLINK answers: Operation not permitted
```

The user number is still 0. Root's file rights need `CAP_DAC_OVERRIDE`, and `/etc/shadow` belongs to root, so root as its **owner** can still read it. That's why a container needs more than capabilities.

## no_new_privs

With `NoNewPrivileges=yes` in a unit (or `setpriv --no-new-privs`), SUID bits and file capabilities no longer work for a process and all of its children. It can't be undone:

```text
$ setpriv --no-new-privs sudo id 2>&1 | head -2
sudo: The "no new privileges" flag is set, which prevents sudo from running as root.
sudo: If sudo is running in a container, you may need to adjust the container configuration to disable the flag.
```

## seccomp

A **seccomp** filter decides for each system call whether it's allowed. A web server never needs `mount`, `ptrace` or `kexec_load`. So a hole in the program can't be used to reach a hole in the kernel.

```text
$ sudo systemd-run --pipe --wait -p SystemCallFilter=~@mount mount -t tmpfs x /mnt 2>&1 | grep -E 'result|code='
          Finished with result: signal
Main processes terminated with: code=killed, status=31/SYS
$ systemd-analyze syscall-filter @mount --no-pager | sed -n '1,8p'
@mount
    # Mounting and unmounting of file systems
    chroot
    fsconfig
    fsmount
    fsopen
    fspick
    mount
```

`SystemCallFilter=@system-service` allows what a normal service needs, and `~@privileged @resources` takes something away. With `SystemCallErrorNumber=EPERM`, the program gets an error, and otherwise it's killed.

## What does it need?

1. `systemd-analyze security UNIT` lists what's still open.
2. `strace -f -c program` counts the system calls it makes.
3. Take one thing away, restart, and test **every** function of the program.
4. `journalctl -k -g 'SECCOMP|apparmor'` shows what was refused.
