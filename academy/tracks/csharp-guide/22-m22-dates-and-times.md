---
title: "M22: Dates, times and time zones"
group: "Part 4: Robust code"
summary: DateTime vs DateTimeOffset, DateOnly and TimeOnly, TimeSpan, parsing and formatting, time zones, and TimeProvider.
decks: [csharp]
---
## What you'll learn

- Which date and time type to pick: `DateTime`, `DateTimeOffset`, `DateOnly` or `TimeOnly`
- Arithmetic with `TimeSpan`, and the month-end and leap-year traps
- Parsing and formatting dates without being surprised by the user's culture
- Time zones and daylight saving: times that don't exist, and times that happen twice
- Measuring with `Stopwatch`
- Making code that reads the clock testable with `TimeProvider`

## Choosing a type

Dates are where many "it works on my machine" bugs live, and most of them start with the wrong type.

| Type | Holds | Use it for |
|---|---|---|
| `DateTimeOffset` | a date and time **plus its offset from UTC** | moments in time: when an order was placed, a log entry, a meeting |
| `DateTime` | a date and time, and a `Kind` (`Utc`, `Local` or `Unspecified`) | older APIs, and wall-clock times before you know the zone |
| `DateOnly` | just a date | birthdays, holidays, due dates |
| `TimeOnly` | just a time of day | opening hours, alarms |
| `TimeSpan` | a length of time | durations, timeouts, differences |

`DateTime` is the trap. Its `Kind` is easy to lose, and `==` compares only the numbers:

```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var local = new DateTime(2026, 12, 21, 9, 0, 0, DateTimeKind.Local);
var utc = new DateTime(2026, 12, 21, 9, 0, 0, DateTimeKind.Utc);
var unspecified = new DateTime(2026, 12, 21, 9, 0, 0);

Console.WriteLine(unspecified.Kind);
Console.WriteLine(local == utc);                       // compares the numbers only
Console.WriteLine(local.ToUniversalTime() == utc);     // depends on the machine's zone

var a = new DateTimeOffset(2026, 12, 21, 9, 0, 0, TimeSpan.FromHours(-8));   // 9:00 in Los Angeles
var b = new DateTimeOffset(2026, 12, 21, 17, 0, 0, TimeSpan.Zero);           // 17:00 in London
Console.WriteLine(a == b);                             // same instant
Console.WriteLine(a.UtcDateTime);
```

```text
Unspecified
True
True
True
12/21/2026 17:00:00
```

This ran on a machine set to UTC. In Los Angeles, the third line prints `False`, because "local" there means UTC-8: the same code gives different answers on different machines. `DateTimeOffset` carries its offset with it, so 9:00 in Los Angeles and 17:00 in London correctly compare equal everywhere.

> [!TIP]
> Store and send moments as UTC (`DateTimeOffset.UtcNow`, or `DateTime.UtcNow`), and convert to a local time only when showing it to a person. Never store `DateTime.Now`.

## DateOnly and TimeOnly

When there's no time of day (a birthday) or no date (a shop's opening time), say so with the type:

```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

DateOnly birthday = new(1815, 12, 10);
TimeOnly opens = new(9, 30);
Console.WriteLine(birthday.DayOfWeek);
Console.WriteLine(opens.AddHours(8));                  // 17:30
Console.WriteLine(new TimeOnly(23, 0).AddHours(2));    // wraps past midnight: 01:00
Console.WriteLine(new TimeOnly(12, 0).IsBetween(new(9, 0), new(17, 0)));

var today = new DateOnly(2026, 12, 21);
int age = today.Year - birthday.Year;
if (today < birthday.AddYears(age)) age--;
Console.WriteLine($"Ada would be {age}");
Console.WriteLine(today.ToDateTime(opens));
```

```text
Sunday
17:30
01:00
True
Ada would be 211
12/21/2026 09:30:00
```

The age calculation subtracts years, then takes one off if this year's birthday hasn't happened yet. With `DateOnly` there's no time or zone to get wrong: a birthday is the same date everywhere.

## TimeSpan and date arithmetic

Subtracting two dates gives a `TimeSpan`. Note the difference between `Hours` (the hours part, 0 to 23) and `TotalHours` (the whole length in hours):

