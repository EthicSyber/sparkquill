---
title: "S20: DI and options"
group: "Arc 5: Sentinel as a service"
summary: The generic host, a background worker and thresholds from appsettings.json.
---
## Why

`sentinel follow` (S17) watches a log until someone presses Ctrl+C. That's fine for an analyst at a terminal, but the security team wants Sentinel running all the time: started when the server boots, restarted if it crashes, stopped cleanly when the server shuts down, with its alerts in the system's logs and HIGH alerts posted to the on-call chat channel. That's a **service**, and .NET has a standard shape for one: the **generic host**.

The host brings three things that every service needs and that Sentinel has been doing by hand:

- **Configuration.** Settings from `appsettings.json`, overridden per environment, by environment variables and by **secrets** that must never be in a file in the repository, such as the chat channel's webhook address.
- **Dependency injection (DI).** Classes say what they need in their constructors; the host creates them and hands each one what it asked for. No `new` chains in `Program.cs` deciding who gets which sink.
- **A lifetime.** Start the background work, and when the system says stop (Ctrl+C, `systemctl stop`, a container shutting down), cancel it and wait for it to finish.

And because settings come from many places, they're **validated when the service starts**: a typo in a rule name should stop the service on deploy, with a clear message, not be discovered at 3 a.m. when the rule fails to fire.

## Pseudocode

- Add `Sentinel.Service`, a worker project referencing `Sentinel.Core`.
- `appsettings.json`: a `Sentinel` section (the same settings as `sentinel.json`) and a `Watch` section (which log; the webhook is a secret, so not here).
- Bind both sections to option classes, validate them with the rules from S16 and `Detection.Build`, and check them before anything starts.
- Register services: the clock, geolocation, `Detection`, the alert sinks (log entries, and a webhook pager with its own queue), and the worker.
- `ScanWorker`: S17's follow loop as a `BackgroundService`.

## Code

This lesson starts from the end of S19, including its challenge.

### Step 1: a worker project

In the solution folder:

```text
$ dotnet new worker -n Sentinel.Service
$ rm Sentinel.Service/Worker.cs                 # Windows PowerShell: Remove-Item Sentinel.Service/Worker.cs
$ dotnet add Sentinel.Service reference Sentinel.Core
$ dotnet add Sentinel.Service package Microsoft.Extensions.Http --version 10.0.16
$ dotnet add Sentinel.Service package Microsoft.Extensions.Options.DataAnnotations --version 10.0.16
$ dotnet sln add Sentinel.Service
```

The two packages add `IHttpClientFactory` and `[Required]` checking for options. Their version matches the template's `Microsoft.Extensions.Hosting` (10.0.16 when this was written; use whatever version yours has), so all the `Microsoft.Extensions` packages come from the same release. The project file:

```xml
<Project Sdk="Microsoft.NET.Sdk.Worker">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <UserSecretsId>dotnet-Sentinel.Service-(a GUID made for your project)</UserSecretsId>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.Hosting" Version="10.0.16" />
    <PackageReference Include="Microsoft.Extensions.Http" Version="10.0.16" />
    <PackageReference Include="Microsoft.Extensions.Options.DataAnnotations" Version="10.0.16" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\Sentinel.Core\Sentinel.Core.csproj" />
  </ItemGroup>
</Project>
```

The template also made `UserSecretsId`: an identifier for this project's secret store, used in Step 5.

One change in the library: the settings check in `SentinelConfig.cs` becomes public, so the service can use it on settings that came from somewhere other than `sentinel.json`:

```csharp
    // JSON can say "the threshold is -3". Types can't stop that; this can.
    // Public since S20: the service checks settings from appsettings.json with it too.
    public void Validate(string path, List<string> problems)
```

### Step 2: options and their validation

`Sentinel.Service/WatchOptions.cs`:

```csharp
using System.ComponentModel.DataAnnotations;

namespace Sentinel.Service;

// The "Watch" section of the configuration: what the service watches, and who it pages.
public sealed class WatchOptions
{
    public const string Section = "Watch";

    // meaning: [Required] = a data annotation. ValidateDataAnnotations checks it at startup.
    [Required(ErrorMessage = "Watch:LogPath is required: the log file the service follows.")]
    public string LogPath { get; set; } = "";

    // Where HIGH alerts are posted, such as a chat channel's incoming webhook. Anyone with this
    // URL can post into that channel, so it's a SECRET: it never goes in appsettings.json.
    public Uri? PagerWebhook { get; set; }
}
```

`Sentinel.Service/SentinelConfigValidator.cs`, both validators:

```csharp
using Microsoft.Extensions.Options;

namespace Sentinel.Service;

// Checks the "Sentinel" section with the same rules as sentinel.json (S16), plus everything
// Detection.Build checks: list files that exist and parse, disabled rule names that exist.
// meaning: IValidateOptions<T> = a validator the options system runs; with ValidateOnStart, at startup.
public sealed class SentinelConfigValidator : IValidateOptions<SentinelConfig>
{
    public ValidateOptionsResult Validate(string? name, SentinelConfig config)
    {
        List<string> problems = [];
        config.Validate("Sentinel", problems);
        if (problems.Count == 0)
            Detection.Build(config, problems);
        return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
    }
}

// The webhook, if there is one, must be HTTPS: alerts name accounts and addresses. Plain HTTP is
// allowed only to this machine, for testing.
public sealed class WatchOptionsValidator : IValidateOptions<WatchOptions>
{
    public ValidateOptionsResult Validate(string? name, WatchOptions options) =>
        options.PagerWebhook is { } hook && hook.Scheme != Uri.UriSchemeHttps && !hook.IsLoopback
            ? ValidateOptionsResult.Fail($"Watch:PagerWebhook must be an https:// address (it was {hook.Scheme}://{hook.Host}).")
            : ValidateOptionsResult.Success;
}
```

`Sentinel.Service/appsettings.json`:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.Hosting.Lifetime": "Information",
      "System.Net.Http.HttpClient": "Warning"
    }
  },
  // Detection settings: the same names as sentinel.json (S16).
  "Sentinel": {
    "bruteForce": { "threshold": 5, "windowMinutes": 10 },
    "quietAfterSeconds": 120,
    "allowlist": "../Sentinel/data/allow.txt",
    "blocklist": "../Sentinel/data/block.txt"
  },
  "Watch": {
    "logPath": "../Sentinel/data/live.log"
    // pagerWebhook: NOT here. It's a secret: user secrets in development, an environment variable in production.
  }
}
```

The `Sentinel` section is bound to S16's `SentinelConfig` record: the same class, the same names, the same defaults. The paths point at the command-line app's `data` folder, relative to the folder the service is started from.

### Step 3: alert sinks for a service

`Sentinel.Service/LoggerAlertSink.cs`:

```csharp
namespace Sentinel.Service;

// Alerts as log entries. A service has no one watching its console: its logs go to the system
// journal, a file or a log platform, and that's where alerts must be.
public sealed class LoggerAlertSink(ILogger<LoggerAlertSink> log) : IAlertSink
{
    public void Write(Alert alert)
    {
        LogLevel level = alert.Severity switch
        {
            Severity.High => LogLevel.Error,
            Severity.Medium => LogLevel.Warning,
            _ => LogLevel.Information,
        };
        // meaning: {Title} and friends are named placeholders, not string interpolation. The logger
        // keeps each value as a separate field, so a log platform can search "Severity = High".
        log.Log(level, "{Severity} alert: {Title}: {Detail}", alert.Severity, alert.Title, alert.Detail);
    }
}
```

`Sentinel.Service/WebhookAlertSink.cs`:

```csharp
using System.Net.Http.Json;
using System.Threading.Channels;
using Microsoft.Extensions.Options;

namespace Sentinel.Service;

