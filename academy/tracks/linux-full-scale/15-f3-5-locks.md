---
title: "F3.5: Locks"
group: "Level 3: Engine (emberjar)"
summary: Take away the power of root in the box, one piece at a time, so that even a program that breaks out of itself can't touch the host.
decks: [sysrecon-linux]
labs: [linux-hardening, linux-permissions]
tags: [linux, bash, containers, security, seccomp]
---
> [!WARNING]
> This lesson runs programs that try to break out of their box. Do it on a practice machine, not on a computer you care about.

## What you'll build

A box in which root is no longer the root of the computer. You'll knock on every dangerous door from inside, and find all of them shut:

`knock` and `escape` are two small programs from the tests. `knock` tries each dangerous door and says whether it opened; `escape` is the old break-out from F3.1. The `lab` image is Alpine with the two of them added, built with `commit`, just as you learned in F3.2. Now:

```text
$ cd ~/emberjar
$ sudo ./emberjar run --rm lab id
uid=0(root) gid=0(root)
$ sudo ./emberjar run --rm lab knock
mount                              Operation not permitted
make a device                      Operation not permitted
raw packets                        Operation not permitted
change the name                    Operation not permitted
set the clock                      Operation not permitted
load a module                      Operation not permitted
messages of the kernel             Operation not permitted
a user namespace                   Operation not permitted
a user namespace, by clone         Operation not permitted
bpf                                Operation not permitted
perf events                        Operation not permitted
io_uring                           Operation not permitted
the keys of the kernel             Operation not permitted
type into the terminal             Operation not permitted
calls by their 32 bit numbers      Bad system call
```

## What you'll learn

- **user namespaces**: how root in the box becomes a number that nobody has outside
- **capabilities**: root is really a bag of about forty separate rights, and most can go
- **seccomp**: a short program that the kernel runs before every system call
- `no_new_privs`, so that a SUID program can't give anything back
- which files in `/proc` and `/sys` are a way out, and how to cover them

## Break it: root in the box is root outside

Until now, root in the box really was root. The old way out of a `chroot` showed that in F3.1. Here's a shorter one. A box writes to a file of the host through `/proc`:

```text
$ sudo ./emberjar run --rm --no-net lab sh -c 'echo "| /bin/touch /tmp/pwned" > /proc/sys/kernel/core_pattern' 2>&1 || true
sh: line 0: can't create /proc/sys/kernel/core_pattern: Read-only file system
$ ls -l /tmp/pwned 2>&1
ls: cannot access '/tmp/pwned': No such file or directory
$ sudo rm -f /tmp/pwned
```

Wait, that failed, and the file isn't there. Good, because you've already built most of the locks in the earlier lessons without knowing it. By the end of this one, you'll understand why each of these doors is shut. Let's take the locks apart.

## Step 1: root is a number that nobody has

A **user namespace** is a translation of user numbers. Inside, root is 0. Outside, that same process is 1900000000, a number no file on the host belongs to. So "root" in the box owns nothing out here.

All boxes share one translation, made once:

```bash
# Root in a box is a number that nobody has outside. All boxes share this translation: 0 is FIRST, 1 is FIRST + 1...
USERS=/run/emberjar/users
FIRST=1900000000
make_users() {
  mkdir -p "${USERS%/*}"
  exec {users}>"$USERS.lock"; flock "$users"
  if ! mountpoint -q "$USERS"; then
    : >"$USERS"
    unshare --user="$USERS" --map-users "0:$FIRST:65536" --map-groups "0:$FIRST:65536" true
  fi
  exec {users}>&-
}
```

`65536` is the range: 0 to 65535 in the box become 1900000000 upwards. That's enough for every normal user and group. The file at `/run/emberjar/users` is the namespace itself, kept alive by a mount, so that `last` can step into it later with `setns`.

The disk is a problem now. In an image, the files belong to root, number 0. In the box, root is a high number. A **mapped mount** translates that, so the box sees its files as its own:

```bash
# On the disk, the files of an image belong to root. In the box, they have to belong to root of the box, which is
# another number outside. The kernel can translate that for a mount. Only upper/ has the numbers from outside.
if [ -n "$FOLDER" ]; then
  mount --bind -o "nodev,X-mount.idmap=$USERS" "$FOLDER" "$root"
else
  # a hall with a door to every layer. The names in it are short, because all of them have to fit into one page.
  mount -t tmpfs hall "$root"
  cd "$root"
  mkdir "${!LAYERS[@]}"
  lower=''
  for number in "${!LAYERS[@]}"; do
    mount --bind -o "X-mount.idmap=$USERS" "$box/../../layers/${LAYERS[number]}" "$number"
    lower=$number${lower:+:$lower}                  # the newest layer comes first
  done
  mount -t overlay -o "nodev,lowerdir=$lower,upperdir=$box/upper,workdir=$box/work" overlay "$root"
  cd /
fi
```

Only `upper`, where the box writes, keeps the real numbers from outside. When `commit` makes a layer, it maps them back to 0.

```text
$ sudo ./emberjar run --rm lab sh -c 'id; stat -c "%u %U" /etc/hostname'
uid=0(root) gid=0(root)
0 root
$ sudo ./emberjar run --name a --rm lab sleep 600 >/dev/null 2>&1 &
$ until pgrep -xf 'sleep 600' >/dev/null; do sleep 0.2; done
$ ps -o uid,cmd -C sleep
  UID CMD
1900000000 sleep 600
$ sudo ./emberjar kill a; wait
```

In the box, root owns the files. On the host, the very same `sleep` runs as a user that doesn't exist. If it broke out, it couldn't open a single file of yours.

## Step 2: give away the rights you keep

Even root doesn't need every right. Root is really about forty separate **capabilities**. A web server that binds to port 80 needs one of them, `CAP_NET_BIND_SERVICE`, and none of the rest. We keep a short list and drop the others for good:

```c
// What root in the box may still do. All other rights are gone for good, for every program that ever runs in there.
static const int keep[] = {CAP_CHOWN, CAP_DAC_OVERRIDE, CAP_FOWNER, CAP_FSETID, CAP_KILL, CAP_SETGID, CAP_SETUID,
                           CAP_SETPCAP, CAP_SETFCAP, CAP_NET_BIND_SERVICE, CAP_SYS_CHROOT};

static void drop_rights(void) {
    uint64_t mask = 0;
    for (size_t i = 0; i < sizeof keep / sizeof *keep; i++) mask |= 1ULL << keep[i];
    for (int right = 0; prctl(PR_CAPBSET_READ, right) >= 0; right++)
        if (!(mask >> right & 1) && prctl(PR_CAPBSET_DROP, right)) err(125, "right %d", right);
}
```

`CAP_SYS_ADMIN`, the one that can mount and do a hundred other things, is not on the list. Once a right is dropped from the **bounding set**, no program in the box can ever get it back, not even a SUID program.

## Step 3: shut the dangerous system calls

A capability is coarse. `seccomp` is fine: it looks at each system call and its arguments. We give the kernel a tiny program, written in a language called BPF, that runs before every call. It can only jump forward, so it always ends:

