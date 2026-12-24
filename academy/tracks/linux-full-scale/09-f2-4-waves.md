---
title: "F2.4: In waves"
group: "Level 2: Running (stokehold)"
summary: Bring a new version to one server first, look at it from outside, and only then to the others - so that the worst mistake breaks one machine and not all.
decks: [sysrecon-linux]
labs: [linux-hardening]
tags: [linux, bash, ssh, administration]
---
## What you'll build

```text
$ cd ~/stokehold
$ sed -i 's/Hello from/Good evening from/; s/grep -q Hello/grep -q evening/' site/roles/web.sh
$ ./stokehold roll /srv/orders ~/keys/orders
version 2
wave 1: web1
  web1 is fine
wave 2: web2 db1
  web2 is fine
  db1 is fine
version 2 is everywhere
```

One server gets the new version first. When it works there, the others get it. And when it doesn't, they never hear of it.

## What you'll learn

- why "it's tested" and "all health checks are green" aren't enough
- **waves**: a mistake may cost one server
- looking at a service from where its users are
- a key that can only ask how you are
- taking a version back that says it's fine

You need three machines beside `sparkbox` for the full picture. With one or two, take the others out of the list.

## Break it: everybody at once

Let's do it the way the last lesson ended, with all servers at the same time. A colleague wants to keep strangers off a page for the staff, and puts two lines in the wrong place:

```text
$ cp -r . ~/hurry; cd ~/hurry
$ sed -i 's/ 2     base/ 1     base/' site/hosts; rm site/watch
$ sed -i 's/server_tokens off;/&\n    allow 127.0.0.1;\n    deny all;/' site/roles/web.sh
$ STOKE_SOAK=0 ./stokehold roll /srv/orders ~/keys/orders
version 3
wave 1: web1 web2 db1
  web1 is fine
  web2 is fine
  db1 is fine
version 3 is everywhere
$ for h in web1 web2; do curl -s -o /dev/null -w "$h says %{http_code}\n" http://$h/; done
web1 says 403
web2 says 403
```

Every server says that it's fine. And nobody in the world can see the page.

The health check is `curl http://127.0.0.1`, and it's exactly the one that's still allowed. You could write a better check now. But the next mistake will be one that this check doesn't know, either. **There's always a mistake that your tests don't find.** So the question isn't only how to find it, but also: how much is broken by then?

## Step 1: an order has an address

The list of hosts gets a second column:

```text
# name     wave  what it is
sparkbox   -     base source
web1       1     base web firewall
web2       2     base web firewall
db1        2     base firewall
```

Which servers count is part of the order, and is signed with it:

```text
$ sed '/BEGIN/,$d' /srv/orders/order
version 4
sum 42ee6249233efbd3d99ef82c04660061657f9d41a75a1dada2ae011b6cee2c7b
until 1799353793
for all
```

During a rollout, the same version is signed again and again, with more names each time. First `for web1`, then `for web1 web2 db1`, and at the end `for all`. A server that isn't in the list does nothing:

```bash
if [[ $NAMES != *" all "* && $NAMES != *" $HOST "* ]]; then
  # not for us. If it was before, somebody has changed their mind.
  [ "$VERSION" != "${newest:-0}" ] || touch "$VERSIONS/$VERSION/withdrawn"
  return 0
fi
```

The second half is a gift from this design. If a server **was** in the list and isn't any more, the version has been withdrawn. So there's a way to take something back, even if the server itself thinks that all is well.

Why isn't it done with a command over SSH? Because a server that's off at this moment would miss it. The order lies there and waits.

## Step 2: how are you?

`roll` has to know how each server is. It asks over SSH, with a key that can do one thing. The description sets that up, on every machine:

```text
$ sed -n '/^# whoever/,$p' site/roles/base.sh
# whoever rolls out a new version may ask how we are, and nothing else
user stoker
dir /home/stoker/.ssh owner=stoker:stoker mode=700
file /home/stoker/.ssh/authorized_keys owner=stoker:stoker mode=600 \
  text="restrict,command=\"sudo /usr/local/sbin/stokehold answer\" $(cat "$SITE/files/roll.pub")"
file /etc/sudoers.d/stoker mode=440 check='visudo -cqf %' \
  text='stoker ALL=(root) NOPASSWD: /usr/local/sbin/stokehold answer'
```

Two locks behind each other. `authorized_keys` allows this key only this one command, and `sudo` allows this user only this one, too. Whoever steals the key can make a server fetch its orders a bit earlier.

