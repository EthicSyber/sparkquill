---
title: "F3.5: Encrypt it, compare it, ship it"
group: "Level 3: Engine (hearthserve)"
summary: Add HTTPS, send 10,000 damaged requests to your server and to Kestrel at once, repair what that uncovers, and turn everything into one small program.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding, linux]
---
## What you'll build

Three things that a server needs before it may leave your computer: encryption, an opinion from somebody else, and a form in which it can be installed.

```text
$ hearthserve site --listen 127.0.0.1:8443 \
    --cert cert.pem --key key.pem
/home/you/site is on https://127.0.0.1:8443

$ curl --cacert cert.pem https://localhost:8443/
<h1>Hello</h1>
```

## What you'll learn

- TLS as one more layer that the rest doesn't notice
- New certificates without a restart
- Differential testing: another program as the judge
- Native AOT: one file, without .NET on the computer
- A service that may do almost nothing

## Break it: 129 tests, and all by the same person

Our parser has tests for everything I could think of. That's exactly the trouble with them. What I didn't think of isn't in the code, **and** isn't in the tests.

But there's somebody who has thought about HTTP for ten years: Kestrel. It's on your computer already. So we send the same bytes to both servers, and each says what it understood:

```csharp
public async Task We_never_understand_something_else(int seed)
{
    var random = new Random(seed);
    var differences = new Dictionary<string, (int Count, string Example)>();
    byte[][] requests = [.. Enumerable.Range(0, 5000).Select(_ => Mutations.Next(random))];
    await Parallel.ForEachAsync(requests, new ParallelOptions { MaxDegreeOfParallelism = 16 }, async (bytes, _) =>
    {
        string ours = "", kestrel = "";
        foreach (int patience in Patience)      // only a difference is worth a longer look
        {
            ours = await AskAsync(_oursAt, bytes, TimeSpan.FromMilliseconds(patience));
            kestrel = await AskAsync(_kestrelAt, bytes, TimeSpan.FromMilliseconds(patience));
            if (IsAsCareful(ours, kestrel)) return;
        }
        string kind = $"ours: {ours}   kestrel: {kestrel}";
        lock (differences)
        {
            (int count, string example) = differences.GetValueOrDefault(kind, (0, Show(bytes)));
            differences[kind] = (count + 1, example);
        }
    });
    foreach ((string kind, (int count, string example)) in differences.OrderByDescending(pair => pair.Value.Count)) output.WriteLine($"{count.ToString(CultureInfo.InvariantCulture)}x {kind}\n    {example}");
    Assert.Empty(differences);
}
```

The requests are good ones with one to three small mistakes: a missing letter, a `\n` in the wrong place, a second `Content-Length`. At the end of each, there's always one more request, `GET /next`. If somebody gets the end of the first one wrong, it shows.

I sent 10,000 of them. **244 were understood differently.** Here are some, a little shortened:

```text
ours:    [POST /p 21] [GET /next ]
kestrel: refused
  ...0\r\nTra\rler: t\r\n\r\n

ours:    [POST /p 68656C6C6F796F75] [GET /next ]
kestrel: refused
  ...3;x=y\rTranser-Encoding: gzip\r\nyou\r\n...

ours:    [GET /a ] [GET /next ]
kestrel: refused
  GET /a HTTP/1.1\r\nHost:a,\r\n\r\n

ours:    [GET a ] [GET /next ]
kestrel: refused
  GET a HTTP/1.1\r\nHost: a\r\n\r\n
```

After four lessons of "what isn't exactly right is refused", we had let all of that through.

## Step 1: whose mistake is it?

Another program is a judge that can be wrong as well. So for each kind of difference, look into the RFC. This is what I found, and what I did:

- **Lines after the last piece** ("trailers") weren't checked at all. They must look like headers, so they now go through the same check.
- **Something after the length of a piece** (`3;x=y`) may have any name, but surely no lone `\r` or `\n`. This is the most dangerous one. A program that sees the end of a line there takes the next bytes for something else, and that's request smuggling again. In 2025, just this was found in Kestrel itself (CVE-2025-55315) and rated 9.9 out of 10.
- **The Host** could be anything. Now it's a name or an address, and maybe a port.
- **The target** must begin with a slash. The RFC also knows `http://...` for proxies and `*` for `OPTIONS`, so these two are allowed.
- **A POST in HTTP/1.0** without a length isn't clear about where it ends. It's refused.

There was also one where we were **too** strict. Before a request, there may be one empty line, because some old clients send it. The RFC wants us to pass over it.

