---
title: "M19: Iterators and IEnumerable"
group: "Part 3: Collections and functional C#"
summary: How foreach works, IEnumerable and IEnumerator, yield return, lazy pipelines and their pitfalls.
decks: [csharp]
---
## What you'll learn

- What `foreach` really does: `IEnumerable<T>` and `IEnumerator<T>`
- Writing sequences with `yield return` and `yield break`
- Lazy evaluation, step by step, and infinite sequences
- Writing your own LINQ-style operators
- The late-validation pitfall, and the local-function fix
- `finally` and `using` inside iterators, and what happens when the loop stops early
- Streaming a file far bigger than memory

## What foreach really does

M16's collections and M18's LINQ all share one interface: `IEnumerable<T>`. It has a single method, `GetEnumerator()`, which returns an `IEnumerator<T>`: a cursor with `MoveNext()` (advance, return `false` at the end), `Current` (the item under the cursor) and `Dispose()`. A `foreach` loop is shorthand for driving that cursor:

```csharp
List<string> names = ["Ada", "Linus", "Grace"];

// What foreach does for you:
using (IEnumerator<string> e = names.GetEnumerator())
{
    while (e.MoveNext())
        Console.WriteLine(e.Current);
}
```

```text
Ada
Linus
Grace
```

Anything with a `GetEnumerator` works in `foreach`: arrays, lists, dictionaries, strings (as characters), `File.ReadLines`, and LINQ queries. The `using` matters: some enumerators hold a file or a database connection open, and `Dispose` releases it even if the loop ends early.

> [!PYTHON]
> `IEnumerable<T>` is Python's iterable and `IEnumerator<T>` its iterator. `MoveNext` plus `Current` is `next()`, with `false` instead of `StopIteration`. `yield return` works just like `yield` in a generator function.

## yield return: sequences the easy way

Writing an enumerator class by hand means a state machine with fields for where you are. The compiler will write it for you: any method that returns `IEnumerable<T>` and contains `yield return` becomes an **iterator**. Each `yield return` hands one item to the caller and pauses the method right there; the next `MoveNext` resumes it on the following line.

```csharp
static IEnumerable<int> Countdown(int from)
{
    Console.WriteLine("  (starting)");
    for (int i = from; i > 0; i--)
    {
        Console.WriteLine($"  (about to yield {i})");
        yield return i;
    }
    Console.WriteLine("  (finished)");
}

var numbers = Countdown(3);
Console.WriteLine("Created the sequence");
foreach (var n in numbers)
    Console.WriteLine($"Got {n}");
```

```text
Created the sequence
  (starting)
  (about to yield 3)
Got 3
  (about to yield 2)
Got 2
  (about to yield 1)
Got 1
  (finished)
```

Read the order carefully. Calling `Countdown(3)` runs **none** of its body: "(starting)" only appears when the loop asks for the first item. After that the method and the loop take turns, one item at a time. This is **lazy evaluation**, the same deferred execution you met in M18: LINQ's operators are iterators too.

`yield break` ends the sequence early, like `return` in a normal method:

```csharp
static IEnumerable<string> UntilBlank(IEnumerable<string> lines)
{
    foreach (var line in lines)
    {
        if (string.IsNullOrWhiteSpace(line)) yield break;   // stop the sequence here
        yield return line.Trim();
    }
}

string[] input = ["  first", "second ", "", "never seen"];
Console.WriteLine(string.Join(" | ", UntilBlank(input)));
```

```text
first | second
```

## Infinite sequences

Because items are produced only when asked for, a sequence can go on forever. The caller decides how much to take:

```csharp
static IEnumerable<long> Fibonacci()
{
    long a = 0, b = 1;
    while (true)
    {
        yield return a;
        (a, b) = (b, a + b);
    }
}

Console.WriteLine(string.Join(", ", Fibonacci().Take(10)));
Console.WriteLine(Fibonacci().First(n => n > 1_000_000));
Console.WriteLine(Fibonacci().Skip(90).First());
```

```text
0, 1, 1, 2, 3, 5, 8, 13, 21, 34
1346269
2880067194370816120
```

`while (true)` in an iterator is fine; only a caller that asks for everything (`ToList()`, `Count()`, `foreach` without a `break`) would never finish.

> [!PITFALL]
> `Fibonacci().Count()` or `Fibonacci().OrderBy(x => x)` never returns: they need the whole sequence. Operators like `Take`, `First`, `TakeWhile` and `Any` stop as soon as they have their answer, so they're safe on infinite sequences.

## The late-validation pitfall

Since an iterator's body runs only when enumeration starts, so do its argument checks:

```csharp
static IEnumerable<string> Repeat(string text, int times)
{
    if (times < 0) throw new ArgumentOutOfRangeException(nameof(times));
    for (int i = 0; i < times; i++) yield return text;
}

var echoes = Repeat("hi", -1);                 // no exception here...
Console.WriteLine("Created the sequence");
try
{
    foreach (var e in echoes) Console.WriteLine(e);   // ...it comes here
}
catch (ArgumentOutOfRangeException ex)
{
    Console.WriteLine($"Thrown while looping: {ex.ParamName}");
}
```

```text
Created the sequence
Thrown while looping: times
```

The bug is in the line that called `Repeat` with `-1`, but the exception appears later, wherever the sequence is first used, possibly in another method, far from the cause. The fix is to split the method in two: an ordinary method that checks its arguments right away, and a **local function** that holds the `yield`:

```csharp
static IEnumerable<string> Repeat(string text, int times)
{
    ArgumentOutOfRangeException.ThrowIfNegative(times);   // runs when Repeat is called
    return Iterator();

    IEnumerable<string> Iterator()                         // a local function holds the yield
    {
        for (int i = 0; i < times; i++) yield return text;
    }
}

try
{
    var echoes = Repeat("hi", -1);
}
catch (ArgumentOutOfRangeException ex)
{
    Console.WriteLine($"Thrown at the call: {ex.ParamName}");
}
```

```text
Thrown at the call: times
```

This is exactly how .NET's own LINQ operators are written. `ArgumentNullException.ThrowIfNull` and `ArgumentOutOfRangeException.ThrowIfNegative` (and `ThrowIfLessThan`, `ThrowIfGreaterThan`, ...) are one-line guards that fill in the parameter name for you.

## Cleaning up: finally in iterators

An iterator can hold a resource across `yield return`s. When the caller stops early (with `break`, `return`, an exception, or an operator like `First`), `foreach` disposes the enumerator, and the iterator's `finally` blocks and `using` declarations run:

```csharp
static IEnumerable<string> ReadNumbered(string path)
{
    using var reader = new StreamReader(path);
    Console.WriteLine("  (file opened)");
    try
    {
        int n = 0;
        while (reader.ReadLine() is { } line)
            yield return $"{++n}: {line}";
    }
    finally
    {
        Console.WriteLine("  (finally: closing the file)");
    }
}

File.WriteAllLines("demo.txt", ["alpha", "beta", "gamma", "delta"]);
foreach (var line in ReadNumbered("demo.txt"))
{
    Console.WriteLine(line);
    if (line.StartsWith("2:")) break;          // leave early
}
Console.WriteLine("After the loop");
```

```text
  (file opened)
1: alpha
2: beta
  (finally: closing the file)
After the loop
```

So an iterator that opens a file is safe to abandon halfway. It's only unsafe if someone calls `GetEnumerator()` by hand and never disposes it, which is one more reason to let `foreach` do the work.

> [!NOTE]
> You can't `yield return` inside a `catch` block, or inside a `try` that has a `catch` (only `try`/`finally` is allowed around a `yield`). Parse errors inside an iterator are usually handled with `TryParse`-style methods instead of exceptions, which is faster anyway.

## Writing your own operators

LINQ operators are extension methods on `IEnumerable<T>` that are iterators themselves. Writing one is a handful of lines. Here are `Keep` (our own `Where`) and `Batch` (a hand-made version of the built-in `Chunk`), both from the project:

```csharp
// Sequences.cs (excerpt)
public static IEnumerable<T> Keep<T>(this IEnumerable<T> source, Func<T, bool> predicate)
{
    ArgumentNullException.ThrowIfNull(source);       // checked now, not on the first MoveNext
    ArgumentNullException.ThrowIfNull(predicate);
    return Iterator();

    IEnumerable<T> Iterator()
    {
        foreach (var item in source)
            if (predicate(item)) yield return item;
    }
}
```

Before writing one, check whether .NET already has it. Some that people often write by hand:

```csharp
int[] data = [3, 8, 1, 9, 4, 7, 2];

foreach (var chunk in data.Chunk(3))
    Console.WriteLine(string.Join(",", chunk));

var pairs = data.Zip(data.Skip(1));            // each item with the next one
Console.WriteLine(string.Join(" ", pairs.Select(p => p.Second - p.First)));
```

```text
3,8,1
9,4,7
2
5 -7 8 -5 3 -5
```

`Chunk` (fixed-size groups), `Zip` (pair up two sequences), `Index` (items with their position, .NET 9), `DistinctBy`, `MaxBy`, `CountBy` and `AggregateBy` all exist already.

## Enumerate once

