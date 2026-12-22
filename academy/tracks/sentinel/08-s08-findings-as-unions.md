---
title: "S8: Findings as unions"
group: "Arc 2: Rules and findings"
summary: Model each kind of finding as a union case and handle them exhaustively.
---
## Why

This is what Sentinel tells Harbor's team at the moment:

```text
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
```

The person on duty reads it and asks: "And what do I do?" You'd like to print the answer under every alert. For a takeover it's "lock jsmith". For credential stuffing it's "block 192.0.2.200".

But an `Alert` holds only text. The user name and the address were known inside the rule, and then they were baked into a sentence. To get `jsmith` back you'd have to parse your own message.

So a rule should return **facts**, not a sentence. The facts differ for each kind of finding: a takeover has a user and a country, and stuffing has an address and a number of accounts. That's a job for a **union**, new in C# 15: a type whose value is exactly one of a fixed list of types. The compiler knows the list, so it can check that every kind has a title, a severity and a next step.

## Pseudocode

- One small record for each kind of finding, with only the facts that kind has.
- `Finding` = one of those records. `Title`, `Detail`, `Severity` and `NextStep` are each a `switch` over the kinds.
- Rules return a `Finding?`. They no longer decide how serious it is or how to say it.
- `Alert` = a `Finding` and the time.
- Then add a new kind, **impossible travel**, and let the compiler list what's missing.

## Code

This lesson starts from the end of S7, including its challenge.

> [!NOTE]
> **Work on a copy.** S9 carries on from S7 with the text-based alerts, so copy your project folder and build this in the copy. (On a Mac or Linux: `cp -r Sentinel Sentinel-S8`.)

### Step 1: C# 15

Unions need .NET 11, so `dotnet --version` should start with 11. In the copy's `Sentinel.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <WarningsAsErrors>CS8509</WarningsAsErrors>
  </PropertyGroup>

</Project>
```

A `switch` that misses a kind normally gives warning CS8509. `WarningsAsErrors` turns that one warning into an error. In a security tool, a kind of attack that nobody handles shouldn't be a line that scrolls past in the build output.

### Step 2: `Finding.cs`

```csharp
using System.Net;

namespace Sentinel;

// What each rule can find, with the facts that belong to that kind and no others.
public sealed record BruteForce(string User, int Failures, TimeSpan Took, IPAddress SourceIp);
public sealed record AccountTakeover(string User, int Failures, IPAddress SourceIp, string? Country);
public sealed record CredentialStuffing(IPAddress SourceIp, int Accounts, TimeSpan Took);
public sealed record ScriptedClient(IPAddress SourceIp, string User, string Agent);

// meaning: union = a Finding is exactly one of these. The compiler knows the whole list.
public union Finding(BruteForce, AccountTakeover, CredentialStuffing, ScriptedClient)
{
    public string Title => this switch
    {
        BruteForce => "Brute force",
        AccountTakeover => "Possible account takeover",
        CredentialStuffing => "Credential stuffing",
        ScriptedClient => "Scripted client"
    };

    // meaning: AccountTakeover { Country: { } country } = a takeover whose Country isn't null; call it `country`.
    public string Detail => this switch
    {
        BruteForce f => $"{f.User}, {f.Failures} failures in {f.Took.TotalSeconds:0}s from {f.SourceIp}",
        AccountTakeover { Country: { } country } f => $"{f.User}, {f.Failures} failures then success from {f.SourceIp} ({country})",
        AccountTakeover f => $"{f.User}, {f.Failures} failures then success from {f.SourceIp}",
        CredentialStuffing f => $"{f.SourceIp} tried {f.Accounts} accounts in {f.Took.TotalSeconds:0}s",
        ScriptedClient f => $"{f.SourceIp} logs in as {f.User} with {f.Agent}"
    };

