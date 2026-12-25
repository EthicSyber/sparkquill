---
title: "F4.1: The verified root"
group: "Level 4: Expert (firebrick)"
summary: Pack a system into a read-only image, hand the kernel one hash, and watch it refuse the first byte anyone changes.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, dm-verity, boot, integrity]
---
## What you'll build

```text
# cd ~/firebrick
# ./firebrick build ~/sys ~/image 1
built /root/image  version 1  root hash 073f4fb8dc2bfa06ae3e8cf1986fde5e9f80a92f78b61d490431d45d8f2e95d5
# m=$(./firebrick open ~/image demo)
# cat "$m/etc/release"
firebrick 1.0
```

A whole system, packed into one file the kernel checks block by block. Change a single byte of it and the read fails. By the end of this level, **firebrick** boots an image like this from one of two slots, updates itself over the network from a publisher it can prove, and comes back from a power cut every time.

## What you'll learn

- why a system's root should be **read-only**, and nobody's to write
- the **dm-verity** hash tree, and the one **root hash** that stands for the whole disk
- how a content address turns "trust the disk" into "trust one number"
- why this is the ground every later lesson stands on

> [!PITFALL]
> This level works with the kernel, as root, and makes disks and boots. Use a **virtual machine** you can throw away, not your own computer. Ubuntu 24.04 or newer, with `veritysetup`, `erofs-utils` and `busybox-static` installed.

## The plan

firebrick grows one piece at a time, and each piece answers one question:

| Lesson | The piece | The question it answers |
|---|---|---|
| F4.1 | a read-only root with dm-verity | has anyone changed the disk? |
| F4.2 | your own init, and a slot that boots | how does a machine start this image? |
| F4.3 | two slots, counting, fall back | what if a new image won't boot? |
| F4.4 | signed images, anti-rollback | is this update really from us? |
| F4.5 | updates from a server you don't trust | what if the server lies? |
| F4.6 | power cuts, from a seed | what if the power dies mid-update? |

## Step 1: a root nobody can write

A normal root filesystem can be changed by anything that runs as root, including whatever broke in. A system image takes the other road: the root is **read-only**, built once by you, and not a file on it can change on the machine. Anything that must change (logs, settings) lives on its own small writable area, which we add later.

`erofs` packs a directory into a single read-only file:

```bash
# A read-only image. erofs packs a directory into one file, and nothing in it can change.
mkfs.erofs -q "$out/root.img" "$src" >/dev/null 2>&1 || mkfs.erofs "$out/root.img" "$src" >/dev/null
```

## Step 2: a hash of every block

A read-only image can still be changed on the disk by someone with a screwdriver, or by a bad sector. So we hand the kernel a way to check it.

`veritysetup format` reads the image and builds a **hash tree**: a hash of every 4 KB block, then a hash of those hashes, and so on up to a single **root hash**. Change one byte anywhere and that root hash no longer matches.

```bash
  # The verity tree: a hash of every block, then a hash of those hashes, up to one root hash.
  # Change one byte in root.img and the root hash no longer matches.
  local roothash
  roothash=$(veritysetup format "$out/root.img" "$out/hash.img" | sed -n 's/^Root hash:[[:space:]]*//p')
  cat > "$out/manifest" <<EOF
version $version
roothash $roothash
rootsize $(stat -c%s "$out/root.img")
hashsize $(stat -c%s "$out/hash.img")
EOF
```

That root hash is tiny and it stands for the entire image. From here on, firebrick never trusts "the disk". It trusts one number.

```text
# cd ~/firebrick
# ./firebrick show ~/image
version 1
roothash 073f4fb8dc2bfa06ae3e8cf1986fde5e9f80a92f78b61d490431d45d8f2e95d5
rootsize 2195456
hashsize 28672
```

## Step 3: let the kernel do the checking

`veritysetup open` builds a device that sits on top of the image and its tree. Every read through it is checked against the root hash **as it happens**, in the kernel. A block that doesn't match is not returned; the read gets an I/O error.

