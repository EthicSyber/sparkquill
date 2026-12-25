---
title: "F4.4: Signed updates"
group: "Level 4: Expert (firebrick)"
summary: Sign an image's root hash, teach the device one public key, and take an update only when its signature, version and content all check out.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, signatures, updates, security]
---
## What you'll build

```text
# cd ~/firebrick
# ./firebrick update ~/disk.img ~/img2     # version 2, signed by us
update 2 passes every check
installed version 2 into slot b, to try at the next boot
# echo "--- now an image signed with the wrong key ---"
--- now an image signed with the wrong key ---
# ./firebrick update ~/disk.img ~/imgF 2>&1 | tail -1
firebrick: the signature does not match our key -- refused
```

A real update, from us, is taken. An image signed by somebody else, claiming to be a newer version, is turned away. The device decides, with one public key, and trusts nothing else.

## What you'll learn

- how **signing the root hash** makes one number stand for a whole trusted image
- the device's single **public key**, and why the private key never touches it
- **anti-rollback**: refusing an old, correctly-signed image that would reopen a fixed hole
- checking that the image's content really is what the signed manifest says

## The plan

The root hash from F4.1 already stands for the whole image. So we don't sign the image; we sign the **manifest**, which holds the root hash and the version. A device that trusts the publisher's key then needs only three checks before it will install anything:

1. the manifest's **signature** verifies against our key,
2. the **version** is newer than the one we are running,
3. the image's **content** really produces the root hash the manifest names.

## Step 1: sign, and trust

The publisher signs with a private key that lives on their build machine, never on the device. An ed25519 signature over the manifest is 64 bytes:

```bash
sign_image() {
  local img=$1 key=$2
  openssl pkeyutl -sign -inkey "$key" -rawin -in "$img/manifest" -out "$img/manifest.sig"
  echo "signed $img"
}
```

The device is told, once, which public key to believe. That is the whole of what it trusts:

```bash
trust_key() { with_state "$1" _trust "$2"; }
_trust() { cp "$1" "$STATE/pubkey"; sync; echo "this disk now trusts $1"; }
```

## Step 2: the three checks

An update is taken only if all three hold. Any one failing, and the running system is left exactly as it was:

```bash
_update() {
  local img=$1 version good goodver roothash
  [ -f "$STATE/pubkey" ] || { echo "firebrick: this disk trusts no key yet" >&2; return 1; }
  # 1. the signature
  if ! openssl pkeyutl -verify -pubin -inkey "$STATE/pubkey" -rawin \
        -in "$img/manifest" -sigfile "$img/manifest.sig" >/dev/null 2>&1; then
    echo "firebrick: the signature does not match our key -- refused" >&2; return 1
  fi
  version=$(manifest_get "$img" version); roothash=$(manifest_get "$img" roothash)
  # 2. anti-rollback: never accept a version we have already moved past
  good=$(env_get "$STATE/boot-env" good)
  if [ "$good" != none ]; then
    goodver=$(env_get "$STATE/slot-$good" version)
    if [ "$version" -le "$goodver" ]; then
      echo "firebrick: version $version is not newer than $goodver -- refused" >&2; return 1
    fi
  fi
  # 3. the content really is what the signed manifest promises
  if ! veritysetup verify "$img/root.img" "$img/hash.img" "$roothash" >/dev/null 2>&1; then
    echo "firebrick: the image does not match its manifest -- refused" >&2; return 1
  fi
  echo "update $version passes every check"
  _install "$img" ""
}
```

Notice that the content check uses `veritysetup verify`: it recomputes the root hash from the image on disk and compares it to the signed manifest. So even a validly-signed manifest is useless to an attacker unless the image really matches it, and they can't change the image without breaking the signature over its hash.

```text
# cd ~/firebrick
# ./firebrick show ~/img2
version 2
roothash fd79b6e6ff0ac2066c4a23c5025389eb2936be101dcf68305c26617162412ac8
rootsize 2195456
hashsize 28672
# ./firebrick update ~/disk.img ~/img2
update 2 passes every check
installed version 2 into slot b, to try at the next boot
```

## Break it: three ways to lie

A forged signature, an old version, and a swapped image. firebrick refuses each, by name.

