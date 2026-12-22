---
title: "S18: Testing detection rules"
group: "Arc 4: Robust and secure"
summary: xUnit tests with fixed logs and TimeProvider for controllable time.
---
## Why

Every lesson so far ended the same way: run Sentinel on the sample logs and check by eye that the alerts are still the same. That worked for 17 lessons, but it doesn't scale, and it has already let mistakes through: a refactor that quietly changes one alert in fifty is easy to miss when you're reading output.

A detection tool can be wrong in two directions, and both matter:

- **A missed attack** (false negative). The rule that used to catch the brute force on `jsmith` stops firing after a change. Nobody notices until the incident report.
- **A false alarm** (false positive). The rule fires on a person who mistyped their password twice before coffee. Too many of those and the team stops reading alerts, which is how real attacks get missed too.

Automated tests check both, every time, in about a second. In this lesson Sentinel gets a test project with four kinds of test:

- **Rule tests.** Small, hand-made sets of lines for each rule: the attack (must fire) and the normal behaviour next to it (must not).
- **Golden tests.** Every sample log from earlier lessons, with its exact expected alerts saved in a file, plus an hour of ordinary traffic that must raise **nothing**.
- **Time tests.** S17's quiet-log alert waits minutes. With a fake clock the test moves time forward by hand and runs instantly.
- **Safety tests.** The defences against hostile input from S10, S15 and S16, pinned down exactly.

## Pseudocode

- Create `Sentinel.Tests` next to `Sentinel`, referencing it, with xUnit and a fake `TimeProvider`.
- `Scanner.Scan(lines, rules)`: lines in, alerts out, nothing printed.
- One test class per rule: hits and near-misses.
- `GoldenLogTests`: each `TestData/x.log` must produce exactly `TestData/x.expected`; a switch accepts new output on purpose.
- `QuietLogWatchTests`: advance a `FakeTimeProvider` and check when the alert appears.
- Break a rule on purpose and watch the tests catch it.

## Code

This lesson starts from the end of S17, including its challenge.

### Step 1: a test project

Tests live in their own project, next to the program, so they're never shipped with it. Go to the folder that **contains** your `Sentinel` folder, install the xUnit v3 templates once, and create the project:

```text
$ cd ..
$ dotnet new install xunit.v3.templates
$ dotnet new xunit3 -n Sentinel.Tests
$ cd Sentinel.Tests
$ dotnet add reference ../Sentinel/Sentinel.csproj
$ dotnet add package Microsoft.Extensions.TimeProvider.Testing
$ rm UnitTest1.cs                     # Windows PowerShell: Remove-Item UnitTest1.cs
$ mkdir TestData
```

The folders now look like this:

```text
Sentinel/              the program from S0 to S17
Sentinel.Tests/        the tests
  TestData/            sample logs and their expected alerts
```

Add the `TestData` line to `Sentinel.Tests.csproj`, so the files are copied next to the test program when it builds. The whole file (your version numbers may be newer):

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>

  <ItemGroup>
    <Content Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />
    <!-- The golden logs and their expected alerts travel with the test program. -->
    <None Include="TestData/**" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageReference Include="xunit.v3.mtp-v2" Version="4.0.4" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Sentinel\Sentinel.csproj" />
  </ItemGroup>

</Project>
```

The template also made `global.json` (it tells `dotnet test` to use the newer Microsoft Testing Platform runner) and `xunit.runner.json` (xUnit settings, empty for now). Leave both as they are.

### Step 2: `Scanner.cs`, a helper for tests

```csharp
namespace Sentinel.Tests;

// Runs Sentinel's rules over log lines and returns the alerts, with nothing printed and no files
// written: just "these lines in, these alerts out", which is what a test wants to check.
internal static class Scanner
{
    public static readonly DateTimeOffset Start = new(2026, 11, 14, 8, 0, 0, TimeSpan.Zero);

    // The standard rules, as the program builds them with default settings.
    public static List<DetectionRule> DefaultRules() =>
    [
        new BruteForceRule(),
        new SuccessAfterFailuresRule(),
        new CredentialStuffingRule(),
        new ScriptedClientRule(),
    ];

