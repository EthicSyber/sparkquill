---
title: "S19: Project structure"
group: "Arc 4: Robust and secure"
summary: Sentinel.Core library, CLI and tests in one solution.
---
## Why

Sentinel has grown up: about 40 classes, a test project, and a `Program.cs` of almost 500 lines that does everything from reading flags to printing bar charts. Three problems are starting to show:

- **One program, one entry point.** Arc 5 turns Sentinel into a service with a web API. That needs the same rules, parsers and settings, but not the console app's `Main`. Right now the only way to reuse them is to copy files.
- **The tests reference a program.** S18's tests use Sentinel's classes, and they also had to copy the rule setup from `Program.cs` into `Scanner`, because it wasn't anywhere they could call. Two copies drift apart, and then the tests check something that doesn't run.
- **The command line is home-made.** `dotnet run -- data/auth.log 3 high.txt` means "threshold 3, HIGH alerts to high.txt", which nobody could guess. Flags are found by hand, there's no `--help`, and a misspelt flag is treated as a file name.

This lesson splits Sentinel the way real .NET products are laid out: a **class library** with the detection logic, a **command-line app** with real subcommands (`scan`, `follow`, `report`, `rules`), and the **tests**, all in one **solution**. Not one alert changes; the next lessons are what get easier.

## Pseudocode

- Create a solution file and a `Sentinel.Core` class library next to `Sentinel` and `Sentinel.Tests`.
- Move every class except `Program.cs` into the library; the app and the tests reference it.
- Make the library's helpers `internal`, and let the tests see them.
- Move the setup code (pick the format, load the lists, build the rules) from `Program.cs` into the library.
- Rebuild `Program.cs` as subcommands with System.CommandLine: one small file per command.
- Check that every sample log still gives exactly the same alerts, and the tests still pass.

## Code

This lesson starts from the end of S18, including its challenge.

### Step 1: a solution and a class library

A **solution** is a list of projects that belong together: build or test the solution, and every project in it is built or tested. In the folder that holds `Sentinel` and `Sentinel.Tests`:

```text
$ dotnet new sln -n Sentinel
$ dotnet new classlib -n Sentinel.Core
$ rm Sentinel.Core/Class1.cs                     # Windows PowerShell: Remove-Item Sentinel.Core/Class1.cs
```

Move every `.cs` file except `Program.cs` from `Sentinel` into `Sentinel.Core`. On macOS or Linux:

```bash
find Sentinel -maxdepth 1 -name '*.cs' ! -name Program.cs -exec mv {} Sentinel.Core/ \;
```

In PowerShell:

```powershell
Get-ChildItem Sentinel/*.cs -Exclude Program.cs | Move-Item -Destination Sentinel.Core
```

Then connect the projects. The app and the tests both use the library; the tests no longer use the app at all:

```text
$ dotnet add Sentinel reference Sentinel.Core
$ dotnet remove Sentinel.Tests reference Sentinel/Sentinel.csproj
$ dotnet add Sentinel.Tests reference Sentinel.Core
$ mv Sentinel.Tests/global.json .                # PowerShell: Move-Item Sentinel.Tests/global.json .
$ dotnet sln add Sentinel.Core Sentinel Sentinel.Tests
```

Give `remove` the path to the `.csproj` file: it doesn't find the project from a folder name the way `add` does, and if it can't find it, it says so and leaves the reference in place. `global.json` moves up because `dotnet test` reads it from the folder you run it in, and from now on that's the solution folder. The layout is now:

```text
Sentinel.slnx            the solution: a short XML list of the three projects
global.json              "dotnet test uses Microsoft Testing Platform"
Sentinel.Core/           the library: rules, parsers, settings, sinks... (no Main)
Sentinel/                the command-line app: Program.cs, data/, tools/, sentinel.json
Sentinel.Tests/          the tests
```

Replace `Sentinel.Core/Sentinel.Core.csproj` with:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <!-- The classes keep the namespace they've always had: Sentinel. -->
    <RootNamespace>Sentinel</RootNamespace>
  </PropertyGroup>

  <ItemGroup>
    <!-- The test project may use this library's internal types too (and nothing else may). -->
    <InternalsVisibleTo Include="Sentinel.Tests" />
  </ItemGroup>

</Project>
```

From the solution folder, `dotnet build` builds all three, in the right order:

```text
$ dotnet build
  Sentinel.Core -> Sentinel.Core/bin/Debug/net10.0/Sentinel.Core.dll
  Sentinel.Tests -> Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll
  Sentinel -> Sentinel/bin/Debug/net10.0/Sentinel.dll
    0 Warning(s)
    0 Error(s)
Time Elapsed 00:00:02.34
```

It builds before you change anything else: the old `Program.cs` uses classes that now live in another project, but they're `public`, and the app references the library, so nothing notices the move. To run the app from the solution folder, name its project: `dotnet run --project Sentinel -- ...`. The rest of this lesson runs it from inside `Sentinel`, as before, so that `data/` and `sentinel.json` are found.

### Step 2: `internal`

Everything in the library is `public` right now, so every type is something the app (and, later, the service) can depend on. Most of them should be: rules, parsers, sinks, settings, reports. Some are only there to help the library do its job. Make these `internal` by changing `public` to `internal` on their first line:

| Type | Why it can be internal |
|---|---|
| `SlidingWindow<T>`, `KeyedWindows<TKey, T>`, `ITimestamped` | how the rules count; nobody outside needs to know |
| `LoginKey` | how the allowlist stores entries |
| `LogText` (`ForLog`, `Shortened`) | used by parsers, rules and the quarantine, all inside the library |
| `TimeSpanExtensions` (`Short`) | used in alert text, inside the library |

`SlidingWindow.cs` also gets a comment above the class:

```csharp
// meaning: internal = usable anywhere in Sentinel.Core (and its tests), invisible to everyone else.
// The rules need it; the programs using the library don't, so it isn't part of the library's promise.
internal sealed class SlidingWindow<T>(TimeSpan length) where T : ITimestamped
```

The old `Program.cs` used one of these (`SlidingWindow<Alert>`, for the busiest 15 minutes), so add the same calculation to `Reports.cs`, where the app can ask for the answer instead:

```csharp
    // The most alerts in any `window` of time, and when that window ended (S9's sliding window,
    // holding alerts this time). Count 0 when there are no alerts.
    public static (int Count, DateTimeOffset? End) Busiest(IEnumerable<Alert> alerts, TimeSpan window)
    {
        var recent = new SlidingWindow<Alert>(window);
        (int Count, DateTimeOffset? End) best = (0, null);
        foreach (Alert alert in alerts.OrderBy(a => a.At))   // a window needs time order
        {
            recent.Add(alert);
            if (recent.Count > best.Count) best = (recent.Count, alert.At);
        }
        return best;
    }
