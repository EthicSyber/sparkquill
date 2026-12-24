---
title: "F3.4: Measure, then make it fast"
group: "Level 3: Engine (hearthserve)"
summary: Write a tool that measures, let a profiler say where the time goes, and make the server faster in three steps, each with a number before and after.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, performance]
---
## What you'll build

The same server, but faster. More important than the speed is the way there: a tool that measures, a guess, a change, and the number again.

```text
$ dotnet run tools/load.cs -- \
    8080 /small.txt 64 5 4711
58449 per second, the server worked 30.8 µs for each
half within 0.93 ms, 99% within 3.88 ms,
slowest 40.89 ms
```

## What you'll learn

- What to measure, and what an average hides
- Reading a profile
- Why small writes can be 200 times slower
- A cache that can be wrong for one second, on purpose
- Memory you don't use needn't be cleaned up
- A test that notices when the server gets slower

## Break it: one line less

In `Server.cs` there's a line that nobody has asked about yet:

```csharp
socket.NoDelay = true;
```

Delete it. All tests still pass. Now one visitor asks for a small file, again and again:

```text
             per second     half
with it            6169   0.14 ms
without it           23  43.97 ms
```

**From 6,169 to 23**, and the computer is bored all that time. No profiler will show you a slow method, since nothing is slow. Everybody is waiting:

