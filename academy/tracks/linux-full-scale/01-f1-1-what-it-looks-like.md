---
title: "F1.1: What does this server look like?"
group: "Level 1: Solid (sootprint)"
summary: Write down everything that matters about a machine in one plain format, and never mix up "there's none" with "I couldn't look".
decks: [sysrecon-linux]
labs: [linux-bash-scripting]
tags: [linux, bash, hardening]
---
## What you'll build

A server was fine on Monday. On Friday somebody is mining coins on it. What has changed since Monday? You can only answer that if somebody wrote down what Monday looked like.

**sootprint** does that. It leaves a print of a machine, like a footprint in soot, and says what's different the next time. In this lesson it learns to take the print:

```text
$ sudo ./sootprint collect > monday
$ ./sootprint check monday && head -4 monday
sootprint 1 sparkbox 2026-12-24T19:05:49Z
account _apt    uid=42 gid=65534 home=/nonexistent shell=/usr/sbin/nologin password=locked
account _chrony uid=994 gid=994 home=/var/lib/chrony shell=/usr/sbin/nologin password=locked
account backup  uid=34 gid=34 home=/var/backups shell=/usr/sbin/nologin password=locked
$ cut -f 1 monday | uniq -c | sort -rn
    923 file
    353 package
     49 group
     27 account
     24 unit
     18 suid
      8 looked
      5 port
      1 sootprint 1 sparkbox 2026-12-24T19:05:49Z
      1 end 1407
$ grep '^port' monday
port    tcp/0.0.0.0:22  systemd
port    tcp/127.0.0.53%lo:53    systemd-resolve
port    tcp/127.0.0.54:53       systemd-resolve
port    udp/127.0.0.53%lo:53    systemd-resolve
port    udp/127.0.0.54:53       systemd-resolve
```

In F1.2 it compares two prints, in F1.3 it remembers them, in F1.4 it asks many servers at once, and in F1.5 you plant twelve back doors and see how many it finds.

## What you'll learn

- giving a shell program parts, and rules for what each part may do
- one plain format that `grep`, `cut` and `awk` can read, whatever is in a file name
- why `set -e` doesn't protect you where you think it does
- telling "nothing there" from "I don't know"
- testing a program that looks at a real machine without that machine

You need a practice machine with Ubuntu, such as the one from [LX0](/tracks/linux-foundations/lx00-setup). Everything until F1.4 only reads.

## Break it: the obvious version

You've probably written this script before:

```bash
#!/bin/bash
# snapshot.sh: write down what matters
set -euo pipefail

collect() {
  cat /etc/passwd
  ss -Hltn "$FILTER"
  dpkg-query -W
}

if collect > "$1"; then
  echo "complete"
fi
```

It has `set -euo pipefail`, so it stops at the first mistake. Doesn't it? `FILTER` holds a small typing error:

```text
$ FILTER='sport == :22' bash ~/try/snapshot.sh /tmp/good
complete
$ FILTER='sport = = :22' bash ~/try/snapshot.sh /tmp/bad 2>/dev/null
complete
$ grep -c ':22' /tmp/good /tmp/bad
/tmp/good:1
/tmp/bad:0
```

It said **complete** both times. In the second file, the port is missing. On Friday you'd compare the two and read that nobody can log in with SSH any more, which is wrong, or you'd miss a new port, which is worse.

Bash switches `set -e` off for everything that's called in an `if`, after `!`, or left of `&&` and `||`. That goes for the whole function and everything it calls. The function goes on after the mistake, and its last command decides the answer.

> [!PITFALL]
> You can't switch it on again. Even `set -e` inside of the function does nothing while its caller stands in an `if`. A function that's safe today becomes unsafe when somebody calls it in a different way next year.

## Step 1: a format first

Before any code, decide what a print looks like. Every fact is one line with three fields: a **kind**, a **name** and a **value**, with tabs between them.

```text
sootprint 1 web1 2026-12-24T18:56:14Z
port    tcp/0.0.0.0:22    sshd
suid    /usr/bin/passwd   mode=4755 owner=root:root sha256=6bfeb9ce...
end 2
```

Four decisions are in there:

- **One line for each fact**, so every tool you know can work with it. JSON would be nicer to look at and harder to compare.
- **The name says which thing it is, and the value how it is.** If `/usr/bin/passwd` gets a different hash, its name stays the same. That's how the next lesson knows that something was changed and not replaced.
- **Sorted, in the same order everywhere.** `LC_ALL=C` sorts by bytes. Without it, two machines with different languages sort in different ways.
- **A first and a last line.** The last line says how many facts there are. A file that was cut off can't have it.

A file name may contain a tab and even a new line. Somebody who wants to hide something could make a folder whose name looks like a second fact. So everything that goes into a line passes through one function:

```bash
# fact KIND NAME VALUE: one line, whatever is in the name
fact() {
  local text=("$@") i
  for i in "${!text[@]}"; do
    text[i]=${text[i]//\\/\\\\}
    text[i]=${text[i]//$'\t'/\\t}
    text[i]=${text[i]//$'\n'/\\n}
    text[i]=${text[i]//[[:cntrl:]]/?}
  done
  printf '%s\t%s\t%s\n' "${text[@]}"
}
```

The backslash comes first. If it came last, it would also double the backslashes that the other two lines have just added.

## Step 2: refuse half a file

```bash
# check_snapshot: read a snapshot, and refuse it unless all of it is there
check_snapshot() {
  awk -F '\t' '
    function bad(why) { print "sootprint: not a snapshot: " why > "/dev/stderr"; failed = 1; exit 1 }
    ended                { bad("something comes after the last line") }
    NR == 1              { if ($0 !~ /^sootprint 1 [A-Za-z0-9._-]+ [0-9TZ:-]+$/) bad("the first line is wrong")
                           next }
    /^end [0-9]+$/       { if ($0 != "end " NR - 2) bad("it says \"" $0 "\", and there are " NR - 2 " facts")
                           ended = 1; next }
    NF != 3 || $1 == ""  { bad("line " NR " has " NF " fields") }
    $0 "" <= last ""     { bad("line " NR " is out of order") }
                         { last = $0 }
    END { if (!failed && !ended) bad("it stops in the middle"); if (failed) exit 1 }'
```

It refuses anything that isn't exactly right, and says why. The test for it is simple and strong. It cuts a good file at **every single byte**, and none of the pieces may be accepted:

```bash
test_every_shorter_file_is_refused() {
  whole >s
  local size; size=$(wc -c <s)
  for ((n = 0; n < size - 1; n++)); do
    head -c "$n" s >part
    fails soot check part || { echo "    accepted with $n bytes"; return 1; }
  done
}
```

> [!TIP]
> `$0 "" <= last ""` looks odd. `awk` compares two fields as numbers if they look like numbers. Adding an empty text makes it compare them as text.

## Step 3: one function for each kind

`lib/collect.sh` is the only file that looks at the machine. Here's the one for accounts:

```bash
# who has an account, and can they log in with a password?
collect_account() {
  local name uid gid home shell state hash
  declare -A password=()
  while IFS=: read -r name hash _; do
    case $hash in
      '') state=none ;;                 # logs in without a password!
      '!'* | '*'*) state=locked ;;
      *) state="set" ;;
    esac
    password[$name]=$state
  done <"$ROOT/etc/shadow"
  while IFS=: read -r name _ uid gid _ home shell; do
    fact account "$name" "uid=$uid gid=$gid home=$home shell=$shell password=${password[$name]:-missing}"
  done <"$ROOT/etc/passwd"
}
```

An empty password field means that the account opens **without a password**. That's worth its own word in the value. The password hash itself never gets into the print. It would then lie around in every place where you keep prints.

Two things repeat in all of these functions:

- `$ROOT` in front of every path. It's empty on a real machine, and the tests put a folder there.
- File names travel from `find` to `read` with a zero byte in between (`\0` and `-d ''`). It's the only byte that can't be in a path.

The list of kinds isn't written down anywhere. `compgen -A function collect_` asks Bash which functions there are, so a new function is a new kind.

## Step 4: a process of its own for every kind

Now back to the trouble with `set -e`. We don't try to be clever with it. Each kind is collected by **a process of its own**:

```bash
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
```

A new process doesn't know that somebody called it left of `||`. In there, `set -euo pipefail` works as you'd expect. This also gives us two things for free. `timeout` can stop a kind that hangs, and output is only used when the process ended well.

