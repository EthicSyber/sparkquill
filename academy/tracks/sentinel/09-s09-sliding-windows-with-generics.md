---
title: "S9: Sliding windows with generics"
group: "Arc 2: Rules and findings"
summary: A generic SlidingWindow<T> used by several rules.
---
## Why

Here's a log from a quiet night at Harbor:

```text
2026-11-15T02:00:00Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:08:00Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:09:00Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:10:30Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:11:00Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:12:00Z FAIL user=lwong ip=203.0.113.150 method=password
2026-11-15T02:13:00Z OK user=lwong ip=203.0.113.150 method=password
```

Six failures and then a success, the last five within four minutes. That's exactly what the brute-force and takeover rules exist to catch. Run it through Sentinel as it stands after S7:

```text
$ dotnet run -- data/paced.log
...
7 events, 6 failures, 0 malformed lines skipped, 0 duplicates dropped
Covers 00:13:00

No alerts.
```

Nothing. The rules count failures in a **fixed** window: it starts at the first failure (02:00) and lasts 10 minutes. At 02:10:30 that window has expired, so the streak restarts with one failure, and neither streak ever reaches five. An attacker who knows (or guesses) that can pace their attempts to stay under it forever.

The fix is a **sliding** window: at every failure, look back exactly 10 minutes from *now*. At 02:12 that's 02:08, 02:09, 02:10:30, 02:11 and 02:12: five failures, alert.

Brute force needs one per user, credential stuffing one per IP, and later lessons want windows of requests and of alerts. So this lesson writes the window **once**, as a generic class, and uses it everywhere.

## Pseudocode

- `ITimestamped`: anything with a `Timestamp`. `AuthEvent` already has one; `Alert` implements it explicitly.
- `SlidingWindow<T> where T : ITimestamped`: a queue. `Add` drops items older than the window, then adds the new one. `SlideTo(now)` drops without adding. `CountDistinct(selector)` counts different values.
- `KeyedWindows<TKey, T>`: one window per key, created on first use.
- The three counting rules use `KeyedWindows` instead of their own streak classes. `FailureStreak` and `FailureStreaks` are deleted.
- `Program` reuses `SlidingWindow<Alert>` to report the busiest 15 minutes of the scan.

## Code

This lesson starts from the end of S7, including its challenge.

### Step 1: `ITimestamped.cs`

```csharp
namespace Sentinel;

// Anything that happened at a moment in time. SlidingWindow<T> needs nothing else from its items.
public interface ITimestamped
{
    DateTimeOffset Timestamp { get; }
}
```

`AuthEvent` already has a `Timestamp` property, so it only needs to say it implements the interface. Add `: ITimestamped` after the record's parameter list in `AuthEvent.cs`:

```csharp
public record AuthEvent(
    DateTimeOffset Timestamp,
    AuthOutcome Outcome,
    string User,
    IPAddress SourceIp,
    string? Method)
    : ITimestamped              // the record's Timestamp property already fulfils the interface
{
```

`Alert` calls its time `At`, so it implements the interface explicitly. `Alert.cs` becomes:

```csharp
namespace Sentinel;

public enum Severity { Low, Medium, High }

// An alert is a fact too ("at 08:01:40 we saw this"), so it's a record.
public record Alert(Severity Severity, string Title, string Detail, DateTimeOffset At) : ITimestamped
{
    // meaning: explicit interface implementation. Alerts call their time At; to a SlidingWindow<Alert>
    // it's the Timestamp. Only code that sees the alert AS an ITimestamped can use this name.
    DateTimeOffset ITimestamped.Timestamp => At;

    // [HIGH]   Possible account takeover: jsmith, ...
    public override string ToString() =>
        $"{$"[{Severity.ToString().ToUpperInvariant()}]",-9}{Title}: {Detail}";
}
```

### Step 2: `SlidingWindow.cs`