    // The severity policy, all in one place. The first arm that fits wins, so special cases go first.
    public Severity Severity => this switch
    {
        AccountTakeover => Severity.High,
        BruteForce { Failures: >= 5, Took.TotalSeconds: < 10 } => Severity.High,   // faster than anyone types
        BruteForce => Severity.Medium,
        CredentialStuffing => Severity.Medium,
        ScriptedClient => Severity.Low
    };

    // What the person on duty should do first.
    public string NextStep => this switch
    {
        AccountTakeover f => $"Lock {f.User}, end their sessions and phone the member.",
        BruteForce f => $"Check whether {f.User} got in, then block {f.SourceIp}.",
        CredentialStuffing f => $"Block {f.SourceIp} and look for any success from it.",
        ScriptedClient f => $"Ask who runs {f.Agent} at {f.SourceIp}."
    };
}
```

- **Four records, four sets of facts.** `CredentialStuffing` has no `User`, because it has no single user. With one big `Finding` class, every property would be nullable, and you'd have to remember which ones are filled in for which kind.
- **No `_ =>` line.** The list of kinds is complete, so the `switch` is too.
- **Property patterns** look inside. `BruteForce { Failures: >= 5, Took.TotalSeconds: < 10 }` fits when both are true. The first line that fits wins, so the special case comes before the general one.
- **The severity policy is in one place.** Before, each rule had its own `Severity`, and it was the same every time. Now a very fast brute force is HIGH, and an auditor who asks "what counts as high?" gets one screen to read.

> [!TIP]
> Why `Failures: >= 5` as well as the time? Because Sentinel's threshold is a setting. With a threshold of 1, a single typo is "1 failure in 0 seconds", which looks very fast. The first version of this lesson's code called that HIGH. Test your rules with odd settings too.

### Step 3: rules return findings

`DetectionRule.cs` gets smaller. `Severity` and `Raise` are gone:

```csharp
namespace Sentinel;

// A rule looks at events one at a time and says what it found. How serious that is,
// and how to word it, is the finding's job now.
public abstract class DetectionRule
{
    public abstract string Name { get; }

    public virtual string Describe() => Name;

    // Look at one event; return a finding, or null when there's nothing to report.
    // meaning: Finding? = a union is a struct, so this is "a Finding, or nothing".
    public abstract Finding? Evaluate(AuthEvent e);
}
```

In all four rules, delete the `Severity` property and change the return type of `Evaluate` to `Finding?`. Then return facts where they used to call `Raise`:

```csharp
// BruteForceRule
return new BruteForce(e.User, streak.Count, took, e.SourceIp);

// SuccessAfterFailuresRule (its Where method can go: the wording lives in Finding now)
return new AccountTakeover(e.User, before.Count, e.SourceIp, e.Country);

// CredentialStuffingRule
return new CredentialStuffing(e.SourceIp, attempts.Users.Count, took);

// ScriptedClientRule
return new ScriptedClient(e.SourceIp, e.User, agent);
```

You never write `new Finding(...)`. A `BruteForce` turns into a `Finding` where a `Finding` is needed.

### Step 4: `Alert.cs`, the engine and the console

```csharp
namespace Sentinel;

public enum Severity { Low, Medium, High }

// A finding, and when it was seen. Everything else comes from the finding.
public record Alert(Finding Finding, DateTimeOffset At)
{
    public Severity Severity => Finding.Severity;
    public string Title => Finding.Title;
    public string Detail => Finding.Detail;

    // [HIGH]   Possible account takeover: jsmith, ...
    public override string ToString() =>
        $"{$"[{Severity.ToString().ToUpperInvariant()}]",-9}{Title}: {Detail}";
}
```

`Alert` still has a `Severity`, a `Title` and a `Detail`, so `FileAlertSink` and `SeverityFilterSink` work without a change.

In `RuleEngine.Run`:

```csharp
if (rule.Evaluate(e) is { } finding)
    alerts.Add(new Alert(finding, e.Timestamp));
```

`is { } finding` means "if there is one, call it `finding`".

And the reason for all this, in `ConsoleAlertSink.cs`:

```csharp
namespace Sentinel;

