---
title: "F2.2: One slow receiver"
group: "Level 2: Running (sparkrelay)"
summary: Give every receiver a lane of its own, so that a slow one only slows itself down, and leave a dead one in peace until it's back.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

Billing is broken today. The archive doesn't notice, and billing isn't buried under requests while somebody repairs it. In the log there are two lines instead of thousands:

```text
warn: billing is down: answered 503. From now on it gets one message at a time, to see if it's back
info: billing is back
```

## What you'll learn

- Lanes: keeping one receiver's trouble away from the others
- State without locks, by letting one loop own it
- Waiting longer and longer, and why chance belongs in it
- Telling "this message is bad" from "this receiver is down"

## Break it: taking turns

The loop from F2.1 sends one message after the other. What happens when billing needs two seconds for each? I sent 100 messages, and looked at the receivers now and then:

```text
after  5 s   billing:  2   archive: 0
after 15 s   billing:  7   archive: 0
after 25 s   billing: 12   archive: 0
```

The archive is healthy, fast and bored. It gets **nothing**, because billing's messages come first. At this speed it has to wait for more than three minutes. If billing took ten seconds and orders kept coming in, the archive would never get anything.

And if billing is dead? Then the loop asks again every ten seconds, for every message. With 1,000 messages waiting, in 30 seconds:

```text
billing: 0 messages, 0 deliveries, 3000 refused
the log: 6,010 lines
```

100 requests per second at a system that's just trying to get back on its feet. Many outages last for hours only because of that. Everybody waited, and everybody comes at once.

## Step 1: a lane for each receiver

```csharp
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Runs one lane for each destination.</summary>
public sealed class Dispatcher(MessageStore store, Poster poster, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Lane> log) : BackgroundService
{
    private readonly Dictionary<string, Lane> _lanes = options.Value.ToDestinations().ToDictionary(destination => destination.Name, destination => new Lane(destination, store, poster, clock, log));

    protected override Task ExecuteAsync(CancellationToken stoppingToken) => Task.WhenAll(_lanes.Values.Select(lane => Task.Run(() => lane.RunAsync(stoppingToken), stoppingToken)));

    /// <summary>These destinations have something new to send.</summary>
    public void Knock(IEnumerable<Destination> destinations)
    {
        foreach (Destination destination in destinations) _lanes[destination.Name].Knock();
    }

    public override void Dispose()
    {
        foreach (Lane lane in _lanes.Values) lane.Dispose();
        base.Dispose();
    }
}
```

Each destination has its own `Lane`, and each lane has its own loop. `Task.WhenAll` runs them side by side. That's the whole answer to the first problem. If billing hangs, billing's lane hangs.

A lane may have several messages on their way at once, ten if you don't say otherwise. With one at a time, a receiver that needs 100 ms could only get ten messages per second. Without any limit, a receiver that was away for an hour gets 50,000 requests at the same moment.

## Step 2: one loop owns the state

A lane has to remember what's on its way. Ten sends end at any time, on any thread, and each wants to change that. The usual answer is a lock around everything, and the usual bug is the one place where you forgot it.

There's another way:

```csharp
public async Task RunAsync(CancellationToken stop)
{
    while (true)
    {
        DateTimeOffset now = _clock.GetUtcNow();      // both must mean the same moment
        StartWhatFits(now, stop);
        SetAlarm(now);
        await _news.Reader.WaitToReadAsync(stop);
        while (_news.Reader.TryRead(out Finished? finished))
        {
            if (finished is not null) Record(finished);
        }
    }
}
```

**Only this loop touches the state.** When a send is done, it changes nothing itself. It puts a note into the channel, and the loop reads the notes one by one. The channel is the only thing that several threads use, and it's made for that.

The loop also has nothing to do most of the time. Three things can wake it, and all three come through the same channel:

- a send is finished
- there's a new message (the API "knocks")
- the alarm rings, because a waiting time is over

In F2.1 the loop looked into the table once per second. Now a message leaves at once, and a lane without work does nothing at all.

> [!PITFALL]
> Why does `RunAsync` read the clock once and hand it to both methods? My first version read it twice. `StartWhatFits` asked "what's due until now?", and one line later `SetAlarm` asked "what's due after now?". A message that became due **between** the two lines was in neither answer. It would have waited for the next knock, perhaps for hours. Such a bug shows up once a month, and never while you're looking.

What fits is started here:

```csharp
private void StartWhatFits(DateTimeOffset now, CancellationToken stop)
{
    int room = _health.Room(now) - _running.Count;
    if (room <= 0) return;
    foreach (Delivery delivery in _store.Due(_destination.Name, now, _running.Count + room))
    {
        if (room == 0) return;
        if (!_running.Add(delivery.Message.Id)) continue;      // it's on its way already
        room--;
        _ = SendAsync(delivery, stop);
    }
}
```

The table doesn't say "this one is being sent". Only the memory knows that. It looks like something is missing, but it's a gift. After a crash there are no rows left that claim to be on their way and never arrive. The memory is empty, and everything open is simply due.

## Step 3: wait longer each time

```csharp
/// <summary>Twice as long after each failure. The random part, from 0 to 1, spreads the tries out.</summary>
public static TimeSpan Wait(int failures, double random, TimeSpan? longest = null)
{
    ArgumentOutOfRangeException.ThrowIfLessThan(failures, 1);
    double full = First.TotalSeconds * Math.Pow(2, Math.Min(failures - 1, 30));      // 2^30 times 5 seconds is enough
    full = Math.Min(full, (longest ?? Longest).TotalSeconds);
    return TimeSpan.FromSeconds(full * (0.5 + random / 2));
}
```

5 seconds, 10, 20, 40, up to an hour. A short trouble is over quickly, and we notice quickly. A long one gets fewer and fewer requests. It's called **exponential backoff**.

And why the random part? Say billing is down for a moment, and 1,000 messages fail in the same second. Without chance they all come back in the same second: after 5 seconds, after 10, after 20. It's a hammer that swings slower and slower, but with the same force. With chance, they spread out. The word for it is **jitter**.

`Wait` gets the random number from outside, so the tests can say which one it is.

After three days we give up. The row stays in the table, with the error, and somebody can look at it. The limit is a time and not a number of tries, so that it means the same thing for everybody: "you have three days to repair it".

## Step 4: is it the message, or the receiver?

Backoff for each message isn't enough. With 1,000 messages there are still 1,000 messages that each want their turn. But when the receiver is down, message number 6 won't fare better than the five before it. So the lane itself needs a memory:

