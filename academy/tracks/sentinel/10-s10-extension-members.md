---
title: "S10: Extension members for security helpers"
group: "Arc 2: Rules and findings"
summary: IPAddress.IsPrivate, IPAddress.TryParseNormalized, and redacting user names that aren't.
---
## Why

Two small problems turned up this week, and both are about code living in the wrong place.

**The third parser forgot.** S4 taught the portal parser that `::ffff:198.51.100.23` is the same machine as `198.51.100.23`, and S7 copied those two lines into the sshd parser. The VPN parser from S7's challenge never got them. Here's a VPN export that mixes both spellings:

```text
time,user,ip,result,mfa
2026-11-16T21:00:01Z,farah,198.51.100.23,failure,
2026-11-16T21:00:04Z,farah,::ffff:198.51.100.23,failure,
2026-11-16T21:00:07Z,farah,198.51.100.23,failure,
2026-11-16T21:00:10Z,farah,::ffff:198.51.100.23,failure,
2026-11-16T21:00:13Z,farah,198.51.100.23,failure,
2026-11-16T21:00:30Z,farah,::ffff:198.51.100.23,success,push
```

```text
$ dotnet run -- data/vpn-mixed.csv
...
[MEDIUM] Brute force: farah, 5 failures in 12s from 198.51.100.23
[HIGH]   Possible account takeover: farah, 5 failures then success from ::ffff:198.51.100.23 (US)
...
Failures by user and IP:
  farah@198.51.100.23          3
  farah@::ffff:198.51.100.23   2
```

One attacker, reported as two. Copy-pasted rules drift; the fix is one shared place that every parser calls.

**A password in the report.** People sometimes type their password into the user box. The portal logs whatever was typed:

```text
2026-11-16T09:15:02Z FAIL user=Tide$Pool88 ip=203.0.113.61 method=password
2026-11-16T09:15:20Z OK user=pmorris ip=203.0.113.61 method=password
2026-11-16T09:40:11Z FAIL user=ops.admin ip=10.20.0.9 method=password
2026-11-16T09:40:15Z OK user=ops.admin ip=10.20.0.9 method=password
```

Sentinel's "Failures by user and IP" report would print `tide$pool88` for anyone to read, and that report is exactly what gets pasted into tickets and emails. Anything in the user field that doesn't look like a user name should be hidden.

Both fixes are helpers on types Sentinel doesn't own: `IPAddress` (from .NET) and `string`. C# lets you add members to those types with **extension members**, so the helpers read as if they were always there: `IPAddress.TryParseNormalized(text, out ip)`, `ip.IsPrivate`, `user.Redacted`.

## Pseudocode

- `IpAddressExtensions`: an extension block for `IPAddress` instances with `Normalized` and `IsPrivate`, and a static extension block that adds `IPAddress.TryParseNormalized`.
- All three parsers call `IPAddress.TryParseNormalized`. The duplicated mapping lines go.
- `UserNameExtensions`: `LooksLikeUserName` and `Redacted` on `string`.
- Rules and `LoginKey` print `User.Redacted`. `Program` reports private versus internet addresses.

## Code

This lesson starts from the end of S9.

### Step 1: `IpAddressExtensions.cs`

