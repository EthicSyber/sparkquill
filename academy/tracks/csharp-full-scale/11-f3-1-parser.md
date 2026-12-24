---
title: "F3.1: What a browser really sends"
group: "Level 3: Engine (hearthserve)"
summary: Start a web server from bare sockets. Read a request byte by byte as the specification describes it, and refuse everything else.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

Until now, somebody else took care of the web. You wrote `MapPost`, and a request arrived, clean and complete. In this level you build what's below that: **hearthserve**, a web server that starts with nothing but a socket. At the end it serves files, over encrypted connections, faster than you'd think, and it's compared with Kestrel, the server inside ASP.NET.

You won't replace that server. But you'll know what it does for you, and you'll have built something **from a specification**. That's its own skill, and rarer than you'd expect.

First, it only tells you what it understood:

```text
$ curl -A me http://127.0.0.1:8080/hello?a=1
GET /hello?a=1
  Host = 127.0.0.1:8080
  User-Agent = me
  Accept = */*
```

## What you'll learn

- What HTTP looks like on the wire
- Why a connection is a stream and not a row of messages
- Reading a specification and turning it into code
- A result type for "yes", "no" and "not yet"
- Testing with 200,000 broken requests

## Break it: twenty lines are enough, right?

HTTP is text. So: read it, cut it into lines, take the second word:

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;

var listener = new TcpListener(IPAddress.Loopback, 8081);
listener.Start();
while (true)
{
    using TcpClient client = await listener.AcceptTcpClientAsync();
    NetworkStream stream = client.GetStream();

    var buffer = new byte[8192];
    int count = await stream.ReadAsync(buffer);
    string[] lines = Encoding.UTF8.GetString(buffer, 0, count).Split('\n');
    string path = lines[0].Split(' ')[1];

    string text = $"you asked for {path}";
    await stream.WriteAsync(Encoding.UTF8.GetBytes($"HTTP/1.1 200 OK\r\nContent-Length: {text.Length}\r\n\r\n{text}"));
}
```

A request looks like this. Each line ends with `\r\n`, and an empty line says "that's all":

```text
GET /hello HTTP/1.1\r\n
Host: a\r\n
\r\n
```

`nc` sends exactly what you give it, so it's our tool for this level. (On Windows, use WSL.) A whole request works:

```text
$ printf 'GET /hello HTTP/1.1\r\nHost: a\r\n\r\n' \
    | nc 127.0.0.1 8081
HTTP/1.1 200 OK
Content-Length: 20

you asked for /hello
```

Now the same request in two pieces, a tenth of a second apart. Networks do that all the time:

```text
$ (printf 'GET /hel'; sleep 0.1; \
   printf 'lo HTTP/1.1\r\nHost: a\r\n\r\n') \
    | nc 127.0.0.1 8081
HTTP/1.1 200 OK
Content-Length: 18

you asked for /hel
```

It answered, politely and wrongly. And now somebody who doesn't speak HTTP at all:

```text
$ printf 'HELLO\r\n\r\n' | nc 127.0.0.1 8081
$ curl http://127.0.0.1:8081/hello
curl: (7) Failed to connect to 127.0.0.1 port 8081
```

The second word doesn't exist, so there's an `IndexOutOfRangeException`, and **the whole server is gone**. Five letters from a stranger switched it off for everybody.

The first mistake is the important one. **A connection is a stream of bytes, without any borders.** What the other side sent with one call may arrive in ten pieces, and ten things may arrive in one. `ReadAsync` gives you "some bytes", and you have to find out by yourself where a request ends.

## Step 1: the projects

```console
$ mkdir hearthserve && cd hearthserve
$ dotnet new sln -n Hearthserve
$ dotnet new classlib -n Hearthserve.Core
$ dotnet new console -n Hearthserve
$ dotnet new xunit -n Hearthserve.Tests
$ dotnet sln add Hearthserve.Core Hearthserve
$ dotnet sln add Hearthserve.Tests
$ dotnet add Hearthserve reference Hearthserve.Core
$ dotnet add Hearthserve.Tests reference Hearthserve
$ dotnet add Hearthserve.Tests reference Hearthserve.Core
$ dotnet new gitignore
```

Delete `Class1.cs` and `UnitTest1.cs`, and take the project files from [the files](#the-files).

It's the split you know from level 1. The core decides what bytes **mean**, and has never heard of a socket. The edge moves bytes, and doesn't care what they mean.

## Step 2: read the specification

HTTP/1.1 is described in two documents: RFC 9110 says what things mean, and **RFC 9112** how they look as bytes. They're long, but the part for today fits on a few pages (sections 2 to 5). It's written with small rules like this one:

```text
request-line = method SP
               request-target SP
               HTTP-version

