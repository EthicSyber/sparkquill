---
title: "F2.4: Stop it, crash it, flood it"
group: "Level 2: Running (sparkrelay)"
summary: Update the service without sending anything twice, prove with twenty crashes that nothing gets lost, and accept nearly four times as many messages without a faster disk.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

A program that kills your program, again and again, while messages pour in. Then it counts:

```text
$ dotnet run tools/crash.cs -- KILL 20
20 times KILL, 9292 messages accepted
lost: 0, delivered more than once: 168
$ dotnet run tools/crash.cs -- TERM 20
20 times TERM, 9896 messages accepted
lost: 0, delivered more than once: 0
```

## What you'll learn

- Stopping: what a service still has to do when it's told to go
- Proving a promise by experiment, not by reading the code
- Group commit: one wait for the disk, shared by a hundred messages
- Back pressure: saying "not now" while you still can
- What to do when the disk is full, and what must go on even then

## Break it: every update sends things twice

Most services don't crash often. But they're updated every week, and each update is a stop. .NET is polite about it: `systemctl stop` or Ctrl+C sends a signal, and `stoppingToken` tells everybody. In F2.3 we hand this token to `HttpClient`, which ends the running requests at once. Clean, isn't it?

I let the new `tools/crash.cs` stop the relay from F2.3 five times, politely, with `TERM`:

```text
5 times TERM, 1567 messages accepted
lost: 0, delivered more than once: 50
```

Exactly ten for each stop, and ten is the lane's limit. These messages were on their way. The receiver got them and was working on them. We hung up, never heard the "OK", and sent them all again after the start.

That's allowed, since we promised "at least once". But a crash is bad luck, and an update is a plan. We should do better on purpose than by accident.

And there's a second weakness. Many senders at once:

```text
$ dotnet run tools/send.cs -- 5000 ping 1
678 per second, the slowest took 48 ms
$ dotnet run tools/send.cs -- 5000 ping 64
1597 per second, the slowest took 169 ms
$ dotnet run tools/send.cs -- 5000 ping 512
1672 per second, the slowest took 566 ms
```

From a certain point, more senders only wait longer. Each message waits for the disk, one after the other, and everybody stands in line behind the same lock.

## Step 1: stop like a shop

A shop that closes doesn't throw its customers out. It locks the door, and serves those who are inside.

```csharp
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
```

After the signal, nothing new is started. The loop goes on until nothing is on its way, and the results are saved as usual.

How long can that take? `PostAsync` no longer gets the stop signal, but it has its time limit of ten seconds. So **every send ends within ten seconds**, and so does the lane. .NET waits up to 30 seconds for its services, so there's room to spare.

> [!PITFALL]
> "Wait until everything is done" is only safe if everything ends. Before you write such a loop, find the time limit for each thing it waits for. Without one, your service hangs at every update, until somebody loses patience and uses `kill -9`.

## Step 2: one writer, one wait

The disk needs a moment to confirm a commit. It hardly matters whether the commit has one message or a hundred. It's like a ferry: the crossing takes the same time with one car or with fifty. So we shouldn't send a ferry for each car.

