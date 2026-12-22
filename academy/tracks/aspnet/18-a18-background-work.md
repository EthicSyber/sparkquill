---
title: "A18: Background work"
group: "Part 5: Production"
summary: Hosted services, BackgroundService, PeriodicTimer, queues with Channel<T>, and graceful shutdown.
decks: [web-dev]
---
## What you'll learn

- Why slow work doesn't belong in a request
- Hosted services and `BackgroundService`
- A queue between endpoints and a worker, with `Channel<T>`
- Scoped services, such as a `DbContext`, in background work
- Retries with growing delays, and failures that shouldn't be retried
- Scheduled work with `PeriodicTimer`
- Stopping cleanly, and starting again without losing anything
- Testing background work with a fake clock

Sending an email can take a second, or thirty, or fail because the mail server is having a bad day. If the "sign up" endpoint sends the welcome email itself, every sign-up waits for the mail server, and a mail outage breaks sign-ups. The fix is to **accept** the work quickly, record it, and do it **in the background**: the endpoint answers "202 Accepted, here's where to check", and a worker sends the email when it can, retrying when it fails.

This module builds that **email queue**.

## The design

```text
POST /emails ──► database row (Queued) ──► queue (ids) ──► EmailWorker ──► mail server
                        ▲                                     │ fails?
                        └──── RetryScheduler (timer) ◄────────┘ Waiting, try again later
GET /emails/{id} ◄── database row: Queued, Sending, Waiting, Sent or Failed
```

- The **database is the record** of every email and where it's up to.
- The **queue only holds ids** that are ready to send now. It lives in memory, so it's lost when the app stops; the database isn't, so on start the app puts back what wasn't finished.
- The **worker** sends one email at a time.
- The **scheduler** wakes every second and queues emails whose retry time has come.

```bash
dotnet new web -n MailQueue
cd MailQueue
dotnet add package Microsoft.EntityFrameworkCore.Sqlite --version 10.0.16
```

## The data

`Data/MailDb.cs`:

```csharp
// MailQueue/Data/MailDb.cs (generated)
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

namespace MailQueue.Data;

public enum EmailStatus { Queued, Sending, Waiting, Sent, Failed }

// The database is the record of every email; the in-memory queue only says
// "this one is ready". Anything still Queued after a restart is found again here.
public sealed class Email
{
    public int Id { get; set; }
    public required string To { get; set; }
    public required string Subject { get; set; }
    public required string Body { get; set; }
    public EmailStatus Status { get; set; }
    public int Attempts { get; set; }
    public DateTime CreatedAt { get; set; }          // UTC
    public DateTime? NextAttemptAt { get; set; }     // UTC, while Waiting
    public DateTime? SentAt { get; set; }
    public string? LastError { get; set; }
}

public sealed class MailDb(DbContextOptions<MailDb> options) : DbContext(options)
{
    public DbSet<Email> Emails => Set<Email>();

    // SQLite keeps no time zone, so a DateTime comes back as "Unspecified" and
    // is written to JSON without its Z. Every DateTime here is UTC: say so.
    protected override void ConfigureConventions(ModelConfigurationBuilder b) =>
        b.Properties<DateTime>().HaveConversion<UtcConverter>();

    sealed class UtcConverter() : ValueConverter<DateTime, DateTime>(v => v, v => DateTime.SpecifyKind(v, DateTimeKind.Utc));

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Email>().Property(e => e.Status).HasConversion<string>().HasMaxLength(10);
        b.Entity<Email>().HasIndex(e => new { e.Status, e.NextAttemptAt });
    }
}
```

> [!PITFALL]
> SQLite has no date-time type with a time zone. EF Core stores `DateTime` as text and reads it back with `Kind` set to `Unspecified`, so the API wrote `"sentAt":"2026-12-22T11:19:18.785278"`, without the `Z` that says "UTC". A client in another time zone reads that as local time. The converter in `ConfigureConventions` marks every `DateTime` read from this database as UTC, and the JSON gets its `Z`.

The settings, `Mail/MailOptions.cs`, validated at start-up as in A4:

```csharp
// MailQueue/Mail/MailOptions.cs (generated)
using System.ComponentModel.DataAnnotations;

namespace MailQueue.Mail;

public sealed class MailOptions
{
    [Required] public string Outbox { get; set; } = "outbox";
    [Range(1, 10_000)] public int QueueCapacity { get; set; } = 100;
    [Range(1, 10)] public int MaxAttempts { get; set; } = 4;
    public TimeSpan RetryDelay { get; set; } = TimeSpan.FromSeconds(2);      // doubles each attempt
    public TimeSpan SweepInterval { get; set; } = TimeSpan.FromSeconds(1);   // how often waiting emails are checked
    public TimeSpan SendDelay { get; set; } = TimeSpan.Zero;                 // pretend the mail server is slow
    [Range(0.0, 1.0)] public double FailureRate { get; set; }                // pretend it's unreliable
}
```

and in `appsettings.json`:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning",
      "Microsoft.EntityFrameworkCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "ConnectionStrings": {
    "Mail": "Data Source=mail.db"
  },
  "Mail": {
    "Outbox": "outbox",
    "QueueCapacity": 100,
    "MaxAttempts": 4,
    "RetryDelay": "00:00:02",
    "SweepInterval": "00:00:01"
  }
}
```

## Hosted services

A **hosted service** is a class the app starts when it starts and stops when it stops. `IHostedService` has two methods, `StartAsync` and `StopAsync`. `BackgroundService` implements them for the common case, a loop that runs for the life of the app: you write `ExecuteAsync(CancellationToken stoppingToken)`, and `stoppingToken` is cancelled when the app begins to stop.

Register them in `Program.cs`:

```csharp
builder.Services.AddHostedService<EmailWorker>();
```

Hosted services are **singletons**, and they start before the app accepts its first request, in the order they were registered.

> [!WARNING]
> An exception that escapes `ExecuteAsync` stops the whole app (the default since .NET 6). A background loop must catch failures from each piece of work, log them, and carry on, as the worker below does.

## The queue

`Channel<T>` (in `System.Threading.Channels`) is a thread-safe queue built for exactly this: one side writes, the other side waits for items with `await`. `Mail/EmailQueue.cs`:

```csharp
// MailQueue/Mail/EmailQueue.cs (generated)
using System.Threading.Channels;
using Microsoft.Extensions.Options;