```

The old `Program.cs` now stops building (it can't see `SlidingWindow` any more); Step 4 replaces it. Until then, build the library on its own with `dotnet build Sentinel.Core`.

The tests use `ForLog`, and will test `SlidingWindow` directly, which is what the `<InternalsVisibleTo Include="Sentinel.Tests" />` line in the project file allows. Nothing else gets that access.

### Step 3: setup code into the library

The first 180 lines of the old `Program.cs` were setup: pick the parser, load the allowlist and blocklist, build the rules, check `disabledRules`. The service in Arc 5 needs exactly the same setup, so it moves into the library.

`Sentinel.Core/LogFormats.cs`:

```csharp
namespace Sentinel;

// The log formats Sentinel knows, and how to tell which one a file is in.
public static class LogFormats
{
    // meaning: a static property with an initializer is created once, the first time it's used.
    public static IReadOnlyList<ILogParser> All { get; } =
        [new PortalLogParser(), new SshdLogParser(year: 2026), new VpnCsvParser()];

    public static string Names => string.Join("; ", All.Select(p => p.Name));

    // The first line with content. Blank lines and # comments say nothing about the format (S15).
    public static string? FirstContentLine(string path) =>
        File.ReadLines(path).FirstOrDefault(line => !string.IsNullOrWhiteSpace(line) && !line.StartsWith('#'));

    // The first parser that recognizes the line wins.
    public static ILogParser? Detect(string line) => All.FirstOrDefault(p => p.CanParse(line));
}
```

`Sentinel.Core/Detection.cs`:

```csharp
namespace Sentinel;

// Everything the rules need, built from the settings: the allowlist and blocklist, every rule,
// the engine running the enabled ones, and the de-duplicator listening to the engine.
// The command-line app, the tests and (from S20) a service all build it the same way.
public sealed class Detection
{
    public required LoginAllowlist Allowlist { get; init; }
    public required IReadOnlyList<DetectionRule> AllRules { get; init; }
    public required RuleEngine Engine { get; init; }
    public required AlertDeduplicator Dedup { get; init; }

    // Returns null and fills `problems` if a list file is missing or broken, or a disabled rule
    // name matches no rule. A threshold given here wins over the one in the settings.
    public static Detection? Build(SentinelConfig config, List<string> problems, int? threshold = null)
    {
        LoginAllowlist allow = LoginAllowlist.Empty();
        AddressList block = AddressList.Empty("blocklist");
        if (config.Allowlist is { } allowPath)
        {
            if (!File.Exists(allowPath)) problems.Add($"Allowlist file not found: {allowPath} (set \"allowlist\": null for none)");
            else allow = LoginAllowlist.Load(allowPath, problems) ?? allow;
        }
        if (config.Blocklist is { } blockPath)
        {
            if (!File.Exists(blockPath)) problems.Add($"Blocklist file not found: {blockPath} (set \"blocklist\": null for none)");
            else block = AddressList.Load("blocklist", blockPath, problems) ?? block;
        }

        int failures = threshold ?? config.BruteForce.Threshold;
        TimeSpan bruteWindow = TimeSpan.FromMinutes(config.BruteForce.WindowMinutes);
        List<DetectionRule> all =
        [
            new BruteForceRule(failures, bruteWindow),
            new SuccessAfterFailuresRule(failures, bruteWindow),
            new CredentialStuffingRule(config.CredentialStuffing.Accounts, TimeSpan.FromSeconds(config.CredentialStuffing.WindowSeconds)),
            new ScriptedClientRule(),
            new BlocklistRule(block),
        ];
        // A disabled name that matches no rule is a typo: a rule someone believes is off is still on.
        foreach (string name in config.DisabledRules)
        {
            if (!all.Any(r => r.Name.Equals(name, StringComparison.OrdinalIgnoreCase)))
                problems.Add($"disabledRules names '{name}', but no rule has that name. Rules: {string.Join(", ", all.Select(r => r.Name))}");
        }
        if (problems.Count > 0) return null;

        var engine = new RuleEngine(all.Where(r => !config.DisabledRules.Contains(r.Name, StringComparer.OrdinalIgnoreCase)));
        var dedup = new AlertDeduplicator(TimeSpan.FromMinutes(config.RepeatCooldownMinutes));
        engine.AlertRaised += dedup.OnAlert;
        return new Detection { Allowlist = allow, AllRules = all, Engine = engine, Dedup = dedup };
    }

    public bool IsEnabled(DetectionRule rule) => Engine.Rules.Contains(rule);

    // Allowlisted logins are counted but never reach the rules (S11).
    public bool ShouldCheck(AuthEvent e, ScanSummary summary)
    {
        if (!Allowlist.Contains(e)) return true;
        summary.CountAllowlisted();
        return false;
    }
}
```

`Sentinel.Core/ReadProblems.cs` (S15's two local functions, unchanged except for the path parameter):

```csharp
namespace Sentinel;

// Problems reading a log that end a scan. Anything else (a bug) is deliberately NOT one of these:
// it should crash loudly with its stack trace, not be reported as "the file was bad" (S15).
public static class ReadProblems
{
    public static bool IsReadProblem(Exception ex) =>
        ex is LogFormatException or IOException or UnauthorizedAccessException;

    public static string Describe(Exception ex, string path) => ex switch
    {
        LogFormatException => ex.Message,
        FileNotFoundException => $"{path} disappeared while it was being read.",
        UnauthorizedAccessException => $"No permission to read {path}.",
        IOException => $"Reading {path} failed: {ex.Message}",
        _ => ex.Message,
    };
}
```

Notice what these don't do: none of them prints anything. They return results and fill a list of problems; deciding what to show, and where, is the app's job. A library that writes to the console is useless to a web API.

### Step 4: a real command line

The app becomes four commands:

```text
sentinel scan <log>      check a whole log once (S1 to S16)
sentinel follow <log>    check a growing log until Ctrl+C (S17)
sentinel report <log>    the LINQ reports (S11, S12), without rules
sentinel rules           which rules would run with these settings
```

Parsing options by hand gets harder with every flag. **System.CommandLine** is Microsoft's library for this: you describe the arguments and options, and it parses them, validates them, prints `--help`, and suggests a command when one is misspelt. In the `Sentinel` folder:

```text
$ dotnet add package System.CommandLine
```

The first build after adding it fails with a confusing error:

```text
error CS1503: Argument 1: cannot convert from 'System.CommandLine.ParseResult' to 'Sentinel.ParseResult'
```

Two types have the same name. S15's `ParseResult` is what a log parser makes of a line; System.CommandLine's `ParseResult` is what it made of the command line. Code in namespace `Sentinel.Cli` finds `Sentinel.ParseResult` first. Give the other one a name of its own, in `Sentinel/Usings.cs`:

```csharp
// Two types share a name. Sentinel's ParseResult (S15) is what a log parser makes of a line;
// System.CommandLine's ParseResult is what it made of the command line. Inside namespace
// Sentinel.Cli the plain name means Sentinel's, so the command-line one gets a name of its own.
// meaning: global using = applies to every file in this project.
global using CommandLineResult = System.CommandLine.ParseResult;
```

Now the app. Delete everything in `Program.cs` and replace it with:

```csharp
using System.CommandLine;
using Sentinel.Cli;

