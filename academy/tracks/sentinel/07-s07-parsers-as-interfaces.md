---
title: "S7: Parsers and sinks as interfaces"
group: "Arc 2: Rules and findings"
summary: ILogParser for many log formats, IAlertSink for many outputs.
---
## Why

Harbor's online banking portal isn't the only thing people log in to. The IT team also runs Linux servers, and every one of them logs SSH logins in OpenSSH's own format:

```text
Nov 14 08:30:01 web-01 sshd[2101]: Failed password for invalid user admin from 198.51.100.66 port 40112 ssh2
```

Sentinel's rules don't care where a login came from: a failure is a failure. But Sentinel can only **read** one format, because the parsing lives in `AuthEvent.TryParse`. And it can only **report** to one place, the console, while the auditors want a file they can keep.

Both problems have the same shape: many different things that do one job the same way. Many formats, each turned into `AuthEvent`s. Many outputs, each receiving `Alert`s. That's what interfaces are for.

## Pseudocode

- `ILogParser`: a `Name`, `TryParse(line)`, and `CanParse(line)` with a default body ("try to parse it").
- `PortalLogParser` wraps the existing `AuthEvent.TryParse`. `SshdLogParser` reads OpenSSH lines with a regular expression, and needs to be told the year.
- `Program` picks the parser that recognizes the file's first line.
- `IAlertSink`: `Write(alert)`, and `Flush()` with an empty default body.
- `ConsoleAlertSink` prints; `FileAlertSink` appends tab-separated lines to a file. A third command-line argument turns the file on.

## Code

This lesson starts from the end of S6, including its challenge (the scripted-client rule and the engine that survives a failing rule).

### Step 1: `ILogParser.cs`

```csharp
using System.Diagnostics.CodeAnalysis;

namespace Sentinel;

// meaning: interface = a contract with no state. Anything that can turn a line of some log format
// into an AuthEvent can be an ILogParser, whatever else it is.
public interface ILogParser
{
    string Name { get; }

    bool TryParse(string line, [NotNullWhen(true)] out AuthEvent? evt);

    // meaning: default interface method. "Does this line look like my format?" By default: try to
    // parse it. A parser with a cheaper test can write its own CanParse instead.
    bool CanParse(string line) => TryParse(line, out _);
}
```

### Step 2: `PortalLogParser.cs`

```csharp
using System.Diagnostics.CodeAnalysis;

namespace Sentinel;

// Harbor's portal format: 2026-11-14T08:01:22Z FAIL user=jsmith ip=203.0.113.45 method=password
public sealed class PortalLogParser : ILogParser
{
    public string Name => "Harbor portal (key=value)";

    // The parsing code from S2 to S5 stays where it is, in AuthEvent.TryParse.
    public bool TryParse(string line, [NotNullWhen(true)] out AuthEvent? evt) => AuthEvent.TryParse(line, out evt);
}
```

### Step 3: `SshdLogParser.cs`

