---
title: "S14: Streaming big logs"
group: "Arc 3: Analysis at scale"
summary: Lazy pipelines and yield return for logs too big to hold in memory.
---
## Why

S11's day of logs is 60,000 lines and 4 MB. Harbor keeps 30 days online, and an incident review means scanning all of them: 1.8 million lines, 120 MB. A busier company's single day can be several gigabytes.

Sentinel reads a log like this: parse every line into a `List<AuthEvent>`, remember every event in a `HashSet` to spot duplicates, sort the list, then run the rules. Every event is in memory, several times over, before the first rule runs. Memory grows with the size of the log, and some day the log is bigger than the machine.

But detection doesn't need the whole log at once. The rules look at one event at a time and keep their own small state (S9, S11). So this lesson builds a **pipeline**: read a line, parse it, drop it if it's a duplicate, enrich it, count it, hand it to the rules, forget it. Each stage is lazy, written with `yield return`, and a `--stream` flag runs the whole scan in one pass without keeping events.

## Pseudocode

- `tools/makemonth.cs`: repeat `day.log` for 30 days to make `data/month.log`.
- `LogPipeline`: lazy stages as extension members: `ParseWith`, `DropDuplicates` (remembering only the last 10 minutes), `Enrich`, `CountInto`, and `Reorder` for small time-order problems.
- `Program`: `--stream` runs rules straight off the pipeline and skips the reports that need every event; `--measure` prints the time and peak memory.
- `ScanSummary`: counts late and allowlisted events, and shows days in `Covers`.

## Code

This lesson starts from the end of S13, including the pager and safe publishing from its challenge (but not the deliberately broken listener).

### Step 1: a month of logs

```csharp
// Writes data/month.log: data/day.log repeated for 30 days, one day later each time.
// Run it from the project folder, after tools/makeday.cs:  dotnet run --file tools/makemonth.cs
using System.Globalization;

const int Days = 30;
string[] day = File.ReadAllLines("data/day.log");   // about 4 MB: fine to hold
using StreamWriter month = new("data/month.log");    // meaning: using = close the file when done, even on errors
for (int d = 0; d < Days; d++)
{
    foreach (string line in day)
    {
        // Every line starts with a timestamp up to the first space: move it d days on.
        int space = line.IndexOf(' ');
        DateTimeOffset at = DateTimeOffset.Parse(line[..space], CultureInfo.InvariantCulture).AddDays(d);
        month.Write(at.ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture));
        month.WriteLine(line.AsSpan(space));
    }
}
Console.WriteLine($"Wrote {day.Length * Days:N0} lines to data/month.log");
```

```text
$ dotnet run --file tools/makemonth.cs
Wrote 1,792,110 lines to data/month.log
```

### Step 2: `LogPipeline.cs`