public sealed class ConsoleAlertSink : IAlertSink
{
    public void Write(Alert alert)
    {
        Console.WriteLine(alert);
        Console.WriteLine($"         Next: {alert.Finding.NextStep}");
    }
}
```

## Run it

```console
$ dotnet run -- data/portal.log
```

The alerts:

```text
[LOW]    Scripted client: 203.0.113.99 logs in as hbrooks with python-requests/2.32
         Next: Ask who runs python-requests/2.32 at 203.0.113.99.
[HIGH]   Brute force: hbrooks, 5 failures in 8s from 203.0.113.99
         Next: Check whether hbrooks got in, then block 203.0.113.99.
[HIGH]   Possible account takeover: hbrooks, 5 failures then success from 203.0.113.99 (NL)
         Next: Lock hbrooks, end their sessions and phone the member.
```

Five failures in 8 seconds is a script, and the policy now says so. In `data/auth.log` the same rule finds 5 failures in 14 seconds, and that one stays MEDIUM.

## A new kind of finding: impossible travel

A member logs in from the US, and 20 minutes later from the Netherlands. Every password was right and nothing failed, so none of your rules notice. But nobody flies that fast. Someone else has the password.

Make a log to test with, `data/travel.log`:

```text
2026-11-14T09:00:00Z OK user=rosei ip=198.51.100.31 method=mfa
2026-11-14T09:05:00Z OK user=dpatel ip=198.51.100.40 method=mfa
2026-11-14T09:20:00Z OK user=rosei ip=203.0.113.61 method=password
2026-11-14T09:30:00Z OK user=svc-backup ip=10.20.0.8 method=key
2026-11-14T10:45:00Z OK user=dpatel ip=192.0.2.77 method=mfa
2026-11-14T10:50:00Z OK user=svc-backup ip=198.51.100.9 method=key
2026-11-14T21:00:00Z OK user=dpatel ip=198.51.100.40 method=mfa
```

Add the record and put it in the union, and change nothing else in `Finding.cs` yet:

```csharp
public sealed record ImpossibleTravel(string User, string From, string To, TimeSpan Gap);

public union Finding(BruteForce, AccountTakeover, CredentialStuffing, ScriptedClient, ImpossibleTravel)
```

Build, and the compiler hands you a to-do list:

```text
Finding.cs(15,33): error CS8509: The switch expression does not handle all possible values of its input type (it is not exhaustive). For example, the pattern 'Sentinel.ImpossibleTravel' is not covered.
Finding.cs(24,34): error CS8509: ...
Finding.cs(34,38): error CS8509: ...
Finding.cs(44,36): error CS8509: ...
```

Title, detail, severity, next step. One line in each (two for severity):

```csharp
// Title
ImpossibleTravel => "Impossible travel"

// Detail
ImpossibleTravel f => $"{f.User} logged in from {f.From}, then from {f.To} {f.Gap.TotalMinutes:0} minutes later"

// Severity
ImpossibleTravel { Gap.TotalHours: < 1 } => Severity.High,
ImpossibleTravel => Severity.Medium

// NextStep
ImpossibleTravel f => $"Ask {f.User} whether they use a VPN. If not, lock the account."
```

Now the rule, `ImpossibleTravelRule.cs`:

```csharp
namespace Sentinel;

// Two successful logins by one user, from two countries, closer together than any flight.
public sealed class ImpossibleTravelRule : DetectionRule
{
    public static readonly TimeSpan ShortestTrip = TimeSpan.FromHours(3);

    // The last successful login of each user whose country we know.
    private readonly Dictionary<string, AuthEvent> _lastLogin = new(StringComparer.OrdinalIgnoreCase);

    public override string Name => "Impossible travel";

    public override string Describe() => $"{Name}: two countries within {ShortestTrip.TotalHours:0} hours";

