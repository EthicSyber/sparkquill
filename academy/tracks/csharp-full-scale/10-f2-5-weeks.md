---
title: "F2.5: Weeks"
group: "Level 2: Running (sparkrelay)"
summary: Let the service show how it's doing, clean up after itself without getting in the way, and run for as long as you like under systemd.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

After today, sparkrelay looks after itself. Here it ran for twelve minutes with 100 messages per second. After four minutes I switched the receivers off, for two minutes:

```text
 min accepted waiting oldest  MB
   0        0       0    0 s  94
   1     6000      49   26 s 131
   2    11990      44   15 s 132
   3    17990      51   23 s 131
   4    23990      46   38 s 130
   5    30000   12046   98 s 138
   6    36000   24046  158 s 138
   7    42000      39  151 s 135
   8    48000      47   26 s 141
   9    54000      58   23 s 143
  10    59997      48   13 s 144
  11    65996      54   11 s 142
```

Look at the column "oldest". You see the outage at a glance, and that it's over.

## What you'll learn

- Numbers that tell you something: counters, gauges, histograms
- The one number worth waking up for
- Cleaning up in small bites
- Finding waste that no test shows
- A system service with as few rights as possible, and what to do when it calls

## Break it: cleaning up on Sunday

Every message leaves rows behind. At 100 per second that's 60 million per week, so the old ones have to go. One line:

```sql
DELETE FROM message WHERE received_at < ...
```

I filled a database with 500,000 old messages, cleaned up in one go, and kept sending meanwhile:

```text
               slowest answer
one big bite          1869 ms
500 at a time          211 ms
```

While the big `DELETE` runs, nobody else can write. For nearly two seconds, no message was accepted. With 60 million rows that's minutes, and the senders give up long before. On your computer, with a hundred rows, you'd never have seen it.

The same database had a second surprise. The page with the numbers, which you'll build now, needed 176 ms. That's how long it took to walk through a million finished deliveries to find the few open ones. It's called every 15 seconds, and meanwhile no lane can read. **The thing that watched the service was slowing it down.** With the right index it takes 3 ms.

## Step 1: count what happens

```csharp
using System.Diagnostics.Metrics;
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>The numbers that say how the relay is doing. MetricsPage shows them.</summary>
public sealed class RelayMetrics
{
    public const string MeterName = "Sparkrelay";
    private readonly string[] _names;
    private readonly Counter<long> _messages;
    private readonly Counter<long> _deliveries;
    private readonly Histogram<double> _duration;

    public RelayMetrics(IMeterFactory factory, MessageStore store, IOptions<RelayOptions> options, TimeProvider clock)
    {
        _names = [.. options.Value.Destinations.Select(destination => destination.Name)];
        Meter meter = factory.Create(MeterName);
        _messages = meter.CreateCounter<long>("sparkrelay.messages", description: "Messages that senders gave us");
        _deliveries = meter.CreateCounter<long>("sparkrelay.deliveries", description: "Tries to deliver a message");
        _duration = meter.CreateHistogram<double>("sparkrelay.delivery.duration", unit: "s", description: "How long a receiver took to answer");
        meter.CreateObservableGauge("sparkrelay.waiting", () => Each(store, line => line.Waiting), description: "Deliveries that aren't done");
        meter.CreateObservableGauge("sparkrelay.oldest", () => Each(store, line => line.Oldest is { } oldest ? (long)(clock.GetUtcNow() - oldest).TotalSeconds : 0), unit: "s", description: "How long the oldest of them has been waiting");
        meter.CreateObservableGauge("sparkrelay.given_up", () => Each(store, line => line.GivenUp), description: "Deliveries we gave up on");
    }

    public void Message(string result) => _messages.Add(1, new KeyValuePair<string, object?>("result", result));

    public void Delivery(Destination destination, Refusal? refusal, TimeSpan duration)
    {
        var name = new KeyValuePair<string, object?>("destination", destination.Name);
        _deliveries.Add(1, name, new("result", refusal is null ? "ok" : "failed"));
        _duration.Record(duration.TotalSeconds, name);
    }

    // A destination without any trouble has no line in the status. For a graph, 0 is better than nothing.
    private IEnumerable<Measurement<long>> Each(MessageStore store, Func<LaneStatus, long> number)
    {
        IReadOnlyList<LaneStatus> status = store.Status();
        IEnumerable<LaneStatus> quiet = _names.Except(status.Select(line => line.Destination)).Select(name => new LaneStatus(name, 0, null, 0, null));
        return status.Concat(quiet).Select(line => new Measurement<long>(number(line), new KeyValuePair<string, object?>("destination", line.Destination)));
    }
}
```

.NET has the classes for this built in. There are three kinds:

- A **counter** only goes up: messages accepted, deliveries tried. How fast it goes up tells you how much is going on.
- A **gauge** goes up and down: how many are waiting. It's only computed when somebody asks.
- A **histogram** sorts into drawers: how many answers took less than 0.1 seconds, how many less than one? An average hides the bad ones. If 99 take 10 ms and one takes ten seconds, the average is 110 ms, and nobody had that.

`MetricsPage` listens to these numbers and writes them as text, in the format that Prometheus and many others read. Here are some of the lines, from the middle of the outage:

```text
sparkrelay_deliveries_total{destination="archive",result="failed"} 5442
sparkrelay_deliveries_total{destination="archive",result="ok"} 47946
sparkrelay_deliveries_total{destination="billing",result="failed"} 15
sparkrelay_deliveries_total{destination="billing",result="ok"} 47990
sparkrelay_messages_total{result="new"} 66220
sparkrelay_oldest_seconds{destination="archive"} 213
sparkrelay_oldest_seconds{destination="billing"} 182
sparkrelay_waiting{destination="archive"} 18274
sparkrelay_waiting{destination="billing"} 18230
```

My first version had a bug that I only found by looking. Three messages were waiting, then they were delivered, and the page kept saying 3. A gauge without anything to report reports nothing, so the old number stayed. An alarm that never stops is ignored after two days. Now a test makes sure that a problem that's over disappears.

> [!PITFALL]
> Each different label makes a new line on the page, forever. `destination` is fine, because there are five. The message's id as a label would make a million lines and fill the memory. Never use a label that a stranger can choose.

## Step 2: what's worth waking up for?

You could have an alarm for errors. But errors are normal here, since receivers fail and that's what retries are for. You could have one for many waiting messages. But 5,000 are nothing after a sale, and 3 can be terrible if they've been there since Tuesday.

The number that counts is `sparkrelay_oldest_seconds`: **how long has the oldest message been waiting?** It's the promise itself, as a number. When it's small, all is well, no matter what the others say. When it grows, something is stuck, whatever the reason is.

```csharp
/// <summary>One line for each destination that has something waiting or given up.</summary>
public IReadOnlyList<LaneStatus> Status()
{
    lock (_readingLock)
    {
        using SqliteCommand command = Command(_reading, """
            SELECT d.destination, count(d.due_at), min(m.received_at) FILTER (WHERE d.due_at IS NOT NULL), count(d.given_up_at), max(d.last_error)
            FROM delivery d JOIN message m ON m.id = d.message_id
            WHERE d.rowid IN (SELECT rowid FROM delivery WHERE due_at IS NOT NULL UNION ALL SELECT rowid FROM delivery WHERE given_up_at IS NOT NULL)
            GROUP BY d.destination ORDER BY d.destination
            """);
        using SqliteDataReader row = command.ExecuteReader();
        List<LaneStatus> lines = [];
        while (row.Read())
        {
            DateTimeOffset? oldest = row.IsDBNull(2) ? null : DateTimeOffset.FromUnixTimeMilliseconds(row.GetInt64(2));
            lines.Add(new LaneStatus(row.GetString(0), row.GetInt64(1), oldest, row.GetInt64(3), row.IsDBNull(4) ? null : row.GetString(4)));
        }
        return lines;
    }
}
```

And is the service itself healthy?

```csharp
// Healthy means: a message could be saved right now. That the program answers says little.
private static async Task<IResult> HealthAsync(StoreWriter writer, TimeProvider clock)
{
    try
    {
        await writer.WriteAsync(store => store.Touch()).WaitAsync(TimeSpan.FromSeconds(2), clock);
        return Results.Text("ok");
    }
    catch (Exception problem) when (problem is TimeoutException or SqliteException)
    {
        return Results.Text("can't save anything", statusCode: 503);
    }
}
```

Many health pages always answer "ok", as long as the program can answer at all. That's a test of the web server. Ours does what the service is for: it writes to the disk. And if that takes longer than two seconds, the answer is no.

## Step 3: clean up, one bite at a time

```csharp
private async Task<int> CleanAsync(CancellationToken stop)
{
    DateTimeOffset now = clock.GetUtcNow();
    string[] names = [.. options.Value.Destinations.Select(destination => destination.Name)];
    await writer.WriteAsync(store => store.GiveUpWithoutDestination(names, now - RetryPlan.GiveUpAfter));

    int all = 0, removed;
    do
    {
        removed = 0;
        await writer.WriteAsync(store => removed = store.Remove(now - options.Value.KeepDelivered, now - options.Value.KeepGivenUp, Bite));
        all += removed;
        await Task.Yield();
    }
    while (removed == Bite && !stop.IsCancellationRequested);
    return all;
```