```csharp
public static ParseResult Parse(ReadOnlySpan<byte> bytes)
{
    // Some old clients send an empty line after a body. The RFC wants us to pass over one.
    int skipped = bytes.StartsWith("\r\n"u8) ? 2 : 0;
    bytes = bytes[skipped..];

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
    if (!IsTarget(method, target)) return new Refused(400, "the target must begin with a slash");
    if (version.Length != 8 || !version.StartsWith("HTTP/"u8) || version[6] != '.' || !char.IsAsciiDigit((char)version[5]) || !char.IsAsciiDigit((char)version[7])) return new Refused(400, "the version isn't one");
    if (version[5] != '1' || version[7] > '1') return new Refused(505, "only HTTP/1.1 and HTTP/1.0 are spoken here");

    var headers = new List<Header>(capacity: 16);
    while (!rest.IsEmpty)
    {
        line = NextLine(ref rest);
        if (headers.Count == MaxHeaders) return new Refused(431, "there are too many headers");
        if (MistakeIn(line) is { } mistake) return new Refused(400, mistake);
        int colon = line.IndexOf((byte)':');
        headers.Add(new Header(Encoding.ASCII.GetString(line[..colon]), Encoding.Latin1.GetString(line[(colon + 1)..].Trim(" \t"u8))));
    }

    var head = new RequestHead(Encoding.ASCII.GetString(method), Encoding.ASCII.GetString(target), version[7] - '0', headers);
    int hosts = head.Count("Host");
    if (hosts > 1 || (hosts == 0 && head.MinorVersion >= 1)) return new Refused(400, "there must be exactly one Host");
    if (!IsHost(head["Host"])) return new Refused(400, "the Host isn't a name or an address");
    return new Complete(head, skipped + end + 4);
}

/// <summary>What's wrong with this line, if it should be a header. Null if it's fine.</summary>
public static string? MistakeIn(ReadOnlySpan<byte> line)
{
    int colon = line.IndexOf((byte)':');
    if (colon <= 0) return "a header needs a name and a colon";
    if (line[..colon].ContainsAnyExcept(Token)) return "a header's name has a character that isn't allowed";
    return line[(colon + 1)..].ContainsAnyExcept(InValue) ? "a header's value has a character that isn't allowed" : null;
}

// "example.org", "127.0.0.1:8080" or "[::1]:8080". Empty is allowed: then the client doesn't know our name.
private static bool IsHost(ReadOnlySpan<char> host)
{
    int end = host.StartsWith('[') ? host.IndexOf(']') + 1 : host.IndexOf(':');
    ReadOnlySpan<char> name = end < 0 ? host : host[..end], port = end < 0 ? "" : host[end..];
    if (name.IsEmpty && !port.IsEmpty) return false;
    if (!port.IsEmpty && (port[0] != ':' || !ushort.TryParse(port[1..], NumberStyles.None, CultureInfo.InvariantCulture, out _))) return false;
    return name.StartsWith('[') ? IPAddress.TryParse(name[1..^1], out _) : !name.ContainsAnyExcept(InHost);
}

// Normally "/path". A client that thinks we're a proxy sends the whole address, and OPTIONS may ask about "*".
private static bool IsTarget(ReadOnlySpan<byte> method, ReadOnlySpan<byte> target) =>
    target[0] == '/' || target.StartsWith("http://"u8) || target.StartsWith("https://"u8) || (target.SequenceEqual("*"u8) && method.SequenceEqual("OPTIONS"u8));
```

And the other way round? Kestrel accepts things that we refuse, such as a line that ends with only `\n`. The RFC allows both. So I wrote down what we really want to promise:

```csharp
/// <summary>We may refuse more than Kestrel does. But what we do accept, we must understand in the same way.</summary>
private static bool IsAsCareful(string ours, string kestrel) => ours == kestrel || (ours.EndsWith("refused", StringComparison.Ordinal) && kestrel.StartsWith(ours[..^7], StringComparison.Ordinal));
```

**We may refuse more. But what we accept, we understand like the other one.** After the repair, I let it run with twelve more seeds, 60,000 requests in all. Not a single difference was left.

This is called **differential testing**. It works wherever there are two programs for the same thing: compilers, databases, readers of file formats, or the old version and your new one.

> [!PITFALL]
> My first comparison showed that Kestrel had no answer at all to most of the requests. It wasn't a mistake of Kestrel's. The test closed its half of the connection right after sending, and Kestrel then gives up on the request. If a judge says something surprising, check your question first.

## Step 2: encrypted

First, a certificate to try things out. This tool makes one that's valid for this computer alone:

```csharp
#:property PublishAot=false
using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;

// Makes a certificate for this computer alone, good for trying things out:
//   dotnet run tools/certificate.cs -- FOLDER
string folder = Directory.CreateDirectory(args is [var path] ? path : ".").FullName;
DateTimeOffset now = DateTimeOffset.UtcNow;

using var key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
var request = new CertificateRequest("CN=localhost", key, HashAlgorithmName.SHA256);
var names = new SubjectAlternativeNameBuilder();
names.AddDnsName("localhost");
names.AddIpAddress(IPAddress.Loopback);
request.CertificateExtensions.Add(names.Build());
request.CertificateExtensions.Add(new X509BasicConstraintsExtension(certificateAuthority: false, hasPathLengthConstraint: false, 0, critical: true));
using X509Certificate2 certificate = request.CreateSelfSigned(now.AddMinutes(-5), now.AddDays(30));

string keyPath = Path.Join(folder, "key.pem");
File.Delete(keyPath);
var onlyMe = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
if (!OperatingSystem.IsWindows()) onlyMe.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
using (var writer = new StreamWriter(keyPath, onlyMe)) writer.WriteLine(key.ExportPkcs8PrivateKeyPem());
File.WriteAllText(Path.Join(folder, "cert.pem"), certificate.ExportCertificatePem() + "\n");
Console.WriteLine($"cert.pem and key.pem are in {folder}, and end on {certificate.NotAfter.ToUniversalTime():yyyy-MM-dd}");
```

```console
$ dotnet run tools/certificate.cs -- .
```

For a real name on the internet, you'd get one for free from Let's Encrypt, with a program like `certbot`. It gives you the same two files.

```csharp
/// <summary>With a certificate, both sides agree on keys first. Null: that didn't work.</summary>
private async Task<Stream?> OpenAsync(Socket socket)
{
    var plain = new NetworkStream(socket, ownsSocket: true);
    if (certificate is null) return plain;

    var secure = new SslStream(plain, leaveInnerStreamOpen: false);
    using var tooLong = new CancellationTokenSource(_limits.Head, clock ?? TimeProvider.System);
    try
    {
        await secure.AuthenticateAsServerAsync(certificate.Options, tooLong.Token);
        return secure;
    }
    catch (Exception problem) when (problem is IOException or AuthenticationException or OperationCanceledException)
    {
        await secure.DisposeAsync();      // http on the https port, a client that doesn't trust us, or one that says nothing
        return null;
    }
}
```

`SslStream` is a stream that wraps another stream. Whoever reads from it gets plain text, and what goes over the network is encrypted. `Connection` only learned to take a `Stream` instead of a socket. The parser, the bodies and the file server have **no idea** that anything changed. That's what we get for the clear layers.

