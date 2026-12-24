---
title: "F1.2: What has changed, and does it matter?"
group: "Level 1: Solid (sootprint)"
summary: Compare two prints of a machine, let rules decide what's an alarm, and let exceptions run out by themselves.
decks: [sysrecon-linux]
labs: [linux-pipes-and-text]
tags: [linux, bash, detection]
---
## What you'll build

Between Monday and Friday, four things happened on the server. This is what sootprint says about them:

```text
$ ./sootprint diff monday friday
ALARM  account backup2 is new
        uid=1001 gid=1001 home=/home/backup2 shell=/bin/bash password=locked
        (who can log in has changed)
ALARM  file /etc/crontab is changed
      - mode=644
      + mode=666
        (starts by itself)
ALARM  file /etc/ssh/sshd_config.d/10-tmp.conf is new
        mode=644 owner=root:root sha256=e7be8a5b180550215af6a66239c48495
        (decides who gets in)
ALARM  group sudo is changed
      - members=ubuntu
      + members=ubuntu,backup2
        (who can become root has changed)
NOTICE  file /etc/subgid is changed
      - sha256=25ac6e37e5d790da9c558cb3ad26badf
      + sha256=73baf7f8f6c3eb2f3234d9810be3287c
NOTICE  file /etc/subgid- is changed
      - sha256=e3b0c44298fc1c149afbf4c8996fb924
      + sha256=25ac6e37e5d790da9c558cb3ad26badf
NOTICE  file /etc/subuid is changed
      - sha256=25ac6e37e5d790da9c558cb3ad26badf
      + sha256=73baf7f8f6c3eb2f3234d9810be3287c
NOTICE  file /etc/subuid- is changed
      - sha256=e3b0c44298fc1c149afbf4c8996fb924
      + sha256=25ac6e37e5d790da9c558cb3ad26badf
NOTICE  group backup2 is new
        gid=1001 members=
NOTICE  package tree is gone
        2.3.1-1 installed
4 alarms, 6 notices
```

## What you'll learn

- why `diff` is the wrong tool for this
- joining two files in `awk` with an array
- keeping **finding** a difference and **judging** it apart
- rules that a person can read, change and explain
- exceptions that nobody has to remember

## Break it: plain diff

`diff` compares lines. Our prints have lines. So why write anything? Take one print with `sudo` and one without:

```text
$ ./sootprint collect > careless
$ diff monday careless | grep -c '^<'
983
$ diff monday careless | grep -E '^[<>] (port|unknown|looked.port)'
< looked        port    5
< port  tcp/0.0.0.0:22  systemd
< port  tcp/127.0.0.53%lo:53    systemd-resolve
< port  tcp/127.0.0.54:53       systemd-resolve
< port  udp/127.0.0.53%lo:53    systemd-resolve
< port  udp/127.0.0.54:53       systemd-resolve
> unknown       account /home/ubuntu/sootprint/lib/collect.sh: line 11: /etc/shadow: Permission denied
> unknown       file    /home/ubuntu/sootprint/lib/collect.sh: line 72: /etc/chrony/chrony.keys: Permission denied
> unknown       port    only root sees which program listens
> unknown       suid    find: '/home/backup2': Permission denied
```

`diff` says that all ports are closed and all accounts are gone. Somebody who reads that at night restarts a server that has nothing wrong with it. We know better, since `unknown` is in the file, but `diff` can't know what our lines mean.

It has a second weakness. When a hash changes, `diff` shows two long lines, and you look for the part that's different. And it has no opinion. A new package and a new key for root look alike.

## Step 1: find the differences

`lib/compare.sh` starts with a function that knows our format, and nothing else:

```bash
# compare OLD NEW: one line for each difference: what TAB kind TAB name TAB old value TAB new value
#   what is new, gone, changed or unseen (we couldn't look this time, so we can't say)
compare() {
  awk -F '\t' -v OFS='\t' '
    FNR == 1 { file++; next }
    /^end /  { next }
    $1 == "looked"  { looked[file, $2] = 1; next }
    $1 == "unknown" { if (file == 2) print "unseen", $2, "*", "", $3; next }
    file == 1       { old[$1 FS $2] = $3; next }
    !looked[1, $1]  { next }                             # nothing to compare it with
    !(($1 FS $2) in old)      { print "new", $1, $2, "", $3; next }
    old[$1 FS $2] "" != $3 "" { print "changed", $1, $2, old[$1 FS $2], $3 }
                              { delete old[$1 FS $2] }
    END { for (key in old) { split(key, k); if (looked[2, k[1]]) print "gone", k[1], k[2], old[key], "" } }
  ' "$1" "$2" | sort -t $'\t' -k 2,3
}
```

