---
title: "S12: LINQ reports"
group: "Arc 3: Analysis at scale"
summary: Top offending IPs, failures per hour, accounts under attack.
decks: [csharp]
labs: [csharp-linq-drills]
---
## Why

Alerts are for the night shift. The morning meeting wants **reports**: which addresses caused the most trouble, which accounts are being targeted, and how failures spread over the day for the manager's trend chart.

Sentinel's current reports were built with hand-written loops filling dictionaries, and on S11's day of logs, "Failures by user and IP" prints thousands of lines nobody will read. This lesson replaces the loops with **LINQ** queries: short, readable chains of `Where`, `GroupBy`, `Select`, `OrderBy` and `Take`, one per question.

LINQ has one big trap, and it's a trap that bites hardest on big logs: queries are **lazy**. The lesson ends with exactly how, measured on the 60,000-line day.

## Pseudocode

- Records for report rows: `AttackerRow`, `TargetRow`, `HourRow`, `CountRow`.
- `Reports.TopAttackers`: failures, grouped by address, counted, sorted, top 10.
- `Reports.AccountsUnderAttack`: failures grouped by user; keep users who failed from 3+ addresses.
- `Reports.ByHour`: 24 rows, quiet hours included, printed as a text bar chart.
- `Reports.CountBy`: any "how many of each" report (method, country, network).
- `Program`: the old dictionary loop goes; every report is one call.

## Code

This lesson starts from the end of S11, including its challenge.

### Step 1: `Reports.cs`

```csharp
using System.Net;

namespace Sentinel;

// One row per report line. Records: plain data, printed and compared by value.
public record AttackerRow(IPAddress Ip, int Failures, int Accounts, DateTimeOffset First, DateTimeOffset Last);
public record TargetRow(string User, int Failures, int Addresses);
public record HourRow(int Hour, int Failures, int Logins);
public record CountRow(string Label, int Count);

// Every report is a query over the events: filter, group, shape, sort, take.
// meaning: LINQ (Language Integrated Query) = methods such as Where, GroupBy, Select and OrderBy that
// work on any IEnumerable<T>: lists, arrays, file lines, dictionary entries...
public static class Reports
{
    public static List<AttackerRow> TopAttackers(IEnumerable<AuthEvent> events, int top) =>
        events
            .Where(e => e.IsFailure)                 // meaning: Where = keep only the items that pass the test
            .GroupBy(e => e.SourceIp)                // meaning: GroupBy = one group per key, holding that key's items
            .Select(g => new AttackerRow(            // meaning: Select = turn each item (here, each group) into something else
                g.Key,
                g.Count(),
                g.Select(e => e.User).Distinct(StringComparer.OrdinalIgnoreCase).Count(),
                g.Min(e => e.Timestamp),
                g.Max(e => e.Timestamp)))
            .OrderByDescending(r => r.Failures)      // most failures first...
            .ThenByDescending(r => r.Accounts)       // ...then most accounts tried...
            .ThenBy(r => r.Ip.ToString(), StringComparer.Ordinal)   // ...then a fixed order, so ties never shuffle
            .Take(top)                               // meaning: Take = the first N, and stop
            .ToList();                               // meaning: ToList = run the query now and keep the results

    // Accounts that failed from several different addresses. Someone mistyping a password
    // uses one or two addresses; an account being attacked from a botnet uses many.
    public static List<TargetRow> AccountsUnderAttack(IEnumerable<AuthEvent> events, int minAddresses) =>
        events
            .Where(e => e.IsFailure)
            .GroupBy(e => e.User, StringComparer.OrdinalIgnoreCase)
            .Select(g => new TargetRow(g.Key, g.Count(), g.Select(e => e.SourceIp).Distinct().Count()))
            .Where(r => r.Addresses >= minAddresses)
            .OrderByDescending(r => r.Addresses)
            .ThenByDescending(r => r.Failures)
            .ThenBy(r => r.User, StringComparer.OrdinalIgnoreCase)
            .ToList();

    // Every hour of the day, the quiet ones included: a chart with missing hours lies about the trend.
    public static List<HourRow> ByHour(IEnumerable<AuthEvent> events)
    {
        // meaning: ToLookup = group everything once, right now. Asking for a key with no items
        // gives an empty group instead of an error, which is exactly what quiet hours need.
        ILookup<int, AuthEvent> byHour = events.ToLookup(e => e.Timestamp.UtcDateTime.Hour);
        return [.. Enumerable.Range(0, 24).Select(hour =>
            new HourRow(hour, byHour[hour].Count(e => e.IsFailure), byHour[hour].Count()))];
    }

    // How many events have each label, largest first.
    // meaning: CountBy = GroupBy and Count in one step, giving (key, count) pairs.
    public static List<CountRow> CountBy(IEnumerable<AuthEvent> events, Func<AuthEvent, string> label) =>
        events
            .CountBy(label)
            .Select(pair => new CountRow(pair.Key, pair.Value))
            .OrderByDescending(r => r.Count)
            .ThenBy(r => r.Label, StringComparer.Ordinal)
            .ToList();
}
```

