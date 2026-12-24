---
title: "F4.5: Real programs, real thieves"
group: "Level 4: Expert (emberproof)"
summary: Put everything on the network, kill it while it works, let a thief with the key take over, and find out what this log proves and what it never will.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, networking, reliability, secure-coding]
---
## What you'll build

Five programs that talk to each other: one log and four witnesses. And a reader who believes none of them alone:

```text
$ curl http://127.0.0.1:5400/entries \
    -d "09:30 ben opened the safe"
{ "Index": 1 }

$ emberproof read trust.json \
    http://127.0.0.1:5400 1 seen.json
entry 1 of 3, seen by 4 witnesses:
09:30 ben opened the safe
```

Then you'll kill two witnesses, kill the log in the middle of its work, and at the end hand the key to a thief.

## What you'll learn

- Turning tested parts into services without changing them
- One flush for many entries
- A trap with moving targets, when several must agree
- Testing the program that you ship, and not its sister
- Saying clearly what your system doesn't promise

## Break it: everybody signs something else

The log gets new entries all the time. After each batch, there's a new head, so the obvious way is: whenever a witness is free, show it the **newest** head.

I tried it with four witnesses that need between 20 and 90 ms, and about 200 new entries per second, for ten seconds:

```text
                      heads with
                    3 signatures
the newest for each           10
the same for all             114
```

Witness 0 signs the head with 1,000 entries. When witness 1 is free, the newest one has 1,004, and witness 2 gets 1,007. Each of them signs, and each signs **something else**. Only when three meet by chance, readers see something new. The busier the log and the more witnesses, the rarer that is. When it gets quiet at night, everything suddenly works.

You wouldn't see this in a test with ten entries. The simulation in F4.4 didn't show it either, because it only looked for **lies**. "Nobody is ever cheated" is also true for a system that never does anything.

So there are two kinds of promises, and you need tests for both:

- **Safety**: something bad never happens. Nobody believes two stories.
- **Liveness**: something good happens at some point. A new entry can be read soon.

## Step 1: rounds

```csharp
private async Task ShowAsync(CancellationToken stop)
{
    while (await _news.Reader.WaitToReadAsync(stop))
    {
        _news.Reader.TryRead(out _);
        if (!await ShowOnceAsync(stop))
        {
            await Task.Delay(TimeSpan.FromSeconds(1), stop);
            _news.Writer.TryWrite(true);
        }
    }
}

/// <summary>
/// All witnesses get the same head, even if there are newer ones by now. If each got the newest one,
/// they'd all sign different heads, and none would ever have enough signatures.
/// </summary>
private async Task<bool> ShowOnceAsync(CancellationToken stop)
{
    SignedHead promise;
    lock (_lock) promise = store.Head;
    if (promise.Head.Size == 0) return true;

    using var tooLong = CancellationTokenSource.CreateLinkedTokenSource(stop);
    tooLong.CancelAfter(Patience);
    Cosignature?[] answers = await Task.WhenAll(witnesses.Select((_, i) => AskAsync(i, promise, tooLong.Token)));
    stop.ThrowIfCancellationRequested();

    var head = new WitnessedHead(promise, [.. answers.OfType<Cosignature>()]);
    if (trust.Problem(head) is { } problem)
    {
        report($"{promise.Head.Size} entries: {problem}");
        return false;
    }
    _witnessed = head;
    return true;
}

private async Task<Cosignature?> AskAsync(int index, SignedHead promise, CancellationToken stop)
{
    try
    {
        for (int i = 0; i < 2; i++)      // the second time, we know where the proof must begin
        {
            WitnessQuestion question;
            lock (_lock) question = store.Question(promise, Math.Min(_from[index], promise.Head.Size));
            WitnessAnswer answer = await witnesses[index](question, stop);
            if (answer.Refusal is { } reason) report($"witness {index}: {reason}");
            if (answer.Cosignature is not null) _from[index] = promise.Head.Size;
            if (answer.From is not { } from) return answer.Cosignature;
            _from[index] = Math.Max(0, from);
        }
    }
    catch (Exception problem) when (problem is HttpRequestException or OperationCanceledException or System.Text.Json.JsonException)
    {
        report($"witness {index} doesn't answer");
    }
    return null;
}
```

One round has one head, and all witnesses get the same one, even if there are ten newer ones by now. When the round is over, the next one takes the newest. So a reader is always a little behind, and that's fine. It's a small delay, instead of never.

A witness that doesn't answer costs at most two seconds. The others have signed by then, and three are enough.

## Step 2: many at once

A flush takes time, and each entry needs one before it gets its number. With one after the other, we'd be slow. But one flush can take many entries along:

```csharp
/// <summary>Returns the number of the entry as soon as it's safe on our disk.</summary>
public async Task<long> AddAsync(byte[] entry, CancellationToken stop)
{
    var index = new TaskCompletionSource<long>(TaskCreationOptions.RunContinuationsAsynchronously);
    await _waiting.Writer.WriteAsync((entry, index), stop);
    return await index.Task.WaitAsync(stop);
}

// Everybody who's waiting goes in together, with one flush for all of them.
private async Task WriteAsync(CancellationToken stop)
{
    var batch = new List<(byte[] Entry, TaskCompletionSource<long> Index)>();
    while (await _waiting.Reader.WaitToReadAsync(stop))
    {
        batch.Clear();
        while (batch.Count < MostAtOnce && _waiting.Reader.TryRead(out var next)) batch.Add(next);
        try
        {
            long first;
            lock (_lock)
            {
                first = store.Head.Head.Size;
                store.Add([.. batch.Select(item => item.Entry)]);
            }
            for (int i = 0; i < batch.Count; i++) batch[i].Index.SetResult(first + i);
            _news.Writer.TryWrite(true);
        }
        catch (Exception problem)
        {
            // We don't know what's on the disk now. Only a new start finds out, so we don't go on.
            foreach (var item in batch) item.Index.TrySetException(problem);
            throw;
        }
    }
}
```

