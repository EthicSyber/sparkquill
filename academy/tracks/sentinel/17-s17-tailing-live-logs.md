---
title: "S17: Tailing live logs"
group: "Arc 4: Robust and secure"
summary: async/await, IAsyncEnumerable and Channel<T> for real-time detection.
decks: [sysrecon-linux]
labs: [linux-admin-services]
---
## Why

Every scan so far has been a post-mortem: the attack happened, the log was written, and some time later someone ran Sentinel over it. The S13 brute force on `c0420` at 03:12 would be found at 09:00 when the morning shift ran the scan, six hours after the attacker got in.

Real detection runs **while** the log is being written: like `tail -f`, read each new line as it appears, check it at once, and alert within a second. That changes the shape of the program:

- **Waiting.** Most of the time there's nothing new. The program must wait without burning CPU or holding a thread: that's `async`/`await`.
- **Two jobs at once.** One part reads the file; another runs the rules. A `Channel<T>` connects them safely and stops a slow detector from being swamped.
- **Stopping cleanly.** A live scan only ends when someone presses Ctrl+C. Lines already read must still be checked, files closed, exports written: **cancellation** and graceful shutdown.
- **Silence is a signal.** A log that stops is suspicious in itself (attackers turn logging off), and only a program that's running *now* can notice.

## Pseudocode

- `RuleEngine.Process(e)` runs every rule on one event; `Run` calls it in a loop.
- `LogTail.FollowAsync`: an async iterator that yields complete new lines, waits when there are none, and notices when the file is truncated or replaced.
- `QuietLogWatch`: checks every second, on a `TimeProvider` clock, whether the log has been silent too long.
- `Program --follow`: a reading task writes lines into a bounded `Channel<string>`; the main loop reads them, parses, and runs the rules. Ctrl+C cancels the reading, the main loop drains what's left, and the program reports and exits.

## Code

This lesson starts from the end of S16, including its challenge.

### Step 1: one event at a time

In `RuleEngine.cs`, split `Run` so a single event can be processed:

```csharp
    // Runs the rules over a sequence of events and returns how many alerts were raised.
    // The alerts themselves go to subscribers.
    public int Run(IEnumerable<AuthEvent> events)
    {
        int raised = 0;
        foreach (AuthEvent e in events)
            raised += Process(e);
        return raised;
    }

    // Runs every rule on ONE event (S17: a live log arrives one event at a time).
    public int Process(AuthEvent e)
    {
        int raised = 0;
        foreach (DetectionRule rule in _rules)
        {
            Alert? alert;
            try
            {
                alert = rule.Evaluate(e);
            }
            // A bug in one rule mustn't stop the others, but running out of memory isn't a rule's bug:
            // let that one end the program.
            catch (Exception ex) when (ex is not OutOfMemoryException)
            {
                Console.Error.WriteLine($"Rule '{rule.Name}' failed on the event at {e.Timestamp:O}: {ex.Message}");
                continue;
            }
            if (alert is null) continue;
            raised++;
            // meaning: ?.Invoke = call the handlers, or do nothing if nobody has subscribed (the event is null).
            AlertRaised?.Invoke(this, alert);
        }
        return raised;
    }
```

### Step 2: `LogTail.cs`

