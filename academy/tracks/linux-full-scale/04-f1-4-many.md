---
title: "F1.4: Many servers at once"
group: "Level 1: Solid (sootprint)"
summary: Ask many servers at the same time over SSH with a key that can do one thing, and treat every kind of failure as an answer.
decks: [sysrecon-linux]
labs: [linux-networking]
tags: [linux, bash, ssh, hardening]
---
## What you'll build

One command asks all of your servers, and remembers what each one said. One of them has stopped answering:

```text
$ time sudo ./sootprint visit
sparkbox: number 3
web1: number 3
db1: Connection to 192.0.2.30 port 22 timed out

real    0m10.075s
user    0m0.004s
sys     0m0.003s
$ sudo ./sootprint changes db1
ALARM  no answer since 2026-12-24T19:13:59Z: Connection to 192.0.2.30 port 22 timed out
nothing to report
```

## What you'll learn

- SSH in scripts: the options that keep it from asking, hanging and trusting
- a key that can do exactly one thing
- running many jobs at once with `&` and `wait -n`, and not too many
- checking an answer from another machine before you believe it
- faking a network in tests

You need a second machine that you can reach with SSH. The lesson uses three: `sparkbox` asks, and `web1` and `db1` answer.

## Break it: a loop with ssh

The list of machines is in a file, and a loop reads it:

```text
$ cat ~/try/list
web1
db1
sparkbox
$ while read -r host; do ssh "$host" uname -n; done < ~/try/list
web1
```

Three names, and one answer. No error message. `ssh` reads its standard input to pass it on to the other side, and in this loop, the standard input is the list. The first `ssh` eats the rest of the file. The loop finds nothing left, and ends with success.

`</dev/null` (or `ssh -n`) repairs that:

```text
$ while read -r host; do ssh "$host" uname -n </dev/null; done < ~/try/list
web1
db1
sparkbox
```

It has more weak spots. If a server accepts the connection and then says nothing, `ssh` waits. The loop waits for `ssh`, and all servers behind it in the list are never asked. The best case is slow, too: 200 servers with 4 seconds each are 13 minutes.

## Step 1: a key that can do one thing

A machine that can log in everywhere as root is the most valuable target you have. So this one can't. Each server gets an account called `soot`, and in its `authorized_keys` stands:

```text
restrict,command="sudo -n /usr/local/lib/sootprint/sootprint collect" ssh-ed25519 AAAAC3... sootprint@sparkbox
```

- **`command=`** decides what runs, whatever the other side asks for.
- **`restrict`** switches off everything else: tunnels, a terminal, agent forwarding.

And in `/etc/sudoers.d/sootprint`, one command with exactly one argument:

```text
soot ALL=(root) NOPASSWD: /usr/local/lib/sootprint/sootprint collect
```

Try to do something else with the key:

```text
$ sudo ssh soot@web1 'cat /etc/shadow; rm -rf /tmp/*' </dev/null | head -2
sootprint 1 web1 2026-12-24T19:14:15Z
account _apt    uid=42 gid=65534 home=/nonexistent shell=/usr/sbin/nologin password=locked
```

You asked for the password file, and got a print. The program has to belong to root, in a folder that only root can write to. If `soot` could change it, `soot` would be root.

On each server, these are the steps. In F1.5, a script does them:

```bash
sudo useradd --system --create-home --shell /bin/sh soot
sudo cp -r sootprint /usr/local/lib/ && sudo chown -R root:root /usr/local/lib/sootprint
sudo install -d /home/soot/.ssh
echo "restrict,command=\"sudo -n /usr/local/lib/sootprint/sootprint collect\" $(cat soot.pub)" |
  sudo tee /home/soot/.ssh/authorized_keys
echo 'soot ALL=(root) NOPASSWD: /usr/local/lib/sootprint/sootprint collect' | sudo tee /etc/sudoers.d/sootprint
sudo visudo -c
```

## Step 2: ask one machine