```csharp
using System.Diagnostics.CodeAnalysis;
using System.Globalization;
using System.Net;
using System.Text.RegularExpressions;

namespace Sentinel;

// OpenSSH server lines from a Linux syslog, for example:
// Nov 14 08:30:01 web-01 sshd[2101]: Failed password for invalid user admin from 198.51.100.66 port 40112 ssh2
// meaning: partial = part of this class is written by a source generator (the [GeneratedRegex] below).
public sealed partial class SshdLogParser(int year) : ILogParser
{
    // Syslog lines have no year and no time zone. The year comes from whoever runs the scan, and
    // Harbor's servers log in UTC. Both are assumptions, so they're written down, not hidden.
    private readonly int _year = year;

    public string Name => $"OpenSSH sshd (syslog, year {_year}, UTC)";

    // A cheap test, so this parser writes its own CanParse instead of using the default.
    public bool CanParse(string line) => line.Contains(" sshd[");

    public bool TryParse(string line, [NotNullWhen(true)] out AuthEvent? evt)
    {
        evt = null;
        Match m = SshdLine().Match(line);
        if (!m.Success) return false;   // a different sshd message, such as "Connection closed"

        string stamp = $"{_year} {m.Groups["month"].Value} {m.Groups["day"].Value} {m.Groups["time"].Value}";
        if (!DateTimeOffset.TryParseExact(stamp, "yyyy MMM d HH:mm:ss", CultureInfo.InvariantCulture,
                                          DateTimeStyles.AssumeUniversal, out DateTimeOffset timestamp))
            return false;
        if (!IPAddress.TryParse(m.Groups["ip"].Value, out IPAddress? ip)) return false;
        if (ip.IsIPv4MappedToIPv6) ip = ip.MapToIPv4();

        AuthOutcome outcome = m.Groups["result"].Value == "Accepted" ? AuthOutcome.Success : AuthOutcome.Failure;
        evt = new AuthEvent(timestamp, outcome, m.Groups["user"].Value, ip, m.Groups["method"].Value);
        return true;
    }

    // meaning: [GeneratedRegex] = the regular expression is turned into C# code when you build,
    // so it's checked at build time and runs fast. (?<name>...) captures a named part.
    [GeneratedRegex(@"^(?<month>[A-Z][a-z]{2}) +(?<day>\d{1,2}) (?<time>\d\d:\d\d:\d\d) \S+ sshd\[\d+\]: " +
                    @"(?<result>Failed|Accepted) (?<method>password|publickey) for (?:invalid user )?(?<user>\S+) " +
                    @"from (?<ip>[0-9A-Fa-f:.]+) port \d+")]
    private static partial Regex SshdLine();
}
```

Save this sample as `data/ssh.log`:

```text
Nov 14 08:30:01 web-01 sshd[2101]: Failed password for invalid user admin from 198.51.100.66 port 40112 ssh2
Nov 14 08:30:03 web-01 sshd[2102]: Failed password for invalid user test from 198.51.100.66 port 40118 ssh2
Nov 14 08:30:05 web-01 sshd[2103]: Failed password for invalid user oracle from 198.51.100.66 port 40124 ssh2
Nov 14 08:30:07 web-01 sshd[2104]: Failed password for invalid user ubuntu from 198.51.100.66 port 40130 ssh2
Nov 14 08:30:09 web-01 sshd[2105]: Failed password for invalid user pi from 198.51.100.66 port 40136 ssh2
Nov 14 08:30:12 web-01 sshd[2106]: Connection closed by authenticating user deploy 198.51.100.66 port 40140 [preauth]
Nov 14 08:31:00 web-01 sshd[2107]: Failed password for deploy from 198.51.100.66 port 40150 ssh2
Nov 14 08:31:04 web-01 sshd[2108]: Failed password for deploy from 198.51.100.66 port 40152 ssh2
Nov 14 08:31:08 web-01 sshd[2109]: Failed password for deploy from 198.51.100.66 port 40154 ssh2
Nov 14 08:31:12 web-01 sshd[2110]: Failed password for deploy from 198.51.100.66 port 40156 ssh2
Nov 14 08:31:16 web-01 sshd[2111]: Failed password for deploy from 198.51.100.66 port 40158 ssh2
Nov 14 08:31:20 web-01 sshd[2112]: Accepted password for deploy from 198.51.100.66 port 40160 ssh2
Nov 14 09:02:44 web-01 sshd[2140]: Accepted publickey for tnguyen from 10.20.0.5 port 53001 ssh2
```

### Step 4: `IAlertSink.cs`, `ConsoleAlertSink.cs` and `FileAlertSink.cs`

```csharp
namespace Sentinel;

// Somewhere alerts go: the console, a file, and later an API or a chat channel.
public interface IAlertSink
{
    void Write(Alert alert);

    // meaning: default interface method with an empty body. Sinks that buffer (like a file)
    // write everything out here; sinks that don't (like the console) can ignore it.
    void Flush() { }
}
```

```csharp
namespace Sentinel;

public sealed class ConsoleAlertSink : IAlertSink
{
    public void Write(Alert alert) => Console.WriteLine(alert);
}
```