field-line   = field-name ":"
               OWS field-value OWS
```

`SP` is **one** space. `OWS` is "optional white space". A name is a `token`, and there's a list of the characters that a token may have. So `Host : a`, with a space before the colon, is wrong.

Does that matter? It once did, a lot. Some servers ignored such a line, and others accepted it. With two different ones in a row, an attacker could send a request that each of them understood differently. The RFC now says in section 5.1 that a server **must** refuse it with a 400. Many of these picky sentences are scars.

That gives us our rule for this level: **what isn't exactly right is refused.** You'll often hear the opposite advice, to be generous with what others send. For a program that stands on the open internet, that has turned out to be a bad idea.

## Step 3: three answers

A parser usually says "yes" or "no". Ours needs a third answer:

```csharp
/// <summary>The bytes so far are fine, but the empty line hasn't come yet.</summary>
public sealed record Incomplete;

/// <param name="Length">So many bytes belong to the head. What comes after them is the body, or the next request.</param>
public sealed record Complete(RequestHead Head, int Length);

/// <summary>This will never be a request, whatever comes next.</summary>
public sealed record Refused(int Status, string Reason);

public union ParseResult(Incomplete, Complete, Refused);
```

`Incomplete` means: nothing is wrong, but you have to come back with more bytes. The `union` says that there are exactly these three. The compiler complains if a `switch` forgets one.

Note what `Complete` carries: the head **and** its length in bytes. What comes after that belongs to somebody else.

## Step 4: the parser

```csharp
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

    var headers = new List<Header>();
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
```

Read it once with the rules of the RFC beside it. A few things on the way:

**The end first.** As long as `\r\n\r\n` isn't there, we decide nothing at all. That makes the rest easy, since every line is complete.

**Bytes, not text.** The input is `ReadOnlySpan<byte>`, a window on memory that somebody else owns. Taking a part of it copies nothing. Strings are only made at the very end, when everything has been checked.

**Lists of what's allowed.** `ContainsAnyExcept(Token)` asks "is there anything that isn't on the list?". The other way round, a list of forbidden characters always misses one.

**A limit for everything.** 16 KB for the head and 100 headers. Without a limit, somebody sends a header that never ends, and we'd store it until the memory is full.

```csharp
// "token" in the RFC. Header names and methods are made of these.
private static readonly SearchValues<byte> Token = SearchValues.Create("!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"u8);
private static readonly SearchValues<byte> Visible = SearchValues.Create([.. Enumerable.Range(0x21, 0x7E - 0x21 + 1).Select(value => (byte)value)]);

// Everything but control characters. A tab is allowed, and so are bytes over 127, though nobody knows their meaning.
private static readonly SearchValues<byte> InValue = SearchValues.Create([(byte)'\t', .. Enumerable.Range(0x20, 0xFF - 0x20 + 1).Where(value => value != 0x7F).Select(value => (byte)value)]);
```

`SearchValues` prepares such a list once. After that, it checks 16 or 32 bytes at a time, with special instructions of the processor.

## Step 5: come back with more

```csharp
using Hearthserve.Core;

namespace Hearthserve;

/// <summary>Reads from a connection into one buffer. What came too early stays in it for the next one who asks.</summary>
public sealed class ByteReader(Stream stream)
{
    private readonly byte[] _buffer = new byte[RequestParser.MaxHead + 1];
    private int _start, _end;      // what we have, and nobody took yet