```bash
# answer: somebody asks how we are, with a new login. So the way in is open, and a careful change can stay.
answer() {
  if [ "$(state_of "$(last_run)")" = waiting ]; then "$HERE/stokehold" confirm || true
  else "$HERE/stokehold" pull || true; fi >&2
  status
}
```

This solves a problem that was left open. Who confirms a careful change when nobody's sitting there? The question itself! It comes from outside, over a **new** login. If it gets through, the firewall and SSH are fine. If it doesn't, the timer runs out, and the server goes back.

So a broken firewall in a new version costs you nothing but ten minutes, on one machine.

## Step 3: is it good?

```bash
# host_is_good VERSION NAME: does it get there, does it stay there, and does it look right from outside?
host_is_good() {
  local line='no answer' end=$((SECONDS + ${STOKE_ROLL_TIME:-600}))
  while :; do
    line=$(ask "$2") || line="no answer: $(tail -n 1 "$work/$2.err")"
    case "$line " in
      *" version=$1 "*" result=fine "*" run=waiting "*) ;;      # the next time we ask, it's confirmed
      *" version=$1 "*" result=fine "*) break ;;
      *" newest=$1 "*) echo "  $2 has taken it back: $line"; return 1 ;;
    esac
    [ "$SECONDS" -lt "$end" ] || { echo "  $2 doesn't get there: $line"; return 1; }
    sleep "${STOKE_PAUSE:-2}"
  done
  sleep "${STOKE_SOAK:-60}"
  if [ -x "$SITE/watch" ] && ! line=$("$SITE/watch" "$2" "$(STOKE_HOST=$2 roles_of "$2")" 2>&1); then
    echo "  $2 says it's fine, but from outside: $line"; return 1
  fi
  echo "  $2 is fine"
}
```

Four things have to be true, one after the other: it gets there, nothing is waiting any more, it's still fine after a while, and it looks right **from outside**.

`STOKE_SOAK` is a minute by default. Some mistakes need time, such as a program that uses more and more memory. Large companies wait for hours between waves, or a whole day, so that every part of the world has had its busy time.

The look from outside is a program of its own, and it runs on the machine that rolls out:

```bash
#!/bin/bash
# watch HOST ROLES: what do people see who aren't on that machine? Whatever is printed ends up in the report.
set -euo pipefail
case " $2 " in *" web "*)
  page=$(curl -fsS --max-time 5 "http://$1/") || exit 1
  [[ $page == *"$1"* ]] || { echo "wrong page: $page"; exit 1; } ;;
esac
```

## Step 4: wave after wave

```bash
# wave_is_good VERSION NAME...: ask all of them at the same time
wave_is_good() {
  local version=$1 name bad=0; shift
  local -A pid=()
  for name in "$@"; do host_is_good "$version" "$name" >"$work/$name.say" & pid[$name]=$!; done
  for name in "$@"; do wait "${pid[$name]}" || bad=1; cat "$work/$name.say"; done
  return "$bad"
}
```

```bash
roll() {
  local version wave name
  local -a names seen=()
  exec {rolling}>"$1/.lock"
  flock -n "$rolling" || fail "somebody else is rolling out a version"
  version=$(pack_bundle "$1")
  echo "version $version"
  for wave in $(wave_list); do
    mapfile -t names < <(wave_names "$wave")
    seen+=("${names[@]}")
    sign_order "$1" "$2" "$version" "${seen[*]}"
    echo "wave $wave: ${names[*]}"
    wave_is_good "$version" "${names[@]}" && continue
    sign_order "$1" "$2" "$version" ""
    for name in "${seen[@]}"; do ask "$name" >/dev/null || true; done
    echo "stopped. Version $version is withdrawn, and nobody else has seen it."
    return 1
  done
  sign_order "$1" "$2" "$version" all
  echo "version $version is everywhere"
}
```

All servers of a wave are asked at the same time, each by a process of its own. `wait PID` gives the exit status of exactly that one. A `wait` without a number would always return 0, and one bad server would be overlooked.

Now the colleague's change again, with waves:

```text
$ sed -i 's/server_tokens off;/&\n    allow 127.0.0.1;\n    deny all;/' site/roles/web.sh
$ ./stokehold roll /srv/orders ~/keys/orders; echo "status $?"
version 5
wave 1: web1
  web1 says it's fine, but from outside: curl: (22) The requested URL returned error: 403
stopped. Version 5 is withdrawn, and nobody else has seen it.
status 1
$ for h in web1 web2; do curl -s -o /dev/null -w "$h says %{http_code}\n" http://$h/; done
web1 says 200
web2 says 200
```

