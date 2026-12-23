---
title: "LX2: Text and pipes"
group: "Part 1: The shell"
summary: Turn a web server's log of almost 2,000 requests into a one-page report with grep, cut, sort, uniq, sed and awk, joined by pipes - and find the file that should never have been public.
labs: [linux-pipes-and-text]
---
## What you'll build

`report.sh`, a report on one day of a small web shop's traffic: how much there was, what failed, when the checkout broke, and what a stranger found by guessing addresses. It's about thirty lines long and uses nothing but standard commands.

## What you'll learn

- Standard input, output and errors, and sending them to files with `>`, `>>`, `2>` and `<`
- Pipes: joining small commands into bigger ones
- `grep` to pick lines, `cut` and `awk` to pick columns
- `sort` and `uniq -c`, the pair that counts anything
- `sed` and `tr` to change text on the way through
- The difference between `'single'` and `"double"` quotes

## Why text?

Linux keeps logs, configuration and most command output as plain lines of text. So a handful of small tools that read lines and write lines can answer questions about nearly everything on the machine. Each does one job, and you build the answer by connecting them.

## Step 1: make the log

Real logs hold real people's addresses, so this script writes one with addresses reserved for documentation. Make a folder `~/weblog` and save this in it as `make_weblog.py`:

```python
"""Write access.log: one day of a small web shop's traffic, with some trouble mixed in.

Every address is from the ranges reserved for documentation (RFC 5737), so none is real.
The output is the same on every run.  Usage: python3 make_weblog.py
"""
import random
from datetime import datetime, timedelta

rng = random.Random(2026)
DAY = datetime(2026, 12, 1)
PAGES = ["/", "/", "/", "/products", "/products", "/products/lamp", "/products/kettle", "/basket", "/about", "/contact"]
BROWSERS = ["Mozilla/5.0 (Windows NT 10.0; Win64; x64) Firefox/146.0", "Mozilla/5.0 (Macintosh; arm64) Safari/626.1",
            "Mozilla/5.0 (Linux; Android 16) Chrome/143.0"]
rows = []


def add(when, ip, request, status, size, agent):
    rows.append((when, f'{ip} - - [{when:%d/%b/%Y:%H:%M:%S} +0000] "{request}" {status} {size} "-" "{agent}"'))

# Visitors: mostly in the daytime, a few pages each.
for visitor in range(2, 202):
    ip, agent = f"192.0.2.{visitor}", rng.choice(BROWSERS)
    when = DAY + timedelta(hours=min(23, max(0, rng.gauss(14, 4))), minutes=rng.randint(0, 59))
    for _ in range(rng.randint(2, 14)):
        page = rng.choice(PAGES)
        add(when, ip, f"GET {page} HTTP/1.1", 200, rng.randint(1800, 9500), agent)
        if rng.random() < 0.03:
            add(when, ip, "GET /favicon.ico HTTP/1.1", 404, 153, agent)
        when += timedelta(seconds=rng.randint(3, 90))

# The checkout breaks for twenty minutes from 15:10.
when = DAY + timedelta(hours=15, minutes=10)
while when < DAY + timedelta(hours=15, minutes=30):
    add(when, f"192.0.2.{rng.randint(2, 201)}", "POST /checkout HTTP/1.1", 500, 612, rng.choice(BROWSERS))
    when += timedelta(seconds=rng.randint(20, 60))

# A scanner looks for things that shouldn't be public.
when = DAY + timedelta(hours=3, minutes=12)
for path in ["/.env", "/.git/config", "/wp-login.php", "/phpmyadmin/", "/admin", "/backup.zip", "/config.php.bak"] * 30:
    add(when, "203.0.113.45", f"GET {path} HTTP/1.1", 200 if path == "/backup.zip" else 404,
        48213377 if path == "/backup.zip" else 153, "scanner/2.1")
    when += timedelta(seconds=rng.randint(0, 2))

# A search engine's crawler reads the products page all day.
for hour in range(24):
    for minute in (7, 37):
        add(DAY + timedelta(hours=hour, minutes=minute), "198.51.100.20", "GET /products HTTP/1.1", 200, 5120, "FriendlyBot/1.0")

rows.sort(key=lambda r: r[0])
rows = [r for r in rows if r[0] < DAY + timedelta(days=1)]
with open("access.log", "w") as f:
    f.writelines(line + "\n" for _, line in rows)
print(f"wrote access.log: {len(rows)} requests")
```

