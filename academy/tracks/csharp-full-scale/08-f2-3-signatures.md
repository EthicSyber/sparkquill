---
title: "F2.3: Who sends, and where to"
group: "Level 2: Running (sparkrelay)"
summary: Sign every message so that receivers can trust it, let only known senders in, and make sure that no receiver can turn your relay against your own network.
decks: [csharp]
labs: [dotnet-cli-workflow]
tags: [csharp, secure-coding]
---
## What you'll build

sparkrelay sits in the middle. That's a good place for an attacker, too. After this lesson, every message carries a signature, strangers can't send, and addresses inside your own network are out of reach:

```text
webhook-id: 01a2a798-3c59-7814-bcc0-c5e78d5da3da
webhook-timestamp: 1798108101
webhook-signature: v1,4cLaA33XCqgSQvQoFS/lRmsPOBbxmQ3i1LC2NlgzZ1o=
```

```text
localhost leads to 127.0.0.1, which isn't on the public internet
```

## What you'll learn

- Proving who wrote a message, with an HMAC and a published format
- Server-side request forgery (SSRF): how a server is talked into attacking itself
- Checking the address you **connect to**, not the one you read
- Keeping keys so that your settings are worthless to a thief

## Break it: a receiver that sends you elsewhere

A new customer gives you an address for its messages. It looks fine: a server on the internet. You enter it, and the relay starts sending.

Your computer also runs an admin page. It has no password, because it only listens on 127.0.0.1, and nobody can get there from outside. This program plays both:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
WebApplicationBuilder builder = WebApplication.CreateSlimBuilder();
builder.Logging.SetMinimumLevel(LogLevel.Warning);
WebApplication app = builder.Build();

// A receiver somewhere on the internet. It isn't what it seems.
app.MapPost("/billing", () => Results.Redirect("http://127.0.0.1:5400/cache/clear", preserveMethod: true));

// Our own admin page. It needs no password, since only this computer can reach it.
app.MapPost("/cache/clear", (HttpRequest request) => Console.WriteLine($"cache cleared for {request.HttpContext.Connection.RemoteIpAddress}"));

app.Run("http://127.0.0.1:5400");
```

I pointed billing at the first one, with the relay from F2.2, and sent one message. The admin page printed:

```text
cache cleared for 127.0.0.1
```

What happened? The customer's server answered `307`: "please send that to http://127.0.0.1:5400/cache/clear". `HttpClient` follows such answers all by itself, up to 50 times, with the same method and the same data. (Only from `https` to plain `http` it doesn't go. That stops this attack for `https` addresses, and not the next one.) From the relay's point of view, 127.0.0.1 is the relay's own computer. So it sent the request to the one place that nobody else can reach. And it wrote down that the message was delivered.

This is called **server-side request forgery**. In the cloud it's worse. There, the address 169.254.169.254 hands out information about the server itself, often with keys. A relay is a program that sends requests to addresses other people chose. If any program needs protection against this, it's this one.

## Step 1: which addresses are public?

```csharp
using System.Net;
using System.Net.Sockets;

namespace Sparkrelay.Core;

/// <summary>Knows which addresses are on the public internet. The others are your own computer, your network, or special.</summary>
public static class PublicAddress
{
    private static readonly IPNetwork[] Special4 = Parse(
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12",
        "192.0.0.0/24", "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
        "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4");

    // In IPv6 it's the other way round: only 2000::/3 is public, and these parts of it aren't.
    private static readonly IPNetwork Global6 = IPNetwork.Parse("2000::/3");
    private static readonly IPNetwork[] Special6 = Parse("2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20");

    public static bool Is(IPAddress address)
    {
        if (address.IsIPv4MappedToIPv6) address = address.MapToIPv4();      // ::ffff:127.0.0.1 is 127.0.0.1
        return address.AddressFamily == AddressFamily.InterNetwork
            ? !Special4.Any(network => network.Contains(address))
            : Global6.Contains(address) && !Special6.Any(network => network.Contains(address));
    }

    private static IPNetwork[] Parse(params string[] networks) => [.. networks.Select(network => IPNetwork.Parse(network))];
}
```

The list comes from IANA, the organization that hands out addresses. Beside the well-known ones there are some you'd forget: `0.0.0.0` means "this computer" on Linux. `100.64.0.0/10` belongs to providers, and some clouds use it for internal services.

For IPv6 the test is turned around. It doesn't list what's forbidden, it lists what's allowed. **If you forget something on a list of forbidden things, there's a hole. If you forget something on a list of allowed things, somebody complains.** Whenever you can choose, choose the second kind.

And `::ffff:127.0.0.1` is an IPv4 address in IPv6 clothes. Many real programs had a filter and forgot that one.

## Step 2: check at the last moment

The obvious place for the check is the settings: look up the name, check the address, done. But whoever owns the name also owns the answer. When you check, `hook.example` leads to a harmless server. One minute later, it leads to 127.0.0.1. This is known as **DNS rebinding**.

So we check where it can't be avoided, when the connection is made:

```csharp
public static HttpMessageHandler Handler(bool mayBePrivate, Resolver resolve) => new SocketsHttpHandler
{
    AllowAutoRedirect = false,                              // a receiver doesn't decide where we go
    UseProxy = false,                                       // a proxy would connect for us, without our check
    UseCookies = false,
    PooledConnectionLifetime = TimeSpan.FromMinutes(2),     // so that we notice when a name moves
    ConnectCallback = async (context, stop) => await ConnectAsync(context.DnsEndPoint, mayBePrivate, resolve, stop),
};

