---
title: "S1: Log events as records"
group: "Arc 1: Events and parsing"
summary: Model one login event with a record, an enum, DateTimeOffset and IPAddress, and decide when data should be a record vs a class.
decks: [sysrecon-linux]
labs: [linux-pipes-and-text]
---
## Why

Each log line describes one fact: *at this time, this user tried to log in from this IP, and it failed.* Before we can detect anything, that fact needs a proper type. Keeping it as a raw string means every rule re-parses the text, and every typo becomes a bug.

## Pseudocode

- `AuthOutcome` lists the possible results: Success or Failure.
- `AuthEvent` holds the timestamp, outcome, user, source IP and login method. It never changes after it's created.
- `ScanSummary` counts what we've seen. It does change, as we count.
- Create a few events by hand, print them, and compare two of them.

## Code

### Step 1: `AuthEvent.cs`

```csharp
using System.Net;   // meaning: IPAddress lives in the System.Net namespace

namespace Sentinel;

// meaning: enum = a fixed set of named choices.
public enum AuthOutcome { Success, Failure }

// meaning: positional record. Immutable, compared by value, prints nicely.
// An event is a FACT that happened: it should never change after it's recorded.
public record AuthEvent(
    DateTimeOffset Timestamp,   // meaning: a moment in time WITH its UTC offset. Always prefer it to DateTime for logs.
    AuthOutcome Outcome,
    string User,
    IPAddress SourceIp,         // meaning: a real IP type, not a string. Validated, and compared correctly.
    string Method)
{
    // meaning: computed property inside a record body. Saves writing `e.Outcome == AuthOutcome.Failure` everywhere.
    public bool IsFailure => Outcome == AuthOutcome.Failure;
}
```

### Step 2: `ScanSummary.cs`

```csharp
namespace Sentinel;

// A class, not a record: the counts CHANGE as the scan runs, and there's one summary per scan.
public class ScanSummary
{
    public int Events { get; private set; }
    public int Failures { get; private set; }
    public int Malformed { get; private set; }

    public void Count(AuthEvent e)
    {
        Events++;
        if (e.IsFailure) Failures++;
    }

    public void CountMalformed() => Malformed++;

    public override string ToString() =>
        $"{Events} events, {Failures} failures, {Malformed} malformed lines skipped";
}
```

### Step 3: `Program.cs`

```csharp
using System.Net;
using Sentinel;

var t = DateTimeOffset.Parse("2026-11-14T08:01:22Z");
var ip = IPAddress.Parse("203.0.113.45");

var first = new AuthEvent(t, AuthOutcome.Failure, "jsmith", ip, "password");
var same  = new AuthEvent(t, AuthOutcome.Failure, "jsmith", IPAddress.Parse("203.0.113.45"), "password");
var later = first with { Timestamp = t.AddSeconds(3) };   // meaning: copy with one change

Console.WriteLine(first);
// AuthEvent { Timestamp = 11/14/2026 8:01:22 AM +00:00, Outcome = Failure, User = jsmith, ... }

Console.WriteLine(first == same);    // True: same values, even though they're two objects
Console.WriteLine(first == later);   // False: the timestamp differs

var summary = new ScanSummary();
summary.Count(first);
summary.Count(later);
summary.CountMalformed();
Console.WriteLine(summary);          // 2 events, 2 failures, 1 malformed lines skipped
```

## How it works

### Record or class?

The same question as [Pocket Quest L4](/tracks/pocket-quest/l04-value-vs-reference):

- `AuthEvent` is **fixed data**. Two events with the same time, user, IP and outcome are the same fact. → **record**
- `ScanSummary` has **changing state** and an identity (this scan's summary). → **class**

Value equality matters for security tools. Later you'll de-duplicate events that were shipped twice, and that works for free with records.

### `DateTimeOffset`, not `DateTime`

A `DateTime` can be "local", "UTC" or "unspecified", and the value doesn't tell you which. Logs from servers in different time zones then compare wrongly. A `DateTimeOffset` always carries its offset from UTC, so `08:01Z` and `03:01-05:00` are recognized as the same moment.

> [!PITFALL]
> Comparing timestamps from different time zones as plain `DateTime` values is a classic source of "the attack happened before the login" bugs. Use `DateTimeOffset` everywhere in log handling, and store UTC.

### `IPAddress`, not `string`

`"203.0.113.45"` and `"203.000.113.045"` are different strings but the same address. An `IPAddress` normalizes and validates input, handles IPv6, and gives you methods like `IsLoopback`. The rule: **parse at the edge, use strong types inside**. Once data is inside your program, it should already be valid.

### `override ToString()`

Every type inherits `ToString()` from `object`. Records generate a good one for you; for a class you override it yourself, as `ScanSummary` does. (`override` is covered properly in [L6 Part 2](/tracks/pocket-quest/l06-2-virtual-and-override).)

> [!NOTE]
> `AuthEvent` is a record, so two events with the same values are equal. `override ToString()` controls how it prints. `DateTimeOffset` is a moment with its UTC offset, and `IPAddress` parses and validates both IPv4 and IPv6.

> [!INTERVIEW]
> "Why model log events as immutable records?" They're facts that already happened, so nothing should change them. Immutable data is safe to share between threads, makes de-duplication trivial with value equality, and gives you a tamper-evident mental model for an audit trail.

> [!CHALLENGE]
> 1. Add a `WebRequest` record with timestamp, source IP, HTTP method, path and status code (`int`).
> 2. Add a computed `IsClientError` property (status 400–499) and an `IsServerError` property (500–599). Hint: relational patterns, `StatusCode is >= 400 and < 500`.

> [!CHECK]
> - Why is `AuthEvent` a record and `ScanSummary` a class?
> - What problem does `DateTimeOffset` solve that `DateTime` doesn't?
> - Why store the source as an `IPAddress` and not a `string`?

## Checkpoint

S1 done: `AuthEvent` record, `AuthOutcome` enum, `ScanSummary` class. Next: **S2, Parsing log lines safely**.