Each bite is an ordinary job for the writer. Between two bites, the waiting messages get their turn. The whole thing takes a little longer, and nobody notices.

What may be removed? Only what's finished everywhere:

```csharp
/// <summary>Removes finished messages, at most so many. Returns how many there were.</summary>
public int Remove(DateTimeOffset receivedBefore, DateTimeOffset givenUpBefore, int limit)
{
    int removed = 0;
    Together(() =>
    {
        Run("CREATE TEMP TABLE IF NOT EXISTS old (id TEXT PRIMARY KEY)");
        Run("""
            INSERT INTO old SELECT id FROM message m WHERE received_at < $received AND NOT EXISTS (
                SELECT 1 FROM delivery d WHERE d.message_id = m.id AND (d.due_at IS NOT NULL OR d.given_up_at >= $given_up))
            ORDER BY received_at LIMIT $limit
            """, ("$received", receivedBefore.ToUnixTimeMilliseconds()), ("$given_up", givenUpBefore.ToUnixTimeMilliseconds()), ("$limit", limit));
        Run("DELETE FROM delivery WHERE message_id IN (SELECT id FROM old)");
        removed = Run("DELETE FROM message WHERE id IN (SELECT id FROM old)");
        Run("DELETE FROM old");
    });
    return removed;
}
```

Delivered messages stay for seven days. Until then we recognize it when somebody sends the same one again. Those we gave up on stay for 30, because somebody may still want to have a look.

The file doesn't get smaller, though. SQLite keeps the empty pages and uses them again. That's good, but the check from F2.4 counted them as full. So the relay would have refused messages with an empty database! `freelist_count` is now subtracted, and there's a test for it.

There's one more kind of leftover. Somebody takes a destination out of the settings, and its messages wait forever, since there's no lane for them. `GiveUpWithoutDestination` deals with them after three days.

## Step 4: waste that no test shows

All tests are green, and the program is quick. Then I looked at how much memory .NET hands out, for 20,000 small messages:

```text
memory handed out: 5,488,741,160 bytes
```

5.5 GB, for messages of 15 bytes! That's 270 kB for each. Do you see it? It has been in our code since F2.1:

```csharp
var buffer = new byte[MaxBody + 1];
```

256 kB for each request, in case the message is big. Nearly all are small. .NET cleans it up, so memory doesn't grow, and nothing is wrong. It's just that the computer is busy with garbage. The repair is to borrow the buffer and give it back:

```csharp
// Null if it's too long. We stop reading there, whatever the sender claimed in Content-Length.
private static async Task<byte[]?> ReadAsync(Stream body, CancellationToken stop)
{
    byte[] buffer = ArrayPool<byte>.Shared.Rent(MaxBody + 1);      // borrowed, because it's big and most messages are small
    try
    {
        int length = await body.ReadAtLeastAsync(buffer.AsMemory(0, MaxBody + 1), MaxBody + 1, throwOnEndOfStream: false, stop);
        return length > MaxBody ? null : buffer[..length];
    }
    finally
    {
        ArrayPool<byte>.Shared.Return(buffer);
    }
}
```

```text
              memory handed out    messages per second
new buffer          5,489 MB                      4616
borrowed              246 MB                      7927
```

Two lines, and 70% more messages. I'd never have guessed it. **Measure first, and then repair what the numbers show.**

> [!PITFALL]
> A borrowed buffer still has the bytes of the one before you, from another request. So always say how many bytes are yours, as `buffer[..length]` does. Forgetting that has sent one customer's data to another one, in famous programs.

## Step 5: a service, with few rights

On a Linux server, systemd starts the relay, starts it again after a crash, and stops it politely:

```ini
[Unit]
Description=sparkrelay passes messages on
After=network-online.target
Wants=network-online.target

[Service]
Type=notify
ExecStart=/opt/sparkrelay/sparkrelay
WorkingDirectory=/opt/sparkrelay
Environment=Relay__Database=/var/lib/sparkrelay/relay.db
EnvironmentFile=/etc/sparkrelay/secrets.env
Restart=always
RestartSec=2
# Every send ends within ten seconds. This leaves some room.
TimeoutStopSec=30

# A user that exists only while the service runs, and a disk that's read-only except for /var/lib/sparkrelay
DynamicUser=yes
StateDirectory=sparkrelay
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
NoNewPrivileges=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
MemoryMax=1G

[Install]
WantedBy=multi-user.target
```

`Type=notify` together with `AddSystemd()` means that the relay itself says when it's ready. If the settings are wrong, `systemctl start` fails, and doesn't say "started" about a program that ends a second later.

The lower half is for the day when somebody finds a hole in the relay after all. Then the attacker is a user that owns nothing, on a disk that can't be written to, except for one folder. Every line costs nothing and takes a tool away.

```console
$ dotnet publish Sparkrelay -c Release -o out
$ sudo cp -r out /opt/sparkrelay
$ sudo install -m 600 secrets.env /etc/sparkrelay/secrets.env
$ sudo cp deploy/sparkrelay.service /etc/systemd/system/
$ sudo systemctl enable --now sparkrelay
```

The file with the secrets belongs to root, and nobody else can read it. systemd reads it and hands the values over.

> [!NOTE]
> The relay listens on 127.0.0.1, without encryption. If senders are on other computers, put a web server with a certificate in front of it, and let it pass on only `/messages/`. The other pages are for you. I checked the unit file with `systemd-analyze verify`, but I didn't run it on a real server.

## Step 6: let it run

`tools/soak.cs` sends evenly for as long as you like, and writes a line now and then. You saw the result at the top. I ran it with a receiver that fails every tenth time, and with cleaning after one minute instead of seven days. So things that normally take a week happened several times.

What to look for:

- **Memory**: it goes up at first, and then it should stay. Mine kept creeping up by about 1 MB per minute, and that made me nervous. More on that below.
- **The database**: 15 MB before the outage, 27 MB after it, and 27 MB until the end. The empty pages are used again.
- **After trouble**: does everything go back to normal by itself?

Was the memory a leak? .NET is lazy and only cleans up when it's worth it, so a slow rise proves nothing. Two questions do:

1. **What's still alive?** `dotnet-gcdump` counts it. After 18 minutes and 100,000 messages, only 6.7 MB were in use.
2. **Does it grow with the work?** If each message left something behind, more messages would leave more. So I sent 320,000 as fast as possible, which is nearly an hour's worth in half a minute. The memory rose to 45 MB in the first third and stayed there (without the program files, which count in the table above).

So it's no leak. If you ever have a real one, the second experiment finds it in a minute, and the first one tells you its name.

And the count in the end, a few seconds after the last message:

```text
sparkrelay_deliveries_total{destination="archive",result="failed"} 8149
sparkrelay_deliveries_total{destination="archive",result="ok"} 72000
sparkrelay_deliveries_total{destination="billing",result="failed"} 14
sparkrelay_deliveries_total{destination="billing",result="ok"} 72000
sparkrelay_messages_total{result="new"} 72000
sparkrelay_waiting{destination="archive"} 0
sparkrelay_waiting{destination="billing"} 0
```

72,000 went in, and 72,000 came out of each lane, although one in ten was refused at first and everybody was away for two minutes. Let yours run overnight.

## Step 7: a page for three in the morning

Write down now what to do when it calls. You're awake now, and you know how it works. In three months, at night, neither is true.

```text
sparkrelay_oldest_seconds is over 900

1. /status: which destination, and what's the error?
2. "answered 401": was a secret changed? Add the new one.
   "answered 5xx", "no answer": the receiver is down. Tell its
   owner. We keep everything for 3 days.
   "isn't on the public internet": the name moved. Ask why
   before you allow it.
3. All destinations at once: it's us. Look at /health, the
   disk, and the network.
4. Something was given up on, and the receiver is back:
   curl -X POST .../destinations/billing/retry
```

## Practice

**1.** How do you make a backup while the relay is running? Can you copy the file?

:::answer
Copying `relay.db` isn't safe. The newest changes are in a second file, `relay.db-wal`, and both change while you copy. Ask SQLite for it:

```console
$ sqlite3 relay.db "VACUUM INTO 'backup.db'"
```

I did that in the middle of the long run. The copy was complete, and `PRAGMA integrity_check` said `ok`. But think before you use a backup of a relay: everything that was open at that time goes out again.
:::

**2.** Add a gauge that shows how many jobs are waiting for the disk. Why is it useful?

:::solution
In `StoreWriter`:

```csharp
public int Waiting => _jobs.Reader.Count;
```

`RelayMetrics` gets the `StoreWriter` as another parameter, and:

```csharp
meter.CreateObservableGauge("sparkrelay.writer.waiting",
    () => (long)writer.Waiting, description: "Jobs that wait for the disk");
```