private static async Task<Stream> ConnectAsync(DnsEndPoint target, bool mayBePrivate, Resolver resolve, CancellationToken stop)
{
    IPAddress[] addresses = await resolve(target.Host, stop);
    if (!mayBePrivate && addresses.FirstOrDefault(address => !PublicAddress.Is(address)) is { } forbidden)
    {
        throw new IOException($"{target.Host} leads to {forbidden}, which isn't on the public internet");
    }

    // We connect to the addresses we checked. Asking for the name again could give another answer.
    var socket = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true };
    try
    {
        await socket.ConnectAsync(addresses, target.Port, stop);
        return new NetworkStream(socket, ownsSocket: true);
    }
    catch
    {
        socket.Dispose();
        throw;
    }
}
```

`ConnectCallback` replaces the way in which `HttpClient` opens connections. We look up the name **once**, check all addresses, and connect to exactly those. There's no gap between the check and the use. Whatever trick was used to write the address, `0x7f000001` or a name or IPv6, here it's just an address.

If a name has five addresses and one is forbidden, we refuse all five. An honest receiver has no reason for such a mix.

The other lines close the side doors:

- `AllowAutoRedirect = false`: a `307` is now a failed delivery, and its address is never visited.
- `UseProxy = false`: with a proxy, we'd connect to the proxy, and it would open the real connection, without our check.
- `PooledConnectionLifetime`: connections are kept open and used again. After two minutes there's a new one, so we notice when a receiver has moved.

> [!NOTE]
> Sometimes a receiver really is in your own network. Then you set `IsPrivate` for this one destination. It's a decision that somebody made and wrote down, and not an accident. These destinations have their own `HttpClient`, so that an open connection is never shared between the two worlds.

For everybody else, `https` is now required. The validator refuses `http` at the start.

```csharp
[Theory]
[InlineData("127.0.0.1")]
[InlineData("0x7f000001")]
[InlineData("[::ffff:127.0.0.1]")]
[InlineData("harmless.example")]
public async Task There_is_no_way_to_our_own_computer(string host)
{
    using var client = new HttpClient(Clients.Handler(mayBePrivate: false, (name, _) => Task.FromResult(IPAddress.TryParse(name, out IPAddress? address) ? new[] { address } : [IPAddress.Loopback])));

    var problem = await Assert.ThrowsAsync<HttpRequestException>(() => client.PostAsync(Address(host), new StringContent("x")));

    Assert.Contains("isn't on the public internet", problem.Message);
    Assert.Equal(0, _visits);
}
```

The test opens a real port on the own computer and counts visitors. The most important line is the last one. An error message is nice, but the proof is that nobody came.

## Step 3: a signature

Turn it around, and be billing. A request arrives: "order 17 was paid". Is it from the relay? Anybody can send a request to a public address.

Both sides know a secret. The sender computes a value from the secret **and** the message, and sends it along. The receiver computes it again and compares. Without the secret, nobody can compute it for a message that they've changed or made up. It's called an **HMAC**.

```csharp
/// <summary>With two secrets there are two signatures, and the receiver needs to know only one of them.</summary>
public static string Sign(IEnumerable<byte[]> secrets, string id, DateTimeOffset time, ReadOnlySpan<byte> body)
{
    byte[] signed = SignedPart(id, time, body);
    return string.Join(' ', secrets.Select(secret => $"v1,{Convert.ToBase64String(HMACSHA256.HashData(secret, signed))}"));
}

private static byte[] SignedPart(string id, DateTimeOffset time, ReadOnlySpan<byte> body) => [.. Encoding.UTF8.GetBytes($"{id}.{time.ToUnixTimeSeconds()}."), .. body];