`FNR` counts the lines of the current file, and it's 1 at the start of each. So `file` is 1 while `awk` reads the old print, and 2 while it reads the new one. The facts of the old print go into an array, under their kind and name. Each fact of the new one takes its partner out. What's left at the end has no partner, so it's gone.

The interesting part is what it does **not** say:

| Old print | New print | We say |
|---|---|---|
| has the fact | looked, and it isn't there | `gone` |
| has the fact | `unknown` | `unseen`, once for the kind |
| has the fact | nobody looked at this kind | nothing |
| never looked | has the fact | nothing: there's nothing to compare it with |

```text
$ (. lib/compare.sh; compare monday careless)
unseen  account *               /home/ubuntu/sootprint/lib/collect.sh: line 11: /etc/shadow: Permission denied
unseen  file    *               /home/ubuntu/sootprint/lib/collect.sh: line 72: /etc/chrony/chrony.keys: Permission denied
new     group   backup2         gid=1001 members=
changed group   sudo    gid=27 members=ubuntu   gid=27 members=ubuntu,backup2
gone    package tree    2.3.1-1 installed
unseen  port    *               only root sees which program listens
unseen  suid    *               find: '/home/backup2': Permission denied
```

Two lines that are true, in place of more than thirty that aren't.

> [!NOTE]
> The function always sorts its result, because `for (key in old)` runs through an array in any order it likes. A program whose output changes from one run to the next is hard to test, and hard to trust.

## Step 2: rules that people can read

What matters is different in each company. So it doesn't belong in the code. It goes into a file:

```text
# level  kind     name                             why
# The first line that fits decides. In a name, * stands for anything and ? for one character.
# `until=2027-01-31` before the reason makes a rule run out after that day.

ignore   file     /etc/.pwd.lock                   an empty file that programs lock
ignore   file     /etc/ld.so.cache                 written again after every update
ignore   file     /etc/resolv.conf                 comes from the network
ignore   file     /etc/passwd*                     `account` says what changed in it
ignore   file     /etc/shadow*                     `account` says what changed in it
ignore   file     /etc/group*                      `group` says what changed in it
ignore   file     /etc/gshadow*                    `group` says what changed in it

alarm    account  *                                who can log in has changed
alarm    key      *                                somebody can log in with a different key
alarm    group    sudo                             who can become root has changed
alarm    group    adm                              who can read all logs has changed
alarm    suid     *                                a program that runs with the rights of its owner
alarm    port     *                                something else listens for connections

alarm    file     /etc/ld.so.preload               would be loaded into every program
alarm    file     /etc/sudoers*                    who can become root has changed
alarm    file     /etc/pam.d/*                     decides who gets in
alarm    file     /etc/ssh/*                       decides who gets in
alarm    file     /etc/cron*                       starts by itself
alarm    file     /etc/systemd/system/*            starts by itself
alarm    unit     *                                starts by itself

notice   package  *
notice   *        *
```

**The first line that fits decides.** That's how a firewall works, too, and it lets you put an exception above a general rule. There's one more decision in there that's easy to miss. If **no** rule fits, the difference is reported as a notice. Somebody will add a new kind one day and forget the rules. Then they'll get too many reports, not too few.

And `unseen` never gets as far as the rules. No line in the file, not even `ignore * *`, can hide that we couldn't look:

```bash
# judge: read differences, print those that matter with their level and reason in front
judge() {
  local what kind name old new i
  while IFS= read -r line; do
    mapfile -t -d $'\t' field <<<"$line"         # `read` would swallow the empty fields
    what=${field[0]} kind=${field[1]} name=${field[2]} old=${field[3]} new=${field[4]%$'\n'}
    if [ "$what" = unseen ]; then
      printf '%s\t' alarm "we don't know what changed there" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
      continue
    fi
    for i in "${!RULE_LEVEL[@]}"; do
      # the patterns are patterns on purpose
      # shellcheck disable=SC2053
      if [[ $kind == ${RULE_KIND[i]} && $name == ${RULE_NAME[i]} ]]; then
        [ "${RULE_LEVEL[i]}" = ignore ] && continue 2
        printf '%s\t' "${RULE_LEVEL[i]}" "${RULE_WHY[i]}" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
        continue 2
      fi
    done
    printf '%s\t' notice "no rule covers this" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
  done
}
```

