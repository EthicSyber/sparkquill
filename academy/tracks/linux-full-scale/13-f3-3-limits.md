---
title: "F3.3: Limits"
group: "Level 3: Engine (emberjar)"
summary: Give every box a control group, so that no box can take the memory, the processors or the process numbers of all the others.
decks: [sysrecon-linux]
labs: [linux-processes]
tags: [linux, bash, containers, cgroups]
---

## What you'll build

A box that can't harm its neighbours, however hard it tries. You decide how much memory, how much of the processors and how many processes it gets:

```bash
sudo ./emberjar run --memory 256M --cpus 0.5 --pids 100 nginx
```

And you can see what the boxes really use, and end one with everything in it.

## What you'll learn

- **control groups** (cgroups): folders that count and limit
- a fair share, and a hard limit
- why the memory of a program and the memory of its files are different
- what should happen when a box runs out of memory
- how to end all processes of a group, even if they keep making new ones

## Break it: a loud neighbour

A namespace changes what a box **sees**. It says nothing about how much it may use. Let's measure how long a bit of counting takes, while another box runs twelve busy programs. This is still emberjar from the last lesson:

```text
$ cd ~/emberjar
$ sudo ./emberjar run --rm alpine sh -c 'for i in $(seq 12); do yes >/dev/null & done; sleep 45' &
$ sleep 9
$ sudo ./emberjar run --rm alpine time sh -c 'i=0; while [ $i -lt 300000 ]; do i=$((i+1)); done'
real    0m 17.46s
user    0m 7.13s
sys     0m 0.01s
[1]+  Done                       sudo ./emberjar run --rm alpine sh -c 'for i in $(seq 12); do yes >/dev/null & done; sleep 45'
$ wait
```

`user` is the work, and `real` is the time on the clock. The program got less than half of a processor. The computer has three, but there are thirteen programs, and the kernel gives each the same. So **whoever starts more programs gets more**. With memory, it's worse: a box that takes everything makes the kernel search the whole computer for a victim, and that may well be your database.

## Step 1: a group for each box

A control group is a folder in `/sys/fs/cgroup`. Making a folder makes a group. The files in it appear by themselves, and to change a limit, you write into one of them:

```bash
make_group() {
  local group=$TREE/$1
  mkdir -p "$TREE"
  # a folder can only have the limits that the one above it passes on
  echo "+cpu +memory +pids" >"${TREE%/*}/cgroup.subtree_control"
  echo "+cpu +memory +pids" >"$TREE/cgroup.subtree_control"
  remove_group "$1"                                 # from an emberjar that was killed
  mkdir "$group"
  echo "$MEMORY" >"$group/memory.max"
  [ ! -e "$group/memory.swap.max" ] || echo 0 >"$group/memory.swap.max"
  echo 1 >"$group/memory.oom.group"                 # all or nothing: half a box is worse than none
  echo "$CPUS 100000" >"$group/cpu.max"
  echo $((PIDS + 1)) >"$group/pids.max"             # `unshare` is in the group as well
}
```

| File | Meaning |
|---|---|
| `memory.max` | the most memory that all processes in it may use together |
| `cpu.max` | `50000 100000`: 50 of every 100 milliseconds, so half a processor |
| `pids.max` | the most processes and threads. Without this one, a **fork bomb** takes all process numbers of the computer |
| `cgroup.procs` | who's in it. Writing a number moves that process |
| `cgroup.subtree_control` | the limits that the folders below may have |

The rule with `subtree_control` surprises everybody once: a new group has no file `memory.max` until the group **above** passes the limit on.

`--pids` is 1000 unless you say something else. A default like this costs nothing, and a fork bomb is a very short program. For memory there's no good default, so we don't invent one.

> [!NOTE]
> On a computer with systemd, the tree belongs to systemd. Two programs shouldn't dig in the same bed. We make one folder at the top and stay in it. The clean way is to ask systemd for a piece of the tree, with `systemd-run -p Delegate=yes`. Docker does that by default.

## Step 2: get in, and stay in

```bash
# enter_group NAME: 0 means the process that's writing. Only this shell goes in, and everything it starts.
enter_group() { echo 0 >"$TREE/$1/cgroup.procs"; }
```

