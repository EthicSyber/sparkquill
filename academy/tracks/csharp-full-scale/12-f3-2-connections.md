---
title: "F3.2: Where a request ends"
group: "Level 3: Engine (hearthserve)"
summary: Answer many requests on one connection, read bodies, and find out why the end of a request is a question of security. Then throw out guests who only pretend to be slow.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

A page has fifty pictures. With a new connection for each, a browser would spend most of its time saying hello. So connections stay open, and one request follows the other. Then two questions appear that sound harmless: where does a request **end**? And how long do we wait for the next one?

## What you'll learn

- Keep-alive, bodies with a length, and bodies in pieces
- Request smuggling, one of the meanest attacks on the web
- Time limits that can't be cheated with one byte per second
- Saying goodbye so that the last answer arrives
- A handler that knows nothing about any of this

## Break it: a letter inside a letter

A server that keeps connections open. It reads the headers up to the empty line, but doesn't look at them:

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;

var listener = new TcpListener(IPAddress.Loopback, 8081);
listener.Start();
int open = 0;
while (true)
{
    TcpClient client = await listener.AcceptTcpClientAsync();
    _ = Task.Run(async () =>
    {
        Console.WriteLine($"{Interlocked.Increment(ref open)} open");
        using (client)
        using (var reader = new StreamReader(client.GetStream()))
        {
            while (await reader.ReadLineAsync() is { } first)
            {
                while (await reader.ReadLineAsync() is { Length: > 0 }) { }      // the headers don't matter to us
                Console.WriteLine($"  request: {first}");
                await client.GetStream().WriteAsync("HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"u8.ToArray());
            }
        }
        Interlocked.Decrement(ref open);
    });
}
```

Somebody writes a comment. Its text happens to look like this (the file is called `comment.txt`, and each line ends with `\r\n`):

```text
POST /comment HTTP/1.1
Host: a
Content-Length: 39

GET /admin/delete HTTP/1.1
Host: a

```

`Content-Length: 39` says: the next 39 bytes are the text. The server:

```text
$ nc 127.0.0.1 8081 < comment.txt
...
1 open
  request: POST /comment HTTP/1.1
  request: GET /admin/delete HTTP/1.1
```

**It obeyed the text of a comment.** Now imagine a program in front of it that checks who may visit `/admin`. That program read the length, saw one harmless comment, and let it pass. This is called **request smuggling**. It works wherever two programs in a row disagree about where a request ends, and it has hit very large companies.

The second problem needs no cleverness at all. `slow.cs` opens 500 connections and sends one byte per second on each, a header that never ends:

```csharp
#:property PublishAot=false
using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Sockets;

// Opens many connections, and sends one byte per second on each:
//   dotnet run slow.cs -- 8081 500 20      (port, connections, seconds)
int port = int.Parse(args[0], CultureInfo.InvariantCulture), seconds = int.Parse(args[2], CultureInfo.InvariantCulture);
var open = new List<Socket>();
for (int i = int.Parse(args[1], CultureInfo.InvariantCulture); i > 0; i--)
{
    var socket = new Socket(SocketType.Stream, ProtocolType.Tcp);
    socket.Connect(IPAddress.Loopback, port);
    socket.Send("GET / HTTP/1.1\r\nHost: a\r\nX: "u8);
    open.Add(socket);
}
long start = Stopwatch.GetTimestamp();
for (int second = 1; second <= seconds; second++)
{
    TimeSpan wait = TimeSpan.FromSeconds(second) - Stopwatch.GetElapsedTime(start);
    if (wait > TimeSpan.Zero) await Task.Delay(wait);
    open.RemoveAll(socket => socket.Poll(0, SelectMode.SelectRead));      // an answer, or the end: we're thrown out
    foreach (Socket socket in open) socket.Send("x"u8);
    if (second % 5 == 0) Console.WriteLine($"after {second,2} s: {open.Count} open");
}
```

```text
$ dotnet run slow.cs -- 8081 500 20
after  5 s: 500 open
after 10 s: 500 open
after 15 s: 500 open
after 20 s: 500 open
```

It would go on for days. The attacker pays 500 bytes per second, and we pay with memory and open connections until nobody else gets in. This attack is known as **Slowloris**.

## Step 1: one place decides

```csharp
public static BodyLength Of(RequestHead head)
{
    int lengths = head.Count("Content-Length"), encodings = head.Count("Transfer-Encoding");
    if (encodings > 0)
    {
        if (lengths > 0) return new Refused(400, "there's a Content-Length and a Transfer-Encoding");
        if (head.MinorVersion == 0) return new Refused(400, "HTTP/1.0 has no Transfer-Encoding");
        if (encodings > 1 || !head["Transfer-Encoding"]!.Equals("chunked", StringComparison.OrdinalIgnoreCase)) return new Refused(501, "the only encoding we know is 'chunked'");
        return new Chunked();
    }
    if (lengths == 0) return new FixedLength(0);
    if (lengths > 1) return new Refused(400, "there's more than one Content-Length");

    // NumberStyles.None: only digits. No sign, no spaces, no 1e3.
    return long.TryParse(head["Content-Length"], NumberStyles.None, CultureInfo.InvariantCulture, out long length)
        ? new FixedLength(length)
        : new Refused(400, "the Content-Length isn't a number");
}
```

There are three ways for a request to end:

- no length at all: there's no body
- `Content-Length: 39`: so many bytes
- `Transfer-Encoding: chunked`: in pieces, each with its length in front. It's for senders who don't know the length yet.

And what if there are two lengths? Or a length **and** pieces? Whoever takes the first one is cheated with the second one, and the other way round. The RFC allows a few of these cases. We refuse them all, because nobody honest sends them.

`NumberStyles.None` is easy to overlook. Without it, `+5` or ` 5` would be numbers as well, and the program in front of us may see that differently.

## Step 2: a body ends exactly at its end

```csharp
using Hearthserve.Core;