```csharp
namespace Sentinel;

// The items from the last `length` of time, oldest first. Older items drop out as newer ones arrive.
// meaning: <T> = a type parameter. SlidingWindow<AuthEvent>, SlidingWindow<Alert>... one class, many types.
// meaning: where T : ITimestamped = a constraint. Only types with a Timestamp are allowed, so the
// code below can read item.Timestamp without knowing what T really is.
public sealed class SlidingWindow<T>(TimeSpan length) where T : ITimestamped
{
    // meaning: Queue<T> = first in, first out. New items join at the back; the oldest leave from the front.
    private readonly Queue<T> _items = new();

    public TimeSpan Length { get; } = length > TimeSpan.Zero
        ? length
        : throw new ArgumentOutOfRangeException(nameof(length), "A window must be longer than zero.");

    public int Count => _items.Count;

    // meaning: IReadOnlyCollection<T> = callers can count and loop, never add or remove.
    public IReadOnlyCollection<T> Items => _items;

    // Items must arrive in time order, as they do from a log.
    public void Add(T item)
    {
        DropOlderThan(item.Timestamp - Length);
        _items.Enqueue(item);
    }

    // Move the window forward to `now` without adding anything: what's left happened in the last Length.
    public void SlideTo(DateTimeOffset now) => DropOlderThan(now - Length);

    public void Clear() => _items.Clear();

    // meaning: a generic method. <TValue> is chosen by each call: users (string), IPs (IPAddress)...
    // meaning: Func<T, TValue> = a function that takes a T and returns a TValue, such as e => e.User.
    public int CountDistinct<TValue>(Func<T, TValue> selector, IEqualityComparer<TValue>? comparer = null) =>
        _items.Select(selector).Distinct(comparer).Count();

    private void DropOlderThan(DateTimeOffset cutoff)
    {
        // meaning: TryPeek looks at the front of the queue without removing it.
        while (_items.TryPeek(out T? oldest) && oldest.Timestamp < cutoff)
            _items.Dequeue();
    }
}
```

### Step 3: `KeyedWindows.cs`

```csharp
namespace Sentinel;

// One sliding window per key: per user, per IP, per anything.
// meaning: where TKey : notnull = keys can't be null (a Dictionary refuses null keys).
// meaning: two constraints, one per type parameter, each on its own `where`.
public sealed class KeyedWindows<TKey, T>(TimeSpan length, IEqualityComparer<TKey>? comparer = null)
    where TKey : notnull
    where T : ITimestamped
{
    private readonly Dictionary<TKey, SlidingWindow<T>> _windows = new(comparer);

    public TimeSpan Length { get; } = length;

    // Add an item to its key's window and return that window.
    public SlidingWindow<T> Add(TKey key, T item)
    {
        SlidingWindow<T> window = For(key);
        window.Add(item);
        return window;
    }

    // The key's window, created empty the first time it's asked for.
    public SlidingWindow<T> For(TKey key)
    {
        if (!_windows.TryGetValue(key, out SlidingWindow<T>? window))
        {
            window = new SlidingWindow<T>(Length);
            _windows[key] = window;
        }
        return window;
    }

    // Forget a key entirely (its window, and the memory it used).
    public void Remove(TKey key) => _windows.Remove(key);
}
```

### Step 4: the rules

Delete `FailureStreak.cs` and `FailureStreaks.cs`. `BruteForceRule.cs`:

```csharp
namespace Sentinel;

// meaning: sealed = the end of the line. Nobody inherits from a concrete rule.
public sealed class BruteForceRule(int failureThreshold = BruteForceRule.DefaultThreshold) : DetectionRule
{
    public const int DefaultThreshold = 5;
    public static readonly TimeSpan Window = TimeSpan.FromMinutes(10);

    public int FailureThreshold { get; } = failureThreshold >= 1
        ? failureThreshold
        : throw new ArgumentOutOfRangeException(nameof(failureThreshold), "The threshold must be at least 1.");

    // Each user's failures in the last 10 minutes. User names are compared ignoring case (S4).
    private readonly KeyedWindows<string, AuthEvent> _failures = new(Window, StringComparer.OrdinalIgnoreCase);

    public override string Name => "Brute force";
    public override Severity Severity => Severity.Medium;

    // meaning: override + base.Describe() = keep the default text and add to it.
    public override string Describe() => $"{base.Describe()}: {FailureThreshold} failures within {Window.TotalMinutes:0} minutes";

    public override Alert? Evaluate(AuthEvent e)
    {
        if (!e.IsFailure)
        {
            _failures.Remove(e.User);   // a success ends the run; this rule has nothing more to say
            return null;
        }
        SlidingWindow<AuthEvent> recent = _failures.Add(e.User, e);
        if (recent.Count < FailureThreshold) return null;

        // The window can hold more than FailureThreshold items only if we didn't alert, so this is the crossing.
        TimeSpan took = e.Timestamp - recent.Items.First().Timestamp;
        string detail = $"{e.User}, {recent.Count} failures in {took.TotalSeconds:0}s from {e.SourceIp}";
        recent.Clear();   // start counting afresh: the next alert needs another full set of failures
        return Raise(e, detail);
    }
}
```