The handshake is on the clock too. Otherwise, somebody could open 1,000 connections, say nothing, and we'd have a new Slowloris. And whatever goes wrong in it, it's only the end of that one connection:

```text
$ curl http://localhost:8443/
curl: (52) Empty reply from server
```

Keep your hands off the rest. Which procedures are good enough changes over the years, and the system knows more about it than any code we write. We only say "TLS 1.2 or newer".

## Step 3: a new certificate, and nobody notices

Certificates from Let's Encrypt are valid for 90 days at most. Then there's a new file. Do we have to restart for that?

```csharp
using System.Net.Security;
using System.Security.Authentication;
using System.Security.Cryptography.X509Certificates;

namespace Hearthserve;

/// <summary>The certificate for https. It can be changed while the server runs.</summary>
public sealed class Certificate(string certificatePath, string keyPath)
{
    private volatile SslServerAuthenticationOptions _options = Load(certificatePath, keyPath);

    /// <summary>For the next handshake. Those that are going on keep what they have.</summary>
    public SslServerAuthenticationOptions Options => _options;

    /// <summary>Reads the files again. If they are broken, the old certificate stays.</summary>
    public void Reload() => _options = Load(certificatePath, keyPath);

    private static SslServerAuthenticationOptions Load(string certificatePath, string keyPath)
    {
        using X509Certificate2 read = X509Certificate2.CreateFromPemFile(certificatePath, keyPath);
        X509Certificate2 certificate = X509CertificateLoader.LoadPkcs12(read.Export(X509ContentType.Pkcs12), password: null);      // Windows wants it like this

        // The file may hold more than one. The others show who has signed ours.
        var others = new X509Certificate2Collection();
        others.ImportFromPemFile(certificatePath);
        return new SslServerAuthenticationOptions
        {
            ServerCertificateContext = SslStreamCertificateContext.Create(certificate, others, offline: true),
            EnabledSslProtocols = SslProtocols.Tls12 | SslProtocols.Tls13,
            ApplicationProtocols = [SslApplicationProtocol.Http11],
        };
    }
}
```

The signal `SIGHUP` traditionally means "read your settings again". `Reload` loads everything first, and only **if that worked**, it swaps one reference. Handshakes that are going on keep the old one. I tried it with half a file, and then with a good one:

```text
the old certificate stays: The certificate
contents do not contain a PEM with a CERTIFICATE
label, or the content is malformed.
the certificate is read again
```

A server that dies at three in the morning because of a half-written file is much worse than one that uses yesterday's certificate for another day.

## Step 4: one file

So far, .NET has to be installed wherever the server runs. **Native AOT** translates everything into machine code beforehand:

```console
$ dotnet publish Hearthserve -o out -p:PublishAot=true
```

It needs a C compiler's tools for the last step (`clang` on Linux, the Xcode command line tools on a Mac). Then I compared both, on Linux:

```text
                 normal    AOT
ready after       36 ms   6 ms
memory at start   32 MB  11 MB
small files/s     58949  74561
needs .NET          yes     no
```

The whole server is one file of 6.4 MB. It's ready after 6 ms, because there's nothing left to translate.

So why isn't everything built like that? Code that only finds out at run time which classes it needs doesn't work with it, and many libraries do that. We have no libraries. That's a rare kind of luck, and here it pays off.

## Step 5: a service with few rights

A web server talks to strangers. Say somebody does find a hole in it. What can they do then? On Linux, systemd decides:

```ini
[Unit]
Description=hearthserve, a small web server
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/local/bin/hearthserve /srv/site --listen 0.0.0.0:443 --cert /etc/hearthserve/cert.pem --key /etc/hearthserve/key.pem
ExecReload=/bin/kill -HUP $MAINPID
Restart=on-failure
TimeoutStopSec=40

# Not root. It may do one special thing: listen on port 443.
User=hearthserve
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=yes

# It may read files, and write nowhere.
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
RestrictNamespaces=yes
RestrictSUIDSGID=yes
SystemCallFilter=@system-service
SystemCallErrorNumber=EPERM
LimitNOFILE=4096
MemoryMax=512M

[Install]
WantedBy=multi-user.target
```

It isn't root, it can write **nowhere**, it sees no home folders, and most calls to the system are forbidden. The one special right it has is to listen on port 443. `ExecReload` sends the signal from step 3.

```console
$ sudo useradd --system hearthserve
$ sudo cp out/hearthserve /usr/local/bin/
$ sudo cp deploy/hearthserve.service /etc/systemd/system/
$ sudo systemctl enable --now hearthserve
```

The key must only be readable for this user: `sudo chown root:hearthserve key.pem` and `sudo chmod 640 key.pem`. For a good check of your own services, there's `systemd-analyze security`. It gives this one 2.4 points out of 10, where 10 is "wide open".

> [!NOTE]
> I tested everything in this lesson on Linux. The service file was only checked with `systemd-analyze`, and not run by a real systemd.

## Step 6: should you use it?

For your own pages at home, for a test, or as the core of a tool: why not. For something that earns money, take Kestrel, nginx or Caddy. Not because yours is bad. Thousands of people look at those, and when somebody finds the next CVE, others repair it while you sleep.

It was worth building, though. The next time a proxy answers 400, an upload gets stuck, or something always takes 40 ms, you'll know where to look. You've been there.

## Practice

**1.** Whoever types `example.org` comes with plain HTTP. Send them on to HTTPS with a second server on another port.

:::hint
A second `Server` with its own handler. `Task.WhenAll` lets both run.
:::

:::solution
```csharp
using var plain = new Server(
    new IPEndPoint(options.Address.Address, 8081),
    RedirectAsync);
plain.Start();
await Task.WhenAll(
    server.RunAsync(stop.Token), plain.RunAsync(stop.Token));

static Task<Response> RedirectAsync(
    Request request, CancellationToken stop)
{
    RequestHead head = request.Head;
    Response response = head.Method is "GET" or "HEAD"
        && head.Target.StartsWith('/')
        ? new Response(301).With(
            "Location", $"https://example.org{head.Target}")
        : new Response(400, "please use https\n");
    return Task.FromResult(response);
}
```

