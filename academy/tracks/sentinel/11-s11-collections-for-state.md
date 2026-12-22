---
title: "S11: Collections for detection state"
group: "Arc 3: Analysis at scale"
summary: Dictionary per-IP stats, HashSet allow/block lists, and keeping memory in check.
---
## Why

So far Sentinel has read logs of a dozen lines. Harbor's portal writes about 60,000 a day. This lesson makes a realistic day of logs, runs Sentinel on it, and fixes what goes wrong:

- **Noise.** Harbor's uptime monitor logs in every minute with an old password. Every 5 failures is a brute-force alert: 288 of them a day, burying the one real attack.
- **A missed signal.** The threat-intelligence team keeps a list of known hostile addresses. A *successful* login from one of them is an emergency, and nothing checks for it.
- **Memory.** Every user and IP a rule has ever seen keeps its window until the program ends. For one day that's fine. For a week, or for an attacker who deliberately spreads attempts over thousands of addresses, it isn't.

Each fix is a choice of collection: a `HashSet` for lists, a `Dictionary` for per-address statistics, and cleaning out old entries from the dictionaries the rules already have.

## Pseudocode

- `tools/makeday.cs`: a separate little program that writes `data/day.log`, the same file for everyone.
- `AddressList`: a `HashSet<IPAddress>` loaded from a file. Bad lines are reported with their line numbers and the whole list is refused.
- An **allowlist** (`data/allow.txt`): events from those addresses are counted but never reach the rules.
- A **blocklist** (`data/block.txt`) and a `BlocklistRule`: a successful login from a listed address is HIGH.
- `IpStats` in a `Dictionary<IPAddress, IpStats>`: how many addresses never logged in successfully.
- `KeyedWindows.Prune` drops keys with empty windows; every rule reports how many keys it holds.

## Code

This lesson starts from the end of S10, including its challenge.

### Step 1: a day of logs

`tools/makeday.cs` is not part of Sentinel: it's a separate one-file program. Tell the project to leave the `tools` folder out, in `Sentinel.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>

  <ItemGroup>
    <!-- Scripts in tools/ are separate programs (run with dotnet run, file option); they are not part of Sentinel. -->
    <Compile Remove="tools/**" />
  </ItemGroup>

</Project>
```

```csharp
// Writes data/day.log: one made-up day of Harbor portal logins, about 60,000 lines.
// Run it from the project folder:  dotnet run --file tools/makeday.cs
// The same seed gives the same file every time, so everyone's output matches the lesson.
using System.Globalization;

var random = new Random(2026);
DateTimeOffset day = new(2026, 11, 17, 0, 0, 0, TimeSpan.Zero);
List<(DateTimeOffset At, string Line)> lines = [];

void Add(DateTimeOffset at, bool ok, string user, string ip) =>
    lines.Add((at, $"{at.ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture)} {(ok ? "OK" : "FAIL")} user={user} ip={ip} method=password"));

// Example addresses only (RFC 5737), plus Harbor's office network.
string[] prefixes = ["203.0.113.", "198.51.100.", "192.0.2."];
string RandomIp() => random.Next(5) == 0
    ? $"10.20.{random.Next(1, 4)}.{random.Next(2, 250)}"
    : $"{prefixes[random.Next(prefixes.Length)]}{random.Next(1, 250)}";

// 4,000 customers, each with a usual address. Most logins work; some take a retry or two.
string[] users = [.. Enumerable.Range(1, 4000).Select(n => $"c{n:D4}")];
Dictionary<string, string> home = users.ToDictionary(u => u, _ => RandomIp());
for (int i = 0; i < 52_000; i++)
{
    // Busier in the day than at night: pick a time, and at night keep only some.
    DateTimeOffset at = day.AddSeconds(random.Next(86_400));
    if (at.Hour is < 7 or > 22 && random.Next(3) != 0) { i--; continue; }
    string user = users[random.Next(users.Length)];
    string ip = random.Next(20) == 0 ? RandomIp() : home[user];
    int typos = random.Next(100) switch { < 90 => 0, < 98 => 1, _ => 2 };
    for (int t = 0; t < typos; t++)
        Add(at.AddSeconds(t * 6), false, user, ip);
    Add(at.AddSeconds(typos * 6), true, user, ip);
}