Every enumeration of a lazy sequence runs the iterator again from the start. That's fine for a cheap calculation and wasteful (or wrong) for anything expensive or with side effects:

```csharp
IEnumerable<int> Expensive()
{
    for (int i = 1; i <= 3; i++)
    {
        Console.Write($"[compute {i}]");
        yield return i * 10;
    }
}

var values = Expensive();
Console.WriteLine($" count={values.Count()}");
Console.WriteLine($" max={values.Max()}");

var cached = Expensive().ToList();             // run once, keep the results
Console.WriteLine($" count={cached.Count} max={cached.Max()}");
```

```text
[compute 1][compute 2][compute 3] count=3
[compute 1][compute 2][compute 3] max=30
[compute 1][compute 2][compute 3] count=3 max=30
```

Rider warns about "possible multiple enumeration", and so does the .NET analyzer rule CA1851 if you turn it on. When you need the items more than once, materialise them with `ToList()` or `ToArray()` first. When you only need them once, stay lazy, as the project does.

## Practice

**1.** Write `Squares()`, an infinite sequence of 1, 4, 9, 16, ..., and print the first square greater than 500.

:::solution
```csharp
static IEnumerable<int> Squares()
{
    for (int i = 1; ; i++) yield return i * i;
}

Console.WriteLine(Squares().First(s => s > 500));   // 529
```
:::

**2.** Write `EveryNth<T>(this IEnumerable<T> source, int n)` that returns items 0, n, 2n, ... It must throw `ArgumentOutOfRangeException` **at the call** if `n < 1`.

:::hint
Validate in the outer method, then return a local iterator function that counts with an index and yields when `index % n == 0`.
:::

:::solution
```csharp
var letters = "abcdefghij".EveryNth(3);
Console.WriteLine(string.Concat(letters));           // adgj

static class Extensions
{
    public static IEnumerable<T> EveryNth<T>(this IEnumerable<T> source, int n)
    {
        ArgumentNullException.ThrowIfNull(source);
        ArgumentOutOfRangeException.ThrowIfLessThan(n, 1);
        return Iterator();

        IEnumerable<T> Iterator()
        {
            int index = 0;
            foreach (var item in source)
                if (index++ % n == 0) yield return item;
        }
    }
}
```
:::

**3.** What does this print?

```csharp
static IEnumerable<int> Numbers()
{
    try
    {
        yield return 1;
        yield return 2;
    }
    finally
    {
        Console.WriteLine("cleanup");
    }
}

Console.WriteLine(Numbers().First());
```

:::answer
`cleanup` then `1`. `First` takes one item and then stops enumerating, so it disposes the enumerator, which runs the `finally` block before `First` returns its result to `Console.WriteLine`.
:::

## Project: Log file streamer

> [!PROJECT]
> Build `LogStream`, a console app with two commands:
> 1. `generate FILE LINES` writes that many lines from an **infinite**, seeded generator of realistic log lines (`2026-03-01T00:00:00.267Z INFO search Cache miss id=26259`), with about 1 in 500 deliberately malformed;
> 2. `scan FILE` streams the file with `File.ReadLines`, parses it lazily (counting and skipping bad lines), keeps only `ERROR` entries with your own `Keep` operator, groups them with your own `Batch(1000)`, and prints errors per service, the top three error messages, the time taken and the peak memory;
> 3. both operators validate their arguments at the call;
> 4. `scan` must work on a 5-million-line file with the .NET heap capped at 32 MB.

:::hint
Put the parser in `LogEntry.TryParse(string line, out LogEntry? entry)` using `line.Split(' ', 4)`: the timestamp, level, service and the rest of the message. Then the iterator that parses is a `foreach` with one `if`.
:::

:::hint
The generator never ends, so `generate` uses `Generator.Lines(42).Take(count)`. `File.WriteAllLines` accepts an `IEnumerable<string>` and writes as it goes, so no list of lines is ever built.
:::

:::solution Project solution
Create the project with `dotnet new console -n LogStream`, then add these files.

```csharp
// LogEntry.cs
namespace LogStream;

public enum Level { Debug, Info, Warn, Error }

public record LogEntry(DateTime Time, Level Level, string Service, string Message)
{
    // Line format: 2026-03-01T10:15:00Z ERROR payments Card declined for order 1042
    public static bool TryParse(string line, out LogEntry? entry)
    {
        entry = null;
        var parts = line.Split(' ', 4);
        if (parts.Length < 4) return false;
        if (!DateTime.TryParse(parts[0], null, System.Globalization.DateTimeStyles.AdjustToUniversal, out var time))
            return false;
        if (!Enum.TryParse<Level>(parts[1], ignoreCase: true, out var level) || !Enum.IsDefined(level))
            return false;
        entry = new LogEntry(time, level, parts[2], parts[3]);
        return true;
    }
}
```

