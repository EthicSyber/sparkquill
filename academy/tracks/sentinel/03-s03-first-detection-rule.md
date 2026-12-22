---
title: "S3: The first detection rule"
group: "Arc 1: Events and parsing"
summary: Loops, counters and const thresholds: detect brute force against one account.
decks: [pentest-plus]
labs: [linux-incident-triage]
---
## Why

Sentinel can now read Harbor's log without crashing, but it doesn't **notice** anything yet. Look at the first six lines of `data/auth.log` again: five failed logins for `jsmith` in fourteen seconds, then a success, all from one IP. That's what a password-guessing attack looks like when it works. An analyst spots it at a glance; this lesson teaches Sentinel to spot it too.

This is Sentinel's first **detection rule**: a piece of code that looks at events one at a time, remembers what it needs, and raises an **alert** when a pattern appears.

## Pseudocode

- Collect the parsed events into a list, and put them in time order.
- For each user, keep a **streak**: how many failures in a row, and when the streak started.
- On a failure: start a new streak if there's none (or the old one is too old), then count it. When the count reaches 5, raise a MEDIUM "Brute force" alert.
- On a success: if the user's streak had 5 or more failures within the last 10 minutes, raise a HIGH "Possible account takeover" alert. Either way, the streak ends.
- Print the summary and the alerts. Exit with code 2 when there are alerts.

## Code

### Step 1: `Alert.cs`

```csharp
namespace Sentinel;

public enum Severity { Low, Medium, High }

// An alert is a fact too ("at 08:01:40 we saw this"), so it's a record.
public record Alert(Severity Severity, string Title, string Detail, DateTimeOffset At)
{
    // [HIGH]   Possible account takeover: jsmith, ...
    public override string ToString() =>
        $"{$"[{Severity.ToString().ToUpperInvariant()}]",-9}{Title}: {Detail}";
}
```

The `ToString` pads the `[HIGH]` or `[MEDIUM]` tag to 9 characters so the titles line up, the same `,-9` trick S2 used for columns.

### Step 2: `FailureStreak.cs`

```csharp
namespace Sentinel;

// One user's run of failures. A class: it changes as failures arrive.
public sealed class FailureStreak(DateTimeOffset started)
{
    public DateTimeOffset Started { get; } = started;
    public int Count { get; private set; }

    public void Add() => Count++;
}
```

`(DateTimeOffset started)` after the class name is a **primary constructor**: the parameter is available to the whole class, and `Started { get; } = started;` keeps it in a property.

### Step 3: `BruteForceRule.cs`

```csharp
namespace Sentinel;

public sealed class BruteForceRule
{
    // meaning: const = a value fixed when the program is compiled. Only numbers, bool, char and string can be const.
    public const int FailureThreshold = 5;

    // meaning: static readonly = set once, when the program starts. TimeSpan can't be const, so it's this instead.
    public static readonly TimeSpan Window = TimeSpan.FromMinutes(10);

    // meaning: Dictionary<TKey, TValue> = look up a value by its key. Here: user name → that user's current streak.
    private readonly Dictionary<string, FailureStreak> _streaks = [];

    // Look at one event. Returns an alert, or null when there's nothing to report.
    public Alert? Inspect(AuthEvent e)
    {
        if (e.IsFailure)
        {
            // Start a new streak if this user has none, or if their last one began too long ago.
            if (!_streaks.TryGetValue(e.User, out FailureStreak? streak) || e.Timestamp - streak.Started > Window)
            {
                streak = new FailureStreak(e.Timestamp);
                _streaks[e.User] = streak;
            }
            streak.Add();

            // == and not >=: alert once, when the streak reaches the threshold, not on every failure after it.
            if (streak.Count == FailureThreshold)
            {
                TimeSpan took = e.Timestamp - streak.Started;
                return new Alert(Severity.Medium, "Brute force",
                    $"{e.User}, {streak.Count} failures in {took.TotalSeconds:0}s from {e.SourceIp}", e.Timestamp);
            }
            return null;
        }

        // A success ends the streak. If it was long enough and recent enough, the attacker may be in.
        // meaning: Remove(key, out value) = take the entry out and hand it back, in one step.
        if (_streaks.Remove(e.User, out FailureStreak? before)
            && before.Count >= FailureThreshold
            && e.Timestamp - before.Started <= Window)
        {
            return new Alert(Severity.High, "Possible account takeover",
                $"{e.User}, {before.Count} failures then success from {e.SourceIp}", e.Timestamp);
        }
        return null;
    }
}
```