// The uptime monitor logs in with an old password every minute, all day.
for (int m = 0; m < 24 * 60; m++)
    Add(day.AddMinutes(m), false, "healthcheck", "10.20.0.250");

// 03:12 brute force on c0420, then in.
for (int i = 0; i < 8; i++)
    Add(day.AddHours(3).AddMinutes(12).AddSeconds(i * 4), false, "c0420", "198.51.100.251");
Add(day.AddHours(3).AddMinutes(12).AddSeconds(40), true, "c0420", "198.51.100.251");

// 14:05 credential stuffing: 30 accounts from one address in a minute.
for (int i = 0; i < 30; i++)
    Add(day.AddHours(14).AddMinutes(5).AddSeconds(i * 2), false, users[random.Next(users.Length)], "192.0.2.250");

// 19:44 one clean login from an address on the threat-intel blocklist.
Add(day.AddHours(19).AddMinutes(44).AddSeconds(10), true, "c1999", "203.0.113.252");

Directory.CreateDirectory("data");
File.WriteAllLines("data/day.log", lines.OrderBy(l => l.At).Select(l => l.Line));
Console.WriteLine($"Wrote {lines.Count:N0} lines to data/day.log");
```

```text
$ dotnet run --file tools/makeday.cs
Wrote 59,737 lines to data/day.log
```

`--file` is needed because the folder also has a project: plain `dotnet run tools/makeday.cs` would run Sentinel with `tools/makeday.cs` as its first argument. A fixed seed (`new Random(2026)`) makes the "random" day identical on every machine.

Before changing anything, run Sentinel on it:

```text
$ dotnet run -- data/day.log
...
59734 events, 7735 failures, 0 malformed lines skipped, 3 duplicates dropped
Covers 23:59:57

[MEDIUM] Brute force: healthcheck, 5 failures in 4m 0s from 10.20.0.250
[MEDIUM] Brute force: healthcheck, 5 failures in 4m 0s from 10.20.0.250
...
```

296 alerts, 288 of them about the monitor. The real brute force on `c0420` at 03:12 is in there somewhere.

### Step 2: `AddressList.cs`

```csharp
using System.Net;

namespace Sentinel;

// A set of IP addresses read from a text file: one address per line, # starts a comment.
//   10.20.0.250    # uptime monitor
public sealed class AddressList
{
    // meaning: HashSet<T> = no duplicates, and Contains is just as fast with 100,000 items as with 10.
    private readonly HashSet<IPAddress> _addresses = [];

    public string Name { get; }
    public int Count => _addresses.Count;

    private AddressList(string name) => Name = name;

    public bool Contains(IPAddress ip) => _addresses.Contains(ip.Normalized);

    // An empty list, for when no file was given.
    public static AddressList Empty(string name) => new(name);

    // Reads the file, or returns null and fills `problems` if any line is wrong.
    // A security list with a typo in it is refused whole: half a blocklist looks like a working one.
    public static AddressList? Load(string name, string path, List<string> problems)
    {
        var list = new AddressList(name);
        int lineNumber = 0;
        foreach (string raw in File.ReadLines(path))
        {
            lineNumber++;
            string text = raw.Split('#', 2)[0].Trim();   // drop the comment, then the spaces
            if (text.Length == 0) continue;
            if (!IPAddress.TryParseNormalized(text, out IPAddress? ip))
                problems.Add($"{path}:{lineNumber}: '{text}' is not an IP address");
            else if (!list._addresses.Add(ip))
                problems.Add($"{path}:{lineNumber}: {ip} is listed twice");
        }
        return problems.Count == 0 ? list : null;
    }
}
```

Save the two lists:

```text
# Addresses whose logins Sentinel's rules ignore. Keep this list short, and say why each one is here.
10.20.0.250    # uptime monitor (ticket OPS-2291: fix its password, then remove this line)
```

```text
# Known hostile addresses from the threat-intelligence feed, 2026-11-17.
203.0.113.252
198.51.100.253
192.0.2.254
```

### Step 3: `BlocklistRule.cs`

```csharp
namespace Sentinel;