It's near 0 as long as the disk keeps up. When it goes towards 1,000, the relay will soon answer 503. So you see it coming before the senders do.
:::

**3.** Why does `/metrics` need a key, although it only has numbers?

:::answer
The numbers say who your partners are, how many orders you have, and that billing has been down since 14:10. A competitor would like to know the first two, and an attacker the third. `/health` is open, because it only says yes or no, and the thing that asks usually can't send a key.
:::

## The files

First add the package:

```console
$ dotnet add Sparkrelay package Microsoft.Extensions.Hosting.Systemd
```

:::solution Sparkrelay/RelayMetrics.cs and MetricsPage.cs
```csharp
using System.Diagnostics.Metrics;
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>The numbers that say how the relay is doing. MetricsPage shows them.</summary>
public sealed class RelayMetrics
{
    public const string MeterName = "Sparkrelay";
    private readonly string[] _names;
    private readonly Counter<long> _messages;
    private readonly Counter<long> _deliveries;
    private readonly Histogram<double> _duration;

    public RelayMetrics(IMeterFactory factory, MessageStore store, IOptions<RelayOptions> options, TimeProvider clock)
    {
        _names = [.. options.Value.Destinations.Select(destination => destination.Name)];
        Meter meter = factory.Create(MeterName);
        _messages = meter.CreateCounter<long>("sparkrelay.messages", description: "Messages that senders gave us");
        _deliveries = meter.CreateCounter<long>("sparkrelay.deliveries", description: "Tries to deliver a message");
        _duration = meter.CreateHistogram<double>("sparkrelay.delivery.duration", unit: "s", description: "How long a receiver took to answer");
        meter.CreateObservableGauge("sparkrelay.waiting", () => Each(store, line => line.Waiting), description: "Deliveries that aren't done");
        meter.CreateObservableGauge("sparkrelay.oldest", () => Each(store, line => line.Oldest is { } oldest ? (long)(clock.GetUtcNow() - oldest).TotalSeconds : 0), unit: "s", description: "How long the oldest of them has been waiting");
        meter.CreateObservableGauge("sparkrelay.given_up", () => Each(store, line => line.GivenUp), description: "Deliveries we gave up on");
    }

    public void Message(string result) => _messages.Add(1, new KeyValuePair<string, object?>("result", result));

    public void Delivery(Destination destination, Refusal? refusal, TimeSpan duration)
    {
        var name = new KeyValuePair<string, object?>("destination", destination.Name);
        _deliveries.Add(1, name, new("result", refusal is null ? "ok" : "failed"));
        _duration.Record(duration.TotalSeconds, name);
    }

    // A destination without any trouble has no line in the status. For a graph, 0 is better than nothing.
    private IEnumerable<Measurement<long>> Each(MessageStore store, Func<LaneStatus, long> number)
    {
        IReadOnlyList<LaneStatus> status = store.Status();
        IEnumerable<LaneStatus> quiet = _names.Except(status.Select(line => line.Destination)).Select(name => new LaneStatus(name, 0, null, 0, null));
        return status.Concat(quiet).Select(line => new Measurement<long>(number(line), new KeyValuePair<string, object?>("destination", line.Destination)));
    }
}
```

```csharp
using System.Diagnostics.Metrics;
using System.Globalization;
using System.Text;

namespace Sparkrelay;

/// <summary>Collects our numbers and a few of .NET's own, and writes them in the format that Prometheus reads.</summary>
public sealed class MetricsPage : IDisposable
{
    private static readonly double[] Buckets = [0.01, 0.05, 0.1, 0.5, 1, 5, 10];
    private static readonly HashSet<string> FromDotnet = ["dotnet.process.memory.working_set", "dotnet.gc.heap.total_allocated", "dotnet.thread_pool.queue.length"];

    private sealed class Series
    {
        public double Sum;
        public long Count;
        public readonly long[] UpTo = new long[Buckets.Length];
    }

    private readonly MeterListener _listener = new();
    private readonly SortedDictionary<string, (Instrument Instrument, SortedDictionary<string, Series> Series)> _metrics = new(StringComparer.Ordinal);
    private readonly Lock _lock = new();

    public MetricsPage(IMeterFactory factory)
    {
        _listener.InstrumentPublished = (instrument, listener) =>
        {
            // The listener hears the whole process. In the tests, that's several relays.
            bool isOurs = instrument.Meter.Scope == factory && instrument.Meter.Name == RelayMetrics.MeterName;
            if (isOurs || FromDotnet.Contains(instrument.Name)) listener.EnableMeasurementEvents(instrument);
        };
        _listener.SetMeasurementEventCallback<long>((instrument, value, tags, _) => Add(instrument, value, tags));
        _listener.SetMeasurementEventCallback<double>((instrument, value, tags, _) => Add(instrument, value, tags));
        _listener.Start();
    }

    private void Add(Instrument instrument, double value, ReadOnlySpan<KeyValuePair<string, object?>> tags)
    {
        string labels = string.Join(',', tags.ToArray().Select(tag => $"{tag.Key}=\"{Escape(tag.Value?.ToString() ?? "")}\""));
        lock (_lock)
        {
            if (!_metrics.TryGetValue(instrument.Name, out var metric)) _metrics[instrument.Name] = metric = (instrument, new(StringComparer.Ordinal));
            if (!metric.Series.TryGetValue(labels, out Series? series)) metric.Series[labels] = series = new Series();
            series.Sum += value;
            series.Count++;
            for (int i = 0; i < Buckets.Length; i++)
            {
                if (value <= Buckets[i]) series.UpTo[i]++;
            }
        }
    }

    public string Write()
    {
        var page = new StringBuilder();
        lock (_lock)
        {
            // These report the whole number each time, so the last one has to go. Otherwise a problem that's over stays on the page.
            foreach ((Instrument instrument, SortedDictionary<string, Series> all) in _metrics.Values)
            {
                if (instrument.IsObservable) all.Clear();
            }
            _listener.RecordObservableInstruments();
            foreach ((Instrument instrument, SortedDictionary<string, Series> all) in _metrics.Values)
            {
                bool isHistogram = instrument is Histogram<double>;
                bool isCounter = instrument is Counter<long> or ObservableCounter<long>;
                string name = instrument.Name.Replace('.', '_') + instrument.Unit switch { "s" => "_seconds", "By" => "_bytes", _ => "" } + (isCounter ? "_total" : "");
                page.Append(CultureInfo.InvariantCulture, $"# HELP {name} {instrument.Description}\n# TYPE {name} {(isHistogram ? "histogram" : isCounter ? "counter" : "gauge")}\n");
                foreach ((string labels, Series series) in all)
                {
                    if (!isHistogram)
                    {
                        page.Append(CultureInfo.InvariantCulture, $"{name}{{{labels}}} {series.Sum}\n");
                        continue;
                    }
                    for (int i = 0; i < Buckets.Length; i++) page.Append(CultureInfo.InvariantCulture, $"{name}_bucket{{{labels},le=\"{Buckets[i]}\"}} {series.UpTo[i]}\n");
                    page.Append(CultureInfo.InvariantCulture, $"{name}_bucket{{{labels},le=\"+Inf\"}} {series.Count}\n{name}_sum{{{labels}}} {series.Sum}\n{name}_count{{{labels}}} {series.Count}\n");
                }
            }
        }
        return page.ToString();
    }

    private static string Escape(string text) => text.Replace("\\", "\\\\", StringComparison.Ordinal).Replace("\"", "\\\"", StringComparison.Ordinal).Replace("\n", "\\n", StringComparison.Ordinal);

    public void Dispose() => _listener.Dispose();
}
```
:::

:::solution Sparkrelay/Cleaner.cs
```csharp
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Removes what nobody needs any more, in small bites, so that new messages never wait long.</summary>
public sealed partial class Cleaner(StoreWriter writer, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Cleaner> log) : BackgroundService
{
    private const int Bite = 500;

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(options.Value.CleanEvery, clock);
        do
        {
            try
            {
                int removed = await CleanAsync(stoppingToken);
                if (removed > 0) LogRemoved(removed);
            }
            catch (Exception problem) when (problem is not OperationCanceledException)
            {
                LogFailed(problem);      // the next round tries again
            }
        }
        while (await timer.WaitForNextTickAsync(stoppingToken));
    }

    private async Task<int> CleanAsync(CancellationToken stop)
    {
        DateTimeOffset now = clock.GetUtcNow();
        string[] names = [.. options.Value.Destinations.Select(destination => destination.Name)];
        await writer.WriteAsync(store => store.GiveUpWithoutDestination(names, now - RetryPlan.GiveUpAfter));

        int all = 0, removed;
        do
        {
            removed = 0;
            await writer.WriteAsync(store => removed = store.Remove(now - options.Value.KeepDelivered, now - options.Value.KeepGivenUp, Bite));
            all += removed;
            await Task.Yield();
        }
        while (removed == Bite && !stop.IsCancellationRequested);
        return all;
    }

    [LoggerMessage(Level = LogLevel.Information, Message = "removed {Count} old messages")]
    private partial void LogRemoved(int count);

    [LoggerMessage(Level = LogLevel.Error, Message = "cleaning up failed")]
    private partial void LogFailed(Exception problem);
}
```
:::

