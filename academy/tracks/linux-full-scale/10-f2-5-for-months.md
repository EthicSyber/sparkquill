---
title: "F2.5: For months"
group: "Level 2: Running (stokehold)"
summary: Full disks, changes by hand, a pause at three in the morning, numbers for the monitoring, and a test that lives through a bad year in ten seconds.
decks: [sysrecon-linux]
labs: [linux-log-hunt]
tags: [linux, bash, administration, monitoring]
---
## What you'll build

```text
$ cd ~/stokehold
$ bash tests/storm.sh 7
seed 7: 80 steps, 19 versions, 23 kills, 10 orders by Mallory: fine
```

That was a bad year for one server: new versions, broken versions, a colleague who changes files by hand, power cuts at random moments, a source that's down, and Mallory. After each of these, the server had to be right again.

And one command answers the question that you'll ask every morning:

```text
$ ./stokehold fleet; echo "status $?"
        web1 version=1 newest=1 result=fine at=2026-12-24T20:31:14Z drift=1 run=kept
        web2 version=1 newest=1 result=fine at=2026-12-24T20:31:14Z drift=0 run=kept
LOOK    db1 no answer: ssh: connect to host db1 port 22: Connection refused
status 1
```

## What you'll learn

- what a program leaves behind when it's stopped at a bad moment
- telling a **new** change from **drift**
- why silence has to be an alarm
- deleting old things without forgetting something important
- testing with chance: a story from a seed, and a rule that always has to hold

## Break it: a full disk

Disks get full. It's not a question of whether. What does `stokehold` do then? A tiny disk with a page on it, and a new version of the page:

```text
$ for i in 1 2 3; do sudo STOKE_SITE=$HOME/smallsite ~/before/stokehold apply 2>&1 | grep -v '^    [-+]'; done
file /mnt/small/page
stokehold: file /mnt/small/page couldn't be changed
    cat: /home/ubuntu/smallsite/files/page: No space left on device
cp: error writing '/mnt/small/.stokehold.back': No space left on device
stokehold: can't put /mnt/small/page back
run 3 never came to its end
cp: error writing '/mnt/small/.stokehold.back': No space left on device
stokehold: can't put /mnt/small/page back
run 3 never came to its end
cp: error writing '/mnt/small/.stokehold.back': No space left on device
stokehold: can't put /mnt/small/page back
$ sudo ls -Al /mnt/small | cut -c 1-99
total 64
-rw------- 1 root root 24576 Dec 24 20:31 .stokehold.8syt2V
-rw------- 1 root root     0 Dec 24 20:31 .stokehold.back
-rw-r--r-- 1 root root 40000 Dec 24 20:31 page
```

The page is still whole, since `mv` never came. That's the good news. Now look at the rest:

1. The first run leaves **half a file** behind, and the disk is fuller than before.
2. It wants to go back. For that, it copies the old page, and there's no room for the copy, either. So it can't.
3. Every later run finds a run that never came to its end, wants to take that back first, and fails at the same place. **This server will never do anything again**, not even when the next version would bring a smaller page.

And the old page was there all the time! Nothing had to be put back.

I didn't plan this one. I wanted to show you point 1, and then I saw the other two in the output. The way back is code that runs only when something has gone wrong already. That's why it has to need less than the way forward: less room, fewer programs, fewer things that work.

Two changes make it right. `file_make` removes its half file, whatever happens:

```bash
file_make() {
  local new
  find "$(dirname "$ROOT$1")" -maxdepth 1 -type f -name '.stokehold.??????' -delete     # from a run that was killed
  new=$(mktemp "$(dirname "$ROOT$1")/.stokehold.XXXXXX")     # only for us, until it's complete
  leftover=$new                                              # not local: the trap comes after the function
  trap 'rm -f "$leftover"' EXIT                              # if the disk is full, for example
  file_text >"$new"
  [ -z "$(opt check)" ] || bash -c "${O[check]//%/$new}" >&2 || { rm "$new"; return 1; }
  chown "$(opt owner "$NOBODY")" "$new"
  chmod "$(opt mode 644)" "$new"
  sync "$new"
  mv -T "$new" "$ROOT$1"
}
```

The trap does it when something fails. After a `kill -9` there's no trap, so the next run cleans up first. It deletes only names that `mktemp` could have made for us.

And the way back cleans up before it starts, and writes only what isn't there:

```bash
# put_back COPY PATH: it has to work on a full disk, too. So first throw away what we've left behind,
# and don't write anything that's there already.
put_back() {
  find "$(dirname "$2")" -maxdepth 1 -name '.stokehold.*' ! -type d -delete
  if [ -d "$1" ] && [ ! -L "$1" ]; then
    { [ -d "$2" ] || mkdir "$2"; } && chown --reference="$1" "$2" && chmod --reference="$1" "$2"
  elif ! same_thing "$1" "$2"; then
    cp -a --no-dereference "$1" "$(dirname "$2")/.stokehold.back" && mv -T "$(dirname "$2")/.stokehold.back" "$2"
  fi
}
```

```text
$ for i in 1 2; do sudo STOKE_SITE=$HOME/smallsite ./stokehold apply 2>&1 | grep -v '^    [-+]'; done
run 3 never came to its end
run 3 is undone
file /mnt/small/page
stokehold: file /mnt/small/page couldn't be changed
    cat: /home/ubuntu/smallsite/files/page: No space left on device
run 4 is undone
file /mnt/small/page
stokehold: file /mnt/small/page couldn't be changed
    cat: /home/ubuntu/smallsite/files/page: No space left on device
run 5 is undone
$ sudo ls -A /mnt/small
page
```

It still can't write the page, and says so. But nothing's left over, and it's ready for the next version.

## Step 1: new, or drift?

A run changes something for one of two reasons. Either there's a new version, or somebody has changed the machine. The first is what you wanted. The second is news:

```text
$ ssh web1 sudo stokehold log | cut -c 1-99
   1  2026-12-24T20:30:13Z  version 1   new    kept     user ada /home/ada/.ssh /home/ada/.ssh/auth
   2  2026-12-24T20:30:40Z  version 1   drift  kept     /etc/nginx/sites-available/web
```

This is called **drift**. A version that was applied before shouldn't find anything to do. If it does, somebody has worked by hand, or a package has changed a file, or an attacker was here. `sootprint` from level 1 would ask the same question.

The program repairs it either way. But the counter is in the status (`drift=1`), and a server that drifts every night has a story to tell. Often there's a second program that wants the same file to be different.

## Step 2: leave it alone for a while

It's three in the morning, the web page is slow, and you're trying other settings on `web1` by hand. Every five minutes, your changes are gone.

People then do `systemctl disable stokehold.timer`. And in the morning, nobody switches it on again. Half a year later, that server is the only one with an old hole. So offer something better:

```text
$ ssh web1 "sudo stokehold pause 60 'looking for the slow page'"
paused until 2026-12-24T21:31:16Z: ubuntu: looking for the slow page
$ ssh web1 sudo systemctl start stokehold; ssh web1 sudo stokehold status
web1 version=1 newest=1 result=paused at=2026-12-24T20:31:17Z drift=1 run=kept
```

```bash
# paused: has somebody asked for quiet, and is that time not over yet?
paused() {
  local until why
  [ -e "$STATE/pause" ] || return 1
  read -r until why <"$STATE/pause"
  if [ "$(date +%s)" -ge "$until" ]; then rm "$STATE/pause"; return 1; fi
  echo "paused until $(date -u -d "@$until" +%FT%TZ): $why"
}
```

A pause has a **reason** and an **end**. You know this from the exceptions in F1.2: whatever is made for a moment has to go away by itself, because nobody will remember it.

## Step 3: silence is an alarm

`stokehold` could send a mail when something fails. But what if it doesn't run at all? If the timer is off, the disk is full or the server has crashed, there's no mail. **No news looks exactly like good news.**

So it doesn't report failures. It reports success, with a time:

```bash
# report BEST RESULT: how it went, for people and for machines
report() {
  local now; now=$(date +%s)
  printf '%s version=%s newest=%s result=%s at=%s drift=%s\n' "$HOST" "$1" "$(have_versions | tail -n 1)" "$2" \
    "$(date -u -d "@$now" +%FT%TZ)" "$(grep -lx drift "$STATE"/runs/*/why 2>/dev/null | wc -l)" >"$STATE/status.new"
  mv "$STATE/status.new" "$STATE/status"
  [ "$2" != fine ] || echo "$now" >"$STATE/fine_at"
  mkdir -p "$ROOT/var/lib/prometheus/node-exporter"
  { echo "# TYPE stokehold_version gauge"
    echo "stokehold_version $1"
    echo "# TYPE stokehold_last_fine_seconds gauge"
    echo "stokehold_last_fine_seconds $(cat "$STATE/fine_at" 2>/dev/null || echo 0)"
  } >"$STATE/metrics.new"
  chmod 644 "$STATE/metrics.new"
  mv "$STATE/metrics.new" "$ROOT/var/lib/prometheus/node-exporter/stokehold.prom"
}
```

```text
$ ssh web1 cat /var/lib/prometheus/node-exporter/stokehold.prom; date +%s
# TYPE stokehold_version gauge
stokehold_version 1
# TYPE stokehold_last_fine_seconds gauge
stokehold_last_fine_seconds 1798144277
1798144278
```

That's the format of Prometheus, a widely used monitoring system. Its agent on each server reads the files in this folder. The rule for the alarm is then one line, and it doesn't care **why** things went wrong:

```text
time() - stokehold_last_fine_seconds > 3600
```

A value that stands still is the alarm. It covers a full disk, a timer that's off, an order that ran out, and mistakes that nobody has thought of yet.

`fleet` does the same without any monitoring. It asks all servers, and an answer that doesn't come is shown at the front, together with those that are behind:

```bash
# fleet: one line for each machine, and a word in front if somebody should look. No answer is news, too.
fleet() {
  local name line newest=0 bad=0
  local -a names
  mapfile -t names < <(awk '{ sub(/#.*/, "") } NF && $2 != "-" { print $1 }' "$SITE/hosts")
  for name in "${names[@]}"; do
    { ask "$name" || echo "$name no answer: $(tail -n 1 "$work/$name.err")"; } >"$work/$name.say" &
  done
  wait
  for name in "${names[@]}"; do
    line=$(grep -o ' version=[0-9]*' "$work/$name.say") || continue
    [ "${line#*=}" -le "$newest" ] || newest=${line#*=}
  done
  for name in "${names[@]}"; do
    line=$(cat "$work/$name.say")
    case $line in
      *" version=$newest "*" result=fine "*) echo "        $line" ;;
      *) echo "LOOK    $line"; bad=1 ;;
    esac
  done
  return "$bad"
}
```

## Step 4: clean up, but don't forget

Every run gets a folder, and every version is unpacked. After a year, that would be thousands. So old ones have to go. My first version was the obvious one: keep the last 20 runs, and delete the rest.

Can you see what's wrong with it? Let's take the condition out, and ask the tests:

```text
$ cp -r . ~/forget; sed -i 's/^    \[ .*-ge "$1" \] || rm -rf "${STATE/    rm -rf "${STATE/; s/head -n -20/head -n -5/' ~/forget/lib/orders.sh
$ diff lib/orders.sh ~/forget/lib/orders.sh
139,140c139,140
<     [ "$(cat "$STATE/runs/$number/version" 2>/dev/null || echo 0)" -ge "$1" ] || rm -rf "${STATE:?}/runs/${number:?}"
<   done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort -n | head -n -20)
---
>     rm -rf "${STATE:?}/runs/${number:?}"
>   done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort -n | head -n -5)
$ bash ~/forget/tests/run.sh forgotten
FAILED  test_old_things_go_and_what_is_bad_is_not_forgotten
    status 2, not 0: file /etc/x
    -6
    +two
stokehold: x doesn't work
run 8 is undone
0 passed, 1 failed
```

