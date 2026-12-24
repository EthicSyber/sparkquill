---
title: The file tree
group: Start here
summary: What belongs in /etc, /var, /usr, /run, /proc and the other folders at the top, what survives a restart, and where to put your own things.
---
There's one tree, and it starts at `/`. Every disk, stick and network share is mounted somewhere in it.

| Folder | What's in it | Survives a restart |
|---|---|---|
| `/etc` | settings of the whole machine, as text | yes |
| `/home`, `/root` | the files of the users, and of root | yes |
| `/usr` | programs and libraries from packages. Never change anything here by hand | yes |
| `/usr/local` | programs that **you** installed without a package | yes |
| `/opt` | large programs that bring everything with them | yes |
| `/var` | what programs write: logs, databases, mail, caches | yes |
| `/var/lib` | the data of services. Back this up | yes |
| `/var/tmp` | temporary files that should live longer | yes |
| `/tmp` | temporary files | no |
| `/run` | sockets, locks and PID files of what's running now | no |
| `/dev` | devices as files | no |
| `/proc`, `/sys` | answers of the kernel about processes and hardware | no |
| `/boot` | the kernel and the initramfs | yes |
| `/mnt`, `/media` | places to mount something | |
| `/srv` | data that this machine serves to others | yes |

`/bin`, `/sbin` and `/lib` are links into `/usr` today:

```text
$ ls -ld /bin /sbin /lib
lrwxrwxrwx 1 root root 7 Apr 20  2026 /bin -> usr/bin
lrwxrwxrwx 1 root root 7 Apr 20  2026 /lib -> usr/lib
lrwxrwxrwx 1 root root 8 Apr 20  2026 /sbin -> usr/sbin
$ findmnt -o TARGET,SOURCE,FSTYPE -t ext4,tmpfs,proc,sysfs,devtmpfs
TARGET                                          SOURCE   FSTYPE
/                                               /dev/vda ext4
├─/sys                                          sysfs    sysfs
├─/proc                                         proc     proc
├─/dev                                          udev     devtmpfs
│ └─/dev/shm                                    tmpfs    tmpfs
├─/run                                          tmpfs    tmpfs
│ ├─/run/credentials/systemd-journald.service   none     tmpfs
│ ├─/run/credentials/systemd-networkd.service   none     tmpfs
│ ├─/run/credentials/systemd-resolved.service   none     tmpfs
│ ├─/run/credentials/serial-getty@ttyS0.service none     tmpfs
│ ├─/run/credentials/getty@tty1.service         none     tmpfs
│ ├─/run/user/1000                              tmpfs    tmpfs
│ └─/run/user/0                                 tmpfs    tmpfs
└─/tmp                                          tmpfs    tmpfs
```

## Useful files

| File | What it says |
|---|---|
| `/etc/os-release` | which distribution and version this is |
| `/etc/passwd`, `/etc/shadow`, `/etc/group` | users, password hashes, groups |
| `/etc/fstab` | what's mounted at the start |
| `/etc/hosts`, `/etc/resolv.conf` | names by hand, and where to ask for others |
| `/etc/ssh/sshd_config` | the SSH server |
| `/etc/systemd/system/` | your own units, and changes to others |
| `/etc/sudoers.d/` | who may do what as root |
| `/proc/cpuinfo`, `/proc/meminfo`, `/proc/loadavg` | processor, memory, load |
| `/proc/PID/` | everything about one process |

```text
$ . /etc/os-release; echo "$PRETTY_NAME"
Ubuntu 26.04.1 LTS
$ cat /proc/loadavg
2.25 1.83 0.77 1/141 683
$ readlink /proc/self/exe
/usr/lib/cargo/bin/coreutils/readlink
```

## Devices that aren't hardware

| Device | Reading | Writing |
|---|---|---|
| `/dev/null` | nothing | swallowed |
| `/dev/zero` | zero bytes without end | swallowed |
| `/dev/urandom` | random bytes, good enough for keys | |
| `/dev/full` | zero bytes | "No space left on device" |

`/dev/full` is a gift for testing. Does your script notice a full disk?

```text
$ echo hello > /dev/full; echo "status $?"
bash: echo: write error: No space left on device
status 1
```

> [!TIP]
> Not sure which package a file belongs to? `dpkg -S /usr/bin/ss` tells you. If no package claims it, somebody put it there by hand.