namespace MailQueue.Mail;

// Ids of emails ready to send. Bounded, so a flood of requests can't use up
// the server's memory: when it's full, TryEnqueue says no.
public sealed class EmailQueue(IOptions<MailOptions> options)
{
    readonly Channel<int> _channel = Channel.CreateBounded<int>(new BoundedChannelOptions(options.Value.QueueCapacity)
    {
        SingleReader = true,                      // one EmailWorker
        FullMode = BoundedChannelFullMode.Wait,   // TryWrite fails, WriteAsync waits
    });

    public int Count => _channel.Reader.Count;

    public bool TryEnqueue(int id) => _channel.Writer.TryWrite(id);

    public ValueTask EnqueueAsync(int id, CancellationToken ct) => _channel.Writer.WriteAsync(id, ct);

    public IAsyncEnumerable<int> ReadAllAsync(CancellationToken ct) => _channel.Reader.ReadAllAsync(ct);
}
```

A **bounded** channel has a capacity. An unbounded one would accept emails faster than they can be sent until the server runs out of memory; a bounded one makes the endpoint say "not now" instead. That's **backpressure**: the slow part of the system pushes back on the fast part, rather than silently falling behind.

## Sending

The sender is behind an interface, so the worker doesn't care whether it writes files, talks SMTP or calls an email service's API. `Mail/EmailSenders.cs`:

```csharp
// MailQueue/Mail/EmailSenders.cs (generated)
using Microsoft.Extensions.Options;

namespace MailQueue.Mail;

public sealed record OutgoingEmail(int Id, string To, string Subject, string Body);

public interface IEmailSender
{
    Task SendAsync(OutgoingEmail email, CancellationToken ct);
}

// The mail server said no for good: retrying won't help.
public sealed class EmailRejectedException(string message) : Exception(message);

// Writes each email as a file in the outbox folder, which is how many mail
// libraries "send" in development. Swap in an SMTP sender for production.
public sealed class FileEmailSender(IOptions<MailOptions> options, TimeProvider time) : IEmailSender
{
    public async Task SendAsync(OutgoingEmail email, CancellationToken ct)
    {
        if (email.To.EndsWith(".invalid", StringComparison.OrdinalIgnoreCase))   // a domain that can never exist (RFC 2606)
            throw new EmailRejectedException($"No such domain: {email.To[(email.To.IndexOf('@') + 1)..]}");

        if (options.Value.SendDelay > TimeSpan.Zero)
            await Task.Delay(options.Value.SendDelay, time, ct);

        Directory.CreateDirectory(options.Value.Outbox);
        string text = $"""
            To: {email.To}
            Subject: {email.Subject}
            Date: {time.GetUtcNow():R}

            {email.Body}

            """;
        string path = Path.Combine(options.Value.Outbox, $"{email.Id:D6}.eml");
        await File.WriteAllTextAsync(path + ".tmp", text, ct);   // UTF-8 without a byte order mark
        File.Move(path + ".tmp", path, overwrite: true);   // never leave half a file
    }
}

// Wraps another sender and fails some sends, to see the retries work.
// Turned on by Mail:FailureRate; never in production.
public sealed class UnreliableEmailSender(IEmailSender inner, double failureRate) : IEmailSender
{
    readonly Random _random = new(2026);   // the same failures every run
    readonly Lock _lock = new();

    public Task SendAsync(OutgoingEmail email, CancellationToken ct)
    {
        bool fail;
        lock (_lock) fail = _random.NextDouble() < failureRate;
        return fail ? Task.FromException(new IOException("Connection reset by the mail server (simulated).")) : inner.SendAsync(email, ct);
    }
}
```

`EmailRejectedException` separates two kinds of failure, and a retry policy depends on knowing which is which:

| Failure | Example | Retry? |
|---|---|---|
| **Transient** | connection reset, timeout, "try again later" | yes, after a pause |
| **Permanent** | no such domain, no such mailbox, message refused | no: it will fail the same way every time |

## The worker

`Mail/EmailWorker.cs`:

```csharp
// MailQueue/Mail/EmailWorker.cs (generated)
using MailQueue.Data;
using Microsoft.Extensions.Options;

namespace MailQueue.Mail;

