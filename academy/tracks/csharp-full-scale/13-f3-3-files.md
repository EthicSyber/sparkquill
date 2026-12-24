---
title: "F3.3: One folder and nothing else"
group: "Level 3: Engine (hearthserve)"
summary: Serve files. See how a normal line of code gives away the whole disk, close that door for good, and learn what browsers expect from a file server.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

A real web server at last. It gets a folder, and you can open the page in your browser:

```text
$ dotnet run --project Hearthserve -- site
/home/you/site is on http://127.0.0.1:8080

$ curl -i http://127.0.0.1:8080/
HTTP/1.1 200 OK
Date: Thu, 24 Dec 2026 11:13:38 GMT
ETag: "8df61aef4f72d79-f"
Last-Modified: Thu, 24 Dec 2026 11:13:37 GMT
Accept-Ranges: bytes
Cache-Control: no-cache
X-Content-Type-Options: nosniff
Content-Type: text/html; charset=utf-8
Content-Length: 15

<h1>Hello</h1>
```

## What you'll learn

- Path traversal, and why a check for `..` isn't enough
- The right order: first cut, then decode
- Not sending what the browser has already
- Parts of files, for videos and interrupted downloads
- Sending a big file with little memory

## Break it: Path.Combine is so practical

The program from F3.2 has a handler. This one gives out files. Put it into `Program.cs`, and make a folder `site` with a page in it. Beside the folder there's a file that's nobody's business, `secret.txt`:

```csharp
string root = Path.GetFullPath("site");
using var server = new Server(new IPEndPoint(IPAddress.Loopback, 8081), (request, stop) =>
{
    string path = Path.Combine(root, Uri.UnescapeDataString(request.Head.Target[1..]));
    return Task.FromResult(File.Exists(path) ? new Response(200, File.ReadAllText(path)) : new Response(404));
});
server.Start();
await server.RunAsync(CancellationToken.None);
```

```text
$ curl http://127.0.0.1:8081/index.html
<h1>Hello</h1>
```

It works. Now with `--path-as-is`, so that curl doesn't tidy up the address before it sends it:

```text
/../secret.txt
    the password is tulip
/%2e%2e/secret.txt
    the password is tulip
//etc/hostname
    vm
/.env
    KEY=abc
```

Four addresses, four leaks, each for another reason:

1. `..` goes one folder up. Everybody knows that one.
2. `%2e%2e` is `..`, only written differently. Who looks for `..` **before** decoding doesn't find it.
3. This one surprises most people. If the second part begins with a slash, `Path.Combine` **forgets the first part**. Any file on the computer can be read, without a single dot.
4. `.env` really is in the folder. Somebody put it there because it was convenient, and in many projects it holds the password of the database.

This is called **path traversal**. It's an old mistake, and it's still being found in new products every month.

## Step 1: names, not paths

The usual repair is to look for bad things in the path. There's always one more of them. So we turn it around. A target is cut into **names**, and each name must be harmless by itself:

```csharp
/// <summary>Null if we don't want to look for it. The last part is empty if the target ends with a slash.</summary>
public static IReadOnlyList<string>? Parts(string target)
{
    int end = target.IndexOfAny(['?', '#']);
    string path = end < 0 ? target : target[..end];
    if (!path.StartsWith('/')) return null;

    // First cut, then decode. The other way round, %2F would become a slash and make new parts.
    string[] parts = path[1..].Split('/');
    for (int i = 0; i < parts.Length; i++)
    {
        if (Decode(parts[i]) is not { } part) return null;
        bool isLast = i == parts.Length - 1;
        if (part.Length == 0 && !isLast) return null;                       // two slashes in a row
        if (part.StartsWith('.')) return null;                              // "..", ".", and also ".git" and ".env"
        if (part.AsSpan().ContainsAny("/\\:\0")) return null;               // separators of all systems
        if (part.Any(char.IsControl) || part.EndsWith('.') || part.EndsWith(' ')) return null;      // Windows drops these
        parts[i] = part;
    }
    return parts;
}
```