```csharp
var start = new DateTime(2026, 12, 21, 9, 15, 0);
var end = new DateTime(2026, 12, 23, 17, 45, 30);

TimeSpan gap = end - start;
Console.WriteLine(gap);                                // d.hh:mm:ss
Console.WriteLine(gap.TotalHours);
Console.WriteLine($"{gap.Days} days, {gap.Hours} h, {gap.Minutes} min");
Console.WriteLine(TimeSpan.FromMinutes(90) + TimeSpan.FromSeconds(30));
Console.WriteLine(TimeSpan.FromMinutes(90) > TimeSpan.FromHours(1));

Console.WriteLine(new DateTime(2026, 1, 31).AddMonths(1).ToString("yyyy-MM-dd"));   // no 31 Feb
Console.WriteLine(new DateTime(2028, 1, 31).AddMonths(1).ToString("yyyy-MM-dd"));   // leap year
Console.WriteLine(DateTime.DaysInMonth(2026, 2));
```

```text
2.08:30:30
56.50833333333333
2 days, 8 h, 30 min
01:30:30
True
2026-02-28
2028-02-29
28
```

`AddMonths` never invents a date: 31 January plus one month is the last day of February. That means adding a month and then subtracting one doesn't always get you back where you started, so for "every month on the 31st" store the day you want and clamp it each month.

> [!PITFALL]
> `TimeSpan.Minutes` is not the total minutes. A 90-minute `TimeSpan` has `Minutes == 30` and `TotalMinutes == 90`. Mixing them up is a classic bug in "time remaining" displays.

## Parsing and formatting

`ToString()` and `Parse()` use the **current culture** unless you say otherwise. The same date looks very different around the world, and 04/07/2026 is 4 July in London but 7 April in New York:

```csharp
using System.Globalization;

var when = new DateTime(2026, 7, 4, 18, 5, 0);
foreach (var name in new[] { "en-US", "en-GB", "de-DE", "ja-JP" })
{
    var culture = CultureInfo.GetCultureInfo(name);
    Console.WriteLine($"{name}: {when.ToString("d", culture),-12} {when.ToString("D", culture)}");
}

Console.WriteLine(when.ToString("yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture));
Console.WriteLine(new DateTimeOffset(when, TimeSpan.FromHours(-4)).ToString("O"));   // round-trip

var parsed = DateTime.ParseExact("04/07/2026", "dd/MM/yyyy", CultureInfo.InvariantCulture);
Console.WriteLine(parsed.Month);                       // 7: we said which part is the day

bool ok = DateTime.TryParseExact("31/02/2026", "dd/MM/yyyy", CultureInfo.InvariantCulture,
                                 DateTimeStyles.None, out _);
Console.WriteLine(ok);
```

```text
en-US: 7/4/2026     Saturday, July 4, 2026
en-GB: 04/07/2026   Saturday 4 July 2026
de-DE: 04.07.2026   Samstag, 4. Juli 2026
ja-JP: 2026/07/04   2026年7月4日土曜日
2026-07-04 18:05
2026-07-04T18:05:00.0000000-04:00
7
False
```

The rules:

- For **people**, format with their culture (the default) and a standard format such as `"d"`, `"D"` or `"g"`.
- For **files, logs and APIs**, use `CultureInfo.InvariantCulture` and an unambiguous format. The `"O"` (round-trip) format is ISO 8601 with the offset, and parses back to exactly the same value.
- To read a format you know, use `ParseExact` or `TryParseExact`. Use the `Try` versions for anything a user typed: 31/02/2026 returns `false` instead of throwing.

> [!NOTE]
> Analyzer CA1305 warns when you call `ToString` or `Parse` without a culture. It's a good one to turn on for code that writes files.

## Time zones

`TimeZoneInfo` knows every zone's offsets and daylight-saving rules. .NET accepts IANA ids such as `Europe/London` on every OS, including Windows (since .NET 6):