```csharp
using System.Threading.Channels;

namespace Sparkrelay;

/// <summary>
/// The only place that writes to the store. It takes everything that's waiting and saves it in one go,
/// because a hundred messages in one transaction cost about as much as one.
/// </summary>
public sealed class StoreWriter : IAsyncDisposable
{
    public const int Capacity = 1000;
    private const int MostAtOnce = 500;

    private abstract class Job
    {
        public abstract void Run(MessageStore store);
        public abstract void Done();
        public abstract void Failed(Exception problem);
    }

    private sealed class Job<T>(Func<MessageStore, T> work) : Job
    {
        // Without this option, the code that waits would run on our thread and hold up the next batch.
        private readonly TaskCompletionSource<T> _promise = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private T? _result;

        public Task<T> Result => _promise.Task;
        public override void Run(MessageStore store) => _result = work(store);
        public override void Done() => _promise.SetResult(_result!);
        public override void Failed(Exception problem) => _promise.SetException(problem);
    }

    private readonly Channel<Job> _jobs = Channel.CreateBounded<Job>(new BoundedChannelOptions(Capacity) { SingleReader = true });
    private readonly MessageStore _store;
    private readonly Task _loop;

    public StoreWriter(MessageStore store)
    {
        _store = store;
        _loop = Task.Run(RunAsync);
    }

    /// <summary>Null if too much is waiting already. When the task is done, the work is on the disk.</summary>
    public Task<T>? TryWrite<T>(Func<MessageStore, T> work)
    {
        var job = new Job<T>(work);
        return _jobs.Writer.TryWrite(job) ? job.Result : null;
    }

    /// <summary>For work that must not be dropped. Waits for a free place.</summary>
    public async Task WriteAsync(Action<MessageStore> work)
    {
        var job = new Job<bool>(store => { work(store); return true; });
        await _jobs.Writer.WriteAsync(job);
        await job.Result;
    }

    private async Task RunAsync()
    {
        var batch = new List<Job>();
        while (await _jobs.Reader.WaitToReadAsync())
        {
            while (batch.Count < MostAtOnce && _jobs.Reader.TryRead(out Job? job)) batch.Add(job);
            try
            {
                _store.Together(() => batch.ForEach(job => job.Run(_store)));
                batch.ForEach(job => job.Done());      // only now, after the commit
            }
            catch (Exception problem)
            {
                batch.ForEach(job => job.Failed(problem));      // nothing of this batch was saved
            }
            batch.Clear();
        }
    }

    public async ValueTask DisposeAsync()
    {
        _jobs.Writer.TryComplete();
        await _loop;      // what's waiting is still saved
    }
}
```

Everybody who wants to write puts a job into a channel and waits. One loop takes **everything that's there**, does it in one transaction, and then tells everybody. While the disk is busy, new jobs arrive, and they're the next batch.

It's the nice kind of machine that gets better under load. With a single sender, each batch has one job, and nobody waits longer than before. With 500 senders, each batch has hundreds.

The most important thing hasn't changed. The answer 202 is sent after the commit, because `Done` comes after `Together`. We didn't buy the speed with the promise.

```text
              F2.3          F2.4
 1 sender      678 per s     700 per s
64 senders    1597 per s    5949 per s
512 senders   1672 per s    6800 per s
```

Nearly four times as many, on the same disk.

If one job in a batch fails, the whole transaction is undone, and **everybody** in it gets the error. It would be possible to try them one by one. But what fails here is the disk, and that concerns all of them. The senders get a 503 and send again.

> [!PITFALL]
> `RunContinuationsAsynchronously` looks like a detail. Without it, `SetResult` runs the waiting code **right there**, on the writer's thread: the rest of the web request, the answer, everything. The one thread that all others wait for would be busy with their work.

## Step 3: "not now" is an answer

What if the messages come faster than the disk can take them? The line gets longer. In many programs, this line is a list in memory, and it grows until the memory is full. Then the program dies, and takes the whole line with it.

Our channel has 1,000 places. If it's full, `TryWrite` returns `null`, and the API answers:

```text
HTTP/1.1 503 Service Unavailable
Retry-After: 1
```

That's **back pressure**. The sender still has the message, and it knows that. Nobody made a promise. A quick "no" is worth more than a "yes" after two minutes, or none at all.

The lanes write into the same channel, but they use `WriteAsync`, which waits for a free place. "It was delivered" must not be thrown away.

## Step 4: when the disk is full

Billing is dead over the holidays, the messages pile up, and the database fills the disk. Then not only we stop, but everything on this server. So there's an upper limit, `MaxDatabaseMegabytes`.

My first version was one line. SQLite has a setting for it, `PRAGMA max_page_count`. I wrote a test: fill the database, see the 503, and then check that the messages we have are still delivered. It failed.