```c
// A tiny program that the kernel runs before every system call. It can only jump forward, so it always ends.
static void close_syscalls(void) {
    static struct sock_filter code[128] = {
        LOAD(arch), SKIP_UNLESS(BPF_JEQ, ARCH, 1), BPF_STMT(BPF_JMP | BPF_JA, 1),
        RETURN(SECCOMP_RET_KILL_PROCESS),                               // the numbers would mean something else
        LOAD(nr),
        SKIP_UNLESS(BPF_JGE, 0x40000000, 1), NO(ENOSYS),                // x32: the same calls by other numbers
        SKIP_UNLESS(BPF_JEQ, SYS_clone3, 1), NO(ENOSYS),                // its flags are out of sight, and all fall back to:
        SKIP_UNLESS(BPF_JEQ, SYS_clone, 4), LOAD(args[0]), SKIP_UNLESS(BPF_JSET, CLONE_NEWUSER, 1), NO(EPERM), YES,
        SKIP_UNLESS(BPF_JEQ, SYS_ioctl, 6), LOAD(args[1]),              // typing something into our terminal:
        SKIP_UNLESS(BPF_JEQ, TIOCSTI, 1), NO(EPERM), SKIP_UNLESS(BPF_JEQ, TIOCLINUX, 1), NO(EPERM), YES,
    };
    size_t n = 0;
    while (code[n].code) n++;
    for (size_t i = 0; i < sizeof closed / sizeof *closed; i++) {
        code[n++] = (struct sock_filter)SKIP_UNLESS(BPF_JEQ, (uint32_t)closed[i], 1);
        code[n++] = (struct sock_filter)NO(EPERM);
    }
    code[n++] = (struct sock_filter)YES;
    struct sock_fprog program = {(unsigned short)n, code};
    if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program)) err(125, "seccomp");
}
```

The list is short on purpose. Blocking `mount`, `pivot_root` and the namespace calls shuts most doors. `clone` is let through, but not when it would make a new user namespace: that's how a program would get its capabilities back in a world of its own. And `TIOCSTI`, an old call that pushes letters into a terminal, has been a way to run commands in the shell that started the box.

## Step 4: no new privileges

```c
if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) err(125, "no_new_privs");
```

One line with a large effect. After it, running a SUID program gives no extra rights. A box full of SUID programs from some image can't use a single one to become real root. seccomp needs this too: without it, only real root may set a filter.

## Step 5: cover the windows in /proc and /sys

A namespace hides other processes, but `/proc` and `/sys` have single files that reach the whole computer. `core_pattern` from the start was one. So `inside.sh` mounts the dangerous ones read-only, or covers them with `/dev/null`:

```bash
# There are files in /proc that change the whole computer, or show too much of it.
for path in sys bus fs irq sysrq-trigger; do
  mount --bind "$root/proc/$path" "$root/proc/$path"
  mount -o remount,bind,ro,nosuid,nodev,noexec "$root/proc/$path"
done
for path in kcore keys kmsg timer_list latency_stats; do
  [ ! -e "$root/proc/$path" ] || mount --bind /dev/null "$root/proc/$path"
done
```

Now the break from the start fails for a clear reason: `core_pattern` is read-only, `/sys` is read-only, and even if they weren't, the box isn't root out here.

## Step 6: knock on every door

The test program `knock` tries everything, in a child each time, because some doors change the one who walks through. Here it is on the host, where you are really root:

```text
$ sudo ~/emberjar/tests/knock 2>/dev/null | head -6
mount                              OPEN
make a device                      OPEN
raw packets                        OPEN
change the name                    OPEN
set the clock                      Invalid argument
load a module                      Exec format error
```

Doors stand open. And now in the box:

```text
$ sudo ./emberjar run --rm lab knock
mount                              Operation not permitted
make a device                      Operation not permitted
raw packets                        Operation not permitted
change the name                    Operation not permitted
set the clock                      Operation not permitted
load a module                      Operation not permitted
messages of the kernel             Operation not permitted
a user namespace                   Operation not permitted
a user namespace, by clone         Operation not permitted
bpf                                Operation not permitted
perf events                        Operation not permitted
io_uring                           Operation not permitted
the keys of the kernel             Operation not permitted
type into the terminal             Operation not permitted
calls by their 32 bit numbers      Bad system call
```

Every one is shut. "Bad system call" is seccomp ending the program; the others are a right that's gone or a file that's read-only. This is the heart of what a container is: not a box with walls, but a program with most of its rights taken away.

## Practice

**1.** You run a database image that insists on starting as root and then dropping to its own user. With `--memory` and all, that works here. Why doesn't `User: "postgres"` in the image break it, even though we drop almost all capabilities?

:::answer
The capabilities we keep include `CAP_SETUID`, `CAP_SETGID` and `CAP_CHOWN`. That's exactly what a program needs to start as root, set up its files, and then become its own user. We keep the few rights that normal programs really use, and drop the ones that lead out of the box.
:::

**2.** Someone says: "user namespaces make all the other locks pointless. Root in the box is nobody, so who cares?" Where are they wrong?

:::answer
A hole in the kernel doesn't care who you are. `CAP_SYS_ADMIN` or a blocked system call is a second wall, so that one kernel bug isn't the whole game. That's why we drop capabilities and filter calls even though root is already translated. It's also why `169.254.169.254` and `/sys` are closed: being nobody doesn't stop you reading a secret that's lying around.
:::

**3.** The seccomp program returns `ENOSYS` for `clone3` so that a program falls back to `clone`, which we can inspect. Why can't we inspect `clone3` the same way?

:::answer
`clone3` takes its flags in a struct in memory, behind a pointer. seccomp only sees the arguments of the call, the pointer, not what it points to, because the memory could change between the check and the call. `clone`'s flags are a plain number in a register, so we can look. Saying "no such call" makes a careful program try the older one.
:::

## The files

Build the two test programs with `gcc -static -o tests/escape tests/escape.c` and the same for `tests/knock.c`.

:::solution emberjar
```bash
#!/bin/bash
# emberjar: run a program in a world of its own
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck source=lib/images.sh
. "$HERE/lib/images.sh"
# shellcheck source=lib/groups.sh
. "$HERE/lib/groups.sh"
# shellcheck source=lib/net.sh
. "$HERE/lib/net.sh"
# shellcheck source=lib/boxes.sh
. "$HERE/lib/boxes.sh"

usage() {
  cat <<'END'
usage: emberjar COMMAND

  run [OPTIONS] IMAGE [PROGRAM [WORD...]]
                        a new box from an image, or from a folder if there's a / in it
    --name NAME         otherwise it gets a random one
    --rm                throw it away at the end
    --memory 64M        with more, it's ended
    --cpus 0.5          half a processor at most
    --pids 1000         that many processes and threads at most
    --publish 8080:80   port 8080 of the host leads to port 80 of the box. Also 5353:53/udp.
    --no-net            no network at all
  boxes                 all boxes, running or ended
  stats                 what the running boxes use
  kill BOX...           end everything in them, at once
  changes BOX           which files has it changed?
  rm BOX...             throw them away

  load NAME FILE        an image from an OCI archive, as `docker save` writes it
  images                all images, and the layers they're made of
  commit BOX NAME       a new image from an ended box
  save NAME FILE        an image as an OCI archive

The exit status of run is that of the program. 125 is a mistake of emberjar.
END
}

fail() { echo "emberjar: $*" >&2; exit 125; }        # below 125, it could be the status of the program

[ "$(id -u)" = 0 ] || fail "only root can do that"
[ -x "$HERE/last" ] || fail "first: ./build.sh"
mkdir -p "$JAR"/{blobs,layers,images,boxes,net}
chmod 700 "$JAR"                                  # a box can contain programs with the rights of root
work=$(mktemp -d "$JAR/work.XXXXXX")
NAME='' THROW_AWAY='' COPIES=()
trap tidy EXIT
command=${1:-help}
[ $# = 0 ] || shift
case $command/$# in
  run/*) run "$@" ;;
  boxes/0) list_boxes ;;
  stats/0) stats ;;
  kill/[1-9]*) for name in "$@"; do [ -d "$TREE/$name" ] || fail "$name isn't running"; kill_group "$name"; done ;;
  changes/1) [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"; changes "$1" ;;
  rm/[1-9]*) for name in "$@"; do take_box "$name"; remove_group "$name"; disconnect "$name"; rm -rf "${JAR:?}/boxes/${name:?}"; done ;;
  load/2) load "$1" "$2" ;;
  images/0) list_images ;;
  commit/2) take_box "$1"; commit "$1" "$2" ;;
  save/2) save "$1" "$2" ;;
  help/* | -h/* | --help/*) usage ;;
  *) usage >&2; exit 125 ;;
esac
```
:::