// Sends queued emails one at a time, for as long as the app runs.
public sealed class EmailWorker(
    EmailQueue queue, IServiceScopeFactory scopes, IEmailSender sender,
    TimeProvider time, IOptions<MailOptions> options, ILogger<EmailWorker> log) : BackgroundService
{
    static readonly TimeSpan SendTimeout = TimeSpan.FromSeconds(30);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        // Ends with OperationCanceledException when the app stops while waiting; BackgroundService expects that.
        await foreach (int id in queue.ReadAllAsync(stoppingToken))
        {
            // ReadAllAsync only checks the token while it waits. With emails ready it keeps
            // handing them out, so check here: stop taking new ones once the app is stopping.
            if (stoppingToken.IsCancellationRequested)
            {
                log.LogInformation("Stopping; {Count} queued emails will be sent after the next start", queue.Count + 1);
                break;
            }
            try
            {
                // Not stoppingToken: an email being sent when the app stops is finished, not abandoned.
                await SendOneAsync(id);
            }
            catch (Exception ex)
            {
                // One bad email must not stop the worker, or every email after it waits forever.
                log.LogError(ex, "Email {Id}: unexpected failure", id);
            }
        }
    }

    async Task SendOneAsync(int id)
    {
        // The worker is a singleton; a DbContext is scoped. One scope per email.
        using IServiceScope scope = scopes.CreateScope();
        MailDb db = scope.ServiceProvider.GetRequiredService<MailDb>();

        Email? email = await db.Emails.FindAsync(id);
        DateTime now = time.GetUtcNow().UtcDateTime;
        bool ready = email is { Status: EmailStatus.Queued }
                  || email is { Status: EmailStatus.Waiting } && email.NextAttemptAt <= now;
        if (!ready) return;   // already sent, or queued twice: ignoring it is safe

        email!.Status = EmailStatus.Sending;
        email.Attempts++;
        await db.SaveChangesAsync();

        try
        {
            using var timeout = new CancellationTokenSource(SendTimeout, time);
            await sender.SendAsync(new OutgoingEmail(email.Id, email.To, email.Subject, email.Body), timeout.Token);
            email.Status = EmailStatus.Sent;
            email.SentAt = time.GetUtcNow().UtcDateTime;
            email.NextAttemptAt = null;
            email.LastError = null;
            log.LogInformation("Email {Id} sent to {To} (attempt {Attempt})", email.Id, email.To, email.Attempts);
        }
        catch (EmailRejectedException ex)
        {
            Fail(email, ex.Message);
        }
        catch (Exception ex) when (email.Attempts < options.Value.MaxAttempts)
        {
            TimeSpan wait = options.Value.RetryDelay * Math.Pow(2, email.Attempts - 1);   // 2 s, 4 s, 8 s ...
            email.Status = EmailStatus.Waiting;
            email.NextAttemptAt = time.GetUtcNow().UtcDateTime + wait;
            email.LastError = ex.Message;
            log.LogWarning("Email {Id} attempt {Attempt} failed: {Error}; trying again in {Wait}s",
                email.Id, email.Attempts, ex.Message, wait.TotalSeconds);
        }
        catch (Exception ex)
        {
            Fail(email, $"Gave up after {email.Attempts} attempts: {ex.Message}");
        }
        await db.SaveChangesAsync();
    }

    void Fail(Email email, string reason)
    {
        email.Status = EmailStatus.Failed;
        email.NextAttemptAt = null;
        email.LastError = reason;
        log.LogWarning("Email {Id} failed: {Reason}", email.Id, reason);
    }
}
```

**Scopes.** The worker is a singleton, and `MailDb` is scoped (one per request, in a web app). A singleton that takes a scoped service in its constructor would keep that one `DbContext` forever, shared by every email, growing its change tracker without end. ASP.NET Core catches this in Development. With `MailDb captured` added to the worker's constructor:

```text
Unhandled exception. System.AggregateException: Some services are not able to be constructed (Error while validating the service descriptor 'ServiceType: Microsoft.Extensions.Hosting.IHostedService Lifetime: Singleton ImplementationType: MailQueue.Mail.EmailWorker': Cannot consume scoped service 'MailQueue.Data.MailDb' from singleton 'Microsoft.Extensions.Hosting.IHostedService'.)
```

Instead the worker takes `IServiceScopeFactory` and creates a scope for each email: a fresh `DbContext`, disposed when the email is done.

**Retries.** A transient failure sets the email to `Waiting` with `NextAttemptAt` 2, 4, then 8 seconds later: each wait twice the last (**exponential backoff**), so a struggling mail server isn't hammered. After the fourth attempt it gives up. Production systems often add **jitter** (a small random amount to each wait) so that thousands of emails that failed together don't all retry in the same second.

**Duplicates are harmless.** The same id may be queued twice (by the endpoint and by recovery, or by the scheduler twice). The worker checks the status before sending, so a second copy of an id that's already `Sent` or `Sending` does nothing.

**Stopping.** When the app stops, the email being sent is finished (the sender gets its own 30-second timeout, not `stoppingToken`), and the rest stay `Queued` in the database for the next start.

> [!PITFALL]
> `ReadAllAsync(stoppingToken)` only looks at the token **while it's waiting** for an item. The first version of the worker had no `IsCancellationRequested` check: with 20 emails queued at half a second each, stopping the app took 8.2 seconds, because the loop kept taking emails until the queue was empty. With a long queue, it would have run past the host's shutdown timeout and been abandoned mid-send. With the check, it stops after the email in hand: 0.5 seconds.

## Scheduled work

`PeriodicTimer` is a timer you `await`: `WaitForNextTickAsync` completes once per interval and returns `false` once the timer is disposed or the token is cancelled. It never runs two ticks at once, which a callback timer can. `Mail/RetryScheduler.cs`:

```csharp
// MailQueue/Mail/RetryScheduler.cs (generated)
using MailQueue.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;

namespace MailQueue.Mail;

// On start, queues whatever the last run left unsent. Then, on a timer,
// queues each waiting email whose retry time has come.
public sealed class RetryScheduler(
    EmailQueue queue, IServiceScopeFactory scopes, TimeProvider time,
    IOptions<MailOptions> options, ILogger<RetryScheduler> log) : BackgroundService
{
    // StartAsync runs before the app takes its first request, so nothing can be in
    // the middle of being sent while the last run's leftovers are put back in the queue.
    public override async Task StartAsync(CancellationToken cancellationToken)
    {
        await RecoverAsync(cancellationToken);
        await base.StartAsync(cancellationToken);   // then ExecuteAsync runs in the background
    }

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(options.Value.SweepInterval, time);
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            try
            {
                await QueueDueRetriesAsync(stoppingToken);
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                log.LogError(ex, "Checking for retries failed; trying again next tick");
            }
        }
    }

    async Task RecoverAsync(CancellationToken ct)
    {
        using IServiceScope scope = scopes.CreateScope();
        MailDb db = scope.ServiceProvider.GetRequiredService<MailDb>();

        // Sending means the app stopped mid-send. The email may or may not have
        // gone; sending it again is the safe choice (at least once, not at most once).
        await db.Emails.Where(e => e.Status == EmailStatus.Sending)
                       .ExecuteUpdateAsync(s => s.SetProperty(e => e.Status, EmailStatus.Queued), ct);

        List<int> ids = await db.Emails.Where(e => e.Status == EmailStatus.Queued)
                                       .OrderBy(e => e.Id).Select(e => e.Id).ToListAsync(ct);
        foreach (int id in ids)
            await queue.EnqueueAsync(id, ct);   // waits if the queue is full
        if (ids.Count > 0)
            log.LogInformation("Recovered {Count} unsent emails from the last run", ids.Count);
    }

    async Task QueueDueRetriesAsync(CancellationToken ct)
    {
        using IServiceScope scope = scopes.CreateScope();
        MailDb db = scope.ServiceProvider.GetRequiredService<MailDb>();
        DateTime now = time.GetUtcNow().UtcDateTime;

        List<int> due = await db.Emails
            .Where(e => e.Status == EmailStatus.Waiting && e.NextAttemptAt <= now)
            .OrderBy(e => e.NextAttemptAt).Select(e => e.Id).ToListAsync(ct);
        foreach (int id in due)
            await queue.EnqueueAsync(id, ct);
    }
}
```

**Recovery** happens in `StartAsync`, before `base.StartAsync` starts the timer loop. Hosted services' `StartAsync` methods all finish before the app takes requests, so nothing is being sent while the last run's `Sending` rows are put back to `Queued`.

> [!PITFALL]
> The first version recovered at the top of `ExecuteAsync`, which runs in the background, after the app is already taking requests. A test with two workers (practice 3) sent one email twice: the first request's email was already `Sending` when recovery, starting a moment later, reset it to `Queued` and queued it again. Work that must finish before the app is open goes in `StartAsync`.

`Sending` rows are sent again because the app can't know whether they went out before it stopped. Sending twice is better than never sending, so this queue delivers **at least once**. If a duplicate would do harm (charging a card), the receiving side needs to recognise repeats, for example by an id carried in the message.

## The endpoints and the app

`Mail/EmailEndpoints.cs`:

```csharp
// MailQueue/Mail/EmailEndpoints.cs (generated)
using System.ComponentModel.DataAnnotations;
using MailQueue.Data;