### Step 2: `Program.cs`

Delete the block that starts `// meaning: a Dictionary keyed by a record struct` (the three dictionaries and the loop that fills them). Then replace everything from the "Failures by user and IP" report down to (not including) the final `return` with:

```csharp
// The reports. Allowlisted events are left out here too: they're known noise.
Console.WriteLine("\nTop 10 addresses by failures:");
Console.WriteLine($"  {"Address",-18} {"Failures",8} {"Accounts",8}  First - last");
foreach (AttackerRow r in Reports.TopAttackers(forRules, 10))
    Console.WriteLine($"  {r.Ip,-18} {r.Failures,8} {r.Accounts,8}  {r.First:HH:mm} - {r.Last:HH:mm}");

List<TargetRow> targets = Reports.AccountsUnderAttack(forRules, minAddresses: 3);
Console.WriteLine($"\nAccounts failing from 3+ addresses: {targets.Count}");
foreach (TargetRow r in targets.Take(10))
    Console.WriteLine($"  {r.User.Redacted,-18} {r.Failures,3} failures from {r.Addresses} addresses");

List<HourRow> hours = Reports.ByHour(forRules);
int most = hours.Max(h => h.Failures);
Console.WriteLine("\nFailures per hour (UTC):");
foreach (HourRow h in hours)
{
    // A text bar chart: up to 40 blocks, scaled to the busiest hour.
    string bar = new('#', most == 0 ? 0 : (int)Math.Round(40.0 * h.Failures / most));
    Console.WriteLine($"  {h.Hour:00}:00 {h.Failures,5}  {bar}".TrimEnd());
}

int fromPrivate = events.Count(e => e.SourceIp.IsPrivate);
Console.WriteLine($"\nFrom private addresses: {fromPrivate:N0}, from the internet: {events.Count - fromPrivate:N0}");

Console.WriteLine("\nLogins by method:");
foreach (CountRow r in Reports.CountBy(events, e => e.Method ?? "(not logged)"))   // null becomes a label only here, at the edge
    Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");

Console.WriteLine("\nFailures by country:");
foreach (CountRow r in Reports.CountBy(forRules.Where(e => e.IsFailure), e => e.Country ?? "(unknown)"))
    Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");

Console.WriteLine("\nFailures by network (for sharing):");
foreach (CountRow r in Reports.CountBy(forRules.Where(e => e.IsFailure), e => e.SourceIp.Masked.ToString()).Take(5))
    Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");

```

### Step 3: Run it

