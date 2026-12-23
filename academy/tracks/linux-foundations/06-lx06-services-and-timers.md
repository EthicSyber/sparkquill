---
title: "LX6: Services and timers"
group: "Part 2: A running system"
summary: Turn a small Python program into a systemd service that starts at boot, comes back after a crash and can touch only what it needs, then run last lesson's backup every night with a timer.
labs: [linux-admin-services, linux-scheduled-tasks]
---
## What you'll build

Two things that run without you. A **status page** shows the machine's load and disk use in a browser. It starts at boot, gets restarted if it crashes, and runs as a user that can do almost nothing. And the backup script from [LX5](/tracks/linux-foundations/lx05-bash-scripts) runs every night at two. `install.sh` sets it all up, and `check.sh` proves it, by crashing the service among other things.

## What you'll learn

- What systemd does, and the `systemctl` commands you'll use every week
- Writing a unit file for a program of your own
- Reading a service's log, and finding out why it won't start
- Locking a service down, so a break-in through it leads nowhere
- Timers, and how they compare with cron

## Step 1: look at a service

A **service** is a program that runs in the background, with nobody logged in. On nearly every Linux system, **systemd** starts them, watches them and keeps their logs. You talk to it with `systemctl`:

```text
$ systemctl status cron
● cron.service - Regular background program processing daemon
     Loaded: loaded (/usr/lib/systemd/system/cron.service; enabled; preset: enabled)
     Active: active (running) since Wed 2026-12-23 01:17:14 UTC; 1s ago
 Invocation: f28d43a5d6174eeba597bd7f85c0fe31
       Docs: man:cron(8)
   Main PID: 81 (cron)
        CPU: 6ms
     CGroup: /system.slice/cron.service
             └─81 /usr/sbin/cron -f -P

Dec 23 01:17:14 sparkbox systemd[1]: Started cron.service - Regular background program proces…aemon.
Dec 23 01:17:14 sparkbox (cron)[81]: cron.service: Referenced but unset environment variable …A_OPTS
Dec 23 01:17:14 sparkbox cron[81]: (CRON) INFO (pidfile fd = 3)
Dec 23 01:17:14 sparkbox cron[81]: (CRON) INFO (Running @reboot jobs)
Hint: Some lines were ellipsized, use -l to show in full.
$ systemctl is-enabled cron
enabled
```

Three lines matter most. `Loaded` says where the unit file is and whether the service starts at boot (`enabled`). `Active` says whether it's running **now**. The last lines are its latest log entries.

| Command | Does |
|---|---|
| `systemctl status X` | state, main process, latest log lines |
| `sudo systemctl start X`, `stop X`, `restart X` | now, until the next boot |
| `sudo systemctl reload X` | read the settings again without stopping, if it can |
| `sudo systemctl enable X`, `disable X` | at every boot, from now on |
| `sudo systemctl enable --now X` | both at once |
| `systemctl --failed` | everything that failed |
| `systemctl cat X` | show the unit file |

> [!PITFALL]
> `start` and `enable` are separate. A service you started but never enabled works well until the next restart, usually months later. Always ask both questions: is it running, and will it come back?

## Step 2: a program to run

Save this in `~/status` as `statuspage.py`. It's a small web server in plain Python, and it listens on `127.0.0.1`, so only this machine can reach it:

```python
"""statuspage.py - a one-page status report for this machine, on http://127.0.0.1:8080/"""
import json
import os
import shutil
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))


def facts():
    disk = shutil.disk_usage("/")
    with open("/proc/uptime") as f:
        up = float(f.read().split()[0])
    return {"host": os.uname().nodename, "load": os.getloadavg()[0],
            "disk_used_percent": round(100 * disk.used / disk.total), "up_minutes": int(up // 60),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.reply(200, "application/json", json.dumps({"status": "ok"}))
        elif self.path == "/":
            rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in facts().items())
            self.reply(200, "text/html; charset=utf-8", f"<!doctype html><title>Status</title><table>{rows}</table>")
        else:
            self.reply(404, "text/plain", "not found")

    def reply(self, status, kind, text):
        body = (text + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


print(f"listening on port {PORT}", flush=True)
ThreadingHTTPServer(("127.0.0.1", PORT), Page).serve_forever()
```