A new process is always in the group of its parent. So it's enough that one shell goes in first and then turns into `unshare`:

```bash
make_group "$NAME"
(
  enter_group "$NAME"
  # if we die, unshare gets a signal, and with it the box
  exec setpriv --pdeathsig KILL unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
    bash "$HERE/lib/inside.sh" "$box"
) || status=$?
if out_of_memory "$NAME"; then echo "emberjar: $NAME ran out of memory" >&2; status=137; fi
remove_group "$NAME"
```

The order matters. If we started the box first and moved it afterwards, it would have a moment without limits, and whatever it starts in that moment stays outside for ever.

Now the same measurement again:

```text
$ sudo ./emberjar run --rm alpine sh -c 'for i in $(seq 12); do yes >/dev/null & done; sleep 45' &
$ sleep 9
$ sudo ./emberjar stats
BOX            MEMORY     PEAK      CPU   PIDS
1bc61ba1         2.5M     2.7M    19.3s     13
$ sudo ./emberjar run --rm alpine time sh -c 'i=0; while [ $i -lt 300000 ]; do i=$((i+1)); done'
real    0m 5.64s
user    0m 5.60s
sys     0m 0.01s
$ wait
```

`real` is about the same as `user`: a whole processor, as if there were no neighbour. And we haven't set any limit! The kernel first shares between the **groups** and then inside each. Twelve programs in one box count as much as one program in the other. That's the **fair share**, and it only works when somebody else needs the processor. If nobody does, the loud box can have it all.

## Step 3: a hard limit

`--cpus` is different. It also holds when the computer has nothing else to do:

```text
$ sudo ./emberjar run --rm --cpus 0.25 alpine sh -c \
>   'timeout 4 yes >/dev/null; grep -E "^(usage|nr_|throttled)" /sys/fs/cgroup/cpu.stat'
Terminated
usage_usec 3359556
nr_periods 134
nr_throttled 134
throttled_usec 10189968
nr_bursts 0
```

Look at `nr_throttled`. In almost every period, the program used up its 25 milliseconds and then had to stand still for the rest. For a web server, that's an unpleasant kind of slow: most answers take 5 ms, and some take 80. If a service is slow and its processor isn't busy, this is the file to look at. Often a fair share is the better choice, and a hard limit is for customers who pay for half a processor.

## Step 4: out of memory

```text
$ sudo ./emberjar run --name eater --memory 64M alpine sh -c \
>   'dd if=/dev/zero of=/dev/null bs=100M count=1; echo still here'
/home/ubuntu/emberjar/lib/boxes.sh: line 29: 17218 Killed                     ( enter_group "$NAME"; exec setpriv --pdeathsig KILL unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private bash "$HERE/lib/inside.sh" "$box" )
emberjar: eater ran out of memory
$ echo $?
137
$ sudo ./emberjar rm eater
```

Without `memory.oom.group`, the kernel would end only the biggest process, here `dd`, and the shell would go on with "still here". That sounds kind, but think of a database that has lost one of its helpers: it's running, it looks fine, and it doesn't answer any more. All or nothing is easier to deal with, since a box that has ended can simply be started again.

But how does the user find out why? The status is 137, that's 128 + 9, a `KILL` from anybody. `memory.events` in the group knows more, so emberjar looks there before it removes the folder.

Now something that looks like the same thing:

```text
$ sudo ./emberjar run --rm --memory 64M alpine sh -c \
>   'dd if=/dev/zero of=/big bs=1M count=200 2>&1 | tail -1; cat /sys/fs/cgroup/memory.peak'
209715200 bytes (200.0MB) copied, 1.220489 seconds, 163.9MB/s
67035136
```

200 MB written, and the group was at its limit the whole time. Yet nothing happened. The kernel keeps the contents of files in memory as long as there's room, and that counts, too. But it can **give them back**, because they're on the disk. So a box that's at 100% of its memory isn't necessarily in trouble. The number that matters is `anon` in `memory.stat`: memory that belongs to programs and has no file behind it.

## Step 5: end it, really

