---
title: "LX9: Logs"
group: "Part 3: Networks, logs and defence"
summary: Search the journal and the classic log files, keep them from filling the disk, send copies to another machine, and work out from two logs how somebody broke into a server.
labs: [linux-log-hunt]
---
## What you'll build

`sshreport.sh`. It reads the login log of a server and answers three questions: who guesses passwords, did anybody get in, and what did they do then? You'll use it on the logs of a server that was broken into.

## What you'll learn

- Where Linux keeps its logs, and who writes them
- `journalctl`: by service, time, priority and text
- Rotation, so that logs don't fill the disk
- What SSH and `sudo` write down
- Building one timeline out of several logs
- Why logs belong on a second machine

## Step 1: two places

Ubuntu keeps most logs twice:

- The **journal** is a database, written by `systemd-journald`. It holds what services print, what the kernel says and what programs send to the system log. You read it with `journalctl`.
- **`/var/log`** holds plain text files. `rsyslog` takes messages from the system and sorts them into files. Some programs, such as nginx, write their own.

```text
$ ls /var/log
README            audit          btmp      fail2ban.log  nginx    unattended-upgrades
alternatives.log  auth.log       dmesg     journal       private  wtmp
apt               bootstrap.log  dpkg.log  lastlog       syslog
```

| File | Holds |
|---|---|
| `auth.log` | logins, `sudo`, new users |
| `syslog` | nearly everything else |
| `kern.log` | the kernel: disks, network cards, the firewall |
| `dpkg.log`, `apt/` | packages that came and went |
| `nginx/` | the web server's visitors and errors |

Other distributions use other names. On Red Hat and Fedora, `auth.log` is called `secure`. Some, such as Debian since version 12, have only the journal unless you install `rsyslog`.

You can read them without `sudo`, because your user is in the group `adm`:

```text
$ ls -l /var/log/auth.log
-rw-r----- 1 syslog adm 2317 Dec 23 01:46 /var/log/auth.log
$ id -nG
ubuntu adm dialout cdrom floppy sudo audio dip video plugdev
```

> [!PITFALL]
> Logs hold names, addresses and sometimes secrets. Don't make them readable for everyone, and take out personal details before you paste a log into a ticket or a chat.

## Step 2: ask the journal

Without options, `journalctl` shows everything since the beginning, which is never what you want. Narrow it down. First give it something to find. `logger` writes a line to the system log, and `-p` sets the priority:

```text
$ logger -t shop -p user.info 'order 1041 saved'
$ logger -t shop -p user.warning 'payment took 9 seconds'
$ logger -t shop -p user.err 'cannot reach the payment service'
$ journalctl -t shop
Dec 23 01:46:17 sparkbox shop[384]: order 1041 saved
Dec 23 01:46:17 sparkbox shop[393]: payment took 9 seconds
Dec 23 01:46:17 sparkbox shop[402]: cannot reach the payment service
$ journalctl -t shop -p err
Dec 23 01:46:17 sparkbox shop[402]: cannot reach the payment service
```

Eight **priorities** run from 0, the worst, to 7: `emerg`, `alert`, `crit`, `err`, `warning`, `notice`, `info`, `debug`. `-p err` shows that level and everything worse.

These filters work together:

| Option | Shows |
|---|---|
| `-u ssh` | one service |
| `-t shop` | one program name |
| `-k` | the kernel |
| `-b`, `-b -1` | since the last start, the start before |
| `--since '10 min ago'`, `--since 09:00 --until 09:30` | a time range |
| `-p warning` | this priority or worse |
| `-g 'refused\|denied'` | lines that match a pattern |
| `-n 20`, `-f` | the last 20 lines, follow new ones |
| `-r` | newest first |

`-b -1` is the one to remember after a crash: it shows the last words of the previous run.

Each entry holds more than the line you see:

```text
$ journalctl -t shop -n 1 -o verbose | grep -E 'PRIORITY|_UID|_COMM|_HOSTNAME|MESSAGE'
    _UID=1000
    _HOSTNAME=sparkbox
    PRIORITY=3
    MESSAGE=cannot reach the payment service
```

Names with `_` in front are added by the journal itself, and a program can't fake them. You can search by any of them: `journalctl _UID=1000` shows everything from your user. `-o json` gives the entries to other programs.

> [!TIP]
> Start wide and then narrow. `journalctl -b -p err` on a machine you don't know shows its problems in ten seconds.

## Step 3: what a login leaves behind

Make some traces. Log in to your own machine with a name that doesn't exist, then use `sudo`:

