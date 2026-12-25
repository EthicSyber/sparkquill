---
title: "F3.1: A world of its own"
group: "Level 3: Engine (emberjar)"
summary: Escape from a chroot, then build a box without a way out - with namespaces, a root file system of its own and one small program that closes the door.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, c, containers, namespaces]
---
## What you'll build

```text
$ cd ~/emberjar
$ sudo ./emberjar run --name jar1 ~/small sh -c 'hostname; id -u; ps; ls /'
jar1
0
PID   USER     COMMAND
    1 root     sh -c hostname; id -u; ps; ls /
   26 root     {ps} sh -c hostname; id -u; ps; ls /
bin   dev   etc   proc  root  sys   tmp
$ hostname
sparkbox
```

A program that's root, is alone on its machine, and sees a disk with seven folders. In truth, it's a normal process on your server.

In this level, you build a container runtime. By the end, **emberjar** runs real images from Docker Hub, such as nginx, with limits, a network and locks. And there will be no word about containers that you couldn't explain.

## What you'll learn

- why the kernel doesn't know what a container is
- how to break out of a `chroot`
- namespaces, and why number 1 is special
- `pivot_root`: taking the old disk away instead of hiding it
- why this can't all be done by a script

> [!PITFALL]
> This level works with the kernel, as root. Use a **virtual machine** that you can throw away, not a container and not your own computer. Ubuntu 24.04 or newer is fine.

You need some tools: `sudo apt install gcc libc6-dev busybox-static jq`.

## The plan

The kernel has no function "make a container". What it has is a set of separate tools, and each takes away one thing:

| Lesson | Tool | What it takes away |
|---|---|---|
| F3.1 | namespaces, `pivot_root` | the view of other processes and files |
| F3.2 | overlay file system | the need to copy an image for each box |
| F3.3 | cgroups | the right to use up everything |
| F3.4 | network namespaces, nftables | the network of the host |
| F3.5 | capabilities, seccomp, user namespaces | the power of root |
| F3.6 | | everything that's left lying around after months |

## Step 1: something to look at

A box needs a disk. The smallest one that's useful has a single program. **BusyBox** contains 300 commands in one file, and looks at the name it was called by:

```bash
#!/bin/bash
# tests/small_root.sh FOLDER: a tiny system with one program that plays all the others
set -euo pipefail
mkdir -p "$1"/{bin,etc,root,tmp,proc,sys,dev}
cp /usr/bin/busybox "$1/bin/busybox"
chroot "$1" /bin/busybox --install -s /bin
echo 'root:x:0:0:root:/root:/bin/sh' >"$1/etc/passwd"
echo "a small system" >"$1/etc/issue"
```

## Break it: the way out of a chroot

`chroot` is 45 years old, and at first sight it does what we want. The program sees only the folder:

```text
$ sudo chroot ~/small /bin/sh -c 'ls /; cat /etc/hostname'
bin   dev   etc   proc  root  sys   tmp
cat: can't open '/etc/hostname': No such file or directory
```

Many people think that it's a prison. Here's the way out:

```c
// escape: the old way out of a chroot, for a program that's root
#include <err.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    mkdir("/tmp/x", 0755);
    if (chroot("/tmp/x")) err(1, "chroot");             // a new root below us, but we still stand outside of it
    for (int i = 0; i < 100; i++) if (chdir("..")) err(1, "..");    // so nothing stops us on the way up
    if (chroot(".")) err(1, "chroot");
    execl("/bin/sh", "sh", "-c", "echo \"out: this is $(cat /etc/hostname /etc/issue | head -n 1)\"", (char *)0);
    err(1, "sh");
}
```

```text
$ sudo gcc -static -o ~/small/bin/escape tests/escape.c
$ sudo chroot ~/small /bin/escape
out: this is sparkbox
```

It printed the name of **your** machine. How does it work?

For every process, the kernel remembers two folders: its **root**, and the one it's **in**. `..` goes up, and stops only when it reaches the root. The program makes a new root one level below, but stays where it is. Now it stands **outside** of its own root, and nothing stops it on its way up to the real one.