    public static List<Alert> Scan(IEnumerable<string> lines, IEnumerable<DetectionRule>? rules = null)
    {
        List<string> all = [.. lines];
        ILogParser[] parsers = [new PortalLogParser(), new SshdLogParser(year: 2026), new VpnCsvParser()];
        string first = all.First(l => !string.IsNullOrWhiteSpace(l) && !l.StartsWith('#'));
        ILogParser parser = parsers.First(p => p.CanParse(first));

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

    // One portal line, `seconds` after Start.
    public static string Line(int seconds, string outcome, string user, string ip = "203.0.113.45") =>
        $"{Start.AddSeconds(seconds):yyyy-MM-ddTHH:mm:ssZ} {outcome} user={user} ip={ip} method=password";
}
```

### Step 3: `RuleTests.cs`

```csharp
namespace Sentinel.Tests;

// Each rule: the attack it's for (it must fire), and the normal behaviour next to it (it must NOT).
public class BruteForceRuleTests
{
    [Fact]
    public void Five_failures_in_a_minute_raise_one_medium_alert()
    {
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 10, "FAIL", "jsmith"))];

        List<Alert> alerts = Scanner.Scan(lines, [new BruteForceRule()]);

        Alert alert = Assert.Single(alerts);
        Assert.Equal(Severity.Medium, alert.Severity);
        Assert.Equal("jsmith", alert.Subject);
    }

    [Fact]
    public void Four_failures_are_not_enough()
    {
        List<string> lines = [.. Enumerable.Range(0, 4).Select(i => Scanner.Line(i * 10, "FAIL", "jsmith"))];

        Assert.Empty(Scanner.Scan(lines, [new BruteForceRule()]));
    }

    [Fact]
    public void Five_failures_spread_over_eleven_minutes_are_not_brute_force()
    {
        // Someone who keeps forgetting their password over a coffee break: a false positive to avoid.
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 165, "FAIL", "jsmith"))];

        Assert.Empty(Scanner.Scan(lines, [new BruteForceRule()]));
    }

    [Fact]
    public void User_names_in_different_case_are_one_user()
    {
        string[] spellings = ["jsmith", "JSmith", "JSMITH", "jSmith", "Jsmith"];
        List<string> lines = [.. spellings.Select((name, i) => Scanner.Line(i * 3, "FAIL", name))];

        Assert.Single(Scanner.Scan(lines, [new BruteForceRule()]));
    }

    // meaning: [Theory] + [InlineData] = one test method, run once for each set of values.
    [Theory]
    [InlineData(3)]
    [InlineData(5)]
    [InlineData(8)]
    public void Alert_comes_exactly_at_the_threshold(int threshold)
    {
        List<string> lines = [.. Enumerable.Range(0, threshold).Select(i => Scanner.Line(i, "FAIL", "jsmith"))];

        Assert.Single(Scanner.Scan(lines, [new BruteForceRule(threshold)]));             // at the threshold: one alert
        Assert.Empty(Scanner.Scan(lines[..^1], [new BruteForceRule(threshold)]));        // one failure fewer: none
    }
}

public class SuccessAfterFailuresRuleTests
{
    [Fact]
    public void Success_right_after_five_failures_is_high()
    {
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 5, "FAIL", "jsmith")),
                              Scanner.Line(30, "OK", "jsmith")];

        Alert alert = Assert.Single(Scanner.Scan(lines, [new SuccessAfterFailuresRule()]));
        Assert.Equal(Severity.High, alert.Severity);
    }

    [Fact]
    public void Success_long_after_the_failures_is_not_a_takeover()
    {
        // Failed five times, gave up, came back after lunch and logged in fine.
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 5, "FAIL", "jsmith")),
                              Scanner.Line(60 * 60, "OK", "jsmith")];

        Assert.Empty(Scanner.Scan(lines, [new SuccessAfterFailuresRule()]));
    }
}