```text
$ dotnet run -- data/day.log
...
Top 10 addresses by failures:
  Address            Failures Accounts  First - last
  192.0.2.250              30       30  14:05 - 14:05
  203.0.113.174            23        8  00:36 - 21:55
  198.51.100.116           23        7  03:07 - 22:35
  203.0.113.197            21        8  02:02 - 22:28
  192.0.2.23               20       11  03:59 - 22:45
  198.51.100.55            20       10  04:00 - 22:18
  198.51.100.25            20        7  09:32 - 22:41
  203.0.113.192            20        6  01:17 - 20:13
  192.0.2.35               19        9  01:58 - 22:10
  198.51.100.60            19        8  00:00 - 21:49

Accounts failing from 3+ addresses: 8
  c0305                6 failures from 3 addresses
  c1446                6 failures from 3 addresses
  c1103                5 failures from 3 addresses
  c0973                4 failures from 3 addresses
  c2164                4 failures from 3 addresses
  c2287                4 failures from 3 addresses
  c2404                4 failures from 3 addresses
  c3938                3 failures from 3 addresses

Failures per hour (UTC):
  00:00   120  #############
  01:00   120  #############
  02:00   111  ############
  03:00   109  ############
  04:00   124  #############
  05:00    92  ##########
  06:00   125  #############
  07:00   330  ###################################
  08:00   299  ################################
  09:00   349  ######################################
  10:00   337  ####################################
  11:00   319  ##################################
  12:00   355  ######################################
  13:00   372  ########################################
  14:00   316  ##################################
  15:00   348  #####################################
  16:00   349  ######################################
  17:00   332  ####################################
  18:00   319  ##################################
  19:00   322  ###################################
  20:00   309  #################################
  21:00   356  ######################################
  22:00   344  #####################################
  23:00   138  ###############

From private addresses: 12,924, from the internet: 46,810

Logins by method:
  password                     59,734

Failures by country:
  US                            1,754
  BR                            1,669
  NL                            1,668
  (unknown)                     1,204

Failures by network (for sharing):
  198.51.100.0/24               1,754
  192.0.2.0/24                  1,669
  203.0.113.0/24                1,668
  10.20.2.0/24                    410
  10.20.1.0/24                    405
```

## How it works

### Reading a query

Read a LINQ chain top to bottom, as a pipeline. `TopAttackers` says: take the events; keep failures; make one group per address; turn each group into a row (the address, how many failures, how many different accounts, first and last time); sort by failures, then accounts, then address; keep 10; run it and give me a list. Each step's output is the next step's input, so the order matters: `Take(10)` before `OrderByDescending` would take the first 10 groups and then sort those.

`GroupBy` gives `IGrouping<TKey, T>`: a `Key` plus the items, which you can query again (`g.Count()`, `g.Min(...)`, `g.Select(...).Distinct()`). That nested query is where most of LINQ's power is.

### Ties and stable output

`ThenBy(r => r.Ip.ToString(), StringComparer.Ordinal)` looks fussy, but without it two addresses with 20 failures could swap places between runs or machines, and a report that changes when nothing happened makes people distrust it. Always end a sort with something unique.

### Reading the numbers

The top address, `192.0.2.250`, made 30 failures on 30 accounts within one minute: the credential stuffing. The next ones have about 20 failures spread over the **whole day** on 7 to 11 accounts. Those are busy shared addresses (a mobile carrier or an office behind one public address), each customer mistyping now and then. The `First - last` column is what tells them apart, which is why it's there. A total alone ranks a slow, harmless address above a sharp attack, and the S11 brute force on `c0420` (8 failures in 28 seconds) doesn't make the top 10 at all. The challenge fixes that.

The hourly chart shows the shape of the day: quiet overnight, busy from 07:00 to 22:00. Because `ByHour` produces all 24 hours, a silent hour shows as an empty bar rather than disappearing.

### Deferred execution

A LINQ query is a **recipe**, not a result. Nothing runs until something asks for the items: `foreach`, `Count()`, `ToList()`, `Max()`. Each time something asks, the whole recipe runs again from the start. Here's the effect on the day log, in a small test program:

```csharp
using Sentinel;

var parser = new PortalLogParser();
int parsed = 0;

// A query over the file. Nothing has been read yet when this line finishes.
IEnumerable<AuthEvent> lazy = File.ReadLines("data/day.log")
    .Select(line =>
    {
        parsed++;   // count every time a line is parsed
        return parser.TryParse(line, out AuthEvent? e) ? e : null;
    })
    .OfType<AuthEvent>();   // meaning: OfType<T> = keep the items that are a T, which drops the nulls

int total = lazy.Count();
int failures = lazy.Count(e => e.IsFailure);
int users = lazy.Select(e => e.User).Distinct().Count();
Console.WriteLine($"Deferred:   {total:N0} events, {failures:N0} failures, {users:N0} users; {parsed:N0} lines parsed");

parsed = 0;
List<AuthEvent> events = [.. lazy];   // run the query once and keep the results
total = events.Count;
failures = events.Count(e => e.IsFailure);
users = events.Select(e => e.User).Distinct().Count();
Console.WriteLine($"Materialized: {total:N0} events, {failures:N0} failures, {users:N0} users; {parsed:N0} lines parsed");

// A query captures variables, not their values.
int minimum = 5;
IEnumerable<string> noisy = events.Where(e => e.IsFailure).CountBy(e => e.User)
                                  .Where(pair => pair.Value >= minimum).Select(pair => pair.Key);
minimum = 100;
Console.WriteLine($"Users with 'at least 5' failures: {noisy.Count()}");
```

```text
Deferred:   59,737 events, 7,735 failures, 4,001 users; 179,211 lines parsed
Materialized: 59,737 events, 7,735 failures, 4,001 users; 59,737 lines parsed
Users with 'at least 5' failures: 1
```

- Three questions on the lazy query **read and parsed the file three times**: 179,211 parses for 59,737 lines. On a 5 GB log that's the difference between a minute and three.
- `[.. lazy]` (or `.ToList()`) runs the recipe once and keeps the results. Sentinel already does this: `events` is a `List<AuthEvent>`, and every report method ends in `ToList()`.
- The last line asked for users with "at least 5" failures, but `minimum` was changed to 100 before the query ran, and the query read the variable **when it ran**. The answer is the count for 100 (just `healthcheck`).

> [!PITFALL]
> **Multiple enumeration.** An `IEnumerable<T>` you received might be a list, or a query over a file, a database or a network stream. Enumerating it twice might repeat all that work, or give different answers if the source changed in between. If you need the items more than once, materialize them once (`ToList()`) and use the list. S14 does the opposite on purpose: it reads a huge log exactly once, streaming, without keeping it.

> [!PITFALL]
> **`First()` on nothing throws.** `hours.Max(...)` works because `ByHour` always returns 24 rows, but `Max`, `First`, `Single` and `Average` on an empty sequence throw `InvalidOperationException`. On a log with no failures, a report written as `failures.Max(...)` crashes. Use `FirstOrDefault`, `DefaultIfEmpty`, or check `Count` first.

> [!NOTE]
> LINQ isn't always the right tool. `IpStats.Collect` (S11) builds many statistics in **one** pass with a loop; the equivalent LINQ would be several queries, each walking all 60,000 events. Prefer LINQ for "ask one question of a collection", and a loop when one pass must update many things.

> [!INTERVIEW]
> "What is deferred execution in LINQ, and how can it bite you?" Query operators like `Where` and `Select` build a pipeline that only runs when enumerated, each time it's enumerated. Effects: repeated expensive work (re-reading a file or re-querying a database), results that change if the source or a captured variable changes between definition and use, and exceptions that appear far from the code that built the query. Materialize with `ToList`/`ToArray` when you need stable results or will enumerate more than once, and keep queries lazy when streaming large data once.

> [!CHALLENGE]
> 1. Add a "Top 5 addresses by failures in one minute" report, so a sharp attack outranks a busy shared address. Show each address's worst minute and its total for the day. (Hint: group each address's failures again, by the minute.)
> 2. The manager wants the hourly numbers in a spreadsheet. Write them to `hours.csv` with a header line `hour,failures,logins`, using one `Select`.
> 3. Predict, then check: in the deferred-execution program, what would `parsed` be if the three questions were asked of `lazy.Take(100)` instead of `lazy`?