:::solution Sparkrelay/MessageStore.cs (changed)
```csharp
using System.Text.Json;
using Microsoft.Data.Sqlite;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>How one destination is doing.</summary>
public sealed record LaneStatus(string Destination, long Waiting, DateTimeOffset? Oldest, long GivenUp, string? LastError);

public enum Accepted { New, SeenBefore, DifferentBody, NoRoom }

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
        """
        CREATE INDEX message_received ON message (received_at);
        CREATE INDEX delivery_given_up ON delivery (destination) WHERE given_up_at IS NOT NULL;
        """,
    ];

    private readonly FileStream _claim;
    private readonly SqliteConnection _connection;
    private readonly SqliteConnection _reading;      // a second one, so that reading doesn't wait for the disk
    private readonly Lock _lock = new();
    private readonly Lock _readingLock = new();
    private readonly TimeProvider _clock;
    private readonly long _maxBytes;
    private bool _inTransaction;

    public MessageStore(string path, TimeProvider clock, long maxMegabytes = 10_000)
    {
        _clock = clock;
        _maxBytes = maxMegabytes * 1024 * 1024;
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        _claim = Claim(path + ".lock");
        _connection = Open(path);
        Run("PRAGMA journal_mode = WAL");
        Run("PRAGMA synchronous = FULL");     // a commit is on the disk before it returns
        Migrate();
        _reading = Open(path);
    }

    // Two relays on one database would send everything twice. The system frees the file when we stop, however we stop.
    private static FileStream Claim(string path)
    {
        try
        {
            return new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
        }
        catch (IOException problem)
        {
            throw new InvalidOperationException($"another sparkrelay is using this database ({path})", problem);
        }
    }

    private static SqliteConnection Open(string path)
    {
        var connection = new SqliteConnection(new SqliteConnectionStringBuilder { DataSource = path, ForeignKeys = true, Pooling = false }.ToString());
        connection.Open();
        return connection;
    }

    /// <summary>All of it or nothing, and one wait for the disk.</summary>
    public void Together(Action work)
    {
        lock (_lock)
        {
            if (_inTransaction)      // somebody around us will commit
            {
                work();
                return;
            }
            using SqliteTransaction transaction = _connection.BeginTransaction();
            _inTransaction = true;
            try
            {
                work();
                transaction.Commit();
            }
            finally
            {
                _inTransaction = false;
            }
        }
    }

    /// <summary>When this returns New, the message survives a crash.</summary>
    public Accepted Accept(Message message, IEnumerable<Destination> destinations)
    {
        var accepted = Accepted.New;
        Together(() =>
        {
            // Only new messages are refused. Writing down that one was delivered must always work.
            if ((Number("PRAGMA page_count") - Number("PRAGMA freelist_count")) * Number("PRAGMA page_size") >= _maxBytes)
            {
                accepted = Accepted.NoRoom;
                return;
            }
            int added = Run("INSERT INTO message (id, type, received_at, data) VALUES ($id, $type, $received, $data) ON CONFLICT DO NOTHING",
                ("$id", message.Id), ("$type", message.Type), ("$received", message.ReceivedAt.ToUnixTimeMilliseconds()), ("$data", message.Data.ToArray()));
            if (added == 0)
            {
                long same = Number("SELECT count(*) FROM message WHERE id = $id AND type = $type AND data = $data",
                    ("$id", message.Id), ("$type", message.Type), ("$data", message.Data.ToArray()));
                accepted = same == 1 ? Accepted.SeenBefore : Accepted.DifferentBody;
                return;
            }
            foreach (Destination destination in destinations)
            {
                Run("INSERT INTO delivery (message_id, destination, due_at) VALUES ($id, $destination, $now)",
                    ("$id", message.Id), ("$destination", destination.Name), ("$now", Now()));
            }
        });
        return accepted;
    }

    /// <summary>What should be sent at this time, the longest waiting first.</summary>
    public IReadOnlyList<Delivery> Due(string destination, DateTimeOffset now, int limit)
    {
        lock (_readingLock)
        {
            using SqliteCommand command = Command(_reading, """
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
        lock (_readingLock)
        {
            using SqliteCommand command = Command(_reading, "SELECT min(due_at) FROM delivery WHERE destination = $destination AND due_at > $now", ("$destination", destination), ("$now", now.ToUnixTimeMilliseconds()));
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

    /// <summary>Writes something that doesn't matter, to see if writing works.</summary>
    public void Touch()
    {
        lock (_lock) Run($"PRAGMA user_version = {Migrations.Length}");
    }

    /// <summary>One line for each destination that has something waiting or given up.</summary>
    public IReadOnlyList<LaneStatus> Status()
    {
        lock (_readingLock)
        {
            using SqliteCommand command = Command(_reading, """
                SELECT d.destination, count(d.due_at), min(m.received_at) FILTER (WHERE d.due_at IS NOT NULL), count(d.given_up_at), max(d.last_error)
                FROM delivery d JOIN message m ON m.id = d.message_id
                WHERE d.rowid IN (SELECT rowid FROM delivery WHERE due_at IS NOT NULL UNION ALL SELECT rowid FROM delivery WHERE given_up_at IS NOT NULL)
                GROUP BY d.destination ORDER BY d.destination
                """);
            using SqliteDataReader row = command.ExecuteReader();
            List<LaneStatus> lines = [];
            while (row.Read())
            {
                DateTimeOffset? oldest = row.IsDBNull(2) ? null : DateTimeOffset.FromUnixTimeMilliseconds(row.GetInt64(2));
                lines.Add(new LaneStatus(row.GetString(0), row.GetInt64(1), oldest, row.GetInt64(3), row.IsDBNull(4) ? null : row.GetString(4)));
            }
            return lines;
        }
    }

    /// <summary>Another chance for everything we gave up on.</summary>
    public int RetryGivenUp(string destination)
    {
        lock (_lock)
        {
            return Run("UPDATE delivery SET due_at = $now, given_up_at = NULL WHERE destination = $destination AND given_up_at IS NOT NULL", ("$destination", destination), ("$now", Now()));
        }
    }

    /// <summary>Somebody took the destination out of the settings, so no lane will ever send these.</summary>
    public void GiveUpWithoutDestination(string[] destinations, DateTimeOffset receivedBefore)
    {
        lock (_lock)
        {
            Run("""
                UPDATE delivery SET due_at = NULL, given_up_at = $now, last_error = 'this destination is not in the settings any more'
                WHERE due_at IS NOT NULL AND destination NOT IN (SELECT value FROM json_each($destinations))
                AND message_id IN (SELECT id FROM message WHERE received_at < $before)
                """, ("$now", Now()), ("$destinations", JsonSerializer.Serialize(destinations)), ("$before", receivedBefore.ToUnixTimeMilliseconds()));
        }
    }

    /// <summary>Removes finished messages, at most so many. Returns how many there were.</summary>
    public int Remove(DateTimeOffset receivedBefore, DateTimeOffset givenUpBefore, int limit)
    {
        int removed = 0;
        Together(() =>
        {
            Run("CREATE TEMP TABLE IF NOT EXISTS old (id TEXT PRIMARY KEY)");
            Run("""
                INSERT INTO old SELECT id FROM message m WHERE received_at < $received AND NOT EXISTS (
                    SELECT 1 FROM delivery d WHERE d.message_id = m.id AND (d.due_at IS NOT NULL OR d.given_up_at >= $given_up))
                ORDER BY received_at LIMIT $limit
                """, ("$received", receivedBefore.ToUnixTimeMilliseconds()), ("$given_up", givenUpBefore.ToUnixTimeMilliseconds()), ("$limit", limit));
            Run("DELETE FROM delivery WHERE message_id IN (SELECT id FROM old)");
            removed = Run("DELETE FROM message WHERE id IN (SELECT id FROM old)");
            Run("DELETE FROM old");
        });
        return removed;
    }

    public void Dispose()
    {
        _reading.Dispose();
        _connection.Dispose();
        _claim.Dispose();      // last, so that nobody else starts before we're done
    }

    private long Now() => _clock.GetUtcNow().ToUnixTimeMilliseconds();

    private void Migrate()
    {
        using SqliteTransaction transaction = _connection.BeginTransaction();
        long version = Number("PRAGMA user_version");
        if (version > Migrations.Length) throw new InvalidDataException($"the database is from a newer sparkrelay (version {version}, this one knows {Migrations.Length})");
        foreach (string script in Migrations.Skip((int)version)) Run(script);
        Run($"PRAGMA user_version = {Migrations.Length}");
        transaction.Commit();
    }

    private int Run(string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        using SqliteCommand command = Command(_connection, sql, values);
        return command.ExecuteNonQuery();
    }

    private long Number(string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        using SqliteCommand command = Command(_connection, sql, values);
        return (long)command.ExecuteScalar()!;
    }

    private static SqliteCommand Command(SqliteConnection connection, string sql, params ReadOnlySpan<(string Name, object Value)> values)
    {
        SqliteCommand command = connection.CreateCommand();
        command.CommandText = sql;
        foreach ((string name, object value) in values) command.Parameters.AddWithValue(name, value);
        return command;
    }
}
```
:::