```text
# cd ~/firebrick
# echo "a) signed with the wrong key:"
a) signed with the wrong key:
# ./firebrick update ~/disk.img ~/imgF 2>&1 | tail -1
firebrick: the signature does not match our key -- refused
# echo "b) an old version, correctly signed:"
b) an old version, correctly signed:
# ./firebrick build ~/sys ~/imgOld 1 >/dev/null; ./firebrick sign ~/imgOld ~/keys/priv.pem >/dev/null
# ./firebrick update ~/disk.img ~/imgOld 2>&1 | tail -1
firebrick: version 1 is not newer than 1 -- refused
# echo "c) the image swapped under a good signature:"
c) the image swapped under a good signature:
# ./firebrick build ~/v2 ~/imgSwap 3 >/dev/null; ./firebrick sign ~/imgSwap ~/keys/priv.pem >/dev/null
# printf 'X' | dd of=~/imgSwap/root.img bs=1 seek=1100 count=1 conv=notrunc status=none
# ./firebrick update ~/disk.img ~/imgSwap 2>&1 | tail -1
firebrick: the image does not match its manifest -- refused
```

Three different lies, three refusals, and the running system never moved. In the next lesson the image comes down a wire from a server we have no reason to trust, and these same three checks are all that stand between us and it.

## Practice

**1.** Why sign the manifest rather than the whole image?

:::answer
The manifest holds the root hash, and the root hash already stands for every byte of the image (F4.1). Signing 32 bytes is as strong as signing 200 MB, and much cheaper. Change any byte of the image and its root hash changes, so the old signature no longer fits: the signature covers the image through its hash.
:::

**2.** An attacker records a real, correctly-signed update from a year ago, with a hole that has since been fixed, and replays it. What stops it?

:::answer
Anti-rollback. A signature says *who* made the image, not *when*. The device refuses any version that is not newer than the one it is running, so a genuine old image is turned away just like a forged one. Without this check, every patched hole could be reopened with a replay.
:::

**3.** Why does the device keep only the public key, and never the private one?

:::answer
The public key can only *check* signatures, not make them. If the device is stolen or broken into, the attacker learns nothing that lets them sign an image. The private key stays on the publisher's build machine; compromise it and the whole fleet is at risk, which is why it lives in as few places as possible.
:::

## The files

One new library: signing, trust, and the three checks.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 4: images are signed, and an update is taken only if it checks out.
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
firebrick update DISK IMAGE          take a signed update if its signature, version and content check out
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

:::solution lib/update.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# update.sh: sign an image, teach a disk whose signature to trust, and take an update only if it checks out.
#
# The device holds one public key. An image is trusted only when:
#   1. its manifest carries a signature that the device's key verifies,
#   2. its version is newer than the one the device is running (no rolling back to an old, holed version),
#   3. its root.img and hash.img really produce the root hash the signed manifest names.
# Only then is it written into the inactive slot, exactly as `install` does.

# firebrick sign IMAGE KEY: sign the image's manifest with a private key (the publisher does this).
sign_image() {
  local img=$1 key=$2
  openssl pkeyutl -sign -inkey "$key" -rawin -in "$img/manifest" -out "$img/manifest.sig"
  echo "signed $img"
}

# firebrick trust DISK PUBKEY: store the public key the device will check updates against.
trust_key() { with_state "$1" _trust "$2"; }
_trust() { cp "$1" "$STATE/pubkey"; sync; echo "this disk now trusts $1"; }

