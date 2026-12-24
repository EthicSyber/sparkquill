---
title: "F2.3: Servers that fetch their own orders"
group: "Level 2: Running (stokehold)"
summary: Let every server fetch signed orders by itself, refuse old, foreign and expired ones, and never accept a version that couldn't fetch the next.
decks: [sysrecon-linux]
labs: [linux-scheduled-tasks]
tags: [linux, bash, systemd, hardening]
---
## What you'll build

You change the description on `sparkbox`, and sign it. That's all. You don't log in anywhere:

```text
$ cd ~/stokehold
$ sed -i 's/Hello from/Good evening from/; s/grep -q Hello/grep -q evening/' site/roles/web.sh
$ ./stokehold pack /srv/orders ~/keys/orders
version 2 is out
$ curl -s web1
<h1>Hello from web1</h1>
```

A few minutes later (here, we don't wait for the timer):

```text
$ ssh web1 sudo systemctl start stokehold
$ curl -s web1
<h1>Good evening from web1</h1>
$ ssh web1 sudo stokehold status
web1 version=2 newest=2 result=fine at=2026-12-24T20:28:55Z
```

`web1` has asked for orders, checked who signed them, and carried them out.

## What you'll learn

- push or pull: who opens the connection, and what a stolen key is worth
- signing files with an SSH key
- what a signature **doesn't** protect against: old orders, and orders that are held back
- trying a new version only once, unless the power went out
- how a program can replace itself without cutting off its own way to updates

## Push or pull?

So far, somebody logs in to every server and starts `apply`. That's **push**. It has three weak points. The machine with the keys can do everything everywhere. A server that's switched off at that moment misses the change. And if somebody changes a file by hand, it stays that way until the next push.

With **pull**, every server asks by itself every few minutes. No key on the admin's machine opens all the servers, and a server that was off for a week catches up when it starts.

The price: the servers now believe what they fetch, and they carry it out **as root**. So the question of this lesson is: what do they believe, and why?

## Break it: `curl | bash`

The shortest pull there is:

```bash
*/5 * * * * root  curl -s http://sparkbox:8000/setup.sh | bash
```

Whoever can change this file, or the answer on its way, is root on every server five minutes later. "Then let's use HTTPS" helps only against the second. Whoever gets into the web server still has everything.

There's a stranger problem, too. What does `bash` do when the connection breaks in the middle of the file?

```text
$ printf 'echo cleaning up\nrm -rf /tmp/build-old\necho done\n' > /tmp/setup.sh; mkdir -p /tmp/build
$ head -c 34 /tmp/setup.sh; echo; head -c 34 /tmp/setup.sh | sed 's/^rm/echo would run: rm/' | bash
echo cleaning up
rm -rf /tmp/build
cleaning up
would run: rm -rf /tmp/build
```

It runs what has arrived. Half of `rm -rf /tmp/build-old` is also a valid command, about another folder.

So two rules: first fetch everything and check it, and then use it. And trust **a person's key**, not the place where a file lies.

## Step 1: sign

`ssh-keygen` can do more than make keys. It also signs files with them:

```bash
# make_order FOLDER KEY: pack what's here, sign it, and only then show it
make_order() {
  local version=1 sum
  [ ! -e "$1/order" ] || version=$(($(awk '$1 == "version" { print $2 }' "$1/order") + 1))
  tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$HERE" -c stokehold lib site units |
    gzip -n >"$1/$version.tar.gz"
  sum=$(sha256sum <"$1/$version.tar.gz" | cut -d ' ' -f 1)
  printf 'version %s\nsum %s\nuntil %s\n' "$version" "$sum" "$(date -u -d "${STOKE_GOOD_FOR:-14 days}" +%s)" >"$work/order"
  ssh-keygen -q -Y sign -n "$PURPOSE" -f "$2" "$work/order"
  cat "$work/order" "$work/order.sig" >"$1/order.new"
  chmod 644 "$1/order.new" "$1/$version.tar.gz"
  mv "$1/order.new" "$1/order"
  echo "version $version is out"
}
```

The bundle contains everything a server needs: the description **and the program itself**. The order is three lines:

```text
$ cat /srv/orders/order; ls /srv/orders
version 2
sum 2f71fcdee11c99dcd5d61ea82d9fc3d9e12d04f60d15266be46bf2176f62d8fe
until 1799353733
-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAg9wxxFhV8ar9qHykhfTEsMfXQ3W
rXowxlp1lZFTiKuPYAAAAPc3Rva2Vob2xkLW9yZGVyAAAAAAAAAAZzaGE1MTIAAABTAAAA
C3NzaC1lZDI1NTE5AAAAQAkHlwthC0PXxzqFvEZbweN1H7gFpO9JieKXKLQhhYgnrsTXSs
1inJ91zXENveOOtdojHYolVNdwoaEwCZhjmQI=
-----END SSH SIGNATURE-----
1.tar.gz  2.tar.gz  order
```

- `sum` ties the bundle to the signature. So the signature also covers the bundle, however large it is.
- `-n stokehold-order` is the **purpose**, and it's part of what's signed. Without it, somebody could ask you to sign a harmless file for something else, and use the signature here.
- The order and its signature are in **one** file. With two, a server could fetch the new order and the old signature, just while you're replacing them.
- The bundle is there before the order that speaks of it. You know that rule by now.

The options of `tar` make the same folder into the same bundle, byte for byte, whoever packs it and whenever. So anybody can check that version 12 really came from this folder.

> [!PITFALL]
> The key belongs on the machine where people work, with a passphrase, or on a hardware key. It must never be on the web server. `sparkbox` is both in this lesson, to save you a machine.

## Step 2: what does a server believe?

```bash
# read_order: fetch the order and check it. Sets VERSION, SUM and UNTIL, or says what's wrong and fails.
read_order() {
  get order 10000 "$work/signed" || return 1
  sed '/^-----BEGIN/,$d' "$work/signed" >"$work/order"
  sed -n '/^-----BEGIN/,$p' "$work/signed" >"$work/order.sig"
  ssh-keygen -q -Y verify -f "$SETTINGS/signers" -I admin -n "$PURPOSE" -s "$work/order.sig" <"$work/order" >/dev/null 2>&1 ||
    { echo "stokehold: nobody we trust has signed this order" >&2; return 1; }
  # only now do we look at what it says
  [[ $(tr '\n' ' ' <"$work/order") =~ ^version\ ([1-9][0-9]{0,8})\ sum\ ([0-9a-f]{64})\ until\ ([0-9]{1,12})\ $ ]] ||
    { echo "stokehold: this order makes no sense" >&2; return 1; }
  VERSION=${BASH_REMATCH[1]} SUM=${BASH_REMATCH[2]} UNTIL=${BASH_REMATCH[3]}
}
```

The file `signers` has one line for each key that counts: `admin ssh-ed25519 AAAA...`. The contents are looked at only **after** the signature has been checked, and then strictly. Everything that came over the network is a trap until proven otherwise.

Let's be Mallory, who has got into the web server and can change every file there:

```text
$ cp /srv/orders/order ~/good; sed -i 's/^version .*/version 99/' /srv/orders/order
$ ssh web1 sudo stokehold order; cp ~/good /srv/orders/order
stokehold: nobody we trust has signed this order
$ ./stokehold pack /srv/orders ~/keys/orders; echo x >> /srv/orders/3.tar.gz
version 3 is out
$ ssh web1 sudo stokehold pull 2>&1 | head -1
stokehold: the bundle isn't the one that was signed
```

Neither works. But Mallory has another idea, for which no key is needed.

## Step 3: a real signature on an old order

Version 1 was signed by you. It was fine at the time. Perhaps version 3 closed a hole. Mallory puts version 1 back:

```text
$ cp ~/order1 /srv/orders/order
$ ssh web1 sudo stokehold pull 2>&1 | head -1
stokehold: we have version 3, and somebody sends us the old order 1
```

A signature says **who**, and not **when**. That's why each server remembers the highest number that it has had, and refuses to go below it. This attack is called a **rollback**.

And if Mallory does nothing at all, and simply never shows version 4? The servers would think that all is well. That's a **freeze**, and it's the reason for the third line. After 14 days without a new signature, the servers complain. So you have to sign at least every two weeks, even if nothing has changed. Put that on a calendar, or in the script that packs.

All of this is in one function:

```bash
# take_order: is there something new, and is it really what was signed?
take_order() {
  local newest new
  newest=$(have_versions | tail -n 1)
  read_order || return 1
  [ "$VERSION" -ge "${newest:-0}" ] ||
    { echo "stokehold: we have version $newest, and somebody sends us the old order $VERSION" >&2; return 1; }
  [ "$(date +%s)" -lt "$UNTIL" ] ||
    { echo "stokehold: the order ran out on $(date -u -d "@$UNTIL" +%F): is somebody holding back a newer one?" >&2; return 1; }
  [ "$VERSION" != "${newest:-0}" ] || return 0

  get "$VERSION.tar.gz" 50000000 "$work/bundle" || return 1
  [ "$(sha256sum <"$work/bundle" | cut -d ' ' -f 1)" = "$SUM" ] ||
    { echo "stokehold: the bundle isn't the one that was signed" >&2; return 1; }
  new=$VERSIONS/$VERSION.new
  rm -rf "$new" && mkdir -p "$new" && tar -xzf "$work/bundle" -C "$new" --no-same-owner || return 1
  # the new program has to show that it can fetch orders. Otherwise it would be the last one we ever get.
  [ "$("$new/stokehold" order 2>/dev/null)" = "version $VERSION" ] ||
    { echo "stokehold: the program in version $VERSION can't fetch orders" >&2; return 1; }
  sync -f "$new"
  mv -T "$new" "$VERSIONS/$VERSION"
  echo "got version $VERSION"
}
```

## Step 4: the program replaces itself

The bundle contains `stokehold`. So an order can bring a program with a mistake in it, and the worst mistake is one in `read_order`. Such a server would never fetch anything again, and you'd have to log in to all of them.

That's the reason for the strange line in the middle. The **new** program has to fetch and check the order **itself**, before it's allowed in. Try it:

```text
$ cp lib/orders.sh ~/orders.sh; sed -i 's/-Y verify/-Y verfiy/' lib/orders.sh
$ ./stokehold pack /srv/orders ~/keys/orders
version 4 is out
$ ssh web1 sudo stokehold pull; cp ~/orders.sh lib/orders.sh
stokehold: the program in version 4 can't fetch orders
web1: 0 changed, 14 fine
```

The server stays with version 3, and it can still listen. Whatever a program updates, **it must never lose the way to the next update**. Phones, cars and satellites follow this rule, too.

## Step 5: once is enough

```bash
# is_bad VERSION: it was taken back once, or it was cut off three times
is_bad() {
  local folder cut=0
  for folder in "$STATE"/runs/*; do
    [ "$(cat "$folder/version" 2>/dev/null)" = "$1" ] || continue
    case $(cat "$folder/state") in undone) return 0 ;; cut) cut=$((cut + 1)) ;; esac
  done
  [ "$cut" -ge 3 ]
}
```

If a version was taken back, for example because a health check failed, it isn't tried again. Otherwise the server would break the web page every five minutes and repair it a second later. The best version that isn't bad is used, and it's still carried out every five minutes. So changes by hand are repaired, even when there's no new order and even when the source is down:

```bash
# pull: once every few minutes. Without a new order, the last good one still counts.
pull() {
  local best result=fine
  mkdir -p "$VERSIONS"
  exec {pulling}>"$STATE/pull.lock"
  flock -n "$pulling" || fail "another pull is still at work"
  if [ "$(state_of "$(last_run)")" = waiting ] && [ "$(date +%s)" -lt "$(cat "$STATE/runs/$(last_run)/until")" ]; then
    echo "run $(last_run) is still waiting to be confirmed"; return
  fi
  take_order || result="no-order"
  best=$(best_version)
  [ -n "$best" ] || fail "there's no version that works"
  ln -sfn "versions/$best" "$STATE/current.new"; mv -T "$STATE/current.new" "$STATE/current"
  STOKE_VERSION=$best "$VERSIONS/$best/stokehold" apply || result=failed
  printf '%s version=%s newest=%s result=%s at=%s\n' "$HOST" "$best" "$(have_versions | tail -n 1)" "$result" \
    "$(date -u +%FT%TZ)" >"$STATE/status.new"
  mv "$STATE/status.new" "$STATE/status"
  [ "$result" = fine ]
}
```

But what if the power went out during a run? That isn't the fault of the version, and it deserves another try. Unless the version is **why** the machine stopped. The program can't know that, so it gives it three tries. To tell the two apart, a dead run is now marked as `cut`, and not as `undone`.

## Step 6: a timer that's kind to the source

```text
[Unit]
Description=Fetch orders every few minutes

[Timer]
OnBootSec=1min
OnUnitInactiveSec=5min
# not all servers in the same second
RandomizedDelaySec=1min

[Install]
WantedBy=timers.target
```

`RandomizedDelaySec` spreads the servers. Without it, a hundred servers that started together would ask in the same second, every time. `OnBootSec` closes the hole from the last lesson. After a restart, a run that nobody has confirmed is taken back.

One script brings a server into the group. It's the last time you log in to set something up:

```bash
#!/bin/bash
# install.sh SOURCE SIGNERS: let this machine fetch its orders from the address SOURCE,
# and believe those that a key in the file SIGNERS has signed. After that, nobody needs to come here again.
set -euo pipefail
if [ $# != 2 ] || [ "$(id -u)" != 0 ]; then echo "usage: sudo ./install.sh SOURCE SIGNERS" >&2; exit 2; fi
signers=$(readlink -f "$2")
cd "$(dirname "$(readlink -f "$0")")"
umask 022
install -d /etc/stokehold
install -d -m 700 /var/lib/stokehold /var/lib/stokehold/versions
echo "$1" >/etc/stokehold/source
install -m 644 "$signers" /etc/stokehold/signers
rm -rf /var/lib/stokehold/versions/0
install -d /var/lib/stokehold/versions/0
cp -r stokehold lib site units /var/lib/stokehold/versions/0
chown -R root:root /var/lib/stokehold/versions/0
[ -e /var/lib/stokehold/current ] || ln -s versions/0 /var/lib/stokehold/current
ln -sf /var/lib/stokehold/current/stokehold /usr/local/sbin/stokehold
install -m 644 units/stokehold.service units/stokehold.timer /etc/systemd/system
systemctl daemon-reload
systemctl enable --quiet --now stokehold.timer
/usr/local/sbin/stokehold order
```

`stokehold order` at the end proves that this server can reach the source and knows the right key.

## Practice

**1.** Everybody who can reach port 8000 can read the bundles. What follows from that for the description?

:::answer
No passwords in it, and no private keys. The signature protects against changes, and not against reading. Secrets need another way: encrypted for the key of each single server, for example with `age` or `systemd-creds`, or fetched from a password store. And think about the rest, too. The bundle tells everybody which ports are open and which programs you use.
:::

**2.** The key is stolen. What do you have to do, and in which order?

:::answer
The new key has to reach the servers while they still believe the old one. So make an order in which the description contains a new `/etc/stokehold/signers` with **only** the new key, sign it with the old one, and wait until every server has it. If the thief is faster, they can do the same and lock you out. That's why a second key, kept offline, should be in `signers` from the start. You then need it only to replace the first.
:::

**3.** `have_versions` never forgets the highest number. An attacker who steals the key for one hour signs version 999999999. What then?

:::answer
Every server refuses all your later orders, as their numbers are lower. You'd have to go to each of them. Good systems limit how far a number may jump, or let a second key reset it. A small change helps a lot: accept only numbers up to `newest + 1000`.
:::

**4.** Why isn't `status` written by `apply`, but by `pull`?

:::answer
`pull` belongs to the version that worked last, and `apply` to the version on trial. If `apply` crashed at the first line, it couldn't write that it had failed. The judge has to be a different program from the one that's judged.
:::

## The files

Make the program executable with `chmod +x install.sh`.

:::solution stokehold
```bash
#!/bin/bash
# stokehold: keep this machine the way it's described
set -euo pipefail
export LC_ALL=C PATH=${STOKE_PATH:-/usr/sbin:/usr/bin:/sbin:/bin}
HERE=$(dirname "$(readlink -f "$0")")
SITE=${STOKE_SITE:-$HERE/site}
# shellcheck source=lib/want.sh
. "$HERE/lib/want.sh"
# shellcheck source=lib/things.sh
. "$HERE/lib/things.sh"
# shellcheck source=lib/undo.sh
. "$HERE/lib/undo.sh"
# shellcheck source=lib/orders.sh
. "$HERE/lib/orders.sh"

usage() {
  cat <<'END'
usage: stokehold COMMAND [WORD...]

  plan     what differs from the description, and what would be done about it?
  apply    make this machine the way it's described
  confirm  the last run was a careful one, and I can still log in: keep it
  undo     take the last run back
  log      all runs, and what became of them
  roles    the parts of the description that this machine has

  pack FOLDER KEY   make this folder a new version, sign the order, and put both into FOLDER
  order             fetch the order and check who signed it
  pull              fetch the order, and do what the newest good version says
  status            how the last pull went, on one line

plan answers 0 when there's nothing to do, 1 when there is, and 2 when it couldn't find out.
apply answers 0 when everything is as described now, and 2 when it isn't. Then all is as it was before.
END
}

fail() { echo "stokehold: $*" >&2; exit 2; }

# roles_of HOST: the line in the list of hosts, without the name
roles_of() {
  local name roles
  while read -r name roles; do
    [ "$name" != "$1" ] || { echo "$roles"; return; }
  done < <(sed 's/#.*//' "$SITE/hosts")
  fail "there's no $1 in $SITE/hosts"
}

# describe: read the description of this machine from top to bottom. Each thing is dealt with when it's read.
describe() {
  local role
  for role in $ROLES; do
    [ -f "$SITE/roles/$role.sh" ] || fail "there's no role $role"
    # shellcheck disable=SC1090
    . "$SITE/roles/$role.sh"
  done
}

# finish: however we end, a run that isn't complete is taken back
finish() {
  if [ -n "$run" ] && [ "$(state_of "${run##*/}")" = running ]; then undo_run "${run##*/}" >&2 || true; disarm "${run##*/}"; fi
  rm -rf "$work"
}

[ $# = 1 ] || { [ "${1:-}" = pack ] && [ $# = 3 ]; } || { usage >&2; exit 2; }
HOST=${STOKE_HOST:-$(uname -n)}
work=$(mktemp -d)
trap finish EXIT
case $1 in
  plan | apply | confirm | undo | late | log | pull | status)
    [ "$(id -u)" = 0 ] || [ -n "$ROOT" ] || fail "only root can do that"
    [ "$1" = pull ] || [ "$1" = status ] || open_state ;;
esac
case $1 in
  plan | apply)
    [ "$1" = plan ] || recover strict
    ROLES=$(roles_of "$HOST")
    MODE=$1
    describe
    if [ "$MODE" = apply ]; then tell_all; end_run; fi
    summary
    [ "$MODE" = apply ] || [ "$changed" = 0 ] || exit 1 ;;
  confirm) confirm ;;
  undo)
    last=$(last_run)
    [[ $(state_of "$last") =~ ^(kept|waiting)$ ]] || fail "there's nothing to undo"
    disarm "$last"
    undo_run "$last" ;;
  late) recover patient ;;                 # the timer from arm() comes here
  log) show_runs ;;
  pack) make_order "$2" "$3" ;;
  order) read_order || exit 2; echo "version $VERSION" ;;
  pull) pull || exit 2 ;;
  status) cat "$STATE/status" 2>/dev/null || echo "$HOST version=0 result=never" ;;
  roles) roles_of "$HOST" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution install.sh
```bash
#!/bin/bash
# install.sh SOURCE SIGNERS: let this machine fetch its orders from the address SOURCE,
# and believe those that a key in the file SIGNERS has signed. After that, nobody needs to come here again.
set -euo pipefail
if [ $# != 2 ] || [ "$(id -u)" != 0 ]; then echo "usage: sudo ./install.sh SOURCE SIGNERS" >&2; exit 2; fi
signers=$(readlink -f "$2")
cd "$(dirname "$(readlink -f "$0")")"
umask 022
install -d /etc/stokehold
install -d -m 700 /var/lib/stokehold /var/lib/stokehold/versions
echo "$1" >/etc/stokehold/source
install -m 644 "$signers" /etc/stokehold/signers
rm -rf /var/lib/stokehold/versions/0
install -d /var/lib/stokehold/versions/0
cp -r stokehold lib site units /var/lib/stokehold/versions/0
chown -R root:root /var/lib/stokehold/versions/0
[ -e /var/lib/stokehold/current ] || ln -s versions/0 /var/lib/stokehold/current
ln -sf /var/lib/stokehold/current/stokehold /usr/local/sbin/stokehold
install -m 644 units/stokehold.service units/stokehold.timer /etc/systemd/system
systemctl daemon-reload
systemctl enable --quiet --now stokehold.timer
/usr/local/sbin/stokehold order
```
:::

:::solution lib/orders.sh
```bash
# shellcheck shell=bash disable=SC2153,SC2154
# Orders: one place makes them and signs them, and every server fetches them and makes up its own mind.
#
#   order          version, sum of the bundle, and when it runs out. Below that, the signature.
#   12.tar.gz      the bundle: this program and the description, everything a server needs

VERSIONS=$STATE/versions
SETTINGS=$ROOT/etc/stokehold            # source: where orders come from. signers: whose orders count.
PURPOSE=stokehold-order                 # so that a signature for something else is worth nothing here

# make_order FOLDER KEY: pack what's here, sign it, and only then show it
make_order() {
  local version=1 sum
  [ ! -e "$1/order" ] || version=$(($(awk '$1 == "version" { print $2 }' "$1/order") + 1))
  tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$HERE" -c stokehold lib site units |
    gzip -n >"$1/$version.tar.gz"
  sum=$(sha256sum <"$1/$version.tar.gz" | cut -d ' ' -f 1)
  printf 'version %s\nsum %s\nuntil %s\n' "$version" "$sum" "$(date -u -d "${STOKE_GOOD_FOR:-14 days}" +%s)" >"$work/order"
  ssh-keygen -q -Y sign -n "$PURPOSE" -f "$2" "$work/order"
  cat "$work/order" "$work/order.sig" >"$1/order.new"
  chmod 644 "$1/order.new" "$1/$version.tar.gz"
  mv "$1/order.new" "$1/order"
  echo "version $version is out"
}

get() { curl --fail --silent --show-error --connect-timeout 5 --max-time 60 --max-filesize "$2" --output "$3" "$(cat "$SETTINGS/source")/$1"; }

# read_order: fetch the order and check it. Sets VERSION, SUM and UNTIL, or says what's wrong and fails.
read_order() {
  get order 10000 "$work/signed" || return 1
  sed '/^-----BEGIN/,$d' "$work/signed" >"$work/order"
  sed -n '/^-----BEGIN/,$p' "$work/signed" >"$work/order.sig"
  ssh-keygen -q -Y verify -f "$SETTINGS/signers" -I admin -n "$PURPOSE" -s "$work/order.sig" <"$work/order" >/dev/null 2>&1 ||
    { echo "stokehold: nobody we trust has signed this order" >&2; return 1; }
  # only now do we look at what it says
  [[ $(tr '\n' ' ' <"$work/order") =~ ^version\ ([1-9][0-9]{0,8})\ sum\ ([0-9a-f]{64})\ until\ ([0-9]{1,12})\ $ ]] ||
    { echo "stokehold: this order makes no sense" >&2; return 1; }
  VERSION=${BASH_REMATCH[1]} SUM=${BASH_REMATCH[2]} UNTIL=${BASH_REMATCH[3]}
}

have_versions() { find "$VERSIONS" -mindepth 1 -maxdepth 1 -name '[0-9]*' -not -name '*.*' -printf '%f\n' 2>/dev/null | sort -n; }

# is_bad VERSION: it was taken back once, or it was cut off three times
is_bad() {
  local folder cut=0
  for folder in "$STATE"/runs/*; do
    [ "$(cat "$folder/version" 2>/dev/null)" = "$1" ] || continue
    case $(cat "$folder/state") in undone) return 0 ;; cut) cut=$((cut + 1)) ;; esac
  done
  [ "$cut" -ge 3 ]
}

best_version() {
  local version
  while read -r version; do
    is_bad "$version" || { echo "$version"; return; }
  done < <(have_versions | sort -rn)
}

# take_order: is there something new, and is it really what was signed?
take_order() {
  local newest new
  newest=$(have_versions | tail -n 1)
  read_order || return 1
  [ "$VERSION" -ge "${newest:-0}" ] ||
    { echo "stokehold: we have version $newest, and somebody sends us the old order $VERSION" >&2; return 1; }
  [ "$(date +%s)" -lt "$UNTIL" ] ||
    { echo "stokehold: the order ran out on $(date -u -d "@$UNTIL" +%F): is somebody holding back a newer one?" >&2; return 1; }
  [ "$VERSION" != "${newest:-0}" ] || return 0

  get "$VERSION.tar.gz" 50000000 "$work/bundle" || return 1
  [ "$(sha256sum <"$work/bundle" | cut -d ' ' -f 1)" = "$SUM" ] ||
    { echo "stokehold: the bundle isn't the one that was signed" >&2; return 1; }
  new=$VERSIONS/$VERSION.new
  rm -rf "$new" && mkdir -p "$new" && tar -xzf "$work/bundle" -C "$new" --no-same-owner || return 1
  # the new program has to show that it can fetch orders. Otherwise it would be the last one we ever get.
  [ "$("$new/stokehold" order 2>/dev/null)" = "version $VERSION" ] ||
    { echo "stokehold: the program in version $VERSION can't fetch orders" >&2; return 1; }
  sync -f "$new"
  mv -T "$new" "$VERSIONS/$VERSION"
  echo "got version $VERSION"
}

# pull: once every few minutes. Without a new order, the last good one still counts.
pull() {
  local best result=fine
  mkdir -p "$VERSIONS"
  exec {pulling}>"$STATE/pull.lock"
  flock -n "$pulling" || fail "another pull is still at work"
  if [ "$(state_of "$(last_run)")" = waiting ] && [ "$(date +%s)" -lt "$(cat "$STATE/runs/$(last_run)/until")" ]; then
    echo "run $(last_run) is still waiting to be confirmed"; return
  fi
  take_order || result="no-order"
  best=$(best_version)
  [ -n "$best" ] || fail "there's no version that works"
  ln -sfn "versions/$best" "$STATE/current.new"; mv -T "$STATE/current.new" "$STATE/current"
  STOKE_VERSION=$best "$VERSIONS/$best/stokehold" apply || result=failed
  printf '%s version=%s newest=%s result=%s at=%s\n' "$HOST" "$best" "$(have_versions | tail -n 1)" "$result" \
    "$(date -u +%FT%TZ)" >"$STATE/status.new"
  mv "$STATE/status.new" "$STATE/status"
  [ "$result" = fine ]
}
```
:::

:::solution lib/undo.sh
```bash
# shellcheck shell=bash disable=SC2034,SC2154
# The way back. Every run that changes something gets a folder, such as /var/lib/stokehold/runs/7:
#
#   undo     how to go back, one step on each line, written before the change is made
#   saved/   the files as they were
#   state    running (or dead), waiting (somebody has to confirm it), kept, undone, or cut (it had died)
#   until    when a waiting run goes back by itself, in seconds since 1970
#   version  of the description that it worked for

STATE=$ROOT/var/lib/stokehold
CAREFUL=${STOKE_CAREFUL:-120}           # seconds to confirm a careful change
run=''                                  # the folder of this run, as soon as there's one
armed=''

# open_state: one of us at a time
open_state() {
  mkdir -p "$STATE/runs"
  chmod 700 "$STATE"
  exec {lock}>"$STATE/lock"
  flock -w "${STOKE_PATIENCE:-60}" "$lock" || fail "somebody else is busy here"
}

last_run() { find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort -n | tail -n 1; }
state_of() { cat "$STATE/runs/$1/state" 2>/dev/null || echo running; }
set_state() { echo "$2" >"$STATE/runs/$1/state.new"; sync "$STATE/runs/$1/state.new"; mv "$STATE/runs/$1/state.new" "$STATE/runs/$1/state"; }

begin_run() {
  local number=$(($(last_run) + 1))
  run=$STATE/runs/$number
  mkdir -p "$run/saved"
  : >"$run/undo"
  echo "${STOKE_VERSION:-0}" >"$run/version"
  set_state "$number" running
}

# note WHAT HOW NAME: one step of the way back. It's on the disk before anything is changed.
note() { printf '%s\t%s\t%s\n' "$@" >>"$run/undo"; sync "$run/undo"; }

# save_path PATH: remember what's there now
save_path() {
  local copy kind
  copy=$run/saved/$(($(wc -l <"$run/undo") + 1))
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) note nothing - "$1"; return ;;
    directory) mkdir "$copy"; chown --reference="$ROOT$1" "$copy"; chmod --reference="$ROOT$1" "$copy" ;;
    *) cp -a --no-dereference "$ROOT$1" "$copy" ;;
  esac
  sync -f "$run"                        # first the copy, then the line that speaks of it
  note path "${copy##*/}" "$1"
}
save_service() { note service "$(systemctl is-active "$1" 2>/dev/null)/$(systemctl is-enabled "$1" 2>/dev/null)" "$1"; }

# put_back COPY PATH
put_back() {
  if [ -d "$1" ] && [ ! -L "$1" ]; then
    { [ -d "$2" ] || mkdir "$2"; } && chown --reference="$1" "$2" && chmod --reference="$1" "$2"
  else
    cp -a --no-dereference "$1" "$(dirname "$2")/.stokehold.back" && mv -T "$(dirname "$2")/.stokehold.back" "$2"
  fi
}

# undo_run NUMBER [STATE]: from the last step to the first. It may be stopped and started again at any time.
undo_run() {
  local folder=$STATE/runs/$1 what how name wrong=0
  local -A reload=()
  while IFS=$'\t' read -r what how name; do
    case $what in
      nothing)
        if [ -d "$ROOT$name" ] && [ ! -L "$ROOT$name" ]; then rmdir --ignore-fail-on-non-empty "$ROOT$name"
        else rm -f "$ROOT$name"; fi ;;
      path) put_back "$folder/saved/$how" "$ROOT$name" || { echo "stokehold: can't put $name back" >&2; return 1; } ;;
      service)
        [[ $how == active/* ]] || systemctl stop "$name" || true
        [[ $how == */enabled ]] || systemctl disable --quiet "$name" 2>/dev/null || true
        if [[ $how == */enabled ]]; then systemctl enable --quiet "$name"; fi
        if [[ $how == active/* ]]; then reload[$name]=1; fi ;;
      reload) if [ "$(systemctl is-active "$name")" = active ]; then reload[$name]=1; fi ;;
      stays) echo "    $name stays as it is now" ;;
    esac
  done < <(tac "$folder/undo")
  for name in "${!reload[@]}"; do
    systemctl reload-or-restart "$name" || { echo "stokehold: $name doesn't come back" >&2; wrong=1; }
  done
  set_state "$1" "${2:-undone}"
  echo "run $1 is undone"
  return "$wrong"
}

# recover: what did the last run leave behind?
recover() {
  local last; last=$(last_run)
  [ -n "$last" ] || return 0
  case $(state_of "$last") in
    running) echo "run $last never came to its end"; undo_run "$last" cut ;;
    waiting)
      if [ "$(date +%s)" -ge "$(cat "$STATE/runs/$last/until")" ]; then
        echo "nobody has confirmed run $last"; undo_run "$last"
      elif [ "$1" = strict ]; then
        fail "run $last is waiting: log in again, and then: stokehold confirm"
      fi ;;
  esac
}

# arm SECONDS: from now on, this run goes back by itself, even if we're dead by then
arm() {
  local number=${run##*/}
  disarm "$number"
  echo $(($(date +%s) + $1)) >"$run/until"
  systemd-run --quiet --collect --unit="stokehold-undo-$number" --on-active="$1" --timer-property=AccuracySec=1s \
    "$HERE/stokehold" late
  armed=yes
}
disarm() { systemctl stop "stokehold-undo-$1.timer" 2>/dev/null || true; }