// Posts HIGH alerts to the pager webhook. Write() only queues the alert; a background loop does
// the slow network part, so a slow or broken webhook can never hold up detection.
public sealed class WebhookAlertSink(
    IHttpClientFactory httpClients,
    IOptions<WatchOptions> options,
    ILogger<WebhookAlertSink> log) : BackgroundService, IAlertSink
{
    private readonly Channel<Alert> _queue = Channel.CreateBounded<Alert>(new BoundedChannelOptions(100)
    {
        FullMode = BoundedChannelFullMode.DropWrite,   // full: drop the new alert (it's still in the log)
    });

    public void Write(Alert alert)
    {
        if (alert.Severity != Severity.High || options.Value.PagerWebhook is null) return;
        if (!_queue.Writer.TryWrite(alert))
            log.LogWarning("Pager queue full: {Title} was not sent to the webhook", alert.Title);
    }

    protected override async Task ExecuteAsync(CancellationToken stop)
    {
        if (options.Value.PagerWebhook is not { } hook) return;
        // Log where alerts go, but only the host: the full URL is the secret.
        log.LogInformation("Paging HIGH alerts to a webhook on {Host}", hook.Host);
        HttpClient http = httpClients.CreateClient("pager");
        try
        {
            await foreach (Alert alert in _queue.Reader.ReadAllAsync(stop))
            {
                try
                {
                    using HttpResponseMessage response = await http.PostAsJsonAsync(hook,
                        new { text = $"[{alert.Severity}] {alert.Title}: {alert.Detail}" }, stop);
                    if (!response.IsSuccessStatusCode)
                        log.LogWarning("Webhook on {Host} answered {Status}", hook.Host, (int)response.StatusCode);
                }
                catch (HttpRequestException ex)
                {
                    log.LogWarning("Webhook on {Host} unreachable: {Error}", hook.Host, ex.Message);
                }
            }
        }
        catch (OperationCanceledException) { }   // the service is stopping
    }
}
```

### Step 4: the worker

`Sentinel.Service/ScanWorker.cs`:

```csharp
using Microsoft.Extensions.Options;

namespace Sentinel.Service;

// The service's main loop: S17's follow mode, as a BackgroundService. The host starts it when the
// service starts and cancels `stop` when the service is asked to stop.
// meaning: every constructor parameter is supplied by dependency injection, from Program.cs's registrations.
public sealed class ScanWorker(
    IOptions<WatchOptions> watchOptions,
    IOptions<SentinelConfig> settings,
    Detection detection,
    IEnumerable<IAlertSink> sinks,
    GeoLookup geo,
    TimeProvider time,
    ILogger<ScanWorker> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stop)
    {
        string path = watchOptions.Value.LogPath;
        foreach (IAlertSink sink in sinks)
            detection.Dedup.AlertPassed += (_, alert) => sink.Write(alert);

        // Wait for the log to exist (log files appear when the logging program first writes),
        // then pick its format as the command-line app does.
        while (!File.Exists(path))
        {
            log.LogWarning("Waiting for {Path} to exist", path);
            await Task.Delay(TimeSpan.FromSeconds(10), time, stop);
        }
        string? first = LogFormats.FirstContentLine(path);
        ILogParser? parser = first is null ? LogFormats.All[0] : LogFormats.Detect(first);
        if (parser is null)
        {
            // meaning: an exception out of ExecuteAsync stops the host (the default since .NET 6):
            // a service that can't do its job should fail visibly, not sit there doing nothing.
            throw new InvalidOperationException($"No parser recognizes {path}. Known formats: {LogFormats.Names}");
        }

        var summary = new ScanSummary();
        var tail = new LogTail(path, time);
        var watch = new QuietLogWatch(time, TimeSpan.FromSeconds(settings.Value.QuietAfterSeconds));
        Lock gate = new();
        Task watching = watch.RunAsync(alert =>
        {
            lock (gate) detection.Dedup.OnAlert(watch, alert);
        }, stop);

        log.LogInformation("Watching {Path} ({Format}) with {Rules} rules", path, parser.Name, detection.Engine.Rules.Count);

        // No channel here, unlike S17: every sink is quick (logging, or queueing for the webhook),
        // so the rules can run as each line arrives. The slow part, the network, has its own queue.
        long lineNumber = 0;
        await foreach (string line in tail.FollowAsync(stop))
        {
            lineNumber++;
            watch.Heard();
            switch (parser.Parse(line))
            {
                case ParseResult.Parsed(var evt):
                    evt = evt with { Country = evt.Country ?? geo.CountryFor(evt.SourceIp) };
                    summary.Count(evt);
                    if (detection.ShouldCheck(evt, summary))
                    {
                        lock (gate) detection.Engine.Process(evt);
                    }
                    break;
                case ParseResult.Ignored:
                    summary.CountIgnored();
                    break;
                case ParseResult.Malformed bad:
                    summary.CountMalformed(bad.Reason);
                    // The reason and line number, never the line itself: it's attacker-controlled text.
                    log.LogWarning("Malformed line {Line} in {Path}: {Reason}", lineNumber, path, bad.Reason);
                    break;
            }
        }

        await watching;
        foreach (IAlertSink sink in sinks)
            sink.Flush();   // sinks that write their file at the end, like S16's JSON export
        log.LogInformation("Stopped after {Lines} lines: {Events} events, {Failures} failures, {Malformed} malformed",
            lineNumber, summary.Events, summary.Failures, summary.Malformed);
    }
}
```

### Step 5: `Program.cs`, the registrations

Replace `Sentinel.Service/Program.cs`:

```csharp
using Microsoft.Extensions.Options;
using Sentinel;
using Sentinel.Service;

