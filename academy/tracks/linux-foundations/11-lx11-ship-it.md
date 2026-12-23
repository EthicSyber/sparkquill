---
title: "LX11: Ship it"
group: "Part 3: Networks, logs and defence"
summary: Build a whole web server from one script, with your own service behind nginx and HTTPS, a firewall, nightly backups and a health check, then lose it on purpose and get it back.
---
## What you'll build

A complete small server: a guestbook that people can sign, behind nginx with HTTPS. One script builds it from a fresh Ubuntu, a second script proves that it works, and backups run every night. At the end you'll throw the server away and have it back within a minute.

```text
visitor --https--> nginx :443 --http--> guestbook 127.0.0.1:8080 --> guestbook.db
                                                                          |
                   timers: backup every night, health check, disk check --+
```

## What you'll learn

- Building a server with a script, and why you never do it by hand
- nginx in front of your own program, with HTTPS
- Backups that work, because you've tried the restore
- Being told when something breaks
- Writing notes for the person who comes after you

Nothing here is entirely new. It's the shell from Part 1, the services, timers and disks from Part 2, and the networking, logs and hardening from Part 3, in one place.

## Step 1: a server is a folder

If you set up a server by typing commands, only that server knows what you did. After a year nobody can build it again. So write everything down as files in one folder, and let a script put them in place. The folder goes into Git, and the server becomes something you can replace.

```text
$ cd ~/server
$ ls
RUNBOOK.md  check.sh      files         hardcheck.conf  healthcheck.sh  server.conf
backup.sh   diskcheck.sh  guestbook.py  hardcheck.sh    restore.sh      setup.sh
$ ls files
10-hardening.conf  diskcheck.timer           guestbook-health.service  nginx.conf
alert@.service     guestbook-backup.service  guestbook-health.timer
diskcheck.service  guestbook-backup.timer    guestbook.service
```

The settings that differ from one server to the next are in a file of their own:

```bash
# everything that differs from one server to the next
DOMAIN=sparkbox.example
ADMIN=ubuntu                       # may log in by SSH and use sudo
CERT=/etc/ssl/guestbook/cert.pem   # setup.sh makes a practice certificate if there's none
KEY=/etc/ssl/guestbook/key.pem
KEEP=14                            # how many backups to keep on this machine
BACKUP_TO=                         # a second place for them, such as ubuntu@web1:backups/
```

Two files come from earlier lessons: `diskcheck.sh` from [LX7](/tracks/linux-foundations/lx07-disks-packages-updates), and `hardcheck.sh` with its `hardcheck.conf` from [LX10](/tracks/linux-foundations/lx10-hardening).

> [!PITFALL]
> Passwords and private keys don't belong in this folder. Git keeps them forever, even after you delete them. This server has none to hide: the certificate's key is made on the machine and stays there.

## Step 2: the program

The guestbook is a short Python program without any extra packages. It keeps the messages in an SQLite database:

:::details guestbook.py
```python
#!/usr/bin/env python3
"""A small guestbook. It listens on 127.0.0.1 only: nginx stands in front of it."""
import html
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

DATABASE = os.path.join(os.environ.get("STATE_DIRECTORY", "."), "guestbook.db")
PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>Guestbook</title>
<h1>Guestbook</h1>
<form method="post"><label>Your message <input name="message" maxlength="200" required></label>
<button>Sign</button></form>
<ul>{items}</ul></html>
"""


def ask(sql, *values):
    connection = sqlite3.connect(DATABASE, timeout=5)
    try:
        with connection:
            return connection.execute(sql, values).fetchall()
    finally:
        connection.close()


class Guestbook(BaseHTTPRequestHandler):
    def answer(self, status, text, kind="text/html; charset=utf-8", **headers):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            count = ask("SELECT count(*) FROM messages")[0][0]
            self.answer(200, f"ok, {count} messages\n", "text/plain")
        elif self.path == "/":
            rows = ask("SELECT text FROM messages ORDER BY id DESC LIMIT 50")
            self.answer(200, PAGE.format(items="".join(f"<li>{html.escape(text)}</li>" for (text,) in rows)))
        else:
            self.answer(404, "not found\n", "text/plain")

    do_HEAD = do_GET   # the same answer, but only the headers

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 2000:
            self.answer(413, "too long\n", "text/plain")
            return
        message = parse_qs(self.rfile.read(size).decode(errors="replace")).get("message", [""])[0].strip()
        if message:
            ask("INSERT INTO messages (text) VALUES (?)", message[:200])
        self.answer(303, "", Location="/")


if __name__ == "__main__":
    ask("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, text TEXT NOT NULL, "
        "time TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    ThreadingHTTPServer(("127.0.0.1", 8080), Guestbook).serve_forever()
```
:::