**First cut, then decode.** If you decode first, `..%2f..%2fetc` becomes `../../etc`, and then you cut something that the visitor has written into three pieces. After cutting, a slash inside a name can only be an attack, so it's refused.

Names that begin with a dot are refused as a whole. That covers `..` and `.`, but also `.env`, `.git` and whatever tools will hide in your folder next year.

And a few things that only matter on Windows: `\` is a separator there, `:` opens a hidden stream or a drive, and dots and spaces at the end of a name are dropped, so that `secret.txt.` opens `secret.txt`. The server refuses them everywhere. Then it behaves the same on every computer, and nobody has to remember this list.

The tests are a collection of things that people really try:

```csharp
public void Good_targets(string target, string expected) => Assert.Equal(expected, string.Join('|', SafePath.Parts(target)!));

[Theory]
[InlineData("/../secret")]
[InlineData("/a/../../secret")]
[InlineData("/%2e%2e/secret")]
[InlineData("/%2E./secret")]
[InlineData("/..%2fsecret")]
[InlineData("/a%2f..%2f..%2fsecret")]
[InlineData("/..\\secret")]
[InlineData("/a%5c..%5csecret")]
[InlineData("//etc/passwd")]
[InlineData("/C:/Windows/win.ini")]
[InlineData("/index.html%00.txt")]
[InlineData("/.git/config")]
[InlineData("/docs/.env")]
[InlineData("/index.html.")]
[InlineData("/index.html%20")]
[InlineData("/%zz")]
[InlineData("/%c0%ae%c0%ae/secret")]      // ".." in a wrong, longer form of UTF-8
[InlineData("/%")]
[InlineData("etc/passwd")]
[InlineData("http://a/b")]
[InlineData("*")]
[InlineData("")]
public void Targets_we_do_not_look_for(string target) => Assert.Null(SafePath.Parts(target));
```

## Step 2: go down one step at a time

```csharp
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
```

A **symbolic link** in the folder can point anywhere, and the name looks harmless. So we don't follow any. Many servers have a switch for that. You'd need it if your site is built with links, and otherwise you're better off without.

Whatever goes wrong, the answer is the same 404. A `403 Forbidden` would say "it exists, but not for you", and that's already an answer to a question that nobody should ask.

## Step 3: "I have that already"

```csharp
// Does the client have this version already?
private static bool IsKnown(RequestHead head, string tag, DateTimeOffset changed)
{
    if (head["If-None-Match"] is { } tags) return tags == "*" || tags.Split(',', StringSplitOptions.TrimEntries).Any(known => known == tag || known == "W/" + tag);
    return DateTimeOffset.TryParseExact(head["If-Modified-Since"], "R", CultureInfo.InvariantCulture, DateTimeStyles.None, out DateTimeOffset since)
        && changed.ToUnixTimeSeconds() <= since.ToUnixTimeSeconds();
}
```

Each file gets an **ETag**, a short name for exactly this version. Ours is made of the time of the last change and the size. The browser keeps the file, and the next time it asks "is it still this one?":

```text
$ curl -i http://127.0.0.1:8080/ \
    -H 'If-None-Match: "8df61aef4f72d79-f"'