`chroot` was made to build software in a clean folder. It doesn't lock anybody in who's root. And the process sees and can kill all others, uses the same network, and knows the name of the machine.

## Step 2: six private views

```bash
run() {
  local name=box root
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) [[ ${2:-} =~ ^[a-z0-9][a-z0-9-]{0,30}$ ]] || fail "'${2:-}' isn't a good name"; name=$2; shift 2 ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  root=$(readlink -e "$1") || fail "there's no folder $1"
  shift
  [ $# -gt 0 ] || set -- /bin/sh
  exec unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
    bash "$HERE/lib/inside.sh" "$root" "$name" "$@"
}
```

`unshare` starts a program that no longer shares certain things with the rest of the machine:

| Option | Private from now on |
|---|---|
| `--mount` | what's mounted where |
| `--pid --fork` | process numbers. The first child becomes number 1 |
| `--uts` | the host name |
| `--ipc` | shared memory |
| `--cgroup` | the view of the cgroup tree, needed in F3.3 |
| `--propagation private` | mounts we make aren't passed on to the host |
| `--kill-child` | if `unshare` dies, so does the box |

That's all there is. A "container" is a process that was started with a few of these. When it ends, the kernel throws away the namespaces **and all mounts in them**. We never have to clean up a mount. That's the main reason for doing them inside.

## Step 3: furnish the box

`inside.sh` is now number 1 in the new namespaces. But it still sees the whole disk of the host, and that's lucky, because it needs `mount`:

```bash
hostname "$name"
mount --bind "$root" "$root"            # pivot_root wants the new root to be a mount
mkdir -p "$root"/{proc,sys,dev,tmp}
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"

# a /dev with the few devices that every program expects, and no disk
mount -t tmpfs -o nosuid,noexec,mode=755,size=64k dev "$root/dev"
for device in null zero full random urandom tty; do
  : >"$root/dev/$device"
  mount --bind "/dev/$device" "$root/dev/$device"
done
mkdir "$root"/dev/{pts,shm}
mount -t devpts -o nosuid,noexec,newinstance,ptmxmode=666,mode=620 devpts "$root/dev/pts"
mount -t tmpfs -o nosuid,nodev,noexec,mode=1777,size=64m shm "$root/dev/shm"
ln -s pts/ptmx "$root/dev/ptmx"
ln -s /proc/self/fd "$root/dev/fd"
ln -s fd/0 "$root/dev/stdin"; ln -s fd/1 "$root/dev/stdout"; ln -s fd/2 "$root/dev/stderr"
```

- `/proc` has to be new. `ps` reads it, and it shows the processes of the namespace **in which it was mounted**. With the old one, the box would see every process of the host.
- `/sys` is read-only, because writing there changes the hardware settings of the real machine.
- `/dev` gets six harmless devices and **no disk**. With `/dev/vda` in it, root in the box could read the host's disk, whatever is mounted.

## Step 4: close the door

What's left to do: make `$root` the root of the disk, and take the old one away. For the second part, we need a program such as `umount`. But as soon as the new root is in place, the `umount` of the host is gone. And a box doesn't have to contain one.

So a script can't take the last step. It needs **one** program that does everything while it's already running:

```c
// last ROOT PROGRAM [WORD...]: the last step before the program starts. ROOT becomes the root of the disk,
// and the old one disappears. After that there are no tools left, so everything has to happen in here.
#define _GNU_SOURCE
#include <err.h>
#include <errno.h>
#include <linux/close_range.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 3) errx(125, "usage: last ROOT PROGRAM [WORD...]");

    if (chdir(argv[1])) err(125, "%s", argv[1]);
    // Swap the roots. With "." twice, the old one ends up on top of the new one, at the same place...
    if (syscall(SYS_pivot_root, ".", ".")) err(125, "pivot_root");
    // ...where we take it off. Nothing of the host is left.
    if (umount2(".", MNT_DETACH)) err(125, "umount");
    if (chdir("/")) err(125, "/");

    // An open file of the host would be a way back. Close everything but stdin, stdout and stderr.
    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) err(125, "close_range");

    execvp(argv[2], argv + 2);
    err(errno == ENOENT ? 127 : 126, "%s", argv[2]);
}
```