/// <summary>The receiver's side.</summary>
public static bool IsValid(byte[] secret, string id, string timestamp, string signatures, ReadOnlySpan<byte> body, DateTimeOffset now)
{
    if (!long.TryParse(timestamp, out long seconds) || Math.Abs(now.ToUnixTimeSeconds() - seconds) > Tolerance.TotalSeconds) return false;
    byte[] expected = Encoding.ASCII.GetBytes(Sign([secret], id, DateTimeOffset.FromUnixTimeSeconds(seconds), body));
    return signatures.Split(' ').Any(signature => CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(signature), expected));
}
```

Four details, and each one was a hole in somebody's program:

1. **The id and the time are signed too.** If only the body was signed, an attacker could send an old message again under a new id.
2. **The time must be fresh**, within five minutes. A message recorded yesterday is worthless today.
3. **`FixedTimeEquals`** always takes the same time. A normal comparison stops at the first wrong letter. Somebody who measures very exactly could guess the signature letter by letter.
4. **There can be several secrets.** To change one, you add the new one, tell the receiver, and later remove the old one. For a while there are two signatures, and no message is lost.

I didn't invent the format. It's from [Standard Webhooks](https://www.standardwebhooks.com/), and there are finished libraries for it in many languages. Your receivers don't need code from you, only the secret.

That gives us a judge again. The specification has an example with a secret, a message and the right result:

```csharp
[Fact]
public void It_is_the_same_as_in_the_specification()
{
    byte[] secret = Signature.ParseSecret("whsec" + "_" + "MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw")!;
    string signature = Signature.Sign([secret], "msg_p5jXN8AQM9LWM0D4loKWxJek", DateTimeOffset.FromUnixTimeSeconds(1614265330), """{"test": 2432232314}"""u8);
    Assert.Equal("v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE=", signature);
}
```

I also received a message from sparkrelay with the official Python library, and it accepted the signature.

> [!TIP]
> In the test, the secret is put together from pieces. GitHub looks for things that look like secrets and refuses the push. It can't know that this one is from a book. That's a good habit of GitHub's, so work with it.

## Step 4: who may send?

```csharp
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Options;

namespace Sparkrelay;

/// <summary>Who may give us messages. We only keep hashes of the keys, so our settings are no use to a thief.</summary>
public sealed class Senders(IOptions<RelayOptions> options)
{
    private readonly (string Name, byte[] Hash)[] _senders = [.. options.Value.Senders.Select(sender => (sender.Name, Convert.FromHexString(sender.KeyHash)))];

    public static string NewKey() => "srk_" + Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));

    public static byte[] Hash(string key) => SHA256.HashData(Encoding.UTF8.GetBytes(key));

    /// <summary>The name that belongs to "Authorization: Bearer ...", or null.</summary>
    public string? Find(string? authorization)
    {
        if (authorization is null || !authorization.StartsWith("Bearer ", StringComparison.Ordinal)) return null;
        byte[] hash = Hash(authorization["Bearer ".Length..]);
        return _senders.FirstOrDefault(sender => CryptographicOperations.FixedTimeEquals(sender.Hash, hash)).Name;
    }
}
```

The relay stores only a **hash** of each key. When a request comes in, its key is hashed too, and the hashes are compared. If your settings end up in a backup or a screenshot, nobody can send with them.

For passwords, a simple SHA-256 would be wrong, because people choose bad passwords, and an attacker tries out billions. Our keys are 32 random bytes. Nobody tries those out.

The relay makes both kinds itself:

```text
$ dotnet run --project Sparkrelay -- new-key
for the sender:  srk_05c410322ff469987834c5d375cfb1b8...
for the relay:   053cf2ccd542b39efc8f0412a2ac5fc5b5c3...
```

The check is a filter in front of the endpoint:

```csharp
private static async ValueTask<object?> OnlyKnownSendersAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
{
    HttpRequest request = context.HttpContext.Request;
    bool isKnown = context.HttpContext.RequestServices.GetRequiredService<Senders>().Find(request.Headers.Authorization) is not null;
    return isKnown ? await next(context) : Results.Problem("this needs a key: Authorization: Bearer ...", statusCode: 401);
}
```

## Step 5: where do the secrets live?

Not in `appsettings.json`, because that's in git. The secret in `appsettings.Development.json` is only the text "only for this computer, no secret" in Base64.

On a server, .NET also reads environment variables. Two underscores stand for the colon:

```text
Relay__Destinations__0__Secrets__0=whsec_...
Relay__Senders__0__KeyHash=053cf2cc...
```

In F2.5, a file that only the service can read will hold them.

## Step 6: try it again

The same trap, with the new relay. The admin page prints nothing, and in the table it says:

```text
billing   1 try    answered 307
```

And an address that leads to the own computer, without `IsPrivate`:

```text
billing   1 try    localhost leads to 127.0.0.1, which isn't
                   on the public internet (localhost:5400)
```

`tools/receiver.cs` now checks the signature and answers 401 if it's wrong. It uses the class from `Sparkrelay.Core` for that. A program in a single file can refer to a project with `#:project`.

## Practice

**1.** A receiver checks the signature, but it reads the body as JSON first, and computes the HMAC from the JSON that it writes out again. What happens?

