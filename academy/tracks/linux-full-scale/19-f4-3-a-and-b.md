---
title: "F4.3: A and B"
group: "Level 4: Expert (firebrick)"
summary: Keep two slots, give a new image a few boots to prove itself, and fall back to the last good one when it can't.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, boot, ab-update, reliability]
---
## What you'll build

```text
# cd ~/firebrick
# a new image is installed, but it turns out to be broken and never confirms itself
# ./firebrick install ~/disk.img ~/badimg >/dev/null
# ./firebrick boot ~/disk.img /bin/cat /etc/release   # try 1
trying slot b (2 tries left)
booting slot b
a broken update, release 2
# ./firebrick boot ~/disk.img /bin/cat /etc/release   # try 2
trying slot b (1 tries left)
booting slot b
a broken update, release 2
# ./firebrick boot ~/disk.img /bin/cat /etc/release   # try 3
trying slot b (0 tries left)
booting slot b
a broken update, release 2
# echo "--- it has had its chances ---"
--- it has had its chances ---
# ./firebrick boot ~/disk.img /bin/cat /etc/release   # out of tries
slot b used up its tries; falling back to slot a
booting slot a
good system, release 1
```

A bad update ran a few times, never proved itself, and firebrick quietly went back to the system that works. A machine in a cupboard somewhere never went dark.

## What you'll learn

- two slots, **A and B**, so an update never writes over what is running
- **boot counting**: a new slot gets a few tries to prove itself
- **confirm**: how the running system says "I am healthy, keep me"
- **fall back**: returning to the last good slot, for a bad image or one that won't come up at all

## The plan

The danger with a single slot is plain: write a broken image over your only system and the machine is dead, maybe in a place you can't reach. So firebrick keeps two.

- An update is always written to the slot you are **not** running.
- A freshly installed slot is only a **candidate**. It gets three boots to call `confirm`.
- If it confirms, it becomes the **good** slot and firebrick sticks with it.
- If it runs out of tries, or won't come up at all, firebrick falls back to the good slot.

## Step 1: write to the other slot

Installing now chooses the slot you are not running, so the system you depend on is left untouched:

```bash
_install() {
  local img=$1 slot=$2 roothash version good
  roothash=$(manifest_get "$img" roothash); version=$(manifest_get "$img" version)
  good=$(env_get "$STATE/boot-env" good)
  if [ -z "$slot" ]; then
    # the first image is the factory image; after that, always write the slot we are not running.
    if [ "$good" = none ]; then slot=a; else slot=$(other "$good"); fi
  fi
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none
  dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none
  printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
  sync
  if [ "$good" = none ]; then
    printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
    echo "installed version $version into slot $slot (the factory image)"
  else
    printf 'slot %s\ntries 3\nconfirmed no\ngood %s\n' "$slot" "$good" | write_env
    echo "installed version $version into slot $slot, to try at the next boot"
  fi
}
```

## Step 2: count the tries, and confirm

The boot-env gains two fields: `good`, the slot to fall back to, and `confirmed`. A candidate spends one try each boot, written down *before* the handoff so that a slot which crashes on boot still counts down:

```bash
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

The running system calls `confirm` once it is healthy. Only then does the candidate become good:

```bash
_confirm() {
  local slot; slot=$(env_get "$STATE/boot-env" slot)
  printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
  echo "slot $slot confirmed good"
}
```

```text
# cd ~/firebrick
# ./firebrick install ~/disk.img ~/image >/dev/null   # pretend this is a fresh good v1 going to slot b
# ./firebrick boot ~/disk.img /bin/true                # it comes up on trial
trying slot b (2 tries left)
booting slot b
# ./firebrick confirm ~/disk.img                       # the system is healthy
slot b confirmed good
# ./firebrick boot ~/disk.img /bin/true                # now it is good, and does not count
booting slot b
```

## Break it: a candidate that will not boot

A bad update that boots-but-stays-sick is caught by running out of tries. But a candidate that won't even come up should fall back **at once**, not after three dead boots. We corrupt the candidate slot and boot:

```text
# cd ~/firebrick
# a fresh disk: good v1 in slot a, confirmed; then a candidate update into slot b
# ./firebrick init ~/disk.img 700 >/dev/null
# ./firebrick install ~/disk.img ~/image >/dev/null; ./firebrick confirm ~/disk.img >/dev/null
# ./firebrick install ~/disk.img ~/badimg >/dev/null
# wreck the candidate slot (b, partition 4) on disk, then boot
# lp=$(losetup -f --show -P ~/disk.img)
# printf 'X' | dd of="${lp}p4" bs=1 seek=1100 count=1 conv=notrunc status=none
# losetup -d "$lp"
# ./firebrick boot ~/disk.img /bin/cat /etc/release 2>&1
trying slot b (2 tries left)
slot b did not pass its check; falling back to slot a
booting slot a
good system, release 1
```

The slot that would not pass its check was abandoned on the spot, and the good system came up instead. A broken update, however it is broken, cannot take the machine down.

## Practice

**1.** Why spend a try *before* handing off to the candidate, and not after it has booted?

:::answer
Because a bad candidate might crash, hang, or cut the power before it ever gets to report back. If the try were only counted on a clean boot, such a candidate would be retried for ever. Writing the count down first means every attempt costs a try, even one that never finishes.
:::

**2.** `confirm` is called by the running system, not by firebrick at boot. Why can't firebrick just mark a slot good as soon as it boots?

:::answer
Booting only proves the image mounts and starts. It says nothing about whether the system is actually healthy: can it reach the network, do its services come up, is the database intact? Only the running system knows that, so only it can say "keep me". A slot that boots but is useless must still be able to fall back.
:::

**3.** Both slots are good, holding versions 4 and 5, and 5 is running and confirmed. Where does the next update go, and what happens to version 4?

:::answer
It goes to the slot holding version 4, overwriting it, because that is the slot you are not running. Version 4 is the fallback right up until the new candidate is written; for the brief moment of the install the only guaranteed-good system is the running version 5, which is why the install never touches the running slot.
:::

## The files

The boot logic grows to handle two slots, counting and fallback.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 3: two slots, boot counting, and a fall back to the last good one.
set -euo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
# shellcheck source=lib/image.sh
. "$HERE/lib/image.sh"
# shellcheck source=lib/disk.sh
. "$HERE/lib/disk.sh"
# shellcheck source=lib/boot.sh
. "$HERE/lib/boot.sh"

usage() {
  cat >&2 <<'EOF'
firebrick build SRC OUT [VERSION]   make a verified image from a directory
firebrick show IMAGE                 print an image's manifest
firebrick init DISK [SIZE_MB]        lay out an empty disk: a state area and two slots
firebrick install DISK IMAGE [SLOT]  write an image into the inactive slot, to try next boot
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
  init)    init_disk "$@";;
  install) install_image "$@";;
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
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none
  dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none
  printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
  sync
  if [ "$good" = none ]; then
    printf 'slot %s\ntries 0\nconfirmed yes\ngood %s\n' "$slot" "$slot" | write_env
    echo "installed version $version into slot $slot (the factory image)"
  else
    printf 'slot %s\ntries 3\nconfirmed no\ngood %s\n' "$slot" "$good" | write_env
    echo "installed version $version into slot $slot, to try at the next boot"
  fi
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
write_env() {
  cat > "$STATE/.boot-env.new"
  sync
  mv -f "$STATE/.boot-env.new" "$STATE/boot-env"
  sync
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # the ok helper eval's its test string later
# tests for firebrick stage 3: two slots, boot counting, and fall back to the last good slot.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
trap 'veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

mkimg() { # mkimg DIR VERSION TEXT
  local d=$1; mkdir -p "$d/bin" "$d/etc"
  cp "$(command -v busybox)" "$d/bin/busybox"; for a in sh cat echo true false; do ln -sf busybox "$d/bin/$a"; done
  echo "$3" > "$d/etc/release"
  $FB build "$d" "${d}.img" "$2" >/dev/null
}
release() { $FB boot "$work/disk.img" /bin/cat /etc/release 2>/dev/null | tail -1; }

mkimg "$work/v7" 7 "release 7"
mkimg "$work/v8" 8 "release 8"
$FB init "$work/disk.img" 700 >/dev/null

# the factory image boots and is good at once
$FB install "$work/disk.img" "$work/v7.img" >/dev/null
ok "factory image is slot a"        '[ "$(release)" = "release 7" ]'
ok "a confirmed slot does not count" '[[ "$($FB boot "$work/disk.img" /bin/true)" != *"tries left"* ]]'

# install v8: it goes to the OTHER slot and is only a candidate
out=$($FB install "$work/disk.img" "$work/v8.img")
ok "a new image goes to slot b"      '[[ $out == *"into slot b"* ]]'
ok "the candidate boots on trial"    '[[ "$($FB boot "$work/disk.img" /bin/true)" == *"trying slot b"* ]]'
ok "and runs v8"                     '[ "$(release)" = "release 8" ]'

# confirm it: now b is the good slot and sticks
$FB confirm "$work/disk.img" >/dev/null
ok "a confirmed candidate sticks"    '[ "$(release)" = "release 8" ]'
ok "and stops counting"              '[[ "$($FB boot "$work/disk.img" /bin/true)" != *"trying"* ]]'

# --- a bad update that boots but never gets healthy: it must be given up on ---
mkimg "$work/v9" 9 "release 9"
$FB install "$work/disk.img" "$work/v9.img" >/dev/null   # goes to slot a, good is b
# boot it three times without ever confirming (it is "unhealthy")
r1=$(release); r2=$(release); r3=$(release)
ok "a bad update runs while it has tries" '[ "$r1" = "release 9" ]'
r4=$(release)   # the fourth boot is out of tries
ok "out of tries, it falls back to good b" '[ "$r4" = "release 8" ]'
ok "and stays on b afterwards"             '[ "$(release)" = "release 8" ]'

# --- a corrupt update that will not even come up: fall back at once ---
mkimg "$work/v10" 10 "release 10"
$FB install "$work/disk.img" "$work/v10.img" >/dev/null  # slot a again
lp=$(losetup -f --show -P "$work/disk.img")
printf 'X' | dd of="${lp}p2" bs=1 seek=1100 count=1 conv=notrunc 2>/dev/null   # wreck slot a
losetup -d "$lp"
out=$($FB boot "$work/disk.img" /bin/cat /etc/release 2>&1)
ok "a corrupt update falls back immediately" '[[ $out == *"falling back to slot b"* ]]'
ok "and the good system still runs"          '[ "$(release)" = "release 8" ]'
veritysetup close fb-boot 2>/dev/null || true

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

## Self-check

- [ ] I can explain why an update never writes the running slot
- [ ] I can trace a candidate from install, through its tries, to confirmed or fallen-back
- [ ] I know why a try is spent before the handoff
- [ ] I know why only the running system can confirm a slot
- [ ] A broken update, whether it boots sick or not at all, always falls back to the good slot

> [!CHECK]
> Install a bad image, boot it three times without confirming, and the fourth boot returns to the good slot; a corrupt candidate falls back on the first boot.

Next: [F4.4: Signed updates](/tracks/linux-full-scale/f4-4-signed-updates)
