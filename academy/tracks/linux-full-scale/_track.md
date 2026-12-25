---
title: "Linux full scale: from solid to expert"
summary: Four large Linux projects that grow lesson by lesson - a tool that notices every change on a server, servers that put themselves right, a container runtime of your own, and a system that survives power cuts.
project: Four full-scale projects, each one harder than the last
school: Linux
order: 81
decks: [sysrecon-linux, shells-use-cases]
quiz: linux-full-scale-quiz
labs: [linux-bash-scripting, linux-log-hunt, linux-hardening]
tags: [administration, scripting, hardening, linux, bash]
---
## Who this is for

You're at home in the shell. You can write a script with functions, run it as a service, and read a log. But when a script grows past a hundred lines, you don't trust it any more. And much of what Linux does for you, such as a container or a start after a power cut, is a black box.

This track takes you from there to the hard end of the craft. There are four levels, and each one is **one project that grows for five to seven lessons**:

| Level | The project | You arrive able to | You leave able to |
|---|---|---|---|
| 1 Solid | **sootprint** takes a print of each server every night, and says what has changed | write scripts and small services | give a shell program a shape, test it, and say what it can't see |
| 2 Running | **stokehold** keeps a group of servers the way you've described them, and undoes a change that locks you out | structure a program | change many running servers without fear |
| 3 Engine | **emberjar**, a container runtime of your own: file system, network, limits and locks | run services on servers | use the parts of the kernel that others only know by name |
| 4 Expert | **firebrick**, a system that updates itself, and that neither a power cut nor a changed byte can break | build with the kernel | say exactly what a system survives, and prove it by breaking it |

> [!TIP]
> Not sure you're ready? The first lesson expects about as much as [the backup script](/tracks/linux-foundations/lx05-bash-scripts) and [the log hunt](/tracks/linux-foundations/lx09-logs) in the first Linux track. If you can follow those two, start here.

## How a lesson works

- **What you'll build**, with real output, and **what you'll learn**
- the build, step by step, with the reason for every choice
- **Break it**: the obvious version, and how it fails when you run it
- practice with hidden solutions
- every file that's new or has changed, in full, under **The files**
- a self-check, and what comes next

Every lesson ends with a program that runs and tests that pass. All outputs come from real Ubuntu 26.04 machines. Commit after each lesson. When something fails, you can then see what you changed.

> [!PITFALL]
> Work on a practice machine that you can throw away, never on a computer that you need. Take a snapshot before each lesson. [LX0](/tracks/linux-foundations/lx00-setup) shows how to set one up.

## Level 1: sootprint

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F1.1 | write down what a server looks like | one plain format, the holes in `set -e`, "none" and "I don't know" |
| F1.2 | say what has changed, and what matters | joining files in `awk`, rules in a file, exceptions that run out |
| F1.3 | remember it, and notice when its memory was changed | atomic writes, `flock`, chains of hashes, `kill -9` before every command |
| F1.4 | ask many servers at once | SSH for scripts, a key that can do one thing, `wait -n` |
| F1.5 | run every night, and find eleven of twelve back doors | capabilities, installing in one move, locked-down services |

You need one machine for the first three lessons, and two or three for the last two.

## Level 2: stokehold

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F2.1 | bring a server into the state you've described, and do nothing the second time | look, change, look again; a small language made of functions |
| F2.2 | go back when something fails, or when you've locked yourself out | writing down the way back first, health checks, a dead man's switch |
| F2.3 | fetch its orders by itself, and believe only the right ones | signing with SSH keys, old and held-back orders, a program that replaces itself |
| F2.4 | bring a new version to one server first, and then to the others | waves, looking from outside, taking a version back |
| F2.5 | run for months | full disks, drift, silence as an alarm, a random test with a rule |

One machine is enough for the first lesson. The others need two to four.

## Level 3: emberjar

| Lesson | The program can now... | You'll learn |
|---|---|---|
| F3.1 | put a program in a world of its own: its own root, processes, mounts and name | namespaces, `pivot_root`, why a box ends when its PID 1 does |
| F3.2 | pull a real image apart into layers and stack them back | the OCI image format, overlayfs, whiteouts, content addresses |
| F3.3 | hold a box to a slice of memory, CPU and processes | cgroup v2, the OOM killer, catching a fork bomb |
| F3.4 | give a box its own network and publish a port | veth pairs, a bridge, network namespaces, NAT with nftables |
| F3.5 | drop a box's rights so an escape gains nothing | capabilities, seccomp, `no_new_privs`, user namespaces |
| F3.6 | run boxes for weeks, in the background | an init that reaps orphans, logs, stop, exec, a garbage collector |

Level 3 needs a Linux machine you can be root on, with cgroup v2. The lessons use a throw-away Ubuntu VM so a mistake costs nothing.

## Level 4: firebrick

| Lesson | The system can now... | You'll learn |
|---|---|---|
| F4.1 | pack itself into a read-only image the kernel checks block by block | dm-verity, the root hash, content addressing |
| F4.2 | boot that image from a slot, with your own init | the initramfs and its `/init`, `switch_root` |
| F4.3 | keep two slots, and fall back when an update won't come up | A/B slots, boot counting, confirm |
| F4.4 | take an update only when its signature and version check out | signing the root hash, anti-rollback |
| F4.5 | pull updates from a server it has no reason to trust | staging, why plain HTTP is enough when images are signed |
| F4.6 | come back from a power cut at any instant | the atomic flip, and a storm of cuts from a seed |

Level 4 works with the kernel, as root, and makes disks and boots; use a throw-away VM with `veritysetup` and `erofs-utils`.

All four levels are written.

## Related

- The [Linux reference](/linux-reference/) for looking things up while you build
- [Linux from the ground up](/tracks/linux-foundations) starts from zero
- The [Linux labs](/labs/linux-log-hunt) and the **Linux system recon** deck