```bash
# firebrick open IMAGE NAME: loop-mount the two files, open the verity device, mount it read-only.
open_image() {
  local img=$1 name=$2 roothash
  roothash=$(manifest_get "$img" roothash)
  mkdir -p "$RUN/$name/mnt"
  local ld lh
  ld=$(losetup -f --show "$img/root.img")
  lh=$(losetup -f --show "$img/hash.img")
  echo "$ld" > "$RUN/$name/root.loop"
  echo "$lh" > "$RUN/$name/hash.loop"
  veritysetup open "$ld" "fb-$name" "$lh" "$roothash"
  mount -o ro "/dev/mapper/fb-$name" "$RUN/$name/mnt"
  echo "$RUN/$name/mnt"
}
```

```text
# cd ~/firebrick
# m=$(./firebrick open ~/image demo)
# cat "$m/etc/release"
firebrick 1.0
# echo "and it is read-only:"; touch "$m/nope" 2>&1 | sed 's/.*: //'
and it is read-only:
Read-only file system
# ./firebrick close demo
```

## Break it: change one byte

Here is the whole point. We flip a single byte deep inside the image, then ask the kernel to read it.

```text
# cd ~/firebrick
# sz=$(stat -c%s ~/image/root.img)
# printf 'X' | dd of=~/image/root.img bs=1 seek=$((sz-80)) count=1 conv=notrunc status=none
# ./firebrick open ~/image demo >/dev/null 2>&1 || true
# dd if=/dev/mapper/fb-demo of=/dev/null bs=1M 2>&1 | grep -i error
dd: IO error: Input/output error
# dmesg | grep -i 'verity' | tail -1 | sed 's/^[^]]*] //'
device-mapper: verity: 7:66: data block 535 is corrupted
# ./firebrick close demo 2>/dev/null; true
```

The kernel caught the change and refused the block. A plain `mount` would have handed the altered bytes straight to whatever was reading, and never said a word. That difference is what lets a machine trust an image it booted from an untrusted disk.

## Practice

**1.** The root hash is 32 bytes. Why is it safe to treat that one number as standing for a 200 MB image?

:::answer
It is a SHA-256 hash, taken over a tree of hashes that covers every block. To make a different image with the same root hash, you would have to find a SHA-256 collision. Nobody can. So the number is as good as the whole image, and you only have to keep *it* safe (in F4.4, by signing it) rather than the whole disk.
:::

**2.** Why build the hash tree ahead of time, instead of hashing each block the first time it is read?

:::answer
Because then there would be nothing to check against. The tree, and above all the root hash, are made by someone you trust *before* the image ever reaches the machine. On the machine the kernel only ever *checks*, never decides what the right hash is. The authority lives off the device.
:::

**3.** A read-only root means logs and settings can't be written to it. Where should they go?

:::answer
On a separate, writable area, kept apart from the image on purpose. firebrick's disk (next lesson) has a small state partition for exactly this. Keeping the writable data out of the image is what lets the image be the same, and verifiable, on every machine.
:::

## The files

firebrick starts as a small dispatcher and one library. Make it executable with `chmod +x firebrick lib/*.sh`.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 1: a read-only root the kernel checks block by block.
set -euo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
# shellcheck source=lib/image.sh
. "$HERE/lib/image.sh"

usage() {
  cat >&2 <<'EOF'
firebrick build SRC OUT [VERSION]   make a verified image from a directory
firebrick show IMAGE                 print an image's manifest
firebrick open IMAGE NAME            set up and mount the image read-only at /run/firebrick/NAME
firebrick close NAME                 unmount and tear it down
EOF
  exit 2
}

[ $# -ge 1 ] || usage
cmd=$1; shift
case "$cmd" in
  build) build_image "$@";;
  show)  show_image "$@";;
  open)  open_image "$@";;
  close) close_image "$@";;
  *) usage;;
