---
title: "F4.5: A lying server"
group: "Level 4: Expert (firebrick)"
summary: Pull updates over the network from a server you have no reason to trust, and let it lie in every way it can without ever harming the running system.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, updates, network, security]
---
## What you'll build

```text
# cd ~/firebrick
# serve ~/img9                                       # the server offers a real, signed version 9
# ./firebrick update ~/disk.img http://127.0.0.1:8200
update 9 passes every check
installed version 9 into slot b, to try at the next boot
# echo "--- the server now serves an image signed by someone else ---"
--- the server now serves an image signed by someone else ---
# serve ~/imgF
# ./firebrick update ~/disk.img http://127.0.0.1:8200 2>&1 | tail -1
firebrick: the signature does not match our key -- refused
```

The update came down a wire, from a plain HTTP server with no certificate and no trust at all. A real version was taken; a forged one was turned away. The network is just a way to carry bytes; nothing about it is believed.

## What you'll learn

- why the device trusts its **key**, never the server or the connection
- downloading into a **staging area**, so a half-finished download touches nothing
- the lies a server can tell, and how the F4.4 checks defeat every one
- why HTTP with no TLS is enough when the image is signed

## The plan

In F4.4 the image was already on disk. Now it comes from a server, and the server might be hostile: it could be a mirror someone broke into, or a machine-in-the-middle on the wire. The rule is simple and strong:

> The server can send any bytes it likes. The device trusts none of them, only its own public key and its own version counter.

So the download lands in a **staging area**. Only after the signature, the version and the content all check out is anything written to a slot. A download that is cut off, or a server that hangs up halfway, costs nothing but a wasted temp directory.

## Step 1: fetch into staging

Fetching is just pulling the four files of an image into a scratch directory. If any of them fails to arrive, we stop and leave nothing behind:

```bash
fetch_image() {
  local url=${1%/} dest=$2 f
  mkdir -p "$dest"
  for f in manifest manifest.sig root.img hash.img; do
    curl -fsS --max-time 60 -o "$dest/$f" "$url/$f" || { echo "firebrick: could not fetch $f" >&2; return 1; }
  done
}
```

## Step 2: a URL or a directory, same checks

`update` now takes either a URL or a local path. A URL is fetched into staging first; then the very same three checks from F4.4 run, and only then is the slot written:

```bash
_update() {
  local src=$1 rc=0
  case "$src" in
    http://*|https://*)
      local stage; stage=$(mktemp -d)
      if fetch_image "$src" "$stage"; then check_and_install "$stage" || rc=$?; else rc=1; fi
      rm -rf "$stage"; return $rc;;
    *) check_and_install "$src";;
  esac
}
```

```bash
check_and_install() {
  local img=$1 version good goodver roothash
  [ -f "$STATE/pubkey" ] || { echo "firebrick: this disk trusts no key yet" >&2; return 1; }
  if ! openssl pkeyutl -verify -pubin -inkey "$STATE/pubkey" -rawin \
        -in "$img/manifest" -sigfile "$img/manifest.sig" >/dev/null 2>&1; then
    echo "firebrick: the signature does not match our key -- refused" >&2; return 1
  fi
  version=$(manifest_get "$img" version); roothash=$(manifest_get "$img" roothash)
  good=$(env_get "$STATE/boot-env" good)
  if [ "$good" != none ]; then
    goodver=$(env_get "$STATE/slot-$good" version)
    if [ "$version" -le "$goodver" ]; then
      echo "firebrick: version $version is not newer than $goodver -- refused" >&2; return 1
    fi
  fi
  if ! veritysetup verify "$img/root.img" "$img/hash.img" "$roothash" >/dev/null 2>&1; then
    echo "firebrick: the image does not match its manifest -- refused" >&2; return 1
  fi
  echo "update $version passes every check"
  _install "$img" ""
}
```

