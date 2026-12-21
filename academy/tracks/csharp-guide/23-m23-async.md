---
title: "M23: Async and await"
group: "Part 4: Robust code"
summary: Task and Task<T>, async/await, concurrency with WhenAll, cancellation, async streams, Channel<T>, and the classic pitfalls.
decks: [csharp]
---
## What you'll learn

- What `await` actually does, and why it doesn't block a thread
- `Task`, `Task<T>` and `ValueTask`
- Running work concurrently with `WhenAll` and `WhenAny`, and limiting how much runs at once
- `CancellationToken` and timeouts
- Async streams (`IAsyncEnumerable<T>`) and `Channel<T>`
- The classic pitfalls: `async void`, `.Result`, and forgotten `await`s

## Why async?

Most slow things a program does aren't work for the CPU: they're **waiting**, for a disk, a database, a web server or a user. Synchronous code holds a whole thread while it waits. In a desktop app that thread is the UI thread, so the window freezes; in a web server each waiting request holds a thread, and the server runs out of them.

`async` and `await` let a method say "start this, and come back to me when it's finished", and give the thread back in the meantime. The method still reads top to bottom, like ordinary code:

```csharp
using System.Diagnostics;

var sw = Stopwatch.StartNew();
string a = await MakeTeaAsync("Ada");          // waits 500 ms
string b = await MakeTeaAsync("Lin");          // then another 500 ms
Console.WriteLine($"{a}, {b}: {sw.ElapsedMilliseconds / 100 * 100} ms one after the other");

sw.Restart();
Task<string> first = MakeTeaAsync("Ada");      // start both...
Task<string> second = MakeTeaAsync("Lin");
string[] both = await Task.WhenAll(first, second);   // ...then wait for both
Console.WriteLine($"{string.Join(", ", both)}: {sw.ElapsedMilliseconds / 100 * 100} ms together");

static async Task<string> MakeTeaAsync(string who)
{
    await Task.Delay(500);                     // the kettle: no thread is busy while we wait
    return $"tea for {who}";
}
```

```text
tea for Ada, tea for Lin: 1000 ms one after the other
tea for Ada, tea for Lin: 500 ms together
```

The two halves differ in one thing: whether we `await` each task as soon as it starts, or start both first and then await them together. That one idea, **start first, await later**, is how you get concurrency from async code.

> [!PYTHON]
> It's the same model as Python's `asyncio`: `async def` and `await`, `asyncio.gather` is `Task.WhenAll`, and `asyncio.sleep` is `Task.Delay`. One difference: a C# `Task` starts running as soon as you call the method, while a Python coroutine does nothing until it's awaited or scheduled.

## What await does

An `async` method runs normally until it reaches an `await` on something that hasn't finished. Then it **returns** to its caller (handing back a `Task` that represents "the rest of me"), and the compiler arranges for the rest of the method to run when the awaited thing completes:

```csharp
Console.WriteLine($"Main starts on thread {Environment.CurrentManagedThreadId}");
Task<int> work = CountAsync();
Console.WriteLine("Main carries on while CountAsync waits");
Console.WriteLine($"Result: {await work}");

static async Task<int> CountAsync()
{
    Console.WriteLine("CountAsync runs synchronously until its first await");
    await Task.Delay(100);
    Console.WriteLine("CountAsync resumes after the delay");
    return 42;
}
```

```text
Main starts on thread 1
CountAsync runs synchronously until its first await
Main carries on while CountAsync waits
CountAsync resumes after the delay
Result: 42
```

Behind the scenes the compiler rewrites the method into a small state machine, much like it does for `yield return` (M19). In a console app or a web server, the rest of the method resumes on a thread-pool thread; in a desktop app it resumes on the UI thread, so it can update the window.

## Task, Task<T> and ValueTask

| Return type | Means |
|---|---|
| `Task` | an operation that finishes, with no value (the async `void`) |
| `Task<T>` | an operation that finishes with a `T` |
| `ValueTask<T>` | the same, but cheaper when the result is often ready immediately |
| `IAsyncEnumerable<T>` | a sequence whose items arrive over time |

A `Task` is an object, so every call allocates. `ValueTask<T>` avoids that when the answer is already known, as with a cache hit:

```csharp
var cache = new PriceCache();
Console.WriteLine(await cache.GetPriceAsync("KB-01"));   // slow path: "fetches"
Console.WriteLine(await cache.GetPriceAsync("KB-01"));   // fast path: no Task allocated
Console.WriteLine(cache.Fetches);

class PriceCache
{
    readonly Dictionary<string, decimal> _prices = new();
    public int Fetches { get; private set; }

    public ValueTask<decimal> GetPriceAsync(string sku) =>
        _prices.TryGetValue(sku, out var price)
            ? ValueTask.FromResult(price)                // finished already: no allocation
            : new ValueTask<decimal>(FetchAsync(sku));   // really asynchronous

    async Task<decimal> FetchAsync(string sku)
    {
        await Task.Delay(50);
        Fetches++;
        return _prices[sku] = 49.99m;
    }
}
```

```text
49.99
49.99
1
```

> [!PITFALL]
> A `ValueTask` may be awaited **once**. Don't store it, await it twice or call `.Result` on it. If you need to, call `.AsTask()` first. When in doubt, return `Task<T>`: `ValueTask` is an optimisation for hot paths, not the default.

## WhenAll and WhenAny

`Task.WhenAll` waits for every task and gives back all the results, in the same order as the tasks. `Task.WhenAny` finishes as soon as one of them does, which is handy for racing mirrors or adding a timeout:

```csharp
using System.Diagnostics;

var sw = Stopwatch.StartNew();
Task<string> slow = Delayed("mirror A", 800);
Task<string> fast = Delayed("mirror B", 300);
Task<string> winner = await Task.WhenAny(slow, fast);
Console.WriteLine($"{await winner} answered first after ~{sw.ElapsedMilliseconds / 100 * 100} ms");

Task<string> work = Delayed("report", 2000);
if (await Task.WhenAny(work, Task.Delay(500)) != work)
    Console.WriteLine("report: gave up waiting after 500 ms");

try
{
    await Delayed("report", 2000).WaitAsync(TimeSpan.FromMilliseconds(500));
}
catch (TimeoutException)
{
    Console.WriteLine("WaitAsync threw TimeoutException");
}

static async Task<string> Delayed(string name, int ms)
{
    await Task.Delay(ms);
    return name;
}
```

```text
mirror B answered first after ~300 ms
report: gave up waiting after 500 ms
WaitAsync threw TimeoutException
```

Giving up waiting doesn't stop the work: the "report" tasks keep running in the background. To really stop work, you need cancellation (below). `WaitAsync` (.NET 6 and later) is the tidy way to add a timeout to any task.

When several tasks in `WhenAll` fail, `await` rethrows only the first exception. The rest are on the task's `Exception` property:

```csharp
var tasks = new[] { Fail("A", 100), Fail("B", 200), Ok() };
Task all = Task.WhenAll(tasks);
try
{
    await all;
}
catch (Exception ex)
{
    Console.WriteLine($"await rethrew only: {ex.Message}");
    Console.WriteLine($"all errors: {string.Join(", ", all.Exception!.InnerExceptions.Select(e => e.Message))}");
    Console.WriteLine($"the good one still finished: {tasks[2].IsCompletedSuccessfully}");
}

static async Task Fail(string name, int ms) { await Task.Delay(ms); throw new InvalidOperationException($"{name} failed"); }
static async Task Ok() => await Task.Delay(50);
```

```text
await rethrew only: A failed
all errors: A failed, B failed
the good one still finished: True
```

## Limiting concurrency

Starting 10,000 downloads at once would overwhelm the server (and probably your network). Limit how many run at a time with a `SemaphoreSlim`, or let `Parallel.ForEachAsync` do it for you:

```csharp
using System.Diagnostics;

var gate = new SemaphoreSlim(3);              // at most 3 inside at once
int inside = 0, most = 0;
var sw = Stopwatch.StartNew();

var jobs = Enumerable.Range(1, 9).Select(async i =>
{
    await gate.WaitAsync();
    try
    {
        int now = Interlocked.Increment(ref inside);
        InterlockedMax(ref most, now);
        await Task.Delay(300);                // the "download"
    }
    finally
    {
        Interlocked.Decrement(ref inside);
        gate.Release();                       // always, even if the work throws
    }
});
await Task.WhenAll(jobs);
Console.WriteLine($"9 jobs, at most {most} at once, ~{sw.ElapsedMilliseconds / 100 * 100} ms");

sw.Restart();
await Parallel.ForEachAsync(Enumerable.Range(1, 9), new ParallelOptions { MaxDegreeOfParallelism = 3 },
    async (i, ct) => await Task.Delay(300, ct));
Console.WriteLine($"Parallel.ForEachAsync: ~{sw.ElapsedMilliseconds / 100 * 100} ms");

static void InterlockedMax(ref int target, int value)
{
    int seen;
    while ((seen = target) < value && Interlocked.CompareExchange(ref target, value, seen) != seen) { }
}
```

```text
9 jobs, at most 3 at once, ~900 ms
Parallel.ForEachAsync: ~900 ms
```

Nine 300 ms jobs, three at a time, take about 900 ms: three rounds. The `try`/`finally` around the semaphore matters: if a job throws without releasing, the slot is lost for good, and enough of those hangs the program.

> [!NOTE]
> `Parallel.ForEachAsync` (.NET 6 and later) is the simplest choice when you have a list of items to process with a limit. Use `SemaphoreSlim` when the throttled work is scattered across your code, such as "at most 5 calls to this API at a time" anywhere in an app.

## Cancellation

Long operations should be stoppable: the user clicks Cancel, a web request is abandoned, or a timeout passes. .NET does this cooperatively, with a `CancellationTokenSource` that owns the "stop" button and `CancellationToken`s that code checks:

```csharp
using var cts = new CancellationTokenSource();
cts.CancelAfter(TimeSpan.FromMilliseconds(350));   // or call cts.Cancel() from a button or Ctrl+C

try
{
    await CopyFilesAsync(10, cts.Token);
}
catch (OperationCanceledException)
{
    Console.WriteLine("stopped cleanly");
}

static async Task CopyFilesAsync(int count, CancellationToken ct)
{
    for (int i = 1; i <= count; i++)
    {
        ct.ThrowIfCancellationRequested();         // check between steps
        await Task.Delay(100, ct);                 // and pass it to everything that waits
        Console.WriteLine($"copied file {i}");
    }
}
```

```text
copied file 1
copied file 2
copied file 3
stopped cleanly
```

The rules:

- Methods that may take a while take a `CancellationToken ct = default` as their **last** parameter, and pass it on to everything they await.
- Cancellation shows up as an `OperationCanceledException` (or its subclass `TaskCanceledException`). It's not an error: catch it where the cancel was requested, and let it pass everywhere else.
- `CancellationTokenSource.CreateLinkedTokenSource(ct)` combines the caller's token with your own timeout, which the project uses.

## Async streams

`IAsyncEnumerable<T>` is an iterator (M19) whose items arrive over time: rows from a database, lines from a socket, readings from a sensor. Produce it with `async` + `yield return`, and consume it with `await foreach`:

```csharp
using System.Runtime.CompilerServices;

using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(5));
await foreach (var reading in ReadSensorAsync("boiler", cts.Token))
{
    Console.WriteLine($"{reading.Sensor}: {reading.Celsius} °C");
    if (reading.Celsius > 80) break;               // stops the producer too
}

static async IAsyncEnumerable<(string Sensor, int Celsius)> ReadSensorAsync(
    string sensor, [EnumeratorCancellation] CancellationToken ct = default)
{
    int temperature = 60;
    try
    {
        while (true)
        {
            await Task.Delay(100, ct);             // waiting for the next value from the device
            temperature += 7;
            yield return (sensor, temperature);
        }
    }
    finally
    {
        Console.WriteLine("sensor closed");        // runs on break, too
    }
}
```

```text
boiler: 67 °C
boiler: 74 °C
boiler: 81 °C
sensor closed
```

`[EnumeratorCancellation]` connects a token passed with `.WithCancellation(ct)` to the iterator's parameter. Like a normal iterator, `break` runs the `finally` block, so the sensor is closed properly.

