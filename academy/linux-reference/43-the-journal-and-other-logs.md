---
title: The journal and other logs
group: The system
summary: journalctl filters, reading by time and unit, JSON output, how much is kept, the files in /var/log, logrotate, writing your own messages, and dmesg.
---
```text
$ logger -t demo -p user.warning "disk almost full"
$ journalctl -t demo -n 1 --no-pager -o short-iso
2026-12-24T19:34:07+00:00 sparkbox demo[1591]: disk almost full
$ journalctl -t demo -n 1 --no-pager -o json | jq -c '{PRIORITY, _UID, SYSLOG_IDENTIFIER, MESSAGE}'
{"PRIORITY":"4","_UID":"1000","SYSLOG_IDENTIFIER":"demo","MESSAGE":"disk almost full"}
```

| Option | Shows |
|---|---|
| `-u ssh`, `-t sudo` | a unit, a program |
| `-b`, `-b -1`, `--list-boots` | since the start, the start before, all of them |
| `-S '1 hour ago' -U 10:30` | a stretch of time |
| `-p err`, `-p warning..alert` | how serious |
| `-k` | only the kernel, like `dmesg` |
| `-f`, `-n 50`, `-r` | follow, the last 50, newest first |
| `-g 'timed? out'` | messages that fit an expression |
| `_PID=812`, `_UID=1000`, `_COMM=sshd` | by field |
| `-x` | with explanations |

Fields that start with `_` come from systemd itself. A program can write any `MESSAGE` it likes, but it can't fake its `_UID`.

## How much is kept?

```text
$ journalctl --disk-usage
Archived and active journals take up 16M in the file system.
```

`/etc/systemd/journald.conf.d/size.conf` with `[Journal]`, `SystemMaxUse=1G` and `MaxRetentionSec=3month` sets the limits. `sudo journalctl --vacuum-size=500M` clears now. If `/var/log/journal` doesn't exist, the journal is lost at every restart (with `Storage=auto`).

## Files in `/var/log`

| File | What's in it (Ubuntu and Debian) |
|---|---|
| `auth.log` | logins, `sudo`, SSH |
| `syslog` | nearly everything |
| `kern.log` | the kernel |
| `dpkg.log`, `apt/history.log` | what was installed, and when |
| `nginx/access.log` | requests to the web server |

Red Hat and Fedora call them `secure` and `messages`.

## logrotate

```text
/var/log/app/*.log {
    weekly
    rotate 8
    compress
    delaycompress
    missingok
    notifempty
    create 0640 app adm
    postrotate
        systemctl kill -s HUP app
    endscript
}
```

`sudo logrotate -d /etc/logrotate.d/app` only says what it would do. If a program keeps writing into the old file, it hasn't been told to open the new one. That's what `postrotate` is for.

> [!PITFALL]
> Whoever becomes root can change every log on the machine. Send a copy to another one, with `rsyslog` or `systemd-journal-upload`.
