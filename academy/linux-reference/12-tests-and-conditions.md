---
title: Tests and conditions
group: The shell
summary: if, && and ||, [ ], [[ ]] and (( )), the tests for files, text and numbers, patterns, regular expressions, and case.
---
`if` runs a command and looks at its exit status. 0 means yes. `[` is only a command with a strange name.

```text
$ cd ~
$ if grep -q root /etc/passwd; then echo "there's a root"; fi
there's a root
$ [ -d /etc ] && echo folder || echo "no folder"
folder
```

> [!PITFALL]
> `a && b || c` isn't an `if`. If `b` fails, `c` runs as well.

## `[[ ]]`, `[ ]` or `(( ))`?

- **`[[ ... ]]`** in Bash: variables need no quotes on the left, and there are patterns, `=~`, `&&` and `||`.
- **`[ ... ]`** in `sh`: quote everything, and join tests with `&&` outside of the brackets.
- **`(( ... ))`** for numbers: `<`, `>=`, `+` and no `$` needed.

| Files | Is it true that... |
|---|---|
| `-e f`, `-f f`, `-d f` | it exists, it's a file, it's a folder |
| `-L f` | it's a symbolic link |
| `-s f` | it isn't empty |
| `-r f`, `-w f`, `-x f` | I may read, write, run it |
| `a -nt b` | `a` is newer than `b` |

| Text and numbers | Is it true that... |
|---|---|
| `-z "$x"`, `-n "$x"` | it's empty, it isn't |
| `"$a" = "$b"`, `!=` | the same text, or not |
| `[[ $a < $b ]]` | `a` comes first in the order of text |
| `-eq -ne -lt -le -gt -ge` | numbers: equal, not equal, less ... |

`<` in `[[ ]]` compares **text**:

```text
$ [[ 10 < 9 ]] && echo "10 comes before 9"
10 comes before 9
$ ((10 < 9)) || echo "10 is not less than 9"
10 is not less than 9
```

## Patterns and regular expressions

```text
$ f=report-2026-12.csv
$ [[ $f == *.csv ]] && echo "a CSV file"
a CSV file
$ [[ $f =~ ^report-([0-9]{4})-([0-9]{2}) ]] && echo "year ${BASH_REMATCH[1]}, month ${BASH_REMATCH[2]}"
year 2026, month 12
```

The pattern on the right stands **without quotes**. With them, `*` is just a star. Put long expressions into a variable first: `re='^[a-z ]+$'; [[ $x =~ $re ]]`.

## case

```text
$ kind() {
>   case $1 in
>     *.tar.gz | *.tgz) echo archive ;;
>     *.[jJ][pP][gG]) echo picture ;;
>     '') echo nothing ;;
>     *) echo "something else" ;;
>   esac
> }
$ kind a.tgz; kind b.JPG; kind ''; kind c
archive
picture
nothing
something else
```

The first pattern that fits wins.

## A number, or not?

`((x > 0))` runs its text as arithmetic, and with a value from outside that can even run commands. Check first:

```text
$ x='12; ls'
$ [[ $x =~ ^[0-9]+$ ]] || echo "that's not a number"
that's not a number
```