## Channel<T>: producers and consumers

A `Channel<T>` is an async queue: one part of the program writes items, another reads them, and each side waits when it needs to. A **bounded** channel makes a fast producer wait for slow consumers, so memory can't grow without limit:

```csharp
using System.Threading.Channels;

var channel = Channel.CreateBounded<string>(capacity: 2);   // the producer waits when it's full

var producer = Task.Run(async () =>
{
    foreach (var order in new[] { "A-1", "A-2", "A-3", "A-4", "A-5" })
    {
        await channel.Writer.WriteAsync(order);
        Console.WriteLine($"queued {order}");
    }
    channel.Writer.Complete();                              // no more items
});

var consumers = Enumerable.Range(1, 2).Select(id => Task.Run(async () =>
{
    int handled = 0;
    await foreach (var order in channel.Reader.ReadAllAsync())
    {
        await Task.Delay(150);                              // packing the order
        handled++;
    }
    return handled;
})).ToArray();

await producer;
int[] counts = await Task.WhenAll(consumers);
Console.WriteLine($"packed {counts.Sum()} orders: {string.Join(" + ", counts)}");
```

```text
queued A-1
queued A-2
queued A-3
queued A-4
queued A-5
packed 5 orders: 2 + 3
```

How the work splits between the two consumers (2 + 3 here) depends on timing and changes from run to run. Channels are how you build pipelines: a reader stage, a few parallel processing stages and a writer stage, each connected by a channel.

## The classic pitfalls

**Forgetting to `await`.** Calling an async method without awaiting it starts the work and then forgets about it. If it throws, nobody ever finds out:

```csharp
await RunAsync();

static async Task RunAsync()
{
    SaveAsync();                     // warning CS4014: starts, then nobody waits or sees its errors
    Console.WriteLine("saved?");
    await Task.Delay(200);
}

static async Task SaveAsync()
{
    await Task.Delay(100);
    throw new IOException("disk full");
}
```

```text
saved?
```

The "disk full" exception vanished. The compiler warns (CS4014) inside an `async` method; treat that warning as an error. If you really do want fire-and-forget, write `_ = SaveAsync();` so it's visibly on purpose, and make sure the method handles its own errors.

**`async void`.** Only event handlers (`button.Click += async (s, e) => ...`) should be `async void`. The caller can't await it, and an exception thrown from it can't be caught by the caller: it crashes the process. Return `Task` from everything else.

**`.Result` and `.Wait()`.** Blocking on a task (`GetAsync().Result`) holds a thread while it waits, which throws away the point of async. In apps with a UI thread (WPF, WinForms, MAUI, older ASP.NET), it can **deadlock**: the UI thread waits for the task, and the task waits for the UI thread to run its next step. Use `await` all the way up, which is why `Main` itself can be `async`.

> [!TIP]
> "Async all the way": once a method awaits something, its callers should be async too. It spreads up the call stack, and that's normal.

**`Task.Run` for I/O.** `Task.Run` moves CPU work to a thread-pool thread. Wrapping an already-async call in it (`Task.Run(() => http.GetAsync(url))`) adds nothing. Use `Task.Run` for heavy computation in a UI app, to keep the window responsive.

## Practice

**1.** `FetchLengthAsync(site)` takes 400 ms. Fetch four sites concurrently and print each result and the total, in well under 1.6 seconds.

:::solution
```csharp
using System.Diagnostics;

var sw = Stopwatch.StartNew();
string[] sites = ["alpha", "beta", "gamma", "delta"];
var lengths = await Task.WhenAll(sites.Select(FetchLengthAsync));
for (int i = 0; i < sites.Length; i++) Console.WriteLine($"{sites[i]}: {lengths[i]}");
Console.WriteLine($"total {lengths.Sum()} in ~{sw.ElapsedMilliseconds / 100 * 100} ms");

static async Task<int> FetchLengthAsync(string site)
{
    await Task.Delay(400);
    return site.Length * 1000;
}
```

```text
alpha: 5000
beta: 4000
gamma: 5000
delta: 5000
total 19000 in ~400 ms
```

`WhenAll` keeps results in the same order as the input, whatever order the tasks finish in.
:::

