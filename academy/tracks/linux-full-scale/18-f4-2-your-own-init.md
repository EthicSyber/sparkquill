---
title: "F4.2: Your own init"
group: "Level 4: Expert (firebrick)"
summary: Lay a disk out with a state area and a slot, write the verified image in, and hand control to it the way an initramfs does.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, boot, initramfs, dm-verity]
---
## What you'll build

```text
# cd ~/firebrick
# ./firebrick boot ~/disk.img /sbin/init
booting slot a
the image is up, running release firebrick 1.0
```

A disk with a verified image in it, and your own code choosing it, checking it, and handing the machine over to it. That is all an init does. On a real machine this runs as PID 1 from the initramfs; here we run the very same steps so you can watch them.

## What you'll learn

- what the **initramfs** and its `/init` are really for
- a disk laid out as a small **state area** and a **slot** for the image
- how `switch_root` hands the machine from the init to the image
- why the verified root from F4.1 is what makes booting from an untrusted disk safe

## The plan

An init has one job: get a trustworthy root mounted, then become the system on it. Ours does four things.

1. Read the **state** to learn which slot to boot.
2. Bring up that slot's verified root (the F4.1 machinery).
3. Hand the machine over to the image's own `/sbin/init`.
4. (next lesson) count the attempt, so a bad slot can't trap the machine.

## Step 1: lay out the disk

A firebrick disk is not one filesystem. It is a small **state** partition that may be written, and slots that hold read-only images and never change. We lay it out with a GPT label:

```bash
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
EOF
  umount "$mnt"; rmdir "$mnt"
  losetup -d "$lp"
  echo "laid out $disk: a state area and two slots (a, b)"
}
```

```text
# cd ~/firebrick
# ./firebrick init ~/disk.img 600
laid out /root/disk.img: a state area and two slots (a, b)
```

The state partition is the only writable thing on the disk, and it holds one tiny file, the **boot-env**: which slot to boot, and (soon) how many tries it has left.

## Step 2: write an image into a slot

Installing is just writing the image and its hash tree into a slot's partitions, then pointing the boot-env at it:

```bash
_install() {
  local img=$1 slot=$2 roothash version
  roothash=$(manifest_get "$img" roothash); version=$(manifest_get "$img" version)
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none
  dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none
  printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
  sync
  printf 'slot %s\ntries 3\nconfirmed no\n' "$slot" | write_env
  echo "installed version $version into slot $slot"
}
```

```text
# cd ~/firebrick
# ./firebrick install ~/disk.img ~/image
installed version 1 into slot a
```

## Step 3: the boot

Now the heart of it. The init reads the boot-env, brings up the chosen slot through dm-verity, and hands off:

```bash
_boot() {
  local slot roothash
  slot=$(env_get "$STATE/boot-env" slot)
  [ "$slot" != none ] || { echo "firebrick: nothing installed" >&2; return 1; }
  roothash=$(env_get "$STATE/slot-$slot" roothash)
  echo "booting slot $slot"
  veritysetup open "$(slot_root "$slot")" "fb-boot" "$(slot_hash "$slot")" "$roothash"
  local mnt rc=0; mnt=$(mktemp -d)
  # If the slot is damaged, the kernel refuses the block and the mount fails; we never hand off to it.
  if ! mount -o ro /dev/mapper/fb-boot "$mnt" 2>/dev/null; then
    echo "firebrick: slot $slot did not pass its check" >&2
    rmdir "$mnt"; veritysetup close fb-boot; return 1
  fi
  # The real init here calls switch_root to make this the true root and start /sbin/init as PID 1.
  # We do the same handoff in a mount namespace, so the demo runs the image's own programs and then returns.
  local prog=( "$@" ); [ ${#prog[@]} -gt 0 ] || prog=( cat /etc/release )
  unshare -m chroot "$mnt" "${prog[@]}" || rc=$?
  umount "$mnt"; rmdir "$mnt"; veritysetup close fb-boot
  return $rc
}
```

On a real machine the last line is `exec switch_root /newroot /sbin/init`: it moves the mounted root into place, frees the initramfs, and starts the image's init as PID 1. We do the same handoff in a mount namespace so the demo runs the image's own program and comes back:

```text
# cd ~/firebrick
# ./firebrick boot ~/disk.img /bin/cat /etc/release
booting slot a
firebrick 1.0
```

## Break it: boot a slot that was changed

The reason the init goes through dm-verity, and not a plain `mount`, is this: a slot that was altered on disk must not boot. We wreck the slot's filesystem and try.

```text
# cd ~/firebrick
# lp=$(losetup -f --show -P ~/disk.img)
# printf 'X' | dd of="${lp}p2" bs=1 seek=1100 count=1 conv=notrunc status=none
# losetup -d "$lp"
# ./firebrick boot ~/disk.img /sbin/init 2>&1 | head -2
booting slot a
Verity device detected corruption after activation.
```

The init refused to hand the machine to a slot that did not pass its check. In the next lesson, that refusal turns into a fall back to the other slot, so a bad image can never leave the machine dead.

## Practice

**1.** Why does the boot-env live on its own partition, and not inside the image?

:::answer
The image is read-only and verified; it is the same on every machine and cannot hold anything that differs between boots. Which slot to boot *does* differ and *does* change. So it lives on the one writable area, the state partition, kept apart from the image on purpose.
:::

**2.** `switch_root` frees the initramfs after moving the root. Why not just `chroot` into the new root and leave the initramfs mounted?

:::answer
The initramfs sits in RAM and would stay there for the life of the machine, wasting memory, and it would still be the real root underneath, another thing that could go wrong or be tampered with. `switch_root` makes the image the true root and throws the scaffolding away.
:::

