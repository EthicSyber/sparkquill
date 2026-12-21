---
title: How to schedule a script
group: How to
summary: Running a Python script every day or hour with cron, launchd on macOS, Task Scheduler on Windows, or from Python itself, plus logging so you know it ran.
---
## Make the script schedule-friendly first

- Use **absolute paths**: schedulers don't start in your project folder. Build paths from `Path(__file__).parent`.
- Run it with the **venv's Python** (`/path/to/project/.venv/bin/python`), not plain `python`.
- **Log to a file** (see [argparse and logging](/python-reference/argparse-and-logging)), since nobody sees the console.
- Exit non-zero on failure.

## Linux and macOS: cron

```bash
crontab -e
```

```text
# min hour day month weekday  command
0 8 * * 1-5  /Users/me/report/.venv/bin/python /Users/me/report/daily.py >> /Users/me/report/cron.log 2>&1
*/15 * * * * /usr/bin/env bash -lc 'cd ~/watch && .venv/bin/python check.py'
```

| Field | Range |
|---|---|
| minute | 0–59 |
| hour | 0–23 |
| day of month | 1–31 |
| month | 1–12 |
| weekday | 0–7 (0 and 7 are Sunday) |

`*/15` means every 15; `1-5` Monday to Friday. [crontab.guru](https://crontab.guru) explains any expression.

## macOS: launchd (recommended there)

Save as `~/Library/LaunchAgents/com.me.dailyreport.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.me.dailyreport</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/me/report/.venv/bin/python</string>
    <string>/Users/me/report/daily.py</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/Users/me/report/out.log</string>
  <key>StandardErrorPath</key><string>/Users/me/report/err.log</string>
</dict>
</plist>
```

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.me.dailyreport.plist
launchctl kickstart gui/$(id -u)/com.me.dailyreport      # run it now to test
```

Unlike cron, launchd runs a missed job when the Mac wakes up.

## Windows: Task Scheduler

```powershell
schtasks /Create /TN "DailyReport" /SC DAILY /ST 08:00 `
  /TR "C:\Users\me\report\.venv\Scripts\python.exe C:\Users\me\report\daily.py"
schtasks /Run /TN "DailyReport"
```

Practise each one in the Terminal Labs: [cron](/labs/linux-scheduled-tasks), [launchd](/labs/macos-launchd-scheduling) and [Task Scheduler](/labs/windows-task-scheduler).

## From inside Python

For a long-running process (a bot, a watcher) rather than a one-shot script:

```python
import time, logging
from datetime import datetime

def job():
    logging.info("running at %s", datetime.now())

while True:
    job()
    time.sleep(3600)            # every hour
```

The third-party `schedule` and `APScheduler` packages add "every Monday at 08:00" rules. For servers, prefer the OS scheduler or a systemd timer, so the job survives reboots.