esac
```
:::

:::solution lib/image.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# image.sh: build a read-only root with a dm-verity tree, and open it so the kernel checks every block.
RUN=/run/firebrick

# firebrick build SRC OUT [VERSION]
# OUT is a directory holding root.img (the read-only filesystem), hash.img (the verity tree)
# and manifest (the root hash, the version, and the size of each part).
build_image() {
  local src=$1 out=$2 version=${3:-1}
  [ -d "$src" ] || { echo "firebrick: $src is not a directory" >&2; return 1; }
  mkdir -p "$out"
  # A read-only image. erofs packs a directory into one file, and nothing in it can change.
  mkfs.erofs -q "$out/root.img" "$src" >/dev/null 2>&1 || mkfs.erofs "$out/root.img" "$src" >/dev/null
  # The verity tree: a hash of every block, then a hash of those hashes, up to one root hash.
  # Change one byte in root.img and the root hash no longer matches.
  local roothash
  roothash=$(veritysetup format "$out/root.img" "$out/hash.img" | sed -n 's/^Root hash:[[:space:]]*//p')
  cat > "$out/manifest" <<EOF
version $version
roothash $roothash
rootsize $(stat -c%s "$out/root.img")
hashsize $(stat -c%s "$out/hash.img")
EOF
  echo "built $out  version $version  root hash $roothash"
}

show_image() {
  local img=$1
  [ -f "$img/manifest" ] || { echo "firebrick: $img has no manifest" >&2; return 1; }
  cat "$img/manifest"
}

manifest_get() { sed -n "s/^$2 //p" "$1/manifest"; }

# firebrick open IMAGE NAME: loop-mount the two files, open the verity device, mount it read-only.
open_image() {
  local img=$1 name=$2 roothash
  roothash=$(manifest_get "$img" roothash)
  mkdir -p "$RUN/$name/mnt"
  local ld lh
  ld=$(losetup -f --show "$img/root.img")
  lh=$(losetup -f --show "$img/hash.img")
  echo "$ld" > "$RUN/$name/root.loop"
  echo "$lh" > "$RUN/$name/hash.loop"
  veritysetup open "$ld" "fb-$name" "$lh" "$roothash"
  mount -o ro "/dev/mapper/fb-$name" "$RUN/$name/mnt"
  echo "$RUN/$name/mnt"
}

close_image() {
  local name=$1
  umount "$RUN/$name/mnt" 2>/dev/null || true
  veritysetup close "fb-$name" 2>/dev/null || true
  [ -f "$RUN/$name/root.loop" ] && losetup -d "$(cat "$RUN/$name/root.loop")" 2>/dev/null || true
  [ -f "$RUN/$name/hash.loop" ] && losetup -d "$(cat "$RUN/$name/hash.loop")" 2>/dev/null || true
  rm -rf "$RUN/${name:?}"
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # the ok helper eval's its test string later
# tests for firebrick stage 1: a verified read-only root.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok()   { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
trap '$FB close t 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

# a little root tree
mkdir -p "$work/src/etc" "$work/src/bin"
echo "firebrick release 7" > "$work/src/etc/release"
echo "hello from the image" > "$work/src/bin/greet"

out=$($FB build "$work/src" "$work/img" 7)
ok "build prints the root hash" '[[ $out == *"root hash "* ]]'
ok "build writes a manifest"    '[ -f "$work/img/manifest" ]'
ok "manifest holds the version" 'grep -q "^version 7" "$work/img/manifest"'

m=$($FB open "$work/img" t)
ok "a verified image mounts"           '[ -d "$m" ]'
ok "its files read back"               '[ "$(cat "$m/etc/release")" = "firebrick release 7" ]'
ok "it is mounted read-only"           '! touch "$m/x" 2>/dev/null'
$FB close t

# tamper: flip a byte in the data, and the kernel must refuse the block
sz=$(stat -c%s "$work/img/root.img")
printf 'X' | dd of="$work/img/root.img" bs=1 seek=$((sz-50)) count=1 conv=notrunc 2>/dev/null
m=$($FB open "$work/img" t 2>/dev/null) || true
read_failed=no
dd if="/dev/mapper/fb-t" of=/dev/null bs=1M 2>/dev/null || read_failed=yes
ok "a tampered block is refused" '[ "$read_failed" = yes ]'
$FB close t 2>/dev/null

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

## Self-check

- [ ] I can say why a system image is read-only
- [ ] I can explain the root hash in one sentence
- [ ] I know the difference between a verified read and a plain `mount`
- [ ] I know where the right hash comes from, and that the machine never decides it
- [ ] `firebrick build` then `firebrick open` reads the image, and a flipped byte is refused

> [!CHECK]
> After `firebrick build ~/sys ~/image 1`, `firebrick show ~/image` prints a root hash, and a byte flipped in `root.img` makes the next read fail with an I/O error.

Next: [F4.2: Your own init](/tracks/linux-full-scale/f4-2-your-own-init)