The receiver got its message, and then we wanted to write `Delivered` into the table. For that, SQLite sometimes needs a new page as well, and it wasn't allowed one. So we couldn't write it down, and sent the message again. A full database would have sent the same messages in a circle, and it could never have become emptier.

```csharp
// Only new messages are refused. Writing down that one was delivered must always work.
if (Number("PRAGMA page_count") * Number("PRAGMA page_size") >= _maxBytes)
{
    accepted = Accepted.NoRoom;
    return;
}
```

Now the limit is only for **new** messages. What's needed to get the work done always has room. Remember this one, because it's everywhere: a full system needs space to become empty.

## Step 5: only one at a time

If somebody starts the relay twice by mistake, both read the same table, and every message goes out twice. A file prevents it:

```csharp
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
```

Why not a file with the process number in it, as many programs do? After a crash, the file is still there, and the next start refuses, for no reason, at three in the morning. An open file belongs to the process. When it ends, no matter how, the operating system lets go of it.

## Step 6: prove it

"I've thought it through, nothing can get lost" isn't enough for such a promise. `tools/crash.cs` tries it out:

```csharp
for (int round = 1; round <= rounds; round++)
{
    using Process running = Start();
    await Task.Delay(1000 + Random.Shared.Next(1000));
    using (Process kill = Process.Start("kill", [$"-{signal}", running.Id.ToString(CultureInfo.InvariantCulture)])) await kill.WaitForExitAsync();
    await running.WaitForExitAsync();
}
await enough.CancelAsync();
await Task.WhenAll(senders);

// One last start, and this time it may finish. A message that failed several times can need a few minutes.
using Process last = Start();
for (int i = 0; i < 6000 && accepted.Any(id => !received.ContainsKey(id)); i++) await Task.Delay(100);
last.Kill();
```

Eight senders write down every message for which they got a 202. A receiver writes down everything that arrives. After a random time between one and two seconds the relay is killed, and started again. In the end, everything from the first list must be in the second one.

The random time matters. You don't know which line is the dangerous one. After twenty rounds, the plug has been pulled at twenty different places.

Look at the end of the tool, too. If no message was accepted at all, it says so and fails. On my first try the relay couldn't start, and the result was "lost: 0". It was true, and it proved nothing.

The result is at the top of this lesson. A crash can still send up to ten messages per lane twice. That's the price of "at least once", and `webhook-id` lets the receiver notice it. An update doesn't cost anything any more.

## Practice

**1.** The receiver in `tools/crash.cs` always says yes. Let it refuse every fifth message. What do you expect?

:::solution
```csharp
if (Random.Shared.Next(100) < 20) return Results.StatusCode(503);
```

This goes before `received.AddOrUpdate`, and the method ends with `return Results.Ok();`. The refused messages come back a few seconds later, and those that were refused several times need a minute or two. That's why the program waits so patiently in the end. My first version only waited for 30 seconds and reported three lost messages. They weren't lost, they were waiting for their fourth try. **When a test accuses your program, check the test as well.**

```text
10 times KILL, 4129 messages accepted
lost: 0, delivered more than once: 69
```
:::

**2.** Billing gets a message twice after a crash. It should only book it once. It has its own database. What does it have to do?

:::hint
Two things must happen together, or not at all.
:::

:::answer
It has a table with the ids it has seen. In **one transaction** it inserts the `webhook-id` and books the payment. If the id is there already, it does nothing and answers 200.

If it did that in two steps, a crash in between would break it: the id is noted, but the payment isn't booked. Or it's booked, and not noted. And the answer must be 200 also for the second time. With an error, we'd send it a third time.
:::

**3.** What does the relay do if the disk really is full, because another program filled it?

:::answer
The commit fails with a `SqliteException`. The writer passes it on to all jobs of the batch. Senders get a 503 and keep their messages. A lane that couldn't save its result treats it as a failure. After five of them it pauses, so it doesn't send the same messages in a quick circle. Once there's space again, everything continues. It's not pretty, but nothing is lost.
:::