// meaning: the generic host = configuration + logging + dependency injection + a lifetime
// (start, run, stop cleanly on Ctrl+C or a stop signal), shared by workers and web apps.
var builder = Host.CreateApplicationBuilder(args);
builder.Logging.AddSimpleConsole(o =>
{
    o.SingleLine = true;
    o.TimestampFormat = "HH:mm:ss ";
});

// Options: sections of the configuration (appsettings.json, then appsettings.{Environment}.json,
// user secrets in Development, environment variables, the command line; later ones win).
builder.Services.AddOptions<SentinelConfig>()
    .Bind(builder.Configuration.GetSection("Sentinel"))
    .ValidateOnStart();   // check at startup, not when first used (which might be hours later)
builder.Services.AddSingleton<IValidateOptions<SentinelConfig>, SentinelConfigValidator>();

builder.Services.AddOptions<WatchOptions>()
    .Bind(builder.Configuration.GetSection(WatchOptions.Section))
    .ValidateDataAnnotations()
    .ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<WatchOptions>, WatchOptionsValidator>();

// Services: "when someone asks for X, give them this".
// meaning: AddSingleton = one shared instance for the whole run.
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<GeoLookup>();
builder.Services.AddSingleton(services =>
{
    // The settings were validated at startup, so this can't fail for a reason they'd catch.
    SentinelConfig config = services.GetRequiredService<IOptions<SentinelConfig>>().Value;
    List<string> problems = [];
    return Detection.Build(config, problems)
           ?? throw new InvalidOperationException(string.Join("; ", problems));
});

// Every IAlertSink registered here is given to ScanWorker as IEnumerable<IAlertSink>.
builder.Services.AddSingleton<IAlertSink, LoggerAlertSink>();
builder.Services.AddHttpClient("pager", http => http.Timeout = TimeSpan.FromSeconds(10));
builder.Services.AddSingleton<WebhookAlertSink>();
builder.Services.AddSingleton<IAlertSink>(services => services.GetRequiredService<WebhookAlertSink>());
builder.Services.AddHostedService(services => services.GetRequiredService<WebhookAlertSink>());

builder.Services.AddHostedService<ScanWorker>();