// A successful login from an address that threat intelligence says is hostile.
// Failures from those addresses are expected (that's what they do); getting IN is the emergency.
public sealed class BlocklistRule(AddressList blocklist) : DetectionRule
{
    private readonly HashSet<(string User, System.Net.IPAddress Ip)> _reported = [];

    public override string Name => "Login from blocklisted address";
    public override Severity Severity => Severity.High;
    public override int TrackedKeys => _reported.Count;

    public override string Describe() => $"{base.Describe()}: {blocklist.Count} addresses";

    public override Alert? Evaluate(AuthEvent e)
    {
        if (e.IsFailure || !blocklist.Contains(e.SourceIp)) return null;
        // meaning: a tuple (a, b) compares by value, so it works as a HashSet item with no extra type.
        if (!_reported.Add((e.User.ToLowerInvariant(), e.SourceIp))) return null;   // once per user and address
        return Raise(e, $"{e.User.Redacted} logged in from {e.SourceIp}, which is on the blocklist");
    }
}
```

### Step 4: `IpStats.cs`

```csharp
using System.Net;

namespace Sentinel;

// Everything one address did during the scan. A class: it's updated in place as events arrive.
public sealed class IpStats(DateTimeOffset firstSeen)
{
    public DateTimeOffset FirstSeen { get; } = firstSeen;
    public DateTimeOffset LastSeen { get; private set; } = firstSeen;
    public int Failures { get; private set; }
    public int Successes { get; private set; }
    public HashSet<string> Users { get; } = new(StringComparer.OrdinalIgnoreCase);

    public void Add(AuthEvent e)
    {
        if (e.IsFailure) Failures++; else Successes++;
        Users.Add(e.User);
        LastSeen = e.Timestamp;
    }

    // Builds the per-address table in one pass over the events.
    public static Dictionary<IPAddress, IpStats> Collect(IEnumerable<AuthEvent> events)
    {
        Dictionary<IPAddress, IpStats> byIp = [];
        foreach (AuthEvent e in events)
        {
            // meaning: TryGetValue = one lookup that both checks and fetches. ContainsKey then byIp[key]
            // would look the key up twice.
            if (!byIp.TryGetValue(e.SourceIp, out IpStats? stats))
            {
                stats = new IpStats(e.Timestamp);
                byIp.Add(e.SourceIp, stats);
            }
            stats.Add(e);
        }
        return byIp;
    }
}
```

### Step 5: pruning old state

`KeyedWindows.cs` gains a `Count`, a `Prune` method, and a call to it every 1,000 additions:

```csharp
namespace Sentinel;