:::answer
The signature is nearly always wrong. The bytes must be exactly the ones that were sent, and JSON can be written in many ways: with or without spaces, `25.00` or `25.0`. Always check the raw bytes, **before** you read them. That's safer as well, because the JSON reader never sees data from strangers.
:::

**2.** Two shops use the relay. Both have an order 17, and both use `order-17` as `Idempotency-Key`. The second one gets a 422. Repair it.

:::hint
The filter knows who's sending. `HttpContext.Items` takes things along to the endpoint.
:::

:::solution
In the filter:

```csharp
private static async ValueTask<object?> OnlyKnownSendersAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
{
    HttpRequest request = context.HttpContext.Request;
    string? sender = context.HttpContext.RequestServices.GetRequiredService<Senders>().Find(request.Headers.Authorization);
    context.HttpContext.Items["sender"] = sender;
    return sender is not null ? await next(context) : Results.Problem("this needs a key: Authorization: Bearer ...", statusCode: 401);
}
```

And in `AcceptAsync`, after the checks of the id:

```csharp
id = $"{request.HttpContext.Items["sender"]}.{id}";
```

Now the ids are `shop-one.order-17` and `shop-two.order-17`. There was more to it than a nuisance: with the shared names, one shop could find out by trying which orders the other one has. Two tests expect the old id, so change them too.
:::

**3.** The customer's name leads to a public address: your own office's, from outside. Does our check help?

:::answer
No. The address is public, and the check can't know that it's yours. Some routers send such a connection back inside. Against that, a firewall rule for the server helps: "this computer may go out to the internet on port 443, and nowhere else". Do both. The check in the program protects you when somebody forgets the rule, and the other way round.
:::

## The files

:::solution Sparkrelay.Core/Signature.cs and PublicAddress.cs
```csharp
using System.Security.Cryptography;
using System.Text;

namespace Sparkrelay.Core;

/// <summary>Proof for the receiver that a message is from us and nobody changed it. The format is from standardwebhooks.com.</summary>
public static class Signature
{
    public static readonly TimeSpan Tolerance = TimeSpan.FromMinutes(5);
    private const string Prefix = "whsec_";

    public static string NewSecret() => Prefix + Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));

    public static byte[]? ParseSecret(string text)
    {
        if (text.StartsWith(Prefix, StringComparison.Ordinal)) text = text[Prefix.Length..];
        var bytes = new byte[text.Length];
        return Convert.TryFromBase64String(text, bytes, out int length) && length >= 24 ? bytes[..length] : null;
    }

    /// <summary>With two secrets there are two signatures, and the receiver needs to know only one of them.</summary>
    public static string Sign(IEnumerable<byte[]> secrets, string id, DateTimeOffset time, ReadOnlySpan<byte> body)
    {
        byte[] signed = SignedPart(id, time, body);
        return string.Join(' ', secrets.Select(secret => $"v1,{Convert.ToBase64String(HMACSHA256.HashData(secret, signed))}"));
    }

    /// <summary>The receiver's side.</summary>
    public static bool IsValid(byte[] secret, string id, string timestamp, string signatures, ReadOnlySpan<byte> body, DateTimeOffset now)
    {
        if (!long.TryParse(timestamp, out long seconds) || Math.Abs(now.ToUnixTimeSeconds() - seconds) > Tolerance.TotalSeconds) return false;
        byte[] expected = Encoding.ASCII.GetBytes(Sign([secret], id, DateTimeOffset.FromUnixTimeSeconds(seconds), body));
        return signatures.Split(' ').Any(signature => CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(signature), expected));
    }

    private static byte[] SignedPart(string id, DateTimeOffset time, ReadOnlySpan<byte> body) => [.. Encoding.UTF8.GetBytes($"{id}.{time.ToUnixTimeSeconds()}."), .. body];
}
```

```csharp
using System.Net;
using System.Net.Sockets;

namespace Sparkrelay.Core;

/// <summary>Knows which addresses are on the public internet. The others are your own computer, your network, or special.</summary>
public static class PublicAddress
{
    private static readonly IPNetwork[] Special4 = Parse(
        "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12",
        "192.0.0.0/24", "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
        "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/4", "240.0.0.0/4");

    // In IPv6 it's the other way round: only 2000::/3 is public, and these parts of it aren't.
    private static readonly IPNetwork Global6 = IPNetwork.Parse("2000::/3");
    private static readonly IPNetwork[] Special6 = Parse("2001::/23", "2001:db8::/32", "2002::/16", "3fff::/20");

    public static bool Is(IPAddress address)
    {
        if (address.IsIPv4MappedToIPv6) address = address.MapToIPv4();      // ::ffff:127.0.0.1 is 127.0.0.1
        return address.AddressFamily == AddressFamily.InterNetwork
            ? !Special4.Any(network => network.Contains(address))
            : Global6.Contains(address) && !Special6.Any(network => network.Contains(address));
    }

    private static IPNetwork[] Parse(params string[] networks) => [.. networks.Select(network => IPNetwork.Parse(network))];
}
```
:::