Run it by hand before you make it a service. If it doesn't work here, systemd won't fix it:

```text
$ cd ~/status
$ python3 statuspage.py > try.log 2>&1 &
$ sleep 1; curl -s http://127.0.0.1:8080/health
{"status": "ok"}
$ kill %1; wait; cat try.log
listening on port 8080
127.0.0.1 - - [23/Dec/2026 01:17:17] "GET /health HTTP/1.1" 200 -
```

## Step 3: a user and a place

The service gets its own **system user**, with no home folder, no password and no shell to log in with. If somebody breaks into the program, that's all they get. The program goes into `/opt`, owned by root, so the service can read its own code but can't change it:

```text
$ sudo useradd --system --no-create-home --shell /usr/sbin/nologin statuspage
$ sudo install -D -m 644 statuspage.py /opt/statuspage/statuspage.py
$ ls -l /opt/statuspage
total 4
-rw-r--r-- 1 root root 1475 Dec 23 01:17 statuspage.py
```

`install` copies a file, makes the folder (`-D`) and sets the mode (`-m`) in one go.

## Step 4: the unit file

A unit file tells systemd what to run and how. Yours go in `/etc/systemd/system`; those that come with packages are in `/usr/lib/systemd/system`, and you leave them alone. Save this as `statuspage.service`:

```ini
[Unit]
Description=Status page for this machine
After=network.target

[Service]
User=statuspage
ExecStart=/usr/bin/python3 /opt/statuspage/statuspage.py
Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

| Line | Meaning |
|---|---|
| `After=` | start order: not before the network is set up |
| `User=` | who it runs as. Without this line it's **root** |
| `ExecStart=` | the command, with its full path. It isn't run by a shell, so no pipes and no `>` |
| `Restart=on-failure` | start it again if it crashes, but not if you stop it |
| `RestartSec=2` | wait two seconds first |
| `WantedBy=` | when to start it once enabled. `multi-user.target` is the normal running state |

After any change to a unit file, systemd has to read it again: `daemon-reload`.

```text
$ sudo cp statuspage.service /etc/systemd/system/
$ sudo systemctl daemon-reload
$ sudo systemctl enable --now statuspage
Created symlink '/etc/systemd/system/multi-user.target.wants/statuspage.service' → '/etc/systemd/system/statuspage.service'.
$ sleep 1; curl -s http://127.0.0.1:8080/health
{"status": "ok"}
$ ps -o user,pid,args -p "$(systemctl show -P MainPID statuspage)"
USER         PID COMMAND
statusp+     426 /usr/bin/python3 /opt/statuspage/statuspage.py
```

## Step 5: crash it

Kill the process the hard way and see what happens:

```text
$ sudo systemctl kill --signal=KILL statuspage
$ systemctl is-active statuspage
activating
$ sleep 3
$ systemctl is-active statuspage
active
$ journalctl -u statuspage --no-pager -o cat | tail -n 6
statuspage.service: Killed unit cgroup '/system.slice/statuspage.service' with SIGKILL on client request.
statuspage.service: Main process exited, code=killed, status=9/KILL
statuspage.service: Failed with result 'signal'.
statuspage.service: Scheduled restart job, restart counter is at 1.
Started statuspage.service - Status page for this machine.
listening on port 8080
```

Two seconds later it's back, and the journal has the whole story. Everything a service prints ends up there. The options you'll need most:

| Command | Shows |
|---|---|
| `journalctl -u X -n 50` | the last 50 lines of one service |
| `journalctl -u X -f` | new lines as they arrive (Ctrl+C to stop) |
| `journalctl -u X --since '10 min ago'` | a stretch of time |
| `journalctl -u X -p err` | only errors |

On a normal server, use `sudo` or be in the group `adm` to see everything.

## Step 6: when it won't start

Break it on purpose, with a typo in the path:

```text
$ sudo sed -i 's#/opt/statuspage/statuspage.py#/opt/statuspage/statuspge.py#' /etc/systemd/system/statuspage.service
$ sudo systemctl daemon-reload
$ sudo systemctl restart statuspage; echo "status $?"
status 0
$ sleep 1
$ systemctl status statuspage --no-pager | head -n 7
● statuspage.service - Status page for this machine
     Loaded: loaded (/etc/systemd/system/statuspage.service; enabled; preset: enabled)
     Active: activating (auto-restart) (Result: exit-code) since Wed 2026-12-23 01:17:24 UTC; 1s ago
 Invocation: c0cb0585347f4e04b0334fd06c7749c5
    Process: 565 ExecStart=/usr/bin/python3 /opt/statuspage/statuspge.py (code=exited, status=2)
   Main PID: 565 (code=exited, status=2)
        CPU: 23ms