// sentinel <command> [options]. Each command lives in its own file under Commands/.
var root = new RootCommand("Sentinel: finds attacks in authentication logs.")
{
    ScanCommand.Create(),
    FollowCommand.Create(),
    ReportCommand.Create(),
    RulesCommand.Create(),
};
root.Options.Add(Settings.ConfigOption);

// meaning: Parse turns the words into a ParseResult (or errors); InvokeAsync runs the chosen
// command's action and returns its exit code. Errors and --help are handled for us, with exit code 1 and 0.
// Ctrl+C cancels the token passed to async actions; allow 30 seconds to finish cleanly.
return await root.Parse(args).InvokeAsync(new InvocationConfiguration
{
    ProcessTerminationTimeout = TimeSpan.FromSeconds(30),
});
```

`Sentinel/Settings.cs`, the steps every command starts with:

```csharp
using System.CommandLine;

namespace Sentinel.Cli;

// What every command needs before it starts: the settings, the log and its format, the rules.
internal static class Settings
{
    // meaning: Recursive = the option is accepted after any command: sentinel scan x.log --config night.json
    // meaning: AcceptExistingOnly = a parse error, before any command runs, if the file doesn't exist.
    public static readonly Option<FileInfo> ConfigOption = new Option<FileInfo>("--config")
    {
        Description = "Settings file to use instead of sentinel.json",
        Recursive = true,
    }.AcceptExistingOnly();

    // The settings: the --config file, else sentinel.json if there is one, else the defaults.
    public static SentinelConfig? Load(CommandLineResult parsed)
    {
        string? path = parsed.GetValue(ConfigOption)?.FullName
                       ?? (File.Exists("sentinel.json") ? "sentinel.json" : null);
        if (path is null) return new SentinelConfig();

        List<string> problems = [];
        SentinelConfig? config = SentinelConfig.Load(path, problems);
        Report(problems);
        return config;
    }

    // The log's format, from its first line. An empty log is only fine when following it.
    public static ILogParser? DetectFormat(FileInfo log, bool emptyIsFine = false)
    {
        string? first = LogFormats.FirstContentLine(log.FullName);
        if (first is null && emptyIsFine)
        {
            ILogParser assumed = LogFormats.All[0];
            Console.WriteLine($"{log.Name} is empty; assuming the {assumed.Name} format.");
            return assumed;
        }
        ILogParser? parser = first is null ? null : LogFormats.Detect(first);
        if (parser is null)
            Console.Error.WriteLine($"No parser recognizes {log.Name}. Known formats: {LogFormats.Names}");
        return parser;
    }

    public static Detection? BuildDetection(SentinelConfig config, int? threshold = null)
    {
        List<string> problems = [];
        Detection? detection = Detection.Build(config, problems, threshold);
        Report(problems);
        return detection;
    }

    private static void Report(List<string> problems)
    {
        foreach (string problem in problems)
            Console.Error.WriteLine(problem);
    }
}
```

`Sentinel/AlertOutput.cs`, the S13 listeners, shared by `scan` and `follow`:

```csharp
namespace Sentinel.Cli;

// Who hears about alerts that pass the de-duplicator: the console, export files, the alert list,
// a HIGH counter and the on-call pager. Shared by `scan` and `follow`.
internal sealed class AlertOutput
{
    private readonly List<IAlertSink> _sinks = [new ConsoleAlertSink()];

    public List<Alert> Alerts { get; } = [];
    public int Highs { get; private set; }

    public AlertOutput(AlertDeduplicator dedup, SentinelConfig config, FileInfo? highAlertFile)
    {
        if (highAlertFile is not null)
            _sinks.Add(new SeverityFilterSink(new FileAlertSink(highAlertFile.FullName), Severity.High));
        if (config.Export.Json is { } jsonPath)
            _sinks.Add(new JsonAlertSink(jsonPath));
        if (config.Export.Csv is { } csvPath)
            _sinks.Add(new CsvAlertSink(csvPath));
        foreach (IAlertSink sink in _sinks)
            dedup.AlertPassed += (_, alert) => sink.Write(alert);

        dedup.AlertPassed += (_, alert) => Alerts.Add(alert);
        dedup.AlertPassed += (_, alert) =>
        {
            if (alert.Severity == Severity.High) Highs++;
        };

        // Page the on-call analyst on the first HIGH alert, then stop listening (S13).
        EventHandler<Alert>? page = null;
        page = (_, alert) =>
        {
            if (alert.Severity != Severity.High) return;
            Console.WriteLine($">>> Paging on-call: {alert.Title}");
            dedup.AlertPassed -= page;
        };
        dedup.AlertPassed += page;
    }

    public void Flush()
    {
        foreach (IAlertSink sink in _sinks)
            sink.Flush();
    }

    // Exit code 2 = "ran fine, found something": scripts can tell that from 0 (clean) and 1 (failed).
    public int ExitCode => Alerts.Count > 0 ? 2 : 0;
}
```

`Sentinel/Printing.cs`:

```csharp
namespace Sentinel.Cli;

// Console output that more than one command prints.
internal static class Printing
{
    public static void Rules(RuleEngine engine)
    {
        Console.WriteLine("Rules:");
        foreach (DetectionRule rule in engine.Rules)
            Console.WriteLine($"  {rule.Describe()}");
        Console.WriteLine();
    }

    public static void Rejects(ScanSummary summary, Quarantine? quarantine)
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

    public static void AfterAlerts(Detection detection, AlertOutput output, int raised)
    {
        if (output.Alerts.Count == 0)
            Console.WriteLine("No alerts.");
        int held = raised - output.Alerts.Count;
        if (held > 0)
        {
            Console.WriteLine($"{held} repeat(s) held back (same alert, same subject, within {detection.Dedup.Cooldown.TotalMinutes:0} minutes):");
            foreach (((string title, string subject), int count) in detection.Dedup.Suppressed)
                Console.WriteLine($"  {title}: {subject.Redacted} x{count}");
        }
        if (output.Highs > 0)
            Console.WriteLine($"{output.Highs} HIGH alert(s): look at these first.");

        (int busiest, DateTimeOffset? end) = Reports.Busiest(output.Alerts, TimeSpan.FromMinutes(15));
        if (busiest > 1)
            Console.WriteLine($"Busiest 15 minutes: {busiest} alerts, up to {end:HH:mm:ss}");
    }