namespace MailQueue.Mail;

public sealed record EmailRequest(
    [property: Required, EmailAddress, StringLength(254)] string To,
    [property: Required, StringLength(200)] string Subject,
    [property: Required, StringLength(20_000)] string Body);

public sealed record EmailState(int Id, string To, string Status, int Attempts, DateTime? NextAttemptAt, DateTime? SentAt, string? LastError)
{
    public static EmailState From(Email e) =>
        new(e.Id, e.To, e.Status.ToString(), e.Attempts, e.NextAttemptAt, e.SentAt, e.LastError);
}

public static class EmailEndpoints
{
    public static void MapEmails(this IEndpointRouteBuilder app)
    {
        var emails = app.MapGroup("/emails");

        // Accepts the email and returns at once; the worker sends it later.
        emails.MapPost("", async (EmailRequest request, MailDb db, EmailQueue queue, TimeProvider time, HttpResponse response) =>
        {
            var email = new Email
            {
                To = request.To.Trim(), Subject = request.Subject, Body = request.Body,
                Status = EmailStatus.Queued, CreatedAt = time.GetUtcNow().UtcDateTime,
            };
            db.Emails.Add(email);
            await db.SaveChangesAsync();

            if (!queue.TryEnqueue(email.Id))
            {
                // Full: say so now, rather than accept work we can't keep up with.
                db.Emails.Remove(email);
                await db.SaveChangesAsync();
                response.Headers.RetryAfter = "10";
                return Results.Problem(statusCode: 503, title: "Too many emails waiting. Try again shortly.");
            }
            return Results.Accepted($"/emails/{email.Id}", EmailState.From(email));
        });

        emails.MapGet("{id:int}", async (int id, MailDb db) =>
            await db.Emails.FindAsync(id) is { } email
                ? Results.Ok(EmailState.From(email))
                : Results.Problem(statusCode: 404, title: "No such email."));
    }
}
```

`Program.cs`:

```csharp
// MailQueue/Program.cs (generated)
using MailQueue.Data;
using MailQueue.Mail;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddValidation();
builder.Services.AddDbContext<MailDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Mail")));
builder.Services.AddOptions<MailOptions>().BindConfiguration("Mail").ValidateDataAnnotations().ValidateOnStart();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<EmailQueue>();
builder.Services.AddSingleton<IEmailSender>(sp =>
{
    var options = sp.GetRequiredService<IOptions<MailOptions>>().Value;
    IEmailSender sender = ActivatorUtilities.CreateInstance<FileEmailSender>(sp);
    return options.FailureRate > 0 ? new UnreliableEmailSender(sender, options.FailureRate) : sender;
});
builder.Services.AddHostedService<EmailWorker>();
builder.Services.AddHostedService<RetryScheduler>();

// How long stopping may take before the host gives up on the background services.
builder.Services.Configure<HostOptions>(o => o.ShutdownTimeout = TimeSpan.FromSeconds(30));

var app = builder.Build();

using (var scope = app.Services.CreateScope())
    scope.ServiceProvider.GetRequiredService<MailDb>().Database.EnsureCreated();

app.UseExceptionHandler();
app.MapEmails();

app.Run();

public partial class Program;   // so the tests can start the app
```

`HostOptions.ShutdownTimeout` is how long the host waits for hosted services to stop (30 seconds is the default; it's set here so it's visible). Containers and process managers have their own limit before they kill the process (Docker waits 10 seconds by default after `SIGTERM`); keep the app's within it.

## Trying it

With `dotnet run`:

```text
$ curl -s -i $U/emails -H 'Content-Type: application/json' -d '{"to":"ana@example.com","subject":"Welcome","body":"Thanks for signing up."}' | grep -v -i -e '^date' -e '^server' -e '^transfer'
HTTP/1.1 202 Accepted
Content-Type: application/json; charset=utf-8
Location: /emails/1

{"id":1,"to":"ana@example.com","status":"Queued","attempts":0,"nextAttemptAt":null,"sentAt":null,"lastError":null}

$ curl -s $U/emails/1
{"id":1,"to":"ana@example.com","status":"Sent","attempts":1,"nextAttemptAt":null,"sentAt":"2026-12-22T…Z","lastError":null}
$ cat outbox/000001.eml | sed 's/^Date: .*/Date: …/'
To: ana@example.com
Subject: Welcome
Date: …

Thanks for signing up.

