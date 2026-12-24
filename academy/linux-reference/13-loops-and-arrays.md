---
title: Loops and arrays
group: The shell
summary: for, while and until, reading a file line by line without losing anything, lists and maps, mapfile, and running jobs in parallel.
---
## for

```text
$ cd ~/demo && rm -f * && touch a.log 'b c.log'
$ for f in *.log; do echo "[$f]"; done
[a.log]
[b c.log]
$ for ((i = 10; i > 0; i -= 4)); do echo -n "$i "; done; echo
10 6 2
$ for d in /etc /nowhere; do [ -d "$d" ] || continue; echo "$d"; done
/etc
```

Never loop over `$(ls)`. It splits names at spaces. `for f in ./*` also protects you from names that start with a `-`.

## Read lines

```text
$ printf 'one two\n  three\\four\nlast' > list
$ while IFS= read -r line || [ -n "$line" ]; do echo "[$line]"; done < list
[one two]
[  three\four]
[last]
```

Each part has a job: `IFS=` keeps spaces at the ends, `-r` keeps backslashes, and `|| [ -n ... ]` takes the last line even if it has no new line. For fields, let `read` split:

```text
$ while IFS=: read -r user _ uid _; do ((uid < 2)) && echo "$user has $uid"; done < /etc/passwd
root has 0
daemon has 1
```

> [!PITFALL]
> A program inside the loop may read the rest of the file, and the loop ends early. `ssh` and `ffmpeg` do that. Give them `</dev/null`.

## Lists

```text
$ hosts=(web1 web2 'db 1')
$ hosts+=(db2)
$ echo "${#hosts[@]} hosts, first ${hosts[0]}, last ${hosts[-1]}"
4 hosts, first web1, last db2
$ printf '[%s]' "${hosts[@]}"; echo
[web1][web2][db 1][db2]
$ echo "${hosts[@]:1:2}"
web2 db 1
$ unset 'hosts[1]'; echo "${!hosts[@]}"
0 2 3
```

`"${a[@]}"` with quotes gives each element as one word. A list is the right way to build up a command, too:

```bash
options=(--archive --delete)
[ -z "${limit:-}" ] || options+=("--bwlimit=$limit")
rsync "${options[@]}" src/ dst/
```

## Maps

```text
$ declare -A port=([ssh]=22 [http]=80)
$ port[https]=443
$ for name in "${!port[@]}"; do echo "$name ${port[$name]}"; done | sort
http 80
https 443
ssh 22
$ [ -n "${port[ftp]:-}" ] || echo "no ftp"
no ftp
```

Without `declare -A`, Bash takes the names for numbers, and everything lands in place 0.

## A file into a list

```text
$ mapfile -t lines < list; echo "${#lines[@]} lines, the second is [${lines[1]}]"
3 lines, the second is [  three\four]
$ mapfile -d '' -t files < <(find . -name '*.log' -print0); printf '[%s]' "${files[@]}"; echo
[./b c.log][./a.log]
```

## At the same time

```text
$ time (for n in 1 2 3; do sleep 0.5 & done; wait)

real    0m0.664s
user    0m0.273s
sys     0m0.155s
$ printf '%s\n' 3 1 2 | xargs -P 3 -I{} sh -c 'sleep 0.{}; echo {} done'
1 done
2 done
3 done
```

`wait` waits for all, `wait -n` for the next one, and `wait "$pid"` gives you the status of one. See [find and xargs](/linux-reference/find-and-xargs) for `-P`.