    // A text bar chart: up to 40 blocks, scaled to the biggest number.
    public static void Hours(IReadOnlyList<int> perHour)
    {
        int top = perHour.Max();
        for (int hour = 0; hour < perHour.Count; hour++)
        {
            string bar = new('#', top == 0 ? 0 : (int)Math.Round(40.0 * perHour[hour] / top));
            Console.WriteLine($"  {hour:00}:00 {perHour[hour],7:N0}  {bar}".TrimEnd());
        }
    }
}
```

Then one file per command, in a `Commands` folder. `Sentinel/Commands/ScanCommand.cs`:

```csharp
using System.CommandLine;
using System.Diagnostics;

namespace Sentinel.Cli;

// sentinel scan <log>: check a whole log once and print the alerts (S1 to S16).
internal static class ScanCommand
{
    private static readonly Argument<FileInfo> Log = new Argument<FileInfo>("log")
    {
        Description = "The log file to scan",
    }.AcceptExistingOnly();

    private static readonly Option<int?> Threshold = new("--threshold", "-t")
    {
        Description = "Failures that count as brute force (default: from the settings, else 5)",
    };

    private static readonly Option<FileInfo?> HighAlerts = new("--high-alerts")
    {
        Description = "Also append HIGH alerts to this file",
    };

    private static readonly Option<bool> Stream = new("--stream")
    {
        Description = "Read the log once without keeping it in memory (for very large logs)",
    };

    private static readonly Option<bool> KeepRejects = new("--quarantine")
    {
        Description = "Write malformed lines to quarantine.txt",
    };

    private static readonly Option<bool> Measure = new("--measure")
    {
        Description = "Print the time taken and the peak memory used",
    };

    public static Command Create()
    {
        // meaning: a validator runs after parsing; an error stops the command before it starts.
        Threshold.Validators.Add(result =>
        {
            if (result.GetValueOrDefault<int?>() is < 1)
                result.AddError("--threshold must be 1 or more.");
        });
        var command = new Command("scan", "Check a whole log once and print the alerts.")
        {
            Log, Threshold, HighAlerts, Stream, KeepRejects, Measure,
        };
        command.SetAction(Run);
        return command;
    }

    private static int Run(CommandLineResult parsed)
    {
        var clock = Stopwatch.StartNew();
        FileInfo log = parsed.GetRequiredValue(Log);
        bool stream = parsed.GetValue(Stream);

        if (Settings.Load(parsed) is not { } config) return 1;
        if (Settings.DetectFormat(log) is not { } parser) return 1;
        if (Settings.BuildDetection(config, parsed.GetValue(Threshold)) is not { } detection) return 1;

        var summary = new ScanSummary();
        using Quarantine? quarantine = parsed.GetValue(KeepRejects) ? new Quarantine("quarantine.txt") : null;
        IEnumerable<AuthEvent> pipeline = File.ReadLines(log.FullName)
            .ParseWith(parser, summary, quarantine)
            .DropDuplicates(TimeSpan.FromMinutes(10), summary)
            .Enrich(new GeoLookup())
            .CountInto(summary);

        IEnumerable<AuthEvent> forRules;
        if (stream)
        {
            forRules = pipeline.Reorder(TimeSpan.FromMinutes(5), summary).Where(e => detection.ShouldCheck(e, summary));
        }
        else
        {
            try
            {
                List<AuthEvent> events = [.. pipeline.OrderBy(e => e.Timestamp)];
                forRules = [.. events.Where(e => detection.ShouldCheck(e, summary))];
            }
            catch (Exception ex) when (ReadProblems.IsReadProblem(ex))
            {
                Console.Error.WriteLine(ReadProblems.Describe(ex, log.Name));
                return 1;
            }
        }

        Console.WriteLine($"Format: {parser.Name}");
        Printing.Rules(detection.Engine);
        if (!stream)
        {
            Console.WriteLine(summary);   // a stream hasn't read anything yet: its summary comes after the alerts
            Printing.Rejects(summary, quarantine);
            Console.WriteLine();
        }

        var output = new AlertOutput(detection.Dedup, config, parsed.GetValue(HighAlerts));
        int raised;
        try
        {
            raised = detection.Engine.Run(forRules);   // when streaming, this is where the file is read
        }
        catch (Exception ex) when (ReadProblems.IsReadProblem(ex))
        {
            Console.Error.WriteLine($"Scan stopped after {summary.Events:N0} events: {ReadProblems.Describe(ex, log.Name)}");
            return 1;
        }
        output.Flush();

        if (stream)
        {
            Console.WriteLine($"\n{summary}");
            Printing.Rejects(summary, quarantine);
        }
        Printing.AfterAlerts(detection, output, raised);

        Console.WriteLine("\nRule state after the scan:");
        foreach (DetectionRule rule in detection.Engine.Rules)
            Console.WriteLine($"  {rule.Name,-32} {rule.TrackedKeys,6:N0} keys");

        if (parsed.GetValue(Measure))
        {
            long peakMb = Process.GetCurrentProcess().PeakWorkingSet64 / (1024 * 1024);
            Console.WriteLine($"\nTime: {clock.Elapsed.TotalSeconds:0.0}s, peak memory: {peakMb:N0} MB");
        }
        return output.ExitCode;
    }
}
```

`Sentinel/Commands/FollowCommand.cs` is S17's follow mode, with one change: System.CommandLine already turns Ctrl+C into a cancelled token, so the `CancelKeyPress` handler is gone and the action's `stop` parameter takes its place.

```csharp
using System.CommandLine;
using System.Threading.Channels;

namespace Sentinel.Cli;

// sentinel follow <log>: check new lines as they're written, until Ctrl+C (S17).
internal static class FollowCommand
{
    private static readonly Argument<FileInfo> Log = new Argument<FileInfo>("log")
    {
        Description = "The log file to follow",
    }.AcceptExistingOnly();

    private static readonly Option<bool> FromStart = new("--from-start")
    {
        Description = "Check what's already in the log first, then follow it",
    };

    private static readonly Option<FileInfo?> HighAlerts = new("--high-alerts")
    {
        Description = "Also append HIGH alerts to this file",
    };

    private static readonly Option<bool> KeepRejects = new("--quarantine")
    {
        Description = "Write malformed lines to quarantine.txt",
    };

    public static Command Create()
    {
        var command = new Command("follow", "Check new lines as they're written to a log, until Ctrl+C.")
        {
            Log, FromStart, HighAlerts, KeepRejects,
        };
        command.SetAction(RunAsync);
        return command;
    }