```csharp
namespace Sentinel;

// The stages between "lines of text" and "events for the rules". Each one is lazy: it takes a sequence,
// returns a sequence, and handles one item at a time. Chained together they read the file once,
// line by line, and never hold the whole log in memory.
// They're extension members (S10), so the stages chain left to right:
//   File.ReadLines(path).ParseWith(parser, summary).DropDuplicates(...).Enrich(geo)...
public static class LogPipeline
{
    extension(IEnumerable<string> lines)
    {
        // meaning: yield return = hand back one item and pause here until the caller asks for the next.
        // A method with yield return doesn't run at all until someone starts a foreach over its result.
        public IEnumerable<AuthEvent> ParseWith(ILogParser parser, ScanSummary summary)
        {
            foreach (string line in lines)
            {
                if (parser.TryParse(line, out AuthEvent? evt))
                    yield return evt;
                else
                    summary.CountMalformed();
            }
        }
    }

    extension(IEnumerable<AuthEvent> events)
    {
        // Drops an event identical to one seen in the last `window` (the same line shipped twice).
        // S4 remembered EVERY event to do this, which is the whole log in memory. Re-sent lines
        // arrive within minutes, so remembering a few minutes is enough.
        public IEnumerable<AuthEvent> DropDuplicates(TimeSpan window, ScanSummary summary)
        {
            HashSet<AuthEvent> recent = [];
            Queue<AuthEvent> arrivals = new();   // the same events in arrival order, so they can be forgotten
            DateTimeOffset newest = DateTimeOffset.MinValue;
            foreach (AuthEvent e in events)
            {
                if (e.Timestamp > newest) newest = e.Timestamp;
                while (arrivals.TryPeek(out AuthEvent? oldest) && oldest.Timestamp < newest - window)
                    recent.Remove(arrivals.Dequeue());

                if (!recent.Add(e))
                {
                    summary.CountDuplicate();
                    continue;
                }
                arrivals.Enqueue(e);
                yield return e;
            }
        }

        // Fill in the country when the log didn't send one.
        public IEnumerable<AuthEvent> Enrich(GeoLookup geo) =>
            events.Select(e => e with { Country = e.Country ?? geo.CountryFor(e.SourceIp) });

        // Counts each event in the summary as it flows past, without changing it.
        public IEnumerable<AuthEvent> CountInto(ScanSummary summary)
        {
            foreach (AuthEvent e in events)
            {
                summary.Count(e);
                yield return e;
            }
        }

        // Puts events back in time order when they're at most `tolerance` out of order. That's all a
        // stream can do: sorting the whole file would mean holding the whole file.
        // Events later than that are passed on at once and counted, never dropped.
        public IEnumerable<AuthEvent> Reorder(TimeSpan tolerance, ScanSummary summary)
        {
            // meaning: PriorityQueue = Dequeue always gives the item with the smallest priority.
            // The priority is (time, arrival number), so events with the same time keep their file order.
            var waiting = new PriorityQueue<AuthEvent, (DateTimeOffset, long)>();
            long arrival = 0;
            DateTimeOffset newest = DateTimeOffset.MinValue;
            DateTimeOffset released = DateTimeOffset.MinValue;

            foreach (AuthEvent e in events)
            {
                if (e.Timestamp < released)
                {
                    summary.CountLate();
                    yield return e;   // too late to put in its place: the rules see it now rather than never
                    continue;
                }
                waiting.Enqueue(e, (e.Timestamp, arrival++));
                if (e.Timestamp > newest) newest = e.Timestamp;

                // Nothing can arrive before newest - tolerance any more (or it's late), so release up to there.
                while (waiting.TryPeek(out AuthEvent? next, out _) && next.Timestamp <= newest - tolerance)
                {
                    released = next.Timestamp;
                    yield return waiting.Dequeue();
                }
            }
            while (waiting.Count > 0)   // the end of the file: release the rest in order
                yield return waiting.Dequeue();
        }
    }
}
```

### Step 3: `ScanSummary.cs`

```csharp
namespace Sentinel;

// A class, not a record: the counts CHANGE as the scan runs, and there's one summary per scan.
public class ScanSummary
{
    public int Events { get; private set; }
    public int Failures { get; private set; }
    public int Malformed { get; private set; }
    public int Duplicates { get; private set; }
    public int Late { get; private set; }
    public int Allowlisted { get; private set; }   // read, but not checked by rules (S11)   // too far out of time order to put back in place (S14)

    // meaning: DateTimeOffset? = Nullable<DateTimeOffset>. null until the first event arrives.
    public DateTimeOffset? Earliest { get; private set; }
    public DateTimeOffset? Latest { get; private set; }

    // meaning: subtracting with a null side gives null, so Covers is null until there are events.
    public TimeSpan? Covers => Latest - Earliest;

    public void Count(AuthEvent e)
    {
        Events++;
        if (e.IsFailure) Failures++;
        if (Earliest is null || e.Timestamp < Earliest) Earliest = e.Timestamp;
        if (Latest is null || e.Timestamp > Latest) Latest = e.Timestamp;
    }

    // "hh" alone would turn 3 days and 2 hours into "02": show the days once a log is that long.
    private string CoversText => Covers switch
    {
        null => "no time at all",
        { TotalDays: >= 1 } c => c.ToString(@"d\d\ hh\:mm\:ss"),
        { } c => c.ToString(@"hh\:mm\:ss"),
    };

    public void CountMalformed() => Malformed++;

    public void CountDuplicate() => Duplicates++;

    public void CountLate() => Late++;

    public void CountAllowlisted() => Allowlisted++;

    public override string ToString() =>
        $"{Events} events, {Failures} failures, {Malformed} malformed lines skipped, {Duplicates} duplicates dropped\n" +
        $"Covers {CoversText}" +
        (Allowlisted > 0 ? $"\n{Allowlisted} events from allowlisted logins not checked by rules" : "") +
        (Late > 0 ? $"\n{Late} events arrived too far out of order to be put back in place" : "");
}
```

