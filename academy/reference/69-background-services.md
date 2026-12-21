---
title: Background services and timers
group: .NET platform
summary: Running work on a schedule or in the background with BackgroundService, PeriodicTimer, channels as a work queue, worker service projects, and graceful shutdown.
---
## A background service

```csharp
public sealed class Heartbeat(ILogger<Heartbeat> log, TimeProvider clock) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromSeconds(30), clock);
        try
        {
            do
            {
                log.LogInformation("Still alive at {Time}", clock.GetLocalNow());
            }
            while (await timer.WaitForNextTickAsync(stoppingToken));
        }
        catch (OperationCanceledException) { /* shutting down */ }
    }
}

builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddHostedService<Heartbeat>();
```

Works in a web app or a **worker service** (`dotnet new worker`), a console app built for long-running jobs.

## Timers compared

| Timer | Use it for |
|---|---|
| `PeriodicTimer` | async loops: `while (await timer.WaitForNextTickAsync(ct))`; never overlaps |
| `Task.Delay(interval, ct)` | a one-off wait or a simple loop |
| `System.Threading.Timer` | a callback on a thread-pool thread; can overlap if work is slow |
| `System.Timers.Timer` | older event-based timer; avoid in new code |

For "every day at 02:00" or cron-like schedules, use a library (Quartz.NET, Hangfire, Coravel) or the OS scheduler (cron, systemd timers, Windows Task Scheduler) calling a console app.

## Using scoped services (like a DbContext) inside

A hosted service is a singleton, so create a scope for each run:

```csharp
public sealed class Cleanup(IServiceScopeFactory scopes) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromHours(1));
        while (await timer.WaitForNextTickAsync(ct))
        {
            await using var scope = scopes.CreateAsyncScope();
            var db = scope.ServiceProvider.GetRequiredService<GameDb>();
            await db.Items.Where(i => i.Value == 0).ExecuteDeleteAsync(ct);
        }
    }
}
```

## A work queue with channels

```csharp
using System.Threading.Channels;

public sealed class EmailQueue
{
    private readonly Channel<string> _ch = Channel.CreateBounded<string>(100);
    public ValueTask EnqueueAsync(string to, CancellationToken ct) => _ch.Writer.WriteAsync(to, ct);
    public IAsyncEnumerable<string> ReadAllAsync(CancellationToken ct) => _ch.Reader.ReadAllAsync(ct);
}

public sealed class EmailSender(EmailQueue queue, ILogger<EmailSender> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken ct)
    {
        await foreach (string to in queue.ReadAllAsync(ct))
        {
            try { /* send */ log.LogInformation("Sent to {To}", to); }
            catch (Exception ex) { log.LogError(ex, "Sending to {To} failed", to); }   // one bad item mustn't kill the loop
        }
    }
}
```

Register `EmailQueue` as a singleton; endpoints call `EnqueueAsync` and return straight away.

## Graceful shutdown

- Ctrl+C or a SIGTERM cancels `stoppingToken`. Pass it to every `await`.
- The host waits up to `HostOptions.ShutdownTimeout` (30 seconds by default) for `ExecuteAsync` to finish.
- An exception escaping `ExecuteAsync` stops the whole host by default (`BackgroundServiceExceptionBehavior.StopHost`). Catch and log inside the loop for work that should keep going.

> [!NOTE]
> A `BackgroundService` is a long-running task the host starts with the app and stops cleanly at shutdown. `Channel<T>` is a thread-safe queue that one part of the app writes to and another reads from.