```text
$ ssh -o BatchMode=yes oscar@127.0.0.1
oscar@127.0.0.1: Permission denied (publickey,password).
$ sudo ls /root
$ tail -n 30 /var/log/auth.log | grep -E 'oscar|COMMAND=/usr/bin/ls'
2026-12-23T01:46:18.603349+00:00 sparkbox sshd-session[440]: Invalid user oscar from 127.0.0.1 port 50796
2026-12-23T01:46:18.613540+00:00 sparkbox sshd-session[440]: Connection closed by invalid user oscar 127.0.0.1 port 50796 [preauth]
2026-12-23T01:46:18.763236+00:00 sparkbox sudo: ubuntu : TTY=/dev/pts/0 ; PWD=/home/ubuntu ; USER=root ; COMMAND=/usr/bin/ls /root
```

Every line has the same start: the time, the machine, the program with its process number, and then the message. Times end in `+00:00`, which is UTC. Keep servers on UTC. It makes logs from several machines fit together, and there's no hour that happens twice in autumn.

These are the lines worth knowing:

| Line | Means |
|---|---|
| `Failed password for maya from ...` | the name exists, the password is wrong |
| `Failed password for invalid user oscar from ...` | there's no such name |
| `Accepted publickey for ...` | a login with a key |
| `Accepted password for ...` | a login with a password |
| `sudo: tom : ... USER=root ; COMMAND=...` | who ran what as whom |
| `new user: name=...` | somebody made an account |

`sudo` writes down the command it was asked to start. After `sudo bash` or `sudo -i`, it only sees `bash`. What happens inside that shell isn't in this log.

> [!INTERVIEW]
> "A server on the internet has thousands of failed logins. Is it under attack?" Every server has them. The question that matters is whether one of those addresses also has an `Accepted` line.

## Step 4: logs that don't grow forever

The journal limits itself to a tenth of the disk, and never more than 4 GB:

```text
$ journalctl --disk-usage
Archived and active journals take up 16M in the file system.
```

To set your own limit, put `SystemMaxUse=500M` below `[Journal]` in `/etc/systemd/journald.conf.d/size.conf`. `MaxRetentionSec=` deletes by age. `sudo journalctl --vacuum-time=30d` cleans up once.

Text files are the job of `logrotate`. Every night it renames old logs, compresses them and deletes the oldest. Your own programs need a rule. Say that the shop writes to `/var/log/shop/orders.log`:

```text
$ sudo mkdir -p /var/log/shop
$ seq 1 5000 | sed 's/^/order /' | sudo tee /var/log/shop/orders.log > /dev/null
$ sudo tee /etc/logrotate.d/shop << 'EOF' > /dev/null
> /var/log/shop/*.log {
>     weekly
>     rotate 8
>     compress
>     delaycompress
>     missingok
>     notifempty
>     create 0640 root adm
> }
> EOF
$ sudo logrotate --debug /etc/logrotate.d/shop 2>&1 | tail -n 6
rotating pattern: /var/log/shop/*.log weekly empty log files are not rotated, (8 rotations), old logs are removed
considering log /var/log/shop/orders.log
Creating new state
  Now: 2026-12-23 01:46
  Last rotated at 2026-12-23 01:00
  log does not need rotating (log has already been rotated)
```

`--debug` only says what it would do. `rotate 8` keeps eight old files. `delaycompress` leaves the newest old one as text, because a program may still be writing to it. `create` makes the new file with these rights. Now force it twice and look:

```text
$ sudo logrotate --force /etc/logrotate.d/shop
$ echo 'order 5001' | sudo tee -a /var/log/shop/orders.log
order 5001
$ sudo logrotate --force /etc/logrotate.d/shop
$ ls -l /var/log/shop
total 16
-rw-r----- 1 root adm      0 Dec 23 01:46 orders.log
-rw-r----- 1 root adm     11 Dec 23 01:46 orders.log.1
-rw-r--r-- 1 root root 11646 Dec 23 01:46 orders.log.2.gz
$ zcat /var/log/shop/orders.log.2.gz | tail -n 1
order 5000
```

`zcat`, `zless` and `zgrep` read compressed logs without unpacking them.

> [!PITFALL]
> A running program keeps writing to the file it opened, even after a rename. Most services have a signal for "open your logs again", which goes in a `postrotate` block. See `/etc/logrotate.d/nginx` for an example. If a program has no such signal, `copytruncate` copies the file and empties the original, and may lose a few lines.

## Step 5: a copy somewhere else

Somebody who becomes root can delete the logs. A copy on another machine is out of reach, and it also survives a broken disk. `rsyslog` can send every line on. On the machine that collects, here `web1`:

```text
web1$ sudo tee /etc/rsyslog.d/10-collect.conf << 'EOF' > /dev/null
> module(load="imtcp")
> template(name="PerHost" type="string" string="/var/log/remote/%HOSTNAME:::secpath-replace%.log")
> ruleset(name="remote") { action(type="omfile" dynaFile="PerHost") }
> input(type="imtcp" port="514" ruleset="remote")
> EOF
web1$ sudo install -d -o syslog -g adm /var/log/remote
web1$ sudo rsyslogd -N1 2>&1 | tail -n 1
rsyslogd: End of config validation run. Bye.
web1$ sudo systemctl restart rsyslog
```