    public override Finding? Evaluate(AuthEvent e)
    {
        // meaning: { Country: { } country } = only when the country is known. Unknown isn't "somewhere else".
        if (e is not { IsFailure: false, Country: { } country }) return null;

        AuthEvent? before = _lastLogin.GetValueOrDefault(e.User);
        _lastLogin[e.User] = e;

        if (before?.Country is not { } from || from == country) return null;
        TimeSpan gap = e.Timestamp - before.Timestamp;
        if (gap >= ShortestTrip) return null;
        return new ImpossibleTravel(e.User, from, country, gap);
    }
}
```

Add `new ImpossibleTravelRule(),` to the list in `Program.cs`, and run it on the new log:

```text
[HIGH]   Impossible travel: rosei logged in from US, then from NL 20 minutes later
         Next: Ask rosei whether they use a VPN. If not, lock the account.
[MEDIUM] Impossible travel: dpatel logged in from US, then from BR 100 minutes later
         Next: Ask dpatel whether they use a VPN. If not, lock the account.
```

`svc-backup` isn't reported. Its first login came from `10.20.0.8`, a private address with no country, and "unknown" isn't a different country. `dpatel` going back to the US ten hours later isn't reported either.

> [!WARNING]
> This rule is often wrong. A VPN, a phone network that sends traffic through another country, or an old geolocation database all look like travel. That's why the next step is a question and not "lock the account".

> [!PITFALL]
> The last two lines of that rule look like they could be one:
>
> ```csharp
> return gap < ShortestTrip ? new ImpossibleTravel(e.User, from, country, gap) : null;
> ```
>
> It builds, with a warning (CS8604), and then Sentinel crashes with a `SwitchExpressionException`. C# works out the type of `a ? b : null` first, and gets "an `ImpossibleTravel` or null". Then it wraps the result in a `Finding`, null or not. So "nothing to report" becomes a **finding with nothing in it**. Use two `return`s, and read your warnings.

> [!PITFALL]
> Don't add `_ => Severity.Low` "to be safe". It would have made the severity `switch` complete, and the compiler would have said nothing about impossible travel. Your new HIGH finding would have been LOW.

> [!INTERVIEW]
> "When would you use a union instead of a base class?" When the set of cases is fixed, each case has different data, and you keep adding things to **do** with them (a title, a severity, a next step, later an export). When the operations are fixed and people keep adding **cases**, use a base class or an interface. Sentinel has both: rules are a base class (S6), because new rules arrive all the time, and findings are a union.

> [!CHALLENGE]
> Web servers get probed all day by scripts that look for files left behind by mistake: `/.env`, `/.git/config`, `/wp-login.php`, `/backup.zip`.
>
> 1. Add a `WebProbe` finding with the address, the list of paths it asked for, and whether any of them was answered with status 200. An answered probe is HIGH, three or more paths is MEDIUM, and anything else is LOW.
> 2. Write its detail with **list patterns**: "asked for /.env" for one path, "asked for /.env and 3 more" for four.
> 3. Write a small scanner for lines like `2026-11-14T08:00:03Z 203.0.113.90 GET /.env 404`, and use a list pattern to take each line apart.

> [!CHECK]
> - What was lost when a rule returned only text?
> - Why is `CredentialStuffing` a separate record, and not a `Finding` with an empty `User`?
> - What does the compiler do when you add a case to the union, and what stops it from doing that?
> - Why does `ImpossibleTravelRule` ignore logins with no country?

## Solution: web probes

Try the challenge before reading this.

**1 and 2.** The record, and its lines in the four switches (add `WebProbe` to the union as well):

```csharp
public sealed record WebProbe(IPAddress SourceIp, IReadOnlyList<string> Paths, bool GotAnswer);

// Title
WebProbe => "Web probe"

// Detail
WebProbe { Paths: [var only] } f => $"{f.SourceIp} asked for {only}",
WebProbe { Paths: [var first, ..] } f => $"{f.SourceIp} asked for {first} and {f.Paths.Count - 1} more",
WebProbe f => $"{f.SourceIp} asked for nothing"