$ curl -s $U/emails -H 'Content-Type: application/json' -d '{"to":"not an address","subject":"","body":"x"}'
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"To":["The To field is not a valid e-mail address."],"Subject":["The Subject field is required."]},"traceId":"00-…"}
$ curl -s $U/emails -H 'Content-Type: application/json' -d '{"to":"ben@shop.invalid","subject":"Receipt","body":"Order 1042"}' > /dev/null; sleep 1; curl -s $U/emails/2
{"id":2,"to":"ben@shop.invalid","status":"Failed","attempts":1,"nextAttemptAt":null,"sentAt":null,"lastError":"No such domain: shop.invalid"}
```

The POST answered with `Queued` at once; a moment later the email was `Sent`. The `.invalid` address failed on the first attempt and was never retried.

The demonstrations below start the app with settings from environment variables (`Mail__FailureRate=0.5` sets `Mail:FailureRate`): an unreliable mail server, a queue of 3 with a slow server, and stopping the app with 20 emails waiting.

```text
## An unreliable mail server (Mail__FailureRate=0.5)
Email 1 attempt 1 failed: Connection reset by the mail server (simulated).; trying again in 2s
Email 2 attempt 1 failed: Connection reset by the mail server (simulated).; trying again in 2s
Email 3 sent to user3@example.com (attempt 1)
Email 4 sent to user4@example.com (attempt 1)
Email 5 sent to user5@example.com (attempt 1)
Email 6 attempt 1 failed: Connection reset by the mail server (simulated).; trying again in 2s
Email 1 sent to user1@example.com (attempt 2)
Email 2 sent to user2@example.com (attempt 2)
Email 6 sent to user6@example.com (attempt 2)
$ sqlite3 mail.db "SELECT Id, Status, Attempts, LastError FROM Emails"
1|Sent|2|
2|Sent|2|
3|Sent|1|
4|Sent|1|
5|Sent|1|
6|Sent|2|

## A full queue (Mail__QueueCapacity=3, Mail__SendDelay=00:00:01)
status codes for 6 quick posts: 202 202 202 202 503 503
$ curl -s -i $U/emails ... (a seventh)
HTTP/1.1 503 Service Unavailable
Retry-After: 10

{"type":"https://tools.ietf.org/html/rfc9110#section-15.6.4","title":"Too many emails waiting. Try again shortly.","status":503,"traceId":"00-…"}


## Stopping with emails still queued (Mail__SendDelay=00:00:00.5)
stopped in 0.5 s
after stopping: Queued|15 Sent|5
files in outbox: 5
log at stop: Stopping; 15 queued emails will be sent after the next start
after restarting:
Recovered 15 unsent emails from the last run
after 10 s: Sent|20
files in outbox: 20
```

- Half the first attempts failed; every email went out on its second.
- The queue holds three ids, and the worker had already taken one, so the fourth post was accepted and the fifth refused with `503` and `Retry-After: 10`. The refused email isn't kept: the client still has it, and will try again.
- Stopping took half a second, leaving 15 emails queued. The next start found them and sent them all.

## Testing

Background work happens on its own time, so the tests ask for an email's status until it's what they expect (with a five-second limit), and use `FakeTimeProvider` to move the clock instead of waiting for retries. `MailQueue.Tests/TestApp.cs` gives each test its own database file, a fake clock and a sender that does what the test says:

```csharp
// MailQueue.Tests/TestApp.cs (generated)
using MailQueue.Data;
using MailQueue.Mail;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;

namespace MailQueue.Tests;

// A sender that does what each test tells it to, and remembers what it was asked.
public sealed class FakeSender : IEmailSender
{
    public List<OutgoingEmail> Sent { get; } = [];
    public Func<OutgoingEmail, int, Task> Behaviour { get; set; } = (_, _) => Task.CompletedTask;
    readonly Dictionary<int, int> _attempts = [];

    public async Task SendAsync(OutgoingEmail email, CancellationToken ct)
    {
        int attempt;
        lock (_attempts) attempt = _attempts[email.Id] = _attempts.GetValueOrDefault(email.Id) + 1;
        await Behaviour(email, attempt);
        lock (Sent) Sent.Add(email);
    }
}

// The app with its own database file, a fake clock and a fake sender.
public sealed class TestApp(int queueCapacity = 100) : WebApplicationFactory<Program>
{
    public string DatabasePath { get; } = Path.Combine(Path.GetTempPath(), $"mail-test-{Guid.NewGuid():N}.db");
    public FakeTimeProvider Time { get; } = new(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero));
    public FakeSender Sender { get; } = new();

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseSetting("ConnectionStrings:Mail", $"Data Source={DatabasePath};Pooling=false");
        builder.UseSetting("Mail:QueueCapacity", queueCapacity.ToString());
        builder.ConfigureTestServices(s =>
        {
            s.AddSingleton<TimeProvider>(Time);
            s.AddSingleton<IEmailSender>(Sender);
        });
    }

    // For tests that need rows in the database before the app starts.
    public MailDb OpenDatabase() =>
        new(new DbContextOptionsBuilder<MailDb>().UseSqlite($"Data Source={DatabasePath};Pooling=false").Options);

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        File.Delete(DatabasePath);
    }
}
```

```csharp
// MailQueue.Tests/MailQueueTests.cs (generated)
using System.Net;
using System.Net.Http.Json;
using MailQueue.Data;
using MailQueue.Mail;

namespace MailQueue.Tests;

public class MailQueueTests
{
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    static Task<HttpResponseMessage> PostAsync(HttpClient client, string to = "ana@example.com") =>
        client.PostAsJsonAsync("/emails", new { to, subject = "Welcome", body = "Thanks for signing up." }, Ct);

    // Background work happens on its own time: ask until it's done, or give up after 5 seconds.
    static async Task<EmailState> WaitForAsync(HttpClient client, int id, Func<EmailState, bool> done)
    {
        using var timeout = CancellationTokenSource.CreateLinkedTokenSource(Ct);
        timeout.CancelAfter(TimeSpan.FromSeconds(5));
        while (true)
        {
            EmailState state = (await client.GetFromJsonAsync<EmailState>($"/emails/{id}", timeout.Token))!;
            if (done(state)) return state;
            await Task.Delay(20, timeout.Token);
        }
    }

    [Fact]
    public async Task An_email_is_accepted_at_once_and_sent_in_the_background()
    {
        await using var app = new TestApp();
        var client = app.CreateClient();

        var response = await PostAsync(client);

        Assert.Equal(HttpStatusCode.Accepted, response.StatusCode);
        Assert.Equal("/emails/1", response.Headers.Location!.ToString());
        EmailState state = await WaitForAsync(client, 1, s => s.Status == "Sent");
        Assert.Equal(1, state.Attempts);
        Assert.Equal(new OutgoingEmail(1, "ana@example.com", "Welcome", "Thanks for signing up."), Assert.Single(app.Sender.Sent));
        Assert.Equal(DateTimeKind.Utc, state.SentAt!.Value.Kind);
    }