```csharp
using System.Runtime.CompilerServices;
using System.Text;

namespace Sentinel;

// Follows a log file that another program is still writing, like `tail -f`: yields each new
// complete line as it appears, and waits (without blocking a thread) when there's nothing new.
public sealed class LogTail(string path, TimeProvider time)
{
    public static readonly TimeSpan PollInterval = TimeSpan.FromMilliseconds(250);

    public int Rotations { get; private set; }

    // meaning: async + IAsyncEnumerable<T> + yield return = an ASYNC iterator. Callers use
    // `await foreach`, and the method can `await` between items, here to wait for the file to grow.
    // meaning: [EnumeratorCancellation] connects the token from WithCancellation(...) to `cancel`.
    public async IAsyncEnumerable<string> FollowAsync([EnumeratorCancellation] CancellationToken cancel = default)
    {
        // FileShare.ReadWrite | Delete: the logger must keep writing (and rotating) while we read.
        // meaning: `await using` = DisposeAsync at the end of the block, even if it ends by cancellation.
        await using var stream = new FileStream(path, FileMode.Open, FileAccess.Read,
                                                FileShare.ReadWrite | FileShare.Delete, 4096, useAsync: true);
        stream.Seek(0, SeekOrigin.End);   // like tail -f: only lines written from now on
        var pending = new StringBuilder();   // a line that's been started but not finished yet
        var buffer = new byte[4096];
        var decoder = Encoding.UTF8.GetDecoder();   // keeps half a character between reads
        var chars = new char[Encoding.UTF8.GetMaxCharCount(buffer.Length)];

        while (!cancel.IsCancellationRequested)
        {
            // The file got SHORTER than where we are: it was truncated or replaced (log rotation).
            if (new FileInfo(path).Length < stream.Position)
            {
                stream.Seek(0, SeekOrigin.Begin);
                pending.Clear();
                Rotations++;
            }

            int read = await stream.ReadAsync(buffer, cancel);
            if (read == 0)
            {
                // Nothing new. meaning: Task.Delay with a TimeProvider = wait on that clock (a fake
                // clock in tests), without holding a thread. The token ends the wait early on Ctrl+C.
                try { await Task.Delay(PollInterval, time, cancel); }
                catch (OperationCanceledException) { yield break; }
                continue;
            }

            int count = decoder.GetChars(buffer, 0, read, chars, 0);
            for (int i = 0; i < count; i++)
            {
                if (chars[i] == '\n')
                {
                    // Only a line with its newline is complete. Without this, a line the logger is
                    // half-way through writing would be parsed as a (malformed) line of its own.
                    yield return pending.ToString().TrimEnd('\r');
                    pending.Clear();
                }
                else
                {
                    pending.Append(chars[i]);
                }
            }
        }
    }
}
```

### Step 3: `QuietLogWatch.cs`

```csharp
namespace Sentinel;

// A log that stops is a finding too: the logger crashed, the disk filled, or someone switched
// logging off before doing something they didn't want recorded. This raises an alert when no
// line has arrived for a while, and again only after the log has spoken and gone quiet again.
// meaning: TimeProvider = "what time is it, and wait for me" as an object. The real one is
// TimeProvider.System; tests pass a fake one they can move forward by hand (S18).
public sealed class QuietLogWatch(TimeProvider time, TimeSpan quietAfter)
{
    // Heard() runs on the reading side and Check() on the timer: two tasks, one set of fields.
    // meaning: Lock + lock (...) { } = only one thread at a time runs the code inside.
    private readonly Lock _gate = new();
    private DateTimeOffset _lastHeard = time.GetUtcNow();
    private bool _alerted;

    public TimeSpan QuietAfter { get; } = quietAfter;

    // Call for every line read from the log.
    public void Heard()
    {
        lock (_gate)
        {
            _lastHeard = time.GetUtcNow();
            _alerted = false;
        }
    }

    // Checks once: an alert if the log has been quiet too long and we haven't said so yet.
    public Alert? Check()
    {
        lock (_gate)
        {
            DateTimeOffset now = time.GetUtcNow();
            TimeSpan silent = now - _lastHeard;
            if (_alerted || silent < QuietAfter) return null;
            _alerted = true;
            return new Alert(Severity.High, "Log went quiet", $"no lines for {silent.Short} (since {_lastHeard:HH:mm:ss} UTC)", now);
        }
    }

    // Checks every few seconds until cancelled, passing alerts to `raise`.
    public async Task RunAsync(Action<Alert> raise, CancellationToken cancel)
    {
        // meaning: PeriodicTimer = "tick every N", awaited in a loop; it follows the TimeProvider too.
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(1), time);
        try
        {
            while (await timer.WaitForNextTickAsync(cancel))
            {
                if (Check() is { } alert)
                    raise(alert);
            }
        }
        catch (OperationCanceledException) { }   // Ctrl+C: stopping is the normal way out
    }
}
```

Add the setting to `SentinelConfig`, with a range check in `Validate`:

```csharp
    public int QuietAfterSeconds { get; set; } = 120;   // --follow: alert when the log says nothing for this long
```

```csharp
        if (QuietAfterSeconds < 5) problems.Add($"{path}: quietAfterSeconds must be 5 or more");
```

### Step 4: `Program.cs`

Add `using System.Threading.Channels;` at the top, and a flag:

```csharp
bool follow = args.Contains("--follow");            // keep reading as the log grows, until Ctrl+C (S17)
```

(and add `"--follow"` to the list of flags removed from `args`). A live log may still be empty, so after choosing the parser:

```csharp
if (firstLine is null && follow)
{
    parser = parsers[0];   // an empty live log: nothing to sniff yet, so assume the portal format
    Console.WriteLine($"{path} is empty; assuming the {parser.Name} format.");
}
```