### Step 4: `Program.cs`

At the very top, before reading `path`:

```csharp
using System.Diagnostics;   // for Stopwatch and Process
using Sentinel;

// Flags can go anywhere; everything else is positional, as before.
bool stream = args.Contains("--stream");     // read the log once, without keeping it (S14)
bool measure = args.Contains("--measure");   // print the time taken and the peak memory used
args = [.. args.Where(a => a is not ("--stream" or "--measure"))];
var clock = Stopwatch.StartNew();

```

Replace everything from `var summary = new ScanSummary();` down to (not including) `var engine = new RuleEngine(` with:

```csharp
var summary = new ScanSummary();
var geo = new GeoLookup();

// The pipeline. Nothing has been read when this statement finishes: every stage is lazy.
IEnumerable<AuthEvent> pipeline = File.ReadLines(path)
    .ParseWith(parser, summary)
    .DropDuplicates(TimeSpan.FromMinutes(10), summary)
    .Enrich(geo)
    .CountInto(summary);

// Allowlisted logins are counted but never reach the rules.
bool NotAllowlisted(AuthEvent e)
{
    if (!allow.Contains(e)) return true;
    summary.CountAllowlisted();
    return false;
}

List<AuthEvent> events;             // every event, for the reports (left empty when streaming)
List<AuthEvent> checkedEvents;      // the same without allowlisted logins
IEnumerable<AuthEvent> forRules;
if (stream)
{
    // One pass, start to finish: the rules pull events through the pipeline one at a time.
    events = checkedEvents = [];
    forRules = pipeline.Reorder(TimeSpan.FromMinutes(5), summary).Where(NotAllowlisted);
}
else
{
    // Rules read events in time order. Sorting needs every event at once, so this reads the
    // whole file now. meaning: OrderBy keeps events with equal timestamps in file order.
    events = [.. pipeline.OrderBy(e => e.Timestamp)];
    forRules = checkedEvents = [.. events.Where(NotAllowlisted)];
}

```

Where the summary is printed before the alerts, print it only when not streaming:

```csharp
Console.WriteLine();
if (!stream)
{
    Console.WriteLine(summary);   // a stream hasn't read anything yet: its summary comes after the alerts
    Console.WriteLine();
}
```

(The old "N events from allowlisted addresses" line goes: the summary prints it now.) After `if (alerts.Count == 0) Console.WriteLine("No alerts.");` add:

```csharp
if (stream)
    Console.WriteLine($"\n{summary}");
```

After the "Rule state" report, stop before the reports when streaming:

```csharp
if (stream)
{
    Console.WriteLine("\nReports skipped: they need every event in memory, and --stream keeps none.");
    PrintMeasurements();
    return alerts.Count > 0 ? 2 : 0;
}

```

In the reports, replace `forRules` with `checkedEvents` (`forRules` may now be a lazy, one-pass sequence). Finally, call `PrintMeasurements();` just before the final `return`, and add the local function after it:

```csharp
void PrintMeasurements()
{
    if (!measure) return;
    // meaning: PeakWorkingSet64 = the most memory (in bytes) this process has used at any moment.
    long peakMb = Process.GetCurrentProcess().PeakWorkingSet64 / (1024 * 1024);
    Console.WriteLine($"\nTime: {clock.Elapsed.TotalSeconds:0.0}s, peak memory: {peakMb:N0} MB");
}
```

### Step 5: Run it

```text
$ dotnet run -- data/month.log --measure
...
1792020 events, 232050 failures, 0 malformed lines skipped, 90 duplicates dropped
Covers 29d 23:59:57
43200 events from allowlisted logins not checked by rules
...
Time: 9.1s, peak memory: 607 MB
```

```text
$ dotnet run -- data/month.log --stream --measure
...
1792020 events, 232050 failures, 0 malformed lines skipped, 90 duplicates dropped
Covers 29d 23:59:57
43200 events from allowlisted logins not checked by rules
150 repeat(s) held back (same alert, same subject, within 15 minutes):
  Credential stuffing: 192.0.2.250 x150
31 HIGH alert(s): look at these first.
...
Reports skipped: they need every event in memory, and --stream keeps none.

Time: 4.8s, peak memory: 172 MB
```