```text
$ sudo ./emberjar run --name bomb --pids 20 alpine sh -c 'f() { f | f & }; f; sleep 1000' >/dev/null 2>&1 &
$ sleep 12
$ sudo ./emberjar stats
BOX            MEMORY     PEAK      CPU   PIDS
bomb             1.2M     3.5M     2.5s     20
$ sudo ./emberjar kill bomb
$ wait
$ sudo ./emberjar stats; sudo ./emberjar rm bomb
BOX            MEMORY     PEAK      CPU   PIDS
```

A fork bomb can't be ended one process after the other, because there's a new one before you've typed the number of the old one. `cgroup.kill` ends everything in the group in one go, and nothing can escape by being quick.

## Step 6: tell the box about it

A program that asks "how much memory does this computer have?" gets the answer of the host. Java used to take a quarter of that, and was then killed in its small box. So today, such programs look into `/sys/fs/cgroup`, and `inside.sh` shows it to them:

```bash
# only its own group. Java, Go and others look here to find out how much they may use.
mount -t cgroup2 -o nosuid,nodev,noexec,ro cgroup2 "$root/sys/fs/cgroup"
```

Thanks to `unshare --cgroup`, the box sees its own group as the top of the tree, and can't see the others. `ro` stops it from raising its own limits. For now, root in the box could mount it a second time, without `ro`. That hole is closed in F3.5.

## Practice

**1.** A box may use 512 MB. In there, a program writes a file with 600 MB to `/dev/shm`. What happens, and why is it different from the 200 MB file above?

:::answer
In our boxes, `/dev/shm` has only 64 MB, so the program gets "No space left on device". If it were bigger, the box would run out of memory. `/dev/shm` is a tmpfs: there's no disk behind it, so the kernel can't give the memory back.
:::

**2.** Add `--weight`, so that an important box gets three times the share of the others. The file is called `cpu.weight`, and 100 is normal.

:::solution One way to do it
In `run`, next to the other options, with `WEIGHT=100` at the top:

```bash
--weight) WEIGHT=${2:-}; shift 2 ;;
```

In `read_limits`, and at the end of `make_group`:

```bash
[[ $WEIGHT =~ ^[1-9][0-9]{0,3}$ ]] || fail "--weight needs a number from 1 to 9999"
```

```bash
echo "$WEIGHT" >"$group/cpu.weight"
```

It only makes a difference when the processors are busy.
:::

**3.** There are ten boxes with `--memory 1G` on a computer with 4 GB. Is that a mistake?