public class CredentialStuffingRuleTests
{
    [Fact]
    public void Five_accounts_from_one_address_in_a_minute_is_stuffing()
    {
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 2, "FAIL", $"user{i}", "192.0.2.200"))];

        Alert alert = Assert.Single(Scanner.Scan(lines, [new CredentialStuffingRule()]));
        Assert.Equal("192.0.2.200", alert.Subject);
    }

    [Fact]
    public void One_account_failing_five_times_is_not_stuffing()
    {
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 2, "FAIL", "jsmith", "192.0.2.200"))];

        Assert.Empty(Scanner.Scan(lines, [new CredentialStuffingRule()]));
    }

    [Fact]
    public void Five_accounts_from_five_addresses_is_not_stuffing()
    {
        // An office where five people mistype at once, each from their own machine.
        List<string> lines = [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i * 2, "FAIL", $"user{i}", $"192.0.2.{10 + i}"))];

        Assert.Empty(Scanner.Scan(lines, [new CredentialStuffingRule()]));
    }
}
```

### Step 4: `GoldenLogTests.cs`

```csharp
namespace Sentinel.Tests;

// Golden tests: a whole sample log in, the exact alert lines out, compared with a saved file.
// When a change alters the output on purpose, look at the difference, and if it's right,
// save the new output as the expected file. If it's not on purpose, the test just caught a bug.
public class GoldenLogTests
{
    [Theory]
    [InlineData("brute-force-takeover")]   // S3: five failures then a success
    [InlineData("paced")]                  // S9: paced to dodge a fixed window
    [InlineData("evasion")]                // S4: case tricks, IPv4-mapped addresses, re-sent lines
    [InlineData("ssh")]                    // S7: another format, the same attacks
    [InlineData("normal-hour")]            // an hour of ordinary logins: must raise NOTHING
    public void Alerts_match_the_expected_file(string name)
    {
        string[] log = File.ReadAllLines(Path.Combine("TestData", $"{name}.log"));
        string expectedPath = Path.Combine("TestData", $"{name}.expected");
        string[] expected = File.Exists(expectedPath) ? File.ReadAllLines(expectedPath) : [];

        string[] actual = [.. Scanner.Scan(log).Select(alert => alert.ToString())];

        // To accept new output on purpose: SENTINEL_ACCEPT=1 dotnet test, then review the diff in git.
        if (Environment.GetEnvironmentVariable("SENTINEL_ACCEPT") == "1")
        {
            string source = Path.Combine(ProjectFolder(), "TestData", $"{name}.expected");
            File.WriteAllLines(source, actual);
            return;
        }

        Assert.Equal(expected, actual);
    }

    // The test runs from bin/Debug/net10.0; the files to update are in the project folder.
    private static string ProjectFolder([System.Runtime.CompilerServices.CallerFilePath] string here = "") =>
        Path.GetDirectoryName(here)!;
}
```

Copy the sample logs into `TestData`, giving each the name used in the test:

```text
$ cp ../Sentinel/data/auth.log    TestData/brute-force-takeover.log
$ cp ../Sentinel/data/paced.log   TestData/paced.log
$ cp ../Sentinel/data/evasion.log TestData/evasion.log
$ cp ../Sentinel/data/ssh.log     TestData/ssh.log
```

(In PowerShell, `Copy-Item` takes the same two paths.) The normal-traffic log is one hour from S11's `day.log`, without the monitoring account, which fails every minute by design and which the program skips through its allowlist. On macOS or Linux:

```bash
grep '^2026-11-17T10:' ../Sentinel/data/day.log | grep -v healthcheck > TestData/normal-hour.log
```

In PowerShell:

```powershell
Select-String -Path ../Sentinel/data/day.log -Pattern '^2026-11-17T10:' | Where-Object { $_.Line -notmatch 'healthcheck' } | ForEach-Object { $_.Line } | Set-Content TestData/normal-hour.log
```

That's 3,172 ordinary logins and failures. There are no `.expected` files yet: the first run creates them.

### Step 5: `QuietLogWatchTests.cs`

```csharp
using Microsoft.Extensions.Time.Testing;

namespace Sentinel.Tests;