:::solution Sparkrelay.Core/Messages.cs (changed)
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

/// <summary>Where messages go.</summary>
/// <param name="Types">No types means all of them.</param>
/// <param name="Secrets">We sign with each of them.</param>
/// <param name="Limit">How many may be on their way at once.</param>
/// <param name="IsPrivate">It's in our own network, and that's fine.</param>
public sealed record Destination(string Name, Uri Url, IReadOnlyList<string> Types, IReadOnlyList<byte[]> Secrets, int Limit = 10, bool IsPrivate = false)
{
    public bool Wants(string type) => Types.Count == 0 || Types.Contains(type, StringComparer.Ordinal);
}

/// <summary>One message on its way to one destination.</summary>
public sealed record Delivery(Message Message, string Destination, int Attempts);
```
:::

:::solution Sparkrelay/Clients.cs and Senders.cs
```csharp
using System.Net;
using System.Net.Sockets;
using Sparkrelay.Core;

namespace Sparkrelay;

public delegate Task<IPAddress[]> Resolver(string host, CancellationToken stop);

/// <summary>One client for the internet and one for our own network. They never share a connection.</summary>
public sealed class Clients(HttpMessageHandler internet, HttpMessageHandler ownNetwork) : IDisposable
{
    private readonly HttpClient _internet = New(internet);
    private readonly HttpClient _ownNetwork = New(ownNetwork);

    public HttpClient For(Destination destination) => destination.IsPrivate ? _ownNetwork : _internet;

    public static HttpMessageHandler Handler(bool mayBePrivate, Resolver resolve) => new SocketsHttpHandler
    {
        AllowAutoRedirect = false,                              // a receiver doesn't decide where we go
        UseProxy = false,                                       // a proxy would connect for us, without our check
        UseCookies = false,
        PooledConnectionLifetime = TimeSpan.FromMinutes(2),     // so that we notice when a name moves
        ConnectCallback = async (context, stop) => await ConnectAsync(context.DnsEndPoint, mayBePrivate, resolve, stop),
    };

    private static async Task<Stream> ConnectAsync(DnsEndPoint target, bool mayBePrivate, Resolver resolve, CancellationToken stop)
    {
        IPAddress[] addresses = await resolve(target.Host, stop);
        if (!mayBePrivate && addresses.FirstOrDefault(address => !PublicAddress.Is(address)) is { } forbidden)
        {
            throw new IOException($"{target.Host} leads to {forbidden}, which isn't on the public internet");
        }

        // We connect to the addresses we checked. Asking for the name again could give another answer.
        var socket = new Socket(SocketType.Stream, ProtocolType.Tcp) { NoDelay = true };
        try
        {
            await socket.ConnectAsync(addresses, target.Port, stop);
            return new NetworkStream(socket, ownsSocket: true);
        }
        catch
        {
            socket.Dispose();
            throw;
        }
    }

    // Poster has its own time limit.
    private static HttpClient New(HttpMessageHandler handler) => new(handler) { Timeout = Timeout.InfiniteTimeSpan };

    public void Dispose()
    {
        _internet.Dispose();
        _ownNetwork.Dispose();
    }
}
```

```csharp
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Options;

namespace Sparkrelay;

/// <summary>Who may give us messages. We only keep hashes of the keys, so our settings are no use to a thief.</summary>
public sealed class Senders(IOptions<RelayOptions> options)
{
    private readonly (string Name, byte[] Hash)[] _senders = [.. options.Value.Senders.Select(sender => (sender.Name, Convert.FromHexString(sender.KeyHash)))];

