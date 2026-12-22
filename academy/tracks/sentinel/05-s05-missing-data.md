---
title: "S5: Missing data"
group: "Arc 1: Events and parsing"
summary: Nullable types for optional fields: user agent, country, MFA method.
---
## Why

Harbor's web team has upgraded the portal's logging. Some lines now carry a **user agent** (`ua=`, the program that made the request) and a **country** (`country=`, from the portal's own lookup). Some don't: older servers, internal tools and the mobile app's first release leave fields out. Save this as `data/portal.log`:

```text
2026-11-16T09:00:00Z OK user=mgarcia ip=198.51.100.7 method=mfa ua=HarborApp/4.2 country=us
2026-11-16T09:01:10Z FAIL user=kpatel ip=192.0.2.15 method=password ua=Mozilla/5.0
2026-11-16T09:01:25Z OK user=kpatel ip=192.0.2.15 method=password ua=Mozilla/5.0
2026-11-16T09:03:30Z OK user=tnguyen ip=10.20.0.5 method=
2026-11-16T09:04:00Z FAIL user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32
2026-11-16T09:04:02Z FAIL user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32
2026-11-16T09:04:04Z FAIL user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32 country=XX1
2026-11-16T09:04:06Z FAIL user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32
2026-11-16T09:04:08Z FAIL user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32
2026-11-16T09:04:11Z OK user=hbrooks ip=203.0.113.99 method=unknown ua=python-requests/2.32
2026-11-16T09:20:00Z OK user=alee ip=172.16.4.20
```

Look at the `method` values. `alee`'s line has no method at all, and `tnguyen`'s says `method=` with nothing after it. Back in S2, both became the string `"unknown"`. But the attack on `hbrooks` comes from a script that sends `method=unknown` **on purpose**. With S2's default, a missing value and an attacker's value look identical, and a report of "logins by method" would merge them.

That's the problem this lesson fixes. A value that might not be there should be **`null`**, and `null` should mean exactly one thing.

## Pseudocode

- `Method` becomes `string?`: `null` means "the log didn't say". Empty values (`method=`) become `null` too.
- `AuthEvent` gets two optional extras, `UserAgent` and `Country`, both `string?`.
- A `GeoLookup` finds the country for an IP, and may find nothing.
- Enrichment: when the log didn't send a country, ask `GeoLookup`.
- `ScanSummary` remembers the earliest and latest event (`DateTimeOffset?`) and how much time the log covers.
- The takeover alert names the country when it's known. A new report counts logins by method, labelling `null` only when it prints.

## Code

This lesson starts from the end of S4, including its challenge (the credential-stuffing rule).

### Step 1: `AuthEvent.cs`, optional fields

Change the last positional parameter and add two properties:

```csharp
public record AuthEvent(
    DateTimeOffset Timestamp,   // meaning: a moment in time WITH its UTC offset. Always prefer it to DateTime for logs.
    AuthOutcome Outcome,
    string User,
    IPAddress SourceIp,         // meaning: a real IP type, not a string. Validated, and compared correctly.
    string? Method)             // meaning: string? = may be null. null means "the log didn't say".
{
    // Optional extras, set with an object initializer: new AuthEvent(...) { UserAgent = ... }.
    // meaning: init = can be set when the object is created (or in a `with`), never after.
    public string? UserAgent { get; init; }
    public string? Country { get; init; }   // two-letter code such as "NL", or null if unknown
```

In `TryParse`, declare the new variables:

```csharp
string? user = null, method = null, userAgent = null, country = null;
```

replace the `"method"` case and add two more:

```csharp
case "method": method = EmptyToNull(kv[1]); break;
case "ua":     userAgent = EmptyToNull(kv[1]); break;
case "country":
    // Only a real two-letter code counts. Anything else stays null: unknown, not wrong.
    if (kv[1].Length == 2 && kv[1].All(char.IsAsciiLetter))
        country = kv[1].ToUpperInvariant();
    break;
```

and build the event without inventing a method:

```csharp
    evt = new AuthEvent(timestamp, outcome.Value, user, ip, method) { UserAgent = userAgent, Country = country };
    return true;
}

// "method=" with nothing after it says no more than a missing method, so both become null.
private static string? EmptyToNull(string value) => value.Length == 0 ? null : value;
```

Build now, and the compiler helps: anywhere that used `e.Method` as a plain `string` gets a warning, because it might be `null`. (In Sentinel so far, nothing did.)

### Step 2: `GeoLookup.cs`

```csharp
using System.Net;

namespace Sentinel;

// A tiny stand-in for a real geolocation database such as a downloaded GeoIP file.
public sealed class GeoLookup
{
    private readonly List<(IPNetwork Network, string Country)> _ranges =
    [
        (IPNetwork.Parse("203.0.113.0/24"), "NL"),
        (IPNetwork.Parse("198.51.100.0/24"), "US"),
        (IPNetwork.Parse("192.0.2.0/24"), "BR"),
    ];

    // meaning: string? return = "there may be no answer". null here means one thing only:
    // this address isn't in the database (private addresses never are).
    public string? CountryFor(IPAddress ip)
    {
        foreach ((IPNetwork network, string country) in _ranges)
        {
            if (network.Contains(ip))
                return country;
        }
        return null;
    }
}
```

`IPNetwork` is a range of addresses written in CIDR form: `203.0.113.0/24` means "the first 24 bits must match", so every address from `203.0.113.0` to `203.0.113.255`. The three ranges are the ones reserved for documentation, so the countries are made up.

### Step 3: `ScanSummary.cs`, nullable value types

```csharp
// meaning: DateTimeOffset? = Nullable<DateTimeOffset>. null until the first event arrives.
public DateTimeOffset? Earliest { get; private set; }
public DateTimeOffset? Latest { get; private set; }

// meaning: subtracting with a null side gives null, so Covers is null until there are events.
public TimeSpan? Covers => Latest - Earliest;
```

In `Count`, after the failure count:

```csharp
if (Earliest is null || e.Timestamp < Earliest) Earliest = e.Timestamp;
if (Latest is null || e.Timestamp > Latest) Latest = e.Timestamp;
```

And a second line in `ToString`:

```csharp
public override string ToString() =>
    $"{Events} events, {Failures} failures, {Malformed} malformed lines skipped, {Duplicates} duplicates dropped\n" +
    $"Covers {Covers?.ToString(@"hh\:mm\:ss") ?? "no time at all"}";
```

### Step 4: `BruteForceRule.cs`, mention the country

Change the takeover alert's detail to end with `{Where(e)}`:

```csharp
$"{e.User}, {before.Count} failures then success from {e.SourceIp}{Where(e)}", e.Timestamp);
```

and add a helper at the end of the class:

```csharp
// " (NL)" when the country is known, nothing at all when it isn't.
// meaning: `is { } country` = "is not null", and names the non-null value in one step.
private static string Where(AuthEvent e) => e.Country is { } country ? $" ({country})" : "";
```

### Step 5: `Program.cs`, enrich and report

Create the lookup next to the summary:

```csharp
var geo = new GeoLookup();
```

In the parsing loop, after the duplicate check:

```csharp
// Enrichment: fill in the country when the log didn't send one.
// meaning: a ?? b = a, unless a is null, then b.
evt = evt with { Country = evt.Country ?? geo.CountryFor(evt.SourceIp) };
summary.Count(evt);
events.Add(evt);
```

A third dictionary, `Dictionary<string, int> byMethod = [];`, next to `failuresByLogin`, and at the top of the rule loop:

```csharp
// null becomes a label only here, at the very edge, where people read it.
string method = e.Method ?? "(not logged)";
byMethod[method] = byMethod.GetValueOrDefault(method) + 1;
```

Then print it after the failures report:

```csharp
Console.WriteLine("\nLogins by method:");
foreach ((string method, int count) in byMethod.OrderByDescending(pair => pair.Value))
    Console.WriteLine($"  {method,-28} {count}");
```

### Step 6: Run it

```text
$ dotnet run -- data/portal.log
11 events, 6 failures, 0 malformed lines skipped, 0 duplicates dropped
Covers 00:20:00

[MEDIUM] Brute force: hbrooks, 5 failures in 8s from 203.0.113.99
[HIGH]   Possible account takeover: hbrooks, 5 failures then success from 203.0.113.99 (NL)

Failures by user and IP:
  hbrooks@203.0.113.99         5
  kpatel@192.0.2.15            1

Logins by method:
  unknown                      6
  password                     2
  (not logged)                 2
  mfa                          1
```

The attacker's six `unknown` lines and the two lines that really didn't say are now separate. `country=XX1` was ignored (it isn't a two-letter code), so the lookup filled in `NL` for that line too. And `data/auth.log`, which has no country fields at all, now gets countries from the lookup: its takeover alert ends in `from 203.0.113.45 (NL)`.

### Step 7: The nullable lab

Save this as `lab.cs` in a folder of its own and run it with `dotnet run lab.cs` (a single-file program, no project needed):

```csharp
int? attempts = null;
Console.WriteLine($"HasValue: {attempts.HasValue}, plus one: {attempts + 1}, or zero: {attempts ?? 0}");
Console.WriteLine($"null < 5: {attempts < 5}, null >= 5: {attempts >= 5}, null == null: {attempts == null}");
attempts ??= 3;
attempts ??= 99;
Console.WriteLine($"After two ??= : {attempts}");

string? agent = null;
Console.WriteLine($"Length: {agent?.Length}, length or 0: {agent?.Length ?? 0}");
agent = "python-requests/2.32";
Console.WriteLine($"Is a script: {agent?.StartsWith("python-") == true}");

DateTimeOffset? first = null;
DateTimeOffset? last = DateTimeOffset.Parse("2026-11-16T09:20:00Z");
Console.WriteLine($"Span with a null side: {(last - first)?.ToString() ?? "null"}");
```

```text
HasValue: False, plus one: , or zero: 0
null < 5: False, null >= 5: False, null == null: True
After two ??= : 3
Length: , length or 0: 0
Is a script: True
Span with a null side: null
```

## How it works

### Two kinds of "maybe"

| Written | Really is | Null means |
|---|---|---|
| `int?`, `DateTimeOffset?`, `TimeSpan?` | `Nullable<T>`, a small struct with `HasValue` and `Value` | "no value", checked at run time |
| `string?`, `AuthEvent?` | the same reference type, with a note for the compiler | "no object", checked by the compiler's warnings |

Both are written with `?`, and `?.`, `??` and `??=` work on both. The difference shows when you forget a check: with `int?`, `attempts.Value` throws `InvalidOperationException`; with `string?`, `agent.Length` throws `NullReferenceException`. The compiler warns about both before you run anything, as long as nullable warnings are on (they are in every new project).

### The null operators

| Operator | Means | In Sentinel |
|---|---|---|
| `a?.B` | `null` if `a` is null, otherwise `a.B` | `Covers?.ToString(...)` |
| `a ?? b` | `a`, unless it's null, then `b` | `evt.Country ?? geo.CountryFor(...)` |
| `a ??= b` | set `a` to `b` only if `a` is null | the lab's `attempts ??= 3` |
| `x is { } name` | "not null", and name the value | `e.Country is { } country` |

Arithmetic and comparisons **lift** to nullable types: if either side is `null`, `+` and `-` give `null` (that's how `Covers` stays null until there are events), and `<`, `>`, `<=` and `>=` give `false`.

> [!PITFALL]
> **`null < 5` and `null >= 5` are both `false`.** A check like `if (riskScore >= 80) Alert();` quietly does nothing when `riskScore` is null, and `if (!(riskScore < 80))` alerts. Decide what a missing value means **before** comparing: `if (riskScore is null || riskScore >= 80)` makes "unknown" suspicious on purpose, which is usually right for security.

### Never let `null` mean two things

S2's `method ?? "unknown"` made one value mean two things: "the log didn't say" and "the log said unknown". An attacker can always send the second one. The rules this lesson follows:

1. **At the edge, turn every flavour of "nothing" into `null`.** Missing, empty and invalid (`country=XX1`) all become `null` in the parser.
2. **`null` means one thing per field.** For `Method`, "not logged". For the return of `CountryFor`, "not in the database".
3. **Never store a made-up stand-in.** `"unknown"`, `""`, `-1` and `DateTimeOffset.MinValue` are real values that something else can produce.
4. **Turn `null` into words only at the very end**, where people read it: `e.Method ?? "(not logged)"` in the report.

When a field really needs more than "known or not" (for example "not looked up yet" versus "looked up, nothing found"), that's two states, and it deserves a type that says so, such as an enum. Don't squeeze it into one `null`.

### `init` properties and object initializers

`UserAgent` and `Country` aren't positional parameters, so adding them didn't change any existing `new AuthEvent(...)` call. `init` means they can be set inside `{ }` after the constructor, or in a `with`, and never again after that, so the record is still immutable. Record equality includes them: two events that differ only in country aren't equal.

> [!NOTE]
> **Enrichment** means adding information that wasn't in the original event, such as a country, a known-bad IP list match or the account's department. Doing it once, right after parsing, means every rule and report downstream sees the same answer, and you can see exactly where each value came from.

> [!INTERVIEW]
> "How do you handle optional or missing fields in log data?" Model them as nullable, normalize every form of "missing" to null at the parser, never use magic values like "unknown" or -1 that real data can contain, decide explicitly how each rule treats unknown values (often as suspicious), and only turn null into display text at the output edge.

> [!CHALLENGE]
> 1. Add a "Failures by country" report, with failures whose country is unknown counted as `(unknown)`. Test it by adding a failure from a private address to `portal.log`: `2026-11-16T09:30:00Z FAIL user=rkim ip=172.16.4.31 method=password`.
> 2. Why does the parser treat `country=XX1` as missing rather than rejecting the whole line, when a bad `ip=` rejects the line?
> 3. `python-requests` in a user agent is a strong hint of a script. Where would you use that: in `AuthEvent`, in a rule, or in a report? What's the risk of trusting a user agent?

> [!CHECK]
> - What's the difference between `int?` and `string?`?
> - What does `evt.Country ?? geo.CountryFor(evt.SourceIp)` do when the log sent a country? When it didn't?
> - Why is `method ?? "unknown"` in the parser a security problem?
> - What do `null < 5` and `null >= 5` return, and why does that matter in a rule?

## Solution: failures by country

Try the challenge before reading this.

**1.** In `Program.cs`, one more dictionary (`Dictionary<string, int> failuresByCountry = [];`), counted inside the `if (e.IsFailure)` block:

```csharp
string country = e.Country ?? "(unknown)";
failuresByCountry[country] = failuresByCountry.GetValueOrDefault(country) + 1;
```

and printed like the other reports:

```csharp
Console.WriteLine("\nFailures by country:");
foreach ((string country, int count) in failuresByCountry.OrderByDescending(pair => pair.Value))
    Console.WriteLine($"  {country,-28} {count}");
```

```text
Failures by country:
  NL                           5
  BR                           1
  (unknown)                    1
```

**2.** The IP is a **required** field: without a valid one, Sentinel can't say where the event came from, so the line is useless. The country is **optional** and only adds detail, and the lookup can fill it in anyway. Rejecting the whole line because of a bad optional field would let an attacker hide events by adding `country=XX1` to them.

**3.** In a rule or a report, not in `AuthEvent`: the event should record what the log said, and judging it is a rule's job. The risk is that the user agent is written by the client, so an attacker can send anything, including `HarborApp/4.2`. Treat a scripted-looking agent as a reason to raise severity, never a well-behaved one as a reason to lower it.

## Checkpoint

S5 done: `Method`, `UserAgent` and `Country` as nullable fields, empty and invalid values normalized to `null`, a `GeoLookup` that can return nothing, enrichment with `??`, a nullable time range in `ScanSummary`, and a logins-by-method report. Next: **S6, The DetectionRule base class**, where Sentinel's rules stop being separate classes that `Program` has to know about one by one.