- We send the head, and right after it the file. Two small packets.
- The system wants to be thrifty (Nagle's algorithm). It sends the first one, and holds back the second until the other side has confirmed the first.
- The other side is thrifty too. It waits about 40 ms before it confirms, hoping to send the confirmation along with something else.

Both rules were invented in the 1980s, and both make sense alone. Together, they wait for each other. If you ever measure 40 ms and can't explain it, think of this.

Put the line back. But remember the cause: **two small writes where one would do**. We'll come back to that.

## Step 1: a tool that measures

```csharp
#:property PublishAot=false
#:property Configuration=Release
using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;

// Asks for one address again and again, on several connections:
//   dotnet run tools/load.cs -- 8080 /index.html 64 5 1234      (port, target, connections, seconds, the server's process id)
int port = int.Parse(args[0], CultureInfo.InvariantCulture);
int connections = int.Parse(args[2], CultureInfo.InvariantCulture);
double seconds = double.Parse(args[3], CultureInfo.InvariantCulture);
byte[] request = Encoding.ASCII.GetBytes($"GET {args[1]} HTTP/1.1\r\nHost: 127.0.0.1\r\nAccept: */*\r\nUser-Agent: load\r\n\r\n");

using Process server = Process.GetProcessById(int.Parse(args[4], CultureInfo.InvariantCulture));
long warm = Stopwatch.GetTimestamp() + Stopwatch.Frequency;      // the first second doesn't count
long end = warm + (long)(seconds * Stopwatch.Frequency);
Task<List<long>[]> asking = Task.WhenAll(Enumerable.Range(0, connections).Select(_ => Task.Run(AskAsync)));
await Task.Delay(1000);
TimeSpan before = server.TotalProcessorTime;
await Task.Delay(TimeSpan.FromSeconds(seconds));
server.Refresh();
TimeSpan work = server.TotalProcessorTime - before;
List<long>[] all = await asking;

long[] times = [.. all.SelectMany(times => times).Order()];
if (times.Length == 0) throw new InvalidOperationException("not a single answer");
Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"{times.Length / seconds:0} per second, the server worked {work.TotalMicroseconds / times.Length:0.0} µs for each"));
Console.WriteLine(string.Create(CultureInfo.InvariantCulture, $"half within {Ms(0.5)}, 99% within {Ms(0.99)}, slowest {Ms(1)}"));

string Ms(double part) => (times[(int)((times.Length - 1) * part)] * 1000.0 / Stopwatch.Frequency).ToString("0.00", CultureInfo.InvariantCulture) + " ms";

async Task<List<long>> AskAsync()
{
    using var socket = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true };
    await socket.ConnectAsync(IPAddress.Loopback, port);
    var buffer = new byte[256 * 1024];
    var mine = new List<long>();
    int expected = 0;      // all answers are equally long, so we only look closely at the first one
    while (true)
    {
        long start = Stopwatch.GetTimestamp();
        if (start > end) return mine;
        await socket.SendAsync(request);
        int got = 0;
        do
        {
            int count = await socket.ReceiveAsync(buffer.AsMemory(got % buffer.Length));
            if (count == 0) throw new IOException("the server closed the connection");
            got += count;
            if (expected == 0) expected = LengthOf(buffer.AsSpan(0, got));
        }
        while (expected == 0 || got < expected);
        if (start > warm) mine.Add(Stopwatch.GetTimestamp() - start);
    }
}

// The head and the body together. 0 if the head isn't complete yet.
static int LengthOf(ReadOnlySpan<byte> bytes)
{
    int head = bytes.IndexOf("\r\n\r\n"u8);
    if (head < 0) return 0;
    string text = Encoding.ASCII.GetString(bytes[..head]);
    if (!text.StartsWith("HTTP/1.1 200", StringComparison.Ordinal)) throw new IOException(text);
    string line = text.Split("\r\n").Single(line => line.StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase));
    return head + 4 + int.Parse(line.AsSpan(15), NumberStyles.AllowLeadingWhite, CultureInfo.InvariantCulture);
}
```

It opens many connections, and on each it asks, waits for the whole answer, and asks again. Three decisions matter more than the rest:

**The first second doesn't count.** .NET translates a method when it's first used, and translates the busy ones again, better. Measuring the start means measuring the compiler.

**No average.** It prints the middle one, and the one that 99% are faster than. If 99 answers take 1 ms and one takes a second, the average is 11 ms, and nobody has ever seen an answer that took 11 ms.

**The server's own work.** The tool and the server share one computer, so "per second" depends on both. The time that the server's processor cores were busy tells you more, and it's much steadier.

Always measure a program that was built for it, and not with `dotnet run`:

```console
$ dotnet publish Hearthserve -c Release -o out
$ out/hearthserve site &
[1] 4711
```

For the tests I used a file of 600 bytes and one of 100,000, and 64 connections. Before any change, on a computer with four cores:

```text
            per second  work each
small.txt        38052    60.3 µs
big.bin          27638    72.2 µs
```

Your numbers will be different, and mine were too: on a busier day, the same program did 25,000. So compare only what you've measured one right after the other.

## Step 2: ask, don't guess

60 µs for 600 bytes. Where do they go? On Linux, `strace -c` counts what a program wants from the system. For about 5,000 requests:

```text
fstat    15097   openat    5052
sendto   10054   readlink  5041
flock    10054   pread64   5033
recvfrom  5947   stat      5030
close     5077   lstat     5027
```

That's an eye-opener. For **each** request, there are three `fstat`, two `sendto`, two `flock`, and one each of open, close, read and some more. Nearly all of it is the same file, looked up and opened again.

On any system, `dotnet-trace` shows the same from the inside:

```console
$ dotnet tool install -g dotnet-trace
$ dotnet-trace collect -p 4711 --duration 00:00:05
$ dotnet-trace report FILE.nettrace topN -n 30
```

At the top, there's only waiting. Below that are `Send`, `LStat`, `Open` and the timers. No method of ours is among the first twenty. It would have been a waste of time to polish the parser.

## Step 3: one write instead of two

```csharp
// The head and the beginning of the content travel together. For most answers, that's one call to the system.
private async Task SendAsync(Response response, bool keepsOpen, bool withContent)
{
    int waiting = response.WriteHead(_out, keepsOpen, _clock.GetUtcNow());      // so many bytes in _out aren't sent yet
    if (withContent)
    {
        await foreach (ReadOnlyMemory<byte> piece in response.Content.PiecesAsync())
        {
            if (piece.Length <= _out.Length - waiting)
            {
                piece.CopyTo(_out.AsMemory(waiting));
                waiting += piece.Length;
                continue;
            }
            if (waiting > 0) await WriteAsync(_out.AsMemory(0, waiting));
            waiting = 0;
            await WriteAsync(piece);
        }
    }
    if (waiting > 0) await WriteAsync(_out.AsMemory(0, waiting));
}
```

The head is written into a buffer, and if the first piece of the file still fits behind it, both leave together. One `sendto` less for each small file.

And the gain? `38,052` became `38,992`, and the work stayed at `60.3 µs`. That's nothing, or at least nothing I can tell from noise. I kept the change for another reason: our answers can't run into the 40 ms trap any more, even if somebody removes that line again.

## Step 4: remember small files

```csharp
using System.Collections.Concurrent;

namespace Hearthserve;

/// <summary>A small file in memory, with everything we need to answer.</summary>
public sealed record CachedFile(string Path, byte[] Bytes, string Tag, DateTimeOffset Changed, long CheckedAt);

/// <summary>Keeps small files for one second. Then somebody has to look at the disk again.</summary>
public sealed class FileCache(TimeProvider clock)
{
    public const int LargestFile = 64 * 1024;
    private const long MostBytes = 64 * 1024 * 1024;
    private static readonly TimeSpan Fresh = TimeSpan.FromSeconds(1);

    // The key is the name of a file that exists. Never what a visitor typed: they could type something new each time.
    private readonly ConcurrentDictionary<string, CachedFile> _files = new(StringComparer.Ordinal);
    private long _bytes;

    public CachedFile? Find(string name) => _files.TryGetValue(name, out CachedFile? file) && clock.GetElapsedTime(file.CheckedAt) < Fresh ? file : null;

    public void Add(string name, string path, byte[] bytes, string tag, DateTimeOffset changed)
    {
        long before = _files.TryGetValue(name, out CachedFile? old) ? old.Bytes.Length : 0;
        if (Interlocked.Read(ref _bytes) + bytes.Length - before > MostBytes)
        {
            _files.Clear();      // simple, and rare. A second later, the popular files are back
            Interlocked.Exchange(ref _bytes, 0);
            before = 0;
        }
        _files[name] = new CachedFile(path, bytes, tag, changed, clock.GetTimestamp());
        Interlocked.Add(ref _bytes, bytes.Length - before);
    }
}
```

A small file stays in memory, together with its ETag. That saves the search for links, the opening, the reading and the closing.

```text
            per second  work each
before           38992    60.3 µs
with cache       57153    33.2 µs
```

A cache is always a trade. What do we give away? **For up to one second, we may send an old version.** One of our own tests noticed it at once. It changes a file and expects the new text. It now sets the clock forward by a second first, and that says clearly what we promise.

Why a second, and not a minute? At 50,000 requests per second, a second saves 49,999 of 50,000 looks at the disk. A minute would save hardly more, and you'd curse it each time you change your page.

Two decisions about safety:

- The key is the name of a file **that exists**. If it were whatever visitors type, somebody could fill the memory with addresses they make up.
- There's a limit of 64 MB. When it's reached, everything is thrown away. That's crude, but it's three lines, it happens rarely, and it can't be wrong in complicated ways.

## Step 5: less to clean up

.NET cleans up memory by itself. But what's thrown away must be found and cleaned, and that takes time. So how much do we use for each request? A test can say it:

```csharp
/// <summary>Memory for each request must be cleaned up again later. If this number grows, the server gets slower.</summary>
[Fact]
public async Task A_request_for_a_small_file_needs_little_memory()
{
    string folder = Directory.CreateTempSubdirectory("hearthserve").FullName;
    await File.WriteAllTextAsync(Path.Join(folder, "small.txt"), new string('x', 600));
    using var stop = new CancellationTokenSource();
    using var server = new Server(new IPEndPoint(IPAddress.Loopback, 0), new FileServer(folder).HandleAsync);
    IPEndPoint address = server.Start();
    Task running = server.RunAsync(stop.Token);

    using (var client = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true })
    {
        client.Connect(address);
        byte[] request = Encoding.ASCII.GetBytes("GET /small.txt HTTP/1.1\r\nHost: 127.0.0.1\r\nAccept: */*\r\nUser-Agent: test\r\n\r\n"), answer = new byte[8192];
        for (int i = 0; i < 500; i++) Ask(client, request, answer);

        const int Requests = 5000;
        long before = GC.GetTotalAllocatedBytes(precise: true);
        for (int i = 0; i < Requests; i++) Ask(client, request, answer);
        long each = (GC.GetTotalAllocatedBytes(precise: true) - before) / Requests;
        output.WriteLine($"{each} bytes for each request");
        Assert.InRange(each, 1, 4000);
    }
    await stop.CancelAsync();
    await running;
    Directory.Delete(folder, recursive: true);
}
```

```text
bytes for each request
F3.3         6079
with cache   4532
now          2834
```

Where does the last step come from? Three habits that are fine elsewhere, but not 50,000 times per second:

- The head was built as text, turned into a string, and that into bytes. `HeadWriter` writes straight into the bytes that will be sent:

```csharp
public void Add(ReadOnlySpan<byte> bytes)
{
    if (bytes.Length > _target.Length - Length) throw TooLong();
    bytes.CopyTo(_target[Length..]);
    Length += bytes.Length;
}
```

- For each request, a new "stop or too late" signal was linked together. Now there's one for the whole connection.
- `headers.Any(...)` and `Count(...)` are short, and create a helper object with each call. A `foreach` doesn't.

```text
            per second  work each
before           57153    33.2 µs
now              58949    30.9 µs
```

It's a small gain, and the code got a little longer. Here it's worth it, because each request runs through these lines. In a program that starts once a day, `Any` would be the better choice.

The test stays. If somebody adds a line that wastes 5 KB per request, it fails with a number. That's better than somebody feeling next spring that "it used to be faster".

## Step 6: know when to stop

The big file didn't change at all: 27,638 before, and 27,751 now. All the time goes into moving 100,000 bytes, and none of our changes touched that. **A change only helps where the time is spent.**

And compared with others? This is Kestrel, the server inside ASP.NET, with its file handler:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
#:property Configuration=Release
using Microsoft.Extensions.FileProviders;

WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
builder.Logging.ClearProviders();
WebApplication app = builder.Build();
app.UseStaticFiles(new StaticFileOptions { FileProvider = new PhysicalFileProvider(Path.GetFullPath(args[0])) });
app.Run("http://127.0.0.1:8082");
```

```text
             hearthserve   Kestrel
small.txt          58949     38215
big.bin            27751     21944
```

Before you frame this: Kestrel looks at the disk for each request, exactly like our server did an hour ago. And then we had the same speed, 38,052 and 38,215. It also speaks HTTP/2 and HTTP/3, and has a hundred features that ours doesn't. What the numbers say is: our server is **in the same class**. What they don't say is that it's better.

## Practice

**1.** The slowest answer took 41 ms, although half of them were done within 1 ms. What could that be?

:::answer
Anything that happens rarely. The garbage collection stops all threads for a moment. The system gives the processor to another program. The cache runs out, and somebody has to go to the disk. With 64 connections on four cores, some requests also simply wait for their turn.

That's why the 99% are more useful than the slowest one. A single number at the end depends on luck.
:::

**2.** How often did .NET clean up, and for how long did the server stand still? Print both when it stops.

:::hint
`GC.CollectionCount(0)` and `GC.GetTotalPauseDuration()`.
:::

:::solution
At the end of `Program.cs`, after `RunAsync`:

```csharp
int times = GC.CollectionCount(0);
double pauses = GC.GetTotalPauseDuration().TotalMilliseconds;
Console.WriteLine(
    $"cleaned up {times} times, {pauses:0} ms of standing still");
```

After more than 300,000 requests, I got 5 times and 51 ms. That's about 10 ms each, and a likely reason for some of the slowest answers.
:::

**3.** A colleague suggests keeping all files in the cache, not only small ones. What do you say?

:::answer
"What does the measurement say?" For a file of 100,000 bytes, opening and searching is a small part of the 72 µs. Most of it is moving bytes, and a cache doesn't change that. In return, three videos would fill the 64 MB and throw out all the small files that profit the most. The system already keeps files in memory that are read often, by the way.
:::

## The files

:::solution Hearthserve/HeadWriter.cs, Messages.cs and Content.cs
```csharp
using System.Globalization;
using System.Text;

namespace Hearthserve;

/// <summary>Writes the head of an answer straight into the bytes that will be sent. It makes no strings on the way.</summary>
public ref struct HeadWriter(Span<byte> target)
{
    private readonly Span<byte> _target = target;

    public int Length { get; private set; }

    public void Add(ReadOnlySpan<byte> bytes)
    {
        if (bytes.Length > _target.Length - Length) throw TooLong();
        bytes.CopyTo(_target[Length..]);
        Length += bytes.Length;
    }

    public void Add(string text)
    {
        if (!Encoding.Latin1.TryGetBytes(text, _target[Length..], out int count)) throw TooLong();
        Length += count;
    }

    public void Add<T>(T value, string? format = null) where T : IUtf8SpanFormattable
    {
        if (!value.TryFormat(_target[Length..], out int count, format, CultureInfo.InvariantCulture)) throw TooLong();
        Length += count;
    }

    private static InvalidOperationException TooLong() => new("the head of this answer is too long");
}
```

```csharp
using System.Buffers;
using Hearthserve.Core;

namespace Hearthserve;

public sealed record Request(RequestHead Head, RequestBody Body);

public sealed class Response(int status, string text = "")
{
    private static readonly SearchValues<char> NotInHeaders = SearchValues.Create("\r\n\0");

    public int Status => status;
    public Content Content { get; init; } = new MemoryContent(text);
    public List<Header> Headers { get; } = new(8);

    /// <summary>A line break in a value would start a new header, or a whole new answer.</summary>
    public Response With(string name, string value)
    {
        if (name.AsSpan().ContainsAny(NotInHeaders) || value.AsSpan().ContainsAny(NotInHeaders)) throw new ArgumentException("a header can't have a line break", nameof(value));
        Headers.Add(new Header(name, value));
        return this;
    }

    /// <summary>Writes the head into this memory, and says how long it is.</summary>
    public int WriteHead(Span<byte> target, bool keepsOpen, DateTimeOffset now)
    {
        var head = new HeadWriter(target);
        head.Add("HTTP/1.1 "u8);
        head.Add(status);
        head.Add(" "u8);
        head.Add(ReasonPhrases.Get(status));
        head.Add("\r\nDate: "u8);
        head.Add(now, "R");
        head.Add("\r\n"u8);
        foreach (Header header in Headers)
        {
            head.Add(header.Name);
            head.Add(": "u8);
            head.Add(header.Value);
            head.Add("\r\n"u8);
        }
        if (status != 304)
        {
            head.Add("Content-Length: "u8);
            head.Add(Content.Length);
            head.Add("\r\n"u8);
        }
        if (!keepsOpen) head.Add("Connection: close\r\n"u8);
        head.Add("\r\n"u8);
        return head.Length;
    }
}

public delegate Task<Response> Handler(Request request, CancellationToken stop);
```

```csharp
using System.Text;
using Microsoft.Win32.SafeHandles;

namespace Hearthserve;

/// <summary>What comes after the head of an answer.</summary>
public abstract class Content : IDisposable
{
    public abstract long Length { get; }

    /// <summary>Gives the bytes piece by piece. The next piece is only read when the last one is sent.</summary>
    public abstract IAsyncEnumerable<ReadOnlyMemory<byte>> PiecesAsync();

    public virtual void Dispose() => GC.SuppressFinalize(this);
}

public sealed class MemoryContent(ReadOnlyMemory<byte> bytes) : Content
{
    public MemoryContent(string text) : this(Encoding.UTF8.GetBytes(text))
    {
    }

    public override long Length => bytes.Length;

    public override async IAsyncEnumerable<ReadOnlyMemory<byte>> PiecesAsync()
    {
        if (bytes.Length > 0) yield return bytes;
        await Task.CompletedTask;
    }
}

/// <summary>A file, or a part of one. It's never in memory as a whole.</summary>
public sealed class FileContent(SafeFileHandle file, long first, long length) : Content
{
    private const int PieceSize = 64 * 1024;

    public override long Length => length;

    public override async IAsyncEnumerable<ReadOnlyMemory<byte>> PiecesAsync()
    {
        var buffer = new byte[Math.Min(PieceSize, length)];
        for (long sent = 0; sent < length;)
        {
            int count = await RandomAccess.ReadAsync(file, buffer.AsMemory(0, (int)Math.Min(buffer.Length, length - sent)), first + sent);
            if (count == 0) throw new IOException("the file got shorter while we were sending it");
            yield return buffer.AsMemory(0, count);
            sent += count;
        }
    }

    public override void Dispose()
    {
        file.Dispose();
        base.Dispose();
    }
}
```
:::

:::solution Hearthserve/Connection.cs (changed)
```csharp
using System.Net.Sockets;
using Hearthserve.Core;

namespace Hearthserve;

/// <summary>One connection, and all the requests that come through it, one after the other.</summary>
public sealed class Connection : IDisposable
{
    private readonly Socket _socket;
    private readonly NetworkStream _stream;
    private readonly ByteReader _reader;
    private readonly Handler _handler;
    private readonly Limits _limits;
    private readonly TimeProvider _clock;
    private readonly CancellationToken _stop;
    private readonly CancellationTokenSource _tooLong;             // one alarm clock, set again for each step
    private readonly CancellationTokenSource _stopOrTooLong;
    private readonly byte[] _out = new byte[16 * 1024];

    public Connection(Socket socket, Handler handler, Limits limits, TimeProvider clock, CancellationToken stop)
    {
        (_socket, _handler, _limits, _clock, _stop) = (socket, handler, limits, clock, stop);
        _stream = new NetworkStream(socket, ownsSocket: true);
        _reader = new ByteReader(_stream);
        _tooLong = new CancellationTokenSource(Timeout.InfiniteTimeSpan, clock);
        _stopOrTooLong = CancellationTokenSource.CreateLinkedTokenSource(stop, _tooLong.Token);
    }

    public async Task RunAsync()
    {
        try
        {
            while (await WaitForRequestAsync() && await ServeOneAsync()) { }
            await SayGoodbyeAsync();
        }
        catch (Exception problem) when (problem is IOException or SocketException or OperationCanceledException)
        {
            // The other side is gone, or it was too slow even for our answer.
        }
    }

    // Between two requests we may be stopped at any time. Nobody is waiting for anything.
    private async Task<bool> WaitForRequestAsync()
    {
        if (_reader.HasBytes) return true;
        _tooLong.CancelAfter(_limits.Idle);
        try
        {
            return await _reader.WaitForBytesAsync(_stopOrTooLong.Token);
        }
        catch (OperationCanceledException) when (_stop.IsCancellationRequested)
        {
            return false;
        }
    }

    /// <summary>True if the connection can be used for another request.</summary>
    private async Task<bool> ServeOneAsync()
    {
        Response response;
        bool keepsOpen = false, isHeadRequest = false;
        try
        {
            _tooLong.CancelAfter(_limits.Head);
            RequestHead head = await _reader.ReadHeadAsync(_tooLong.Token) ?? throw new BadRequestException(400, "there's no request");
            isHeadRequest = head.Method == "HEAD";

            BodyLength length = Framing.Of(head);
            if (length is Refused refused) throw new BadRequestException(refused.Status, refused.Reason);
            bool waitsForUs = string.Equals(head["Expect"], "100-continue", StringComparison.OrdinalIgnoreCase);
            var body = new RequestBody(_reader, length, new Pace(_tooLong, _limits, _clock), waitsForUs ? ContinueAsync : null);

            response = await HandleAsync(new Request(head, body));
            keepsOpen = head.MinorVersion >= 1 && !WantsClose(head) && !_stop.IsCancellationRequested && await body.SkipRestAsync(_limits.LeftoverBody);
        }
        catch (BadRequestException problem)
        {
            response = new Response(problem.Status, problem.Message + "\n");
        }
        catch (OperationCanceledException) when (_tooLong.IsCancellationRequested)
        {
            return await SendTooSlowAsync();
        }

        using Content content = response.Content;
        await SendAsync(response, keepsOpen, withContent: !isHeadRequest);
        return keepsOpen;
    }

    private async Task<Response> HandleAsync(Request request)
    {
        try
        {
            _tooLong.CancelAfter(Timeout.InfiniteTimeSpan);      // the handler may take its time
            return await _handler(request, _tooLong.Token);
        }
        catch (Exception problem) when (problem is not (IOException or OperationCanceledException))
        {
            Console.Error.WriteLine($"{request.Head.Method} {request.Head.Target}: {problem}");
            return new Response(500, "something went wrong here\n");      // what exactly is none of the visitor's business
        }
    }

    // The alarm has rung, so we need a new one for this last answer.
    private async Task<bool> SendTooSlowAsync()
    {
        using var last = new CancellationTokenSource(_limits.Write, _clock);
        var response = new Response(408, "that took too long\n");
        int length = response.WriteHead(_out, keepsOpen: false, _clock.GetUtcNow());
        await _stream.WriteAsync(_out.AsMemory(0, length), last.Token);
        await foreach (ReadOnlyMemory<byte> piece in response.Content.PiecesAsync()) await _stream.WriteAsync(piece, last.Token);
        return false;
    }

    private Task ContinueAsync() => WriteAsync("HTTP/1.1 100 Continue\r\n\r\n"u8.ToArray());

    // The head and the beginning of the content travel together. For most answers, that's one call to the system.
    private async Task SendAsync(Response response, bool keepsOpen, bool withContent)
    {
        int waiting = response.WriteHead(_out, keepsOpen, _clock.GetUtcNow());      // so many bytes in _out aren't sent yet
        if (withContent)
        {
            await foreach (ReadOnlyMemory<byte> piece in response.Content.PiecesAsync())
            {
                if (piece.Length <= _out.Length - waiting)
                {
                    piece.CopyTo(_out.AsMemory(waiting));
                    waiting += piece.Length;
                    continue;
                }
                if (waiting > 0) await WriteAsync(_out.AsMemory(0, waiting));
                waiting = 0;
                await WriteAsync(piece);
            }
        }
        if (waiting > 0) await WriteAsync(_out.AsMemory(0, waiting));
    }

    private async Task WriteAsync(ReadOnlyMemory<byte> bytes)
    {
        _tooLong.CancelAfter(_limits.Write);
        await _stream.WriteAsync(bytes, _tooLong.Token);
    }

    private static bool WantsClose(RequestHead head)
    {
        foreach (Header header in head.Headers)
        {
            if (header.Name.Equals("Connection", StringComparison.OrdinalIgnoreCase)
                && header.Value.Split(',', StringSplitOptions.TrimEntries).Contains("close", StringComparer.OrdinalIgnoreCase)) return true;
        }
        return false;
    }

    // If we just closed while the client is still sending, its system would throw our answer away.
    // So we say "that's all from us", and listen for a moment.
    private async Task SayGoodbyeAsync()
    {
        _socket.Shutdown(SocketShutdown.Send);
        using var moment = new CancellationTokenSource(TimeSpan.FromSeconds(2), _clock);
        var ignored = new byte[8192];
        while (await _stream.ReadAsync(ignored, moment.Token) > 0) { }
    }

    public void Dispose()
    {
        _stopOrTooLong.Dispose();
        _tooLong.Dispose();
        _stream.Dispose();
    }
}
```
:::

:::solution Hearthserve/FileServer.cs (changed)
```csharp
using System.Globalization;
using Hearthserve.Core;
using Microsoft.Win32.SafeHandles;

namespace Hearthserve;

/// <summary>Answers with the files of one folder.</summary>
public sealed class FileServer(string root, TimeProvider? clock = null)
{
    private static readonly Dictionary<string, string> Types = new(StringComparer.OrdinalIgnoreCase)
    {
        [".html"] = "text/html; charset=utf-8", [".css"] = "text/css; charset=utf-8", [".js"] = "text/javascript; charset=utf-8",
        [".json"] = "application/json", [".txt"] = "text/plain; charset=utf-8", [".svg"] = "image/svg+xml", [".png"] = "image/png",
        [".jpg"] = "image/jpeg", [".webp"] = "image/webp", [".ico"] = "image/x-icon", [".woff2"] = "font/woff2", [".pdf"] = "application/pdf", [".mp4"] = "video/mp4",
    };

    private readonly string _root = Path.GetFullPath(root);
    private readonly FileCache _cache = new(clock ?? TimeProvider.System);

    public Task<Response> HandleAsync(Request request, CancellationToken stop) => Task.FromResult(Handle(request.Head));

    private Response Handle(RequestHead head)
    {
        if (head.Method is not ("GET" or "HEAD")) return new Response(405, "only GET and HEAD are possible here\n").With("Allow", "GET, HEAD");
        if (SafePath.Parts(head.Target) is not { } parts) return NotFound();
        if (parts[^1] == "") parts = [.. parts.SkipLast(1), "index.html"];

        string name = string.Join('/', parts);
        if (_cache.Find(name) is { } known) return Answer(head, known.Path, known.Tag, known.Changed, known.Bytes.Length, (first, length) => new MemoryContent(known.Bytes.AsMemory((int)first, (int)length)));

        if (Find(parts) is not { } path) return NotFound();
        if (Directory.Exists(path))
        {
            // Without the slash at the end, the links on the page would lead to the wrong folder.
            return new Response(301).With("Location", head.Target.Split('?')[0] + "/");
        }
        try
        {
            return Send(head, name, path);
        }
        catch (Exception problem) when (problem is FileNotFoundException or DirectoryNotFoundException or UnauthorizedAccessException)
        {
            return NotFound();      // the same answer, so that nobody learns which files exist
        }
    }

    // Goes down one folder at a time. A link could lead anywhere, so we don't follow any.
    private string? Find(IReadOnlyList<string> parts)
    {
        string path = _root;
        foreach (string part in parts)
        {
            path = Path.Join(path, part);
            var info = new FileInfo(path);
            if (info.Attributes == (FileAttributes)(-1) || info.LinkTarget is not null) return null;      // -1: there's nothing
        }
        return path;
    }

    private Response Send(RequestHead head, string name, string path)
    {
        SafeFileHandle file = File.OpenHandle(path, options: FileOptions.SequentialScan);
        bool isInUse = false;
        try
        {
            long size = RandomAccess.GetLength(file);
            DateTimeOffset changed = File.GetLastWriteTimeUtc(file);
            string tag = string.Create(CultureInfo.InvariantCulture, $"\"{changed.Ticks:x}-{size:x}\"");

            if (size <= FileCache.LargestFile)
            {
                var bytes = new byte[size];
                if (RandomAccess.Read(file, bytes, 0) != size) throw new IOException("the file got shorter while we were reading it");
                _cache.Add(name, path, bytes, tag, changed);
                return Answer(head, path, tag, changed, size, (first, length) => new MemoryContent(bytes.AsMemory((int)first, (int)length)));
            }
            return Answer(head, path, tag, changed, size, (first, length) =>
            {
                isInUse = true;      // now the answer closes the file
                return new FileContent(file, first, length);
            });
        }
        finally
        {
            if (!isInUse) file.Dispose();
        }
    }

    private static Response Answer(RequestHead head, string path, string tag, DateTimeOffset changed, long size, Func<long, long, Content> open)
    {
        if (IsKnown(head, tag, changed)) return Describe(new Response(304), path, tag, changed);

        RangeResult range = head["If-Range"] is { } expected && expected != tag ? new Whole() : ByteRange.Of(head["Range"], size);
        Response response = range switch
        {
            OutOfRange => new Response(416).With("Content-Range", $"bytes */{size}"),
            Part part => new Response(206) { Content = open(part.First, part.Length) }.With("Content-Range", $"bytes {part.First}-{part.First + part.Length - 1}/{size}"),
            Whole => new Response(200) { Content = open(0, size) },
        };
        return Describe(response, path, tag, changed);
    }

    private static Response Describe(Response response, string path, string tag, DateTimeOffset changed) => response
        .With("ETag", tag)
        .With("Last-Modified", changed.ToString("R"))
        .With("Accept-Ranges", "bytes")
        .With("Cache-Control", "no-cache")                      // keep it, but ask each time whether it's still right
        .With("X-Content-Type-Options", "nosniff")              // the browser mustn't guess
        .With("Content-Type", Types.GetValueOrDefault(Path.GetExtension(path), "application/octet-stream"));

    // Does the client have this version already?
    private static bool IsKnown(RequestHead head, string tag, DateTimeOffset changed)
    {
        if (head["If-None-Match"] is { } tags) return tags == "*" || tags.Split(',', StringSplitOptions.TrimEntries).Any(known => known == tag || known == "W/" + tag);
        return DateTimeOffset.TryParseExact(head["If-Modified-Since"], "R", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTimeOffset since)
            && changed.ToUnixTimeSeconds() <= since.ToUnixTimeSeconds();
    }

    private static Response NotFound() => new Response(404, "there's nothing here\n").With("Content-Type", "text/plain; charset=utf-8");
}
```
:::

:::solution Hearthserve.Core/RequestHead.cs and RequestParser.cs (changed)
```csharp
namespace Hearthserve.Core;

public readonly record struct Header(string Name, string Value);

/// <summary>The first part of a request: everything before the empty line.</summary>
public sealed record RequestHead(string Method, string Target, int MinorVersion, List<Header> Headers)
{
    /// <summary>The value of a header that may only be there once. Null if it's missing.</summary>
    public string? this[string name]
    {
        get
        {
            foreach (Header header in Headers)
            {
                if (header.Name.Equals(name, StringComparison.OrdinalIgnoreCase)) return header.Value;
            }
            return null;
        }
    }

    public int Count(string name)
    {
        int count = 0;
        foreach (Header header in Headers)
        {
            if (header.Name.Equals(name, StringComparison.OrdinalIgnoreCase)) count++;
        }
        return count;
    }
}

/// <summary>The bytes so far are fine, but the empty line hasn't come yet.</summary>
public sealed record Incomplete;

/// <param name="Length">So many bytes belong to the head. What comes after them is the body, or the next request.</param>
public sealed record Complete(RequestHead Head, int Length);

/// <summary>This will never be a request, whatever comes next.</summary>
public sealed record Refused(int Status, string Reason);

public union ParseResult(Incomplete, Complete, Refused);
```

```csharp
using System.Buffers;
using System.Text;

namespace Hearthserve.Core;

/// <summary>Reads the head of a request exactly as RFC 9112 describes it, and nothing else.</summary>
public static class RequestParser
{
    public const int MaxHead = 16 * 1024;
    public const int MaxHeaders = 100;

    // "token" in the RFC. Header names and methods are made of these.
    private static readonly SearchValues<byte> Token = SearchValues.Create("!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"u8);
    private static readonly SearchValues<byte> Visible = SearchValues.Create([.. Enumerable.Range(0x21, 0x7E - 0x21 + 1).Select(value => (byte)value)]);

    // Everything but control characters. A tab is allowed, and so are bytes over 127, though nobody knows their meaning.
    private static readonly SearchValues<byte> InValue = SearchValues.Create([(byte)'\t', .. Enumerable.Range(0x20, 0xFF - 0x20 + 1).Where(value => value != 0x7F).Select(value => (byte)value)]);

    public static ParseResult Parse(ReadOnlySpan<byte> bytes)
    {
        // The end first. Until it's there, there's nothing to decide.
        int end = bytes.IndexOf("\r\n\r\n"u8);
        if (end < 0) return bytes.Length > MaxHead ? new Refused(431, "the head is too long") : new Incomplete();
        if (end + 4 > MaxHead) return new Refused(431, "the head is too long");

        ReadOnlySpan<byte> rest = bytes[..(end + 2)];      // each line, with its \r\n
        ReadOnlySpan<byte> line = NextLine(ref rest);

        int space = line.IndexOf((byte)' ');
        int last = line.LastIndexOf((byte)' ');
        if (space <= 0 || last == space) return new Refused(400, "the first line needs a method, a target and a version");
        ReadOnlySpan<byte> method = line[..space], target = line[(space + 1)..last], version = line[(last + 1)..];

        if (method.ContainsAnyExcept(Token)) return new Refused(400, "the method has a character that isn't allowed");
        if (target.IsEmpty || target.ContainsAnyExcept(Visible)) return new Refused(400, "the target has a character that isn't allowed");
        if (version.Length != 8 || !version.StartsWith("HTTP/"u8) || version[6] != '.' || !char.IsAsciiDigit((char)version[5]) || !char.IsAsciiDigit((char)version[7])) return new Refused(400, "the version isn't one");
        if (version[5] != '1') return new Refused(505, "only HTTP/1 is spoken here");

        var headers = new List<Header>(capacity: 16);
        while (!rest.IsEmpty)
        {
            line = NextLine(ref rest);
            if (headers.Count == MaxHeaders) return new Refused(431, "there are too many headers");
            int colon = line.IndexOf((byte)':');
            if (colon <= 0) return new Refused(400, "a header needs a name and a colon");
            if (line[..colon].ContainsAnyExcept(Token)) return new Refused(400, "a header's name has a character that isn't allowed");
            ReadOnlySpan<byte> value = line[(colon + 1)..].Trim(" \t"u8);
            if (value.ContainsAnyExcept(InValue)) return new Refused(400, "a header's value has a character that isn't allowed");
            headers.Add(new Header(Encoding.ASCII.GetString(line[..colon]), Encoding.Latin1.GetString(value)));
        }

        var head = new RequestHead(Encoding.ASCII.GetString(method), Encoding.ASCII.GetString(target), version[7] - '0', headers);
        int hosts = head.Count("Host");
        if (hosts > 1 || (hosts == 0 && head.MinorVersion >= 1)) return new Refused(400, "there must be exactly one Host");
        return new Complete(head, end + 4);
    }

    private static ReadOnlySpan<byte> NextLine(ref ReadOnlySpan<byte> rest)
    {
        int end = rest.IndexOf("\r\n"u8);
        ReadOnlySpan<byte> line = rest[..end];
        rest = rest[(end + 2)..];
        return line;
    }
}
```
:::

:::solution Hearthserve.Tests: AllocationTests.cs, FileCacheTests.cs and ResponseTests.cs
```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;
using Xunit.Abstractions;

namespace Hearthserve.Tests;

[Collection("measures the whole process")]
public class AllocationTests(ITestOutputHelper output)
{
    /// <summary>Memory for each request must be cleaned up again later. If this number grows, the server gets slower.</summary>
    [Fact]
    public async Task A_request_for_a_small_file_needs_little_memory()
    {
        string folder = Directory.CreateTempSubdirectory("hearthserve").FullName;
        await File.WriteAllTextAsync(Path.Join(folder, "small.txt"), new string('x', 600));
        using var stop = new CancellationTokenSource();
        using var server = new Server(new IPEndPoint(IPAddress.Loopback, 0), new FileServer(folder).HandleAsync);
        IPEndPoint address = server.Start();
        Task running = server.RunAsync(stop.Token);

        using (var client = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true })
        {
            client.Connect(address);
            byte[] request = Encoding.ASCII.GetBytes("GET /small.txt HTTP/1.1\r\nHost: 127.0.0.1\r\nAccept: */*\r\nUser-Agent: test\r\n\r\n"), answer = new byte[8192];
            for (int i = 0; i < 500; i++) Ask(client, request, answer);

            const int Requests = 5000;
            long before = GC.GetTotalAllocatedBytes(precise: true);
            for (int i = 0; i < Requests; i++) Ask(client, request, answer);
            long each = (GC.GetTotalAllocatedBytes(precise: true) - before) / Requests;
            output.WriteLine($"{each} bytes for each request");
            Assert.InRange(each, 1, 4000);
        }
        await stop.CancelAsync();
        await running;
        Directory.Delete(folder, recursive: true);
    }

    // The client itself takes no memory, so everything we count is the server's.
    private static void Ask(Socket client, byte[] request, byte[] answer)
    {
        client.Send(request);
        int got = 0, head;
        while ((head = answer.AsSpan(0, got).IndexOf("\r\n\r\n"u8)) < 0 || got < head + 4 + 600) got += client.Receive(answer, got, answer.Length - got, SocketFlags.None);
    }
}

