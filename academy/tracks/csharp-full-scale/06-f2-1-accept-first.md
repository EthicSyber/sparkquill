---
title: "F2.1: We have it, we'll take care of it"
group: "Level 2: Running (sparkrelay)"
summary: Start a service that passes messages on. It says yes only when a message is safe on the disk, so that pulling the plug loses nothing.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

A shop sells something. Now the billing system must know, and the archive, and next month a third one. If the shop calls all of them itself, a customer waits while the archive is slow, and an order is lost while billing is being updated.

So the shop tells one service, and that one tells the others. It's called a **relay**, and what it sends are webhooks: web requests that say "something happened". **sparkrelay** will do this for weeks, with receivers that are slow, broken or hostile. In this lesson it learns the promise that everything else rests on:

```text
$ curl -i http://127.0.0.1:5200/messages/order.paid \
    -H 'Idempotency-Key: order-17' -d '{"order":17}'
HTTP/1.1 202 Accepted

{"id":"order-17"}
```

**202 means: we have it, and we'll take care of it.** Even if somebody pulls the plug one second later.

## What you'll learn

- What a service may promise, and when
- Splitting "accept" from "deliver", with a table in between
- Why "exactly once" can't be promised, and what to promise instead
- Settings that are checked before the service starts
- Testing the whole service in memory, with your own clock

## Break it: the sender doesn't have to wait

The idea is good: take the message, answer at once, and send it in the background. In twenty lines:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
WebApplicationBuilder builder = WebApplication.CreateSlimBuilder(args);
builder.Logging.SetMinimumLevel(LogLevel.Warning);
WebApplication app = builder.Build();
var http = new HttpClient();

app.MapPost("/messages/{type}", async (string type, HttpRequest request) =>
{
    using var body = new StreamReader(request.Body);
    string data = await body.ReadToEndAsync();
    _ = Task.Run(async () =>            // the sender doesn't have to wait
    {
        using var message = new HttpRequestMessage(HttpMethod.Post, "http://127.0.0.1:5300/billing") { Content = new StringContent(data) };
        message.Headers.Add("webhook-id", Guid.NewGuid().ToString());
        await http.SendAsync(message);
    });
    return Results.Accepted();
});
app.Run("http://127.0.0.1:5200");
```

You need somebody who receives. `tools/receiver.cs` plays the billing system and the archive, and counts what it gets. `tools/send.cs` sends test messages. Both are under [the files](#the-files).

Start the relay, but not the receiver. It's being updated at the moment. Send 100 messages, and start the receiver after that:

```text
$ dotnet run tools/send.cs -- 100
100 accepted
$ dotnet run tools/receiver.cs &
$ curl http://127.0.0.1:5300/
$
```

100 accepted, and none arrived. The relay printed nothing about it, either. Nobody waits for the task in `_ =`, so nobody sees its exception.

"Then it has to try again until it works." Right:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
WebApplicationBuilder builder = WebApplication.CreateSlimBuilder(args);
builder.Logging.SetMinimumLevel(LogLevel.Warning);
WebApplication app = builder.Build();
var http = new HttpClient();

app.MapPost("/messages/{type}", async (string type, HttpRequest request) =>
{
    using var body = new StreamReader(request.Body);
    string data = await body.ReadToEndAsync();
    _ = Task.Run(async () =>            // the sender doesn't have to wait
    {
        while (true)
        {
            try
            {
                using var message = new HttpRequestMessage(HttpMethod.Post, "http://127.0.0.1:5300/billing") { Content = new StringContent(data) };
                message.Headers.Add("webhook-id", Guid.NewGuid().ToString());
                using HttpResponseMessage response = await http.SendAsync(message);
                if (response.IsSuccessStatusCode) return;
            }
            catch (HttpRequestException) { }
            await Task.Delay(2000);
        }
    });
    return Results.Accepted();
});
app.Run("http://127.0.0.1:5200");
```

