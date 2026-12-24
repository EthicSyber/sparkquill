---
title: Timers and cron
group: The system
summary: systemd timers and calendar expressions, cron lines and their traps, one-off jobs, and jobs that must never run twice at once.
---
## A timer

Two files with the same name: the `.service` says what, and the `.timer` when.

```ini
# /etc/systemd/system/backup.timer
[Timer]
OnCalendar=*-*-* 02:30
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

Enable the **timer**, not the service: `systemctl enable --now backup.timer`. `Persistent=true` makes up for a run that was missed while the machine was off.

```text
$ systemd-analyze calendar 'Mon..Fri *-*-* 08..18:00/15' --iterations=2
  Original form: Mon..Fri *-*-* 08..18:00/15
Normalized form: Mon..Fri *-*-* 08..18:00/15:00
    Next elapse: Fri 2026-12-25 08:00:00 UTC
       From now: 12h left
   Iteration #2: Fri 2026-12-25 08:15:00 UTC
       From now: 12h left
$ systemctl list-timers --no-pager | head -3 | cut -c 1-99
NEXT                            LEFT LAST PASSED UNIT                         ACTIVATES
Thu 2026-12-24 19:42:17 UTC     8min -         - systemd-tmpfiles-clean.timer systemd-tmpfiles-clea
Fri 2026-12-25 00:00:00 UTC 4h 25min -         - dpkg-db-backup.timer         dpkg-db-backup.servic
```

| Expression | When |
|---|---|
| `hourly`, `daily`, `weekly` | at the start of each |
| `*:0/10` | every ten minutes |
| `Sat *-*-1..7 04:00` | the first Saturday of the month |
| `*-*-* 02:30 UTC` | always in this time zone |
| `OnBootSec=5min`, `OnUnitActiveSec=1h` | after the start, and after the last run |

## cron

```text
# min hour day month weekday  command
30 2 * * *        /usr/local/bin/backup
*/10 8-18 * * 1-5 /usr/local/bin/check
@reboot           /usr/local/bin/hello
```

`crontab -e` changes yours, and `sudo crontab -u www-data -l` shows those of others. `/etc/crontab` and `/etc/cron.d/` have one more field: the user.

The traps:

- cron has a short `PATH` and doesn't read your `.bashrc`. Write full paths.
- `%` means a new line. Write `\%`.
- If day **and** weekday are both set, it runs when **either** fits.
- Output goes to local mail, which nobody reads. Send it to the journal: `cmd 2>&1 | logger -t backup`.
- A file in `/etc/cron.daily` mustn't have a dot in its name, or it's skipped.

## Which one?

A timer, unless there's a reason against it. You get the log for free, limits, a sandbox, `Persistent`, and never two runs at once. For cron you need `flock -n /run/lock/backup cmd` for the last one.

## Once

```text
$ sudo systemd-run --on-active=1h --unit=later /usr/bin/true
Running timer as unit: later.timer
Will run service as unit: later.service
$ systemctl list-timers later.timer --no-pager | sed -n '1,2p' | cut -c 1-99
NEXT                         LEFT LAST PASSED UNIT        ACTIVATES
Thu 2026-12-24 20:34:04 UTC 59min -         - later.timer later.service
$ sudo systemctl stop later.timer
```