    [Fact]
    public async Task A_bad_request_is_refused_and_nothing_is_queued()
    {
        await using var app = new TestApp();
        var client = app.CreateClient();

        var response = await client.PostAsJsonAsync("/emails", new { to = "not an address", subject = "", body = "x" }, Ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/emails/1", Ct)).StatusCode);
    }

    [Fact]
    public async Task A_failed_send_is_retried_after_2_then_4_seconds()
    {
        await using var app = new TestApp();
        app.Sender.Behaviour = (_, attempt) =>
            attempt < 3 ? Task.FromException(new IOException("Connection reset")) : Task.CompletedTask;
        var client = app.CreateClient();
        await PostAsync(client);

        var first = await WaitForAsync(client, 1, s => s.Attempts == 1 && s.Status == "Waiting");
        Assert.Equal(app.Time.GetUtcNow().UtcDateTime.AddSeconds(2), first.NextAttemptAt);
        Assert.Equal("Connection reset", first.LastError);

        app.Time.Advance(TimeSpan.FromSeconds(2));
        var second = await WaitForAsync(client, 1, s => s.Attempts == 2 && s.Status == "Waiting");
        Assert.Equal(app.Time.GetUtcNow().UtcDateTime.AddSeconds(4), second.NextAttemptAt);

        app.Time.Advance(TimeSpan.FromSeconds(3));   // not yet
        await Task.Delay(200, Ct);
        Assert.Equal(2, (await WaitForAsync(client, 1, _ => true)).Attempts);

        app.Time.Advance(TimeSpan.FromSeconds(1));
        var sent = await WaitForAsync(client, 1, s => s.Status == "Sent");
        Assert.Equal(3, sent.Attempts);
        Assert.Null(sent.LastError);
    }

    [Fact]
    public async Task After_four_failures_it_gives_up()
    {
        await using var app = new TestApp();
        app.Sender.Behaviour = (_, _) => Task.FromException(new TimeoutException("No answer"));
        var client = app.CreateClient();
        await PostAsync(client);

        for (int attempt = 1; attempt <= 3; attempt++)
        {
            await WaitForAsync(client, 1, s => s.Attempts == attempt && s.Status == "Waiting");
            app.Time.Advance(TimeSpan.FromSeconds(8));
        }

        var failed = await WaitForAsync(client, 1, s => s.Status == "Failed");
        Assert.Equal(4, failed.Attempts);
        Assert.Equal("Gave up after 4 attempts: No answer", failed.LastError);
    }

    [Fact]
    public async Task A_rejected_address_is_never_retried()
    {
        await using var app = new TestApp();
        app.Sender.Behaviour = (_, _) => Task.FromException(new EmailRejectedException("No such mailbox"));
        var client = app.CreateClient();
        await PostAsync(client);

        var failed = await WaitForAsync(client, 1, s => s.Status == "Failed");
        app.Time.Advance(TimeSpan.FromMinutes(5));
        await Task.Delay(200, Ct);

        Assert.Equal(1, (await WaitForAsync(client, 1, _ => true)).Attempts);
        Assert.Equal("No such mailbox", failed.LastError);
    }

    [Fact]
    public async Task A_full_queue_says_try_later()
    {
        await using var app = new TestApp(queueCapacity: 2);
        var release = new TaskCompletionSource();
        app.Sender.Behaviour = (_, _) => release.Task;   // the mail server hangs
        var client = app.CreateClient();

        await PostAsync(client);                                          // taken by the worker
        await WaitForAsync(client, 1, s => s.Status == "Sending");
        Assert.Equal(HttpStatusCode.Accepted, (await PostAsync(client)).StatusCode);   // queued
        Assert.Equal(HttpStatusCode.Accepted, (await PostAsync(client)).StatusCode);   // queued
        var full = await PostAsync(client);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, full.StatusCode);
        Assert.Equal(TimeSpan.FromSeconds(10), full.Headers.RetryAfter!.Delta);

        release.SetResult();
        await WaitForAsync(client, 3, s => s.Status == "Sent");
        Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync("/emails/4", Ct)).StatusCode);   // the refused one wasn't kept
    }

    [Fact]
    public async Task Emails_left_by_the_last_run_are_sent_on_start()
    {
        await using var app = new TestApp();
        await using (MailDb db = app.OpenDatabase())
        {
            await db.Database.EnsureCreatedAsync(Ct);
            db.Emails.AddRange(
                new Email { To = "a@example.com", Subject = "queued", Body = "x", Status = EmailStatus.Queued },
                new Email { To = "b@example.com", Subject = "mid-send", Body = "x", Status = EmailStatus.Sending, Attempts = 1 },
                new Email { To = "c@example.com", Subject = "done", Body = "x", Status = EmailStatus.Sent, Attempts = 1 });
            await db.SaveChangesAsync(Ct);
        }

        var client = app.CreateClient();

        await WaitForAsync(client, 1, s => s.Status == "Sent");
        var midSend = await WaitForAsync(client, 2, s => s.Status == "Sent");
        Assert.Equal(2, midSend.Attempts);   // sent again: it may have gone the first time too
        Assert.Equal(["queued", "mid-send"], app.Sender.Sent.Select(e => e.Subject).Order().Reverse());
    }
}
```

`PeriodicTimer` takes the `TimeProvider`, so `app.Time.Advance(...)` makes it tick at once. The retry test moves the clock 3 seconds when 4 are needed and checks nothing happened, then 1 more and checks it did.

```text
$ dotnet test
Running tests from /Users/you/code/MailQueue.Tests/bin/Debug/net10.0/MailQueue.Tests.dll (net10.0|x64)

/Users/you/code/MailQueue.Tests/bin/Debug/net10.0/MailQueue.Tests.dll (net10.0|x64) passed (3s 450ms)

Test run summary: Passed!
  total: 7
  failed: 0
  succeeded: 7
  skipped: 0
  duration: 3s 683ms