The name is written in the program, on purpose. If you took it from the `Host` header, whoever sends the request could choose where it leads.
:::

**2.** The first visit is still unencrypted, and somebody in the same café could answer it. Tell browsers never to try plain HTTP again.

:::hint
The header is `Strict-Transport-Security`, with `max-age` in seconds. Do you remember the function around a handler from F3.3?
:::

:::solution
```csharp
static Handler Strict(Handler inner) =>
    async (request, stop) =>
        (await inner(request, stop)).With(
            "Strict-Transport-Security", "max-age=31536000");
```

Begin with a small number, such as 300. A browser keeps this promise for as long as you said, a year in this case. If your certificate breaks, nobody can get in with a click on "continue anyway".
:::

**3.** 60,000 requests without a difference. Is our parser free of mistakes now?

:::answer
No. We know that it agrees with Kestrel on **these kinds** of mistakes. There could be one that both make. And what our five good requests and thirty pieces can't produce was never tried: very long heads, or bodies that arrive in many pieces.

Think of it like this: the old tests found what I was looking for, and the new one found what I wasn't looking for. Neither of them proves that nothing is left. In level 4, we'll get closer to that.
:::

## The files

:::solution Hearthserve/Options.cs and Program.cs (changed)
```csharp
using System.Net;

namespace Hearthserve;

/// <summary>What was said on the command line.</summary>
public sealed record Options(string Folder, IPEndPoint Address, string? CertificatePath, string? KeyPath)
{
    /// <summary>Null if something in there isn't right.</summary>
    public static Options? Read(string[] args)
    {
        if (args is not [var folder, .. var rest] || rest.Length % 2 != 0 || !Directory.Exists(folder)) return null;
        var options = new Options(Path.GetFullPath(folder), new IPEndPoint(IPAddress.Loopback, 8080), null, null);
        foreach (string[] pair in rest.Chunk(2))
        {
            switch (pair)
            {
                case ["--listen", var text] when IPEndPoint.TryParse(text, out IPEndPoint? address) && address.Port > 0: options = options with { Address = address }; break;
                case ["--cert", var path]: options = options with { CertificatePath = path }; break;
                case ["--key", var path]: options = options with { KeyPath = path }; break;
                default: return null;
            }
        }
        return options.CertificatePath is null == options.KeyPath is null ? options : null;      // both, or none
    }
}
```

```csharp
using System.Net;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Hearthserve;

if (Options.Read(args) is not { } options)
{
    Console.Error.WriteLine("usage: hearthserve FOLDER [--listen ADDRESS:PORT] [--cert FILE --key FILE]");
    return 2;
}
Certificate? certificate = options.CertificatePath is { } path ? new Certificate(path, options.KeyPath!) : null;

using var stop = new CancellationTokenSource();
using PosixSignalRegistration onTerm = PosixSignalRegistration.Create(PosixSignal.SIGTERM, Stop);      // systemd, and kill
using PosixSignalRegistration onInt = PosixSignalRegistration.Create(PosixSignal.SIGINT, Stop);        // Ctrl+C
using PosixSignalRegistration onHup = PosixSignalRegistration.Create(PosixSignal.SIGHUP, Reload);      // systemctl reload

using var server = new Server(options.Address, new FileServer(options.Folder).HandleAsync, certificate: certificate);
Console.WriteLine($"{options.Folder} is on {(certificate is null ? "http" : "https")}://{server.Start()}");
await server.RunAsync(stop.Token);
Console.WriteLine($"stopped, {server.Open} connections were left");
return 0;

void Stop(PosixSignalContext signal)
{
    signal.Cancel = true;      // we end by ourselves, when everybody is served
    stop.Cancel();
}

void Reload(PosixSignalContext signal)
{
    signal.Cancel = true;
    try
    {
        certificate?.Reload();
        Console.WriteLine(certificate is null ? "there's no certificate to read again" : "the certificate is read again");
    }
    catch (Exception problem) when (problem is IOException or UnauthorizedAccessException or CryptographicException)
    {
        Console.Error.WriteLine($"the old certificate stays: {problem.Message}");
    }
}
```
:::

:::solution Hearthserve/Server.cs and Connection.cs (changed)
```csharp
using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Security.Authentication;

namespace Hearthserve;

/// <summary>Accepts connections, but never more than the limit at once.</summary>
public sealed class Server(IPEndPoint address, Handler handler, Limits? limits = null, TimeProvider? clock = null, Certificate? certificate = null) : IDisposable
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
            await using Stream? stream = await OpenAsync(socket);
            if (stream is null) return;
            using var connection = new Connection(socket, stream, handler, _limits, clock ?? TimeProvider.System, stop);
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

    /// <summary>With a certificate, both sides agree on keys first. Null: that didn't work.</summary>
    private async Task<Stream?> OpenAsync(Socket socket)
    {
        var plain = new NetworkStream(socket, ownsSocket: true);
        if (certificate is null) return plain;

        var secure = new SslStream(plain, leaveInnerStreamOpen: false);
        using var tooLong = new CancellationTokenSource(_limits.Head, clock ?? TimeProvider.System);
        try
        {
            await secure.AuthenticateAsServerAsync(certificate.Options, tooLong.Token);
            return secure;
        }
        catch (Exception problem) when (problem is IOException or AuthenticationException or OperationCanceledException)
        {
            await secure.DisposeAsync();      // http on the https port, a client that doesn't trust us, or one that says nothing
            return null;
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
using System.Net.Security;
using System.Net.Sockets;
using Hearthserve.Core;

namespace Hearthserve;

/// <summary>One connection, and all the requests that come through it, one after the other.</summary>
public sealed class Connection : IDisposable
{
    private readonly Socket _socket;
    private readonly Stream _stream;
    private readonly ByteReader _reader;
    private readonly Handler _handler;
    private readonly Limits _limits;
    private readonly TimeProvider _clock;
    private readonly CancellationToken _stop;
    private readonly CancellationTokenSource _tooLong;             // one alarm clock, set again for each step
    private readonly CancellationTokenSource _stopOrTooLong;
    private readonly byte[] _out = new byte[16 * 1024];

    public Connection(Socket socket, Stream stream, Handler handler, Limits limits, TimeProvider clock, CancellationToken stop)
    {
        (_socket, _stream, _handler, _limits, _clock, _stop) = (socket, stream, handler, limits, clock, stop);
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
        if (_stream is SslStream secure) await secure.ShutdownAsync();      // so that the client knows nobody cut the answer short
        _socket.Shutdown(SocketShutdown.Send);
        using var moment = new CancellationTokenSource(TimeSpan.FromSeconds(2), _clock);
        var ignored = new byte[8192];
        while (await _stream.ReadAsync(ignored, moment.Token) > 0) { }
    }

    public void Dispose()
    {
        _stopOrTooLong.Dispose();
        _tooLong.Dispose();
    }
}
```
:::

