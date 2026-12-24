---
title: systemd services
group: The system
summary: systemctl, writing a unit, types and restarts, changing a packaged unit the right way, sandboxing, start order, and finding out why a service fails.
---
| Command | Does |
|---|---|
| `systemctl status U` | state, processes, last messages |
| `systemctl start`, `stop`, `restart`, `reload` | now |
| `systemctl enable --now U`, `disable --now U` | now, and at every start |
| `systemctl mask U` | nobody can start it |
| `systemctl cat U`, `systemctl show U -p Restart` | the files, and the values in force |
| `systemctl edit U` | your changes, in a file of their own |
| `systemctl daemon-reload` | after you've changed a unit file by hand |
| `systemctl list-dependencies U` | what it needs |

## A unit

```text
$ sudo tee /etc/systemd/system/hello.service > /dev/null <<'END'
> [Unit]
> Description=Say hello on port 8000
> After=network-online.target
> Wants=network-online.target
> 
> [Service]
> ExecStart=/usr/bin/python3 -m http.server 8000 --directory /srv
> DynamicUser=yes
> Restart=on-failure
> RestartSec=2
> 
> [Install]
> WantedBy=multi-user.target
> END
$ sudo systemctl daemon-reload && sudo systemctl enable --now hello
Created symlink '/etc/systemd/system/multi-user.target.wants/hello.service' → '/etc/systemd/system/hello.service'.
$ systemctl is-active hello; systemctl show hello -p MainPID,User,Restart
active
Restart=on-failure
MainPID=2364
User=hello
```

| `Type=` | It counts as started when... |
|---|---|
| `simple` | the process has been created |
| `exec` | the program has really been started. Better than `simple` |
| `notify` | the program says that it's ready |
| `oneshot` | it has ended. For scripts, with `RemainAfterExit=yes` if it should stay "active" |
| `forking` | the first process ends and leaves another behind. For old daemons |

`Restart=on-failure` restarts after a crash, and `always` also after a normal end. After five starts in ten seconds, systemd gives up. `StartLimitIntervalSec=` and `StartLimitBurst=` in `[Unit]` change that.

## Changing a unit from a package

Never change files in `/usr/lib/systemd/system`. The next update writes over them. `sudo systemctl edit U` makes a small file in `/etc/systemd/system/U.d/`, and only what's in there changes:

```text
$ sudo mkdir -p /etc/systemd/system/hello.service.d
$ printf '[Service]\nExecStart=\nExecStart=/usr/bin/python3 -m http.server 8001 --directory /srv\nMemoryMax=100M\n' | sudo tee /etc/systemd/system/hello.service.d/port.conf > /dev/null
$ sudo systemctl daemon-reload && sudo systemctl restart hello
$ systemctl cat hello | grep -E '^# /|ExecStart|Memory'
# /etc/systemd/system/hello.service
ExecStart=/usr/bin/python3 -m http.server 8000 --directory /srv
# /etc/systemd/system/hello.service.d/port.conf
ExecStart=
ExecStart=/usr/bin/python3 -m http.server 8001 --directory /srv
MemoryMax=100M
```

`ExecStart=` is a list. The empty line clears it first. Without it, there would be two.

## Sandboxing

```ini
[Service]
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
StateDirectory=hello
CapabilityBoundingSet=
SystemCallFilter=@system-service
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
```

```text
$ systemd-analyze security hello.service --no-pager | tail -1
→ Overall exposure level for hello.service: 8.2 EXPOSED :-(
```

Add one line at a time and test. The list shows what's still open.

## It doesn't start

```text
$ printf '[Service]\nExecStart=/usr/bin/pyhton3 x\n' | sudo tee /etc/systemd/system/oops.service > /dev/null
$ sudo systemctl start oops; systemctl status oops --no-pager | sed -n '3,8p' | cut -c 1-99
     Active: failed (Result: exit-code) since Thu 2026-12-24 19:40:32 UTC; 115ms ago
   Duration: 220ms
 Invocation: 89694f4b64c94043bfeefc63fa915f53
    Process: 2463 ExecStart=/usr/bin/pyhton3 x (code=exited, status=203/EXEC)
   Main PID: 2463 (code=exited, status=203/EXEC)
   Mem peak: 1.7M
$ systemd-analyze verify /etc/systemd/system/oops.service 2>&1 | head -3
oops.service: Command /usr/bin/pyhton3 is not executable: No such file or directory
```

| `status=` | Usually means |
|---|---|
| `203/EXEC` | the program isn't there, isn't executable, or its `#!` line is wrong |
| `200/CHDIR` | `WorkingDirectory=` doesn't exist |
| `217/USER` | the user doesn't exist |
| `226/NAMESPACE` | a path in the sandbox settings doesn't exist |
| `code=killed, signal=KILL` | often memory: `journalctl -k \| grep -i oom` |

Then read `journalctl -u oops -b`, and run the command by hand as the same user: `sudo systemd-run --pty -p User=www-data cmd`.

`systemd-analyze blame` and `critical-chain` show what makes the start of the machine slow.

```text
$ sudo systemctl disable --now hello 2>/dev/null; sudo rm -r /etc/systemd/system/{hello,oops}.service /etc/systemd/system/hello.service.d; sudo systemctl daemon-reload; sudo systemctl reset-failed
```