I sent 500 messages while the receiver was off, and then switched it on. All 500 arrived. It looks finished!

Then the same again, but before the receiver came back, the relay was stopped with `kill -9` and started again. That's what a crash, a power cut or an update does:

```text
500 accepted, 0 arrived
```

The 500 messages were in memory only. The shop got 500 times "yes" and has forgotten them. **An answer is a promise, and this program promises what it can't keep.**

## Step 1: three projects

```console
$ mkdir sparkrelay && cd sparkrelay
$ dotnet new sln -n Sparkrelay
$ dotnet new classlib -n Sparkrelay.Core
$ dotnet new web -n Sparkrelay
$ dotnet new xunit -n Sparkrelay.Tests
$ dotnet sln add Sparkrelay.Core Sparkrelay Sparkrelay.Tests
$ dotnet new gitignore
$ git init
```

Delete `Class1.cs` and `UnitTest1.cs`, and put the project files from [the files](#the-files) in place. The shape is the one from level 1. The core decides and knows no network, no disk and no clock. The edge does the rest.

The way of a message through the service:

```text
sender
 -> API       saves it, answers 202
 -> table     what's still to do
 -> Sender    sends it
 -> receiver
```

The API only writes into the table. The part that sends only reads from it. They never talk to each other, so one of them can stop, crash or be slow, and the other doesn't care.

## Step 2: what is a message?

```csharp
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
```

The data stays **bytes** from the first moment to the last. We check that it's JSON, and then never touch it. If you read it into objects and write it out again, `25.00` can become `25`, and a very long number can change its last digits. A relay that changes amounts is worse than none.

`ToBody` always gives the same bytes for the same message, because the time in it is the time of arrival. That will matter in F2.3, when we sign them.

## Step 3: the table that remembers

```sql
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
```

One message goes to several receivers, and each has its own story. Billing got it at once, and the archive is at its fourth try. So the message is stored once, and there's one row in `delivery` for each receiver.

`due_at` says when to try next. If it's `NULL`, there's nothing left to do. The index has a `WHERE`, so it only holds the rows that are still open. After a year, there may be ten million finished rows and twelve open ones. The search only looks at the twelve.

Accepting is one transaction:

```csharp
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
```

Either the message and all its deliveries are saved, or nothing is. Without the transaction, a crash in the middle could leave a message that nobody will ever send.

What does "saved" mean? This line decides:

```text
PRAGMA synchronous = FULL
```

When a program writes to a file, the operating system keeps the data in memory for a while and writes it out later. If the program dies, nothing is lost. If the **power** fails, the last seconds are gone. With `FULL`, SQLite waits after each commit until the disk says that it really has the data. That costs time, about a millisecond on my computer. It's the price of the promise. (In F2.4 we'll make it much cheaper.)

## Step 4: accepting

```csharp
// 202 means: we have it, and we'll take care of it. Not that it has arrived.
private static async Task<IResult> AcceptAsync(string type, HttpRequest request, MessageStore store, IOptions<RelayOptions> options, TimeProvider clock, CancellationToken stop)
{
    if (!TypeName.IsMatch(type)) return Results.Problem("a type is made of small letters, digits, dots and dashes", statusCode: 400);
    string id = request.Headers["Idempotency-Key"] is [{ Length: > 0 } key] ? key : Guid.CreateVersion7().ToString();
    if (!IdName.IsMatch(id)) return Results.Problem("an id is made of up to 100 letters, digits, dots, dashes and underscores", statusCode: 400);

    byte[]? data = await ReadAsync(request.Body, stop);
    if (data is null) return Results.Problem($"a message has at most {MaxBody} bytes", statusCode: 413);
    if (!IsJson(data)) return Results.Problem("the body isn't JSON", statusCode: 400);

    var message = new Message(id, type, clock.GetUtcNow(), data);
    return store.Accept(message, options.Value.ToDestinations().Where(destination => destination.Wants(type))) switch
    {
        Accepted.DifferentBody => Results.Problem($"{id} was used for another message", statusCode: 422),
        _ => Results.Accepted(value: new { id }),
    };
}
```