```text
$ cd ~/weblog
$ python3 make_weblog.py
wrote access.log: 1947 requests
$ ls -lh access.log
-rw-rw-r-- 1 ubuntu ubuntu 242K Dec 23 01:02 access.log
```

## Step 2: read one line properly

```text
$ head -n 1 access.log
198.51.100.20 - - [01/Dec/2026:00:07:00 +0000] "GET /products HTTP/1.1" 200 5120 "-" "FriendlyBot/1.0"
```

This is the "combined" format that nginx and Apache both write. Split at the spaces, the fields you'll use are:

| Field | Example | Meaning |
|---|---|---|
| 1 | `198.51.100.20` | the visitor's address |
| 4 | `[01/Dec/2026:00:07:00` | date and time |
| 6 | `"GET` | the method |
| 7 | `/products` | the page asked for |
| 9 | `200` | status code: 200 fine, 404 not found, 500 server error |
| 10 | `5120` | bytes sent |

Always do this first. Every command below depends on knowing which column holds what.

## Step 3: pick lines with grep

`grep` prints the lines that contain a pattern. `-c` counts them instead:

```text
$ grep -c 'checkout' access.log
31
$ grep 'checkout' access.log | head -n 2
192.0.2.102 - - [01/Dec/2026:15:10:00 +0000] "POST /checkout HTTP/1.1" 500 612 "-" "Mozilla/5.0 (Macintosh; arm64) Safari/626.1"
192.0.2.135 - - [01/Dec/2026:15:10:50 +0000] "POST /checkout HTTP/1.1" 500 612 "-" "Mozilla/5.0 (Linux; Android 16) Chrome/143.0"
$ grep -c ' 404 ' access.log
231
```

The spaces around `404` matter: without them, a request that sent 4,041 bytes would match too.

| Option | Does |
|---|---|
| `-i` | ignore upper and lower case |
| `-v` | print the lines that **don't** match |
| `-c` | count matching lines |
| `-n` | show line numbers |
| `-r` | search every file in a folder |
| `-E` | extended patterns: `\|` for "or", `+` for "one or more" |
| `-o` | print only the part that matched |
| `-A 3`, `-B 3` | also show 3 lines after, before |

`grep` patterns are **regular expressions**, a small language for describing text. Five pieces cover most searches: `^` is the start of a line, `$` the end, `.` any one character, `*` "any number of the thing before", and `[0-9]` one character from a set. To match a real dot, write `\.`:

```text
$ grep -c '^203\.0\.113\.45 ' access.log
210
$ grep -cE '" (404|500) ' access.log
262
```

> [!TIP]
> `grep -F` turns regular expressions off and searches for the exact text. Use it when the text is full of dots, brackets or stars.

## Step 4: pipes

The `|` takes what one command prints and feeds it to the next. You read the line from left to right, like a sentence: *lines with 404, without the favicon, counted.*

```text
$ grep ' 404 ' access.log | grep -v favicon | wc -l
180
```

Nothing is saved along the way, and all the commands run at the same time, so this works just as well on a file far bigger than your memory.

Every command has three streams:

| Stream | Number | Normally |
|---|---|---|
| standard input | 0 | the keyboard |
| standard output | 1 | the screen |
| standard error | 2 | the screen too |

A pipe connects output to input. Errors stay out of it, so a warning can't sneak into your data. You can point any of the three at a file:

```text
$ grep ' 500 ' access.log > errors.txt
$ wc -l < errors.txt
31
$ echo 'checked by me' >> errors.txt
$ tail -n 1 errors.txt
checked by me
$ ls access.log nothing.log 2> problems.txt
access.log
$ cat problems.txt
ls: cannot access 'nothing.log': No such file or directory
```