`pivot_root` is what makes the difference to `chroot`. It doesn't change what one process sees as its root. It swaps the root **of the whole namespace**, and then the old one can be taken off. After that, there's no place to escape to:

```text
$ sudo ./emberjar run ~/small escape
cat: can't open '/etc/hostname': No such file or directory
out: this is a small system
```

The trick still works, and leads up to the root. Only the root is the small folder now.

And there's one more way back that's easily forgotten. A file that's **open** stays open, whatever happens to the disk around it. Let's say a script has opened a folder of the host, and passes it on by mistake:

```text
$ exec 7</etc
$ sudo -C 8 chroot ~/small /bin/sh -c 'head -n 1 /proc/self/fd/7/hostname 2>&1; mount -t proc proc /proc; head -n 1 /proc/self/fd/7/hostname; umount /proc'
invalid option provided
usage: sudo -h | -K | -k | -V
usage: sudo [-ABbknS] [-p prompt] [-D directory] [-g group] [-u user] [-i | -s] [command [arg ...]]
usage: sudo -v [-ABknS] [-p prompt] [-g group] [-u user]
usage: sudo -l [-ABknS] [-p prompt] [-U user] [-g group] [-u user] [command [arg ...]]
usage: sudo -e [-ABknS] [-p prompt] [-D directory] [-g group] [-u user] file ...
$ sudo -C 8 ./emberjar run ~/small sh -c 'cat /proc/self/fd/7/hostname'
invalid option provided
usage: sudo -h | -K | -k | -V
usage: sudo [-ABbknS] [-p prompt] [-D directory] [-g group] [-u user] [-i | -s] [command [arg ...]]
usage: sudo -v [-ABknS] [-p prompt] [-g group] [-u user]
usage: sudo -l [-ABknS] [-p prompt] [-U user] [-g group] [-u user] [command [arg ...]]
usage: sudo -e [-ABknS] [-p prompt] [-D directory] [-g group] [-u user] file ...
$ exec 7<&-
```

In January 2024, exactly this hole was found in `runc`, the program under Docker and Kubernetes. It had left one folder of the host open. `close_range` closes everything except input, output and errors.

## Step 5: number 1

Look at the output at the top again. The shell has the number 1. That's more than a number. In every PID namespace, number 1 has two duties:

- If it ends, the kernel kills everybody else in the namespace. So a box never leaves processes behind.
- Processes whose parent has died become its children, and it has to collect them.

And it has a privilege. A signal that it has no handler for is **ignored**, even `TERM`:

```text
$ sudo ./emberjar run ~/small sh -c 'kill -TERM $$; echo "still here"'
still here
```

Outside, the shell would be dead. That's the reason why `docker stop` often takes ten seconds: the program ignores `TERM`, and is killed after a while. We'll deal with that in F3.6.

## Step 6: is it really shut?

The tests make real boxes, so they need root:

```bash
test_nothing_is_left_on_the_host() {
  before=$(cat /proc/self/mounts)
  answers 0 ember run "$SMALL" sh -c 'mount -t tmpfs x /tmp; echo hi >/tmp/file'
  same "$before" "$(cat /proc/self/mounts)"
  [ ! -e "$SMALL/tmp/file" ]
}
```

```text
$ sudo bash tests/run.sh
11 passed, 0 failed
```

## What's still open

A lot. This box hides things, but it doesn't take power away. Root in the box is root:

```text
$ sudo ./emberjar run ~/small sh -c 'mount -t tmpfs x /tmp && echo "I can mount"; ip link | head -n 1; dmesg | wc -l'
I can mount
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue qlen 1000
592
```

It can mount, sees the network of the host, and reads the messages of the kernel. Don't run anything in it yet that you don't trust. F3.5 takes care of that.

## Practice

**1.** Take `--propagation private` out and put `--propagation shared` in its place. Run a box, and then look at `mount` on the host. What do you see, and why is it dangerous?