```text
# cd ~/firebrick
# serve ~/img9
# ./firebrick update ~/disk.img http://127.0.0.1:8200
update 9 passes every check
installed version 9 into slot b, to try at the next boot
```

## Break it: let the server lie

We point firebrick at the server four times, and each time the server tells a different lie.

```text
# cd ~/firebrick
# echo "a) an image signed with the wrong key:"
a) an image signed with the wrong key:
# serve ~/imgF; ./firebrick update ~/disk.img http://127.0.0.1:8200 2>&1 | tail -1
firebrick: the signature does not match our key -- refused
# echo "b) a real but old version, replayed:"
b) a real but old version, replayed:
# serve ~/image; ./firebrick update ~/disk.img http://127.0.0.1:8200 2>&1 | tail -1
firebrick: version 1 is not newer than 1 -- refused
# echo "c) a truncated download (the server hangs up early):"
c) a truncated download (the server hangs up early):
# serve ~/img9; truncate -s -4096 ~/serve/root.img
# ./firebrick update ~/disk.img http://127.0.0.1:8200 2>&1 | tail -1
firebrick: the image does not match its manifest -- refused
# echo "d) garbage in place of the hash tree:"
d) garbage in place of the hash tree:
# serve ~/img9; head -c 400 /dev/zero > ~/serve/hash.img
# ./firebrick update ~/disk.img http://127.0.0.1:8200 2>&1 | tail -1
firebrick: the image does not match its manifest -- refused
# echo "--- through all of it, what is the device running? ---"
--- through all of it, what is the device running? ---
# ./firebrick boot ~/disk.img /bin/cat /etc/release 2>/dev/null | tail -1
release 9
```

Four lies, four refusals, and the device is still running the good version 9 it had already accepted. A hostile server, even one that owns the whole network path, can waste your bandwidth and nothing more. That is why firebrick can take updates over plain HTTP: the trust is in the signature, not the pipe.

## Practice

**1.** Why is it safe to fetch updates over HTTP with no TLS?

:::answer
TLS protects the *channel*: it stops others reading or changing bytes in flight. But firebrick already assumes the bytes are hostile, and checks them against its own key and version. A changed byte breaks the signature or the content check. TLS would be a fine extra layer, but it is not what makes the update safe; the signature is.
:::

**2.** Why download into a staging area instead of writing straight to the inactive slot?

:::answer
Because the download is the untrusted part. If it were written straight to the slot, a cut-off or hostile download would leave a half-written, unchecked image in a real slot, which a later boot might try. Staging keeps every untrusted byte away from the slots until all three checks have passed.
:::

**3.** The server replays a genuine, correctly-signed image from last year. The signature verifies. Why is it still refused?

:::answer
Anti-rollback, exactly as in F4.4: its version is not newer than what the device runs. The signature proves it came from the publisher, not that it is current. A server that only ever offers old signed images cannot roll a device back, though it can keep it from moving forward, which is why a fleet also watches for devices that have stopped updating.
:::

## The files

The update library gains the download and staging; the checks are unchanged.