```bash
# ask NAME ADDRESS FILE: get a snapshot, or print why there's none
ask() {
  local name=$1 address=$2 file=$3 status=0 patience=${SOOT_PATIENCE:-300}
  if [ "$address" = here ]; then
    timeout "$patience" "$HERE/sootprint" collect >"$file" 2>"$file.err" </dev/null || status=$?
  else
    # The other side decides what runs (see authorized_keys); "collect" is only there for the reader.
    timeout "$patience" ssh -T -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 \
      -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes "$address" collect 2>"$file.err" </dev/null |
      head -c $((LIMIT + 1)) >"$file" || status=$?
  fi
  if [ "$(wc -c <"$file")" -gt "$LIMIT" ]; then echo "it sent more than $LIMIT bytes"
  elif [ "$status" = 124 ]; then echo "no answer within $patience seconds"
  elif [ "$status" != 0 ]; then tail -n 1 "$file.err" | grep . || echo "ssh ended with $status"
  elif ! check_snapshot <"$file" 2>"$file.err"; then sed 's/^sootprint: //' "$file.err"
  else fits "$name" "$file"; fi
}
```

Every option is there because something went wrong for somebody:

| Option | Without it |
|---|---|
| `BatchMode=yes` | `ssh` asks for a password at three in the morning, and waits for an answer |
| `ConnectTimeout=10` | a server that's switched off costs two minutes |
| `ServerAliveInterval=10` | a connection that died without a word stays open for hours |
| `StrictHostKeyChecking=yes` | a stranger at the same address is asked, too, and believed |
| `timeout` in front | a program on the other side that hangs, although the connection is fine |
| `head -c` behind | a server that sends without end fills your disk |

`StrictHostKeyChecking=yes` means that you have to collect the host keys once, and compare them. `ssh-keyscan 192.0.2.20 192.0.2.30` prints them. On the server's own console, `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` shows the fingerprint that it should have.

## Step 3: don't believe the answer yet

The connection worked, and a file arrived. Is it a complete print? Is it from **that** machine? Is it from **now**?

```bash
# fits NAME FILE: is this the machine we asked, and is the answer from now? Print what's wrong.
fits() {
  local called time apart
  read -r _ _ called time <"$2"
  [ "$called" = "$1" ] || { echo "it calls itself $called"; return; }
  apart=$(($(date +%s) - $(date -d "$time" +%s)))
  [ "${apart#-}" -le 600 ] || echo "its answer is from $time: an old one, or a wrong clock"
}
```

If two lines in your list have the same address, one server is never watched, and nothing looks wrong. Here, the wrong one says its name. And somebody who has taken over a server could go on sending last month's print, in which everything was fine.

> [!NOTE]
> Be clear about what this can do. Somebody who is root on `web1` can also change `sootprint` on `web1`, and send whatever they like. A machine can't be a witness against itself. We make it harder, and the moment of the break-in is often still visible, since the first change is made before anybody hides it. For certainty, look at the disk from another system.

## Step 4: all of them, and not all at once

```bash
# visit_all NAME...: at most AT_ONCE at a time
visit_all() {
  local name running=0
  for name in "$@"; do
    if [ "$running" -ge "$AT_ONCE" ]; then wait -n || true; running=$((running - 1)); fi
    visit "$name" &
    running=$((running + 1))
  done
  wait
}
```

`&` starts a job and goes on. When 16 are running, `wait -n` waits until **any** of them ends, and then there's room for the next. A slow server takes one place, and the others go through the remaining 15.

Each job writes to the memory by itself, right when its answer arrives. That's possible because of the locks from F1.3, and it means that a server that hangs doesn't hold back what the others said.

## Step 5: no answer is an answer

What does "I couldn't reach db1" become? It gets a line in the log, `failed`, with the reason. And `changes` puts it first, before anything else that it knows:

```text
$ sudo ./sootprint log db1
   1  2026-12-24T19:13:59Z  seen      49acb882  -
   2  2026-12-24T19:13:59Z  approved  49acb882  number 1, ubuntu: built today
   3  2026-12-24T19:14:09Z  failed    -  Connection to 192.0.2.30 port 22 timed out
$ sudo ./sootprint visit db1
db1: number 4
$ sudo ./sootprint changes db1
nothing to report
```

`nothing to report` for a server that nobody has reached for a week would be a lie. This happens in real monitoring all the time: the attacker switches off the agent, and the dashboard stays green, because no bad news comes in.

## Step 6: test a network that misbehaves