### Step 4: `Program.cs`

The parsing loop stays as in S2, but instead of printing each event it keeps them in a list. Then the rule runs over the list:

```csharp
using Sentinel;

string path = args.Length > 0 ? args[0] : "data/auth.log";

if (!File.Exists(path))
{
    Console.Error.WriteLine($"Log file not found: {path}");
    return 1;
}

var summary = new ScanSummary();
List<AuthEvent> events = [];

foreach (string line in File.ReadLines(path))
{
    if (AuthEvent.TryParse(line, out AuthEvent? evt))
    {
        summary.Count(evt);
        events.Add(evt);
    }
    else
    {
        summary.CountMalformed();
    }
}

// Rules read events in time order. Logs are usually in order already, but merged or
// replayed logs aren't. meaning: OrderBy keeps events with equal timestamps in file order.
events = [.. events.OrderBy(e => e.Timestamp)];

var rule = new BruteForceRule();
List<Alert> alerts = [];
foreach (AuthEvent e in events)
{
    if (rule.Inspect(e) is Alert alert)
        alerts.Add(alert);
}

Console.WriteLine(summary);
Console.WriteLine();
foreach (Alert alert in alerts)
    Console.WriteLine(alert);
if (alerts.Count == 0)
    Console.WriteLine("No alerts.");

// Exit code 2 = "ran fine, found something": scripts can tell that apart from 0 (clean) and 1 (failed).
return alerts.Count > 0 ? 2 : 0;
```

Run it:

```text
$ dotnet run
15 events, 11 failures, 1 malformed lines skipped

[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45
$ echo $?
2
```

(On Windows PowerShell, the exit code is in `$LASTEXITCODE` instead of `$?`.)

### Step 5: Trace it

To see the rule think, change the loop for one run so it prints a line per event:

```csharp
foreach (AuthEvent e in events)
{
    Alert? alert = rule.Inspect(e);
    Console.WriteLine($"{e.Timestamp:HH:mm:ss} {(e.IsFailure ? "FAIL" : "OK"),-4} {e.User,-8} → {alert?.Title ?? "-"}");
    if (alert is not null)
        alerts.Add(alert);
}
```

```text
08:01:22 FAIL jsmith   → -
08:01:25 FAIL jsmith   → -
08:01:29 FAIL jsmith   → -
08:01:33 FAIL jsmith   → -
08:01:36 FAIL jsmith   → Brute force
08:01:40 OK   jsmith   → Possible account takeover
08:03:10 OK   mgarcia  → -
08:04:02 FAIL alee     → -
08:04:03 FAIL bkhan    → -
08:04:03 FAIL cwong    → -
08:04:04 FAIL dpatel   → -
08:04:05 FAIL eolsen   → -
08:10:00 OK   tnguyen  → -
08:12:44 FAIL tnguyen  → -
08:12:59 OK   tnguyen  → -
```

Then put the loop back. Two things to notice: `tnguyen`'s typo (one failure, then success) correctly raises nothing, and the five failures from `192.0.2.200` raise nothing either, because each one is a **different** user with a streak of one. That's credential stuffing, and this rule is blind to it by design. One rule, one pattern.

## How it works

### The rule's memory

A detection rule sees one event at a time, so anything it needs to remember between events must live in a field. Here that's `_streaks`, a dictionary from user name to that user's current `FailureStreak`. This is the state for jsmith as the trace runs:

| Event | `_streaks["jsmith"]` after it | Alert |
|---|---|---|
| 08:01:22 FAIL | started 08:01:22, count 1 | |
| 08:01:25 FAIL | count 2 | |
| 08:01:29 FAIL | count 3 | |
| 08:01:33 FAIL | count 4 | |
| 08:01:36 FAIL | count 5 | MEDIUM: count reached the threshold |
| 08:01:40 OK | removed | HIGH: 5 failures, 18 seconds ago at most |

`TryGetValue` asks "is there an entry for this key?" and hands it back through `out` in one step, the same Try pattern you wrote in S2. Indexing with `_streaks[e.User] = streak` adds the entry or replaces it. S11 covers dictionaries properly; this is all S3 needs.

### `const` and `static readonly`

Both mean "this never changes", but at different times:

| | `const` | `static readonly` |
|---|---|---|
| Fixed when | the program is **compiled** | the program **starts** |
| Allowed types | numbers, `bool`, `char`, `string`, enums | any type |
| Example | `FailureThreshold = 5` | `Window = TimeSpan.FromMinutes(10)` |

`TimeSpan.FromMinutes(10)` is a method call, and the compiler can't run code, so `Window` has to be `static readonly`. One more difference matters later: other projects that use a `const` copy its **value** into their own compiled code, so changing a public `const` means rebuilding everything that uses it. For values that might change, prefer `static readonly` or a setting.

### Time arithmetic with `DateTimeOffset` and `TimeSpan`

Subtracting two `DateTimeOffset` values gives a `TimeSpan`: `e.Timestamp - streak.Started`. You can compare it with another `TimeSpan` (`> Window`) and read it in any unit (`.TotalSeconds`). Because S1 chose `DateTimeOffset`, the subtraction is right even when two servers log in different time zones.

### Thresholds are a business decision

Why 5, and why 10 minutes? There's no correct answer in the code. Each choice trades one kind of mistake for another:

| Change | Catches more | But |
|---|---|---|
| Lower threshold (3) | quicker, smaller attacks | members who mistype their password three times get flagged |
| Higher threshold (10) | fewer false alarms | an attacker with a short list of likely passwords is never seen |
| Shorter window (1 minute) | only fast, noisy attacks | slow attacks pass underneath |
| Longer window (1 day) | slow attacks too | a member's failures from Monday join Tuesday's |

A **false positive** costs analyst time, and too many of them teach the team to ignore alerts. A **false negative** costs whatever the attacker does next: for Harbor, a member's savings. Only the business can weigh those, so a good detection engineer puts the numbers in one obvious place, explains the trade-off, and lets the people who own the risk choose. Harbor's account lockout policy (if the portal locks after 5 failures) is part of the same decision.

> [!PITFALL]
> **`>=` instead of `==` for the alert.** `if (streak.Count >= FailureThreshold)` raises a new MEDIUM alert on the 5th, 6th, 7th... failure. An attacker making 500 guesses produces 496 alerts, and the analyst drowns. Alert on the crossing, not on every event above the line.

> [!PITFALL]
> **Assuming the log is in order.** Without the `OrderBy`, a merged log where the success line comes before the failures would make the rule see the success first, end a streak that doesn't exist yet, and miss the takeover. Sort first, or check the order and complain.

> [!NOTE]
> A detection rule raises an **alert** when a pattern of events appears; it doesn't block anything. Blocking is a separate decision (it can lock out real members), usually made by people or by a system built for it. Sentinel's job is to make sure someone **knows**.

> [!INTERVIEW]
> "How would you detect brute-force logins?" Count failures per account in a time window and alert when they cross a threshold, then raise the severity when a success follows. Mention the trade-offs: thresholds cause false positives or negatives, slow attacks stay under a fixed window, and credential stuffing (one failure each on many accounts) needs a separate per-IP rule. Bonus: alert once per crossing, and sort by time.