It's the ferry from level 2. While one batch is being flushed, the next passengers gather. Under load, the batches get larger by themselves, and with a single visitor nobody waits.

Look at the `catch`. If the disk throws an exception, we don't know what has been written and what hasn't. A clever repair would be the first line in this program that no simulation has tested. So the service stops, and the next start does what it has already done 2,000 times.

## Step 3: a thin shell

```csharp
using System.Net;
using System.Net.Http.Json;
using Emberproof.Core;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Logging;

namespace Emberproof;

public sealed record Added(long Index);

/// <summary>The two services, as web pages for programs. There's nothing to decide here, that's all done elsewhere.</summary>
public static class Servers
{
    public static WebApplication ForLog(LogService log, int port)
    {
        WebApplication app = Create(port);
        app.MapPost("/entries", async (HttpRequest request, CancellationToken stop) =>
        {
            using var entry = new MemoryStream();
            await request.Body.CopyToAsync(entry, stop);      // Kestrel has the limit, see below
            return Results.Json(new Added(await log.AddAsync(entry.ToArray(), stop)), LogJson.Default.Added);
        });
        app.MapGet("/entries/{index:long}", (long index, long from = 0) =>
            log.Prove(index, from) is { } proof ? Results.Json(proof, LogJson.Default.ProofFile) : Results.NotFound());
        return app;
    }

    public static WebApplication ForWitness(Witness witness, int port)
    {
        WebApplication app = Create(port);
        var oneAtATime = new Lock();
        app.MapPost("/ask", async (HttpRequest request, CancellationToken stop) =>
        {
            if (await request.ReadFromJsonAsync(LogJson.Default.WitnessQuestion, stop) is not { } question) return Results.BadRequest();
            lock (oneAtATime) return Results.Json(WitnessAnswer.Of(witness.Ask(question)), LogJson.Default.WitnessAnswer);
        });
        return app;
    }

    public static AskWitness At(HttpClient http, string address) => async (question, stop) =>
    {
        using HttpResponseMessage response = await http.PostAsJsonAsync($"{address.TrimEnd('/')}/ask", question, LogJson.Default.WitnessQuestion, stop);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync(LogJson.Default.WitnessAnswer, stop) ?? new WitnessAnswer(Refusal: "an empty answer");
    };

    private static WebApplication Create(int port)
    {
        WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
        builder.Logging.SetMinimumLevel(LogLevel.Warning);
        builder.WebHost.ConfigureKestrel(options =>
        {
            options.Listen(IPAddress.Loopback, port);
            options.Limits.MaxRequestBodySize = RecordFile.LargestRecord;
        });
        return builder.Build();
    }
}
```

There's nothing in here that could be decided wrongly. It turns HTTP into method calls. `Witness` and `LogStore` are the same classes as in the simulation, with not a single line that knows about a network. **What was tested is what runs.**

`AskWitness` is a delegate. In the tests, it calls a witness in the same process. Here, it's a web request.

## Step 4: test what you ship

I built it with Native AOT, as in the last level, and started all five programs. Everything worked. Only the answer to `curl` was empty:

```text
HTTP/1.1 200 OK
Content-Length: 0
```

All tests had passed, and one of them checks exactly this answer over a real connection. But the tests run the **normal** program. For AOT, ASP.NET generates other code for each address. My handler looked like this:

```csharp
app.MapPost("/entries", async (HttpContext context) => ...
```

A method that takes an `HttpContext` and returns a task also looks like the oldest kind of handler, one that writes its answer by itself. The generated code took it for that and threw the result away. No warning, no error, and a 200. With `HttpRequest` and `CancellationToken` as parameters, there's no confusion.

> [!PITFALL]
> The same source isn't the same program. A Release build, AOT, another system or another version can behave differently. At least one test must run against **the file that you give to others**.

## Step 5: kill it

```csharp
#:property PublishAot=false
using System.Collections.Concurrent;
using System.Diagnostics;
using System.Globalization;
using System.Net.Http.Json;

// Starts the log, sends entries on many connections, and kills it again and again. Then it asks for entries that got a number,
// every 50th of them and the last 200:
//   dotnet run tools/crash.cs -- PROGRAM FOLDER PORT TRUST WITNESS-URL...
string address = $"http://127.0.0.1:{args[2]}";
using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(5) };
var promised = new ConcurrentDictionary<long, string>();
int sent = 0, twice = 0;

for (int round = 0; round < 10; round++)
{
    using Process log = Start();
    long end = Stopwatch.GetTimestamp() + Stopwatch.Frequency * Random.Shared.Next(1000, 2500) / 1000;
    Task[] senders = [.. Enumerable.Range(0, 32).Select(_ => SendAsync(end))];
    while (Stopwatch.GetTimestamp() < end) await Task.Delay(10);
    log.Kill();      // on Linux and a Mac, that's kill -9
    await log.WaitForExitAsync();
    await Task.WhenAll(senders);
}

using Process last = Start();
int lost = 0;
foreach ((long index, string text) in promised.OrderBy(pair => pair.Key).Where((_, i) => i % 50 == 0 || i > promised.Count - 200))
{
    if (await ReadAsync(index) != text) lost++;
}
last.Kill();
Console.WriteLine($"{sent} sent, {promised.Count} got a number, {twice} numbers twice, {lost} lost");
return promised.IsEmpty || twice > 0 || lost > 0 ? 1 : 0;

Process Start() => Process.Start(new ProcessStartInfo(args[0], ["log", .. args[1..]]) { RedirectStandardOutput = true })!;

async Task SendAsync(long end)
{
    while (Stopwatch.GetTimestamp() < end)
    {
        string text = $"entry {Interlocked.Increment(ref sent).ToString(CultureInfo.InvariantCulture)}";
        try
        {
            using HttpResponseMessage response = await http.PostAsync($"{address}/entries", new StringContent(text));
            Dictionary<string, long>? added = await response.Content.ReadFromJsonAsync<Dictionary<string, long>>();
            if (!promised.TryAdd(added!["Index"], text)) Interlocked.Increment(ref twice);
        }
        catch (Exception problem) when (problem is HttpRequestException or OperationCanceledException or System.Text.Json.JsonException)
        {
            await Task.Delay(20);      // it's just been killed, or isn't there yet
        }
    }
}

async Task<string?> ReadAsync(long index)
{
    for (int i = 0; i < 100; i++)
    {
        try
        {
            using HttpResponseMessage response = await http.GetAsync($"{address}/entries/{index}");
            if (response.IsSuccessStatusCode)
            {
                var proof = await response.Content.ReadFromJsonAsync<System.Text.Json.JsonElement>();
                return System.Text.Encoding.UTF8.GetString(proof.GetProperty("Entry").GetBytesFromBase64());
            }
        }
        catch (HttpRequestException)
        {
        }
        await Task.Delay(100);
    }
    return null;
}
```