HTTP/1.1 304 Not Modified
```

No body. For a large picture, that's a few hundred bytes instead of two million.

`Cache-Control: no-cache` has a misleading name. It doesn't mean "don't keep it", it means "keep it, but ask me before you use it". Without this header, browsers guess how long a file stays good, and then you'll change your page and half of your visitors will see the old one.

## Step 4: only a part, please

If you jump to the middle of a video, the browser asks for `Range: bytes=5000000-`. A download that was interrupted goes on the same way.

```csharp
/// <summary>A range we don't understand is ignored, and the client gets the whole file. That's always right.</summary>
public static RangeResult Of(string? header, long size)
{
    const string unit = "bytes=";
    if (header is null || !header.StartsWith(unit, StringComparison.OrdinalIgnoreCase)) return new Whole();
    ReadOnlySpan<char> range = header.AsSpan(unit.Length).Trim();
    int dash = range.IndexOf('-');
    if (dash < 0 || range.Contains(',')) return new Whole();      // several parts at once: hardly anybody needs that

    ReadOnlySpan<char> from = range[..dash], to = range[(dash + 1)..];
    long first = 0, last = size - 1;
    if (from.IsEmpty)      // "-500": the last 500 bytes
    {
        if (!TryRead(to, out long count)) return new Whole();
        if (count == 0 || size == 0) return new OutOfRange();
        first = Math.Max(0, size - count);
    }
    else
    {
        if (!TryRead(from, out first) || (!to.IsEmpty && !TryRead(to, out last))) return new Whole();
        if (!to.IsEmpty && last < first) return new Whole();
        if (first >= size) return new OutOfRange();
        last = Math.Min(last, size - 1);
    }
    return new Part(first, last - first + 1);
}
```

A mistake in this header is **no** reason for a 400, and that's a remarkable exception to the rule of this level. The RFC says that a server may ignore it at any time and send the whole file. So that's what we do with everything we don't understand.

The off-by-one trap is right there in the numbers. `bytes=0-0` is **one** byte, because the last one is included.

`If-Range` protects against a mix-up. The client has the first half of version 1, and meanwhile there's a version 2. Then it must get the whole new file, or it'd glue two halves together that don't belong to each other.

## Step 5: a big file and little memory

```csharp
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

`File.ReadAllBytes` would load a video of 4 GB for one visitor, and again for the next. Here, 64 KB are read, sent, and only **then** the next 64 KB are read. A slow visitor slows down the reading, all by itself. That's the back pressure from level 2, and with `await foreach` it costs nothing.

If the file gets shorter while we're sending it, we've already promised a length and can't keep it. The only honest thing left is to break off the connection, so that the client notices.

## Step 6: put it together

```csharp
private Response Handle(RequestHead head)
{
    if (head.Method is not ("GET" or "HEAD")) return new Response(405, "only GET and HEAD are possible here\n").With("Allow", "GET, HEAD");
    if (SafePath.Parts(head.Target) is not { } parts) return NotFound();
    if (parts[^1] == "") parts = [.. parts.SkipLast(1), "index.html"];

    if (Find(parts) is not { } path) return NotFound();
    if (Directory.Exists(path))
    {
        // Without the slash at the end, the links on the page would lead to the wrong folder.
        return new Response(301).With("Location", head.Target.Split('?')[0] + "/");
    }
    try
    {
        return Send(head, path);
    }
    catch (Exception problem) when (problem is FileNotFoundException or DirectoryNotFoundException or UnauthorizedAccessException)
    {
        return NotFound();      // the same answer, so that nobody learns which files exist
    }
}

private static Response Send(RequestHead head, string path)
{
    SafeFileHandle file = File.OpenHandle(path, options: FileOptions.Asynchronous | FileOptions.SequentialScan);
    Response? response = null;
    try
    {
        long size = RandomAccess.GetLength(file);
        DateTimeOffset changed = File.GetLastWriteTimeUtc(file);
        string tag = string.Create(CultureInfo.InvariantCulture, $"\"{changed.Ticks:x}-{size:x}\"");

        if (IsKnown(head, tag, changed)) return Describe(new Response(304), path, tag, changed);

        RangeResult range = head["If-Range"] is { } expected && expected != tag ? new Whole() : ByteRange.Of(head["Range"], size);
        response = range switch
        {
            OutOfRange => new Response(416).With("Content-Range", $"bytes */{size}"),
            Part part => new Response(206) { Content = new FileContent(file, part.First, part.Length) }.With("Content-Range", $"bytes {part.First}-{part.First + part.Length - 1}/{size}"),
            Whole => new Response(200) { Content = new FileContent(file, 0, size) },
        };
        return Describe(response, path, tag, changed);
    }
    finally
    {
        if (response?.Content is not FileContent) file.Dispose();      // otherwise the answer owns it now
    }
}
```

Two small things that you'd only notice after an hour of searching:

- `/docs` without a slash gets a redirect to `/docs/`. Otherwise, a link to `page.html` on it would lead to `/page.html`.
- `nosniff` forbids the browser to guess the type. Without it, a text file that looks like HTML could run as HTML.