```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var meeting = new DateTimeOffset(2026, 12, 21, 16, 0, 0, TimeSpan.Zero);
foreach (var id in new[] { "Europe/London", "America/New_York", "Asia/Kolkata", "Australia/Sydney" })
{
    var zone = TimeZoneInfo.FindSystemTimeZoneById(id);
    var there = TimeZoneInfo.ConvertTime(meeting, zone);
    Console.WriteLine($"{id,-18} {there:ddd HH:mm} ({there.Offset})");
}

var ny = TimeZoneInfo.FindSystemTimeZoneById("America/New_York");
Console.WriteLine(ny.IsDaylightSavingTime(new DateTime(2026, 7, 1)));
Console.WriteLine(ny.IsDaylightSavingTime(new DateTime(2026, 12, 1)));

Console.WriteLine(TimeZoneInfo.TryConvertIanaIdToWindowsId("Europe/London", out var winId) ? winId : "?");
```

```text
Europe/London      Mon 16:00 (00:00:00)
America/New_York   Mon 11:00 (-05:00:00)
Asia/Kolkata       Mon 21:30 (05:30:00)
Australia/Sydney   Tue 03:00 (11:00:00)
True
False
GMT Standard Time
```

Offsets aren't always whole hours (India is +5:30, Nepal +5:45), and in December Sydney is on summer time while New York isn't. Never compute a zone's time by adding a fixed number of hours: ask `TimeZoneInfo`.

### Daylight saving: missing and doubled times

When clocks go forward, an hour of wall-clock time **doesn't exist**. When they go back, an hour **happens twice**:

```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var london = TimeZoneInfo.FindSystemTimeZoneById("Europe/London");

var skipped = new DateTime(2026, 3, 29, 1, 30, 0);     // clocks go 01:00 -> 02:00
Console.WriteLine(london.IsInvalidTime(skipped));

var twice = new DateTime(2026, 10, 25, 1, 30, 0);      // clocks go 02:00 -> 01:00
Console.WriteLine(london.IsAmbiguousTime(twice));
foreach (var offset in london.GetAmbiguousTimeOffsets(twice))
    Console.WriteLine($"  {new DateTimeOffset(twice, offset):O}");

// A day isn't always 24 hours:
var before = new DateTimeOffset(2026, 3, 28, 12, 0, 0, london.GetUtcOffset(new DateTime(2026, 3, 28, 12, 0, 0)));
var after = new DateTimeOffset(2026, 3, 29, 12, 0, 0, london.GetUtcOffset(new DateTime(2026, 3, 29, 12, 0, 0)));
Console.WriteLine(after - before);
```

```text
True
True
  2026-10-25T01:30:00.0000000+00:00
  2026-10-25T01:30:00.0000000+01:00
23:00:00
```

On 29 March 2026 nobody in London sees 01:30, and on 25 October everyone sees it twice, an hour apart. Your code has to decide what to do: reject the missing time, or move it; and pick one of the two doubled times. The last line shows that the day the clocks change is only 23 hours long, so "add 24 hours" and "same time tomorrow" are different things.

> [!WARNING]
> Different regions change on different dates. In 2026, Europe goes back on 25 October and the USA on 1 November, so for one week London and Los Angeles are 7 hours apart instead of 8. Every recurring meeting between them moves for that week. The project below shows exactly this.

## Measuring with Stopwatch

To measure how long code takes, use `Stopwatch`, never the difference between two `DateTime.Now` values: the system clock can jump (time sync, DST, a user changing it) and has coarse resolution on some systems. `Stopwatch` uses a high-resolution counter that only moves forward:

```csharp
using System.Diagnostics;

var sw = Stopwatch.StartNew();
long total = 0;
for (int i = 0; i < 50_000_000; i++) total += i % 7;
sw.Stop();
Console.WriteLine($"{total} in {sw.ElapsedMilliseconds} ms");

long t0 = Stopwatch.GetTimestamp();
Thread.Sleep(20);
Console.WriteLine(Stopwatch.GetElapsedTime(t0).TotalMilliseconds >= 20);
```

```text
149999997 in 78 ms
True
```

`Stopwatch.GetTimestamp()` and `GetElapsedTime` measure without allocating a `Stopwatch` object, which is handy in hot code. For serious benchmarks, use BenchmarkDotNet, which handles warm-up, the JIT and statistics for you.

## TimeProvider: testable time

