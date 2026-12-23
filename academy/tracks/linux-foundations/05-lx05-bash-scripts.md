---
title: "LX5: Bash scripts that fail safely"
group: "Part 2: A running system"
summary: Write a backup script that checks its own archives, keeps the newest seven, never runs twice at once and cleans up after itself, and learn why careless scripts lose data.
labs: [linux-bash-scripting]
---
## What you'll build

`keep.sh` backs up a folder into a dated archive. It reads the archive back to check it, keeps the newest seven, refuses to run twice at once, and never leaves a half-written file behind. `test_keep.sh` proves each of those claims. In [LX6](/tracks/linux-foundations/lx06-services-and-timers) you'll have it run every night.

## What you'll learn

- Arguments, exit codes, `if`, `[[ ]]`, `case` and loops
- Why a script carries on after an error, and how to stop that
- Functions, arrays, and quoting that survives any file name
- `trap` and `mktemp`: cleaning up however the script ends
- Finding mistakes with `bash -x` and ShellCheck, and testing a script

## Step 1: arguments

A script is a file of commands. Save this in `~/scripts` as `greet.sh`:

```bash
#!/bin/bash
# greet.sh - say hello to everyone named on the command line
echo "script: $0"
echo "names:  $#"
for name in "$@"; do
    echo "hello, $name"
done
```

```text
$ cd ~/scripts
$ bash greet.sh Maya 'Tom B'
script: greet.sh
names:  2
hello, Maya
hello, Tom B
```

`$1`, `$2` and so on are the words after the script's name, `$#` is how many there are, and `"$@"` is all of them, each kept whole. The quotes matter: without them, `Tom B` would turn into two people.

To run it like any other command, give it permission to run. The first line, `#!/bin/bash`, tells Linux which program reads the file:

```text
$ chmod +x greet.sh
$ ./greet.sh Maya
script: ./greet.sh
names:  1
hello, Maya
```

Why `./`? The shell looks for commands only in the folders listed in `PATH`, and the current folder isn't one of them. That's on purpose: otherwise a file named `ls` in somebody's folder could take over. Put scripts you use a lot in `~/.local/bin`, which Ubuntu adds to your `PATH` at the next login.

## Step 2: exit codes

Every command ends with a number: 0 for success, anything else for failure. `$?` holds the last one:

```text
$ grep -q root /etc/passwd; echo $?
0
$ grep -q nobody-here /etc/passwd; echo $?
1
$ ls /nowhere; echo $?
ls: cannot access '/nowhere': No such file or directory
2
```

`&&` runs the next command only after success, `||` only after failure. `if` works the same way: it runs a command and looks at its exit code.

```text
$ if grep -q '^ubuntu:' /etc/passwd; then echo 'found'; else echo 'not found'; fi
found
```

## Step 3: tests

`[[ ... ]]` is a command that tests something, and `(( ... ))` does the same for numbers. This script uses both:

```bash
#!/bin/bash
# space.sh FOLDER [LIMIT] - warn when a folder is bigger than LIMIT megabytes (default 100)
folder=${1:-.}
limit=${2:-100}

if [[ ! -d $folder ]]; then
    echo "not a folder: $folder" >&2
    exit 2
fi

used=$(du -sm -- "$folder" | cut -f1)
if (( used > limit )); then
    echo "WARNING: $folder uses $used MB (limit $limit)"
    exit 1
else
    echo "ok: $folder uses $used MB (limit $limit)"
fi
```

```text
$ bash space.sh /usr/share/doc
ok: /usr/share/doc uses 20 MB (limit 100)
$ bash space.sh /usr 200; echo "status $?"
WARNING: /usr uses 534 MB (limit 200)
status 1
$ bash space.sh /nowhere
not a folder: /nowhere
```

`${2:-100}` means "the second argument, or 100 if there isn't one". `>&2` sends the message to standard error, where problems belong.

| Test | True if |
|---|---|
| `[[ -e $f ]]`, `[[ -f $f ]]`, `[[ -d $f ]]` | it exists, is a file, is a folder |
| `[[ -s $f ]]`, `[[ -x $f ]]` | it isn't empty, you may run it |
| `[[ -z $s ]]`, `[[ -n $s ]]` | the text is empty, isn't empty |
| `[[ $a == "$b" ]]`, `[[ $a != "$b" ]]` | the texts are the same, differ |
| `[[ $f == *.log ]]` | it fits the pattern (no quotes around the pattern) |
| `[[ $n =~ ^[0-9]+$ ]]` | it matches a regular expression |
| `(( n > 10 ))` | the numbers compare that way |