Look at the order. First everything is checked, then it's saved, and only then the answer is 202. No answer means "I don't know", and the sender should send again.

And that brings us to the hardest question of this lesson. The shop sends a message. We save it, and at that moment the network fails. The shop gets no answer and sends it again. Now we have the order twice, and the customer pays twice.

The shop can prevent that with a name for the message, in the header `Idempotency-Key`. If we know the name already, we answer 202 again and store nothing. **Idempotent** means that doing it twice has the same effect as doing it once. And if the same name comes with different data, somebody made a mistake, and we say so with a 422.

`ReadAsync` stops after 256 kB, whatever the sender claims about the length. Otherwise one request could fill your memory.

## Step 5: delivering

```csharp
public sealed partial class Sender(MessageStore store, HttpClient http, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Sender> log) : BackgroundService
{
    private static readonly TimeSpan Pause = TimeSpan.FromSeconds(1);
    private static readonly TimeSpan TryAgain = TimeSpan.FromSeconds(10);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        IReadOnlyList<Destination> destinations = options.Value.ToDestinations();
        while (!stoppingToken.IsCancellationRequested)
        {
            int sent = 0;
            foreach (Destination destination in destinations)
            {
                foreach (Delivery delivery in store.Due(destination.Name, limit: 100))
                {
                    await SendAsync(destination, delivery, stoppingToken);
                    sent++;
                }
            }
            if (sent == 0) await Task.Delay(Pause, clock, stoppingToken);
        }
    }

    private async Task SendAsync(Destination destination, Delivery delivery, CancellationToken stop)
    {
        string? error = await PostAsync(destination, delivery, stop);
        if (error is null)
        {
            store.Delivered(delivery);
            return;
        }
        LogFailed(delivery.Message.Id, destination.Name, delivery.Attempts + 1, error);
        store.Failed(delivery, error, clock.GetUtcNow() + TryAgain);
    }

    /// <summary>Null if the receiver has it. Otherwise what went wrong.</summary>
    private async Task<string?> PostAsync(Destination destination, Delivery delivery, CancellationToken stop)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, destination.Url);
        request.Content = new ByteArrayContent(delivery.Message.ToBody());
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        request.Headers.Add("webhook-id", delivery.Message.Id);
        try
        {
            using HttpResponseMessage response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, stop);
            return response.IsSuccessStatusCode ? null : $"answered {(int)response.StatusCode}";
        }
        catch (HttpRequestException problem)
        {
            return problem.Message;
        }
        catch (OperationCanceledException) when (!stop.IsCancellationRequested)
        {
            return "no answer in time";
```

This is a `BackgroundService`. .NET starts it together with the web server and stops it in the end.

The interesting place is between two lines. The receiver says "200, got it", and **then** we write `Delivered` into the table. What if we crash in between? After the restart, the message is still due, and the receiver gets it a second time.

Could we write it down first and send then? Then a crash in between would lose the message. There's no third way, since the receiver's computer and our disk can't do something at the same instant. So you have to choose:

- **at most once**: never twice, but sometimes not at all
- **at least once**: never lost, but sometimes twice

For orders the choice is easy. We promise **at least once**, and we give the receiver what it needs to notice the second one: the `webhook-id`, which is the same for every try.

> [!NOTE]
> Some products promise "exactly once". Look closely, and it's always "at least once" plus a receiver that throws away what it has already seen.

## Step 6: wrong settings stop it at once

```csharp
public ValidateOptionsResult Validate(string? name, RelayOptions options)
{
    List<string> problems = [];
    foreach (DestinationOptions destination in options.Destinations)
    {
        if (destination.Name == "") problems.Add("a destination has no name");
        if (destination.Url is not { IsAbsoluteUri: true, Scheme: "http" or "https" }) problems.Add($"destination '{destination.Name}' needs a Url that starts with http:// or https://");
    }
    foreach (var same in options.Destinations.GroupBy(destination => destination.Name).Where(group => group.Count() > 1)) problems.Add($"two destinations are called '{same.Key}'");
    return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
}
```

