---
title: "F4.6: For keeps"
group: "Level 4: Expert (firebrick)"
summary: Flip the boot slot atomically, pull the power at every point from a seed, and prove the machine always comes back on a good, verified slot.
decks: [sysrecon-linux]
labs: [linux-hardening, linux-incident-triage]
tags: [linux, bash, power-loss, atomicity, testing]
---
## What you'll build

```text
# cd ~/firebrick
# bash tests/storm.sh 1 10
storm seed 1: 10 cuts, always booted a good slot, confirmed never lost (last good 100)
```

Ten times the power was cut in the middle of an update, at a different point each time, chosen from a seed. Every single time the machine came back on a good, verified slot, and never once lost a version it had confirmed. Run it with a bigger number overnight and the answer doesn't change.

## What you'll learn

- the **atomic flip**: changing the boot slot with a write that a power cut can't tear
- why the slot is written in full *before* the boot-env ever points at it
- modelling a **power cut from a seed**, so a failure can be replayed exactly
- checking a whole **history** of crashes against one invariant

## The plan

A power cut can land on any instruction. The danger is a write that is half-done: a boot-env that says "boot slot b" when slot b is only half written. firebrick rules that out with two habits.

- **Write, then flip.** The new slot is written and flushed completely before the boot-env is changed to point at it.
- **Flip atomically.** The boot-env is never edited in place. A new one is written to a temp file, flushed, and `rename`d over the old one. `rename` on one filesystem is atomic: after a cut you have the whole old file or the whole new one, never a mix.

Then we don't just argue it is safe, we attack it: a storm cuts the power at each point, from a seed, hundreds of times, and checks that it held.

## Step 1: the atomic flip

The boot-env is the one thing that changes at every update, and the one thing that must never be caught half-written. Here is the whole of how it is replaced:

```bash
write_env() {
  cat > "$STATE/.boot-env.new"
  sync
  cut mid-flip            # the new boot-env is on disk, but not yet in its place: a crash here keeps the old one
  mv -f "$STATE/.boot-env.new" "$STATE/boot-env"
  sync
}
```

`rename` is the hinge. The kernel guarantees it happens all at once, so a reader (the next boot) sees either the old boot-env or the new one. There is no in-between for a power cut to freeze.

## Step 2: write the slot first, then flip

The install writes the slot in full, flushes it, and only then flips the boot-env. The `cut` calls mark the points a power cut could land, for the storm to aim at:

```bash
# Writing the slot and then flipping the boot-env. A power cut can land at any of these points;
# the slot is only ever flipped to after it is fully written and flushed, so a half-written slot
# is never the one we boot.
if [ "${FB_CUT:-}" = during-root ]; then
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=4096 count=$(( $(stat -c%s "$img/root.img") / 8192 )) conv=notrunc status=none
  cut during-root
fi
dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none; cut after-root
dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none; cut after-hash
printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
sync; cut before-flip
if [ "$good" = none ]; then
  printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
  echo "installed version $version into slot $slot (the factory image)"
else
  printf 'slot %s\ntries 3\nconfirmed no\ngood %s\n' "$slot" "$good" | write_env
  echo "installed version $version into slot $slot, to try at the next boot"
fi
cut after-flip
```

A cut at `during-root`, `after-root`, `after-hash`, `before-flip` or `mid-flip` all happen **before** the boot-env moves, so the next boot still uses the old, good slot. Only `after-flip` leaves the new slot live, and by then it is fully written, so it boots (on trial) or, if the power cut damaged it, falls back exactly as in F4.3.

Here is the cut itself, a stand-in for the power going out:

```bash
cut() { [ "${FB_CUT:-}" = "$1" ] && { echo "** power lost at: $1 **" >&2; exit 137; }; return 0; }
```

## Step 3: the storm

The storm does, from a seed, what a bad month in the field would do. Each round it installs a new version with the power cut at a seeded point, then boots and checks the invariant: the machine came up, on a good slot, never below a version it had confirmed.