```csharp
namespace Sentinel;

// One tab-separated line per alert, easy to load into a spreadsheet or another tool.
public sealed class FileAlertSink(string path) : IAlertSink
{
    private readonly List<string> _lines = [];

    public void Write(Alert alert) =>
        _lines.Add($"{alert.At:O}\t{alert.Severity}\t{alert.Title}\t{alert.Detail}");

    // Append, never overwrite: alerts from earlier scans are evidence too.
    public void Flush()
    {
        File.AppendAllLines(path, _lines);
        _lines.Clear();
    }
}
```

### Step 5: `Program.cs`

After the threshold check, read an optional third argument:

```csharp
string? alertFile = args.Length > 2 ? args[2] : null;   // optional: also write alerts to this file
```

After the "file not found" check, choose a parser:

```csharp
// meaning: a list typed by the interface holds any parser, whatever class it is.
List<ILogParser> parsers = [new PortalLogParser(), new SshdLogParser(year: 2026)];

// Pick the parser from the first non-empty line: the first parser that recognizes it wins.
string? firstLine = File.ReadLines(path).FirstOrDefault(line => !string.IsNullOrWhiteSpace(line));
ILogParser? parser = firstLine is null ? null : parsers.FirstOrDefault(p => p.CanParse(firstLine));
if (parser is null)
{
    Console.Error.WriteLine($"No parser recognizes {path}. Known formats: {string.Join("; ", parsers.Select(p => p.Name))}");
    return 1;
}

```

In the parsing loop, `AuthEvent.TryParse(line, out AuthEvent? evt)` becomes `parser.TryParse(line, out AuthEvent? evt)`. Print the format as the first line of output:

```csharp
Console.WriteLine($"Format: {parser.Name}");
```

And replace the loop that prints the alerts with the sinks:

```csharp
List<IAlertSink> sinks = [new ConsoleAlertSink()];
if (alertFile is not null)
    sinks.Add(new FileAlertSink(alertFile));

foreach (Alert alert in alerts)
{
    foreach (IAlertSink sink in sinks)
        sink.Write(alert);
}
foreach (IAlertSink sink in sinks)
    sink.Flush();   // the console sink uses the empty default
```

### Step 6: Run it

```text
$ dotnet run -- data/ssh.log 5 alerts.tsv
Format: OpenSSH sshd (syslog, year 2026, UTC)
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium)
  Scripted client (Low)

12 events, 10 failures, 1 malformed lines skipped, 0 duplicates dropped
Covers 00:32:43

[MEDIUM] Credential stuffing: 198.51.100.66 tried 5 accounts in 8s
[MEDIUM] Brute force: deploy, 5 failures in 16s from 198.51.100.66
[HIGH]   Possible account takeover: deploy, 5 failures then success from 198.51.100.66 (US)
```

```text
$ cat alerts.tsv
2026-11-14T08:30:09.0000000+00:00	Medium	Credential stuffing	198.51.100.66 tried 5 accounts in 8s
2026-11-14T08:31:16.0000000+00:00	Medium	Brute force	deploy, 5 failures in 16s from 198.51.100.66
2026-11-14T08:31:20.0000000+00:00	High	Possible account takeover	deploy, 5 failures then success from 198.51.100.66 (US)
```

None of the rules changed, yet all three fire on a completely different log: a scanner trying common account names, then a password-guessing run that gets into `deploy`. `dotnet run` with no arguments still reads `data/auth.log` as the portal format, and a file nobody recognizes is refused:

```text
$ dotnet run -- notes.txt
No parser recognizes notes.txt. Known formats: Harbor portal (key=value); OpenSSH sshd (syslog, year 2026, UTC)
```

## How it works

### Interfaces at the edges, rules in the middle

Sentinel now has three layers, and only the outer two vary:

| Layer | Contract | Implementations so far |
|---|---|---|
| input | `ILogParser`: text → `AuthEvent` | portal, sshd |
| detection | `DetectionRule`: `AuthEvent` → `Alert?` | four rules |
| output | `IAlertSink`: `Alert` → somewhere | console, file |