It starts the real program, sends entries on 32 connections, and kills it after one or two seconds with `kill -9`. Ten times. It writes down each number that it got. At the end it asks for every 50th of them and the last 200, about 3,400 in all:

```text
164396 sent, 160943 got a number,
0 numbers twice, 0 lost
```

That's about 7,000 entries per second, with ten crashes and starts included, and each was safe on the disk before it got its number.

Did we need this after the simulation? Yes, because they check different things. The simulation knows power cuts, and can repeat each of them. This tool knows only `kill`, but it tests the real disk code, the real network and the real program.

## Step 6: the thief

Start four witnesses and the log. Each witness should really run on somebody else's computer. That's the whole point of them, but for trying it out, one is enough:

```console
$ LOG=$(emberproof new log)
$ W1=$(emberproof new w1)     # and w2, w3, w4
$ emberproof trust safe.example 3 "$LOG" \
    "$W1" "$W2" "$W3" "$W4" > trust.json
$ emberproof witness w1 5401 trust.json &
$ emberproof log log 5400 trust.json \
    http://127.0.0.1:5401 http://127.0.0.1:5402 \
    http://127.0.0.1:5403 http://127.0.0.1:5404 &
```

First, a witness dies, and then a second one:

```text
entry 3 of 4, seen by 3 witnesses:
10:02 anna called the police

the log has no witnessed entry 4 for us
```

With three, it goes on. With two, it stops, and that's right. **It would rather say nothing than something that isn't sure.** When the two are started again, entry 4 appears after a second, seen by 4 witnesses.

Now Ben gets serious. He kills the log and starts a new one **with the stolen key**. He adds the same entries with his small change, and more of them, so that it's longer:

```text
witness 0: THIS LOG HAS TWO FACES,
  or the proof is wrong
witness 1: THIS LOG HAS TWO FACES,
  or the proof is wrong
...
6 entries: only 0 of 3 witnesses
  have seen this
```

He has the key, the server and the program. He can write what he wants, and nobody will ever believe it. That goes even for somebody who has never seen the log before and has no memory, since the witnesses remember for them.

## Step 7: what it doesn't promise

An honest system has a list like this one:

- **It doesn't know the truth.** If Ben writes "anna opened the safe" at the moment when it happens, that lie is preserved forever. The log only proves that nobody changed it later.
- **It can stay silent.** Ben can switch the log off. Then everybody sees that it's silent, but not why.
- **It can ignore an entry.** Who sent it has no number, and should ask why.
- **Entries can't be deleted.** That's the purpose, and it's also a danger. Never put personal data into such a log. Put a hash of it there, and keep the data where it can be deleted. For short or guessable data, hash it together with a long random value, or somebody will guess it.
- **Too many traitors.** With two of four in Ben's pocket, it's over. So choose witnesses that don't have the same boss.

## Practice

**1.** At the moment, anybody who reaches the port can add entries. Ask for a password.

:::hint
Compare it in constant time, with `FixedTimeEquals` from `CryptographicOperations`. It wants two values of the same length.
:::

:::solution
In `Servers.cs`:

```csharp
private static readonly byte[] Password = HashOf(
    Environment.GetEnvironmentVariable("EMBERPROOF_TOKEN")
    ?? throw new ArgumentException("EMBERPROOF_TOKEN?"));

private static byte[] HashOf(string text) =>
    SHA256.HashData(Encoding.UTF8.GetBytes(text));

private static bool IsAllowed(HttpRequest request)
{
    string header = request.Headers.Authorization.ToString();
    return CryptographicOperations.FixedTimeEquals(
        Password, HashOf(header.Replace("Bearer ", "")));
}
```

And at the beginning of the handler for `/entries`:

```csharp
if (!IsAllowed(request)) return Results.Unauthorized();
```

Both sides are hashed first, so they always have 32 bytes, and the time says nothing about the length. Reading needs no password. The more people read, the better.
:::

**2.** A reader gets "the log has no witnessed entry 5 for us", although `curl` answered with number 5 a moment ago. Is that a mistake?

:::answer
Usually not. The number means that the entry is safe on the log's disk. Readers only see it when enough witnesses have signed a head that includes it, and that's the next round, some milliseconds later.

If it stays like that for a minute, somebody should look. Either too many witnesses are off, or the log can't prove its growth to them. For somebody who runs such a log, "entries without a witnessed head, and for how long" is the one number that's worth waking up for.
:::

**3.** Where else would you use the way we tested this level?

:::answer
Wherever something must be right and you can't try every accident by hand. The recipe is always the same:

1. Write down the promise in one sentence.
2. Put the outside world behind a small door: disk, network, clock, chance.
3. Build the meanest version of it that's still allowed, with a seed.
4. After each step, check the promise, and nothing else.
5. Break the program on purpose, and see whether the test notices.