```csharp
/// <summary>Decides how much one receiver gets at once: everything, a single test message, or nothing.</summary>
public sealed class LaneHealth(int limit)
{
    public const int FailuresUntilDown = 5;
    private static readonly TimeSpan LongestPause = TimeSpan.FromMinutes(5);

    private int _failures;      // in a row
    private DateTimeOffset _pausedUntil = DateTimeOffset.MinValue;

    public bool IsDown => _failures >= FailuresUntilDown;

    /// <summary>When it's worth looking again. Null: there's no pause.</summary>
    public DateTimeOffset? PausedUntil => IsDown ? _pausedUntil : null;

    /// <summary>How many messages may be on their way at this moment.</summary>
    public int Room(DateTimeOffset now) => !IsDown ? limit : now >= _pausedUntil ? 1 : 0;

    /// <summary>True if the receiver was down and is back.</summary>
    public bool Succeeded()
    {
        bool wasDown = IsDown;
        _failures = 0;
        return wasDown;
    }

    /// <summary>True if the receiver counts as down from now on.</summary>
    public bool Failed(DateTimeOffset now, double random, TimeSpan? atLeast = null)
    {
        if (IsDown && now < _pausedUntil) return false;      // it left before the pause, so it's old news
        _failures++;
        if (!IsDown) return false;
        TimeSpan wait = RetryPlan.Wait(_failures - FailuresUntilDown + 1, random, LongestPause);
        _pausedUntil = now + (atLeast > wait ? atLeast.Value : wait);
        return _failures == FailuresUntilDown;
    }
}
```

After five failures **in a row**, the lane counts as down. Then there's a pause, and after it a single message as a test. If it works, everything starts again. If not, the pause gets longer, up to five minutes. This is known as a **circuit breaker**, like the one in your fuse box.

It's a small class without a clock, a network or a lock, and that's why its tests are short. This one is about a mistake I nearly made:

```csharp
[Fact]
public void Failures_of_messages_that_left_before_the_pause_do_not_make_it_longer()
{
    DateTimeOffset until = GoDown();
    for (int i = 0; i < 9; i++) Assert.False(_health.Failed(Samples.Start.AddSeconds(1), 1));
    Assert.Equal(until, _health.PausedUntil);
}
```

Ten messages were on their way when the receiver died, so ten failures come back. If each of them doubled the pause, the first one would already last two minutes.

Not every failure means "down", though:

```csharp
/// <summary>Null if the receiver has it.</summary>
public async Task<Refusal?> PostAsync(Destination destination, Message message, CancellationToken stop)
{
    using var request = new HttpRequestMessage(HttpMethod.Post, destination.Url);
    request.Content = new ByteArrayContent(message.ToBody());
    request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
    request.Headers.Add("webhook-id", message.Id);

    using var tooLong = new CancellationTokenSource(Timeout, clock);
    using var either = CancellationTokenSource.CreateLinkedTokenSource(stop, tooLong.Token);
    try
    {
        using HttpResponseMessage response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, either.Token);
        if (response.IsSuccessStatusCode) return null;
        bool isDown = (int)response.StatusCode >= 500 || response.StatusCode == HttpStatusCode.TooManyRequests;
        return new Refusal($"answered {(int)response.StatusCode}", isDown, WaitFrom(response));
    }
    catch (HttpRequestException problem)
    {
        return new Refusal(problem.Message, IsDown: true);
    }
    catch (OperationCanceledException) when (tooLong.IsCancellationRequested && !stop.IsCancellationRequested)
    {
        return new Refusal($"no answer within {Timeout.TotalSeconds:0} seconds", IsDown: true);
    }
}
```

A `400` says "I don't like **this** message". The receiver is awake and answering, so the others may continue. A `503`, a timeout or a refused connection says "**I'm** in trouble". And with `429` or `Retry-After`, the receiver even tells us how long to wait. We listen, up to an hour.

Should a `400` be tried again at all? The message won't change. But the receiver might, because the bug is on its side and will be repaired this afternoon. So we try, less and less often, for three days.

## Step 5: a day in a few seconds

Does it hold up? 1,000 messages, and a receiver that's dead for a whole day:

```csharp
[Fact]
public async Task A_dead_receiver_hears_little_from_us_and_gets_everything_when_it_is_back()
{
    AnswerWith(HttpStatusCode.ServiceUnavailable);
    Accept(1000);
    _ = _lane.RunAsync(_stop.Token);

    await PassAsync(TimeSpan.FromDays(1), TimeSpan.FromMinutes(1));
    Assert.InRange(_receivers.Got.Count, 200, 500);

    _receivers.Got.Clear();
    AnswerWith(HttpStatusCode.OK);
    await PassAsync(TimeSpan.FromMinutes(5), TimeSpan.FromMinutes(1));
    await Samples.Eventually(() => _receivers.Got.Count == 1000);
}
```

In that simulated day there are between 200 and 500 requests. The loop from F2.1 would have sent more than eight million. And when the receiver is back, everything has arrived within five minutes.

Then for real, with `billing=dead`, 1,000 messages and 30 seconds:

```text
          requests   log lines
F2.1          3000        6010
F2.2            13          12
```

And with a slow billing (`billing=slow:2000`) and 100 messages:

```text
after  5 s   billing:  20   archive: 100
after 15 s   billing:  70   archive: 100
after 22 s   billing: 100   archive: 100
```

The archive has everything at once. Billing gets ten at a time and needs 20 seconds, and that's nobody's problem but its own.

## Practice

**1.** The archive may take 60 seconds, since it writes to tape. Give each destination its own time limit.

:::hint
`Poster` knows the destination already.
:::

:::solution
Add `int TimeoutSeconds = 10` to the record `Destination`, and the same property to `DestinationOptions`. Pass it on in `ToDestinations`. In `Poster`, remove the constant and write:

```csharp
using var tooLong = new CancellationTokenSource(
    TimeSpan.FromSeconds(destination.TimeoutSeconds), clock);
```

The error message uses the same number. Be careful with long limits: ten messages that hang for 60 seconds block the lane for 60 seconds.
:::

**2.** Do the messages arrive in the order in which we got them?

:::answer
No. Ten are on their way at once, and one that failed comes later. With `Limit` 1 it's nearly right, but a failed message still lets the next one pass. For a strict order, a lane would have to stop at the first failure, and then one bad message stops everything for three days.

That's why most webhook senders promise no order. Instead, each message has a `timestamp`, and the receiver can ignore what's older than what it knows.
:::

**3.** One message makes billing crash with a 500 each time. All others are fine. Does the lane go down?

:::answer
Not as long as others get through. "In a row" is the point: each success starts the count again. If this message is the only one, then after five failures the lane is down. The next good message waits for the end of the pause, at most five minutes. It's then the one that has waited longest and goes first, since the bad one was put off for longer. It works, and the lane is back.
:::

## The files

`Sparkrelay/Sender.cs` is gone. Delete it.