`web1` was wrong for a few seconds, and has gone back. `web2` never knew.

```text
$ ssh web1 sudo stokehold status
web1 version=4 newest=5 result=fine at=2026-12-24T20:29:58Z run=kept
$ ssh web2 sudo stokehold status
web2 version=4 newest=4 result=fine at=2026-12-24T20:29:52Z run=kept
```

## Step 5: test it with three folders

Three machines, SSH, a web server: do you need all that for a test? In `tests/test_roll.sh`, a machine is a folder with a small disk and a small system, and this plays SSH:

```bash
  # plays ssh: the machine is a folder. One that's off has a file named off.
  cat >ssh <<R
[ ! -e $PWD/\$1/off ] || { echo "connection timed out" >&2; exit 255; }
STOKE_ROOT=$PWD/\$1/disk FAKE=$PWD/\$1/system STOKE_HOST=\$1 exec bash $HERE/../stokehold "\$2"
R
```

A machine that's switched off is a folder with a file called `off`. So you can test things that you'd rather not try with real servers:

```bash
test_the_first_wave_takes_it_back_and_nobody_else_sees_it() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh; answers 0 roll
  printf 'file /etc/x text=two\nhealthy "x" false 0\n' >src/site/roles/all.sh
  answers 1 roll; has "web1 has taken it back" "$out"; hasnt "wave 2" "$out"
  same "one one one" "$(all_x)"
  for h in web2 db1; do [ ! -e $h/disk/var/lib/stokehold/versions/2 ]; done
}
```

## Which server goes first?

The first wave should be one that would hurt least, **and** one that has real work to do. A test server that nobody uses finds almost nothing. A good choice is one of ten web servers behind a load balancer: real visitors, and 90% of them don't notice.

And the first wave should contain one of every kind. In our list, `db1` is in the second wave, so a mistake in its role is found there, with `web2` already on the new version.

## Practice

**1.** `db1` is switched off for repairs, and it's in wave 2. What does `roll` do, and is that right?

:::answer
It waits for ten minutes and stops, and withdraws the version from everybody, even though nothing is wrong with it. That's strict, but the program can't know whether the server is off or whether the new version has cut it off. You know. Write `-` in its second column until it's back. When it's in the list again, it gets the newest version by itself.
:::

**2.** While you're rolling out version 9, there's an emergency, and a colleague wants to roll out version 10. What happens?

:::answer
`flock` refuses it: "somebody else is rolling out a version". Stop the first one with Ctrl+C. Then version 9 is still signed for the first wave, and it's withdrawn for them as soon as version 10 is signed: the servers in wave 1 take 10, and the others never saw 9. But the lock only works for people on the same machine. If several people roll out from different ones, it has to be in a place they share.
:::

**3.** After the first wave, you have to press a key before it goes on. Would that be better?

:::answer
It sounds safe. In practice, people press the key without looking, because it was fine the last fifty times. A machine that looks at the same three things every time is better at this. Spend the time on a better `watch`. A person is needed for the decision to **start**, and when something is strange.
:::

**4.** Two versions change a database in a way that the older program can't read. Which promise of this lesson no longer holds?

:::answer
That there's a way back. During a rollout, old and new programs run side by side, and both use the same data. So every change has to work with the version before it. Split it: first a version that can read both, then one that writes the new form, and later one that forgets the old. [Changing a table while everybody's using it](/tracks/databases-full-scale) is a lesson of its own.
:::

## The files

Make the program executable with `chmod +x site/watch`.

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
# shellcheck source=lib/roll.sh
. "$HERE/lib/roll.sh"

usage() {
  cat <<'END'
usage: stokehold COMMAND [WORD...]

  plan     what differs from the description, and what would be done about it?
  apply    make this machine the way it's described
  confirm  the last run was a careful one, and I can still log in: keep it
  undo     take the last run back
  log      all runs, and what became of them
  roles    the parts of the description that this machine has

  roll FOLDER KEY   make this folder a new version, and bring it to all machines, wave by wave
  renew FOLDER KEY  sign the newest order again, before it runs out
  order             fetch the order and check who signed it
  pull              fetch the order, and do what the newest good version says
  status            how the last pull went, on one line
  answer            pull now, confirm what is waiting, and then status: for roll

plan answers 0 when there's nothing to do, 1 when there is, and 2 when it couldn't find out.
apply answers 0 when everything is as described now, and 2 when it isn't. Then all is as it was before.
END
}