A shopping cart, a booking system, a sync between phone and server: all of them have a promise like that, and in most of them, nobody has ever written it down.
:::

## The files

`Emberproof/LogFolder.cs` and `LogFolderTests.cs` are gone. Delete them.

:::solution Emberproof/LogService.cs
```csharp
using System.Threading.Channels;
using Emberproof.Core;

namespace Emberproof;

/// <summary>What a witness says, as it goes over the network. Exactly one of the three is there.</summary>
public sealed record WitnessAnswer(Cosignature? Cosignature = null, long? From = null, string? Refusal = null)
{
    public static WitnessAnswer Of(Verdict verdict) => verdict switch
    {
        Seen seen => new WitnessAnswer(Cosignature: seen.Cosignature),
        WrongStart start => new WitnessAnswer(From: start.Size),
        Refusal refusal => new WitnessAnswer(Refusal: refusal.Reason),
    };
}

/// <summary>How to reach a witness. In the tests it's a method call, and in real life a web request.</summary>
public delegate Task<WitnessAnswer> AskWitness(WitnessQuestion question, CancellationToken stop);

/// <summary>Takes entries from many at once, and shows new heads to the witnesses.</summary>
public sealed class LogService(LogStore store, Trust trust, IReadOnlyList<AskWitness> witnesses, Action<string> report)
{
    private const int MostAtOnce = 1000;
    private static readonly TimeSpan Patience = TimeSpan.FromSeconds(2);

    private readonly Lock _lock = new();       // for the store. It's only made for one at a time
    private readonly Channel<(byte[] Entry, TaskCompletionSource<long> Index)> _waiting = Channel.CreateBounded<(byte[], TaskCompletionSource<long>)>(10_000);
    private readonly Channel<bool> _news = Channel.CreateBounded<bool>(new BoundedChannelOptions(1) { FullMode = BoundedChannelFullMode.DropWrite });
    private readonly long[] _from = new long[witnesses.Count];      // what each witness has seen, as far as we know
    private volatile WitnessedHead? _witnessed;

    /// <summary>The newest head that enough witnesses have signed. Readers only get this one.</summary>
    public WitnessedHead? Witnessed => _witnessed;

    /// <summary>Returns the number of the entry as soon as it's safe on our disk.</summary>
    public async Task<long> AddAsync(byte[] entry, CancellationToken stop)
    {
        var index = new TaskCompletionSource<long>(TaskCreationOptions.RunContinuationsAsynchronously);
        await _waiting.Writer.WriteAsync((entry, index), stop);
        return await index.Task.WaitAsync(stop);
    }

    /// <summary>Null if the witnesses haven't seen this entry yet, or if it doesn't exist.</summary>
    public ProofFile? Prove(long index, long from)
    {
        if (_witnessed is not { } head || index < 0 || index >= head.Promise.Head.Size || from < 0 || from > head.Promise.Head.Size) return null;
        lock (_lock) return store.Prove(head, index, from);
    }

    public Task RunAsync(CancellationToken stop)
    {
        _news.Writer.TryWrite(true);
        return Task.WhenAll(WriteAsync(stop), ShowAsync(stop));
    }

    // Everybody who's waiting goes in together, with one flush for all of them.
    private async Task WriteAsync(CancellationToken stop)
    {
        var batch = new List<(byte[] Entry, TaskCompletionSource<long> Index)>();
        while (await _waiting.Reader.WaitToReadAsync(stop))
        {
            batch.Clear();
            while (batch.Count < MostAtOnce && _waiting.Reader.TryRead(out var next)) batch.Add(next);
            try
            {
                long first;
                lock (_lock)
                {
                    first = store.Head.Head.Size;
                    store.Add([.. batch.Select(item => item.Entry)]);
                }
                for (int i = 0; i < batch.Count; i++) batch[i].Index.SetResult(first + i);
                _news.Writer.TryWrite(true);
            }
            catch (Exception problem)
            {
                // We don't know what's on the disk now. Only a new start finds out, so we don't go on.
                foreach (var item in batch) item.Index.TrySetException(problem);
                throw;
            }
        }
    }

    private async Task ShowAsync(CancellationToken stop)
    {
        while (await _news.Reader.WaitToReadAsync(stop))
        {
            _news.Reader.TryRead(out _);
            if (!await ShowOnceAsync(stop))
            {
                await Task.Delay(TimeSpan.FromSeconds(1), stop);
                _news.Writer.TryWrite(true);
            }
        }
    }

    /// <summary>
    /// All witnesses get the same head, even if there are newer ones by now. If each got the newest one,
    /// they'd all sign different heads, and none would ever have enough signatures.
    /// </summary>
    private async Task<bool> ShowOnceAsync(CancellationToken stop)
    {
        SignedHead promise;
        lock (_lock) promise = store.Head;
        if (promise.Head.Size == 0) return true;

        using var tooLong = CancellationTokenSource.CreateLinkedTokenSource(stop);
        tooLong.CancelAfter(Patience);
        Cosignature?[] answers = await Task.WhenAll(witnesses.Select((_, i) => AskAsync(i, promise, tooLong.Token)));
        stop.ThrowIfCancellationRequested();

        var head = new WitnessedHead(promise, [.. answers.OfType<Cosignature>()]);
        if (trust.Problem(head) is { } problem)
        {
            report($"{promise.Head.Size} entries: {problem}");
            return false;
        }
        _witnessed = head;
        return true;
    }

    private async Task<Cosignature?> AskAsync(int index, SignedHead promise, CancellationToken stop)
    {
        try
        {
            for (int i = 0; i < 2; i++)      // the second time, we know where the proof must begin
            {
                WitnessQuestion question;
                lock (_lock) question = store.Question(promise, Math.Min(_from[index], promise.Head.Size));
                WitnessAnswer answer = await witnesses[index](question, stop);
                if (answer.Refusal is { } reason) report($"witness {index}: {reason}");
                if (answer.Cosignature is not null) _from[index] = promise.Head.Size;
                if (answer.From is not { } from) return answer.Cosignature;
                _from[index] = Math.Max(0, from);
            }
        }
        catch (Exception problem) when (problem is HttpRequestException or OperationCanceledException or System.Text.Json.JsonException)
        {
            report($"witness {index} doesn't answer");
        }
        return null;
    }
}
```
:::