    // meaning: `stop` is cancelled by System.CommandLine when Ctrl+C is pressed.
    private static async Task<int> RunAsync(CommandLineResult parsed, CancellationToken stop)
    {
        FileInfo log = parsed.GetRequiredValue(Log);
        if (Settings.Load(parsed) is not { } config) return 1;
        if (Settings.DetectFormat(log, emptyIsFine: true) is not { } parser) return 1;
        if (Settings.BuildDetection(config) is not { } detection) return 1;

        var summary = new ScanSummary();
        var geo = new GeoLookup();
        using Quarantine? quarantine = parsed.GetValue(KeepRejects) ? new Quarantine("quarantine.txt") : null;
        var output = new AlertOutput(detection.Dedup, config, parsed.GetValue(HighAlerts));

        Channel<string> lines = Channel.CreateBounded<string>(new BoundedChannelOptions(10_000)
        {
            SingleWriter = true,
            SingleReader = true,
            FullMode = BoundedChannelFullMode.Wait,
        });
        var tail = new LogTail(log.FullName, TimeProvider.System, parsed.GetValue(FromStart));
        var watch = new QuietLogWatch(TimeProvider.System, TimeSpan.FromSeconds(config.QuietAfterSeconds));
        Lock gate = new();   // rules, the de-duplicator and the sinks are used from more than one task

        Console.WriteLine($"Format: {parser.Name}");
        Printing.Rules(detection.Engine);
        Console.WriteLine($"Following {log.Name} (Ctrl+C to stop)");

        // Writer: file -> channel.
        Task reading = Task.Run(async () =>
        {
            try
            {
                await foreach (string line in tail.FollowAsync(stop))
                    await lines.Writer.WriteAsync(line, stop);
            }
            catch (OperationCanceledException) { }
            finally
            {
                lines.Writer.Complete();
            }
        });

        Task watching = watch.RunAsync(alert =>
        {
            lock (gate) detection.Dedup.OnAlert(watch, alert);
        }, stop);

        // A status line every 10 seconds, including how far behind the detector is.
        long lineNumber = 0;
        Task status = Task.Run(async () =>
        {
            using var timer = new PeriodicTimer(TimeSpan.FromSeconds(10));
            try
            {
                while (await timer.WaitForNextTickAsync(stop))
                {
                    long read = Interlocked.Read(ref lineNumber);
                    lock (gate)
                        Console.WriteLine($"... {read:N0} lines, {output.Alerts.Count} alerts, {lines.Reader.Count:N0} waiting");
                }
            }
            catch (OperationCanceledException) { }
        });

        // Reader: channel -> parser -> rules. No token: after Ctrl+C it drains what was read.
        int raised = 0;
        await foreach (string line in lines.Reader.ReadAllAsync())
        {
            long number = Interlocked.Increment(ref lineNumber);
            watch.Heard();
            switch (parser.Parse(line))
            {
                case ParseResult.Parsed(var evt):
                    evt = evt with { Country = evt.Country ?? geo.CountryFor(evt.SourceIp) };
                    summary.Count(evt);
                    if (detection.ShouldCheck(evt, summary))
                    {
                        lock (gate) raised += detection.Engine.Process(evt);
                    }
                    break;
                case ParseResult.Ignored:
                    summary.CountIgnored();
                    break;
                case ParseResult.Malformed bad:
                    summary.CountMalformed(bad.Reason);
                    quarantine?.Add(number, line, bad);
                    break;
            }
        }

        await Task.WhenAll(reading, watching, status);
        output.Flush();
        Console.WriteLine($"\nStopped after reading {lineNumber:N0} lines.");
        Console.WriteLine(summary);
        if (tail.Rotations > 0)
            Console.WriteLine($"The log was rotated (truncated or replaced) {tail.Rotations} time(s) while following.");
        Printing.Rejects(summary, quarantine);
        Printing.AfterAlerts(detection, output, raised);
        return output.ExitCode;
    }
}
```

`Sentinel/Commands/ReportCommand.cs` holds the S11 and S12 reports, including S14's streaming hourly chart:

```csharp
using System.CommandLine;

namespace Sentinel.Cli;

// sentinel report <log>: who's attacking, what, and when (S11, S12). No rules, no alerts.
internal static class ReportCommand
{
    private static readonly Argument<FileInfo> Log = new Argument<FileInfo>("log")
    {
        Description = "The log file to report on",
    }.AcceptExistingOnly();

    private static readonly Option<int> Top = new("--top")
    {
        Description = "How many rows in the top-N tables",
        DefaultValueFactory = _ => 10,
    };

    private static readonly Option<FileInfo?> HoursCsv = new("--csv")
    {
        Description = "Also write failures and logins per hour to this CSV file",
    };

    private static readonly Option<bool> Stream = new("--stream")
    {
        Description = "Only the hourly chart, in one pass without keeping the log in memory",
    };

    public static Command Create()
    {
        Top.Validators.Add(result =>
        {
            if (result.GetValueOrDefault<int>() is < 1 or > 1000)
                result.AddError("--top must be 1 to 1000.");
        });
        var command = new Command("report", "Summarize a log: top attackers, targeted accounts, failures per hour.")
        {
            Log, Top, HoursCsv, Stream,
        };
        command.SetAction(Run);
        return command;
    }

    private static int Run(CommandLineResult parsed)
    {
        FileInfo log = parsed.GetRequiredValue(Log);
        int top = parsed.GetValue(Top);
        if (Settings.Load(parsed) is not { } config) return 1;
        if (Settings.DetectFormat(log) is not { } parser) return 1;
        if (Settings.BuildDetection(config) is not { } detection) return 1;   // for the allowlist

        var summary = new ScanSummary();
        IEnumerable<AuthEvent> pipeline = File.ReadLines(log.FullName)
            .ParseWith(parser, summary)
            .DropDuplicates(TimeSpan.FromMinutes(10), summary)
            .Enrich(new GeoLookup())
            .CountInto(summary);

        try
        {
            if (parsed.GetValue(Stream))
            {
                int[] failuresByHour = new int[24];
                foreach (AuthEvent e in pipeline.Where(e => e.IsFailure && detection.ShouldCheck(e, summary)))
                    failuresByHour[e.Timestamp.UtcDateTime.Hour]++;
                Console.WriteLine(summary);
                Console.WriteLine("\nFailures per hour of day (UTC), all days together:");
                Printing.Hours(failuresByHour);
                return 0;
            }

            List<AuthEvent> events = [.. pipeline];
            // Allowlisted events are left out of the attack reports: they're known noise.
            List<AuthEvent> checkedEvents = [.. events.Where(e => detection.ShouldCheck(e, summary))];
            Console.WriteLine(summary);
            Print(events, checkedEvents, top, parsed.GetValue(HoursCsv));
            return 0;
        }
        catch (Exception ex) when (ReadProblems.IsReadProblem(ex))
        {
            Console.Error.WriteLine(ReadProblems.Describe(ex, log.Name));
            return 1;
        }
    }