Three things in it matter for the server:

- It listens on `127.0.0.1` only. Visitors have to come through nginx.
- `html.escape` turns `<script>` in a message into harmless text, and the `?` in the SQL keeps messages out of the command.
- `/health` asks the database a question. An "ok" from there means that the program **and** its data work.

It runs under its own user, locked down as in [LX6](/tracks/linux-foundations/lx06-services-and-timers). `StateDirectory=guestbook` makes `/var/lib/guestbook`, the only place where it may write:

```ini
[Unit]
Description=Guestbook

[Service]
User=guestbook
StateDirectory=guestbook
StateDirectoryMode=0750
ExecStart=/usr/bin/python3 -u /opt/guestbook/guestbook.py
Restart=on-failure
RestartSec=2

NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
SystemCallFilter=@system-service

[Install]
WantedBy=multi-user.target
```

## Step 3: nginx and HTTPS

Why not let visitors talk to the Python program directly? nginx is built for the open internet. It handles HTTPS, slow and broken visitors and too many requests, and it's the only part that faces the outside. A server that passes requests on like this is a **reverse proxy**.

```nginx
# @DOMAIN@ and the two paths are filled in by setup.sh
limit_req_zone $binary_remote_addr zone=visitors:1m rate=10r/s;

server {
    listen 80;
    server_name @DOMAIN@;
    server_tokens off;
    # Let's Encrypt looks here to see that the name is yours
    location /.well-known/acme-challenge/ { root /var/www/html; }
    location / { return 301 https://$host$request_uri; }
}

server {
    listen 443 ssl;
    server_name @DOMAIN@;
    server_tokens off;
    ssl_certificate @CERT@;
    ssl_certificate_key @KEY@;

    add_header Strict-Transport-Security "max-age=86400" always;
    add_header X-Content-Type-Options nosniff always;
    add_header Content-Security-Policy "default-src 'self'; frame-ancestors 'none'" always;
    client_max_body_size 16k;

    location / {
        limit_req zone=visitors burst=20 nodelay;
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
    }
}
```

- The first `server` sends everybody from `http` to `https`.
- `limit_req` allows ten requests per second from one address, with a short burst on top.
- The headers tell the browser to come back with HTTPS only, and to load nothing from other places.
- `X-Forwarded-For` tells the program who the visitor is. Without it, everybody seems to be `127.0.0.1`.
- If your server has an IPv6 address, add `listen [::]:80;` and `listen [::]:443 ssl;`.

HTTPS needs a **certificate**, which says "this key belongs to this name". For practice the script signs one itself. Traffic is encrypted, but browsers show a warning, because nobody they trust has checked the name.

> [!TIP]
> With a real domain that points to your server, Let's Encrypt gives you a trusted certificate for free. Run `setup.sh` first, then:
> `sudo apt install certbot` and
> `sudo certbot certonly --webroot -w /var/www/html -d YOUR.DOMAIN --deploy-hook 'systemctl reload nginx'`.
> Put the two paths it prints into `CERT` and `KEY` in `server.conf`, and run `setup.sh` again. A timer renews it from then on.

## Step 4: one script

`setup.sh` brings everything together:

```bash
#!/bin/bash
# setup.sh - turn a fresh Ubuntu into the guestbook server. Safe to run again at any time.
# usage: sudo bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID -eq 0 ]] || { echo 'run this with sudo' >&2; exit 2; }
# shellcheck source=server.conf
source server.conf

step() { printf '\n== %s\n' "$1"; }

changed=''
put() {   # put MODE SOURCE TARGET: fill in the settings, and write the file only if it's different
    local new
    new=$(mktemp)
    sed -e "s|@DOMAIN@|$DOMAIN|g; s|@ADMIN@|$ADMIN|g; s|@CERT@|$CERT|g; s|@KEY@|$KEY|g" "$2" > "$new"
    if ! cmp -s "$new" "$3"; then
        install -D -m "$1" "$new" "$3"
        changed+=" $3"
        echo "wrote $3"
    fi
    rm "$new"
}
touched() { [[ $changed == *"$1"* ]]; }

step 'Can the admin still get in afterwards?'
[[ -s /home/$ADMIN/.ssh/authorized_keys ]] || { echo "put a public key in /home/$ADMIN/.ssh/authorized_keys first" >&2; exit 1; }
echo "yes, $ADMIN has a key"

step 'Packages'
export DEBIAN_FRONTEND=noninteractive
apt-get -qq update
apt-get -qq install -y nginx-light openssl sqlite3 curl rsync ufw fail2ban unattended-upgrades > /dev/null
echo 'installed'

step 'The guestbook'
id guestbook &> /dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin guestbook
for file in guestbook.py backup.sh restore.sh healthcheck.sh diskcheck.sh; do put 755 "$file" "/opt/guestbook/$file"; done
put 644 server.conf /opt/guestbook/server.conf
for file in files/*.service files/*.timer; do put 644 "$file" "/etc/systemd/system/${file#files/}"; done
systemctl daemon-reload
systemctl enable --quiet --now guestbook
if touched guestbook.py || touched guestbook.service; then systemctl restart guestbook; fi
curl -fs --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:8080/health ||
    { echo 'it does not start, look at: journalctl -u guestbook' >&2; exit 1; }

step 'The certificate'
if [[ ! -s $CERT ]]; then
    install -d -m 755 "$(dirname "$CERT")"
    (umask 077; openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 90 \
        -subj "/CN=$DOMAIN" -addext "subjectAltName=DNS:$DOMAIN" -keyout "$KEY" -out "$CERT" 2> /dev/null)
    chmod 644 "$CERT"
    echo 'made a practice certificate. Browsers will warn about it'
fi
openssl x509 -in "$CERT" -noout -enddate

step 'nginx'
put 644 files/nginx.conf /etc/nginx/sites-available/guestbook
ln -sfn ../sites-available/guestbook /etc/nginx/sites-enabled/guestbook
rm -f /etc/nginx/sites-enabled/default
nginx -tq
systemctl enable --quiet --now nginx
systemctl reload nginx

step 'SSH and the firewall'
put 644 files/10-hardening.conf /etc/ssh/sshd_config.d/10-hardening.conf
sshd -t
systemctl try-reload-or-restart ssh
ufw default deny incoming > /dev/null
ufw allow OpenSSH > /dev/null
ufw allow 80/tcp > /dev/null
ufw allow 443/tcp > /dev/null
ufw --force enable
systemctl enable --quiet --now fail2ban

step 'Jobs that run by themselves'
systemctl enable --quiet --now guestbook-backup.timer guestbook-health.timer diskcheck.timer
systemctl start guestbook-backup   # so there's a backup from the first minute
systemctl list-timers --no-pager --no-legend 'guestbook-*' 'diskcheck*' | awk '{ print $(NF - 1) }'

printf '\ndone: https://%s/\n' "$DOMAIN"
```

The most important word about it is **idempotent**: running it twice does the same as running it once. Three habits make it so:

- Look first. `id guestbook || useradd ...` only makes the user if there isn't one.
- `put` compares each file and writes it only if it's different. A service restarts only when one of its files has changed.
- Use commands that describe the goal, such as `mkdir -p`, `ln -sfn` and `systemctl enable --now`.

And it's careful in the places that can hurt. Before it switches passwords off, it checks that a key is there. `nginx -t` and `sshd -t` run before the reload. `set -e` stops at the first mistake.