:::solution Emberproof/Folder.cs, Program.cs and Emberproof.csproj
```csharp
using Emberproof.Core;

namespace Emberproof;

/// <summary>A folder with a key in it. Logs and witnesses both have one.</summary>
public static class Folder
{
    public static PublicKey Create(string folder)
    {
        if (Directory.Exists(folder)) throw new IOException($"{folder} is already there");
        Directory.CreateDirectory(folder);
        var onlyMe = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
        if (!OperatingSystem.IsWindows()) onlyMe.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
        using SigningKey key = SigningKey.Create();
        using var writer = new StreamWriter(Path.Join(folder, "key.pem"), onlyMe);
        writer.Write(key.ToPem());
        return key.Public;
    }

    public static SigningKey Key(string folder) => SigningKey.FromPem(File.ReadAllText(Path.Join(folder, "key.pem")));
}
```

```csharp
using System.Globalization;
using System.Text;
using System.Text.Json;
using Emberproof;
using Emberproof.Core;
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.Hosting;

try
{
    return await RunAsync(args);
}
catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or InvalidDataException or ArgumentException or JsonException or HttpRequestException)
{
    Console.Error.WriteLine(problem.Message);
    return 2;
}

static async Task<int> RunAsync(string[] args)
{
    switch (args)
    {
        case ["new", var folder]:
            Console.WriteLine(Folder.Create(folder).Text);
            return 0;

        case ["trust", var name, var needed, var log, .. var witnesses] when Head.IsName(name) && witnesses.Length > 0:
            var trust = new Trust(name, new PublicKey(log), [.. witnesses.Select(key => new PublicKey(key))], (int)Number(needed));
            Console.WriteLine(JsonSerializer.Serialize(trust, LogJson.Default.Trust));
            return 0;

        case ["log", var folder, var port, var trustPath, .. var addresses] when addresses.Length > 0:
            return await RunLogAsync(folder, (int)Number(port), ReadTrust(trustPath), addresses);

        case ["witness", var folder, var port, var trustPath]:
            Trust watched = ReadTrust(trustPath);
            using (SigningKey key = Folder.Key(folder))
            using (var witness = new Witness(new RealDisk(folder), key, watched.LogName, watched.Log))
            {
                await Servers.ForWitness(witness, (int)Number(port)).RunAsync();
            }
            return 0;

        case ["read", var trustPath, var address, var index, var seenPath]:
            return await ReadAsync(ReadTrust(trustPath), address, Number(index), seenPath);

        default:
            Console.Error.WriteLine("""
                usage: emberproof new FOLDER                          make a key, and print its public part
                       emberproof trust NAME NEEDED LOGKEY KEY...     print a file that says whom to believe
                       emberproof witness FOLDER PORT TRUST
                       emberproof log FOLDER PORT TRUST WITNESS-URL...
                       emberproof read TRUST LOG-URL INDEX SEEN       SEEN is a file that remembers the last head
                """);
            return 2;
    }
}

static async Task<int> RunLogAsync(string folder, int port, Trust trust, string[] addresses)
{
    using SigningKey key = Folder.Key(folder);
    using var store = new LogStore(new RealDisk(folder), key, trust.LogName);
    using var http = new HttpClient();
    var log = new LogService(store, trust, [.. addresses.Select(address => Servers.At(http, address))], Console.WriteLine);
    WebApplication app = Servers.ForLog(log, port);

    using var stop = new CancellationTokenSource();
    Task writing = log.RunAsync(stop.Token);
    await app.StartAsync(stop.Token);
    Task serving = app.WaitForShutdownAsync(stop.Token);
    await Task.WhenAny(writing, serving);      // Ctrl+C ends the serving. If the writing ends, there's trouble with the disk
    await stop.CancelAsync();
    await serving;
    try
    {
        await writing;
    }
    catch (OperationCanceledException)
    {
    }
    return 0;
}

// The reader has a list of keys and a memory. It believes nothing else.
static async Task<int> ReadAsync(Trust trust, string address, long index, string seenPath)
{
    Head? seen = File.Exists(seenPath) ? JsonSerializer.Deserialize(await File.ReadAllTextAsync(seenPath), LogJson.Default.Head) : null;
    using var http = new HttpClient { MaxResponseContentBufferSize = 1024 * 1024 };
    using HttpResponseMessage response = await http.GetAsync($"{address.TrimEnd('/')}/entries/{index}?from={seen?.Size ?? 0}");
    if (!response.IsSuccessStatusCode) return Complain($"the log has no witnessed entry {index} for us");
    if (ProofFile.Parse(await response.Content.ReadAsStringAsync()) is not { } proof) return Complain("that's not a proof");
    if (proof.Index != index) return Complain("that's another entry than the one we've asked for");
    if (proof.Problem(trust, seen) is { } problem) return Complain(problem);

    Head head = proof.Witnessed.Promise.Head;
    await File.WriteAllTextAsync(seenPath + ".new", JsonSerializer.Serialize(head, LogJson.Default.Head));
    File.Move(seenPath + ".new", seenPath, overwrite: true);
    Console.WriteLine($"entry {index} of {head.Size}, seen by {proof.Witnessed.Witnesses.Count} witnesses: {Encoding.UTF8.GetString(proof.Entry)}");
    return 0;
}

static Trust ReadTrust(string path) => JsonSerializer.Deserialize(File.ReadAllText(path), LogJson.Default.Trust) ?? throw new InvalidDataException($"{path} is empty");

static long Number(string text) => long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out long number) ? number : throw new ArgumentException($"{text} isn't a number");

static int Complain(string problem)
{
    Console.WriteLine(problem);
    return 1;
}
```

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>emberproof</AssemblyName>
    <RootNamespace>Emberproof</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
    <PackageReference Include="System.IO.Hashing" Version="11.0.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Emberproof.Core\Emberproof.Core.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Emberproof/LogStore.cs and ProofFile.cs (changed)