:::solution Sparkrelay/Api.cs (changed)
```csharp
using System.Buffers;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Data.Sqlite;
using Sparkrelay.Core;

namespace Sparkrelay;

public static partial class Api
{
    public const int MaxBody = 256 * 1024;

    public static void MapApi(this WebApplication app)
    {
        app.MapGet("/health", HealthAsync);

        RouteGroupBuilder known = app.MapGroup("").AddEndpointFilter(OnlyKnownSendersAsync);
        known.MapPost("/messages/{type}", AcceptAsync);
        known.MapGet("/status", (MessageStore store) => store.Status());
        known.MapGet("/metrics", (MetricsPage page) => Results.Text(page.Write(), "text/plain; version=0.0.4"));
        known.MapPost("/destinations/{name}/retry", RetryAsync);
    }

    private static async ValueTask<object?> OnlyKnownSendersAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        HttpRequest request = context.HttpContext.Request;
        bool isKnown = context.HttpContext.RequestServices.GetRequiredService<Senders>().Find(request.Headers.Authorization) is not null;
        return isKnown ? await next(context) : Results.Problem("this needs a key: Authorization: Bearer ...", statusCode: 401);
    }

    // Healthy means: a message could be saved right now. That the program answers says little.
    private static async Task<IResult> HealthAsync(StoreWriter writer, TimeProvider clock)
    {
        try
        {
            await writer.WriteAsync(store => store.Touch()).WaitAsync(TimeSpan.FromSeconds(2), clock);
            return Results.Text("ok");
        }
        catch (Exception problem) when (problem is TimeoutException or SqliteException)
        {
            return Results.Text("can't save anything", statusCode: 503);
        }
    }

    private static async Task<IResult> RetryAsync(string name, StoreWriter writer, Dispatcher dispatcher)
    {
        if (!dispatcher.Knows(name)) return Results.Problem($"there's no destination '{name}'", statusCode: 404);
        int again = 0;
        await writer.WriteAsync(store => again = store.RetryGivenUp(name));
        dispatcher.Knock(name);
        return Results.Ok(new { again });
    }

    // 202 means: we have it, and we'll take care of it. Not that it has arrived.
    private static async Task<IResult> AcceptAsync(string type, HttpRequest request, StoreWriter writer, Dispatcher dispatcher, RelayMetrics metrics, TimeProvider clock, ILogger<Program> log, HttpResponse response, CancellationToken stop)
    {
        if (!TypeName.IsMatch(type)) return Results.Problem("a type is made of small letters, digits, dots and dashes", statusCode: 400);
        string id = request.Headers["Idempotency-Key"] is [{ Length: > 0 } key] ? key : Guid.CreateVersion7().ToString();
        if (!IdName.IsMatch(id)) return Results.Problem("an id is made of up to 100 letters, digits, dots, dashes and underscores", statusCode: 400);

        byte[]? data = await ReadAsync(request.Body, stop);
        if (data is null) return Results.Problem($"a message has at most {MaxBody} bytes", statusCode: 413);
        if (!IsJson(data)) return Results.Problem("the body isn't JSON", statusCode: 400);

        var message = new Message(id, type, clock.GetUtcNow(), data);
        IReadOnlyList<Destination> destinations = dispatcher.WhoWants(type);
        Accepted accepted;
        try
        {
            if (writer.TryWrite(store => store.Accept(message, destinations)) is not { } saving) return NotNow("too much is waiting");
            accepted = await saving;
        }
        catch (SqliteException problem)
        {
            LogNotSaved(log, problem);
            return NotNow("the message couldn't be saved");
        }

        if (accepted == Accepted.NoRoom) return NotNow("the database is full");
        if (accepted == Accepted.DifferentBody) return Results.Problem($"{id} was used for another message", statusCode: 422);
        if (accepted == Accepted.New) dispatcher.Knock(destinations);
        metrics.Message(accepted == Accepted.New ? "new" : "seen before");
        return Results.Accepted(value: new { id });

        // The sender still has the message, and it knows that. Nothing is lost.
        IResult NotNow(string why)
        {
            metrics.Message("refused");
            response.Headers.RetryAfter = "1";
            return Results.Problem(why, statusCode: 503);
        }
    }

    // Null if it's too long. We stop reading there, whatever the sender claimed in Content-Length.
    private static async Task<byte[]?> ReadAsync(Stream body, CancellationToken stop)
    {
        byte[] buffer = ArrayPool<byte>.Shared.Rent(MaxBody + 1);      // borrowed, because it's big and most messages are small
        try
        {
            int length = await body.ReadAtLeastAsync(buffer.AsMemory(0, MaxBody + 1), MaxBody + 1, throwOnEndOfStream: false, stop);
            return length > MaxBody ? null : buffer[..length];
        }
        finally
        {
            ArrayPool<byte>.Shared.Return(buffer);
        }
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

    [LoggerMessage(Level = LogLevel.Error, Message = "a message couldn't be saved")]
    private static partial void LogNotSaved(ILogger log, Exception problem);

    [GeneratedRegex(@"^[a-z0-9][a-z0-9.-]{0,60}\z")]
    private static partial Regex TypeName { get; }

    [GeneratedRegex(@"^[A-Za-z0-9._-]{1,100}\z")]
    private static partial Regex IdName { get; }
}
```
:::

:::solution Sparkrelay/Lane.cs and Dispatcher.cs (changed)
```csharp
using System.Threading.Channels;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Sends everything that goes to one destination. What happens in one lane doesn't matter to the others.</summary>
public sealed partial class Lane : IDisposable
{
    private readonly Destination _destination;
    private readonly MessageStore _store;
    private readonly StoreWriter _writer;
    private readonly Poster _poster;
    private readonly RelayMetrics _metrics;
    private readonly TimeProvider _clock;
    private readonly ILogger _log;
    private readonly LaneHealth _health;

    // Everything that can wake the lane up comes through here. Null: "have a look".
    private readonly Channel<Finished?> _news = Channel.CreateUnbounded<Finished?>(new UnboundedChannelOptions { SingleReader = true });
    private readonly ITimer _alarm;
    private readonly HashSet<string> _running = [];      // only RunAsync touches this, so it needs no lock

    private sealed record Finished(Delivery Delivery, Refusal? Refusal);

    public Lane(Destination destination, MessageStore store, StoreWriter writer, Poster poster, RelayMetrics metrics, TimeProvider clock, ILogger log)
    {
        (_destination, _store, _writer, _poster, _metrics, _clock, _log) = (destination, store, writer, poster, metrics, clock, log);
        _health = new LaneHealth(destination.Limit);
        _alarm = clock.CreateTimer(_ => Knock(), null, Timeout.InfiniteTimeSpan, Timeout.InfiniteTimeSpan);
    }

    /// <summary>There's something new. Can be called from any thread.</summary>
    public void Knock() => _news.Writer.TryWrite(null);

    /// <summary>After the stop signal nothing new is sent, and we wait for what's on its way.</summary>
    public async Task RunAsync(CancellationToken stop)
    {
        using CancellationTokenRegistration ring = stop.Register(Knock);
        while (!stop.IsCancellationRequested || _running.Count > 0)
        {
            if (!stop.IsCancellationRequested)
            {
                DateTimeOffset now = _clock.GetUtcNow();      // both must mean the same moment
                StartWhatFits(now);
                SetAlarm(now);
            }
            await _news.Reader.WaitToReadAsync(CancellationToken.None);
            while (_news.Reader.TryRead(out Finished? finished))
            {
                if (finished is not null) Record(finished);
            }
        }
    }

    private void StartWhatFits(DateTimeOffset now)
    {
        int room = _health.Room(now) - _running.Count;
        if (room <= 0) return;
        foreach (Delivery delivery in _store.Due(_destination.Name, now, _running.Count + room))
        {
            if (room == 0) return;
            if (!_running.Add(delivery.Message.Id)) continue;      // it's on its way already
            room--;
            _ = SendAsync(delivery);
        }
    }

    private async Task SendAsync(Delivery delivery)
    {
        Refusal? refusal;
        try
        {
            long start = _clock.GetTimestamp();
            refusal = await _poster.PostAsync(_destination, delivery.Message);
            _metrics.Delivery(_destination, refusal, _clock.GetElapsedTime(start));
            await _writer.WriteAsync(store => Save(store, delivery, refusal));
        }
        catch (Exception problem)
        {
            // Perhaps it was sent and we couldn't write that down. Then it's still due, and goes out again.
            LogProblem(problem, delivery.Message.Id, _destination.Name);
            refusal = new Refusal(problem.Message, IsDown: true);
        }
        _news.Writer.TryWrite(new Finished(delivery, refusal));
    }

    private void Save(MessageStore store, Delivery delivery, Refusal? refusal)
    {
        DateTimeOffset now = _clock.GetUtcNow();
        if (refusal is null)
        {
            store.Delivered(delivery);
        }
        else if (RetryPlan.IsHopeless(delivery.Message.ReceivedAt, now))
        {
            LogGivenUp(delivery.Message.Id, _destination.Name, delivery.Attempts + 1, refusal.Error);
            store.GiveUp(delivery, refusal.Error);
        }
        else
        {
            TimeSpan wait = RetryPlan.Wait(delivery.Attempts + 1, Random.Shared.NextDouble());
            store.Failed(delivery, refusal.Error, now + (refusal.Wait > wait ? refusal.Wait.Value : wait));
        }
    }

    // Only here does the message stop being "on its way", after the result is saved.
    private void Record(Finished finished)
    {
        _running.Remove(finished.Delivery.Message.Id);
        if (finished.Refusal is { IsDown: true } refusal)
        {
            if (_health.Failed(_clock.GetUtcNow(), Random.Shared.NextDouble(), refusal.Wait)) LogDown(_destination.Name, refusal.Error);
        }
        else if (_health.Succeeded())
        {
            LogBack(_destination.Name);
            _ = HurryAsync();
        }
    }

    private async Task HurryAsync()
    {
        try
        {
            await _writer.WriteAsync(store => store.Hurry(_destination.Name));
            Knock();
        }
        catch (Exception problem)
        {
            LogProblem(problem, "the waiting messages", _destination.Name);      // they'll go out at their own time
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

    [LoggerMessage(Level = LogLevel.Error, Message = "couldn't send {Message} to {Destination}, or couldn't save that we did")]
    private partial void LogProblem(Exception problem, string message, string destination);
}
```

