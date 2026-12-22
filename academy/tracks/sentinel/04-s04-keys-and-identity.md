---
title: "S4: Keys, identity and value equality"
group: "Arc 1: Events and parsing"
summary: record struct keys like (User, Ip), and why equality decides whether grouping works.
---
## Why

Harbor's portal, like most login pages, ignores upper and lower case in user names: `jsmith`, `JSmith` and `JSMITH` all log in to the same account. An attacker who has read about brute-force detection uses that. Here's a night from Harbor's log, with three more problems mixed in. Save it as `data/evasion.log`:

```text
2026-11-15T02:00:01Z FAIL user=jsmith ip=203.0.113.45 method=password
2026-11-15T02:00:04Z FAIL user=JSmith ip=203.0.113.45 method=password
2026-11-15T02:00:07Z FAIL user=JSMITH ip=::ffff:203.0.113.45 method=password
2026-11-15T02:00:10Z FAIL user=jSmith ip=203.0.113.45 method=password
2026-11-15T02:00:13Z FAIL user=Jsmith ip=::ffff:203.0.113.45 method=password
2026-11-15T02:00:16Z OK user=JSmith ip=203.0.113.45 method=password
2026-11-15T02:05:00Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:09Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:21Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:00Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:09Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:21Z FAIL user=mgarcia ip=198.51.100.7 method=password
2026-11-15T02:05:30Z OK user=mgarcia ip=198.51.100.7 method=mfa
```

- `jsmith` is attacked again: five failures in twelve seconds and a success, but typed five different ways.
- Two of the attacker's lines come through a proxy that writes the IP the IPv6 way, `::ffff:203.0.113.45`. It's the same machine.
- `mgarcia` really did mistype a password three times, then logged in with MFA. But the log shipper sent those three lines **twice**.

Run S3's Sentinel on it (this lesson starts from the end of S3 **including its challenge**, so the threshold can be passed on the command line):

```text
$ dotnet run -- data/evasion.log
13 events, 11 failures, 0 malformed lines skipped

[MEDIUM] Brute force: mgarcia, 5 failures in 21s from 198.51.100.7
[HIGH]   Possible account takeover: mgarcia, 6 failures then success from 198.51.100.7
```

Exactly backwards: the real takeover is invisible, and an innocent member gets a HIGH alert. Both mistakes have the same root cause. Sentinel's idea of "the same" (the same user, the same IP, the same event) doesn't match the real world's. This lesson is about **equality**, and why every grouping, counting and de-duplication depends on it.

## Pseudocode

- When parsing, turn IPv4 addresses written the IPv6 way back into plain IPv4.
- Compare user names ignoring case in the brute-force rule.
- Drop exact duplicate events with a `HashSet<AuthEvent>`, and count them.
- Add a `LoginKey` record struct (user and IP) and report failures per key.

## Code

### Step 1: `AuthEvent.cs`, normalize the IP

In `TryParse`, in the `"ip"` case, after the `TryParse` line:

```csharp
case "ip":
    if (!IPAddress.TryParse(kv[1], out ip)) return false;   // a bad IP means a bad line
    // ::ffff:203.0.113.45 is the same machine as 203.0.113.45, written the IPv6 way.
    if (ip.IsIPv4MappedToIPv6) ip = ip.MapToIPv4();
    break;
```

### Step 2: `BruteForceRule.cs`, ignore case in user names

Give the dictionary a **comparer**:

```csharp
// meaning: StringComparer.OrdinalIgnoreCase = compare keys ignoring upper and lower case,
// so "JSmith" and "jsmith" find the same streak.
private readonly Dictionary<string, FailureStreak> _streaks = new(StringComparer.OrdinalIgnoreCase);
```

Nothing else in the rule changes.

### Step 3: `ScanSummary.cs`, count duplicates

```csharp
public int Duplicates { get; private set; }
```

```csharp
public void CountDuplicate() => Duplicates++;

public override string ToString() =>
    $"{Events} events, {Failures} failures, {Malformed} malformed lines skipped, {Duplicates} duplicates dropped";
```

### Step 4: `LoginKey.cs`, a key for "this user from this IP"

```csharp
using System.Net;

namespace Sentinel;

// meaning: record struct = a value type with value equality: two keys with the same
// user and IP are equal, and have the same hash code, so they find the same dictionary entry.
// meaning: readonly = none of its properties can change after it's created.
public readonly record struct LoginKey(string User, IPAddress Ip)
{
    // Replace the generated User property so the key always holds the lower-case form.
    public string User { get; } = User.ToLowerInvariant();

    public static LoginKey From(AuthEvent e) => new(e.User, e.SourceIp);

    public override string ToString() => $"{User}@{Ip}";
}
```

