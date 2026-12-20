---
title: Regular expressions
group: Robustness
summary: Matching, capturing, replacing and splitting text with System.Text.RegularExpressions, the source-generated GeneratedRegex, options, timeouts and a pattern cheat sheet.
---
## The everyday calls

```csharp
using System.Text.RegularExpressions;

Regex.IsMatch("ash@example.com", @"^\S+@\S+\.\S+$");          // true

Match m = Regex.Match("HP: 42/50", @"(\d+)/(\d+)");
if (m.Success)
{
    int hp = int.Parse(m.Groups[1].Value);                     // 42
    int max = int.Parse(m.Groups[2].Value);                    // 50
}

foreach (Match w in Regex.Matches("a1 b22 c333", @"\d+"))
    Console.WriteLine(w.Value);                                // 1, 22, 333

Regex.Replace("2026-12-20", @"(\d+)-(\d+)-(\d+)", "$3/$2/$1"); // 20/12/2026
Regex.Split("a, b;c", @"[,;]\s*");                             // ["a", "b", "c"]
```

Use **verbatim strings** (`@"..."`) for patterns so `\d` isn't a C# escape. Raw strings (`"""..."""`) work too.

## Named groups

```csharp
var line = "2026-12-20 14:03:11 WARN Disk 91% full";
var m = Regex.Match(line, @"^(?<date>\S+) (?<time>\S+) (?<level>[A-Z]+) (?<msg>.*)$");
string level = m.Groups["level"].Value;     // WARN
string msg = m.Groups["msg"].Value;         // Disk 91% full
```

## GeneratedRegex: the fast, checked way

For a pattern you use more than once, let the compiler generate the matcher. Bad patterns become build errors, and there's no start-up cost.

```csharp
public static partial class Patterns
{
    [GeneratedRegex(@"^(?<user>[^@\s]+)@(?<host>[^@\s]+\.[a-z]{2,})$", RegexOptions.IgnoreCase)]
    public static partial Regex Email();

    [GeneratedRegex(@"\b(?:\d{1,3}\.){3}\d{1,3}\b")]
    public static partial Regex IPv4();
}

bool ok = Patterns.Email().IsMatch("ash@example.com");
var ips = Patterns.IPv4().Matches(log).Select(m => m.Value).Distinct();
```

## Options

| Option | Inline | Effect |
|---|---|---|
| `IgnoreCase` | `(?i)` | case-insensitive |
| `Multiline` | `(?m)` | `^` and `$` match at every line |
| `Singleline` | `(?s)` | `.` also matches `\n` |
| `IgnorePatternWhitespace` | `(?x)` | spaces ignored, `#` comments allowed |
| `ExplicitCapture` | `(?n)` | only named groups capture |
| `NonBacktracking` | — | linear time, no catastrophic backtracking (no lookarounds or backreferences) |
| `CultureInvariant` | — | ignore the user's culture for case rules |

## Pattern cheat sheet

| Pattern | Matches |
|---|---|
| `.` | any character except newline |
| `\d` `\w` `\s` | digit, word character, whitespace (`\D` `\W` `\S` are the opposites) |
| `[abc]` `[^abc]` `[a-z]` | one of, none of, a range |
| `^` `$` `\b` | start, end, word boundary |
| `*` `+` `?` `{3}` `{2,5}` | 0+, 1+, 0 or 1, exactly 3, 2 to 5 |
| `*?` `+?` | lazy: as few as possible |
| `(...)` `(?<name>...)` `(?:...)` | group, named group, non-capturing group |
| `a|b` | either |
| `(?=...)` `(?!...)` `(?<=...)` `(?<!...)` | lookahead, negative lookahead, lookbehind, negative lookbehind |
| `\1` `\k<name>` | backreference |

## Untrusted input: use a timeout

```csharp
var rx = new Regex(pattern, RegexOptions.None, TimeSpan.FromMilliseconds(200));
try { rx.IsMatch(input); }
catch (RegexMatchTimeoutException) { /* reject the input */ }
```

A badly written pattern like `(a+)+$` can take exponential time on hostile input (ReDoS). Use a timeout or `RegexOptions.NonBacktracking` for anything a user controls.

> [!TIP]
> Before reaching for regex, check whether `string.Split`, `StartsWith`, `int.TryParse` or a parser library does the job more clearly.

> [!PYTHON]
> Same ideas as `re`, with two differences: named groups are `(?<name>...)` (Python's `(?P<name>...)` doesn't work), and you get `Match.Groups["name"].Value` instead of `m.group("name")`.