:::solution Hearthserve/RequestBody.cs and ReasonPhrases.cs (changed)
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
            ReadOnlyMemory<byte> line = await reader.ReadLineAsync(stop);
            if (line.IsEmpty)
            {
                _isDone = true;
                return;
            }
            if (RequestParser.MistakeIn(line.Span) is { } mistake) throw new BadRequestException(400, mistake);
        }
        throw new BadRequestException(431, "there are too many headers");
    }
}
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
        411 => "Length Required",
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
:::

:::solution Hearthserve.Core/RequestParser.cs and Framing.cs (changed)
```csharp
using System.Buffers;
using System.Globalization;
using System.Net;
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

    private static readonly SearchValues<char> InHost = SearchValues.Create("-._0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz");

    public static ParseResult Parse(ReadOnlySpan<byte> bytes)
    {
        // Some old clients send an empty line after a body. The RFC wants us to pass over one.
        int skipped = bytes.StartsWith("\r\n"u8) ? 2 : 0;
        bytes = bytes[skipped..];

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
        if (!IsTarget(method, target)) return new Refused(400, "the target must begin with a slash");
        if (version.Length != 8 || !version.StartsWith("HTTP/"u8) || version[6] != '.' || !char.IsAsciiDigit((char)version[5]) || !char.IsAsciiDigit((char)version[7])) return new Refused(400, "the version isn't one");
        if (version[5] != '1' || version[7] > '1') return new Refused(505, "only HTTP/1.1 and HTTP/1.0 are spoken here");

        var headers = new List<Header>(capacity: 16);
        while (!rest.IsEmpty)
        {
            line = NextLine(ref rest);
            if (headers.Count == MaxHeaders) return new Refused(431, "there are too many headers");
            if (MistakeIn(line) is { } mistake) return new Refused(400, mistake);
            int colon = line.IndexOf((byte)':');
            headers.Add(new Header(Encoding.ASCII.GetString(line[..colon]), Encoding.Latin1.GetString(line[(colon + 1)..].Trim(" \t"u8))));
        }

        var head = new RequestHead(Encoding.ASCII.GetString(method), Encoding.ASCII.GetString(target), version[7] - '0', headers);
        int hosts = head.Count("Host");
        if (hosts > 1 || (hosts == 0 && head.MinorVersion >= 1)) return new Refused(400, "there must be exactly one Host");
        if (!IsHost(head["Host"])) return new Refused(400, "the Host isn't a name or an address");
        return new Complete(head, skipped + end + 4);
    }

    /// <summary>What's wrong with this line, if it should be a header. Null if it's fine.</summary>
    public static string? MistakeIn(ReadOnlySpan<byte> line)
    {
        int colon = line.IndexOf((byte)':');
        if (colon <= 0) return "a header needs a name and a colon";
        if (line[..colon].ContainsAnyExcept(Token)) return "a header's name has a character that isn't allowed";
        return line[(colon + 1)..].ContainsAnyExcept(InValue) ? "a header's value has a character that isn't allowed" : null;
    }

    // "example.org", "127.0.0.1:8080" or "[::1]:8080". Empty is allowed: then the client doesn't know our name.
    private static bool IsHost(ReadOnlySpan<char> host)
    {
        int end = host.StartsWith('[') ? host.IndexOf(']') + 1 : host.IndexOf(':');
        ReadOnlySpan<char> name = end < 0 ? host : host[..end], port = end < 0 ? "" : host[end..];
        if (name.IsEmpty && !port.IsEmpty) return false;
        if (!port.IsEmpty && (port[0] != ':' || !ushort.TryParse(port[1..], NumberStyles.None, CultureInfo.InvariantCulture, out _))) return false;
        return name.StartsWith('[') ? IPAddress.TryParse(name[1..^1], out _) : !name.ContainsAnyExcept(InHost);
    }

    // Normally "/path". A client that thinks we're a proxy sends the whole address, and OPTIONS may ask about "*".
    private static bool IsTarget(ReadOnlySpan<byte> method, ReadOnlySpan<byte> target) =>
        target[0] == '/' || target.StartsWith("http://"u8) || target.StartsWith("https://"u8) || (target.SequenceEqual("*"u8) && method.SequenceEqual("OPTIONS"u8));

    private static ReadOnlySpan<byte> NextLine(ref ReadOnlySpan<byte> rest)
    {
        int end = rest.IndexOf("\r\n"u8);
        ReadOnlySpan<byte> line = rest[..end];
        rest = rest[(end + 2)..];
        return line;
    }
}
```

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
        if (lengths == 0) return head is { MinorVersion: 0, Method: "POST" or "PUT" } ? new Refused(411, "HTTP/1.0 needs a Content-Length here") : new FixedLength(0);
        if (lengths > 1) return new Refused(400, "there's more than one Content-Length");

        // NumberStyles.None: only digits. No sign, no spaces, no 1e3.
        return long.TryParse(head["Content-Length"], NumberStyles.None, CultureInfo.InvariantCulture, out long length)
            ? new FixedLength(length)
            : new Refused(400, "the Content-Length isn't a number");
    }

    /// <summary>The line in front of a piece: "1a3" or "1a3;name=value". Null if it's something else.</summary>
    public static int? ChunkLength(ReadOnlySpan<byte> line)
    {
        if (line.IndexOfAnyInRange((byte)0, (byte)31) >= 0) return null;      // a lone \n would be the end of the line for somebody else
        int end = line.IndexOf((byte)';');
        if (end >= 0) line = line[..end];
        if (line.IsEmpty || line.Length > 7) return null;      // 7 digits are 268 MB, and that's plenty for one piece
        return int.TryParse(line, NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out int length) ? length : null;
    }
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
    <FrameworkReference Include="Microsoft.AspNetCore.App" /> <!-- the other server, to compare with -->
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