And the last test sends the attacks from the beginning over a real socket, since `HttpClient` tidies up addresses as well:

```csharp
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
```

## Practice

**1.** Which part of `SafePath` or `FileServer` stops each of these?

```text
a)  /..%2f..%2fetc/passwd
b)  //etc/passwd
c)  /photos/link-to-home/diary.txt
d)  /%c0%ae%c0%ae/secret.txt
```

:::answer
a) After cutting, the first name is `..%2f..%2fetc`. Decoded, it starts with a dot, and it has a slash in it. Either would be enough.

b) The first name is empty and not the last one: two slashes in a row.

c) All names are harmless. `Find` sees that `link-to-home` is a link.

d) `c0 ae` is a dot written in too many bytes. Old decoders fell for it. This one throws, because it's no valid UTF-8.
:::

**2.** Write one line for each request, with the time, the status, the target and how long it took. Don't change the server or `FileServer`.

:::hint
A handler is a function. You can write a function that takes a handler and returns another one.
:::

:::solution
```csharp
static Handler Logged(Handler inner) => async (request, stop) =>
{
    long start = Stopwatch.GetTimestamp();
    Response response = await inner(request, stop);
    TimeSpan time = Stopwatch.GetElapsedTime(start);
    RequestHead head = request.Head;
    Console.WriteLine($"{DateTimeOffset.UtcNow:u} " +
        $"{response.Status} {head.Method} {head.Target} " +
        $"{time.TotalMilliseconds:0.0} ms");
    return response;
};
```

In `Program.cs`, put `Logged(...)` around `new FileServer(folder).HandleAsync`. Then you'll see:

```text
2026-12-24 11:14:40Z 200 GET / 10.9 ms
2026-12-24 11:14:40Z 404 GET /nope 0.4 ms
```

ASP.NET calls this **middleware**, and there it's the same trick. The target can't have line breaks, since the parser refuses them. So nobody can write false lines into your log.
:::

**3.** The ETag is made of time and size. When is it wrong?

:::answer
When a file changes, but keeps its size and its time. That happens if a tool sets the time back on purpose, for example when unpacking an archive or copying a site with old times. A hash of the content would always be right, but you'd have to read the whole file for it. Many well-known servers choose time and size as well.
:::

## The files

:::solution Hearthserve.Core/SafePath.cs and ByteRange.cs
```csharp
using System.Text;

namespace Hearthserve.Core;

/// <summary>Turns the target of a request into the names of folders and a file. Whatever could lead out of the root is refused.</summary>
public static class SafePath
{
    /// <summary>Null if we don't want to look for it. The last part is empty if the target ends with a slash.</summary>
    public static IReadOnlyList<string>? Parts(string target)
    {
        int end = target.IndexOfAny(['?', '#']);
        string path = end < 0 ? target : target[..end];
        if (!path.StartsWith('/')) return null;

        // First cut, then decode. The other way round, %2F would become a slash and make new parts.
        string[] parts = path[1..].Split('/');
        for (int i = 0; i < parts.Length; i++)
        {
            if (Decode(parts[i]) is not { } part) return null;
            bool isLast = i == parts.Length - 1;
            if (part.Length == 0 && !isLast) return null;                       // two slashes in a row
            if (part.StartsWith('.')) return null;                              // "..", ".", and also ".git" and ".env"
            if (part.AsSpan().ContainsAny("/\\:\0")) return null;               // separators of all systems
            if (part.Any(char.IsControl) || part.EndsWith('.') || part.EndsWith(' ')) return null;      // Windows drops these
            parts[i] = part;
        }
        return parts;
    }

    // "%C3%AB" becomes "ë". Null if it's no valid UTF-8.
    private static string? Decode(string text)
    {
        if (!text.Contains('%')) return text;
        var bytes = new List<byte>(text.Length);
        for (int i = 0; i < text.Length; i++)
        {
            if (text[i] != '%')
            {
                bytes.Add((byte)text[i]);      // the parser let only ASCII through
                continue;
            }
            if (i + 2 >= text.Length || !char.IsAsciiHexDigit(text[i + 1]) || !char.IsAsciiHexDigit(text[i + 2])) return null;
            bytes.Add(Convert.ToByte(text.Substring(i + 1, 2), 16));
            i += 2;
        }
        try
        {
            return new UTF8Encoding(false, throwOnInvalidBytes: true).GetString([.. bytes]);
        }
        catch (DecoderFallbackException)
        {
            return null;
        }
    }
}
```