```

## Practice

**1. Clean up.** Sent emails pile up. Once an hour (and once at start), delete sent emails older than 30 days; keep failed ones for someone to look at.

:::hint
Another `BackgroundService` with a `PeriodicTimer`. A `do { ... } while (await timer.WaitForNextTickAsync(...))` loop runs once straight away, then on each tick.
:::

:::hint
`ExecuteDeleteAsync` deletes in one SQL statement, without loading the rows.
:::

:::solution
Two settings in `MailOptions`, `KeepSentFor` (30 days) and `CleanupInterval` (1 hour), and `Mail/CleanupService.cs`:

```csharp
// MailQueue/Mail/CleanupService.cs (generated)
using MailQueue.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;

namespace MailQueue.Mail;

// Practice 1: once an hour, delete sent emails older than 30 days.
public sealed class CleanupService(
    IServiceScopeFactory scopes, TimeProvider time, IOptions<MailOptions> options,
    ILogger<CleanupService> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(options.Value.CleanupInterval, time);
        do
        {
            try
            {
                using IServiceScope scope = scopes.CreateScope();
                MailDb db = scope.ServiceProvider.GetRequiredService<MailDb>();
                DateTime cutoff = time.GetUtcNow().UtcDateTime - options.Value.KeepSentFor;
                int deleted = await db.Emails
                    .Where(e => e.Status == EmailStatus.Sent && e.SentAt < cutoff)
                    .ExecuteDeleteAsync(stoppingToken);
                if (deleted > 0)
                    log.LogInformation("Deleted {Count} emails sent before {Cutoff:u}", deleted, cutoff);
            }
            catch (Exception ex) when (ex is not OperationCanceledException)
            {
                log.LogError(ex, "Cleanup failed; trying again next time");
            }
        }
        while (await timer.WaitForNextTickAsync(stoppingToken));   // first run at start, then every interval
    }
}
```

Registered with `builder.Services.AddHostedService<CleanupService>();`. The test puts emails sent 31 and 29.5 days ago into the database, starts the app, and moves the clock on a day:

```csharp
// excerpt: MailQueue.Tests/PracticeTests.cs
    // Practice 1
    [Fact]
    public async Task Sent_emails_older_than_30_days_are_deleted_every_hour()
    {
        await using var app = new TestApp();
        DateTime now = app.Time.GetUtcNow().UtcDateTime;
        await using (MailDb db = app.OpenDatabase())
        {
            await db.Database.EnsureCreatedAsync(Ct);
            db.Emails.AddRange(
                new Email { To = "a@example.com", Subject = "old", Body = "x", Status = EmailStatus.Sent, SentAt = now.AddDays(-31) },
                new Email { To = "b@example.com", Subject = "recent", Body = "x", Status = EmailStatus.Sent, SentAt = now.AddDays(-29.5) },
                new Email { To = "c@example.com", Subject = "failed long ago", Body = "x", Status = EmailStatus.Failed, CreatedAt = now.AddDays(-60) });
            await db.SaveChangesAsync(Ct);
        }
        var client = app.CreateClient();

        await WaitUntilAsync(async () => (await client.GetAsync("/emails/1", Ct)).StatusCode == HttpStatusCode.NotFound);
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/emails/2", Ct)).StatusCode);

        app.Time.Advance(TimeSpan.FromDays(1));   // email 2 is now 30.5 days old; the next hourly run deletes it
        await WaitUntilAsync(async () => (await client.GetAsync("/emails/2", Ct)).StatusCode == HttpStatusCode.NotFound);
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/emails/3", Ct)).StatusCode);   // failed emails are kept
    }