With `ValidateOnStart`, all mistakes are listed when the service starts. The alternative is that it starts happily, and the wrong address is noticed on Saturday night by the first message.

> [!PITFALL]
> .NET merges settings files entry by entry, lists too. If `appsettings.json` has two destinations and your server's own file has one, you get a mix: the first is replaced, and the second one from the example is still there. So our `appsettings.json` has no destinations at all. The examples are in `appsettings.Development.json`, which is only read on your own computer.

## Step 7: the whole service in a test

```csharp
protected override void ConfigureWebHost(IWebHostBuilder builder)
{
    builder.UseEnvironment("Testing");
    builder.UseSetting("Relay:Database", _folder["relay.db"]);
    foreach ((string key, string value) in Settings) builder.UseSetting(key, value);
    builder.ConfigureTestServices(services =>
    {
        services.AddSingleton<TimeProvider>(Clock);
        services.AddSingleton(new HttpClient(Receivers));
    });
}
```

`WebApplicationFactory` starts the real program, with its real settings, checks and database. Only two things are replaced: the clock, and the network behind `HttpClient`. So a test can play a receiver that fails twice:

```csharp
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
```

Between two tries there are ten seconds. The test takes a fraction of one, because it moves the clock.

> [!TIP]
> Tests with things that run at the same time often have a `Task.Delay(500)` and hope that it's enough. On a busy build server it isn't, and the test fails once a week. `Eventually` asks again and again until it's true. It's quick when all goes well, and patient when the computer is slow.

## Step 8: pull the plug

Now the same experiment as in the beginning. The receiver is off:

```text
$ dotnet run --project Sparkrelay &
$ dotnet run tools/send.cs -- 500
500 accepted
$ kill -9 $(pgrep -x sparkrelay)
$ dotnet run tools/receiver.cs &
$ dotnet run --project Sparkrelay &
$ curl http://127.0.0.1:5300/
archive: 500 messages, 500 deliveries, 0 refused
billing: 500 messages, 500 deliveries, 0 refused
```

500 accepted, 500 arrived. The program died with a full table, and the next start found it.

## Practice

**1.** The shop sends a message and gets no answer within ten seconds. Do we have it or not? What should the shop do?

:::answer
Nobody knows. It may have been lost on the way to us, or our answer was lost on the way back. The shop should send it again **with the same `Idempotency-Key`**. If we have it already, that changes nothing. So the shop must choose the key before the first try, and keep it. A new random key for each try would defeat the purpose.
:::

**2.** "Where is my message?" is the first question you'll be asked. Add `GET /messages/{id}`.

:::hint
The table `delivery` has everything you need. Select by `message_id`.
:::

:::solution
In `MessageStore`:

```csharp
/// <summary>What happened with this message at each destination. Empty if we don't have it.</summary>
public IReadOnlyList<object> Find(string id)
{
    lock (_lock)
    {
        using SqliteCommand command = Command("SELECT destination, attempts, delivered_at IS NOT NULL, last_error FROM delivery WHERE message_id = $id ORDER BY destination", ("$id", id));
        using SqliteDataReader row = command.ExecuteReader();
        List<object> found = [];
        while (row.Read()) found.Add(new { destination = row.GetString(0), attempts = row.GetInt32(1), delivered = row.GetBoolean(2), error = row.IsDBNull(3) ? null : row.GetString(3) });
        return found;
    }
}
```

And in `MapApi`:

```csharp
app.MapGet("/messages/{id}", (string id, MessageStore store) =>
    store.Find(id) is { Count: > 0 } found ? Results.Ok(found) : Results.NotFound());
```