`rsyslogd -N1` tests the settings before you restart. Now the machine that sends, `sparkbox`:

```text
$ sudo tee /etc/rsyslog.d/90-send.conf << 'EOF' > /dev/null
> *.* action(type="omfwd" target="192.0.2.20" port="514" protocol="tcp"
>            queue.type="LinkedList" queue.filename="to_web1" queue.saveOnShutdown="on"
>            action.resumeRetryCount="-1")
> EOF
$ sudo systemctl restart rsyslog
$ logger -t shop 'can you hear me?'
$ sleep 2; ssh web1 'sudo tail -n 1 /var/log/remote/sparkbox.log'
2026-12-23T01:46:21+00:00 sparkbox shop: can you hear me?
```

The `queue` settings keep lines on disk while the other side is away, and send them later.

> [!PITFALL]
> This traffic isn't encrypted, and anybody who reaches port 514 can send you false lines. Allow the port only for your own machines, and on networks you don't control use `rsyslog` with TLS. Larger places send logs to a **SIEM**, a search system that raises alarms. The [KQL track](/tracks/kql-hunting) works with one.

## Step 6: a break-in

Now for the evidence. A small shop had a break-in on its server `shop1`. You get two files: `auth.log` and the web server's `access.log`. This script writes them. Everything in it is invented. Save it as `make_evidence.py` in `~/breakin`:

:::details The script that writes the evidence
```python
"""Write two practice logs from a server that was broken into: auth.log and access.log.

The people, addresses and events are invented. Every run writes the same files.
Usage: python3 make_evidence.py
"""
import random
import re
from datetime import datetime, timedelta

rng = random.Random(9)
auth, web = [], []           # lists of (time, line)
pid = 1200


def at(day, clock):
    return datetime.fromisoformat(f"2026-11-{day:02d}T{clock}")


def log(when, text):
    auth.append((when, f"{when.isoformat(timespec='microseconds')}+00:00 shop1 {text}"))


def later(when, low, high):
    return when + timedelta(seconds=rng.uniform(low, high))


def failed(when, name, address, known=False, repeated=0):
    global pid
    pid += rng.randint(1, 9)
    who = name if known else f"invalid user {name}"
    text = f"Failed password for {who} from {address} port {rng.randint(32000, 60999)} ssh2"
    if repeated:
        text = f"message repeated {repeated} times: [ {text}]"
    log(when, f"sshd-session[{pid}]: {text}")


def login(when, name, address, method="publickey"):
    global pid
    pid += rng.randint(1, 9)
    keys = {"ubuntu": "Zk0s1mJ3Qw8vT5yRb7Nd2LxFp9HcUe4GaIoKtXqVnYw", "maya": "q8ZsVtW3nYb0RkLmJ6uXcE1oPaHdG5iTfN7y2BxKlQs"}
    end = f"ssh2: ED25519 SHA256:{keys[name]}" if method == "publickey" else "ssh2"
    log(when, f"sshd-session[{pid}]: Accepted {method} for {name} from {address} port {rng.randint(32000, 60999)} {end}")
    uid = {"ubuntu": 1000, "maya": 1001, "tom": 1002, "sysupdate": 1003}[name]
    log(when + timedelta(milliseconds=9), f"sshd-session[{pid}]: pam_unix(sshd:session): session opened for user {name}(uid={uid}) by {name}(uid=0)")
    return pid


def logout(when, name, session):
    log(when, f"sshd-session[{session}]: pam_unix(sshd:session): session closed for user {name}")


def sudo(when, name, command, folder=None):
    log(when, f"sudo: {name} : TTY=/dev/pts/0 ; PWD={folder or '/home/' + name} ; USER=root ; COMMAND={command}")


def get(when, address, path, status, size, agent):
    stamp = when.strftime("%d/%b/%Y:%H:%M:%S +0000")
    web.append((when, f'{address} - - [{stamp}] "GET {path} HTTP/1.1" {status} {size} "-" "{agent}"'))

# Ordinary life: scheduled jobs, two people at work, visitors
for day in (16, 17):
    for hour in range(24):
        when = at(day, f"{hour:02d}:17:01.2")
        pid += 3
        log(when, f"CRON[{pid}]: pam_unix(cron:session): session opened for user root(uid=0) by root(uid=0)")
        log(when + timedelta(milliseconds=40), f"CRON[{pid}]: pam_unix(cron:session): session closed for user root")
    s = login(at(day, "08:58:12.4"), "maya", "192.0.2.50")
    sudo(at(day, "09:02:40.1"), "maya", "/usr/bin/apt update")
    sudo(at(day, "09:03:15.8"), "maya", "/usr/bin/apt upgrade")
    logout(at(day, "11:47:03.3"), "maya", s)
    s = login(at(day, "13:30:44.0"), "ubuntu", "192.0.2.51")
    sudo(at(day, "13:31:20.6"), "ubuntu", "/usr/bin/systemctl reload nginx")
    logout(at(day, "13:55:09.9"), "ubuntu", s)
    for _ in range(260):
        when = at(day, "00:00:00") + timedelta(seconds=rng.gauss(50000, 15000) % 86400)
        path, size = rng.choice([("/", 4120), ("/shop.html", 9316), ("/team.html", 2874), ("/style.css", 1711)])
        get(when, f"192.0.2.{rng.randint(100, 180)}", path, 200, size, "Mozilla/5.0")

# Tom forgets his password twice, then gets it right. This isn't an attack.
failed(at(16, "15:20:02.7"), "tom", "192.0.2.52", known=True)
failed(at(16, "15:20:09.1"), "tom", "192.0.2.52", known=True)
s = login(at(16, "15:20:21.5"), "tom", "192.0.2.52", "password")
logout(at(16, "15:41:00.2"), "tom", s)

# The background noise of the internet: a few guesses from many addresses
for n in range(14):
    when = at(rng.choice((16, 17)), f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:00")
    for _ in range(rng.randint(2, 9)):
        failed(when, rng.choice(["admin", "test", "oracle", "pi", "git"]), f"198.51.100.{100 + n}")
        when = later(when, 2, 6)

# The attack
bad, second = "203.0.113.77", "198.51.100.23"
when = at(17, "01:52:10")
for path in ("/", "/.env", "/.git/config", "/wp-login.php", "/admin/", "/backup.zip", "/team.html"):
    ok = path in ("/", "/team.html")
    get(when, bad, path, 200 if ok else 404, {"/": 4120, "/team.html": 2874}.get(path, 162), "curl/8.14.1")
    when = later(when, 1, 4)
when = at(17, "02:11:30.3")
for n in range(380):
    name = rng.choice(["root", "maya", "tom", "tom", "maya", "admin"])
    failed(when, name, bad, known=name != "admin", repeated=2 if n % 40 == 17 else 0)
    when = later(when, 3, 8)
s = login(when, "tom", bad, "password")
for wait, command in ((41, "/usr/bin/id"), (19, "/usr/bin/cat /etc/shadow"), (75, "/usr/sbin/useradd -m -G sudo -s /bin/bash sysupdate")):
    when += timedelta(seconds=wait)
    sudo(when, "tom", command)
log(when + timedelta(milliseconds=31), "useradd[4711]: new user: name=sysupdate, UID=1003, GID=1003, home=/home/sysupdate, shell=/bin/bash, from=/dev/pts/1")
when += timedelta(seconds=12)
sudo(when, "tom", "/usr/bin/passwd sysupdate")
when += timedelta(seconds=52)
sudo(when, "tom", "/usr/bin/tar -czf /var/www/html/assets/x.tgz /srv/customers")
logout(when + timedelta(seconds=66), "tom", s)
when += timedelta(seconds=140)
get(when, second, "/assets/x.tgz", 200, 48211044, "Wget/1.25.0")
when += timedelta(seconds=300)
s = login(when, "sysupdate", second, "password")
sudo(when + timedelta(seconds=30), "sysupdate", "/usr/bin/rm /var/www/html/assets/x.tgz")
logout(when + timedelta(seconds=48), "sysupdate", s)

# Process numbers go up with time, so number them again in order
auth.sort(key=lambda pair: pair[0])
numbers = {}


def renumber(match):
    old = match[2]
    if old not in numbers:
        numbers[old] = 1200 + 3 * len(numbers)
    return f"{match[1]}[{numbers[old]}]"


auth = [(when, re.sub(r"(sshd-session|CRON|useradd)\[(\d+)\]", renumber, line)) for when, line in auth]

for name, lines in (("auth.log", auth), ("access.log", web)):
    lines.sort(key=lambda pair: pair[0])
    with open(name, "w", encoding="utf-8") as file:
        file.writelines(line + "\n" for _, line in lines)
    print(f"{name}: {len(lines)} lines")
```
:::

```text
$ cd ~/breakin
$ python3 make_evidence.py
auth.log: 594 lines
access.log: 528 lines
$ head -n 4 auth.log | cut -c 1-110
2026-11-16T00:17:01.200000+00:00 shop1 CRON[1200]: pam_unix(cron:session): session opened for user root(uid=0)
2026-11-16T00:17:01.240000+00:00 shop1 CRON[1200]: pam_unix(cron:session): session closed for user root
2026-11-16T01:17:01.200000+00:00 shop1 CRON[1203]: pam_unix(cron:session): session opened for user root(uid=0)
2026-11-16T01:17:01.240000+00:00 shop1 CRON[1203]: pam_unix(cron:session): session closed for user root
```

On a real case, work on a copy, and write down its checksum first. Then you can show later that nothing was changed:

```text
$ sha256sum auth.log access.log | tee SHA256SUMS
7dd81c028051d5244ed99f742ea9a538d237f7037dce8b2717ed01e09c2c4eab  auth.log
9dcf98d21a433b6bc9731796e6b7157dcf92cbd7fde53f2a616ed210305d2fd6  access.log
$ chmod a-w auth.log access.log
```

Start with the biggest number. Who fails most often?

```text
$ grep 'Failed password' auth.log | grep -oE 'from [0-9.]+' | sort | uniq -c | sort -rn | head -n 5
    380 from 203.0.113.77
      9 from 198.51.100.100
      8 from 198.51.100.104
      8 from 198.51.100.101
      7 from 198.51.100.109
```

One address stands out. Did it get in?

```text
$ grep 'Accepted' auth.log | cut -c 1-125
2026-11-16T08:58:12.400000+00:00 shop1 sshd-session[1248]: Accepted publickey for maya from 192.0.2.50 port 52093 ssh2: ED255
2026-11-16T13:30:44.000000+00:00 shop1 sshd-session[1266]: Accepted publickey for ubuntu from 192.0.2.51 port 40753 ssh2: ED2
2026-11-16T15:20:21.500000+00:00 shop1 sshd-session[1281]: Accepted password for tom from 192.0.2.52 port 38141 ssh2
2026-11-17T02:46:36.932071+00:00 shop1 sshd-session[2559]: Accepted password for tom from 203.0.113.77 port 44681 ssh2
2026-11-17T02:57:15.932071+00:00 shop1 sshd-session[2565]: Accepted password for sysupdate from 198.51.100.23 port 43141 ssh2
2026-11-17T08:58:12.400000+00:00 shop1 sshd-session[2625]: Accepted publickey for maya from 192.0.2.50 port 43950 ssh2: ED255
2026-11-17T13:30:44.000000+00:00 shop1 sshd-session[2679]: Accepted publickey for ubuntu from 192.0.2.51 port 59929 ssh2: ED2
```

Most of these are keys from the office, `192.0.2.x`. Two aren't: `tom` at 02:46 from the address that was guessing, and `sysupdate`, an account that didn't exist the day before. What does the web server know about those two addresses?

```text
$ grep -E '^(203\.0\.113\.77|198\.51\.100\.23) ' access.log | cut -c 1-105
203.0.113.77 - - [17/Nov/2026:01:52:10 +0000] "GET / HTTP/1.1" 200 4120 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:13 +0000] "GET /.env HTTP/1.1" 404 162 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:15 +0000] "GET /.git/config HTTP/1.1" 404 162 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:18 +0000] "GET /wp-login.php HTTP/1.1" 404 162 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:20 +0000] "GET /admin/ HTTP/1.1" 404 162 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:23 +0000] "GET /backup.zip HTTP/1.1" 404 162 "-" "curl/8.14.1"
203.0.113.77 - - [17/Nov/2026:01:52:26 +0000] "GET /team.html HTTP/1.1" 200 2874 "-" "curl/8.14.1"
198.51.100.23 - - [17/Nov/2026:02:52:15 +0000] "GET /assets/x.tgz HTTP/1.1" 200 48211044 "-" "Wget/1.25.0
```

:::details Read it before you open this. What happened before the guessing started?
The attacker looked for files that are left lying around, such as `.env` and backups, and found none. Then they read `/team.html`, the page with the names of the staff. Twenty minutes later the guessing starts, with those names.
:::

## Step 7: one timeline

The story is spread over two files with two ways of writing the time. Give both the same form, put them together and sort. The web log's `17/Nov/2026:01:52:10` needs turning round:

```text
$ cat > timeline.sh << 'EOF'
> #!/bin/bash
> # timeline.sh - both logs in one list, sorted by time
> {
>     awk '{ time = substr($1, 1, 19); $1 = $2 = ""; print time " auth" $0 }' auth.log
>     awk '{
>         split(substr($4, 2), t, "[/:]")
>         month = (index("JanFebMarAprMayJunJulAugSepOctNovDec", t[2]) + 2) / 3
>         printf "%s-%02d-%sT%s:%s:%s web   %s %s %s\n", t[3], month, t[1], t[4], t[5], t[6], $1, $7, $9
>     }' access.log
> } | sort
> EOF
$ bash timeline.sh > timeline.txt
$ grep -E '203.0.113.77|198.51.100.23|sudo: (tom|sysupdate)|new user' timeline.txt | grep -v 'Failed' | cut -c 12-140
01:52:10 web   203.0.113.77 / 200
01:52:13 web   203.0.113.77 /.env 404
01:52:15 web   203.0.113.77 /.git/config 404
01:52:18 web   203.0.113.77 /wp-login.php 404
01:52:20 web   203.0.113.77 /admin/ 404
01:52:23 web   203.0.113.77 /backup.zip 404
01:52:26 web   203.0.113.77 /team.html 200
02:46:36 auth  sshd-session[2559]: Accepted password for tom from 203.0.113.77 port 44681 ssh2
02:47:17 auth  sudo: tom : TTY=/dev/pts/0 ; PWD=/home/tom ; USER=root ; COMMAND=/usr/bin/id
02:47:36 auth  sudo: tom : TTY=/dev/pts/0 ; PWD=/home/tom ; USER=root ; COMMAND=/usr/bin/cat /etc/shadow
02:48:51 auth  sudo: tom : TTY=/dev/pts/0 ; PWD=/home/tom ; USER=root ; COMMAND=/usr/sbin/useradd -m -G sudo -s /bin/bash sysupda
02:48:51 auth  useradd[2562]: new user: name=sysupdate, UID=1003, GID=1003, home=/home/sysupdate, shell=/bin/bash, from=/dev/pts/
02:49:03 auth  sudo: tom : TTY=/dev/pts/0 ; PWD=/home/tom ; USER=root ; COMMAND=/usr/bin/passwd sysupdate
02:49:55 auth  sudo: tom : TTY=/dev/pts/0 ; PWD=/home/tom ; USER=root ; COMMAND=/usr/bin/tar -czf /var/www/html/assets/x.tgz /srv
02:52:15 web   198.51.100.23 /assets/x.tgz 200
02:57:15 auth  sshd-session[2565]: Accepted password for sysupdate from 198.51.100.23 port 43141 ssh2
02:57:45 auth  sudo: sysupdate : TTY=/dev/pts/0 ; PWD=/home/sysupdate ; USER=root ; COMMAND=/usr/bin/rm /var/www/html/assets/x.tg
```

ISO times (`2026-11-17T02:46:36`) sort correctly as plain text, which is why the script turns everything into that form.

Now the whole story is on one screen:

1. 01:52: a search for forgotten files, and the page with the names.
2. 02:11 to 02:46: about 390 guesses. Tom's password is one of them, and Tom is allowed to use `sudo`.
3. 02:48: a second way in, an account with a harmless name in the group `sudo`.
4. 02:49: the customer data is packed into the folder of the web site.
5. 02:52: another address downloads it, 48 MB. This line is only in the web log.
6. 02:57: the attacker comes back with the new account and deletes the archive.

> [!CHECK]
> Which single setting would have stopped this at step 2?

:::answer
`PasswordAuthentication no`. With keys only, there's no password to guess. That's the first thing you'll do in [LX10](/tracks/linux-foundations/lx10-hardening).
:::

## Project: sshreport.sh

You did that by hand once. The script does it every morning. It should:

- count failures per address, and show those with 5 or more
- report each login from an address that had 5 or more failures **before** it
- list what that user did with `sudo` afterwards
- end with status 1 if somebody got in, so that a timer or another script can raise an alarm

There are two traps in the log. `rsyslog` shortens equal lines to one: `message repeated 2 times: [ Failed password ... ]`. That's why `grep` found 380 lines, while there were 390 guesses. And the user name in a failed login is **chosen by the attacker**. It can be `x from 192.0.2.1 port 22 ssh2`, to put the blame on somebody else. So read the address from the end of the line, which SSH writes, and not from the first `from`.

:::hint
In `awk`, `$NF` is the last word and `$(NF - 3)` the fourth from the end. Keep the counts in an array: `failures[address] += times`.
:::

:::solution
```bash
#!/bin/bash
# sshreport.sh - who guesses passwords, did anybody get in, and what did they do then?
# usage: sshreport.sh [-n FAILURES] FILE...     ends with status 1 if somebody got in
set -euo pipefail

limit=5
while getopts 'n:' option; do
    case $option in
        n) limit=$OPTARG ;;
        *) echo "usage: sshreport.sh [-n FAILURES] FILE..." >&2; exit 2 ;;
    esac
done
shift $((OPTIND - 1))
[[ $# -gt 0 && $limit =~ ^[1-9][0-9]*$ ]] || { echo "usage: sshreport.sh [-n FAILURES] FILE..." >&2; exit 2; }

awk -v limit="$limit" '
function clock(t) { return substr(t, 1, 10) " " substr(t, 12, 8) }

# 2026-11-17T02:11:30.300000+00:00 shop1 sshd-session[1234]: Failed password for ...
$3 !~ /^(sshd|sudo|useradd)/ { next }

# Several equal lines in a row are written as one
{ times = 1 }
$4 == "message" && $5 == "repeated" { times = $6; sub(/\]$/, "") }

# The guesser chooses the name, so take the address from the end of the line
$3 ~ /^sshd/ && / Failed password for / {
    from = $(NF - 3)
    name = $0
    sub(/^.* Failed password for (invalid user )?/, "", name)
    sub(/ from [^ ]+ port [0-9]+ ssh2$/, "", name)
    failures[from] += times
    if (!(from in first)) first[from] = $1
    last[from] = $1
    if (!((from, name) in seen)) { seen[from, name] = 1; names[from]++ }
}

$3 ~ /^sshd/ && $4 == "Accepted" {
    if (failures[$9] >= limit) {
        report[++found] = clock($1) "  " $7 " from " $9 ", after " failures[$9] " failures"
        intruder[$7] = found
    }
}

$3 == "sudo:" && / COMMAND=/ && ($4 in intruder) {
    command = $0
    sub(/^.* COMMAND=/, "", command)
    report[intruder[$4]] = report[intruder[$4]] "\n    " clock($1) "  sudo " command
}

END {
    print "Guesses (addresses with " limit " or more failures)"
    fflush()   # the heading goes out before sort writes
    sorter = "sort -rn"
    for (from in failures)
        if (failures[from] >= limit)
            printf "%7d  %-15s  %3d names  %s to %s\n", failures[from], from, names[from], clock(first[from]), clock(last[from]) | sorter
    close(sorter)
    print "\nGot in after guessing"
    for (n = 1; n <= found; n++) print "  " report[n]
    if (!found) print "  nobody"
    exit (found > 0)
}' "$@"
```