fail() { echo "stokehold: $*" >&2; exit 2; }

# roles_of HOST: the line in the list of hosts, without the name and the wave
roles_of() {
  local name roles
  while read -r name _ roles; do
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

[ $# = 1 ] || { [[ ${1:-} =~ ^(roll|renew)$ ]] && [ $# = 3 ]; } || { usage >&2; exit 2; }
HOST=${STOKE_HOST:-$(uname -n)}
work=$(mktemp -d)
trap finish EXIT
case $1 in
  plan | apply | confirm | undo | late | log | pull | status | answer)
    [ "$(id -u)" = 0 ] || [ -n "$ROOT" ] || fail "only root can do that"
    [[ $1 =~ ^(pull|status|answer)$ ]] || open_state ;;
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
  roll) roll "$2" "$3" || exit 1 ;;
  renew) renew "$2" "$3" ;;
  order) read_order || exit 2; echo "version $VERSION" ;;
  pull) pull || exit 2 ;;
  status) status ;;
  answer) answer ;;
  roles) roles_of "$HOST" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution lib/orders.sh
```bash
# shellcheck shell=bash disable=SC2153,SC2154
# Orders: one place makes them and signs them, and every server fetches them and makes up its own mind.
#
#   order          version, sum of the bundle, when it runs out, and who it's for. Below that, the signature.
#   12.tar.gz      the bundle: this program and the description, everything a server needs

VERSIONS=$STATE/versions
SETTINGS=$ROOT/etc/stokehold            # source: where orders come from. signers: whose orders count.
PURPOSE=stokehold-order                 # so that a signature for something else is worth nothing here

# pack_bundle FOLDER: pack what's here, print its version
pack_bundle() {
  local version=1
  [ ! -e "$1/order" ] || version=$(($(awk '$1 == "version" { print $2 }' "$1/order") + 1))
  tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$HERE" -c stokehold lib site units |
    gzip -n >"$1/$version.tar.gz"
  chmod 644 "$1/$version.tar.gz"
  echo "$version"
}

# sign_order FOLDER KEY VERSION NAMES: from now on, this version counts for these machines ("all" is everybody)
sign_order() {
  local sum
  sum=$(sha256sum <"$1/$3.tar.gz" | cut -d ' ' -f 1)
  rm -f "$work/order.sig"
  printf 'version %s\nsum %s\nuntil %s\nfor %s\n' "$3" "$sum" "$(date -u -d "${STOKE_GOOD_FOR:-14 days}" +%s)" "$4" >"$work/order"
  ssh-keygen -q -Y sign -n "$PURPOSE" -f "$2" "$work/order"
  cat "$work/order" "$work/order.sig" >"$1/order.new"
  chmod 644 "$1/order.new"
  mv "$1/order.new" "$1/order"
}

get() { curl --fail --silent --show-error --connect-timeout 5 --max-time 60 --max-filesize "$2" --output "$3" "$(cat "$SETTINGS/source")/$1"; }

# read_order: fetch the order and check it. Sets VERSION, SUM, UNTIL and NAMES, or says what's wrong and fails.
read_order() {
  get order 10000 "$work/signed" || return 1
  sed '/^-----BEGIN/,$d' "$work/signed" >"$work/order"
  sed -n '/^-----BEGIN/,$p' "$work/signed" >"$work/order.sig"
  ssh-keygen -q -Y verify -f "$SETTINGS/signers" -I admin -n "$PURPOSE" -s "$work/order.sig" <"$work/order" >/dev/null 2>&1 ||
    { echo "stokehold: nobody we trust has signed this order" >&2; return 1; }
  # only now do we look at what it says
  [[ $(tr '\n' ' ' <"$work/order") =~ ^version\ ([1-9][0-9]{0,8})\ sum\ ([0-9a-f]{64})\ until\ ([0-9]{1,12})\ for\ ([A-Za-z0-9._\ -]*)\ $ ]] ||
    { echo "stokehold: this order makes no sense" >&2; return 1; }
  VERSION=${BASH_REMATCH[1]} SUM=${BASH_REMATCH[2]} UNTIL=${BASH_REMATCH[3]} NAMES=" ${BASH_REMATCH[4]} "
}

have_versions() { find "$VERSIONS" -mindepth 1 -maxdepth 1 -name '[0-9]*' -not -name '*.*' -printf '%f\n' 2>/dev/null | sort -n; }

# is_bad VERSION: it was withdrawn, or taken back once, or it was cut off three times
is_bad() {
  local folder cut=0
  [ ! -e "$VERSIONS/$1/withdrawn" ] || return 0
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
  if [[ $NAMES != *" all "* && $NAMES != *" $HOST "* ]]; then
    # not for us. If it was before, somebody has changed their mind.
    [ "$VERSION" != "${newest:-0}" ] || touch "$VERSIONS/$VERSION/withdrawn"
    return 0
  fi
  [ "$VERSION" != "${newest:-0}" ] || { rm -f "$VERSIONS/$VERSION/withdrawn"; return 0; }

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

status() {
  local line; line=$(cat "$STATE/status" 2>/dev/null) || line="$HOST version=0 newest=0 result=never"
  echo "$line run=$(state_of "$(last_run)")"
}

# answer: somebody asks how we are, with a new login. So the way in is open, and a careful change can stay.
answer() {
  if [ "$(state_of "$(last_run)")" = waiting ]; then "$HERE/stokehold" confirm || true
  else "$HERE/stokehold" pull || true; fi >&2
  status
}
```
:::