```csharp
using System.Globalization;

namespace Hearthserve.Core;

public sealed record Whole;

public sealed record Part(long First, long Length);

/// <summary>The part begins after the end of the file.</summary>
public sealed record OutOfRange;

public union RangeResult(Whole, Part, OutOfRange);

/// <summary>Understands "Range: bytes=100-199". Video players and interrupted downloads ask like that.</summary>
public static class ByteRange
{
    /// <summary>A range we don't understand is ignored, and the client gets the whole file. That's always right.</summary>
    public static RangeResult Of(string? header, long size)
    {
        const string unit = "bytes=";
        if (header is null || !header.StartsWith(unit, StringComparison.OrdinalIgnoreCase)) return new Whole();
        ReadOnlySpan<char> range = header.AsSpan(unit.Length).Trim();
        int dash = range.IndexOf('-');
        if (dash < 0 || range.Contains(',')) return new Whole();      // several parts at once: hardly anybody needs that

        ReadOnlySpan<char> from = range[..dash], to = range[(dash + 1)..];
        long first = 0, last = size - 1;
        if (from.IsEmpty)      // "-500": the last 500 bytes
        {
            if (!TryRead(to, out long count)) return new Whole();
            if (count == 0 || size == 0) return new OutOfRange();
            first = Math.Max(0, size - count);
        }
        else
        {
            if (!TryRead(from, out first) || (!to.IsEmpty && !TryRead(to, out last))) return new Whole();
            if (!to.IsEmpty && last < first) return new Whole();
            if (first >= size) return new OutOfRange();
            last = Math.Min(last, size - 1);
        }
        return new Part(first, last - first + 1);
    }

    private static bool TryRead(ReadOnlySpan<char> text, out long number) => long.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out number);
}
```
:::

:::solution Hearthserve/Content.cs and FileServer.cs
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

public sealed class TextContent(string text) : Content
{
    private readonly byte[] _bytes = Encoding.UTF8.GetBytes(text);

    public override long Length => _bytes.Length;