## The files

:::solution Sparkrelay/StoreWriter.cs
```csharp
using System.Threading.Channels;

namespace Sparkrelay;

/// <summary>
/// The only place that writes to the store. It takes everything that's waiting and saves it in one go,
/// because a hundred messages in one transaction cost about as much as one.
/// </summary>
public sealed class StoreWriter : IAsyncDisposable
{
    public const int Capacity = 1000;
    private const int MostAtOnce = 500;

    private abstract class Job
    {
        public abstract void Run(MessageStore store);
        public abstract void Done();
        public abstract void Failed(Exception problem);
    }

    private sealed class Job<T>(Func<MessageStore, T> work) : Job
    {
        // Without this option, the code that waits would run on our thread and hold up the next batch.
        private readonly TaskCompletionSource<T> _promise = new(TaskCreationOptions.RunContinuationsAsynchronously);
        private T? _result;

        public Task<T> Result => _promise.Task;
        public override void Run(MessageStore store) => _result = work(store);
        public override void Done() => _promise.SetResult(_result!);
        public override void Failed(Exception problem) => _promise.SetException(problem);
    }

    private readonly Channel<Job> _jobs = Channel.CreateBounded<Job>(new BoundedChannelOptions(Capacity) { SingleReader = true });
    private readonly MessageStore _store;
    private readonly Task _loop;

    public StoreWriter(MessageStore store)
    {
        _store = store;
        _loop = Task.Run(RunAsync);
    }

    /// <summary>Null if too much is waiting already. When the task is done, the work is on the disk.</summary>
    public Task<T>? TryWrite<T>(Func<MessageStore, T> work)
    {
        var job = new Job<T>(work);
        return _jobs.Writer.TryWrite(job) ? job.Result : null;
    }

    /// <summary>For work that must not be dropped. Waits for a free place.</summary>
    public async Task WriteAsync(Action<MessageStore> work)
    {
        var job = new Job<bool>(store => { work(store); return true; });
        await _jobs.Writer.WriteAsync(job);
        await job.Result;
    }

    private async Task RunAsync()
    {
        var batch = new List<Job>();
        while (await _jobs.Reader.WaitToReadAsync())
        {
            while (batch.Count < MostAtOnce && _jobs.Reader.TryRead(out Job? job)) batch.Add(job);
            try
            {
                _store.Together(() => batch.ForEach(job => job.Run(_store)));
                batch.ForEach(job => job.Done());      // only now, after the commit
            }
            catch (Exception problem)
            {
                batch.ForEach(job => job.Failed(problem));      // nothing of this batch was saved
            }
            batch.Clear();
        }
    }

    public async ValueTask DisposeAsync()
    {
        _jobs.Writer.TryComplete();
        await _loop;      // what's waiting is still saved
    }
}
```
:::

