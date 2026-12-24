---
title: "F1.3: A memory that can't be bent"
group: "Level 1: Solid (sootprint)"
summary: Store every print, compare with what somebody approved, survive kill -9 at any moment, and notice when the memory itself was changed.
decks: [sysrecon-linux]
labs: [linux-log-hunt]
tags: [linux, bash, forensics]
---
## What you'll build

```text
$ export SOOT_STORE=~/prints
$ ./sootprint log sparkbox
   1  2026-12-24T19:06:26Z  seen      a48b3ac9  -
   2  2026-12-24T19:06:27Z  approved  a48b3ac9  number 1, ubuntu: installed today, checked by Ada
   3  2026-12-24T19:06:31Z  seen      e47dfaf3  -
   4  2026-12-24T19:06:32Z  seen      e47dfaf3  -
$ ./sootprint changes sparkbox
ALARM  key ubuntu/SHA256:/690jPSo8lFuRPuipyQAeh88u+6QReVuqiCGbUqjFOg is new
        | mallory
        (somebody can log in with a different key)
1 alarm, 0 notices
$ ./sootprint verify sparkbox
4 events, all as they were written
last seal: 4bbcba4d81fcd0e1cd318b66246660e4e59b3b26a1ee5d0f21647e4c95a83cea
```

A memory for each machine: what was seen, what somebody approved and why, and a way to notice if anybody has changed it later.

## What you'll learn

- comparing with **what was approved**, and not with yesterday
- writing files so that a crash can't leave half of one
- locking with `flock`
- a chain of hashes, and what it can and can't prove
- killing your own program before every single command

## Break it: compared with yesterday

The simplest memory is one file from the night before:

```bash
sootprint collect > today
sootprint diff yesterday today
mv today yesterday
```

On Tuesday night, a key appears. On Wednesday, there's an alarm. You're ill on Wednesday. On Thursday, the new key is in both files:

```text
$ ./sootprint diff one two | head -3
ALARM  key ubuntu/SHA256:/690jPSo8lFuRPuipyQAeh88u+6QReVuqiCGbUqjFOg is new
        | mallory
        (somebody can log in with a different key)
$ ./sootprint diff two two
nothing to report
```

`nothing to report`. The back door has become normal, only because time has passed.

So sootprint never compares with yesterday. It compares with the last state that **a person has approved**, and says the same thing every night until somebody has dealt with it. Either the key goes, or somebody writes down why it's fine.

## Step 1: two things to store

```text
prints/sparkbox/
  log                 one line for each event, only ever added to
  facts/<sum>.gz      the facts, in a file that's named after its own SHA-256
```

Most nights, nothing changes. Then the facts have the same sum, and the same file is used again. 365 nights of a quiet server need one file and 365 short lines.

A name that's made from the contents has a second good side. The file can be checked at any time: work out the sum, and compare it with the name.

## Step 2: a file is there, or it isn't

```bash
# keep_facts FILE: store the facts of a checked snapshot, print their sum
keep_facts() {
  local name new=$folder/facts/new
  name=$(sed '1d;$d' "$1" | sum)
  if [ ! -e "$folder/facts/$name.gz" ]; then
    sed '1d;$d' "$1" | gzip -n >"$new"
    sync "$new"                          # first the contents, then the name
    mv "$new" "$folder/facts/$name.gz"
    sync "$folder/facts"
  fi
  echo "$name"
}
```

What if the machine loses power in the middle of this? Go through it line by line:

- **While writing:** there's a file called `new` with half of the facts. Nobody ever reads `new`, and the next run writes over it.
- **After `mv`:** the whole file has its name.

`mv` within one file system is a single step for the kernel. There's no moment at which `facts/<sum>.gz` is half there. The two `sync` lines matter when the power goes. Without the first one, the new **name** could reach the disk before the **contents** do, and you'd find an empty file with a proper name.

## Step 3: the log

```bash
# add_event EVENT FACTS TEXT: one more line in the log
add_event() {
  local number=0 before=$NOTHING line text
  if [ -s "$folder/log" ]; then
    IFS=$'\t' read -r number _ _ _ _ before < <(tail -n 1 "$folder/log")
  fi
  text=${3//[[:cntrl:]]/ }
  line=$(printf '%s\t%s\t%s\t%s\t%s' $((number + 1)) "$(date -u +%FT%TZ)" "$1" "$2" "${text:--}")
  printf '%s\t%s\n' "$line" "$(printf '%s\t%s' "$before" "$line" | sum)" >>"$folder/log"
  sync "$folder/log"
  echo $((number + 1))
}
```