This is how you start. Your own key must be on the machine:

```text
$ wc -l < ~/.ssh/authorized_keys
1
$ time sudo bash setup.sh

== Can the admin still get in afterwards?
yes, ubuntu has a key

== Packages
installed

== The guestbook
wrote /opt/guestbook/guestbook.py
wrote /opt/guestbook/backup.sh
wrote /opt/guestbook/restore.sh
wrote /opt/guestbook/healthcheck.sh
wrote /opt/guestbook/diskcheck.sh
wrote /opt/guestbook/server.conf
wrote /etc/systemd/system/alert@.service
wrote /etc/systemd/system/diskcheck.service
wrote /etc/systemd/system/guestbook-backup.service
wrote /etc/systemd/system/guestbook-health.service
wrote /etc/systemd/system/guestbook.service
wrote /etc/systemd/system/diskcheck.timer
wrote /etc/systemd/system/guestbook-backup.timer
wrote /etc/systemd/system/guestbook-health.timer
ok, 0 messages

== The certificate
made a practice certificate. Browsers will warn about it
notAfter=Mar 23 01:42:16 2027 GMT

== nginx
wrote /etc/nginx/sites-available/guestbook

== SSH and the firewall
wrote /etc/ssh/sshd_config.d/10-hardening.conf
Firewall is active and enabled on system startup

== Jobs that run by themselves
guestbook-health.timer
diskcheck.timer
guestbook-backup.timer

done: https://sparkbox.example/

real    0m3.208s
user    0m0.011s
sys     0m0.000s
```

On your machine it takes a minute or two, because the packages have to be downloaded first. Run it again:

```text
$ sudo bash setup.sh | grep -c wrote
0
```

Nothing was written, because nothing was different. Now you can change a file in the folder and run the script, and never have to think about what else needs doing.

> [!INTERVIEW]
> "How do you make sure that ten servers are set up the same way?" With files in Git and a tool that applies them. For ten servers you'd use **Ansible** instead of Bash. It works with the same ideas: describe the goal, change only what's different, run it as often as you like.

## Step 5: visit it

There's no DNS entry for `sparkbox.example`, so tell `curl` where it is, and which certificate to trust:

```text
$ visit() { curl -s --cacert /etc/ssl/guestbook/cert.pem --resolve sparkbox.example:443:127.0.0.1 "$@"; }
$ visit https://sparkbox.example/health
ok, 0 messages
$ visit -d 'message=Hello from the shell' https://sparkbox.example/
$ visit -d 'message=Greetings from <b>Oscar</b>' https://sparkbox.example/
$ visit https://sparkbox.example/ | tail -n 1
<ul><li>Greetings from &lt;b&gt;Oscar&lt;/b&gt;</li><li>Hello from the shell</li></ul></html>
$ visit -I https://sparkbox.example/health | head -n 8
HTTP/1.1 200 OK
Server: nginx
Date: Wed, 23 Dec 2026 01:42:22 GMT
Content-Type: text/plain
Content-Length: 15
Connection: keep-alive
Strict-Transport-Security: max-age=86400
X-Content-Type-Options: nosniff
```

To see it in a browser on your own computer, open `https://` and the address of the machine, and accept the warning. The answer comes from the only HTTPS site on this server, whatever name you use.

## Step 6: backups

Here's what makes a backup good:

- It runs **by itself**.
- It's a **clean copy**. Copying a database file while it's being written can give you a broken one.
- It's **tested**, right when it's made and then again by restoring it.
- It's **somewhere else** too. A copy on the same disk doesn't help when the disk breaks.

