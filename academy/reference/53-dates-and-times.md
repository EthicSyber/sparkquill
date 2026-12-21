---
title: Dates and times
group: Robustness
summary: DateTimeOffset vs DateTime, TimeSpan, DateOnly and TimeOnly, parsing and formatting, time zones, and TimeProvider for testable time.
---
## Which type?

| Type | Holds | Use for |
|---|---|---|
| `DateTimeOffset` | a moment + its UTC offset | timestamps, logs, anything that happened at a point in time |
| `DateTime` | date + time, Kind = Utc/Local/Unspecified | legacy APIs; avoid for new code when the offset matters |
| `DateOnly` | a calendar date | birthdays, due dates |
| `TimeOnly` | a time of day | "opens at 09:00" |
| `TimeSpan` | a duration | timeouts, windows, elapsed time |

## Everyday code

```csharp
DateTimeOffset now = DateTimeOffset.UtcNow;
DateTimeOffset later = now.AddMinutes(5);
TimeSpan gap = later - now;                 // 00:05:00
gap.TotalSeconds                            // 300
TimeSpan window = TimeSpan.FromMinutes(10);
bool recent = now - eventTime < window;

DateOnly due = new(2026, 12, 1);
due.DayOfWeek                                // Tuesday
```

## Parsing and formatting

```csharp
using System.Globalization;

var ts = DateTimeOffset.Parse("2026-11-14T08:01:22Z", CultureInfo.InvariantCulture);
bool ok = DateTimeOffset.TryParseExact("14/11/2026 08:01", "dd/MM/yyyy HH:mm",
              CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out var parsed);

ts.ToString("O")                    // 2026-11-14T08:01:22.0000000+00:00 (round-trip, for storage)
ts.ToString("yyyy-MM-dd HH:mm:ss")  // 2026-11-14 08:01:22
$"{ts:HH:mm}"                       // 08:01
```

Store and compare in UTC; convert to local time only for display.

## Time zones

```csharp
var tz = TimeZoneInfo.FindSystemTimeZoneById("America/New_York");   // IANA ids work on Mac, Linux and Windows
DateTimeOffset local = TimeZoneInfo.ConvertTime(ts, tz);
```

## Testable time with TimeProvider

```csharp
public class SessionChecker(TimeProvider clock)
{
    public bool IsExpired(DateTimeOffset started) => clock.GetUtcNow() - started > TimeSpan.FromMinutes(15);
}

var real = new SessionChecker(TimeProvider.System);
// in tests: FakeTimeProvider (Microsoft.Extensions.TimeProvider.Testing) lets you advance time by hand
```

Code that calls `DateTime.Now` directly can't be tested for "what happens after 15 minutes" without waiting 15 minutes.

> [!TIP]
> Prefer `DateTimeOffset` for moments in time: it carries its UTC offset. A `DateTime` with `Kind = Unspecified` has no idea which time zone it's in. `TimeSpan` is a length of time.

> [!PITFALL]
> `DateTime.Now` is local time and changes with daylight saving. Subtracting two `Now` values across a DST change gives a gap that's an hour off. Use `DateTimeOffset.UtcNow`, or `Stopwatch` for measuring elapsed time.