    /// <summary>The next head, or why there isn't one. Null: the other side is done and closed the connection.</summary>
    public async Task<ParseResult?> ReadHeadAsync(CancellationToken stop)
    {
        while (true)
        {
            ParseResult result = RequestParser.Parse(_buffer.AsSpan(_start.._end));
            switch (result)
            {
                case Complete complete:
                    _start += complete.Length;
                    return result;
                case Refused:
                    return result;
            }

            if (await ReadMoreAsync(stop)) continue;
            if (_start == _end) return null;
            return new Refused(400, "the connection ended in the middle of a request");
        }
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

One buffer, and two numbers that say which part of it is filled. After each read, the parser gets another chance. It starts from the beginning each time. That sounds wasteful, but a head nearly always arrives in one or two pieces.

What came too early **stays in the buffer**. Nobody needs it today. In the next lesson, it'll be the beginning of the next request, and forgetting it would be a nasty bug.

The buffer has room for one byte more than the longest head. So when it's full, the parser has certainly said "too long", and the loop can't get stuck.

## Step 6: one bad guest isn't the end

```csharp
public async Task RunAsync(CancellationToken stop)
{
    while (true)
    {
        TcpClient client = await _listener.AcceptTcpClientAsync(stop);
        _ = ServeAsync(client, stop);
    }
}

private async Task ServeAsync(TcpClient client, CancellationToken stop)
{
    using (client)
    {
        try
        {
            NetworkStream stream = client.GetStream();
            ParseResult? result = await new ByteReader(stream).ReadHeadAsync(stop);
            if (result is null) return;
            Response response = result switch
            {
                Complete complete => handler(complete.Head),
                Refused refused => new Response(refused.Status, refused.Reason + "\n"),
                _ => throw new InvalidOperationException("the reader only returns finished results"),
            };
            await stream.WriteAsync(ToBytes(response), stop);
        }
        catch (Exception problem) when (problem is IOException or OperationCanceledException)
        {
            // The other side is gone, or we're stopping.
        }
    }
}
```

Each connection gets its own task, and each has its own `try`. If the other side disappears, only this one ends. And a refusal is a normal result with an answer, not an exception.

```text
$ printf 'HELLO\r\n\r\n' | nc 127.0.0.1 8080
HTTP/1.1 400 Bad Request
...
the first line needs a method, a target
and a version
```

After that, the server is still there.

## Step 7: 200,000 broken requests

The most important test is only a few lines long:

```csharp
[Fact]
public void Random_bytes_never_make_it_stumble()
{
    var random = new Random(1);
    byte[] good = Encoding.Latin1.GetBytes(Good);
    for (int i = 0; i < 200_000; i++)
    {
        byte[] bytes = [.. good];
        for (int change = random.Next(1, 4); change > 0; change--) bytes[random.Next(bytes.Length)] = (byte)random.Next(256);

        if (RequestParser.Parse(bytes) is Complete complete)
        {
            Assert.InRange(complete.Length, 4, bytes.Length);
            Assert.DoesNotContain(complete.Head.Headers, header => header.Value.AsSpan().ContainsAny('\r', '\n', '\0'));
        }
    }
}
```

It takes a good request, changes up to three bytes, and doesn't say what should come out. It only says what must **never** happen: an exception, a length that doesn't fit, or a line break inside a value. That's called **fuzzing**. The seed is fixed, so if it fails on your computer, it fails on mine as well.

And two more that would have caught the twenty lines from the start:

```csharp
[Fact]
public void Every_beginning_of_a_request_is_incomplete()
{
    for (int length = 0; length < Good.Length; length++) Assert.IsType<Incomplete>(Parse(Good[..length]).Value);
}
```

```csharp
[Fact]
public async Task It_does_not_matter_how_the_bytes_are_cut()
{
    const string request = "GET /hello HTTP/1.1\r\nHost: example.org\r\n\r\n";
    string whole = await SendAsync(request);
    Assert.EndsWith("GET /hello", whole, StringComparison.Ordinal);
    Assert.Equal(whole, await SendAsync([.. request.Select(letter => letter.ToString())]));
}
```

## Practice

**1.** Which of these are refused, and why?

```text
a)  GET  / HTTP/1.1
b)  G(T / HTTP/1.1
c)  get / HTTP/1.1
d)  GET /zoë HTTP/1.1
```

:::answer
a) Refused. There are two spaces, so the target would start with one.

b) Refused. `(` isn't allowed in a token.

c) Accepted! Methods are case-sensitive, so `get` isn't `GET`. But it's a valid token, and the parser doesn't know which methods exist. Whoever answers has to say "I don't know this method".

d) Refused. A target only has visible ASCII characters. A browser sends `/zo%C3%AB` instead.
:::