// One sliding window per key: per user, per IP, per anything.
// meaning: where TKey : notnull = keys can't be null (a Dictionary refuses null keys).
// meaning: two constraints, one per type parameter, each on its own `where`.
public sealed class KeyedWindows<TKey, T>(TimeSpan length, IEqualityComparer<TKey>? comparer = null)
    where TKey : notnull
    where T : ITimestamped
{
    private const int PruneEvery = 1_000;

    private readonly Dictionary<TKey, SlidingWindow<T>> _windows = new(comparer);
    private int _addsSincePrune;

    public TimeSpan Length { get; } = length;

    // How many keys have a window right now: the memory this object is holding on to.
    public int Count => _windows.Count;

    // Add an item to its key's window and return that window.
    public SlidingWindow<T> Add(TKey key, T item)
    {
        SlidingWindow<T> window = For(key);
        window.Add(item);
        if (++_addsSincePrune >= PruneEvery)
        {
            Prune(item.Timestamp);
            _addsSincePrune = 0;
        }
        return window;
    }

    // Forget every key with nothing left in its window at `now`. Without this, every user or IP
    // ever seen keeps a window until the program ends.
    public void Prune(DateTimeOffset now)
    {
        // Collect first, remove after: never change a collection while a foreach is walking it.
        List<TKey> empty = [];
        foreach ((TKey key, SlidingWindow<T> window) in _windows)
        {
            window.SlideTo(now);
            if (window.Count == 0)
                empty.Add(key);
        }
        foreach (TKey key in empty)
            _windows.Remove(key);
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

`DetectionRule` gets a virtual property with a default:

```csharp
    // How many users, IPs or other keys the rule is remembering. 0 for rules that remember nothing.
    public virtual int TrackedKeys => 0;
```

and each rule that remembers something overrides it: `public override int TrackedKeys => _failures.Count;` in the brute-force, takeover and credential-stuffing rules, and `=> _reported.Count;` in the scripted-client rule.

### Step 6: `Program.cs`

After choosing the parser, load the lists:

```csharp
// The allowlist and blocklist live next to the sample logs. Either file may be missing; a broken one stops the scan.
List<string> listProblems = [];
AddressList allow = File.Exists("data/allow.txt")
    ? AddressList.Load("allowlist", "data/allow.txt", listProblems) ?? AddressList.Empty("allowlist")
    : AddressList.Empty("allowlist");
AddressList block = File.Exists("data/block.txt")
    ? AddressList.Load("blocklist", "data/block.txt", listProblems) ?? AddressList.Empty("blocklist")
    : AddressList.Empty("blocklist");
if (listProblems.Count > 0)
{
    foreach (string problem in listProblems)
        Console.Error.WriteLine(problem);
    return 1;
}

```

Before creating the engine, leave out allowlisted events:

```csharp
// Allowlisted addresses are counted in the summary but never reach the rules.
List<AuthEvent> forRules = [.. events.Where(e => !allow.Contains(e.SourceIp))];
int allowed = events.Count - forRules.Count;

```

Add `new BlocklistRule(block),` to the engine's rules and run it on `forRules` instead of `events`. After printing the summary, say how many events were skipped:

```csharp
if (allowed > 0)
    Console.WriteLine($"{allowed} events from {allow.Count} allowlisted address(es) not checked by rules");
```

And before the "Failures by user and IP" report:

```csharp
Console.WriteLine("\nRule state after the scan:");
foreach (DetectionRule rule in engine.Rules)
    Console.WriteLine($"  {rule.Name,-32} {rule.TrackedKeys,6:N0} keys");

Dictionary<System.Net.IPAddress, IpStats> byIp = IpStats.Collect(events);
int neverIn = 0, neverInManyUsers = 0;
foreach (IpStats stats in byIp.Values)
{
    if (stats.Successes > 0) continue;
    neverIn++;
    if (stats.Users.Count >= 3) neverInManyUsers++;
}
Console.WriteLine($"\nAddresses: {byIp.Count:N0} seen, {neverIn:N0} never logged in, {neverInManyUsers:N0} of those tried 3+ accounts");

```

### Step 7: Run it

```text
$ dotnet run -- data/day.log
Format: Harbor portal (key=value)
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium)
  Scripted client (Low)
  Login from blocklisted address (High): 3 addresses

59734 events, 7735 failures, 0 malformed lines skipped, 3 duplicates dropped
Covers 23:59:57
1440 events from 1 allowlisted address(es) not checked by rules

[MEDIUM] Brute force: c0420, 5 failures in 16s from 198.51.100.251
[HIGH]   Possible account takeover: c0420, 8 failures then success from 198.51.100.251 (US)
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[MEDIUM] Credential stuffing: 192.0.2.250 tried 5 accounts in 8s
[HIGH]   Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist
Busiest 15 minutes: 6 alerts, up to 14:05:58

Rule state after the scan:
  Brute force                           0 keys
  Possible account takeover             0 keys
  Credential stuffing                 212 keys
  Scripted client                       0 keys
  Login from blocklisted address        1 keys

Addresses: 1,375 seen, 2 never logged in, 1 of those tried 3+ accounts
```

Nine alerts instead of 296: the brute force and takeover on `c0420`, the credential stuffing at 14:05 (six alerts for one attack; S13 merges them), and the blocklisted login at 19:44 that nothing caught before. The earlier sample logs give exactly the alerts they gave in S10.

The "Failures by user and IP" report that follows is thousands of lines long. S12 turns it into a top 10.

## How it works

### Picking a collection

| Need | Collection | Why |
|---|---|---|
| "Is this address on the list?" | `HashSet<IPAddress>` | `Contains` takes the same time with 3 items or 300,000 |
| "Everything about this address" | `Dictionary<IPAddress, IpStats>` | one lookup by key, then update the value in place |
| "The last 10 minutes, oldest first" | `Queue<T>` (inside `SlidingWindow`, S9) | add at the back, drop from the front |
| "Each user once" | `HashSet<string>` with `StringComparer.OrdinalIgnoreCase` | duplicates are ignored, case and all |

A `List<IPAddress>` would also answer "is it on the list?", by checking every item. For a three-line blocklist nobody would notice. Threat feeds have hundreds of thousands of entries and Sentinel asks once per event: a `List` makes that 60,000 × 300,000 comparisons a day.

### `TryGetValue`, once

`IpStats.Collect` uses the standard "get or add" shape: `TryGetValue` either finds the stats or tells you they're missing, in one lookup, and you add them only when missing. `if (byIp.ContainsKey(ip)) byIp[ip]...` does the same work twice. `IpStats` is a **class**, so the `stats` variable and the dictionary point at the same object, and `stats.Add(e)` updates the one in the dictionary.

### Tuples as keys

`BlocklistRule` remembers what it reported as `(string User, IPAddress Ip)` pairs in a `HashSet`. A tuple compares by value, field by field, so it works as a key without writing a type. When the pair starts being used in many places, it deserves a name, which is what `LoginKey` (S4) is.

### State has to be let go

Run with pruning switched off (`PruneEvery = int.MaxValue`) and the credential-stuffing rule ends the day holding **1,140** address windows instead of 212: one for every address that ever failed, most of them a single typo hours ago. That grows without limit, and an attacker can make it grow on purpose: spray one failure each from a million IPv6 addresses and the detector runs out of memory. Pruning drops a key once its window is empty, so state follows **recent** activity, not all activity.

`Prune` collects keys into a list and removes them afterwards. Changing a collection inside a `foreach` over it is a classic bug: `List<T>` and `HashSet<T>` throw `InvalidOperationException` ("Collection was modified"). Modern .NET happens to let a `Dictionary` remove entries mid-loop, but not add them, and code that relies on such details breaks when someone changes the collection type. Collecting first works with every collection.

> [!PITFALL]
> **An allowlist is a blind spot you made on purpose.** Everything from `10.20.0.250` now skips every rule, including an attacker who gets onto that machine and tries other accounts. Keep allowlists tiny, give each line a reason and an owner (the ticket in `allow.txt`), and prefer fixing the noisy source (the monitor's password) over hiding it. The challenge narrows this one.

> [!PITFALL]
> **A broken list must not half-load.** If `block.txt` has a typo on line 2 and Sentinel quietly loads the rest, the list *looks* like it works. `AddressList.Load` reports every bad line and the scan stops. Security configuration should fail loudly.

> [!NOTE]
> The list files are read from `data/` for now. S16 moves them, the thresholds and the rule choices into a proper configuration file.

> [!INTERVIEW]
> "Your detection service keeps state per IP address. What could go wrong?" Unbounded growth: every new address adds state, so memory follows the number of distinct sources, which an attacker controls (especially with IPv6). Bound it by expiring state once it can no longer matter (older than the longest window), capping the number of keys, and monitoring state size as a metric. Also consider what the eviction lets an attacker do: if they can force eviction, they can reset their own counters.

> [!CHALLENGE]
> 1. Threat feeds often list whole ranges. Let `block.txt` hold networks like `192.0.2.252/30` as well as single addresses, and refuse anything wider than a /16 (a typo of `/8` would block a sixteenth of the internet's IPv4 addresses).
> 2. Narrow the allowlist: instead of an address, allow a **login**, `healthcheck@10.20.0.250`, so any other account tried from that machine is still checked. (Hint: S4's `LoginKey` already compares exactly the way you need.)
> 3. Think about it: after the scan the scripted-client rule's `_reported` set and the blocklist rule's `_reported` set are never pruned. Is that a problem? What would you do if Sentinel ran for months?

> [!CHECK]
> - Why is a `HashSet<IPAddress>` better than a `List<IPAddress>` for a blocklist?
> - What does `TryGetValue` save compared with `ContainsKey` and then the indexer?
> - Why must `Prune` collect keys first and remove them after the loop?
> - What does an allowlist cost, and how do you keep that cost small?

## Solution: ranges and narrower allowlisting

Try the challenge before reading this.

**1.** In `AddressList`, a second collection for networks, since a `HashSet` can only answer "is this exact item here?":

```csharp
    // Whole networks (198.51.100.0/24). A HashSet can't answer "is this address INSIDE something",
    // so networks go in a list that Contains walks. Keep it short.
    private readonly List<IPNetwork> _networks = [];

    public int Count => _addresses.Count + _networks.Count;

    public bool Contains(IPAddress ip)
    {
        IPAddress address = ip.Normalized;
        return _addresses.Contains(address) || _networks.Exists(network => network.Contains(address));
    }
```

In `Load`, lines with a `/` are networks:

```csharp
            if (text.Contains('/'))
            {
                if (!IPNetwork.TryParse(text, out IPNetwork network))
                    problems.Add($"{path}:{lineNumber}: '{text}' is not a network such as 198.51.100.0/24");
                else if (network.PrefixLength < 16)
                    problems.Add($"{path}:{lineNumber}: {network} is too wide; the widest allowed is a /16");
                else
                    list._networks.Add(network);
            }
            else if (!IPAddress.TryParseNormalized(text, out IPAddress? ip))
```

A list of `198.51.100.0/8` is refused:

```text
data/block.txt:1: 198.0.0.0/8 is too wide; the widest allowed is a /16
```

Notice the message says `198.0.0.0/8`: `IPNetwork` clears the bits beyond the prefix, so the typo is shown as what it would actually have blocked. Networks are checked one by one, so this only stays fast while the list of *ranges* is short; a real threat feed with many ranges needs a structure built for prefixes (a trie), which is beyond this lesson.

**2.** `LoginAllowlist.cs`:

```csharp
namespace Sentinel;

// Allowlisted logins: a user AT an address, one per line:  healthcheck@10.20.0.250  # uptime monitor
// Only that account from that machine is skipped. Anyone else on the same machine is still checked.
public sealed class LoginAllowlist
{
    // LoginKey (S4) already compares user names ignoring case and IPs by value.
    private readonly HashSet<LoginKey> _logins = [];

    public int Count => _logins.Count;

    public bool Contains(AuthEvent e) => _logins.Contains(LoginKey.From(e));

    public static LoginAllowlist Empty() => new();

    public static LoginAllowlist? Load(string path, List<string> problems)
    {
        var list = new LoginAllowlist();
        int lineNumber = 0;
        foreach (string raw in File.ReadLines(path))
        {
            lineNumber++;
            string text = raw.Split('#', 2)[0].Trim();
            if (text.Length == 0) continue;
            string[] parts = text.Split('@');
            if (parts.Length != 2 || !parts[0].LooksLikeUserName ||
                !System.Net.IPAddress.TryParseNormalized(parts[1], out System.Net.IPAddress? ip))
                problems.Add($"{path}:{lineNumber}: expected user@address, not '{text}'");
            else if (!list._logins.Add(new LoginKey(parts[0], ip)))
                problems.Add($"{path}:{lineNumber}: {text} is listed twice");
        }
        return problems.Count == 0 ? list : null;
    }
}
```

`data/allow.txt` becomes `healthcheck@10.20.0.250    # uptime monitor (...)`, and `Program.cs` uses `LoginAllowlist.Load("data/allow.txt", listProblems)` and `allow.Contains(e)`. The day's output is the same, but an `admin` login attempt from `10.20.0.250` now reaches the rules. An old-style line is refused:

```text
data/allow.txt:2: expected user@address, not '10.20.0.250'
```

**3.** Both sets grow by at most one entry per *alert*, not per event, so they grow far more slowly than the windows did. For a scan of one file that's fine. For a service running for months it isn't: those sets are really "alerts already raised", and S13 replaces them with a de-duplication step that forgets after a cooldown. The general rule: every collection that a long-running program adds to needs an answer to "when does this shrink?".

## Checkpoint

S11 done: a realistic day of logs, a `HashSet`-based allowlist and blocklist with a new HIGH rule, per-address statistics in a `Dictionary`, and rule state that's pruned and reported. Next: **S12, LINQ reports**.