namespace Hearthserve;

/// <summary>The body of one request, read when somebody asks for it. It ends exactly where the next request begins.</summary>
public sealed class RequestBody(ByteReader reader, BodyLength length, Pace pace, Func<Task>? sayContinue)
{
    private long _left = length is FixedLength known ? known.Length : 0;      // of the body, or of this piece
    private bool _isDone = length is FixedLength { Length: 0 };
    private bool _started;

    /// <summary>Returns 0 at the end.</summary>
    public async ValueTask<int> ReadAsync(Memory<byte> target)
    {
        if (_isDone || target.IsEmpty) return 0;
        if (!_started && sayContinue is not null) await sayContinue();      // the client waits until we want the body

        pace.BeforeRead();
        int count = await ReadPieceAsync(target, pace.Token);
        pace.AfterRead(count);
        return count;
    }

    private async ValueTask<int> ReadPieceAsync(Memory<byte> target, CancellationToken stop)
    {

        if (length is Chunked && _left == 0)
        {
            if (_started) await ExpectEmptyLineAsync(stop);      // the \r\n after the last piece
            _left = Framing.ChunkLength((await reader.ReadLineAsync(stop)).Span) ?? throw new BadRequestException(400, "the length of a piece isn't a number");
            if (_left == 0) await SkipTrailersAsync(stop);
        }
        _started = true;
        if (_isDone) return 0;

        int count = await reader.ReadAsync(target[..(int)Math.Min(target.Length, _left)], stop);
        if (count == 0) throw new BadRequestException(400, "the connection ended in the middle of a body");
        _left -= count;
        if (_left == 0 && length is FixedLength) _isDone = true;
        return count;
    }

    /// <summary>The whole body, if it isn't longer than the limit.</summary>
    public async Task<byte[]> ReadAllAsync(int limit)
    {
        if (_left > limit) throw new BadRequestException(413, "the body is too long");
        using var all = new MemoryStream();
        var buffer = new byte[Math.Min(limit, 8192) + 1];
        int count;
        while ((count = await ReadAsync(buffer)) > 0)
        {
            if (all.Length + count > limit) throw new BadRequestException(413, "the body is too long");
            all.Write(buffer, 0, count);
        }
        return all.ToArray();
    }

    /// <summary>Reads what nobody wanted, so that the next request can be found. False if that's too much.</summary>
    public async Task<bool> SkipRestAsync(int limit)
    {
        if (_isDone) return true;
        if (_left > limit || (!_started && sayContinue is not null)) return false;
        var buffer = new byte[4096];
        int skipped = 0, count;
        while (skipped <= limit && (count = await ReadAsync(buffer)) > 0) skipped += count;
        return _isDone;
    }

    private async Task ExpectEmptyLineAsync(CancellationToken stop)
    {
        if (!(await reader.ReadLineAsync(stop)).IsEmpty) throw new BadRequestException(400, "a piece is longer than it said");
    }

    // After the last piece there may be more headers. Nobody needs them, so we read past them.
    private async Task SkipTrailersAsync(CancellationToken stop)
    {
        for (int i = 0; i < RequestParser.MaxHeaders; i++)
        {
            if (!(await reader.ReadLineAsync(stop)).IsEmpty) continue;
            _isDone = true;
            return;
        }
        throw new BadRequestException(431, "there are too many headers");
    }
}
```

A body is read **when somebody asks for it**. A gigabyte that nobody wants never enters our memory. `ReadAllAsync` needs a limit from whoever calls it, so nobody can forget it.

In pieces, a body looks like this. The lengths are hexadecimal, and a piece of length 0 is the end:

```text
5\r\n
hello\r\n
3\r\n
you\r\n
0\r\n
\r\n
```

What if the handler doesn't read the body at all? Then it's still on the line, right where we look for the next request. That's the hole from the beginning, only built by ourselves. So `SkipRestAsync` reads what's left. If it's more than 64 KB, we don't bother and close the connection.

There's a small politeness in here, too. With `Expect: 100-continue`, a client asks "do you want my body at all?" and waits. We only say "continue" at the moment when the handler starts to read.

## Step 3: the clock

A simple time limit, "10 seconds without a byte", doesn't help against one byte per second. So each limit is for a **whole step**:

```csharp
namespace Hearthserve;

/// <summary>Nobody gets our time or our memory for free.</summary>
public sealed record Limits
{
    /// <summary>How long a connection may be quiet between two requests.</summary>
    public TimeSpan Idle { get; init; } = TimeSpan.FromSeconds(30);

    /// <summary>From the first byte of a head to the last one. It doesn't matter how often something arrives.</summary>
    public TimeSpan Head { get; init; } = TimeSpan.FromSeconds(10);

    /// <summary>For a body: this long, and one more second for each MinRate bytes that have arrived.</summary>
    public TimeSpan BodyGrace { get; init; } = TimeSpan.FromSeconds(10);
    public int MinRate { get; init; } = 1000;

    /// <summary>For sending one piece of an answer.</summary>
    public TimeSpan Write { get; init; } = TimeSpan.FromSeconds(10);

    public int Connections { get; init; } = 1000;