```bash
for r in $(seq 1 "$ROUNDS"); do
  ver=$((ver+1)); mkver "$ver"
  cp=${cuts[$((RANDOM % ${#cuts[@]}))]}
  # attempt to install the new version, with the power maybe cut partway through
  if [ "$cp" = none ]; then FB_CUT='' $FB install "$work/disk.img" "$work/img" >/dev/null 2>&1
  else FB_CUT="$cp" $FB install "$work/disk.img" "$work/img" >/dev/null 2>&1; fi

  # the power comes back: a reboot clears any mapping a cut left behind on this disk
  for old in $(losetup -j "$work/disk.img" | sed 's/:.*//'); do umount "${old}p1" 2>/dev/null; losetup -d "$old" 2>/dev/null; done

  # boot, and check we are on a good, verified slot
  run=$(running)
  if [ -z "$run" ]; then echo "seed $SEED round $r (cut $cp): NO BOOT"; fail=1; break; fi
  # invariant: never below a version we had confirmed
  if [ "$run" -lt "$confirmed" ]; then
    echo "seed $SEED round $r (cut $cp): booted $run, below confirmed $confirmed"; fail=1; break; fi

  # sometimes the operator confirms a candidate that came up (seeded)
  if [ "$run" -gt "$confirmed" ] && [ $((RANDOM % 2)) -eq 0 ]; then
    $FB confirm "$work/disk.img" >/dev/null; confirmed=$run
  fi
done
```

The invariant is the whole point: not "it usually works", but a property that must hold after *every* cut, checked by the machine, round after round. That is what turns "I hope it survives a power cut" into "I ran ten thousand power cuts from seed 1 and here is the one that failed", or, better, "none did".

## Break it: a cut while the boot-env is being replaced

The most dangerous instant is the flip itself. We cut the power at `mid-flip`: the new boot-env is written and flushed, but not yet renamed into place. The old one must still be there, whole.

```text
# cd ~/firebrick
# rm -rf ~/sys ~/image ~/v2 ~/img2 ~/disk.img; mkdir -p ~/sys/bin ~/sys/etc ~/v2/bin ~/v2/etc
# for d in sys v2; do cp "$(command -v busybox)" ~/$d/bin/busybox; for a in sh cat echo; do ln -sf busybox ~/$d/bin/$a; done; done
# echo "release 1" > ~/sys/etc/release; echo "release 2" > ~/v2/etc/release
# ./firebrick build ~/sys ~/image 1 >/dev/null; ./firebrick build ~/v2 ~/img2 2 >/dev/null
# ./firebrick init ~/disk.img 600 >/dev/null
# ./firebrick install ~/disk.img ~/image >/dev/null; ./firebrick confirm ~/disk.img >/dev/null
# echo "running before the cut: $(./firebrick boot ~/disk.img /bin/cat /etc/release 2>/dev/null | tail -1)"
running before the cut: release 1
# FB_CUT=mid-flip ./firebrick install ~/disk.img ~/img2 2>&1 | grep -i 'power lost'
** power lost at: mid-flip **
# echo "running after the cut:  $(./firebrick boot ~/disk.img /bin/cat /etc/release 2>/dev/null | tail -1)"
running after the cut:  release 1
```

The power died with a new boot-env sitting in a temp file, un-renamed. On the next boot the old boot-env was still whole, and the machine came up on the system it trusted. Had we edited the boot-env in place, that read could have found half of each, and no slot at all.

## Practice

**1.** Why is `rename` the right tool, rather than opening the boot-env and writing the new text over it?

:::answer
Writing in place changes the file while readers might see it, and a power cut can freeze it half-written: some new bytes, some old, maybe a torn line. `rename` swaps a fully-written new file in as one indivisible step. The old file is complete until the instant it becomes the new one; there is no moment of a half-file on disk.
:::

**2.** Why write the whole slot and flush it *before* flipping the boot-env, and not after?

:::answer
Because the boot-env is the promise "this slot is ready to boot". If it were flipped first, a cut could leave the boot-env pointing at a slot that is only half written, and the next boot would try it. Writing and flushing the slot first means the promise is only made once it is true.
:::

**3.** The storm takes a seed. Why does that matter more than just running it a lot?