Runs aren't only history. `is_bad` looks at them to know which version was taken back. When the run is deleted, the version isn't bad any more, and the server tries it **again**, and breaks its web page again, weeks later and for no visible reason.

```bash
# tidy BEST: keep the best version, the one before, and all newer ones. Keep the last 20 runs, and every
# run of a version that isn't older than the best: they're what is_bad knows about it.
tidy() {
  local number before=''
  for number in $(have_versions); do
    if [ "$number" -lt "$1" ] && ! is_bad "$number"; then before=$number; fi
  done
  for number in $(have_versions); do
    [ "$number" -ge "$1" ] || [ "$number" = "$before" ] || rm -rf "${VERSIONS:?}/${number:?}"
  done
  while read -r number; do
    [ "$(cat "$STATE/runs/$number/version" 2>/dev/null || echo 0)" -ge "$1" ] || rm -rf "${STATE:?}/runs/${number:?}"
  done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort -n | head -n -20)
}
```

Before you delete something because it's old, ask who still reads it.

## Step 5: a year in ten seconds

All tests so far check something that somebody has thought of. The mistakes that hurt are combinations: a kill in the middle of a repair, just after a bad version, while the source is down. Nobody writes that test by hand. So let chance write the story:

```bash
for ((step = 1; step <= steps; step++)); do
  case $((RANDOM % 10)) in
    0 | 1) publish key; good=$version kills=0; story "version $version" ;;
    2) publish key "healthy 'x' 'echo $((version + 1)) >>$PWD/tries; false' 0"; kills=0 may[$version]=1; story "version $version, a bad one" ;;
    3 | 4) echo "by hand" >disk/etc/x; story "somebody changes the file" ;;
    5 | 6 | 7)
      [ "$kills" -lt 2 ] || continue     # after three, it gives up on a version, even on a good one
      kills=$((kills + 1)); [ -z "${may[$version]-}" ] || may[$version]=$((may[$version] + 1))
      at=$((RANDOM % 700 + 1)); story "kill -9 before command $at"
      { KILL_AT=$at BASH_ENV=$HERE/kill_at.sh pull; } 2>/dev/null; sleep 0.05; continue ;;
    8) cp orders/order o; publish mallory; version=$((version - 1)); story "Mallory gives an order"; pull; cp o orders/order; check; continue ;;
    9) mv orders away; story "the source is down"; pull; mv away orders
       [ "$(cat disk/etc/x)" != "by hand" ] || wrong "nothing was repaired"; continue ;;
  esac
  pull; pull; check
done
```

The second half is as important: **a rule that always has to hold.** Whatever has happened, after two quiet runs, this must be true:

```bash
check() {
  [ "$(cat disk/etc/x)" = "v$good" ] || wrong "x is $(cat disk/etc/x), not v$good"
  [ "$(cat system/active/app)" = "v$good" ] || wrong "the service doesn't know about v$good"
  # a bad version is tried once, and once more after each kill
  while read -r count number; do [ "$count" -le "${may[$number]}" ] || wrong "version $number was tried $count times"; done < <(sort tries | uniq -c)
}
```

The file is right, the service **knows** about it, and no bad version was tried too often.

`RANDOM=$seed` makes the story repeatable. If seed 4711 fails, it fails tomorrow, too, and on your colleague's machine. Without that, a random test is only a source of bad moods.

Is it any good? A test that never fails proves nothing. So take out the line from F2.2 that writes down who has to be told:

```text
$ cp -r . ~/noreload; sed -i 's/{ note reload - "${O\[tells\]}"; \(TOLD.*\); }/\1/' ~/noreload/lib/want.sh
$ diff lib/want.sh ~/noreload/lib/want.sh
54c54
<   [ -z "$(opt tells)" ] || { note reload - "${O[tells]}"; TOLD+=("${O[tells]}"); }
---
>   [ -z "$(opt tells)" ] || TOLD+=("${O[tells]}")
$ bash ~/noreload/tests/storm.sh 3
seed 3, step 8: the service doesn't know about v1
  1  somebody changes the file
  2  somebody changes the file
  3  kill -9 before command 317
  4  somebody changes the file
  5  somebody changes the file
  6  somebody changes the file
  7  somebody changes the file
  8  version 2, a bad one
web1: 0 changed, 2 fine
```

It's found after a few steps, with the whole story that led there: the power went out between the file and the reload.

And now the honest part. I ran the storm on the version that forgets, too, with eight different seeds, and it found **nothing**. A bad version has to stay the newest one for a long time before its run is deleted, and in this story, a better one comes too soon. The small test with 25 changes by hand found it at once. You need both. Chance finds what you haven't thought of, and only a thoughtful test finds what chance rarely does.

## How do the well-known tools do it?

You've built a small version of something that exists many times. Now you can read their manuals with different eyes:

| Tool | How it reaches the servers | What's described | What's different |
|---|---|---|---|
| **Ansible** | push, over SSH | YAML, and modules in Python | nothing to install on the servers. Drift is seen only at the next push |
| **Puppet**, **Chef** | pull, every 30 minutes | a language of its own, Ruby | a central server with certificates and reports |
| **Salt** | an open connection to a master | YAML | very fast answers from thousands of machines |
| **NixOS** | either | the **whole** system | every version is a complete system, and going back is choosing the old one at the start |
| **Images** (cloud, containers) | new machines | a recipe for an image | nothing is ever changed. Machines are thrown away and replaced |

What none of the first three has by itself is the dead man's switch and the way back for files. You know now why you'd want them, and you can add them.

What `stokehold` lacks: secrets, facts that one server needs to know about another, thousands of ready-made parts, and other systems than Debian and Ubuntu. For your own five servers, it may be enough. For a company, take one of the others. You'll know what to look for.

## Practice