- `>` writes a file, **replacing** what was there. `>>` adds to the end.
- `2>` catches errors. `2> /dev/null` throws them away.
- `> all.txt 2>&1` sends both to one file. Keep that order: it means "output to the file, then errors to wherever output goes".
- `tee FILE` writes a file *and* passes the text on, for saving a copy mid-pipe.

> [!PITFALL]
> Never write to the file you're reading. `sort log.txt > log.txt` empties the file, because the shell clears it before `sort` starts. Write to a new name, then `mv` it.

## Step 5: count anything

`cut` picks columns: `-d` is the delimiter (what separates them) and `-f` the field number. `sort` puts equal lines next to each other, and `uniq -c` squeezes each run into one line with a count. A second `sort` ranks them: `-n` by number, `-r` reversed.

```text
$ cut -d' ' -f1 access.log | sort | uniq -c | sort -rn | head -n 3
    210 203.0.113.45
     48 198.51.100.20
     17 192.0.2.12
```

Learn that line by heart. **Pick a column, sort, count, sort by count, take the top.** It answers "which addresses, which pages, which errors, which users" on any log there is.

`203.0.113.45` made 210 requests, over ten times more than any person did. Keep it in mind.

> [!PITFALL]
> `uniq` only compares **neighbouring** lines. Forget the first `sort` and the same value shows up again and again with small counts.

`sort` without `-n` compares character by character, so `10` comes before `9`. For ties, name the keys, so the order is the same every time: `sort -k1,1nr -k2` means "column 1 as a number, reversed, then column 2".

## Step 6: awk, for columns and sums

`cut` needs exactly one separator between fields. `awk` splits on any run of spaces and can calculate as well. A program is `condition { action }`, run on every line; `$9` is the ninth field and `$0` the whole line:

```text
$ awk '$9 == 500 { print $4, $7 }' access.log | head -n 3
[01/Dec/2026:15:10:00 /checkout
[01/Dec/2026:15:10:50 /checkout
[01/Dec/2026:15:11:28 /checkout
$ awk '{ print $9 }' access.log | sort | uniq -c
   1685 200
    231 404
     31 500
$ awk '{ sum += $10 } END { printf "%.1f MB\n", sum / 1000000 }' access.log
1455.6 MB
```

`END` runs once, after the last line. That third answer should stop you: almost 1.5 GB, from a shop with small pages? Ask for the big ones:

```text
$ awk '$10 > 1000000 { print $1, $7, $10 }' access.log | sort | uniq -c
     30 203.0.113.45 /backup.zip 48213377
```

There it is. The noisy address asked for `/backup.zip` thirty times, and the server **handed it over** each time, all 48 MB. Somebody left a backup in the website's folder, and it has been downloaded. The next section shows how they came to ask for it.

## Step 7: what was the scanner looking for?

```text
$ awk '$1 == "203.0.113.45" { print $9, $7 }' access.log | sort | uniq -c
     30 200 /backup.zip
     30 404 /.env
     30 404 /.git/config
     30 404 /admin
     30 404 /config.php.bak
     30 404 /phpmyadmin/
     30 404 /wp-login.php
$ awk '$1 == "203.0.113.45" { print $4 }' access.log | sed -n '1p;$p'
[01/Dec/2026:03:12:00
[01/Dec/2026:03:15:16
```

These are guesses: names of files that are often left lying around. This happens to every server on the internet, all the time. The 404s are harmless. The 200 is an incident: delete the file, find out what was in it, and change every password and key it held.

`sed` edits text as it streams past. `-n '1p;$p'` printed only the first and last line, which gives you when the scan started and ended. Its most common use is replacing: `s/old/new/`, with `g` at the end for every match on a line:

```text
$ echo 'GET /old/page and /old/image' | sed 's/old/new/g'
GET /new/page and /new/image
$ awk '{ print $4 }' access.log | head -n 1 | sed 's/^\[//'
01/Dec/2026:00:07:00
$ echo 'Error: DISK FULL' | tr 'A-Z' 'a-z'
error: disk full
```

