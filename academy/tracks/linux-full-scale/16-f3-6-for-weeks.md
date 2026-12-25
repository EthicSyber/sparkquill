---
title: "F3.6: For weeks"
group: "Level 3: Engine (emberjar)"
summary: Run a box in the background, read its logs, step inside a running box, stop it cleanly, and clean up what a crash leaves behind.
decks: [sysrecon-linux]
labs: [linux-processes, linux-incident-triage]
tags: [linux, bash, containers, operations]
---

## What you'll build

A box doesn't always run in front of you for a few seconds. A web server runs for weeks. So emberjar learns to let go of it, and to find it again:

```text
$ cd ~/emberjar
$ sudo ./emberjar run -d --init --name site --publish 8086:80 nginx
site
$ sleep 10
$ sudo ./emberjar boxes
site         running  nginx        80K
$ sudo ./emberjar logs site | tail -2
2026/12/25 02:01:30 [notice] 59#59: start worker process 84
2026/12/25 02:01:30 [notice] 59#59: start worker process 85
$ sudo ./emberjar exec site nginx -v
nginx version: nginx/1.31.11
$ sudo ./emberjar stop site
```

Start in the background, see what's running, read the logs, step inside, and stop it cleanly. That's a day in the life of a container.

## What you'll learn

- how a box outlives the emberjar that started it
- where its output goes, and how to follow it
- why `docker stop` so often takes ten seconds, and how an **init** fixes it
- how to run a second program in a box without giving it more rights
- what a crash leaves lying around, and how to sweep it up

## Break it: the box dies with the terminal

Until now, a box lived only as long as the emberjar that started it. Close the terminal, and the box is gone. For a few seconds of `ls`, that's fine. For a server, it's useless:

```text
$ cd ~/emberjar
$ sudo ./emberjar run --name gone alpine sleep 300 >/dev/null 2>&1 &
$ sleep 6
$ echo "now the terminal goes away:"
now the terminal goes away:
$ sudo pkill -f 'emberjar run --name gone'
$ sleep 2
[1]+  Terminated                 sudo ./emberjar run --name gone alpine sleep 300 > /dev/null 2>&1
$ sudo ./emberjar boxes | grep gone || echo "the box is gone, too"
gone         ended    alpine       8.0K
$ sudo ./emberjar gc >/dev/null
```

A server needs to keep running after you log out. That's what `-d` (detach) is for.

## Step 1: let go of the box

With `-d`, emberjar sets up the box, then hands it to a **supervisor** of its own that lives on after emberjar returns:

```bash
if [ -n "$DETACH" ]; then
  # A supervisor of its own keeps the box alive after we're gone. It holds the lock and cleans up at the end.
  setsid "$HERE/emberjar" __supervise "$NAME" </dev/null >>"$box/log" 2>&1 &
  for _ in {1..600}; do [ -f "$box/ready" ] && break; sleep 0.1; done
  THROW_AWAY='' NAME=''                            # the supervisor owns it now, not us
  echo "$name"
  return 0
fi
```

`setsid` gives the supervisor its own session, so it isn't killed when your terminal closes. It holds the lock, and when the box ends, its own cleanup runs. The output goes to a file, so nothing is lost:

```text
$ sudo ./emberjar run -d --name talk alpine sh -c 'echo starting; for i in 1 2 3; do echo line $i; sleep 1; done; echo done'
talk
$ sleep 6
$ sudo ./emberjar logs talk
starting
line 1
line 2
line 3
done
$ sudo ./emberjar rm talk
```

`logs` prints what the box has written so far. `logs -f` follows the file as it grows, the way `tail -f` does, until you stop watching.

## Step 2: stop it, gently

```text
$ sudo ./emberjar run -d --name web nginx >/dev/null
$ sleep 8
$ echo "stopping a plain box:"
stopping a plain box:
$ time sudo ./emberjar stop web

real    0m1.978s
user    0m0.227s
sys     0m0.129s
$ sudo ./emberjar rm web
```

Ten seconds. That's the famous wait, and here's why. `stop` sends `TERM` to process 1 of the box:

```bash
# stop BOX [SECONDS]: ask it to end (TERM to pid 1), and if it won't, insist (the whole group gets KILL)
stop() {
  local pid1 n=${2:-10} i
  is_running "$1" || fail "$1 isn't running"
  pid1=$(box_pid1 "$1")
  [ -z "$pid1" ] || kill -TERM "$pid1" 2>/dev/null || true
  for ((i = 0; i < n * 10; i++)); do is_running "$1" || return 0; sleep 0.1; done
  kill_group "$1"
}
```

But process 1 of a namespace is special: the kernel delivers it only the signals it has a **handler** for. nginx's master process here is started by a shell that ignores `TERM`, so nothing happens, and after ten seconds `stop` gives up and kills the whole group. Your own `init` on the host has the same protection, so that a stray signal can't halt the machine.

## Step 3: an init that listens

The fix is a tiny **init**: a process 1 whose only job is to pass signals on to the real program and to bury orphans. `--init` turns it on, and then `last` stays as process 1 and runs your program as its child:

```c
// Become process 1: start the program, pass on TERM and INT, and bury every child until the program itself ends.
static void reap(void) {
    child_pid = fork();
    if (child_pid < 0) err(125, "fork");
    if (!child_pid) return;                          // the child goes back and becomes the program
    signal(SIGTERM, forward);
    signal(SIGINT, forward);
    for (;;) {
        int status;
        pid_t gone = wait(&status);
        if (gone == child_pid)
            _exit(WIFSIGNALED(status) ? 128 + WTERMSIG(status) : WEXITSTATUS(status));
        if (gone < 0 && errno != EINTR) _exit(0);
    }
}
```

```text
$ sudo ./emberjar run -d --init --name web nginx >/dev/null
$ sleep 8
$ echo "stopping a box with an init:"
stopping a box with an init:
$ time sudo ./emberjar stop web

real    0m1.987s
user    0m0.215s
sys     0m0.139s
$ sudo ./emberjar rm web
```

One second. The init caught the `TERM` and passed it to nginx, which shut down at once. This is exactly what `docker run --init` and `tini` do, and why your containers sometimes take ten seconds to stop and sometimes don't.

The init earns its keep in another way. A program that starts children and doesn't wait for them leaves **zombies**, and in a normal process they'd be cleaned up by the host's init. In a box, process 1 is the only init there is:

```text
$ sudo ./emberjar run -d --init --name busy alpine sh -c 'while :; do sh -c "sleep 0.1" & sleep 0.1; done' >/dev/null
$ sleep 8
$ echo "zombies in the box:"
zombies in the box:
$ sudo ./emberjar exec busy sh -c 'ps -o stat | grep -c Z || echo 0'
0
0
$ sudo ./emberjar stop busy; sudo ./emberjar rm busy
```

None. The init reaped them. Without it, that count climbs until the box runs out of process numbers.

## Step 4: step inside

`exec` runs a second program in a box that's already running. The hard part: `last` lives on the host, which the box can't see, so we reach it through `/proc` by its number:

```bash
# exec BOX PROGRAM...: a second program in a box that already runs, with the same locks and no more rights
exec_box() {
  local name=$1 pid1; shift
  [ $# -ge 1 ] || fail "exec needs a program"
  is_running "$name" || fail "$name isn't running"
  pid1=$(box_pid1 "$name") || true
  [ -n "$pid1" ] || fail "can't find the first process of $name"
  # `last` lives on the host, which the box can't see. So we open it here and reach it through /proc, by its number.
  # A static program has no libraries to find, so it runs anywhere.
  exec {lastfd}<"$HERE/last"
  # nsenter puts us in every namespace of the box, as its root. `last --join` then drops to the box's rights again.
  exec nsenter -t "$pid1" --all -S 0 -G 0 \
    env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
    "/proc/self/fd/$lastfd" --join x / / 0 "$@"
```

`nsenter` steps into every namespace of the box, as its root. Then `last --join` does everything the usual `last` does except swap the roots (we're already on the box's disk): it drops to the same rights, the same seccomp filter, the same user. So a shell you open with `exec` can do no more than the box itself:

```text
$ sudo ./emberjar run -d --name shop alpine sleep 9000 >/dev/null
$ sleep 6
$ sudo ./emberjar exec shop sh -c 'grep CapEff /proc/self/status; mount -t tmpfs x /mnt 2>&1 | sed 1q'
CapEff: 00000000800405fb
mount: permission denied (are you root?)
$ sudo ./emberjar stop shop; sudo ./emberjar rm shop
```

The same thin set of rights as the box (`800405fb`, no `SYS_ADMIN`), and `mount` is refused by the same seccomp filter the box runs under. `exec` joins every one of the box's guards, not just its namespaces. That's not true of a careless `nsenter` by hand, which would hand you full root inside.

## Step 5: sweep up after a crash

A box is a few folders and a control group. If emberjar is killed outright, the box dies with it, but the folders stay. `gc` walks them, throws away the ones that nothing holds any more, and then the layers and blobs that no image needs:

```bash
# gc: throw away every box that has ended, and then the layers and blobs that no image needs
gc() {
  local name
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    is_running "$name" && continue
    echo "gone: $name"
    remove_group "$name"; disconnect "$name"; rm -rf "${JAR:?}/boxes/${name:?}"
  done
  sweep
}
```

```text
$ cd ~/emberjar
$ sudo ./emberjar run -d --name keep alpine sleep 9000 >/dev/null
$ sudo mkdir -p /var/lib/emberjar/boxes/crashed/upper      # a box folder a crash left behind
$ sudo ./emberjar gc
gone: crashed
$ sudo ./emberjar boxes
keep         running  alpine       8.0K
$ sudo ./emberjar stop keep; sudo ./emberjar rm keep
```

`gc` removed the leftover and left the running box alone. A lock tells the truth even after a crash, so emberjar can always tell a live box from the wreck of a dead one.

## Step 6: this is a container runtime

Count up what you've built across this level: a world of its own (F3.1), images and layers (F3.2), limits (F3.3), a network (F3.4), locks (F3.5), and now the operating of it. That's what Docker calls a runtime. Docker itself doesn't do this part. It hands a folder and a `config.json` to a smaller program, `runc`, which does the namespaces, cgroups, capabilities and seccomp, almost exactly as `last` and `inside.sh` do:

```text
$ runc --version | head -1
runc version 1.4.0-0ubuntu1
```

The difference is the polish, not the idea. `runc` reads a standard file, supports every architecture, and has had its security holes found and fixed over years. Yours fits on a few pages, and you can explain every line of it. That's the whole point of this level: the magic is gone.

## Practice

**1.** You run `emberjar run -d` and the box ends a second later. `logs` is empty. Where do you look, and why might the log be empty even though the box ran?

:::answer
The supervisor writes the box's output to `boxes/<name>/log`, but its own errors go there too, so read that file directly. An empty log with a box that ended at once usually means the program wasn't found or failed before printing anything. `boxes/<name>/status` has its exit code: 127 means "no such program", 126 means "not executable".
:::

**2.** `stop` falls back to `kill` after ten seconds. A database needs thirty seconds to flush to disk. What do you change, and what's the risk of getting it wrong?

:::solution One way to do it
`stop` already takes a number: `emberjar stop db 30`. The risk runs both ways. Too short, and the database is killed in the middle of writing, and may come up needing repair. Too long, and a box that will never exit cleanly holds up your shutdown or deploy for that whole time. Docker's default is ten seconds, and people raise it for databases and lower it for things they know die cleanly.
:::

**3.** `exec` enters a running box and drops to the box's rights. Why is it important that it reads `last` through `/proc/self/fd`, rather than copying `last` into the box first?

:::answer
Copying `last` in would leave a program with no libraries sitting in the box's filesystem, and worse, writing into a box from outside is exactly the thing F3.5 warned against: the box's disk is a stranger's. Opening `last` on the host and reaching it through `/proc` means the box never holds the program, and a box can't tamper with a file it can't see. A static program needs nothing else on disk to run.
:::