:::solution Sparkrelay.Core/RetryPlan.cs and LaneHealth.cs
```csharp
namespace Sparkrelay.Core;

/// <summary>When to try again, and when to stop trying.</summary>
public static class RetryPlan
{
    public static readonly TimeSpan First = TimeSpan.FromSeconds(5);
    public static readonly TimeSpan Longest = TimeSpan.FromHours(1);
    public static readonly TimeSpan GiveUpAfter = TimeSpan.FromDays(3);

    /// <summary>Twice as long after each failure. The random part, from 0 to 1, spreads the tries out.</summary>
    public static TimeSpan Wait(int failures, double random, TimeSpan? longest = null)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(failures, 1);
        double full = First.TotalSeconds * Math.Pow(2, Math.Min(failures - 1, 30));      // 2^30 times 5 seconds is enough
        full = Math.Min(full, (longest ?? Longest).TotalSeconds);
        return TimeSpan.FromSeconds(full * (0.5 + random / 2));
    }

    public static bool IsHopeless(DateTimeOffset receivedAt, DateTimeOffset now) => now - receivedAt >= GiveUpAfter;
}
```

```csharp
namespace Sparkrelay.Core;

/// <summary>Decides how much one receiver gets at once: everything, a single test message, or nothing.</summary>
public sealed class LaneHealth(int limit)
{
    public const int FailuresUntilDown = 5;
    private static readonly TimeSpan LongestPause = TimeSpan.FromMinutes(5);

    private int _failures;      // in a row
    private DateTimeOffset _pausedUntil = DateTimeOffset.MinValue;

    public bool IsDown => _failures >= FailuresUntilDown;

    /// <summary>When it's worth looking again. Null: there's no pause.</summary>
    public DateTimeOffset? PausedUntil => IsDown ? _pausedUntil : null;

    /// <summary>How many messages may be on their way at this moment.</summary>
    public int Room(DateTimeOffset now) => !IsDown ? limit : now >= _pausedUntil ? 1 : 0;

    /// <summary>True if the receiver was down and is back.</summary>
    public bool Succeeded()
    {
        bool wasDown = IsDown;
        _failures = 0;
        return wasDown;
    }

    /// <summary>True if the receiver counts as down from now on.</summary>
    public bool Failed(DateTimeOffset now, double random, TimeSpan? atLeast = null)
    {
        if (IsDown && now < _pausedUntil) return false;      // it left before the pause, so it's old news
        _failures++;
        if (!IsDown) return false;
        TimeSpan wait = RetryPlan.Wait(_failures - FailuresUntilDown + 1, random, LongestPause);
        _pausedUntil = now + (atLeast > wait ? atLeast.Value : wait);
        return _failures == FailuresUntilDown;
    }
}
```
:::

:::solution Sparkrelay.Core/Messages.cs (changed)
```csharp
using System.Buffers;
using System.Text.Json;

namespace Sparkrelay.Core;

/// <summary>What somebody gave us to pass on. The data is JSON, exactly as it came.</summary>
public sealed record Message(string Id, string Type, DateTimeOffset ReceivedAt, ReadOnlyMemory<byte> Data)
{
    /// <summary>What goes out. The same message always gives the same bytes, however often we send it.</summary>
    public byte[] ToBody()
    {
        var buffer = new ArrayBufferWriter<byte>(Data.Length + 100);
        using (var json = new Utf8JsonWriter(buffer))
        {
            json.WriteStartObject();
            json.WriteString("type", Type);
            json.WriteString("timestamp", ReceivedAt.UtcDateTime);
            json.WritePropertyName("data");
            json.WriteRawValue(Data.Span);
            json.WriteEndObject();
        }
        return buffer.WrittenSpan.ToArray();
    }
}

/// <summary>Where messages go. No types means all of them. The limit is how many may be on their way at once.</summary>
public sealed record Destination(string Name, Uri Url, IReadOnlyList<string> Types, int Limit = 10)
{
    public bool Wants(string type) => Types.Count == 0 || Types.Contains(type, StringComparer.Ordinal);
}

/// <summary>One message on its way to one destination.</summary>
public sealed record Delivery(Message Message, string Destination, int Attempts);
```
:::

:::solution Sparkrelay/Lane.cs
```csharp
using System.Threading.Channels;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Sends everything that goes to one destination. What happens in one lane doesn't matter to the others.</summary>
public sealed partial class Lane : IDisposable
{
    private readonly Destination _destination;
    private readonly MessageStore _store;
    private readonly Poster _poster;
    private readonly TimeProvider _clock;
    private readonly ILogger _log;
    private readonly LaneHealth _health;

    // Everything that can wake the lane up comes through here. Null: "have a look".
    private readonly Channel<Finished?> _news = Channel.CreateUnbounded<Finished?>(new UnboundedChannelOptions { SingleReader = true });
    private readonly ITimer _alarm;
    private readonly HashSet<string> _running = [];      // only RunAsync touches this, so it needs no lock

    private sealed record Finished(Delivery Delivery, Refusal? Refusal);

    public Lane(Destination destination, MessageStore store, Poster poster, TimeProvider clock, ILogger log)
    {
        (_destination, _store, _poster, _clock, _log) = (destination, store, poster, clock, log);
        _health = new LaneHealth(destination.Limit);
        _alarm = clock.CreateTimer(_ => Knock(), null, Timeout.InfiniteTimeSpan, Timeout.InfiniteTimeSpan);
    }

    /// <summary>There's something new. Can be called from any thread.</summary>
    public void Knock() => _news.Writer.TryWrite(null);

    public async Task RunAsync(CancellationToken stop)
    {
        while (true)
        {
            DateTimeOffset now = _clock.GetUtcNow();      // both must mean the same moment
            StartWhatFits(now, stop);
            SetAlarm(now);
            await _news.Reader.WaitToReadAsync(stop);
            while (_news.Reader.TryRead(out Finished? finished))
            {
                if (finished is not null) Record(finished);
            }
        }
    }

    private void StartWhatFits(DateTimeOffset now, CancellationToken stop)
    {
        int room = _health.Room(now) - _running.Count;
        if (room <= 0) return;
        foreach (Delivery delivery in _store.Due(_destination.Name, now, _running.Count + room))
        {
            if (room == 0) return;
            if (!_running.Add(delivery.Message.Id)) continue;      // it's on its way already
            room--;
            _ = SendAsync(delivery, stop);
        }
    }

    private async Task SendAsync(Delivery delivery, CancellationToken stop)
    {
        try
        {
            Refusal? refusal = await _poster.PostAsync(_destination, delivery.Message, stop);
            _news.Writer.TryWrite(new Finished(delivery, refusal));
        }
        catch (OperationCanceledException)
        {
            // We're stopping. The message is still due, and the next start sends it.
        }
        catch (Exception problem)
        {
            LogBug(problem, delivery.Message.Id, _destination.Name);
            _news.Writer.TryWrite(new Finished(delivery, new Refusal(problem.Message, IsDown: false)));
        }
    }

    private void Record(Finished finished)
    {
        (Delivery delivery, Refusal? refusal) = finished;
        DateTimeOffset now = _clock.GetUtcNow();
        _running.Remove(delivery.Message.Id);

        if (refusal is null)
        {
            _store.Delivered(delivery);
        }
        else if (RetryPlan.IsHopeless(delivery.Message.ReceivedAt, now))
        {
            LogGivenUp(delivery.Message.Id, _destination.Name, delivery.Attempts + 1, refusal.Error);
            _store.GiveUp(delivery, refusal.Error);
        }
        else
        {
            TimeSpan wait = RetryPlan.Wait(delivery.Attempts + 1, Random.Shared.NextDouble());
            _store.Failed(delivery, refusal.Error, now + (refusal.Wait > wait ? refusal.Wait.Value : wait));
        }

        if (refusal is { IsDown: true })
        {
            if (_health.Failed(now, Random.Shared.NextDouble(), refusal.Wait)) LogDown(_destination.Name, refusal.Error);
        }
        else if (_health.Succeeded())
        {
            LogBack(_destination.Name);
            _store.Hurry(_destination.Name);
        }
    }

    // Wakes us when the pause ends, or when the next message is due.
    private void SetAlarm(DateTimeOffset now)
    {
        DateTimeOffset? next = _health.PausedUntil > now ? _health.PausedUntil : _store.NextDue(_destination.Name, now);
        if (next is null) return;      // an old alarm may still ring. It does no harm
        TimeSpan wait = next.Value - _clock.GetUtcNow();
        _alarm.Change(wait > TimeSpan.Zero ? wait : TimeSpan.Zero, Timeout.InfiniteTimeSpan);
    }

    public void Dispose() => _alarm.Dispose();

    [LoggerMessage(Level = LogLevel.Warning, Message = "{Destination} is down: {Error}. From now on it gets one message at a time, to see if it's back")]
    private partial void LogDown(string destination, string error);

    [LoggerMessage(Level = LogLevel.Information, Message = "{Destination} is back")]
    private partial void LogBack(string destination);

    [LoggerMessage(Level = LogLevel.Error, Message = "gave up on {Message} for {Destination} after {Attempts} tries: {Error}")]
    private partial void LogGivenUp(string message, string destination, int attempts, string error);

    [LoggerMessage(Level = LogLevel.Error, Message = "this is a bug: sending {Message} to {Destination} failed")]
    private partial void LogBug(Exception problem, string message, string destination);
}
```
:::