using IHost host = builder.Build();

// Check every ValidateOnStart option now, before anything starts, and report all the problems
// at once, plainly. (The host would check them too, but with a stack trace, one at a time.)
try
{
    host.Services.GetRequiredService<IStartupValidator>().Validate();
}
catch (Exception ex) when (ex is OptionsValidationException or AggregateException)
{
    IEnumerable<Exception> all = ex is AggregateException many ? many.InnerExceptions : [ex];
    foreach (OptionsValidationException invalid in all.OfType<OptionsValidationException>())
        foreach (string failure in invalid.Failures)
            Console.Error.WriteLine($"Configuration problem: {failure}");
    return 1;
}

await host.RunAsync();
return 0;
```

Finally, the secret. In development, .NET keeps secrets in a file in your user profile, outside the project folder, so they can't be committed by accident. Store the webhook there:

```text
$ cd Sentinel.Service
$ dotnet user-secrets set "Watch:PagerWebhook" "http://localhost:5099/hook"
Successfully saved Watch:PagerWebhook to the secret store.
```

`http://localhost:5099/hook` is a pretend chat channel that you'll run in a moment. The validator allows plain HTTP only because it's on this machine.

## Run it

Something has to receive the webhook. Save this as `tools/hookcatcher.cs` in the solution folder:

```csharp
#:sdk Microsoft.NET.Sdk.Web
// A pretend chat channel for testing the pager: prints whatever is posted to /hook.
// Run with: dotnet run --file tools/hookcatcher.cs
var builder = WebApplication.CreateBuilder(args);
builder.Logging.SetMinimumLevel(LogLevel.Warning);   // just the webhooks, not every request
var app = builder.Build();
app.MapPost("/hook", async (HttpRequest request) =>
{
    using var reader = new StreamReader(request.Body);
    Console.WriteLine($"Webhook received: {await reader.ReadToEndAsync()}");
    return Results.NoContent();
});
Console.WriteLine("Listening on http://localhost:5099/hook (Ctrl+C to stop)");
app.Run("http://localhost:5099");
```

and start it in a terminal of its own, from the solution folder:

```text
$ dotnet run --file tools/hookcatcher.cs
Listening on http://localhost:5099/hook (Ctrl+C to stop)
```

In a second terminal, start the service with a short quiet time, so the quiet-log alert doesn't take two minutes. The environment variable overrides `appsettings.json` (a double underscore stands for `:`). On macOS or Linux:

```text
$ cd Sentinel.Service
$ Sentinel__quietAfterSeconds=10 dotnet run
```

In PowerShell: `$env:Sentinel__quietAfterSeconds = "10"; dotnet run`. In a third terminal, write S17's five failures and a success into `Sentinel/data/live.log`, plus a login from an address on the blocklist:

```bash
for i in 1 2 3 4 5; do
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) FAIL user=vchen ip=203.0.113.77 method=password" >> Sentinel/data/live.log
done
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) OK user=vchen ip=203.0.113.77 method=password" >> Sentinel/data/live.log
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) OK user=c1999 ip=203.0.113.252 method=password" >> Sentinel/data/live.log
```

(S17 has the PowerShell version.) Wait ten seconds for the quiet alert, then press Ctrl+C in the service's terminal. The service:

```text
09:39:35 info: Sentinel.Service.ScanWorker[0] Watching ../Sentinel/data/live.log (Harbor portal (key=value)) with 5 rules
09:39:35 info: Sentinel.Service.WebhookAlertSink[0] Paging HIGH alerts to a webhook on localhost
09:39:35 info: Microsoft.Hosting.Lifetime[0] Application started. Press Ctrl+C to shut down.
09:39:35 info: Microsoft.Hosting.Lifetime[0] Hosting environment: Development
09:39:35 info: Microsoft.Hosting.Lifetime[0] Content root path: ./Sentinel.Service
09:39:40 warn: Sentinel.Service.LoggerAlertSink[0] Medium alert: Brute force: vchen, 5 failures in 1s from 203.0.113.77
09:39:40 fail: Sentinel.Service.LoggerAlertSink[0] High alert: Possible account takeover: vchen, 5 failures then success from 203.0.113.77 (NL)
09:39:40 fail: Sentinel.Service.LoggerAlertSink[0] High alert: Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist
09:39:51 fail: Sentinel.Service.LoggerAlertSink[0] High alert: Log went quiet: no lines for 11s (since 09:39:40 UTC)
09:39:53 info: Microsoft.Hosting.Lifetime[0] Application is shutting down...
09:39:53 info: Sentinel.Service.ScanWorker[0] Stopped after 8 lines: 8 events, 6 failures, 0 malformed
```

And the pretend chat channel:

```text
Listening on http://localhost:5099/hook (Ctrl+C to stop)
Webhook received: {"text":"[High] Possible account takeover: vchen, 5 failures then success from 203.0.113.77 (NL)"}
Webhook received: {"text":"[High] Login from blocklisted address: c1999 logged in from 203.0.113.252, which is on the blocklist"}
Webhook received: {"text":"[High] Log went quiet: no lines for 11s (since 09:39:40 UTC)"}
```

Alerts are log entries at a level that matches their severity (`warn`, `fail`), and only the HIGH ones reach the channel. The full webhook address appears nowhere: the log names only its host.

Now break the settings. Environment variables make that easy without editing any file:

```text
$ Sentinel__bruteForce__threshold=0 Watch__LogPath= dotnet run
Configuration problem: Sentinel: bruteForce.threshold must be 1 or more
Configuration problem: DataAnnotation validation failed for 'WatchOptions' members: 'LogPath' with the error: 'Watch:LogPath is required: the log file the service follows.'.
exit 1
```

```text
$ Sentinel__disabledRules__0="Brute froce" Watch__PagerWebhook=http://hooks.example.com/abc dotnet run
Configuration problem: disabledRules names 'Brute froce', but no rule has that name. Rules: Brute force, Possible account takeover, Credential stuffing, Scripted client, Login from blocklisted address
Configuration problem: Watch:PagerWebhook must be an https:// address (it was http://hooks.example.com).
exit 1
```

Every problem in both sections, before anything starts, and a failing exit code that a service manager reports as "failed to start".

## How it works

### Dependency injection

Look at `ScanWorker`'s constructor: seven parameters, and nowhere in the code is there a `new ScanWorker(...)`. `AddHostedService<ScanWorker>()` tells the host "create one of these"; when it does, it looks at the constructor and supplies each parameter from its **registrations**: `IOptions<WatchOptions>` from `AddOptions`, `Detection` from the factory lambda, `TimeProvider` from `AddSingleton(TimeProvider.System)`, `ILogger<ScanWorker>` from the logging the host sets up itself.

`IEnumerable<IAlertSink>` is special: when several registrations share a type, asking for an `IEnumerable` of it gives you all of them, in the order they were registered. Adding a sink means adding one line to `Program.cs`; `ScanWorker` doesn't change. That's the point of DI: classes say **what** they need, and one place, `Program.cs`, decides **which** implementation and how many.

**Lifetimes.** Everything here is a singleton: one instance for the whole run. `WebhookAlertSink` is registered once as itself and then twice more by asking for that same instance, as an `IAlertSink` and as a hosted service. Without that, the host would make separate objects: alerts would be queued in one and sent from another whose queue is always empty. (Web apps add a second common lifetime, **scoped**: one instance per web request. S21 uses it.)

### Options

`AddOptions<T>().Bind(section)` creates a `T` and fills its properties from that section of the configuration. The configuration is a merge of several sources, later ones winning: `appsettings.json`, `appsettings.Development.json`, user secrets (in Development only), environment variables, and command-line arguments. Names are case-insensitive, and `:` separates levels: `Sentinel:bruteForce:threshold`, or `Sentinel__bruteForce__threshold` where `:` isn't allowed.