A positional record normally generates a property for each parameter. Declaring `User` yourself replaces the generated one, and `= User.ToLowerInvariant()` sets it from the parameter. Every `LoginKey` is lower-case from birth, so equality can stay simple.

### Step 5: `Program.cs`, drop duplicates and group by key

In the parsing loop:

```csharp
var summary = new ScanSummary();
List<AuthEvent> events = [];
// meaning: HashSet = a collection with no duplicates. Add returns false if an EQUAL item is already in.
// AuthEvent is a record, so "equal" means same time, outcome, user, IP and method.
HashSet<AuthEvent> seen = [];

foreach (string line in File.ReadLines(path))
{
    if (AuthEvent.TryParse(line, out AuthEvent? evt))
    {
        if (!seen.Add(evt))
        {
            summary.CountDuplicate();   // the same line shipped twice: one event, not two
            continue;
        }
        summary.Count(evt);
        events.Add(evt);
    }
    else
    {
        summary.CountMalformed();
    }
}
```

In the rule loop:

```csharp
var rule = new BruteForceRule(threshold);
List<Alert> alerts = [];
// meaning: a Dictionary keyed by a record struct: equal keys share one counter.
Dictionary<LoginKey, int> failuresByLogin = [];
foreach (AuthEvent e in events)
{
    if (rule.Inspect(e) is Alert alert)
        alerts.Add(alert);
    if (e.IsFailure)
    {
        LoginKey key = LoginKey.From(e);
        failuresByLogin[key] = failuresByLogin.GetValueOrDefault(key) + 1;
    }
}
```

And after the alerts are printed:

```csharp
Console.WriteLine("\nFailures by user and IP:");
foreach ((LoginKey key, int count) in failuresByLogin.OrderByDescending(pair => pair.Value))
    Console.WriteLine($"  {key,-28} {count}");
```

`GetValueOrDefault(key)` returns 0 for a key that isn't there yet, so the counting line works for the first failure and every one after. `foreach ((LoginKey key, int count) in …)` **deconstructs** each dictionary entry into its two parts.

### Step 6: Run it

```text
$ dotnet run -- data/evasion.log
10 events, 8 failures, 0 malformed lines skipped, 3 duplicates dropped

[MEDIUM] Brute force: Jsmith, 5 failures in 12s from 203.0.113.45
[HIGH]   Possible account takeover: JSmith, 5 failures then success from 203.0.113.45

Failures by user and IP:
  jsmith@203.0.113.45          5
  mgarcia@198.51.100.7         3
```

The takeover is caught, `mgarcia` is left alone, and the report shows five spellings and two IP formats collapsing into one key. `data/auth.log` gives the same two alerts as before, with the new report under them.

### Step 7: The equality lab

Copy `Program.cs` to `Program.bak`, replace `Program.cs` with this, run it once, then put your `Program.cs` back:

```csharp
using System.Globalization;
using System.Net;
using Sentinel;

var ip = IPAddress.Parse("203.0.113.45");

// 1. Record struct keys: equal values, equal keys.
var a = new LoginKey("JSmith", ip);
var b = new LoginKey("jsmith", IPAddress.Parse("203.0.113.45"));
Console.WriteLine($"LoginKey: {a == b}, same hash: {a.GetHashCode() == b.GetHashCode()}");

// 2. A plain class key: reference equality, so every key is different.
Dictionary<ClassKey, int> byClass = [];
Dictionary<LoginKey, int> byRecord = [];
Dictionary<(string User, IPAddress Ip), int> byTuple = [];
for (int i = 0; i < 3; i++)
{
    var classKey = new ClassKey("jsmith", IPAddress.Parse("203.0.113.45"));
    byClass[classKey] = byClass.GetValueOrDefault(classKey) + 1;
    var recordKey = new LoginKey("jsmith", IPAddress.Parse("203.0.113.45"));
    byRecord[recordKey] = byRecord.GetValueOrDefault(recordKey) + 1;
    var tupleKey = ("jsmith", IPAddress.Parse("203.0.113.45"));
    byTuple[tupleKey] = byTuple.GetValueOrDefault(tupleKey) + 1;
}
Console.WriteLine($"Entries after 3 failures: class {byClass.Count}, record struct {byRecord.Count}, tuple {byTuple.Count}");

// 3. IPAddress compares by value, but the IPv6 form of an IPv4 address isn't equal to it.
var mapped = IPAddress.Parse("::ffff:203.0.113.45");
Console.WriteLine($"{mapped} == {ip}? {mapped.Equals(ip)}; after MapToIPv4: {mapped.MapToIPv4().Equals(ip)}");

// 4. Case and culture.
Console.WriteLine($"Ordinal: {"JSmith" == "jsmith"}, OrdinalIgnoreCase: {string.Equals("JSmith", "jsmith", StringComparison.OrdinalIgnoreCase)}");
var turkish = new CultureInfo("tr-TR");
Console.WriteLine($"\"ADMIN\" lower-cased in Turkish: {"ADMIN".ToLower(turkish)}, invariant: {"ADMIN".ToLowerInvariant()}");

class ClassKey(string user, IPAddress ip)
{
    public string User { get; } = user;
    public IPAddress Ip { get; } = ip;
}
```