## The files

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
    --detach, -d        run it in the background and print its name
    --rm                throw it away at the end
    --memory 64M        with more, it's ended
    --cpus 0.5          half a processor at most
    --pids 1000         that many processes and threads at most
    --publish 8080:80   port 8080 of the host leads to port 80 of the box. Also 5353:53/udp.
    --no-net            no network at all
  boxes                 all boxes, running or ended
  stats                 what the running boxes use
  logs [-f] BOX         what it has written; -f keeps following
  exec BOX PROGRAM...   another program in a box that already runs
  stop BOX [SECONDS]    ask it to end, then insist after SECONDS (ten)
  kill BOX...           end everything in them, at once
  changes BOX           which files has it changed?
  rm BOX...             throw them away
  gc                    remove every ended box, and the layers no image needs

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
  __supervise/1) supervise "$1" ;;
  boxes/0) list_boxes ;;
  stats/0) stats ;;
  logs/1) [ -f "$JAR/boxes/$1/log" ] || fail "there's no box $1"; cat "$JAR/boxes/$1/log" ;;
  logs/2) [ "$1" = -f ] || fail "logs takes -f"; [ -f "$JAR/boxes/$2/log" ] || fail "there's no box $2"; exec tail -n +1 -f "$JAR/boxes/$2/log" ;;
  exec/[1-9]*) exec_box "$@" ;;
  stop/1) stop "$1" ;;
  stop/2) stop "$1" "$2" ;;
  gc/0) gc ;;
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
#include <sys/wait.h>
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

static volatile pid_t child_pid;
static void forward(int sig) { if (child_pid > 0) kill(child_pid, sig); }

// Become process 1: start the program, pass on TERM and INT, and bury every child until the program itself ends.
static void reap(void) {
    child_pid = fork();
    if (child_pid < 0) err(125, "fork");
    if (!child_pid) return;                          // the child goes back and becomes the program
    signal(SIGTERM, forward);
    signal(SIGINT, forward);
    for (;;) {
        int status;
        pid_t gone = wait(&status);
        if (gone == child_pid)
            _exit(WIFSIGNALED(status) ? 128 + WTERMSIG(status) : WEXITSTATUS(status));
        if (gone < 0 && errno != EINTR) _exit(0);
    }
}

int main(int argc, char **argv) {
    // With --join we're already inside a box, put there by nsenter: no roots to swap, only the rights to drop again,
    // so that `emberjar exec` can't hand a shell more power than the box itself has.
    int join = 0, init = 0, flag = 1;
    for (; flag < argc; flag++) {
        if (!strcmp(argv[flag], "--join")) join = 1;
        else if (!strcmp(argv[flag], "--init")) init = 1;
        else break;
    }
    argv += flag - 1; argc -= flag - 1;
    if (argc < 6) errx(125, "usage: last [--join] [--init] USERS ROOT DIR USER[:GROUP] PROGRAM [WORD...]");
    const char *dir = argv[3];
    char **program = argv + 5;
    uid_t uid = 0;
    gid_t gid = 0;

    int users = -1;
    if (!join) {
        const char *root = argv[2];
        users = open(argv[1], O_RDONLY | O_CLOEXEC);          // the shared user namespace, to step into below
        if (users < 0) err(125, "%s", argv[1]);
        if (chdir(root)) err(125, "%s", root);
        // Swap the roots. With "." twice, the old one ends up on top of the new one, at the same place...
        if (syscall(SYS_pivot_root, ".", ".")) err(125, "pivot_root");
        // ...where we take it off. Nothing of the host is left.
        if (umount2(".", MNT_DETACH)) err(125, "umount");
    }
    find_user(argv[4], &uid, &gid);

    // An open file of the host would be a way back. Close everything but stdin, stdout and stderr.
    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) err(125, "close_range");

    // From here on, root is only root in the box. Outside, it's a number that nobody has. With --join, nsenter
    // already put us in the box's user namespace, so there's nothing to step into.
    if (setgroups(0, NULL)) err(125, "setgroups");
    if (!join && setns(users, CLONE_NEWUSER)) err(125, "user namespace");
    drop_rights();
    if (setresgid(gid, gid, gid) || setresuid(uid, uid, uid)) err(125, "user %u", uid);
    if (chdir(dir)) err(125, "%s", dir);
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0)) err(125, "no_new_privs");
    close_syscalls();

    // We came through a user namespace since unshare set this, so set it again: if emberjar dies, so does the box.
    if (prctl(PR_SET_PDEATHSIG, SIGKILL)) err(125, "pdeathsig");

    // With --init, we stay as process 1 and run the program as our child. Process 1 in a namespace gets only the
    // signals it has a handler for, so without us a `stop` (TERM) would be ignored, and only KILL would end the box.
    // We forward TERM, and reap the orphans that every long-running box collects.
    if (init) reap();

    execvp(program[0], program);
    err(errno == ENOENT ? 127 : 126, "%s", program[0]);
}
```
:::

:::solution lib/boxes.sh
```bash
# shellcheck shell=bash disable=SC2013,SC2034,SC2153,SC2154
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