```csharp
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Runs one lane for each destination.</summary>
public sealed class Dispatcher(MessageStore store, StoreWriter writer, Poster poster, RelayMetrics metrics, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Lane> log) : BackgroundService
{
    private readonly List<(Destination Destination, Lane Lane)> _lanes = [.. options.Value.ToDestinations().Select(destination => (destination, new Lane(destination, store, writer, poster, metrics, clock, log)))];

    protected override Task ExecuteAsync(CancellationToken stoppingToken) => Task.WhenAll(_lanes.Select(pair => Task.Run(() => pair.Lane.RunAsync(stoppingToken))));

    public IReadOnlyList<Destination> WhoWants(string type) => [.. _lanes.Select(pair => pair.Destination).Where(destination => destination.Wants(type))];

    public bool Knows(string name) => _lanes.Any(pair => pair.Destination.Name == name);

    /// <summary>These destinations have something new to send.</summary>
    public void Knock(IReadOnlyList<Destination> destinations)
    {
        foreach ((Destination destination, Lane lane) in _lanes)
        {
            if (destinations.Contains(destination)) lane.Knock();
        }
    }

    public void Knock(string name)
    {
        foreach ((Destination destination, Lane lane) in _lanes)
        {
            if (destination.Name == name) lane.Knock();
        }
    }

    public override void Dispose()
    {
        foreach ((_, Lane lane) in _lanes) lane.Dispose();
        base.Dispose();
    }
}
```
:::

:::solution Sparkrelay/RelayOptions.cs and Program.cs (changed)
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

    /// <summary>When it's full, we refuse new messages. The rest of the disk isn't ours.</summary>
    [Range(1, 1_000_000)]
    public long MaxDatabaseMegabytes { get; set; } = 10_000;

    /// <summary>How long a message is kept after everybody got it. An id can only be used again after that.</summary>
    public TimeSpan KeepDelivered { get; set; } = TimeSpan.FromDays(7);
    public TimeSpan KeepGivenUp { get; set; } = TimeSpan.FromDays(30);
    public TimeSpan CleanEvery { get; set; } = TimeSpan.FromHours(1);

    [MinLength(1, ErrorMessage = "Relay:Destinations is empty, so there's nowhere to send anything")]
    public List<DestinationOptions> Destinations { get; set; } = [];

    [MinLength(1, ErrorMessage = "Relay:Senders is empty, so nobody could send anything")]
    public List<SenderOptions> Senders { get; set; } = [];

    public IReadOnlyList<Destination> ToDestinations() => [.. Destinations.Select(options => new Destination(options.Name, options.Url!, options.Types, [.. options.Secrets.Select(secret => Signature.ParseSecret(secret)!)], options.Limit, options.IsPrivate))];
}

public sealed class SenderOptions
{
    public string Name { get; set; } = "";
    public string KeyHash { get; set; } = "";
}

public sealed class DestinationOptions
{
    public string Name { get; set; } = "";
    public Uri? Url { get; set; }
    public List<string> Types { get; set; } = [];
    public List<string> Secrets { get; set; } = [];
    public int Limit { get; set; } = 10;
    public bool IsPrivate { get; set; }
}

/// <summary>Finds every mistake in the settings before the service starts.</summary>
public sealed class RelayOptionsValidator : IValidateOptions<RelayOptions>
{
    public ValidateOptionsResult Validate(string? name, RelayOptions options)
    {
        List<string> problems = [];
        if (options.CleanEvery <= TimeSpan.Zero) problems.Add("CleanEvery must be longer than nothing");
        foreach (DestinationOptions destination in options.Destinations)
        {
            if (destination.Name == "") problems.Add("a destination has no name");
            if (destination.Url is not { IsAbsoluteUri: true, Scheme: "http" or "https" }) problems.Add($"destination '{destination.Name}' needs a Url that starts with https://");
            else if (destination.Url.Scheme == "http" && !destination.IsPrivate) problems.Add($"destination '{destination.Name}' is on the internet, so its Url must start with https://");
            if (destination.Secrets.Count == 0 || destination.Secrets.Any(secret => Signature.ParseSecret(secret) is null)) problems.Add($"destination '{destination.Name}' needs Secrets. 'sparkrelay new-secret' makes one");
            if (destination.Limit is < 1 or > 1000) problems.Add($"destination '{destination.Name}' needs a Limit from 1 to 1000");
        }
        foreach (SenderOptions sender in options.Senders)
        {
            if (sender.Name == "" || sender.KeyHash.Length != 64 || !sender.KeyHash.All(char.IsAsciiHexDigit)) problems.Add($"sender '{sender.Name}' needs a Name and a KeyHash. 'sparkrelay new-key' makes one");
        }
        foreach (var same in options.Destinations.GroupBy(destination => destination.Name).Where(group => group.Count() > 1)) problems.Add($"two destinations are called '{same.Key}'");
        return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
    }
}
```

```csharp
using System.Net;
using Microsoft.Extensions.Options;
using Sparkrelay;
using Sparkrelay.Core;

if (args is ["new-secret"])
{
    Console.WriteLine(Signature.NewSecret());
    return;
}
if (args is ["new-key"])
{
    string key = Senders.NewKey();
    Console.WriteLine($"for the sender:  {key}\nfor the relay:   {Convert.ToHexStringLower(Senders.Hash(key))}");
    return;
}

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.Services.AddSystemd();      // tells systemd when we're ready. Does nothing elsewhere
builder.Services.AddOptions<RelayOptions>().BindConfiguration("Relay").ValidateDataAnnotations().ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<RelayOptions>, RelayOptionsValidator>();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton(services =>
{
    RelayOptions options = services.GetRequiredService<IOptions<RelayOptions>>().Value;
    return new MessageStore(options.Database, services.GetRequiredService<TimeProvider>(), options.MaxDatabaseMegabytes);
});
builder.Services.AddSingleton<StoreWriter>();
builder.Services.AddSingleton<RelayMetrics>();
builder.Services.AddSingleton<MetricsPage>();
builder.Services.AddHostedService<Cleaner>();
builder.Services.AddSingleton<Resolver>(Dns.GetHostAddressesAsync);
builder.Services.AddSingleton(services => new Clients(Clients.Handler(mayBePrivate: false, services.GetRequiredService<Resolver>()), Clients.Handler(mayBePrivate: true, services.GetRequiredService<Resolver>())));
builder.Services.AddSingleton<Senders>();
builder.Services.AddSingleton<Poster>();
builder.Services.AddSingleton<Dispatcher>();
builder.Services.AddHostedService(services => services.GetRequiredService<Dispatcher>());

WebApplication app = builder.Build();
app.Services.GetRequiredService<MetricsPage>();      // it counts from the start, not from the first visit
app.MapApi();
app.Run();

public partial class Program;      // so that the tests can start it
```
:::

:::solution tools/soak.cs
```csharp
#:property PublishAot=false
using System.Diagnostics;
using System.Globalization;
using System.Text;

// Sends for a long time, and writes down how the relay is doing:  dotnet run tools/soak.cs -- 60 100
// (60 minutes, 100 messages per second)
double minutes = double.Parse(args[0], CultureInfo.InvariantCulture);
int perSecond = int.Parse(args[1], CultureInfo.InvariantCulture);

