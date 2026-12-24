---
title: find and xargs
group: Files
summary: Finding files by name, age, size, owner and rights, doing something with them safely, and running many jobs in parallel.
---
```text
$ cd ~/demo && rm -rf tree && mkdir -p tree/sub && cd tree && touch 'a b.log' c.log sub/d.txt && truncate -s 3M sub/big.iso && touch -d '40 days ago' c.log && chmod 666 sub/d.txt
$ find . -name '*.log'
./c.log
./a b.log
$ find . -type f -size +1M -printf '%s %p\n'
3145728 ./sub/big.iso
$ find . -name '*.log' -mtime +30
./c.log
$ find . -type f -perm -o=w
./sub/d.txt
```

## Conditions

| Condition | Fits |
|---|---|
| `-name '*.log'`, `-iname`, `-path '*/sub/*'` | name, name without case, the whole path |
| `-type f`, `d`, `l` | files, folders, links |
| `-mtime -1`, `+30`, `-mmin -10` | changed less than a day ago, more than 30, less than 10 minutes ago |
| `-newer FILE`, `-newermt '2026-12-01'` | newer than a file, or than a date |
| `-size +100M`, `-empty` | larger than, empty |
| `-user ada`, `-nouser` | owner, an owner that no longer exists |
| `-perm -4000`, `-perm /6000` | all of these bits, any of them |
| `-maxdepth 2`, `-xdev` | not deeper, not on other disks |
| `-not`, `-o`, `\( ... \)` | not, or, brackets |

`-mtime +30` means **more than 30 full days**, so at least 31.

Leave folders out with `-prune`: `find . -name node_modules -prune -o -name '*.js' -print`.

## Do something with them

```text
$ find . -name '*.log' -exec ls -l {} +
-rw-rw-r-- 1 ubuntu ubuntu 0 Dec 24 19:33 './a b.log'
-rw-rw-r-- 1 ubuntu ubuntu 0 Nov 14 19:33  ./c.log
$ find . -type f -print0 | xargs -0 sha256sum | cut -c 1-12,65-
bbd05cf6097a  ./sub/big.iso
e3b0c44298fc  ./sub/d.txt
e3b0c44298fc  ./c.log
e3b0c44298fc  ./a b.log
```

- `-exec cmd {} +` hands over many names at once, and `\;` starts the program once for each.
- `-print0 | xargs -0` is safe for every name.
- `-delete` deletes. It has to be the **last** word. `find . -delete -name x` deletes everything first.

> [!TIP]
> Run it with `-print` first, look at the list, and only then replace `-print` with `-delete`.

## xargs

```text
$ printf '%s\n' one two three | xargs -n 1 echo item:
item: one
item: two
item: three
$ printf '%s\n' one two three | xargs -I{} echo "<{}>"
<one>
<two>
<three>
$ seq 4 | xargs -P 4 -n 1 sh -c 'sleep 0.$((5 - $1)); echo "job $1"' _
job 4
job 3
job 2
job 1
```

`-P 4` runs four at the same time, `-n 1` gives each one item, and `-r` starts nothing if the list is empty. If one of them fails, `xargs` ends with 123.

> [!PITFALL]
> `-I{}` puts the name into the text as it is. In `sh -c "rm {}"`, a file called `x; reboot` would be a command. Hand the name over as an argument, as in the last example.