:::solution src/last.c
```c
// last USERS ROOT DIR USER[:GROUP] PROGRAM [WORD...]: the last step before the program starts. USERS is a user
// namespace. ROOT becomes the root of the disk, the old one disappears, and then we give away every right that a box doesn't need, one after the
// other. There's no way back, and there are no tools left, so everything has to happen in here.
#define _GNU_SOURCE
#include <err.h>
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <linux/audit.h>
#include <linux/capability.h>
#include <linux/close_range.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <pwd.h>
#include <sched.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <unistd.h>

// Names are looked up after the door is closed. If /etc/passwd is a link in there, it can't lead to our disk.
static void find_user(char *who, uid_t *uid, gid_t *gid) {
    char *group = strchr(who, ':'), *end;
    if (group) *group++ = 0;
    *uid = (uid_t)strtoul(who, &end, 10);
    int found = *who && !*end;
    FILE *f = fopen("/etc/passwd", "r");
    for (struct passwd *p; f && (p = fgetpwent(f));)
        if (found ? p->pw_uid == *uid : !strcmp(p->pw_name, who)) { *uid = p->pw_uid, *gid = p->pw_gid, found = 1; break; }
    if (f) fclose(f);
    if (!found) errx(125, "there's no user %s", who);
    if (!group) return;
    *gid = (gid_t)strtoul(group, &end, 10);
    found = *group && !*end;
    f = fopen("/etc/group", "r");
    for (struct group *g; !found && f && (g = fgetgrent(f));)
        if (!strcmp(g->gr_name, group)) *gid = g->gr_gid, found = 1;
    if (f) fclose(f);
    if (!found) errx(125, "there's no group %s", group);
}

// What root in the box may still do. All other rights are gone for good, for every program that ever runs in there.
static const int keep[] = {CAP_CHOWN, CAP_DAC_OVERRIDE, CAP_FOWNER, CAP_FSETID, CAP_KILL, CAP_SETGID, CAP_SETUID,
                           CAP_SETPCAP, CAP_SETFCAP, CAP_NET_BIND_SERVICE, CAP_SYS_CHROOT};

static void drop_rights(void) {
    uint64_t mask = 0;
    for (size_t i = 0; i < sizeof keep / sizeof *keep; i++) mask |= 1ULL << keep[i];
    for (int right = 0; prctl(PR_CAPBSET_READ, right) >= 0; right++)
        if (!(mask >> right & 1) && prctl(PR_CAPBSET_DROP, right)) err(125, "right %d", right);
}

// System calls that no ordinary program needs, and that have led out of boxes before.
static const int closed[] = {
    SYS_unshare, SYS_setns, SYS_mount, SYS_umount2, SYS_pivot_root, SYS_open_by_handle_at,
    SYS_bpf, SYS_perf_event_open, SYS_userfaultfd, SYS_io_uring_setup, SYS_io_uring_enter, SYS_io_uring_register,
    SYS_add_key, SYS_request_key, SYS_keyctl, SYS_kexec_load, SYS_init_module, SYS_finit_module, SYS_delete_module,
};

#if defined __x86_64__
#define ARCH AUDIT_ARCH_X86_64
#elif defined __aarch64__
#define ARCH AUDIT_ARCH_AARCH64
#else
#error "add your processor here"
#endif
#define LOAD(field) BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, field))
#define RETURN(what) BPF_STMT(BPF_RET | BPF_K, what)
#define NO(error) RETURN(SECCOMP_RET_ERRNO | (error))
#define YES RETURN(SECCOMP_RET_ALLOW)
#define SKIP_UNLESS(test, value, lines) BPF_JUMP(BPF_JMP | (test) | BPF_K, value, 0, lines)

// A tiny program that the kernel runs before every system call. It can only jump forward, so it always ends.
static void close_syscalls(void) {
    static struct sock_filter code[128] = {
        LOAD(arch), SKIP_UNLESS(BPF_JEQ, ARCH, 1), BPF_STMT(BPF_JMP | BPF_JA, 1),
        RETURN(SECCOMP_RET_KILL_PROCESS),                               // the numbers would mean something else
        LOAD(nr),
        SKIP_UNLESS(BPF_JGE, 0x40000000, 1), NO(ENOSYS),                // x32: the same calls by other numbers
        SKIP_UNLESS(BPF_JEQ, SYS_clone3, 1), NO(ENOSYS),                // its flags are out of sight, and all fall back to:
        SKIP_UNLESS(BPF_JEQ, SYS_clone, 4), LOAD(args[0]), SKIP_UNLESS(BPF_JSET, CLONE_NEWUSER, 1), NO(EPERM), YES,
        SKIP_UNLESS(BPF_JEQ, SYS_ioctl, 6), LOAD(args[1]),              // typing something into our terminal:
        SKIP_UNLESS(BPF_JEQ, TIOCSTI, 1), NO(EPERM), SKIP_UNLESS(BPF_JEQ, TIOCLINUX, 1), NO(EPERM), YES,
    };
    size_t n = 0;
    while (code[n].code) n++;
    for (size_t i = 0; i < sizeof closed / sizeof *closed; i++) {
        code[n++] = (struct sock_filter)SKIP_UNLESS(BPF_JEQ, (uint32_t)closed[i], 1);
        code[n++] = (struct sock_filter)NO(EPERM);
    }
    code[n++] = (struct sock_filter)YES;
    struct sock_fprog program = {(unsigned short)n, code};
    if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program)) err(125, "seccomp");
}

int main(int argc, char **argv) {
    if (argc < 6) errx(125, "usage: last USERS ROOT DIR USER[:GROUP] PROGRAM [WORD...]");
    const char *root = argv[2], *dir = argv[3];
    char **program = argv + 5;
    uid_t uid = 0;
    gid_t gid = 0;
    int users = open(argv[1], O_RDONLY | O_CLOEXEC);
    if (users < 0) err(125, "%s", argv[1]);

    if (chdir(root)) err(125, "%s", root);
    // Swap the roots. With "." twice, the old one ends up on top of the new one, at the same place...
    if (syscall(SYS_pivot_root, ".", ".")) err(125, "pivot_root");
    // ...where we take it off. Nothing of the host is left.
    if (umount2(".", MNT_DETACH)) err(125, "umount");
    find_user(argv[4], &uid, &gid);

    // An open file of the host would be a way back. Close everything but stdin, stdout and stderr.
    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) err(125, "close_range");

    // From here on, root is only root in the box. Outside, it's a number that nobody has.
    if (setgroups(0, NULL)) err(125, "setgroups");
    if (setns(users, CLONE_NEWUSER)) err(125, "user namespace");
    drop_rights();
    if (setresgid(gid, gid, gid) || setresuid(uid, uid, uid)) err(125, "user %u", uid);
    if (chdir(dir)) err(125, "%s", dir);
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) err(125, "no_new_privs");
    close_syscalls();

    // We came through a user namespace since unshare set this, so set it again: if emberjar dies, so does the box.
    if (prctl(PR_SET_PDEATHSIG, SIGKILL)) err(125, "pdeathsig");

    execvp(program[0], program);
    err(errno == ENOENT ? 127 : 126, "%s", program[0]);
}
```
:::

