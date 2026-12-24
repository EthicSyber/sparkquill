---
title: grep and regular expressions
group: Text
summary: Finding lines, the options worth knowing, basic, extended and Perl expressions, groups and look-around, and speed on large files.
---
```text
$ mkdir -p ~/demo && cd ~/demo && cat > auth.log <<'END'
> Dec 24 03:10:01 web1 sshd[812]: Failed password for root from 203.0.113.9 port 51122 ssh2
> Dec 24 03:10:04 web1 sshd[812]: Failed password for invalid user admin from 203.0.113.9 port 51130 ssh2
> Dec 24 03:11:40 web1 sshd[840]: Accepted publickey for ada from 192.0.2.7 port 40022 ssh2
> Dec 24 03:12:00 web1 CRON[851]: session opened for user root
> END
$ grep -c Failed auth.log
2
$ grep -v sshd auth.log
Dec 24 03:12:00 web1 CRON[851]: session opened for user root
$ grep -oE '[0-9]+(\.[0-9]+){3}' auth.log | sort | uniq -c
      1 192.0.2.7
      2 203.0.113.9
```

## Options

| Option | What it does |
|---|---|
| `-i`, `-w`, `-x` | ignore upper and lower case, whole words, whole lines |
| `-v`, `-c`, `-l`, `-L` | lines that don't fit, count, names of files with a hit, or without one |
| `-n`, `-H`, `-h` | line numbers, with the file name, without it |
| `-o` | only the part that fits |
| `-A 3 -B 3 -C 3` | lines after, before, around |
| `-r`, `--include='*.conf'` | through folders, only these files |
| `-F` | plain text, no expression |
| `-E`, `-P` | extended, Perl |
| `-q` | no output, only the status |
| `-m 1` | stop after the first hit |
| `-z` | records end with a zero byte |

The status is 0 for a hit, 1 for none, and 2 for an error. In a script with `set -e`, "none" ends the script. Write `grep x f || true` if that's fine.

## Expressions (`-E`)

| Write | Fits |
|---|---|
| `.` | any character |
| `[abc]`, `[^abc]`, `[a-z]` | one of these, none of these, a range |
| `[[:digit:]]`, `[[:space:]]`, `[[:alpha:]]` | digits, white space, letters |
| `^`, `$`, `\b` | start and end of the line, edge of a word |
| `*`, `+`, `?`, `{2,4}` | any number, at least one, none or one, two to four |
| `(a\|b)` | one or the other |
| `\1` | the same text as in the first group |

In the old form without `-E`, `+`, `?`, `{`, `(` and `|` are normal characters, and get their meaning from a backslash.

## Perl expressions (`-P`)

```text
$ grep -oP 'for (invalid user )?\K\w+(?= from)' auth.log
root
admin
ada
$ grep -oP 'sshd\[\K\d+' auth.log | sort -u
812
840
```

`\K` forgets everything before it. `(?=...)` has to follow, but isn't part of the hit. `.*?` takes as little as possible.

> [!PITFALL]
> Escape the dots in an address, or use `-F`: `grep 10.0.0.1` also finds `10.0.0.12` and `10a0b0c1`. `grep -wF 10.0.0.1` finds only the address.

## Speed

`LC_ALL=C grep` compares bytes and is often faster on large logs. `-F` is faster than an expression. `zgrep` looks into `.gz` files. For large source trees, `rg` (ripgrep) skips what's in `.gitignore`, and uses all processors.