- `intruder[name]` remembers who got in. From then on, that user's `sudo` lines are added to the report.
- `printf ... | sorter` sends lines to `sort`. `close(sorter)` waits until it's done, so the next heading comes after the list.
- `exit (found > 0)` gives 1 or 0.
:::

```text
$ bash sshreport.sh auth.log
Guesses (addresses with 5 or more failures)
    390  203.0.113.77       4 names  2026-11-17 02:11:30 to 2026-11-17 02:46:31
      9  198.51.100.100     4 names  2026-11-17 16:19:00 to 2026-11-17 16:19:35
      8  198.51.100.104     4 names  2026-11-17 04:12:00 to 2026-11-17 04:12:24
      8  198.51.100.101     4 names  2026-11-16 16:23:00 to 2026-11-16 16:23:28
      7  198.51.100.109     3 names  2026-11-16 07:30:00 to 2026-11-16 07:30:21
      7  198.51.100.106     5 names  2026-11-16 17:09:00 to 2026-11-16 17:09:24
      7  198.51.100.103     4 names  2026-11-17 23:26:00 to 2026-11-17 23:26:30
      6  198.51.100.110     4 names  2026-11-16 17:20:00 to 2026-11-16 17:20:19
      6  198.51.100.102     3 names  2026-11-17 13:02:00 to 2026-11-17 13:02:21
      5  198.51.100.107     4 names  2026-11-16 23:03:00 to 2026-11-16 23:03:17
      5  198.51.100.105     3 names  2026-11-17 04:36:00 to 2026-11-17 04:36:18

Got in after guessing
  2026-11-17 02:46:36  tom from 203.0.113.77, after 390 failures
    2026-11-17 02:47:17  sudo /usr/bin/id
    2026-11-17 02:47:36  sudo /usr/bin/cat /etc/shadow
    2026-11-17 02:48:51  sudo /usr/sbin/useradd -m -G sudo -s /bin/bash sysupdate
    2026-11-17 02:49:03  sudo /usr/bin/passwd sysupdate
    2026-11-17 02:49:55  sudo /usr/bin/tar -czf /var/www/html/assets/x.tgz /srv/customers
$ echo "status $?"
status 1
```

`check.sh` tests it with small logs, including both traps and a login that isn't an attack:

```bash
#!/bin/bash
# check.sh - test sshreport.sh on small logs with a known answer
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bad=0

line() { echo "2026-11-17T02:$1:00.000000+00:00 shop1 $2"; }
fails() {   # fails HOWMANY NAME ADDRESS
    local n
    for ((n = 0; n < $1; n++)); do line 10 "sshd-session[99]: Failed password for $2 from $3 port 40000 ssh2"; done
}
accepted() { line "$1" "sshd-session[100]: Accepted password for $2 from $3 port 40001 ssh2"; }
sudo_line() { line "$1" "sudo: $2 : TTY=/dev/pts/0 ; PWD=/home/$2 ; USER=root ; COMMAND=$3"; }

expect() {   # expect "what" STATUS TEXT  (the log comes on standard input)
    local out status=0
    cat > "$work/auth.log"
    out=$(bash "$here/sshreport.sh" "$work/auth.log") || status=$?
    if [[ $status -eq $2 && $out == *"$3"* ]]; then echo "ok    $1"
    else echo "FAIL  $1: status $status"; echo "$out"; bad=1; fi
}

expect 'guesses are counted' 0 '6  203.0.113.5 ' < <(fails 6 root 203.0.113.5)
expect 'repeated lines count in full' 0 '9  203.0.113.5 ' < <(
    line 10 'sshd-session[99]: message repeated 9 times: [ Failed password for root from 203.0.113.5 port 40000 ssh2]')
expect 'two typing mistakes are no attack' 0 'nobody' < <(
    fails 2 tom 192.0.2.52; accepted 11 tom 192.0.2.52)
expect 'a success after many failures is' 1 'tom from 203.0.113.5, after 6 failures' < <(
    fails 6 tom 203.0.113.5; accepted 11 tom 203.0.113.5)
expect 'a login before the failures is not' 0 'nobody' < <(
    accepted 09 tom 203.0.113.5; fails 6 tom 203.0.113.5)
expect 'sudo after the break-in is listed' 1 '02:12:00  sudo /usr/bin/id -a' < <(
    fails 6 tom 203.0.113.5; accepted 11 tom 203.0.113.5; sudo_line 12 tom '/usr/bin/id -a')
expect 'a name cannot fake the address' 0 '6  203.0.113.5 ' < <(
    fails 6 'invalid user x from 192.0.2.1 port 22 ssh2' 203.0.113.5)
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ bash check.sh
ok    guesses are counted
ok    repeated lines count in full
ok    two typing mistakes are no attack
ok    a success after many failures is
ok    a login before the failures is not
ok    sudo after the break-in is listed
ok    a name cannot fake the address
all checks passed
```