:::answer
A crash that only happens sometimes is almost impossible to fix if you can't reproduce it. The seed makes the whole storm deterministic: the same seed cuts the power at the same points in the same order. So a failure found on seed 4823 can be replayed exactly, over and over, until it is understood and fixed.
:::

## The files

The power-cut hook and the storm join the project.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 6: it survives power cuts, proven by a storm of them from a seed.
set -euo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
# shellcheck source=lib/image.sh
. "$HERE/lib/image.sh"
# shellcheck source=lib/disk.sh
. "$HERE/lib/disk.sh"
# shellcheck source=lib/boot.sh
. "$HERE/lib/boot.sh"
# shellcheck source=lib/update.sh
. "$HERE/lib/update.sh"

usage() {
  cat >&2 <<'EOF'
firebrick build SRC OUT [VERSION]   make a verified image from a directory
firebrick sign IMAGE KEY             sign an image's manifest (the publisher)
firebrick init DISK [SIZE_MB]        lay out an empty disk: a state area and two slots
firebrick trust DISK PUBKEY          store the public key this disk checks updates against
firebrick install DISK IMAGE [SLOT]  write an image into the inactive slot, to try next boot
firebrick update DISK SRC            take a signed update from a URL or directory, if it checks out
firebrick boot DISK [CMD...]         bring up a slot by the rules, and hand off to it
firebrick confirm DISK               mark the running slot good, so firebrick keeps booting it
EOF
  exit 2
}

[ $# -ge 1 ] || usage
cmd=$1; shift
case "$cmd" in
  build)   build_image "$@";;
  show)    show_image "$@";;
  sign)    sign_image "$@";;
  init)    init_disk "$@";;
  trust)   trust_key "$@";;
  install) install_image "$@";;
  update)  update "$@";;
  boot)    boot "$@";;
  confirm) confirm "$@";;
  *) usage;;