You can't ask a real server to send half a print. So the tests put a fake `ssh` in the `PATH`. It's a short script that behaves in a different way for each name:

```bash
case $address in
  *@good* | *@web*) sleep "${SLOW:-0}"; whole "${address#*@}" ;;
  *@down) echo "ssh: connect to host down port 22: Connection timed out" >&2; exit 255 ;;
  *@hangs) exec sleep 60 ;;
  *@cut) whole cut | head -n 2 ;;
  *@liar) whole good1 ;;
  *@old) now=2026-01-01T00:00:00Z; whole old ;;
  *@endless) exec yes ;;
esac
```

```bash
test_each_kind_of_trouble_has_its_own_words() {
  world good1 down hangs cut liar old endless
  export SOOT_PATIENCE=2
  same "cut: not a snapshot: it stops in the middle
down: ssh: connect to host down port 22: Connection timed out
endless: it sent more than 20971520 bytes
good1: number 1
hangs: no answer within 2 seconds
liar: it calls itself good1
old: its answer is from 2026-01-01T00:00:00Z: an old one, or a wrong clock" "$(soot visit | sort)"
}
```

Seven servers, six kinds of trouble, two seconds. Each kind has its own words in the report, because each needs something different from you.

```text
$ bash tests/run.sh
44 passed, 0 failed
```

## Practice

**1.** `ClearAllForwardings=yes` is one of the options, too. What for, if `restrict` already forbids tunnels?

:::answer
`restrict` protects the server from the watcher. This option protects the watcher from its own `~/.ssh/config`, where somebody may have set up tunnels that should open with every connection. In a script, you want nothing that depends on personal settings.
:::

**2.** You have 3,000 servers, and `AT_ONCE` is 16. One in a hundred is down. How much time do they cost, and what would you change?

:::answer
30 servers with 10 seconds each are 300 seconds, shared by 16 places: about 20 seconds in the whole run. That's fine. The other 2,970 with 4 seconds each need about 12 minutes. So raise `AT_ONCE`, since your machine mostly waits. The limit is then the work that it does itself, such as sorting and `sha256sum`.
:::

**3.** `head -c` closes the pipe when it has enough. What does `ssh` do then, and why isn't that reported as the reason?

:::answer
It gets the signal `SIGPIPE` at its next write and ends with an error. `ask` looks at the size first, and only then at the status, so you read "it sent more than 20971520 bytes" and not "ssh ended with 141". The order of the questions decides which reason you see.
:::

## The files

