---
title: Dates, times and time zones
group: Standard library
summary: datetime, date, timedelta and zoneinfo; parsing and formatting, time-zone-aware maths, ISO 8601, and timing code.
---
## The types

```python
from datetime import date, time, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

date(2026, 12, 21)
datetime(2026, 12, 21, 9, 30)
date.today()
datetime.now(timezone.utc)                       # aware: knows its zone
datetime.now(ZoneInfo("America/Los_Angeles"))
```

> [!PITFALL]
> A datetime **without** a time zone is *naive*: Python doesn't know if it's UTC or local. Store and compare times in UTC (`datetime.now(timezone.utc)`), and convert to a local zone only for display. Never use the deprecated `datetime.utcnow()`.

## Maths

```python
now = datetime.now(timezone.utc)
tomorrow = now + timedelta(days=1)
deadline = datetime(2027, 1, 1, tzinfo=timezone.utc)
left = deadline - now                 # a timedelta
left.days, left.total_seconds()
date(2027, 1, 1) - date(2026, 12, 21) # timedelta(days=11)
```

`timedelta` has no months (they vary in length). For "same day next month", use `dateutil.relativedelta` or handle it yourself.

## Formatting and parsing

```python
dt = datetime(2026, 12, 21, 14, 5)
dt.isoformat()                       # '2026-12-21T14:05:00'
dt.strftime("%a %d %b %Y, %H:%M")    # 'Mon 21 Dec 2026, 14:05'
f"{dt:%Y-%m-%d}"                     # '2026-12-21'
datetime.fromisoformat("2026-12-21T14:05:00+00:00")
datetime.strptime("21/12/2026", "%d/%m/%Y")
```

| Code | Means | Example |
|---|---|---|
| `%Y` / `%y` | year | 2026 / 26 |
| `%m` / `%B` / `%b` | month | 12 / December / Dec |
| `%d` | day | 21 |
| `%A` / `%a` | weekday | Monday / Mon |
| `%H` / `%I` / `%p` | hour 24h / 12h / AM-PM | 14 / 02 / PM |
| `%M` / `%S` | minute / second | 05 / 00 |
| `%z` / `%Z` | UTC offset / zone name | +0000 / UTC |
| `%j` | day of year | 355 |

## Time zones

```python
utc = datetime(2026, 12, 21, 17, 0, tzinfo=timezone.utc)
utc.astimezone(ZoneInfo("America/Los_Angeles"))   # 09:00-08:00
utc.astimezone(ZoneInfo("Europe/Berlin"))         # 18:00+01:00
```

`zoneinfo` uses the operating system's time-zone database. On Windows, `pip install tzdata`.

## Timestamps and timing

```python
import time
datetime.fromtimestamp(1_766_000_000, tz=timezone.utc)
int(now.timestamp())                  # Unix seconds

start = time.perf_counter()           # best clock for measuring durations
...
elapsed = time.perf_counter() - start
time.sleep(0.5)
```

## Try it

```python
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

launch = datetime(2027, 3, 1, 17, 0, tzinfo=timezone.utc)
for zone in ["America/Los_Angeles", "Europe/London", "Asia/Tokyo"]:
    print(f"{zone:<20}{launch.astimezone(ZoneInfo(zone)):%a %d %b %H:%M}")

start = date(2026, 12, 21)
print([str(start + timedelta(weeks=w)) for w in range(3)])
print((date(2027, 1, 1) - start).days, "days to go")
```