    private static void Print(List<AuthEvent> events, List<AuthEvent> checkedEvents, int top, FileInfo? hoursCsv)
    {
        Dictionary<System.Net.IPAddress, IpStats> byIp = IpStats.Collect(events);
        int neverIn = byIp.Values.Count(s => s.Successes == 0);
        int neverInManyUsers = byIp.Values.Count(s => s.Successes == 0 && s.Users.Count >= 3);
        Console.WriteLine($"\nAddresses: {byIp.Count:N0} seen, {neverIn:N0} never logged in, {neverInManyUsers:N0} of those tried 3+ accounts");

        Console.WriteLine($"\nTop {top} addresses by failures:");
        Console.WriteLine($"  {"Address",-18} {"Failures",8} {"Accounts",8}  First - last");
        foreach (AttackerRow r in Reports.TopAttackers(checkedEvents, top))
            Console.WriteLine($"  {r.Ip,-18} {r.Failures,8} {r.Accounts,8}  {r.First:HH:mm} - {r.Last:HH:mm}");

        Console.WriteLine($"\nTop {Math.Min(top, 5)} addresses by failures in one minute:");
        foreach (BurstRow r in Reports.TopBursts(checkedEvents, Math.Min(top, 5)))
            Console.WriteLine($"  {r.Ip,-18} {r.PeakPerMinute,3} at {r.Minute:HH:mm}   ({r.Failures} all day)");

        List<TargetRow> targets = Reports.AccountsUnderAttack(checkedEvents, minAddresses: 3);
        Console.WriteLine($"\nAccounts failing from 3+ addresses: {targets.Count}");
        foreach (TargetRow r in targets.Take(top))
            Console.WriteLine($"  {r.User.Redacted,-18} {r.Failures,3} failures from {r.Addresses} addresses");

        List<HourRow> hours = Reports.ByHour(checkedEvents);
        Console.WriteLine("\nFailures per hour (UTC):");
        Printing.Hours([.. hours.Select(h => h.Failures)]);
        if (hoursCsv is not null)
        {
            File.WriteAllLines(hoursCsv.FullName, ["hour,failures,logins", .. hours.Select(h => $"{h.Hour:00}:00,{h.Failures},{h.Logins}")]);
            Console.WriteLine($"Written to {hoursCsv.Name}");
        }

        int fromPrivate = events.Count(e => e.SourceIp.IsPrivate);
        Console.WriteLine($"\nFrom private addresses: {fromPrivate:N0}, from the internet: {events.Count - fromPrivate:N0}");

        Console.WriteLine("\nLogins by method:");
        foreach (CountRow r in Reports.CountBy(events, e => e.Method ?? "(not logged)"))
            Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");

        Console.WriteLine("\nFailures by country:");
        foreach (CountRow r in Reports.CountBy(checkedEvents.Where(e => e.IsFailure), e => e.Country ?? "(unknown)"))
            Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");

        Console.WriteLine("\nFailures by network (for sharing):");
        foreach (CountRow r in Reports.CountBy(checkedEvents.Where(e => e.IsFailure), e => e.SourceIp.Masked.ToString()).Take(5))
            Console.WriteLine($"  {r.Label,-28} {r.Count,6:N0}");
    }
}
```

`Sentinel/Commands/RulesCommand.cs`:

```csharp
using System.CommandLine;

namespace Sentinel.Cli;

// sentinel rules: what would run, with these settings. Also a quick check of a settings file.
internal static class RulesCommand
{
    public static Command Create()
    {
        var command = new Command("rules", "List the detection rules and whether each one is on, then check the settings.");
        command.SetAction(parsed =>
        {
            if (Settings.Load(parsed) is not { } config) return 1;
            if (Settings.BuildDetection(config) is not { } detection) return 1;

            foreach (DetectionRule rule in detection.AllRules)
                Console.WriteLine($"  {(detection.IsEnabled(rule) ? "on " : "off")}  {rule.Describe()}");
            Console.WriteLine($"\nLog formats: {LogFormats.Names}");
            Console.WriteLine("Settings OK.");
            return 0;
        });
        return command;
    }
}
```

### Step 5: the tests use the real setup

In `Sentinel.Tests/Scanner.cs`, replace `DefaultRules` and `Scan` so the rules are built by the same `Detection.Build` the app uses, and the parser comes from `LogFormats`:

```csharp
    // Built exactly as the app builds them (S19), from default settings without list files.
    public static IEnumerable<DetectionRule> DefaultRules()
    {
        var config = new SentinelConfig { Allowlist = null, Blocklist = null };
        List<string> problems = [];
        return Detection.Build(config, problems)?.Engine.Rules
               ?? throw new InvalidOperationException(string.Join("; ", problems));
    }

    public static List<Alert> Scan(IEnumerable<string> lines, IEnumerable<DetectionRule>? rules = null)
    {
        List<string> all = [.. lines];
        string first = all.First(l => !string.IsNullOrWhiteSpace(l) && !l.StartsWith('#'));
        ILogParser parser = LogFormats.Detect(first) ?? throw new InvalidOperationException($"No parser for: {first}");

        var summary = new ScanSummary();
        var engine = new RuleEngine(rules ?? DefaultRules());
        List<Alert> alerts = [];
        engine.AlertRaised += (_, alert) => alerts.Add(alert);
        engine.Run(all.ParseWith(parser, summary)
                      .DropDuplicates(TimeSpan.FromMinutes(10), summary)
                      .Enrich(new GeoLookup())
                      .OrderBy(e => e.Timestamp));
        return alerts;
    }
```

And a test for an internal type, `Sentinel.Tests/SlidingWindowTests.cs`:

```csharp
namespace Sentinel.Tests;

// SlidingWindow and ITimestamped are internal to Sentinel.Core (S19). This project can still use
// them because Sentinel.Core.csproj names it in <InternalsVisibleTo>.
public class SlidingWindowTests
{
    private sealed record Tick(DateTimeOffset Timestamp) : ITimestamped;

    private static readonly DateTimeOffset Start = new(2026, 11, 14, 8, 0, 0, TimeSpan.Zero);

    [Fact]
    public void Items_older_than_the_window_drop_out()
    {
        var window = new SlidingWindow<Tick>(TimeSpan.FromMinutes(10));

        window.Add(new Tick(Start));
        window.Add(new Tick(Start.AddMinutes(5)));
        window.Add(new Tick(Start.AddMinutes(12)));   // the first one is now 12 minutes old

        Assert.Equal(2, window.Count);
    }

    [Fact]
    public void An_item_exactly_one_window_old_is_still_in()
    {
        var window = new SlidingWindow<Tick>(TimeSpan.FromMinutes(10));

        window.Add(new Tick(Start));
        window.Add(new Tick(Start.AddMinutes(10)));

        Assert.Equal(2, window.Count);
    }
}
```

## Run it

From the solution folder, everything is tested at once:

```text
$ dotnet test
Running tests from Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64)
[+43/x0/?0] Sentinel.Tests.dll (net10.0|x64)(2s)
Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64) passed (2s 758ms)
Test run summary: Passed!
  total: 43
  failed: 0
  succeeded: 43
  skipped: 0
  duration: 3s 020ms