[CollectionDefinition("measures the whole process", DisableParallelization = true)]
public class MeasuresTheWholeProcess;
```

```csharp
using Microsoft.Extensions.Time.Testing;

namespace Hearthserve.Tests;

public class FileCacheTests
{
    private readonly FakeTimeProvider _clock = new();

    [Fact]
    public void A_file_is_only_known_for_a_second()
    {
        var cache = new FileCache(_clock);
        cache.Add("a.txt", "/site/a.txt", "hello"u8.ToArray(), "tag", default);
        _clock.Advance(TimeSpan.FromMilliseconds(999));
        Assert.Equal("/site/a.txt", cache.Find("a.txt")?.Path);
        _clock.Advance(TimeSpan.FromMilliseconds(1));
        Assert.Null(cache.Find("a.txt"));
    }

    [Fact]
    public void The_cache_does_not_grow_without_an_end()
    {
        var cache = new FileCache(_clock);
        var bytes = new byte[FileCache.LargestFile];
        for (int i = 0; i < 1024; i++) cache.Add($"{i}", "", bytes, "", default);
        for (int i = 0; i < 10; i++) cache.Add("0", "", bytes, "", default);      // the same file again needs no new room
        Assert.NotNull(cache.Find("1"));

        cache.Add("one more", "", bytes, "", default);
        Assert.Null(cache.Find("1"));
        Assert.NotNull(cache.Find("one more"));
    }
}
```

```csharp
using System.Text;