> [!CHALLENGE]
> 1. Make the threshold configurable: `dotnet run -- data/auth.log 3` should use 3. Keep 5 as the default. Reject `0`, negative numbers and words with a clear message and exit code 1.
> 2. Run it with a threshold of 3, then 1. Which alerts appear, and which of them would waste an analyst's time?
> 3. Save the lines below as `data/slow.log`: an attacker trying one password every three minutes. Does Sentinel raise anything? Why not, and what would you change?
>
> ```text
> 2026-11-14T01:00:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:03:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:06:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:09:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:12:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:15:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:18:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:21:00Z FAIL user=mgarcia ip=203.0.113.80 method=password
> 2026-11-14T01:24:00Z OK user=mgarcia ip=203.0.113.80 method=password
> ```

> [!CHECK]
> - Why does the rule keep a dictionary of streaks rather than one counter?
> - Why can `FailureThreshold` be `const` but `Window` can't?
> - Why does the alert test use `==` rather than `>=`?
> - Who should decide the threshold, and what does each kind of mistake cost Harbor?

## Solution: a configurable threshold

Try the challenge before reading this.

**1.** The threshold becomes a constructor parameter with the old value as its default. `BruteForceRule.cs`:

```csharp
public sealed class BruteForceRule(int failureThreshold = BruteForceRule.DefaultThreshold)
{
    public const int DefaultThreshold = 5;

    public int FailureThreshold { get; } = failureThreshold >= 1
        ? failureThreshold
        : throw new ArgumentOutOfRangeException(nameof(failureThreshold), "The threshold must be at least 1.");
```

The rest of the class is unchanged: it already says `FailureThreshold` everywhere. In `Program.cs`, after `path`:

```csharp
int threshold = BruteForceRule.DefaultThreshold;
if (args.Length > 1 && (!int.TryParse(args[1], out threshold) || threshold < 1))
{
    Console.Error.WriteLine($"The threshold must be a whole number from 1 up, not '{args[1]}'.");
    return 1;
}
```

and `var rule = new BruteForceRule(threshold);`. The rule still checks the value itself, because a rule that someone else creates in code shouldn't depend on `Program` having checked it.

**2.** With 3, the same two alerts appear, just earlier (`jsmith, 3 failures in 7s`). With 1:

```text
$ dotnet run -- data/auth.log 1
15 events, 11 failures, 1 malformed lines skipped

[MEDIUM] Brute force: jsmith, 1 failures in 0s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45
[MEDIUM] Brute force: alee, 1 failures in 0s from 192.0.2.200
[MEDIUM] Brute force: bkhan, 1 failures in 0s from 192.0.2.200
[MEDIUM] Brute force: cwong, 1 failures in 0s from 192.0.2.200
[MEDIUM] Brute force: dpatel, 1 failures in 0s from 192.0.2.200
[MEDIUM] Brute force: eolsen, 1 failures in 0s from 192.0.2.200
[MEDIUM] Brute force: tnguyen, 1 failures in 0s from 198.51.100.22
[HIGH]   Possible account takeover: tnguyen, 1 failures then success from 198.51.100.22
$ dotnet run -- data/auth.log 0
The threshold must be a whole number from 1 up, not '0'.
```

Every single typo is now "brute force", and `tnguyen` is a HIGH "account takeover". An analyst would stop trusting Sentinel within a day. The credential-stuffing lines do show up, but only by accident, as five unrelated alerts.

**3.** Nothing:

```text
$ dotnet run -- data/slow.log
9 events, 8 failures, 0 malformed lines skipped

No alerts.
```

Every streak starts at its first failure and lasts 10 minutes, so the attacker's guesses at 01:00 to 01:09 make a streak of 4, and the ones from 01:12 start a new streak of 4. Eight guesses and a success, all invisible. Longer windows help but bring back old failures from real members. The better tool is a window that **slides** with each event, counting "the failures in the last 30 minutes" at every moment; S9 builds one. Slow, patient attackers are a reminder that every rule has a blind spot, so you layer rules, and write down what each one can't see.

## Checkpoint

S3 done: an `Alert` record, a `BruteForceRule` with a per-user dictionary of streaks, MEDIUM and HIGH alerts, time-ordered events, and an exit code scripts can use. Next: **S4, Keys, identity and value equality**, where an attacker types `JSmith` instead of `jsmith` and walks straight past this rule.