$ journalctl -u statuspage --no-pager -o cat -n 40 | grep python3 | tail -n 1
/usr/bin/python3: can't open file '/opt/statuspage/statuspge.py': [Errno 2] No such file or directory
```

`systemctl restart` said nothing, because the program did start, and only then failed. That's why you always look at the status afterwards. Work in this order:

1. `systemctl status X`: the exit code. `203/EXEC` means the program in `ExecStart` wasn't found or may not be run; `217/USER` means the user doesn't exist. Other numbers come from the program itself.
2. `journalctl -u X -n 50`: what it said before it died. Here, a file that isn't there.
3. Run the same command by hand **as the same user**: `sudo -u statuspage /usr/bin/python3 /opt/...`. It often shows a permission problem at once.
4. `systemd-analyze verify FILE` checks a unit file for mistakes.

```text
$ sudo cp statuspage.service /etc/systemd/system/
$ sudo systemctl daemon-reload
$ sudo systemctl restart statuspage
$ sleep 1; systemctl is-active statuspage
active
```

## Step 7: lock it down

A program that shows the disk use doesn't need to read home folders, write anywhere, or load kernel modules. systemd can take all of that away. `systemd-run` tries settings on a single command, so you can see what they do:

```text
$ sudo systemd-run --quiet --pipe bash -c 'ls /home; touch /etc/test && echo "wrote to /etc"'
ubuntu
wrote to /etc
$ sudo rm /etc/test
$ sudo systemd-run --quiet --pipe -p ProtectHome=yes -p ProtectSystem=strict bash -c 'ls /home; touch /etc/test && echo "wrote to /etc"'
touch: cannot touch '/etc/test': Read-only file system
```

Even as root, the second command finds `/home` empty and `/etc` read-only. Here's the full unit:

```ini
[Unit]
Description=Status page for this machine
After=network.target

[Service]
User=statuspage
ExecStart=/usr/bin/python3 /opt/statuspage/statuspage.py
Restart=on-failure
RestartSec=2

# What it may touch
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6
RestrictNamespaces=yes
LockPersonality=yes
CapabilityBoundingSet=
SystemCallFilter=@system-service
UMask=0077

# What it may use
MemoryMax=100M
TasksMax=50

