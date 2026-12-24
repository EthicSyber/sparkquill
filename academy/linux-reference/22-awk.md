---
title: awk
group: Text
summary: Fields, conditions, sums and groups with awk - from printing a column to joining two files - with the variables and functions you need.
---
A program for `awk` is a list of `condition { action }`. Each line is read, cut into fields, and every action whose condition is true runs.

```text
$ cd ~/demo && cat > access.log <<'END'
> 203.0.113.9 GET /login 401 120
> 192.0.2.7 GET /index 200 5120
> 203.0.113.9 POST /login 401 118
> 192.0.2.7 GET /logo.png 200 20480
> 198.51.100.4 GET /admin 404 90
> END
$ awk '{ print $1, $4 }' access.log | head -2
203.0.113.9 401
192.0.2.7 200
$ awk '$4 >= 400' access.log
203.0.113.9 GET /login 401 120
203.0.113.9 POST /login 401 118
198.51.100.4 GET /admin 404 90
$ awk '{ sum += $5 } END { print sum, sum / NR }' access.log
25928 5185.6
```

`$1` is the first field, `$0` the whole line, `$NF` the last field. A condition without an action prints the line.

## Groups

```text
$ awk '{ n[$1]++; bytes[$1] += $5 } END { for (ip in n) printf "%-14s %3d %8d\n", ip, n[ip], bytes[ip] }' access.log | sort -k 3,3nr
192.0.2.7        2    25600
203.0.113.9      2      238
198.51.100.4     1       90
$ awk '!seen[$1]++' access.log
203.0.113.9 GET /login 401 120
192.0.2.7 GET /index 200 5120
198.51.100.4 GET /admin 404 90
```

`for (key in array)` has no order, so sort afterwards. The second line keeps the first line for each address: `seen[$1]++` is 0 the first time.

## Two files

```text
$ printf '203.0.113.9 scanner\n192.0.2.7 office\n' > names
$ awk 'NR == FNR { name[$1] = $2; next } { print ($1 in name ? name[$1] : "?"), $3 }' names access.log
scanner /login
office /index
scanner /login
office /logo.png
? /admin
```

`NR` counts all lines, and `FNR` those of the current file. They're equal only in the first file.

> [!PITFALL]
> If the first file is empty, `NR == FNR` is true for the second one. Use `FILENAME == ARGV[1]` when that can happen.

## Variables

| Variable | Is |
|---|---|
| `FS`, or `-F ':'` | what separates fields. `' '` means any white space |
| `OFS` | what `print a, b` puts between them |
| `RS` | what separates records. `RS=""` reads paragraphs |
| `NR`, `FNR`, `NF` | number of the line, line in this file, number of fields |

`-v name="$value"` hands over a value from the shell. Never put `$value` into the program itself.

## Functions

`length(s)`, `substr(s, start, length)` (from 1), `index(s, t)`, `split(s, a, sep)`, `sub(re, new)`, `gsub(re, new)`, `match(s, re)`, `tolower(s)`, `sprintf(...)`, `int(x)`.

```text
$ awk -F '[ :]+' '/Failed/ { split($0, a, " from "); split(a[2], b, " "); print $3 ":" $4, b[1] }' auth.log
03:10 203.0.113.9
03:10 203.0.113.9
```

> [!NOTE]
> Ubuntu's `awk` is `mawk`, which is small and fast. `gawk` can do more, such as `strftime`, sorting arrays and `length` in letters and not in bytes. Say `gawk` if you need it.