`SuccessAfterFailuresRule.cs`:

```csharp
namespace Sentinel;

// The HIGH half of brute force: enough failures, then a success.
public sealed class SuccessAfterFailuresRule(int failureThreshold = BruteForceRule.DefaultThreshold) : DetectionRule
{
    private readonly KeyedWindows<string, AuthEvent> _failures = new(BruteForceRule.Window, StringComparer.OrdinalIgnoreCase);

    public int FailureThreshold { get; } = failureThreshold >= 1
        ? failureThreshold
        : throw new ArgumentOutOfRangeException(nameof(failureThreshold), "The threshold must be at least 1.");

    public override string Name => "Possible account takeover";
    public override Severity Severity => Severity.High;

    public override string Describe() => $"{base.Describe()}: a success after {FailureThreshold}+ failures";

    public override Alert? Evaluate(AuthEvent e)
    {
        if (e.IsFailure)
        {
            _failures.Add(e.User, e);
            return null;
        }
        SlidingWindow<AuthEvent> before = _failures.For(e.User);
        before.SlideTo(e.Timestamp);   // only failures in the 10 minutes before this success count
        int failures = before.Count;
        _failures.Remove(e.User);      // the success ends the run either way
        return failures >= FailureThreshold
            ? Raise(e, $"{e.User}, {failures} failures then success from {e.SourceIp}{Where(e)}")
            : null;
    }

    // " (NL)" when the country is known, nothing at all when it isn't.
    private static string Where(AuthEvent e) => e.Country is { } country ? $" ({country})" : "";
}
```

`CredentialStuffingRule.cs` loses its private `Attempts` class:

```csharp
using System.Net;

namespace Sentinel;

// One IP failing on many DIFFERENT accounts in a short time: a list of stolen passwords being tried.
public sealed class CredentialStuffingRule : DetectionRule
{
    public const int AccountThreshold = 5;
    public static readonly TimeSpan Window = TimeSpan.FromMinutes(1);

    // The same window class as brute force, keyed by IP this time. IPAddress compares by value.
    private readonly KeyedWindows<IPAddress, AuthEvent> _failures = new(Window);

    public override string Name => "Credential stuffing";
    public override Severity Severity => Severity.Medium;

    public override Alert? Evaluate(AuthEvent e)
    {
        if (!e.IsFailure) return null;

        SlidingWindow<AuthEvent> recent = _failures.Add(e.SourceIp, e);
        // The same user twice doesn't count twice: count DISTINCT users, ignoring case.
        int accounts = recent.CountDistinct(f => f.User, StringComparer.OrdinalIgnoreCase);
        if (accounts < AccountThreshold) return null;

        TimeSpan took = e.Timestamp - recent.Items.First().Timestamp;
        recent.Clear();
        return Raise(e, $"{e.SourceIp} tried {accounts} accounts in {took.TotalSeconds:0}s");
    }
}
```

### Step 5: `Program.cs`

After the `if (alerts.Count == 0)` lines, add:

```csharp
// The same window class again, holding alerts this time: the busiest 15 minutes of the scan.
var alertWindow = new SlidingWindow<Alert>(TimeSpan.FromMinutes(15));
int busiest = 0;
DateTimeOffset? busiestEnd = null;
foreach (Alert alert in alerts.OrderBy(a => a.At))   // a window needs time order; rules raise in event order anyway
{
    alertWindow.Add(alert);
    if (alertWindow.Count > busiest)
    {
        busiest = alertWindow.Count;
        busiestEnd = alert.At;
    }
}
if (busiest > 1)
    Console.WriteLine($"Busiest 15 minutes: {busiest} alerts, up to {busiestEnd:HH:mm:ss}");
```

Save the paced attack above as `data/paced.log`.

### Step 6: Run it

```text
$ dotnet run -- data/paced.log
...
[MEDIUM] Brute force: lwong, 5 failures in 240s from 203.0.113.150
[HIGH]   Possible account takeover: lwong, 5 failures then success from 203.0.113.150 (NL)
Busiest 15 minutes: 2 alerts, up to 02:13:00
```

And the logs from earlier lessons give exactly the alerts they gave before, plus the new line:

```text
$ dotnet run
...
[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
Busiest 15 minutes: 3 alerts, up to 08:04:05
```

Checking old logs after a change like this is a habit worth keeping: the new rule must catch the new attack **and** still catch every old one. S18 turns that habit into automated tests.