```csharp
using System.Diagnostics.CodeAnalysis;
using System.Net;

namespace Sentinel;

// meaning: static class = holds only static members; you never create one. Extension members must live in one.
public static class IpAddressExtensions
{
    // Addresses that never appear on the public internet: private networks (RFC 1918 and IPv6 unique local),
    // loopback and link-local.
    private static readonly IPNetwork[] PrivateRanges =
    [
        IPNetwork.Parse("10.0.0.0/8"),
        IPNetwork.Parse("172.16.0.0/12"),
        IPNetwork.Parse("192.168.0.0/16"),
        IPNetwork.Parse("127.0.0.0/8"),
        IPNetwork.Parse("169.254.0.0/16"),
        IPNetwork.Parse("fc00::/7"),
        IPNetwork.Parse("::1/128"),
        IPNetwork.Parse("fe80::/10"),
    ];

    // meaning: extension block. Everything inside is added to IPAddress as if IPAddress had it,
    // and `ip` is the address it's used on: someIp.IsPrivate, someIp.Normalized.
    extension(IPAddress ip)
    {
        public bool IsPrivate => PrivateRanges.Any(range => range.Contains(ip.Normalized));

        // ::ffff:203.0.113.45 is the same machine as 203.0.113.45, written the IPv6 way.
        public IPAddress Normalized => ip.IsIPv4MappedToIPv6 ? ip.MapToIPv4() : ip;
    }

    // meaning: an extension block with no name for the receiver adds STATIC members:
    // IPAddress.TryParseNormalized(...), next to the real IPAddress.TryParse.
    extension(IPAddress)
    {
        public static bool TryParseNormalized(string? text, [NotNullWhen(true)] out IPAddress? ip)
        {
            if (!IPAddress.TryParse(text, out ip)) return false;
            ip = ip.Normalized;
            return true;
        }
    }
}
```

### Step 2: use it in every parser

In `AuthEvent.TryParse`, the `ip` case becomes one line (the comment about `::ffff:` moves into the extension):

```csharp
                case "ip":
                    if (!IPAddress.TryParseNormalized(kv[1], out ip)) return false;   // a bad IP means a bad line
                    break;
```

In `SshdLogParser.TryParse`, replace the `IPAddress.TryParse` line and the `IsIPv4MappedToIPv6` line after it with:

```csharp
        if (!IPAddress.TryParseNormalized(m.Groups["ip"].Value, out IPAddress? ip)) return false;
```

And in `VpnCsvParser.TryParse`, change `IPAddress.TryParse(f[2], ...)` to `IPAddress.TryParseNormalized(f[2], ...)`.

### Step 3: `UserNameExtensions.cs`

```csharp
namespace Sentinel;

public static class UserNameExtensions
{
    extension(string name)
    {
        // Harbor user names: 2 to 32 letters, digits, dots, dashes and underscores.
        public bool LooksLikeUserName =>
            name.Length is >= 2 and <= 32 &&
            name.All(c => char.IsAsciiLetterOrDigit(c) || c is '.' or '-' or '_');

        // What's safe to print. Something in the user box that isn't a user name is often a password
        // typed in the wrong box, so it's hidden, and only its length is shown.
        public string Redacted => name.LooksLikeUserName ? name : $"[hidden, length {name.Length}]";
    }
}
```

### Step 4: print redacted names

Everywhere a user name is printed, print `.Redacted` instead:

- `BruteForceRule`: `string detail = $"{e.User.Redacted}, {recent.Count} failures in ...`
- `SuccessAfterFailuresRule`: `Raise(e, $"{e.User.Redacted}, {failures} failures then success ...`
- `ScriptedClientRule`: `$"{e.SourceIp} logs in as {e.User.Redacted} with {agent}"`
- `LoginKey`: `public override string ToString() => $"{User.Redacted}@{Ip}";`

The rules still **key** on the real `e.User`. Redaction is for display only: a brute-force run against a mistyped password is still a run.

### Step 5: `Program.cs`

Before the "Logins by method" report, add:

```csharp
int fromPrivate = events.Count(e => e.SourceIp.IsPrivate);
Console.WriteLine($"\nFrom private addresses: {fromPrivate}, from the internet: {events.Count - fromPrivate}");
```

Save the two samples as `data/vpn-mixed.csv` and `data/typo.log`.

### Step 6: Run it

```text
$ dotnet run -- data/vpn-mixed.csv
...
[MEDIUM] Brute force: farah, 5 failures in 12s from 198.51.100.23
[HIGH]   Possible account takeover: farah, 5 failures then success from 198.51.100.23 (US)

Failures by user and IP:
  farah@198.51.100.23          5

From private addresses: 0, from the internet: 6
```

```text
$ dotnet run -- data/typo.log
...
Failures by user and IP:
  [hidden, length 11]@203.0.113.61 1
  ops.admin@10.20.0.9          1

From private addresses: 2, from the internet: 2

From private addresses: 2, from the internet: 2
```