:::solution lib/roll.sh
```bash
# shellcheck shell=bash disable=SC2154
# One version for all machines, but not at the same time. The list of hosts says who's in which wave.

wave_list() { awk '{ sub(/#.*/, "") } NF && $2 != "-" { print $2 }' "$SITE/hosts" | sort -nu; }
wave_names() { awk -v w="$1" '{ sub(/#.*/, "") } NF && $2 == w { print $1 }' "$SITE/hosts"; }

ask() { ${STOKE_SSH:-ssh -o BatchMode=yes -o ConnectTimeout=5 -l stoker} "$1" answer </dev/null 2>"$work/$1.err"; }

# host_is_good VERSION NAME: does it get there, does it stay there, and does it look right from outside?
host_is_good() {
  local line='no answer' end=$((SECONDS + ${STOKE_ROLL_TIME:-600}))
  while :; do
    line=$(ask "$2") || line="no answer: $(tail -n 1 "$work/$2.err")"
    case "$line " in
      *" version=$1 "*" result=fine "*" run=waiting "*) ;;      # the next time we ask, it's confirmed
      *" version=$1 "*" result=fine "*) break ;;
      *" newest=$1 "*) echo "  $2 has taken it back: $line"; return 1 ;;
    esac
    [ "$SECONDS" -lt "$end" ] || { echo "  $2 doesn't get there: $line"; return 1; }
    sleep "${STOKE_PAUSE:-2}"
  done
  sleep "${STOKE_SOAK:-60}"
  if [ -x "$SITE/watch" ] && ! line=$("$SITE/watch" "$2" "$(STOKE_HOST=$2 roles_of "$2")" 2>&1); then
    echo "  $2 says it's fine, but from outside: $line"; return 1
  fi
  echo "  $2 is fine"
}

# wave_is_good VERSION NAME...: ask all of them at the same time
wave_is_good() {
  local version=$1 name bad=0; shift
  local -A pid=()
  for name in "$@"; do host_is_good "$version" "$name" >"$work/$name.say" & pid[$name]=$!; done
  for name in "$@"; do wait "${pid[$name]}" || bad=1; cat "$work/$name.say"; done
  return "$bad"
}

roll() {
  local version wave name
  local -a names seen=()
  exec {rolling}>"$1/.lock"
  flock -n "$rolling" || fail "somebody else is rolling out a version"
  version=$(pack_bundle "$1")
  echo "version $version"
  for wave in $(wave_list); do
    mapfile -t names < <(wave_names "$wave")
    seen+=("${names[@]}")
    sign_order "$1" "$2" "$version" "${seen[*]}"
    echo "wave $wave: ${names[*]}"
    wave_is_good "$version" "${names[@]}" && continue
    sign_order "$1" "$2" "$version" ""
    for name in "${seen[@]}"; do ask "$name" >/dev/null || true; done
    echo "stopped. Version $version is withdrawn, and nobody else has seen it."
    return 1
  done
  sign_order "$1" "$2" "$version" all
  echo "version $version is everywhere"
}

renew() {
  local version names
  version=$(awk '$1 == "version" { print $2 }' "$1/order")
  names=$(sed -n 's/^for //p' "$1/order")
  sign_order "$1" "$2" "$version" "$names"
  echo "version $version is signed again"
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

last_run() { find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort -n | tail -n 1; }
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

:::solution site/files/roll.pub
```text
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIDysN4KDooPfwdRKghwFSJosOotnvXjNZeIvVEeJqfhd roll@sparkbox
```
:::

:::solution site/hosts
```text
# name     wave  what it is
sparkbox   -     base source
web1       1     base web firewall
web2       2     base web firewall
db1        2     base firewall
```
:::

:::solution site/roles/base.sh
```bash
# shellcheck shell=bash
# What every machine has
user ada groups=adm
dir /home/ada/.ssh owner=ada:ada mode=700
file /home/ada/.ssh/authorized_keys from=ada.pub owner=ada:ada mode=600