    public static string NewKey() => "srk_" + Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));

    public static byte[] Hash(string key) => SHA256.HashData(Encoding.UTF8.GetBytes(key));

    /// <summary>The name that belongs to "Authorization: Bearer ...", or null.</summary>
    public string? Find(string? authorization)
    {
        if (authorization is null || !authorization.StartsWith("Bearer ", StringComparison.Ordinal)) return null;
        byte[] hash = Hash(authorization["Bearer ".Length..]);
        return _senders.FirstOrDefault(sender => CryptographicOperations.FixedTimeEquals(sender.Hash, hash)).Name;
    }
}
```
:::

:::solution Sparkrelay/Poster.cs (changed)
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

    /// <summary>Null if the receiver has it.</summary>
    public async Task<Refusal?> PostAsync(Destination destination, Message message, CancellationToken stop)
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
        using var either = CancellationTokenSource.CreateLinkedTokenSource(stop, tooLong.Token);
        try
        {
            using HttpResponseMessage response = await clients.For(destination).SendAsync(request, HttpCompletionOption.ResponseHeadersRead, either.Token);
            if (response.IsSuccessStatusCode) return null;
            bool isDown = (int)response.StatusCode >= 500 || response.StatusCode == HttpStatusCode.TooManyRequests;
            return new Refusal($"answered {(int)response.StatusCode}", isDown, WaitFrom(response));
        }
        catch (HttpRequestException problem)
        {
            return new Refusal(problem.Message, IsDown: true);
        }
        catch (OperationCanceledException) when (tooLong.IsCancellationRequested && !stop.IsCancellationRequested)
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
:::

:::solution Sparkrelay/Api.cs, RelayOptions.cs and Program.cs (changed)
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
        app.MapPost("/messages/{type}", AcceptAsync).AddEndpointFilter(OnlyKnownSendersAsync);
    }

    private static async ValueTask<object?> OnlyKnownSendersAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        HttpRequest request = context.HttpContext.Request;
        bool isKnown = context.HttpContext.RequestServices.GetRequiredService<Senders>().Find(request.Headers.Authorization) is not null;
        return isKnown ? await next(context) : Results.Problem("this needs a key: Authorization: Bearer ...", statusCode: 401);
    }

    // 202 means: we have it, and we'll take care of it. Not that it has arrived.
    private static async Task<IResult> AcceptAsync(string type, HttpRequest request, MessageStore store, Dispatcher dispatcher, IOptions<RelayOptions> options, TimeProvider clock, CancellationToken stop)
    {
        if (!TypeName.IsMatch(type)) return Results.Problem("a type is made of small letters, digits, dots and dashes", statusCode: 400);
        string id = request.Headers["Idempotency-Key"] is [{ Length: > 0 } key] ? key : Guid.CreateVersion7().ToString();
        if (!IdName.IsMatch(id)) return Results.Problem("an id is made of up to 100 letters, digits, dots, dashes and underscores", statusCode: 400);

        byte[]? data = await ReadAsync(request.Body, stop);
        if (data is null) return Results.Problem($"a message has at most {MaxBody} bytes", statusCode: 413);
        if (!IsJson(data)) return Results.Problem("the body isn't JSON", statusCode: 400);

        var message = new Message(id, type, clock.GetUtcNow(), data);
        List<Destination> destinations = [.. options.Value.ToDestinations().Where(destination => destination.Wants(type))];
        Accepted accepted = store.Accept(message, destinations);
        if (accepted == Accepted.DifferentBody) return Results.Problem($"{id} was used for another message", statusCode: 422);
        if (accepted == Accepted.New) dispatcher.Knock(destinations);
        return Results.Accepted(value: new { id });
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
builder.Services.AddSingleton(services => new MessageStore(services.GetRequiredService<IOptions<RelayOptions>>().Value.Database, services.GetRequiredService<TimeProvider>()));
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

:::solution Sparkrelay/appsettings.Development.json (changed)
```json
{
  "Relay": {
    "Senders": [
      { "Name": "my-computer", "KeyHash": "5678009fdc87f036a71dc8ceeec0b96c7a3d2b07124052e4e7bb42050259c7e5" }
    ],
    "Destinations": [
      { "Name": "billing", "Url": "http://127.0.0.1:5300/billing", "Types": [ "order.paid" ], "Secrets": [ "b25seSBmb3IgdGhpcyBjb21wdXRlciwgbm8gc2VjcmV0" ], "IsPrivate": true },
      { "Name": "archive", "Url": "http://127.0.0.1:5300/archive", "Secrets": [ "b25seSBmb3IgdGhpcyBjb21wdXRlciwgbm8gc2VjcmV0" ], "IsPrivate": true }
    ]
  }
}
```

The key for `tools/send.cs` is `only-for-this-computer`, and this is its hash.
:::

:::solution tools/receiver.cs and tools/send.cs (changed)
```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
#:project ../Sparkrelay.Core
using System.Collections.Concurrent;
using System.Globalization;
using Sparkrelay.Core;

// Plays the systems that get our messages. Each path can have its own bad habits:
//   dotnet run tools/receiver.cs -- billing=ok archive=slow:3000 stock=dead old=flaky:30
var habits = args.Where(arg => arg.Contains('=')).Select(arg => arg.Split('=')).ToDictionary(parts => parts[0], parts => parts[1].Split(':'));
byte[] secret = Signature.ParseSecret("b25seSBmb3IgdGhpcyBjb21wdXRlciwgbm8gc2VjcmV0")!;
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
    using var body = new MemoryStream();
    await request.Body.CopyToAsync(body);
    string id = request.Headers["webhook-id"].ToString();
    if (!Signature.IsValid(secret, id, request.Headers["webhook-timestamp"].ToString(), request.Headers["webhook-signature"].ToString(), body.ToArray(), DateTimeOffset.UtcNow)) return Results.StatusCode(401);

    ConcurrentDictionary<string, int> mine = seen.GetOrAdd(name, _ => new());
    if (habit[0] == "dead" || (habit[0] == "flaky" && Random.Shared.Next(100) < number))
    {
        refused.AddOrUpdate(name, 1, (_, times) => times + 1);
        return Results.StatusCode(503);
    }
    mine.AddOrUpdate(id, 1, (_, times) => times + 1);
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
http.DefaultRequestHeaders.Authorization = new("Bearer", "only-for-this-computer");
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