using var http = new HttpClient { BaseAddress = new Uri("http://127.0.0.1:5200") };
http.DefaultRequestHeaders.Authorization = new("Bearer", "only-for-this-computer");
long start = Stopwatch.GetTimestamp();
int sent = 0, accepted = 0;
using var done = new CancellationTokenSource(TimeSpan.FromMinutes(minutes));

Task sending = Task.Run(async () =>
{
    using var tick = new PeriodicTimer(TimeSpan.FromMilliseconds(100));
    while (!done.IsCancellationRequested && await tick.WaitForNextTickAsync())
    {
        // Compare with the clock, so that a slow moment is made up for.
        int behind = (int)(Stopwatch.GetElapsedTime(start).TotalSeconds * perSecond) - sent;
        sent += behind;
        await Task.WhenAll(Enumerable.Range(0, behind).Select(_ => SendAsync()));
    }
});

Console.WriteLine(" min accepted waiting oldest  MB");
using (var tick = new PeriodicTimer(TimeSpan.FromMinutes(Math.Max(minutes / 12, 0.1))))
{
    do
    {
        string page = await http.GetStringAsync("/metrics");
        Console.WriteLine(string.Create(CultureInfo.InvariantCulture,
            $"{Stopwatch.GetElapsedTime(start).TotalMinutes,4:0} {accepted,7} {Read(page, "sparkrelay_waiting{").Sum(),7} {Read(page, "sparkrelay_oldest_seconds{").Max(),4} s {Read(page, "dotnet_process_memory_working_set_bytes").Sum() / 1e6,3:0}"));
    }
    while (await tick.WaitForNextTickAsync() && !done.IsCancellationRequested);
}
await sending;

async Task SendAsync()
{
    // Most messages are small, and a few are big. That's how it is in real life, too.
    int size = Random.Shared.Next(100) == 0 ? 100_000 : Random.Shared.Next(1_000);
    using var body = new StringContent($"\"{new string('x', size)}\"", Encoding.UTF8, "application/json");
    try
    {
        using HttpResponseMessage response = await http.PostAsync("/messages/order.paid", body);
        if (response.IsSuccessStatusCode) Interlocked.Increment(ref accepted);
    }
    catch (HttpRequestException) { }      // the next column shows it
}

// One line for each destination.
static double[] Read(string page, string name) => [.. page.Split('\n').Where(line => line.StartsWith(name, StringComparison.Ordinal)).Select(line => double.Parse(line[(line.LastIndexOf(' ') + 1)..], CultureInfo.InvariantCulture))];
```
:::

:::solution Sparkrelay.Tests/Samples.cs and LaneTests.cs (changed)
```csharp
using System.Collections.Concurrent;
using System.Diagnostics.Metrics;
using System.Net;
using System.Text;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public static class Samples
{
    public static readonly DateTimeOffset Start = new(2026, 12, 1, 8, 0, 0, TimeSpan.Zero);

    public static Message Message(string id = "m1", string type = "order.paid", string data = """{"order":17}""") => new(id, type, Start, Encoding.UTF8.GetBytes(data));

    public static Destination Destination(string name, params string[] types) => new(name, new Uri($"https://{name}.example/hook"), types, [Secret]);

    public static IMeterFactory Meters { get; } = new ServiceCollection().AddMetrics().BuildServiceProvider().GetRequiredService<IMeterFactory>();

    public static byte[] Secret => new byte[32];

    /// <summary>Waits for something that other threads do. Ten seconds is plenty, even on a slow computer.</summary>
    public static async Task Eventually(Func<bool> happened)
    {
        for (int i = 0; i < 1000 && !happened(); i++) await Task.Delay(10);
        Assert.True(happened(), "it didn't happen within ten seconds");
    }
}

/// <summary>An empty folder that's gone after the test.</summary>
public sealed class TempFolder : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("sparkrelay");
    public string this[string name] => Path.Combine(_folder.FullName, name);
    public void Dispose()
    {
        if (Directory.Exists(_folder.FullName)) _folder.Delete(recursive: true);      // the web test host disposes twice
    }
}

/// <summary>Plays all receivers. By default they take everything.</summary>
public sealed class Receivers : HttpMessageHandler
{
    public ConcurrentQueue<(string Host, string Id, string Body)> Got { get; } = [];
    public Func<HttpRequestMessage, CancellationToken, Task<HttpResponseMessage>> Answer { get; set; } = (_, _) => Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK));

    public int CountFor(string host) => Got.Count(request => request.Host == host);

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
    {
        Got.Enqueue((request.RequestUri!.Host.Split('.')[0], request.Headers.GetValues("webhook-id").Single(), await request.Content!.ReadAsStringAsync(cancellationToken)));
        return await Answer(request, cancellationToken);
    }
}

/// <summary>The real program, with a clock we move and receivers we play.</summary>
public sealed class RelayApp : WebApplicationFactory<Program>
{
    private readonly TempFolder _folder = new();
    public FakeTimeProvider Clock { get; } = new(Samples.Start);
    public Receivers Receivers { get; } = new();
    public Dictionary<string, string> Settings { get; } = new()
    {
        ["Relay:Destinations:0:Name"] = "billing",
        ["Relay:Destinations:0:Url"] = "https://billing.example/hook",
        ["Relay:Destinations:0:Secrets:0"] = Convert.ToBase64String(Samples.Secret),
        ["Relay:Destinations:0:Types:0"] = "order.paid",
        ["Relay:Destinations:1:Name"] = "archive",
        ["Relay:Destinations:1:Url"] = "https://archive.example/hook",
        ["Relay:Destinations:1:Secrets:0"] = Convert.ToBase64String(Samples.Secret),
        ["Relay:Senders:0:Name"] = "shop",
        ["Relay:Senders:0:KeyHash"] = Convert.ToHexString(Senders.Hash("the-key")),
    };

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("Relay:Database", _folder["relay.db"]);
        foreach ((string key, string value) in Settings) builder.UseSetting(key, value);
        builder.ConfigureTestServices(services =>
        {
            services.AddSingleton<TimeProvider>(Clock);
            services.AddSingleton(new Clients(Receivers, Receivers));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        if (disposing) _folder.Dispose();
    }
}
```

```csharp
using System.Net;
using Microsoft.Extensions.Logging.Abstractions;
using Microsoft.Extensions.Options;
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
    private readonly StoreWriter _writer;
    private readonly Destination _billing = Samples.Destination("billing");
    private readonly Lane _lane;

    public LaneTests()
    {
        _store = new MessageStore(_folder["relay.db"], _clock);
        _writer = new StoreWriter(_store);
        _lane = new Lane(_billing, _store, _writer, new Poster(new Clients(_receivers, _receivers), _clock), new RelayMetrics(Samples.Meters, _store, Options.Create(new RelayOptions()), _clock), _clock, NullLogger.Instance);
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
    public async Task Stopping_waits_for_what_is_on_its_way_and_starts_nothing_new()
    {
        var answer = new TaskCompletionSource<HttpResponseMessage>();
        _receivers.Answer = (_, _) => answer.Task;
        Accept(50);
        Task running = _lane.RunAsync(_stop.Token);
        await Samples.Eventually(() => _receivers.Got.Count == 10);

        await _stop.CancelAsync();
        await Task.Delay(50);
        Assert.False(running.IsCompleted);

        answer.SetResult(new HttpResponseMessage(HttpStatusCode.OK));
        await running.WaitAsync(TimeSpan.FromSeconds(10));
        Assert.Equal(10, _receivers.Got.Count);
        Assert.Equal(40, _store.Due("billing", _clock.GetUtcNow(), 100).Count);      // and the ten are saved as done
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

    private static DateTimeOffset InDays(int days) => Samples.Start.AddDays(days);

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
    public void Only_finished_messages_are_removed()
    {
        using MessageStore store = Open();
        foreach (string id in new[] { "done", "half", "hopeless" }) store.Accept(Samples.Message(id), _both);
        foreach (string destination in new[] { "billing", "archive" })
        {
            foreach (Delivery delivery in store.Due(destination, Samples.Start, 10))
            {
                if (delivery.Message.Id == "hopeless") store.GiveUp(delivery, "answered 410");
                else if (delivery.Message.Id == "done" || destination == "archive") store.Delivered(delivery);
            }
        }

        Assert.Equal(0, store.Remove(Samples.Start, Samples.Start, 10));
        Assert.Equal(1, store.Remove(InDays(1), givenUpBefore: Samples.Start, 10));
        Assert.Equal(Accepted.New, store.Accept(Samples.Message("done"), []));
        Assert.Equal(Accepted.SeenBefore, store.Accept(Samples.Message("half"), _both));
        Assert.Equal(2, store.Remove(InDays(1), givenUpBefore: InDays(1), 10));      // "done" and "hopeless"
        Assert.Equal("half", store.Due("billing", InDays(1), 10).Single().Message.Id);
    }

    [Fact]
    public void Removing_makes_room_again()
    {
        using var store = new MessageStore(_folder["small.db"], _clock, maxMegabytes: 1);
        string big = $"\"{new string('x', 50_000)}\"";
        int count = 0;
        while (store.Accept(Samples.Message($"m{count}", data: big), []) == Accepted.New) count++;
        Assert.InRange(count, 10, 30);

        store.Remove(InDays(1), InDays(1), 500);

        Assert.Equal(Accepted.New, store.Accept(Samples.Message("one more", data: big), []));
    }

    [Fact]
    public void Status_says_who_is_waiting_and_since_when()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message("m1"), _both);
        store.Accept(Samples.Message("m2") with { ReceivedAt = InDays(1) }, _both);
        store.Delivered(store.Due("archive", InDays(1), 1).Single());
        store.GiveUp(store.Due("archive", InDays(1), 1).Single(), "answered 410");

        Assert.Equal([new LaneStatus("archive", 0, null, 1, "answered 410"), new LaneStatus("billing", 2, Samples.Start, 0, null)], store.Status());
        Assert.Equal(1, store.RetryGivenUp("archive"));
        Assert.Single(store.Due("archive", InDays(1), 10));
    }