`--follow` mustn't read the whole file up front, so treat it like `--stream` where the events are prepared (`if (stream || follow)`) and where the summary is printed early (`if (!stream && !follow)`). Then, just before `int raised;`:

```csharp
if (follow)
    return await FollowAsync();
```

and at the end of the file:

```csharp
// --follow: read new lines as they're written, until Ctrl+C (S17).
async Task<int> FollowAsync()
{
    using var stop = new CancellationTokenSource();
    // meaning: CancelKeyPress = Ctrl+C. e.Cancel = true means "don't kill the process; I'll stop myself".
    Console.CancelKeyPress += (_, e) =>
    {
        e.Cancel = true;
        stop.Cancel();
    };

    // meaning: Channel<T> = a thread-safe queue between a writer and a reader. Bounded: if the
    // detector falls behind, the reader waits instead of filling memory with unread lines.
    Channel<string> lines = Channel.CreateBounded<string>(new BoundedChannelOptions(10_000)
    {
        SingleWriter = true,
        SingleReader = true,
        FullMode = BoundedChannelFullMode.Wait,
    });
    var tail = new LogTail(path, TimeProvider.System);
    var watch = new QuietLogWatch(TimeProvider.System, TimeSpan.FromSeconds(config.QuietAfterSeconds));
    Lock gate = new();   // rules, the de-duplicator and the sinks are used from two tasks: one at a time

    Console.WriteLine($"Following {path} (Ctrl+C to stop)");

    // Writer: file -> channel. Task.Run starts it on the thread pool; this method carries on.
    Task reading = Task.Run(async () =>
    {
        try
        {
            await foreach (string line in tail.FollowAsync(stop.Token))
                await lines.Writer.WriteAsync(line, stop.Token);
        }
        catch (OperationCanceledException) { }   // Ctrl+C while waiting to write
        finally
        {
            lines.Writer.Complete();   // "nothing more is coming": lets the reader's loop end
        }
    });

    // The quiet-log watch raises its alerts through the same de-duplicator and sinks.
    Task watching = watch.RunAsync(alert =>
    {
        lock (gate) dedup.OnAlert(watch, alert);
    }, stop.Token);

    // Reader: channel -> parser -> rules. No token here: after Ctrl+C it still drains the lines
    // already read, then ends when the writer completes. Nothing read is ever left unchecked.
    long lineNumber = 0;
    await foreach (string line in lines.Reader.ReadAllAsync())
    {
        lineNumber++;
        watch.Heard();
        switch (parser.Parse(line))
        {
            case ParseResult.Parsed(var evt):
                evt = evt with { Country = evt.Country ?? geo.CountryFor(evt.SourceIp) };
                summary.Count(evt);
                if (NotAllowlisted(evt))
                {
                    lock (gate) engine.Process(evt);
                }
                break;
            case ParseResult.Ignored:
                summary.CountIgnored();
                break;
            case ParseResult.Malformed bad:
                summary.CountMalformed(bad.Reason);
                quarantine?.Add(lineNumber, line, bad);
                break;
        }
    }

    await Task.WhenAll(reading, watching);
    foreach (IAlertSink sink in sinks)
        sink.Flush();
    Console.WriteLine($"\nStopped after reading {lineNumber:N0} lines.");
    Console.WriteLine(summary);
    if (tail.Rotations > 0)
        Console.WriteLine($"The log was rotated (truncated or replaced) {tail.Rotations} time(s) while following.");
    PrintRejects();
    return alerts.Count > 0 ? 2 : 0;
}
```

### Step 5: Run it

Make a small settings file so you don't wait two minutes for the quiet alert, `live.json`:

```json
// For trying --follow: a short quiet period so you don't wait two minutes.
{ "quietAfterSeconds": 5, "export": { } }
```

Create an empty log and start following it:

```text
$ touch data/live.log            # Windows PowerShell: New-Item data/live.log
$ dotnet run -- data/live.log --follow --config live.json
```

In a **second** terminal, in the same folder, write some lines into it. On macOS or Linux:

```bash
for i in 1 2 3 4 5; do
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) FAIL user=vchen ip=203.0.113.77 method=password" >> data/live.log
done
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) OK user=vchen ip=203.0.113.77 method=password" >> data/live.log
```

On Windows, in PowerShell 7:

```powershell
1..5 | ForEach-Object { Add-Content data/live.log "$(Get-Date -AsUTC -Format yyyy-MM-ddTHH:mm:ssZ) FAIL user=vchen ip=203.0.113.77 method=password" }
Add-Content data/live.log "$(Get-Date -AsUTC -Format yyyy-MM-ddTHH:mm:ssZ) OK user=vchen ip=203.0.113.77 method=password"
```

The alerts appear in the first terminal as soon as the lines are written. Wait a few seconds for the quiet alert, add a line or two more, then press Ctrl+C. A run that also wrote one line in two halves a second apart, and emptied the file part-way (as log rotation does), looked like this:

```text
Following data/live.log (Ctrl+C to stop)
[MEDIUM] Brute force: vchen, 5 failures in 1s from 203.0.113.77
[HIGH]   Possible account takeover: vchen, 5 failures then success from 203.0.113.77 (NL)
>>> Paging on-call: Possible account takeover
[HIGH]   Log went quiet: no lines for 5s (since 09:11:11 UTC)

Stopped after reading 8 lines.
8 events, 5 failures, 0 malformed and 0 ignored lines skipped, 0 duplicates dropped
Covers 00:00:11
The log was rotated (truncated or replaced) 1 time(s) while following.
```

## How it works

### `async`, `await` and waiting

`await Task.Delay(...)` doesn't stop a thread for 250 ms. It tells the runtime "continue this method when the delay is over" and gives the thread back. The same is true of `await stream.ReadAsync(...)` and `await lines.Writer.WriteAsync(...)`. A program following a quiet log uses almost no CPU and no threads while it waits, which is why it can run for months.

`FollowAsync` is an **async iterator**: `async IAsyncEnumerable<string>` with `yield return`. It's S14's lazy iterator, except it may `await` between items, and its caller uses `await foreach`. That's exactly the shape of a live log: "the next line, whenever it arrives".

### Complete lines only

Programs write logs in chunks, and a chunk can end in the middle of a line. The run above wrote `... ip=203.0.1` and, a second later, `13.77 method=password`. Reading "whatever's there" would have produced two malformed lines; `LogTail` keeps the unfinished part in `pending` until its newline arrives, so the summary says `0 malformed`. The `Decoder` does the same for characters: a UTF-8 character split between two reads isn't turned into garbage.

### Rotation

Log files don't grow forever: tools like `logrotate` rename or empty them and start again. If the file is suddenly **shorter** than the position Sentinel has read up to, it was truncated or replaced, so `LogTail` goes back to the start. Without that check it would wait at a position the file will never reach again, and see nothing, ever. That failure is silent, which is the worst kind for a security tool.

### A channel between reader and detector

`Channel<string>` is a queue made for two tasks: one writes, one reads, and neither needs locks around it. Two settings matter:

- **Bounded (10,000) with `Wait`.** If the rules fall behind (a burst of a million lines), the reader pauses until there's room. An unbounded channel would keep reading into memory until the machine runs out. This is called **backpressure**.
- **`Complete()` in `finally`.** When the reader stops, for any reason, it marks the channel complete, and the main loop's `await foreach` ends after the last line. Forget it, and the program waits forever after Ctrl+C.

### Cancellation and graceful shutdown