Look at what happens in the `else`. The kind isn't left out. There's a line that says so:

```text
$ ./sootprint collect port group | grep -E '^(looked|unknown|port)'
looked  group   49
unknown port    only root sees which program listens
```

Without `sudo`, we can't see which program listens. **`unknown`** with a reason goes into the print, and the 49 groups get a **`looked`** with their number. If you left that out, "there are no open ports" and "I couldn't look" would be the same file.

That's the most important idea in this program. A tool that watches something must be able to say "I don't know". Most of them say "all is well" instead.

## Step 5: test it without a server

The tests build a tiny machine in a folder:

```bash
machine() {
  mkdir -p m/etc/ssh m/home/ada/.ssh m/usr/bin
  printf 'root:x:0:0:root:/root:/bin/bash\nada:x:1000:1000::/home/ada:/bin/bash\n' >m/etc/passwd
  printf 'root:!:20000::::::\nada::20000::::::\n' >m/etc/shadow
  printf 'root:x:0:\nsudo:x:27:ada\n' >m/etc/group
  export SOOT_ROOT=$PWD/m
}
```

And where a program is asked, such as `systemctl`, they put a fake one in front in the `PATH`. This one prints a line, and then breaks:

```bash
test_a_failure_in_the_middle_counts() {
  machine
  fake systemctl 'echo "ssh.service enabled enabled"; echo "lost the connection" >&2; exit 1'
  soot collect unit >s
  has "unknown"$'\t'"unit"$'\t'"lost the connection" "$(cat s)"
  same "" "$(grep '^unit' s || true)"
}
```

A half answer must not count. The one line that did arrive isn't in the print.

`tests/run.sh` is a test runner in 40 lines. It finds every function whose name starts with `test_`, and gives each one a process and an empty folder of its own, so that no test can depend on another:

```text
$ bash tests/run.sh
13 passed, 0 failed
$ shellcheck -x sootprint lib/*.sh tests/*.sh && echo "nothing to complain about"
nothing to complain about
```

## Practice

**1.** Add the kind `module`: the kernel modules that are loaded. The first column of `/proc/modules` has their names. What do you use as the value, and why not the last column?

:::solution One way to do it
```bash
# which modules are in the kernel?
collect_module() {
  local name size _
  while read -r name size _; do
    fact module "$name" "size=$size"
  done <"$ROOT/proc/modules"
}
```

The last column is the address in memory, which is different after every start. A value that changes by itself would report something every day, and after a week nobody would read the reports.
:::

**2.** `collect_port` asks for the user id first, and gives up without root. `ss` would work without root, too. Why not take what we can get?

:::answer
Without root, `ss` leaves the names of the programs out. A print taken with root and one taken without would then differ in every single port, and nothing has changed on the machine. Half an answer that looks like a whole one is worse than none.
:::

**3.** Somebody makes a folder with the name `x`, a new line, `port`, a tab and `tcp` in `/etc`, and puts a file in it. What's in the print?

:::answer
One line of the kind `file`, with `\n` and `\t` in its name as letters. `test_a_name_cannot_forge_a_fact` does exactly this. Without `fact`, it would be two lines, and the second one would say that a port is open.
:::

## The files

Put them in a folder called `sootprint`, and make the main program executable with `chmod +x sootprint`.

:::solution sootprint
```bash
#!/bin/bash
# sootprint: what does this machine look like, and what has changed?
set -euo pipefail
export LC_ALL=C                         # the same order of lines on every machine
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck source=lib/facts.sh
. "$HERE/lib/facts.sh"

usage() {
  cat <<'END'
usage: sootprint COMMAND

  collect [KIND...]     print the facts about this machine (all kinds, or only these)
  check FILE            is FILE a complete snapshot?
  kinds                 list the kinds of facts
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
  kinds) bash "$HERE/lib/collect.sh" ;;
  help | -h | --help) usage ;;
  *) usage >&2; exit 2 ;;
esac
```
:::