// QuietLogWatch is about minutes passing. With the real clock these tests would take minutes;
// with FakeTimeProvider, time only moves when the test says so.
public class QuietLogWatchTests
{
    private readonly FakeTimeProvider _time = new(new DateTimeOffset(2026, 11, 22, 3, 0, 0, TimeSpan.Zero));

    [Fact]
    public void No_alert_while_the_log_is_talking()
    {
        var watch = new QuietLogWatch(_time, TimeSpan.FromMinutes(2));

        for (int i = 0; i < 10; i++)
        {
            _time.Advance(TimeSpan.FromSeconds(90));   // a line every 90 seconds: never 2 minutes of silence
            watch.Heard();
            Assert.Null(watch.Check());
        }
    }

    [Fact]
    public void Alerts_once_after_two_minutes_of_silence()
    {
        var watch = new QuietLogWatch(_time, TimeSpan.FromMinutes(2));

        _time.Advance(TimeSpan.FromSeconds(119));
        Assert.Null(watch.Check());                 // one second short

        _time.Advance(TimeSpan.FromSeconds(1));
        Alert alert = Assert.IsType<Alert>(watch.Check());
        Assert.Equal(Severity.High, alert.Severity);
        Assert.Equal("no lines for 2m 0s (since 03:00:00 UTC)", alert.Detail);

        _time.Advance(TimeSpan.FromMinutes(10));
        Assert.Null(watch.Check());                 // still quiet, but already reported
    }

    [Fact]
    public void A_new_line_rearms_the_alert()
    {
        var watch = new QuietLogWatch(_time, TimeSpan.FromMinutes(2));
        _time.Advance(TimeSpan.FromMinutes(3));
        Assert.NotNull(watch.Check());

        watch.Heard();                               // the log came back...
        _time.Advance(TimeSpan.FromMinutes(3));
        Assert.NotNull(watch.Check());               // ...and went quiet again: a second alert
    }

    [Fact]
    public async Task The_timer_loop_raises_on_the_fake_clock()
    {
        var watch = new QuietLogWatch(_time, TimeSpan.FromMinutes(2));
        // meaning: TaskCompletionSource = a Task the test completes by hand, here from the alert callback.
        var raised = new TaskCompletionSource<Alert>(TaskCreationOptions.RunContinuationsAsynchronously);
        using var stop = new CancellationTokenSource();
        Task running = watch.RunAsync(alert => raised.TrySetResult(alert), stop.Token);

        for (int s = 0; s < 120; s++)
            _time.Advance(TimeSpan.FromSeconds(1));   // two minutes pass, one timer tick at a time

        // The loop runs on another thread; give it up to 5 real seconds to notice.
        Alert alert = await raised.Task.WaitAsync(TimeSpan.FromSeconds(5), TestContext.Current.CancellationToken);
        Assert.Equal("Log went quiet", alert.Title);

        await stop.CancelAsync();
        await running;   // and it stops cleanly when cancelled
    }
}
```

### Step 6: `SafetyTests.cs`

```csharp
namespace Sentinel.Tests;

// The defensive helpers from S10, S15 and S16. Small functions, but each stands between an
// attacker's text and a person: worth pinning down exactly.
public class SafetyTests
{
    [Theory]
    [InlineData("=HYPERLINK(\"http://203.0.113.5\",\"x\")", "\"'=HYPERLINK(\"\"http://203.0.113.5\"\",\"\"x\"\")\"")]
    [InlineData("+1", "'+1")]
    [InlineData("-2", "'-2")]
    [InlineData("@SUM(A1)", "'@SUM(A1)")]
    [InlineData("jsmith", "jsmith")]
    [InlineData("a,b", "\"a,b\"")]
    public void Csv_cells_never_start_a_formula(string value, string expected) =>
        Assert.Equal(expected, CsvAlertSink.Cell(value));

    [Theory]
    [InlineData("plain text")]
    [InlineData("\u001b[2J\u001b[1;1HALL CLEAR")]
    [InlineData(@"back\slash and \x41 typed literally")]
    [InlineData("tab\tand\r\nnewline")]
    public void ForLog_hides_control_characters_and_can_be_undone(string text)
    {
        string safe = text.ForLog;

        Assert.DoesNotContain(safe, char.IsControl);
        Assert.Equal(text, safe.FromLog);
    }