[Install]
WantedBy=multi-user.target
```

| Setting | Takes away |
|---|---|
| `NoNewPrivileges` | gaining rights through setuid programs such as `sudo` |
| `ProtectSystem=strict` | writing anywhere. Allow single folders with `ReadWritePaths=` or `StateDirectory=` |
| `ProtectHome`, `PrivateTmp`, `PrivateDevices` | home folders, other programs' temporary files, disks and devices |
| `ProtectKernel...`, `ProtectControlGroups` | changing kernel settings |
| `RestrictAddressFamilies` | every kind of connection except normal networking |
| `CapabilityBoundingSet=` | (empty) all of root's special powers |
| `SystemCallFilter=@system-service` | kernel calls that ordinary services never use |
| `MemoryMax`, `TasksMax` | using up the whole machine |

```text
$ systemd-analyze security statuspage | tail -n 1
→ Overall exposure level for statuspage.service: 9.2 UNSAFE :-{
$ sudo cp statuspage.service /etc/systemd/system/
$ sudo systemctl daemon-reload
$ sudo systemctl restart statuspage
$ sleep 1; curl -s http://127.0.0.1:8080/health
{"status": "ok"}
$ systemd-analyze security statuspage | tail -n 1
→ Overall exposure level for statuspage.service: 2.4 OK :-)
```

The score runs from 10 (no limits) down to 0. Don't chase the number. Add the settings a few at a time, restart, and test. If something breaks, the log shows which access was refused.

## Step 8: a job every night

Scheduled work takes two units: a **service** that does the job once, and a **timer** with the same name that starts it. `Type=oneshot` means "runs, then ends":

```ini
[Unit]
Description=Back up /srv/www

[Service]
Type=oneshot
ExecStart=/usr/local/bin/keep.sh -n 7 /srv/www /var/backups/www
```

```ini
[Unit]
Description=Back up /srv/www every night

[Timer]
OnCalendar=*-*-* 02:00:00
RandomizedDelaySec=15min
Persistent=true

[Install]
WantedBy=timers.target
```

- `OnCalendar=*-*-* 02:00:00` is every year, month and day at two o'clock.
- `RandomizedDelaySec` adds up to 15 minutes, so a hundred servers don't all start at the same second.
- `Persistent=true` catches up after boot if the machine was off at two.

`systemd-analyze` tells you what a calendar line means and when it's next due, so check before you trust it:

```text
$ systemd-analyze calendar 'Mon..Fri 09:30' '*:0/15'
  Original form: Mon..Fri 09:30
Normalized form: Mon..Fri *-*-* 09:30:00
    Next elapse: Wed 2026-12-23 09:30:00 UTC
       From now: 8h left

  Original form: *:0/15
Normalized form: *-*-* *:00/15:00
    Next elapse: Wed 2026-12-23 01:30:00 UTC
       From now: 12min left
```

Install the pair and the script from LX5. You **enable the timer**, not the service, and test the job by starting the service yourself:

```text
$ sudo install -m 755 keep.sh /usr/local/bin/keep.sh
$ sudo mkdir -p /srv/www && echo '<h1>Spark Garage</h1>' | sudo tee /srv/www/index.html
<h1>Spark Garage</h1>
$ sudo cp keep-site.service keep-site.timer /etc/systemd/system/
$ sudo systemctl daemon-reload
$ sudo systemctl enable --now keep-site.timer
Created symlink '/etc/systemd/system/timers.target.wants/keep-site.timer' → '/etc/systemd/system/keep-site.timer'.
$ sudo systemctl start keep-site.service
$ journalctl -u keep-site --no-pager -o cat
Starting keep-site.service - Back up /srv/www...
2026-12-23 01:17:31  saved /var/backups/www/www-20261223-011731.tar.gz (4.0K)
keep-site.service: Deactivated successfully.
Finished keep-site.service - Back up /srv/www.
$ systemctl list-timers keep-site.timer
NEXT                         LEFT LAST PASSED UNIT            ACTIVATES
Wed 2026-12-23 02:01:59 UTC 44min -         - keep-site.timer keep-site.service