:::solution Sparkrelay/MessageStore.cs (changed)
```csharp
using Microsoft.Data.Sqlite;
using Sparkrelay.Core;

namespace Sparkrelay;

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
            if (Number("PRAGMA page_count") * Number("PRAGMA page_size") >= _maxBytes)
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

:::solution Sparkrelay/Lane.cs, Poster.cs and Dispatcher.cs (changed)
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
    private readonly TimeProvider _clock;
    private readonly ILogger _log;
    private readonly LaneHealth _health;

    // Everything that can wake the lane up comes through here. Null: "have a look".
    private readonly Channel<Finished?> _news = Channel.CreateUnbounded<Finished?>(new UnboundedChannelOptions { SingleReader = true });
    private readonly ITimer _alarm;
    private readonly HashSet<string> _running = [];      // only RunAsync touches this, so it needs no lock

    private sealed record Finished(Delivery Delivery, Refusal? Refusal);

    public Lane(Destination destination, MessageStore store, StoreWriter writer, Poster poster, TimeProvider clock, ILogger log)
    {
        (_destination, _store, _writer, _poster, _clock, _log) = (destination, store, writer, poster, clock, log);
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
            refusal = await _poster.PostAsync(_destination, delivery.Message);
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
using System.Globalization;
using System.Net;
using System.Net.Http.Headers;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Why a receiver doesn't have the message yet.</summary>
/// <param name="IsDown">The receiver itself is in trouble. Otherwise it only disliked this message.</param>
/// <param name="Wait">How long it asked us to wait.</param>
public sealed record Refusal(string Error, bool IsDown, TimeSpan? Wait = null);

/// <summary>Sends one message to one receiver, once.</summary>
public sealed class Poster(Clients clients, TimeProvider clock)
{
    private static readonly TimeSpan Timeout = TimeSpan.FromSeconds(10);

    /// <summary>Null if the receiver has it. This always ends, after ten seconds at the latest.</summary>
    public async Task<Refusal?> PostAsync(Destination destination, Message message)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, destination.Url);
        byte[] body = message.ToBody();
        DateTimeOffset now = clock.GetUtcNow();
        request.Content = new ByteArrayContent(body);
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        request.Headers.Add("webhook-id", message.Id);
        request.Headers.Add("webhook-timestamp", now.ToUnixTimeSeconds().ToString(CultureInfo.InvariantCulture));
        request.Headers.Add("webhook-signature", Signature.Sign(destination.Secrets, message.Id, now, body));

        using var tooLong = new CancellationTokenSource(Timeout, clock);
        try
        {
            using HttpResponseMessage response = await clients.For(destination).SendAsync(request, HttpCompletionOption.ResponseHeadersRead, tooLong.Token);
            if (response.IsSuccessStatusCode) return null;
            bool isDown = (int)response.StatusCode >= 500 || response.StatusCode == HttpStatusCode.TooManyRequests;
            return new Refusal($"answered {(int)response.StatusCode}", isDown, WaitFrom(response));
        }
        catch (HttpRequestException problem)
        {
            return new Refusal(problem.Message, IsDown: true);
        }
        catch (OperationCanceledException)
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

```csharp
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Runs one lane for each destination.</summary>
public sealed class Dispatcher(MessageStore store, StoreWriter writer, Poster poster, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Lane> log) : BackgroundService
{
    private readonly List<(Destination Destination, Lane Lane)> _lanes = [.. options.Value.ToDestinations().Select(destination => (destination, new Lane(destination, store, writer, poster, clock, log)))];

    protected override Task ExecuteAsync(CancellationToken stoppingToken) => Task.WhenAll(_lanes.Select(pair => Task.Run(() => pair.Lane.RunAsync(stoppingToken))));

    public IReadOnlyList<Destination> WhoWants(string type) => [.. _lanes.Select(pair => pair.Destination).Where(destination => destination.Wants(type))];