Code that calls `DateTimeOffset.UtcNow` directly can't be tested at midnight on New Year's Eve unless you wait for it. `TimeProvider` (built in since .NET 8) is an abstract clock: pass it in, use `TimeProvider.System` in production, and a fake one in tests:

```csharp
var clock = new FixedClock(new DateTimeOffset(2026, 12, 24, 23, 59, 0, TimeSpan.Zero));
var sale = new FlashSale(clock, ends: new DateTimeOffset(2026, 12, 25, 0, 0, 0, TimeSpan.Zero));
Console.WriteLine(sale.IsOpen);
Console.WriteLine(sale.TimeLeft);

clock.Advance(TimeSpan.FromMinutes(2));
Console.WriteLine(sale.IsOpen);

var real = new FlashSale(TimeProvider.System, ends: DateTimeOffset.UtcNow.AddHours(1));
Console.WriteLine(real.IsOpen);

class FlashSale(TimeProvider clock, DateTimeOffset ends)
{
    public bool IsOpen => clock.GetUtcNow() < ends;
    public TimeSpan TimeLeft => IsOpen ? ends - clock.GetUtcNow() : TimeSpan.Zero;
}

class FixedClock(DateTimeOffset start) : TimeProvider
{
    DateTimeOffset _now = start;
    public override DateTimeOffset GetUtcNow() => _now;
    public void Advance(TimeSpan by) => _now += by;
}
```

```text
True
00:01:00
False
True
```

The test clock can say "one minute to Christmas" and then jump two minutes, without waiting. Microsoft publishes a ready-made `FakeTimeProvider` in the `Microsoft.Extensions.TimeProvider.Testing` package, which also drives timers and `Task.Delay`.

## Practice

**1.** Print the date of Thanksgiving in the USA in 2026 (the fourth Thursday of November).

:::solution
```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var year = 2026;
var thanksgiving = Enumerable.Range(1, 30)
    .Select(d => new DateOnly(year, 11, d))
    .Where(d => d.DayOfWeek == DayOfWeek.Thursday)
    .ElementAt(3);
Console.WriteLine(thanksgiving.ToString("dddd d MMMM yyyy"));
```

```text
Thursday 26 November 2026
```
:::

**2.** Write `WorkingDays(DateOnly from, DateOnly to)` that counts Monday-to-Friday days, including both ends. How many are there from 21 December 2026 to 1 January 2027?

:::solution
```csharp
using System.Globalization;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

static int WorkingDays(DateOnly from, DateOnly to)
{
    int count = 0;
    for (var d = from; d <= to; d = d.AddDays(1))
        if (d.DayOfWeek is not (DayOfWeek.Saturday or DayOfWeek.Sunday)) count++;
    return count;
}
Console.WriteLine(WorkingDays(new(2026, 12, 21), new(2027, 1, 1)));
```

```text
10
```

A real version would also skip public holidays, from a list you pass in.
:::

**3.** Fireworks start at midnight on New Year's Eve in Tokyo. What time is that in London and Los Angeles?

:::solution
```csharp
var tokyo = TimeZoneInfo.FindSystemTimeZoneById("Asia/Tokyo");
var newYear = new DateTime(2027, 1, 1, 0, 0, 0);
var instant = new DateTimeOffset(newYear, tokyo.GetUtcOffset(newYear));
foreach (var id in new[] { "Asia/Tokyo", "Europe/London", "America/Los_Angeles" })
{
    var zone = TimeZoneInfo.FindSystemTimeZoneById(id);
    Console.WriteLine($"{id,-20} {TimeZoneInfo.ConvertTime(instant, zone):yyyy-MM-dd HH:mm zzz}");
}
```

```text
Asia/Tokyo           2027-01-01 00:00 +09:00
Europe/London        2026-12-31 15:00 +00:00
America/Los_Angeles  2026-12-31 07:00 -08:00
```

Build the moment from the wall-clock time and the zone's offset **at that time**, then convert it.
:::

**4.** Why is `(end - start).TotalHours` wrong for "how long was the night shift?" if `start` and `end` are `DateTime.Now` values?

:::answer
If the clocks changed during the shift, the local times are an hour off from the real time that passed: a night shift on the October change looks an hour shorter than it was, and on the March change an hour longer. Record the times as UTC or as `DateTimeOffset` values, and the subtraction gives the real length.
:::