:::solution Sparkrelay.Tests/SignatureTests.cs and ClientsTests.cs
```csharp
using System.Text;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public class SignatureTests
{
    private static readonly byte[] Body = Samples.Message().ToBody();
    private static readonly byte[] Other = [.. Enumerable.Repeat((byte)1, 32)];
    private static readonly string Now = Samples.Start.ToUnixTimeSeconds().ToString(System.Globalization.CultureInfo.InvariantCulture);

    [Fact]
    public void It_is_the_same_as_in_the_specification()
    {
        byte[] secret = Signature.ParseSecret("whsec" + "_" + "MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw")!;
        string signature = Signature.Sign([secret], "msg_p5jXN8AQM9LWM0D4loKWxJek", DateTimeOffset.FromUnixTimeSeconds(1614265330), """{"test": 2432232314}"""u8);
        Assert.Equal("v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE=", signature);
    }

    [Fact]
    public void Every_change_is_noticed()
    {
        string signature = Signature.Sign([Samples.Secret], "m1", Samples.Start, Body);
        Assert.True(Signature.IsValid(Samples.Secret, "m1", Now, signature, Body, Samples.Start));

        byte[] changed = Encoding.UTF8.GetBytes(Encoding.UTF8.GetString(Body).Replace("17", "18", StringComparison.Ordinal));
        Assert.False(Signature.IsValid(Samples.Secret, "m1", Now, signature, changed, Samples.Start));
        Assert.False(Signature.IsValid(Samples.Secret, "m2", Now, signature, Body, Samples.Start));
        Assert.False(Signature.IsValid(Other, "m1", Now, signature, Body, Samples.Start));
        Assert.False(Signature.IsValid(Samples.Secret, "m1", Now, "", Body, Samples.Start));
    }

    [Fact]
    public void An_old_message_is_refused_even_with_the_right_signature()
    {
        string signature = Signature.Sign([Samples.Secret], "m1", Samples.Start, Body);
        Assert.True(Signature.IsValid(Samples.Secret, "m1", Now, signature, Body, Samples.Start.AddMinutes(5)));
        Assert.False(Signature.IsValid(Samples.Secret, "m1", Now, signature, Body, Samples.Start.AddMinutes(6)));
    }

    [Fact]
    public void While_a_secret_is_being_changed_both_work()
    {
        string signatures = Signature.Sign([Other, Samples.Secret], "m1", Samples.Start, Body);
        Assert.True(Signature.IsValid(Samples.Secret, "m1", Now, signatures, Body, Samples.Start));
        Assert.True(Signature.IsValid(Other, "m1", Now, signatures, Body, Samples.Start));
    }

    [Fact]
    public void A_new_secret_can_be_read_again() => Assert.Equal(32, Signature.ParseSecret(Signature.NewSecret())!.Length);
}
```