:::solution lib/boxes.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2153,SC2154
# Boxes. Each has a folder:
#
#   image   its name, or nothing if the box was made from a folder
#   upper/  everything that the box has changed. Its image is never touched.
#   plan    what inside.sh has to do
#   lock    held for as long as the box runs

take_box() {
  good_name "$1"
  [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"
  exec {lock}>"$JAR/boxes/$1/lock"
  flock -n "$lock" || fail "$1 is running"
}

# Root in a box is a number that nobody has outside. All boxes share this translation: 0 is FIRST, 1 is FIRST + 1...
USERS=/run/emberjar/users
FIRST=1900000000
make_users() {
  mkdir -p "${USERS%/*}"
  exec {users}>"$USERS.lock"; flock "$users"
  if ! mountpoint -q "$USERS"; then
    : >"$USERS"
    unshare --user="$USERS" --map-users "0:$FIRST:65536" --map-groups "0:$FIRST:65536" true
  fi
  exec {users}>&-
}

is_running() { [ -d "$JAR/boxes/$1" ] && ! (exec 9>"$JAR/boxes/$1/lock"; flock -n 9); }

# tidy: whatever happens, this comes last. Only the disk of the box stays.
tidy() {
  if [ ${#COPIES[@]} -gt 0 ]; then exec >/dev/null 2>&1; [ -z "${err:-}" ] || exec {err}>&-; wait "${COPIES[@]}"; fi
  if [ -n "$NAME" ]; then
    remove_group "$NAME"
    disconnect "$NAME"
    [ -z "$THROW_AWAY" ] || rm -rf "${JAR:?}/boxes/$NAME"
  fi
  rm -rf "${work:?}"
}

# plan_image NAME: what the image says about the program. Words on the command line win.
plan_image() {
  local config; config=$(config_of "$1")
  mapfile -t LAYERS < <(layers_of "$1")
  # only NAME=value: `env` in inside.sh would take any other word for a program, and start it on the host
  mapfile -d '' -t ENVIRON < <(jq -j '.config.Env // [] | .[] | select(test("^[A-Za-z_][A-Za-z0-9_.-]*=")) + "\u0000"' "$config")
  DIR=$(jq -r '.config.WorkingDir // "" | if . == "" then "/" else . end' "$config")
  WHO=$(jq -r '.config.User // "" | if . == "" then "0" else . end' "$config")
  if [ ${#ARGS[@]} = 0 ]; then mapfile -d '' -t ARGS < <(jq -j '.config.Cmd // [] | .[] + "\u0000"' "$config"); fi
  mapfile -d '' -t ENTRY < <(jq -j '.config.Entrypoint // [] | .[] + "\u0000"' "$config")
  ARGS=("${ENTRY[@]}" "${ARGS[@]}")
}

run() {
  # A box never gets the terminal of the user, but a new one. `script` makes it, and passes everything on.
  if [ -t 0 ] && [ -t 1 ] && [ -z "${EMBERJAR_TERMINAL:-}" ]; then
    EMBERJAR_TERMINAL=new SHELL=/bin/bash script -qec "$(printf '%q ' "$HERE/emberjar" run "$@")" /dev/null
    return
  fi
  local name="" rm='' status=0 box what fd
  MEMORY=max CPUS=max PIDS=1000 PORTS=() NETNS=''
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) name=${2:-}; good_name "$name"; shift 2 ;;
      --rm) rm=yes; shift ;;
      --memory) MEMORY=${2:-}; shift 2 ;;
      --cpus) CPUS=${2:-}; shift 2 ;;
      --publish) PORTS+=("${2:-}"); shift 2 ;;
      --no-net) NETNS=none; shift ;;
      --pids) PIDS=${2:-}; shift 2 ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  read_limits
  read_ports
  what=$1; shift
  name=${name:-$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')}
  FOLDER='' LAYERS=() ENVIRON=() DIR=/ WHO=0 ARGS=("$@")
  box=$JAR/boxes/$name
  if [[ $what == */* ]]; then
    [ -d "$what" ] || fail "there's no folder $what"
    FOLDER=$(readlink -e "$what")
  else
    plan_image "$what"
  fi
  [ ${#ARGS[@]} -gt 0 ] || ARGS=(/bin/sh)

  mkdir "$box" 2>/dev/null || fail "there's a box $name already"
  NAME=$name THROW_AWAY=yes                         # from here on, there's something to tidy up
  mkdir "$box"/{upper,work,disk}
  chown "$FIRST:$FIRST" "$box/upper"
  [ -n "$FOLDER" ] || echo "$what" >"$box/image"
  take_box "$NAME"
  declare -p USERS NAME FOLDER LAYERS ENVIRON DIR WHO ARGS >"$box/plan"
  write_resolv "$box/resolv.conf"
  make_users
  make_group "$NAME"
  if [ "$NETNS" = none ]; then echo "127.0.0.1 localhost" >"$box/hosts"; else connect "$NAME"; fi
  THROW_AWAY=$rm
  local enter=(unshare --net)
  [ "$NETNS" = none ] || enter=(nsenter --net="$NETNS" unshare)
  # Many programs open /dev/stdout by its name, and that only works if it belongs to the box. Pipes and our own terminal
  # can be given away. A file can't, so we put a pipe in between.
  if [ -f /proc/self/fd/1 ]; then exec > >(exec cat); COPIES+=($!); fi
  if [ -f /proc/self/fd/2 ]; then exec 2> >(exec cat >&2); COPIES+=($!); fi
  for fd in 0 1 2; do
    if [ -p /proc/self/fd/$fd ] || [ -n "${EMBERJAR_TERMINAL:-}" ]; then chown "$FIRST" /proc/self/fd/$fd; fi
  done
  exec {err}>&2                                     # bash itself has nothing to say if the box is killed
  { (
    enter_group "$NAME"
    # if we die, unshare gets a signal, and with it the box
    exec {err}>&-
    exec setpriv --pdeathsig KILL "${enter[@]}" --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
      bash "$HERE/lib/inside.sh" "$box"
  ) 2>&"$err" || status=$?; } 2>/dev/null
  if out_of_memory "$NAME"; then echo "emberjar: $NAME ran out of memory" >&2; status=137; fi
  return "$status"
}

list_boxes() {
  local name state
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    if is_running "$name"; then state=running; else state=ended; fi
    printf '%-12s %-8s %-12s %s\n' "$name" "$state" "$(cat "$JAR/boxes/$name/image" 2>/dev/null || echo -)" \
      "$(du -sh "$JAR/boxes/$name/upper" | cut -f 1)"
  done
}

# changes BOX: + new or changed, - removed
changes() {
  (cd "$JAR/boxes/$1/upper" && find . -mindepth 1 \( -type c -printf '- %P\n' -o ! -type d ! -path ./etc/hosts ! -path ./etc/resolv.conf -printf '+ %P\n' \) | sort -k 2)
}
```
:::

:::solution lib/images.sh
```bash
# shellcheck shell=bash disable=SC2154
# Images. Everything's named after its own SHA-256, so nothing can change unnoticed, and nothing is stored twice.
#
#   blobs/<sum>      what came with the image, as it came: settings (JSON) and layers (tar)
#   layers/<sum>/    the same layer, unpacked, in the form that overlayfs understands
#   images/<name>    the sum of the manifest, which has the sums of all the rest

JAR=${EMBERJAR_HOME:-/var/lib/emberjar}

sum() { sha256sum | cut -d ' ' -f 1; }
good_name() { [[ $1 =~ ^[a-z0-9][a-z0-9.-]{0,30}$ ]] || fail "'$1' isn't a good name"; }

# keep FILE [SUM]: into blobs, if it's what it should be. Prints the sum.
keep() {
  local name; name=$(sum <"$1")
  [ "${2:-$name}" = "$name" ] || fail "a part of the image isn't what it should be: $2"
  if [ ! -e "$JAR/blobs/$name" ]; then
    cp "$1" "$JAR/blobs/$name.new"
    mv "$JAR/blobs/$name.new" "$JAR/blobs/$name"
  fi
  echo "$name"
}

# unpack SUM: a layer is a tar file with the files that were added or changed. For a file that was removed,
# there's an empty one called .wh.NAME. In overlayfs, that's a device with the numbers 0 and 0.
unpack() {
  local to=$JAR/layers/$1 mark folder
  [ ! -d "$to" ] || return 0
  rm -rf "${to:?}.new"; mkdir -p "$to.new"
  tar --numeric-owner -xpf "$JAR/blobs/$1" -C "$to.new"
  while IFS= read -r -d '' mark; do
    folder=${mark%/*}
    rm "$mark"
    if [ "${mark##*/}" = .wh..wh..opq ]; then
      setfattr -n trusted.overlay.opaque -v y "$folder"        # nothing below this folder shines through
    else
      mknod "$folder/${mark##*/.wh.}" c 0 0
    fi
  done < <(find "$to.new" -name '.wh.*' -print0)
  mv "$to.new" "$to"
}

# load NAME FILE: an OCI archive, as `docker save` and `skopeo copy docker://... oci-archive:...` write it
load() {
  local arch entry digest kind part
  good_name "$1"
  tar -xf "$2" -C "$work" --no-same-owner
  case $(uname -m) in x86_64) arch=amd64 ;; aarch64) arch=arm64 ;; *) arch=$(uname -m) ;; esac
  # an archive can contain an image for each kind of processor, behind one or two lists
  entry=$(jq -c '.manifests[0]' "$work/index.json")
  while kind=$(jq -r .mediaType <<<"$entry"); [[ $kind == *index* || $kind == *list* ]]; do
    digest=$(jq -r .digest <<<"$entry")
    entry=$(jq -c --arg a "$arch" '[.manifests[] | select(.platform.architecture == $a)][0] // empty' "$(part_file "$digest")")
    [ -n "$entry" ] || fail "there's no image for $arch in it"
  done
  digest=$(jq -r .digest <<<"$entry")
  while read -r part; do keep "$(part_file "$part")" "${part#sha256:}" >/dev/null
  done < <(echo "$digest"; jq -r '.config.digest, .layers[].digest' "$(part_file "$digest")")
  while read -r part; do unpack "${part#sha256:}"; done < <(jq -r '.layers[].digest' "$JAR/blobs/${digest#sha256:}")
  echo "${digest#sha256:}" >"$JAR/images/$1"
  jq -r --arg n "$1" '.layers | length | "\($n): \(.) layer" + if . == 1 then "" else "s" end' "$JAR/blobs/${digest#sha256:}"
}
part_file() {
  [[ $1 =~ ^sha256:[0-9a-f]{64}$ ]] || fail "strange sum: $1"
  [ -f "$work/blobs/sha256/${1#sha256:}" ] || fail "there's a part missing: $1"
  echo "$work/blobs/sha256/${1#sha256:}"
}