## Project: Meeting planner

> [!PROJECT]
> Build `MeetingPlanner`, which books meetings for people in different time zones:
> 1. a `Person` has a name and an IANA time zone, and can tell you their local time for any moment and whether a meeting is within their 9:00 to 17:00 working day;
> 2. `Book` takes the organiser's **wall-clock** time, rejects times that don't exist, picks the summer-time meaning of doubled times, and refuses meetings in the past;
> 3. the program prints every meeting with each attendee's local time and offset, flags anyone outside working hours, and lists clashes (a person in two overlapping meetings);
> 4. "now" comes from a `TimeProvider`, and `--now 2026-10-20T08:00:00Z` fixes the clock, so the output is the same on every machine and every day.

:::hint
Two meetings overlap when each starts before the other ends: `a.Start < b.End && b.Start < a.End`. Back-to-back meetings (one ends at 16:00, the next starts at 16:00) don't overlap.
:::

:::hint
Turn the organiser's wall-clock time into a moment with `new DateTimeOffset(localStart, zone.GetUtcOffset(localStart))`, after checking `zone.IsInvalidTime` and `zone.IsAmbiguousTime`. `DateTime.SpecifyKind(..., DateTimeKind.Unspecified)` stops .NET from treating it as the machine's local time.
:::

:::solution Project solution
Create the project with `dotnet new console -n MeetingPlanner`, then add these files.

```csharp
// Model.cs
namespace MeetingPlanner;

public record Person(string Name, string TimeZoneId)
{
    public TimeZoneInfo Zone { get; } = TimeZoneInfo.FindSystemTimeZoneById(TimeZoneId);
    public static readonly TimeOnly DayStart = new(9, 0), DayEnd = new(17, 0);

    public DateTimeOffset LocalTime(DateTimeOffset instant) => TimeZoneInfo.ConvertTime(instant, Zone);

    public bool IsWorkingTime(DateTimeOffset start, TimeSpan length)
    {
        var from = LocalTime(start);
        var to = LocalTime(start + length);
        return from.Date == to.Date
            && from.DayOfWeek is not (DayOfWeek.Saturday or DayOfWeek.Sunday)
            && TimeOnly.FromDateTime(from.DateTime) >= DayStart
            && TimeOnly.FromDateTime(to.DateTime) <= DayEnd;
    }
}

public record Meeting(string Title, DateTimeOffset Start, TimeSpan Length, IReadOnlyList<Person> People)
{
    public DateTimeOffset End => Start + Length;
    public bool Overlaps(Meeting other) => Start < other.End && other.Start < End;
}
```

```csharp
// Scheduler.cs
namespace MeetingPlanner;

public class Scheduler(TimeProvider clock)
{
    readonly List<Meeting> _meetings = [];
    public IReadOnlyList<Meeting> Meetings => _meetings;

    /// <summary>Books a meeting given as a wall-clock time in the organiser's time zone.</summary>
    public Meeting Book(string title, Person organiser, DateTime localStart, TimeSpan length, params Person[] others)
    {
        var zone = organiser.Zone;
        if (zone.IsInvalidTime(localStart))                       // skipped when clocks go forward
            throw new ArgumentException($"{localStart:yyyy-MM-dd HH:mm} doesn't exist in {organiser.TimeZoneId} (clocks go forward)");

        TimeSpan offset = zone.IsAmbiguousTime(localStart)       // happens twice when clocks go back
            ? zone.GetAmbiguousTimeOffsets(localStart).Max()     // pick the first one (summer time)
            : zone.GetUtcOffset(localStart);
        var start = new DateTimeOffset(DateTime.SpecifyKind(localStart, DateTimeKind.Unspecified), offset);

        if (start < clock.GetUtcNow())
            throw new ArgumentException($"{title} would start in the past");
        var meeting = new Meeting(title, start, length, [organiser, .. others]);
        _meetings.Add(meeting);
        return meeting;
    }

    /// <summary>Pairs of meetings that share a person and overlap in time.</summary>
    public IEnumerable<(Meeting A, Meeting B, Person Who)> Clashes() =>
        from a in _meetings
        from b in _meetings
        where a != b && a.Start <= b.Start && a.Overlaps(b)
        from p in a.People.Intersect(b.People)
        select (a, b, p);

    public Meeting? Next() =>
        _meetings.Where(m => m.Start > clock.GetUtcNow()).MinBy(m => m.Start);

    public TimeSpan Until(Meeting m) => m.Start - clock.GetUtcNow();
}
```

