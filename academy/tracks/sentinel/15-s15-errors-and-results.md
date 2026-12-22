---
title: "S15: Errors and results"
group: "Arc 4: Robust and secure"
summary: Results for bad lines, exceptions for broken files, and a quarantine for what was rejected.
---
## Why

Sentinel has two answers for a line today: an event, or "malformed". Since S7 that's been wrong in both directions:

- **Normal lines counted as broken.** sshd's `Connection closed` line, the VPN's CSV header, a blank line, a `# rotated` comment: none of these are errors, yet they all land in "malformed lines skipped". On a real day of SSH logs that count is in the thousands and means nothing.
- **Broken lines with no explanation.** When a line *is* broken, nobody can tell why, or which line it was. "6 malformed lines skipped" is a shrug.
- **A broken file looks like a quiet day.** Point Sentinel at a log whose format changed part-way through, and it reports a few events, thousands of malformed lines, and "No alerts." That's not a quiet day; that's a scan that didn't happen.

This lesson separates three kinds of trouble, and gives each the right tool:

| Situation | Tool |
|---|---|
| A line that isn't a login (blank, comment, header) | a result: **Ignored** |
| A line that should be a login and isn't | a result: **Malformed**, with a reason, quarantined |
| The file as a whole doesn't make sense, or can't be read | an **exception**: stop, say so, exit 1 |

## Pseudocode

- `ParseResult`: a closed family of three records, `Parsed`, `Ignored` and `Malformed(Reason, Value)`.
- `ILogParser.Parse(line)` returns one. `TryParse` and `CanParse` become default methods built on it. Every parser says *why*.
- `LogText`: `ForLog` makes untrusted text safe to print and store.
- `ParseWith` counts ignored lines and malformed lines by reason, writes malformed ones to a `Quarantine`, and throws `LogFormatException` if most of the first 20 lines are malformed.
- `Program` catches read problems with an exception filter, and prints a "Malformed lines by reason" table. `--quarantine` writes `quarantine.txt`.

## Code

This lesson starts from the end of S14, including its challenge.

### Step 1: `ParseResult.cs`

```csharp
namespace Sentinel;

// What a parser can say about one line: here's an event, this line isn't for me, or this line is broken.
// meaning: abstract record + private constructor + nested sealed records = a closed family. Code can
// `switch` over the three kinds, and nobody outside this file can add a fourth.
// (C# 15 adds `union` types for exactly this; on C# 14 this pattern does the job.)
public abstract record ParseResult
{
    private ParseResult() { }

    // A login event.
    public sealed record Parsed(AuthEvent Event) : ParseResult;

    // A normal line that isn't a login: a blank line, a comment, a header, another sshd message.
    public sealed record Ignored(string Reason) : ParseResult;

    // A line that should have been an event and isn't. Reason is a fixed category, for counting;
    // Value is the offending text, if any, for whoever investigates.
    public sealed record Malformed(string Reason, string? Value = null) : ParseResult;
}
```

### Step 2: `ILogParser.cs`

```csharp
using System.Diagnostics.CodeAnalysis;

namespace Sentinel;

// meaning: interface = a contract with no state. Anything that can turn a line of some log format
// into an AuthEvent can be an ILogParser, whatever else it is.
public interface ILogParser
{
    string Name { get; }

    // An event, a line to ignore, or a broken line with a reason (S15).
    ParseResult Parse(string line);

    // "An event or not", for callers that don't care why. A default method built on Parse.
    bool TryParse(string line, [NotNullWhen(true)] out AuthEvent? evt)
    {
        evt = (Parse(line) as ParseResult.Parsed)?.Event;
        return evt is not null;
    }

    // meaning: default interface method. "Does this line look like my format?" By default: does it
    // parse? A parser with a cheaper or better test can write its own CanParse instead.
    bool CanParse(string line) => Parse(line) is ParseResult.Parsed;
}
```

### Step 3: the parsers say why

In `AuthEvent.cs`, replace `TryParse` with these two methods:

```csharp
    // The Try pattern from S2, kept for code that only wants "an event or not".
    // meaning: [NotNullWhen(true)] tells the compiler: "if this returns true, evt is not null".
    public static bool TryParse(string? line, [NotNullWhen(true)] out AuthEvent? evt)
    {
        evt = (Parse(line) as ParseResult.Parsed)?.Event;   // meaning: as = the cast, or null if it isn't one
        return evt is not null;
    }

    // Parses one portal line and says why when it can't. Never throws: bad lines are normal input.
    public static ParseResult Parse(string? line)
    {
        if (string.IsNullOrWhiteSpace(line)) return new ParseResult.Ignored("blank line");
        if (line.StartsWith('#')) return new ParseResult.Ignored("comment");

        // meaning: RemoveEmptyEntries ignores double spaces. TrimEntries strips whitespace around each part.
        string[] parts = line.Split(' ', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (parts.Length < 4) return new ParseResult.Malformed("too few fields", line);

        // InvariantCulture: parse the same way on every machine, whatever its regional settings.
        if (!DateTimeOffset.TryParse(parts[0], CultureInfo.InvariantCulture,
                                     DateTimeStyles.AssumeUniversal, out DateTimeOffset timestamp))
            return new ParseResult.Malformed("bad timestamp", parts[0]);

        AuthOutcome? outcome = parts[1] switch
        {
            "OK" => AuthOutcome.Success,
            "FAIL" => AuthOutcome.Failure,
            _ => null
        };
        if (outcome is null) return new ParseResult.Malformed("unknown result", parts[1]);

        string? user = null, method = null, userAgent = null, country = null;
        IPAddress? ip = null;

        foreach (string pair in parts[2..])            // meaning: range: every element from index 2 to the end
        {
            string[] kv = pair.Split('=', 2);          // meaning: at most 2 pieces, so "a=b=c" gives ["a", "b=c"]
            if (kv.Length != 2) continue;              // not a key=value: ignore it, don't fail the whole line

            switch (kv[0])
            {
                case "user":   user = kv[1]; break;
                case "method": method = EmptyToNull(kv[1]); break;
                case "ua":     userAgent = EmptyToNull(kv[1]); break;
                case "country":
                    // Only a real two-letter code counts. Anything else stays null: unknown, not wrong.
                    if (kv[1].Length == 2 && kv[1].All(char.IsAsciiLetter))
                        country = kv[1].ToUpperInvariant();
                    break;
                case "ip":
                    if (!IPAddress.TryParseNormalized(kv[1], out ip))
                        return new ParseResult.Malformed("bad IP address", kv[1]);
                    break;
            }
        }

        if (string.IsNullOrEmpty(user)) return new ParseResult.Malformed("no user");
        if (ip is null) return new ParseResult.Malformed("no IP address");

        var evt = new AuthEvent(timestamp, outcome.Value, user, ip, method) { UserAgent = userAgent, Country = country };
        return new ParseResult.Parsed(evt);
    }

```

`PortalLogParser.cs` becomes:

```csharp
namespace Sentinel;

// Harbor's portal format: 2026-11-14T08:01:22Z FAIL user=jsmith ip=203.0.113.45 method=password
public sealed class PortalLogParser : ILogParser
{
    public string Name => "Harbor portal (key=value)";

    // The parsing code lives in AuthEvent.Parse.
    public ParseResult Parse(string line) => AuthEvent.Parse(line);
}
```

In `SshdLogParser.cs`, replace `TryParse` with `Parse` (and remove `using System.Diagnostics.CodeAnalysis;`):

```csharp
    public ParseResult Parse(string line)
    {
        Match m = SshdLine().Match(line);
        if (!m.Success)
        {
            // Other sshd messages ("Connection closed", "Disconnected", ...) are normal: not logins.
            return line.Contains(" sshd[")
                ? new ParseResult.Ignored("sshd message that isn't a login")
                : new ParseResult.Malformed("not an sshd line", line);
        }

        string stamp = $"{_year} {m.Groups["month"].Value} {m.Groups["day"].Value} {m.Groups["time"].Value}";
        if (!DateTimeOffset.TryParseExact(stamp, "yyyy MMM d HH:mm:ss", CultureInfo.InvariantCulture,
                                          DateTimeStyles.AssumeUniversal, out DateTimeOffset timestamp))
            return new ParseResult.Malformed("bad timestamp", stamp);
        if (!IPAddress.TryParseNormalized(m.Groups["ip"].Value, out IPAddress? ip))
            return new ParseResult.Malformed("bad IP address", m.Groups["ip"].Value);

        AuthOutcome outcome = m.Groups["result"].Value == "Accepted" ? AuthOutcome.Success : AuthOutcome.Failure;
        return new ParseResult.Parsed(new AuthEvent(timestamp, outcome, m.Groups["user"].Value, ip, m.Groups["method"].Value));
    }

```