**1.** The order runs out after 14 days. Write the timer on `sparkbox` that signs it again. What speaks against it?

:::answer
A service with `ExecStart=.../stokehold renew /srv/orders /home/ada/keys/orders`, once a day, does it. But then the key has to be on a machine that's always on, without a passphrase. Whoever gets into that machine can give orders to all servers. A middle way: a second key that may only extend the time, and not change the version. For that, the servers would need to tell the two keys apart: `-I renewer` with a line of its own in `signers`, and a rule that this name is accepted only if version and sum are the ones they have.
:::

**2.** `web1` shows `drift` every night at about 6:25, always for the same file. How do you find out who it is?

:::answer
That's the time of `apt-daily-upgrade.timer`, so a package that's updated or restarted is the first suspect. Look at `journalctl --since 06:20 --until 06:30`. If that doesn't help, let the kernel watch: `sudo auditctl -w /etc/nginx/sites-available/web -p wa -k who`, and the next day, `sudo ausearch -k who -i` shows the program and the user.
:::

**3.** Add a kind of step to the storm: the disk of the state folder is full for one run. What do you have to change, and what should the rule say?

:::solution One way to do it
```bash
9) # nothing can be written for one run
   chmod 500 disk/var/lib/stokehold/runs; story "nothing can be written"; pull
   chmod 700 disk/var/lib/stokehold/runs; continue ;;
```

Without root and a small disk, a folder that can't be written to is a good actor for "No space left on device". The error is another one, but it comes at the same places. The rule doesn't change. During that run, nothing may be changed that can't be taken back, and after the next two quiet runs, everything is right again.
:::

**4.** All servers have the same mistake in `stokehold` itself, and `pull` fails before it fetches anything. Which parts of this level protect you, and what remains?

:::answer
The new program has to fetch the order once before it's accepted (F2.3), and the first wave would show the mistake on one machine (F2.4). What remains is a mistake that shows later, for example on 1 January, or when the 10,000th run comes. For that, you need a way in that doesn't depend on `stokehold`: your own SSH login. Never let a tool manage the last key that could repair it.
:::

## The files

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
  pause MINUTES WHY   leave this machine alone for a while
  roles    the parts of the description that this machine has

  roll FOLDER KEY   make this folder a new version, and bring it to all machines, wave by wave
  renew FOLDER KEY  sign the newest order again, before it runs out
  fleet             how are all of them? Answers 1 if one of them needs somebody.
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

[ $# = 1 ] || { [[ ${1:-} =~ ^(roll|renew|pause)$ ]] && [ $# = 3 ]; } || { usage >&2; exit 2; }
HOST=${STOKE_HOST:-$(uname -n)}
work=$(mktemp -d)
trap finish EXIT
case $1 in
  plan | apply | confirm | undo | late | log | pull | status | answer | pause)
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
  pause) pause "$2" "$3" ;;
  fleet) fleet || exit 1 ;;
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

# paused: has somebody asked for quiet, and is that time not over yet?
paused() {
  local until why
  [ -e "$STATE/pause" ] || return 1
  read -r until why <"$STATE/pause"
  if [ "$(date +%s)" -ge "$until" ]; then rm "$STATE/pause"; return 1; fi
  echo "paused until $(date -u -d "@$until" +%FT%TZ): $why"
}
pause() {
  [[ $1 =~ ^[1-9][0-9]{0,3}$ ]] || fail "how many minutes?"
  echo "$(($(date +%s) + $1 * 60)) ${SUDO_USER:-$(id -un)}: $2" >"$STATE/pause"
  paused
}

# report BEST RESULT: how it went, for people and for machines
report() {
  local now; now=$(date +%s)
  printf '%s version=%s newest=%s result=%s at=%s drift=%s\n' "$HOST" "$1" "$(have_versions | tail -n 1)" "$2" \
    "$(date -u -d "@$now" +%FT%TZ)" "$(grep -lx drift "$STATE"/runs/*/why 2>/dev/null | wc -l)" >"$STATE/status.new"
  mv "$STATE/status.new" "$STATE/status"
  [ "$2" != fine ] || echo "$now" >"$STATE/fine_at"
  mkdir -p "$ROOT/var/lib/prometheus/node-exporter"
  { echo "# TYPE stokehold_version gauge"
    echo "stokehold_version $1"
    echo "# TYPE stokehold_last_fine_seconds gauge"
    echo "stokehold_last_fine_seconds $(cat "$STATE/fine_at" 2>/dev/null || echo 0)"
  } >"$STATE/metrics.new"
  chmod 644 "$STATE/metrics.new"
  mv "$STATE/metrics.new" "$ROOT/var/lib/prometheus/node-exporter/stokehold.prom"
}

# tidy BEST: keep the best version, the one before, and all newer ones. Keep the last 20 runs, and every
# run of a version that isn't older than the best: they're what is_bad knows about it.
tidy() {
  local number before=''
  for number in $(have_versions); do
    if [ "$number" -lt "$1" ] && ! is_bad "$number"; then before=$number; fi
  done
  for number in $(have_versions); do
    [ "$number" -ge "$1" ] || [ "$number" = "$before" ] || rm -rf "${VERSIONS:?}/${number:?}"
  done
  while read -r number; do
    [ "$(cat "$STATE/runs/$number/version" 2>/dev/null || echo 0)" -ge "$1" ] || rm -rf "${STATE:?}/runs/${number:?}"
  done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort -n | head -n -20)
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
  if paused; then report "$(best_version)" paused; return; fi
  take_order || result="no-order"
  best=$(best_version)
  [ -n "$best" ] || fail "there's no version that works"
  ln -sfn "versions/$best" "$STATE/current.new"; mv -T "$STATE/current.new" "$STATE/current"
  if STOKE_VERSION=$best "$VERSIONS/$best/stokehold" apply; then echo "$best" >"$STATE/applied"; else result=failed; fi
  report "$best" "$result"
  tidy "$best"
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