:::solution Sparkrelay/Poster.cs
```csharp
using System.Net;
using System.Net.Http.Headers;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Why a receiver doesn't have the message yet.</summary>
/// <param name="IsDown">The receiver itself is in trouble. Otherwise it only disliked this message.</param>
/// <param name="Wait">How long it asked us to wait.</param>
public sealed record Refusal(string Error, bool IsDown, TimeSpan? Wait = null);

/// <summary>Sends one message to one receiver, once.</summary>
public sealed class Poster(HttpClient http, TimeProvider clock)
{
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(10);

    /// <summary>Null if the receiver has it.</summary>
    public async Task<Refusal?> PostAsync(Destination destination, Message message, CancellationToken stop)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, destination.Url);
        request.Content = new ByteArrayContent(message.ToBody());
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        request.Headers.Add("webhook-id", message.Id);

        using var tooLong = new CancellationTokenSource(Timeout, clock);
        using var either = CancellationTokenSource.CreateLinkedTokenSource(stop, tooLong.Token);
        try
        {
            using HttpResponseMessage response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, either.Token);
            if (response.IsSuccessStatusCode) return null;
            bool isDown = (int)response.StatusCode >= 500 || response.StatusCode == HttpStatusCode.TooManyRequests;
            return new Refusal($"answered {(int)response.StatusCode}", isDown, WaitFrom(response));
        }
        catch (HttpRequestException problem)
        {
            return new Refusal(problem.Message, IsDown: true);
        }
        catch (OperationCanceledException) when (tooLong.IsCancellationRequested && !stop.IsCancellationRequested)
        {
            return new Refusal($"no answer within {Timeout.TotalSeconds:0} seconds", IsDown: true);
        }
    }

    // "Retry-After: 120" or a date. A receiver can't make us wait longer than our own longest wait.
    private TimeSpan? WaitFrom(HttpResponseMessage response)
    {
        RetryConditionHeaderValue? header = response.Headers.RetryAfter;
        TimeSpan? wait = header?.Delta ?? header?.Date - clock.GetUtcNow();
        return wait > RetryPlan.Longest ? RetryPlan.Longest : wait;
    }
}
```
:::

:::solution Sparkrelay/Dispatcher.cs
```csharp
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Runs one lane for each destination.</summary>
public sealed class Dispatcher(MessageStore store, Poster poster, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Lane> log) : BackgroundService
{
    private readonly Dictionary<string, Lane> _lanes = options.Value.ToDestinations().ToDictionary(destination => destination.Name, destination => new Lane(destination, store, poster, clock, log));

    protected override Task ExecuteAsync(CancellationToken stoppingToken) => Task.WhenAll(_lanes.Values.Select(lane => Task.Run(() => lane.RunAsync(stoppingToken), stoppingToken)));

    /// <summary>These destinations have something new to send.</summary>
    public void Knock(IEnumerable<Destination> destinations)
    {
        foreach (Destination destination in destinations) _lanes[destination.Name].Knock();
    }

    public override void Dispose()
    {
        foreach (Lane lane in _lanes.Values) lane.Dispose();
        base.Dispose();
    }
}
```
:::