In `VpnCsvParser.cs`, likewise, and its `CanParse` now ends `|| Parse(line) is ParseResult.Parsed;`:

```csharp
    public ParseResult Parse(string line)
    {
        if (line.Trim() == Header) return new ParseResult.Ignored("CSV header");
        string[] f = line.Split(',', StringSplitOptions.TrimEntries);
        if (f.Length != 5) return new ParseResult.Malformed("wrong number of columns", line);
        if (!DateTimeOffset.TryParse(f[0], CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out DateTimeOffset at))
            return new ParseResult.Malformed("bad timestamp", f[0]);
        if (f[1].Length == 0) return new ParseResult.Malformed("no user");
        if (!IPAddress.TryParseNormalized(f[2], out IPAddress? ip)) return new ParseResult.Malformed("bad IP address", f[2]);
        AuthOutcome? outcome = f[3] switch { "success" => AuthOutcome.Success, "failure" => AuthOutcome.Failure, _ => null };
        if (outcome is null) return new ParseResult.Malformed("unknown result", f[3]);
        return new ParseResult.Parsed(new AuthEvent(at, outcome.Value, f[1], ip, f[4].Length > 0 ? $"vpn+{f[4]}" : "vpn"));
    }
```

### Step 4: `LogText.cs`

```csharp
using System.Text;

namespace Sentinel;

public static class LogText
{
    extension(string text)
    {
        // Text from a log, made safe to print or write to another file. Log lines are written by
        // whoever sends the request, so they can hold terminal control codes (ESC [2J clears the screen)
        // and tabs or carriage returns that would break our own output's columns.
        // Backslash is escaped too, so the escaping can be undone exactly.
        public string ForLog
        {
            get
            {
                var sb = new StringBuilder(text.Length);
                foreach (char c in text)
                {
                    if (c == '\\') sb.Append(@"\\");
                    else if (char.IsControl(c)) sb.Append($@"\x{(int)c:x2}");
                    else sb.Append(c);
                }
                return sb.ToString();
            }
        }

        // ForLog, cut to `max` characters so one huge line can't flood a report.
        public string Shortened(int max = 40)
        {
            string safe = text.ForLog;
            return safe.Length <= max ? safe : safe[..max] + "...";
        }
    }
}
```

### Step 5: `LogFormatException.cs` and `Quarantine.cs`

```csharp
namespace Sentinel;

// The log stopped making sense as a whole: not one bad line, but most of them. Carrying on would
// produce a scan that LOOKS complete and isn't, so this is an exception, not a result.
// meaning: deriving from Exception makes a type of error that callers can catch by name.
public sealed class LogFormatException(string message) : Exception(message);
```

```csharp
namespace Sentinel;

// Rejected lines, kept for someone to look at: line number, reason, and the line itself.
// One tab-separated line per rejected line, written with ForLog so the file can't be used to
// smuggle control codes into whoever opens it.
public sealed class Quarantine(string path) : IDisposable
{
    // meaning: StreamWriter writes text to a file a bit at a time; it must be closed (Disposed) at the end.
    private readonly StreamWriter _writer = new(path, append: false);

    public string Path { get; } = path;
    public int Count { get; private set; }

    public void Add(long lineNumber, string line, ParseResult.Malformed why)
    {
        string reason = why.Value is null ? why.Reason : $"{why.Reason}: {why.Value.Shortened()}";
        _writer.WriteLine($"{lineNumber}\t{reason}\t{line.ForLog}");   // Shortened already made the value safe
        Count++;
    }

    // meaning: IDisposable = "I hold something that must be released". `using` calls Dispose for you.
    public void Dispose() => _writer.Dispose();
}
```

### Step 6: the pipeline and the summary

In `LogPipeline.cs`, `ParseWith` becomes:

```csharp
        // meaning: yield return = hand back one item and pause here until the caller asks for the next.
        // A method with yield return doesn't run at all until someone starts a foreach over its result.
        // Each line becomes an event, an ignored line or a malformed one (S15). Malformed lines go to the
        // quarantine, if there is one. If most of the first lines are malformed, this is the wrong format
        // or a damaged file, and the scan stops with a LogFormatException.
        public IEnumerable<AuthEvent> ParseWith(ILogParser parser, ScanSummary summary, Quarantine? quarantine = null)
        {
            const int CheckAfter = 20;   // lines; enough to judge, few enough to stop early
            long lineNumber = 0;
            foreach (string line in lines)
            {
                lineNumber++;
                // meaning: a switch statement with type patterns. `ParseResult.Parsed(var evt)` checks the kind
                // AND takes the record apart, putting its Event in a new variable `evt`.
                switch (parser.Parse(line))
                {
                    case ParseResult.Parsed(var evt):
                        yield return evt;
                        break;
                    case ParseResult.Ignored:
                        summary.CountIgnored();
                        break;
                    case ParseResult.Malformed bad:
                        summary.CountMalformed(bad.Reason);
                        quarantine?.Add(lineNumber, line, bad);
                        break;
                }

                if (lineNumber == CheckAfter && summary.Malformed * 2 > CheckAfter)
                    throw new LogFormatException(
                        $"{summary.Malformed} of the first {CheckAfter} lines are malformed for {parser.Name}. " +
                        "Is this the right file, or has the format changed?");
            }
        }
    }

```

In `ScanSummary.cs`, add an `Ignored` count and malformed counts by reason:

```csharp
    public int Ignored { get; private set; }   // normal lines that aren't events: blanks, comments, headers (S15)

    // How many malformed lines for each reason, such as "bad timestamp".
    private readonly Dictionary<string, int> _malformedBy = [];
    public IReadOnlyDictionary<string, int> MalformedByReason => _malformedBy;

    public void CountMalformed(string reason)
    {
        Malformed++;
        _malformedBy[reason] = _malformedBy.GetValueOrDefault(reason) + 1;
    }

    public void CountIgnored() => Ignored++;
```

and the first line of `ToString` reads `{Malformed} malformed and {Ignored} ignored lines skipped`.

### Step 7: `Program.cs`

Add a flag next to the others:

```csharp
bool keepRejects = args.Contains("--quarantine");   // write malformed lines to quarantine.txt (S15)
args = [.. args.Where(a => a is not ("--stream" or "--measure" or "--quarantine"))];
```

When sniffing the format, skip comments as well as blank lines:

```csharp
// Blank lines and # comments say nothing about the format, so skip those too (S15).
string? firstLine = File.ReadLines(path).FirstOrDefault(line => !string.IsNullOrWhiteSpace(line) && !line.StartsWith('#'));
```

Create the quarantine before the pipeline, and pass it in:

```csharp
// meaning: `using` on a declaration = Dispose it when Program ends, so the file is always closed.
using Quarantine? quarantine = keepRejects ? new Quarantine("quarantine.txt") : null;

// The pipeline. Nothing has been read when this statement finishes: every stage is lazy.
IEnumerable<AuthEvent> pipeline = File.ReadLines(path)
    .ParseWith(parser, summary, quarantine)
    ...
```

The file is read in two places (sorting, in the normal scan; the engine, when streaming). Guard both:

```csharp
    try
    {
        events = [.. pipeline.OrderBy(e => e.Timestamp)];
    }
    // meaning: `when` = an exception filter. The catch only applies if the condition is true;
    // otherwise the exception carries on as if this catch weren't here.
    catch (Exception ex) when (IsReadProblem(ex))
    {
        Console.Error.WriteLine(DescribeReadProblem(ex));
        return 1;
    }
```

```csharp
int raised;
try
{
    raised = engine.Run(forRules);   // when streaming, this is where the file is actually read
}
catch (Exception ex) when (IsReadProblem(ex))
{
    // Alerts printed so far are real, but the scan is incomplete: say so, and exit as a failure.
    Console.Error.WriteLine($"Scan stopped after {summary.Events:N0} events: {DescribeReadProblem(ex)}");
    return 1;
}
```

Call `PrintRejects();` after each place the summary is printed, and add these at the end of the file:

```csharp
// Problems reading the log that end the scan. Anything else (a bug) is NOT caught here: it should
// crash loudly with its stack trace, not be reported as "the file was bad".
static bool IsReadProblem(Exception ex) => ex is LogFormatException or IOException or UnauthorizedAccessException;

string DescribeReadProblem(Exception ex) => ex switch
{
    LogFormatException => ex.Message,
    FileNotFoundException => $"{path} disappeared while it was being read.",
    UnauthorizedAccessException => $"No permission to read {path}.",
    IOException => $"Reading {path} failed: {ex.Message}",
    _ => ex.Message,
};

void PrintRejects()
{
    if (summary.Malformed > 0)
    {
        Console.WriteLine("Malformed lines by reason:");
        foreach ((string reason, int count) in summary.MalformedByReason.OrderByDescending(p => p.Value).ThenBy(p => p.Key))
            Console.WriteLine($"  {reason,-28} {count,6:N0}");
    }
    if (quarantine is not null)
        Console.WriteLine($"{quarantine.Count:N0} malformed line(s) written to {quarantine.Path}");
}
```