**2.** Write `RetryAsync<T>(Func<Task<T>> action, int attempts)` that retries failures with exponential backoff, but never retries a cancellation.

:::solution
```csharp
int calls = 0;
int result = await RetryAsync(async () =>
{
    await Task.Delay(10);
    if (++calls < 3) throw new HttpRequestException($"attempt {calls} failed");
    return 200;
}, attempts: 4);
Console.WriteLine($"{result} after {calls} calls");

static async Task<T> RetryAsync<T>(Func<Task<T>> action, int attempts, CancellationToken ct = default)
{
    for (int attempt = 1; ; attempt++)
    {
        try
        {
            return await action();
        }
        catch (Exception ex) when (attempt < attempts && ex is not OperationCanceledException)
        {
            Console.WriteLine($"retrying: {ex.Message}");
            await Task.Delay(TimeSpan.FromMilliseconds(50 * Math.Pow(2, attempt)), ct);
        }
    }
}
```

```text
retrying: attempt 1 failed
retrying: attempt 2 failed
200 after 3 calls
```

The `when` filter (M20) means the last attempt's exception, and any cancellation, pass straight through to the caller.
:::

**3.** Write an async stream `Ticks()` that yields 1, 2, 3, ... every 100 ms using `PeriodicTimer`, and stop it with a token after 250 ms.

:::solution
```csharp
using var cts = new CancellationTokenSource(TimeSpan.FromMilliseconds(250));
int ticks = 0;
try
{
    await foreach (var tick in Ticks(cts.Token)) ticks = tick;
}
catch (OperationCanceledException)
{
    Console.WriteLine($"stopped after {ticks} ticks");
}

static async IAsyncEnumerable<int> Ticks(
    [System.Runtime.CompilerServices.EnumeratorCancellation] CancellationToken ct = default)
{
    using var timer = new PeriodicTimer(TimeSpan.FromMilliseconds(100));
    int n = 0;
    while (await timer.WaitForNextTickAsync(ct)) yield return ++n;
}
```

```text
stopped after 2 ticks
```

`PeriodicTimer` is the async-friendly timer: it doesn't drift or pile up callbacks if your loop body is slow.
:::

**4.** A colleague's WPF app freezes forever when a button handler calls `LoadDataAsync().Result`. Why, and what's the fix?

:::answer
`.Result` blocks the UI thread until the task finishes. Inside `LoadDataAsync`, the code after its first `await` is scheduled to resume on the UI thread, which is blocked waiting, so neither can continue: a deadlock. Make the handler `async void` (allowed for event handlers) and `await LoadDataAsync()` instead.
:::

## Project: Parallel downloader

> [!PROJECT]
> Build `Downloader`, which fetches a list of files over HTTP:
> 1. at most `--limit N` downloads at once (default 4);
> 2. failed requests (a network error, a 5xx status or a 10-second timeout) are retried with exponential backoff, up to 3 attempts; a 404 isn't retried;
> 3. progress is reported as each file finishes, through `IProgress<T>`;
> 4. Ctrl+C stops cleanly: downloads in flight are cancelled, nothing new starts, and the summary still prints;
> 5. with no URLs on the command line it uses a **fake server** (a custom `HttpMessageHandler`) with slow, flaky, broken and missing files, so it works offline and gives the same results every run. `--live` uses the real network.

:::hint
`HttpClient` sends every request through an `HttpMessageHandler`. Pass your own to `new HttpClient(handler)` and override `SendAsync` to return made-up responses. It's also how you test code that uses `HttpClient` without a network.
:::

