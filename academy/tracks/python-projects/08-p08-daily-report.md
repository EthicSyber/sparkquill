---
title: "P8: Daily report automation"
group: "Part 3: Building services"
summary: Automate a daily report: gather data, summarize it with pandas, render an HTML email, send it, log everything, and run it on a schedule.
decks: [python]
labs: [python-data-drills, linux-scheduled-tasks]
---
## What you'll build

`morning_report`, a script that runs by itself every weekday at 08:00, reads yesterday's sales export, and emails a short summary:

```text
Subject: Sales for Mon 21 Dec 2026: £12,525.00 (+18.9% on the day before)

Orders: 87   Revenue: £12,525.00   Average order: £143.97

Top products
  Monitor        £6,723.00
  Headset        £2,403.00
  Desk lamp        £945.00
  Keyboard         £944.00
  Webcam           £885.00

Revenue by region
  North          £3,589.00
  East           £3,262.00
  West           £3,210.00
  South          £2,464.00
```

The email has a plain-text part, an HTML part that looks like the summary above, and the day's per-product totals attached as CSV. Every run is logged, and failures exit with a non-zero code so the scheduler can tell.

## What you'll learn

- Loading and cleaning CSV data with pandas; grouping and comparing days
- Rendering HTML safely from data
- Building a multi-part email with `email.message.EmailMessage`, and sending it with `smtplib`
- Keeping SMTP passwords out of code
- Logging to a rotating file
- A `--dry-run` that writes the email to disk instead of sending it
- Scheduling with cron, launchd or Task Scheduler

## Step 1: the data

The shop exports one CSV a day, `sales-YYYY-MM-DD.csv`:

```text
order_id,time,product,region,quantity,unit_price
1001,2026-12-21T08:14:03,Headset,North,1,89.00
1002,2026-12-21T08:20:41,Keyboard,South,2,59.00
```

```python
import pandas as pd

df = pd.read_csv(path, parse_dates=["time"])
df = df.dropna(subset=["product", "quantity", "unit_price"])
df = df[df["quantity"] > 0]
df["revenue"] = df["quantity"] * df["unit_price"]

summary = {
    "orders": df["order_id"].nunique(),
    "revenue": df["revenue"].sum(),
}
top = df.groupby("product")["revenue"].sum().sort_values(ascending=False).head(5)
regions = df.groupby("region")["revenue"].sum().sort_values(ascending=False)
```

Real exports are messy: blank rows, refunds as negative quantities, a header repeated halfway down. Decide what "clean" means, filter to it, and log how many rows you dropped, so a sudden jump in dropped rows is visible. See [pandas](/python-reference/pandas).

## Step 2: compare with the day before

A number alone means little; "+12% on yesterday" means something. Load the previous day's file if it exists, compute its revenue, and show the change. If it's missing (Monday after a holiday), just leave the comparison out rather than failing.

```python
def change(today: float, before: float | None) -> str:
    if not before:
        return ""
    pct = (today - before) / before * 100
    return f" ({pct:+.1f}% on the day before)"
```

## Step 3: HTML, safely

Product names come from data, and data can contain `<`, `&` or worse. Escape everything you put into HTML:

```python
from html import escape

rows = "".join(f"<tr><td>{escape(name)}</td><td>£{value:,.2f}</td></tr>" for name, value in top.items())
```

Email clients ignore `<style>` blocks and external CSS more often than not, so keep the HTML simple, with inline styles.

## Step 4: build and send the email

```python
from email.message import EmailMessage
import smtplib, ssl

msg = EmailMessage()
msg["Subject"] = subject
msg["From"] = sender
msg["To"] = ", ".join(recipients)
msg.set_content(plain_text)                          # the plain-text part
msg.add_alternative(html, subtype="html")            # the HTML part
msg.add_attachment(csv_bytes, maintype="text", subtype="csv", filename="products.csv")

with smtplib.SMTP(host, 587, timeout=30) as smtp:
    smtp.starttls(context=ssl.create_default_context())
    smtp.login(user, password)
    smtp.send_message(msg)
```

> [!WARNING]
> Never put the SMTP password in the script. Read it from the environment (`SMTP_PASSWORD`), and use an **app password** (Gmail, Outlook and iCloud all offer them) rather than your real account password, so you can revoke it on its own. On a Mac you can also keep it in the Keychain and read it with the `keyring` package.

## Step 5: log, and fail loudly

Nobody watches a scheduled job. The log file and the exit code are how you find out what happened:

```python
import logging
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(log_dir / "morning_report.log", maxBytes=500_000, backupCount=5, encoding="utf-8")
logging.basicConfig(level=logging.INFO, handlers=[handler, logging.StreamHandler()],
                    format="%(asctime)s %(levelname)s %(message)s")
```