**2.** Add a method to `RequestHead` that returns one value from the address: for `/x?a=b%20c`, `Query("a")` is `b c`.

:::hint
`Uri.UnescapeDataString` turns `%20` into a space. In this part of an address, a `+` is a space too. Cut first, and decode after that.
:::

:::solution
```csharp
public string? Query(string name)
{
    int start = Target.IndexOf('?');
    if (start < 0) return null;
    foreach (string pair in Target[(start + 1)..].Split('&'))
    {
        string[] parts = pair.Split('=', 2);
        if (Decode(parts[0]) != name) continue;
        return parts.Length == 2 ? Decode(parts[1]) : "";
    }
    return null;

    static string Decode(string text) =>
        Uri.UnescapeDataString(text.Replace('+', ' '));
}
```

If you decoded first, a `%26` inside a value would become an `&` and cut the value in two. "First cut, then decode" will come back in F3.3, and there it's about security.
:::

**3.** The parser starts from the beginning each time a piece arrives. How could somebody use that against us?

:::answer
By sending a long head one byte at a time. For 16,000 bytes, the parser would look at 16,000 beginnings, together about 128 million bytes. That sounds like much, but `IndexOf` reads several gigabytes per second, so it's a few hundredths of a second of work. The attacker has to send 16,000 packets for that. It's not a good deal for them, but it's the right question to ask.

What hurts more is that such a connection stays open for as long as they like. That's for the next lesson.
:::

## The files

:::solution The project files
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

`Hearthserve.Core.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk" />
```

`Hearthserve.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <AssemblyName>hearthserve</AssemblyName>
    <RootNamespace>Hearthserve</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="..\Hearthserve.Core\Hearthserve.Core.csproj" />
  </ItemGroup>

</Project>
```

`Hearthserve.Tests.csproj`, in its folder:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
    <NoWarn>$(NoWarn);CA1707</NoWarn> <!-- underscores make test names readable -->
  </PropertyGroup>

  <ItemGroup>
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

:::solution Hearthserve.Core/RequestHead.cs and RequestParser.cs
```csharp
namespace Hearthserve.Core;

public readonly record struct Header(string Name, string Value);

/// <summary>The first part of a request: everything before the empty line.</summary>
public sealed record RequestHead(string Method, string Target, int MinorVersion, IReadOnlyList<Header> Headers)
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

    public int Count(string name) => Headers.Count(header => header.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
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

        var headers = new List<Header>();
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

:::solution Hearthserve/Server.cs, ReasonPhrases.cs and Program.cs
```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;
using Hearthserve.Core;

namespace Hearthserve;

public sealed record Response(int Status, string Text);

/// <summary>Accepts connections, and answers one request on each.</summary>
public sealed class Server(IPEndPoint address, Func<RequestHead, Response> handler) : IDisposable
{
    private readonly TcpListener _listener = new(address);

    public IPEndPoint Start()
    {
        _listener.Start();
        return (IPEndPoint)_listener.LocalEndpoint;      // with port 0, the system chooses one
    }

    public async Task RunAsync(CancellationToken stop)
    {
        while (true)
        {
            TcpClient client = await _listener.AcceptTcpClientAsync(stop);
            _ = ServeAsync(client, stop);
        }
    }

    private async Task ServeAsync(TcpClient client, CancellationToken stop)
    {
        using (client)
        {
            try
            {
                NetworkStream stream = client.GetStream();
                ParseResult? result = await new ByteReader(stream).ReadHeadAsync(stop);
                if (result is null) return;
                Response response = result switch
                {
                    Complete complete => handler(complete.Head),
                    Refused refused => new Response(refused.Status, refused.Reason + "\n"),
                    _ => throw new InvalidOperationException("the reader only returns finished results"),
                };
                await stream.WriteAsync(ToBytes(response), stop);
            }
            catch (Exception problem) when (problem is IOException or OperationCanceledException)
            {
                // The other side is gone, or we're stopping.
            }
        }
    }

    private static byte[] ToBytes(Response response)
    {
        byte[] body = Encoding.UTF8.GetBytes(response.Text);
        string head = $"HTTP/1.1 {response.Status} {ReasonPhrases.Get(response.Status)}\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: {body.Length}\r\nConnection: close\r\n\r\n";
        return [.. Encoding.ASCII.GetBytes(head), .. body];
    }