```bash
#!/bin/bash
# backup.sh - save the guestbook's data in one file, test it, keep the newest ones
# usage: sudo /opt/guestbook/backup.sh
set -euo pipefail
umask 077
# shellcheck source=server.conf
source "$(dirname "$0")/server.conf"
data=/var/lib/guestbook/guestbook.db
store=/var/backups/guestbook
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

mkdir -p "$store"
# ".backup" makes a clean copy while the guestbook is running. "cp" could catch it in the middle of a change
sqlite3 -readonly "$data" ".backup '$work/guestbook.db'"
[[ $(sqlite3 "$work/guestbook.db" 'PRAGMA integrity_check') == ok ]]
cp "$(dirname "$0")/server.conf" "$work/"

file=$store/guestbook-$(date +%Y%m%d-%H%M%S).tar.gz
tar -czf "$file.part" -C "$work" guestbook.db server.conf
mv "$file.part" "$file"

# the names sort by date, so everything after the first $KEEP is old
find "$store" -name 'guestbook-*.tar.gz' | sort -r | tail -n "+$((KEEP + 1))" | xargs -r rm --
if [[ -n $BACKUP_TO ]]; then rsync -a "$store/" "$BACKUP_TO"; fi
echo "$file, $(sqlite3 "$work/guestbook.db" 'SELECT count(*) FROM messages') messages"
```

The file gets its final name only when it's complete, so a half-written backup never looks like a good one. Set `BACKUP_TO` to send copies to a second machine. The common rule is **3-2-1**: three copies, on two kinds of storage, one of them in another place.

Restoring is a script as well. You'll need it on a bad day, and that's no time for thinking about commands:

```bash
#!/bin/bash
# restore.sh - put the data from a backup in place. The current data is kept next to it
# usage: sudo /opt/guestbook/restore.sh BACKUP.tar.gz
set -euo pipefail
[[ $# -eq 1 && -r $1 ]] || { echo 'usage: restore.sh BACKUP.tar.gz' >&2; exit 2; }
data=/var/lib/guestbook/guestbook.db
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# look at the backup before touching anything
tar -xzf "$1" -C "$work" guestbook.db
[[ $(sqlite3 "$work/guestbook.db" 'PRAGMA integrity_check') == ok ]] || { echo 'this backup is damaged' >&2; exit 1; }

systemctl stop guestbook
if [[ -e $data ]]; then mv "$data" "$data.before-$(date +%Y%m%d-%H%M%S)"; fi
install -o guestbook -g guestbook -m 640 "$work/guestbook.db" "$data"
systemctl start guestbook
curl -fs --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:8080/health > /dev/null   # wait until it answers
echo "restored $(sqlite3 "$data" 'SELECT count(*) FROM messages') messages from $1"
```

Now lose the data. Make a backup first:

```text
$ sudo systemctl start guestbook-backup
$ journalctl -u guestbook-backup -n 5 -o cat | grep messages
/var/backups/guestbook/guestbook-20261223-014222.tar.gz, 2 messages
$ sudo sqlite3 /var/lib/guestbook/guestbook.db 'DELETE FROM messages'
$ visit https://sparkbox.example/health
ok, 0 messages
```

All gone. Get it back:

```text
$ newest=$(sudo find /var/backups/guestbook -name '*.tar.gz' | sort | tail -n 1)
$ sudo /opt/guestbook/restore.sh "$newest"
restored 2 messages from /var/backups/guestbook/guestbook-20261223-014222.tar.gz
$ visit https://sparkbox.example/health
ok, 2 messages
```

## Step 7: know before your visitors do

`healthcheck.sh` looks at the site as a visitor would, and at two things that go wrong quietly: a certificate that's about to end, and backups that have stopped:

```bash
#!/bin/bash
# healthcheck.sh - does the site work, the way a visitor sees it? Ends with status 1 if not
set -uo pipefail
# shellcheck source=server.conf
source "$(dirname "$0")/server.conf"
bad=0
problem() { echo "PROBLEM: $1"; bad=1; }

# through nginx and HTTPS, but without needing DNS. -k: a practice certificate is fine here
answer=$(curl -fsSk --max-time 10 --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN/health" 2>&1)
[[ $answer == ok* ]] || problem "the site doesn't answer: $answer"

openssl x509 -in "$CERT" -noout -checkend $((14 * 86400)) > /dev/null || problem 'the certificate ends in less than 14 days'

newest=$(find /var/backups/guestbook -name 'guestbook-*.tar.gz' -mmin -1560 2> /dev/null | head -n 1)
[[ -n $newest ]] || problem 'no backup in the last 26 hours'

if [[ $bad -eq 0 ]]; then echo "healthy: $answer"; else exit 1; fi
```