# fleet: one line for each machine, and a word in front if somebody should look. No answer is news, too.
fleet() {
  local name line newest=0 bad=0
  local -a names
  mapfile -t names < <(awk '{ sub(/#.*/, "") } NF && $2 != "-" { print $1 }' "$SITE/hosts")
  for name in "${names[@]}"; do
    { ask "$name" || echo "$name no answer: $(tail -n 1 "$work/$name.err")"; } >"$work/$name.say" &
  done
  wait
  for name in "${names[@]}"; do
    line=$(grep -o ' version=[0-9]*' "$work/$name.say") || continue
    [ "${line#*=}" -le "$newest" ] || newest=${line#*=}
  done
  for name in "${names[@]}"; do
    line=$(cat "$work/$name.say")
    case $line in
      *" version=$newest "*" result=fine "*) echo "        $line" ;;
      *) echo "LOOK    $line"; bad=1 ;;
    esac
  done
  return "$bad"
}
```
:::

:::solution lib/things.sh
```bash
# shellcheck shell=bash disable=SC2154  # `work` comes from want.sh
# The kinds of things that a description can talk about

ROOT=${STOKE_ROOT:-}                    # for tests: a folder that plays the whole disk
NOBODY=${STOKE_OWNER:-root:root}        # who owns a file when the description doesn't say

for kind in dir file link gone user package service step; do
  eval "$kind() { want $kind \"\$@\"; }"
done

# what_is PATH: a word for what's there
what_is() { if [ -L "$1" ]; then echo link; else stat -c %F "$1" 2>/dev/null || echo nothing; fi; }

# rights_diff PATH DEFAULTMODE: owner and mode
rights_diff() {
  local now goal
  now=$(stat -c '%U:%G %a' "$1")
  goal="$(opt owner "$NOBODY") $(opt mode "$2")"
  [ "$now" = "$goal" ] || echo "$now -> $goal"
}

# ---------------------------------------------------------------- dir PATH [owner=USER:GROUP] [mode=755]
knows dir "owner mode"
dir_diff() {
  case $(what_is "$ROOT$1") in
    nothing) echo "new folder" ;;
    directory) rights_diff "$ROOT$1" 755 ;;
    *) echo "there's a $(what_is "$ROOT$1") in the way" >&2; return 1 ;;
  esac
}
dir_make() {
  [ -d "$ROOT$1" ] || mkdir -m 700 "$ROOT$1"
  chown "$(opt owner "$NOBODY")" "$ROOT$1"
  chmod "$(opt mode 755)" "$ROOT$1"
}

# ---------------------- file PATH from=FILE|text=TEXT|from=- [owner=USER:GROUP] [mode=644] [secret=yes]
#                      [check=COMMAND]: is the new file fine? % is its name
knows file "from text owner mode secret check"
file_text() {
  case ${O[from]-none} in
    -) cat "$work/text" ;;
    none) printf '%s\n' "${O[text]?needs from= or text=}" ;;
    *) cat "$SITE/files/${O[from]}" ;;
  esac
}
file_diff() {
  local kind
  file_text >"$work/goal"
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) echo "new file, $(wc -l <"$work/goal") lines" ;;
    "regular file" | "regular empty file")
      if cmp -s "$ROOT$1" "$work/goal"; then :
      elif [ "$(opt secret)" = yes ]; then echo "different, and secret"
      else diff -U 0 "$ROOT$1" "$work/goal" | sed -n '3,$ { /^[-+]/p }' || true; fi
      rights_diff "$ROOT$1" 644 ;;
    *) echo "there's a $kind in the way" >&2; return 1 ;;
  esac
}
file_make() {
  local new
  find "$(dirname "$ROOT$1")" -maxdepth 1 -type f -name '.stokehold.??????' -delete     # from a run that was killed
  new=$(mktemp "$(dirname "$ROOT$1")/.stokehold.XXXXXX")     # only for us, until it's complete
  leftover=$new                                              # not local: the trap comes after the function
  trap 'rm -f "$leftover"' EXIT                              # if the disk is full, for example
  file_text >"$new"
  [ -z "$(opt check)" ] || bash -c "${O[check]//%/$new}" >&2 || { rm "$new"; return 1; }
  chown "$(opt owner "$NOBODY")" "$new"
  chmod "$(opt mode 644)" "$new"
  sync "$new"
  mv -T "$new" "$ROOT$1"
}

# ------------------------------------------------------------------------------------ link PATH to=GOAL
knows link "to"
link_diff() {
  local kind now
  : "${O[to]?needs to=}"
  kind=$(what_is "$ROOT$1")
  case $kind in
    nothing) echo "new link to ${O[to]}" ;;
    link) now=$(readlink "$ROOT$1"); [ "$now" = "${O[to]}" ] || echo "$now -> ${O[to]}" ;;
    *) echo "there's a $kind in the way" >&2; return 1 ;;
  esac
}
link_make() {
  local new
  new=$(dirname "$ROOT$1")/.stokehold.$$
  ln -sfn "${O[to]}" "$new"
  mv -T "$new" "$ROOT$1"
}

# ------------------------------------------------------------- gone PATH: a file, a link or an empty folder
knows gone ""
gone_diff() { [ "$(what_is "$ROOT$1")" = nothing ] || echo "remove the $(what_is "$ROOT$1")"; }
gone_make() { if [ "$(what_is "$ROOT$1")" = directory ]; then rmdir "$ROOT$1"; else rm "$ROOT$1"; fi; }