    /// <summary>What we still read of a body that nobody wanted, so that the connection can be used again.</summary>
    public int LeftoverBody { get; init; } = 64 * 1024;
}
```

A head has ten seconds, from the first byte to the last one. For a body that wouldn't work, since a big upload over a slow line is honest. So there we ask for a speed:

```csharp
namespace Hearthserve;

/// <summary>Watches how fast a body comes in. A byte now and then isn't enough to keep us waiting.</summary>
public sealed class Pace(CancellationTokenSource alarm, Limits limits, TimeProvider clock)
{
    private long _start;
    private long _received;

    public CancellationToken Token => alarm.Token;

    /// <summary>Sets the alarm to the moment by which the next bytes must be here.</summary>
    public void BeforeRead()
    {
        if (_start == 0) _start = clock.GetTimestamp();
        TimeSpan left = limits.BodyGrace + TimeSpan.FromSeconds((double)_received / limits.MinRate) - clock.GetElapsedTime(_start);
        alarm.CancelAfter(left > TimeSpan.Zero ? left : TimeSpan.Zero);
    }

    public void AfterRead(int count)
    {
        _received += count;
        alarm.CancelAfter(Timeout.InfiniteTimeSpan);      // now it's the handler's time, not the client's
    }
}
```

Ten seconds for free, and for every 1,000 bytes that have arrived one more second. Who sends 1,000 bytes per second may take an hour. Who sends one is out after ten seconds.

```text
$ dotnet run slow.cs -- 8080 500 15
after  5 s: 500 open
after 10 s: 39 open
after 15 s: 0 open
```

## Step 4: one connection, many requests

```csharp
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
    using var either = CancellationTokenSource.CreateLinkedTokenSource(_stop, _tooLong.Token);
    try
    {
        return await _reader.WaitForBytesAsync(either.Token);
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

    await WriteAsync(response.ToHead(keepsOpen, _clock.GetUtcNow()));
    if (!isHeadRequest) await WriteAsync(response.Body);
    return keepsOpen;
}
```

This is the heart of the server. Follow one request from top to bottom: wait, read the head, find out how the body ends, call the handler, skip the rest, answer. `ServeOneAsync` returns whether the connection can go on. After **any** mistake it's over, because we can't know anymore where the next request begins.

Two kinds of waiting are kept apart. Between requests, we may stop at any time, since nobody is waiting for us. During a request, the stop signal is ignored until the answer is out.

A crash in the handler becomes a 500, and the visitor doesn't learn the reason:

```csharp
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
```

## Step 5: the last word

This one took me a while to believe:

```csharp
// If we just closed while the client is still sending, its system would throw our answer away.
// So we say "that's all from us", and listen for a moment.
private async Task SayGoodbyeAsync()
{
    _socket.Shutdown(SocketShutdown.Send);
    using var moment = new CancellationTokenSource(TimeSpan.FromSeconds(2), _clock);
    var ignored = new byte[8192];
    while (await _stream.ReadAsync(ignored, moment.Token) > 0) { }
}
```

Somebody sends 10 MB, and we say "413, too long" after the first bytes and close. The visitor sees... "connection reset". Not our answer!

If you close a socket while there are still unread bytes, the system tells the other side "forget everything", and their system throws our answer away, even if it has already arrived. So we close only our half (`Shutdown`), and listen for two more seconds without caring what comes.

## Step 6: not everybody at once

```csharp
/// <summary>After the stop signal, requests that have begun are still answered.</summary>
public async Task RunAsync(CancellationToken stop)
{
    try
    {
        while (true)
        {
            await _places.WaitAsync(stop);      // the others wait in the system's queue, and cost us nothing
            Socket socket = await _listener.AcceptSocketAsync(stop);
            _ = ServeAsync(socket, stop);
        }
    }
    catch (OperationCanceledException)
    {
        _listener.Stop();
    }
    for (int i = 0; i < 300 && Open > 0; i++) await Task.Delay(100, CancellationToken.None);
}
```

There are 1,000 places. If all are taken, we don't even accept new connections. They wait in the system's queue and cost us nothing.

After the stop signal, `RunAsync` waits until the open requests are answered, 30 seconds at most.

## Step 7: what the handler sees

Nothing of all that:

```csharp
public delegate Task<Response> Handler(
    Request request, CancellationToken stop);
```

A request goes in, and a response comes out. In the next lesson, the file server will be such a handler.

One trap remains on the way out:

```csharp
/// <summary>A line break in a value would start a new header, or a whole new answer.</summary>
public Response With(string name, string value)
{
    if (name.AsSpan().ContainsAny(NotInHeaders) || value.AsSpan().ContainsAny(NotInHeaders)) throw new ArgumentException("a header can't have a line break", nameof(value));
    Headers.Add(new Header(name, value));
    return this;
}
```

Say a handler puts part of an address into a `Location` header, and somebody has hidden a `\r\n` in it. Then they write our headers for us, or a whole second answer. Nobody should have to remember that, so `With` refuses it.

The tests use a clock of their own, as in level 2, and wait ten seconds in no time:

```csharp
[Fact]
public async Task A_head_that_never_ends_is_thrown_out_however_busy_it_looks()
{
    using NetworkStream stream = await ConnectAsync();
    await SendAsync(stream, "GET / HTTP/1.1\r\n");
    Task<string> answer = ReadToEndAsync(stream);
    for (int second = 0; second < 11 && !answer.IsCompleted; second++)
    {
        await Task.Delay(20);
        _clock.Advance(TimeSpan.FromSeconds(1));
        try { await SendAsync(stream, "X-Still: here\r\n"); } catch (IOException) { }
    }
    Assert.StartsWith("HTTP/1.1 408 ", await answer, StringComparison.Ordinal);
}
```

## Practice

**1.** Two headers, `Content-Length: 5` and once more `Content-Length: 5`. They agree, and the RFC would let us accept that. Why do we refuse it?

:::answer
Because it's never needed. No honest client sends it, but an attacker may be trying out what each program on the way does with it. Refusing costs us nothing, and we don't have to wonder whether everybody in front of us sees it the same way.
:::

**2.** One visitor can take all 1,000 places. Allow only 20 per address.

:::hint
A `ConcurrentDictionary` from address to number. Count up when a connection begins, and down when it ends. And don't keep addresses with 0 in it forever.
:::

:::solution
In `Server.cs`:

```csharp
private const int PerAddress = 20;
private readonly ConcurrentDictionary<IPAddress, int>
    _perAddress = new();
