---
title: Quoting and expansion
group: The shell
summary: Single quotes, double quotes and backslashes; default values, cutting and replacing inside a variable; command substitution, arithmetic, and how to print a value safely.
---
## Three ways to quote

| You write | What still works inside |
|---|---|
| `'...'` | nothing. Every character stands for itself |
| `"..."` | `$name`, `$(...)`, `` `...` `` and `\` |
| `$'...'` | `\n`, `\t`, `\'`, `\x41` |
| `\x` | takes the meaning from one character |

```text
$ user=ada
$ echo '$user has $5' "$user has \$5" $'one\ttwo'
$user has $5 ada has $5 one     two
```

A single quote can't stand in single quotes. End them, add `\'`, and start again: `'it'\''s'`. Or use `$'it\'s'`.

## `"$@"` and `"$*"`

```text
$ show() { printf '[%s]' "$@"; echo; }
$ args() { show "$@"; show "$*"; show $@; }
$ args 'two words' three
[two words][three]
[two words three]
[two][words][three]
```

`"$@"` hands on every word exactly as it came. Use it always, unless you want one single text.

## Values that may be missing

| You write | If the variable is empty or not set |
|---|---|
| `${x:-word}` | uses `word` |
| `${x:=word}` | uses `word`, and stores it |
| `${x:?message}` | stops with the message |
| `${x:+word}` | the other way round: `word` only if `x` has a value |

Without the colon, only "not set" counts, and an empty value is fine.

```text
$ unset port; echo "port ${port:-8080}"
port 8080
$ (: "${TARGET:?say where to}"; echo never)
bash: TARGET: say where to
```

> [!PITFALL]
> `rm -rf "$dir/"*` with an empty `dir` deletes from `/`. Write `"${dir:?}/"*`, and the shell refuses.

## Cut and replace

```text
$ path=/var/log/nginx/access.log.1
$ echo "${path##*/}"
access.log.1
$ echo "${path%/*}"
/var/log/nginx
$ echo "${path#*.}"
log.1
$ echo "${path%%.*}"
/var/log/nginx/access
$ echo "${path//log/LOG}"
/var/LOG/nginx/access.LOG.1
$ echo "${#path} ${path:5:3} ${path: -1}"
27 log 1
$ name=ada; echo "${name^} ${name^^}"
Ada ADA
```

`#` cuts from the start and `%` from the end. Doubled, they cut as much as possible. On a keyboard, `#` is left of `$`, and `%` is right of it.

## Commands and arithmetic

```text
$ today=$(date -u -d '2026-12-24' +%A); echo "$today"
Thursday
$ echo $((7 / 2)) $((7 % 2)) $((2 ** 10)) $((0x1f)) $((10#08))
3 1 1024 31 8
```

`$(...)` removes all new lines at the end. Arithmetic has only whole numbers, and a leading zero means octal: `$((08))` is an error, and `10#08` isn't.

## Printing

`echo "$x"` goes wrong if `x` is `-n`. `printf '%s\n' "$x"` always works. `%q` quotes a value so that the shell could read it again:

```text
$ printf '%q\n' 'a b; rm -rf ~'
a\ b\;\ rm\ -rf\ ~
$ printf '%-8s|%5d|%.2f\n' disk 42 3.14159
disk    |   42|3.14
```