:::answer
The mounts of the box appear on the host: a second `/proc` and a `/dev` under `~/small`. `systemd` makes all mounts **shared**, so a new one is passed on to every namespace. Now imagine that `last` takes the old root off. That would be passed on, too, and the host would lose its whole disk. That's why the first thing a runtime does is to make everything private. `unshare` does that by default, and the option is there to say it aloud.
:::

**2.** How do you look into a running box from outside?

:::answer
Find its number on the host: `pgrep -f inside.sh`, or `lsns -t pid`. Then `sudo ls /proc/NUMBER/root/` shows its disk, and `sudo nsenter -t NUMBER --all` puts you inside. `/proc/NUMBER/root` is very handy. It works even if the box doesn't contain any tool at all.
:::

**3.** Why does `last` use the status 125 for its own mistakes, 126 for "can't be executed" and 127 for "not found"?

:::answer
The status of the box has to be the one of the program, so that scripts can use it. For our own mistakes, we need numbers that programs rarely use. The shell uses 126 and 127 for these two cases, and Docker uses the same three. A program that ends with 125 itself can't be told apart. That's the price.
:::

## The files

Make the program executable with `chmod +x emberjar build.sh`.

:::solution emberjar
```bash
#!/bin/bash
# emberjar: run a program in a world of its own
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
HERE=$(dirname "$(readlink -f "$0")")

usage() {
  cat <<'END'
usage: emberjar run [--name NAME] FOLDER [PROGRAM [WORD...]]

Run PROGRAM (/bin/sh if you don't say) so that FOLDER is all it can see of the disk, and its own
processes are all it can see of the machine. The exit status is that of the program.
END
}

fail() { echo "emberjar: $*" >&2; exit 125; }        # below 125, it could be the status of the program

run() {
  local name=box root
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) [[ ${2:-} =~ ^[a-z0-9][a-z0-9-]{0,30}$ ]] || fail "'${2:-}' isn't a good name"; name=$2; shift 2 ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  root=$(readlink -e "$1") || fail "there's no folder $1"
  shift
  [ $# -gt 0 ] || set -- /bin/sh
  exec unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
    bash "$HERE/lib/inside.sh" "$root" "$name" "$@"
}

[ "$(id -u)" = 0 ] || fail "only root can do that"
[ -x "$HERE/last" ] || fail "first: ./build.sh"
command=${1:-help}
[ $# = 0 ] || shift
case $command in
  run) run "$@" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 125 ;;
esac
```
:::

:::solution build.sh
```bash
#!/bin/bash
# build.sh: the one part that can't be a script
set -euo pipefail
cd "$(dirname "$0")"
gcc -std=c17 -Wall -Wextra -Werror -O2 -static -o last src/last.c
```
:::

:::solution src/last.c
```c
// last ROOT PROGRAM [WORD...]: the last step before the program starts. ROOT becomes the root of the disk,
// and the old one disappears. After that there are no tools left, so everything has to happen in here.
#define _GNU_SOURCE
#include <err.h>
#include <errno.h>
#include <linux/close_range.h>
#include <sys/mount.h>
#include <sys/syscall.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 3) errx(125, "usage: last ROOT PROGRAM [WORD...]");

    if (chdir(argv[1])) err(125, "%s", argv[1]);
    // Swap the roots. With "." twice, the old one ends up on top of the new one, at the same place...
    if (syscall(SYS_pivot_root, ".", ".")) err(125, "pivot_root");
    // ...where we take it off. Nothing of the host is left.
    if (umount2(".", MNT_DETACH)) err(125, "umount");
    if (chdir("/")) err(125, "/");

    // An open file of the host would be a way back. Close everything but stdin, stdout and stderr.
    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) err(125, "close_range");

    execvp(argv[2], argv + 2);
    err(errno == ENOENT ? 127 : 126, "%s", argv[2]);
}
```
:::