Both find exactly the same 91 alerts (30 days of the same attacks: brute force, takeover and credential stuffing each day, and the blocklisted login once, because `BlocklistRule` reports each user and address only once per scan). Streaming used about a quarter of the memory and half the time. Your numbers will differ by machine; what matters is how they **grow**. On the one-day log the two modes peak at 126 MB and 111 MB. For 30 times the data, the list mode grew almost five times; the stream grew by about half, and most of that is garbage the collector simply hadn't cleaned up yet (see "Measuring, not guessing").

## How it works

### `yield return`

A method containing `yield return` is an **iterator**. Calling it runs none of its code; it returns a sequence. Each time a `foreach` asks for the next item, the method runs until its next `yield return`, hands that item over, and pauses, keeping all its local variables, until it's asked again.

Chain the stages, and a request from the rule engine travels all the way back: the engine asks `Where` for an event, which asks `Reorder`, which asks `CountInto`, then `Enrich`, `DropDuplicates`, `ParseWith`, and finally `File.ReadLines` reads **one line**. One event flows forward through every stage and into the rules, and the next request starts again. At no point is more than a handful of events alive.

That's S12's deferred execution, used deliberately. The same caution applies: enumerate a pipeline twice and the file is read twice. That's why the non-streaming branch materializes `events` once with `[.. ]`, and why the reports switched to `checkedEvents`.

### What streaming costs

Anything that needs **every** event at once can't stream:

- **Sorting.** `OrderBy` must see the last event before it can return the first. `Reorder` is the streaming compromise: it holds events for 5 minutes and sorts within that, which fixes the small disorder real log shippers produce, but not a log that's hours out of order.
- **Global duplicates.** S4's `HashSet` of every event was the whole log again. `DropDuplicates` remembers only the last 10 minutes, because re-sent lines arrive close together. A duplicate an hour apart is no longer caught, and that's a deliberate trade.
- **Reports** over all events: top attackers, accounts under attack. These need different tools: running totals as events pass (the challenge does the hourly chart that way), or a database (Arc 5).

### Measuring, not guessing

`PeakWorkingSet64` is the most memory the process held at any moment, the number that decides whether a scan fits on a machine. It includes the .NET runtime itself (tens of MB) and garbage the collector hasn't cleaned up yet, so the streaming figure isn't "the size of the rules' state". Compare runs, on different sizes, on the same machine, and look at growth.

> [!PITFALL]
> **A bug that only big logs show.** `Covers` used the format `hh:mm:ss`, which shows the hours **part** of a time span. 29 days, 23 hours and 59 minutes printed as `23:59:57`, perfectly plausible and completely wrong. It's fixed above, but notice how it hid: every sample log until now was shorter than a day. Test with data the size and shape of the real thing.

> [!PITFALL]
> **`File.ReadAllLines` vs `File.ReadLines`.** `ReadAllLines` returns a `string[]` of the whole file, which is everything streaming avoids. `ReadLines` returns a lazy sequence that reads as you go. `tools/makemonth.cs` uses `ReadAllLines` on purpose, because it reads the 4 MB day log, not the month.

> [!NOTE]
> `yield return` can't be used inside a `try` block that has a `catch`, and a method using it can't have `ref` or `out` parameters. When an iterator needs either, move the risky work into a small helper method that returns a value, and call the helper from the iterator.

> [!INTERVIEW]
> "How would you process a log file that's larger than available memory?" Stream it: read line by line (`File.ReadLines`, a `StreamReader`), parse and filter lazily in a pipeline (iterators, `IEnumerable<T>`), and keep only bounded state: per-key windows that expire, recent-only duplicate detection, small reorder buffers. Push anything that needs global views (sorting, top-N over all data) to an external sort, a database, or running aggregates. Then measure peak memory on inputs of increasing size to confirm it stays flat.

> [!CHALLENGE]
> 1. The hourly failure chart (S12) only needs 24 numbers, however long the log. Add a pipeline stage `Tap(Action<AuthEvent> look)` that lets a lambda see each event as it passes, and use it to print "Failures per hour of day" in `--stream` mode.
> 2. A log shipper delivered two lines nine minutes late. Save this as `data/late.log`, run it with and without `--stream`, and explain both the "arrived too far out of order" line and the difference in the alert:
>
> ```text
> 2026-11-18T04:00:00Z FAIL user=rlee ip=198.51.100.90 method=password
> 2026-11-18T04:00:05Z FAIL user=rlee ip=198.51.100.90 method=password
> 2026-11-18T04:00:10Z FAIL user=rlee ip=198.51.100.90 method=password
> 2026-11-18T04:09:00Z OK user=tnguyen ip=10.20.0.5 method=password
> 2026-11-18T04:00:02Z FAIL user=rlee ip=198.51.100.90 method=password
> 2026-11-18T04:00:07Z FAIL user=rlee ip=198.51.100.90 method=password
> ```
>
> 3. Think about it: what kind of late event would make the stream **miss** an alert the sorted scan finds?