For one value with several possible answers, `case` is easier to read than a chain of `if`s. You'll see one in `keep.sh`.

## Step 4: loops

```text
$ for f in /etc/host*; do echo "$f: $(wc -l < "$f") lines"; done
/etc/host.conf: 3 lines
/etc/hostname: 1 lines
/etc/hosts: 2 lines
/etc/hosts.allow: 10 lines
/etc/hosts.deny: 17 lines
$ n=3; while (( n > 0 )); do echo "$n..."; n=$((n - 1)); done
3...
2...
1...
```

To go through a file or a command's output line by line, use `while read`:

```text
$ while IFS=: read -r user _ uid _; do
>     if (( uid >= 1000 && uid < 60000 )); then echo "$user is a person"; fi
> done < /etc/passwd
ubuntu is a person
```

`IFS=:` splits at colons, `-r` leaves backslashes alone, and `_` is a throwaway name for the fields you don't need.

> [!PITFALL]
> Don't loop over `$(ls)`. A name with a space becomes two items. Use a wildcard (`for f in *.log`), or `while read` for lines.

## Step 5: how scripts lose data

This one looks harmless:

```bash
#!/bin/bash
# careless.sh - move the report to the archive
cp report.txt archive/2026/
rm report.txt
echo "archived"
```

There's no `archive/2026` folder yet:

```text
$ echo 'a year of work' > report.txt
$ bash careless.sh
cp: cannot create regular file 'archive/2026/': No such file or directory
archived
$ ls report.txt
ls: cannot access 'report.txt': No such file or directory
```

The copy failed, the script **carried on**, deleted the only copy and announced success. Bash doesn't stop at errors unless you ask it to. Ask, with one line at the top of every script:

```bash
#!/bin/bash
# careful.sh - move the report to the archive
set -euo pipefail
cp report.txt archive/2026/
rm report.txt
echo "archived"
```

```text
$ echo 'a year of work' > report.txt
$ bash careful.sh; echo "status $?"
cp: cannot create regular file 'archive/2026/': No such file or directory
status 1
$ ls report.txt
report.txt
```

| Setting | Does |
|---|---|
| `-e` | stop when a command fails |
| `-u` | stop when a variable was never set, so a typo in `rm -rf "$fodler"/*` can't turn into `rm -rf /*` |
| `-o pipefail` | a pipeline fails if **any** part fails, not only the last |

`-e` isn't a guarantee. It's switched off inside `if` conditions and on the left of `&&` and `||`, and `local x=$(cmd)` hides a failure of `cmd`. For steps that matter, check for yourself: `cp a b || die "copy failed"`.

## Step 6: functions and arrays

A function is a named group of commands. It takes arguments just as a script does, and `local` keeps its variables to itself:

```text
$ warn() { local what=$1; echo "warning: $what" >&2; }
$ warn 'disk almost full'
warning: disk almost full
```

An array holds a list. `"${list[@]}"` is every item, each kept whole, `${#list[@]}` the number of items, and `"${list[@]:2}"` everything after the first two:

```text
$ files=('one.txt' 'my notes.txt' 'three.txt' 'four.txt')
$ echo "${#files[@]} files, the first is ${files[0]}"
4 files, the first is one.txt
$ printf '<%s>\n' "${files[@]:2}"
<three.txt>
<four.txt>
```

`keep.sh` uses that last form: sort the backups newest first, and everything after the first seven can go.

## Step 7: clean up, whatever happens

`mktemp` makes a temporary file (or with `-d`, a folder) with a name nobody else has. `trap '...' EXIT` runs a command when the script ends, whether it finished, failed or was interrupted:

```bash
#!/bin/bash
# tidy.sh - trap and mktemp: the temporary folder goes away however the script ends
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"; echo "cleaned up"' EXIT

echo "working in a temporary folder"
touch "$work/half-done"
false                       # something goes wrong here
echo "never printed"
```