:::solution Hearthserve.Tests/SameAsKestrelTests.cs
```csharp
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Logging;
using Xunit.Abstractions;

namespace Hearthserve.Tests;

/// <summary>Sends the same bytes to Kestrel and to our server. Both say what they understood.</summary>
public sealed class SameAsKestrelTests(ITestOutputHelper output) : IAsyncLifetime, IDisposable
{
    private static readonly int[] Patience = [50, 2000];      // milliseconds
    private readonly CancellationTokenSource _stop = new();
    private Server _ours = null!;
    private WebApplication _kestrel = null!;
    private IPEndPoint _oursAt = null!, _kestrelAt = null!;

    public async Task InitializeAsync()
    {
        _ours = new Server(new IPEndPoint(IPAddress.Loopback, 0), async (request, stop) =>
        {
            byte[] body = await request.Body.ReadAllAsync(limit: 100_000);
            return new Response(200, Understood(request.Head.Method, request.Head.Target, body));
        });
        _oursAt = _ours.Start();
        _ = _ours.RunAsync(_stop.Token);

        WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
        builder.Logging.ClearProviders();
        builder.WebHost.ConfigureKestrel(options => options.Listen(IPAddress.Loopback, 0));
        _kestrel = builder.Build();
        _kestrel.Run(async context =>
        {
            using var body = new MemoryStream();
            await context.Request.Body.CopyToAsync(body);
            string target = context.Features.Get<Microsoft.AspNetCore.Http.Features.IHttpRequestFeature>()!.RawTarget;
            string text = Understood(context.Request.Method, target, body.ToArray());
            context.Response.ContentLength = text.Length;
            await context.Response.WriteAsync(text);
        });
        await _kestrel.StartAsync();
        _kestrelAt = IPEndPoint.Parse(new Uri(_kestrel.Urls.Single()).Authority);
    }

    public async Task DisposeAsync()
    {
        await _stop.CancelAsync();
        await _kestrel.DisposeAsync();
    }

    public void Dispose()
    {
        _ours.Dispose();
        _stop.Dispose();
    }

    private static string Understood(string method, string target, byte[] body) => $"[{method} {target} {Convert.ToHexString(body)}]";

    /// <summary>Sends the bytes, and reads until the server closes the connection or is quiet for so long.</summary>
    private static async Task<string> AskAsync(IPEndPoint address, byte[] bytes, TimeSpan patience)
    {
        using var client = new TcpClient();
        await client.ConnectAsync(address);
        NetworkStream stream = client.GetStream();
        using var quiet = new CancellationTokenSource();
        var answer = new MemoryStream();
        var buffer = new byte[8192];
        try
        {
            await stream.WriteAsync(bytes);
            while (true)
            {
                quiet.CancelAfter(patience);
                int count = await stream.ReadAsync(buffer, quiet.Token);
                if (count == 0) break;
                answer.Write(buffer, 0, count);
            }
        }
        catch (Exception problem) when (problem is IOException or OperationCanceledException)
        {
            // It hung up on us, or it waits for more. What came before still counts.
        }
        return Summary(Encoding.Latin1.GetString(answer.ToArray()));
    }

    // For example "[GET /a ] refused". Which number a refusal has, and how it's explained, may differ.
    private static string Summary(string text)
    {
        var parts = new List<string>();
        while (text.IndexOf("\r\n\r\n", StringComparison.Ordinal) is >= 0 and var end)
        {
            string head = text[..end], status = head.Split(' ')[1];
            string? line = head.Split("\r\n").FirstOrDefault(line => line.StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase));
            int length = line is null ? 0 : int.Parse(line[15..], CultureInfo.InvariantCulture);
            if (status != "100") parts.Add(status == "200" ? text.Substring(end + 4, length) : "refused");
            text = text[(end + 4 + length)..];
        }
        return string.Join(" ", parts);
    }

    /// <summary>We may refuse more than Kestrel does. But what we do accept, we must understand in the same way.</summary>
    private static bool IsAsCareful(string ours, string kestrel) => ours == kestrel || (ours.EndsWith("refused", StringComparison.Ordinal) && kestrel.StartsWith(ours[..^7], StringComparison.Ordinal));

    private static string Show(byte[] bytes) => Encoding.Latin1.GetString(bytes).Replace("\r", "\\r").Replace("\n", "\\n").Replace("\0", "\\0");

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    public async Task We_never_understand_something_else(int seed)
    {
        var random = new Random(seed);
        var differences = new Dictionary<string, (int Count, string Example)>();
        byte[][] requests = [.. Enumerable.Range(0, 5000).Select(_ => Mutations.Next(random))];
        await Parallel.ForEachAsync(requests, new ParallelOptions { MaxDegreeOfParallelism = 16 }, async (bytes, _) =>
        {
            string ours = "", kestrel = "";
            foreach (int patience in Patience)      // only a difference is worth a longer look
            {
                ours = await AskAsync(_oursAt, bytes, TimeSpan.FromMilliseconds(patience));
                kestrel = await AskAsync(_kestrelAt, bytes, TimeSpan.FromMilliseconds(patience));
                if (IsAsCareful(ours, kestrel)) return;
            }
            string kind = $"ours: {ours}   kestrel: {kestrel}";
            lock (differences)
            {
                (int count, string example) = differences.GetValueOrDefault(kind, (0, Show(bytes)));
                differences[kind] = (count + 1, example);
            }
        });
        foreach ((string kind, (int count, string example)) in differences.OrderByDescending(pair => pair.Value.Count)) output.WriteLine($"{count.ToString(CultureInfo.InvariantCulture)}x {kind}\n    {example}");
        Assert.Empty(differences);
    }
}

/// <summary>Good requests with small mistakes in them.</summary>
internal static class Mutations
{
    private static readonly string[] Good =
    [
        "GET /a HTTP/1.1\r\nHost: a\r\n\r\n",
        "GET /a?b=c HTTP/1.0\r\n\r\n",
        "POST /p HTTP/1.1\r\nHost: a\r\nContent-Length: 5\r\n\r\nhello",
        "POST /p HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhello\r\n3;x=y\r\nyou\r\n0\r\n\r\n",
        "POST /p HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n1\r\n!\r\n0\r\nTrailer: t\r\n\r\n",
    ];

    private static readonly string[] Pieces =
    [
        " ", "\t", "\r", "\n", "\r\n", "\0", ":", ",", ";", "0", "1", "5", "f", "-", "+", "%", "/", "x", "\u007f", "HTTP/1.1", "chunked",
        "Host: b\r\n", "Content-Length: 5\r\n", "Content-Length: 6\r\n", "Transfer-Encoding: chunked\r\n", "Transfer-Encoding: gzip\r\n", "Connection: close\r\n", "X : y\r\n", " folded\r\n",
    ];

    public static byte[] Next(Random random)
    {
        string text = Good[random.Next(Good.Length)];
        for (int i = random.Next(1, 4); i > 0; i--)
        {
            int place = random.Next(text.Length + 1);
            text = random.Next(3) switch
            {
                0 => text.Remove(Math.Min(place, text.Length - 1), 1),
                1 => text.Insert(random.Next(2) == 0 ? LineStart(text, place) : place, Pieces[random.Next(Pieces.Length)]),
                _ => text[..place] + Pieces[random.Next(Pieces.Length)] + text[Math.Min(place + 1, text.Length)..],
            };
        }
        return Encoding.Latin1.GetBytes(text + "GET /next HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n");
    }

    private static int LineStart(string text, int place) => text.LastIndexOf('\n', Math.Max(place - 1, 0)) + 1;
}
```
:::