A timer runs it every five minutes. The job and its timer:

```ini
[Unit]
Description=Check that the guestbook works
OnFailure=alert@%n.service

[Service]
Type=oneshot
ExecStart=/opt/guestbook/healthcheck.sh
```

```ini
[Unit]
Description=Check that the guestbook works, every five minutes

[Timer]
OnCalendar=*:0/5
RandomizedDelaySec=20s
Persistent=true

[Install]
WantedBy=timers.target
```

The jobs for the backup and for `diskcheck.sh` look the same with other times:

:::details The other units
`files/guestbook-backup.service`:

```ini
[Unit]
Description=Back up the guestbook
OnFailure=alert@%n.service

[Service]
Type=oneshot
ExecStart=/opt/guestbook/backup.sh
```

`files/guestbook-backup.timer`:

```ini
[Unit]
Description=Back up the guestbook, every night

[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=15m
Persistent=true

[Install]
WantedBy=timers.target
```

`files/diskcheck.service`:

```ini
[Unit]
Description=Warn before a disk is full
OnFailure=alert@%n.service

[Service]
Type=oneshot
ExecStart=/opt/guestbook/diskcheck.sh /
```

`files/diskcheck.timer`:

```ini
[Unit]
Description=Warn before a disk is full, every hour

[Timer]
OnCalendar=hourly
RandomizedDelaySec=2m
Persistent=true

[Install]
WantedBy=timers.target
```
:::

`OnFailure=` starts another unit when this one fails. It's a **template**: the name after `@` arrives as `%i`, so one alarm serves all jobs:

```ini
[Unit]
Description=Raise the alarm for %i

[Service]
Type=oneshot
ExecStart=/usr/bin/logger -t alert -p user.alert "%i failed on %H, look at: journalctl -u %i"
```

Try it. Stop the guestbook and run the check:

```text
$ sudo systemctl stop guestbook
$ sudo systemctl start guestbook-health
Job for guestbook-health.service failed because the control process exited with error code.
See "systemctl status guestbook-health.service" and "journalctl -xeu guestbook-health.service" for details.
$ sleep 1; journalctl -t alert -n 1 -o cat
guestbook-health.service failed on sparkbox, look at: journalctl -u guestbook-health.service
$ journalctl -u guestbook-health -n 20 -o cat | grep PROBLEM
PROBLEM: the site doesn't answer: curl: (22) The requested URL returned error: 502
$ sudo systemctl start guestbook; sleep 1
$ sudo systemctl start guestbook-health
$ journalctl -u guestbook-health -n 20 -o cat | grep healthy
healthy: ok, 2 messages
```

The alarm only writes to the log, which nobody reads at night. Replace `logger` with something that reaches you: a mail, or `curl` to the web address that your chat program gives you for messages. And because a dead machine can't send an alarm, let a service outside check the address too.

## Step 8: prove it

`check.sh` tests every promise of the server, from the outside in:

```bash
#!/bin/bash
# check.sh - is this server what setup.sh promises? usage: sudo bash check.sh
set -uo pipefail
cd "$(dirname "$0")" || exit 2
# shellcheck source=server.conf
source server.conf
bad=0
expect() {   # expect "what" "TEXT" COMMAND...
    local what=$1 text=$2 out status=0
    shift 2
    out=$("$@" 2>&1) || status=$?
    if [[ $status -eq 0 && $out == *"$text"* ]]; then echo "ok    $what"; else echo "FAIL  $what: status $status, $out"; bad=1; fi
}
visit() { curl -s --max-time 10 --cacert "$CERT" --resolve "$DOMAIN:443:127.0.0.1" --resolve "$DOMAIN:80:127.0.0.1" "$@"; }

expect 'http sends visitors to https'       "301 https://$DOMAIN/" visit -o /dev/null -w '%{http_code} %{redirect_url}' "http://$DOMAIN/"
expect 'the page comes with a good certificate' '<h1>Guestbook' visit "https://$DOMAIN/"
visit -o /dev/null --data-urlencode 'message=<script>check</script>' "https://$DOMAIN/"
expect 'a message is saved, and harmless'   '&lt;script&gt;check' visit "https://$DOMAIN/"
runuser -u guestbook -- sqlite3 /var/lib/guestbook/guestbook.db "DELETE FROM messages WHERE text = '<script>check</script>'"
expect 'nginx keeps its version to itself'  'no version' bash -c "curl -skI https://127.0.0.1/ | grep -q 'nginx/' || echo no version"
expect 'the guestbook hides behind nginx'   '127.0.0.1:8080' bash -c "ss -tlnH 'sport = :8080' | awk '{ print \$4 }'"
expect 'it does not run as root'            'guestbook' ps -o user:20= -C python3
expect 'a backup can be made'               'messages' /opt/guestbook/backup.sh
expect 'the health check is happy'          'healthy' /opt/guestbook/healthcheck.sh
for timer in guestbook-backup guestbook-health diskcheck; do
    expect "$timer runs by itself"          'timer is on' bash -c "systemctl is-active --quiet $timer.timer && echo timer is on"
done
expect 'the server is hardened'             'all as it should be' bash hardcheck.sh
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ sudo bash check.sh
ok    http sends visitors to https
ok    the page comes with a good certificate
ok    a message is saved, and harmless
ok    nginx keeps its version to itself
ok    the guestbook hides behind nginx
ok    it does not run as root
ok    a backup can be made
ok    the health check is happy
ok    guestbook-backup runs by itself
ok    guestbook-health runs by itself
ok    diskcheck runs by itself
ok    the server is hardened
all checks passed
```

Run it after every change. If you find a fault that it missed, first add a check for it, and then repair it.

## Project: throw it away

Now the real test. Pretend that `sparkbox` is gone. You have the folder and the newest backup, and a fresh machine called `web1` (from [LX8](/tracks/linux-foundations/lx08-networking)) with your key on it. Try it before you look: copy both over, build, restore, check.

:::hint
The backup belongs to root. `sudo cat FILE | ssh web1 'cat > backup.tar.gz'` gets it across without changing its rights here.
:::

:::solution
```bash
rsync -a ~/server web1:
sudo cat "$newest" | ssh web1 'umask 077; cat > backup.tar.gz'
ssh web1 'cd server && sudo bash setup.sh && sudo /opt/guestbook/restore.sh ~/backup.tar.gz && sudo bash check.sh'
```
:::

```text
$ rsync -a ~/server web1:
$ sudo cat "$newest" | ssh web1 'umask 077; cat > backup.tar.gz'
$ time ssh web1 'cd server && sudo bash setup.sh > setup.log && sudo /opt/guestbook/restore.sh ~/backup.tar.gz && sudo bash check.sh'
restored 2 messages from /home/ubuntu/backup.tar.gz
ok    http sends visitors to https
ok    the page comes with a good certificate
ok    a message is saved, and harmless
ok    nginx keeps its version to itself
ok    the guestbook hides behind nginx
ok    it does not run as root
ok    a backup can be made
ok    the health check is happy
ok    guestbook-backup runs by itself
ok    guestbook-health runs by itself
ok    diskcheck runs by itself
ok    the server is hardened
all checks passed

real    0m4.808s
user    0m0.013s
sys     0m0.001s
$ ssh web1 'curl -sk https://127.0.0.1/ | tail -n 1'
<ul><li>Greetings from &lt;b&gt;Oscar&lt;/b&gt;</li><li>Hello from the shell</li></ul></html>
```

The messages are there, on a machine that was empty a moment ago. In real life you'd now point the DNS name to the new address.

Write down the date. A restore that you practised last month is a plan. One that you've never tried is a hope.

## Notes for the next person

One page is enough, but it must exist. It's called a **runbook**, and it's for somebody who has never seen this server and has just been woken up. That may be you, in two years:

```markdown
# Guestbook server

**What it is:** a guestbook at https://sparkbox.example/, on one Ubuntu 26.04 machine.
**Who to ask:** Maya, maya@sparkbox.example

## Where things are

| What | Where |
|---|---|
| how the server is built | the folder `server/`, in Git. `sudo bash setup.sh` puts everything in place |
| the data | `/var/lib/guestbook/guestbook.db`. Everything else can be rebuilt |
| backups | `/var/backups/guestbook`, every night at 02:30, 14 are kept |
| logs | `journalctl -u guestbook`, `/var/log/nginx/` |

## When something is wrong

1. `sudo bash check.sh` in the folder `server/` names the broken part.
2. The site is down: `systemctl status guestbook nginx`, then the logs.
3. "PROBLEM: no backup": `sudo systemctl start guestbook-backup`, then `journalctl -u guestbook-backup`.
4. The machine is lost: start a new Ubuntu, copy `server/` and the newest backup, then
   `sudo bash setup.sh` and `sudo /opt/guestbook/restore.sh BACKUP.tar.gz`. This takes about ten minutes.

## Never

- Never edit files in `/etc` or `/opt/guestbook` by hand. Change them in `server/` and run `setup.sh`.
- Never delete a backup before the restore has been tested.

**Last practised restore:** 2026-12-23, by Maya, worked.
```

> [!CHALLENGE]
> Update the guestbook without visitors noticing. Let `setup.sh` keep the previous `guestbook.py`, wait for `/health` after the restart, and put the old version back if it doesn't answer.

:::hint
Do it in the place where `setup.sh` restarts the service. `put` writes the new file, so save a copy of the old one before the `for` loop.
:::

:::solution
Before the `for` loop that calls `put`:

```bash
if [[ -e /opt/guestbook/guestbook.py ]]; then cp -p /opt/guestbook/guestbook.py /opt/guestbook/guestbook.py.old; fi
```

And in place of the lines that restart the service and wait for `/health`:

```bash
if touched guestbook.py || touched guestbook.service; then systemctl restart guestbook; fi
healthy() { curl -fs --retry 10 --retry-delay 1 --retry-connrefused http://127.0.0.1:8080/health; }
if ! healthy; then
    echo 'the new version does not answer, going back to the old one' >&2
    [[ -e /opt/guestbook/guestbook.py.old ]] || exit 1
    cp -p /opt/guestbook/guestbook.py.old /opt/guestbook/guestbook.py
    systemctl reset-failed guestbook
    systemctl restart guestbook
    healthy
    exit 1
fi
```

Try it with a mistake: add a line `import nonsense` at the top of `guestbook.py` and run `setup.sh`. The site stays up with the old version, and the script ends with status 1. There's still a gap of about a second at the restart. To close that too, you need two copies of the program, and nginx in front to switch between them.
:::

## Self-check

1. What does "idempotent" mean, and why does it matter for `setup.sh`?

:::answer
Running it again changes nothing that's already right. So you can run it after every small change, or when it stopped halfway, without fear of breaking something.
:::

2. Why isn't `cp guestbook.db backup.db` a good backup?

:::answer
The guestbook may be writing at that moment, and the copy catches half of the change. `.backup` in `sqlite3` waits its turn and gives a complete copy.
:::

3. The health check runs on the server itself. What can't it notice?

:::answer
That the whole machine is off or unreachable, that DNS points to the wrong place, or that a firewall blocks visitors. Those need a check from outside.
:::

4. You need to change a setting of nginx quickly. Why not edit `/etc/nginx/sites-available/guestbook`?

:::answer
The next run of `setup.sh` would overwrite it, and a new server wouldn't have it. Change it in the folder, run the script, and commit it.
:::

## Checkpoint

That's the whole track. You started with a prompt and `pwd`. Now you can build a Linux server, defend it, find out what's wrong with it, and get it back when it's lost.

Where to go from here:

- Put a program of your own behind nginx, such as the API from the [ASP.NET track](/tracks/aspnet) or one from the [Python projects](/tracks/python-projects).
- Learn to hunt in logs from many machines at once with [KQL](/tracks/kql-hunting).
- Rent the smallest server you can find, give it a name and run `setup.sh` on it. Watch `auth.log` for a day. You'll know what you're looking at.
