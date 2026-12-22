---
title: "S2: Parsing log lines safely"
group: "Arc 1: Events and parsing"
summary: Turn raw text into AuthEvents with Split, the TryParse family, out parameters and a static TryParse of your own, and never crash on bad input.
decks: [sysrecon-linux]
labs: [sentinel-events-and-parsing, linux-pipes-and-text, linux-incident-triage]
---
## Why

Log files are **untrusted input**. They contain truncated lines, garbage, and sometimes text an attacker crafted on purpose. A parser that throws on the first bad line is a parser an attacker can switch off. Sentinel must parse what it can, count what it can't, and keep going.

## Pseudocode

- Split each line on spaces: timestamp, result, then `key=value` pairs.
- Parse the timestamp and IP with their own `TryParse` methods.
- Map `OK` and `FAIL` to `AuthOutcome`; anything else means the line is malformed.
- Require `user` and `ip`; `method` is optional and defaults to `"unknown"`.
- Read `data/auth.log` line by line, then print each event and the summary.

## Code

### Step 1: Add `TryParse` to `AuthEvent` (`AuthEvent.cs`, inside the record body)

```csharp
using System.Diagnostics.CodeAnalysis;   // for [NotNullWhen]
using System.Globalization;              // for CultureInfo and DateTimeStyles

// ... inside `public record AuthEvent(...) { ... }`:

// meaning: the Try pattern. Return true + the result on success, false on failure. Never throw.
// meaning: [NotNullWhen(true)] tells the compiler: "if this returns true, evt is not null".
public static bool TryParse(string? line, [NotNullWhen(true)] out AuthEvent? evt)
{
    evt = null;                                    // an out parameter must be assigned on every path
    if (string.IsNullOrWhiteSpace(line)) return false;

    // meaning: RemoveEmptyEntries ignores double spaces. TrimEntries strips whitespace around each part.
    string[] parts = line.Split(' ', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
    if (parts.Length < 4) return false;

    // InvariantCulture: parse the same way on every machine, whatever its regional settings.
    if (!DateTimeOffset.TryParse(parts[0], CultureInfo.InvariantCulture,
                                 DateTimeStyles.AssumeUniversal, out DateTimeOffset timestamp))
        return false;

    AuthOutcome? outcome = parts[1] switch
    {
        "OK" => AuthOutcome.Success,
        "FAIL" => AuthOutcome.Failure,
        _ => null                                  // unknown result word = malformed line
    };
    if (outcome is null) return false;

    string? user = null, method = null;
    IPAddress? ip = null;

    foreach (string pair in parts[2..])            // meaning: range: every element from index 2 to the end
    {
        string[] kv = pair.Split('=', 2);          // meaning: at most 2 pieces, so "a=b=c" gives ["a", "b=c"]
        if (kv.Length != 2) continue;              // not a key=value: ignore it, don't fail the whole line

        switch (kv[0])
        {
            case "user":   user = kv[1]; break;
            case "method": method = kv[1]; break;
            case "ip":
                if (!IPAddress.TryParse(kv[1], out ip)) return false;   // a bad IP means a bad line
                break;
        }
    }

    if (string.IsNullOrEmpty(user) || ip is null) return false;   // required fields

    evt = new AuthEvent(timestamp, outcome.Value, user, ip, method ?? "unknown");
    return true;
}
```

### Step 2: `Program.cs`

```csharp
using Sentinel;

string path = args.Length > 0 ? args[0] : "data/auth.log";   // meaning: args = command-line arguments

if (!File.Exists(path))
{
    Console.Error.WriteLine($"Log file not found: {path}");  // meaning: errors go to stderr, not stdout
    return 1;                                                 // meaning: a non-zero exit code means failure
}

var summary = new ScanSummary();

// meaning: File.ReadLines streams the file one line at a time, so even a 10 GB log never sits in memory at once.
foreach (string line in File.ReadLines(path))
{
    if (AuthEvent.TryParse(line, out AuthEvent? evt))
    {
        summary.Count(evt);   // no null warning: [NotNullWhen(true)] told the compiler evt is set
        string marker = evt.IsFailure ? "✗" : "✓";
        Console.WriteLine($"{marker} {evt.Timestamp:HH:mm:ss} {evt.User,-8} {evt.SourceIp,-15} {evt.Method}");
    }
    else
    {
        summary.CountMalformed();
    }
}

Console.WriteLine($"\n{summary}");
return 0;
```