## How it works

### Generic types

`SlidingWindow<T>` is a template the compiler fills in. `SlidingWindow<AuthEvent>` is a window of events, `SlidingWindow<Alert>` a window of alerts, and each is fully type-checked: you can't add an `Alert` to a window of events, and `Items` gives back `AuthEvent`s with no casting. You've used generic types since S1 (`List<AuthEvent>`, `Dictionary<string, int>`); now you've written one.

### Constraints

Inside `SlidingWindow<T>`, the compiler knows nothing about `T`. The constraint `where T : ITimestamped` promises that every `T` has a `Timestamp`, which is what lets `DropOlderThan` read `oldest.Timestamp`. The promise is checked wherever the class is used:

```text
Program.cs(3,31): error CS0311: The type 'string' cannot be used as type parameter 'T' in the generic type or method 'SlidingWindow<T>'. There is no implicit reference conversion from 'string' to 'Sentinel.ITimestamped'.
```

`KeyedWindows` has two type parameters and a constraint on each. `where TKey : notnull` matches the rule that a dictionary key can never be null.

### Generic methods

`CountDistinct<TValue>` has a type parameter of its own, chosen at each call. In the credential-stuffing rule, `recent.CountDistinct(f => f.User, StringComparer.OrdinalIgnoreCase)` makes `TValue` a `string`, worked out from the lambda, so you never write `<string>`. A method on an IP window could count distinct `IPAddress`es with the same code.

### Explicit interface implementation

`DateTimeOffset ITimestamped.Timestamp => At;` gives `Alert` a `Timestamp` that only exists when the alert is seen *as* an `ITimestamped`. `alert.Timestamp` doesn't compile; `alert.At` is still the one name everyone uses. Use it when an interface's name for something doesn't fit the type's own vocabulary.

### Why a queue?

Items arrive in time order, so the oldest is always at the front. Dropping old items means looking at the front until it's young enough: every item is added once and removed once, however long the log. A `List<T>` with `RemoveAll` would scan the whole window at every event.

### One alert per run

When the brute-force window reaches the threshold, the rule alerts and **clears** that user's window. Five more failures are needed for another alert. Without the `Clear`, every failure after the fifth would still have four others in the window, and the rule would alert again on each one: the challenge below lets you see that.

> [!PITFALL]
> **Windows need time order.** `Add` assumes each item is newer than the ones already there. A log that's out of order (two servers' logs merged, or a clock that jumped) would make the window drop the wrong items. Sorting first, as the busiest-15-minutes code does, or refusing items older than the newest, are both reasonable; silently accepting them isn't.

> [!PITFALL]
> **Fixed windows are easy to dodge.** Anything that resets on a timer (a counter that resets every hour, a limit "per calendar day") can be gamed by pacing just under it, then bursting right after the reset. Security limits should look back from *now*.

> [!NOTE]
> Every key gets its own window, and windows of users who never log in again stay in memory. Over a day of real traffic that's thousands of tiny queues. S11 cleans them up; for now, notice that `KeyedWindows.Remove` exists and the rules use it when a success ends a run.

> [!INTERVIEW]
> "How would you detect brute-force attempts that are paced to evade a threshold?" Use a sliding window per user (and per source IP), keyed case-insensitively and storing timestamps, so the check is "N failures in the last T minutes" from each new event rather than per fixed time bucket; reset or suppress after alerting so one attack doesn't produce an alert per attempt; and test against both a burst and a paced attack.

> [!CHALLENGE]
> 1. Web servers see floods too. Write a record `AccessEntry(DateTimeOffset Timestamp, IPAddress Client, string Path, int Status)` that works with `SlidingWindow`, and report any client that makes more than 20 requests in 10 seconds, once per client, with how many different paths it asked for. Test it with a scraper making a request every 200 ms and a customer making one every 2 seconds.
> 2. Try `new SlidingWindow<string>(TimeSpan.FromMinutes(1))`. Read the error. Why is it a good thing that this fails when you build rather than when you run?
> 3. Delete the `recent.Clear();` line in `BruteForceRule`, run `dotnet run -- data/slow.log 3`, and explain the output. Then put it back.

> [!CHECK]
> - Why does a fixed 10-minute window miss the paced attack, and a sliding one catch it?
> - What does `where T : ITimestamped` let the code inside `SlidingWindow<T>` do?
> - How does `CountDistinct` know what `TValue` is when you don't write it?
> - Why does `Alert` implement `Timestamp` explicitly instead of renaming `At`?

