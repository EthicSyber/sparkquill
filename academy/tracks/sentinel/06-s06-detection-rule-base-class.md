---
title: "S6: The DetectionRule base class"
group: "Arc 2: Rules and findings"
summary: abstract class DetectionRule, virtual/override, and a rule engine that runs them all.
---
## Why

Sentinel has two rules now, and `Program.cs` knows each one by name:

```csharp
var rule = new BruteForceRule(threshold);
var stuffing = new CredentialStuffingRule();
...
    if (rule.Inspect(e) is Alert alert)
        alerts.Add(alert);
    if (stuffing.Inspect(e) is Alert stuffed)
        alerts.Add(stuffed);
```

Harbor's analysts already have a list of rules they want next: impossible travel, scripted clients, logins at 3 a.m. With the code as it is, every new rule means editing the main loop, and nothing makes a new rule look like the others: one might call its method `Check`, another might forget to set a severity. And `BruteForceRule` is really two rules in one class (a MEDIUM "too many failures" and a HIGH "success after failures"), which makes each harder to tune or switch off.

This lesson gives every rule the same shape, a **base class** called `DetectionRule`, and a small **rule engine** that runs any list of rules without knowing what's in it.

## Pseudocode

- `abstract class DetectionRule`: every rule has a `Name`, a `Severity`, a `Describe()` with a sensible default, and an `Evaluate(event)` that returns an alert or `null`. A protected `Raise` builds alerts with the rule's own name and severity.
- Split `BruteForceRule` in two: `BruteForceRule` (MEDIUM) and `SuccessAfterFailuresRule` (HIGH). Both need per-user streaks, so that logic moves into a `FailureStreaks` component they each own.
- `CredentialStuffingRule` becomes a `DetectionRule` too.
- `RuleEngine` runs every rule over every event.
- `Program.cs` lists the rules once, prints what each one does, and asks the engine for alerts.

## Code

This lesson starts from the end of S5, including its challenge.

### Step 1: `DetectionRule.cs`

```csharp
namespace Sentinel;

// meaning: abstract class = a base that can't be created on its own; it exists to be inherited.
// Every rule has a name and a severity, and looks at events one at a time.
public abstract class DetectionRule
{
    // meaning: abstract property = no value here; every rule MUST say its own.
    public abstract string Name { get; }
    public abstract Severity Severity { get; }

    // meaning: virtual = a default that a rule MAY replace with something more specific.
    public virtual string Describe() => $"{Name} ({Severity})";

    // Look at one event; return an alert, or null when there's nothing to report.
    public abstract Alert? Evaluate(AuthEvent e);

    // meaning: protected = usable by this class and its subclasses only.
    // Every alert a rule raises carries the rule's own name and severity, so no rule can get them wrong.
    protected Alert Raise(AuthEvent e, string detail) => new(Severity, Name, detail, e.Timestamp);
}
```

### Step 2: `FailureStreaks.cs`

The streak logic from S3 and S4 moves out of the rule, into a class both new rules can use:

```csharp
namespace Sentinel;

// Per-user failure streaks, shared by the rules that need them. A component, not a base class:
// rules HAVE streaks, they aren't streaks.
public sealed class FailureStreaks(TimeSpan window)
{
    public TimeSpan Window { get; } = window;

    private readonly Dictionary<string, FailureStreak> _streaks = new(StringComparer.OrdinalIgnoreCase);

    // Count a failure and return the user's streak after it.
    public FailureStreak Record(AuthEvent failure)
    {
        if (!_streaks.TryGetValue(failure.User, out FailureStreak? streak) || failure.Timestamp - streak.Started > Window)
        {
            streak = new FailureStreak(failure.Timestamp);
            _streaks[failure.User] = streak;
        }
        streak.Add();
        return streak;
    }

    // A success ends the user's streak. Returns it if it was still inside the window.
    public FailureStreak? End(AuthEvent success) =>
        _streaks.Remove(success.User, out FailureStreak? streak) && success.Timestamp - streak.Started <= Window
            ? streak
            : null;
}
```