The last field is the **seal**: the SHA-256 of the seal before it, together with this line. If anybody changes line 3, its seal is wrong. If they work out a new seal for line 3, line 4 is wrong, because the old one is part of it. They'd have to write everything again, up to the end.

Adding to a file isn't a single step. After a crash, half a line can be at the end. A whole one ends with a newline, so half a one is easy to see, and `open_store` removes it. Nobody was told that this event had been stored, so nothing's lost.

## Step 4: one at a time

```bash
# open_store HOST: go to its folder and lock it, so that two of us never write at once
open_store() {
  [[ $1 =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "sootprint: '$1' isn't a name for a machine" >&2; return 2; }
  folder=$STORE/$1
  mkdir -p "$folder/facts"
  exec {lock}>"$folder/lock"
  flock -w "${SOOT_PATIENCE:-60}" "$lock" || { echo "sootprint: somebody else is busy with $1" >&2; return 2; }
  touch "$folder/log"
  if [ -s "$folder/log" ] && [ "$(tail -c 1 "$folder/log" | wc -l)" = 0 ]; then
    sed -i '$d' "$folder/log"            # we were stopped in the middle of the last line
  fi
}
```

If two runs add a line at the same moment, both read the same last number, and both write number 8. `flock` lets one of them wait. `exec {lock}>` opens the file for as long as the process lives, and Bash chooses the number. When the process ends, for whatever reason, **the kernel** gives the lock back. A file called `running` that you make and delete yourself would stay there after a `kill -9`, and then nothing would ever run again.

The first line looks harmless, and it keeps `../../etc` from being the name of a machine.

## Step 5: kill it before every command

Is all of this right? You could think about it for a long time. Or you try it. If `BASH_ENV` names a file, Bash reads it before the script. This one counts the commands, and kills the process before number `KILL_AT`:

```bash
# shellcheck shell=bash
# Bash reads this file first when BASH_ENV names it. Before command number KILL_AT, the process gets a kill -9.
if [ -n "${KILL_AT:-}" ]; then
  set -T                                # in functions and subshells too
  step=0
  trap 'step=$((step + 1)); [ "$step" != "$KILL_AT" ] || kill -9 $$' DEBUG
fi
```

The test runs `add` again and again. The first time, it dies before command 1, then before command 2, and so on, until it gets through alive. After each death, the memory must be whole, and the next run must work:

```bash
test_kill_minus_nine_before_every_command() {
  snapshot a key/ada/one=x; snapshot b key/ada/one=x key/ada/two=y
  soot add web1 a; soot approve web1 "ok"; cp -r store before
  local at=0 status lines
  while :; do
    at=$((at + 1)); rm -rf store; cp -r before store; status=0
    KILL_AT=$at BASH_ENV=$HERE/kill_at.sh soot add web1 b >out 2>&1 || status=$?
    [ "$status" != 0 ] || break
    soot verify web1 >out || { echo "killed before command $at:"; cat out; return 1; }
    lines=$(soot log web1 | wc -l)
    [ "$lines" = 2 ] || [ "$lines" = 3 ]
    soot add web1 b >out; fails soot changes web1; has "key ada/two is new" "$(cat out)"
  done
  [ "$at" -gt 30 ]
}
```

Would it find a real mistake? Here's a version that does the same things in another order. It writes the line in the log first, and then the facts:

```text
$ diff sootprint ~/bad/sootprint
98c98
<     sum=$(keep_facts "$2")
---
>     sum=$(sed '1d;$d' "$2" | sum)
99a100
>     keep_facts "$2" >/dev/null
$ bash ~/bad/tests/run.sh kill_minus_nine
FAILED  test_kill_minus_nine_before_every_command
web1: number 1
web1: number 2 approves number 1
killed before command 35:
facts of number 3: missing or changed
0 passed, 1 failed
```

It works each time you try it, and all other tests pass. But between the two steps, the log speaks of facts that aren't there. The rule behind it is worth remembering: **first the thing, then the line that speaks of it.**

## Step 6: what the seals prove

Mallory has got into the machine with the memory, and would like the key to have been approved all along:

```text
$ sed -i '2s/checked by Ada/checked by Ada, and the key of mallory is fine/' ~/prints/sparkbox/log
$ ./sootprint verify sparkbox
log, line 2: this isn't what was written
$ sed -i '2s/, and the key of mallory is fine//' ~/prints/sparkbox/log
$ ./sootprint verify sparkbox
4 events, all as they were written
last seal: 4bbcba4d81fcd0e1cd318b66246660e4e59b3b26a1ee5d0f21647e4c95a83cea
```

