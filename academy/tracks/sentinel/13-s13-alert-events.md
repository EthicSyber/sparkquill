---
title: "S13: Alert events"
group: "Arc 3: Analysis at scale"
summary: An AlertRaised event, listeners as lambdas, and holding back repeat alerts.
---
## Why

Two things about how Sentinel handles alerts don't scale.

**Alerts wait for the end.** `RuleEngine.Run` collects every alert in a list and hands it back when the whole log is done. For a file that's fine. In S17 Sentinel will follow a live log that never ends, and an alert at 03:12 must reach someone at 03:12, not "when the log finishes".

**Repeats bury the signal.** On S11's day log, one credential-stuffing attack at 14:05 produces six identical alerts:

```text
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
```

Analysts call this **alert fatigue**: when most alerts are repeats, people stop reading them, including the one that matters.

C# **events** fix the first problem: the engine announces each alert the moment it's raised, to whoever subscribed, without knowing who they are. A small **de-duplicator** sits between the engine and the sinks and fixes the second.

## Pseudocode

- `Alert` gains an optional `Subject` (the user or address it's about); rules pass it to `Raise`.
- `RuleEngine` gets `event EventHandler<Alert>? AlertRaised` and raises it for each alert. `Run` returns only a count.
- `AlertDeduplicator.OnAlert` listens to the engine. The first alert for a (title, subject) pair passes; repeats within 15 minutes are counted and held back. What passes is raised again as `AlertPassed`.
- `Program` subscribes the sinks, a list and a HIGH counter to `AlertPassed`, as short lambdas.

## Code

This lesson starts from the end of S12, including its challenge.

### Step 1: a subject on every alert

In `Alert.cs`, after the `ITimestamped.Timestamp` line:

```csharp
    // Who or what the alert is about (a user, an address), used to spot repeats. Never printed as is.
    // null = this alert is never merged with another one.
    public string? Subject { get; init; }
```

In `DetectionRule.cs`, `Raise` takes it:

```csharp
    // `subject` says what the alert is about, so repeats can be recognized (S13).
    protected Alert Raise(AuthEvent e, string detail, string? subject = null) =>
        new(Severity, Name, detail, e.Timestamp) { Subject = subject };
```

Then each rule says what its alerts are about, as the last argument to `Raise`:

- `BruteForceRule` and `SuccessAfterFailuresRule`: `subject: e.User.ToLowerInvariant()`
- `CredentialStuffingRule` and `ScriptedClientRule`: `subject: e.SourceIp.ToString()`
- `BlocklistRule`: nothing. Every successful login from a hostile address matters on its own, so those alerts are never merged.

### Step 2: `RuleEngine.cs`

```csharp
namespace Sentinel;

// Runs every rule over every event. It only knows about DetectionRule, never about a specific rule,
// and it doesn't know who listens to its alerts either.
public sealed class RuleEngine(IEnumerable<DetectionRule> rules)
{
    private readonly List<DetectionRule> _rules = [.. rules];

    // meaning: IReadOnlyList = callers can read the list but not add to it or remove from it.
    public IReadOnlyList<DetectionRule> Rules => _rules;

    // meaning: event = a list of methods to call when something happens. Other code subscribes with +=
    // and unsubscribes with -=; only this class can raise it.
    // meaning: EventHandler<Alert> = handlers look like  void Handler(object? sender, Alert alert).
    public event EventHandler<Alert>? AlertRaised;

    // Runs the rules and returns how many alerts were raised. The alerts themselves go to subscribers.
    public int Run(IEnumerable<AuthEvent> events)
    {
        int raised = 0;
        foreach (AuthEvent e in events)
        {
            foreach (DetectionRule rule in _rules)
            {
                Alert? alert;
                try
                {
                    alert = rule.Evaluate(e);
                }
                catch (Exception ex)
                {
                    Console.Error.WriteLine($"Rule '{rule.Name}' failed on the event at {e.Timestamp:O}: {ex.Message}");
                    continue;
                }
                if (alert is null) continue;
                raised++;
                // meaning: ?.Invoke = call the handlers, or do nothing if nobody has subscribed (the event is null).
                AlertRaised?.Invoke(this, alert);
            }
        }
        return raised;
    }
}
```

### Step 3: `AlertDeduplicator.cs`

```csharp
namespace Sentinel;

// Alert fatigue: the same alert about the same subject, again and again, until people stop reading.
// This passes the first alert on and holds back repeats for a cooldown, counting what it held back.
public sealed class AlertDeduplicator(TimeSpan cooldown)
{
    // When each (title, subject) last got through.
    private readonly Dictionary<(string Title, string Subject), DateTimeOffset> _lastPassed = [];

    // How many repeats were held back, per (title, subject).
    private readonly Dictionary<(string Title, string Subject), int> _suppressed = [];

    public TimeSpan Cooldown { get; } = cooldown;

    // Raised for every alert that gets through. Sinks subscribe here instead of to the engine.
    public event EventHandler<Alert>? AlertPassed;

    public IReadOnlyDictionary<(string Title, string Subject), int> Suppressed => _suppressed;

    // An event handler: its shape matches EventHandler<Alert>, so it can subscribe to RuleEngine.AlertRaised.
    public void OnAlert(object? sender, Alert alert)
    {
        if (alert.Subject is null)
        {
            AlertPassed?.Invoke(this, alert);   // no subject: never merged
            return;
        }

        var key = (alert.Title, alert.Subject);
        if (_lastPassed.TryGetValue(key, out DateTimeOffset last) && alert.At - last < Cooldown)
        {
            _suppressed[key] = _suppressed.GetValueOrDefault(key) + 1;
            return;
        }
        _lastPassed[key] = alert.At;
        AlertPassed?.Invoke(this, alert);
    }
}
```

### Step 4: `Program.cs`

Delete `List<Alert> alerts = engine.Run(forRules);`. Then replace the block that writes alerts to the sinks (from `List<IAlertSink> sinks` down to the start of the busiest-15-minutes code) with:

```csharp
// Wire up who hears about alerts: engine -> de-duplicator -> sinks and listeners.
var dedup = new AlertDeduplicator(TimeSpan.FromMinutes(15));
// meaning: += subscribes a handler. OnAlert is a method with the right shape, so it can be passed by name.
engine.AlertRaised += dedup.OnAlert;

List<IAlertSink> sinks = [new ConsoleAlertSink()];
if (alertFile is not null)
    sinks.Add(new SeverityFilterSink(new FileAlertSink(alertFile), Severity.High));
foreach (IAlertSink sink in sinks)
{
    // meaning: a lambda as a handler. (_, alert) are the sender (ignored) and the alert.
    // The lambda uses `sink` from the loop around it: it CAPTURES it (a closure), so each handler
    // remembers its own sink.
    dedup.AlertPassed += (_, alert) => sink.Write(alert);
}

// More listeners, each a few lines: they share nothing with the rules or the sinks.
List<Alert> alerts = [];
dedup.AlertPassed += (_, alert) => alerts.Add(alert);   // keep what got through, for the reports below
int highs = 0;
dedup.AlertPassed += (_, alert) =>
{
    if (alert.Severity == Severity.High) highs++;   // the closure changes `highs` out here
};

int raised = engine.Run(forRules);

foreach (IAlertSink sink in sinks)
    sink.Flush();   // the console sink uses the empty default
if (alerts.Count == 0)
    Console.WriteLine("No alerts.");
int held = raised - alerts.Count;
if (held > 0)
{
    Console.WriteLine($"{held} repeat(s) held back (same alert, same subject, within {dedup.Cooldown.TotalMinutes:0} minutes):");
    foreach (((string title, string subject), int count) in dedup.Suppressed)
        Console.WriteLine($"  {title}: {subject.Redacted} x{count}");
}
if (highs > 0)
    Console.WriteLine($"{highs} HIGH alert(s): look at these first.");

```

The rest of `Program.cs` (the busiest 15 minutes, the reports and `return alerts.Count > 0 ? 2 : 0;`) keeps working, because `alerts` still exists: it's now filled by a listener.

### Step 5: Run it

```text
$ dotnet run -- data/day.log
...
[MEDIUM] Brute force: c0420, 5 failures in 16s from 198.51.100.251
[HIGH]   Possible account takeover: c0420, 8 failures then success from 198.51.100.251 (US)
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[HIGH]   Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist
5 repeat(s) held back (same alert, same subject, within 15 minutes):
  Credential stuffing: 192.0.2.250 x5
2 HIGH alert(s): look at these first.
Busiest 15 minutes: 2 alerts, up to 03:12:40
```

One credential-stuffing alert instead of six, with the five repeats accounted for rather than silently dropped. Every earlier sample log gives the same alerts as before, since none of them repeats.

## How it works

### Events

An event is a list of methods to call. `engine.AlertRaised += dedup.OnAlert;` adds one; `-=` removes it. When the engine calls `AlertRaised?.Invoke(this, alert)`, every subscribed method runs, in the order they subscribed, before `Invoke` returns. The `?.` matters: an event with no subscribers is `null`.

The engine now knows nothing about consoles, files, de-duplication or counting. Each of those subscribed itself. That's the same "depend on the contract, not the details" idea as S7's sinks, pointed the other way: instead of the engine calling sinks it was given, anything can listen.

`event` also protects the list. From outside `RuleEngine`, code can only `+=` and `-=`; it can't raise the event, and it can't wipe everyone else's subscriptions with `=`.

### Lambdas and closures

`(_, alert) => sink.Write(alert)` is a whole handler in one line: `_` ignores the sender, and `alert` is the alert. The lambda uses `sink`, a variable from **outside** it, and keeps hold of it for as long as the handler lives. That's a **closure**. Each pass of the `foreach` gets its own `sink`, so the console handler writes to the console and the file handler to the file.

The HIGH counter goes further: `highs++` inside the lambda changes the `highs` variable in `Program`, after the lambda was created. A closure captures the **variable**, not a copy of its value (the same rule that made S12's `minimum` surprise).

### De-duplication, carefully

- The key is (title, subject), not the detail text. "tried 5 accounts in 8s" and "tried 6 accounts in 9s" are the same story.
- The cooldown runs from the last alert that **got through**, not the last repeat. A steady attack produces one alert every 15 minutes, a heartbeat that says "still going", instead of one at the start and then silence.
- Held-back alerts are **counted and reported**. Silently discarding alerts is how incidents get missed; "x5" tells the analyst it was a sustained attack, not a blip.
- Alerts with no subject are never merged. Making that the default for new rules is the safe direction.

> [!PITFALL]
> **`for` loops and closures.** A `foreach` gives each pass its own variable, but a `for` loop has **one** `i` shared by every pass:
>
> ```csharp
> string[] names = ["console", "file", "chat"];
> List<Action> handlers = [];
> for (int i = 0; i < names.Length; i++)
>     handlers.Add(() => Console.WriteLine($"for:     i = {i}"));
> foreach (string name in names)
>     handlers.Add(() => Console.WriteLine($"foreach: name = {name}"));
> foreach (Action handler in handlers)
>     handler();
> ```
>
> ```text
> for:     i = 3
> for:     i = 3
> for:     i = 3
> foreach: name = console
> foreach: name = file
> foreach: name = chat
> ```
>
> By the time the handlers run, the loop has finished and `i` is 3 (and `names[i]` would crash). Copy the value into a variable declared inside the loop body, or use `foreach`.

> [!PITFALL]
> **Subscriptions keep things alive.** An event holds a reference to every handler, and a lambda holds every variable it captured. A short-lived object that subscribes to a long-lived one (a web request subscribing to a service's event, say) is never freed unless it unsubscribes. In a scan that ends, it doesn't matter; in S17's long-running tail, it will.

> [!NOTE]
> The de-duplicator's `_lastPassed` dictionary only grows, one entry per alerting subject. That's far slower than S11's per-event state, but a service running for months should still drop entries older than the cooldown, exactly like `KeyedWindows.Prune`.

> [!INTERVIEW]
> "How would you reduce alert fatigue without missing real attacks?" Group alerts by rule and entity (user, host, source address) and suppress repeats within a cooldown while counting them; let a sustained attack re-alert periodically; never merge alert types where each occurrence matters (for example, a login from a known-bad address); report suppression counts so nothing disappears silently; and tune noisy rules or their inputs (allowlists, thresholds) rather than relying on suppression alone.

> [!CHALLENGE]
> 1. Add a listener that always throws, as a broken chat integration would: `dedup.AlertPassed += (_, alert) => throw new IOException("chat server unreachable");`, subscribed **before** the sinks. What happens to the scan? Change `AlertDeduplicator` so one failing listener is reported and the rest still run.
> 2. Page the on-call analyst on the first HIGH alert of a scan, and only the first: a handler that prints `>>> Paging on-call: ...` and then unsubscribes itself.
> 3. Think about it: why does the de-duplicator sit between the engine and the sinks, instead of inside each rule?

> [!CHECK]
> - What can code outside `RuleEngine` do with `AlertRaised`, and what can't it do?
> - What does it mean that a lambda "captures" `highs`?
> - Why is the de-duplication key (title, subject) and not the whole alert?
> - Why are held-back repeats counted and printed?

## Solution: safe publishing and a one-shot pager

Try the challenge before reading this.

**1.** The whole scan dies on the first alert:

```text
Unhandled exception. System.IO.IOException: chat server unreachable
   at Program.<>c.<<Main>$>b__0_5(Object _, Alert alert)
   at Sentinel.AlertDeduplicator.OnAlert(Object sender, Alert alert)
   at Sentinel.RuleEngine.Run(IEnumerable`1 events)
   ...
```

`Invoke` calls the handlers one after another, and an exception in one stops the rest **and** travels back through `OnAlert` and `Run`. The console sink never printed anything. A broken chat integration has switched off detection entirely.

The fix: call each handler separately. In `AlertDeduplicator`, replace both `AlertPassed?.Invoke(this, alert);` lines with `Publish(alert);` and add:

```csharp
    // Calls every listener in turn. One that throws is reported and skipped; the others still run.
    private void Publish(Alert alert)
    {
        if (AlertPassed is null) return;
        // meaning: GetInvocationList = the separate handlers behind the event, in the order they subscribed.
        foreach (EventHandler<Alert> handler in AlertPassed.GetInvocationList().Cast<EventHandler<Alert>>())
        {
            try
            {
                handler(this, alert);
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"An alert listener failed on '{alert.Title}': {ex.Message}");
            }
        }
    }
```

```text
An alert listener failed on 'Brute force': chat server unreachable
[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
An alert listener failed on 'Possible account takeover': chat server unreachable
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
...
```

Same idea as S6's `try`/`catch` around each rule: one broken part must not take the others down.

**2.** A handler that removes itself needs a name for itself, so it's stored in a variable first:

```csharp
EventHandler<Alert>? page = null;
page = (_, alert) =>
{
    if (alert.Severity != Severity.High) return;
    Console.WriteLine($">>> Paging on-call: {alert.Title}");
    dedup.AlertPassed -= page;   // meaning: -= unsubscribes. Once per scan is enough.
};
dedup.AlertPassed += page;
```

```text
[MEDIUM] Brute force: c0420, 5 failures in 16s from 198.51.100.251
[HIGH]   Possible account takeover: c0420, 8 failures then success from 198.51.100.251 (US)
>>> Paging on-call: Possible account takeover
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[HIGH]   Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist
```

`page` is declared as `null` first because a lambda can't refer to a variable that's still being declared. Unsubscribing from inside a handler is safe: `GetInvocationList` (and `Invoke`) work from a snapshot of the list taken before the first handler ran.

**3.** Repeats are a property of the **stream of alerts**, not of one rule. In the de-duplicator, every rule (including ones written next year) gets the same policy, one cooldown setting controls it, and the suppression counts are in one place. Each rule doing its own would mean five slightly different implementations, as S10's copy-pasted `::ffff:` handling showed. (Rules still do their own *local* "once per run" work, like the `Clear` in S9, because that's about how the rule counts, not how alerts are delivered.)

## Checkpoint

S13 done: alerts as an event, listeners as lambdas and closures, a de-duplicator that holds back and counts repeats, and (with the challenge) listeners that can fail or unsubscribe without breaking the scan. Next: **S14, Streaming big logs**.