Every new format is one parser class; every new destination is one sink class; neither touches the rules. That's the same open/closed idea as S6's engine, applied at both ends.

### Why interfaces here, and a base class for rules?

S6 made `DetectionRule` an **abstract class** because the rules share real code: `Raise` builds every alert, and `Describe` has a default. Parsers and sinks share no code and no data at all; they only agree on what they can do. Pocket Quest's [L7](/tracks/pocket-quest/l07-interfaces) has the full comparison, and the short version fits here:

- A class can implement **many** interfaces but inherit from only **one** class. A future `SyslogServer` could be both an `ILogParser` and an `IAlertSink`.
- An interface forces nothing on implementers except the contract: no constructor, no fields, no base behaviour to work around.
- Tests can hand Sentinel a fake sink that just collects alerts in a list (S18 does exactly that).

### Default interface methods

Both interfaces have one member with a body:

- `ILogParser.CanParse` defaults to "try to parse the line". That's correct for any parser, but it can be wrong for the **first** line of a file. `SshdLogParser` writes its own, a cheap `Contains(" sshd[")`, which also recognizes sshd files that start with a line it doesn't turn into an event, such as `Connection closed`.
- `IAlertSink.Flush` defaults to doing nothing. Only sinks that buffer need it, so the console sink doesn't mention it at all.

Default methods let an interface offer sensible behaviour without becoming a base class, and let you add a member later without breaking every implementer.

### Parsing other people's formats

`SshdLogParser` shows three habits that apply to any format you don't control:

1. **Match exactly what you understand.** The regular expression accepts only `Failed` or `Accepted`, `password` or `publickey`, and a well-formed `from … port …`. Anything else is not an event.
2. **Write down missing information.** Syslog lines have no year and no time zone. The parser takes the year as a parameter and assumes UTC, and its `Name` says so, so the assumption is printed at the top of every scan.
3. **Normalize like every other parser.** `invalid user admin` becomes user `admin`, and IPv4-mapped addresses are mapped, so rules see the same kind of `AuthEvent` whatever the source.

> [!PITFALL]
> **"Malformed" isn't always malformed.** The `Connection closed … [preauth]` line is a perfectly normal sshd message, but it isn't a login event, so it lands in the "malformed lines skipped" count. Over a real day of SSH logs that count would be huge and meaningless. A parser needs a third answer, "not an event I care about", separate from "broken": S15 gives it one.

> [!PITFALL]
> **Choosing a parser by file name.** `auth.log` on Linux is sshd's format; on Harbor's portal it's key=value. Names lie; contents don't. Sniffing the first line (and refusing when nothing matches) is much safer than guessing from `.log` or `.csv`.

> [!NOTE]
> `[GeneratedRegex]` needs the class to be `partial` and the method to be `static partial`. The pattern is compiled into C# when you build, so a typo in it is a build error instead of a crash on the first log line, and matching is as fast as hand-written code.

> [!INTERVIEW]
> "How would you make a log analyzer support many log formats and many outputs?" Define interfaces at the boundaries (a parser that turns a format into one internal event type, a sink that receives findings), keep detection logic working only on the internal type, choose parsers by inspecting content, record any assumptions a format forces on you (year, time zone), and add a format or output by adding one class.

> [!CHALLENGE]
> 1. The VPN exports CSV with a header line: `time,user,ip,result,mfa`, then lines like `2026-11-14T22:00:01Z,farah,198.51.100.23,failure,`. Write a `VpnCsvParser`, register it, and test it with five failures and a success. Why won't the default `CanParse` work for this format?
> 2. Auditors only want HIGH alerts in the file. Write a `SeverityFilterSink` that wraps another sink and passes on only alerts at or above a severity. Don't change `FileAlertSink`.
> 3. Think about it: `FileAlertSink` appends and never overwrites. What could go wrong if it overwrote the file on every scan?