:::hint
For Ctrl+C, handle `Console.CancelKeyPress`: set `e.Cancel = true` (so the process isn't killed) and call `cts.Cancel()`. Then pass `cts.Token` everywhere.
:::

:::solution Project solution
Create the project with `dotnet new console -n Downloader`, then add these files.

```csharp
// FakeServer.cs
using System.Net;

namespace Downloader;

/// <summary>
/// Pretends to be a web server, so the downloader can be tried offline: each file takes a
/// while to arrive, and some requests fail with 503 the first time or two. Each file's size
/// and delay come from its name, so every run gives the same results.
/// </summary>
public sealed class FakeServer : HttpMessageHandler
{
    readonly Dictionary<string, int> _failuresLeft = new();
    readonly Lock _lock = new();

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        string name = request.RequestUri!.AbsolutePath.TrimStart('/');
        var random = new Random(StableHash(name));
        int delayMs = random.Next(200, 900);
        int size = random.Next(20_000, 200_000);
        bool fail;
        lock (_lock)                                  // requests arrive on many threads at once
        {
            if (!_failuresLeft.TryGetValue(name, out int left))
                left = name.Contains("flaky") ? 2 : name.Contains("broken") ? 99 : 0;
            fail = left > 0;
            _failuresLeft[name] = left - 1;
        }

        await Task.Delay(delayMs, ct);                // honours cancellation, like a real network call

        if (name.Contains("missing"))
            return new HttpResponseMessage(HttpStatusCode.NotFound);
        if (fail)
            return new HttpResponseMessage(HttpStatusCode.ServiceUnavailable);
        return new HttpResponseMessage(HttpStatusCode.OK) { Content = new ByteArrayContent(new byte[size]) };
    }

    // string.GetHashCode() changes on every run, so use FNV-1a instead.
    static int StableHash(string text)
    {
        uint hash = 2166136261;
        foreach (char c in text) hash = (hash ^ c) * 16777619;
        return (int)(hash & int.MaxValue);
    }
}
```

```csharp
// Fetcher.cs
using System.Net;

namespace Downloader;

public enum Outcome { Done, Failed, Cancelled }

public record Result(string Name, Outcome Outcome, long Bytes, int Attempts, string? Error = null);

public record Progress(int Finished, int Total, string Name);

public sealed class Fetcher(HttpClient http, int maxConcurrent, int maxAttempts = 3)
{
    /// <summary>Downloads every URL, at most <c>maxConcurrent</c> at a time.</summary>
    public async Task<IReadOnlyList<Result>> FetchAllAsync(
        IReadOnlyList<Uri> urls, IProgress<Progress>? progress, CancellationToken ct)
    {
        var results = new Result[urls.Count];
        int finished = 0;
        var options = new ParallelOptions { MaxDegreeOfParallelism = maxConcurrent, CancellationToken = ct };

        try
        {
            await Parallel.ForEachAsync(Enumerable.Range(0, urls.Count), options, async (i, _) =>
            {
                results[i] = await FetchOneAsync(urls[i], ct);
                if (results[i].Outcome == Outcome.Cancelled) return;
                int done = Interlocked.Increment(ref finished);         // many threads update it
                progress?.Report(new Progress(done, urls.Count, results[i].Name));
            });
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested)
        {
            // Ctrl+C: Parallel.ForEachAsync stops starting new downloads and throws once the
            // running ones have finished. Keep what finished; the rest are marked below.
        }

        for (int i = 0; i < results.Length; i++)
            results[i] ??= new Result(Name(urls[i]), Outcome.Cancelled, 0, 0);
        return results;
    }

    async Task<Result> FetchOneAsync(Uri url, CancellationToken ct)
    {
        string name = Name(url);
        for (int attempt = 1; ; attempt++)
        {
            try
            {
                using var timeout = CancellationTokenSource.CreateLinkedTokenSource(ct);
                timeout.CancelAfter(TimeSpan.FromSeconds(10));

                using var response = await http.GetAsync(url, timeout.Token);
                if (response.StatusCode is HttpStatusCode.NotFound)
                    return new Result(name, Outcome.Failed, 0, attempt, "404 not found");   // retrying won't help
                response.EnsureSuccessStatusCode();

                byte[] body = await response.Content.ReadAsByteArrayAsync(timeout.Token);
                return new Result(name, Outcome.Done, body.Length, attempt);
            }
            catch (OperationCanceledException) when (ct.IsCancellationRequested)
            {
                return new Result(name, Outcome.Cancelled, 0, attempt);
            }
            catch (Exception ex) when (ex is HttpRequestException or OperationCanceledException)
            {
                // A network error, a 5xx, or our own 10-second timeout.
                if (attempt == maxAttempts)
                    return new Result(name, Outcome.Failed, 0, attempt, Describe(ex));
            }

            var wait = TimeSpan.FromMilliseconds(100 * Math.Pow(2, attempt));   // 200 ms, 400 ms, ...
            try
            {
                await Task.Delay(wait, ct);
            }
            catch (OperationCanceledException)
            {
                return new Result(name, Outcome.Cancelled, 0, attempt);
            }
        }
    }

    static string Describe(Exception ex) => ex switch
    {
        HttpRequestException { StatusCode: { } code } => $"{(int)code} {code}",
        HttpRequestException => ex.Message,
        _ => "timed out",
    };

    static string Name(Uri url) => Path.GetFileName(url.AbsolutePath);
}
```

```csharp
// Program.cs
using System.Diagnostics;
using Downloader;

int limit = 4;
var urls = new List<Uri>();
bool live = false;
for (int i = 0; i < args.Length; i++)
{
    switch (args[i])
    {
        case "--limit" when i + 1 < args.Length: limit = int.Parse(args[++i]); break;
        case "--live": live = true; break;
        default: urls.Add(new Uri(args[i])); break;
    }
}
if (urls.Count == 0)
{
    // Demo files on the fake server: two are flaky, one is broken, one doesn't exist.
    string[] names = ["intro.mp4", "slides.pdf", "data-flaky.csv", "notes.md", "photo1.jpg",
                      "photo2.jpg", "archive-broken.zip", "readme.txt", "logo-missing.png",
                      "report-flaky.docx", "map.svg", "song.mp3"];
    urls.AddRange(names.Select(n => new Uri($"https://files.example/{n}")));
}

using var http = live ? new HttpClient() : new HttpClient(new FakeServer());
using var cts = new CancellationTokenSource();
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;                 // don't kill the process: let the downloads stop cleanly
    Console.WriteLine("Cancelling...");
    cts.Cancel();
};

var progress = new Progress<Progress>(p => Console.WriteLine($"[{p.Finished,2}/{p.Total}] {p.Name}"));
var fetcher = new Fetcher(http, limit);

var clock = Stopwatch.StartNew();
var results = await fetcher.FetchAllAsync(urls, progress, cts.Token);
clock.Stop();

Console.WriteLine();
foreach (var r in results)
{
    string detail = r.Outcome switch
    {
        Outcome.Done => $"{r.Bytes / 1024,4} KB",
        Outcome.Failed => r.Error ?? "",
        _ => "",
    };
    string tries = r.Attempts > 1 ? $" ({r.Attempts} attempts)" : "";
    Console.WriteLine($"{r.Outcome,-9} {r.Name,-20} {detail}{tries}");
}
var done = results.Where(r => r.Outcome == Outcome.Done).ToList();
Console.WriteLine($"\n{done.Count}/{results.Count} downloaded, {done.Sum(r => r.Bytes) / 1024} KB in {clock.Elapsed.TotalSeconds:0.0} s (limit {limit})");
return results.All(r => r.Outcome == Outcome.Done) ? 0 : 1;
```

```text
$ dotnet run
[ 1/12] intro.mp4
[ 2/12] slides.pdf
[ 3/12] notes.md
[ 4/12] photo2.jpg
[ 5/12] photo1.jpg
[ 6/12] readme.txt
[ 7/12] data-flaky.csv
[ 8/12] logo-missing.png
[ 9/12] song.mp3
[10/12] map.svg
[11/12] archive-broken.zip
[12/12] report-flaky.docx

Done      intro.mp4              20 KB
Done      slides.pdf            131 KB
Done      data-flaky.csv         39 KB (3 attempts)
Done      notes.md              167 KB
Done      photo1.jpg            156 KB
Done      photo2.jpg             76 KB
Failed    archive-broken.zip   503 ServiceUnavailable (3 attempts)
Done      readme.txt             94 KB
Failed    logo-missing.png     404 not found
Done      report-flaky.docx      36 KB (3 attempts)
Done      map.svg               111 KB
Done      song.mp3               34 KB

10/12 downloaded, 869 KB in 3.8 s (limit 4)
```

The limit decides the speed. With the same files:

```text
$ dotnet run -- --limit 1
10/12 downloaded, 869 KB in 11.0 s (limit 1)
$ dotnet run -- --limit 12
10/12 downloaded, 869 KB in 2.8 s (limit 12)
```

Even with no limit, the run takes almost 3 seconds, because the flaky files need three attempts each, with backoff between them. And pressing Ctrl+C after about a second:

```text
$ dotnet run
[ 1/12] intro.mp4
[ 2/12] slides.pdf
[ 3/12] notes.md
[ 4/12] photo2.jpg
[ 5/12] photo1.jpg
[ 6/12] readme.txt
Cancelling...

Done      intro.mp4              20 KB
Done      slides.pdf            131 KB
Cancelled data-flaky.csv        (3 attempts)
Done      notes.md              167 KB
Done      photo1.jpg            156 KB
Done      photo2.jpg             76 KB
Cancelled archive-broken.zip
Done      readme.txt             94 KB
Cancelled logo-missing.png
Cancelled report-flaky.docx
Cancelled map.svg
Cancelled song.mp3

6/12 downloaded, 647 KB in 1.3 s (limit 4)
```

`Progress<T>` runs its callback on the `SynchronizationContext` it was created on. In a desktop app that's the UI thread, so the callback can update a progress bar safely; a console app has none, so callbacks run on the thread pool and can occasionally print out of order.
:::

> [!CHALLENGE]
> Save each file to disk as it downloads, streaming with `response.Content.ReadAsStreamAsync` and `CopyToAsync` instead of holding it all in memory, and writing to `name.part` until it's complete (the crash-safe idea from M21). Then make Ctrl+C **resumable**: on the next run, send a `Range` header to continue each `.part` file from where it stopped. Test it with `--live` against a server that supports ranges.

## Quick reference

| Need | Use |
|---|---|
| An async method | `async Task<T> NameAsync(..., CancellationToken ct = default)` |
| Run things concurrently | start them all, then `await Task.WhenAll(tasks)` |
| First one to finish | `await Task.WhenAny(tasks)` |
| A timeout | `task.WaitAsync(timeout)`, or `cts.CancelAfter(timeout)` |
| At most N at once | `Parallel.ForEachAsync(items, new ParallelOptions { MaxDegreeOfParallelism = N }, ...)`, or `SemaphoreSlim` |
| Stoppable work | `CancellationTokenSource`, pass `ct`, catch `OperationCanceledException` at the top |
| Combine tokens | `CancellationTokenSource.CreateLinkedTokenSource(ct)` |
| Items that arrive over time | `async IAsyncEnumerable<T>` + `yield return`; `await foreach` |
| Producer and consumer | `Channel.CreateBounded<T>(n)`, `WriteAsync`, `ReadAllAsync`, `Complete()` |
| Report progress | `IProgress<T>`, `new Progress<T>(callback)` |
| A repeating timer | `PeriodicTimer.WaitForNextTickAsync(ct)` |
| Cheap cached result | `ValueTask<T>`, `ValueTask.FromResult(x)` |

## Self-check

**Q1.** What's the difference between `await A(); await B();` and starting both and then `await Task.WhenAll(a, b)`?

:::answer
The first runs them one after the other: B doesn't start until A has finished, so the total time is A + B. The second starts both straight away and waits for both, so they overlap and the total is roughly the longer of the two.
:::

**Q2.** Why should a library method never call `.Result` on a task?

:::answer
It blocks a thread while waiting, wasting the benefit of async, and in apps with a single UI thread (or old ASP.NET) it can deadlock: the blocked thread is the one the task needs to finish. Library code doesn't know which kind of app is calling it, so it should be async all the way and let the caller `await`.
:::

**Q3.** Why is `async void` dangerous, and when is it allowed?

:::answer
Nobody can await an `async void` method, so the caller can't know when it has finished, and an exception it throws can't be caught by the caller and crashes the process. It's allowed only for event handlers, whose signature requires `void`.
:::

**Q4.** What does a **bounded** channel give you that an unbounded one doesn't?

:::answer
Back-pressure. When the channel is full, `WriteAsync` waits until a consumer takes an item, so a fast producer can't fill memory with work the consumers haven't reached yet.
:::