:::solution sootprint
```bash
#!/bin/bash
# sootprint: what does this machine look like, and what has changed?
set -euo pipefail
export LC_ALL=C                         # the same order of lines on every machine
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck source=lib/facts.sh
. "$HERE/lib/facts.sh"
# shellcheck source=lib/compare.sh
. "$HERE/lib/compare.sh"
# shellcheck source=lib/store.sh
. "$HERE/lib/store.sh"
# shellcheck source=lib/fleet.sh
. "$HERE/lib/fleet.sh"

usage() {
  cat <<'END'
usage: sootprint COMMAND

  collect [KIND...]     print the facts about this machine (all kinds, or only these)
  check FILE            is FILE a complete snapshot?
  kinds                 list the kinds of facts
  diff OLD NEW          what changed between two snapshots, judged by the rules

  visit [HOST...]       ask all machines (or only these) how they are, and remember it
  add HOST FILE         remember a snapshot of HOST
  changes HOST          what differs from the state that somebody approved
  approve HOST [N] WHY  the last snapshot (or number N) is how it should be
  log HOST              everything that has been remembered
  show HOST N           print snapshot number N
  verify HOST [SEAL]    has anybody changed the memory?

The answer of diff and changes: 0 nothing to report, 1 there's something, 2 it couldn't be done.
END
}

fail() { echo "sootprint: $*" >&2; exit 2; }

# collect KIND...: one complete snapshot. Each kind is collected by a process of its own.
collect() {
  local kind status
  for kind in "$@"; do
    status=0
    timeout "${SOOT_PATIENCE:-60}" bash "$HERE/lib/collect.sh" "$kind" </dev/null >"$work/out" 2>"$work/err" ||
      status=$?
    if [ "$status" = 0 ]; then
      cat "$work/out"
      fact looked "$kind" "$(wc -l <"$work/out")"
    else
      [ "$status" != 124 ] || echo "took too long" >"$work/err"
      fact unknown "$kind" "$(tail -n 1 "$work/err")"
    fi
  done >"$work/facts"
  sort -u "$work/facts" | seal_snapshot "$(uname -n)" "$(date -u +%FT%TZ)"
}

# differences OLD NEW: compare two snapshots, print a report, and say if there's something in it
differences() {
  local today rules=${SOOT_RULES:-$HERE/rules} over
  today=${SOOT_TODAY:-$(date -u +%F)}
  check_snapshot <"$1" || fail "$1 can't be used"
  check_snapshot <"$2" || fail "$2 can't be used"
  read_rules "$rules" "$today" || exit 2
  compare "$1" "$2" >"$work/changes"
  judge <"$work/changes" >"$work/judged"
  report <"$work/judged"
  for over in "${RULE_OVER[@]}"; do echo "$over"; done
  [ ! -s "$work/judged" ] && [ ${#RULE_OVER[@]} = 0 ]
}

# changes HOST: the last snapshot against the approved one
changes() {
  local host=$1 seen approved failed old=0
  seen=$(last seen) approved=$(last approved) failed=$(last failed)
  if [ -z "$seen" ]; then
    echo "ALARM  never seen: $(cut -f 4 <<<"${failed:-$'\t\t\t'nobody has asked it}")"; return 1
  fi
  if [ -n "$failed" ] && [ "${failed%%$'\t'*}" -gt "${seen%%$'\t'*}" ]; then
    echo "ALARM  no answer since $(cut -f 2 <<<"$seen"): $(cut -f 4 <<<"$failed")"
    old=1                                # what follows is about the last answer
  fi
  if [ -z "$approved" ]; then
    echo "nothing is approved yet: look at it, and then: sootprint approve $host 'why'"; return 1
  fi
  snapshot_of "$host" "$approved" >"$work/approved"
  snapshot_of "$host" "$seen" >"$work/seen"
  differences "$work/approved" "$work/seen" && [ "$old" = 0 ]
}

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
command=${1:-help}
[ $# = 0 ] || shift
case $command in
  collect)
    mapfile -t known < <(bash "$HERE/lib/collect.sh")
    for kind in "$@"; do
      [[ " ${known[*]} " == *" $kind "* ]] || fail "there's no kind '$kind', see: sootprint kinds"
    done
    [ $# -gt 0 ] || set -- "${known[@]}"
    collect "$@" ;;
  check) [ $# = 1 ] || fail "check needs one file"; check_snapshot <"$1" ;;
  diff) [ $# = 2 ] || fail "diff needs two files"; differences "$1" "$2" || exit 1 ;;
  visit)
    read_hosts "${SOOT_HOSTS:-$HERE/hosts}" || exit 2
    for name in "$@"; do [ -n "${ADDRESS[$name]:-}" ] || fail "there's no $name in the list of hosts"; done
    [ $# -gt 0 ] || set -- "${NAMES[@]}"
    visit_all "$@" ;;
  add)
    [ $# = 2 ] || fail "add needs a host and a file"
    check_snapshot <"$2" || fail "$2 can't be used"
    open_store "$1"
    sum=$(keep_facts "$2")
    number=$(add_event seen "$sum" -)
    echo "$1: number $number" ;;
  changes) [ $# = 1 ] || fail "changes needs a host"; open_store "$1"; changes "$1" || exit 1 ;;
  approve)
    [ $# = 2 ] || [ $# = 3 ] || fail "approve needs a host, perhaps a number, and a reason"
    open_store "$1"
    if [ $# = 3 ]; then line=$(event "$2"); else line=$(last seen); fi
    [ -n "$line" ] || fail "there's no such snapshot of $1"
    IFS=$'\t' read -r seen _ sum _ <<<"$line"
    number=$(add_event approved "$sum" "number $seen, ${SUDO_USER:-$(id -un)}: ${*: -1}")
    echo "$1: number $number approves number $seen" ;;
  log)
    [ $# = 1 ] || fail "log needs a host"
    open_store "$1"
    awk -F '\t' '{ printf "%4d  %s  %-8s  %.8s  %s\n", $1, $2, $3, $4, $5 }' "$folder/log" ;;
  show)
    [ $# = 2 ] || fail "show needs a host and a number"
    open_store "$1"
    line=$(event "$2")
    [ -n "$line" ] || fail "$1 has no snapshot with the number $2"
    snapshot_of "$1" "$line" ;;
  verify) [ $# -ge 1 ] || fail "verify needs a host"; open_store "$1"; verify_store "${2:-}" || exit 1 ;;
  kinds) bash "$HERE/lib/collect.sh" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution hosts
```text
# name     address
sparkbox   here
web1       soot@192.0.2.20
db1        soot@192.0.2.30
```
:::

:::solution lib/fleet.sh
```bash
# shellcheck shell=bash
# Asking many machines at the same time. The file `hosts` has one line for each: name, and user@address or `here`.