```csharp
using System.Net;
using System.Net.Sockets;
using System.Text;
using Sparkrelay.Core;

namespace Sparkrelay.Tests;

public sealed class ClientsTests : IDisposable
{
    private readonly TcpListener _inside = new(IPAddress.Loopback, 0);      // something on our own computer
    private int _visits;

    public ClientsTests()
    {
        _inside.Start();
        _ = Task.Run(async () =>
        {
            while (true)
            {
                using TcpClient client = await _inside.AcceptTcpClientAsync();
                Interlocked.Increment(ref _visits);
                await client.GetStream().ReadAtLeastAsync(new byte[10], 10);
                await client.GetStream().WriteAsync("HTTP/1.1 307 Go on\r\nLocation: /secret\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"u8.ToArray());
            }
        });
    }

    public void Dispose() => _inside.Dispose();

    private Uri Address(string host) => new($"http://{host}:{((IPEndPoint)_inside.LocalEndpoint).Port}/");

    [Theory]
    [InlineData("127.0.0.1")]
    [InlineData("0x7f000001")]
    [InlineData("[::ffff:127.0.0.1]")]
    [InlineData("harmless.example")]
    public async Task There_is_no_way_to_our_own_computer(string host)
    {
        using var client = new HttpClient(Clients.Handler(mayBePrivate: false, (name, _) => Task.FromResult(IPAddress.TryParse(name, out IPAddress? address) ? new[] { address } : [IPAddress.Loopback])));

        var problem = await Assert.ThrowsAsync<HttpRequestException>(() => client.PostAsync(Address(host), new StringContent("x")));

        Assert.Contains("isn't on the public internet", problem.Message);
        Assert.Equal(0, _visits);
    }

    [Fact]
    public async Task One_forbidden_address_among_good_ones_is_enough_to_refuse()
    {
        using var client = new HttpClient(Clients.Handler(mayBePrivate: false, (_, _) => Task.FromResult(new[] { IPAddress.Parse("1.1.1.1"), IPAddress.Loopback })));
        await Assert.ThrowsAsync<HttpRequestException>(() => client.PostAsync(Address("harmless.example"), new StringContent("x")));
    }

    [Fact]
    public async Task A_receiver_cannot_send_us_somewhere_else()
    {
        using var client = new HttpClient(Clients.Handler(mayBePrivate: true, (_, _) => Task.FromResult(new[] { IPAddress.Loopback })));
        using HttpResponseMessage response = await client.PostAsync(Address("own.example"), new StringContent("0123456789"));

        Assert.Equal(HttpStatusCode.TemporaryRedirect, response.StatusCode);
        Assert.Equal(1, _visits);
    }

    [Theory]
    [InlineData("1.1.1.1", true)]
    [InlineData("172.15.0.1", true)]
    [InlineData("172.16.0.1", false)]
    [InlineData("172.31.255.255", false)]
    [InlineData("172.32.0.1", true)]
    [InlineData("10.1.2.3", false)]
    [InlineData("169.254.169.254", false)]
    [InlineData("100.100.100.200", false)]
    [InlineData("0.0.0.0", false)]
    [InlineData("255.255.255.255", false)]
    [InlineData("2606:4700::1111", true)]
    [InlineData("::1", false)]
    [InlineData("::", false)]
    [InlineData("fe80::1", false)]
    [InlineData("fd00:ec2::254", false)]
    [InlineData("::ffff:10.0.0.1", false)]
    [InlineData("64:ff9b::7f00:1", false)]
    [InlineData("2002:7f00:1::", false)]
    public void Which_addresses_are_public(string address, bool expected) => Assert.Equal(expected, PublicAddress.Is(IPAddress.Parse(address)));
}
```
:::

:::solution Sparkrelay.Tests/Samples.cs, LaneTests.cs and RelayTests.cs (changed)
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

    public static Destination Destination(string name, params string[] types) => new(name, new Uri($"https://{name}.example/hook"), types, [Secret]);

    public static byte[] Secret => new byte[32];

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
        ["Relay:Destinations:0:Url"] = "https://billing.example/hook",
        ["Relay:Destinations:0:Secrets:0"] = Convert.ToBase64String(Samples.Secret),
        ["Relay:Destinations:0:Types:0"] = "order.paid",
        ["Relay:Destinations:1:Name"] = "archive",
        ["Relay:Destinations:1:Url"] = "https://archive.example/hook",
        ["Relay:Destinations:1:Secrets:0"] = Convert.ToBase64String(Samples.Secret),
        ["Relay:Senders:0:Name"] = "shop",
        ["Relay:Senders:0:KeyHash"] = Convert.ToHexString(Senders.Hash("the-key")),
    };

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("Relay:Database", _folder["relay.db"]);
        foreach ((string key, string value) in Settings) builder.UseSetting(key, value);
        builder.ConfigureTestServices(services =>
        {
            services.AddSingleton<TimeProvider>(Clock);
            services.AddSingleton(new Clients(Receivers, Receivers));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        if (disposing) _folder.Dispose();
    }
}
```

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
    private readonly Destination _billing = Samples.Destination("billing");
    private readonly Lane _lane;

    public LaneTests()
    {
        _store = new MessageStore(_folder["relay.db"], _clock);
        _lane = new Lane(_billing, _store, new Poster(new Clients(_receivers, _receivers), _clock), _clock, NullLogger.Instance);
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
        _app.Receivers.Answer = async (request, stop) =>
        {
            if (request.RequestUri!.Host == "billing.example") await Task.Delay(Timeout.Infinite, stop);
            return new HttpResponseMessage(HttpStatusCode.OK);
        };

        for (int i = 0; i < 100; i++) await PostAsync();

        await Samples.Eventually(() => _app.Receivers.CountFor("archive") == 100);
        Assert.Equal(10, _app.Receivers.CountFor("billing"));      // its limit, and not one more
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
> - How did a server on the internet reach a page that only listens on 127.0.0.1?
> - Why isn't it enough to check the address when the settings are read?
> - Why is the time part of the signature?
> - Why may the relay store its keys as a simple SHA-256, and a website its passwords not?
> - How do you change a secret without losing a message?

## Checkpoint

The relay knows whom to trust. Next we'll be unfriendly to it ourselves: [F2.4: Stop it, crash it, flood it](/tracks/csharp-full-scale/f2-4-stop-crash-flood).