```

At the beginning of `ServeAsync`:

```csharp
Interlocked.Increment(ref _open);
IPAddress? from = null;
try
{
    from = ((IPEndPoint)socket.RemoteEndPoint!).Address;
    int now = _perAddress.AddOrUpdate(
        from, 1, (_, count) => count + 1);
    if (now > PerAddress)
    {
        socket.Dispose();
        return;
    }
```

And in `finally`:

```csharp
if (from is not null && _perAddress.AddOrUpdate(
    from, 0, (_, count) => count - 1) == 0)
{
    _perAddress.TryRemove(
        new KeyValuePair<IPAddress, int>(from, 0));
}
```

`TryRemove` with a pair only removes it if the number is still 0. In between, somebody may have come back. With `slow.cs` and 30 connections, 20 stay open.

Be careful with it, though. A whole school or a mobile network can share one address.
:::

**3.** A client sends `Connection: close` and a body of one gigabyte, which the handler ignores. What happens?

:::answer
`_left` is more than 64 KB, or `keepsOpen` is false from the start because of the `close`. Either way, nothing is skipped. We send the answer, close our half, and `SayGoodbyeAsync` listens for at most two seconds. After that, the connection is closed, no matter how much is still on its way.
:::

## The files

:::solution Hearthserve.Core/Framing.cs
```csharp
using System.Globalization;

namespace Hearthserve.Core;

/// <summary>So many bytes follow the head. Without a body it's 0.</summary>
public sealed record FixedLength(long Length);

/// <summary>The body comes in pieces, each with its own length in front.</summary>
public sealed record Chunked;

public union BodyLength(FixedLength, Chunked, Refused);

/// <summary>
/// Decides where a request ends. If two programs in a row answer this differently, somebody can hide
/// a second request in the first one. So whatever is doubtful is refused.
/// </summary>
public static class Framing
{
    public static BodyLength Of(RequestHead head)
    {
        int lengths = head.Count("Content-Length"), encodings = head.Count("Transfer-Encoding");
        if (encodings > 0)
        {
            if (lengths > 0) return new Refused(400, "there's a Content-Length and a Transfer-Encoding");
            if (head.MinorVersion == 0) return new Refused(400, "HTTP/1.0 has no Transfer-Encoding");
            if (encodings > 1 || !head["Transfer-Encoding"]!.Equals("chunked", StringComparison.OrdinalIgnoreCase)) return new Refused(501, "the only encoding we know is 'chunked'");
            return new Chunked();
        }
        if (lengths == 0) return new FixedLength(0);
        if (lengths > 1) return new Refused(400, "there's more than one Content-Length");

        // NumberStyles.None: only digits. No sign, no spaces, no 1e3.
        return long.TryParse(head["Content-Length"], NumberStyles.None, CultureInfo.InvariantCulture, out long length)
            ? new FixedLength(length)
            : new Refused(400, "the Content-Length isn't a number");
    }

    /// <summary>The line in front of a piece: "1a3" or "1a3;name=value". Null if it's something else.</summary>
    public static int? ChunkLength(ReadOnlySpan<byte> line)
    {
        int end = line.IndexOf((byte)';');
        if (end >= 0) line = line[..end];
        if (line.IsEmpty || line.Length > 7) return null;      // 7 digits are 268 MB, and that's plenty for one piece
        return int.TryParse(line, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out int length) ? length : null;
    }
}
```
:::

:::solution Hearthserve/Messages.cs and ReasonPhrases.cs
```csharp
using System.Buffers;
using System.Text;
using Hearthserve.Core;

namespace Hearthserve;

public sealed record Request(RequestHead Head, RequestBody Body);

public sealed class Response(int status, string text = "")
{
    private static readonly SearchValues<char> NotInHeaders = SearchValues.Create("\r\n\0");

    public int Status => status;
    public byte[] Body { get; init; } = Encoding.UTF8.GetBytes(text);
    public List<Header> Headers { get; } = [];

    /// <summary>A line break in a value would start a new header, or a whole new answer.</summary>
    public Response With(string name, string value)
    {
        if (name.AsSpan().ContainsAny(NotInHeaders) || value.AsSpan().ContainsAny(NotInHeaders)) throw new ArgumentException("a header can't have a line break", nameof(value));
        Headers.Add(new Header(name, value));
        return this;
    }

    public byte[] ToHead(bool keepsOpen, DateTimeOffset now)
    {
        var head = new StringBuilder($"HTTP/1.1 {status} {ReasonPhrases.Get(status)}\r\nDate: {now:R}\r\n");
        foreach (Header header in Headers) head.Append(header.Name).Append(": ").Append(header.Value).Append("\r\n");
        if (status != 304) head.Append("Content-Length: ").Append(Body.Length).Append("\r\n");
        if (!keepsOpen) head.Append("Connection: close\r\n");
        return Encoding.Latin1.GetBytes(head.Append("\r\n").ToString());
    }
}

public delegate Task<Response> Handler(Request request, CancellationToken stop);
```

```csharp
namespace Hearthserve;

public static class ReasonPhrases
{
    public static string Get(int status) => status switch
    {
        200 => "OK",
        304 => "Not Modified",
        400 => "Bad Request",
        404 => "Not Found",
        408 => "Request Timeout",
        413 => "Content Too Large",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        501 => "Not Implemented",
        505 => "HTTP Version Not Supported",
        _ => "",
    };
}
```
:::

:::solution Hearthserve/ByteReader.cs (changed)
```csharp
using Hearthserve.Core;

namespace Hearthserve;

/// <summary>What the client sent isn't HTTP, or it's too much. The connection can't be used any more.</summary>
public sealed class BadRequestException(int status, string reason) : IOException(reason)
{
    public int Status => status;
}

/// <summary>Reads from a connection into one buffer. What came too early stays in it for the next one who asks.</summary>
public sealed class ByteReader(Stream stream)
{
    private readonly byte[] _buffer = new byte[RequestParser.MaxHead + 1];
    private int _start, _end;      // what we have, and nobody took yet

    public bool HasBytes => _start < _end;

    /// <summary>False: the other side closed the connection.</summary>
    public async Task<bool> WaitForBytesAsync(CancellationToken stop) => HasBytes || await ReadMoreAsync(stop);

    /// <summary>The next head. Null: the other side is done and closed the connection.</summary>
    public async Task<RequestHead?> ReadHeadAsync(CancellationToken stop)
    {
        while (true)
        {
            switch (RequestParser.Parse(_buffer.AsSpan(_start.._end)))
            {
                case Complete complete:
                    _start += complete.Length;
                    return complete.Head;
                case Refused refused:
                    throw new BadRequestException(refused.Status, refused.Reason);
            }
            if (await ReadMoreAsync(stop)) continue;
            return HasBytes ? throw new BadRequestException(400, "the connection ended in the middle of a request") : null;
        }
    }

    /// <summary>A line without its \r\n. Never longer than the buffer.</summary>
    public async Task<ReadOnlyMemory<byte>> ReadLineAsync(CancellationToken stop)
    {
        while (true)
        {
            int length = _buffer.AsSpan(_start.._end).IndexOf("\r\n"u8);
            if (length >= 0)
            {
                ReadOnlyMemory<byte> line = _buffer.AsMemory(_start, length);
                _start += length + 2;
                return line;
            }
            if (_end - _start > 1000) throw new BadRequestException(400, "a line is too long");
            if (!await ReadMoreAsync(stop)) throw new BadRequestException(400, "the connection ended in the middle of a request");
        }
    }

    /// <summary>Some bytes, at most as many as fit. First the ones we have already. 0 at the end.</summary>
    public async ValueTask<int> ReadAsync(Memory<byte> target, CancellationToken stop)
    {
        if (!HasBytes) return await stream.ReadAsync(target, stop);
        int count = Math.Min(target.Length, _end - _start);
        _buffer.AsMemory(_start, count).CopyTo(target);
        _start += count;
        return count;
    }

    private async Task<bool> ReadMoreAsync(CancellationToken stop)
    {
        if (_start > 0)      // move the rest to the front, so that there's always room for a whole head
        {
            _buffer.AsSpan(_start.._end).CopyTo(_buffer);
            (_start, _end) = (0, _end - _start);
        }
        int count = await stream.ReadAsync(_buffer.AsMemory(_end), stop);
        _end += count;
        return count > 0;
    }
}
```
:::

:::solution Hearthserve/Connection.cs
```csharp
using System.Net.Sockets;
using System.Text;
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
    private readonly CancellationTokenSource _tooLong;      // one alarm clock, set again for each step

    public Connection(Socket socket, Handler handler, Limits limits, TimeProvider clock, CancellationToken stop)
    {
        (_socket, _handler, _limits, _clock, _stop) = (socket, handler, limits, clock, stop);
        _stream = new NetworkStream(socket, ownsSocket: true);
        _reader = new ByteReader(_stream);
        _tooLong = new CancellationTokenSource(Timeout.InfiniteTimeSpan, clock);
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
        using var either = CancellationTokenSource.CreateLinkedTokenSource(_stop, _tooLong.Token);
        try
        {
            return await _reader.WaitForBytesAsync(either.Token);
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

        await WriteAsync(response.ToHead(keepsOpen, _clock.GetUtcNow()));
        if (!isHeadRequest) await WriteAsync(response.Body);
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
        await _stream.WriteAsync(response.ToHead(keepsOpen: false, _clock.GetUtcNow()), last.Token);
        await _stream.WriteAsync(response.Body, last.Token);
        return false;
    }

    private Task ContinueAsync() => WriteAsync("HTTP/1.1 100 Continue\r\n\r\n"u8.ToArray());

    private async Task WriteAsync(ReadOnlyMemory<byte> bytes)
    {
        _tooLong.CancelAfter(_limits.Write);
        await _stream.WriteAsync(bytes, _tooLong.Token);
    }

    private static bool WantsClose(RequestHead head) =>
        head.Headers.Any(header => header.Name.Equals("Connection", StringComparison.OrdinalIgnoreCase)
            && header.Value.Split(',', StringSplitOptions.TrimEntries).Contains("close", StringComparer.OrdinalIgnoreCase));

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
        _tooLong.Dispose();
        _stream.Dispose();
    }
}
```
:::

:::solution Hearthserve/Server.cs and Program.cs (changed)
```csharp
using System.Net;
using System.Net.Sockets;