// Severity
WebProbe { GotAnswer: true } => Severity.High,
WebProbe { Paths.Count: >= 3 } => Severity.Medium,
WebProbe => Severity.Low

// NextStep
WebProbe { GotAnswer: true } f => $"Take the file down now, and change every secret in it. Then block {f.SourceIp}.",
WebProbe f => $"Block {f.SourceIp} if it keeps going."
```

The scanner never makes a probe with no paths, but the compiler can't know that. It asks for the third detail line.

**3.** `WebProbeScanner.cs`:

```csharp
using System.Globalization;
using System.Net;

namespace Sentinel;

// Finds addresses that ask a web server for files no visitor would ask for.
public static class WebProbeScanner
{
    private static readonly HashSet<string> Bait = ["/.env", "/.git/config", "/wp-login.php", "/backup.zip"];

    public static List<Alert> Scan(IEnumerable<string> lines)
    {
        Dictionary<IPAddress, List<string>> paths = [];
        Dictionary<IPAddress, DateTimeOffset> firstSeen = [];
        HashSet<IPAddress> served = [];

        foreach (string line in lines)
        {
            // meaning: a list pattern takes the line apart: exactly five words, the third being GET.
            if (line.Split(' ') is not [var time, var address, "GET", var path, var status]) continue;
            if (!Bait.Contains(path) || !IPAddress.TryParse(address, out IPAddress? ip)) continue;
            if (!DateTimeOffset.TryParse(time, CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out DateTimeOffset at)) continue;

            if (!paths.TryGetValue(ip, out List<string>? asked))
            {
                paths[ip] = asked = [];
                firstSeen[ip] = at;
            }
            asked.Add(path);
            if (status == "200") served.Add(ip);
        }
        return [.. paths.Select(pair => new Alert(new WebProbe(pair.Key, pair.Value, served.Contains(pair.Key)), firstSeen[pair.Key]))];
    }
}
```

This isn't a `DetectionRule`, because rules read logins and these are web requests. It makes the same `Alert`s, though, so every sink can use them. In `Program.cs`, before the parsers:

```csharp
if (Path.GetFileName(path).StartsWith("web", StringComparison.OrdinalIgnoreCase))
{
    var console = new ConsoleAlertSink();
    foreach (Alert alert in WebProbeScanner.Scan(File.ReadLines(path)))
        console.Write(alert);
    return 0;
}
```

A test log, `data/web.log`:

```text
2026-11-14T08:00:01Z 203.0.113.90 GET / 200
2026-11-14T08:00:03Z 203.0.113.90 GET /.env 404
2026-11-14T08:00:03Z 203.0.113.90 GET /.git/config 404
2026-11-14T08:00:04Z 203.0.113.90 GET /wp-login.php 404
2026-11-14T08:00:05Z 203.0.113.90 GET /backup.zip 404
2026-11-14T08:01:10Z 198.51.100.7 GET /accounts 200
2026-11-14T08:01:12Z 198.51.100.7 GET /favicon.ico 404
2026-11-14T08:02:00Z 192.0.2.44 GET /.env 200
2026-11-14T08:03:00Z 198.51.100.23 GET /wp-login.php 404
```

```text
[MEDIUM] Web probe: 203.0.113.90 asked for /.env and 3 more
         Next: Block 203.0.113.90 if it keeps going.
[HIGH]   Web probe: 192.0.2.44 asked for /.env
         Next: Take the file down now, and change every secret in it. Then block 192.0.2.44.
[LOW]    Web probe: 198.51.100.23 asked for /wp-login.php
         Next: Block 198.51.100.23 if it keeps going.
```

One request from `192.0.2.44` matters more than four from `203.0.113.90`, because it got the file. A `.env` file usually holds passwords.

## Checkpoint

S8 done: a `Finding` union with facts for each kind, one severity policy, a next step under every alert, an impossible travel rule, and a build that fails when a kind is forgotten. Next, in your **original** project: **S9, Sliding windows with generics**, where a patient attacker gets past the ten-minute window.