Wrap `main` so any unexpected error is logged with its traceback (`log.exception`) and the script exits with code 1; cron and launchd record non-zero exits, and you can have them email you. See [argparse and logging](/python-reference/argparse-and-logging).

## Step 6: schedule it

```text
# crontab -e: weekdays at 08:00
0 8 * * 1-5  /Users/me/report/.venv/bin/python /Users/me/report/morning_report.py --data /Users/me/exports
```

On a Mac, launchd is better (it runs missed jobs after sleep): the full recipe is in [how to schedule a script](/python-reference/how-to-schedule-a-script), and the [cron lab](/labs/linux-scheduled-tasks) lets you practise the syntax.

## Practice

**1.** With pandas, find the busiest hour of the day (most orders).

:::solution
```python
busiest = df.groupby(df["time"].dt.hour)["order_id"].nunique().idxmax()
print(f"busiest hour: {busiest:02d}:00")
```
:::

**2.** Why does the email have both `set_content` (plain text) and `add_alternative` (HTML)?

:::answer
`multipart/alternative` lets each email client pick the best version it can show. Plain text is the fallback for clients that block HTML, for screen readers and for spam filters, which often score HTML-only mail as suspicious.
:::

## Project solution

> [!PROJECT]
> Build `morning_report.py`:
> 1. `--data DIR` holds `sales-YYYY-MM-DD.csv` files; `--date` picks the report day (default yesterday).
> 2. Clean the data, then compute orders, revenue, average order value, top 5 products, revenue by region, and the change on the previous day's file if it exists.
> 3. Build an email with a plain-text part, an HTML part (every value escaped) and the per-product totals attached as CSV.
> 4. Send it with SMTP settings from environment variables (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `REPORT_FROM`, `REPORT_TO`), or with `--dry-run`, write it to `report-DATE.eml` instead.
> 5. Log to `morning_report.log` (rotating) and exit 1 on any failure, including a missing data file.

:::hint
Split it into pure functions you can test without email or files: `load(path) -> DataFrame`, `summarise(df, previous_revenue) -> Summary`, `render(summary) -> (plain, html)`, `build_email(...) -> EmailMessage`. Only `main` touches the network and the disk. Pass the SMTP class in as a parameter so tests can use a fake.
:::