AT_ONCE=${SOOT_AT_ONCE:-16}
LIMIT=$((20 * 1024 * 1024))              # no honest snapshot is longer than this

# read_hosts FILE: fill the array ADDRESS, and NAMES in the order of the file
read_hosts() {
  local name address extra number=0
  declare -gA ADDRESS=()
  NAMES=()
  while read -r name address extra || [ -n "$name" ]; do
    number=$((number + 1))
    [[ $name == '' || $name == '#'* ]] && continue
    if [ -z "$address" ] || [ -n "$extra" ]; then echo "sootprint: $1, line $number: a name and an address, please" >&2; return 2; fi
    if [ -n "${ADDRESS[$name]:-}" ]; then echo "sootprint: $1, line $number: $name is there twice" >&2; return 2; fi
    ADDRESS[$name]=$address NAMES+=("$name")
  done <"$1"
}

# ask NAME ADDRESS FILE: get a snapshot, or print why there's none
ask() {
  local name=$1 address=$2 file=$3 status=0 patience=${SOOT_PATIENCE:-300}
  if [ "$address" = here ]; then
    timeout "$patience" "$HERE/sootprint" collect >"$file" 2>"$file.err" </dev/null || status=$?
  else
    # The other side decides what runs (see authorized_keys); "collect" is only there for the reader.
    timeout "$patience" ssh -T -o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=10 -o ServerAliveCountMax=3 \
      -o StrictHostKeyChecking=yes -o ClearAllForwardings=yes "$address" collect 2>"$file.err" </dev/null |
      head -c $((LIMIT + 1)) >"$file" || status=$?
  fi
  if [ "$(wc -c <"$file")" -gt "$LIMIT" ]; then echo "it sent more than $LIMIT bytes"
  elif [ "$status" = 124 ]; then echo "no answer within $patience seconds"
  elif [ "$status" != 0 ]; then tail -n 1 "$file.err" | grep . || echo "ssh ended with $status"
  elif ! check_snapshot <"$file" 2>"$file.err"; then sed 's/^sootprint: //' "$file.err"
  else fits "$name" "$file"; fi
}

# fits NAME FILE: is this the machine we asked, and is the answer from now? Print what's wrong.
fits() {
  local called time apart
  read -r _ _ called time <"$2"
  [ "$called" = "$1" ] || { echo "it calls itself $called"; return; }
  apart=$(($(date +%s) - $(date -d "$time" +%s)))
  [ "${apart#-}" -le 600 ] || echo "its answer is from $time: an old one, or a wrong clock"
}

# visit NAME: ask one machine and remember the answer, whatever it is
visit() {
  local name=$1 trouble sum number
  # shellcheck disable=SC2154  # sootprint makes the folder $work
  trouble=$(ask "$name" "${ADDRESS[$name]}" "$work/$name")
  open_store "$name" || return
  if [ -n "$trouble" ]; then
    number=$(add_event failed - "$trouble")
    echo "$name: $trouble"
  else
    sum=$(keep_facts "$work/$name")
    number=$(add_event seen "$sum" -)
    echo "$name: number $number"
  fi
}