:::solution Hearthserve.Tests/HttpsTests.cs and OptionsTests.cs
```csharp
using System.Net;
using System.Net.Security;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Microsoft.Extensions.Time.Testing;

namespace Hearthserve.Tests;

public sealed class HttpsTests : IDisposable
{
    private readonly DirectoryInfo _folder = Directory.CreateTempSubdirectory("hearthserve");
    private readonly FakeTimeProvider _clock = new();
    private readonly CancellationTokenSource _stop = new();
    private readonly Certificate _certificate;
    private readonly Server _server;
    private readonly IPEndPoint _address;

    public HttpsTests()
    {
        WriteCertificate("CN=first");
        _certificate = new Certificate(PathOf("cert.pem"), PathOf("key.pem"));
        _server = new Server(new IPEndPoint(IPAddress.Loopback, 0), (request, _) => Task.FromResult(new Response(200, "for your eyes only")), clock: _clock, certificate: _certificate);
        _address = _server.Start();
        _ = _server.RunAsync(_stop.Token);
    }

    public void Dispose()
    {
        _stop.Cancel();
        _server.Dispose();
        _stop.Dispose();
        _folder.Delete(recursive: true);
    }

    private string PathOf(string name) => Path.Combine(_folder.FullName, name);

    private void WriteCertificate(string name)
    {
        using var key = ECDsa.Create(ECCurve.NamedCurves.nistP256);
        using X509Certificate2 certificate = new CertificateRequest(name, key, HashAlgorithmName.SHA256).CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
        File.WriteAllText(PathOf("cert.pem"), certificate.ExportCertificatePem());
        File.WriteAllText(PathOf("key.pem"), key.ExportPkcs8PrivateKeyPem());
    }

    // Accepts exactly the certificate that we just wrote, and tells its name.
    private async Task<(string Name, string Text)> GetAsync()
    {
        using X509Certificate2 expected = X509CertificateLoader.LoadCertificateFromFile(PathOf("cert.pem"));
        string name = "";
        using var http = new HttpClient(new HttpClientHandler
        {
            ServerCertificateCustomValidationCallback = (_, certificate, _, _) =>
            {
                name = certificate!.Subject;
                return certificate.Thumbprint == expected.Thumbprint;
            },
        });
        string text = await http.GetStringAsync($"https://{_address}/");
        return (name, text);
    }

    [Fact]
    public async Task The_answer_comes_encrypted() => Assert.Equal(("CN=first", "for your eyes only"), await GetAsync());

    [Fact]
    public async Task A_new_certificate_without_a_restart()
    {
        await GetAsync();
        WriteCertificate("CN=second");
        _certificate.Reload();
        Assert.Equal("CN=second", (await GetAsync()).Name);
    }

    [Fact]
    public async Task A_broken_file_does_not_replace_a_good_certificate()
    {
        string good = await File.ReadAllTextAsync(PathOf("cert.pem"));
        await File.WriteAllTextAsync(PathOf("cert.pem"), "half a certific");
        Assert.Throws<CryptographicException>(_certificate.Reload);
        await File.WriteAllTextAsync(PathOf("cert.pem"), good);
        Assert.Equal("CN=first", (await GetAsync()).Name);
    }

    [Fact]
    public async Task Plain_http_gets_no_answer_and_does_no_harm()
    {
        using var http = new HttpClient();
        await Assert.ThrowsAsync<HttpRequestException>(() => http.GetStringAsync($"http://{_address}/"));
        Assert.Equal("CN=first", (await GetAsync()).Name);
    }

    [Fact]
    public async Task Who_says_nothing_cannot_keep_a_place()
    {
        using var silent = new Socket(SocketType.Stream, ProtocolType.Tcp);
        await silent.ConnectAsync(_address);
        while (_server.Open == 0) await Task.Delay(10);
        await Task.Delay(100);
        _clock.Advance(TimeSpan.FromSeconds(11));
        Assert.Equal(0, await silent.ReceiveAsync(new byte[1]).WaitAsync(TimeSpan.FromSeconds(10)));
    }

    [Fact]
    public async Task The_end_is_signed_too()
    {
        using var socket = new Socket(SocketType.Stream, ProtocolType.Tcp);
        await socket.ConnectAsync(_address);
        await using var secure = new SslStream(new NetworkStream(socket), leaveInnerStreamOpen: false, (_, certificate, _, _) => certificate?.Subject == "CN=first");
        await secure.AuthenticateAsClientAsync("first");
        await secure.WriteAsync("GET / HTTP/1.1\r\nHost: a\r\nConnection: close\r\n\r\n"u8.ToArray());
        using var reader = new StreamReader(secure);
        Assert.EndsWith("for your eyes only", await reader.ReadToEndAsync().WaitAsync(TimeSpan.FromSeconds(10)));
    }
}
```