```

S18's golden tests pass unchanged: the rules built by `Detection` give the same alerts as the ones `Scanner` used to build by hand. The command-line app, from inside `Sentinel`:

```text
$ dotnet run -- --help
Description:
  Sentinel: finds attacks in authentication logs.

Usage:
  Sentinel [command] [options]

Options:
  --config <config>  Settings file to use instead of sentinel.json
  -?, -h, --help     Show help and usage information
  --version          Show version information

Commands:
  scan <log>    Check a whole log once and print the alerts.
  follow <log>  Check new lines as they're written to a log, until Ctrl+C.
  report <log>  Summarize a log: top attackers, targeted accounts, failures per hour.
  rules         List the detection rules and whether each one is on, then check the settings.
```

```text
$ dotnet run -- scan --help
Description:
  Check a whole log once and print the alerts.

Usage:
  Sentinel scan <log> [options]

Arguments:
  <log>  The log file to scan

Options:
  -t, --threshold <threshold>  Failures that count as brute force (default: from the settings, else 5)
  --high-alerts <high-alerts>  Also append HIGH alerts to this file
  --stream                     Read the log once without keeping it in memory (for very large logs)
  --quarantine                 Write malformed lines to quarantine.txt
  --measure                    Print the time taken and the peak memory used
  -?, -h, --help               Show help and usage information
  --config <config>            Settings file to use instead of sentinel.json
```

`--config` appears under every command because it's `Recursive`. Scanning is the same as before, with the command word in front:

```text
$ dotnet run -- scan data/auth.log
Format: Harbor portal (key=value)
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium): 5 accounts from one address within 60 seconds
  Scripted client (Low)
  Login from blocklisted address (High): 3 addresses

15 events, 11 failures, 1 malformed and 0 ignored lines skipped, 0 duplicates dropped
Covers 00:11:37
Malformed lines by reason:
  bad timestamp                     1