Validation is layered. `ValidateDataAnnotations` checks attributes like `[Required]`. An `IValidateOptions<T>` registration runs your own code: here the S16 checks and everything `Detection.Build` checks (list files exist, disabled rule names are real). `ValidateOnStart` makes the host check at startup instead of on first use, and `IStartupValidator.Validate()` in `Program.cs` runs that check early, so all the failures can be printed plainly instead of thrown at the host one at a time.

### Secrets

A secret is anything that grants access by being known: passwords, API keys, connection strings with passwords, and webhook addresses, since anyone with one can post into your channel. Rules that keep them safe:

- **Never in `appsettings.json`** or any file in the repository. Git history keeps them forever, even after you delete the line.
- **User secrets for development.** `dotnet user-secrets` stores them in your user profile (`~/.microsoft/usersecrets/<id>/secrets.json`, or `%APPDATA%\Microsoft\UserSecrets\<id>\secrets.json` on Windows), and the host only reads them when the environment is `Development`. They're not encrypted, just kept out of the project.
- **The environment or a vault in production.** An environment variable (`Watch__PagerWebhook`) set by the service manager, or a secret store such as Azure Key Vault, which plugs into the same configuration system.
- **Never logged.** The webhook sink logs `hooks.example.com`, never the address. The same goes for error messages: an exception message that includes the URL would leak it into the logs.

### A background service and its lifetime

`BackgroundService.ExecuteAsync` is called once when the host starts, and `stop` is cancelled when the host is asked to stop. S17's follow loop already took a cancellation token, so it moved in almost unchanged. When `ExecuteAsync` returns, the worker is done; if it throws, the host logs the exception and stops the whole service, which is what you want: a detection service that's silently stopped detecting is worse than one that's visibly down.

> [!PITFALL]
> **Capturing a scoped or short-lived service in a singleton.** A singleton lives for the whole run. If its constructor takes something registered with a shorter lifetime, it keeps that one instance forever, which defeats the shorter lifetime (and in web apps can mean one user's data leaking into another's request). The host checks for this in Development and refuses to start. Everything in this lesson is a singleton, so it can't happen yet; S21's database work is where it would.

> [!PITFALL]
> **Secrets in exceptions and logs.** `logger.LogWarning("Posting to {Url} failed", hook)` looks harmless and writes the secret into every log platform it's shipped to. Log what identifies the target without granting access to it: the host, a name, the last four characters.

> [!NOTE]
> `Microsoft.Extensions.Hosting` is the same host ASP.NET Core uses. Everything in this lesson (options, validation, DI, logging, user secrets, hosted services) works unchanged in a web app, which is what S21 turns Sentinel into.

> [!INTERVIEW]
> "How do you manage configuration and secrets in a .NET service?" Strongly typed options bound from configuration sections, validated at startup (data annotations plus custom `IValidateOptions`, with `ValidateOnStart`) so a bad deploy fails immediately; layered sources so environments override defaults; secrets never in source-controlled files: user secrets in development, environment variables or a vault such as Key Vault in production; and care that secrets never reach logs or exception messages.

> [!CHALLENGE]
> 1. The validators are ordinary classes. Write tests for them: default settings are valid; three mistakes give three failures; a misspelt disabled rule is reported; webhooks must be HTTPS unless they're on this machine.
> 2. Make S16's JSON export work in the service: when `Sentinel:export:json` is set, register a `JsonAlertSink` for it. When is the file written?
> 3. Think about it: what would happen if `Detection` were registered so that every class asking for it got a **new** one, and two classes asked for it?

> [!CHECK]
> - Where does `ScanWorker` get its constructor parameters from?
> - Name three places configuration can come from, and which wins.
> - Why validate settings at startup rather than when they're first used?
> - Where should a webhook address be kept in development, and in production?

## Solution: validator tests, JSON export, and lifetimes