```text
$ curl http://127.0.0.1:5200/messages/order-17
[{"destination":"archive","attempts":1,"delivered":true,"error":null},{"destination":"billing","attempts":1,"delivered":true,"error":null}]
```
:::

**3.** With `synchronous = NORMAL`, SQLite doesn't wait for the disk after each commit. What survives `kill -9`, and what survives a power cut?

:::answer
After `kill -9`, everything is still there. The operating system has the data, and it's still running. After a power cut, the last commits can be missing. The database itself isn't damaged, but a few messages are gone that we said yes to. That's why experiments with `kill -9` prove less than you'd think.
:::

## The files

:::solution The projects and settings
`Directory.Build.props`:

```xml
<Project>
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <AnalysisLevel>latest-recommended</AnalysisLevel>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
  </PropertyGroup>
</Project>
```

`Sparkrelay.Core/Sparkrelay.Core.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk" />
```

`Sparkrelay/Sparkrelay.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <AssemblyName>sparkrelay</AssemblyName>
    <RootNamespace>Sparkrelay</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Data.Sqlite" Version="11.0.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Sparkrelay.Core\Sparkrelay.Core.csproj" />
  </ItemGroup>

</Project>
```

`Sparkrelay.Tests/Sparkrelay.Tests.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <NoWarn>$(NoWarn);CA1707</NoWarn> <!-- underscores make test names readable -->
  </PropertyGroup>

  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="11.0.1" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Sparkrelay.Core\Sparkrelay.Core.csproj" />
    <ProjectReference Include="..\Sparkrelay\Sparkrelay.csproj" />
  </ItemGroup>

</Project>
```

`Sparkrelay/appsettings.json`:

```json
{
  "Urls": "http://127.0.0.1:5200",
  "Relay": {
    "Database": "data/relay.db"
  },
  "Logging": {
    "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning" }
  }
}
```

`Sparkrelay/appsettings.Development.json`:

```json
{
  "Relay": {
    "Destinations": [
      { "Name": "billing", "Url": "http://127.0.0.1:5300/billing", "Types": [ "order.paid" ] },
      { "Name": "archive", "Url": "http://127.0.0.1:5300/archive" }
    ]
  }
}
```

`Sparkrelay/Properties/launchSettings.json`:

```json
{
  "profiles": {
    "Sparkrelay": {
      "commandName": "Project",
      "environmentVariables": { "ASPNETCORE_ENVIRONMENT": "Development" }
    }
  }
}
```

Add these two lines to `.gitignore`:

```text
data/
*.db*
```
:::

:::solution Sparkrelay.Core/Messages.cs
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

/// <summary>Where messages go. No types means all of them.</summary>
public sealed record Destination(string Name, Uri Url, IReadOnlyList<string> Types)
{
    public bool Wants(string type) => Types.Count == 0 || Types.Contains(type, StringComparer.Ordinal);
}

/// <summary>One message on its way to one destination.</summary>
public sealed record Delivery(Message Message, string Destination, int Attempts);
```
:::

:::solution Sparkrelay/MessageStore.cs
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

    /// <summary>What should be sent now, the longest waiting first.</summary>
    public IReadOnlyList<Delivery> Due(string destination, int limit)
    {
        lock (_lock)
        {
            using SqliteCommand command = Command("""
                SELECT m.id, m.type, m.received_at, m.data, d.attempts
                FROM delivery d JOIN message m ON m.id = d.message_id
                WHERE d.destination = $destination AND d.due_at <= $now
                ORDER BY d.due_at, m.id LIMIT $limit
                """, ("$destination", destination), ("$now", Now()), ("$limit", limit));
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

:::solution Sparkrelay/Api.cs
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
    private static async Task<IResult> AcceptAsync(string type, HttpRequest request, MessageStore store, IOptions<RelayOptions> options, TimeProvider clock, CancellationToken stop)
    {
        if (!TypeName.IsMatch(type)) return Results.Problem("a type is made of small letters, digits, dots and dashes", statusCode: 400);
        string id = request.Headers["Idempotency-Key"] is [{ Length: > 0 } key] ? key : Guid.CreateVersion7().ToString();
        if (!IdName.IsMatch(id)) return Results.Problem("an id is made of up to 100 letters, digits, dots, dashes and underscores", statusCode: 400);

        byte[]? data = await ReadAsync(request.Body, stop);
        if (data is null) return Results.Problem($"a message has at most {MaxBody} bytes", statusCode: 413);
        if (!IsJson(data)) return Results.Problem("the body isn't JSON", statusCode: 400);

        var message = new Message(id, type, clock.GetUtcNow(), data);
        return store.Accept(message, options.Value.ToDestinations().Where(destination => destination.Wants(type))) switch
        {
            Accepted.DifferentBody => Results.Problem($"{id} was used for another message", statusCode: 422),
            _ => Results.Accepted(value: new { id }),
        };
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
:::

:::solution Sparkrelay/Sender.cs
```csharp
using System.Net.Http.Headers;
using Microsoft.Extensions.Options;
using Sparkrelay.Core;