> [!PITFALL]
> `mapfile -d $'\t'` takes the line apart, and not `IFS=$'\t' read`. For `read`, a tab is white space, and several of them in a row count as one. An empty field in the middle would vanish, and everything after it would move up by one.

`[[ $name == ${RULE_NAME[i]} ]]` has no quotes on the right on purpose. Without quotes, it's a pattern, and `*` works. With quotes, it's just text.

## Step 3: exceptions with an end

You're moving a server, and for two weeks its settings change every day. So you ignore them. Two years later, they're still ignored, and that's where the attacker sits.

```text
ignore   file   /etc/nginx/*   until=2027-01-15   moving to the new proxy, ticket 4711
```

After that day, the rule is gone, and the report mentions it until somebody deletes the line. An `ignore` **without a reason** is refused when the file is read:

```text
$ printf 'ignore file /etc/nginx/*\n' > /tmp/rules
$ SOOT_RULES=/tmp/rules ./sootprint diff monday friday
sootprint: /tmp/rules, line 1: say why it can be ignored
$ printf 'ignore file * until=2026-06-30 moving house\nignore * * the rest is fine\n' > /tmp/rules
$ SOOT_RULES=/tmp/rules SOOT_TODAY=2026-06-30 ./sootprint diff monday friday; echo "answer: $?"
nothing to report
answer: 0
$ SOOT_RULES=/tmp/rules SOOT_TODAY=2026-07-01 ./sootprint diff monday friday; echo "answer: $?"
nothing to report
/tmp/rules, line 1: this rule ran out on 2026-06-30: ignore file *
answer: 1
```

`SOOT_TODAY` is there for the tests. A program that asks the clock deep inside can't be tested for next year. Let the date come in from outside.

> [!TIP]
> Dates in the form `2026-06-30` can be compared as text, and the order is right. That's the best reason for this way of writing them.

## Step 4: an answer for other programs

The **exit status** is the answer for programs, just as the report is the answer for people:

- `0`: nothing to report
- `1`: there's something in the report
- `2`: it couldn't be done

`diff` and `grep` do it the same way. Keep 1 and 2 apart. If a wrong file name gave the same answer as "something changed", a script couldn't tell a finding from a mistake.

## Step 5: what the tests check

Most of them make two tiny prints and compare the result with what you'd say yourself. One of them is of another kind. It doesn't know the right answer, only something that must always be true:

```bash
test_comparing_there_and_back() {
  snapshot a group/a=1 group/b=2 file/c=3; snapshot b group/b=3 file/c=3 file/d=4
  local there back
  there=$(changed | awk -F '|' '{ print $1, $2, $3 }' | sed 's/^new/GONE/; s/^gone/NEW/' | tr '[:upper:]' '[:lower:]')
  mv a c; mv b a; mv c b
  back=$(changed | awk -F '|' '{ print $1, $2, $3 }')
  same "$there" "$back"
  mv b a2; cp a b; rm a2
  same "" "$(changed)"
}
```

Compare in the other direction, and new must become gone, with everything else the same. And a print compared with itself has no differences. Tests like these find mistakes that you haven't thought of.

```text
$ bash tests/run.sh
27 passed, 0 failed
```

## Practice

**1.** You want an alarm for each new account with the user id 0, whatever its name is. The rules only look at names. What are your choices?

:::answer
You could let a rule look at the value as well, with a fifth column. Or you leave the rules simple, and add a kind to `collect.sh`: `fact superuser "$name" ...` for every account with the id 0. The second one is better here. The rules stay easy to read, and the thing that you care about has a name.
:::

**2.** Write a rule that ignores `/etc/hosts` until the end of March 2027. Where in the file must it go?

:::solution The rule
```text
ignore   file   /etc/hosts   until=2027-03-31   the new names are added by hand
```

It has to be above `notice * *`, since the first line that fits decides. Above all others is a good place for exceptions, because then you see them first.
:::