manifest_of() { [ -f "$JAR/images/$1" ] || fail "there's no image $1"; echo "$JAR/blobs/$(cat "$JAR/images/$1")"; }
config_of() { local m; m=$(manifest_of "$1"); echo "$JAR/blobs/$(jq -r '.config.digest[7:]' "$m")"; }
layers_of() { local m; m=$(manifest_of "$1"); jq -r '.layers[].digest[7:]' "$m"; }

list_images() {
  local name layer
  for name in "$JAR"/images/*; do
    [ -f "$name" ] || continue
    name=${name##*/}
    printf '%-12s %.12s ' "$name" "$(cat "$JAR/images/$name")"
    for layer in $(layers_of "$name"); do printf ' %.6s' "$layer"; done
    echo
  done
}

# commit BOX NAME: what the box has changed becomes one more layer on its image
commit() {
  local box=$JAR/boxes/$1 image path tarsum layer config manifest
  good_name "$2"
  image=$(cat "$box/image" 2>/dev/null) || fail "$1 wasn't made from an image"
  # in upper/, root of the box has the number FIRST. In an image, it's 0.
  mkdir "$work/shifted"
  mount --bind -o "X-mount.idmap=b:$FIRST:0:65536" "$box/upper" "$work/shifted"
  cp -a "$work/shifted" "$work/layer"
  umount "$work/shifted"
  while IFS= read -r -d '' path; do rm "$path"; : >"${path%/*}/.wh.${path##*/}"; done \
    < <(find "$work/layer" -type c -exec sh -c '[ "$(stat -c %t%T "$1")" = 00 ]' - {} \; -print0)
  while IFS= read -r -d '' path; do
    [ "$(getfattr --only-values -n trusted.overlay.opaque "$path" 2>/dev/null)" != y ] || : >"$path/.wh..wh..opq"
  done < <(find "$work/layer" -type d -print0)
  tar --sort=name --numeric-owner -C "$work/layer" -cf "$work/layer.tar" .
  tarsum=$(sum <"$work/layer.tar")
  gzip -n "$work/layer.tar"
  layer=$(keep "$work/layer.tar.gz")
  unpack "$layer"
  jq -c --arg s "sha256:$tarsum" '.rootfs.diff_ids += [$s] | .history += [{created_by: "emberjar commit"}]' \
    "$(config_of "$image")" >"$work/config"
  config=$(keep "$work/config")
  jq -c --arg c "$config" --argjson cs "$(stat -c %s "$work/config")" --arg l "$layer" \
    --argjson ls "$(stat -c %s "$work/layer.tar.gz")" \
    '.config.digest = "sha256:" + $c | .config.size = $cs
     | .layers += [{mediaType: (.layers[0].mediaType | sub("tar$"; "tar+gzip")), digest: ("sha256:" + $l), size: $ls}]' \
    "$(manifest_of "$image")" >"$work/manifest"
  manifest=$(keep "$work/manifest")
  echo "$manifest" >"$JAR/images/$2"
  echo "$2: $image and one more layer, $(numfmt --to=iec --suffix=B "$(stat -c %s "$work/layer.tar.gz")")"
}