:::solution lib/collect.sh
```bash
#!/bin/bash
# Looks at the machine and prints facts. Reads only, never changes anything.
# collect.sh KIND prints the facts of one kind. Without KIND it lists the kinds.
set -euo pipefail
export LC_ALL=C
# shellcheck source=lib/facts.sh
. "$(dirname "${BASH_SOURCE[0]}")/facts.sh"
ROOT=${SOOT_ROOT:-}                     # the tests put a small made-up machine here

# who has an account, and can they log in with a password?
collect_account() {
  local name uid gid home shell state hash
  declare -A password=()
  while IFS=: read -r name hash _; do
    case $hash in
      '') state=none ;;                 # logs in without a password!
      '!'* | '*'*) state=locked ;;
      *) state="set" ;;
    esac
    password[$name]=$state
  done <"$ROOT/etc/shadow"
  while IFS=: read -r name _ uid gid _ home shell; do
    fact account "$name" "uid=$uid gid=$gid home=$home shell=$shell password=${password[$name]:-missing}"
  done <"$ROOT/etc/passwd"
}

# who is in which group?
collect_group() {
  local name gid members
  while IFS=: read -r name _ gid members; do
    fact group "$name" "gid=$gid members=$members"
  done <"$ROOT/etc/group"
}

# which keys open which account?
collect_key() {
  local user home file line
  while IFS=: read -r user _ _ _ _ home _; do
    for file in "$ROOT$home/.ssh/authorized_keys" "$ROOT$home/.ssh/authorized_keys2"; do
      [ -e "$file" ] || continue
      while read -r line || [ -n "$line" ]; do
        [[ $line == '' || $line == '#'* ]] && continue
        fact key "$user/$(ssh-keygen -lf - <<<"$line" | awk '{ print $2 }')" "$(key_options "$line")"
      done <"$file"
    done
  done <"$ROOT/etc/passwd"
}

# key_options LINE: the options and the comment, without the key itself
key_options() {
  sed -E 's/(ssh-(ed25519|rsa|dss)|ecdsa-sha2-[a-z0-9-]+|sk-[a-z0-9@.-]+) [A-Za-z0-9+/=]+ ?/| /' <<<"$1"
}

# which programs run with the rights of their owner, whoever starts them?
collect_suid() {
  local path mode owner
  find "$ROOT/" -xdev -type f -perm /6000 -printf '%m %u:%g %P\0' |
    while read -r -d '' mode owner path; do
      fact suid "/$path" "mode=$mode owner=$owner sha256=$(sha256sum <"$ROOT/$path" | cut -c 1-32)"
    done
}

# which settings are in /etc?
collect_file() {
  local path mode owner target
  find "$ROOT/etc" \( -type f -o -type l \) -printf '%m %u:%g %P\0' |
    while read -r -d '' mode owner path; do
      if [ -L "$ROOT/etc/$path" ]; then
        target=$(readlink "$ROOT/etc/$path")
        fact file "/etc/$path" "link=$target"
      else
        fact file "/etc/$path" "mode=$mode owner=$owner sha256=$(sha256sum <"$ROOT/etc/$path" | cut -c 1-32)"
      fi
    done
}

# what starts by itself?
collect_unit() {
  local name state _
  systemctl list-unit-files --state=enabled --no-legend --plain --no-pager |
    while read -r name state _; do
      fact unit "$name" "$state"
    done
}

# who listens for connections?
collect_port() {
  local proto address process _
  [ "$(id -u)" = 0 ] || { echo "only root sees which program listens" >&2; return 1; }
  ss -Hlntup |
    while read -r proto _ _ _ address _ process; do
      [[ $process =~ \"([^\"]+)\" ]] && process=${BASH_REMATCH[1]}
      fact port "$proto/$address" "${process:-the kernel}"
    done
}

# what's installed?
collect_package() {
  local name version state
  dpkg-query -W -f '${binary:Package}\t${Version}\t${db:Status-Status}\n' |
    while IFS=$'\t' read -r name version state; do
      [ "$state" = not-installed ] || fact package "$name" "$version $state"
    done
}

if [ $# = 0 ]; then
  compgen -A function collect_ | sed 's/^collect_//'
else
  "collect_$1"
fi
```
:::