namespace Sparkrelay;

/// <summary>Takes what's due from the store, and sends it. Forever.</summary>
public sealed partial class Sender(MessageStore store, HttpClient http, IOptions<RelayOptions> options, TimeProvider clock, ILogger<Sender> log) : BackgroundService
{
    private static readonly TimeSpan Pause = TimeSpan.FromSeconds(1);
    private static readonly TimeSpan TryAgain = TimeSpan.FromSeconds(10);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        IReadOnlyList<Destination> destinations = options.Value.ToDestinations();
        while (!stoppingToken.IsCancellationRequested)
        {
            int sent = 0;
            foreach (Destination destination in destinations)
            {
                foreach (Delivery delivery in store.Due(destination.Name, limit: 100))
                {
                    await SendAsync(destination, delivery, stoppingToken);
                    sent++;
                }
            }
            if (sent == 0) await Task.Delay(Pause, clock, stoppingToken);
        }
    }

    private async Task SendAsync(Destination destination, Delivery delivery, CancellationToken stop)
    {
        string? error = await PostAsync(destination, delivery, stop);
        if (error is null)
        {
            store.Delivered(delivery);
            return;
        }
        LogFailed(delivery.Message.Id, destination.Name, delivery.Attempts + 1, error);
        store.Failed(delivery, error, clock.GetUtcNow() + TryAgain);
    }

    /// <summary>Null if the receiver has it. Otherwise what went wrong.</summary>
    private async Task<string?> PostAsync(Destination destination, Delivery delivery, CancellationToken stop)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, destination.Url);
        request.Content = new ByteArrayContent(delivery.Message.ToBody());
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        request.Headers.Add("webhook-id", delivery.Message.Id);
        try
        {
            using HttpResponseMessage response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, stop);
            return response.IsSuccessStatusCode ? null : $"answered {(int)response.StatusCode}";
        }
        catch (HttpRequestException problem)
        {
            return problem.Message;
        }
        catch (OperationCanceledException) when (!stop.IsCancellationRequested)
        {
            return "no answer in time";
        }
    }

    [LoggerMessage(Level = LogLevel.Warning, Message = "{Message} to {Destination}, try {Attempt}: {Error}")]
    private partial void LogFailed(string message, string destination, int attempt, string error);
}
```
:::

:::solution Sparkrelay/RelayOptions.cs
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

    public IReadOnlyList<Destination> ToDestinations() => [.. Destinations.Select(options => new Destination(options.Name, options.Url!, options.Types))];
}

public sealed class DestinationOptions
{
    public string Name { get; set; } = "";
    public Uri? Url { get; set; }
    public List<string> Types { get; set; } = [];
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
        }
        foreach (var same in options.Destinations.GroupBy(destination => destination.Name).Where(group => group.Count() > 1)) problems.Add($"two destinations are called '{same.Key}'");
        return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
    }
}
```
:::