file /etc/sysctl.d/60-local.conf tells=systemd-sysctl from=- <<'END'
net.ipv4.conf.all.log_martians = 1
END

file /etc/motd text="This is $HOST ($ROLES). Changes by hand will be undone: see stokehold."

# whoever rolls out a new version may ask how we are, and nothing else
user stoker
dir /home/stoker/.ssh owner=stoker:stoker mode=700
file /home/stoker/.ssh/authorized_keys owner=stoker:stoker mode=600 \
  text="restrict,command=\"sudo /usr/local/sbin/stokehold answer\" $(cat "$SITE/files/roll.pub")"
file /etc/sudoers.d/stoker mode=440 check='visudo -cqf %' \
  text='stoker ALL=(root) NOPASSWD: /usr/local/sbin/stokehold answer'
```
:::

:::solution site/watch
```bash
#!/bin/bash
# watch HOST ROLES: what do people see who aren't on that machine? Whatever is printed ends up in the report.
set -euo pipefail
case " $2 " in *" web "*)
  page=$(curl -fsS --max-time 5 "http://$1/") || exit 1
  [[ $page == *"$1"* ]] || { echo "wrong page: $page"; exit 1; } ;;
esac
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# tests/run.sh [WORD]: run every function called test_* in tests/test_*.sh, or only those with WORD
# in their name. Each test gets a process, an empty folder, and a small disk and system of its own.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)

same() { [ "$1" = "$2" ] || { diff <(echo "$1") <(echo "$2") | sed 's/^/    /'; return 1; }; }
has() { [[ $2 == *"$1"* ]] || { printf '    "%s" is missing in:\n%s\n' "$1" "$2"; return 1; }; }
hasnt() { [[ $2 != *"$1"* ]] || { printf '    "%s" is in:\n%s\n' "$1" "$2"; return 1; }; }

if [ "${1:-}" = --one ]; then
  export STOKE_ROOT=$PWD/disk STOKE_SITE=$PWD/site FAKE=$PWD/system STOKE_HOST=web1 STOKE_PAUSE=0
  export STOKE_PATH=$HERE/fake:$PATH STOKE_OWNER
  STOKE_OWNER=$(id -un):$(id -gn)
  mkdir -p disk/etc system site/{roles,files}
  echo "web1 1 all" >site/hosts
  # shellcheck disable=SC2317,SC2329  # the tests call these
  stoke() { bash "$HERE/../stokehold" "$@"; }
  # shellcheck disable=SC2317,SC2329
  role() { cat >site/roles/all.sh; }
  # answers STATUS COMMAND...: it has to end with this status. What it says is in $out.
  # shellcheck disable=SC2317,SC2329
  answers() { local s=0 want=$1; shift; out=$("$@" 2>&1) || s=$?; [ "$s" = "$want" ] || { echo "    status $s, not $want: $out"; return 1; }; }
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

chmod +x "$HERE"/fake/*                # the actors have to be programs
good=0 bad=0
for file in "$HERE"/test_*.sh; do
  while read -r name; do
    [[ $name == *"${1:-}"* ]] || continue
    folder=$(mktemp -d)
    if (cd "$folder" && bash "$HERE/run.sh" --one "$file" "$name" </dev/null) >"$folder.log" 2>&1; then
      good=$((good + 1))
    else
      bad=$((bad + 1)); echo "FAILED  $name"; cat "$folder.log"
    fi
    rm -rf "$folder" "$folder.log"
  done < <(sed -n 's/^\(test_[a-z0-9_]*\)().*/\1/p' "$file")