:::solution Project solution
```python
"""morning_report: email yesterday's sales summary."""
import argparse
import logging
import os
import smtplib
import ssl
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from email.message import EmailMessage
from html import escape
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pandas as pd

log = logging.getLogger("morning_report")
COLUMNS = {"order_id", "time", "product", "region", "quantity", "unit_price"}


class ReportError(Exception):
    pass


@dataclass(frozen=True)
class Summary:
    day: date
    orders: int
    revenue: float
    previous_revenue: float | None
    top_products: list[tuple[str, float]]
    regions: list[tuple[str, float]]
    product_table: pd.DataFrame

    @property
    def average(self) -> float:
        return self.revenue / self.orders if self.orders else 0.0

    @property
    def change(self) -> str:
        if not self.previous_revenue:
            return ""
        return f" ({(self.revenue - self.previous_revenue) / self.previous_revenue * 100:+.1f}% on the day before)"


def data_file(folder: Path, day: date) -> Path:
    return folder / f"sales-{day.isoformat()}.csv"


def load(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise ReportError(f"no sales export at {path}")
    df = pd.read_csv(path)
    missing = COLUMNS - set(df.columns)
    if missing:
        raise ReportError(f"{path.name} is missing columns: {', '.join(sorted(missing))}")
    before = len(df)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df = df.dropna(subset=["order_id", "product", "region", "quantity", "unit_price"])
    df = df[(df["quantity"] > 0) & (df["unit_price"] >= 0)].copy()
    if dropped := before - len(df):
        log.warning("dropped %d of %d rows in %s (blank, refunds or bad numbers)", dropped, before, path.name)
    df["revenue"] = df["quantity"] * df["unit_price"]
    return df


def summarise(df: pd.DataFrame, day: date, previous_revenue: float | None) -> Summary:
    products = (df.groupby("product", as_index=False)
                  .agg(units=("quantity", "sum"), revenue=("revenue", "sum"))
                  .sort_values("revenue", ascending=False))
    regions = df.groupby("region")["revenue"].sum().sort_values(ascending=False)
    return Summary(
        day=day,
        orders=int(df["order_id"].nunique()),
        revenue=float(df["revenue"].sum()),
        previous_revenue=previous_revenue,
        top_products=[(str(p), float(r)) for p, r in products[["product", "revenue"]].head(5).itertuples(index=False)],
        regions=[(str(k), float(v)) for k, v in regions.items()],
        product_table=products,
    )


def pounds(value: float) -> str:
    return f"£{value:,.2f}"


def render(s: Summary) -> tuple[str, str, str]:
    subject = f"Sales for {s.day:%a %d %b %Y}: £{s.revenue:,.2f}{s.change}"
    lines = [f"Orders: {s.orders}   Revenue: £{s.revenue:,.2f}   Average order: £{s.average:,.2f}", "",
             "Top products"]
    lines += [f"  {name:<12} {pounds(value):>11}" for name, value in s.top_products]
    lines += ["", "Revenue by region"] + [f"  {name:<12} {pounds(value):>11}" for name, value in s.regions]
    plain = "\n".join(lines) + "\n"

    def table(title: str, rows: list[tuple[str, float]]) -> str:
        body = "".join(f'<tr><td style="padding:2px 12px 2px 0">{escape(n)}</td>'
                       f'<td style="text-align:right">£{v:,.2f}</td></tr>' for n, v in rows)
        return f'<h3 style="margin:16px 0 4px">{escape(title)}</h3><table>{body}</table>'

    html = (f'<div style="font-family:system-ui,sans-serif">'
            f'<p><b>Orders:</b> {s.orders} &nbsp; <b>Revenue:</b> £{s.revenue:,.2f} &nbsp; '
            f'<b>Average order:</b> £{s.average:,.2f}</p>'
            f'{table("Top products", s.top_products)}{table("Revenue by region", s.regions)}</div>')
    return subject, plain, html


def build_email(s: Summary, sender: str, recipients: list[str]) -> EmailMessage:
    subject, plain, html = render(s)
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender, ", ".join(recipients)
    msg.set_content(plain)
    msg.add_alternative(html, subtype="html")
    csv_bytes = s.product_table.to_csv(index=False, float_format="%.2f").encode("utf-8")
    msg.add_attachment(csv_bytes, maintype="text", subtype="csv", filename=f"products-{s.day}.csv")
    return msg


def send(msg: EmailMessage, env: dict, smtp_class=smtplib.SMTP) -> None:
    try:
        host, user, password = env["SMTP_HOST"], env["SMTP_USER"], env["SMTP_PASSWORD"]
    except KeyError as e:
        raise ReportError(f"set {e.args[0]} (or use --dry-run)") from None
    with smtp_class(host, int(env.get("SMTP_PORT", "587")), timeout=30) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(user, password)
        smtp.send_message(msg)


def setup_logging(folder: Path) -> None:
    handler = RotatingFileHandler(folder / "morning_report.log", maxBytes=500_000, backupCount=5, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler, logging.StreamHandler()],
                        format="%(asctime)s %(levelname)s %(message)s", force=True)


def main(argv: list[str] | None = None, env: dict | None = None, smtp_class=smtplib.SMTP) -> int:
    parser = argparse.ArgumentParser(prog="morning_report")
    parser.add_argument("--data", type=Path, required=True, help="folder with sales-YYYY-MM-DD.csv files")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today() - timedelta(days=1))
    parser.add_argument("--dry-run", action="store_true", help="write the email to a .eml file instead of sending")
    args = parser.parse_args(argv)
    env = os.environ if env is None else env

    setup_logging(args.data)
    try:
        df = load(data_file(args.data, args.date))
        previous_path = data_file(args.data, args.date - timedelta(days=1))
        previous = float(load(previous_path)["revenue"].sum()) if previous_path.exists() else None
        summary = summarise(df, args.date, previous)
        sender = env.get("REPORT_FROM", "reports@localhost")
        recipients = [a.strip() for a in env.get("REPORT_TO", "").split(",") if a.strip()]
        if not recipients and not args.dry_run:
            raise ReportError("set REPORT_TO to one or more addresses")
        msg = build_email(summary, sender, recipients or ["you@example.com"])
        if args.dry_run:
            out = args.data / f"report-{args.date}.eml"
            out.write_bytes(bytes(msg))
            log.info("dry run: wrote %s", out)
        else:
            send(msg, env, smtp_class)
            log.info("sent %r to %d recipient(s)", msg["Subject"], len(recipients))
        return 0
    except ReportError as e:
        log.error("%s", e)
    except Exception:
        log.exception("report failed")
    return 1


if __name__ == "__main__":
    sys.exit(main())
```

`test_morning_report.py`:

```python
import email
from email import policy

import pytest

import morning_report as mr

CSV = """order_id,time,product,region,quantity,unit_price
1,2026-12-21T08:14:03,Headset,North,1,89.00
2,2026-12-21T09:01:00,Keyboard,South,2,59.00
3,2026-12-21T09:30:00,<script>,East,1,5.00
4,2026-12-21T10:00:00,Mouse,North,-1,25.00
5,2026-12-21T11:00:00,Mouse,,1,25.00
"""
PREVIOUS = "order_id,time,product,region,quantity,unit_price\n9,2026-12-20T10:00:00,Desk,West,1,180.00\n"


@pytest.fixture
def data(tmp_path):
    (tmp_path / "sales-2026-12-21.csv").write_text(CSV, encoding="utf-8")
    (tmp_path / "sales-2026-12-20.csv").write_text(PREVIOUS, encoding="utf-8")
    return tmp_path


def test_summary_cleans_and_compares(data):
    df = mr.load(data / "sales-2026-12-21.csv")
    s = mr.summarise(df, mr.date(2026, 12, 21), 180.0)
    assert (s.orders, s.revenue) == (3, 212.0)                 # refund and blank region dropped
    assert s.top_products[0] == ("Keyboard", 118.0)
    assert s.change == " (+17.8% on the day before)"


def test_dry_run_writes_a_three_part_email(data):
    assert mr.main(["--data", str(data), "--date", "2026-12-21", "--dry-run"], env={}) == 0
    msg = email.message_from_bytes((data / "report-2026-12-21.eml").read_bytes(), policy=policy.default)
    assert msg["Subject"] == "Sales for Mon 21 Dec 2026: £212.00 (+17.8% on the day before)"
    html = msg.get_body(("html",)).get_content()
    assert "&lt;script&gt;" in html and "<script>" not in html
    attachment = next(msg.iter_attachments())
    assert attachment.get_filename() == "products-2026-12-21.csv"
    assert attachment.get_content().splitlines()[1] == "Keyboard,2,118.00"


def test_sends_with_starttls_and_login(data):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent.append(("connect", host, port))
        def __enter__(self): return self
        def __exit__(self, *exc): return False
        def starttls(self, context): sent.append("starttls")
        def login(self, user, password): sent.append(("login", user))
        def send_message(self, msg): sent.append(("send", msg["To"]))

    env = {"SMTP_HOST": "smtp.example.com", "SMTP_USER": "me", "SMTP_PASSWORD": "app-password",
           "REPORT_TO": "boss@example.com, me@example.com"}
    assert mr.main(["--data", str(data), "--date", "2026-12-21"], env=env, smtp_class=FakeSMTP) == 0
    assert sent == [("connect", "smtp.example.com", 587), "starttls", ("login", "me"),
                    ("send", "boss@example.com, me@example.com")]


def test_missing_file_and_settings_fail_with_exit_code_1(data):
    assert mr.main(["--data", str(data), "--date", "2026-12-01", "--dry-run"], env={}) == 1
    assert mr.main(["--data", str(data), "--date", "2026-12-21"], env={"REPORT_TO": "a@b.c"}) == 1
    assert "set SMTP_HOST" in (data / "morning_report.log").read_text(encoding="utf-8")
```

```bash
uv add pandas
uv add --dev pytest
uv run pytest
uv run morning_report.py --data ./exports --date 2026-12-21 --dry-run    # then open the .eml file in Mail
```
:::

> [!CHALLENGE]
> Add a chart: draw revenue by hour with matplotlib (`plt.savefig(buf, format="png")`), attach it, and show it inline in the HTML with a `cid:` reference (`msg.get_payload()[1].add_related(png, "image", "png", cid=cid)`). Or post the summary to a Slack or Discord webhook instead of email.

## Quick reference

| Need | Use |
|---|---|
| Load and clean CSV | `pd.read_csv`, `pd.to_numeric(errors="coerce")`, `dropna(subset=…)` |
| Totals per group | `df.groupby("col")["revenue"].sum()` |
| Escape for HTML | `html.escape(text)` |
| Email with plain + HTML | `msg.set_content(plain)`, `msg.add_alternative(html, subtype="html")` |
| Attachment | `msg.add_attachment(data, maintype=…, subtype=…, filename=…)` |
| Send | `smtplib.SMTP(host, 587)`, `starttls()`, `login()`, `send_message()` |
| Save an email to a file | `path.write_bytes(bytes(msg))` |
| Rotating log | `logging.handlers.RotatingFileHandler(path, maxBytes=…, backupCount=…)` |

## Self-check

**Q1.** Why does the script exit with code 1 when something fails, even though it logs the error?

:::answer
The scheduler (cron, launchd, Task Scheduler, CI) only sees the exit code. A non-zero code marks the run as failed, so it can alert you or retry; exit code 0 would hide the failure.
:::

**Q2.** Why escape product names before putting them into the HTML?

:::answer
Data can contain characters that mean something in HTML (`<`, `&`), by accident or on purpose. Escaping shows them as text instead of letting them break the layout or inject markup.
:::

**Q3.** What does `--dry-run` give you besides safety?

:::answer
A way to see exactly what would be sent (open the `.eml` in a mail app), to test everything except the network, and to run the report on a machine without SMTP credentials.
:::