:::solution Sparkrelay/MessageStore.cs (changed)
```csharp
using Microsoft.Data.Sqlite;
using Sparkrelay.Core;

namespace Sparkrelay;

public enum Accepted { New, SeenBefore, DifferentBody }

/// <summary>Every message, and which destinations still have to get it. One SQLite file.</summary>
public sealed class MessageStore : IDisposable
{
    private static readonly string[] Migrations =
    [
        """
        CREATE TABLE message (
            id           TEXT PRIMARY KEY,
            type         TEXT NOT NULL,
            data         BLOB NOT NULL,
            received_at  INTEGER NOT NULL
        );
        CREATE TABLE delivery (
            message_id   TEXT NOT NULL REFERENCES message (id),
            destination  TEXT NOT NULL,
            attempts     INTEGER NOT NULL DEFAULT 0,
            due_at       INTEGER,              -- NULL: nothing left to do
            delivered_at INTEGER,
            last_error   TEXT,
            PRIMARY KEY (message_id, destination)
        );
        CREATE INDEX delivery_due ON delivery (destination, due_at) WHERE due_at IS NOT NULL;
        """,
        "ALTER TABLE delivery ADD COLUMN given_up_at INTEGER;",
    ];

    private readonly SqliteConnection _connection;
    private readonly Lock _lock = new();      // one connection, so one at a time
    private readonly TimeProvider _clock;

    public MessageStore(string path, TimeProvider clock)
    {
        _clock = clock;
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        _connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, ForeignKeys = true, Pooling = false }.ToString());
        _connection.Open();
        Run("PRAGMA journal_mode = WAL");
        Run("PRAGMA synchronous = FULL");     // a commit is on the disk before it returns
        Migrate();
    }

    /// <summary>When this returns New, the message survives a crash.</summary>
    public Accepted Accept(Message message, IEnumerable<Destination> destinations)
    {
        lock (_lock)
        {
            using SqliteTransaction transaction = _connection.BeginTransaction();
            int added = Run("INSERT INTO message (id, type, received_at, data) VALUES ($id, $type, $received, $data) ON CONFLICT DO NOTHING",
                ("$id", message.Id), ("$type", message.Type), ("$received", message.ReceivedAt.ToUnixTimeMilliseconds()), ("$data", message.Data.ToArray()));
            if (added == 0)
            {
                using SqliteCommand command = Command("SELECT count(*) FROM message WHERE id = $id AND type = $type AND data = $data",
                    ("$id", message.Id), ("$type", message.Type), ("$data", message.Data.ToArray()));
                return (long)command.ExecuteScalar()! == 1 ? Accepted.SeenBefore : Accepted.DifferentBody;
            }
            foreach (Destination destination in destinations)
            {
                Run("INSERT INTO delivery (message_id, destination, due_at) VALUES ($id, $destination, $now)",
                    ("$id", message.Id), ("$destination", destination.Name), ("$now", Now()));
            }
            transaction.Commit();
            return Accepted.New;
        }
    }

    /// <summary>What should be sent at this time, the longest waiting first.</summary>
    public IReadOnlyList<Delivery> Due(string destination, DateTimeOffset now, int limit)
    {
        lock (_lock)
        {
            using SqliteCommand command = Command("""
                SELECT m.id, m.type, m.received_at, m.data, d.attempts
                FROM delivery d JOIN message m ON m.id = d.message_id
                WHERE d.destination = $destination AND d.due_at <= $now
                ORDER BY d.due_at, m.id LIMIT $limit
                """, ("$destination", destination), ("$now", now.ToUnixTimeMilliseconds()), ("$limit", limit));
            using SqliteDataReader row = command.ExecuteReader();
            List<Delivery> due = [];
            while (row.Read())
            {
                var message = new Message(row.GetString(0), row.GetString(1), DateTimeOffset.FromUnixTimeMilliseconds(row.GetInt64(2)), row.GetFieldValue<byte[]>(3));
                due.Add(new Delivery(message, destination, row.GetInt32(4)));
            }
            return due;
        }
    }

    /// <summary>When the next message is due that isn't due at this time.</summary>
    public DateTimeOffset? NextDue(string destination, DateTimeOffset now)
    {
        lock (_lock)
        {
            using SqliteCommand command = Command("SELECT min(due_at) FROM delivery WHERE destination = $destination AND due_at > $now", ("$destination", destination), ("$now", now.ToUnixTimeMilliseconds()));
            return command.ExecuteScalar() is long due ? DateTimeOffset.FromUnixTimeMilliseconds(due) : null;
        }
    }

    public void Delivered(Delivery delivery)
    {
        lock (_lock)
        {
            Run("UPDATE delivery SET attempts = attempts + 1, due_at = NULL, delivered_at = $now, last_error = NULL WHERE message_id = $id AND destination = $destination",
                ("$id", delivery.Message.Id), ("$destination", delivery.Destination), ("$now", Now()));
        }
    }

    public void Failed(Delivery delivery, string error, DateTimeOffset again)
    {
        lock (_lock)
        {
            Run("UPDATE delivery SET attempts = attempts + 1, due_at = $again, last_error = $error WHERE message_id = $id AND destination = $destination",
                ("$id", delivery.Message.Id), ("$destination", delivery.Destination), ("$again", again.ToUnixTimeMilliseconds()), ("$error", error));
        }
    }

    public void GiveUp(Delivery delivery, string error)
    {
        lock (_lock)
        {
            Run("UPDATE delivery SET attempts = attempts + 1, due_at = NULL, given_up_at = $now, last_error = $error WHERE message_id = $id AND destination = $destination",
                ("$id", delivery.Message.Id), ("$destination", delivery.Destination), ("$now", Now()), ("$error", error));
        }
    }

    /// <summary>The receiver is back, so nobody has to wait any longer.</summary>
    public void Hurry(string destination)
    {
        lock (_lock)
        {
            Run("UPDATE delivery SET due_at = $now WHERE destination = $destination AND due_at > $now", ("$destination", destination), ("$now", Now()));
        }
    }

    public void Dispose() => _connection.Dispose();

    private long Now() => _clock.GetUtcNow().ToUnixTimeMilliseconds();

    private void Migrate()
    {
        using SqliteTransaction transaction = _connection.BeginTransaction();
        using SqliteCommand command = Command("PRAGMA user_version");
        long version = (long)command.ExecuteScalar()!;
        if (version > Migrations.Length) throw new InvalidDataException($"the database is from a newer sparkrelay (version {version}, this one knows {Migrations.Length})");
        foreach (string script in Migrations.Skip((int)version)) Run(script);
        Run($"PRAGMA user_version = {Migrations.Length}");
        transaction.Commit();
    }

    private int Run(string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        using SqliteCommand command = Command(sql, values);
        return command.ExecuteNonQuery();
    }

    private SqliteCommand Command(string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        SqliteCommand command = _connection.CreateCommand();
        command.CommandText = sql;
        foreach ((string name, object value) in values) command.Parameters.AddWithValue(name, value);
        return command;
    }
}
```
:::

:::solution Sparkrelay/Api.cs, RelayOptions.cs and Program.cs (changed)
```csharp
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

public static partial class Api
{
    public const int MaxBody = 256 * 1024;

    public static void MapApi(this WebApplication app)
    {
        app.MapPost("/messages/{type}", AcceptAsync);
    }

    // 202 means: we have it, and we'll take care of it. Not that it has arrived.
    private static async Task<IResult> AcceptAsync(string type, HttpRequest request, MessageStore store, Dispatcher dispatcher, IOptions<RelayOptions> options, TimeProvider clock, CancellationToken stop)
    {
        if (!TypeName.IsMatch(type)) return Results.Problem("a type is made of small letters, digits, dots and dashes", statusCode: 400);
        string id = request.Headers["Idempotency-Key"] is [{ Length: > 0 } key] ? key : Guid.CreateVersion7().ToString();
        if (!IdName.IsMatch(id)) return Results.Problem("an id is made of up to 100 letters, digits, dots, dashes and underscores", statusCode: 400);

        byte[]? data = await ReadAsync(request.Body, stop);
        if (data is null) return Results.Problem($"a message has at most {MaxBody} bytes", statusCode: 413);
        if (!IsJson(data)) return Results.Problem("the body isn't JSON", statusCode: 400);

        var message = new Message(id, type, clock.GetUtcNow(), data);
        List<Destination> destinations = [.. options.Value.ToDestinations().Where(destination => destination.Wants(type))];
        Accepted accepted = store.Accept(message, destinations);
        if (accepted == Accepted.DifferentBody) return Results.Problem($"{id} was used for another message", statusCode: 422);
        if (accepted == Accepted.New) dispatcher.Knock(destinations);
        return Results.Accepted(value: new { id });
    }

    // Null if it's too long. We stop reading there, whatever the sender claimed in Content-Length.
    private static async Task<byte[]?> ReadAsync(Stream body, CancellationToken stop)
    {
        var buffer = new byte[MaxBody + 1];
        int length = await body.ReadAtLeastAsync(buffer, buffer.Length, throwOnEndOfStream: false, stop);
        return length > MaxBody ? null : buffer[..length];
    }

    private static bool IsJson(byte[] body)
    {
        try
        {
            using JsonDocument document = JsonDocument.Parse(body);
            return true;
        }
        catch (JsonException)
        {
            return false;
        }
    }

    [GeneratedRegex(@"^[a-z0-9][a-z0-9.-]{0,60}\z")]
    private static partial Regex TypeName { get; }

    [GeneratedRegex(@"^[A-Za-z0-9._-]{1,100}\z")]
    private static partial Regex IdName { get; }
}
```

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>The section "Relay" of the settings.</summary>
public sealed class RelayOptions
{
    [Required]
    public string Database { get; set; } = "";