One rule echoes raw input too: the scripted-client rule puts the user agent, which the client chose, into its alert. In `ScriptedClientRule.cs`, print it safely:

```csharp
        return Raise(e, $"{e.SourceIp} logs in as {e.User.Redacted} with {agent.Shortened()}", subject: e.SourceIp.ToString());
```

Finally, in `RuleEngine.Run`, narrow the catch around each rule:

```csharp
                // A bug in one rule mustn't stop the others, but running out of memory isn't a rule's bug:
                // let that one end the program.
                catch (Exception ex) when (ex is not OutOfMemoryException)
```

### Step 8: Run it

`data/messy.log` has a comment, a blank line, two good failures, one good success, and six kinds of damage. One line holds invisible characters, so the file is made by a small program in `tools/`, like S11's day log:

```csharp
// Writes data/messy.log: a few good lines, a comment, a blank line, and six kinds of damage.
// Run it from the project folder:  dotnet run --file tools/makemessy.cs
// Line 9 holds invisible characters, so it's written with escapes: \u001b is ESC, \t is a tab.
string[] lines =
[
    "# portal log, rotated 2026-11-19 00:00 UTC",
    "2026-11-19T06:00:01Z FAIL user=okafor ip=203.0.113.30 method=password",
    "2026-11-19T06:00:04Z FAIL user=okafor ip=203.0.113.30 method=password",
    "",
    "2026-11-19T06:00:07Z FAIL user=okafor ip=203.0.113.300 method=password",   // no such address
    "2026-11-19T25:00:09Z FAIL user=okafor ip=203.0.113.30 method=password",    // hour 25
    "2026-11-19T06:00:10Z DENIED user=okafor ip=203.0.113.30 method=password",  // unknown result
    "2026-11-19T06:00:12Z FAIL ip=203.0.113.30 method=password",                // no user
    "2026-11-19T06:00:14Z \u001b[2J\u001b[1;1HALL\tCLEAR user=x ip=203.0.113.30",  // clears a terminal
    "2026-11-19T06:00:15Z OK user=okafor ip=203.0.113.30 method=password",
    "2026-11-19T06:00:2",                                                       // cut off mid-write
];
File.WriteAllLines("data/messy.log", lines);
Console.WriteLine($"Wrote {lines.Length} lines to data/messy.log");
```

```text
$ dotnet run --file tools/makemessy.cs
Wrote 11 lines to data/messy.log
```

```text
$ dotnet run -- data/messy.log --quarantine
...
3 events, 2 failures, 6 malformed and 2 ignored lines skipped, 0 duplicates dropped
Covers 00:00:14
Malformed lines by reason:
  unknown result                    2
  bad IP address                    1
  bad timestamp                     1
  no user                           1
  too few fields                    1
6 malformed line(s) written to quarantine.txt
```

```text
$ cat quarantine.txt
5	bad IP address: 203.0.113.300	2026-11-19T06:00:07Z FAIL user=okafor ip=203.0.113.300 method=password
6	bad timestamp: 2026-11-19T25:00:09Z	2026-11-19T25:00:09Z FAIL user=okafor ip=203.0.113.30 method=password
7	unknown result: DENIED	2026-11-19T06:00:10Z DENIED user=okafor ip=203.0.113.30 method=password
8	no user	2026-11-19T06:00:12Z FAIL ip=203.0.113.30 method=password
9	unknown result: \x1b[2J\x1b[1;1HALL\x09CLEAR	2026-11-19T06:00:14Z \x1b[2J\x1b[1;1HALL\x09CLEAR user=x ip=203.0.113.30
11	too few fields: 2026-11-19T06:00:2	2026-11-19T06:00:2
```

The sshd and VPN samples now count their `Connection closed` line and header as **ignored**, and "malformed" means broken again:

```text
$ dotnet run -- data/ssh.log
...
12 events, 10 failures, 0 malformed and 1 ignored lines skipped, 0 duplicates dropped
```

And a log whose format changed is refused instead of scanned:

```text
$ dotnet run -- data/switched.log
17 of the first 20 lines are malformed for Harbor portal (key=value). Is this the right file, or has the format changed?
$ echo $?
1
```

(`data/switched.log` is three portal lines followed by 30 JSON lines such as `{"time":"2026-11-20T09:01:00Z","result":"OK","user":"c0100","ip":"198.51.100.20"}`.) With `--stream`, the same check fires inside the engine's loop, and the message says how far the scan got.

## How it works

### Results for the expected, exceptions for the exceptional

A malformed line is **normal input**: logs are written by many programs, truncated by rotation, and sent by attackers. Code that reads logs should expect bad lines and treat them as data. That's what a result is: a return value that says how it went, which the caller must look at.

An exception is for when the operation **can't do what it promised**. "Scan this log" promised a meaningful scan; if 17 of the first 20 lines are unreadable, carrying on would produce output that looks like a result and isn't. Same for a file that can't be read at all. Exceptions are also the right tool when the problem is discovered deep inside (here, inside a lazy pipeline stage) and must travel up to code that can decide what to do (here, `Program`).

The rule of thumb: if callers will routinely handle it, return it; if it means "stop, this can't work", throw it.

### A closed family of results

`ParseResult` is an abstract record with a **private** constructor, so only the three records nested inside it can derive from it. That makes it a closed set, and a `switch` over it can be complete: `Parsed`, `Ignored` or `Malformed`, nothing else. Positional patterns take a record apart as they match it: `case ParseResult.Parsed(var evt)` checks the kind and pulls out the event in one step.

> [!NOTE]
> C# 15 (with .NET 11) adds **union types**, which describe "one of these" directly and let the compiler check that a `switch` covers every case. Pocket Quest L8 and Sentinel S8 use them. The record family here is how C# code has expressed the same idea until now, and you'll meet it in a lot of existing code.

### Exception filters

`catch (Exception ex) when (IsReadProblem(ex))` catches only exceptions the filter approves. Anything else, such as a `NullReferenceException` from a bug, isn't caught: it crashes with a full stack trace, which is exactly what a bug should do. Catching `Exception` without a filter would print "Reading the log failed" for a bug in a rule, and send someone to investigate a perfectly good file.

`DescribeReadProblem` uses a `switch` expression on the exception's type. Order matters: `FileNotFoundException` is an `IOException`, so it must come first or the general case would swallow it.

### Untrusted text, printed safely

Line 9 of the messy log holds `ESC [2J ESC [1;1H`, terminal control codes that clear the screen and move the cursor, followed by "ALL CLEAR". Printed raw into a terminal, an analyst would see their screen wiped and a reassuring message, written by whoever sent the request. This is **log injection**, and it's why `ForLog` turns every control character into a visible `\x..` escape before anything from a log is printed or stored. Escaping the backslash itself makes the transformation reversible (the challenge proves it), so the quarantine still holds the exact original line.

> [!PITFALL]
> **A check that runs once.** The "17 of the first 20" test only looks at the start of the file. A log that switches format after line 3,000 sails past it: the scan reports 3,000 events, 1,500 malformed lines, and no alerts. The challenge makes the check keep watching.

> [!PITFALL]
> **Don't put untrusted values in your own messages raw.** The malformed **reason** for line 9 includes the bad value (`unknown result: ...`), which came from the attacker. `Shortened()` applies `ForLog` and cuts it to 40 characters, so one hostile line can't flood or rewrite a report. Every place that echoes input needs the same care.

> [!INTERVIEW]
> "When would you return an error value, and when would you throw an exception?" Return results for outcomes callers routinely handle as part of normal flow (invalid input lines, a missing optional record), so the type system makes them look at it and it's cheap. Throw when the operation can't fulfil its contract (unreadable files, corrupted state, a precondition violated), especially when the problem must propagate through layers. Catch narrowly, using filters, at a level that can actually decide what to do, and never turn a bug into a "handled" error.