```csharp
namespace Hearthserve.Tests;

public class OptionsTests
{
    private static readonly string Folder = Path.GetTempPath();

    [Fact]
    public void Everything_has_a_careful_default()
    {
        Options options = Options.Read([Folder])!;
        Assert.Equal("127.0.0.1:8080", options.Address.ToString());      // only this computer, until somebody says otherwise
        Assert.Null(options.CertificatePath);
    }

    [Fact]
    public void All_of_them()
    {
        Options options = Options.Read([Folder, "--key", "k.pem", "--listen", "[::]:443", "--cert", "c.pem"])!;
        Assert.Equal(("[::]:443", "c.pem", "k.pem"), (options.Address.ToString(), options.CertificatePath, options.KeyPath));
    }

    [Theory]
    [InlineData("--listen")]
    [InlineData("--listen", "127.0.0.1")]
    [InlineData("--listen", "localhost:80")]
    [InlineData("--cert", "c.pem")]
    [InlineData("--key", "k.pem")]
    [InlineData("--what", "ever")]
    public void Half_an_answer_is_refused(params string[] more) => Assert.Null(Options.Read([Folder, .. more]));
}
```
:::

:::solution Hearthserve.Tests/RequestParserTests.cs and FramingTests.cs (changed)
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

    [Theory]
    [InlineData("\r\nGET / HTTP/1.1\r\nHost: a\r\n\r\n")]
    [InlineData("GET http://example.org/ HTTP/1.1\r\nHost: example.org\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost:\r\n\r\n")]
    [InlineData("OPTIONS * HTTP/1.1\r\nHost: [::1]:8080\r\n\r\n")]
    public void Rare_but_right(string text) => Assert.Equal(text.Length, Assert.IsType<Complete>(Parse(text).Value).Length);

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
    [InlineData("GET a HTTP/1.1\r\nHost: a\r\n\r\n")]                           // no slash
    [InlineData("GET * HTTP/1.1\r\nHost: a\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a/b\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: :80\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a:\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a:99999\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: a:b\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: [::1\r\n\r\n")]
    [InlineData("GET / HTTP/1.1\r\nHost: [a]:80\r\n\r\n")]
    [InlineData("\r\n\r\nGET / HTTP/1.1\r\nHost: a\r\n\r\n")]                     // one empty line is fine, but not two
    public void Nonsense_is_refused(string text) => Assert.Equal(400, StatusOf(text));

    [Fact]
    public void Only_version_1_is_spoken()
    {
        Assert.Equal(505, StatusOf("GET / HTTP/2.0\r\nHost: a\r\n\r\n"));
        Assert.Equal(505, StatusOf("GET / HTTP/1.2\r\nHost: a\r\n\r\n"));      // it never existed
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
    public void The_old_version_has_no_pieces()
    {
        Assert.IsType<Refused>(Of("Transfer-Encoding: chunked\r\n", version: 0).Value);
        Assert.IsType<Refused>(Of("", version: 0).Value);      // a POST that doesn't say how long it is
    }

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
    [InlineData("1;a\nb", null)]
    [InlineData("1;a\rb", null)]
    public void The_length_of_a_piece(string line, int? expected) => Assert.Equal(expected, Framing.ChunkLength(Encoding.ASCII.GetBytes(line)));
}
```
:::

## Self-check

> [!CHECK]
> - What can a second program find that your own tests can't?
> - Two programs disagree. How do you find out who's right?
> - Why doesn't `Connection` know whether it's encrypted?
> - Why does `Reload` load everything before it changes anything?
> - What can an intruder still do in our service, and what can't they?

## Checkpoint

That's level 3. hearthserve has about 1,200 lines and 160 tests. You read a specification and turned it into a program, you measured before you changed anything, and you let a stranger judge your work.

One question is still open. Tests show that something works in the cases you've tried. But what if it must be right **always**, even if the computer it runs on belongs to somebody who's cheating? Level 4 is about that: **emberproof**, a log that nobody can change without being caught. It begins with [F4.1: Who changed the log?](/tracks/csharp-full-scale/f4-1-merkle-tree).