**3.** Why does `report` show only the words that differ, and `new` and `gone` show the whole value?

:::answer
For a change, you want to know what's different, and the rest would hide it. If something is new, all of it is news. If it's gone, the value may be the only place where you can still read what it was.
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

usage() {
  cat <<'END'
usage: sootprint COMMAND

  collect [KIND...]     print the facts about this machine (all kinds, or only these)
  check FILE            is FILE a complete snapshot?
  kinds                 list the kinds of facts
  diff OLD NEW          what changed between two snapshots, judged by the rules

The answer of diff: 0 nothing to report, 1 there's something, 2 it couldn't be done.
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
  kinds) bash "$HERE/lib/collect.sh" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution rules
```text
# level  kind     name                             why
# The first line that fits decides. In a name, * stands for anything and ? for one character.
# `until=2027-01-31` before the reason makes a rule run out after that day.

ignore   file     /etc/.pwd.lock                   an empty file that programs lock
ignore   file     /etc/ld.so.cache                 written again after every update
ignore   file     /etc/resolv.conf                 comes from the network
ignore   file     /etc/passwd*                     `account` says what changed in it
ignore   file     /etc/shadow*                     `account` says what changed in it
ignore   file     /etc/group*                      `group` says what changed in it
ignore   file     /etc/gshadow*                    `group` says what changed in it

alarm    account  *                                who can log in has changed
alarm    key      *                                somebody can log in with a different key
alarm    group    sudo                             who can become root has changed
alarm    group    adm                              who can read all logs has changed
alarm    suid     *                                a program that runs with the rights of its owner
alarm    port     *                                something else listens for connections

alarm    file     /etc/ld.so.preload               would be loaded into every program
alarm    file     /etc/sudoers*                    who can become root has changed
alarm    file     /etc/pam.d/*                     decides who gets in
alarm    file     /etc/ssh/*                       decides who gets in
alarm    file     /etc/cron*                       starts by itself
alarm    file     /etc/systemd/system/*            starts by itself
alarm    unit     *                                starts by itself

notice   package  *
notice   *        *
```
:::