Ctrl+C sets `e.Cancel = true` (don't kill the process) and cancels the `CancellationTokenSource`. Everything that got its token stops waiting: `Task.Delay` and `WriteAsync` throw `OperationCanceledException`, which the reader catches as the normal way out, and the timers end. The main loop deliberately has **no** token: it drains every line already in the channel before finishing, so nothing that was read goes unchecked. Then the sinks flush and the summary prints. Shutdown is a feature, designed like the rest.

### Two tasks, one set of objects

The quiet-log alert is raised from the timer's task while the main loop is running rules. Both end in the de-duplicator, the sinks and the `alerts` list, none of which are thread-safe. `lock (gate)` makes sure only one task at a time is inside. `QuietLogWatch` locks its own fields for the same reason: `Heard` and `Check` run on different tasks.

> [!PITFALL]
> **`async void` and forgotten tasks.** `Task.Run(...)` and `watch.RunAsync(...)` return tasks, and the program keeps them (`reading`, `watching`) and awaits them at the end with `Task.WhenAll`. A task nobody awaits can fail silently: its exception is never seen. Keep every task you start, and await it.

> [!PITFALL]
> **Following skips two safety nets.** `--follow` doesn't run S14's duplicate removal or reorder buffer: a live log arrives in order, and re-sent lines are rarer. If your log shipper does resend or reorder, add those stages back; they're plain iterators, and S14's challenge showed how to tap a stream.

> [!NOTE]
> `TimeProvider` is passed into `LogTail` and `QuietLogWatch` instead of using `DateTime.UtcNow` and `Task.Delay(ms)` directly. In the program it's always `TimeProvider.System`, the real clock. In S18 a test passes a fake clock and moves it forward by hand, so "two minutes of silence" takes no time at all.

> [!INTERVIEW]
> "How would you build a service that processes events from a file in real time?" Tail the file with async reads, yielding only complete lines and detecting truncation or rotation; decouple reading from processing with a bounded channel for backpressure; propagate a cancellation token for shutdown and drain buffered work before exiting; protect shared state between concurrent tasks; await every background task; and monitor for the input going silent, since that can be an attack in itself.

> [!CHALLENGE]
> 1. Add `--from-start`: with `--follow`, read what's already in the file first, then keep following. Try it on `data/day.log` and compare its alerts with a normal scan.
> 2. Add a status line every 10 seconds: how many lines have been read, how many alerts, and how many lines are waiting in the channel.
> 3. Think about it: why does the main loop read the channel **without** the cancellation token, while the reader uses it?

> [!CHECK]
> - What does `await` do with the thread while it waits?
> - Why does `LogTail` keep a `pending` line, and what would happen without it?
> - What does a bounded channel with `FullMode.Wait` protect against?
> - What happens, step by step, when you press Ctrl+C?

## Solution: reading from the start, and a status line

Try the challenge before reading this.

**1.** `LogTail` takes a third parameter, `bool fromStart = false`, and only seeks to the end when it's false:

```csharp
        if (!fromStart)
            stream.Seek(0, SeekOrigin.End);   // like tail -f: only lines written from now on
```

In `Program.cs`, add the flag (`bool fromStart = args.Contains("--from-start");`, and remove it from `args` with the others) and pass it: `new LogTail(path, TimeProvider.System, fromStart)`.

```text
$ dotnet run -- data/day.log --follow --from-start
...
Following data/day.log (Ctrl+C to stop)
[MEDIUM] Brute force: c0420, 5 failures in 16s from 198.51.100.251
[HIGH]   Possible account takeover: c0420, 8 failures then success from 198.51.100.251 (US)
>>> Paging on-call: Possible account takeover
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[HIGH]   Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist
... 59,737 lines, 4 alerts, 0 waiting

Stopped after reading 59,737 lines.
59737 events, 7735 failures, 0 malformed and 0 ignored lines skipped, 0 duplicates dropped
```

The same four alerts as a normal scan. The summary shows the difference from the pitfall above: 59,737 events instead of 59,734, because the three duplicate lines weren't removed.

**2.** Before the main loop, a third task (the line counter moves up to be shared with it):

```csharp
    // Challenge 2: a status line every 10 seconds, including how far behind the detector is.
    long lineNumber = 0;
    Task status = Task.Run(async () =>
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(10));
        try
        {
            while (await timer.WaitForNextTickAsync(stop.Token))
            {
                // meaning: Interlocked.Read = read a long that another thread is changing, safely.
                long read = Interlocked.Read(ref lineNumber);
                lock (gate)
                    Console.WriteLine($"... {read:N0} lines, {alerts.Count} alerts, {lines.Reader.Count:N0} waiting");
            }
        }
        catch (OperationCanceledException) { }
    });

```

and the loop increments with `Interlocked.Increment(ref lineNumber);`, and `Task.WhenAll` also awaits `status`. `lines.Reader.Count` is how many lines are queued: 0 means the detector is keeping up; a number that keeps growing means it isn't, and the bounded channel is about to make the reader wait. `Interlocked` is needed because `lineNumber` is a `long` changed by one task and read by another: on some machines a plain read could see half of an update.

**3.** The reader's job is to **stop** reading new lines when asked, so it watches the token. The main loop's job is to finish **checking** everything that was read. If it watched the token too, Ctrl+C would leave up to 10,000 read-but-unchecked lines in the channel, and an attack in those lines would never alert. It ends on its own when the reader completes the channel, which happens right after the reader stops.

## Checkpoint

S17 done: an async iterator that follows a live log line by line (complete lines only, rotation-aware), a bounded channel between reading and detection, Ctrl+C that drains and reports, and an alert for a log that goes quiet. Next: **S18, Testing detection rules**.