## Solution: a request window and a missing Clear

Try the challenge before reading this.

**1.** `AccessEntry.cs`:

```csharp
using System.Net;

namespace Sentinel;

// One line of a web server's access log. (Not "WebRequest": System.Net already has a class with that name.)
public record AccessEntry(DateTimeOffset Timestamp, IPAddress Client, string Path, int Status) : ITimestamped;
```

The record's `Timestamp` parameter fulfils the interface, as with `AuthEvent`. One trap: calling it `WebRequest` collides with `System.Net.WebRequest` (error CS0104, "an ambiguous reference"), because `System.Net` is imported for `IPAddress`. To try it out, make a scratch console project that includes the three window files, or put the code temporarily at the top of `Program.cs`:

```csharp
using System.Net;
using Sentinel;

DateTimeOffset start = DateTimeOffset.Parse("2026-11-15T03:00:00Z");
IPAddress scraper = IPAddress.Parse("198.51.100.40");
IPAddress customer = IPAddress.Parse("203.0.113.20");

List<AccessEntry> requests = [];
for (int i = 0; i < 30; i++)   // the scraper: a request every 200 ms
    requests.Add(new AccessEntry(start.AddMilliseconds(200 * i), scraper, $"/accounts/{1000 + i}", 200));
for (int i = 0; i < 8; i++)    // a customer: a request every 2 seconds
    requests.Add(new AccessEntry(start.AddSeconds(2 * i), customer, "/statements", 200));
requests.Sort((a, b) => a.Timestamp.CompareTo(b.Timestamp));   // a window needs time order

// Challenge 1: more than 20 requests in 10 seconds from one client.
const int Limit = 20;
var perClient = new KeyedWindows<IPAddress, AccessEntry>(TimeSpan.FromSeconds(10));
HashSet<IPAddress> flagged = [];
foreach (AccessEntry r in requests)
{
    SlidingWindow<AccessEntry> recent = perClient.Add(r.Client, r);
    if (recent.Count > Limit && flagged.Add(r.Client))
    {
        int paths = recent.CountDistinct(x => x.Path);
        Console.WriteLine($"{r.Client}: {recent.Count} requests in {(r.Timestamp - recent.Items.First().Timestamp).TotalSeconds:0.0}s, {paths} different paths");
    }
}
if (flagged.Count == 0) Console.WriteLine("No client went over the limit.");
```

```text
198.51.100.40: 21 requests in 4.0s, 21 different paths
```

The customer's 8 requests in 14 seconds never come close. Twenty-one *different* account pages in four seconds is a scraper walking through IDs, which is worth more than the count alone. Nothing about `SlidingWindow` changed: that's the point of writing it generically.

**2.** The compiler refuses because `string` has no `Timestamp` (error CS0311 above). Without the constraint, `SlidingWindow` couldn't read timestamps at all; with a looser design (say, reading a property by name at run time) the mistake would surface as a crash in the middle of a scan, perhaps months later on a rare code path. Constraints move that failure to the moment you build.

**3.** With threshold 3 and failures every 3 minutes, the window holds up to four failures. Without `Clear`, the brute-force rule alerts at 01:06 and then on **every** later failure, because each one still has three or more in the window:

```text
[MEDIUM] Brute force: mgarcia, 3 failures in 360s from 203.0.113.80
[MEDIUM] Brute force: mgarcia, 4 failures in 540s from 203.0.113.80
[MEDIUM] Brute force: mgarcia, 4 failures in 540s from 203.0.113.80
[MEDIUM] Brute force: mgarcia, 4 failures in 540s from 203.0.113.80
[MEDIUM] Brute force: mgarcia, 4 failures in 540s from 203.0.113.80
[MEDIUM] Brute force: mgarcia, 4 failures in 540s from 203.0.113.80
[HIGH]   Possible account takeover: mgarcia, 3 failures then success from 203.0.113.80 (NL)
```

With it, there are two brute-force alerts (01:06 and 01:15), one per three new failures. Six alerts for one slow attack is how analysts learn to ignore a rule. S13 handles repeat alerts more carefully, with a cooldown per key.

## Checkpoint

S9 done: `ITimestamped`, a generic `SlidingWindow<T>` with a constraint and a generic method, `KeyedWindows<TKey, T>`, three rules rewritten on top of them (catching the paced attack and still catching every earlier one), and alerts reusing the same window. Next: **S10, Extension members for security helpers**.