esac
```
:::

:::solution lib/boot.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# boot.sh: A and B slots, with boot counting and a fall back to the last good slot.
#
# Slot a lives in partitions 2 (root) and 3 (hash); slot b in 4 and 5.
# boot-env holds four things:
#   slot       the slot to try next
#   tries      how many boots a new slot gets to prove itself before we give up on it
#   confirmed  yes once the running system has called `firebrick confirm`
#   good       the last slot that confirmed, to fall back to
slot_root() { case "$1" in a) echo "${LOOP}p2";; b) echo "${LOOP}p4";; esac; }
slot_hash() { case "$1" in a) echo "${LOOP}p3";; b) echo "${LOOP}p5";; esac; }
other()     { case "$1" in a) echo b;; b) echo a;; esac; }

# firebrick install DISK IMAGE [SLOT]: put an image into the inactive slot and let it try to boot.
install_image() { with_state "$1" _install "$2" "${3:-}"; }
_install() {
  local img=$1 slot=$2 roothash version good
  roothash=$(manifest_get "$img" roothash); version=$(manifest_get "$img" version)
  good=$(env_get "$STATE/boot-env" good)
  if [ -z "$slot" ]; then
    # the first image is the factory image; after that, always write the slot we are not running.
    if [ "$good" = none ]; then slot=a; else slot=$(other "$good"); fi
  fi
  # Writing the slot and then flipping the boot-env. A power cut can land at any of these points;
  # the slot is only ever flipped to after it is fully written and flushed, so a half-written slot
  # is never the one we boot.
  if [ "${FB_CUT:-}" = during-root ]; then
    dd if="$img/root.img" of="$(slot_root "$slot")" bs=4096 count=$(( $(stat -c%s "$img/root.img") / 8192 )) conv=notrunc status=none
    cut during-root
  fi
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none; cut after-root
  dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none; cut after-hash
  printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
  sync; cut before-flip
  if [ "$good" = none ]; then
    printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
    echo "installed version $version into slot $slot (the factory image)"
  else
    printf 'slot %s\ntries 3\nconfirmed no\ngood %s\n' "$slot" "$good" | write_env
    echo "installed version $version into slot $slot, to try at the next boot"
  fi
  cut after-flip
}

# firebrick confirm DISK: the running system calls this once it is healthy, so the slot becomes the good one.
confirm() { with_state "$1" _confirm; }
_confirm() {
  local slot; slot=$(env_get "$STATE/boot-env" slot)
  printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
  echo "slot $slot confirmed good"
}

# bring up a slot's verified root at $1 (a mountpoint), or fail
bring_up() {
  local mnt=$1 slot=$2 roothash; roothash=$(env_get "$STATE/slot-$slot" roothash)
  veritysetup open "$(slot_root "$slot")" "fb-boot" "$(slot_hash "$slot")" "$roothash" 2>/dev/null || return 1
  mount -o ro /dev/mapper/fb-boot "$mnt" 2>/dev/null || { veritysetup close fb-boot; return 1; }
}

# firebrick boot DISK [CMD...]: choose a slot by the rules above, bring it up, and hand off to it.
boot() { with_state "$1" _boot "${@:2}"; }
_boot() {
  local slot tries confirmed good target
  slot=$(env_get "$STATE/boot-env" slot); tries=$(env_get "$STATE/boot-env" tries)
  confirmed=$(env_get "$STATE/boot-env" confirmed); good=$(env_get "$STATE/boot-env" good)
  [ "$slot" != none ] || { echo "firebrick: nothing installed" >&2; return 1; }

  if [ "$confirmed" = yes ]; then
    target=$slot
  elif [ "$tries" -gt 0 ]; then
    # a new slot on trial: spend one try now, before we hand off, so a crash loop counts down.
    target=$slot; printf 'slot %s\ntries %s\nconfirmed no\ngood %s\n' "$slot" "$((tries-1))" "$good" | write_env
    echo "trying slot $slot ($((tries-1)) tries left)"
  else
    # out of tries without a confirm: give up on it and go back to the good slot.
    target=$good; printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$good" "$good" | write_env
    echo "slot $slot used up its tries; falling back to slot $good"
  fi

  local mnt rc=0; mnt=$(mktemp -d)
  if ! bring_up "$mnt" "$target"; then
    rmdir "$mnt"
    # the slot would not come up. Fall back to the good slot if there is another one.
    if [ "$target" != "$good" ] && [ "$good" != none ]; then
      echo "slot $target did not pass its check; falling back to slot $good" >&2
      printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$good" "$good" | write_env
      mnt=$(mktemp -d)
      bring_up "$mnt" "$good" || { rmdir "$mnt"; echo "firebrick: no good slot to boot" >&2; return 1; }
      target=$good
    else
      echo "firebrick: slot $target did not pass its check" >&2; return 1
    fi
  fi
  echo "booting slot $target"
  local prog=( "$@" ); [ ${#prog[@]} -gt 0 ] || prog=( cat /etc/release )
  unshare -m chroot "$mnt" "${prog[@]}" || rc=$?
  umount "$mnt"; rmdir "$mnt"; veritysetup close fb-boot
  return $rc
}
```
:::

:::solution lib/disk.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# disk.sh: a disk with a small state area and one slot for a verified root, and the boot that hands off to it.
#
# Layout (GPT):
#   p1  state  a tiny ext4 that holds boot-env (which slot, how many tries are left, is it confirmed)
#   p2  root   the read-only image of the slot
#   p3  hash   the slot's verity tree
#
# The state partition is the only thing that changes while the system runs, and every change to it
# is made by writing a new file and renaming it over the old one, so a power cut can never leave it half-written.

disk_loop() {           # echo the loop device for a disk image, setting it up with partition scanning
  losetup -j "$1" | sed -n 's/^\([^:]*\):.*/\1/p' | head -1 || true
}

# firebrick init DISK [SIZE_MB]: lay the disk out empty.
init_disk() {
  local disk=$1 mb=${2:-512}
  rm -f "$disk"; truncate -s "${mb}M" "$disk"
  sfdisk -q "$disk" >/dev/null <<'EOF'
label: gpt
,16M,L
,200M,L
,32M,L
,200M,L
,32M,L
EOF
  local lp; lp=$(losetup -f --show -P "$disk")
  mkfs.ext4 -q -L fb-state "${lp}p1"
  local mnt; mnt=$(mktemp -d)
  mount "${lp}p1" "$mnt"
  cat > "$mnt/boot-env" <<'EOF'
slot none
tries 0
confirmed no
good none
EOF
  umount "$mnt"; rmdir "$mnt"
  losetup -d "$lp"
  echo "laid out $disk: a state area and two slots (a, b)"
}