namespace Hearthserve.Tests;

public class ResponseTests
{
    private static readonly DateTimeOffset Now = new(2026, 12, 1, 8, 0, 0, TimeSpan.Zero);

    [Fact]
    public void The_head_byte_by_byte()
    {
        var target = new byte[1000];
        int length = new Response(404, "zoë").With("Content-Type", "text/plain").WriteHead(target, keepsOpen: false, Now);
        Assert.Equal("HTTP/1.1 404 Not Found\r\nDate: Tue, 01 Dec 2026 08:00:00 GMT\r\nContent-Type: text/plain\r\nContent-Length: 4\r\nConnection: close\r\n\r\n", Encoding.Latin1.GetString(target, 0, length));
    }

    [Fact]
    public void A_head_that_does_not_fit_is_an_error_and_not_half_a_head()
    {
        Response response = new Response(200).With("X-Long", new string('x', 100));
        for (int size = 0; size < 170; size++) Assert.Throws<InvalidOperationException>(() => response.WriteHead(new byte[size], keepsOpen: true, Now));
    }
}
```
:::

:::solution Hearthserve.Tests/FileServerTests.cs (changed)
```csharp
using System.Net;
using System.Net.Http.Headers;
using System.Net.Sockets;
using System.Text;
using Microsoft.Extensions.Time.Testing;

