---
title: sort, cut, join and friends
group: Text
summary: The small text tools - sort by keys, uniq, cut, paste, tr, comm, join, head, tail, wc, column, jq - and which one to take.
---
| Tool | For |
|---|---|
| `sort` | putting lines in order |
| `uniq` | neighbours that are the same: `-c` count, `-d` only repeated ones |
| `cut` | columns with one fixed separator |
| `tr` | replacing or deleting single characters |
| `paste` | files side by side, or lines into one: `paste -sd,` |
| `comm` | two sorted lists: only in the first, only in the second, in both |
| `join` | two sorted files with a common field |
| `column -t` | a readable table |
| `jq` | JSON |

## sort

```text
$ cd ~/demo && printf 'web10 5G\nweb2 900M\nweb1 12K\n' > sizes
$ sort sizes | cut -d ' ' -f 1 | paste -sd ' '
web1 web10 web2
$ sort -V sizes | cut -d ' ' -f 1 | paste -sd ' '
web1 web2 web10
$ sort -k 2,2h sizes
web1 12K
web2 900M
web10 5G
$ sort -t : -k 3,3n /etc/passwd | tail -2 | cut -d : -f 1,3
ubuntu:1000
nobody:65534
```

`-n` numbers, `-h` sizes such as `5G`, `-V` versions, `-r` backwards, `-u` each once, `-s` leaves equal lines in their order. `-k 2,2` means from field 2 **to** field 2. `-k 2` alone goes on to the end of the line.

> [!PITFALL]
> The order depends on the language of the machine. `comm` and `join` need files sorted the same way. Put `export LC_ALL=C` at the top of a script.

## Lists as sets

```text
$ printf 'ada\nbo\ncy\n' > a; printf 'bo\ncy\ndee\n' > b
$ comm -23 a b
ada
$ comm -13 a b
dee
$ comm -12 a b | paste -sd,
bo,cy
```

`-23` hides columns 2 and 3, so you see what's **only in the first** list.

## tr

```text
$ echo "Hello World" | tr '[:upper:]' '[:lower:]' | tr -s ' ' '_'
hello_world
$ echo "a1b2" | tr -cd '0-9'; echo
12
```

`-d` deletes, `-s` squeezes repeated characters into one, and `-c` means all others.

## jq

```text
$ echo '[{"name":"web1","up":true,"load":0.3},{"name":"db1","up":false,"load":null}]' > hosts.json
$ jq -r '.[] | select(.up) | .name' hosts.json
web1
$ jq -r '.[] | [.name, .load // "none"] | @tsv' hosts.json
web1    0.3
db1     none
$ jq -n --arg n "a \"b\"" '{name: $n}' -c
{"name":"a \"b\""}
```

`-r` prints text without quotes. `--arg` is the safe way to put a value from the shell into JSON.