One attacker is one row again, and the mistyped password is gone from the report. `ops.admin` logging in from `10.20.0.9` is counted as internal. Every earlier log gives the same alerts as before.

## How it works

### Extension blocks

```csharp
extension(IPAddress ip)
{
    public bool IsPrivate => ...;
}
```

reads as: "for any `IPAddress`, called `ip` in here, add a property `IsPrivate`". Callers write `someIp.IsPrivate`, exactly like a real property. Nothing about `IPAddress` changes: the compiler turns `someIp.IsPrivate` into a call to a static method in `IpAddressExtensions`, passing `someIp` in. That's why the block must live in a `static class`, and why it can only use the public members of `IPAddress`; it gets no special access.

A block can hold properties, methods and (with no receiver name, as in `extension(IPAddress)`) **static** members. `IPAddress.TryParseNormalized` sits next to the real `IPAddress.TryParse`, which is exactly where someone looking for it would look.

> [!NOTE]
> Extension blocks are new in C# 14 (.NET 10). Older code writes extension *methods* instead: `public static bool IsPrivate(this IPAddress ip) => ...;`, called as `ip.IsPrivate()`. You'll see that form everywhere (all of LINQ is built from it). It still works, and it can only add methods. The block form adds properties and static members too.

### Normalizing in one place

`TryParseNormalized` is the only way Sentinel turns text into an `IPAddress` now. A fourth parser gets the `::ffff:` handling by calling the obvious method, instead of by someone remembering S4. Moving a rule from "everyone must remember" to "the easy path does it" is most of what makes code robust.

### Redaction

`Redacted` shows a name when it looks like a Harbor user name and hides it otherwise, keeping only its length, which is still useful ("someone typed an 11-character thing"). Two details matter:

- It's applied when **printing**, not when parsing. The event keeps what the log said, so rules work on real data and an investigator with the raw log can still see it.
- It's an **allow** list (letters, digits, `.`, `-`, `_`), not a block list of "password-looking" characters. Anything unexpected is hidden by default.

### When an extension hides a missing abstraction

Extension members on `string` are visible on **every** string in the program:

```text
jsmith         True  jsmith
ops.admin      True  ops.admin
Tide$Pool88    False [hidden, length 11]
x              False [hidden, length 1]
hello world    False [hidden, length 11]
/etc/passwd    False [hidden, length 11]
```