namespace Hearthserve.Tests;

public sealed class FileServerTests : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("hearthserve");
    private readonly CancellationTokenSource _stop = new();
    private readonly Server _server;
    private readonly IPEndPoint _address;
    private readonly HttpClient _http;
    private readonly FakeTimeProvider _clock = new();

    public FileServerTests()
    {
        string site = Path.Combine(_folder.FullName, "site");
        Directory.CreateDirectory(Path.Combine(site, "docs"));
        File.WriteAllText(Path.Combine(_folder.FullName, "secret.txt"), "secret");
        File.WriteAllText(Path.Combine(site, "index.html"), "<h1>home</h1>");
        File.WriteAllText(Path.Combine(site, "docs", "index.html"), "<h1>docs</h1>");
        File.WriteAllText(Path.Combine(site, "zoë.txt"), "0123456789");
        File.WriteAllText(Path.Combine(site, ".env"), "secret");
        File.WriteAllBytes(Path.Combine(site, "big.bin"), [.. Enumerable.Range(0, 1_000_000).Select(i => (byte)(i % 251))]);

        _server = new Server(new IPEndPoint(IPAddress.Loopback, 0), new FileServer(site, _clock).HandleAsync);
        _address = _server.Start();
        _ = _server.RunAsync(_stop.Token);
        _http = new HttpClient(new HttpClientHandler { AllowAutoRedirect = false }) { BaseAddress = new Uri($"http://{_address}") };
    }

    public void Dispose()
    {
        _http.Dispose();
        _stop.Cancel();
        _server.Dispose();
        _stop.Dispose();
        _folder.Delete(recursive: true);
    }

    [Fact]
    public async Task Files_come_with_their_type()
    {
        using HttpResponseMessage home = await _http.GetAsync("/");
        Assert.Equal(("<h1>home</h1>", "text/html"), (await home.Content.ReadAsStringAsync(), home.Content.Headers.ContentType!.MediaType));
        Assert.Equal("0123456789", await _http.GetStringAsync("/zo%C3%AB.txt"));
        Assert.Equal(await File.ReadAllBytesAsync(Path.Combine(_folder.FullName, "site", "big.bin")), await _http.GetByteArrayAsync("/big.bin"));
    }

    [Fact]
    public async Task A_folder_sends_you_to_its_slash()
    {
        using HttpResponseMessage response = await _http.GetAsync("/docs");
        Assert.Equal((HttpStatusCode.MovedPermanently, "/docs/"), (response.StatusCode, response.Headers.Location!.ToString()));
        Assert.Equal("<h1>docs</h1>", await _http.GetStringAsync("/docs/"));
    }

    [Fact]
    public async Task Head_tells_everything_but_the_content()
    {
        using var request = new HttpRequestMessage(HttpMethod.Head, "/big.bin");
        using HttpResponseMessage response = await _http.SendAsync(request);
        Assert.Equal(1_000_000, response.Content.Headers.ContentLength);
        Assert.Empty(await response.Content.ReadAsByteArrayAsync());
        Assert.Equal("<h1>home</h1>", await _http.GetStringAsync("/"));      // and the connection still works
    }

    [Fact]
    public async Task What_has_not_changed_is_not_sent_again()
    {
        using HttpResponseMessage first = await _http.GetAsync("/zo%C3%AB.txt");
        using var again = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { IfNoneMatch = { first.Headers.ETag! } } };
        using HttpResponseMessage second = await _http.SendAsync(again);
        Assert.Equal((HttpStatusCode.NotModified, 0), (second.StatusCode, (await second.Content.ReadAsByteArrayAsync()).Length));

        using var byDate = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { IfModifiedSince = first.Content.Headers.LastModified } };
        Assert.Equal(HttpStatusCode.NotModified, (await _http.SendAsync(byDate)).StatusCode);

        await File.WriteAllTextAsync(Path.Combine(_folder.FullName, "site", "zoë.txt"), "new");
        _clock.Advance(TimeSpan.FromSeconds(1));      // so long, we don't look at the disk again
        using var changed = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { IfNoneMatch = { first.Headers.ETag! } } };
        Assert.Equal("new", await (await _http.SendAsync(changed)).Content.ReadAsStringAsync());
    }

    [Fact]
    public async Task A_part_of_a_file()
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { Range = new RangeHeaderValue(2, 4) } };
        using HttpResponseMessage response = await _http.SendAsync(request);
        Assert.Equal((HttpStatusCode.PartialContent, "234", "bytes 2-4/10"), (response.StatusCode, await response.Content.ReadAsStringAsync(), response.Content.Headers.ContentRange!.ToString()));

        // The file is another one by now, so a part of it wouldn't fit to what the client has.
        using var stale = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { Range = new RangeHeaderValue(2, 4), IfRange = new RangeConditionHeaderValue("\"old\"") } };
        Assert.Equal(HttpStatusCode.OK, (await _http.SendAsync(stale)).StatusCode);

        using var behind = new HttpRequestMessage(HttpMethod.Get, "/zo%C3%AB.txt") { Headers = { Range = new RangeHeaderValue(10, null) } };
        Assert.Equal(HttpStatusCode.RequestedRangeNotSatisfiable, (await _http.SendAsync(behind)).StatusCode);
    }

    // HttpClient tidies up "..", so we have to write these ourselves. An attacker does, too.
    [Theory]
    [InlineData("/../secret.txt")]
    [InlineData("/%2e%2e/secret.txt")]
    [InlineData("/docs/..%2f..%2fsecret.txt")]
    [InlineData("/.env")]
    [InlineData("/link.txt")]
    [InlineData("/out/secret.txt")]
    [InlineData("/nothing.txt")]
    [InlineData("/index.html/more")]
    public async Task There_is_no_way_out(string target)
    {
        string site = Path.Combine(_folder.FullName, "site");
        File.CreateSymbolicLink(Path.Combine(site, "link.txt"), Path.Combine(_folder.FullName, "secret.txt"));
        Directory.CreateSymbolicLink(Path.Combine(site, "out"), _folder.FullName);

        using var client = new TcpClient();
        await client.ConnectAsync(_address);
        await client.GetStream().WriteAsync(Encoding.ASCII.GetBytes($"GET {target} HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n"));
        string answer = await new StreamReader(client.GetStream()).ReadToEndAsync();

        Assert.StartsWith("HTTP/1.1 404 ", answer, StringComparison.Ordinal);
        Assert.DoesNotContain("secret", answer, StringComparison.Ordinal);
    }
}
```
:::

`tools/load.cs` and `FileCache.cs` are in the steps above, complete.

## Self-check

> [!CHECK]
> - Why does the first second of a measurement not count?
> - What can hide behind a good average?
> - Two thrifty rules made the server 200 times slower. Which ones?
> - What does our cache promise, and what doesn't it?
> - Why didn't the big file get faster?

## Checkpoint

129 tests, and half the work for each small file. But everybody on the way can still read along, and so far only we ourselves say that the parser is right. Next: [F3.5: Encrypt it, compare it, ship it](/tracks/csharp-full-scale/f3-5-ship).