```csharp
// Sequences.cs
namespace LogStream;

public static class Sequences
{
    /// <summary>Parses lines lazily; bad lines are counted in <paramref name="stats"/> and skipped.</summary>
    public static IEnumerable<LogEntry> ParseEntries(this IEnumerable<string> lines, ParseStats stats)
    {
        ArgumentNullException.ThrowIfNull(lines);
        ArgumentNullException.ThrowIfNull(stats);
        return Iterator();

        IEnumerable<LogEntry> Iterator()
        {
            foreach (var line in lines)
            {
                stats.Lines++;
                if (LogEntry.TryParse(line, out var entry)) yield return entry!;
                else stats.Skipped++;
            }
        }
    }

    /// <summary>Our own Where: keeps the items that match.</summary>
    public static IEnumerable<T> Keep<T>(this IEnumerable<T> source, Func<T, bool> predicate)
    {
        ArgumentNullException.ThrowIfNull(source);       // checked now, not on the first MoveNext
        ArgumentNullException.ThrowIfNull(predicate);
        return Iterator();

        IEnumerable<T> Iterator()
        {
            foreach (var item in source)
                if (predicate(item)) yield return item;
        }
    }

    /// <summary>Groups items into arrays of up to <paramref name="size"/> (like the built-in Chunk).</summary>
    public static IEnumerable<T[]> Batch<T>(this IEnumerable<T> source, int size)
    {
        ArgumentNullException.ThrowIfNull(source);
        ArgumentOutOfRangeException.ThrowIfLessThan(size, 1);
        return Iterator();

        IEnumerable<T[]> Iterator()
        {
            var buffer = new List<T>(size);
            foreach (var item in source)
            {
                buffer.Add(item);
                if (buffer.Count == size)
                {
                    yield return buffer.ToArray();
                    buffer.Clear();
                }
            }
            if (buffer.Count > 0) yield return buffer.ToArray();   // the last, shorter batch
        }
    }
}

public sealed class ParseStats
{
    public long Lines { get; set; }
    public long Skipped { get; set; }
}
```

```csharp
// Generator.cs
namespace LogStream;

public static class Generator
{
    static readonly string[] Services = ["auth", "payments", "search", "email", "api"];
    static readonly string[] Messages =
    [
        "Request completed", "Cache miss", "Slow query", "Card declined",
        "Login failed", "Token expired", "Connection reset", "Disk almost full",
    ];

    /// <summary>An endless, repeatable stream of log lines, with about 1 in 500 malformed.</summary>
    public static IEnumerable<string> Lines(int seed)
    {
        var rng = new Random(seed);
        var time = new DateTime(2026, 3, 1, 0, 0, 0, DateTimeKind.Utc);
        while (true)                                   // infinite: the caller decides how many
        {
            time = time.AddMilliseconds(rng.Next(1, 400));
            if (rng.Next(500) == 0) { yield return "garbage line"; continue; }
            var level = rng.Next(100) switch { < 10 => Level.Debug, < 80 => Level.Info, < 95 => Level.Warn, _ => Level.Error };
            var service = Services[rng.Next(Services.Length)];
            var message = Messages[rng.Next(Messages.Length)];
            yield return $"{time:yyyy-MM-ddTHH:mm:ss.fffZ} {level.ToString().ToUpperInvariant()} {service} {message} id={rng.Next(100_000)}";
        }
    }
}
```

```csharp
// Program.cs
using System.Diagnostics;
using LogStream;

if (args is ["generate", var path, var countText] && int.TryParse(countText, out var count) && count > 0)
{
    File.WriteAllLines(path, Generator.Lines(seed: 42).Take(count));   // streams: never builds a list
    Console.WriteLine($"wrote {count:N0} lines to {path} ({new FileInfo(path).Length / 1024.0 / 1024.0:F1} MB)");
    return 0;
}

if (args is ["scan", var file] && File.Exists(file))
{
    var clock = Stopwatch.StartNew();
    var stats = new ParseStats();
    var errorsByService = new Dictionary<string, int>();
    var messageCounts = new Dictionary<string, int>();
    long batches = 0;

    var errors = File.ReadLines(file)                  // one line at a time
        .ParseEntries(stats)
        .Keep(e => e.Level == Level.Error);

    foreach (var batch in errors.Batch(1_000))
    {
        batches++;
        foreach (var e in batch)
        {
            errorsByService[e.Service] = errorsByService.GetValueOrDefault(e.Service) + 1;
            var text = e.Message[..e.Message.LastIndexOf(" id=", StringComparison.Ordinal)];
            messageCounts[text] = messageCounts.GetValueOrDefault(text) + 1;
        }
    }

    Console.WriteLine($"{stats.Lines:N0} lines, {stats.Skipped:N0} skipped, {errorsByService.Values.Sum():N0} errors in {batches:N0} batches");
    foreach (var (service, n) in errorsByService.OrderByDescending(p => p.Value))
        Console.WriteLine($"  {service,-10} {n,8:N0}");
    Console.WriteLine("Top error messages:");
    foreach (var (text, n) in messageCounts.OrderByDescending(p => p.Value).Take(3))
        Console.WriteLine($"  {n,8:N0}  {text}");
    Console.WriteLine($"{clock.Elapsed.TotalSeconds:F1} s, peak memory {Process.GetCurrentProcess().PeakWorkingSet64 / 1024 / 1024} MB");
    return 0;
}

Console.Error.WriteLine("usage: LogStream generate FILE LINES | LogStream scan FILE");
return 2;
```