[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
>>> Paging on-call: Possible account takeover
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
1 HIGH alert(s): look at these first.
Busiest 15 minutes: 3 alerts, up to 08:04:05

Rule state after the scan:
  Brute force                           5 keys
  Possible account takeover             5 keys
  Credential stuffing                   3 keys
  Scripted client                       0 keys
  Login from blocklisted address        0 keys
```

Every sample log from S1 to S17 was scanned with the old program and the new `scan` command, and the alerts, summaries and held-back repeats were identical. The old `dotnet run -- data/auth.log 3 high.txt` is now `dotnet run -- scan data/auth.log --threshold 3 --high-alerts high.txt`: longer, and readable by someone who's never seen it.

The `rules` command shows what a settings file does before you scan with it. S16's `night.json`:

```text
$ dotnet run -- rules --config night.json
  on   Brute force (Medium): 3 failures within 10 minutes
  on   Possible account takeover (High): a success after 3+ failures
  on   Credential stuffing (Medium): 5 accounts from one address within 60 seconds
  off  Scripted client (Low)
  on   Login from blocklisted address (High): 3 addresses

Log formats: Harbor portal (key=value); OpenSSH sshd (syslog, year 2026, UTC); VPN (CSV)
Settings OK.
```

Mistakes are caught before any command runs, with exit code 1:

```text
$ dotnet run -- scan data/nope.log
File does not exist: 'data/nope.log'.

$ dotnet run -- scan data/auth.log -t 0
--threshold must be 1 or more.

$ dotnet run -- scna data/auth.log
'scna' was not matched. Did you mean one of the following?
scan

Required command was not provided.
Unrecognized command or argument 'scna'.
Unrecognized command or argument 'data/auth.log'.
```

(Each is followed by the command's help text, cut here.) `follow` works as in S17, including Ctrl+C:

```text
live.log is empty; assuming the Harbor portal (key=value) format.
Format: Harbor portal (key=value)
Rules:
  Brute force (Medium): 5 failures within 10 minutes
  Possible account takeover (High): a success after 5+ failures
  Credential stuffing (Medium): 5 accounts from one address within 60 seconds
  Scripted client (Low)
  Login from blocklisted address (High): 3 addresses

Following live.log (Ctrl+C to stop)
[MEDIUM] Brute force: vchen, 5 failures in 2s from 203.0.113.77
[HIGH]   Possible account takeover: vchen, 5 failures then success from 203.0.113.77 (NL)
>>> Paging on-call: Possible account takeover
[HIGH]   Log went quiet: no lines for 5s (since 09:26:40 UTC)
... 6 lines, 3 alerts, 0 waiting

Stopped after reading 8 lines.
8 events, 5 failures, 0 malformed and 0 ignored lines skipped, 0 duplicates dropped
Covers 00:00:12
The log was rotated (truncated or replaced) 1 time(s) while following.
2 HIGH alert(s): look at these first.
Busiest 15 minutes: 3 alerts, up to 09:26:45
```

## How it works

### Projects, references and the solution

Each `.csproj` builds one thing: a library (`.dll` only) or an app (a `.dll` with a `Main`). A `ProjectReference` says "I use that project's public types; build it first". References only go one way: the library knows nothing about the app or the tests, which is what makes it reusable. If the library ever tried to use something from the app, the build would refuse: that would be a circle.

The `.slnx` file is the newer, XML form of a solution file; .NET 10 creates it by default. Visual Studio, Rider and VS Code's C# Dev Kit all open it, and show the three projects together.

### What `internal` is for

`public` is a promise: other code may use this, so changing it may break them. `internal` says the opposite: this is an implementation detail; it can change shape tomorrow. Keeping the public surface small makes a library easier to learn (fewer types to look at) and easier to change. A useful test: if the app or the service needs it, it's public; if only the library's own classes use it, it's internal.

`public` types may use `internal` ones in their private parts (`BruteForceRule` holds a `KeyedWindows` field), and a public class may even implement an internal interface (`Alert` is `ITimestamped`). What's not allowed is exposing them: a public method can't return a `SlidingWindow`, because callers couldn't name the type. The compiler checks this.

### What moved and what stayed

The line between library and app follows one question: **would a different front end need this?** A web API needs to pick formats, build rules, load lists and run reports, so those are in the library. It doesn't need bar charts drawn with `#`, "Paging on-call" lines or exit codes, so those stay in the app. The library returns data and problems; the app decides how to show them.

### System.CommandLine

Options and arguments are objects, created once (`static readonly`) and added to commands. `parsed.GetValue(Threshold)` reads one after parsing, already converted to `int?`. Everything that can be checked without running the command is checked during parsing: missing arguments, files that don't exist (`AcceptExistingOnly`), numbers that aren't numbers, validators like `--threshold must be 1 or more`. A command's action only runs when the command line is valid, so it doesn't need to repeat those checks.

`SetAction` takes a method that returns the exit code: `int` for `scan`, `Task<int>` for `follow`. Async actions also receive a `CancellationToken` that System.CommandLine cancels on Ctrl+C (and when the system asks the process to stop). `ProcessTerminationTimeout` is how long it waits for the action to finish after that before ending the process anyway; 30 seconds is enough for `follow` to drain its channel.

> [!PITFALL]
> **Moving code and changing it at the same time.** If the alerts change after a refactor like this, you want to know whether the move did it or an "improvement" did. Do the move first (Step 1 builds and passes the tests with nothing else changed), then the changes, checking the alerts after each. That's what S18's golden tests are for.

> [!PITFALL]
> **A library that prints.** `Console.WriteLine` in a library looks harmless until the library runs in a web service, where nobody reads the console and the text ends up mixed into the server's own logs. Libraries return results, problems and exceptions; the program that called them decides what to show.

> [!NOTE]
> The library's classes are still in namespace `Sentinel`, not `Sentinel.Core`. A project's name and its namespaces don't have to match; `<RootNamespace>` sets the namespace that new files get by default. Keeping `Sentinel` meant no file had to change when it moved.

> [!INTERVIEW]
> "How would you structure a .NET tool that will later also run as a service?" Put the domain logic in a class library with a small public surface (`internal` for implementation details, `InternalsVisibleTo` for the test project only), keep I/O decisions like console output in the front ends, have a thin command-line app with real subcommands and validation (System.CommandLine) and later a service project both reference the library, and keep tests in their own project referencing the library, all in one solution so one `dotnet build` and `dotnet test` cover everything.

> [!CHALLENGE]
> 1. Let `scan` take several logs: `scan data/auth.log data/ssh.log data/typo.log`. Scan each one separately, and return the "worst" exit code: 1 if any scan failed, else 2 if any found something, else 0.
> 2. `IpStats` is only public because the `report` command counts addresses with it. Add a method to `Reports` that returns just the three numbers the report prints, use it, and make `IpStats` internal.
> 3. Think about it: `DetectionRule` is public and abstract, with a `protected Raise` method. What does that allow code outside the library to do, and is that something you want?

> [!CHECK]
> - What is the difference between a solution and a project?
> - Why does the test project reference `Sentinel.Core` and not `Sentinel`?
> - What does `internal` promise, and what does `InternalsVisibleTo` change?
> - Why don't `Detection.Build` and `LogFormats` print anything?

## Solution: several logs, and a smaller public surface

Try the challenge before reading this.

**1.** The argument becomes an array with an arity of "one or more":

```csharp
    // Challenge 1: one or more logs. meaning: Arity = how many values the argument takes.
    private static readonly Argument<FileInfo[]> Logs = new Argument<FileInfo[]>("logs")
    {
        Description = "The log file(s) to scan",
        Arity = ArgumentArity.OneOrMore,
    }.AcceptExistingOnly();
```

`Run` loops over the logs, and the body of the old `Run` becomes `ScanOne(parsed, log)`:

```csharp
    // Each log is scanned on its own, with fresh rules: an attack can't be pieced together from
    // two unrelated files. The exit code is the worst one: 1 if any scan failed, else 2 if any found something.
    private static int Run(CommandLineResult parsed)
    {
        FileInfo[] logs = parsed.GetRequiredValue(Logs);
        int worst = 0;
        foreach (FileInfo log in logs)
        {
            if (logs.Length > 1)
                Console.WriteLine($"=== {log.Name}");
            int code = ScanOne(parsed, log);
            worst = (worst, code) switch
            {
                (1, _) or (_, 1) => 1,
                (2, _) or (_, 2) => 2,
                _ => 0,
            };
            if (logs.Length > 1)
                Console.WriteLine();
        }
        return worst;
    }

    private static int ScanOne(CommandLineResult parsed, FileInfo log)
    {
        var clock = Stopwatch.StartNew();
        bool stream = parsed.GetValue(Stream);
```

Each log gets its own `Detection` (inside `ScanOne`), so rule state from one file never mixes with the next:

```text
$ dotnet run -- scan data/auth.log data/ssh.log data/typo.log
=== auth.log
[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
>>> Paging on-call: Possible account takeover
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
=== ssh.log
[MEDIUM] Credential stuffing: 198.51.100.66 tried 5 accounts in 8s
[MEDIUM] Brute force: deploy, 5 failures in 16s from 198.51.100.66
[HIGH]   Possible account takeover: deploy, 5 failures then success from 198.51.100.66 (US)
>>> Paging on-call: Possible account takeover
=== typo.log
No alerts.
$ echo $?
2
```

(the rest of each scan's output is cut here.)

**2.** In `Reports.cs`, a record for the answer and a method that hides how it's counted:

```csharp
public record AddressSummary(int Seen, int NeverLoggedIn, int NeverLoggedInManyUsers);
```

```csharp
    // Challenge 2: how many addresses, and how many never logged in (with 3+ accounts tried).
    // IpStats does the counting, but it's internal now: callers only see the answer.
    public static AddressSummary Addresses(IEnumerable<AuthEvent> events)
    {
        Dictionary<IPAddress, IpStats> byIp = IpStats.Collect(events);
        return new AddressSummary(
            byIp.Count,
            byIp.Values.Count(s => s.Successes == 0),
            byIp.Values.Count(s => s.Successes == 0 && s.Users.Count >= 3));
    }
```

In `ReportCommand.Print`, the first four lines become:

```csharp
        AddressSummary a = Reports.Addresses(events);
        Console.WriteLine($"\nAddresses: {a.Seen:N0} seen, {a.NeverLoggedIn:N0} never logged in, {a.NeverLoggedInManyUsers:N0} of those tried 3+ accounts");
```

Then change `public sealed class IpStats` to `internal`. It builds, and `report data/day.log` prints the same `Addresses: 1,375 seen, 2 never logged in, 1 of those tried 3+ accounts`. If anything outside the library still used `IpStats`, the build would have said where.

**3.** Anyone with the library can write their own rule: inherit from `DetectionRule`, implement `Evaluate`, and use `Raise` to make alerts in the standard shape. A company could add a rule for its own VPN without changing Sentinel. That's an intended extension point, so it stays public; `protected` keeps `Raise` usable only by rules, not by any code that has a rule. What they **can't** do is reach the internal helpers like `SlidingWindow`, so a custom rule has to bring its own counting, or the library has to decide to make the window public too. Deciding what's an extension point, on purpose, is part of designing a library.

## Checkpoint

S19 done: a solution with three projects, the detection logic in a library with a deliberate public surface, setup code that any front end can call, a command-line app with four real subcommands, help and validation, and tests that build rules the same way the app does. Next: **S20, DI and options**.