namespace Hearthserve;

/// <summary>Accepts connections, but never more than the limit at once.</summary>
public sealed class Server(IPEndPoint address, Handler handler, Limits? limits = null, TimeProvider? clock = null) : IDisposable
{
    private readonly Limits _limits = limits ?? new Limits();
    private readonly TcpListener _listener = new(address);
    private readonly SemaphoreSlim _places = new((limits ?? new Limits()).Connections);
    private int _open;

    public int Open => Volatile.Read(ref _open);

    public IPEndPoint Start()
    {
        _listener.Start();
        return (IPEndPoint)_listener.LocalEndpoint;      // with port 0, the system chooses one
    }

    /// <summary>After the stop signal, requests that have begun are still answered.</summary>
    public async Task RunAsync(CancellationToken stop)
    {
        try
        {
            while (true)
            {
                await _places.WaitAsync(stop);      // the others wait in the system's queue, and cost us nothing
                Socket socket = await _listener.AcceptSocketAsync(stop);
                _ = ServeAsync(socket, stop);
            }
        }
        catch (OperationCanceledException)
        {
            _listener.Stop();
        }
        for (int i = 0; i < 300 && Open > 0; i++) await Task.Delay(100, CancellationToken.None);
    }

    private async Task ServeAsync(Socket socket, CancellationToken stop)
    {
        Interlocked.Increment(ref _open);
        try
        {
            socket.NoDelay = true;
            using var connection = new Connection(socket, handler, _limits, clock ?? TimeProvider.System, stop);
            await connection.RunAsync();
        }
        catch (Exception problem)
        {
            Console.Error.WriteLine($"this is a bug: {problem}");      // it ends one connection, and not the whole server
        }
        finally
        {
            Interlocked.Decrement(ref _open);
            _places.Release();
        }
    }