```csharp
using System.Text.Json;
using Emberproof.Core;

namespace Emberproof;

/// <summary>The log on a disk. A head that has left this class is a promise, and it's kept whatever happens to the power.</summary>
public sealed class LogStore : IDisposable
{
    private readonly RecordFile _entries, _heads;
    private readonly SigningKey _key;
    private readonly MerkleTree _tree = new();

    public LogStore(IDisk disk, SigningKey key, string name)
    {
        _key = key;
        _entries = new RecordFile(disk.Open("entries"));
        _heads = new RecordFile(disk.Open("heads"));
        SignedHead? promised = _heads.Count == 0 ? null : JsonSerializer.Deserialize(_heads.Read(_heads.Count - 1), LogJson.Default.SignedHead);
        int size = checked((int)(promised?.Head.Size ?? 0));

        // Entries after the last head: somebody wanted to add them, but never got an answer. We may forget them.
        if (_entries.Count < size) throw new InvalidDataException($"the disk has lost entries: we've promised {size}, and there are {_entries.Count}");
        _entries.Keep(size);
        for (int i = 0; i < size; i++) _tree.Add(Digest.OfEntry(_entries.Read(i)));
        if (promised is not null && _tree.Root() != promised.Head.Root) throw new InvalidDataException("the entries on the disk aren't the ones that we've promised");

        // What we've just read may only be in the memory of the system. Before we repeat a promise, it must be on the disk.
        _entries.Flush();
        _heads.Flush();
        Head = promised ?? Sign(new Head(name, 0, _tree.Root()));
    }

    public SignedHead Head { get; private set; }

    public byte[] Entry(long index) => _entries.Read(checked((int)index));

    /// <summary>The order is everything here. Each line may be the last one before the power goes out.</summary>
    public SignedHead Add(IReadOnlyList<byte[]> entries)
    {
        if (entries.Count == 0) return Head;
        _entries.Add(entries);
        _entries.Flush();                                              // 1. the entries are safe

        foreach (byte[] entry in entries) _tree.Add(Digest.OfEntry(entry));
        SignedHead head = Sign(new Head(Head.Head.Log, _tree.Size, _tree.Root()));
        _heads.Add([JsonSerializer.SerializeToUtf8Bytes(head, LogJson.Default.SignedHead)]);
        _heads.Flush();                                                // 2. the promise is safe

        return Head = head;                                            // 3. only now, somebody may see it
    }

    /// <param name="head">The head that the reader will get. It may be older than ours, if the witnesses haven't seen the newest one yet.</param>
    /// <param name="from">How many entries the reader has seen before. 0 if it's the first time.</param>
    public ProofFile Prove(WitnessedHead head, long index, long from)
    {
        long size = head.Promise.Head.Size;
        return new ProofFile(head, index, Entry(index), _tree.Inclusion(index, size), from, from == 0 ? [] : _tree.Growth(from, size));
    }

    public WitnessQuestion Question(SignedHead promise, long from) => new(promise, from, from == 0 ? [] : _tree.Growth(from, promise.Head.Size));

    private SignedHead Sign(Head head) => new(head, _key.Sign(head));

    public void Dispose()
    {
        _entries.Dispose();
        _heads.Dispose();
    }
}
```

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;
using Emberproof.Core;

namespace Emberproof;

/// <summary>Everything somebody needs to check one entry, without access to the log.</summary>
public sealed record ProofFile(WitnessedHead Witnessed, long Index, byte[] Entry, IReadOnlyList<Digest> Path, long From, IReadOnlyList<Digest> Growth)
{
    public string ToJson() => JsonSerializer.Serialize(this, LogJson.Default.ProofFile);

    /// <summary>Null if it's something else.</summary>
    public static ProofFile? Parse(string json)
    {
        try
        {
            return JsonSerializer.Deserialize(json, LogJson.Default.ProofFile);
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>What's wrong with it? Null if everything is right.</summary>
    /// <param name="seen">The newest head that this reader has accepted before.</param>
    public string? Problem(Trust trust, Head? seen)
    {
        if (trust.Problem(Witnessed) is { } problem) return problem;
        Head head = Witnessed.Promise.Head;
        if (!Proofs.IsIncluded(Digest.OfEntry(Entry), Index, head.Size, head.Root, Path)) return "this entry isn't in the log";
        if (seen is null) return null;
        if (seen.Log != head.Log) return $"the memory belongs to another log: {seen.Log}";
        if (seen.Size > head.Size) return $"this is old: we've seen {seen.Size} entries already";
        if (seen.Size != From && seen.Size != head.Size) return $"we need a proof from {seen.Size} on";
        return Proofs.IsGrown(seen.Size, seen.Root, head.Size, head.Root, seen.Size == head.Size ? [] : Growth) ? null : "THE LOG HAS CHANGED ITS PAST. Keep both files, they prove it";
    }
}

[JsonSourceGenerationOptions(WriteIndented = true, RespectNullableAnnotations = true, RespectRequiredConstructorParameters = true, Converters = [typeof(DigestJson)])]
[JsonSerializable(typeof(ProofFile))]
[JsonSerializable(typeof(Head))]
[JsonSerializable(typeof(SignedHead))]
[JsonSerializable(typeof(Trust))]
[JsonSerializable(typeof(WitnessQuestion))]
[JsonSerializable(typeof(WitnessAnswer))]
[JsonSerializable(typeof(Added))]
public sealed partial class LogJson : JsonSerializerContext;

internal sealed class DigestJson : JsonConverter<Digest>
{
    public override Digest Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options) =>
        reader.TokenType == JsonTokenType.String && Digest.TryParse(reader.GetString(), out Digest digest) ? digest : throw new JsonException("that's not a digest");

    public override void Write(Utf8JsonWriter writer, Digest value, JsonSerializerOptions options) => writer.WriteStringValue(value.ToString());
}
```
:::

:::solution Emberproof.Tests/LogServiceTests.cs and ProofFileTests.cs
```csharp
using System.Collections.Concurrent;
using System.Text;
using Emberproof.Core;
using Microsoft.AspNetCore.Builder;

namespace Emberproof.Tests;

public sealed class LogServiceTests : IDisposable
{
    private readonly SigningKey _logKey = SigningKey.Create();
    private readonly SigningKey[] _keys = [.. Enumerable.Range(0, 4).Select(_ => SigningKey.Create())];
    private readonly SimulatedDisk _logDisk = new(new Random(1));
    private readonly Witness[] _witnesses;
    private readonly Trust _trust;
    private readonly ConcurrentQueue<string> _reports = new();
    private readonly HashSet<int> _silent = [];