```csharp
// Program.cs
using System.Globalization;
using MeetingPlanner;

CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var ada = new Person("Ada", "Europe/London");
var lin = new Person("Lin", "Asia/Tokyo");
var sam = new Person("Sam", "America/Los_Angeles");
var raj = new Person("Raj", "Asia/Kolkata");

// The planner's "now" comes from a TimeProvider: the real clock, or a fixed one for demos and tests.
var clock = args is ["--now", var text]
    ? new FixedClock(DateTimeOffset.Parse(text, CultureInfo.InvariantCulture))
    : TimeProvider.System;
var planner = new Scheduler(clock);

TryBook("Sprint planning", ada, new DateTime(2026, 10, 22, 16, 0, 0), 60, sam, lin);
TryBook("Sprint planning", ada, new DateTime(2026, 10, 29, 16, 0, 0), 60, sam, lin);
TryBook("Security review", sam, new DateTime(2026, 10, 29, 9, 30, 0), 45, ada, raj);
TryBook("1:1", raj, new DateTime(2026, 10, 29, 21, 0, 0), 30, ada);
TryBook("Early bird", ada, new DateTime(2026, 3, 29, 1, 30, 0), 30, sam);
Console.WriteLine();

foreach (var m in planner.Meetings.OrderBy(m => m.Start))
{
    Console.WriteLine($"{m.Title}  {m.Start.UtcDateTime:ddd d MMM HH:mm} UTC, {m.Length.TotalMinutes} min");
    foreach (var p in m.People)
    {
        var local = p.LocalTime(m.Start);
        string flag = p.IsWorkingTime(m.Start, m.Length) ? "" : "  <- outside 9-17";
        Console.WriteLine($"  {p.Name,-4} {local:ddd HH:mm} ({local.Offset.TotalHours:+0.#;-0.#;0}h, {p.TimeZoneId}){flag}");
    }
}

Console.WriteLine();
foreach (var (a, b, who) in planner.Clashes())
    Console.WriteLine($"Clash for {who.Name}: \"{a.Title}\" and \"{b.Title}\" at {b.Start.UtcDateTime:ddd HH:mm} UTC");

if (planner.Next() is { } next)
{
    var wait = planner.Until(next);
    Console.WriteLine($"Next: {next.Title} on {next.Start.UtcDateTime:d MMM} in {(int)wait.TotalDays}d {wait.Hours}h {wait.Minutes}m");
}

void TryBook(string title, Person organiser, DateTime localStart, int minutes, params Person[] others)
{
    try
    {
        planner.Book(title, organiser, localStart, TimeSpan.FromMinutes(minutes), others);
    }
    catch (ArgumentException ex)
    {
        Console.WriteLine($"Not booked: {ex.Message}");
    }
}

/// <summary>A TimeProvider that always says the same time.</summary>
sealed class FixedClock(DateTimeOffset now) : TimeProvider
{
    public override DateTimeOffset GetUtcNow() => now.ToUniversalTime();
}
```

```text
$ dotnet run -- --now 2026-10-20T08:00:00Z
Not booked: 2026-03-29 01:30 doesn't exist in Europe/London (clocks go forward)

Sprint planning  Thu 22 Oct 15:00 UTC, 60 min
  Ada  Thu 16:00 (+1h, Europe/London)
  Sam  Thu 08:00 (-7h, America/Los_Angeles)  <- outside 9-17
  Lin  Fri 00:00 (+9h, Asia/Tokyo)  <- outside 9-17
1:1  Thu 29 Oct 15:30 UTC, 30 min
  Raj  Thu 21:00 (+5.5h, Asia/Kolkata)  <- outside 9-17
  Ada  Thu 15:30 (0h, Europe/London)
Sprint planning  Thu 29 Oct 16:00 UTC, 60 min
  Ada  Thu 16:00 (0h, Europe/London)
  Sam  Thu 09:00 (-7h, America/Los_Angeles)
  Lin  Fri 01:00 (+9h, Asia/Tokyo)  <- outside 9-17
Security review  Thu 29 Oct 16:30 UTC, 45 min
  Sam  Thu 09:30 (-7h, America/Los_Angeles)
  Ada  Thu 16:30 (0h, Europe/London)  <- outside 9-17
  Raj  Thu 22:00 (+5.5h, Asia/Kolkata)  <- outside 9-17

Clash for Ada: "Sprint planning" and "Security review" at Thu 16:30 UTC
Clash for Sam: "Sprint planning" and "Security review" at Thu 16:30 UTC
Next: Sprint planning on 22 Oct in 2d 7h 0m
```