```text
$ bash tidy.sh; echo "status $?"
working in a temporary folder
cleaned up
status 1
```

This leads to a pattern worth remembering for any file others rely on: **write to a temporary file, check it, then `mv` it into place**. Within one disk, `mv` is a single step. Anyone looking sees the old file or the complete new one, never half of it.

And if the script is started twice? `flock` takes a lock on a file, and `-n` gives up at once if someone else has it. The lock goes away by itself when the script ends, even after a crash:

```bash
exec 9> /tmp/myscript.lock      # open a file as number 9
flock -n 9 || { echo "already running" >&2; exit 1; }
```

## Step 8: let a tool find your mistakes

Here's a script with several problems:

```bash
#!/bin/bash
file=$1
if [ -f $file ]; then
  lines=`wc -l < $file`
  echo "$file has $lines lines"
fi
cd /srv/data
rm -f *.tmp
```

`bash -n FILE` checks the grammar only. **ShellCheck** (`sudo apt install shellcheck`) knows the classic traps:

```text
$ shellcheck messy.sh | head -n 40

In messy.sh line 3:
if [ -f $file ]; then
        ^---^ SC2086 (info): Double quote to prevent globbing and word splitting.

Did you mean:
if [ -f "$file" ]; then

In messy.sh line 4:
  lines=`wc -l < $file`
        ^-------------^ SC2006 (style): Use $(...) notation instead of legacy backticks `...`.
                 ^---^ SC2086 (info): Double quote to prevent globbing and word splitting.

Did you mean:
  lines=$(wc -l < "$file")

In messy.sh line 7:
cd /srv/data
^----------^ SC2164 (warning): Use 'cd ... || exit' or 'cd ... || return' in case cd fails.

Did you mean:
cd /srv/data || exit

In messy.sh line 8:
rm -f *.tmp
      ^-- SC2035 (info): Use ./*glob* or -- *glob* so names with dashes won't become options.

For more information:
  https://www.shellcheck.net/wiki/SC2164 -- Use 'cd ... || exit' or 'cd ... |...
  https://www.shellcheck.net/wiki/SC2035 -- Use ./*glob* or -- *glob* so name...
  https://www.shellcheck.net/wiki/SC2086 -- Double quote to prevent globbing ...
```

Take its advice seriously. The one about `cd` is the careless script again: if `/srv/data` doesn't exist, `rm` runs wherever you happen to be. Each code has a page that explains it, such as shellcheck.net/wiki/SC2164.

To see what a script does step by step, run it with `bash -x`. Every command is printed after its variables are filled in:

```text
$ bash -x space.sh /etc 5
+ folder=/etc
+ limit=5
+ [[ ! -d /etc ]]
++ du -sm -- /etc
++ cut -f1
du: cannot read directory '/etc/credstore.encrypted': Permission denied
du: cannot read directory '/etc/credstore': Permission denied
du: cannot read directory '/etc/ssl/private': Permission denied
+ used=3
+ ((  used > limit  ))
+ echo 'ok: /etc uses 3 MB (limit 5)'
ok: /etc uses 3 MB (limit 5)
```

## Practice

**1.** Write a loop that renames every `.txt` file in a folder to `.md`.

:::hint
`${name%.txt}` is the value of `name` with `.txt` cut off the end.
:::

:::solution
```text
$ for f in *.txt; do mv -v -- "$f" "${f%.txt}.md"; done
renamed 'a.txt' -> 'a.md'
renamed 'my plan.txt' -> 'my plan.md'
```

`--` protects against names that start with a dash, and the quotes against spaces.
:::

**2.** What does `backup && rm old.tar.gz || echo failed` do when `rm` fails? Is it the same as an `if`?

:::answer
It prints `failed`, although the backup worked: `||` reacts to *whatever* failed last. `A && B || C` isn't an if-else. Write `if backup; then rm old.tar.gz; else echo failed; fi` when the difference matters.
:::

**3.** Write a function `retry` that runs a command up to three times, one second apart, until it succeeds.

:::hint
`"$@"` inside a function is the command and its arguments. `return 0` leaves the function with success.
:::