    public LogServiceTests()
    {
        _witnesses = [.. _keys.Select(key => new Witness(new SimulatedDisk(new Random(1)), key, "test", _logKey.Public))];
        _trust = new Trust("test", _logKey.Public, [.. _keys.Select(key => key.Public)], 3);
    }

    public void Dispose()
    {
        _logKey.Dispose();
        foreach (SigningKey key in _keys) key.Dispose();
        foreach (Witness witness in _witnesses) witness.Dispose();
    }

    private AskWitness Ask(int index) => (question, stop) =>
    {
        if (_silent.Contains(index)) throw new HttpRequestException("nobody there");
        lock (_witnesses[index]) return Task.FromResult(WitnessAnswer.Of(_witnesses[index].Ask(question)));
    };

    /// <summary>Runs a service on this disk while the test does something with it.</summary>
    private async Task WithServiceAsync(SimulatedDisk disk, Func<LogService, Task> test)
    {
        using var store = new LogStore(disk, _logKey, "test");
        var log = new LogService(store, _trust, [.. Enumerable.Range(0, 4).Select(Ask)], _reports.Enqueue);
        using var stop = new CancellationTokenSource();
        Task running = log.RunAsync(stop.Token);
        await test(log);
        await stop.CancelAsync();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => running);
    }

    private static async Task<ProofFile> WaitForAsync(LogService log, long index, long from = 0)
    {
        for (int i = 0; i < 1000; i++)
        {
            if (log.Prove(index, from) is { } proof) return ProofFile.Parse(proof.ToJson())!;
            await Task.Delay(10);
        }
        throw new TimeoutException($"nobody has witnessed entry {index}");
    }

    private static byte[] Text(string text) => Encoding.UTF8.GetBytes(text);

    [Fact]
    public Task Many_at_once_each_get_their_own_number() => WithServiceAsync(_logDisk, async log =>
    {
        long[] numbers = await Task.WhenAll(Enumerable.Range(0, 500).Select(i => log.AddAsync(Text($"entry {i}"), CancellationToken.None)));
        Assert.Equal(Enumerable.Range(0, 500).Select(i => (long)i), numbers.Order());
        for (int i = 0; i < 500; i += 50)
        {
            ProofFile proof = await WaitForAsync(log, numbers[i]);
            Assert.Null(proof.Problem(_trust, seen: null));
            Assert.Equal($"entry {i}", Encoding.UTF8.GetString(proof.Entry));
        }
    });

    [Fact]
    public Task A_reader_follows_the_log_while_it_grows() => WithServiceAsync(_logDisk, async log =>
    {
        Head? seen = null;
        for (int i = 0; i < 10; i++)
        {
            await log.AddAsync(Text($"entry {i}"), CancellationToken.None);
            ProofFile proof = await WaitForAsync(log, i, seen?.Size ?? 0);
            Assert.Null(proof.Problem(_trust, seen));
            seen = proof.Witnessed.Promise.Head;
        }
    });

    [Fact]
    public Task One_silent_witness_does_not_matter() => WithServiceAsync(_logDisk, async log =>
    {
        _silent.Add(2);
        await log.AddAsync(Text("a"), CancellationToken.None);
        Assert.Equal(3, (await WaitForAsync(log, 0)).Witnessed.Witnesses.Count);
    });

    [Fact]
    public async Task A_log_that_starts_again_with_another_story_finds_no_witnesses()
    {
        await WithServiceAsync(_logDisk, async log =>
        {
            await log.AddAsync(Text("ben opened the safe"), CancellationToken.None);
            await WaitForAsync(log, 0);
        });
        await WithServiceAsync(new SimulatedDisk(new Random(2)), async log =>
        {
            await log.AddAsync(Text("anna opened the safe"), CancellationToken.None);
            while (_reports.Count < 5) await Task.Delay(10);
            Assert.Null(log.Prove(0, 0));
        });
        Assert.Contains("witness 0: THIS LOG HAS TWO FACES, or the proof is wrong", _reports);
        Assert.Contains("1 entries: only 0 of 3 witnesses have seen this", _reports);
    }