```
:::

**2. Why not inject it?** Why does the worker take `IServiceScopeFactory` and create a scope per email, instead of taking `MailDb` in its constructor? What would go wrong in Production, where the start-up check that caught it above doesn't run?

:::answer
The worker is a singleton, so a `MailDb` in its constructor would be the same context for the whole life of the app: one change tracker holding every email ever loaded (memory grows without end, and it hands back stale tracked entities instead of the database's current values), and one context shared by anything else running at the same time, which `DbContext` doesn't allow. That's a **captive dependency**. Development validates scopes at start-up and refuses to run; Production skips that check by default, so the bug would only show under load. A scope per unit of work gives each email a fresh context.
:::

**3. More workers.** Send up to `Mail:Workers` emails at once (default 1). With more than one worker, make sure no email can be sent twice.

:::hint
`ExecuteAsync` can start several copies of the read loop and wait for all of them with `Task.WhenAll`. The channel must allow several readers (`SingleReader = false`).
:::

:::hint
"Load it, check the status, save it as Sending" is three steps. Two workers can both load it before either saves. Do the check and the change in one `UPDATE ... WHERE Status IN (...)`: only one can succeed, and `ExecuteUpdateAsync` returns how many rows changed.
:::

:::solution
`MailOptions` gets `[Range(1, 16)] public int Workers { get; set; } = 1;`, and `EmailQueue` sets `SingleReader = options.Value.Workers == 1`. In the worker:

```csharp
// excerpt: Mail/EmailWorker.cs
    // Practice 3: Mail:Workers loops read the same queue, so that many emails are sent at once.
    protected override Task ExecuteAsync(CancellationToken stoppingToken) =>
        Task.WhenAll(Enumerable.Range(0, options.Value.Workers).Select(_ => SendLoopAsync(stoppingToken)));

    async Task SendLoopAsync(CancellationToken stoppingToken)
        ... the loop from before ...

    async Task SendOneAsync(int id)
    {
        // The worker is a singleton; a DbContext is scoped. One scope per email.
        using IServiceScope scope = scopes.CreateScope();
        MailDb db = scope.ServiceProvider.GetRequiredService<MailDb>();

        // Practice 3: with several workers, two could load the same email before either
        // marks it Sending, and both would send it. Claim it in one UPDATE instead:
        // only one worker's UPDATE can change the row from Queued or Waiting to Sending.
        DateTime now = time.GetUtcNow().UtcDateTime;
        int claimed = await db.Emails
            .Where(e => e.Id == id && (e.Status == EmailStatus.Queued
                                       || e.Status == EmailStatus.Waiting && e.NextAttemptAt <= now))
            .ExecuteUpdateAsync(s => s.SetProperty(e => e.Status, EmailStatus.Sending)
                                      .SetProperty(e => e.Attempts, e => e.Attempts + 1));
        if (claimed == 0) return;   // someone else has it, or it's done
        Email email = (await db.Emails.FindAsync(id))!;
```

```csharp
// excerpt: MailQueue.Tests/PracticeTests.cs
    // Practice 3
    [Fact]
    public async Task Three_workers_send_three_emails_at_once()
    {
        await using var app = new TestApp();
        await using var app3 = app.WithWebHostBuilder(b => b.UseSetting("Mail:Workers", "3"));
        int sendingNow = 0, most = 0;
        var release = new TaskCompletionSource();
        app.Sender.Behaviour = async (_, _) =>
        {
            int n = Interlocked.Increment(ref sendingNow);
            InterlockedMax(ref most, n);
            await release.Task;
            Interlocked.Decrement(ref sendingNow);
        };
        var client = app3.CreateClient();

        for (int i = 0; i < 5; i++)
            await client.PostAsJsonAsync("/emails", new { to = $"u{i}@example.com", subject = "s", body = "b" }, Ct);
        await WaitUntilAsync(() => Task.FromResult(Volatile.Read(ref sendingNow) == 3));
        await Task.Delay(200, Ct);

        Assert.Equal(3, Volatile.Read(ref most));   // never more than three
        release.SetResult();
        await WaitUntilAsync(() => Task.FromResult(app.Sender.Sent.Count == 5));
    }

    [Fact]
    public async Task An_email_queued_twice_is_sent_once()
    {
        await using var app = new TestApp();
        await using var app2 = app.WithWebHostBuilder(b => b.UseSetting("Mail:Workers", "2"));
        var release = new TaskCompletionSource();
        app.Sender.Behaviour = (_, _) => release.Task;
        var client = app2.CreateClient();
        await client.PostAsJsonAsync("/emails", new { to = "ana@example.com", subject = "s", body = "b" }, Ct);

        app2.Services.GetRequiredService<EmailQueue>().TryEnqueue(1);   // as if the scheduler queued it again
        await Task.Delay(200, Ct);
        release.SetResult();
        await WaitUntilAsync(() => Task.FromResult(app.Sender.Sent.Count == 1));
        await Task.Delay(200, Ct);

        Assert.Single(app.Sender.Sent);
    }
```

This test found the recovery race described above. The claim doesn't make the race in it reproducible (two `UPDATE`s on SQLite are never interleaved anyway); it makes a double send impossible whatever the timing. All 10 tests pass.
:::

## Project: Email queue

> [!PROJECT]
> Build an email queue:
> 1. `POST /emails` validates the request, records the email, queues it and answers `202 Accepted` with its address; `GET /emails/{id}` shows where it's up to.
> 2. A background worker sends queued emails, one scope per email, catching every failure.
> 3. Transient failures are retried after 2, 4 and 8 seconds, then given up; permanent ones fail at once.
> 4. A bounded queue answers `503` with `Retry-After` when it's full.
> 5. Stopping finishes the email in hand and leaves the rest; starting again sends them.
> 6. Tests for each, on a fake clock.

:::hint
Get one email from POST to outbox first, with the worker and no retries. Then add statuses and the GET endpoint, then retries with the scheduler, then recovery, testing each before the next.
:::

:::solution Project solution
All the code, the runs and the tests are shown above.
:::

> [!CHALLENGE]
> Add a `GET /emails/stats` endpoint with counts by status and the age of the oldest queued email, and a health check (A7) that reports Degraded when the oldest queued email is more than five minutes old: the clearest sign that sending has stalled.

## Quick reference

| You want | Write |
|---|---|
| A loop for the app's lifetime | `class Worker : BackgroundService` with `ExecuteAsync(CancellationToken stoppingToken)` |
| Register it | `builder.Services.AddHostedService<Worker>()` |
| Work before requests arrive | override `StartAsync`, then `await base.StartAsync(ct)` |
| A bounded queue | `Channel.CreateBounded<T>(new BoundedChannelOptions(100) { SingleReader = true })` |
| Write, or refuse when full | `channel.Writer.TryWrite(x)`; wait for room: `await channel.Writer.WriteAsync(x, ct)` |
| Read forever | `await foreach (var x in channel.Reader.ReadAllAsync(ct))`, checking `ct.IsCancellationRequested` |
| Scoped services | `using var scope = scopeFactory.CreateScope(); scope.ServiceProvider.GetRequiredService<T>()` |
| Every N seconds | `using var timer = new PeriodicTimer(interval, timeProvider); while (await timer.WaitForNextTickAsync(ct))` |
| Shutdown time | `builder.Services.Configure<HostOptions>(o => o.ShutdownTimeout = TimeSpan.FromSeconds(30))` |
| Claim a row | `ExecuteUpdateAsync` with the condition in `Where`; `0` means someone else has it |
| Test timers | `FakeTimeProvider.Advance(...)` |

## Self-check

**1.** Why does `POST /emails` answer `202 Accepted` rather than `200 OK`?

:::answer
The email hasn't been sent, only accepted. `202` says "I've taken this and will do it later", and the `Location` header says where to check on it.
:::

**2.** What happens to queued emails if the app crashes, and why aren't they lost?

:::answer
The in-memory queue is lost, but every email is a row in the database with its status. On the next start, `RetryScheduler.StartAsync` puts `Sending` rows back to `Queued` and queues every `Queued` row again.
:::

**3.** Why is the queue bounded, and what does the endpoint do when it's full?

:::answer
So a burst of requests can't use up memory while the worker falls further behind. When it's full, the endpoint removes the row it just added and answers `503` with `Retry-After`, so the client knows to try again later.
:::

**4.** Which failures does the worker retry, and why does the wait double each time?

:::answer
Transient ones (connection problems, timeouts); `EmailRejectedException` means the address will never work, so it fails at once. Doubling the wait (exponential backoff) gives a struggling mail server room to recover instead of hitting it again every two seconds.
:::

**5.** Why might an email be sent twice, and why is that the chosen behaviour?

:::answer
If the app stops while an email is `Sending`, it can't know whether the mail server got it, so it sends it again after restarting. The alternative, never resending, could lose emails; at least once is the safer promise, and receivers that must not act twice should recognise repeats.
:::