    [MinLength(1, ErrorMessage = "Relay:Destinations is empty, so there's nowhere to send anything")]
    public List<DestinationOptions> Destinations { get; set; } = [];

    public IReadOnlyList<Destination> ToDestinations() => [.. Destinations.Select(options => new Destination(options.Name, options.Url!, options.Types, options.Limit))];
}

public sealed class DestinationOptions
{
    public string Name { get; set; } = "";
    public Uri? Url { get; set; }
    public List<string> Types { get; set; } = [];
    public int Limit { get; set; } = 10;
}

/// <summary>Finds every mistake in the settings before the service starts.</summary>
public sealed class RelayOptionsValidator : IValidateOptions<RelayOptions>
{
    public ValidateOptionsResult Validate(string? name, RelayOptions options)
    {
        List<string> problems = [];
        foreach (DestinationOptions destination in options.Destinations)
        {
            if (destination.Name == "") problems.Add("a destination has no name");
            if (destination.Url is not { IsAbsoluteUri: true, Scheme: "http" or "https" }) problems.Add($"destination '{destination.Name}' needs a Url that starts with http:// or https://");
            if (destination.Limit is < 1 or > 1000) problems.Add($"destination '{destination.Name}' needs a Limit from 1 to 1000");
        }
        foreach (var same in options.Destinations.GroupBy(destination => destination.Name).Where(group => group.Count() > 1)) problems.Add($"two destinations are called '{same.Key}'");
        return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
    }
}
```

```csharp
using Microsoft.Extensions.Options;
using Sparkrelay;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.Services.AddOptions<RelayOptions>().BindConfiguration("Relay").ValidateDataAnnotations().ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<RelayOptions>, RelayOptionsValidator>();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton(services => new MessageStore(services.GetRequiredService<IOptions<RelayOptions>>().Value.Database, services.GetRequiredService<TimeProvider>()));
builder.Services.AddSingleton(_ => new HttpClient { Timeout = Timeout.InfiniteTimeSpan });      // Poster has its own
builder.Services.AddSingleton<Poster>();
builder.Services.AddSingleton<Dispatcher>();
builder.Services.AddHostedService(services => services.GetRequiredService<Dispatcher>());

WebApplication app = builder.Build();
app.MapApi();
app.Run();

public partial class Program;      // so that the tests can start it
```
:::

:::solution Sparkrelay.Tests/RetryPlanTests.cs and LaneTests.cs
```csharp
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public class RetryPlanTests
{
    [Fact]
    public void Each_wait_is_twice_as_long_up_to_an_hour()
    {
        Assert.Equal([5, 10, 20, 40], Enumerable.Range(1, 4).Select(failures => RetryPlan.Wait(failures, random: 1).TotalSeconds));
        Assert.Equal(RetryPlan.Longest, RetryPlan.Wait(20, random: 1));
        Assert.Equal(RetryPlan.Longest, RetryPlan.Wait(int.MaxValue, random: 1));
    }

    [Fact]
    public void Chance_takes_away_up_to_half()
    {
        Assert.Equal(TimeSpan.FromSeconds(20), RetryPlan.Wait(4, random: 0));
        Assert.Equal(TimeSpan.FromSeconds(30), RetryPlan.Wait(4, random: 0.5));
    }

    [Fact]
    public void After_three_days_there_is_no_hope()
    {
        Assert.False(RetryPlan.IsHopeless(Samples.Start, Samples.Start.AddDays(3).AddSeconds(-1)));
        Assert.True(RetryPlan.IsHopeless(Samples.Start, Samples.Start.AddDays(3)));
    }
}

public class LaneHealthTests
{
    private readonly LaneHealth _health = new(limit: 10);

    private DateTimeOffset GoDown()
    {
        for (int i = 0; i < LaneHealth.FailuresUntilDown; i++) _health.Failed(Samples.Start, random: 1);
        return _health.PausedUntil!.Value;
    }

    [Fact]
    public void Now_and_then_a_failure_is_normal()
    {
        for (int i = 0; i < 100; i++)
        {
            _health.Failed(Samples.Start, 1);
            _health.Failed(Samples.Start, 1);
            Assert.False(_health.Succeeded());
        }
        Assert.Equal(10, _health.Room(Samples.Start));
    }

    [Fact]
    public void Many_in_a_row_bring_a_pause_and_then_one_message_as_a_test()
    {
        DateTimeOffset until = GoDown();
        Assert.Equal(Samples.Start.AddSeconds(5), until);
        Assert.Equal(0, _health.Room(until.AddSeconds(-1)));
        Assert.Equal(1, _health.Room(until));

        _health.Failed(until, 1);
        Assert.Equal(until.AddSeconds(10), _health.PausedUntil);

        Assert.True(_health.Succeeded());
        Assert.Equal(10, _health.Room(until));
    }

    [Fact]
    public void Failures_of_messages_that_left_before_the_pause_do_not_make_it_longer()
    {
        DateTimeOffset until = GoDown();
        for (int i = 0; i < 9; i++) Assert.False(_health.Failed(Samples.Start.AddSeconds(1), 1));
        Assert.Equal(until, _health.PausedUntil);
    }