`FailureStreak.cs` (one user's streak) stays exactly as it is.

### Step 3: `BruteForceRule.cs`, now only the MEDIUM rule

Replace the whole file:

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

    private readonly FailureStreaks _streaks = new(Window);

    public override string Name => "Brute force";
    public override Severity Severity => Severity.Medium;

    // meaning: override + base.Describe() = keep the default text and add to it.
    public override string Describe() => $"{base.Describe()}: {FailureThreshold} failures within {Window.TotalMinutes:0} minutes";

    public override Alert? Evaluate(AuthEvent e)
    {
        if (!e.IsFailure)
        {
            _streaks.End(e);   // a success ends the streak; this rule has nothing more to say
            return null;
        }
        FailureStreak streak = _streaks.Record(e);
        if (streak.Count != FailureThreshold) return null;   // alert once, on the crossing

        TimeSpan took = e.Timestamp - streak.Started;
        return Raise(e, $"{e.User}, {streak.Count} failures in {took.TotalSeconds:0}s from {e.SourceIp}");
    }
}
```

The rule still calls `End` on a success. Without it, a member who mistypes four times, logs in, and later mistypes once more would reach five "in a row".

### Step 4: `SuccessAfterFailuresRule.cs`

```csharp
namespace Sentinel;

// The HIGH half of the old BruteForceRule: enough failures, then a success.
public sealed class SuccessAfterFailuresRule(int failureThreshold = BruteForceRule.DefaultThreshold) : DetectionRule
{
    private readonly FailureStreaks _streaks = new(BruteForceRule.Window);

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
            _streaks.Record(e);
            return null;
        }
        if (_streaks.End(e) is { } before && before.Count >= FailureThreshold)
            return Raise(e, $"{e.User}, {before.Count} failures then success from {e.SourceIp}{Where(e)}");
        return null;
    }

    // " (NL)" when the country is known, nothing at all when it isn't.
    private static string Where(AuthEvent e) => e.Country is { } country ? $" ({country})" : "";
}
```

### Step 5: `CredentialStuffingRule.cs`, join the family

Four changes: inherit from `DetectionRule`, give it a name and severity, rename `Inspect` to `Evaluate` with `override`, and let `Raise` build the alert.

```csharp
public sealed class CredentialStuffingRule : DetectionRule
```

```csharp
public override string Name => "Credential stuffing";
public override Severity Severity => Severity.Medium;
```

```csharp
public override Alert? Evaluate(AuthEvent e)
```

```csharp
return Raise(e, $"{e.SourceIp} tried {attempts.Users.Count} accounts in {took.TotalSeconds:0}s");
```

### Step 6: `RuleEngine.cs`

```csharp
namespace Sentinel;

// Runs every rule over every event. It only knows about DetectionRule, never about a specific rule.
public sealed class RuleEngine(IEnumerable<DetectionRule> rules)
{
    private readonly List<DetectionRule> _rules = [.. rules];

    // meaning: IReadOnlyList = callers can read the list but not add to it or remove from it.
    public IReadOnlyList<DetectionRule> Rules => _rules;

    public List<Alert> Run(IEnumerable<AuthEvent> events)
    {
        List<Alert> alerts = [];
        foreach (AuthEvent e in events)
        {
            foreach (DetectionRule rule in _rules)
            {
                // meaning: polymorphism. rule is a DetectionRule variable, but each object runs ITS OWN Evaluate.
                if (rule.Evaluate(e) is Alert alert)
                    alerts.Add(alert);
            }
        }
        return alerts;
    }
}
```

### Step 7: `Program.cs`

Replace the two rule variables and the alert part of the loop with the engine. The reports keep their own loop:

```csharp
// meaning: a List<DetectionRule> can hold any rule, because every rule IS a DetectionRule.
var engine = new RuleEngine(
[
    new BruteForceRule(threshold),
    new SuccessAfterFailuresRule(threshold),
    new CredentialStuffingRule(),
]);
List<Alert> alerts = engine.Run(events);
```

```csharp
foreach (AuthEvent e in events)
{
    // null becomes a label only here, at the very edge, where people read it.
    string method = e.Method ?? "(not logged)";
    byMethod[method] = byMethod.GetValueOrDefault(method) + 1;
    if (e.IsFailure)
    {
        string country = e.Country ?? "(unknown)";
        failuresByCountry[country] = failuresByCountry.GetValueOrDefault(country) + 1;
        LoginKey key = LoginKey.From(e);
        failuresByLogin[key] = failuresByLogin.GetValueOrDefault(key) + 1;
    }
}
```

And before the summary is printed, say which rules ran:

```csharp
Console.WriteLine("Rules:");
foreach (DetectionRule rule in engine.Rules)
    Console.WriteLine($"  {rule.Describe()}");