env_get() { sed -n "s/^$2 //p" "$1"; }

# run a function with the state partition mounted read-write at $STATE; writes are made durable.
with_state() {          # with_state DISK FUNC ARGS...
  local disk=$1; shift
  local lp; lp=$(losetup -f --show -P "$disk")
  STATE=$(mktemp -d)
  mount "${lp}p1" "$STATE"
  LOOP=$lp
  local rc=0
  "$@" || rc=$?
  sync; umount "$STATE"; rmdir "$STATE"; losetup -d "$lp"
  return $rc
}

# atomically replace the boot-env with the lines on stdin: write a temp file, flush it, rename it over.
# A power cut, for the storm test: if FB_CUT names this point, stop here as if the power went out.
cut() { [ "${FB_CUT:-}" = "$1" ] && { echo "** power lost at: $1 **" >&2; exit 137; }; return 0; }

write_env() {
  cat > "$STATE/.boot-env.new"
  sync
  cut mid-flip            # the new boot-env is on disk, but not yet in its place: a crash here keeps the old one
  mv -f "$STATE/.boot-env.new" "$STATE/boot-env"
  sync
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # ok's test string is eval'd later; out is used there
# tests for firebrick stage 6: power cuts at every point, and the storm.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
trap 'veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

openssl genpkey -algorithm ed25519 -out "$work/priv.pem" 2>/dev/null
openssl pkey -in "$work/priv.pem" -pubout -out "$work/pub.pem" 2>/dev/null
mkimg() { local d="$work/$1"; mkdir -p "$d/bin" "$d/etc"
  cp "$(command -v busybox)" "$d/bin/busybox"; for a in sh cat echo; do ln -sf busybox "$d/bin/$a"; done
  echo "$3" > "$d/etc/release"; $FB build "$d" "$d.img" "$2" >/dev/null; $FB sign "$d.img" "$work/priv.pem" >/dev/null; }
release() { $FB boot "$work/disk.img" /bin/cat /etc/release 2>/dev/null | tail -1; }

mkimg base 1 "release 1"; mkimg two 2 "release 2"
$FB init "$work/disk.img" 900 >/dev/null
$FB trust "$work/disk.img" "$work/pub.pem" >/dev/null
$FB install "$work/disk.img" "$work/base.img" >/dev/null
$FB confirm "$work/disk.img" >/dev/null

# a power cut at each point of an update, then a boot. The good slot (release 1) must always come back,
# except after-flip, where the fully-written candidate (release 2) is allowed to come up on trial.
for cp in during-root after-root after-hash before-flip mid-flip; do
  FB_CUT="$cp" $FB update "$work/disk.img" "$work/two.img" >/dev/null 2>&1 || true
  ok "a cut at $cp still boots the good slot" '[ "$(release)" = "release 1" ]'
done
FB_CUT=after-flip $FB update "$work/disk.img" "$work/two.img" >/dev/null 2>&1 || true
ok "a cut after the flip brings up the new slot" '[ "$(release)" = "release 2" ]'

# the storm, from two seeds (reproducible)
out=$(bash tests/storm.sh 1 10 2>&1); ok "storm seed 1 holds" '[[ $out == *"confirmed never lost"* ]]'
out=$(bash tests/storm.sh 7 10 2>&1); ok "storm seed 7 holds" '[[ $out == *"confirmed never lost"* ]]'

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

:::solution tests/storm.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # ok's test string is eval'd later; out is used there
# storm.sh [SEED] [ROUNDS]: pull the power on firebrick over and over, from a seed, and check that
# after every cut it still boots a good, verified slot and never loses a version it had confirmed.
#
# The same seed gives the same storm, so a failure can be replayed exactly.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
SEED=${1:-1}; ROUNDS=${2:-40}

work=$(mktemp -d)
trap 'veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

openssl genpkey -algorithm ed25519 -out "$work/priv.pem" 2>/dev/null
openssl pkey -in "$work/priv.pem" -pubout -out "$work/pub.pem" 2>/dev/null
mkdir -p "$work/src/bin" "$work/src/etc"
cp "$(command -v busybox)" "$work/src/bin/busybox"; for a in sh cat echo; do ln -sf busybox "$work/src/bin/$a"; done

mkver() { echo "release $1" > "$work/src/etc/release"; $FB build "$work/src" "$work/img" "$1" >/dev/null; $FB sign "$work/img" "$work/priv.pem" >/dev/null; }
running() { $FB boot "$work/disk.img" /bin/cat /etc/release 2>/dev/null | sed -n 's/^release //p' | tail -1; }

# factory image, version 100, confirmed good
mkver 100
$FB init "$work/disk.img" 900 >/dev/null
$FB trust "$work/disk.img" "$work/pub.pem" >/dev/null
$FB install "$work/disk.img" "$work/img" >/dev/null
$FB confirm "$work/disk.img" >/dev/null
confirmed=100; ver=100

cuts=(during-root after-root after-hash before-flip mid-flip after-flip none)
RANDOM=$SEED
fail=0
for r in $(seq 1 "$ROUNDS"); do
  ver=$((ver+1)); mkver "$ver"
  cp=${cuts[$((RANDOM % ${#cuts[@]}))]}
  # attempt to install the new version, with the power maybe cut partway through
  if [ "$cp" = none ]; then FB_CUT='' $FB install "$work/disk.img" "$work/img" >/dev/null 2>&1
  else FB_CUT="$cp" $FB install "$work/disk.img" "$work/img" >/dev/null 2>&1; fi

  # the power comes back: a reboot clears any mapping a cut left behind on this disk
  for old in $(losetup -j "$work/disk.img" | sed 's/:.*//'); do umount "${old}p1" 2>/dev/null; losetup -d "$old" 2>/dev/null; done

  # boot, and check we are on a good, verified slot
  run=$(running)
  if [ -z "$run" ]; then echo "seed $SEED round $r (cut $cp): NO BOOT"; fail=1; break; fi
  # invariant: never below a version we had confirmed
  if [ "$run" -lt "$confirmed" ]; then
    echo "seed $SEED round $r (cut $cp): booted $run, below confirmed $confirmed"; fail=1; break; fi

  # sometimes the operator confirms a candidate that came up (seeded)
  if [ "$run" -gt "$confirmed" ] && [ $((RANDOM % 2)) -eq 0 ]; then
    $FB confirm "$work/disk.img" >/dev/null; confirmed=$run
  fi
done

if [ "$fail" -eq 0 ]; then echo "storm seed $SEED: $ROUNDS cuts, always booted a good slot, confirmed never lost (last good $confirmed)"; fi
[ "$fail" -eq 0 ]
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
      - run: sudo apt-get update && sudo apt-get install -y --no-install-recommends busybox-static erofs-utils cryptsetup-bin
      - run: shellcheck -x firebrick lib/*.sh tests/*.sh
      - run: sudo bash tests/run.sh
```
:::

## Self-check

- [ ] I can explain why `rename` makes the boot-env flip safe against a power cut
- [ ] I can say why the slot is written in full before the boot-env is flipped
- [ ] I can explain what each `cut` point models and why only `after-flip` leaves the new slot live
- [ ] I know why a seed makes the storm worth more than just many runs
- [ ] The storm runs for many cuts and always boots a good slot

> [!CHECK]
> `bash tests/storm.sh 1 10` reports that every cut booted a good slot and no confirmed version was lost; a `mid-flip` cut leaves the machine on its old, good system.

That's level four, and the whole track. You've built **firebrick**: a system that packs itself into a read-only image the kernel checks block by block, boots it from one of two slots with its own init, falls back when an update won't come up, takes new versions only when their signature and version and content all check out, trusts no server on the far end of the wire, and comes back from a power cut at any instant. That is how a phone, a car, a router and a server in a locked room all update themselves and stay alive. You can explain every piece of it, because you wrote every piece of it.