:::solution firebrick
```bash
#!/bin/bash
# firebrick: a self-updating system image that survives power cuts.
# Level 4, stage 5: updates come from a server you do not trust, and are taken only if they check out.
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

:::solution lib/update.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# update.sh: fetch an update from a server you do not trust, and take it only if it checks out.
#
# The server can send any bytes it likes. The device trusts none of it, only its own key and its own
# version counter. So the worst a lying server can do is waste a download: it can never make the device
# run an image it did not sign, nor roll it back to an old, holed version.
#
# An image is trusted only when:
#   1. its manifest carries a signature that the device's key verifies,
#   2. its version is newer than the one the device is running,
#   3. its root.img and hash.img really produce the root hash the signed manifest names.
# The download lands in a staging area; the slot is written only after all three pass, so a cut-off
# download, or a server that hangs up halfway, never touches the running system.

# firebrick sign IMAGE KEY: sign the image's manifest with a private key (the publisher does this).
sign_image() {
  local img=$1 key=$2
  openssl pkeyutl -sign -inkey "$key" -rawin -in "$img/manifest" -out "$img/manifest.sig"
  echo "signed $img"
}

# firebrick trust DISK PUBKEY: store the public key the device will check updates against.
trust_key() { with_state "$1" _trust "$2"; }
_trust() { cp "$1" "$STATE/pubkey"; sync; echo "this disk now trusts $1"; }

# download the four files of an image into a staging directory. Any failure leaves nothing behind.
fetch_image() {
  local url=${1%/} dest=$2 f
  mkdir -p "$dest"
  for f in manifest manifest.sig root.img hash.img; do
    curl -fsS --max-time 60 -o "$dest/$f" "$url/$f" || { echo "firebrick: could not fetch $f" >&2; return 1; }
  done
}

# the three checks plus the install; $1 is a local image directory.
check_and_install() {
  local img=$1 version good goodver roothash
  [ -f "$STATE/pubkey" ] || { echo "firebrick: this disk trusts no key yet" >&2; return 1; }
  if ! openssl pkeyutl -verify -pubin -inkey "$STATE/pubkey" -rawin \
        -in "$img/manifest" -sigfile "$img/manifest.sig" >/dev/null 2>&1; then
    echo "firebrick: the signature does not match our key -- refused" >&2; return 1
  fi
  version=$(manifest_get "$img" version); roothash=$(manifest_get "$img" roothash)
  good=$(env_get "$STATE/boot-env" good)
  if [ "$good" != none ]; then
    goodver=$(env_get "$STATE/slot-$good" version)
    if [ "$version" -le "$goodver" ]; then
      echo "firebrick: version $version is not newer than $goodver -- refused" >&2; return 1
    fi
  fi
  if ! veritysetup verify "$img/root.img" "$img/hash.img" "$roothash" >/dev/null 2>&1; then
    echo "firebrick: the image does not match its manifest -- refused" >&2; return 1
  fi
  echo "update $version passes every check"
  _install "$img" ""
}

# firebrick update DISK SRC: SRC is a URL (http://...) to fetch, or a local image directory.
update() { with_state "$1" _update "$2"; }
_update() {
  local src=$1 rc=0
  case "$src" in
    http://*|https://*)
      local stage; stage=$(mktemp -d)
      if fetch_image "$src" "$stage"; then check_and_install "$stage" || rc=$?; else rc=1; fi
      rm -rf "$stage"; return $rc;;
    *) check_and_install "$src";;
  esac
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# shellcheck disable=SC2016,SC2034  # the ok helper eval's its test string later
# tests for firebrick stage 5: updates fetched from a server that lies in every way it can.
set -u
cd "$(dirname "$0")/.." || exit 1
FB=./firebrick
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }

work=$(mktemp -d)
srv=""
trap '[ -n "$srv" ] && kill "$srv" 2>/dev/null; veritysetup close fb-boot 2>/dev/null; losetup -D 2>/dev/null; rm -rf "$work"' EXIT

openssl genpkey -algorithm ed25519 -out "$work/priv.pem" 2>/dev/null
openssl pkey -in "$work/priv.pem" -pubout -out "$work/pub.pem" 2>/dev/null
openssl genpkey -algorithm ed25519 -out "$work/evil.pem" 2>/dev/null

mkimg() { # mkimg NAME VERSION TEXT KEY
  local d="$work/$1"; mkdir -p "$d/bin" "$d/etc"
  cp "$(command -v busybox)" "$d/bin/busybox"; for a in sh cat echo; do ln -sf busybox "$d/bin/$a"; done
  echo "$3" > "$d/etc/release"; $FB build "$d" "$d.img" "$2" >/dev/null; $FB sign "$d.img" "$4" >/dev/null
}
release() { $FB boot "$work/disk.img" /bin/cat /etc/release 2>/dev/null | tail -1; }

mkimg factory 7 "release 7" "$work/priv.pem"
mkimg good9   9 "release 9" "$work/priv.pem"
$FB init "$work/disk.img" 900 >/dev/null
$FB trust "$work/disk.img" "$work/pub.pem" >/dev/null
$FB install "$work/disk.img" "$work/factory.img" >/dev/null
$FB confirm "$work/disk.img" >/dev/null

# the "server" serves whatever is in $work/serve. We swap its contents to tell different lies.
mkdir -p "$work/serve"
setsid python3 -m http.server 8197 --directory "$work/serve" </dev/null >/dev/null 2>&1 &
srv=$!
for i in $(seq 1 50); do curl -fsS -o /dev/null http://127.0.0.1:8197/ 2>/dev/null && break; sleep 0.1; done
URL=http://127.0.0.1:8197

serve() { rm -rf "$work/serve"/*; cp -r "$1"/. "$work/serve"/; }

# an honest server with a good update: taken
serve "$work/good9.img"
out=$($FB update "$work/disk.img" "$URL" 2>&1)
ok "a good signed update downloads and is taken" '[[ $out == *"passes every check"* ]]'
ok "and runs after a boot"                        '[ "$(release)" = "release 9" ]'
$FB confirm "$work/disk.img" >/dev/null

# lie 1: a forged signature
mkimg forged 11 "release 11" "$work/evil.pem"
serve "$work/forged.img"
out=$($FB update "$work/disk.img" "$URL" 2>&1) || true
ok "a forged signature is refused"       '[[ $out == *"signature does not match"* ]]'

# lie 2: an old version, correctly signed (a replay)
mkimg old5 5 "release 5" "$work/priv.pem"
serve "$work/old5.img"
out=$($FB update "$work/disk.img" "$URL" 2>&1) || true
ok "a rolled-back version is refused"     '[[ $out == *"not newer"* ]]'

# lie 3: a truncated image (the download is cut off / the content was swapped)
mkimg big 12 "release 12" "$work/priv.pem"
serve "$work/big.img"
truncate -s -2048 "$work/serve/root.img"     # the server hands back a short root.img
out=$($FB update "$work/disk.img" "$URL" 2>&1) || true
ok "a truncated image is refused"         '[[ $out == *"does not match its manifest"* ]]'

# lie 4: the server hands back garbage for a file
serve "$work/big.img"
head -c 500 /dev/zero > "$work/serve/hash.img"
out=$($FB update "$work/disk.img" "$URL" 2>&1) || true
ok "a corrupted hash tree is refused"     '[[ $out == *"does not match its manifest"* ]]'

# through every lie, the running system never changed
ok "the running system is still release 9" '[ "$(release)" = "release 9" ]'

# and an honest newer update still works afterwards
serve "$work/big.img"
out=$($FB update "$work/disk.img" "$URL" 2>&1)
ok "an honest update still works after the lies" '[[ $out == *"passes every check"* ]]'

kill "$srv" 2>/dev/null; wait "$srv" 2>/dev/null || true; srv=""
echo "$pass passed, $fail failed"
[ "$fail" -eq 0 ]
```
:::

## Self-check

- [ ] I can state the rule: trust the key and the version counter, never the server
- [ ] I can explain why updates are staged before a slot is written
- [ ] I can say why plain HTTP is safe here, and what TLS would and wouldn't add
- [ ] I can name four lies a server can tell, and which check stops each
- [ ] A good update downloads and is taken; forged, old, truncated and garbled ones are all refused

> [!CHECK]
> Serving over HTTP, firebrick takes a signed newer image and refuses a forged one, a replayed old one, a truncated one and a garbled one, and stays on its confirmed version throughout.

Next: [F4.6: For keeps](/tracks/linux-full-scale/f4-6-for-keeps)