    public void Dispose()
    {
        _listener.Dispose();
        _places.Dispose();
    }
}
```

```csharp
using System.Net;
using System.Runtime.InteropServices;
using Hearthserve;
using Hearthserve.Core;

using var stop = new CancellationTokenSource();
using PosixSignalRegistration onTerm = PosixSignalRegistration.Create(PosixSignal.SIGTERM, Stop);      // systemd, and kill
using PosixSignalRegistration onInt = PosixSignalRegistration.Create(PosixSignal.SIGINT, Stop);        // Ctrl+C

using var server = new Server(new IPEndPoint(IPAddress.Loopback, 8080), DescribeAsync);
Console.WriteLine($"listening on http://{server.Start()}");
await server.RunAsync(stop.Token);

void Stop(PosixSignalContext signal)
{
    signal.Cancel = true;      // we end by ourselves, when everybody is served
    stop.Cancel();
}

// Tells the visitor what we understood.
static async Task<Response> DescribeAsync(Request request, CancellationToken stop)
{
    byte[] body = await request.Body.ReadAllAsync(limit: 1024 * 1024);
    IEnumerable<string> lines = request.Head.Headers.Select(header => $"  {header.Name} = {header.Value}\n");
    return new Response(200, $"{request.Head.Method} {request.Head.Target}\n{string.Concat(lines)}  and a body of {body.Length} bytes\n").With("Content-Type", "text/plain; charset=utf-8");
}
```
:::

:::solution Hearthserve.Tests/Hearthserve.Tests.csproj (changed)
```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <NoWarn>$(NoWarn);CA1707</NoWarn> <!-- underscores make test names readable -->
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Hearthserve.Core\Hearthserve.Core.csproj" />
    <ProjectReference Include="..\Hearthserve\Hearthserve.csproj" />
  </ItemGroup>

</Project>
```
:::

:::solution Hearthserve.Tests/FramingTests.cs and ServerTests.cs
```csharp
using System.Text;
using Hearthserve.Core;

namespace Hearthserve.Tests;

public class FramingTests
{
    private static BodyLength Of(string headers, int version = 1)
    {
        var complete = (Complete)RequestParser.Parse(Encoding.Latin1.GetBytes($"POST / HTTP/1.{version}\r\nHost: a\r\n{headers}\r\n")).Value!;
        return Framing.Of(complete.Head);
    }

    [Fact]
    public void Where_a_request_ends()
    {
        Assert.Equal(new FixedLength(0), Of("").Value);
        Assert.Equal(new FixedLength(17), Of("Content-Length: 17\r\n").Value);
        Assert.Equal(new Chunked(), Of("Transfer-Encoding: Chunked\r\n").Value);
    }

    [Theory]
    [InlineData("Content-Length: 5\r\nTransfer-Encoding: chunked\r\n")]
    [InlineData("Content-Length: 5\r\nContent-Length: 6\r\n")]
    [InlineData("Content-Length: 5\r\nContent-Length: 5\r\n")]
    [InlineData("Content-Length: 5, 5\r\n")]
    [InlineData("Content-Length: +5\r\n")]
    [InlineData("Content-Length: -5\r\n")]
    [InlineData("Content-Length: 0x5\r\n")]
    [InlineData("Content-Length: 5 5\r\n")]
    [InlineData("Content-Length: \r\n")]
    [InlineData("Content-Length: 99999999999999999999\r\n")]
    [InlineData("Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked\r\n")]
    [InlineData("Transfer-Encoding: identity\r\n")]
    [InlineData("Transfer-Encoding: gzip, chunked\r\n")]
    [InlineData("Transfer-Encoding: xchunked\r\n")]
    public void What_is_doubtful_is_refused(string headers) => Assert.IsType<Refused>(Of(headers).Value);