    public void Dispose() => _listener.Dispose();
}
```

```csharp
namespace Hearthserve;

public static class ReasonPhrases
{
    public static string Get(int status) => status switch
    {
        200 => "OK",
        400 => "Bad Request",
        404 => "Not Found",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        505 => "HTTP Version Not Supported",
        _ => "",
    };
}
```

```csharp
using System.Net;
using Hearthserve;
using Hearthserve.Core;

using var server = new Server(new IPEndPoint(IPAddress.Loopback, 8080), Describe);
Console.WriteLine($"listening on http://{server.Start()}");
await server.RunAsync(CancellationToken.None);

// Tells the visitor what we understood.
static Response Describe(RequestHead head)
{
    IEnumerable<string> lines = head.Headers.Select(header => $"  {header.Name} = {header.Value}\n");
    return new Response(200, $"{head.Method} {head.Target}\n{string.Concat(lines)}");
}
```
:::

:::solution Hearthserve.Tests/RequestParserTests.cs and ServerTests.cs
```csharp
using System.Text;
using Hearthserve.Core;

namespace Hearthserve.Tests;

public class RequestParserTests
{
    private const string Good = "GET /a?b=c HTTP/1.1\r\nHost: example.org\r\nAccept:  text/html \r\nX-Empty:\r\n\r\n";

    private static ParseResult Parse(string text) => RequestParser.Parse(Encoding.Latin1.GetBytes(text));

    private static int StatusOf(string text) => Parse(text) is Refused refused ? refused.Status : 0;

    [Fact]
    public void A_request_is_taken_apart()
    {
        var complete = Assert.IsType<Complete>(Parse(Good + "the next one").Value);

        Assert.Equal(Good.Length, complete.Length);
        Assert.Equal(("GET", "/a?b=c", 1), (complete.Head.Method, complete.Head.Target, complete.Head.MinorVersion));
        Assert.Equal([new Header("Host", "example.org"), new Header("Accept", "text/html"), new Header("X-Empty", "")], complete.Head.Headers);
        Assert.Equal("example.org", complete.Head["HOST"]);
    }

    [Fact]
    public void Every_beginning_of_a_request_is_incomplete()
    {
        for (int length = 0; length < Good.Length; length++) Assert.IsType<Incomplete>(Parse(Good[..length]).Value);
    }

    [Theory]
    [InlineData("GET  / HTTP/1.1\r\nHost: a\r\n\r\n")]                          // two spaces
    [InlineData("GET /a b HTTP/1.1\r\nHost: a\r\n\r\n")]                        // a space in the target
    [InlineData("GET /\r\nHost: a\r\n\r\n")]                                    // no version
    [InlineData("GET / HTTP/1.1 \r\nHost: a\r\n\r\n")]                          // a space at the end
    [InlineData("G(T / HTTP/1.1\r\nHost: a\r\n\r\n")]
    [InlineData("GET / http/1.1\r\nHost: a\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost : a\r\n\r\n")]                          // a space before the colon
    [InlineData("GET / HTTP/1.1\r\nHost: a\r\n X: folded\r\n\r\n")]             // a line that continues the one before
    [InlineData("GET / HTTP/1.1\r\nHost: a\r\nno colon\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a\r\n: no name\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a\nX: b\r\n\r\n")]                     // a \n without its \r
    [InlineData("GET / HTTP/1.1\r\nHost: a\r\nX: a\0b\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\n\r\n")]                                      // no Host
    [InlineData("GET / HTTP/1.1\r\nHost: a\r\nhost: b\r\n\r\n")]                // two of them
    [InlineData("\r\n\r\n")]
    public void Nonsense_is_refused(string text) => Assert.Equal(400, StatusOf(text));

    [Fact]
    public void Only_version_1_is_spoken()
    {
        Assert.Equal(505, StatusOf("GET / HTTP/2.0\r\nHost: a\r\n\r\n"));
        Assert.IsType<Complete>(Parse("GET / HTTP/1.0\r\n\r\n").Value);      // Host is younger than HTTP/1.0
    }