1 timers listed.
Pass --all to see loaded but inactive timers, too.
```

### And cron?

**cron** is older and still everywhere, so you need to be able to read it. `crontab -e` edits your own jobs, and system jobs are in `/etc/cron.d`. Five fields, then the command:

```text
┌ minute  ┌ hour  ┌ day of month  ┌ month  ┌ day of week (0 = Sunday)
0         2       *               *        *    /usr/local/bin/keep.sh /srv/www /var/backups/www
```

For anything that matters, a timer is the better choice. Its output is in the journal, it can't overlap with itself, it catches up on missed runs, and you can lock it down as you did the status page. A cron job runs with a very short `PATH`, which is why commands that work in your shell sometimes fail there. The [scheduled tasks lab](/labs/linux-scheduled-tasks) audits both.

## Practice

**1.** Which services failed on this machine, and which timer fires next?

:::solution
```text
$ systemctl --failed
  UNIT                    LOAD   ACTIVE SUB    DESCRIPTION
● run-p712-i59431.service loaded failed failed [systemd-run] /usr/bin/bash -c "ls /home; touch /etc…

Legend: LOAD   → Reflects whether the unit definition was properly loaded.
        ACTIVE → The high-level unit activation state, i.e. generalization of SUB.
        SUB    → The low-level unit activation state, values depend on unit type.

1 loaded units listed.
$ systemctl list-timers | head -n 2
NEXT                            LEFT LAST PASSED UNIT                         ACTIVATES
Wed 2026-12-23 01:32:13 UTC    14min -         - systemd-tmpfiles-clean.timer systemd-tmpfiles-clean.service
```

Do this first on any machine you don't know.
:::

**2.** Write an `OnCalendar` line for the first day of every month at 06:30, and check it.

:::solution
```text
$ systemd-analyze calendar '*-*-01 06:30'
  Original form: *-*-01 06:30
Normalized form: *-*-01 06:30:00
    Next elapse: Fri 2027-01-01 06:30:00 UTC
       From now: 1 week 2 days left
```
:::

**3.** Change the status page to port 8081 without editing the unit file in `/etc/systemd/system`.

:::hint
The program reads `PORT` from its environment. `sudo systemctl edit statuspage` opens an extra file for your additions, called a drop-in.
:::

:::solution
`systemctl edit` saves what you type in the drop-in folder. This does the same without an editor:

```text
$ sudo mkdir -p /etc/systemd/system/statuspage.service.d
$ printf '[Service]\nEnvironment=PORT=8081\n' | sudo tee /etc/systemd/system/statuspage.service.d/override.conf
[Service]
Environment=PORT=8081
$ sudo systemctl daemon-reload && sudo systemctl restart statuspage
$ sleep 1; curl -s http://127.0.0.1:8081/health
{"status": "ok"}
```

Use drop-ins to change services that came from a package. An update replaces the package's file but leaves yours alone. `sudo systemctl revert statuspage` removes the drop-in.
:::

## Project solution

> [!PROJECT]
> Write `install.sh`, which sets up the user, the program, the locked-down service and the nightly backup on a fresh machine, and can be run again after a change. Then write `check.sh`. It should prove that the page answers, runs as its own user, starts at boot, comes back after a crash and can't be reached from outside, and that the backup works.

:::hint
`systemctl show -P MainPID statuspage` prints one property, ready for a script. The machine's own network address is the first word of `hostname -I`; the page shouldn't answer there.
:::

:::solution Project solution
`install.sh`, next to the files from this lesson:

```bash
#!/bin/bash
# install.sh - set up the status page and the nightly backup: sudo bash install.sh
# Safe to run again after you change a file here.
set -euo pipefail
[[ $(id -u) -eq 0 ]] || { echo "run this with sudo" >&2; exit 1; }
cd "$(dirname "$0")"

id statuspage > /dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin statuspage
install -D -m 644 statuspage.py /opt/statuspage/statuspage.py
install -m 755 keep.sh /usr/local/bin/keep.sh
install -m 644 statuspage.service keep-site.service keep-site.timer /etc/systemd/system/
mkdir -p /srv/www
[[ -e /srv/www/index.html ]] || echo '<h1>Spark Garage</h1>' > /srv/www/index.html