:::solution lib/facts.sh
```bash
# shellcheck shell=bash
# The format of a snapshot. Nothing in this file looks at the machine.
#
#   sootprint 1 <host> <time>
#   <kind> TAB <name> TAB <value>        sorted, one fact in each line
#   end <number of facts>
#
# Two kinds are about the search itself: "looked <kind> <count>", and "unknown <kind> <reason>"
# when we couldn't look. Without them, "there's none" and "I don't know" would be the same.

# fact KIND NAME VALUE: one line, whatever is in the name
fact() {
  local text=("$@") i
  for i in "${!text[@]}"; do
    text[i]=${text[i]//\\/\\\\}
    text[i]=${text[i]//$'\t'/\\t}
    text[i]=${text[i]//$'\n'/\\n}
    text[i]=${text[i]//[[:cntrl:]]/?}
  done
  printf '%s\t%s\t%s\n' "${text[@]}"
}

# seal_snapshot HOST TIME: put a first and a last line round the facts
seal_snapshot() {
  awk -v host="$1" -v time="$2" '
    BEGIN { print "sootprint 1 " host " " time }
          { print }
    END   { print "end " NR }'
}

# check_snapshot: read a snapshot, and refuse it unless all of it is there
check_snapshot() {
  awk -F '\t' '
    function bad(why) { print "sootprint: not a snapshot: " why > "/dev/stderr"; failed = 1; exit 1 }
    ended                { bad("something comes after the last line") }
    NR == 1              { if ($0 !~ /^sootprint 1 [A-Za-z0-9._-]+ [0-9TZ:-]+$/) bad("the first line is wrong")
                           next }
    /^end [0-9]+$/       { if ($0 != "end " NR - 2) bad("it says \"" $0 "\", and there are " NR - 2 " facts")
                           ended = 1; next }
    NF != 3 || $1 == ""  { bad("line " NR " has " NF " fields") }
    $0 "" <= last ""     { bad("line " NR " is out of order") }
                         { last = $0 }
    END { if (!failed && !ended) bad("it stops in the middle"); if (failed) exit 1 }'
}
```
:::

:::solution tests/run.sh
```bash
#!/bin/bash
# tests/run.sh [WORD]: run every function called test_* in tests/test_*.sh, or only those with WORD
# in their name. Each test gets a process and an empty folder of its own.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)

same() { [ "$1" = "$2" ] || { diff <(echo "$1") <(echo "$2") | sed 's/^/    /'; return 1; }; }
has() { [[ $2 == *"$1"* ]] || { printf '    "%s" is missing in:\n%s\n' "$1" "$2"; return 1; }; }
fails() { local s=0; "$@" >out 2>&1 || s=$?; [ "$s" != 0 ] || { echo "    should have failed: $*"; return 1; }; }

if [ "${1:-}" = --one ]; then
  # shellcheck disable=SC2317,SC2329  # the tests call it
  soot() { bash "$HERE/../sootprint" "$@"; }
  # shellcheck disable=SC1090
  . "$2"
  "$3"
  exit
fi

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

:::solution tests/test_collect.sh
```bash
# shellcheck shell=bash
# A small made-up machine, so that the tests give the same answer everywhere.

machine() {
  mkdir -p m/etc/ssh m/home/ada/.ssh m/usr/bin
  printf 'root:x:0:0:root:/root:/bin/bash\nada:x:1000:1000::/home/ada:/bin/bash\n' >m/etc/passwd
  printf 'root:!:20000::::::\nada::20000::::::\n' >m/etc/shadow
  printf 'root:x:0:\nsudo:x:27:ada\n' >m/etc/group
  export SOOT_ROOT=$PWD/m
}

# fake NAME LINE...: a program in the PATH that does these lines
fake() {
  mkdir -p bin
  { echo '#!/bin/sh'; printf '%s\n' "${@:2}"; } >"bin/$1"
  chmod +x "bin/$1"; export PATH=$PWD/bin:$PATH
}

# show KIND: the facts of one kind, with | in place of the tabs
show() { soot collect "$1" | grep "^$1" | tr '\t' '|'; }

test_an_account_without_a_password_is_seen() {
  machine
  same "account|ada|uid=1000 gid=1000 home=/home/ada shell=/bin/bash password=none
account|root|uid=0 gid=0 home=/root shell=/bin/bash password=locked" "$(show account)"
}

test_members_of_a_group() {
  machine
  has "group|sudo|gid=27 members=ada" "$(show group)"
}