```text
LoginKey: True, same hash: True
Entries after 3 failures: class 3, record struct 1, tuple 1
::ffff:203.0.113.45 == 203.0.113.45? False; after MapToIPv4: True
Ordinal: False, OrdinalIgnoreCase: True
"ADMIN" lower-cased in Turkish: admın, invariant: admin
```

## How it works

### Grouping is only as good as equality

A `Dictionary` or `HashSet` decides "same key?" in two steps (Pocket Quest [L6 Part 3](/tracks/pocket-quest/l06-3-sealed-and-design) has the details): `GetHashCode()` picks a bucket, then `Equals` compares the items in it. Whatever those two methods consider equal **is** the grouping. The lab's second line shows the three choices:

| Key type | Equality | Three `jsmith`@`203.0.113.45` failures give |
|---|---|---|
| plain `class` | reference: the same object? | 3 entries of 1, so no threshold is ever reached |
| `record struct` | value: the same user and IP? | 1 entry of 3 |
| tuple `(string, IPAddress)` | value, element by element | 1 entry of 3 |

A class key fails silently: no error, no warning, just a rule that never fires. That's why keys should be records, record structs, tuples, or types like `string` and `IPAddress` that already compare by value.

### `record struct`

A `record struct` is a **value type** (Pocket Quest [L4](/tracks/pocket-quest/l04-value-vs-reference)) with the record treatment: generated `Equals`, `GetHashCode`, `==` and `ToString`. Adding `readonly` makes every property read-only. That suits keys well: they're small, they're compared constantly, and a key must never change while it's inside a dictionary.

Choose a `record struct` for small, short-lived values such as keys and coordinates, and a `record` (a class) for bigger values that get passed around, such as `AuthEvent`.

### Tuples as lightweight keys

`(string User, IPAddress Ip)` is a **tuple**: a value with named parts that compares element by element. It needs no new file, which makes it handy for a one-off grouping inside a method. Its limits: it has no name of its own in error messages and reports, no `ToString` you control, and no place to put rules like "always lower-case". When a key appears in more than one place, give it a type.

### Normalize, then compare

Each fix in this lesson is a **normalization**: turning the many ways of writing one thing into a single form, at the edge of the program.

| Data | Different spellings of the same thing | Normal form used here |
|---|---|---|
| IP address | `::ffff:203.0.113.45`, `203.0.113.45` | `MapToIPv4()` at parse time |
| user name | `JSmith`, `jsmith`, `JSMITH` | `OrdinalIgnoreCase` comparer, or `ToLowerInvariant()` in the key |
| event | the same line shipped twice | record equality in a `HashSet` |

Attackers look for exactly these gaps: anywhere two parts of a system disagree about what "the same" means. The portal thinks `JSmith` is `jsmith`; Sentinel has to agree with the portal, not with C#'s default.

> [!PITFALL]
> **`ToLower()` without a culture.** `ToLower()` and `ToUpper()` use the current machine's language rules. On a server set to Turkish, `"ADMIN".ToLower()` is `"admın"` with a dotless ı, so it no longer matches `"admin"`, as the lab shows. For identifiers, keys and anything machine-readable, use `ToLowerInvariant()` or an `Ordinal` comparison. Culture-aware comparisons are for text shown to people.

> [!PITFALL]
> **Changing a key after it's in a dictionary.** If a key were a class with a settable `User`, changing it after `Add` would leave the entry in the bucket for its **old** hash code, so the dictionary can't find it any more, even with the same object. `readonly record struct` makes that impossible.

> [!NOTE]
> A record's equality compares each member with **its** equality. `string` and `IPAddress` compare by value, so `AuthEvent` and `LoginKey` work. A record holding a `byte[]` or a `List<string>` would compare those by reference, and two "identical" records would be unequal.