    [Fact]
    public void A_receiver_can_ask_for_more_time()
    {
        GoDown();
        _health.Failed(Samples.Start.AddSeconds(5), 1, atLeast: TimeSpan.FromMinutes(30));
        Assert.Equal(Samples.Start.AddSeconds(5).AddMinutes(30), _health.PausedUntil);
    }
}
```

```csharp
using System.Net;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Time.Testing;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public sealed class LaneTests : IDisposable
{
    private readonly TempFolder _folder = new();
    private readonly FakeTimeProvider _clock = new(Samples.Start);
    private readonly Receivers _receivers = new();
    private readonly CancellationTokenSource _stop = new();
    private readonly MessageStore _store;
    private readonly Destination _billing = Samples.Destination("billing");
    private readonly Lane _lane;

    public LaneTests()
    {
        _store = new MessageStore(_folder["relay.db"], _clock);
        _lane = new Lane(_billing, _store, new Poster(new HttpClient(_receivers), _clock), _clock, NullLogger.Instance);
    }

    public void Dispose()
    {
        _stop.Cancel();
        _lane.Dispose();
        _store.Dispose();
        _folder.Dispose();
    }

    private void Accept(int count)
    {
        for (int i = 0; i < count; i++) _store.Accept(Samples.Message($"m{i:0000}"), [_billing]);
        _lane.Knock();
    }

    private void AnswerWith(HttpStatusCode status) => _receivers.Answer = (_, _) => Task.FromResult(new HttpResponseMessage(status));

    private Task PassAsync(TimeSpan time, TimeSpan step) => Task.Run(async () =>
    {
        for (TimeSpan passed = TimeSpan.Zero; passed < time; passed += step)
        {
            _clock.Advance(step);
            await Task.Delay(1);
        }
    });

    [Fact]
    public async Task Never_more_at_once_than_the_limit()
    {
        int now = 0, most = 0;
        _receivers.Answer = async (_, stop) =>
        {
            InterlockedMax(ref most, Interlocked.Increment(ref now));
            await Task.Delay(5, stop);
            Interlocked.Decrement(ref now);
            return new HttpResponseMessage(HttpStatusCode.OK);
        };
        Accept(200);
        _ = _lane.RunAsync(_stop.Token);

        await Samples.Eventually(() => _receivers.Got.Count == 200 && _store.Due("billing", _clock.GetUtcNow(), 1).Count == 0);
        Assert.Equal(10, most);
        Assert.Equal(200, _receivers.Got.Select(request => request.Id).Distinct().Count());
    }

    private static void InterlockedMax(ref int target, int value)
    {
        int seen;
        while (value > (seen = Volatile.Read(ref target)) && Interlocked.CompareExchange(ref target, value, seen) != seen) { }
    }

    [Fact]
    public async Task A_dead_receiver_hears_little_from_us_and_gets_everything_when_it_is_back()
    {
        AnswerWith(HttpStatusCode.ServiceUnavailable);
        Accept(1000);
        _ = _lane.RunAsync(_stop.Token);

        await PassAsync(TimeSpan.FromDays(1), TimeSpan.FromMinutes(1));
        Assert.InRange(_receivers.Got.Count, 200, 500);

        _receivers.Got.Clear();
        AnswerWith(HttpStatusCode.OK);
        await PassAsync(TimeSpan.FromMinutes(5), TimeSpan.FromMinutes(1));
        await Samples.Eventually(() => _receivers.Got.Count == 1000);
    }

    [Fact]
    public async Task One_message_that_nobody_likes_does_not_stop_the_others()
    {
        _receivers.Answer = (request, _) => Task.FromResult(new HttpResponseMessage(request.Headers.GetValues("webhook-id").Single() == "m0000" ? HttpStatusCode.BadRequest : HttpStatusCode.OK));
        Accept(50);
        _ = _lane.RunAsync(_stop.Token);

        await Samples.Eventually(() => _receivers.Got.Count == 50);
        await PassAsync(TimeSpan.FromDays(4), TimeSpan.FromMinutes(10));

        Assert.InRange(_receivers.Got.Count(request => request.Id == "m0000"), 50, 120);
        Assert.Null(_store.NextDue("billing", _clock.GetUtcNow()));      // given up
    }

    [Fact]
    public async Task A_receiver_that_never_answers_costs_ten_seconds()
    {
        _receivers.Answer = async (_, stop) => { await Task.Delay(Timeout.Infinite, stop); throw new InvalidOperationException(); };
        Accept(1);
        _ = _lane.RunAsync(_stop.Token);
        await Samples.Eventually(() => _receivers.Got.Count == 1);

        _clock.Advance(TimeSpan.FromSeconds(10));

        await Samples.Eventually(() => _store.NextDue("billing", _clock.GetUtcNow()) is not null);
    }

    [Fact]
    public async Task A_receiver_that_asks_for_time_gets_it()
    {
        _receivers.Answer = (_, _) => Task.FromResult(new HttpResponseMessage(HttpStatusCode.TooManyRequests) { Headers = { { "Retry-After", "600" } } });
        Accept(1);
        _ = _lane.RunAsync(_stop.Token);

        await Samples.Eventually(() => _store.NextDue("billing", _clock.GetUtcNow()) == Samples.Start.AddMinutes(10));
    }
}
```
:::

:::solution Sparkrelay.Tests/MessageStoreTests.cs and RelayTests.cs (changed)
```csharp
using Microsoft.Data.Sqlite;
using Microsoft.Extensions.Time.Testing;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public sealed class MessageStoreTests : IDisposable
{
    private readonly TempFolder _folder = new();
    private readonly FakeTimeProvider _clock = new(Samples.Start);
    private readonly Destination[] _both = [Samples.Destination("billing"), Samples.Destination("archive")];

    public void Dispose() => _folder.Dispose();

    private MessageStore Open() => new(_folder["relay.db"], _clock);

    [Fact]
    public void An_accepted_message_is_due_for_every_destination()
    {
        using MessageStore store = Open();

        Assert.Equal(Accepted.New, store.Accept(Samples.Message(), _both));

        Delivery delivery = Assert.Single(store.Due("billing", _clock.GetUtcNow(), 10));
        Assert.Equal(Samples.Message().ToBody(), delivery.Message.ToBody());
        Assert.Single(store.Due("archive", _clock.GetUtcNow(), 10));
    }

    [Fact]
    public void It_is_still_there_when_the_program_starts_again()
    {
        using (MessageStore store = Open())
        {
            store.Accept(Samples.Message("m1"), _both);
            store.Accept(Samples.Message("m2"), _both);
            store.Delivered(store.Due("billing", _clock.GetUtcNow(), 1).Single());
        }

        using MessageStore again = Open();
        Assert.Equal(["m2"], again.Due("billing", _clock.GetUtcNow(), 10).Select(delivery => delivery.Message.Id));
        Assert.Equal(["m1", "m2"], again.Due("archive", _clock.GetUtcNow(), 10).Select(delivery => delivery.Message.Id));
    }

    [Fact]
    public void The_same_message_twice_is_stored_once()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        Assert.Equal(Accepted.SeenBefore, store.Accept(Samples.Message(), _both));
        Assert.Equal(Accepted.DifferentBody, store.Accept(Samples.Message(data: "{}"), _both));
        Assert.Single(store.Due("billing", _clock.GetUtcNow(), 10));
    }

    [Fact]
    public void A_failed_delivery_is_due_again_later()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        store.Failed(store.Due("billing", _clock.GetUtcNow(), 1).Single(), "answered 503", _clock.GetUtcNow().AddSeconds(10));

        Assert.Empty(store.Due("billing", _clock.GetUtcNow(), 10));
        _clock.Advance(TimeSpan.FromSeconds(10));
        Assert.Equal(1, Assert.Single(store.Due("billing", _clock.GetUtcNow(), 10)).Attempts);
    }

    [Fact]
    public void It_knows_when_to_look_again()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message("m1"), _both);
        store.Accept(Samples.Message("m2"), _both);
        DateTimeOffset now = _clock.GetUtcNow();
        Assert.Null(store.NextDue("billing", now));

        foreach (Delivery delivery in store.Due("billing", now, 10)) store.Failed(delivery, "answered 503", now.AddMinutes(delivery.Message.Id == "m1" ? 20 : 10));
        Assert.Equal(now.AddMinutes(10), store.NextDue("billing", now));

        store.Hurry("billing");
        Assert.Equal(2, store.Due("billing", now, 10).Count);
    }

    [Fact]
    public void What_was_given_up_is_kept_but_not_due()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        store.GiveUp(store.Due("billing", _clock.GetUtcNow(), 1).Single(), "answered 410");
        store.Hurry("billing");

        Assert.Empty(store.Due("billing", _clock.GetUtcNow().AddYears(1), 10));
        Assert.Single(store.Due("archive", _clock.GetUtcNow(), 10));
    }

    [Fact]
    public void A_database_from_a_newer_version_is_left_alone()
    {
        Open().Dispose();
        using (var connection = new SqliteConnection($"Data Source={_folder["relay.db"]};Pooling=False"))
        {
            connection.Open();
            using SqliteCommand command = connection.CreateCommand();
            command.CommandText = "PRAGMA user_version = 99";
            command.ExecuteNonQuery();
        }

        Assert.Throws<InvalidDataException>(Open);
    }
}
```

```csharp
using System.Net;
using System.Net.Http.Json;
using System.Text;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Options;