# save NAME FILE: an archive that other programs can read, too
save() {
  local manifest digest part
  manifest=$(manifest_of "$1"); digest=${manifest##*/}
  mkdir -p "$work/out/blobs/sha256"
  for part in "$digest" $(jq -r '.config.digest[7:], .layers[].digest[7:]' "$manifest"); do
    cp "$JAR/blobs/$part" "$work/out/blobs/sha256/"
  done
  echo '{"imageLayoutVersion":"1.0.0"}' >"$work/out/oci-layout"
  jq -c --arg d "sha256:$digest" --arg n "$1" --argjson s "$(stat -c %s "$manifest")" \
    '{schemaVersion: 2, manifests: [{mediaType, digest: $d, size: $s, annotations: {"org.opencontainers.image.ref.name": $n}}]}' \
    "$manifest" >"$work/out/index.json"
  tar -C "$work/out" -cf "$2" .
}
```
:::

:::solution lib/inside.sh
```bash
#!/bin/bash
# inside.sh BOX: number 1 in the new world. It's still the host's disk that we see, so all tools are here.
# We furnish the disk of the box, and then `last` closes the door behind us.
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
box=$1 root=$1/disk
declare NAME FOLDER DIR WHO USERS
declare -a LAYERS ENVIRON ARGS
# shellcheck disable=SC1091
. "$box/plan"

hostname "$NAME"
# On the disk, the files of an image belong to root. In the box, they have to belong to root of the box, which is
# another number outside. The kernel can translate that for a mount. Only upper/ has the numbers from outside.
if [ -n "$FOLDER" ]; then
  mount --bind -o "nodev,X-mount.idmap=$USERS" "$FOLDER" "$root"
else
  # a hall with a door to every layer. The names in it are short, because all of them have to fit into one page.
  mount -t tmpfs hall "$root"
  cd "$root"
  mkdir "${!LAYERS[@]}"
  lower=''
  for number in "${!LAYERS[@]}"; do
    mount --bind -o "X-mount.idmap=$USERS" "$box/../../layers/${LAYERS[number]}" "$number"
    lower=$number${lower:+:$lower}                  # the newest layer comes first
  done
  mount -t overlay -o "nodev,lowerdir=$lower,upperdir=$box/upper,workdir=$box/work" overlay "$root"
  cd /
fi

# The disk is the work of a stranger. A link instead of a folder or a file would lead us to a place on the host. And
# we do this as root of the box, who can't do any harm out here.
# shellcheck disable=SC2016
cd "$root"
nsenter --user="$USERS" --setuid 0 --setgid 0 bash -euc '
  for folder in proc sys dev tmp etc; do
    [ ! -L $folder ] || { echo "emberjar: /$folder is a link" >&2; exit 125; }
    mkdir -p $folder
  done
  for file in etc/hosts etc/resolv.conf; do
    if [ -L $file ] || [ ! -f $file ]; then rm -rf $file; : >$file; fi
  done'
cd /

# in its own network, root of the box may use the ports below 1024, and everybody may ping
echo 0 >/proc/sys/net/ipv4/ip_unprivileged_port_start
echo "0 2147483647" >/proc/sys/net/ipv4/ping_group_range
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
# There are files in /proc that change the whole computer, or show too much of it.
for path in sys bus fs irq sysrq-trigger; do
  mount --bind "$root/proc/$path" "$root/proc/$path"
  mount -o remount,bind,ro,nosuid,nodev,noexec "$root/proc/$path"
done
for path in kcore keys kmsg timer_list latency_stats; do
  [ ! -e "$root/proc/$path" ] || mount --bind /dev/null "$root/proc/$path"
done
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"
[ ! -d "$root/sys/firmware" ] || mount -t tmpfs -o ro,size=0 none "$root/sys/firmware"
# its own group. Java, Go and others look here to find out how much they may use.
mount -t cgroup2 -o nosuid,nodev,noexec,ro cgroup2 "$root/sys/fs/cgroup"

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

hosts=$box/../../net/hosts
[ ! -f "$box/hosts" ] || hosts=$box/hosts
mount --bind -o ro "$hosts" "$root/etc/hosts"
mount --bind -o ro "$box/resolv.conf" "$root/etc/resolv.conf"

exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "${ENVIRON[@]}" "$HERE/../last" "$USERS" "$root" "$DIR" "$WHO" "${ARGS[@]}"
```
:::

:::solution tests/knock.c
```c
// knock: try every door that should be closed, and say which one opens
#define _GNU_SOURCE
#include <errno.h>
#include <linux/keyctl.h>
#include <linux/perf_event.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <unistd.h>

static void say(const char *door, long result) {
    printf("%-34s %s\n", door, result < 0 ? strerror(errno) : "OPEN");
}

// in a child, because some doors change the one who goes through
#define TRY(door, call) do { \
        fflush(stdout); \
        pid_t p = fork(); \
        if (!p) { errno = 0; say(door, (long)(call)); fflush(stdout); _exit(0); } \
        int s; waitpid(p, &s, 0); \
        if (WIFSIGNALED(s)) printf("%-34s %s\n", door, strsignal(WTERMSIG(s))); \
    } while (0)

static long new_users(void) { return syscall(SYS_clone, CLONE_NEWUSER | SIGCHLD, 0, 0, 0, 0); }
#ifdef __x86_64__
static long old_numbers(void) { long r; __asm__ volatile("int $0x80" : "=a"(r) : "a"(20L)); return r; }
#endif