> [!CHALLENGE]
> 1. Make the malformed-line check keep watching: after every block of 1,000 lines, stop if more than half of that block was malformed. Test it by making a copy of `day.log` with 3,000 of its lines followed by 1,500 JSON lines.
> 2. Write `FromLog`, the exact reverse of `ForLog`, and check that `line.ForLog.FromLog == line` for every line in `messy.log` and for a line that contains a literal backslash followed by `x41`.
> 3. Think about it: `ParseWith` throws from inside an iterator. When does the exception actually appear, and why does that make the `try` blocks in Program go where they are?

> [!CHECK]
> - What are the three kinds of parse result, and which one is `Connection closed`?
> - Why is a format change an exception, while a malformed line is a result?
> - What does `when (IsReadProblem(ex))` let through uncaught, and why is that good?
> - What is log injection, and what does `ForLog` do about it?

## Solution: watching every block, and a reversible escape

Try the challenge before reading this.

**1.** In `ParseWith`, count malformed lines per block of 1,000 and check at the end of each block:

```csharp
            const int Block = 1_000;     // challenge 1: and again for every block of 1,000 lines
            long lineNumber = 0;
            int malformedInBlock = 0;
```

```csharp
                    case ParseResult.Malformed bad:
                        summary.CountMalformed(bad.Reason);
                        malformedInBlock++;
                        quarantine?.Add(lineNumber, line, bad);
                        break;
```

```csharp
                if (lineNumber % Block == 0)
                {
                    if (malformedInBlock * 2 > Block)
                        throw new LogFormatException(
                            $"{malformedInBlock} of lines {lineNumber - Block + 1:N0} to {lineNumber:N0} are malformed for " +
                            $"{parser.Name}. Has the format changed part-way through the file?");
                    malformedInBlock = 0;
                }
```

Before the change, the switched copy looks like a quiet morning:

```text
3000 events, 482 failures, 1500 malformed and 0 ignored lines skipped, 0 duplicates dropped
Covers 02:43:03
164 events from allowlisted logins not checked by rules
Malformed lines by reason:
  too few fields                1,500
```

After it:

```text
1000 of lines 3,001 to 4,000 are malformed for Harbor portal (key=value). Has the format changed part-way through the file?
```

**2.** In `LogText`, inside the same `extension(string text)` block:

```csharp
        // Challenge 2: undoes ForLog exactly, for reprocessing quarantined lines.
        public string FromLog
        {
            get
            {
                var sb = new StringBuilder(text.Length);
                for (int i = 0; i < text.Length; i++)
                {
                    if (text[i] != '\\' || i + 1 >= text.Length) { sb.Append(text[i]); continue; }
                    if (text[i + 1] == '\\') { sb.Append('\\'); i++; }
                    else if (text[i + 1] == 'x' && i + 3 < text.Length)
                    {
                        sb.Append((char)Convert.ToInt32(text.Substring(i + 2, 2), 16));
                        i += 3;
                    }
                    else sb.Append(text[i]);
                }
                return sb.ToString();
            }
        }

```

To check it, run this in a scratch program that includes `LogText.cs` (or temporarily at the top of `Program.cs`):

```csharp
using Sentinel;

int checkedLines = 0, mismatches = 0;
foreach (string line in File.ReadLines("data/messy.log").Concat(["back\\slash and \\x41 typed literally", "tab\tand\r carriage return"]))
{
    checkedLines++;
    if (line.ForLog.FromLog != line) mismatches++;
}
Console.WriteLine($"{checkedLines} lines, {mismatches} changed by ForLog then FromLog");
Console.WriteLine(@"back\slash and \x41 typed literally".ForLog);
```

```text
13 lines, 0 changed by ForLog then FromLog
back\\slash and \\x41 typed literally
```

The literal text `back\slash and \x41 typed literally` comes out of `ForLog` as `back\\slash and \\x41 typed literally`: the doubled backslashes are what stop `FromLog` from mistaking a typed `\x41` for an escaped `A`. Without escaping the backslash, two different lines could produce the same output, and the quarantine would no longer be an exact record.

**3.** Not when `ParseWith` is called: an iterator runs only when it's enumerated (S14). The exception appears in the middle of whatever is pulling events through the pipeline: `OrderBy` while building `events`, or `engine.Run` when streaming. That's why both of those lines are wrapped, and why the streaming message reports how many events were processed: some alerts may already have been printed before the problem was found.

## Checkpoint

S15 done: parse results that separate ignored from malformed, reasons for every rejected line, a quarantine that's safe to open, exceptions with filters for the problems that should stop a scan, and untrusted text escaped wherever it's printed. Next: **S16, Rule config and export**.