Try it on your own machine: `bash sshreport.sh /var/log/auth.log`. For older logs, unpack them on the way: `bash sshreport.sh <(zcat -f /var/log/auth.log*)`.

> [!CHALLENGE]
> The report misses the most important follow-up: the account `sysupdate`, and the login with it from an address that never failed once. Report accounts that an intruder made, and each login to them.

:::hint
After the first break-in, a line with `new user: name=sysupdate,` tells you the name. Add it to an array `planted`, and look for `Accepted` lines whose user is in it.
:::

:::solution
Add these two rules before `END`:

```awk
# an account made after a break-in
$3 ~ /^useradd/ && / new user: name=/ && found {
    name = $0
    sub(/^.* new user: name=/, "", name)
    sub(/,.*$/, "", name)
    report[++found] = clock($1) "  new account " name
    intruder[name] = planted[name] = found
}

# and every login to it, wherever it comes from
$3 ~ /^sshd/ && $4 == "Accepted" && ($7 in planted) {
    report[planted[$7]] = report[planted[$7]] "\n    " clock($1) "  login from " $9
}
```

The new user goes into `intruder` too, so the report shows what they did with `sudo`.
:::

## When it's your server

If you find an `Accepted` line like Tom's on a real machine:

1. **Don't switch it off and don't clean up.** What's in memory is lost, and so is the evidence.
2. **Cut it off** from the network, at the firewall or in the control panel of your provider.
3. **Copy** the logs and, if you can, take a snapshot of the disk.
4. **Tell** the people who need to know. If it holds personal data, there may be a legal deadline. In the EU it's 72 hours.
5. **Build a new machine** and restore data from before the break-in. Somebody who was root can hide in a hundred places, so you can't trust the old one again.
6. **Change every password and key** that was on it, and close the way in.

## Quick reference

| Job | Command |
|---|---|
| problems since the last start | `journalctl -b -p err` |
| one service, live | `journalctl -fu NAME` |
| a time range | `journalctl --since '2 hours ago' --until '1 hour ago'` |
| search | `journalctl -g PATTERN`, `grep PATTERN /var/log/syslog` |
| write a line | `logger -t NAME -p user.warning 'TEXT'` |
| logins and `sudo` | `/var/log/auth.log` |
| old, compressed logs | `zgrep PATTERN /var/log/auth.log.*.gz` |
| size of the journal | `journalctl --disk-usage` |
| test a rotation rule | `sudo logrotate --debug FILE` |

## Self-check

1. A server restarted by itself in the night. How do you see what it said just before?

:::answer
`journalctl -b -1 -e` shows the end of the previous run. `journalctl -b -1 -p err` shows only its errors.
:::

2. Why isn't it enough to look for the address with the most failures?

:::answer
Failures are attempts. What matters is a success: an `Accepted` line from an address that failed before, or from a place where that user never is. A patient attacker also uses many addresses with a few guesses each.
:::

3. What does the log show after somebody ran `sudo -i`?

:::answer
Only that they started a root shell, and when. The commands typed in it aren't in `auth.log`. For that you need `auditd`, which comes in LX10.
:::

4. Why send logs to another machine?

:::answer
An attacker with root rights can change or delete local logs, and a broken disk takes them with it. The copy is out of their reach. It also lets you search all your machines in one place.
:::

## Checkpoint

You can find a line in millions, keep logs at a sensible size, and tell the story of an attack from what it left behind. The [log hunt lab](/labs/linux-log-hunt) has another case for you. Next, [LX10](/tracks/linux-foundations/lx10-hardening) closes the door that Tom's password left open.