> [!CHECK]
> - Why are parsers and sinks interfaces, while rules share an abstract class?
> - What does the default `CanParse` do, and when is it the wrong answer?
> - What two pieces of information are missing from a syslog line, and how does `SshdLogParser` handle them?
> - Why didn't any rule change when Sentinel learned to read SSH logs?

## Solution: a CSV parser and a filtering sink

Try the challenge before reading this.

**1.** `VpnCsvParser.cs`:

```csharp
using System.Diagnostics.CodeAnalysis;
using System.Globalization;
using System.Net;

namespace Sentinel;

// The VPN's CSV export: a header line, then time,user,ip,result,mfa
public sealed class VpnCsvParser : ILogParser
{
    private const string Header = "time,user,ip,result,mfa";

    public string Name => "VPN (CSV)";

    // The first line of the file is the header, which TryParse rightly rejects,
    // so the default CanParse would never recognize this format.
    public bool CanParse(string line) => line.Trim() == Header || TryParse(line, out _);

    public bool TryParse(string line, [NotNullWhen(true)] out AuthEvent? evt)
    {
        evt = null;
        string[] f = line.Split(',', StringSplitOptions.TrimEntries);
        if (f.Length != 5) return false;
        if (!DateTimeOffset.TryParse(f[0], CultureInfo.InvariantCulture, DateTimeStyles.AssumeUniversal, out DateTimeOffset at))
            return false;
        if (f[1].Length == 0 || !IPAddress.TryParse(f[2], out IPAddress? ip)) return false;
        AuthOutcome? outcome = f[3] switch { "success" => AuthOutcome.Success, "failure" => AuthOutcome.Failure, _ => null };
        if (outcome is null) return false;
        evt = new AuthEvent(at, outcome.Value, f[1], ip, f[4].Length > 0 ? $"vpn+{f[4]}" : "vpn");
        return true;
    }
}
```

Add `new VpnCsvParser()` to the `parsers` list. The default `CanParse` would try to parse the header line `time,user,ip,result,mfa`, fail (it isn't an event), and the file would be refused, so this parser recognizes its header itself. The header is then counted as one malformed line, the same S15 problem as sshd's `Connection closed`.

**2.** `SeverityFilterSink.cs`:

```csharp
namespace Sentinel;

// Passes on only alerts at or above a severity. It IS a sink and HAS a sink: it wraps another one.
public sealed class SeverityFilterSink(IAlertSink inner, Severity minimum) : IAlertSink
{
    public void Write(Alert alert)
    {
        if (alert.Severity >= minimum)
            inner.Write(alert);
    }

    public void Flush() => inner.Flush();
}
```

In `Program.cs`: `sinks.Add(new SeverityFilterSink(new FileAlertSink(alertFile), Severity.High));`. On a VPN log with five failures then a success, the console shows both alerts and the file gets only the HIGH one:

```text
$ dotnet run -- data/vpn.csv 5 high.tsv
Format: VPN (CSV)
...
[MEDIUM] Brute force: farah, 5 failures in 12s from 198.51.100.23
[HIGH]   Possible account takeover: farah, 5 failures then success from 198.51.100.23 (US)
$ cat high.tsv
2026-11-14T22:00:30.0000000+00:00	High	Possible account takeover	farah, 5 failures then success from 198.51.100.23 (US)
```

`alert.Severity >= minimum` works because enum values compare by their numbers, and `Low`, `Medium`, `High` were declared in that order. A sink that wraps another sink of the same interface is called a **decorator**: it adds behaviour without the wrapped class knowing.

**3.** Every scan would destroy the previous scan's alerts, including the evidence of last night's attack, and an attacker who could trigger a harmless scan could wipe it on purpose. Security records should only ever be added to. Later lessons store alerts in a database for the same reason.

## Checkpoint

S7 done: `ILogParser` with portal and sshd parsers chosen by sniffing the first line, `IAlertSink` with console and file sinks, default interface methods on both, and (if you did the challenge) a VPN CSV parser and a filtering sink. Next: **S8, Findings as unions**.