:::answer
Not necessarily. The limit isn't reserved. It only says how far a box may go. As long as they don't all go there at the same time, it's fine, and the memory is used better. If they do, the kernel looks for a victim on the whole computer again. For a box that must survive that, there's `memory.min`: that much is never taken away from it.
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
mkdir -p "$JAR"/{blobs,layers,images,boxes}
chmod 700 "$JAR"                                  # a box can contain programs with the rights of root
work=$(mktemp -d "$JAR/work.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
command=${1:-help}
[ $# = 0 ] || shift
case $command/$# in
  run/*) run "$@" ;;
  boxes/0) list_boxes ;;
  stats/0) stats ;;
  kill/[1-9]*) for name in "$@"; do [ -d "$TREE/$name" ] || fail "$name isn't running"; kill_group "$name"; done ;;
  changes/1) [ -d "$JAR/boxes/$1" ] || fail "there's no box $1"; changes "$1" ;;
  rm/[1-9]*) for name in "$@"; do take_box "$name"; remove_group "$name"; rm -rf "${JAR:?}/boxes/${name:?}"; done ;;
  load/2) load "$1" "$2" ;;
  images/0) list_images ;;
  commit/2) take_box "$1"; commit "$1" "$2" ;;
  save/2) save "$1" "$2" ;;
  help/* | -h/* | --help/*) usage ;;
  *) usage >&2; exit 125 ;;
esac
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
  local name="" rm='' status=0 box what
  MEMORY=max CPUS=max PIDS=1000
  while [[ ${1:-} == --* ]]; do
    case $1 in
      --name) name=${2:-}; good_name "$name"; shift 2 ;;
      --rm) rm=yes; shift ;;
      --memory) MEMORY=${2:-}; shift 2 ;;
      --cpus) CPUS=${2:-}; shift 2 ;;
      --pids) PIDS=${2:-}; shift 2 ;;
      *) fail "what's $1?" ;;
    esac
  done
  [ $# -ge 1 ] || { usage >&2; exit 125; }
  read_limits
  what=$1; shift
  NAME=${name:-$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')} FOLDER='' LAYERS=() ENVIRON=() DIR=/ WHO=0 ARGS=("$@")
  box=$JAR/boxes/$NAME
  if [[ $what == */* ]]; then
    [ -d "$what" ] || fail "there's no folder $what"
    FOLDER=$(readlink -e "$what")
  else
    plan_image "$what"
  fi
  [ ${#ARGS[@]} -gt 0 ] || ARGS=(/bin/sh)

  mkdir "$box" 2>/dev/null || fail "there's a box $NAME already"
  mkdir "$box"/{upper,work,disk}
  [ -n "$FOLDER" ] || echo "$what" >"$box/image"
  take_box "$NAME"
  declare -p NAME FOLDER LAYERS ENVIRON DIR WHO ARGS >"$box/plan"
  make_group "$NAME"
  (
    enter_group "$NAME"
    # if we die, unshare gets a signal, and with it the box
    exec setpriv --pdeathsig KILL unshare --mount --uts --ipc --pid --cgroup --fork --kill-child --propagation private \
      bash "$HERE/lib/inside.sh" "$box"
  ) || status=$?
  if out_of_memory "$NAME"; then echo "emberjar: $NAME ran out of memory" >&2; status=137; fi
  remove_group "$NAME"
  [ -z "$rm" ] || rm -rf "${JAR:?}/boxes/${NAME:?}"
  return "$status"
}

list_boxes() {
  local name state
  for name in "$JAR"/boxes/*; do
    [ -d "$name" ] || continue
    name=${name##*/}
    if (exec 9>"$JAR/boxes/$name/lock"; flock -n 9); then state=ended; else state=running; fi
    printf '%-12s %-8s %-12s %s\n' "$name" "$state" "$(cat "$JAR/boxes/$name/image" 2>/dev/null || echo -)" \
      "$(du -sh "$JAR/boxes/$name/upper" | cut -f 1)"
  done
}

# changes BOX: + new or changed, - removed
changes() {
  (cd "$JAR/boxes/$1/upper" && find . -mindepth 1 \( -type c -printf '- %P\n' -o ! -type d -printf '+ %P\n' \) | sort -k 2)
}
```
:::

:::solution lib/groups.sh
```bash
# shellcheck shell=bash disable=SC2154
# Limits. Every box gets a control group: a folder in /sys/fs/cgroup whose files are the limits and the counters.
# Whatever a process in it starts is in the group, too, and can't leave.

TREE=${EMBERJAR_GROUP:-/sys/fs/cgroup/emberjar}

# read_limits: checks MEMORY, CPUS and PIDS, and turns them into what the kernel wants to read
read_limits() {
  if [ "$MEMORY" != max ]; then
    MEMORY=$(numfmt --from=iec "$MEMORY" 2>/dev/null) || fail "--memory needs something like 64M or 2G"
    [ "$MEMORY" -ge $((4 << 20)) ] || fail "--memory: at least 4M"
  fi
  if [ "$CPUS" != max ]; then
    [[ $CPUS =~ ^[0-9]{1,4}(\.[0-9]{1,2})?$ ]] || fail "--cpus needs something like 0.5 or 2"
    CPUS=$(awk -v c="$CPUS" 'BEGIN { printf "%d", c * 100000 }')     # microseconds of work in every 100000
    [ "$CPUS" -ge 1000 ] || fail "--cpus: at least 0.01"
  fi
  [[ $PIDS =~ ^[1-9][0-9]{0,6}$ ]] || fail "--pids needs a number"
}