    /// <summary>These destinations have something new to send.</summary>
    public void Knock(IReadOnlyList<Destination> destinations)
    {
        foreach ((Destination destination, Lane lane) in _lanes)
        {
            if (destinations.Contains(destination)) lane.Knock();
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

:::solution Sparkrelay/Api.cs, RelayOptions.cs and Program.cs (changed)
```csharp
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
        app.MapPost("/messages/{type}", AcceptAsync).AddEndpointFilter(OnlyKnownSendersAsync);
    }

    private static async ValueTask<object?> OnlyKnownSendersAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        HttpRequest request = context.HttpContext.Request;
        bool isKnown = context.HttpContext.RequestServices.GetRequiredService<Senders>().Find(request.Headers.Authorization) is not null;
        return isKnown ? await next(context) : Results.Problem("this needs a key: Authorization: Bearer ...", statusCode: 401);
    }

    // 202 means: we have it, and we'll take care of it. Not that it has arrived.
    private static async Task<IResult> AcceptAsync(string type, HttpRequest request, StoreWriter writer, Dispatcher dispatcher, TimeProvider clock, ILogger<Program> log, HttpResponse response, CancellationToken stop)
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
        return Results.Accepted(value: new { id });

        // The sender still has the message, and it knows that. Nothing is lost.
        IResult NotNow(string why)
        {
            response.Headers.RetryAfter = "1";
            return Results.Problem(why, statusCode: 503);
        }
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

    [LoggerMessage(Level = LogLevel.Error, Message = "a message couldn't be saved")]
    private static partial void LogNotSaved(ILogger log, Exception problem);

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

    /// <summary>When it's full, we refuse new messages. The rest of the disk isn't ours.</summary>
    [Range(1, 1_000_000)]
    public long MaxDatabaseMegabytes { get; set; } = 10_000;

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
builder.Services.AddOptions<RelayOptions>().BindConfiguration("Relay").ValidateDataAnnotations().ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<RelayOptions>, RelayOptionsValidator>();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton(services =>
{
    RelayOptions options = services.GetRequiredService<IOptions<RelayOptions>>().Value;
    return new MessageStore(options.Database, services.GetRequiredService<TimeProvider>(), options.MaxDatabaseMegabytes);
});
builder.Services.AddSingleton<StoreWriter>();
builder.Services.AddSingleton<Resolver>(Dns.GetHostAddressesAsync);
builder.Services.AddSingleton(services => new Clients(Clients.Handler(mayBePrivate: false, services.GetRequiredService<Resolver>()), Clients.Handler(mayBePrivate: true, services.GetRequiredService<Resolver>())));
builder.Services.AddSingleton<Senders>();
builder.Services.AddSingleton<Poster>();
builder.Services.AddSingleton<Dispatcher>();
builder.Services.AddHostedService(services => services.GetRequiredService<Dispatcher>());

WebApplication app = builder.Build();
app.MapApi();
app.Run();

public partial class Program;      // so that the tests can start it
```
:::

:::solution tools/crash.cs
```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Text;

// Stops the relay again and again while messages pour in, and then counts.
//   dotnet run tools/crash.cs -- KILL 20      pulls the plug (kill -9), 20 times
//   dotnet run tools/crash.cs -- TERM 20      asks it to stop, 20 times
string signal = args[0];
int rounds = int.Parse(args[1], CultureInfo.InvariantCulture);
string relay = Path.GetFullPath(args.Length > 2 ? args[2] : "Sparkrelay/bin/Debug/net11.0/sparkrelay.dll");
string folder = Directory.CreateTempSubdirectory("crash").FullName;

// The receiver. It needs a moment for each message, so that there's always something on its way.
var received = new ConcurrentDictionary<string, int>();
WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
builder.WebHost.UseUrls("http://127.0.0.1:5300");
builder.Logging.SetMinimumLevel(LogLevel.Warning);
WebApplication receiver = builder.Build();
receiver.MapPost("/{name}", async (HttpRequest request) =>
{
    received.AddOrUpdate(request.Headers["webhook-id"].ToString(), 1, (_, times) => times + 1);
    await Task.Delay(20);
});
await receiver.StartAsync();

// The senders. They only count a message once the relay said 202.
var accepted = new ConcurrentBag<string>();
using var http = new HttpClient();
http.DefaultRequestHeaders.Authorization = new("Bearer", "only-for-this-computer");
using var enough = new CancellationTokenSource();
int next = 0;
Task[] senders = [.. Enumerable.Range(0, 8).Select(_ => Task.Run(async () =>
{
    while (!enough.IsCancellationRequested)
    {
        string id = $"m{Interlocked.Increment(ref next)}";
        using var request = new HttpRequestMessage(HttpMethod.Post, "http://127.0.0.1:5200/messages/test") { Content = new StringContent("{}", Encoding.UTF8, "application/json") };
        request.Headers.Add("Idempotency-Key", id);
        try
        {
            using HttpResponseMessage response = await http.SendAsync(request);
            if (response.IsSuccessStatusCode) accepted.Add(id);
        }
        catch (HttpRequestException)
        {
            await Task.Delay(20);      // it's down at the moment
        }
        await Task.Delay(15);
    }
}))];

for (int round = 1; round <= rounds; round++)
{
    using Process running = Start();
    await Task.Delay(1000 + Random.Shared.Next(1000));
    using (Process kill = Process.Start("kill", [$"-{signal}", running.Id.ToString(CultureInfo.InvariantCulture)])) await kill.WaitForExitAsync();
    await running.WaitForExitAsync();
}
await enough.CancelAsync();
await Task.WhenAll(senders);

// One last start, and this time it may finish. A message that failed several times can need a few minutes.
using Process last = Start();
for (int i = 0; i < 6000 && accepted.Any(id => !received.ContainsKey(id)); i++) await Task.Delay(100);
last.Kill();

if (accepted.IsEmpty)
{
    Console.WriteLine("Nothing was accepted, so this proves nothing. Does the relay start?");
    return 1;
}
Console.WriteLine($"{rounds} times {signal}, {accepted.Count} messages accepted");
Console.WriteLine($"lost: {accepted.Count(id => !received.ContainsKey(id))}, delivered more than once: {received.Values.Count(times => times > 1)}");
Directory.Delete(folder, recursive: true);
return accepted.All(received.ContainsKey) ? 0 : 1;

Process Start()
{
    var start = new ProcessStartInfo("dotnet", [relay]) { WorkingDirectory = Path.GetDirectoryName(relay), RedirectStandardOutput = true };
    start.Environment["ASPNETCORE_ENVIRONMENT"] = "Development";
    start.Environment["Relay__Database"] = Path.Combine(folder, "relay.db");
    Process process = Process.Start(start)!;
    process.OutputDataReceived += (_, _) => { };      // read it, so that the pipe never fills up
    process.BeginOutputReadLine();
    return process;
}
```
:::

:::solution tools/send.cs (changed)
```csharp
#:property PublishAot=false
using System.Diagnostics;
using System.Globalization;
using System.Text;

// Sends messages, several at a time if you like:  dotnet run tools/send.cs -- 10000 order.paid 64
int count = int.Parse(args[0], CultureInfo.InvariantCulture);
string type = args.Length > 1 ? args[1] : "order.paid";
int atOnce = args.Length > 2 ? int.Parse(args[2], CultureInfo.InvariantCulture) : 1;

using var http = new HttpClient();
http.DefaultRequestHeaders.Authorization = new("Bearer", "only-for-this-computer");
int accepted = 0, refused = 0, unanswered = 0;
long slowest = 0;
long start = Stopwatch.GetTimestamp();

await Parallel.ForEachAsync(Enumerable.Range(1, count), new ParallelOptions { MaxDegreeOfParallelism = atOnce }, async (number, stop) =>
{
    if (Volatile.Read(ref unanswered) > 0) return;
    long sent = Stopwatch.GetTimestamp();
    try
    {
        using var body = new StringContent($$"""{ "order": {{number}} }""", Encoding.UTF8, "application/json");
        using HttpResponseMessage response = await http.PostAsync($"http://127.0.0.1:5200/messages/{type}", body, stop);
        Interlocked.Increment(ref response.IsSuccessStatusCode ? ref accepted : ref refused);
    }
    catch (HttpRequestException)
    {
        Interlocked.Increment(ref unanswered);
    }
    InterlockedMax(ref slowest, Stopwatch.GetTimestamp() - sent);
});

double seconds = Stopwatch.GetElapsedTime(start).TotalSeconds;
Console.WriteLine($"{accepted} accepted, {refused} refused, {unanswered} without an answer");
Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"{accepted / seconds:0} per second, the slowest took {slowest * 1000.0 / Stopwatch.Frequency:0} ms"));

static void InterlockedMax(ref long target, long value)
{
    long seen;
    while (value > (seen = Volatile.Read(ref target)) && Interlocked.CompareExchange(ref target, value, seen) != seen) { }
}
```
:::

:::solution Sparkrelay.Tests/StoreWriterTests.cs
```csharp
using Microsoft.Extensions.Time.Testing;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public sealed class StoreWriterTests : IDisposable
{
    private readonly TempFolder _folder = new();
    private readonly FakeTimeProvider _clock = new(Samples.Start);
    private readonly Destination[] _billing = [Samples.Destination("billing")];
    private readonly MessageStore _store;
    private readonly StoreWriter _writer;

    public StoreWriterTests()
    {
        _store = new MessageStore(_folder["relay.db"], _clock);
        _writer = new StoreWriter(_store);
    }

    public void Dispose()
    {
        _writer.DisposeAsync().AsTask().Wait();
        _store.Dispose();
        _folder.Dispose();
    }

    private int Waiting => _store.Due("billing", _clock.GetUtcNow(), 10_000).Count;

    private Task<Accepted>? TryAccept(int number) => _writer.TryWrite(store => store.Accept(Samples.Message($"m{number}"), _billing));

    /// <summary>Holds the writer up until the result is set, so that the test decides what's in the next batch.</summary>
    private TaskCompletionSource Block()
    {
        var (entered, release) = (new TaskCompletionSource(), new TaskCompletionSource());
        _ = _writer.WriteAsync(_ => { entered.SetResult(); release.Task.Wait(); });
        entered.Task.Wait();
        return release;
    }

    [Fact]
    public async Task When_the_task_is_done_the_message_is_saved()
    {
        Assert.Equal(Accepted.New, await TryAccept(1)!);
        Assert.Equal(1, Waiting);
        Assert.Equal(Accepted.SeenBefore, await TryAccept(1)!);
    }

    [Fact]
    public async Task If_one_fails_everybody_in_the_batch_is_told_and_nothing_is_saved()
    {
        TaskCompletionSource release = Block();
        Task<Accepted> good = TryAccept(1)!;
        Task bad = _writer.WriteAsync(_ => throw new IOException("the disk is gone"));
        release.SetResult();

        await Assert.ThrowsAsync<IOException>(() => good);
        await Assert.ThrowsAsync<IOException>(() => bad);
        Assert.Equal(0, Waiting);

        Assert.Equal(Accepted.New, await TryAccept(1)!);      // and life goes on
    }

    [Fact]
    public async Task When_too_much_is_waiting_it_says_no_instead_of_growing()
    {
        TaskCompletionSource release = Block();
        List<Task<Accepted>?> tries = [.. Enumerable.Range(1, StoreWriter.Capacity + 5).Select(TryAccept)];
        release.SetResult();

        Assert.Equal(5, tries.Count(task => task is null));
        await Task.WhenAll(tries.OfType<Task<Accepted>>());
        Assert.Equal(StoreWriter.Capacity, Waiting);
    }
}
```
:::

:::solution Sparkrelay.Tests/LaneTests.cs, MessageStoreTests.cs and RelayTests.cs (changed)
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
    private readonly StoreWriter _writer;
    private readonly Destination _billing = Samples.Destination("billing");
    private readonly Lane _lane;

    public LaneTests()
    {
        _store = new MessageStore(_folder["relay.db"], _clock);
        _writer = new StoreWriter(_store);
        _lane = new Lane(_billing, _store, _writer, new Poster(new Clients(_receivers, _receivers), _clock), _clock, NullLogger.Instance);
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
> - Why were exactly ten messages sent twice at each stop?
> - Why does the lane end for certain, although it waits for others?
> - Why is one transaction with a hundred messages hardly slower than one with a single message?
> - When is "503, try again" better than waiting?
> - Why must a full database still be able to write?

## Checkpoint

You've seen the relay crash, and it kept its promise. Next: [F2.5: Weeks](/tracks/csharp-full-scale/f2-5-weeks), where the enemy is time.