Look at Sam's sprint planning: 08:00 on 22 October and 09:00 a week later, for the same 16:00 in London. London's clocks went back on 25 October and Los Angeles's don't until 1 November. Without `--now`, every booking is in the past by the time you run it, and each prints `Not booked: ... would start in the past`.
:::

> [!CHALLENGE]
> Add `FindSlot(people, length, from)`, which searches forward in 15-minute steps for the first time that is inside everyone's working hours and clashes with none of their meetings. For Ada, Sam and Raj there isn't one (their working days don't overlap), so return `null` and print the "least bad" slot instead: the one with the fewest people outside 9 to 17. Write tests with a fake `TimeProvider`.

## Quick reference

| Need | Use |
|---|---|
| The current moment | `DateTimeOffset.UtcNow`, or `TimeProvider.GetUtcNow()` |
| A date with no time | `DateOnly`, `DateOnly.FromDateTime(dt)` |
| A time of day | `TimeOnly`, `t.IsBetween(from, to)` |
| A length of time | `TimeSpan.FromMinutes(90)`, `end - start`, `.TotalHours` |
| Month arithmetic | `AddMonths` (clamps to the month's last day), `DateTime.DaysInMonth` |
| Machine-readable text | `ToString("O")`, or `"yyyy-MM-dd"` with `CultureInfo.InvariantCulture` |
| Read a known format | `DateTime.TryParseExact(text, "dd/MM/yyyy", CultureInfo.InvariantCulture, ...)` |
| A time zone | `TimeZoneInfo.FindSystemTimeZoneById("Europe/London")` |
| Convert a moment | `TimeZoneInfo.ConvertTime(instant, zone)` |
| DST edge cases | `zone.IsInvalidTime(t)`, `zone.IsAmbiguousTime(t)`, `GetAmbiguousTimeOffsets(t)` |
| Measure code | `Stopwatch.StartNew()`, `Stopwatch.GetElapsedTime(start)` |
| Testable clock | inject `TimeProvider`; `TimeProvider.System` in production |

## Self-check

**Q1.** Why is `DateTimeOffset` a better choice than `DateTime` for when an order was placed?

:::answer
A `DateTimeOffset` records the moment unambiguously, with its offset from UTC, so it compares and converts correctly anywhere. A `DateTime` only has a `Kind`, which is easily lost (in a database, in JSON, after arithmetic), and `==` ignores it, so the same value can mean different moments on different machines.
:::

**Q2.** A user in London books something for 01:30 on 25 October 2026. What's special about that time, and what must your code decide?

:::answer
The clocks go back from 02:00 to 01:00 that night, so 01:30 happens twice: once at +01:00 (summer time) and once at +00:00. `TimeZoneInfo.IsAmbiguousTime` returns `true`, and the code has to pick one of the two offsets, or ask the user.
:::

**Q3.** Why should code that writes a date to a file pass `CultureInfo.InvariantCulture`?

:::answer
Without it, the date is formatted with the current user's culture, so the same program writes `7/4/2026` on one machine and `04.07.2026` on another, and reading the file back on a third machine can fail or, worse, silently swap the day and month.
:::

**Q4.** What does `TimeProvider` give you that `DateTimeOffset.UtcNow` doesn't?

:::answer
A clock you can replace. Code that takes a `TimeProvider` uses the real clock in production, while tests pass a fake that can be set to any moment (New Year's Eve, a DST change) and moved forward instantly, so time-dependent behaviour can be tested quickly and repeatably.
:::
