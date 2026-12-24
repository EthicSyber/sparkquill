---
title: Glossary
group: Start here
summary: The words you meet when you work with Linux - from kernel, shell and process to namespace, cgroup and capability - each in a sentence or two, with links to the pages that go deeper.
---
**Kernel.** The program that runs first and never stops. It shares out the processor and memory, talks to the hardware, and decides who may do what. "Linux" in the strict sense is only the kernel.

**Distribution.** A kernel together with everything around it: programs, a package manager and settings. Ubuntu, Debian, Fedora, Red Hat Enterprise Linux, Arch and Alpine are distributions.

**User space.** Everything that isn't the kernel. A program in user space can't touch the hardware. It has to ask the kernel.

**System call.** One such question to the kernel: open this file, start this program, send these bytes. `strace` shows them.

**Shell.** The program that reads your command lines and starts other programs. **Bash** is the usual one. `sh` is a smaller, older language, and on Ubuntu it's `dash`. See [how a command line is read](/linux-reference/how-a-command-line-is-read).

**Terminal.** The window (or the connection) in which a shell runs. A program can ask whether it's talking to one, and many print colors only then.

**Process.** A running program, with a number (**PID**), an owner, and a parent that started it. See [processes and signals](/linux-reference/processes-and-signals).

**PID 1.** The first process, started by the kernel. On most systems it's **systemd**. It adopts every process whose parent has ended.

**Zombie.** A process that has ended, but whose parent hasn't asked for its exit status yet. It uses no memory, only a line in the table.

**Signal.** A short message to a process, such as `TERM` (please stop) or `KILL` (stopped by the kernel, without being asked).

**Exit status.** The number with which a program ends. 0 means success, and everything else doesn't. The shell keeps it in `$?`.

**File descriptor.** The number by which a process knows an open file. 0 is the input, 1 the output and 2 the errors. See [redirects and pipes](/linux-reference/redirects-and-pipes).

**Inode.** The record of a file on the disk: owner, rights, times, size, and where the contents are. The name isn't in it.

**Hard link.** One more name for the same inode. The contents go away when the last name is gone and nobody has the file open.

**Symbolic link.** A small file that holds a path. If the target is moved, the link points to nothing.

**Mount.** Making a file system appear at a folder. All disks are part of one tree that starts at `/`.

**Root.** Either the user with the number 0, who may do nearly everything, or the top of the file tree, `/`.

**Mode.** The rights of a file, such as `rwxr-x---` or `750`. See [permissions and ACLs](/linux-reference/permissions-and-acls).

**SUID.** A bit that makes a program run with the rights of its **owner**, whoever starts it. `passwd` needs it. Attackers love it.

**Capability.** One of about forty pieces into which the power of root is divided, such as `CAP_NET_BIND_SERVICE`. See [capabilities and seccomp](/linux-reference/capabilities-and-seccomp).

**Daemon.** A program that runs in the background and waits for work. Many of their names end in `d`.

**Unit.** Anything systemd looks after: a service, a timer, a mount, a socket. See [systemd services](/linux-reference/systemd-services).

**Journal.** The log that systemd keeps. `journalctl` reads it. See [the journal and other logs](/linux-reference/the-journal-and-other-logs).

**Package.** A program in an archive, with a list of its files and of the packages that it needs. `apt` fetches packages, and `dpkg` installs them.

**Load average.** How many processes were running or waiting for the disk on average, over 1, 5 and 15 minutes. Compare it with the number of processors.

**Swap.** Space on the disk for memory that hasn't been used lately.

**OOM killer.** What the kernel does when memory runs out: it picks a process and kills it.

**`/proc` and `/sys`.** Folders that exist only in memory. The files in them are answers from the kernel.

**Namespace.** A private view of one part of the system, such as the processes or the network. **Cgroup.** A group of processes with a limit on memory, processor time or number. A **container** is a process with its own namespaces, a cgroup and its own file tree. See [namespaces](/linux-reference/namespaces) and [cgroups](/linux-reference/cgroups).

**Initramfs.** A small file system in memory with the programs that find and mount the real disk while the system starts.

**POSIX.** The standard that says how a Unix-like system should behave. Scripts that keep to it run on Linux, macOS and BSD.