int main(void) {
    struct perf_event_attr perf = {.size = sizeof perf, .type = PERF_TYPE_SOFTWARE, .exclude_kernel = 1};
    TRY("mount", mount("x", "/tmp", "tmpfs", 0, ""));
    TRY("make a device", mknod("/tmp/disk", S_IFBLK | 0600, makedev(8, 0)));
    TRY("raw packets", socket(AF_INET, SOCK_RAW, 1));
    TRY("change the name", sethostname("x", 1));
    TRY("set the clock", syscall(SYS_clock_settime, 0, &(struct timespec){1, 0}));
    TRY("load a module", syscall(SYS_init_module, "", 0, ""));
    TRY("messages of the kernel", syscall(SYS_syslog, 3, (char[1]){0}, 1));
    TRY("a user namespace", unshare(CLONE_NEWUSER));
    TRY("a user namespace, by clone", new_users());
    TRY("bpf", syscall(SYS_bpf, 0, &(int[32]){1, 4, 4, 1}, 72));
    TRY("perf events", syscall(SYS_perf_event_open, &perf, 0, -1, -1, 0));
    TRY("io_uring", syscall(SYS_io_uring_setup, 1, (char[256]){0}));
    TRY("the keys of the kernel", syscall(SYS_keyctl, KEYCTL_GET_KEYRING_ID, -4, 1));
    TRY("type into the terminal", ioctl(0, TIOCSTI, "x"));
#ifdef __x86_64__
    TRY("calls by their 32 bit numbers", old_numbers());
#endif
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
  export EMBERJAR_HOME=$PWD/jar          # every test has its own images and boxes
  export EMBERJAR_GROUP=/sys/fs/cgroup/emberjar-tests EMBERJAR_BRIDGE=ember9 EMBERJAR_NET=10.87.9
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

small=$(mktemp -d "${EMBERJAR_TMP:-/var/tmp}/emberjar.XXXXXX")
export SMALL=$small/root
bash "$HERE/small_root.sh" "$SMALL"
for name in escape knock; do gcc -static -o "$SMALL/bin/$name" "$HERE/$name.c"; done

trap 'rm -rf "${small:?}"; rmdir /sys/fs/cgroup/emberjar-tests/{*/,} 2>/dev/null; ip link delete ember9; nft delete table ip ember9' EXIT

good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$small/$name; mkdir "$folder"
    if (cd "$folder" && timeout -k 5 180 bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$small/log" 2>&1; then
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

:::solution tests/test_locks.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# What root in the box can't do

test_every_door_is_closed() {
  out=$(knock_here); has OPEN "$out"                         # on the host, they're open, so the test can fail
  answers 0 ember run --rm "$SMALL" knock; hasnt OPEN "$out"
  same 15 "$(wc -l <<<"$out")"; has "32 bit numbers      Bad system call" "$out"
}
knock_here() { "$SMALL/bin/knock"; }

test_the_rights() {
  answers 0 ember run --rm "$SMALL" grep -E '^(CapBnd|CapEff|NoNewPrivs|Seccomp):' /proc/self/status
  same "CapEff: 00000000800405fb CapBnd: 00000000800405fb NoNewPrivs: 1 Seccomp: 2" "$(tr '\t\n' '  ' <<<"$out" | sed 's/ $//')"
  mkdir top; bash "$HERE/make_image.sh" i.tar '{"User": "7"}' "$SMALL" top; ember load seven i.tar
  answers 0 ember run --rm seven grep CapEff /proc/self/status; has 0000000000000000 "$out"
}

test_root_is_nobody_outside() {
  "$HERE/../emberjar" run --name a "$SMALL" sleep 4327 & soon pgrep -xf 'sleep 4327'
  same 1900000000 "$(ps -o uid= -p "$(pgrep -xf 'sleep 4327')" | tr -d ' ')"
  ember kill a; wait
}

test_files_keep_their_owners() {
  mkdir -p top/data; echo x >top/data/33; chown 33:44 top/data/33
  bash "$HERE/make_image.sh" i.tar '{}' "$SMALL" top; ember load two i.tar
  answers 0 ember run --name a two sh -c 'stat -c %u:%g /etc/issue /data/33; chown 5:6 /data/33; echo y >/data/new; chown 65535 /data/new'
  same "0:0 33:44" "$(paste -sd ' ' <<<"$out")"
  same "1900000005:1900000006 1900065535:1900000000" "$(stat -c %u:%g jar/boxes/a/upper/data/{33,new} | paste -sd ' ')"
  ember commit a three; answers 0 ember run --rm three stat -c %u:%g /data/33 /data/new; same "5:6 65535:0" "$(paste -sd ' ' <<<"$out")"
  answers 1 ember run --rm two chown 65536 /data/33          # there's no such number in there
}

test_settings_of_the_host() {
  before=$(cat /proc/sys/kernel/core_pattern)
  answers 0 ember run --rm "$SMALL" sh -c 'for f in sys/kernel/core_pattern sys/vm/drop_caches sysrq-trigger sys/net/ipv4/ip_forward; do
    { echo 1 >/proc/$f; } 2>/dev/null && echo "$f is open"; done; cat /proc/kcore /proc/keys /proc/kmsg /proc/timer_list | wc -c'
  same 0 "$out"; same "$before" "$(cat /proc/sys/kernel/core_pattern)"
}

test_a_device_in_an_image() {
  mkdir top; mknod top/zero c 1 5; chmod 666 top/zero
  bash "$HERE/make_image.sh" i.tar '{}' "$SMALL" top; ember load dev i.tar
  answers 1 ember run --rm dev head -c 1 /zero; has "ermission denied" "$out"
}

test_output_by_its_name() {
  answers 0 ember run --rm "$SMALL" sh -c 'echo one >/dev/stdout; echo two >/dev/stderr'; same "one two" "$(paste -sd ' ' <<<"$out")"
  ember run --rm "$SMALL" sh -c 'echo one >/dev/stdout; echo two; seq 30000' >file; same "30002 one" "$(wc -l <file) $(head -n 1 file)"
  answers 5 script -qec "'$HERE/../emberjar' run --rm '$SMALL' sh -c 'echo three >/dev/stdout; test -t 0 && echo four; exit 5'" /dev/null
  out=$(tr -cd 'a-z \n' <<<"$out"); has "three" "$out"; has "four" "$out"
}
```
:::

:::solution tests/test_net.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The network

# box NAME OPTIONS... -- WORDS...: in the background, until the test ends
box() {
  local name=$1 options=(); shift
  while [ "$1" != -- ]; do options+=("$1"); shift; done; shift
  "$HERE/../emberjar" run --name "$name" --rm "${options[@]}" "$SMALL" "$@" & boxes+=("$name")
}
boxes=()
the_end() { for name in "${boxes[@]}"; do ember kill "$name" 2>/dev/null || true; done; wait; }
trap the_end EXIT
# a server that says hello
hello='while :; do echo "hello from $(hostname)" | nc -l -p 80; done'
ask() { nc -w 2 "$1" "$2" </dev/null 2>/dev/null; }
says() { [[ $("${@:2}") == *"$1"* ]]; }

test_boxes_find_each_other_by_name() {
  box web -- sh -c "$hello"; soon says "hello from web" ask 10.87.9.2 80
  answers 0 ember run --rm "$SMALL" sh -c 'nc -w 5 web 80 </dev/null'; same "hello from web" "$out"
  answers 0 ember run --rm --name two "$SMALL" sh -c 'cat /etc/hosts; grep nameserver /etc/resolv.conf'
  has "10.87.9.2 web" "$out"; has "10.87.9.3 two" "$out"; hasnt "nameserver 127" "$out"
}

test_a_published_port() {
  box web --publish 8099:80 -- sh -c "$hello"
  soon says "hello from web" ask 127.0.0.1 8099
  soon says "hello from web" ask 10.87.9.1 8099
  # from another box, by the address of the host
  answers 0 ember run --rm "$SMALL" sh -c 'sleep 1; nc -w 5 10.87.9.1 8099 </dev/null'; same "hello from web" "$out"
  answers 125 ember run --name other --publish 8099:80 "$SMALL" true; has "port 8099 is taken" "$out"
  answers 0 ember boxes; hasnt other "$out"
  # when the box is gone, the port is, too
  ember kill web; wait; soon not grep -q web jar/net/hosts
  answers 0 nft list map ip ember9 ports; hasnt 8099 "$out"
}

test_a_port_of_the_host_is_safe() {
  nc -lk 127.0.0.1 8098 & soon says 8098 ss -Hltn
  answers 125 ember run --rm --publish 8098:80 "$SMALL" true; kill $!; has "port 8098 is taken" "$out"
}

test_the_host_is_closed() {
  nc -lk 0.0.0.0 8097 & soon says 8097 ss -Hltn
  answers 1 ember run --rm "$SMALL" nc -w 3 10.87.9.1 8097          # a port of the host, by its bridge address: no
  # The way that route_localnet would open. A box can't change its routes any more, so we do it with the rights of the host.
  box a -- sleep 4326; soon pgrep -xf 'sleep 4326'
  answers 1 ip netns exec ember9-2 sh -c 'ip addr del 127.0.0.1/8 dev lo; ip link set lo down
    echo 1 >/proc/sys/net/ipv4/conf/all/route_localnet; ip route del local 127.0.0.0/8 table local 2>/dev/null
    ip route add 127.0.0.0/8 via 10.87.9.1 || exit 7; nc -w 2 127.0.0.1 8097 </dev/null'
  kill %1
}

test_out_into_the_world() {
  # a server somewhere else, which doesn't know the way to our boxes
  far() { ip netns del ember9-far 2>/dev/null || :; umount /run/netns/ember9-far 2>/dev/null || :; rm -f /run/netns/ember9-far; ip link del ember9far 2>/dev/null || :; }
  far; trap far RETURN
  ip netns add ember9-far; ip link add ember9far type veth peer name eth0 netns ember9-far
  ip addr add 198.51.100.1/24 dev ember9far; ip link set ember9far up
  ip -n ember9-far addr add 198.51.100.7/24 dev eth0; ip -n ember9-far link set eth0 up
  ip netns exec ember9-far sh -c 'echo far away | nc -lvn 198.51.100.7 80' >log 2>&1 & soon grep -qi listening log
  answers 0 ember run --rm "$SMALL" sh -c 'nc -w 5 198.51.100.7 80 </dev/null'; same "far away" "$out"
  has "198.51.100.1 " "$(cat log)"                          # the address of the host, not of the box
  # and from there straight into a box: no
  box web -- sh -c "$hello"; soon says hello ask 10.87.9.2 80
  ip -n ember9-far route add 10.87.9.0/24 via 198.51.100.1
  answers 1 ip netns exec ember9-far nc -w 2 10.87.9.2 80
}

test_no_net() {
  answers 0 ember run --rm --no-net "$SMALL" sh -c 'ls /sys/class/net'; same lo "$out"
}

test_ten_at_once() {
  for i in {0..9}; do box "b$i" -- sleep 4324; done
  # ten boxes take a while to come up on a slow machine, and the test is about the addresses, not the speed
  for _ in {1..600}; do [ "$(grep -c . jar/net/hosts 2>/dev/null)" = 11 ] && break; sleep 0.1; done
  same 11 "$(grep -c . jar/net/hosts)"
  same 10 "$(sort -u jar/net/[0-9]* | wc -l)"
}

test_addresses_after_a_crash() {
  "$HERE/../emberjar" run --name a --publish 8096:80 "$SMALL" sleep 4325 & soon pgrep -xf 'sleep 4325'
  kill -9 $!; soon not pgrep -xf 'sleep 4325'
  same a "$(cat jar/net/2)"
  answers 0 ember run --name b --publish 8096:80 "$SMALL" hostname -i; same 10.87.9.2 "$out"
  same "" "$(find jar/net -name '[0-9]*')"
}
```
:::

:::solution tests/test_world.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# What a program in the box can see, and what it can't

test_it_is_number_one_and_alone() {
  answers 0 ember run --rm "$SMALL" sh -c 'echo $$; ps -o pid,args | wc -l'
  same "1 4" "$(paste -sd ' ' <<<"$out")"      # the title, sh, ps and wc
}

test_it_sees_only_its_folder() {
  answers 0 ember run --rm "$SMALL" cat /etc/issue; same "a small system" "$out"
  answers 0 ember run --rm "$SMALL" sh -c 'ls /; grep -c . /proc/mounts'
  same "bin dev etc proc root sys tmp 26" "$(paste -sd ' ' <<<"$out")"
}

test_the_old_way_out_is_shut() {
  answers 0 chroot "$SMALL" escape; hasnt "a small system" "$out"       # a chroot is open
  answers 0 ember run --rm "$SMALL" escape; has "out: this is a small system" "$out"
}

test_a_name_of_its_own() {
  before=$(uname -n)
  answers 0 ember run --rm --name jar7 "$SMALL" hostname; same jar7 "$out"
  same "$before" "$(uname -n)"
  answers 125 ember run --name '../x' "$SMALL" hostname; has "good name" "$out"
}

test_nothing_is_left_on_the_host() {
  before=$(cat /proc/self/mounts)
  answers 0 ember run --rm "$SMALL" sh -c 'mkdir /tmp/new; echo hi >/dev/shm/file; mount -t tmpfs x /tmp 2>&1 || true'
  has "ermi" "$out"
  same "$before" "$(cat /proc/self/mounts)"
  same 0 "$(stat -c %u "$SMALL/tmp/new")"; rmdir "$SMALL/tmp/new"     # the box made it, and the number is translated back
}

test_the_exit_status() {
  answers 0 ember run --rm "$SMALL" true
  answers 7 ember run --rm "$SMALL" sh -c 'exit 7'
  answers 127 ember run --rm "$SMALL" no-such-program
  answers 126 ember run --rm "$SMALL" /etc/issue
  answers 125 ember run /no/such/folder true
}

test_input_and_output_go_through() {
  same HELLO "$(echo hello | ember run --rm "$SMALL" tr a-z A-Z)"
}

test_no_settings_of_ours_get_in() {
  SECRET=1 answers 0 ember run --rm "$SMALL" env; hasnt SECRET "$out"; has HOME=/root "$out"
}

test_no_open_file_of_ours_gets_in() {
  exec 7</etc 8</
  answers 0 ember run --rm "$SMALL" sh -c 'ls /proc/self/fd/7/ /proc/self/fd/8/ 2>&1 | grep -c "No such"'
  same 2 "$out"
}

test_devices() {
  answers 0 ember run --rm "$SMALL" sh -c 'head -c 5 /dev/urandom | wc -c; echo x >/dev/null; echo y | cat /dev/stdin; ls /dev | wc -l'
  same "5 y 13" "$(paste -sd ' ' <<<"$out")"
}

test_when_emberjar_dies_the_box_dies() {
  "$HERE/../emberjar" run --rm "$SMALL" sleep 54321 & soon pgrep -xf 'sleep 54321'
  kill -9 $!; soon not pgrep -xf 'sleep 54321'
}
```
:::

## Self-check

- [ ] I can explain how root in the box owns nothing on the host
- [ ] I know the difference between a capability and a seccomp filter
- [ ] I can name three doors that `knock` finds shut, and why
- [ ] I understand why we drop rights even with a user namespace
- [ ] All 43 tests pass

> [!CHECK]
> Run `knock` in a box. Every line says a right is missing, a file is read-only, or "Bad system call". None says OPEN.

Next: [F3.6: For weeks](/tracks/linux-full-scale/f3-6-for-weeks)