`"/etc/passwd".Redacted` makes no sense, yet it compiles. That's a hint: the extension is standing in for a type Sentinel doesn't have yet, a `UserName` that knows its own rules. The same is true of IP checks spread across the code. A good test: if an extension only makes sense for *some* values of the type, it probably belongs on a new type instead. `IsPrivate` passes (it's a real question about any address); `Redacted` on `string` doesn't, and the challenge asks you to fix it.

> [!PITFALL]
> **Redacting the report isn't redacting the log.** The password is still in `typo.log`, in Sentinel's memory while it runs, and in whatever ships logs around. The real fix is upstream: the portal shouldn't log failed user names verbatim (log a hash, or only names that exist). Redaction in your tool limits the damage; it doesn't undo it.

> [!PITFALL]
> **"Private" isn't "trusted".** `IsPrivate` says an address can't come straight from the internet. It says nothing about who's behind it: an attacker on a compromised laptop *is* on a private address, and that's exactly what S3's rules must still catch. Use it for reports and context, never to skip a rule.

> [!INTERVIEW]
> "What are extension methods for, and what are the risks?" They add behaviour to types you don't own (framework or third-party types) and keep call sites readable; LINQ is the classic example. Risks: they're visible on every instance of the type, so a helper that only makes sense for some values (validation on `string`) usually signals a missing type; they can't access private state; and they can be confused with real members, so a name clash with a later version of the type is silently resolved in favour of the real member.

> [!CHALLENGE]
> 1. Reports that leave the security team shouldn't point at one machine. Add an extension property `Masked` to `IPAddress` that returns the network rather than the machine, as an `IPNetwork`: a /24 for IPv4 (`203.0.113.0/24`) and a /64 for IPv6. Add a "Failures by network (for sharing)" report.
> 2. Alerts say `in 240s`, which is hard to read at a glance. Add an extension property `Short` to `TimeSpan` that gives `8s`, `4m 0s` or `1h 5m`, and use it in the brute-force and credential-stuffing alerts.
> 3. Think about it: replace the `string` extensions with a `readonly record struct UserName`. What would it hold, where would `Redacted` go, and what would stop compiling?

> [!CHECK]
> - What does `extension(IPAddress ip)` add, and what does `extension(IPAddress)` add?
> - Why does every parser call `IPAddress.TryParseNormalized` instead of mapping the address itself?
> - Why does Sentinel redact when printing rather than when parsing?
> - How can you tell when an extension member should really be a new type?

## Solution: masked networks, short times and a UserName type

Try the challenge before reading this.

**1.** Inside the `extension(IPAddress ip)` block:

```csharp
        // The network, not the machine: 203.0.113.45 -> 203.0.113.0/24, 2001:db8:1:2:3:4:5:6 -> 2001:db8:1:2::/64.
        // Enough to see "the same network keeps attacking", not enough to point at one household.
        public IPNetwork Masked =>
            // IPNetwork clears the host bits itself: 203.0.113.45 with a /24 prefix becomes 203.0.113.0/24.
            new(ip.Normalized, ip.Normalized.AddressFamily == AddressFamily.InterNetwork ? 24 : 64);
```

Add `using System.Net.Sockets;` at the top for `AddressFamily`. In `Program.cs`, before the "Logins by method" report:

```csharp
Console.WriteLine("\nFailures by network (for sharing):");
foreach (var group in events.Where(e => e.IsFailure).GroupBy(e => e.SourceIp.Masked).OrderByDescending(g => g.Count()))
    Console.WriteLine($"  {group.Key,-28} {group.Count()}");
```

```text
$ dotnet run
...
Failures by network (for sharing):
  203.0.113.0/24               5
  192.0.2.0/24                 5
  198.51.100.0/24              1
```

`GroupBy` works because `IPNetwork` compares by value. S12 covers `GroupBy` properly.

**2.** `TimeSpanExtensions.cs`:

```csharp
namespace Sentinel;

public static class TimeSpanExtensions
{
    extension(TimeSpan span)
    {
        // 8s, 4m 0s, 1h 5m: short enough for an alert line.
        public string Short => span switch
        {
            { TotalHours: >= 1 } => $"{(int)span.TotalHours}h {span.Minutes}m",
            { TotalMinutes: >= 1 } => $"{span.Minutes}m {span.Seconds}s",
            _ => $"{span.TotalSeconds:0}s",
        };
    }
}
```

In both rules, `{took.TotalSeconds:0}s` becomes `{took.Short}`:

```text
$ dotnet run -- data/paced.log
...
[MEDIUM] Brute force: lwong, 5 failures in 4m 0s from 203.0.113.150
```

The `switch` uses property patterns (`{ TotalHours: >= 1 }`), checked top to bottom, so the order of the arms matters.

**3.** A `UserName` would hold the text exactly as logged, plus (if you like) the lower-case form used as a key. `LooksLikeUserName` becomes `IsValid` and `Redacted` becomes its `ToString()`, so printing a user name is safe **by default** instead of by remembering `.Redacted`. Then `AuthEvent.User`, `LoginKey.User` and the rules' dictionaries change type, and everywhere that mixes a user name with other strings stops compiling until it says what it means. That's a bigger change than this lesson wants, and it's what a missing abstraction costs: the longer the extension stays, the more code leans on "it's just a string".

## Checkpoint

S10 done: extension blocks for `IPAddress` (instance and static), one normalizing parse used by every parser, a private-address count, user names redacted in everything Sentinel prints, and a feel for when an extension is hiding a type. Next: **S11, Collections for detection state**.