# end_run: everything's done and healthy
end_run() {
  local number=${run##*/}
  [ -n "$run" ] || return 0
  if [ -z "$armed" ]; then set_state "$number" kept; return; fi
  arm "$CAREFUL"
  set_state "$number" waiting
  echo "run $number goes back in $CAREFUL seconds, unless you log in again and say: stokehold confirm"
}

# login_time: since when has this SSH login been there? On the console, it's now.
login_time() {
  local pid=$$ name age=0
  while [ "$pid" -gt 1 ]; do
    name=$(ps -o comm= -p "$pid")
    if [[ $name == sshd* ]]; then age=$(ps -o etimes= -p "$pid"); break; fi
    pid=$(ps -o ppid= -p "$pid"); pid=${pid// /}
  done
  echo $(($(date +%s) - age))
}

confirm() {
  local last; last=$(last_run)
  [ "$(state_of "$last")" = waiting ] || fail "nothing is waiting for you"
  # both times are whole seconds, so in case of doubt it's too early
  [ "$(login_time)" -gt $(($(stat -c %Y "$STATE/runs/$last/state") + 1)) ] ||
    fail "this login is older than the change, and proves nothing: open a new one"
  disarm "$last"
  set_state "$last" kept
  echo "run $last is kept"
}

show_runs() {
  local number
  while read -r number; do
    printf '%4d  %s  %-8s %s\n' "$number" "$(date -u -r "$STATE/runs/$number/undo" +%FT%TZ)" "$(state_of "$number")" \
      "$(grep -v '^reload' "$STATE/runs/$number/undo" | cut -f 3 | xargs | cut -c 1-60)"
  done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort -n)
}
```
:::

:::solution units/stokehold.service
```text
[Unit]
Description=Keep this machine the way it is described
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
ExecStart=/var/lib/stokehold/current/stokehold pull
# nobody sits in front of it, so a careful change gets more time
Environment=STOKE_CAREFUL=600
TimeoutStartSec=30min
```
:::

:::solution units/stokehold.timer
```text
[Unit]
Description=Fetch orders every few minutes

[Timer]
OnBootSec=1min
OnUnitInactiveSec=5min
# not all servers in the same second
RandomizedDelaySec=1min

[Install]
WantedBy=timers.target
```
:::

:::solution site/hosts
```text
# name     what it is
sparkbox   base source
web1       base web firewall
db1        base firewall
```
:::

:::solution site/roles/source.sh
```bash
# shellcheck shell=bash
# The place that orders come from: a web server with some files. It needs no secrets.
package nginx-light
dir /srv/orders owner=ubuntu:ubuntu
file /etc/nginx/sites-available/orders tells=nginx from=- <<'END'
server {
    listen 8000;
    root /srv/orders;
}
END
link /etc/nginx/sites-enabled/orders to=../sites-available/orders tells=nginx
service nginx
```
:::

:::solution tests/test_orders.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# Orders: who may give them, and what happens when they're wrong

# a source, a key, a server that knows both, and version 1 of a description
setup() {
  unset STOKE_SITE
  mkdir -p src orders disk/etc/stokehold
  cp -r "$HERE"/../{stokehold,lib,units} src
  mkdir -p src/site/roles; echo "web1 all" >src/site/hosts
  ssh-keygen -qt ed25519 -N '' -f key
  echo "admin $(cat key.pub)" >disk/etc/stokehold/signers
  echo "file://$PWD/orders" >disk/etc/stokehold/source
  version 'file /etc/x text=one'
}
# version ROLE: pack a new one
version() { echo "$1" >src/site/roles/all.sh; bash src/stokehold pack orders key; }
x() { cat disk/etc/x; }

test_a_new_order() {
  setup
  answers 0 stoke pull; has "got version 1" "$out"; same one "$(x)"
  version 'file /etc/x text=two'
  answers 0 stoke pull; same two "$(x)"
  answers 0 stoke pull; has "0 changed" "$out"
  answers 0 stoke status; has "web1 version=2 newest=2 result=fine" "$out"
  same versions/2 "$(readlink disk/var/lib/stokehold/current)"
}

test_the_same_folder_gives_the_same_bundle() {
  setup; version 'file /etc/x text=one'
  cmp orders/1.tar.gz orders/2.tar.gz
}

test_what_was_changed_by_hand_is_repaired_without_a_new_order() {
  setup; answers 0 stoke pull
  echo mine >disk/etc/x; rm orders/*
  answers 2 stoke pull                  # it says that there's no order, and still does its work
  same one "$(x)"
  answers 0 stoke status; has "result=no-order" "$out"
}

test_an_order_by_somebody_else() {
  setup; answers 0 stoke pull
  ssh-keygen -qt ed25519 -N '' -f mallory
  echo 'file /etc/x text=evil' >src/site/roles/all.sh; bash src/stokehold pack orders mallory
  answers 2 stoke pull; has "nobody we trust" "$out"; same one "$(x)"
}

test_an_order_that_was_changed() {
  setup; sed -i 's/^version 1/version 9/' orders/order
  answers 2 stoke order; has "nobody we trust" "$out"
}

test_a_signature_for_something_else() {
  setup; printf 'version 9\nsum %064d\nuntil 9999999999\n' 0 >mail
  ssh-keygen -q -Y sign -n file -f key mail; cat mail mail.sig >orders/order
  answers 2 stoke order; has "nobody we trust" "$out"
}

test_a_bundle_that_was_changed() {
  setup; version 'file /etc/x text=two'; cp orders/1.tar.gz orders/2.tar.gz
  answers 2 stoke pull; has "isn't the one that was signed" "$out"
  [ ! -e disk/var/lib/stokehold/versions/2 ]
}

test_an_old_order_is_refused() {
  setup; cp orders/order old
  version 'file /etc/x text=two'; answers 0 stoke pull
  cp old orders/order
  answers 2 stoke pull; has "the old order 1" "$out"; same two "$(x)"
}

test_an_order_runs_out() {
  setup; STOKE_GOOD_FOR='-1 day' version 'file /etc/x text=two'
  answers 2 stoke pull; has "ran out" "$out"
}

test_a_version_that_does_not_work_is_tried_once() {
  setup; answers 0 stoke pull
  version $'file /etc/x text=two\nhealthy "x" false 0'
  answers 2 stoke pull; has "undone" "$out"; same one "$(x)"
  answers 0 stoke pull; same one "$(x)"
  answers 0 stoke status; has "version=1 newest=2 result=fine" "$out"
  version 'file /etc/x text=three'
  answers 0 stoke pull; same three "$(x)"
}

test_a_version_that_was_cut_off_is_tried_again() {
  setup; answers 0 stoke pull
  version $'file /etc/x text=two\nstep die unless="test -e on" do="kill -9 $$"'
  for _ in 1 2 3; do
    stoke pull >log 2>&1 || true
    sleep 0.2                            # for what's left of it to end
  done
  stoke pull >log 2>&1 || true           # takes the third one back
  answers 0 stoke log; same 3 "$(grep -c cut <<<"$out")"
  answers 0 stoke pull; same one "$(x)"
  answers 0 stoke status; has "version=1 newest=2" "$out"
}

test_a_program_that_could_not_fetch_the_next_order() {
  setup; answers 0 stoke pull
  echo 'read_order() { return 1; }' >>src/lib/orders.sh; version 'file /etc/x text=two'
  answers 2 stoke pull; has "can't fetch orders" "$out"; same one "$(x)"
}

test_a_careful_change_waits_and_goes_back() {
  setup; answers 0 stoke pull
  version 'file /etc/x text=two careful=yes'
  STOKE_CAREFUL=1 answers 0 stoke pull; same two "$(x)"
  STOKE_CAREFUL=1 answers 0 stoke pull; has "waiting" "$out"
  sleep 1.2; answers 0 stoke late; same one "$(x)"
  answers 0 stoke pull; same one "$(x)"  # and version 2 isn't tried again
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
      - run: shellcheck -x stokehold install.sh lib/*.sh site/roles/*.sh tests/*.sh tests/fake/*
      - run: bash tests/run.sh
```
:::

## Self-check

- [ ] I can say what a signature proves, and name two attacks that work with a perfect signature
- [ ] I know why a signature has a purpose
- [ ] I know why the new program has to fetch the order itself before it's accepted
- [ ] I can explain why `undone` and `cut` are treated differently
- [ ] All 43 tests pass

> [!CHECK]
> Change a file on `web1` by hand, wait six minutes, and look again. Then put an old order on the web server, and find the complaint in `journalctl -u stokehold`.

Next: [F2.4: In waves](/tracks/linux-full-scale/f2-4-waves)