    public override async IAsyncEnumerable<ReadOnlyMemory<byte>> PiecesAsync()
    {
        if (_bytes.Length > 0) yield return _bytes;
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

```csharp
using System.Globalization;
using Hearthserve.Core;
using Microsoft.Win32.SafeHandles;

namespace Hearthserve;

/// <summary>Answers with the files of one folder.</summary>
public sealed class FileServer(string root)
{
    private static readonly Dictionary<string, string> Types = new(StringComparer.OrdinalIgnoreCase)
    {
        [".html"] = "text/html; charset=utf-8", [".css"] = "text/css; charset=utf-8", [".js"] = "text/javascript; charset=utf-8",
        [".json"] = "application/json", [".txt"] = "text/plain; charset=utf-8", [".svg"] = "image/svg+xml", [".png"] = "image/png",
        [".jpg"] = "image/jpeg", [".webp"] = "image/webp", [".ico"] = "image/x-icon", [".woff2"] = "font/woff2", [".pdf"] = "application/pdf", [".mp4"] = "video/mp4",
    };

    private readonly string _root = Path.GetFullPath(root);

    public Task<Response> HandleAsync(Request request, CancellationToken stop) => Task.FromResult(Handle(request.Head));

    private Response Handle(RequestHead head)
    {
        if (head.Method is not ("GET" or "HEAD")) return new Response(405, "only GET and HEAD are possible here\n").With("Allow", "GET, HEAD");
        if (SafePath.Parts(head.Target) is not { } parts) return NotFound();
        if (parts[^1] == "") parts = [.. parts.SkipLast(1), "index.html"];

        if (Find(parts) is not { } path) return NotFound();
        if (Directory.Exists(path))
        {
            // Without the slash at the end, the links on the page would lead to the wrong folder.
            return new Response(301).With("Location", head.Target.Split('?')[0] + "/");
        }
        try
        {
            return Send(head, path);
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

    private static Response Send(RequestHead head, string path)
    {
        SafeFileHandle file = File.OpenHandle(path, options: FileOptions.Asynchronous | FileOptions.SequentialScan);
        Response? response = null;
        try
        {
            long size = RandomAccess.GetLength(file);
            DateTimeOffset changed = File.GetLastWriteTimeUtc(file);
            string tag = string.Create(CultureInfo.InvariantCulture, $"\"{changed.Ticks:x}-{size:x}\"");

            if (IsKnown(head, tag, changed)) return Describe(new Response(304), path, tag, changed);

            RangeResult range = head["If-Range"] is { } expected && expected != tag ? new Whole() : ByteRange.Of(head["Range"], size);
            response = range switch
            {
                OutOfRange => new Response(416).With("Content-Range", $"bytes */{size}"),
                Part part => new Response(206) { Content = new FileContent(file, part.First, part.Length) }.With("Content-Range", $"bytes {part.First}-{part.First + part.Length - 1}/{size}"),
                Whole => new Response(200) { Content = new FileContent(file, 0, size) },
            };
            return Describe(response, path, tag, changed);
        }
        finally
        {
            if (response?.Content is not FileContent) file.Dispose();      // otherwise the answer owns it now
        }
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

:::solution Hearthserve/Messages.cs, ReasonPhrases.cs and Program.cs (changed)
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
    public Content Content { get; init; } = new TextContent(text);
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
        if (status != 304) head.Append("Content-Length: ").Append(Content.Length).Append("\r\n");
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
        206 => "Partial Content",
        301 => "Moved Permanently",
        304 => "Not Modified",
        400 => "Bad Request",
        404 => "Not Found",
        405 => "Method Not Allowed",
        408 => "Request Timeout",
        413 => "Content Too Large",
        416 => "Range Not Satisfiable",
        431 => "Request Header Fields Too Large",
        500 => "Internal Server Error",
        501 => "Not Implemented",
        505 => "HTTP Version Not Supported",
        _ => "",
    };
}
```

```csharp
using System.Net;
using System.Runtime.InteropServices;
using Hearthserve;

if (args is not [var folder, .. var more] || more.Length > 1 || !Directory.Exists(folder))
{
    Console.Error.WriteLine("usage: hearthserve FOLDER [PORT]");
    return 2;
}
int port = more is [var text] ? ushort.Parse(text, System.Globalization.CultureInfo.InvariantCulture) : 8080;

using var stop = new CancellationTokenSource();
using PosixSignalRegistration onTerm = PosixSignalRegistration.Create(PosixSignal.SIGTERM, Stop);      // systemd, and kill
using PosixSignalRegistration onInt = PosixSignalRegistration.Create(PosixSignal.SIGINT, Stop);        // Ctrl+C

using var server = new Server(new IPEndPoint(IPAddress.Loopback, port), new FileServer(folder).HandleAsync);
Console.WriteLine($"{Path.GetFullPath(folder)} is on http://{server.Start()}");
await server.RunAsync(stop.Token);
return 0;

void Stop(PosixSignalContext signal)
{
    signal.Cancel = true;      // we end by ourselves, when everybody is served
    stop.Cancel();
}
```
:::

:::solution Hearthserve/Connection.cs (changed)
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

        using Content content = response.Content;
        await WriteAsync(response.ToHead(keepsOpen, _clock.GetUtcNow()));
        if (!isHeadRequest)
        {
            await foreach (ReadOnlyMemory<byte> piece in content.PiecesAsync()) await WriteAsync(piece);
        }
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
        await foreach (ReadOnlyMemory<byte> piece in response.Content.PiecesAsync()) await _stream.WriteAsync(piece, last.Token);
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

:::solution Hearthserve.Tests/SafePathTests.cs and FileServerTests.cs
```csharp
using Hearthserve.Core;

namespace Hearthserve.Tests;

public class SafePathTests
{
    [Theory]
    [InlineData("/", "")]
    [InlineData("/index.html", "index.html")]
    [InlineData("/docs/a.txt?x=../..", "docs|a.txt")]
    [InlineData("/docs/", "docs|")]
    [InlineData("/zo%C3%AB%20b.txt", "zoë b.txt")]
    [InlineData("/100%25.txt", "100%.txt")]
    public void Good_targets(string target, string expected) => Assert.Equal(expected, string.Join('|', SafePath.Parts(target)!));

    [Theory]
    [InlineData("/../secret")]
    [InlineData("/a/../../secret")]
    [InlineData("/%2e%2e/secret")]
    [InlineData("/%2E./secret")]
    [InlineData("/..%2fsecret")]
    [InlineData("/a%2f..%2f..%2fsecret")]
    [InlineData("/..\\secret")]
    [InlineData("/a%5c..%5csecret")]
    [InlineData("//etc/passwd")]
    [InlineData("/C:/Windows/win.ini")]
    [InlineData("/index.html%00.txt")]
    [InlineData("/.git/config")]
    [InlineData("/docs/.env")]
    [InlineData("/index.html.")]
    [InlineData("/index.html%20")]
    [InlineData("/%zz")]
    [InlineData("/%c0%ae%c0%ae/secret")]      // ".." in a wrong, longer form of UTF-8
    [InlineData("/%")]
    [InlineData("etc/passwd")]
    [InlineData("http://a/b")]
    [InlineData("*")]
    [InlineData("")]
    public void Targets_we_do_not_look_for(string target) => Assert.Null(SafePath.Parts(target));
}

public class ByteRangeTests
{
    [Theory]
    [InlineData("bytes=0-9", 0, 10)]
    [InlineData("bytes=90-", 90, 10)]
    [InlineData("bytes=90-500", 90, 10)]
    [InlineData("bytes=-10", 90, 10)]
    [InlineData("bytes=-500", 0, 100)]
    [InlineData("Bytes=5-5", 5, 1)]
    public void A_part_of_a_hundred_bytes(string header, long first, long length) => Assert.Equal(new Part(first, length), ByteRange.Of(header, 100).Value);

    [Theory]
    [InlineData("bytes=100-")]
    [InlineData("bytes=-0")]
    [InlineData("bytes=99999999999-")]
    public void Behind_the_end(string header) => Assert.IsType<OutOfRange>(ByteRange.Of(header, 100).Value);

    [Theory]
    [InlineData(null)]
    [InlineData("bytes=5")]
    [InlineData("bytes=9-5")]
    [InlineData("bytes=-")]
    [InlineData("bytes=a-b")]
    [InlineData("bytes=0-1,5-6")]
    [InlineData("lines=0-9")]
    [InlineData("bytes=+1-5")]
    public void What_we_do_not_understand_means_everything(string? header) => Assert.IsType<Whole>(ByteRange.Of(header, 100).Value);
}
```

```csharp
using System.Net;
using System.Net.Http.Headers;
using System.Net.Sockets;
using System.Text;

namespace Hearthserve.Tests;

public sealed class FileServerTests : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("hearthserve");
    private readonly CancellationTokenSource _stop = new();
    private readonly Server _server;
    private readonly IPEndPoint _address;
    private readonly HttpClient _http;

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

        _server = new Server(new IPEndPoint(IPAddress.Loopback, 0), new FileServer(site).HandleAsync);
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

## Self-check

> [!CHECK]
> - What does `Path.Combine` do if the second part begins with a slash?
> - Why do we cut first and decode after that?
> - Why is the answer 404 and never 403?
> - What does `no-cache` really mean?
> - What happens if a file gets shorter while it's being sent?

## Checkpoint

124 tests, and you could put a real site on it. Is it fast, though? Nobody knows, because nobody has measured. Next: [F3.4: Measure, then make it fast](/tracks/csharp-full-scale/f3-4-fast).