test_a_key_is_named_by_its_fingerprint() {
  machine
  ssh-keygen -qt ed25519 -N '' -C 'ada@laptop' -f k
  { echo "# my keys"; echo; echo "from=\"192.0.2.0/24\" $(cat k.pub)"; } >m/home/ada/.ssh/authorized_keys
  same "key|ada/$(ssh-keygen -lf k.pub | cut -d ' ' -f 2)|from=\"192.0.2.0/24\" | ada@laptop" "$(show key)"
}

test_the_last_key_counts_without_a_newline_too() {
  machine
  ssh-keygen -qt ed25519 -N '' -C hidden -f k
  printf '%s' "$(cat k.pub)" >m/home/ada/.ssh/authorized_keys
  has "| hidden" "$(show key)"
}

test_a_program_with_the_rights_of_its_owner() {
  machine
  echo hello >m/usr/bin/tool; chmod 4755 m/usr/bin/tool
  echo hello >m/usr/bin/other; chmod 755 m/usr/bin/other
  local hash; hash=$(echo hello | sha256sum | cut -c 1-32)
  has "suid|/usr/bin/tool|mode=4755 owner=$(id -un):$(id -gn) sha256=$hash" "$(show suid)"
  same 1 "$(show suid | wc -l)"
}

test_a_name_cannot_forge_a_fact() {
  machine
  mkdir "m/etc/x"$'\n'"port"$'\t'"tcp"
  touch "m/etc/x"$'\n'"port"$'\t'"tcp/0.0.0.0:22"$'\t'"sshd"
  soot collect file >s
  soot check s
  same "" "$(grep '^port' s || true)"
  has '/etc/x\nport\ttcp/0.0.0.0:22\tsshd' "$(cat s)"
}

test_a_kind_that_cannot_be_read_is_unknown_and_not_empty() {
  machine
  rm m/etc/shadow
  soot collect account group >s
  has "unknown"$'\t'"account"$'\t' "$(cat s)"
  same "" "$(grep '^account' s || true)"
  has "looked"$'\t'"group"$'\t'"2" "$(cat s)"
}

test_a_failure_in_the_middle_counts() {
  machine
  fake systemctl 'echo "ssh.service enabled enabled"; echo "lost the connection" >&2; exit 1'
  soot collect unit >s
  has "unknown"$'\t'"unit"$'\t'"lost the connection" "$(cat s)"
  same "" "$(grep '^unit' s || true)"
}

test_a_collector_that_hangs_is_stopped() {
  machine
  fake systemctl 'exec sleep 60'
  SOOT_PATIENCE=1 soot collect unit >s
  has "unknown"$'\t'"unit"$'\t'"took too long" "$(cat s)"
}

test_an_unknown_kind_is_a_mistake() {
  machine
  fails soot collect acount
  has "there's no kind 'acount'" "$(cat out)"
}
```
:::

:::solution tests/test_facts.sh
```bash
# shellcheck shell=bash
whole() { printf 'sootprint 1 web1 2026-12-24T18:00:00Z\ngroup\ta\tgid=1\ngroup\tb\tgid=2\nend 2\n'; }

test_a_whole_snapshot_is_accepted() { whole >s; soot check s; }

test_every_shorter_file_is_refused() {
  whole >s
  local size; size=$(wc -c <s)
  for ((n = 0; n < size - 1; n++)); do
    head -c "$n" s >part
    fails soot check part || { echo "    accepted with $n bytes"; return 1; }
  done
}

test_other_damage_is_refused() {
  whole | sed 2d >s; fails soot check s; has 'there are 1 facts' "$(cat out)"
  whole | sed '2{h;d};3G' >s; fails soot check s; has 'out of order' "$(cat out)"
  { whole; whole; } >s; fails soot check s; has 'after the last line' "$(cat out)"
  whole | sed '3s/\t/ /' >s; fails soot check s; has 'line 3 has 2 fields' "$(cat out)"
}
```
:::

## Self-check

- [ ] I can say when Bash ignores `set -e`, and what I do about it
- [ ] I know what `looked` and `unknown` are for
- [ ] I can explain why the names of files end with a zero byte on their way
- [ ] All 13 tests pass

> [!CHECK]
> `sudo ./sootprint collect > monday` writes a complete print of your machine in a few seconds, and `./sootprint check` refuses it as soon as you delete one line.

Next: [F1.2: What has changed, and does it matter?](/tracks/linux-full-scale/f1-2-changed)