Run it:

```bash
dotnet run                   # uses data/auth.log
dotnet run -- other.log      # everything after -- goes to args
```

```text
✗ 08:01:22 jsmith   203.0.113.45    password
...
✓ 08:12:59 tnguyen  198.51.100.22   mfa

15 events, 11 failures, 1 malformed lines skipped
```

## How it works

### The Try pattern again

You met it in [Pocket Quest L3](/tracks/pocket-quest/l03-the-battle-loop) with `int.TryParse`. Here you **write** one. It fits untrusted input perfectly: a malformed line is *expected*, so it shouldn't be an exception. Every .NET parsing type follows it, including `DateTimeOffset.TryParse`, `IPAddress.TryParse`, `Guid.TryParse` and `Enum.TryParse`, so your own type fits right in.

### `[NotNullWhen(true)]`

Without it, `evt` is `AuthEvent?` after the call, and the compiler warns on `evt.IsFailure`. The attribute tells the null checker how the method behaves: "when I return true, the out value is not null". It's how `Dictionary.TryGetValue` works without warnings too.

### `out` must always be assigned

An `out` parameter must be assigned before the method returns, on **every** path. That's why the first line is `evt = null;`. Without it, each `return false` would be error CS0177.

### Culture-invariant parsing

Parsing dates and numbers with the machine's regional settings means a log that parses on your Mac can fail on a server set to German (`,` vs `.` for decimals). Machine-written data should always be parsed with `CultureInfo.InvariantCulture`.

### Format specifiers in interpolation

- `{evt.Timestamp:HH:mm:ss}`: anything after `:` is a format string.
- `{evt.User,-8}`: `,-8` pads to 8 characters, left-aligned, which makes aligned columns.

### Exit codes and stderr

Command-line security tools get run by scripts and schedulers. Returning `1` on failure and writing errors to `Console.Error` lets a script detect "the scan didn't run", instead of reading an empty result as "no attacks".

> [!PITFALL]
> `line.Split(' ')` without `RemoveEmptyEntries` turns a double space into an empty string, so every index after it shifts by one and the "user" ends up in the wrong slot. Attackers know parsers are brittle; be strict about what you accept and tolerant about whitespace.

> [!PITFALL]
> `Split(' ')` keeps empty parts when there are two spaces in a row; pass `StringSplitOptions.RemoveEmptyEntries` to drop them. `parts[2..]` takes everything from index 2 on.

> [!INTERVIEW]
> "How do you handle untrusted input?" Validate at the boundary, parse into strong types, reject or quarantine what doesn't fit, never let one bad record stop the pipeline, and count rejections so you notice if they suddenly spike. A spike can itself be an attack.

> [!CHALLENGE]
> 1. Add `WebRequest.TryParse` for lines like `2026-11-14T09:00:01Z 203.0.113.9 GET /wp-admin 404`.
> 2. Make `ScanSummary` also track the **earliest** and **latest** timestamp seen (`DateTimeOffset?`, null until the first event), and print the time span the log covers.
> 3. Add 3 nasty lines to `auth.log` (a bad IP, a missing user, a tab instead of a space) and check that each is counted as malformed or parsed correctly, as you'd expect.

> [!CHECK]
> - Why does `TryParse` start with `evt = null;`?
> - What does `[NotNullWhen(true)]` change for the caller?
> - Why parse with `CultureInfo.InvariantCulture`?
> - Why is crashing on a bad log line a *security* problem, not just a bug?

## Checkpoint

S2 done: a robust parser and a scan that counts events, failures and malformed lines. Next: **S3, the first detection rule**.
