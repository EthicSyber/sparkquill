---
title: How a command line is read
group: Start here
summary: What Bash does with a line before a program sees it - splitting, expansion in a fixed order, redirects, and how it finds the program - and how to watch it happen.
---
Most surprises in the shell come from one fact: **the program never sees what you typed**. Bash works on the line first, and hands over the result as a list of words.

## The order

1. **Split** the line into words and operators (`|`, `>`, `;`, `&&`).
2. **Braces**: `a{1,2}` becomes `a1 a2`.
3. **Tilde**: `~` becomes your home folder.
4. **Variables, commands, arithmetic**: `$NAME`, `$(command)`, `$((1 + 2))`, from left to right.
5. **Split again**: the results of step 4 are cut at spaces, tabs and new lines, **unless they were in double quotes**.
6. **File names**: `*`, `?` and `[...]` become the names that fit.
7. **Remove the quotes**, set up the redirects, and start the program.

## Watch it

`set -x` prints each command after all of that. The brackets keep it to this one line:

```text
$ mkdir -p ~/demo && cd ~/demo && touch 'my file.txt' b.txt
$ name='my file.txt'
$ (set -x; ls $name)
++ ls --color=auto my file.txt
ls: cannot access 'my': No such file or directory
ls: cannot access 'file.txt': No such file or directory
$ (set -x; ls "$name")
++ ls --color=auto 'my file.txt'
'my file.txt'
$ (set -x; ls *.txt)
++ ls --color=auto b.txt 'my file.txt'
 b.txt  'my file.txt'
```

Without quotes, step 5 has made two words of one name. That's the most frequent mistake in shell scripts, and the reason for the rule: **put double quotes round every variable**.

`printf '[%s]\n'` shows the words that a program would get:

```text
$ printf '[%s]\n' a{1..3} "$name" *.txt '*.txt'
[a1]
[a2]
[a3]
[my file.txt]
[b.txt]
[my file.txt]
[*.txt]
```

## If no file fits

```text
$ ls *.pdf
ls: cannot access '*.pdf': No such file or directory
```

The pattern stayed as it was, and `ls` looked for a file called `*.pdf`. In scripts, `shopt -s nullglob` turns such a pattern into nothing, and `shopt -s failglob` makes it an error.

## Order matters

Braces come **before** variables. So a variable in a range doesn't work:

```text
$ n=3
$ echo {1..$n}
{1..3}
$ for ((i = 1; i <= n; i++)); do printf '%s ' "$i"; done; echo
1 2 3
```

## Which program?

Bash looks for the first word in this order: alias, keyword, function, built-in, and then a file in the folders of `PATH`. `type -a` shows all of them:

```text
$ type -a echo
echo is a shell builtin
echo is /usr/bin/echo
echo is /bin/echo
$ type cd if ls
cd is a shell builtin
if is a shell keyword
ls is aliased to `ls --color=auto'
```

`command NAME` skips functions and aliases. `\ls` skips only the alias.

> [!PITFALL]
> Don't put `.` into your `PATH`. Somebody could leave a program called `ls` in a shared folder, and you'd run it.

## Variables for one command

```text
$ LC_ALL=C sort <<< $'b\nA\na\nB'
A
B
a
b
$ TZ=Asia/Tokyo date -d '2026-12-24 12:00 UTC'
Thu Dec 24 21:00:00 JST 2026
```

`NAME=value command` sets it only for that command. `export NAME` passes it to every program you start from now on. Without `export`, only the shell itself knows it.