# ------------------------------------------------------ user NAME [shell=PATH] [home=PATH] [groups=A,B]
knows user "shell home groups"
user_diff() {
  local line group mine groups
  if ! line=$(getent passwd "$1"); then echo "new user"; return; fi
  [ "$(opt shell "${line##*:}")" = "${line##*:}" ] || echo "shell ${line##*:} -> ${O[shell]}"
  mine=" $(id -Gn "$1") "
  groups=$(opt groups)
  for group in ${groups//,/ }; do
    [[ $mine == *" $group "* ]] || echo "also in group $group"
  done
}
user_make() {
  if ! getent passwd "$1" >/dev/null; then
    useradd --create-home --shell "$(opt shell /bin/bash)" ${O[home]:+--home-dir "${O[home]}"} "$1"
  fi
  [ -z "${O[shell]-}" ] || usermod --shell "${O[shell]}" "$1"
  [ -z "${O[groups]-}" ] || usermod --append --groups "${O[groups]}" "$1"
}

# ------------------------------------------------------------------------- package NAME [state=on|off]
knows package "state"
package_diff() {
  local now
  now=$(dpkg-query -W -f '${db:Status-Status}' "$1" 2>/dev/null) || now=none
  case $(opt state on)/$now in
    on/installed | off/none | off/not-installed | off/config-files) ;;
    on/*) echo "install it" ;;
    off/*) echo "remove it" ;;
    *) echo "state= is on or off" >&2; return 1 ;;
  esac
}
package_make() {
  local apt=(apt-get -qq -o DPkg::Lock::Timeout=120 -o Dpkg::Options::=--force-confold)
  export DEBIAN_FRONTEND=noninteractive
  if [ "$(opt state on)" = off ]; then "${apt[@]}" remove "$1"; return; fi
  apt-cache show "$1" >/dev/null 2>&1 || "${apt[@]}" update
  "${apt[@]}" install --no-install-recommends "$1"
}

# --------------------------------------- service UNIT [state=on|off]: runs now, and after the next start
knows service "state"
service_diff() {
  local now later
  now=$(systemctl is-active "$1" 2>/dev/null) || true
  later=$(systemctl is-enabled "$1" 2>/dev/null) || true
  case $(opt state on) in
    on)
      [ "$now" = active ] || echo "$now -> active"
      [[ $later =~ ^(enabled|static|generated|indirect|alias)$ ]] || echo "$later -> enabled" ;;
    off)
      [ "$now" = inactive ] || [ "$now" = failed ] || echo "$now -> inactive"
      [[ $later != enabled ]] || echo "$later -> disabled" ;;
    *) echo "state= is on or off" >&2; return 1 ;;
  esac
}
service_make() {
  if [ "$(opt state on)" = on ]; then systemctl enable --quiet --now "$1"
  else systemctl disable --quiet --now "$1"; fi
}

# --------------------------------- step NAME unless=TEST do=COMMAND: for what the other kinds can't do
knows step "unless do"
step_diff() { bash -c "${O[unless]?needs unless=}" >&2 || echo "do: ${O[do]?needs do=}"; }
step_make() { bash -euo pipefail -c "${O[do]}"; }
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
#   why      new (this version is new here) or drift (somebody or something has changed the machine)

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
  if [ "$(cat "$STATE/applied" 2>/dev/null)" = "${STOKE_VERSION:-0}" ]; then echo drift; else echo new; fi >"$run/why"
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

# same_thing A B: is it the same already, with owner and rights?
same_thing() {
  [ "$(what_is "$2")" = "$(what_is "$1")" ] && [ "$(stat -c '%U %G %a' "$1")" = "$(stat -c '%U %G %a' "$2")" ] || return 1
  if [ -L "$1" ]; then [ "$(readlink "$1")" = "$(readlink "$2")" ]; else cmp -s "$1" "$2"; fi
}

# put_back COPY PATH: it has to work on a full disk, too. So first throw away what we've left behind,
# and don't write anything that's there already.
put_back() {
  find "$(dirname "$2")" -maxdepth 1 -name '.stokehold.*' ! -type d -delete
  if [ -d "$1" ] && [ ! -L "$1" ]; then
    { [ -d "$2" ] || mkdir "$2"; } && chown --reference="$1" "$2" && chmod --reference="$1" "$2"
  elif ! same_thing "$1" "$2"; then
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
    printf '%4d  %s  version %-3s %-5s  %-8s %s\n' "$number" "$(date -u -r "$STATE/runs/$number/undo" +%FT%TZ)" \
      "$(cat "$STATE/runs/$number/version")" "$(cat "$STATE/runs/$number/why")" "$(state_of "$number")" \
      "$(grep -v '^reload' "$STATE/runs/$number/undo" | cut -f 3 | xargs | cut -c 1-60)"
  done < <(find "$STATE/runs" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort -n)
}
```
:::

:::solution tests/storm.sh
```bash
#!/bin/bash
# tests/storm.sh [SEED] [STEPS]: a bad year for one machine, in a minute. The same seed gives the same year.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
seed=${1:-1} steps=${2:-80}
RANDOM=$seed
chmod +x "$HERE"/fake/*
place=$(mktemp -d); trap 'rm -rf "${place:?}"' EXIT; cd "$place"
STOKE_OWNER=$(id -un):$(id -gn)
export STOKE_OWNER STOKE_ROOT=$PWD/disk FAKE=$PWD/system STOKE_HOST=web1 STOKE_PATH=$HERE/fake:$PATH STOKE_PAUSE=0

mkdir -p orders disk/etc/stokehold system/{active,enabled} src/site/roles
cp -r "$HERE"/../{stokehold,lib,units} src
echo "web1 1 all" >src/site/hosts
ssh-keygen -qt ed25519 -N '' -f key; ssh-keygen -qt ed25519 -N '' -f mallory
echo "admin $(cat key.pub)" >disk/etc/stokehold/signers
echo "file://$PWD/orders" >disk/etc/stokehold/source
touch system/enabled/app tries

version=0 good=0 kills=0
declare -A may=()                      # how often each bad version may be tried
story() { printf '%3d  %s\n' "$step" "$*" >>story; }
wrong() { echo "seed $seed, step $step: $*"; tail -n 12 story; tail -n 8 last; exit 1; }
publish() {                             # publish KEY LINE...: one more version
  version=$((version + 1)); printf '%s\n' "file /etc/x tells=app text=v$version" "service app" "${@:2}" >src/site/roles/all.sh
  (cd src; bash -c '. ./stokehold status >/dev/null; v=$(pack_bundle ../orders); sign_order ../orders "../$1" "$v" all' - "$1")
}
pull() { bash "$HERE/../stokehold" pull >last 2>&1 || true; }
check() {
  [ "$(cat disk/etc/x)" = "v$good" ] || wrong "x is $(cat disk/etc/x), not v$good"
  [ "$(cat system/active/app)" = "v$good" ] || wrong "the service doesn't know about v$good"
  # a bad version is tried once, and once more after each kill
  while read -r count number; do [ "$count" -le "${may[$number]}" ] || wrong "version $number was tried $count times"; done < <(sort tries | uniq -c)
}

step=0; publish key; good=1; pull; check
for ((step = 1; step <= steps; step++)); do
  case $((RANDOM % 10)) in
    0 | 1) publish key; good=$version kills=0; story "version $version" ;;
    2) publish key "healthy 'x' 'echo $((version + 1)) >>$PWD/tries; false' 0"; kills=0 may[$version]=1; story "version $version, a bad one" ;;
    3 | 4) echo "by hand" >disk/etc/x; story "somebody changes the file" ;;
    5 | 6 | 7)
      [ "$kills" -lt 2 ] || continue     # after three, it gives up on a version, even on a good one
      kills=$((kills + 1)); [ -z "${may[$version]-}" ] || may[$version]=$((may[$version] + 1))
      at=$((RANDOM % 700 + 1)); story "kill -9 before command $at"
      { KILL_AT=$at BASH_ENV=$HERE/kill_at.sh pull; } 2>/dev/null; sleep 0.05; continue ;;
    8) cp orders/order o; publish mallory; version=$((version - 1)); story "Mallory gives an order"; pull; cp o orders/order; check; continue ;;
    9) mv orders away; story "the source is down"; pull; mv away orders
       [ "$(cat disk/etc/x)" != "by hand" ] || wrong "nothing was repaired"; continue ;;
  esac
  pull; pull; check
done
echo "seed $seed: $steps steps, $version versions, $(grep -c kill story) kills, $(grep -c Mallory story) orders by Mallory: fine"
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

test_a_pause_that_ends_by_itself() {
  setup; answers 0 stoke pull; echo mine >disk/etc/x
  answers 0 stoke pause 30 "looking for the leak"
  answers 0 stoke pull; has "looking for the leak" "$out"; same mine "$(x)"
  answers 0 stoke status; has "result=paused" "$out"
  sed -i 's/^[0-9]*/1/' disk/var/lib/stokehold/pause
  answers 0 stoke pull; same one "$(x)"
}

test_new_or_drift() {
  setup; answers 0 stoke pull; echo mine >disk/etc/x; answers 0 stoke pull
  answers 0 stoke log
  has "version 1   new" "$out"; has "version 1   drift" "$out"
  answers 0 stoke status; has "drift=1" "$out"
}

test_numbers_for_the_monitoring() {
  setup; answers 0 stoke pull; prom=disk/var/lib/prometheus/node-exporter/stokehold.prom
  has "stokehold_version 1" "$(cat $prom)"; fine=$(grep '^stokehold_last_fine' $prom)
  sleep 1; mv orders/order hidden; answers 2 stoke pull
  has "$fine" "$(cat $prom)"            # it stands still, and that's the alarm
}

test_old_things_go_and_what_is_bad_is_not_forgotten() {
  setup; answers 0 stoke pull
  version $'file /etc/x text=two\nhealthy "x" "echo >>'"$PWD"$'/tries; false" 0'
  answers 2 stoke pull
  for i in $(seq 25); do echo "$i" >disk/etc/x; answers 0 stoke pull; done
  same 1 "$(wc -l <tries)"
  version 'file /etc/x text=three'; answers 0 stoke pull; answers 0 stoke pull
  [ "$(find disk/var/lib/stokehold/runs -mindepth 1 -maxdepth 1 | wc -l)" -le 21 ]
  same "1 3" "$(find disk/var/lib/stokehold/versions -mindepth 1 -maxdepth 1 -printf '%f\n' | sort | paste -sd ' ')"
}

test_nothing_is_left_when_a_file_cannot_be_written() {
  setup; version 'file /etc/x text=two check="false"'
  answers 2 stoke pull
  touch disk/etc/.stokehold.abcdef       # from a kill -9
  version 'file /etc/x text=three'; answers 0 stoke pull
  same "" "$(find disk/etc -name '.stokehold.*')"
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

test_the_whole_fleet() {
  setup; echo 'file /etc/x text=one' >src/site/roles/all.sh; answers 0 roll
  answers 0 bash src/stokehold fleet; hasnt LOOK "$out"
  touch db1/off
  answers 1 bash src/stokehold fleet
  has "LOOK    db1 no answer: connection timed out" "$out"; has "        web2 version=1" "$out"
}
```
:::

:::solution tests/test_undo.sh
```bash
# shellcheck shell=bash disable=SC2154,SC2016
# The way back

# before_and_after: a small system with a service that knows the old settings, and a description of the new one
before_and_after() {
  mkdir -p system/{active,enabled,packages}; touch system/enabled/app
  echo old >disk/etc/a; echo old >disk/etc/b; chmod 600 disk/etc/b; ln -s a disk/etc/l
  cat disk/etc/* >system/active/app
  role <<'R'
file /etc/a tells=app text=new
gone /etc/b tells=app
link /etc/l to=c tells=app
file /etc/c tells=app text=new
service app
R
}
photo() { (cd disk/etc && find . -mindepth 1 -printf '%p %M %l ' -exec sh -c '[ ! -f "$1" ] || cat "$1"' - {} \; | sort); cat system/active/app; }

test_who_is_told_reads_the_new_settings() {
  before_and_after
  answers 0 stoke apply
  same "reload-or-restart app" "$(cat system/log)"      # once, not four times
  same "new new new" "$(paste -sd ' ' system/active/app)"
}

test_nobody_is_told_when_nothing_changes() {
  before_and_after
  answers 0 stoke apply; rm system/log
  answers 0 stoke apply
  [ ! -e system/log ]
}

test_sick_afterwards_means_back_to_before() {
  before_and_after; old=$(photo)
  echo 'healthy "the app" "false" 1' >>site/roles/all.sh
  answers 2 stoke apply
  has "the app doesn't work" "$out"; has "run 1 is undone" "$out"
  same "$old" "$(photo)"
}

test_one_good_answer_can_come_from_the_old_process() {
  before_and_after; old=$(photo)
  echo "healthy 'the app' 'echo >>$PWD/asked; [ \$(wc -l <$PWD/asked) = 1 ]' 1" >>site/roles/all.sh
  answers 2 stoke apply; has "the app doesn't work" "$out"
  same "$old" "$(photo)"
}

test_settings_that_are_refused() {
  before_and_after; old=$(photo)
  echo new >system/broken
  answers 2 stoke apply
  has "app doesn't take its new settings" "$out"
  same "$old" "$(photo)"
}

test_a_checked_file_never_arrives_if_it_is_wrong() {
  echo good >disk/etc/sudoers
  role <<<'file /etc/sudoers text=bad check="grep -q good %"'
  answers 2 stoke apply
  same "good sudoers" "$(cat disk/etc/sudoers) $(ls -A disk/etc)"
}

test_undo_by_hand_and_only_once() {
  before_and_after; old=$(photo)
  answers 0 stoke apply
  answers 0 stoke undo; same "$old" "$(photo)"
  answers 2 stoke undo; has "nothing to undo" "$out"
  answers 0 stoke log; has "undone   /etc/a /etc/b /etc/l /etc/c" "$out"
}

test_new_folders_go_and_full_ones_stay() {
  role <<<'dir /etc/new
file /etc/new/x text=1'
  answers 0 stoke apply; touch disk/etc/new/from-somebody-else
  answers 0 stoke undo
  same "from-somebody-else" "$(ls -A disk/etc/new)"
}

careful_role() { role <<<'file /etc/firewall text=new careful=yes'; echo old >disk/etc/firewall; }

test_careful_and_confirmed() {
  careful_role
  answers 0 stoke apply; has "stokehold confirm" "$out"
  has "--on-active=120" "$(cat system/log)"
  answers 2 stoke apply; has "is waiting" "$out"
  answers 2 stoke confirm; has "older than the change" "$out"
  touch -d '5 seconds ago' disk/var/lib/stokehold/runs/1/state
  answers 0 stoke confirm
  answers 0 stoke apply; has "0 changed" "$out"
  answers 0 stoke late; same new "$(cat disk/etc/firewall)"
}

test_careful_and_nobody_answers() {
  careful_role
  STOKE_CAREFUL=0 answers 0 stoke apply; same new "$(cat disk/etc/firewall)"
  answers 0 stoke late; has "nobody has confirmed run 1" "$out"
  same old "$(cat disk/etc/firewall)"
}

test_an_alarm_that_comes_too_early_does_nothing() {
  careful_role
  answers 0 stoke apply
  answers 0 stoke late; same new "$(cat disk/etc/firewall)"
}

test_going_back_writes_nothing_that_is_there() {
  before_and_after; answers 0 stoke apply
  rm disk/etc/a; cp -a disk/var/lib/stokehold/runs/1/saved/2 disk/etc/a      # it's old already
  number=$(stat -c %i disk/etc/a); touch disk/etc/.stokehold.abcdef
  answers 0 stoke undo
  same "$number old" "$(stat -c %i disk/etc/a) $(cat disk/etc/a)"
  same "" "$(find disk/etc -name '.stokehold.*')"
}

# Again and again from the same start, each time killed a few commands later. (With step + 1, it takes minutes.)
test_kill_minus_nine_in_apply() {
  before_and_after; echo 'healthy "the app" "true" 1' >>site/roles/all.sh
  tar -cf start.tar disk system
  step=0
  while step=$((step + 11)); do
    rm -rf disk system; tar -xf start.tar
    if KILL_AT=$step BASH_ENV=$HERE/kill_at.sh stoke apply >log 2>&1; then break; fi
    answers 0 stoke apply || { echo "killed before $step"; return 1; }
    [ "$(paste -sd ' ' system/active/app)" = "new new new" ] || { echo "killed before $step: the app doesn't know"; return 1; }
  done
  [ "$step" -gt 300 ]
}

test_kill_minus_nine_in_undo() {
  before_and_after; old=$(photo)
  answers 0 stoke apply
  tar -cf start.tar disk system
  step=0
  while step=$((step + 5)); do
    rm -rf disk system; tar -xf start.tar
    if KILL_AT=$step BASH_ENV=$HERE/kill_at.sh stoke undo >log 2>&1; then break; fi
    [ "$(photo)" = "$old" ] || answers 0 stoke undo
    [ "$(photo)" = "$old" ] || { echo "killed before $step"; diff <(photo) <(echo "$old"); return 1; }
  done
  [ "$step" -gt 100 ]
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
      - run: for seed in 1 2 3; do bash tests/storm.sh $seed || exit 1; done
```
:::

## Self-check

- [ ] I know what a timer does to a program that leaves something behind when it fails
- [ ] I can say what drift is, and why it's counted
- [ ] I know why the program reports success and not failure
- [ ] I can write a random test with a seed and a rule, and I've checked that it finds a planted mistake
- [ ] All 58 tests pass, and three storms

> [!CHECK]
> Let `bash tests/storm.sh` run with a seed of your own and 300 steps. Then break something in `lib/`, and see how many steps it takes.

You've finished level 2. Your servers fetch signed orders, try them one after the other, notice when they've locked you out, and repair themselves. You've met the ideas that all large systems for this are built on, and most of them fit in a page of Bash.

In level 3, you go deeper into the machine. You've used containers, or at least heard of them. You'll build a program that makes them, from the parts of the kernel that they consist of.