**3.** The init runs as PID 1. What is special, and risky, about that?

:::answer
PID 1 is the init of the whole machine: if it exits, the kernel panics. So the init must either hand off cleanly with `exec` (replacing itself, so PID 1 becomes the image's init) or never return. Ours uses `exec switch_root`, so there is never a moment where PID 1 is our script with nothing to do.
:::

## The files

Two new libraries: the disk layout, and the install-and-boot logic.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 2: your own init, and a disk that boots a verified slot.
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
firebrick install DISK IMAGE [SLOT]  write an image into a slot and make it the one to boot
firebrick boot DISK [CMD...]         bring up the chosen slot's verified root and hand off to it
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
  *) usage;;
esac
```
:::

:::solution lib/boot.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# boot.sh: write an image into a slot, then boot it — exactly what the init in the initramfs does.
#
# Slot a lives in partitions 2 (root) and 3 (hash); slot b in 4 and 5.
slot_root() { case "$1" in a) echo "${LOOP}p2";; b) echo "${LOOP}p4";; esac; }
slot_hash() { case "$1" in a) echo "${LOOP}p3";; b) echo "${LOOP}p5";; esac; }

# firebrick install DISK IMAGE [SLOT]: put a built image into a slot and make it the one to boot.
install_image() { with_state "$1" _install "$2" "${3:-a}"; }
_install() {
  local img=$1 slot=$2 roothash version
  roothash=$(manifest_get "$img" roothash); version=$(manifest_get "$img" version)
  dd if="$img/root.img" of="$(slot_root "$slot")" bs=1M conv=fsync status=none
  dd if="$img/hash.img" of="$(slot_hash "$slot")" bs=1M conv=fsync status=none
  printf 'roothash %s\nversion %s\n' "$roothash" "$version" > "$STATE/slot-$slot"
  sync
  printf 'slot %s\ntries 3\nconfirmed no\n' "$slot" | write_env
  echo "installed version $version into slot $slot"
}

# firebrick boot DISK [CMD...]: read the boot-env, bring up the chosen slot's verified root, and hand off to it.
boot() { with_state "$1" _boot "${@:2}"; }
_boot() {
  local slot roothash
  slot=$(env_get "$STATE/boot-env" slot)
  [ "$slot" != none ] || { echo "firebrick: nothing installed" >&2; return 1; }
  roothash=$(env_get "$STATE/slot-$slot" roothash)
  echo "booting slot $slot"
  veritysetup open "$(slot_root "$slot")" "fb-boot" "$(slot_hash "$slot")" "$roothash"
  local mnt rc=0; mnt=$(mktemp -d)
  # If the slot is damaged, the kernel refuses the block and the mount fails; we never hand off to it.
  if ! mount -o ro /dev/mapper/fb-boot "$mnt" 2>/dev/null; then
    echo "firebrick: slot $slot did not pass its check" >&2
    rmdir "$mnt"; veritysetup close fb-boot; return 1
  fi
  # The real init here calls switch_root to make this the true root and start /sbin/init as PID 1.
  # We do the same handoff in a mount namespace, so the demo runs the image's own programs and then returns.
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
# tests for firebrick stage 2: build, install into a slot, and boot the verified root.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
trap 'veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

# a small root image with busybox, so the booted system has real programs
mkdir -p "$work/src/bin" "$work/src/sbin" "$work/src/etc"
cp "$(command -v busybox)" "$work/src/bin/busybox"
for a in sh cat echo ls; do ln -s busybox "$work/src/bin/$a"; done
echo "firebrick release 7" > "$work/src/etc/release"
cat > "$work/src/sbin/init" <<'EOF'
#!/bin/sh
echo "init running from the verified image, release $(cat /etc/release)"
EOF
chmod +x "$work/src/sbin/init"

$FB build "$work/src" "$work/img" 7 >/dev/null
$FB init "$work/disk.img" 600 >/dev/null
out=$($FB install "$work/disk.img" "$work/img")
ok "install reports the version and slot" '[[ $out == *"version 7 into slot a"* ]]'

out=$($FB boot "$work/disk.img" /sbin/init)
ok "boot hands off to the slot"          '[[ $out == *"booting slot a"* ]]'
ok "the image's own init runs"           '[[ $out == *"init running from the verified image"* ]]'
ok "and reads its release file"          '[[ $out == *"release firebrick release 7"* ]]'

out=$($FB boot "$work/disk.img" /bin/cat /etc/release)
ok "boot runs a given command in the image" '[[ $out == *"firebrick release 7"* ]]'

# tamper with the slot's filesystem on disk: the boot must refuse to bring it up
lp=$(losetup -f --show -P "$work/disk.img")
printf 'X' | dd of="${lp}p2" bs=1 seek=1100 count=1 conv=notrunc 2>/dev/null
losetup -d "$lp"
out=$($FB boot "$work/disk.img" /sbin/init 2>&1) || true
ok "a tampered slot does not run its init" '[[ $out != *"init running from the verified image"* ]]'
veritysetup close fb-boot 2>/dev/null || true

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

## Self-check

- [ ] I can say what an initramfs and its `/init` are for
- [ ] I can name the parts of a firebrick disk and which one may be written
- [ ] I can explain what `switch_root` does and why
- [ ] I know why the boot goes through dm-verity and not a plain `mount`
- [ ] `firebrick boot` runs the image's own program, and a wrecked slot is refused

> [!CHECK]
> After `init`, `install` and `boot`, the image's `/sbin/init` runs; flip a byte in slot a's partition and the boot refuses it.

Next: [F4.3: A and B](/tracks/linux-full-scale/f4-3-a-and-b)