namespace Sparkrelay.Tests;

/// <summary>The whole service, from the request that comes in to the one that goes out.</summary>
public sealed class RelayTests : IDisposable
{
    private readonly RelayApp _app = new();

    public void Dispose() => _app.Dispose();

    private async Task<HttpResponseMessage> PostAsync(string data = """{"order":17}""", string type = "order.paid", string? key = null)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, $"/messages/{type}") { Content = new StringContent(data, Encoding.UTF8, "application/json") };
        if (key is not null) request.Headers.Add("Idempotency-Key", key);
        return await _app.CreateClient().SendAsync(request);
    }

    [Fact]
    public async Task A_message_reaches_everyone_who_wants_it()
    {
        Assert.Equal(HttpStatusCode.Accepted, (await PostAsync(key: "order-17")).StatusCode);
        Assert.Equal(HttpStatusCode.Accepted, (await PostAsync(type: "order.sent")).StatusCode);

        await Samples.Eventually(() => _app.Receivers.Got.Count == 3);
        Assert.Equal(1, _app.Receivers.CountFor("billing"));
        Assert.Contains(_app.Receivers.Got, request => request is { Host: "billing", Id: "order-17", Body: """{"type":"order.paid","timestamp":"2026-12-01T08:00:00Z","data":{"order":17}}""" });
    }

    [Fact]
    public async Task A_receiver_that_fails_gets_it_again()
    {
        int tries = 0;
        _app.Receivers.Answer = (request, _) => Task.FromResult(new HttpResponseMessage(request.RequestUri!.Host == "billing.example" && ++tries < 3 ? HttpStatusCode.ServiceUnavailable : HttpStatusCode.OK));

        await PostAsync(key: "order-17");

        await Samples.Eventually(() => { _app.Clock.Advance(TimeSpan.FromSeconds(1)); return tries == 3; });
        Assert.All(_app.Receivers.Got, request => Assert.Equal("order-17", request.Id));
        Assert.Equal(1, _app.Receivers.CountFor("archive"));
    }

    [Fact]
    public async Task A_receiver_that_hangs_does_not_hold_up_the_others()
    {
        _app.Receivers.Answer = async (request, stop) =>
        {
            if (request.RequestUri!.Host == "billing.example") await Task.Delay(Timeout.Infinite, stop);
            return new HttpResponseMessage(HttpStatusCode.OK);
        };

        for (int i = 0; i < 100; i++) await PostAsync();

        await Samples.Eventually(() => _app.Receivers.CountFor("archive") == 100);
        Assert.Equal(10, _app.Receivers.CountFor("billing"));      // its limit, and not one more
    }

    [Fact]
    public async Task Sending_the_same_thing_twice_is_harmless()
    {
        var first = await (await PostAsync(key: "order-17")).Content.ReadFromJsonAsync<Dictionary<string, string>>();
        var second = await (await PostAsync(key: "order-17")).Content.ReadFromJsonAsync<Dictionary<string, string>>();
        Assert.Equal(first, second);
        Assert.Equal(HttpStatusCode.UnprocessableEntity, (await PostAsync(key: "order-17", data: "{}")).StatusCode);
    }

    [Theory]
    [InlineData("order.paid", "{ not json")]
    [InlineData("order.paid", "")]
    [InlineData("Order Paid", "{}")]
    public async Task Nonsense_is_refused(string type, string data) => Assert.Equal(HttpStatusCode.BadRequest, (await PostAsync(data, type)).StatusCode);

    [Fact]
    public async Task A_message_that_is_too_long_is_refused()
    {
        Assert.Equal(HttpStatusCode.Accepted, (await PostAsync($"\"{new string('x', Api.MaxBody - 2)}\"")).StatusCode);
        Assert.Equal(HttpStatusCode.RequestEntityTooLarge, (await PostAsync($"\"{new string('x', Api.MaxBody - 1)}\"")).StatusCode);
    }

    [Fact]
    public void Wrong_settings_stop_it_at_the_start()
    {
        _app.Settings["Relay:Destinations:1:Name"] = "billing";
        _app.Settings["Relay:Destinations:0:Url"] = "billing.example/hook";

        var problem = Assert.Throws<OptionsValidationException>(() => _app.CreateClient());
        Assert.Contains("two destinations are called 'billing'", problem.Message);
        Assert.Contains("needs a Url", problem.Message);
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why did the archive get nothing, although it was fast?
> - Why does the lane's loop need no lock?
> - What does jitter prevent?
> - Which answers mean "this message", and which mean "this receiver"?
> - Why is it good that the table doesn't know what's on its way?

## Checkpoint

Trouble stays where it is. So far, though, we've trusted everybody: whoever sends, whoever receives, and every address. Next: [F2.3: Who sends, and where to](/tracks/csharp-full-scale/f2-3-signatures).