`sed` prints the changed text and leaves the file alone. `sed -i.bak 's/old/new/' file` changes the file and keeps the original as `file.bak`. `tr` swaps single characters.

## Step 8: when did the checkout break?

In field 4 the time sits at a fixed place, so `substr` can cut out the hour and the first digit of the minutes. Adding a `0` gives ten-minute steps:

```text
$ awk '$9 >= 500 { print substr($4, 14, 4) "0" }' access.log | sort | uniq -c
     16 15:10
     15 15:20
```

All 31 errors fall between 15:10 and 15:30, and none before or after. That's a very useful sentence to give to whoever changed something at 15:10.

## Step 9: quotes and variables

A name with a value is a **variable**. You set it without spaces around `=`, and read it with `$`:

```text
$ log=access.log
$ echo "Reading $log"
Reading access.log
$ echo 'Reading $log'
Reading $log
$ echo "It has $(wc -l < $log) lines"
It has 1947 lines
```

- **Double quotes** keep the text together and still fill in `$variables` and `$(commands)`.
- **Single quotes** keep everything exactly as typed. That's why `awk` programs go in single quotes: `$9` belongs to `awk`, not to the shell.
- `$(...)` runs a command and puts its output there.

Put your variables in double quotes, as in `"$log"`. Without them, a file name with a space falls apart into two words.

## Practice

**1.** How many different pages were asked for, leaving out the scanner?

:::hint
`grep -v` drops the scanner's lines. `sort -u` keeps one of each.
:::

:::solution
```text
$ grep -v '^203\.0\.113\.45 ' access.log | cut -d' ' -f7 | sort -u | wc -l
9
```
:::

**2.** Which hour had the most requests?

:::hint
The hour is characters 14 and 15 of field 4.
:::

:::solution
```text
$ awk '{ print substr($4, 14, 2) }' access.log | sort | uniq -c | sort -rn | head -n 1
    236 13
```

13:00, with the scanner's hour, 03:00, close behind. A quiet hour that suddenly isn't quiet is worth a look.
:::

**3.** Who are the crawlers? List every program name (the last quoted part) that doesn't start with `Mozilla`, with counts.

:::hint
`awk -F'"'` splits on double quotes instead of spaces. The program is field 6.
:::

:::solution
```text
$ awk -F'"' '$6 !~ /^Mozilla/ { print $6 }' access.log | sort | uniq -c
     48 FriendlyBot/1.0
    210 scanner/2.1
```

`!~` means "doesn't match this pattern". A client can call itself anything it likes, so this finds the honest ones only.
:::

**4.** Save the scanner's lines to `evidence.txt` and count them, in one line.

:::solution
```text
$ grep '^203\.0\.113\.45 ' access.log | tee evidence.txt | wc -l
210
```
:::

## Project solution

> [!PROJECT]
> Put it together in `report.sh`, a file with commands in it that you run with `bash report.sh access.log`. It prints: the totals (requests, different visitors, megabytes sent), the count per status code, the five busiest addresses, missing pages asked for 10 times or more, server errors per ten minutes, and successful downloads over 1 MB.

Inside a script, `$1` is the first word after its name, here `access.log`. Lines starting with `#` are comments. The first line, `#!/bin/bash`, says which program should run the file.

:::hint
Build each section on the command line first. When the output is right, paste the command into the file and replace `access.log` with `"$log"`.
:::

:::hint A second hint, about filtering counts
After `uniq -c`, the count is field 1 for the next command. `awk '$1 >= 10'` with no action prints every line where that's true.
:::

:::solution Project solution
`report.sh`:

```bash
#!/bin/bash
# report.sh - one-page summary of a web server's access log
# Usage: bash report.sh access.log
log=$1

echo "== Traffic"
echo "requests:  $(wc -l < "$log")"
echo "visitors:  $(cut -d' ' -f1 "$log" | sort -u | wc -l)"
awk '{ sum += $10 } END { printf "sent:      %.1f MB\n", sum / 1000000 }' "$log"

echo
echo "== Status codes"
awk '{ print $9 }' "$log" | sort | uniq -c

echo
echo "== Five busiest addresses"
cut -d' ' -f1 "$log" | sort | uniq -c | sort -k1,1nr -k2 | head -n 5

echo
echo "== Missing pages asked for 10 times or more"
awk '$9 == 404 { print $7 }' "$log" | sort | uniq -c | sort -k1,1nr -k2 | awk '$1 >= 10'

echo
echo "== Server errors per ten minutes"
awk '$9 >= 500 { print substr($4, 14, 4) "0" }' "$log" | sort | uniq -c

echo
echo "== Downloads over 1 MB"
awk '$9 == 200 && $10 > 1000000 { print $1, $7, $10 }' "$log" | sort | uniq -c
```

```text
$ bash report.sh access.log | tee expected.txt
== Traffic
requests:  1947
visitors:  202
sent:      1455.6 MB

== Status codes
   1685 200
    231 404
     31 500

== Five busiest addresses
    210 203.0.113.45
     48 198.51.100.20
     17 192.0.2.12
     16 192.0.2.144
     16 192.0.2.181

== Missing pages asked for 10 times or more
     51 /favicon.ico
     30 /.env
     30 /.git/config
     30 /admin
     30 /config.php.bak
     30 /phpmyadmin/
     30 /wp-login.php

== Server errors per ten minutes
     16 15:10
     15 15:20

== Downloads over 1 MB
     30 203.0.113.45 /backup.zip 48213377
```

Now make sure it stays right. `check.sh` rebuilds the log, runs the report and compares it with the saved `expected.txt`:

```bash
#!/bin/bash
# check.sh - rebuild the log, run the report and compare it with expected.txt: bash check.sh
[ -f expected.txt ] || { echo "no expected.txt here"; exit 2; }
python3 make_weblog.py > /dev/null
if diff -u expected.txt <(bash report.sh access.log); then
    echo "the report is right"
else
    echo "the report is different (- expected, + yours)"
    exit 1
fi
```

```text
$ bash check.sh
the report is right
```

`<(command)` lets `diff` read a command's output as if it were a file.
:::

## Quick reference

| Job | Command |
|---|---|
| lines that match, that don't, how many | `grep PATTERN`, `grep -v`, `grep -c` |
| search a whole folder | `grep -rn PATTERN FOLDER` |
| one column | `cut -d' ' -f1`, `awk '{ print $1 }'` |
| count and rank | `sort \| uniq -c \| sort -rn \| head` |
| add up a column | `awk '{ s += $1 } END { print s }'` |
| replace text | `sed 's/old/new/g'` |
| write a file, add to a file | `> file`, `>> file` |
| errors to a file, or away | `2> file`, `2> /dev/null` |
| save a copy mid-pipe | `tee file` |

## Self-check

1. Why does `uniq -c` need `sort` before it?

:::answer
`uniq` only merges lines that are next to each other. Sorting puts equal lines side by side, so each value gets one line with its full count.
:::

2. What's the difference between `>` and `>>`?

:::answer
`>` empties the file first and then writes, so whatever was there is gone. `>>` keeps the contents and adds to the end.
:::

3. Why are `awk` programs written in single quotes?

:::answer
In double quotes the shell would replace `$9` with the value of its own variable, which is usually empty, before `awk` ever sees it. Single quotes pass the text through untouched.
:::

4. A pipeline prints an error on screen, but the count at the end looks fine. Why isn't the error counted?

:::answer
A pipe carries only standard output. Errors go to standard error, a separate stream that still points at the screen. Add `2>&1` before the `|` to send both.
:::

## Checkpoint

You can take a log you've never seen, work out its columns, and get counts, sums and timelines out of it. The [pipes and text lab](/labs/linux-pipes-and-text) is good practice, and the [data dashboard](/data-dashboard#web-shop) shows a similar incident as charts. Next, [LX3](/tracks/linux-foundations/lx03-users-and-permissions) is about who may read, change and run each file.
