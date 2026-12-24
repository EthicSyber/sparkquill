---
title: Functions and errors
group: The shell
summary: Arguments and local variables, returning a value, set -euo pipefail and its holes, trap, cleaning up, good error messages, and finding mistakes with bash -x and ShellCheck.
---
## Functions

```text
$ greet() {
>   local name=${1:?a name, please} times=${2:-1} i
>   for ((i = 0; i < times; i++)); do echo "hello $name"; done
> }
$ greet ada 2
hello ada
hello ada
```

A function returns a **status** (0 to 255) with `return`, and **text** through its output: `x=$(greet ada)`. Variables are global unless you write `local`.

> [!PITFALL]
> `local x=$(false)` has the status of `local`, which is 0. Write `local x; x=$(false)`, and a failure counts.

## set -euo pipefail

| Option | Stops when |
|---|---|
| `-e` | a command fails |
| `-u` | a variable isn't set |
| `-o pipefail` | any part of a pipe fails, not only the last |

`-e` is switched off for everything that's called in `if`, `while`, `!`, or left of `&&` and `||`, **and for all functions in there**:

```text
$ cat > ~/demo/e.sh <<'END'
> set -e
> copy() { cp /nowhere /tmp/x; echo "copied"; }
> copy || echo "it failed"
> END
$ bash ~/demo/e.sh
cp: cannot stat '/nowhere': No such file or directory
copied
```

It says "copied". In a function that others may call in an `if`, check yourself: `cp a b || return`. Or let the work run in [a process of its own](/tracks/linux-full-scale/f1-1-what-it-looks-like).

It also doesn't stop at a failure in `$(...)` that's an argument: `echo "$(false)"` goes on.

## trap

```text
$ cat > ~/demo/t.sh <<'END'
> #!/bin/bash
> set -euo pipefail
> work=$(mktemp -d)
> trap 'rm -rf "$work"; echo "cleaned up"' EXIT
> trap 'echo "line $LINENO: \"$BASH_COMMAND\" failed" >&2' ERR
> touch "$work/a"
> ls /nowhere
> echo "not reached"
> END
$ bash ~/demo/t.sh; echo "status $?"
ls: cannot access '/nowhere': No such file or directory
line 7: "ls /nowhere" failed
cleaned up
status 2
```

`EXIT` runs at the end, also after an error or Ctrl+C. Nothing runs after `kill -9`. So a script must cope with what an earlier run has left behind.

## Messages

```bash
die() { echo "${0##*/}: $*" >&2; exit 1; }
[ $# = 1 ] || die "usage: ${0##*/} FILE"
[ -r "$1" ] || die "can't read $1"
```

Errors go to `>&2`, with the name of the program. By habit, 1 is a normal failure, 2 a wrong call, 126 "found, but not executable", 127 "not found", and 128 + n means "died of signal n".

## Find mistakes

```text
$ printf 'if [ $1 = x ]; then rm $2/*; fi\n' > ~/demo/s.sh
$ shellcheck -s bash ~/demo/s.sh | head -12

In /home/ubuntu/demo/s.sh line 1:
if [ $1 = x ]; then rm $2/*; fi
     ^-- SC2086 (info): Double quote to prevent globbing and word splitting.
                       ^-- SC2086 (info): Double quote to prevent globbing and word splitting.

Did you mean:
if [ "$1" = x ]; then rm "$2"/*; fi

For more information:
  https://www.shellcheck.net/wiki/SC2086 -- Double quote to prevent globbing ...
```

- `bash -n script` checks the syntax without running anything.
- `bash -x script` prints each command first. `PS4='+$LINENO: '` adds line numbers.
- **ShellCheck** finds most quoting mistakes. Let it run on every script.