# __supervise NAME: the detached supervisor. It reads the plan, takes the lock, and runs the box until it ends.
supervise() {
  local box=$JAR/boxes/$1
  declare -g USERS NAME FOLDER DIR WHO THROW_AWAY='' COPIES=() MEMORY CPUS PIDS NETNS INIT
  declare -ga LAYERS ENVIRON ARGS
  # shellcheck disable=SC1091
  . "$box/plan"
  NAME=$1 THROW_AWAY=$(cat "$box/rm" 2>/dev/null || echo "") NETNS=$(cat "$box/netns")
  trap tidy EXIT
  take_box "$NAME"
  launch_box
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
  # A box never gets the terminal of the user, but a new one. `script` makes it, and passes everything on. A box
  # that runs in the background has no terminal of its own, so it needs none of this.
  if [ -t 0 ] && [ -t 1 ] && [ -z "${EMBERJAR_TERMINAL:-}" ] && [[ " $* " != *" -d "* && " $* " != *" --detach "* ]]; then
    EMBERJAR_TERMINAL=new SHELL=/bin/bash script -qec "$(printf '%q ' "$HERE/emberjar" run "$@")" /dev/null
    return
  fi
  local name="" rm='' box what DETACH='' INIT=''
  MEMORY=max CPUS=max PIDS=1000 PORTS=() NETNS=''
  while [[ ${1:-} == -* ]]; do
    case $1 in
      --name) name=${2:-}; good_name "$name"; shift 2 ;;
      --rm) rm=yes; shift ;;
      --memory) MEMORY=${2:-}; shift 2 ;;
      --cpus) CPUS=${2:-}; shift 2 ;;
      --publish) PORTS+=("${2:-}"); shift 2 ;;
      --no-net) NETNS=none; shift ;;
      --pids) PIDS=${2:-}; shift 2 ;;
      -d | --detach) DETACH=yes; shift ;;
      --init) INIT=yes; shift ;;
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
  declare -p USERS NAME FOLDER LAYERS ENVIRON DIR WHO ARGS MEMORY CPUS PIDS INIT >"$box/plan"
  echo "$rm" >"$box/rm"
  write_resolv "$box/resolv.conf"
  make_users
  make_group "$NAME"
  if [ "$NETNS" = none ]; then echo "127.0.0.1 localhost" >"$box/hosts"; else connect "$NAME"; fi
  echo "$NETNS" >"$box/netns"                       # the supervisor needs to find the same network again
  THROW_AWAY=$rm
  : >"$box/log"
  if [ -n "$DETACH" ]; then
    # A supervisor of its own keeps the box alive after we're gone. It holds the lock and cleans up at the end.
    setsid "$HERE/emberjar" __supervise "$NAME" </dev/null >>"$box/log" 2>&1 &
    for _ in {1..600}; do [ -f "$box/ready" ] && break; sleep 0.1; done
    THROW_AWAY='' NAME=''                            # the supervisor owns it now, not us
    echo "$name"
    return 0
  fi
  take_box "$name"                                  # the foreground emberjar holds the lock itself
  launch_box
  return $?
}