```text
$ dotnet run -c Release -- generate app.log 5000000
wrote 5,000,000 lines to app.log (283.8 MB)
$ dotnet run -c Release -- scan app.log
5,000,000 lines, 10,036 skipped, 248,502 errors in 249 batches
  auth         49,872
  email        49,762
  payments     49,745
  api          49,651
  search       49,472
Top error messages:
    31,421  Disk almost full
    31,203  Connection reset
    31,054  Slow query
1.7 s, peak memory 295 MB
```

Peak memory says 295 MB, but that's the garbage collector being relaxed because the machine has memory to spare, not data the program keeps. Cap the heap at 32 MB with the `DOTNET_GCHeapHardLimit` environment variable (a hexadecimal number of bytes) and the scan still works, because only one line and one batch are alive at a time:

```text
$ DOTNET_GCHeapHardLimit=0x2000000 dotnet bin/Release/net10.0/LogStream.dll scan app.log
...
1.7 s, peak memory 49 MB
```

A version that starts with `File.ReadAllLines(path)` peaks at 827 MB on the same file and, with the same 32 MB cap, stops with `Out of memory.`
:::

> [!CHALLENGE]
> Add `--follow`: after reaching the end of the file, keep waiting for new lines (like `tail -f`) and print each new error as it arrives. Write it as an iterator, `FollowLines(path)`, that never ends; the existing `ParseEntries` and `Keep` work on it unchanged. Stop cleanly on Ctrl+C with `Console.CancelKeyPress`.

## Quick reference

| Need | Use |
|---|---|
| A sequence anything can `foreach` | return `IEnumerable<T>` |
| Produce items one at a time | `yield return item;` |
| End the sequence early | `yield break;` |
| Validate arguments at the call | check in the outer method, `yield` in a local function |
| One-line argument guards | `ArgumentNullException.ThrowIfNull(x)`, `ArgumentOutOfRangeException.ThrowIfNegative(n)` |
| Endless sequence | `while (true) { ... yield return ...; }` with `Take`/`First` at the call site |
| Fixed-size groups | `source.Chunk(size)` |
| Use the results more than once | `ToList()` / `ToArray()` once, then reuse |
| Stream a big file | `File.ReadLines(path)` (not `ReadAllLines`) |
| Cap the .NET heap (testing) | `DOTNET_GCHeapHardLimit=0x2000000` (32 MB) |

## Self-check

**Q1.** A method returns `IEnumerable<int>` and contains `yield return`. When does its first line run?

:::answer
On the first `MoveNext()`, that is, when someone starts enumerating (a `foreach`, `ToList()`, `First()` ...). Calling the method only creates the iterator object.
:::

**Q2.** Why do .NET's own LINQ operators put the `yield` code in a separate inner method?

:::answer
So that argument checks run immediately when the operator is called. If the checks were in the iterator body, a bad argument would only throw on the first `MoveNext`, which could be much later and far away from the bug.
:::

**Q3.** A loop over `ReadNumbered(path)` breaks after the second line. Is the file closed?

:::answer
Yes. Leaving a `foreach` disposes the enumerator, which runs the iterator's `finally` blocks and `using` disposals. The file stays open only if the enumerator is never disposed (for example, calling `GetEnumerator()` by hand without `using`).
:::

**Q4.** What's wrong with `var errors = ParseLog(path).Where(IsError); Console.WriteLine(errors.Count()); foreach (var e in errors) ...`?

:::answer
The query is enumerated twice, so the whole file is read and parsed twice. Either do both jobs in one pass, or call `ToList()` once if the results are small enough to keep.
:::