make_group() {
  local group=$TREE/$1
  mkdir -p "$TREE"
  # a folder can only have the limits that the one above it passes on
  echo "+cpu +memory +pids" >"${TREE%/*}/cgroup.subtree_control"
  echo "+cpu +memory +pids" >"$TREE/cgroup.subtree_control"
  remove_group "$1"                                 # from an emberjar that was killed
  mkdir "$group"
  echo "$MEMORY" >"$group/memory.max"
  [ ! -e "$group/memory.swap.max" ] || echo 0 >"$group/memory.swap.max"
  echo 1 >"$group/memory.oom.group"                 # all or nothing: half a box is worse than none
  echo "$CPUS 100000" >"$group/cpu.max"
  echo $((PIDS + 1)) >"$group/pids.max"             # `unshare` is in the group as well
}

# enter_group NAME: 0 means the process that's writing. Only this shell goes in, and everything it starts.
enter_group() { echo 0 >"$TREE/$1/cgroup.procs"; }

out_of_memory() { grep -q '^oom_kill [1-9]' "$TREE/$1/memory.events"; }

kill_group() { echo 1 >"$TREE/$1/cgroup.kill"; }

remove_group() {
  [ -d "$TREE/$1" ] || return 0
  kill_group "$1"
  for _ in {1..100}; do rmdir "$TREE/$1" 2>/dev/null && return; sleep 0.05; done
  fail "the group of $1 doesn't go away"
}

stats() {
  local group
  printf '%-12s %8s %8s %8s %6s\n' BOX MEMORY PEAK CPU PIDS
  for group in "$TREE"/*/; do
    [ -d "$group" ] || continue
    printf '%-12s %8s %8s %7ss %6s\n' "$(basename "$group")" "$(numfmt --to=iec "$(cat "$group/memory.current")")" \
      "$(numfmt --to=iec "$(cat "$group/memory.peak")")" \
      "$(awk '$1 == "usage_usec" { printf "%.1f", $2 / 1e6 }' "$group/cpu.stat")" "$(($(cat "$group/pids.current") - 1))"
  done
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
declare NAME FOLDER DIR WHO
declare -a LAYERS ENVIRON ARGS
# shellcheck disable=SC1091
. "$box/plan"

hostname "$NAME"
if [ -n "$FOLDER" ]; then
  mount --bind "$FOLDER" "$root"
else
  # The newest layer comes first. The names are long and there's one page of room, so we go where they are.
  cd "$box/../../layers"
  lower=''
  for layer in "${LAYERS[@]}"; do lower=$layer${lower:+:$lower}; done
  mount -t overlay -o "lowerdir=$lower,upperdir=$box/upper,workdir=$box/work" overlay "$root"
  cd /
fi

# The disk is the work of a stranger. A link instead of a folder would lead us to a place on the host.
for folder in proc sys dev tmp; do
  [ ! -L "$root/$folder" ] || { echo "emberjar: /$folder is a link" >&2; exit 125; }
  mkdir -p "$root/$folder"
done
mount -t proc -o nosuid,nodev,noexec proc "$root/proc"
mount -t sysfs -o nosuid,nodev,noexec,ro sysfs "$root/sys"
# only its own group. Java, Go and others look here to find out how much they may use.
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

exec env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root TERM="${TERM:-dumb}" \
  "${ENVIRON[@]}" "$HERE/../last" "$root" "$DIR" "$WHO" "${ARGS[@]}"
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
  export EMBERJAR_GROUP=/sys/fs/cgroup/emberjar-tests
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

small=$(mktemp -d "${EMBERJAR_TMP:-/var/tmp}/emberjar.XXXXXX")
export SMALL=$small/root
bash "$HERE/small_root.sh" "$SMALL"
gcc -static -o "$SMALL/bin/escape" "$HERE/escape.c"

trap 'rm -rf "${small:?}"; rmdir /sys/fs/cgroup/emberjar-tests 2>/dev/null || true' EXIT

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

:::solution tests/test_limits.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# What a box may use

test_too_much_memory() {
  answers 137 ember run --name eater --memory 32M "$SMALL" sh -c 'dd if=/dev/zero of=/dev/null bs=100M count=1; echo still here'
  has "eater ran out of memory" "$out"; hasnt "still here" "$out"
  answers 0 ember run --rm --memory 200M "$SMALL" dd if=/dev/zero of=/dev/null bs=100M count=1
}

test_files_in_memory_are_given_back() {
  answers 0 ember run --rm --memory 32M "$SMALL" sh -c 'dd if=/dev/zero of=/tmp/big bs=1M count=100; rm /tmp/big'
  hasnt "ran out" "$out"
}

test_too_many_processes() {
  answers 2 ember run --rm --pids 10 "$SMALL" sh -c 'for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 100 & done'
  has "fork" "$out"
  # the shell, and nine others
  answers 0 ember run --rm --pids 10 "$SMALL" sh -c 'for i in 1 2 3 4 5 6 7 8 9; do sleep 1 & done; echo fine'
  same fine "$out"
}

test_a_fifth_of_a_processor() {
  answers 0 ember run --rm --cpus 0.2 "$SMALL" sh -c 'a=$(grep usage /sys/fs/cgroup/cpu.stat); timeout 3 sh -c "while :; do :; done" 2>/dev/null || true
    b=$(grep usage /sys/fs/cgroup/cpu.stat); echo $(((${b#* } - ${a#* }) / 1000))'
  # 600 ms would be exact
  out=$(tail -1 <<<"$out")
  if [ "$out" -lt 300 ] || [ "$out" -gt 1000 ]; then echo "    $out ms of 3000"; return 1; fi
}

test_a_box_sees_its_limits() {
  answers 0 ember run --rm --cpus 1.5 --memory 64M --pids 20 "$SMALL" sh -c 'cd /sys/fs/cgroup; cat cpu.max memory.max pids.max; cat /proc/self/cgroup'
  same "150000 100000 67108864 21 0::/" "$(paste -sd ' ' <<<"$out")"
  answers 1 ember run --rm --memory 64M "$SMALL" sh -c 'echo max >/sys/fs/cgroup/memory.max'; has "Read-only" "$out"
}

test_kill_takes_everything() {
  "$HERE/../emberjar" run --name a "$SMALL" sh -c 'trap "" TERM; sleep 4322 & sleep 4322 & wait; sleep 4322' &
  soon pgrep -xf 'sleep 4322'
  answers 0 ember stats; has "a  " "$out"
  answers 0 ember kill a; soon not pgrep -xf 'sleep 4322'; wait
  answers 125 ember kill a; has "isn't running" "$out"
  same "" "$(ls -d "$EMBERJAR_GROUP"/*/ 2>/dev/null)"
}