:::solution lib/inside.sh
```bash
#!/bin/bash
# inside.sh ROOT NAME PROGRAM [WORD...]: number 1 in the new world. It's still the host's disk that we see,
# so all tools are here. We furnish ROOT, and then `last` closes the door behind us.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
root=$1 name=$2; shift 2

hostname "$name"
mount --bind "$root" "$root"            # pivot_root wants the new root to be a mount
mkdir -p "$root"/{proc,sys,dev,tmp}
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"

# a /dev with the few devices that every program expects, and no disk
mount -t tmpfs -o nosuid,noexec,mode=755,size=64k dev "$root/dev"
for device in null zero full random urandom tty; do
  : >"$root/dev/$device"
  mount --bind "/dev/$device" "$root/dev/$device"
done
mkdir "$root"/dev/{pts,shm}
mount -t devpts -o nosuid,noexec,newinstance,ptmxmode=666,mode=620 devpts "$root/dev/pts"
mount -t tmpfs -o nosuid,nodev,noexec,mode=1777,size=64m shm "$root/dev/shm"
ln -s pts/ptmx "$root/dev/ptmx"
ln -s /proc/self/fd "$root/dev/fd"
ln -s fd/0 "$root/dev/stdin"; ln -s fd/1 "$root/dev/stdout"; ln -s fd/2 "$root/dev/stderr"

exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "$HERE/../last" "$root" "$@"
```
:::

:::solution tests/escape.c
```c
// escape: the old way out of a chroot, for a program that's root
#include <err.h>
#include <sys/stat.h>
#include <unistd.h>

int main(void) {
    mkdir("/tmp/x", 0755);
    if (chroot("/tmp/x")) err(1, "chroot");             // a new root below us, but we still stand outside of it
    for (int i = 0; i < 100; i++) if (chdir("..")) err(1, "..");    // so nothing stops us on the way up
    if (chroot(".")) err(1, "chroot");
    execl("/bin/sh", "sh", "-c", "echo \"out: this is $(cat /etc/hostname /etc/issue | head -n 1)\"", (char *)0);
    err(1, "sh");
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# tests/run.sh [WORD]: run every function called test_* in tests/test_*.sh, or only those with WORD
# in their name. Needs root, because it makes real boxes.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "only root can do that: sudo bash tests/run.sh" >&2; exit 2; }

same() { [ "$1" = "$2" ] || { diff <(echo "$1") <(echo "$2") | sed 's/^/    /'; return 1; }; }
has() { [[ $2 == *"$1"* ]] || { printf '    "%s" is missing in:\n%s\n' "$1" "$2"; return 1; }; }
hasnt() { [[ $2 != *"$1"* ]] || { printf '    "%s" is in:\n%s\n' "$1" "$2"; return 1; }; }
not() { ! "$@"; }
# soon COMMAND...: it becomes true within ten seconds
soon() { for _ in {1..100}; do "$@" >/dev/null 2>&1 && return; sleep 0.1; done; echo "    not in time: $*"; return 1; }

if [ "${1:-}" = --one ]; then
  # shellcheck disable=SC2317,SC2329  # the tests call these
  ember() { "$HERE/../emberjar" "$@"; }
  # answers STATUS COMMAND...: it has to end with this status. What it says is in $out.
  # shellcheck disable=SC2317,SC2329
  answers() { local s=0 want=$1; shift; out=$("$@" 2>&1) || s=$?; [ "$s" = "$want" ] || { echo "    status $s, not $want: $out"; return 1; }; }
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

small=$(mktemp -d); trap 'rm -rf "${small:?}"' EXIT
export SMALL=$small/root
bash "$HERE/small_root.sh" "$SMALL"
gcc -static -o "$SMALL/bin/escape" "$HERE/escape.c"

good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$small/$name; mkdir "$folder"
    if (cd "$folder" && timeout 60 bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$small/log" 2>&1; then
      good=$((good + 1))
    else
      bad=$((bad + 1)); echo "FAILED  $name"; cat "$small/log"
    fi
  done < <(sed -n 's/^\(test_[a-z0-9_]*\)().*/\1/p' "$file")
done
echo "$good passed, $bad failed"
[ "$bad" = 0 ]
```
:::