But Mallory can read this lesson, too. The whole log can be written again, with new seals, and `verify` will be happy. A chain only proves that nobody changed **a part** of it.

It takes one more thing: a seal that's **somewhere else**. Write the last one on paper, send it to a colleague, or let it go out with each report, as F1.5 does. A log that was written again can't contain it:

```text
$ seal=$(./sootprint verify sparkbox | sed -n 's/^last seal: //p')
$ mv ~/prints ~/real; ./sootprint add sparkbox two; ./sootprint approve sparkbox 'all fine'
sparkbox: number 1
sparkbox: number 2 approves number 1
$ ./sootprint verify sparkbox
2 events, all as they were written
last seal: f3c7315db30d7aac33606eabb10acc8923e31fbd2f8aa4817cd2b36796d3abc1
$ ./sootprint verify sparkbox "$seal"
that seal isn't in the log: somebody wrote it again
$ rm -r ~/prints; mv ~/real ~/prints
$ ./sootprint verify sparkbox "$seal"
4 events, all as they were written, and your seal is number 4
last seal: 4bbcba4d81fcd0e1cd318b66246660e4e59b3b26a1ee5d0f21647e4c95a83cea
```

## Practice

**1.** Why does `approve` take a number, when there's always a last print?

:::answer
You looked at number 3, and decided that it's fine. While you were reading, number 4 came in with something else in it. `approve sparkbox 3 'why'` approves what you've read. It also lets you say that an older state is the right one, and then everything since is reported.
:::

**2.** The disk is full. What happens in `keep_facts`, and what's in the memory afterwards?

:::answer
`gzip` can't write, so the pipeline fails, and because of `set -e` the program stops there. `new` is incomplete, and nobody reads it. The log has no new line, since `add_event` comes later. The last state is still whole. The order saves us again: the thing first, and then the line that speaks of it.
:::

**3.** `trap ... DEBUG` counts commands of Bash. What kind of crash doesn't it try?

:::answer
One in the middle of a command, such as `gzip` with half of its output written, and one where the kernel hasn't yet put on the disk what was written. `kill -9` doesn't lose anything that has been written, but a power cut does. The test with half a line in the log covers a part of the first. In level 4, you'll cut the power for real.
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