    [Fact]
    public void The_old_version_has_no_pieces() => Assert.IsType<Refused>(Of("Transfer-Encoding: chunked\r\n", version: 0).Value);

    [Theory]
    [InlineData("0", 0)]
    [InlineData("1a3", 0x1a3)]
    [InlineData("1A3;name=value", 0x1a3)]
    [InlineData("", null)]
    [InlineData("-1", null)]
    [InlineData("+1", null)]
    [InlineData(" 1", null)]
    [InlineData("1 ", null)]
    [InlineData("0x1", null)]
    [InlineData("12345678", null)]
    public void The_length_of_a_piece(string line, int? expected) => Assert.Equal(expected, Framing.ChunkLength(Encoding.ASCII.GetBytes(line)));
}
```

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;
using Microsoft.Extensions.Time.Testing;

namespace Hearthserve.Tests;

public sealed class ServerTests : IDisposable
{
    private const string Get = "GET /hello HTTP/1.1\r\nHost: a\r\n\r\n";
    private const string GetAndClose = "GET /bye HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n";

    private readonly CancellationTokenSource _stop = new();
    private readonly FakeTimeProvider _clock = new(new DateTimeOffset(2026, 12, 1, 8, 0, 0, TimeSpan.Zero));
    private readonly Server _server;
    private readonly IPEndPoint _address;
    private readonly Task _running;

    public ServerTests()
    {
        _server = new Server(new IPEndPoint(IPAddress.Loopback, 0), AnswerAsync, new Limits { Connections = 5 }, _clock);
        _address = _server.Start();
        _running = _server.RunAsync(_stop.Token);
    }

    // Says what it got, so that the tests can see it.
    private static async Task<Response> AnswerAsync(Request request, CancellationToken stop)
    {
        if (request.Head.Target == "/crash") throw new InvalidOperationException("secret details");
        if (request.Head.Target == "/ignore") return new Response(200, "[ignored]");
        byte[] body = await request.Body.ReadAllAsync(limit: 100_000);
        return new Response(200, $"[{request.Head.Method} {request.Head.Target} {Encoding.UTF8.GetString(body)}]");
    }

    public void Dispose()
    {
        _stop.Cancel();
        _server.Dispose();
        _stop.Dispose();
    }

    private async Task<NetworkStream> ConnectAsync()
    {
        var socket = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true };
        await socket.ConnectAsync(_address);
        return new NetworkStream(socket, ownsSocket: true);
    }

    private static ValueTask SendAsync(NetworkStream stream, string text) => stream.WriteAsync(Encoding.Latin1.GetBytes(text));

    private static async Task<string> ReadToEndAsync(NetworkStream stream)
    {
        using var reader = new StreamReader(stream, Encoding.Latin1, leaveOpen: true);
        return await reader.ReadToEndAsync().WaitAsync(TimeSpan.FromSeconds(10));
    }

    /// <summary>Reads until the text appears.</summary>
    private static async Task<string> ReadUntilAsync(NetworkStream stream, string end)
    {
        var text = new StringBuilder();
        var one = new byte[1];
        while (!text.ToString().EndsWith(end, StringComparison.Ordinal) && await stream.ReadAsync(one).AsTask().WaitAsync(TimeSpan.FromSeconds(10)) > 0) text.Append((char)one[0]);
        return text.ToString();
    }

    /// <summary>Sends the pieces one after the other, says "that's all", and returns everything that comes back.</summary>
    private async Task<string> TalkAsync(params string[] pieces)
    {
        NetworkStream stream = await ConnectAsync();
        foreach (string piece in pieces)
        {
            await SendAsync(stream, piece);
            if (pieces.Length > 1) await Task.Delay(2);
        }
        stream.Socket.Shutdown(SocketShutdown.Send);
        return await ReadToEndAsync(stream);
    }

    private static string[] Answers(string text) => [.. text.Split('[').Skip(1).Select(part => part[..part.IndexOf(']', StringComparison.Ordinal)])];

    [Fact]
    public async Task A_client_from_somebody_else_understands_us()
    {
        using var http = new HttpClient();
        Assert.Equal("[GET /hello ]", await http.GetStringAsync($"http://{_address}/hello"));

        using var known = new StringContent("with a length");
        Assert.Equal("[POST /a with a length]", await (await http.PostAsync($"http://{_address}/a", known)).Content.ReadAsStringAsync());

        using var pieces = new HttpRequestMessage(HttpMethod.Post, $"http://{_address}/b") { Content = new StringContent("in pieces") };
        pieces.Headers.TransferEncodingChunked = true;
        Assert.Equal("[POST /b in pieces]", await (await http.SendAsync(pieces)).Content.ReadAsStringAsync());
    }

    [Fact]
    public async Task Requests_come_one_after_the_other_on_one_connection()
    {
        string all = await TalkAsync(Get
            + "POST /a HTTP/1.1\r\nHost: a\r\nContent-Length: 3\r\n\r\nabc"
            + "POST /b HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n2;x=y\r\nde\r\n0\r\nTrailer: x\r\n\r\n"
            + GetAndClose + Get);
        Assert.Equal(["GET /hello ", "POST /a abc", "POST /b abcde", "GET /bye "], Answers(all));
    }

    [Fact]
    public async Task It_does_not_matter_how_the_bytes_are_cut()
    {
        const string request = "POST /a HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n0\r\n\r\n" + GetAndClose;
        Assert.Equal(["POST /a abc", "GET /bye "], Answers(await TalkAsync([.. request.Select(letter => letter.ToString())])));
    }

    [Fact]
    public async Task A_body_that_nobody_read_is_not_the_next_request()
    {
        string hidden = "GET /secret HTTP/1.1\r\nHost: a\r\n\r\n";
        string all = await TalkAsync($"POST /ignore HTTP/1.1\r\nHost: a\r\nContent-Length: {hidden.Length}\r\n\r\n{hidden}{GetAndClose}");
        Assert.Equal(["ignored", "GET /bye "], Answers(all));
    }

    [Theory]
    [InlineData("HELLO\r\n\r\n", 400)]
    [InlineData("GET / HT", 400)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 5\r\n\r\nabc", 400)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n", 400)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nabc\r\n0\r\n\r\n", 400)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\nzz\r\nabc\r\n0\r\n\r\n", 400)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 100001\r\n\r\n", 413)]
    [InlineData("POST / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: gzip\r\n\r\n", 501)]
    public async Task After_a_wrong_request_there_is_one_answer_and_then_it_ends(string request, int status)
    {
        string all = await TalkAsync(request.EndsWith("HT", StringComparison.Ordinal) || request.EndsWith("\nabc", StringComparison.Ordinal) ? [request] : [request + Get]);
        Assert.StartsWith($"HTTP/1.1 {status} ", all, StringComparison.Ordinal);
        Assert.Equal(1, all.Split("HTTP/1.1 ").Length - 1);
        Assert.Contains("Connection: close\r\n", all, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_client_that_is_still_sending_gets_our_no()
    {
        string all = await TalkAsync("POST / HTTP/1.1\r\nHost: a\r\nContent-Length: 900000\r\n\r\n" + new string('x', 900_000));
        Assert.StartsWith("HTTP/1.1 413 ", all, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_head_that_never_ends_is_thrown_out_however_busy_it_looks()
    {
        using NetworkStream stream = await ConnectAsync();
        await SendAsync(stream, "GET / HTTP/1.1\r\n");
        Task<string> answer = ReadToEndAsync(stream);
        for (int second = 0; second < 11 && !answer.IsCompleted; second++)
        {
            await Task.Delay(20);
            _clock.Advance(TimeSpan.FromSeconds(1));
            try { await SendAsync(stream, "X-Still: here\r\n"); } catch (IOException) { }
        }
        Assert.StartsWith("HTTP/1.1 408 ", await answer, StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_quiet_connection_is_closed_after_a_while()
    {
        using NetworkStream stream = await ConnectAsync();
        await SendAsync(stream, Get);
        await ReadUntilAsync(stream, "]");
        await Task.Delay(50);

        _clock.Advance(TimeSpan.FromSeconds(30));

        Assert.Equal("", await ReadToEndAsync(stream));
    }

    [Fact]
    public async Task A_client_that_asks_first_is_told_to_go_on()
    {
        using NetworkStream stream = await ConnectAsync();
        await SendAsync(stream, "POST /a HTTP/1.1\r\nHost: a\r\nContent-Length: 3\r\nExpect: 100-continue\r\n\r\n");
        Assert.Equal("HTTP/1.1 100 Continue\r\n\r\n", await ReadUntilAsync(stream, "\r\n\r\n"));
        await SendAsync(stream, "abc");
        Assert.EndsWith("[POST /a abc]", await ReadUntilAsync(stream, "]"), StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_crash_is_a_500_without_details()
    {
        string all = await TalkAsync("GET /crash HTTP/1.1\r\nHost: a\r\n\r\n" + GetAndClose);
        Assert.StartsWith("HTTP/1.1 500 ", all, StringComparison.Ordinal);
        Assert.DoesNotContain("secret", all, StringComparison.Ordinal);
        Assert.Equal(["GET /bye "], Answers(all));
    }

    [Fact]
    public async Task Only_so_many_at_once()
    {
        List<NetworkStream> open = [];
        for (int i = 0; i < 8; i++) open.Add(await ConnectAsync());
        await Task.Delay(100);
        Assert.Equal(5, _server.Open);

        for (int i = 0; i < 5; i++) open[i].Dispose();
        await SendAsync(open[7], Get);
        Assert.EndsWith("[GET /hello ]", await ReadUntilAsync(open[7], "]"), StringComparison.Ordinal);
        open.ForEach(stream => stream.Dispose());
    }

    [Fact]
    public async Task Stopping_closes_quiet_connections_and_ends()
    {
        using NetworkStream stream = await ConnectAsync();
        await SendAsync(stream, Get);
        await ReadUntilAsync(stream, "]");

        await _stop.CancelAsync();

        Assert.Equal("", await ReadToEndAsync(stream));
        stream.Close();
        await _running.WaitAsync(TimeSpan.FromSeconds(5));
    }

    [Fact]
    public void A_header_cannot_smuggle_in_another_one() => Assert.Throws<ArgumentException>(() => new Response(200).With("Location", "/a\r\nSet-Cookie: b=c"));
}
```
:::

`RequestBody.cs`, `Limits.cs` and `Pace.cs` are in the steps above, complete.

## Self-check

> [!CHECK]
> - How can a comment become a request?
> - Why do we refuse a request with a length and with pieces?
> - Why isn't "ten seconds without a byte" a good limit?
> - What happens to an answer if you close the socket while bytes are unread?
> - Why does one mistake end the whole connection?

## Checkpoint

66 tests. Connections stay open, bodies end where they should, and slow guests are shown the door. Now it needs something to give away. Next: [F3.3: One folder and nothing else](/tracks/csharp-full-scale/f3-3-files).
