---
title: "P8: Daily report automation"
group: "Part 3: Building services"
summary: Automate a daily report: gather data, summarize it with pandas, render an HTML email, send it, log everything, and run it on a schedule.
status: outline
---
## What this module will cover

- Loading CSV and Excel files with pandas, cleaning and grouping
- Rendering an HTML report with a small template
- Sending email with `smtplib` and an app password kept in the environment
- Logging to a rotating file, and exit codes for failures
- Scheduling with cron, launchd or Task Scheduler

## Project

**Morning sales report**: every weekday at 08:00, read yesterday's sales export, compute totals and top products, and email a tidy summary with a chart attached.

References: [pandas](/python-reference/pandas), [how to schedule a script](/python-reference/how-to-schedule-a-script), [argparse and logging](/python-reference/argparse-and-logging).