done
echo "$good passed, $bad failed"
[ "$bad" = 0 ]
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
  mkdir -p src/site/roles; echo "web1 1 all" >src/site/hosts
  ssh-keygen -qt ed25519 -N '' -f key
  echo "admin $(cat key.pub)" >disk/etc/stokehold/signers
  echo "file://$PWD/orders" >disk/etc/stokehold/source
  version 'file /etc/x text=one'
}
# version ROLE: pack a new one
version() { echo "$1" >src/site/roles/all.sh; pack "${2:-all}" key; }
# pack NAMES KEY: a new version for these machines, and we don't wait to see how they are
pack() { (cd src && bash -c '. ./stokehold status >/dev/null; sign_order "$1" "$2" "$(pack_bundle "$1")" "$3"' - ../orders "../$2" "$1"); }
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
  echo 'file /etc/x text=evil' >src/site/roles/all.sh; pack all mallory
  answers 2 stoke pull; has "nobody we trust" "$out"; same one "$(x)"
}

test_an_order_that_was_changed() {
  setup; sed -i 's/^version 1/version 9/' orders/order
  answers 2 stoke order; has "nobody we trust" "$out"
}

test_a_signature_for_something_else() {
  setup; printf 'version 9\nsum %064d\nuntil 9999999999\nfor all\n' 0 >mail
  ssh-keygen -q -Y sign -n file -f key mail; cat mail mail.sig >orders/order
  answers 2 stoke order; has "nobody we trust" "$out"
}

test_a_bundle_that_was_changed() {
  setup; version 'file /etc/x text=two'; cp orders/1.tar.gz orders/2.tar.gz
  answers 2 stoke pull; has "isn't the one that was signed" "$out"
  [ ! -e disk/var/lib/stokehold/versions/2 ]
}

test_an_order_for_others() {
  setup; answers 0 stoke pull
  version 'file /etc/x text=two' 'web2 web3'
  answers 0 stoke pull; same one "$(x)"
  [ ! -e disk/var/lib/stokehold/versions/2 ]
}

test_a_version_that_is_withdrawn() {
  setup; answers 0 stoke pull
  version 'file /etc/x text=two' web1; answers 0 stoke pull; same two "$(x)"
  (cd src && bash -c '. ./stokehold status >/dev/null; sign_order ../orders ../key 2 ""')
  answers 0 stoke pull; same one "$(x)"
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

:::solution tests/test_roll.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# Waves: three machines, each with a disk and a system of its own

setup() {
  unset STOKE_SITE STOKE_HOST
  export STOKE_SOAK=0 STOKE_ROLL_TIME=8 STOKE_SSH="bash $PWD/ssh" STOKE_PAUSE=0.2
  mkdir orders src; cp -r "$HERE"/../{stokehold,lib,units} src; mkdir -p src/site/roles
  printf 'web1 1 all\nweb2 2 all\ndb1 2 all\n' >src/site/hosts
  ssh-keygen -qt ed25519 -N '' -f key
  for h in web1 web2 db1; do
    mkdir -p $h/disk/etc/stokehold $h/system
    echo "admin $(cat key.pub)" >$h/disk/etc/stokehold/signers
    echo "file://$PWD/orders" >$h/disk/etc/stokehold/source
  done
  # plays ssh: the machine is a folder. One that's off has a file named off.
  cat >ssh <<R
[ ! -e $PWD/\$1/off ] || { echo "connection timed out" >&2; exit 255; }
STOKE_ROOT=$PWD/\$1/disk FAKE=$PWD/\$1/system STOKE_HOST=\$1 exec bash $HERE/../stokehold "\$2"
R
}
all_x() { cat web1/disk/etc/x web2/disk/etc/x db1/disk/etc/x 2>&1 | sed 's/.*No such.*/none/' | paste -sd ' '; }
roll() { bash src/stokehold roll orders key; }

test_wave_after_wave() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh
  answers 0 roll
  same "version 1
wave 1: web1
  web1 is fine
wave 2: web2 db1
  web2 is fine
  db1 is fine
version 1 is everywhere" "$out"
  same "one one one" "$(all_x)"
}

test_the_first_wave_takes_it_back_and_nobody_else_sees_it() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh; answers 0 roll
  printf 'file /etc/x text=two\nhealthy "x" false 0\n' >src/site/roles/all.sh
  answers 1 roll; has "web1 has taken it back" "$out"; hasnt "wave 2" "$out"
  same "one one one" "$(all_x)"
  for h in web2 db1; do [ ! -e $h/disk/var/lib/stokehold/versions/2 ]; done
}