> [!INTERVIEW]
> "Your rule groups failed logins by user name. How could an attacker evade it?" By varying the case if the login is case-insensitive, by using different representations of the same IP (IPv4-mapped IPv6), by spreading attempts across many IPs, or by going slower than the window. The defence is to normalize at the boundary so your notion of "the same" matches the system you protect, and to layer rules (per account, per IP, per account and IP).

> [!CHALLENGE]
> 1. Write a `CredentialStuffingRule`: one IP failing on 5 **different** accounts within 1 minute raises `[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s` (the line from S0). Count each account once, ignoring case, and alert only once per burst. Run both rules in `Program.cs`.
> 2. The alerts say `Jsmith` and `JSmith`: whatever the attacker typed last. Should they show the normalized `jsmith` instead? Argue both sides in two sentences each.
> 3. Delete the `public string User { get; } = …` line from `LoginKey` and run `data/evasion.log` again. What happens to the report, and why didn't the brute-force rule change?

> [!CHECK]
> - Why did S3's rule miss the attack in `evasion.log`?
> - What does a `HashSet<AuthEvent>` treat as a duplicate, and why does that depend on `AuthEvent` being a record?
> - Why would a plain class make a poor dictionary key here?
> - When is a tuple a good key, and when should it become a named type?

## Solution: credential stuffing

Try the challenge before reading this.

**1.** `CredentialStuffingRule.cs`:

```csharp
using System.Net;

namespace Sentinel;

// One IP failing on many DIFFERENT accounts in a short time: a list of stolen passwords being tried.
public sealed class CredentialStuffingRule
{
    public const int AccountThreshold = 5;
    public static readonly TimeSpan Window = TimeSpan.FromMinutes(1);

    private sealed class Attempts(DateTimeOffset started)
    {
        public DateTimeOffset Started { get; } = started;
        public HashSet<string> Users { get; } = new(StringComparer.OrdinalIgnoreCase);
        public bool Alerted { get; set; }
    }

    // IPAddress compares by value, so it works as a key as it is.
    private readonly Dictionary<IPAddress, Attempts> _byIp = [];

    public Alert? Inspect(AuthEvent e)
    {
        if (!e.IsFailure) return null;

        if (!_byIp.TryGetValue(e.SourceIp, out Attempts? attempts) || e.Timestamp - attempts.Started > Window)
        {
            attempts = new Attempts(e.Timestamp);
            _byIp[e.SourceIp] = attempts;
        }
        attempts.Users.Add(e.User);   // the same user twice doesn't count twice

        if (!attempts.Alerted && attempts.Users.Count == AccountThreshold)
        {
            attempts.Alerted = true;
            TimeSpan took = e.Timestamp - attempts.Started;
            return new Alert(Severity.Medium, "Credential stuffing",
                $"{e.SourceIp} tried {attempts.Users.Count} accounts in {took.TotalSeconds:0}s", e.Timestamp);
        }
        return null;
    }
}
```

In `Program.cs`, create it next to the brute-force rule (`var stuffing = new CredentialStuffingRule();`) and check it in the loop:

```csharp
if (stuffing.Inspect(e) is Alert stuffed)
    alerts.Add(stuffed);
```

```text
$ dotnet run
15 events, 11 failures, 1 malformed lines skipped, 0 duplicates dropped

[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
```

All three findings from S0 now appear. The `HashSet<string>` with an ignore-case comparer does the "different accounts" part: adding `JSmith` after `jsmith` changes nothing. `Alerted` stops a sixth or seventh account from raising the same alert again, the same reason S3 used `==`.

**2.** For the typed spelling: it's evidence, and five spellings in twelve seconds is itself a sign of a script probing for weaknesses. For the normal form: alerts get grouped and searched by account, and `JSmith` and `jsmith` would look like two victims. Many tools show both: the account in its normal form, and the raw value in the details.

**3.** The report splits into five lines, one per spelling, each with a count of 1. The positional record generates `User` straight from the parameter, so equality is case-sensitive again. The brute-force rule doesn't care because it never uses `LoginKey`: its dictionary has its own ignore-case comparer. Two different places, two different definitions of "the same user", which is exactly the kind of gap the lesson warns about. In a later lesson, the rules will share one normalized key.

## Checkpoint

S4 done: IPs normalized at the parser, case-insensitive user streaks, duplicates dropped with a `HashSet` of records, a `LoginKey` record struct, a failures-by-login report, and (if you did the challenge) a credential-stuffing rule. Next: **S5, Missing data**.
