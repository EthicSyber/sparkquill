---
title: Linux reference
summary: The shell, text tools, files and disks, services, logs, networking and the parts of the kernel behind containers - every command run on real Ubuntu 26.04 machines, with its real output.
order: 10
tags: [administration, linux, bash]
---
Seven ways in:

- **Start here**: the [glossary](/linux-reference/glossary), a one-page [cheat sheet](/linux-reference/cheat-sheet), [how a command line is read](/linux-reference/how-a-command-line-is-read) (it explains most surprises), and [what's where](/linux-reference/the-file-tree) in the file tree.
- **The shell** goes from [quoting](/linux-reference/quoting-and-expansion) and [redirects](/linux-reference/redirects-and-pipes) through [tests](/linux-reference/tests-and-conditions) and [loops and arrays](/linux-reference/loops-and-arrays) to [functions and errors](/linux-reference/functions-and-errors).
- **Text** covers [grep](/linux-reference/grep-and-regular-expressions), [sed](/linux-reference/sed), [awk](/linux-reference/awk) and [sort, cut, join and friends](/linux-reference/sort-cut-join-and-friends). **Files and disks** covers [find](/linux-reference/find-and-xargs), [permissions](/linux-reference/permissions-and-acls), [file systems](/linux-reference/disks-and-file-systems) and [archives](/linux-reference/archives-and-copies).
- **The running system**: [processes](/linux-reference/processes-and-signals), [services](/linux-reference/systemd-services), [timers](/linux-reference/timers-and-cron), [logs](/linux-reference/the-journal-and-other-logs), [users and sudo](/linux-reference/users-and-sudo), and [packages](/linux-reference/packages).
- **The network**: [addresses and ports](/linux-reference/addresses-routes-and-sockets), [DNS and curl](/linux-reference/dns-and-curl), [SSH](/linux-reference/ssh), [firewalls](/linux-reference/firewalls) and [tcpdump](/linux-reference/tcpdump).
- **The kernel**: [namespaces](/linux-reference/namespaces), [cgroups](/linux-reference/cgroups), and [capabilities and seccomp](/linux-reference/capabilities-and-seccomp). They're what containers and locked-down services are made of.
- **How to** pages solve one job from start to finish: a [slow server](/linux-reference/how-to-find-out-why-a-server-is-slow), a [full disk](/linux-reference/how-to-free-a-full-disk), [an intruder](/linux-reference/how-to-find-out-who-was-on-a-server), [a script that lasts](/linux-reference/how-to-write-a-script-that-lasts) and [a server that doesn't start](/linux-reference/how-to-rescue-a-server-that-does-not-start). **Troubleshooting**: [errors](/linux-reference/errors) decodes the messages you'll meet.

The output under each command is real. It comes from Ubuntu 26.04 LTS with Bash 5.3, systemd 259 and Linux 7.0, on a machine called `sparkbox`. Most of it is the same on every distribution, and the pages say where it isn't.

> [!PITFALL]
> Some pages change users, disks, services or the firewall. Try those on a practice machine that you can throw away. [LX0](/tracks/linux-foundations/lx00-setup) shows how to set one up.

To learn by building, follow [Linux from the ground up](/tracks/linux-foundations), and then [Linux full scale](/tracks/linux-full-scale).