:::solution lib/compare.sh
```bash
# shellcheck shell=bash
# Comparing two snapshots, and deciding what matters. Nothing in this file looks at the machine.

# compare OLD NEW: one line for each difference: what TAB kind TAB name TAB old value TAB new value
#   what is new, gone, changed or unseen (we couldn't look this time, so we can't say)
compare() {
  awk -F '\t' -v OFS='\t' '
    FNR == 1 { file++; next }
    /^end /  { next }
    $1 == "looked"  { looked[file, $2] = 1; next }
    $1 == "unknown" { if (file == 2) print "unseen", $2, "*", "", $3; next }
    file == 1       { old[$1 FS $2] = $3; next }
    !looked[1, $1]  { next }                             # nothing to compare it with
    !(($1 FS $2) in old)      { print "new", $1, $2, "", $3; next }
    old[$1 FS $2] "" != $3 "" { print "changed", $1, $2, old[$1 FS $2], $3 }
                              { delete old[$1 FS $2] }
    END { for (key in old) { split(key, k); if (looked[2, k[1]]) print "gone", k[1], k[2], old[key], "" } }
  ' "$1" "$2" | sort -t $'\t' -k 2,3
}

# read_rules FILE TODAY: fill the arrays RULE_* or say which line is wrong
read_rules() {
  local file=$1 today=$2 level kind name rest number=0
  RULE_LEVEL=() RULE_KIND=() RULE_NAME=() RULE_WHY=() RULE_OVER=()
  while read -r level kind name rest || [ -n "$level" ]; do
    number=$((number + 1))
    [[ $level == '' || $level == '#'* ]] && continue
    [[ $level == alarm || $level == notice || $level == ignore ]] || rule_error "'$level' isn't alarm, notice or ignore" || return
    [ -n "$name" ] || rule_error "a rule has a level, a kind and a name" || return
    if [[ $rest == until=* ]]; then
      [[ $rest =~ ^until=([0-9]{4}-[0-9]{2}-[0-9]{2})( |$) ]] || rule_error "write the date as until=2027-01-31" || return
      if [[ ${BASH_REMATCH[1]} < $today ]]; then
        RULE_OVER+=("$file, line $number: this rule ran out on ${BASH_REMATCH[1]}: $level $kind $name")
        continue
      fi
      rest=${rest#until=* }
    fi
    if [ "$level" = ignore ] && [ -z "$rest" ]; then rule_error "say why it can be ignored" || return; fi
    RULE_LEVEL+=("$level") RULE_KIND+=("$kind") RULE_NAME+=("$name") RULE_WHY+=("$rest")
  done <"$file"
}

rule_error() { echo "sootprint: $file, line $number: $1" >&2; return 2; }

# judge: read differences, print those that matter with their level and reason in front
judge() {
  local what kind name old new i
  while IFS= read -r line; do
    mapfile -t -d $'\t' field <<<"$line"         # `read` would swallow the empty fields
    what=${field[0]} kind=${field[1]} name=${field[2]} old=${field[3]} new=${field[4]%$'\n'}
    if [ "$what" = unseen ]; then
      printf '%s\t' alarm "we don't know what changed there" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
      continue
    fi
    for i in "${!RULE_LEVEL[@]}"; do
      # the patterns are patterns on purpose
      # shellcheck disable=SC2053
      if [[ $kind == ${RULE_KIND[i]} && $name == ${RULE_NAME[i]} ]]; then
        [ "${RULE_LEVEL[i]}" = ignore ] && continue 2
        printf '%s\t' "${RULE_LEVEL[i]}" "${RULE_WHY[i]}" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
        continue 2
      fi
    done
    printf '%s\t' notice "no rule covers this" "$what" "$kind" "$name" "$old"; printf '%s\n' "$new"
  done
}

# report: make judged differences readable, alarms first
report() {
  sort -s -t $'\t' -k 1,1 | awk -F '\t' '
    { level[$1]++
      if ($3 == "unseen") print toupper($1) "  " $4 ": we could not look"
      else                print toupper($1) "  " $4 " " $5 " is " $3
      if ($3 == "changed") words($6, $7)
      else if ($6 $7 != "") print "        " $6 $7
      if ($2 != "") print "        (" $2 ")" }
    function words(old, new,   a, b, n, m, i, gone, come) {          # only the words that differ
      n = split(old, a, " "); m = split(new, b, " ")
      for (i = 1; i <= n; i++) if (index(" " new " ", " " a[i] " ") == 0) gone = gone " " a[i]
      for (i = 1; i <= m; i++) if (index(" " old " ", " " b[i] " ") == 0) come = come " " b[i]
      if (gone != "") print "      -" gone
      if (come != "") print "      +" come }
    END { if (NR == 0) print "nothing to report"
          else printf "%d alarm%s, %d notice%s\n", level["alarm"], level["alarm"] == 1 ? "" : "s", level["notice"], level["notice"] == 1 ? "" : "s" }'
}
```
:::

:::solution tests/test_compare.sh
```bash
# shellcheck shell=bash
# snapshot FILE [KIND/NAME=VALUE...]: a whole snapshot with these facts; every kind in it was looked at
snapshot() {
  local file=$1 f kind; shift
  # shellcheck disable=SC1091
  . "$HERE/../lib/facts.sh"
  for f in "$@"; do
    kind=${f%%/*}
    if [ "$kind" = unknown ]; then fact unknown "$(cut -d / -f 2 <<<"$f")" "it broke"; continue; fi
    f=${f#*/}
    [ "$f" = - ] || fact "$kind" "${f%%=*}" "${f#*=}"
    fact looked "$kind" 1
  done | sort -u | seal_snapshot web1 2026-12-24T18:00:00Z >"$file"
}
# changed: the differences between a and b as one line each, with | in place of the tabs
# shellcheck disable=SC1091
changed() { (. "$HERE/../lib/compare.sh"; compare a b | tr '\t' '|'); }

test_new_gone_and_changed() {
  snapshot a group/x=1 group/y=2 group/z=3
  snapshot b group/w=0 group/x=1 group/y=5
  same "new|group|w||0
changed|group|y|2|5
gone|group|z|3|" "$(changed)"
}

test_numbers_are_compared_as_text() {
  snapshot a package/x=1.10; snapshot b package/x=1.1
  same "changed|package|x|1.10|1.1" "$(changed)"
}

test_what_we_could_not_see_is_not_gone() {
  snapshot a port/tcp:22=sshd group/x=1; snapshot b unknown/port group/x=1
  same "unseen|port|*||it broke" "$(changed)"
}

test_a_kind_nobody_asked_for_is_not_gone() {
  snapshot a port/tcp:22=sshd group/x=1; snapshot b group/x=1
  same "" "$(changed)"
}

test_a_kind_seen_for_the_first_time_is_not_new() {
  snapshot a group/x=1; snapshot b port/tcp:22=sshd group/x=1
  same "" "$(changed)"
}

test_the_last_one_of_a_kind_can_go() {
  snapshot a port/tcp:22=sshd; snapshot b port/-
  same "gone|port|tcp:22|sshd|" "$(changed)"
}

test_comparing_there_and_back() {
  snapshot a group/a=1 group/b=2 file/c=3; snapshot b group/b=3 file/c=3 file/d=4
  local there back
  there=$(changed | awk -F '|' '{ print $1, $2, $3 }' | sed 's/^new/GONE/; s/^gone/NEW/' | tr '[:upper:]' '[:lower:]')
  mv a c; mv b a; mv c b
  back=$(changed | awk -F '|' '{ print $1, $2, $3 }')
  same "$there" "$back"
  mv b a2; cp a b; rm a2
  same "" "$(changed)"
}
```
:::