:::solution Sparkrelay/Program.cs
```csharp
using Microsoft.Extensions.Options;
using Sparkrelay;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.Services.AddOptions<RelayOptions>().BindConfiguration("Relay").ValidateDataAnnotations().ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<RelayOptions>, RelayOptionsValidator>();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton(services => new MessageStore(services.GetRequiredService<IOptions<RelayOptions>>().Value.Database, services.GetRequiredService<TimeProvider>()));
builder.Services.AddSingleton(_ => new HttpClient { Timeout = TimeSpan.FromSeconds(10) });
builder.Services.AddHostedService<Sender>();

WebApplication app = builder.Build();
app.MapApi();
app.Run();

public partial class Program;      // so that the tests can start it
```
:::

:::solution tools/receiver.cs and tools/send.cs
```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using System.Collections.Concurrent;
using System.Globalization;

// Plays the systems that get our messages. Each path can have its own bad habits:
//   dotnet run tools/receiver.cs -- billing=ok archive=slow:3000 stock=dead old=flaky:30
var habits = args.Where(arg => arg.Contains('=')).Select(arg => arg.Split('=')).ToDictionary(parts => parts[0], parts => parts[1].Split(':'));
var seen = new ConcurrentDictionary<string, ConcurrentDictionary<string, int>>();
var refused = new ConcurrentDictionary<string, int>();

WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
builder.WebHost.UseUrls("http://127.0.0.1:5300");
builder.Logging.SetMinimumLevel(LogLevel.Warning);
WebApplication app = builder.Build();

app.MapPost("/{name}", async (string name, HttpRequest request) =>
{
    string[] habit = habits.GetValueOrDefault(name, ["ok"]);
    int number = habit.Length > 1 ? int.Parse(habit[1], CultureInfo.InvariantCulture) : 0;
    if (habit[0] == "slow") await Task.Delay(number);
    ConcurrentDictionary<string, int> mine = seen.GetOrAdd(name, _ => new());
    if (habit[0] == "dead" || (habit[0] == "flaky" && Random.Shared.Next(100) < number))
    {
        refused.AddOrUpdate(name, 1, (_, times) => times + 1);
        return Results.StatusCode(503);
    }
    mine.AddOrUpdate(request.Headers["webhook-id"].ToString(), 1, (_, times) => times + 1);
    return Results.Ok();
});
app.MapGet("/", () => string.Concat(seen.OrderBy(pair => pair.Key).Select(pair => $"{pair.Key}: {pair.Value.Count} messages, {pair.Value.Values.Sum()} deliveries, {refused.GetValueOrDefault(pair.Key)} refused\n")));
app.Run();
```

```csharp
#:property PublishAot=false
using System.Globalization;
using System.Text;

// Sends messages until it's done or nobody answers:  dotnet run tools/send.cs -- 1000 order.paid
int count = int.Parse(args[0], CultureInfo.InvariantCulture);
string type = args.Length > 1 ? args[1] : "order.paid";
using var http = new HttpClient();
int accepted = 0;
for (int number = 1; number <= count; number++)
{
    try
    {
        using var body = new StringContent($$"""{ "order": {{number}} }""", Encoding.UTF8, "application/json");
        using HttpResponseMessage response = await http.PostAsync($"http://127.0.0.1:5200/messages/{type}", body);
        if (response.IsSuccessStatusCode) accepted++;
        else Console.WriteLine($"{number}: {(int)response.StatusCode}");
    }
    catch (HttpRequestException)
    {
        Console.WriteLine($"{number}: nobody answers");
        break;
    }
}
Console.WriteLine($"{accepted} accepted");
```
:::