:::solution
```text
$ retry() {
>     local try
>     for try in 1 2 3; do
>         if "$@"; then return 0; fi
>         echo "try $try failed" >&2
>         sleep 1
>     done
>     return 1
> }
$ retry test -d /etc && echo 'worked'
worked
$ retry test -d /nowhere || echo 'gave up'
try 1 failed
try 2 failed
try 3 failed
gave up
```
:::

## Project solution

> [!PROJECT]
> Write `keep.sh [-n COUNT] SOURCE DESTINATION`. It saves `SOURCE` as `NAME-20261223-021500.tar.gz` in `DESTINATION`, readable only by you. It must check that the archive opens, keep the newest `COUNT` (7 unless told otherwise), refuse to run twice at once or to back up a folder into itself, and leave nothing half-written when it fails. Then write tests that prove it.

:::hint
Plan it as a list first: read the arguments, check them, take the lock, make a temporary file, write, check, move into place, delete the old ones. Each line of the plan is one or two commands.
:::

:::hint A second hint, about testing a failure
To see what happens when `tar` fails, put a fake `tar` that only says `exit 2` in a folder, and put that folder first in `PATH` for one run.
:::

:::solution Project solution
`keep.sh`:

```bash
#!/bin/bash
# keep.sh - back up a folder into a dated archive, check it, and keep only the newest few
# Usage: keep.sh [-n COUNT] SOURCE DESTINATION
set -euo pipefail
umask 077                                  # backups may hold secrets: only the owner reads them

usage() { echo "usage: keep.sh [-n COUNT] SOURCE DESTINATION" >&2; exit 2; }
die()   { echo "keep.sh: $*" >&2; exit 1; }
log()   { printf '%s  %s\n' "$(date '+%F %T')" "$*"; }

count=7
while getopts 'n:' option; do
    case $option in
        n) count=$OPTARG ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))
[[ $# -eq 2 ]] || usage
[[ $count =~ ^[1-9][0-9]*$ ]] || die "-n needs a whole number, 1 or more"
[[ -d $1 ]] || die "no such folder: $1"

src=$(realpath -- "$1")
mkdir -p -- "$2"
dest=$(realpath -- "$2")
[[ $dest/ != "$src"/* ]] || die "the destination is inside the folder being backed up"
name=$(basename -- "$src")

exec 9> "$dest/.keep.lock"                 # one run at a time
flock -n 9 || die "another backup to $dest is running"

partial=$(mktemp "$dest/.partial-XXXXXX")
trap 'rm -f -- "$partial"' EXIT            # whatever happens, leave no half-written file

tar -czf "$partial" -C "$(dirname -- "$src")" -- "$name"
tar -tzf "$partial" > /dev/null            # can it be read back?
archive=$dest/$name-$(date '+%Y%m%d-%H%M%S').tar.gz
mv -- "$partial" "$archive"
log "saved $archive ($(du -h -- "$archive" | cut -f1))"

day='[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]' time='[0-9][0-9][0-9][0-9][0-9][0-9]'
mapfile -t archives < <(find "$dest" -maxdepth 1 -name "$name-$day-$time.tar.gz" | sort -r)
for old in "${archives[@]:count}"; do
    rm -- "$old"
    log "removed $old"
done
```

```text
$ mkdir -p ~/site && echo '<h1>Spark Garage</h1>' > ~/site/index.html
$ bash keep.sh ~/site ~/backups
2026-12-23 01:16:52  saved /home/ubuntu/backups/site-20261223-011652.tar.gz (4.0K)
$ ls -l ~/backups
total 4
-rw------- 1 ubuntu ubuntu 181 Dec 23 01:16 site-20261223-011652.tar.gz
```

`getopts` reads options: `n:` means `-n` takes a value, which arrives in `OPTARG`. `shift` then removes the options, so `$1` and `$2` are the two folders.

`test_keep.sh`:

```bash
#!/bin/bash
# test_keep.sh - try keep.sh on throwaway folders: bash test_keep.sh
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work" || exit 1
bad=0
ok() { if "${@:2}"; then echo "ok    $1"; else echo "FAIL  $1"; bad=1; fi; }
keep() { bash "$here/keep.sh" "$@" > out.txt 2> err.txt; }
says() { grep -q -- "$1" err.txt; }
archives() { find backups -name '*.tar.gz' | wc -l; }

mkdir -p 'my site/img'
echo '<h1>hi</h1>' > 'my site/index.html'
echo 'not really a picture' > 'my site/img/a b.png'

keep 'my site' backups
ok 'makes one archive, with a space in the name' test "$(archives)" -eq 1
mkdir restored && tar -xzf backups/*.tar.gz -C restored
ok 'the restored copy is identical' diff -r 'my site' 'restored/my site'
ok 'only the owner can read it' test "$(stat -c %a backups/*.tar.gz)" = 600

for day in 01 02 03 04; do touch "backups/my site-202001$day-120000.tar.gz"; done
keep -n 3 'my site' backups
ok 'keeps the newest three' test "$(archives)" -eq 3
ok 'and drops the oldest' test ! -e 'backups/my site-20200101-120000.tar.gz'

keep missing backups
ok 'a missing folder is an error' says 'no such folder: missing'
keep 'my site' 'my site/backups'
ok 'refuses to back up into itself' says 'inside the folder'
keep -n 0 'my site' backups
ok 'refuses to keep none' says 'whole number'

before=$(archives)
flock backups/.keep.lock sleep 2 &
sleep 0.5
keep 'my site' backups
ok 'refuses to run twice at once' says 'another backup'
wait

mkdir fakebin && printf '#!/bin/bash\necho "tar: disk full" >&2\nexit 2\n' > fakebin/tar && chmod +x fakebin/tar
PATH=$work/fakebin:$PATH keep 'my site' backups
ok 'a failing tar is an error, not a backup' test "$(archives)" -eq "$before"
ok 'and leaves nothing half-written' test -z "$(find backups -name '.partial-*')"

if [[ $bad -eq 0 ]]; then echo 'all tests passed'; else exit 1; fi
```

```text
$ bash test_keep.sh
ok    makes one archive, with a space in the name
ok    the restored copy is identical
ok    only the owner can read it
ok    keeps the newest three
ok    and drops the oldest
ok    a missing folder is an error
ok    refuses to back up into itself
ok    refuses to keep none
ok    refuses to run twice at once
ok    a failing tar is an error, not a backup
ok    and leaves nothing half-written
all tests passed
$ shellcheck keep.sh test_keep.sh && echo 'no complaints'
no complaints
```

The tests run in a throwaway folder and use a source folder with a **space** in its name on purpose. If your quoting is wrong, that's where it shows. The second test is the one that counts: a backup is only worth something if it can be restored.
:::

## Quick reference

| Job | Write |
|---|---|
| top of every script | `#!/bin/bash` then `set -euo pipefail` |
| arguments, all, how many | `$1`, `"$@"`, `$#` |
| default value, required value | `${1:-default}`, `${1:?message}` |
| cut an ending, a folder | `${f%.txt}`, `${f##*/}` |
| run after success, after failure | `a && b`, `a \|\| b` |
| go through lines | `while IFS= read -r line; do ...; done < file` |
| list from a command | `mapfile -t list < <(command)` |
| temporary file, always removed | `t=$(mktemp)`; `trap 'rm -f "$t"' EXIT` |
| one run at a time | `exec 9> lock; flock -n 9 \|\| exit 1` |
| check, trace | `shellcheck FILE`, `bash -x FILE` |

## Self-check

1. A script without `set -e` runs `cp`, which fails, then `rm`. What happens?

:::answer
`rm` runs anyway. Bash goes on after a failed command unless you use `set -e`, join the steps with `&&`, or check the result.
:::

2. Why write `"$@"` with quotes?

:::answer
With quotes, each argument stays one word, spaces included. Without them they're split again, so `'Tom B'` becomes `Tom` and `B`.
:::

3. Why does `keep.sh` write to `.partial-...` first?

:::answer
If it's interrupted, the half-written file never has the name of a real backup, and the `trap` deletes it. Only a complete archive that has been read back gets the real name.
:::

4. What does `-o pipefail` change?

:::answer
Normally a pipeline's exit code is that of its last command, so in `broken | sort` the failure is lost. With `pipefail` the pipeline fails if any part of it does.
:::

## Checkpoint

You can write a script that you'd dare to run on a machine you care about. The [scripting lab](/labs/linux-bash-scripting) drills the syntax. Next, [LX6](/tracks/linux-foundations/lx06-services-and-timers) makes programs run by themselves: at boot, after a crash, and every night at two.