Console.WriteLine();
```

### Step 8: Run it

```text
$ dotnet run
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium)

15 events, 11 failures, 1 malformed lines skipped, 0 duplicates dropped
Covers 00:11:37

[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
```

The alerts are exactly the ones S5 produced, on `auth.log`, `evasion.log` and `portal.log` alike. That's what a good refactor looks like: the shape of the code changed completely, and the behaviour didn't change at all. Run all three logs before and after to check, and keep the outputs; in S18 they'll become automated tests.

## How it works

### One shape for every rule

`DetectionRule` mixes three kinds of members, and each says something different to whoever writes the next rule:

| Member | Kind | Tells a new rule |
|---|---|---|
| `Name`, `Severity`, `Evaluate` | `abstract` | "you **must** provide this" |
| `Describe()` | `virtual` | "there's a default; replace it if you have more to say" |
| `Raise(...)` | `protected`, not virtual | "use this; you can't change how it works" |

`Raise` is the quiet hero. Every alert goes through it, so a rule can't raise an alert with the wrong title or severity, and when alerts later get an ID or a rule version, it's one change in one place.

The compiler enforces the contract. Leave out `Severity` in a rule, or try to create the base class itself:

```text
error CS0534: 'CredentialStuffingRule' does not implement inherited abstract member 'DetectionRule.Severity.get'
error CS0144: Cannot create an instance of the abstract type or interface 'DetectionRule'
```

### Polymorphism in the engine

Inside `RuleEngine.Run`, `rule` is always a `DetectionRule` variable, yet each call to `rule.Evaluate(e)` runs the right rule's code: the **object's** class decides, not the variable's. (Pocket Quest's [L6 Part 2](/tracks/pocket-quest/l06-2-virtual-and-override) shows the same idea with characters.) That's why the engine never changes when rules are added: it doesn't know any rule by name.

This is often called the **open/closed principle**: the engine is *closed* for changes (nobody needs to edit it) but *open* for extension (anyone can add a rule). The only place that names specific rules is the list in `Program.cs`, which is exactly where a person decides which rules Harbor runs.

### Splitting the rule, sharing the streaks

S3's `BruteForceRule` answered two questions with one dictionary. Splitting it gives each question its own name, severity and threshold, and lets Harbor switch off the noisy MEDIUM rule without losing the HIGH one. Both still need streaks, and the shared part went into `FailureStreaks`, a **component** each rule owns, rather than into the base class. Not every rule tracks streaks (credential stuffing doesn't), so putting it in `DetectionRule` would push it onto rules that don't need it. Base classes hold what **every** subclass shares; components hold what **some** do.

### `sealed` rules

Each concrete rule is `sealed`. If someone wants a stricter brute-force rule, they should write a new rule (or configure the threshold), not inherit from `BruteForceRule` and depend on how its streaks work inside. Pocket Quest's [L6 Part 3](/tracks/pocket-quest/l06-3-sealed-and-design) explains why that inheritance is fragile.

> [!PITFALL]
> **Shared state between rules.** It's tempting to give the engine one `FailureStreaks` and pass it to both rules. Then `BruteForceRule` ends a streak on a success before `SuccessAfterFailuresRule` gets to read it, and the HIGH alert silently disappears, or not, depending on the order of the rules in the list. Rules that each own their state can run in any order, and can later run in parallel.

> [!PITFALL]
> **Forgetting `override`.** Writing `public Alert? Evaluate(AuthEvent e)` without `override` in a rule fails to compile here, because `Evaluate` is abstract and the class doesn't implement it. With a `virtual` method like `Describe()`, though, a missing `override` only gives warning CS0114, and the engine would quietly keep calling the base version. Treat that warning as an error.

> [!NOTE]
> Real detection systems work the same way. A Sentinel analytics rule, a Sigma rule or a Splunk correlation search each has a name, a severity, a description and a query, and an engine runs them all against incoming events. Writing your own shows why those fields exist.

> [!INTERVIEW]
> "How would you design a rule engine that's easy to extend?" Define what every rule has (a name, a severity, an evaluate method) in an abstract base class or interface; have the engine depend only on that; keep each rule's state inside the rule; register rules in one place; and refactor behind tests so adding rules never changes existing alerts. Mention trade-offs: per-event evaluation is simple but some rules need windows or joins, which later designs handle with shared, read-only context.

> [!CHALLENGE]
> 1. Write a `ScriptedClientRule` (LOW): when a user agent starts with `python-requests/`, `curl/`, `Go-http-client/` or `Hydra`, raise `Scripted client: <ip> logs in as <user> with <agent>`, once per IP. Add it to the list in `Program.cs`. Which other files did you have to change?
> 2. Change `RuleEngine.Run` so that one rule throwing an exception doesn't stop the others. Print the rule's name and the error to `Console.Error` and carry on. Why does that matter for a security tool?
> 3. Think about it: should the threshold be a constructor parameter (as now) or a property on `DetectionRule` that every rule has?

> [!CHECK]
> - What's the difference between the `abstract`, `virtual` and `protected` members of `DetectionRule`?
> - Why doesn't `RuleEngine` need to change when a new rule is added?
> - Why is the streak logic a component (`FailureStreaks`) rather than part of `DetectionRule`?
> - How do you know the refactor didn't change Sentinel's behaviour?

## Solution: a scripted-client rule

Try the challenge before reading this.

**1.** `ScriptedClientRule.cs`:

```csharp
using System.Net;

namespace Sentinel;

// Logins made by scripts and tools rather than browsers or Harbor's app. LOW on its own,
// but useful next to other alerts. Remember the user agent is written by the client.
public sealed class ScriptedClientRule : DetectionRule
{
    private static readonly string[] ScriptPrefixes = ["python-requests/", "curl/", "Go-http-client/", "Hydra"];

    private readonly HashSet<IPAddress> _reported = [];

    public override string Name => "Scripted client";
    public override Severity Severity => Severity.Low;

    public override Alert? Evaluate(AuthEvent e)
    {
        if (e.UserAgent is not { } agent) return null;   // no user agent: nothing to judge
        bool scripted = ScriptPrefixes.Any(prefix => agent.StartsWith(prefix, StringComparison.OrdinalIgnoreCase));
        if (!scripted || !_reported.Add(e.SourceIp)) return null;   // once per IP
        return Raise(e, $"{e.SourceIp} logs in as {e.User} with {agent}");
    }
}
```

and one line in `Program.cs`, in the list: `new ScriptedClientRule(),`. No other file changed, which is the whole point of the lesson. It doesn't override `Describe()`, so it uses the default.

```text
$ dotnet run -- data/portal.log
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium)
  Scripted client (Low)

