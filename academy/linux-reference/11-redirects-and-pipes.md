---
title: Redirects and pipes
group: The shell
summary: Input, output and errors, the order of redirects, here-documents, process substitution, exit statuses in a pipe, tee, and why a variable set in a pipe is lost.
---
Each process starts with three open files: **0** is the input, **1** the output and **2** the errors.

| You write | What happens |
|---|---|
| `> f` | output into `f`, which is emptied first |
| `>> f` | output at the end of `f` |
| `2> f` | errors into `f` |
| `> f 2>&1` or `&> f` | both into `f` |
| `2>&1 \| cmd` or `\|& cmd` | both into the next program |
| `< f` | input from `f` |
| `<<< "text"` | input from this text |
| `> /dev/null` | thrown away |

## The order counts

Redirects are done from left to right, and `2>&1` means "where 1 goes **now**":

```text
$ cd ~/demo 2>/dev/null || mkdir ~/demo && cd ~/demo
$ ls /nowhere 2>&1 > out | sed 's/^/through the pipe: /'
through the pipe: ls: cannot access '/nowhere': No such file or directory
$ ls /nowhere > out 2>&1; cat out
ls: cannot access '/nowhere': No such file or directory
```

> [!PITFALL]
> `sort f > f` empties `f` before `sort` can read it. Use `sort -o f f`, or write a new file and `mv` it.

`set -o noclobber` makes `>` refuse to write over a file. `>|` does it anyway.

## Here-documents

```text
$ port=8080
$ cat <<END
> listen $port;
> END
listen 8080;
$ cat <<'END'
> listen $port;
> END
listen $port;
```

With quotes round the first `END`, nothing is expanded. `<<-` removes leading tabs (not spaces).

## Process substitution

`<(command)` is a file name from which you can read the output of a command. So you can compare two of them without temporary files:

```text
$ diff <(printf 'a\nb\n') <(printf 'a\nc\n')
2c2
< b
---
> c
```

`>(command)` works in the other direction: `cmd | tee >(gzip > all.gz) | grep ERROR`.

## The status of a pipe

A pipe has the status of its **last** command. The others can fail without anybody noticing:

```text
$ false | true; echo "$?"
0
$ false | true | false; echo "${PIPESTATUS[@]}"
1 0 1
$ (set -o pipefail; false | true; echo "$?")
1
```

With `pipefail`, `cmd | head -1` can fail too: `head` closes the pipe, and `cmd` dies of the signal `SIGPIPE` with the status 141.

## Variables in a pipe get lost

Each part of a pipe runs in a process of its own:

```text
$ n=0; printf 'a\nb\n' | while read -r _; do n=$((n + 1)); done; echo "$n"
0
$ n=0; while read -r _; do n=$((n + 1)); done < <(printf 'a\nb\n'); echo "$n"
2
```

## More open files

```text
$ exec 3> notes; echo one >&3; echo two >&3; exec 3>&-; cat notes
one
two
$ exec {log}>> notes; echo three >&"$log"; exec {log}>&-; tail -1 notes
three
```

`exec` without a command changes the redirects of the shell itself. `{log}` lets Bash choose the number. That's how a script [holds a lock](/tracks/linux-full-scale/f1-3-remember) with `flock`.

## Root and `>`

`sudo echo x > /etc/f` fails, because **your** shell opens the file, and not `sudo`. Use `echo x | sudo tee /etc/f > /dev/null`, and `tee -a` to add to it.