# visit_all NAME...: at most AT_ONCE at a time
visit_all() {
  local name running=0
  for name in "$@"; do
    if [ "$running" -ge "$AT_ONCE" ]; then wait -n || true; running=$((running - 1)); fi
    visit "$name" &
    running=$((running + 1))
  done
  wait
}
```
:::

:::solution tests/test_fleet.sh
```bash
# shellcheck shell=bash
# shellcheck disable=SC1091
. "$HERE/test_compare.sh"
export SOOT_STORE=$PWD/store SOOT_HOSTS=$PWD/hosts

# world: an `ssh` that answers for a few machines, some of them difficult
world() {
  mkdir bin
  cat >bin/ssh <<'END'
#!/bin/bash
for last; do :; done; address=${*: -2:1}
now=$(date -u -d "${CLOCK:-now}" +%FT%TZ)
whole() {                                # the facts in the file NAME.facts, or one key
  printf 'sootprint 1 %s %s\n' "$1" "$now"
  { cat "$1.facts" 2>/dev/null || printf 'key\tada/one\tx\n'; printf 'looked\tkey\t1\n'; } | sort | awk '{ print } END { print "end " NR }'
}
case $address in
  *@good* | *@web*) sleep "${SLOW:-0}"; whole "${address#*@}" ;;
  *@down) echo "ssh: connect to host down port 22: Connection timed out" >&2; exit 255 ;;
  *@hangs) exec sleep 60 ;;
  *@cut) whole cut | head -n 2 ;;
  *@liar) whole good1 ;;
  *@old) now=2026-01-01T00:00:00Z; whole old ;;
  *@endless) exec yes ;;
esac
END
  chmod +x bin/ssh; PATH=$PWD/bin:$PATH
  printf '%s\n' "$@" | sed 's/.*/& soot@&/' >hosts
}

test_all_answers_are_stored() {
  world good1 good2
  same "good1: number 1
good2: number 1" "$(soot visit | sort)"
}

test_each_kind_of_trouble_has_its_own_words() {
  world good1 down hangs cut liar old endless
  export SOOT_PATIENCE=2
  same "cut: not a snapshot: it stops in the middle
down: ssh: connect to host down port 22: Connection timed out
endless: it sent more than 20971520 bytes
good1: number 1
hangs: no answer within 2 seconds
liar: it calls itself good1
old: its answer is from 2026-01-01T00:00:00Z: an old one, or a wrong clock" "$(soot visit | sort)"
}

test_no_answer_is_never_no_change() {
  world good1
  soot visit; soot approve good1 "ok"
  same "nothing to report" "$(soot changes good1)"
  sed -i 's/@good1/@down/' hosts; soot visit
  fails soot changes good1
  has "ALARM  no answer since 20" "$(cat out)"; has "Connection timed out" "$(cat out)"
  sed -i 's/@down/@good1/' hosts; soot visit
  same "nothing to report" "$(soot changes good1)"
}

test_never_seen_at_all() {
  world down
  soot visit; fails soot changes down
  has "ALARM  never seen: ssh: connect to host down" "$(cat out)"
}

test_many_at_once_but_not_too_many() {
  world web{1..12}
  local start=${EPOCHREALTIME/./} took
  SLOW=0.5 SOOT_AT_ONCE=6 soot visit >answers
  took=$(((${EPOCHREALTIME/./} - start) / 1000))
  same 12 "$(wc -l <answers)"
  if [ "$took" -lt 1000 ] || [ "$took" -gt 4000 ]; then echo "it took $took ms"; return 1; fi
}

test_only_some() {
  world good1 good2
  same "good2: number 1" "$(soot visit good2)"
  fails soot visit good3
}

test_mistakes_in_the_list() {
  echo web1 >hosts; fails soot visit; has "line 1" "$(cat out)"
  printf 'web1 a@b\nweb1 a@c\n' >hosts; fails soot visit; has "twice" "$(cat out)"
}
```
:::

## Self-check

- [ ] I know why a loop with `ssh` stops after the first server
- [ ] I can write a line for `authorized_keys` that allows one command
- [ ] I can name three things to check in an answer before I believe it
- [ ] I can say how "no answer" and "no change" stay apart
- [ ] All 44 tests pass

> [!CHECK]
> Switch one of your servers off, run `visit`, and `changes` starts with an `ALARM` that says since when there has been no answer.

Next: [F1.5: Every night, and twelve back doors](/tracks/linux-full-scale/f1-5-nightly)