# firebrick update DISK IMAGE: verify a signed image and, if it is good, stage it for the next boot.
update() { with_state "$1" _update "$2"; }
_update() {
  local img=$1 version good goodver roothash
  [ -f "$STATE/pubkey" ] || { echo "firebrick: this disk trusts no key yet" >&2; return 1; }
  # 1. the signature
  if ! openssl pkeyutl -verify -pubin -inkey "$STATE/pubkey" -rawin \
        -in "$img/manifest" -sigfile "$img/manifest.sig" >/dev/null 2>&1; then
    echo "firebrick: the signature does not match our key -- refused" >&2; return 1
  fi
  version=$(manifest_get "$img" version); roothash=$(manifest_get "$img" roothash)
  # 2. anti-rollback: never accept a version we have already moved past
  good=$(env_get "$STATE/boot-env" good)
  if [ "$good" != none ]; then
    goodver=$(env_get "$STATE/slot-$good" version)
    if [ "$version" -le "$goodver" ]; then
      echo "firebrick: version $version is not newer than $goodver -- refused" >&2; return 1
    fi
  fi
  # 3. the content really is what the signed manifest promises
  if ! veritysetup verify "$img/root.img" "$img/hash.img" "$roothash" >/dev/null 2>&1; then
    echo "firebrick: the image does not match its manifest -- refused" >&2; return 1
  fi
  echo "update $version passes every check"
  _install "$img" ""
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # the ok helper eval's its test string later
# tests for firebrick stage 4: signed images, a trusted key, and updates that must check out.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
trap 'veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

openssl genpkey -algorithm ed25519 -out "$work/priv.pem" 2>/dev/null
openssl pkey -in "$work/priv.pem" -pubout -out "$work/pub.pem" 2>/dev/null
openssl genpkey -algorithm ed25519 -out "$work/evil.pem" 2>/dev/null   # an attacker's key

mkimg() { # mkimg NAME VERSION TEXT [KEY]
  local d="$work/$1"; mkdir -p "$d/bin" "$d/etc"
  cp "$(command -v busybox)" "$d/bin/busybox"; for a in sh cat echo true; do ln -sf busybox "$d/bin/$a"; done
  echo "$3" > "$d/etc/release"
  $FB build "$d" "$d.img" "$2" >/dev/null
  [ -n "${4:-}" ] && $FB sign "$d.img" "$4" >/dev/null
}
release() { $FB boot "$work/disk.img" /bin/cat /etc/release 2>/dev/null | tail -1; }

mkimg factory 7 "release 7" "$work/priv.pem"
mkimg good8   8 "release 8" "$work/priv.pem"
$FB init "$work/disk.img" 800 >/dev/null
$FB trust "$work/disk.img" "$work/pub.pem" >/dev/null
$FB install "$work/disk.img" "$work/factory.img" >/dev/null   # factory image, slot a, version 7
$FB confirm "$work/disk.img" >/dev/null
ok "the disk boots the factory image" '[ "$(release)" = "release 7" ]'

# a properly signed, newer update is taken
out=$($FB update "$work/disk.img" "$work/good8.img")
ok "a good signed update is accepted" '[[ $out == *"passes every check"* ]]'
ok "and runs after a boot"            '[ "$(release)" = "release 8" ]'
$FB confirm "$work/disk.img" >/dev/null

# an update signed by the wrong key is refused
mkimg forged 9 "release 9" "$work/evil.pem"
out=$($FB update "$work/disk.img" "$work/forged.img" 2>&1) || true
ok "a forged signature is refused"    '[[ $out == *"signature does not match"* ]]'
ok "and nothing changed"              '[ "$(release)" = "release 8" ]'

# an older version, correctly signed, is refused (anti-rollback)
mkimg old6 6 "release 6" "$work/priv.pem"
out=$($FB update "$work/disk.img" "$work/old6.img" 2>&1) || true
ok "an old version is refused"        '[[ $out == *"not newer"* ]]'

# a signed manifest whose image was swapped underneath it is refused
mkimg tamper 10 "release 10" "$work/priv.pem"
printf 'X' | dd of="$work/tamper.img/root.img" bs=1 seek=1100 count=1 conv=notrunc 2>/dev/null
out=$($FB update "$work/disk.img" "$work/tamper.img" 2>&1) || true
ok "a swapped image is refused"       '[[ $out == *"does not match its manifest"* ]]'
ok "the running system is untouched"  '[ "$(release)" = "release 8" ]'

echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

## Self-check

- [ ] I can explain why signing the root hash covers the whole image
- [ ] I can list the three checks an update must pass
- [ ] I can say what anti-rollback stops, and why a signature alone doesn't
- [ ] I know why only the public key lives on the device
- [ ] A good update is taken; a forged signature, an old version and a swapped image are each refused

> [!CHECK]
> `firebrick update` takes a newer image signed by the trusted key, and refuses one signed by another key, one with an older version, and one whose image was changed after signing.

Next: [F4.5: A lying server](/tracks/linux-full-scale/f4-5-a-lying-server)