    [Fact]
    public async Task All_of_it_over_the_network()
    {
        await using WebApplication witness = Servers.ForWitness(_witnesses[0], port: 0);
        await witness.StartAsync();
        using var http = new HttpClient();
        using var store = new LogStore(_logDisk, _logKey, "test");
        Trust one = _trust with { Needed = 1 };
        var log = new LogService(store, one, [Servers.At(http, witness.Urls.First())], _reports.Enqueue);
        await using WebApplication app = Servers.ForLog(log, port: 0);
        await app.StartAsync();
        using var stop = new CancellationTokenSource();
        Task running = log.RunAsync(stop.Token);

        using HttpResponseMessage added = await http.PostAsync($"{app.Urls.First()}/entries", new StringContent("hello"));
        Assert.Contains("\"Index\": 0", await added.Content.ReadAsStringAsync(), StringComparison.OrdinalIgnoreCase);
        await WaitForAsync(log, 0);
        ProofFile proof = ProofFile.Parse(await http.GetStringAsync($"{app.Urls.First()}/entries/0"))!;
        Assert.Null(proof.Problem(one, null));
        Assert.Equal(System.Net.HttpStatusCode.NotFound, (await http.GetAsync($"{app.Urls.First()}/entries/1")).StatusCode);
        Assert.Equal(System.Net.HttpStatusCode.RequestEntityTooLarge, (await http.PostAsync($"{app.Urls.First()}/entries", new ByteArrayContent(new byte[70_000]))).StatusCode);

        await stop.CancelAsync();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => running);
    }
}
```

```csharp
using System.Text;
using Emberproof.Core;

namespace Emberproof.Tests;

public sealed class ProofFileTests : IDisposable
{
    private readonly SigningKey _logKey = SigningKey.Create(), _witnessKey = SigningKey.Create(), _stranger = SigningKey.Create();
    private readonly LogStore _store;
    private readonly Trust _trust;

    public ProofFileTests()
    {
        _store = new LogStore(new SimulatedDisk(new Random(1)), _logKey, "test");
        _trust = new Trust("test", _logKey.Public, [_witnessKey.Public], 1);
    }

    public void Dispose()
    {
        _store.Dispose();
        _logKey.Dispose();
        _witnessKey.Dispose();
        _stranger.Dispose();
    }

    private void Add(params string[] texts) => _store.Add([.. texts.Select(Encoding.UTF8.GetBytes)]);

    private WitnessedHead Witnessed(SignedHead promise) => new(promise, [new Cosignature(_witnessKey.Public, _witnessKey.Sign(promise.Head, Role.Witness))]);

    private ProofFile Prove(long index, long from) => ProofFile.Parse(_store.Prove(Witnessed(_store.Head), index, from).ToJson())!;

    [Fact]
    public void Somebody_without_the_log_can_check_it()
    {
        Add("a", "b", "c");
        ProofFile first = Prove(index: 1, from: 0);
        Assert.Null(first.Problem(_trust, seen: null));
        Head seen = first.Witnessed.Promise.Head;

        Add("d", "e");
        ProofFile second = Prove(index: 4, from: 3);
        Assert.Null(second.Problem(_trust, seen));
        Assert.Equal("this is old: we've seen 5 entries already", first.Problem(_trust, second.Witnessed.Promise.Head));
        Assert.Equal("we need a proof from 3 on", Prove(4, from: 2).Problem(_trust, seen));
        Assert.StartsWith("the memory belongs to another log", second.Problem(_trust, seen with { Log = "other" }), StringComparison.Ordinal);
        Assert.StartsWith("THE LOG HAS CHANGED ITS PAST", second.Problem(_trust, seen with { Root = Digest.OfEntry("x"u8) }), StringComparison.Ordinal);
    }

    [Fact]
    public void Each_lie_is_found()
    {
        Add("a", "b", "c");
        ProofFile proof = Prove(1, 0);
        SignedHead promise = proof.Witnessed.Promise;
        Head head = promise.Head;
        string? Lie(SignedHead other) => (proof with { Witnessed = Witnessed(other) }).Problem(_trust, null);

        Assert.Equal("this entry isn't in the log", (proof with { Entry = "x"u8.ToArray() }).Problem(_trust, null));
        Assert.Equal("this entry isn't in the log", (proof with { Index = 0 }).Problem(_trust, null));
        Assert.Equal("the log hasn't signed this", Lie(promise with { Head = head with { Size = 4 } }));
        Assert.Equal("the log hasn't signed this", Lie(new SignedHead(head, _stranger.Sign(head))));
        Assert.Equal("this is another log: other", Lie(promise with { Head = head with { Log = "other" } }));
        Assert.Equal("only 0 of 1 witnesses have seen this", (proof with { Witnessed = new WitnessedHead(promise, []) }).Problem(_trust, null));
        Assert.Equal("the log hasn't signed this", proof.Problem(_trust with { Log = new PublicKey("no key at all") }, null));
    }

    [Theory]
    [InlineData("")]
    [InlineData("null")]
    [InlineData("{}")]
    [InlineData("""{"Witnessed":null,"Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    [InlineData("""{"Witnessed":{"Promise":{"Head":{"Log":"a","Size":1,"Root":"zz"},"Signature":""},"Witnesses":[]},"Index":0,"Entry":"","Path":[],"From":0,"Growth":[]}""")]
    public void What_is_no_proof_is_null(string json) => Assert.Null(ProofFile.Parse(json));
}
```
:::

> [!NOTE]
> All of this was tried on Linux, with five programs on one computer. A real log would need HTTPS in front of it, and witnesses that belong to others.

## Self-check

> [!CHECK]
> - What's the difference between safety and liveness?
> - Why do all witnesses get the same head in a round?
> - Why does the service stop when the disk throws an exception?
> - Why did all tests pass although the shipped program was broken?
> - What can Ben still do, even with this log?

## Checkpoint

That's the whole track. You began with a scanner that reads files, went on with a service that never forgets a message, built a web server from bare sockets, and ended with a system that holds although its own operator is cheating.

The languages and libraries will change. What stays is the way you worked: say what you promise, find out how it breaks, measure instead of guessing, and don't believe your own program until something that isn't you has tried to prove it wrong.

Now build something of your own. You know how to begin: write down in one sentence what it promises.