usage() {
  cat <<'END'
usage: sootprint COMMAND

  collect [KIND...]     print the facts about this machine (all kinds, or only these)
  check FILE            is FILE a complete snapshot?
  kinds                 list the kinds of facts
  diff OLD NEW          what changed between two snapshots, judged by the rules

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
  local host=$1 seen approved
  seen=$(last seen) approved=$(last approved)
  [ -n "$seen" ] || fail "$host has never been seen"
  if [ -z "$approved" ]; then
    echo "nothing is approved yet: look at it, and then: sootprint approve $host 'why'"; return 1
  fi
  snapshot_of "$host" "$approved" >"$work/approved"
  snapshot_of "$host" "$seen" >"$work/seen"
  differences "$work/approved" "$work/seen"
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

:::solution lib/store.sh
```bash
# shellcheck shell=bash
# What we have seen, for each machine in a folder of its own:
#
#   log              one line for each event, only ever added to: number, time, event, facts, text, seal
#   facts/<sum>.gz   the facts themselves, named after their SHA-256
#
# An event is seen, failed (the text says why) or approved (the text says by whom and why).
# The seal is the SHA-256 of the seal before it and of the line, so no line can change unnoticed.

STORE=${SOOT_STORE:-/var/lib/sootprint}
NOTHING=0000000000000000000000000000000000000000000000000000000000000000

sum() { sha256sum | cut -d ' ' -f 1; }

# open_store HOST: go to its folder and lock it, so that two of us never write at once
open_store() {
  [[ $1 =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || { echo "sootprint: '$1' isn't a name for a machine" >&2; return 2; }
  folder=$STORE/$1
  mkdir -p "$folder/facts"
  exec {lock}>"$folder/lock"
  flock -w "${SOOT_PATIENCE:-60}" "$lock" || { echo "sootprint: somebody else is busy with $1" >&2; return 2; }
  touch "$folder/log"
  if [ -s "$folder/log" ] && [ "$(tail -c 1 "$folder/log" | wc -l)" = 0 ]; then
    sed -i '$d' "$folder/log"            # we were stopped in the middle of the last line
  fi
}

# add_event EVENT FACTS TEXT: one more line in the log
add_event() {
  local number=0 before=$NOTHING line text
  if [ -s "$folder/log" ]; then
    IFS=$'\t' read -r number _ _ _ _ before < <(tail -n 1 "$folder/log")
  fi
  text=${3//[[:cntrl:]]/ }
  line=$(printf '%s\t%s\t%s\t%s\t%s' $((number + 1)) "$(date -u +%FT%TZ)" "$1" "$2" "${text:--}")
  printf '%s\t%s\n' "$line" "$(printf '%s\t%s' "$before" "$line" | sum)" >>"$folder/log"
  sync "$folder/log"
  echo $((number + 1))
}

# keep_facts FILE: store the facts of a checked snapshot, print their sum
keep_facts() {
  local name new=$folder/facts/new
  name=$(sed '1d;$d' "$1" | sum)
  if [ ! -e "$folder/facts/$name.gz" ]; then
    sed '1d;$d' "$1" | gzip -n >"$new"
    sync "$new"                          # first the contents, then the name
    mv "$new" "$folder/facts/$name.gz"
    sync "$folder/facts"
  fi
  echo "$name"
}

# last EVENT: number, time, facts and text of the last such event
last() { awk -F '\t' -v OFS='\t' -v what="$1" '$3 == what { line = $1 OFS $2 OFS $4 OFS $5 } END { if (line) print line }' "$folder/log"; }

# event NUMBER: the same for one number
event() { awk -F '\t' -v OFS='\t' -v n="$1" '$1 == n && $4 != "-" { print $1, $2, $4, $5 }' "$folder/log"; }

# snapshot_of HOST EVENTLINE: write it as a whole snapshot again
snapshot_of() {
  local time facts _
  IFS=$'\t' read -r _ time facts _ <<<"$2"
  gzip -dc "$folder/facts/$facts.gz" | seal_snapshot "$1" "$time"
}

# verify_store [SEAL]: is everything as we wrote it? With SEAL: and is that seal one of ours?
verify_store() {
  local before=$NOTHING number=0 n line facts seal found='' wrong=0
  while IFS= read -r line; do
    number=$((number + 1)) seal=${line##*$'\t'} line=${line%$'\t'*}
    IFS=$'\t' read -r n _ _ facts _ <<<"$line"
    if [ "$n" != "$number" ] || [ "$(printf '%s\t%s' "$before" "$line" | sum)" != "$seal" ]; then
      echo "log, line $number: this isn't what was written"; return 1
    fi
    if [ "$facts" != - ] && [ "$(gzip -dc "$folder/facts/$facts.gz" 2>/dev/null | sum)" != "$facts" ]; then
      echo "facts of number $number: missing or changed"; wrong=1
    fi
    before=$seal
    [ "$seal" != "${1:-}" ] || found=$number
  done <"$folder/log"
  if [ -n "${1:-}" ] && [ -z "$found" ]; then echo "that seal isn't in the log: somebody wrote it again"; return 1; fi
  [ "$wrong" = 0 ] || return 1
  echo "$number events, all as they were written${found:+, and your seal is number $found}"
  echo "last seal: $before"
}
```
:::

:::solution tests/kill_at.sh
```bash
# shellcheck shell=bash
# Bash reads this file first when BASH_ENV names it. Before command number KILL_AT, the process gets a kill -9.
if [ -n "${KILL_AT:-}" ]; then
  set -T                                # in functions and subshells too
  step=0
  trap 'step=$((step + 1)); [ "$step" != "$KILL_AT" ] || kill -9 $$' DEBUG
fi
```
:::

:::solution tests/test_store.sh
```bash
# shellcheck shell=bash
# shellcheck disable=SC1091
. "$HERE/test_compare.sh"
export SOOT_STORE=$PWD/store

test_a_change_is_reported_until_somebody_approves_it() {
  snapshot a key/ada/one=x; snapshot b key/ada/one=x key/ada/two=y
  soot add web1 a; soot approve web1 "built today"
  same "nothing to report" "$(soot changes web1)"
  soot add web1 b; fails soot changes web1
  soot add web1 b; fails soot changes web1; has "key ada/two is new" "$(cat out)"
  soot approve web1 "two is Bo's key"
  same "nothing to report" "$(soot changes web1)"
}

test_going_back_to_an_older_state() {
  snapshot a key/ada/one=x; snapshot b key/ada/one=x key/ada/two=y
  soot add web1 a; soot add web1 b; soot approve web1 1 "the second key is wrong"
  fails soot changes web1; has "key ada/two is new" "$(cat out)"
}

test_what_comes_out_is_what_went_in() {
  snapshot a key/ada/one=x file//etc/a=1
  soot add web1 a; soot show web1 1 >b
  soot check b
  same "$(sed 1d a)" "$(sed 1d b)"
}

test_the_same_facts_are_stored_once() {
  snapshot a key/ada/one=x
  soot add web1 a; soot add web1 a; soot add web1 a
  same 1 "$(find store/web1/facts -type f | wc -l)"
  same 3 "$(soot log web1 | wc -l)"
}

test_every_change_to_the_memory_is_noticed() {
  snapshot a key/ada/one=x; snapshot b key/ada/one=x key/ada/two=y
  soot add web1 a; soot approve web1 "ok"; soot add web1 b
  soot verify web1; cp -r store good
  sed -i '2s/ok/no/' store/web1/log; fails soot verify web1; has "line 2" "$(cat out)"
  rm -r store; cp -r good store
  sed -i 2d store/web1/log; fails soot verify web1; has "line 2" "$(cat out)"
  rm -r store; cp -r good store
  gzip -dc "store/web1/facts/$(cut -f 4 store/web1/log | tail -n 1).gz" | grep -v two | gzip >x
  mv x "store/web1/facts/$(cut -f 4 store/web1/log | tail -n 1).gz"
  fails soot verify web1; has "facts of number 3" "$(cat out)"
}

test_a_seal_kept_elsewhere_finds_a_rewritten_log() {
  snapshot a key/ada/one=x; snapshot b key/ada/two=y
  soot add web1 a; soot add web1 a
  local seal; seal=$(soot verify web1 | sed -n 's/^last seal: //p')
  soot add web1 a
  has "your seal is number 2" "$(soot verify web1 "$seal")"
  rm -r store; soot add web1 b; soot add web1 b; soot add web1 b
  soot verify web1
  fails soot verify web1 "$seal"
  has "somebody wrote it again" "$(cat out)"
}

test_two_at_once() {
  snapshot a key/ada/one=x
  for _ in {1..12}; do soot add web1 a & done; wait
  same 12 "$(soot log web1 | wc -l)"
  soot verify web1
}

test_a_name_cannot_leave_the_folder() {
  snapshot a key/ada/one=x
  fails soot add ../web1 a; fails soot add .. a; fails soot add "" a
}

test_kill_minus_nine_before_every_command() {
  snapshot a key/ada/one=x; snapshot b key/ada/one=x key/ada/two=y
  soot add web1 a; soot approve web1 "ok"; cp -r store before
  local at=0 status lines
  while :; do
    at=$((at + 1)); rm -rf store; cp -r before store; status=0
    KILL_AT=$at BASH_ENV=$HERE/kill_at.sh soot add web1 b >out 2>&1 || status=$?
    [ "$status" != 0 ] || break
    soot verify web1 >out || { echo "killed before command $at:"; cat out; return 1; }
    lines=$(soot log web1 | wc -l)
    [ "$lines" = 2 ] || [ "$lines" = 3 ]
    soot add web1 b >out; fails soot changes web1; has "key ada/two is new" "$(cat out)"
  done
  [ "$at" -gt 30 ]
}

test_a_line_that_was_written_halfway() {
  snapshot a key/ada/one=x
  soot add web1 a; cp store/web1/log one; soot add web1 a; cp store/web1/log two
  local size; size=$(wc -c <two)
  for ((n = $(wc -c <one); n < size; n += 7)); do
    head -c "$n" two >store/web1/log
    soot verify web1 >out || { echo "stopped after $n bytes"; cat out; return 1; }
    same 1 "$(soot log web1 | wc -l)"
  done
}
```
:::

## Self-check

- [ ] I can say why "compared with yesterday" makes a back door normal
- [ ] I know what `mv` promises, and what `sync` adds to it
- [ ] I know who gives a `flock` back when the program dies
- [ ] I can explain what a chain of seals proves, and what it doesn't
- [ ] All 37 tests pass

> [!CHECK]
> `./sootprint changes` keeps reporting a change until you approve it, and `verify` notices when you edit a single letter in the log.

Next: [F1.4: Many servers at once](/tracks/linux-full-scale/f1-4-many)