> [!CHECK]
> - What does `GroupBy` return, and what can you do with each group?
> - Why end every sort with a unique tie-breaker?
> - Why did three counts on the lazy query parse 179,211 lines?
> - When is a plain loop a better choice than LINQ?

## Solution: bursts, a CSV file and lazy limits

Try the challenge before reading this.

**1.** In `Reports.cs`, a row type and a query with a group inside a group:

```csharp
public record BurstRow(IPAddress Ip, int PeakPerMinute, DateTimeOffset Minute, int Failures);
```

```csharp
    // The addresses with the most failures in any ONE minute: short, sharp attacks that a daily total hides.
    public static List<BurstRow> TopBursts(IEnumerable<AuthEvent> events, int top) =>
        events
            .Where(e => e.IsFailure)
            .GroupBy(e => e.SourceIp)
            .Select(g =>
            {
                // Inside one address's group, group again by the minute (seconds cut off).
                var peak = g.GroupBy(e => new DateTimeOffset(e.Timestamp.UtcTicks - e.Timestamp.UtcTicks % TimeSpan.TicksPerMinute,
                                                             TimeSpan.Zero))
                            .MaxBy(minute => minute.Count())!;   // meaning: MaxBy = the item with the largest value, not the value
                return new BurstRow(g.Key, peak.Count(), peak.Key, g.Count());
            })
            .OrderByDescending(r => r.PeakPerMinute)
            .ThenBy(r => r.Ip.ToString(), StringComparer.Ordinal)
            .Take(top)
            .ToList();

```

Subtracting `UtcTicks % TimeSpan.TicksPerMinute` cuts the seconds off, so every failure in the same minute gets the same key whatever offset the timestamp was written with. `MaxBy` returns the busiest minute's **group** (so its key, the minute, comes with it); `Max` would only return the count. The `!` says "this can't be null": every address in the outer group has at least one failure, so there's always a busiest minute. In `Program.cs`, before the "Accounts failing" report:

```csharp
Console.WriteLine("\nTop 5 addresses by failures in one minute:");
foreach (BurstRow r in Reports.TopBursts(forRules, 5))
    Console.WriteLine($"  {r.Ip,-18} {r.PeakPerMinute,3} at {r.Minute:HH:mm}   ({r.Failures} all day)");
```

```text
Top 5 addresses by failures in one minute:
  192.0.2.250         30 at 14:05   (30 all day)
  198.51.100.251       8 at 03:12   (8 all day)
  203.0.113.108        3 at 15:31   (13 all day)
  203.0.113.128        3 at 01:14   (16 all day)
  203.0.113.192        3 at 20:13   (20 all day)
```

Both attacks are now at the top, and the busy shared addresses fall to 3 a minute. Fixed minutes can split a burst across two (8 failures from 03:12:50 to 03:13:20 would show as 4 and 4); for a report that's acceptable, and for detection S9's sliding windows already do it properly.

**2.** After building `hours`:

```csharp
File.WriteAllLines("hours.csv", ["hour,failures,logins", .. hours.Select(h => $"{h.Hour:00}:00,{h.Failures},{h.Logins}")]);
```

```text
hour,failures,logins
00:00,120,1041
01:00,120,1036
02:00,111,1052
...
```

The collection expression puts the header first and spreads (`..`) the 24 rows after it: 25 lines.

**3.** 300. `Take(100)` stops asking for items after the 100th event, and because the pipeline is lazy, `File.ReadLines` stops reading too, so each of the three questions parses just 100 lines. Laziness is the trap in the main lesson, and here it's the benefit: a query can stop early without ever loading the whole file.

## Checkpoint

S12 done: top attackers, accounts under attack, a 24-hour trend chart and "how many of each" reports, all as LINQ queries with stable ordering, plus a measured look at deferred execution. Next: **S13, Alert events**.