:::solution tests/small_root.sh
```bash
#!/bin/bash
# tests/small_root.sh FOLDER: a tiny system with one program that plays all the others
set -euo pipefail
mkdir -p "$1"/{bin,etc,root,tmp,proc,sys,dev}
cp /usr/bin/busybox "$1/bin/busybox"
chroot "$1" /bin/busybox --install -s /bin
echo 'root:x:0:0:root:/root:/bin/sh' >"$1/etc/passwd"
echo "a small system" >"$1/etc/issue"
```
:::

:::solution tests/test_world.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# What a program in the box can see, and what it can't

test_it_is_number_one_and_alone() {
  answers 0 ember run "$SMALL" sh -c 'echo $$; ps -o pid,args | wc -l'
  same "1 4" "$(paste -sd ' ' <<<"$out")"      # the title, sh, ps and wc
}

test_it_sees_only_its_folder() {
  answers 0 ember run "$SMALL" cat /etc/issue; same "a small system" "$out"
  answers 0 ember run "$SMALL" sh -c 'ls /; grep -c . /proc/mounts'
  same "bin dev etc proc root sys tmp 12" "$(paste -sd ' ' <<<"$out")"
}

test_the_old_way_out_is_shut() {
  answers 0 chroot "$SMALL" escape; hasnt "a small system" "$out"       # a chroot is open
  answers 0 ember run "$SMALL" escape; has "out: this is a small system" "$out"
}

test_a_name_of_its_own() {
  before=$(uname -n)
  answers 0 ember run --name jar7 "$SMALL" hostname; same jar7 "$out"
  same "$before" "$(uname -n)"
  answers 125 ember run --name '../x' "$SMALL" hostname
}

test_nothing_is_left_on_the_host() {
  before=$(cat /proc/self/mounts)
  answers 0 ember run "$SMALL" sh -c 'mount -t tmpfs x /tmp; echo hi >/tmp/file'
  same "$before" "$(cat /proc/self/mounts)"
  [ ! -e "$SMALL/tmp/file" ]
}

test_the_exit_status() {
  answers 0 ember run "$SMALL" true
  answers 7 ember run "$SMALL" sh -c 'exit 7'
  answers 127 ember run "$SMALL" no-such-program
  answers 126 ember run "$SMALL" /etc/issue
  answers 125 ember run /no/such/folder true
}

test_input_and_output_go_through() {
  same HELLO "$(echo hello | ember run "$SMALL" tr a-z A-Z)"
}

test_no_settings_of_ours_get_in() {
  SECRET=1 answers 0 ember run "$SMALL" env; hasnt SECRET "$out"; has HOME=/root "$out"
}

test_no_open_file_of_ours_gets_in() {
  exec 7</etc 8</
  answers 0 ember run "$SMALL" sh -c 'ls /proc/self/fd/7/ /proc/self/fd/8/ 2>&1 | grep -c "No such"'
  same 2 "$out"
}

test_devices() {
  answers 0 ember run "$SMALL" sh -c 'head -c 5 /dev/urandom | wc -c; echo x >/dev/null; echo y | cat /dev/stdin; ls /dev | wc -l'
  same "5 y 13" "$(paste -sd ' ' <<<"$out")"
}

test_when_emberjar_dies_the_box_dies() {
  "$HERE/../emberjar" run "$SMALL" sleep 54321 & soon pgrep -xf 'sleep 54321'
  kill -9 $!; soon not pgrep -xf 'sleep 54321'
}
```
:::

:::solution .github/workflows/check.yml
```yaml
name: check
on: [push, pull_request]
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v7
      - run: sudo apt-get update && sudo apt-get install -y --no-install-recommends busybox-static
      - run: shellcheck -x emberjar build.sh lib/*.sh tests/*.sh
      - run: ./build.sh && sudo bash tests/run.sh
```
:::

## Self-check

- [ ] I can explain the way out of a `chroot` with "root" and "where I am"
- [ ] I can name six things that `unshare` makes private
- [ ] I know why `/proc` has to be mounted again
- [ ] I know why the last step can't be a script
- [ ] All 11 tests pass

> [!CHECK]
> `sudo ./emberjar run ~/small ps` shows one process, and `escape` prints the name of the small system.

Next: [F3.2: Images](/tracks/linux-full-scale/f3-2-images)