:::solution Sparkrelay.Tests/Samples.cs
```csharp
using System.Collections.Concurrent;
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

    public static Destination Destination(string name, params string[] types) => new(name, new Uri($"http://{name}.example/hook"), types);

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
        ["Relay:Destinations:0:Url"] = "http://billing.example/hook",
        ["Relay:Destinations:0:Types:0"] = "order.paid",
        ["Relay:Destinations:1:Name"] = "archive",
        ["Relay:Destinations:1:Url"] = "http://archive.example/hook",
    };

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("Relay:Database", _folder["relay.db"]);
        foreach ((string key, string value) in Settings) builder.UseSetting(key, value);
        builder.ConfigureTestServices(services =>
        {
            services.AddSingleton<TimeProvider>(Clock);
            services.AddSingleton(new HttpClient(Receivers));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        if (disposing) _folder.Dispose();
    }
}
```
:::

:::solution The tests
`Sparkrelay.Tests/MessageTests.cs`:

```csharp
using System.Text;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public class MessageTests
{
    [Fact]
    public void The_data_goes_out_exactly_as_it_came()
    {
        Message message = Samples.Message(data: """{ "total": 25.00, "name": "Zoë" }""");

        Assert.Equal("""{"type":"order.paid","timestamp":"2026-12-01T08:00:00Z","data":{ "total": 25.00, "name": "Zoë" }}""", Encoding.UTF8.GetString(message.ToBody()));
        Assert.Equal(message.ToBody(), message.ToBody());
    }

    [Fact]
    public void A_destination_gets_the_types_it_asked_for()
    {
        Assert.True(Samples.Destination("billing", "order.paid").Wants("order.paid"));
        Assert.False(Samples.Destination("billing", "order.paid").Wants("order.sent"));
        Assert.True(Samples.Destination("archive").Wants("order.sent"));
    }
}
```

`Sparkrelay.Tests/MessageStoreTests.cs`:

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

        Delivery delivery = Assert.Single(store.Due("billing", 10));
        Assert.Equal(Samples.Message().ToBody(), delivery.Message.ToBody());
        Assert.Single(store.Due("archive", 10));
    }

    [Fact]
    public void It_is_still_there_when_the_program_starts_again()
    {
        using (MessageStore store = Open())
        {
            store.Accept(Samples.Message("m1"), _both);
            store.Accept(Samples.Message("m2"), _both);
            store.Delivered(store.Due("billing", 1).Single());
        }

        using MessageStore again = Open();
        Assert.Equal(["m2"], again.Due("billing", 10).Select(delivery => delivery.Message.Id));
        Assert.Equal(["m1", "m2"], again.Due("archive", 10).Select(delivery => delivery.Message.Id));
    }

    [Fact]
    public void The_same_message_twice_is_stored_once()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        Assert.Equal(Accepted.SeenBefore, store.Accept(Samples.Message(), _both));
        Assert.Equal(Accepted.DifferentBody, store.Accept(Samples.Message(data: "{}"), _both));
        Assert.Single(store.Due("billing", 10));
    }

    [Fact]
    public void A_failed_delivery_is_due_again_later()
    {
        using MessageStore store = Open();
        store.Accept(Samples.Message(), _both);

        store.Failed(store.Due("billing", 1).Single(), "answered 503", _clock.GetUtcNow().AddSeconds(10));

        Assert.Empty(store.Due("billing", 10));
        _clock.Advance(TimeSpan.FromSeconds(10));
        Assert.Equal(1, Assert.Single(store.Due("billing", 10)).Attempts);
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

`Sparkrelay.Tests/RelayTests.cs`:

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

        await Samples.Eventually(() => { _app.Clock.Advance(TimeSpan.FromSeconds(1)); return _app.Receivers.Got.Count == 3; });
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
> - What does 202 promise, and what doesn't it?
> - Why did the first version print no error?
> - Why can the receiver get a message twice, and what helps against it?
> - What's the difference between a program that dies and a power cut?
> - Why does the message keep its original bytes?

## Checkpoint

sparkrelay keeps its word. But try it with a receiver that needs two seconds for each message. Start it with `billing=slow:2000` after the `--`. Next: [F2.2: One slow receiver](/tracks/csharp-full-scale/f2-2-slow-and-dead).