Try the challenge before reading this.

**1.** The test project needs the service's classes, so it references the service project too:

```text
$ dotnet add Sentinel.Tests reference Sentinel.Service
```

`Sentinel.Tests/ValidatorTests.cs`:

```csharp
using Sentinel.Service;

namespace Sentinel.Tests;

// Challenge 1: the validators are plain classes, so they're tested without starting a host.
public class ValidatorTests
{
    [Fact]
    public void Default_settings_are_valid()
    {
        var settings = new SentinelConfig { Allowlist = null, Blocklist = null };

        Assert.True(new SentinelConfigValidator().Validate(null, settings).Succeeded);
    }

    [Fact]
    public void Every_problem_is_reported_not_just_the_first()
    {
        var settings = new SentinelConfig
        {
            BruteForce = new BruteForceSettings { Threshold = 0, WindowMinutes = 0 },
            QuietAfterSeconds = 1,
        };

        var result = new SentinelConfigValidator().Validate(null, settings);

        Assert.True(result.Failed);
        Assert.Equal(3, result.Failures!.Count());
    }

    [Fact]
    public void A_misspelt_disabled_rule_is_a_problem()
    {
        var settings = new SentinelConfig { Allowlist = null, Blocklist = null, DisabledRules = ["Brute froce"] };

        var result = new SentinelConfigValidator().Validate(null, settings);

        Assert.Contains(result.Failures!, f => f.Contains("'Brute froce'"));
    }

    [Theory]
    [InlineData("https://hooks.example.com/abc", true)]
    [InlineData("http://localhost:5099/hook", true)]    // plain HTTP, but only to this machine
    [InlineData("http://127.0.0.1:5099/hook", true)]
    [InlineData("http://hooks.example.com/abc", false)]
    [InlineData("ftp://hooks.example.com/abc", false)]
    public void Webhooks_must_be_https_unless_local(string url, bool ok)
    {
        var options = new WatchOptions { LogPath = "x.log", PagerWebhook = new Uri(url) };

        Assert.Equal(ok, new WatchOptionsValidator().Validate(null, options).Succeeded);
    }

    [Fact]
    public void No_webhook_is_fine()
    {
        Assert.True(new WatchOptionsValidator().Validate(null, new WatchOptions { LogPath = "x.log" }).Succeeded);
    }
}
```

`dotnet test` in the solution folder now runs 52 tests.

**2.** In `Program.cs`, before `AddHostedService<ScanWorker>()`:

```csharp
// Challenge 2: the JSON export from sentinel.json (S16) works in the service too. The settings
// are read here, while registering, because whether the sink exists at all depends on them.
if (builder.Configuration["Sentinel:export:json"] is { Length: > 0 } jsonPath)
    builder.Services.AddSingleton<IAlertSink>(new JsonAlertSink(jsonPath));
```

`ScanWorker` now calls `Flush` on every sink when it stops, so the file is written when the service stops: with `Sentinel__export__json=alerts.json dotnet run`, the same run as above leaves four alerts in `Sentinel.Service/alerts.json` after Ctrl+C. For a command-line scan that's exactly right. For a service that runs for months it isn't: the file only appears at shutdown, and a crash loses it. A service wants an append-only sink like S7's `FileAlertSink`, or the database that S22 adds.

**3.** Each class would get its own rules, de-duplicator and windows. That's harmless with only `ScanWorker` asking, but add a second consumer (S21's API asking "what alerts are there?") and it would see a different `Detection`, which has seen no events and raised no alerts. State that must be shared has to be registered as a singleton; and because a singleton is shared between threads, it must be safe to use from more than one (S17's `lock`).

## Checkpoint

S20 done: Sentinel runs as a service on the generic host, with settings bound from `appsettings.json` and validated before it starts, its parts created by dependency injection, alerts written as log entries and HIGH alerts paged to a webhook whose address is kept out of every file and log. Next: **S21, the Alerts API**.