    [Fact]
    public void Nothing_waits_forever_for_a_destination_that_is_gone()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        store.GiveUpWithoutDestination(["archive"], receivedBefore: InDays(1));

        Assert.Empty(store.Due("billing", InDays(1), 10));
        Assert.Single(store.Due("archive", InDays(1), 10));
    }

    [Fact]
    public void Only_one_relay_can_use_a_database()
    {
        using (MessageStore store = Open())
        {
            var problem = Assert.Throws<InvalidOperationException>(Open);
            Assert.Contains("another sparkrelay", problem.Message);
        }
        Open().Dispose();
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
        request.Headers.Add("Authorization", "Bearer the-key");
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
        var end = new TaskCompletionSource();
        _app.Receivers.Answer = async (request, _) =>
        {
            if (request.RequestUri!.Host == "billing.example") await end.Task;
            return new HttpResponseMessage(HttpStatusCode.OK);
        };

        for (int i = 0; i < 100; i++) await PostAsync();

        await Samples.Eventually(() => _app.Receivers.CountFor("archive") == 100);
        Assert.Equal(10, _app.Receivers.CountFor("billing"));      // its limit, and not one more
        end.SetResult();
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

    [Theory]
    [InlineData(null)]
    [InlineData("Bearer another-key")]
    [InlineData("the-key")]
    public async Task Strangers_cannot_send(string? authorization)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, "/messages/order.paid") { Content = new StringContent("{}") };
        if (authorization is not null) request.Headers.TryAddWithoutValidation("Authorization", authorization);
        Assert.Equal(HttpStatusCode.Unauthorized, (await _app.CreateClient().SendAsync(request)).StatusCode);
    }

    [Fact]
    public async Task A_full_database_refuses_messages_and_keeps_the_ones_it_has()
    {
        _app.Settings["Relay:MaxDatabaseMegabytes"] = "1";
        string big = $"\"{new string('x', 100_000)}\"";
        int accepted = 0;
        HttpResponseMessage response;
        while ((response = await PostAsync(big, key: $"m{accepted}")).IsSuccessStatusCode && accepted < 100) accepted++;

        Assert.Equal(HttpStatusCode.ServiceUnavailable, response.StatusCode);
        Assert.Equal("1", response.Headers.GetValues("Retry-After").Single());
        Assert.InRange(accepted, 5, 15);
        await Samples.Eventually(() => _app.Receivers.CountFor("archive") == accepted);
    }

    private async Task<string> GetAsync(string path)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, path);
        request.Headers.Add("Authorization", "Bearer the-key");
        using HttpResponseMessage response = await _app.CreateClient().SendAsync(request);
        return await response.Content.ReadAsStringAsync();
    }

    [Fact]
    public async Task The_numbers_tell_what_happened()
    {
        _app.Receivers.Answer = (request, _) => Task.FromResult(new HttpResponseMessage(request.RequestUri!.Host == "billing.example" ? HttpStatusCode.BadRequest : HttpStatusCode.OK));
        await PostAsync(key: "m1");
        await PostAsync(key: "m1");
        await PostAsync(key: "m2");
        await Samples.Eventually(() => _app.Receivers.Got.Count == 4);
        _app.Clock.Advance(TimeSpan.FromSeconds(2));

        string page = "";
        await Samples.Eventually(() => (page = GetAsync("/metrics").Result).Contains("sparkrelay_deliveries_total{destination=\"archive\",result=\"ok\"} 2\n", StringComparison.Ordinal));
        Assert.Contains("sparkrelay_messages_total{result=\"new\"} 2\n", page, StringComparison.Ordinal);
        Assert.Contains("sparkrelay_messages_total{result=\"seen before\"} 1\n", page, StringComparison.Ordinal);
        Assert.Contains("sparkrelay_waiting{destination=\"billing\"} 2\n", page, StringComparison.Ordinal);
        Assert.Contains("sparkrelay_oldest_seconds{destination=\"billing\"} 2\n", page, StringComparison.Ordinal);
        Assert.Contains("sparkrelay_waiting{destination=\"archive\"} 0\n", page, StringComparison.Ordinal);
        Assert.Contains("answered 400", await GetAsync("/status"), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_problem_that_is_over_disappears_from_the_page()
    {
        var answer = new TaskCompletionSource<HttpResponseMessage>();
        _app.Receivers.Answer = (_, _) => answer.Task;
        await PostAsync(type: "order.sent");
        Assert.Contains("sparkrelay_waiting{destination=\"archive\"} 1\n", await GetAsync("/metrics"), StringComparison.Ordinal);

        answer.SetResult(new HttpResponseMessage(HttpStatusCode.OK));
        await Samples.Eventually(() => GetAsync("/metrics").Result.Contains("sparkrelay_waiting{destination=\"archive\"} 0\n", StringComparison.Ordinal));
    }

    [Fact]
    public async Task What_was_given_up_gets_another_chance()
    {
        _app.Receivers.Answer = (_, _) => Task.FromResult(new HttpResponseMessage(HttpStatusCode.Gone));
        await PostAsync();
        await Samples.Eventually(() => _app.Receivers.Got.Count == 2);
        await Samples.Eventually(() => { _app.Clock.Advance(TimeSpan.FromHours(1)); return GetAsync("/status").Result.Contains("\"waiting\":0", StringComparison.Ordinal); });

        _app.Receivers.Got.Clear();
        _app.Receivers.Answer = (_, _) => Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK));
        using var request = new HttpRequestMessage(HttpMethod.Post, "/destinations/billing/retry");
        request.Headers.Add("Authorization", "Bearer the-key");
        Assert.Equal("{\"again\":1}", await (await _app.CreateClient().SendAsync(request)).Content.ReadAsStringAsync());

        await Samples.Eventually(() => _app.Receivers.CountFor("billing") == 1);
    }

    [Fact]
    public async Task Healthy_means_that_it_can_save()
    {
        Assert.Equal(HttpStatusCode.OK, (await _app.CreateClient().GetAsync("/health")).StatusCode);

        using var release = new ManualResetEventSlim();
        Task stuck = _app.Services.GetRequiredService<StoreWriter>().WriteAsync(_ => release.Wait());
        Task<HttpResponseMessage> answer = _app.CreateClient().GetAsync("/health");
        await Samples.Eventually(() => { _app.Clock.Advance(TimeSpan.FromSeconds(1)); return answer.IsCompleted; });
        Assert.Equal(HttpStatusCode.ServiceUnavailable, (await answer).StatusCode);

        release.Set();
        await stuck;
    }

    [Fact]
    public void Wrong_settings_stop_it_at_the_start()
    {
        _app.Settings["Relay:Destinations:1:Name"] = "billing";
        _app.Settings["Relay:Destinations:0:Url"] = "billing.example/hook";

        _app.Settings["Relay:Destinations:0:Secrets:0"] = "short";
        _app.Settings["Relay:Senders:0:KeyHash"] = "the-key";

        var problem = Assert.Throws<OptionsValidationException>(() => _app.CreateClient());
        Assert.Contains("two destinations are called 'billing'", problem.Message);
        Assert.Contains("needs a Url", problem.Message);
        Assert.Contains("needs Secrets", problem.Message);
        Assert.Contains("needs a Name and a KeyHash", problem.Message);
    }
}
```
:::

## Self-check

> [!CHECK]
> - Why does the big `DELETE` stop the whole service?
> - Which number tells you that the promise is in danger, and why not the number of errors?
> - Why was a gauge without a report a problem?
> - What does "healthy" mean for this service?
> - Why was the waste invisible in the tests?

## Checkpoint

That's level 2. sparkrelay has about 1,300 lines and 76 tests, and it keeps a promise through crashes, dead receivers and full disks. Along the way you've built the parts that nearly every service needs: a table that remembers, lanes, back pressure, a clean stop, and numbers that tell the truth.

Until now, ASP.NET did the web part for you. In level 3, you'll build that yourself: **hearthserve**, a web server from bare sockets. It begins with [F3.1: What a browser really sends](/tracks/csharp-full-scale/f3-1-parser).