12 events, 7 failures, 0 malformed lines skipped, 0 duplicates dropped
Covers 00:30:00

[LOW]    Scripted client: 203.0.113.99 logs in as hbrooks with python-requests/2.32
[MEDIUM] Brute force: hbrooks, 5 failures in 8s from 203.0.113.99
[HIGH]   Possible account takeover: hbrooks, 5 failures then success from 203.0.113.99 (NL)
```

On its own a LOW alert is noise, but next to a HIGH one for the same IP it tells the analyst the takeover was automated.

**2.** Wrap the call in the inner loop:

```csharp
try
{
    if (rule.Evaluate(e) is Alert alert)
        alerts.Add(alert);
}
catch (Exception ex)
{
    Console.Error.WriteLine($"Rule '{rule.Name}' failed on the event at {e.Timestamp:O}: {ex.Message}");
}
```

One buggy rule (or one event crafted to crash it) mustn't blind every other rule. It's the same reasoning as S2's "never crash on a bad line". S15 comes back to how to report these failures properly.

**3.** A constructor parameter. Not every rule has a threshold (the scripted-client rule doesn't), so a property on the base class would be meaningless for some rules: the same reasoning that kept the streaks out of `DetectionRule`.

## Checkpoint

S6 done: an abstract `DetectionRule` with `Name`, `Severity`, `Describe()`, `Evaluate()` and `Raise()`; `BruteForceRule` split into two sealed rules sharing a `FailureStreaks` component; `CredentialStuffingRule` in the family; and a `RuleEngine` that runs any list of rules. Next: **S7, Parsers and sinks as interfaces**, so Sentinel can read more than one log format and send alerts somewhere other than the console.