:::solution tests/test_rules.sh
```bash
# shellcheck shell=bash
# shellcheck disable=SC1091
. "$HERE/test_compare.sh"

test_the_first_rule_that_fits_decides() {
  printf 'ignore file /etc/a* noise\nalarm file * look\n' >rules
  snapshot a file/-; snapshot b file//etc/abc=1 file//etc/b=2
  SOOT_RULES=rules fails soot diff a b
  same "ALARM  file /etc/b is new
        2
        (look)
1 alarm, 0 notices" "$(cat out)"
}

test_what_no_rule_covers_is_still_reported() {
  echo 'ignore file * noise' >rules
  snapshot a group/-; snapshot b group/x=1
  SOOT_RULES=rules fails soot diff a b
  has "no rule covers this" "$(cat out)"
}

test_no_rule_can_hide_that_we_could_not_look() {
  echo 'ignore * * noise' >rules
  snapshot a port/-; snapshot b unknown/port
  SOOT_RULES=rules fails soot diff a b
  has "ALARM  port: we could not look" "$(cat out)"
}

test_a_rule_runs_out_and_says_so() {
  echo 'ignore file * until=2026-12-31 we are moving' >rules
  snapshot a file/-; snapshot b file//etc/b=2
  export SOOT_RULES=rules
  same "nothing to report" "$(SOOT_TODAY=2026-12-31 soot diff a b)"
  SOOT_TODAY=2027-01-01 fails soot diff a b
  has "file /etc/b is new" "$(cat out)"
  has "line 1: this rule ran out on 2026-12-31" "$(cat out)"
}

test_mistakes_in_the_rules_are_found() {
  snapshot a file/-
  local line
  while read -r line; do
    printf '# a comment\n%s\n' "$line" >rules
    SOOT_RULES=rules fails soot diff a a
    has "rules, line 2: " "$(cat out)"
  done <<'END'
alram file *
alarm file
ignore file *
ignore file * until=31.12.2026 soon
END
}

test_only_the_words_that_differ_are_shown() {
  snapshot a "file//etc/a=mode=644 owner=root:root sha256=1"
  snapshot b "file//etc/a=mode=666 owner=root:root sha256=1"
  fails soot diff a b
  has "      - mode=644
      + mode=666" "$(cat out)"
}

test_the_rules_that_come_with_it_are_right() {
  snapshot a key/-; snapshot b key/ada/SHA256:x=ada@laptop
  fails soot diff a b
  has "ALARM  key ada/SHA256:x is new" "$(cat out)"
}
```
:::

## Self-check

- [ ] I can say why finding and judging are two functions
- [ ] I know what's reported when no rule fits, and why
- [ ] I know what 0, 1 and 2 mean as an answer
- [ ] All 27 tests pass

> [!CHECK]
> Change something on your practice machine, take a second print, and `diff` names it. Undo the change, and it says `nothing to report`.

Next: [F1.3: A memory that can't be bent](/tracks/linux-full-scale/f1-3-remember)