test_after_a_crash() {
  "$HERE/../emberjar" run --name a "$SMALL" sleep 4323 & soon pgrep -xf 'sleep 4323'
  kill -9 $!; soon not pgrep -xf 'sleep 4323'
  [ -d "$EMBERJAR_GROUP/a" ]                                # nobody was left to remove it
  answers 0 ember rm a; [ ! -d "$EMBERJAR_GROUP/a" ]
}

test_strange_limits() {
  for words in "--memory lots" "--memory 1K" "--cpus 0" "--cpus -1" "--cpus 1e9" "--pids 0" "--pids many"; do
    # shellcheck disable=SC2086
    answers 125 ember run --name a $words "$SMALL" true; has "${words% *}" "$out"
  done
  answers 0 ember boxes; same "" "$out"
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
  same "bin dev etc proc root sys tmp 13" "$(paste -sd ' ' <<<"$out")"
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
  answers 0 ember run --rm "$SMALL" sh -c 'mount -t tmpfs x /tmp; echo hi >/tmp/file'
  same "$before" "$(cat /proc/self/mounts)"
  [ ! -e "$SMALL/tmp/file" ]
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

- [ ] I can make a control group by hand and set a limit
- [ ] I know the difference between a fair share and a hard limit
- [ ] I can say why a group at its memory limit can still be healthy
- [ ] I know which file tells me that a box was ended because of memory
- [ ] All 28 tests pass

> [!CHECK]
> Start a fork bomb in a box with `--pids 50`. Your own shell doesn't notice anything, and `emberjar kill` ends it at once.

Next: [F3.4: A network](/tracks/linux-full-scale/f3-4-network)