test_wrong_only_from_outside() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh; answers 0 roll
  echo 'file /etc/x text=two' >src/site/roles/all.sh
  printf '#!/bin/sh\ngrep one %s/$1/disk/etc/x || { echo "not one"; exit 1; }\n' "$PWD" >src/site/watch; chmod +x src/site/watch
  answers 1 roll; has "web1 says it's fine, but from outside: not one" "$out"
  same "one one one" "$(all_x)"         # web1 had it, and has gone back
}

test_a_machine_that_is_off_stops_the_wave() {
  setup; touch web1/off; echo 'file /etc/x text=one' >src/site/roles/all.sh
  STOKE_ROLL_TIME=0 answers 1 roll; has "web1 doesn't get there: no answer: connection timed out" "$out"
  same "none none none" "$(all_x)"
}

test_a_careful_change_is_confirmed_by_the_next_question() {
  setup; echo 'file /etc/x text=one careful=yes' >src/site/roles/all.sh
  answers 0 roll; has "everywhere" "$out"
  answers 0 bash ssh db1 answer; has "run=kept" "$out"
}

test_signed_again() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh; answers 0 roll
  before=$(sed -n 's/^until //p' orders/order)
  STOKE_GOOD_FOR='30 days' answers 0 bash src/stokehold renew orders key
  [ "$(sed -n 's/^until //p' orders/order)" -gt "$before" ]
  same "for all" "$(grep ^for orders/order)"
  answers 0 bash ssh web1 answer; has "result=fine" "$out"
}
```
:::

:::solution tests/test_want.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The heart: order, mistakes, and what's printed

test_from_top_to_bottom_and_it_stops_at_the_first_failure() {
  role <<'R'
file /etc/one text=1
package no-such-package
file /etc/three text=3
R
  answers 2 stoke apply
  has "package no-such-package couldn't be changed" "$out"
  has "Unable to locate" "$out"
  same "" "$(ls disk/etc)"              # and what was done before it is taken back
}

test_a_plan_changes_nothing() {
  role <<'R'
dir /etc/a
file /etc/a/b text=1
link /etc/c to=a
service nginx
R
  answers 1 stoke plan
  has "4 would change, 0 fine" "$out"
  same "" "$(ls -A disk/etc)"
  [ ! -e system/log ]
}

test_a_change_that_changes_nothing_is_a_mistake() {
  role <<<"step typo unless='grep -q swappiness=10 disk/etc/s' do='echo swappiness = 10 >>disk/etc/s'"
  answers 2 stoke apply
  has "step typo still isn't as described" "$out"
}

test_words_it_does_not_know() {
  role <<<'file /etc/x text=1 mod=600'
  answers 2 stoke plan; has "what's 'mod=600'?" "$out"
  role <<<'service nginx state=maybe'
  answers 2 stoke plan; has "state= is on or off" "$out"
}

test_only_the_roles_of_this_machine() {
  printf 'web1 1 base web # comment\ndb1  2 base\n' >site/hosts
  echo 'file /etc/base text="$HOST"' >site/roles/base.sh
  echo 'file /etc/web text=1' >site/roles/web.sh
  answers 0 stoke apply; same "disk/etc/base disk/etc/web" "$(echo disk/etc/*)"
  rm disk/etc/*
  STOKE_HOST=db1 answers 0 stoke apply; same "disk/etc/base" "$(echo disk/etc/*)"
  same db1 "$(cat disk/etc/base)"
  STOKE_HOST=nobody answers 2 stoke apply; has "there's no nobody" "$out"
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
      - run: shellcheck -x stokehold install.sh lib/*.sh site/watch site/roles/*.sh tests/*.sh tests/fake/*
      - run: bash tests/run.sh
```
:::

## Self-check

- [ ] I can name a mistake that a health check on the server itself can't find
- [ ] I know why the names of the servers are part of the signed order
- [ ] I can explain why a question over SSH is a good answer for the dead man's switch
- [ ] I know what `wait` without a number returns
- [ ] All 51 tests pass

> [!CHECK]
> Roll out a web page that says something wrong. One server shows it for a few seconds, `roll` ends with status 1, and the others have never seen it.

Next: [F2.5: For months](/tracks/linux-full-scale/f2-5-for-months)