    [Fact]
    public void There_is_a_limit_for_everything()
    {
        string many = string.Concat(Enumerable.Range(0, RequestParser.MaxHeaders).Select(number => $"X-{number}: a\r\n"));
        Assert.Equal(431, StatusOf($"GET / HTTP/1.1\r\nHost: a\r\n{many}\r\n"));
        Assert.Equal(431, StatusOf($"GET / HTTP/1.1\r\nHost: a\r\nX: {new string('x', RequestParser.MaxHead)}"));      // and it isn't even finished
        Assert.Equal(0, StatusOf($"GET / HTTP/1.1\r\nHost: a\r\nX: {new string('x', RequestParser.MaxHead - 100)}\r\n\r\n"));
    }

    [Fact]
    public void Random_bytes_never_make_it_stumble()
    {
        var random = new Random(1);
        byte[] good = Encoding.Latin1.GetBytes(Good);
        for (int i = 0; i < 200_000; i++)
        {
            byte[] bytes = [.. good];
            for (int change = random.Next(1, 4); change > 0; change--) bytes[random.Next(bytes.Length)] = (byte)random.Next(256);

            if (RequestParser.Parse(bytes) is Complete complete)
            {
                Assert.InRange(complete.Length, 4, bytes.Length);
                Assert.DoesNotContain(complete.Head.Headers, header => header.Value.AsSpan().ContainsAny('\r', '\n', '\0'));
            }
        }
    }
}
```

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;

namespace Hearthserve.Tests;

public sealed class ServerTests : IDisposable
{
    private readonly CancellationTokenSource _stop = new();
    private readonly Server _server = new(new IPEndPoint(IPAddress.Loopback, 0), head => new Response(200, $"{head.Method} {head.Target}"));
    private readonly IPEndPoint _address;

    public ServerTests()
    {
        _address = _server.Start();
        _ = _server.RunAsync(_stop.Token);
    }

    public void Dispose()
    {
        _stop.Cancel();
        _server.Dispose();
    }

    /// <summary>Sends the pieces one after the other, and returns everything that comes back.</summary>
    private async Task<string> SendAsync(params string[] pieces)
    {
        using var client = new TcpClient { NoDelay = true };
        await client.ConnectAsync(_address);
        NetworkStream stream = client.GetStream();
        foreach (string piece in pieces)
        {
            await stream.WriteAsync(Encoding.Latin1.GetBytes(piece));
            await Task.Delay(5);
        }
        client.Client.Shutdown(SocketShutdown.Send);
        using var reader = new StreamReader(stream, Encoding.Latin1);
        return await reader.ReadToEndAsync().WaitAsync(TimeSpan.FromSeconds(10));
    }

    [Fact]
    public async Task A_client_from_somebody_else_understands_us()
    {
        using var http = new HttpClient();
        Assert.Equal("GET /hello?a=1", await http.GetStringAsync($"http://{_address}/hello?a=1"));
    }

    [Fact]
    public async Task It_does_not_matter_how_the_bytes_are_cut()
    {
        const string request = "GET /hello HTTP/1.1\r\nHost: example.org\r\n\r\n";
        string whole = await SendAsync(request);
        Assert.EndsWith("GET /hello", whole, StringComparison.Ordinal);
        Assert.Equal(whole, await SendAsync([.. request.Select(letter => letter.ToString())]));
    }

    [Fact]
    public async Task A_wrong_request_gets_an_answer_and_a_half_one_too()
    {
        Assert.StartsWith("HTTP/1.1 400 ", await SendAsync("HELLO\r\n\r\n"), StringComparison.Ordinal);
        Assert.StartsWith("HTTP/1.1 400 ", await SendAsync("GET / HT"), StringComparison.Ordinal);
        Assert.Equal("", await SendAsync(""));
    }
}
```
:::

`ByteReader.cs` is in step 5, complete.

## Self-check

> [!CHECK]
> - Why can one request arrive in two pieces?
> - What does `Incomplete` mean, and who has to act on it?
> - Why does `Complete` carry a length?
> - Why is a list of allowed characters better than one of forbidden ones?
> - What does a fuzzing test check, if it doesn't know the right answer?

## Checkpoint

23 tests, and a server that can't be confused by five letters. But it says goodbye after each answer, doesn't know bodies, and waits forever for people who say nothing. Next: [F3.2: Where a request ends](/tracks/csharp-full-scale/f3-2-connections).