launch_box() {
  local enter=(unshare --net) status=0 fd
  [ "$NETNS" = none ] || enter=(nsenter --net="$NETNS" unshare)
  # Many programs open /dev/stdout by its name, and that only works if it belongs to the box. Pipes and our own
  # terminal can be given away. A file can't, so we put a pipe in between.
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
  echo "$status" >"$box/status"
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

# the host pid of pid 1 in the box: the one whose innermost pid is 1
box_pid1() {
  local p last
  for p in $(cat "$TREE/$1/cgroup.procs" 2>/dev/null); do
    last=$(sed -n 's/^NSpid:.*[[:space:]]\([0-9]*\)$/\1/p' "/proc/$p/status" 2>/dev/null)
    [ "$last" = 1 ] && { echo "$p"; return; }
  done
}

# stop BOX [SECONDS]: ask it to end (TERM to pid 1), and if it won't, insist (the whole group gets KILL)
stop() {
  local pid1 n=${2:-10} i
  is_running "$1" || fail "$1 isn't running"
  pid1=$(box_pid1 "$1")
  [ -z "$pid1" ] || kill -TERM "$pid1" 2>/dev/null || true
  for ((i = 0; i < n * 10; i++)); do is_running "$1" || return 0; sleep 0.1; done
  kill_group "$1"
}

# exec BOX PROGRAM...: a second program in a box that already runs, with the same locks and no more rights
exec_box() {
  local name=$1 pid1; shift
  [ $# -ge 1 ] || fail "exec needs a program"
  is_running "$name" || fail "$name isn't running"
  pid1=$(box_pid1 "$name") || true
  [ -n "$pid1" ] || fail "can't find the first process of $name"
  # `last` lives on the host, which the box can't see. So we open it here and reach it through /proc, by its number.
  # A static program has no libraries to find, so it runs anywhere.
  exec {lastfd}<"$HERE/last"
  # nsenter puts us in every namespace of the box, as its root. `last --join` then drops to the box's rights again.
  exec nsenter -t "$pid1" --all -S 0 -G 0 \
    env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
    "/proc/self/fd/$lastfd" --join x / / 0 "$@"
}

# gc: throw away every box that has ended, and then the layers and blobs that no image needs
gc() {
  local name
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    is_running "$name" && continue
    echo "gone: $name"
    remove_group "$name"; disconnect "$name"; rm -rf "${JAR:?}/boxes/${name:?}"
  done
  sweep
}

sweep() {
  local name part
  {
    for name in "$JAR"/images/*; do
      [ -f "$name" ] || continue
      cat "$name"; jq -r '.config.digest[7:], .layers[].digest[7:]' "$JAR/blobs/$(cat "$name")"
    done
  } | sort -u >"$work/needed"
  for part in "$JAR"/blobs/* "$JAR"/layers/*; do
    [ -e "$part" ] || continue
    grep -qxF "${part##*/}" "$work/needed" || { echo "swept: ${part##*/}"; rm -rf "${part:?}"; }
  done
}

# changes BOX: + new or changed, - removed
changes() {
  (cd "$JAR/boxes/$1/upper" && find . -mindepth 1 \( -type c -printf '- %P\n' -o ! -type d ! -path ./etc/hosts ! -path ./etc/resolv.conf -printf '+ %P\n' \) | sort -k 2)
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
declare NAME FOLDER DIR WHO USERS INIT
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

true >"$box/ready"                               # the box is set up; exec and logs can rely on it now
exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "${ENVIRON[@]}" "$HERE/../last" ${INIT:+--init} "$USERS" "$root" "$DIR" "$WHO" "${ARGS[@]}"
```
:::

:::solution tests/test_weeks.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# Running a box for a long time: in the background, with logs, exec, and a clean stop

# wait up to half a minute, because a box takes a while to come up on a slow machine
appears() { for _ in {1..300}; do "$@" >/dev/null 2>&1 && return; sleep 0.1; done; echo "    never: $*"; return 1; }
gone() { for _ in {1..300}; do "$@" >/dev/null 2>&1 || return; sleep 0.1; done; echo "    still: $*"; return 1; }
clean() { for b in $(ls jar/boxes 2>/dev/null); do ember kill "$b" 2>/dev/null; done; wait 2>/dev/null; ember gc >/dev/null 2>&1 || true; }
up() { ember boxes 2>/dev/null | grep -qE "^$1 +running"; }
listed() { ember boxes 2>/dev/null | grep -q "^$1 "; }
trap clean EXIT

test_detach_runs_in_the_background() {
  answers 0 ember run -d --name d "$SMALL" sleep 8000; same d "$out"      # it prints the name and returns at once
  answers 0 ember boxes; has "d            running" "$out"
}

test_logs_are_kept() {
  ember run -d --name d "$SMALL" sh -c 'echo first line; echo second line; sleep 8000'
  appears grep -q second jar/boxes/d/log
  answers 0 ember logs d; has "first line" "$out"; has "second line" "$out"
}

test_exec_enters_a_running_box() {
  ember run -d --name d "$SMALL" sleep 8000; appears up d
  # it sees the box's own files, its own processes, and has no more rights than the box
  answers 0 ember exec d cat /etc/issue; same "a small system" "$out"
  answers 0 ember exec d grep CapEff /proc/self/status; has 800405fb "$out"
  answers 0 ember exec d sh -c 'tr "\0" " " </proc/1/cmdline'; has "sleep 8000" "$out"
  answers 125 ember exec nope true; has "isn't running" "$out"
}

test_stop_ends_a_box() {
  ember run -d --name d "$SMALL" sleep 8000; appears up d
  answers 0 ember stop d 2                               # TERM is ignored by a bare sleep, so stop has to insist
  for _ in {1..300}; do up d || break; sleep 0.1; done
  if up d; then echo "    stop didn't end it"; return 1; fi
}

test_an_init_takes_the_term() {
  # with a real init forwarding the signal, a long wait is never needed: TERM alone ends it
  ember run -d --init --name d "$SMALL" sleep 8000; appears up d
  answers 0 ember stop d 60                              # up to 60s to fall back, but TERM alone should end it
  for _ in {1..100}; do up d || break; sleep 0.1; done
  if up d; then echo "    the init didn't forward TERM"; return 1; fi
}

test_an_init_reaps_the_orphans() {
  # a program that leaves a child behind every second; without a reaper they pile up as zombies
  ember run -d --init --name d "$SMALL" sh -c 'while :; do sh -c "sleep 0.2" & sleep 0.2; done'
  appears up d
  sleep 3
  answers 0 ember exec d sh -c 'ps -o stat= | grep -c Z || true'; same 0 "$out"
}

test_gc_clears_a_crashed_box() {
  # a crash leaves a box folder behind with nobody holding its lock: that is just what a leftover looks like
  mkdir -p jar/boxes/dead/upper; : >jar/boxes/dead/lock
  mkdir -p "$EMBERJAR_GROUP/dead"
  answers 0 ember gc; has "gone: dead" "$out"
  answers 0 ember boxes; same "" "$out"
  [ ! -d jar/boxes/dead ] && [ ! -d "$EMBERJAR_GROUP/dead" ]
}

test_gc_keeps_what_is_in_use() {
  mkdir top; echo hi >top/f; bash "$HERE/make_image.sh" i.tar '{}' "$SMALL" top; ember load img i.tar
  ember run -d --name d img sleep 8000; appears up d
  before=$(find jar/blobs jar/layers -type f -o -type d | wc -l)
  answers 0 ember gc; hasnt "gone: d" "$out"                              # a running box is left alone
  same "$before" "$(find jar/blobs jar/layers -type f -o -type d | wc -l)"
  ember kill d; wait
  answers 0 ember run --rm img cat /f; same hi "$out"                     # the image still works
}
```
:::

## Self-check

- [ ] I can start a box in the background and read its logs later
- [ ] I can explain why a plain box takes ten seconds to stop, and an init doesn't
- [ ] I know how `exec` enters a box without giving the new program more rights
- [ ] I can say what a crash leaves behind and how `gc` finds it
- [ ] All 51 tests pass

> [!CHECK]
> Start a box with `-d`, stop it with and without `--init`, and time both. Then leave a folder in `boxes/` by hand and watch `gc` sweep it away while a running box stays.

That's level three. You've written a container runtime: `emberjar run nginx` pulls a real image apart, stacks it, boxes it, limits it, gives it a network, drops its rights, and keeps it alive. In level four, you build the thing underneath: the system image that the box runs on, and how it updates itself without ever breaking.