    [Theory]
    [InlineData("", typeof(ParseResult.Ignored))]
    [InlineData("# rotated", typeof(ParseResult.Ignored))]
    [InlineData("2026-11-19T06:00:07Z FAIL user=a ip=203.0.113.300", typeof(ParseResult.Malformed))]
    [InlineData("2026-11-19T25:00:09Z FAIL user=a ip=203.0.113.30", typeof(ParseResult.Malformed))]
    [InlineData("2026-11-19T06:00:09Z FAIL user=a ip=203.0.113.30", typeof(ParseResult.Parsed))]
    public void Portal_lines_get_the_right_kind_of_result(string line, Type expected) =>
        Assert.IsType(expected, AuthEvent.Parse(line));

    [Theory]
    [InlineData("jsmith", "jsmith")]
    [InlineData("Tide$Pool88", "[hidden, length 11]")]
    public void Names_that_look_like_passwords_are_hidden(string name, string shown) =>
        Assert.Equal(shown, name.Redacted);
}
```

## Run it

First, create the expected files from the current output. On macOS or Linux:

```text
$ SENTINEL_ACCEPT=1 dotnet test
```

In PowerShell: `$env:SENTINEL_ACCEPT = "1"; dotnet test; Remove-Item Env:SENTINEL_ACCEPT`.

**Don't trust them yet.** Open each `TestData/*.expected` and compare it with the alerts you saw in the lessons. `brute-force-takeover.expected` should hold S6's three alerts:

```text
[MEDIUM] Brute force: jsmith, 5 failures in 14s from 203.0.113.45
[HIGH]   Possible account takeover: jsmith, 5 failures then success from 203.0.113.45 (NL)
[MEDIUM] Credential stuffing: 192.0.2.200 tried 5 accounts in 3s
```

and `normal-hour.expected` should be empty. Once they're right, they're the definition of "correct". From now on, run the tests normally:

```text
$ dotnet test
Running tests from Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64)
Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64) passed (1s 061ms)

Test run summary: Passed!
  total: 38
  failed: 0
  succeeded: 38
  skipped: 0
  duration: 1s 355ms
```

38 tests (each `[InlineData]` row counts as one) in about a second, including two minutes of fake silence.

### Break it on purpose

A test you've never seen fail might not be testing anything. In `Sentinel/BruteForceRule.cs`, make a one-character mistake that's easy to make in real life, `<` to `<=`:

```csharp
        if (recent.Count <= FailureThreshold) return null;   // a bug: now it needs 6 failures, not 5
```

and run the tests again:

```text
$ dotnet test
...
failed Sentinel.Tests.BruteForceRuleTests.Five_failures_in_a_minute_raise_one_medium_alert (1ms)
  from Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64)
  Assert.Single() Failure: The collection was empty
...
failed Sentinel.Tests.GoldenLogTests.Alerts_match_the_expected_file(name: "evasion") (106ms)
  from Sentinel.Tests/bin/Debug/net10.0/Sentinel.Tests.dll (net10.0|x64)
  Assert.Equal() Failure: Collections differ at index 0
              ↓ (pos 1)
  Expected: "[MEDIUM] Brute force: Jsmith, 5 failures in 12s fr"···
  Actual:   "[HIGH]   Possible account takeover: JSmith, 5 fail"···
...

Test run summary: Failed!
  total: 38
  failed: 9
  succeeded: 29
  skipped: 0
  duration: 1s 046ms
```

Nine tests point at the problem, from different angles: the rule test says the alert didn't happen at all, and the golden test shows the brute-force line missing from the evasion log. Change it back, and all 38 pass.

## How it works

### Arrange, act, assert

Each test has the same three parts, often separated by a blank line: **arrange** (make the lines and the rule), **act** (scan), **assert** (check the result). `Assert.Single` checks there's exactly one item and returns it, so the next lines can check its details. `Assert.Empty`, `Assert.Equal`, `Assert.Null` and `Assert.IsType` do what their names say, and when they fail, they print what they expected and what they got.

Test names are sentences: `Five_failures_spread_over_eleven_minutes_are_not_brute_force`. When one fails, its name tells you what broke before you open the file.

### Near-misses are tests too

For every "must fire" test there's a "must not" next to it, as close to the line as possible: four failures (one fewer), five failures over eleven minutes (just outside the window), five accounts from five addresses (the same count, a different shape). These are where a rule's real behaviour is decided. A rule that fires on everything passes every "must fire" test.

### Golden files

A golden test compares the complete output with a saved copy. It doesn't explain **why** an alert is right; the rule tests do that. What it does is notice **any** change, including ones nobody thought to write a test for: a different order, a changed message, an alert that appears in the evasion log for the first time.

When you change the output on purpose (a better alert message, say), run with `SENTINEL_ACCEPT=1`, then look at the difference in the `.expected` files before you commit them. With git, `git diff` shows exactly which alert lines changed. `[CallerFilePath]` gives the path of the source file at build time, which is how the test finds the project folder from inside `bin/Debug/net10.0`.

### Controlling time

`QuietLogWatch` never asks the computer for the time: it asks the `TimeProvider` it was given (S17). In the program that's the real clock. In the test it's a `FakeTimeProvider` that starts at 03:00:00 and only moves when `Advance` is called. "Two minutes of silence" becomes one line of code, the test can check the exact second the alert appears (119 seconds: nothing; 120: alert), and the detail text is predictable, so it can be compared exactly.

The `PeriodicTimer` in `RunAsync` follows the fake clock too: each `Advance` of one second is one tick. The timer loop runs on another thread, so the test waits for the alert with a real 5-second limit. It normally arrives in a millisecond; the limit only matters when something is broken, and then the test fails instead of hanging forever.

> [!PITFALL]
> **Tests that depend on the real clock or on luck.** `Thread.Sleep(120_000)` makes a test two minutes long. A short `Task.Delay` "to let the other thread catch up" works on your machine and fails on a busy build server. A test that sometimes fails is worse than none, because people learn to ignore it. Pass in a `TimeProvider`, and wait for an actual signal (here a `TaskCompletionSource`) with a generous limit.

> [!PITFALL]
> **Accepting golden output without reading it.** `SENTINEL_ACCEPT=1` turns whatever the code does now into "correct". If a bug is already there, it's now in the expected file too. Always read the difference before you commit it.

> [!NOTE]
> The test project references `Sentinel` like a library, even though it's a program. That works because the test calls Sentinel's classes (`BruteForceRule`, `AuthEvent`, `QuietLogWatch`) directly, not `Main`. It's one more reason S6 to S17 kept the logic in small classes and `Program.cs` thin: everything worth testing can be reached.

> [!INTERVIEW]
> "How do you test detection logic?" Unit tests per rule with hand-made events, covering both the attack and the closest legitimate behaviour (exactly at and just below thresholds, just outside time windows); golden tests that replay recorded sample logs and compare complete output; a known-good traffic sample that must produce no alerts, to catch false positives; time injected through an abstraction like `TimeProvider` so windows and timeouts can be tested instantly and deterministically; and a deliberate mutation to prove the tests can fail.

> [!CHALLENGE]
> 1. Add a golden test for S10's VPN export, `data/vpn-mixed.csv`. Watch the file name: the test looks for `<name>.log`.
> 2. Write tests for S17's `LogTail`: it should yield nothing for half a line, then the whole line once it's finished; and after the file is emptied, it should read the next line from the start and count one rotation. (`LogTail` uses `Task.Delay`, so give it `TimeProvider.System` and a temporary file.)
> 3. Think about it: `normal-hour.log` raises no alerts today. What would it mean if a change made it raise one?

> [!CHECK]
> - Why does every "must fire" test have a "must not fire" test next to it?
> - What does a golden test catch that a rule test doesn't, and the other way round?
> - How does the quiet-log test check two minutes of silence without waiting two minutes?
> - Why break a rule on purpose after writing its tests?

## Solution: VPN golden test and LogTail tests

Try the challenge before reading this.

**1.** Copy the CSV under a `.log` name (the VPN parser is picked by the header line, not the file name) and add a row:

```text
$ cp ../Sentinel/data/vpn-mixed.csv TestData/vpn-mixed.log
```

```csharp
    [InlineData("vpn-mixed")]              // S10: the VPN export, with ::ffff: addresses
```

Run once with `SENTINEL_ACCEPT=1` and check the new file against S10:

```text
[MEDIUM] Brute force: farah, 5 failures in 12s from 198.51.100.23
[HIGH]   Possible account takeover: farah, 5 failures then success from 198.51.100.23 (US)
```

**2.** `LogTailTests.cs`:

```csharp
namespace Sentinel.Tests;

// LogTail reads a real file while the test writes to it, so it uses the real clock and a
// temporary file. Each test waits at most a few seconds, and only when something is wrong.
public sealed class LogTailTests : IDisposable
{
    private readonly string _path = Path.GetTempFileName();

    public void Dispose() => File.Delete(_path);   // meaning: xUnit calls Dispose after each test

    private void Append(string text)
    {
        using var writer = new StreamWriter(_path, append: true);
        writer.Write(text);
    }

    [Fact]
    public async Task Yields_only_complete_lines()
    {
        var tail = new LogTail(_path, TimeProvider.System);
        using var stop = new CancellationTokenSource(TimeSpan.FromSeconds(5));   // a safety net
        // Two tokens: ours, and the test run's (cancelled if the run is stopped). LogTail's
        // [EnumeratorCancellation] combines them, so either one ends the loop.
        await using var lines = tail.FollowAsync(stop.Token).GetAsyncEnumerator(TestContext.Current.CancellationToken);

        Task<bool> next = lines.MoveNextAsync().AsTask();
        Append("2026-11-22T03:00:00Z FAIL user=a ip=203.0");
        await Task.Delay(600, TestContext.Current.CancellationToken);   // a couple of polls with half a line
        Assert.False(next.IsCompleted);                                  // nothing yet: the line isn't finished

        Append(".113.45 method=password\n");
        Assert.True(await next);
        Assert.Equal("2026-11-22T03:00:00Z FAIL user=a ip=203.0.113.45 method=password", lines.Current);
    }

    [Fact]
    public async Task Starts_again_after_the_file_is_emptied()
    {
        Append("old line that was there before we started\n");
        var tail = new LogTail(_path, TimeProvider.System);
        using var stop = new CancellationTokenSource(TimeSpan.FromSeconds(5));
        await using var lines = tail.FollowAsync(stop.Token).GetAsyncEnumerator(TestContext.Current.CancellationToken);

        Task<bool> next = lines.MoveNextAsync().AsTask();
        await Task.Delay(300, TestContext.Current.CancellationToken);   // let it open the file and go to the end
        File.WriteAllText(_path, "");                                    // rotation: emptied in place
        await Task.Delay(600, TestContext.Current.CancellationToken);
        Append("first\n");

        Assert.True(await next);
        Assert.Equal("first", lines.Current);
        Assert.Equal(1, tail.Rotations);
    }
}
```

Both use `GetAsyncEnumerator` to pull lines one at a time, instead of `await foreach`, so the test can start waiting for a line, write to the file, and then check what arrived. The 5-second token is a safety net: if `LogTail` never yields, the test ends with a cancellation instead of running forever. The test run's own token goes to `GetAsyncEnumerator`, which xUnit's analyzer asks for (warning xUnit1051): if you stop the test run, the loop stops too. 41 tests now pass.

**3.** Either the change found a real problem in that hour (unlikely, since it's generated as ordinary traffic) or it made a rule fire on ordinary behaviour: a new false positive. That's exactly what the normal-traffic test is for. Look at which alert appeared and which lines caused it, and decide whether the rule is too sensitive. Only accept the new output if, after looking at the lines, you'd want a person woken up for it.

## Checkpoint

S18 done: a test project with rule tests for hits and near-misses, golden logs that pin down every sample's alerts, an hour of normal traffic that must stay silent, the quiet-log alert tested in no time on a fake clock, and the input-safety helpers pinned down. Next: **S19, Project structure**.