> [!CHECK]
> - What happens when you call a method that contains `yield return`?
> - Why does the streaming scan read the file only once, and what would make it read it twice?
> - Which parts of Sentinel can't stream, and what does each do instead?
> - Why does `DropDuplicates` keep a `Queue` as well as a `HashSet`?

## Solution: running totals and late events

Try the challenge before reading this.

**1.** In `LogPipeline`, inside the `extension(IEnumerable<AuthEvent> events)` block:

```csharp
        // Lets `look` see each event as it flows past. For running totals that need no memory of their own.
        public IEnumerable<AuthEvent> Tap(Action<AuthEvent> look)
        {
            foreach (AuthEvent e in events)
            {
                look(e);
                yield return e;
            }
        }

```

In `Program.cs`, declare `int[] failuresByHour = new int[24];` before the `if (stream)`, and add the tap to the streaming pipeline:

```csharp
    forRules = pipeline.Reorder(TimeSpan.FromMinutes(5), summary).Where(NotAllowlisted)
                       .Tap(e => { if (e.IsFailure) failuresByHour[e.Timestamp.UtcDateTime.Hour]++; });
```

Then, in the `if (stream)` block before the early `return`, print the chart from the array (the same bar code as S12):

```csharp
    Console.WriteLine("\nFailures per hour of day (UTC), all days together:");
    int top = failuresByHour.Max();
    for (int hour = 0; hour < 24; hour++)
    {
        string bar = new('#', top == 0 ? 0 : (int)Math.Round(40.0 * failuresByHour[hour] / top));
        Console.WriteLine($"  {hour:00}:00 {failuresByHour[hour],7:N0}  {bar}".TrimEnd());
    }
```

```text
$ dotnet run -- data/month.log --stream
...
Failures per hour of day (UTC), all days together:
  00:00   3,600  #############
  01:00   3,600  #############
  ...
  13:00  11,160  ########################################
  ...
  23:00   4,140  ###############
```

Exactly 30 times the single day's numbers, as it should be for a repeated day, in 24 integers of memory. Many reports work this way: a running total, a running maximum, a count per small key. Top-N over millions of addresses doesn't, because you can't know which addresses will end up on top until the end.

**2.**

```text
$ dotnet run -- data/late.log
...
[MEDIUM] Brute force: rlee, 5 failures in 10s from 198.51.100.90
```

```text
$ dotnet run -- data/late.log --stream
...
[MEDIUM] Brute force: rlee, 5 failures in 7s from 198.51.100.90

6 events, 5 failures, 0 malformed lines skipped, 0 duplicates dropped
Covers 00:09:00
2 events arrived too far out of order to be put back in place
```

When the 04:09:00 line arrives, `Reorder` releases everything up to 04:04:00, including the failures at 04:00:00, 04:00:05 and 04:00:10. The lines for 04:00:02 and 04:00:07 come after that, so they can't be put back in place: they're counted as late and passed to the rules immediately. The rule still sees five failures within 10 minutes and alerts, but its window got them out of order, so "the oldest in the window" is 04:00:00 and "now" is the 04:00:07 event: 7 seconds instead of 10. The detection survived; the detail is slightly off. That's the S9 pitfall ("windows need time order"), now visible.

**3.** One where order **is** the detection. The takeover rule looks for failures *then* a success. If the success is released first and the failures arrive late, the rule sees a success with no failures before it, ends the run, and then sees five failures with no success after them. The sorted scan would raise a HIGH alert; the stream raises nothing (or only the brute-force MEDIUM). That's why `Late` is counted and printed: a scan with late events should be re-run sorted, or the tolerance raised.

## Checkpoint

S14 done: a lazy pipeline of `yield return` stages, a one-pass `--stream` scan that finds the same 91 alerts in a month of logs with a fraction of the memory, `--measure` to prove it, and a clear list of what can't stream. Next: **S15, Errors and results**.