systemctl daemon-reload
systemctl enable --quiet statuspage.service keep-site.timer
systemctl restart statuspage.service keep-site.timer
echo "installed"
```

`check.sh`:

```bash
#!/bin/bash
# check.sh - does the machine behave as planned? sudo bash check.sh
bad=0
ok() { if "${@:2}" > /dev/null 2>&1; then echo "ok    $1"; else echo "FAIL  $1"; bad=1; fi; }
not() { ! "$@"; }
prop() { systemctl show -P "$2" "$1"; }
healthy() { curl -fsS --retry 10 --retry-connrefused --retry-delay 1 http://127.0.0.1:8080/health | grep -q '"ok"'; }

ok 'the page answers'                        healthy
ok 'it runs as its own user'                 test "$(ps -o user= -p "$(prop statuspage MainPID)")" = statuspage
ok 'it starts at boot'                       systemctl is-enabled statuspage
before=$(prop statuspage MainPID)
systemctl kill --signal=KILL statuspage
sleep 3
ok 'it comes back after a crash'             healthy
ok 'as a new process'                        test "$(prop statuspage MainPID)" != "$before"
ok 'only this machine can reach it'          not curl -fsS --max-time 2 "http://$(hostname -I | cut -d' ' -f1):8080/health"
ok 'the backup timer is waiting'             systemctl is-active keep-site.timer
ok 'the backup job runs'                     systemctl start keep-site.service
ok 'and leaves an archive that opens'        tar -tzf "$(find /var/backups/www -name '*.tar.gz' | sort | tail -n 1)"
if [[ $bad -eq 0 ]]; then echo 'all checks passed'; else exit 1; fi
```

```text
$ sudo bash install.sh
installed
$ sudo bash check.sh
ok    the page answers
ok    it runs as its own user
ok    it starts at boot
ok    it comes back after a crash
ok    as a new process
ok    only this machine can reach it
ok    the backup timer is waiting
ok    the backup job runs
ok    and leaves an archive that opens
all checks passed
```

`install.sh` uses `restart`, not `start`: after a change, `start` would leave the old version running. And the check doesn't trust `active (running)`. It asks the page itself, because a program can be running and still be broken.
:::

## Quick reference

| Job | Command |
|---|---|
| running? starts at boot? | `systemctl status X`, `systemctl is-enabled X` |
| start now and at boot | `sudo systemctl enable --now X` |
| after editing a unit | `sudo systemctl daemon-reload && sudo systemctl restart X` |
| its log, live | `journalctl -u X -n 50`, `journalctl -u X -f` |
| anything broken? | `systemctl --failed` |
| change a packaged service | `sudo systemctl edit X` |
| what's scheduled | `systemctl list-timers`, `crontab -l`, `ls /etc/cron.d` |
| check a time | `systemd-analyze calendar '...'` |
| how exposed is it | `systemd-analyze security X` |

## Self-check

1. A service runs well, but after a restart of the machine it's gone. What was forgotten?

:::answer
`systemctl enable`. `start` only starts it now. `enable --now` does both.
:::

2. You changed a unit file and restarted the service, but nothing is different. Why?

:::answer
systemd still has the old file in memory. Run `sudo systemctl daemon-reload` first, then restart. `systemctl status` warns about this too.
:::

3. Why does the status page get its own user?

:::answer
If someone takes over the program, they have only that user's rights: no login, no home folder, no files of anyone else. As root, they'd have the whole machine.
:::

4. Which unit do you enable for a nightly job, the service or the timer?

:::answer
The timer. It starts the service at the right time. Start the service by hand only to test it.
:::

## Checkpoint

Your programs now run by themselves, and you know where to look when they don't. The [services lab](/labs/linux-admin-services) has a website that's down. Next, [LX7](/tracks/linux-foundations/lx07-disks-packages-updates) looks at what's under everything: disks, and the software on them.
