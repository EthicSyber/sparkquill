---
title: "S21: The Alerts API"
group: "Arc 5: Sentinel as a service"
summary: Minimal API: POST /ingest, GET /alerts, PATCH /alerts/{id}.
---
## Why

The S20 service finds attacks and pages someone, and then the alert is gone: it's a line in a log. The security team needs more:

- **Other machines send logs in.** The web servers, the VPN box and the SSH bastion each have a small log shipper. They can't share Sentinel's disk, but they can make an HTTP request.
- **Analysts work on alerts.** "Is anyone looking at the takeover on mlopez?" needs an answer: open, acknowledged by whom, resolved with what note.
- **Other tools ask.** A dashboard, a chat bot or a script wants the list of open HIGH alerts.

That's an **API**: Sentinel's service listens for HTTP requests. And the moment it does, it's a target. Anyone who can reach it could feed it fake logs or mark a real attack "resolved", so this lesson builds the security in from the first endpoint:

- **Authentication**: every request carries an API key, and Sentinel knows whose it is.
- **Authorization**: log shippers may send lines and nothing else; analysts may read and update alerts and nothing else.
- **Rate limiting**: one shipper (or one stolen key) can't flood the detector.
- **Correct status codes**, so clients know what happened: 401, 403, 404, 409, 413, 415, 429 all appear below.

## Pseudocode

- Turn `Sentinel.Service` into a web app: the same host, plus a web server.
- `LiveDetector`: the one way into detection, shared safely by the log worker and the API.
- `AlertStore`: alerts with an id and a status (Open, Acknowledged, Resolved), in memory for now.
- API keys from configuration (secrets), checked by an authentication handler; two roles, two policies.
- Endpoints: `POST /ingest`, `GET /alerts`, `GET /alerts/{id}`, `PATCH /alerts/{id}`.
- A fixed-window rate limit on `/ingest`, per key.

## Code

This lesson starts from the end of S20, including its challenge.

### Step 1: from worker to web app

A web app is a host with a web server, so the change is small. In `Sentinel.Service/Sentinel.Service.csproj`, change the SDK to `Microsoft.NET.Sdk.Web` and remove the three `PackageReference` lines: the web SDK brings the whole ASP.NET Core shared framework, which already includes hosting, `HttpClient` support and options validation. The file becomes:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <UserSecretsId>dotnet-Sentinel.Service-(your project's GUID)</UserSecretsId>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="..\Sentinel.Core\Sentinel.Core.csproj" />
  </ItemGroup>
</Project>
```

In `appsettings.json`, add a line after the `Sentinel` section so the server listens on this machine only, and quieten ASP.NET Core's per-request log lines (add `"Microsoft.AspNetCore": "Warning"` under `LogLevel`):

```json
  // Only this machine, plain HTTP, for now. S23 adds HTTPS.
  "Urls": "http://localhost:5080",
```

One small change in the library, `Detection.Build`: an empty list path means "no list", like `null`, because an environment variable can't be `null`:

```csharp
        if (config.Allowlist is { Length: > 0 } allowPath)   // "" also means none: an environment variable can't say null
```

(and the same for `Blocklist`).

### Step 2: one way into detection

Events will now arrive from two places at once: the log `ScanWorker` follows, and every `/ingest` request, each on its own thread. S17 solved this with a lock; now the lock and everything it protects move into one class. `Sentinel.Service/LiveDetector.cs`:

```csharp
namespace Sentinel.Service;

// The one way into detection. Events arrive from the log ScanWorker follows and from POST /ingest,
// on different threads at the same time; the rules, windows and de-duplicator aren't thread-safe,
// so everything goes through here, one event at a time. Alerts that pass the de-duplicator go
// to every sink and into the store the API reads.
public sealed class LiveDetector
{
    private readonly Lock _gate = new();
    private readonly ScanSummary _summary = new();
    private readonly Detection _detection;
    private readonly GeoLookup _geo;
    private readonly List<IAlertSink> _sinks;

    public LiveDetector(Detection detection, GeoLookup geo, AlertStore store, IEnumerable<IAlertSink> sinks)
    {
        _detection = detection;
        _geo = geo;
        _sinks = [.. sinks];
        foreach (IAlertSink sink in _sinks)
            detection.Dedup.AlertPassed += (_, alert) => sink.Write(alert);
        detection.Dedup.AlertPassed += (_, alert) => store.Add(alert);
    }

    // Sinks that write their file at the end, like S16's JSON export.
    public void Flush()
    {
        lock (_gate)
        {
            foreach (IAlertSink sink in _sinks)
                sink.Flush();
        }
    }

    public IReadOnlyList<DetectionRule> Rules => _detection.Engine.Rules;

    // Returns how many alerts the rules raised for this event (before de-duplication).
    public int Process(AuthEvent e)
    {
        lock (_gate)
        {
            e = e with { Country = e.Country ?? _geo.CountryFor(e.SourceIp) };
            _summary.Count(e);
            return _detection.ShouldCheck(e, _summary) ? _detection.Engine.Process(e) : 0;
        }
    }

    // Alerts that don't come from an event, such as "the log went quiet".
    public void Raise(object source, Alert alert)
    {
        lock (_gate) _detection.Dedup.OnAlert(source, alert);
    }

    public void CountIgnored()
    {
        lock (_gate) _summary.CountIgnored();
    }

    public void CountMalformed(string reason)
    {
        lock (_gate) _summary.CountMalformed(reason);
    }

    public (int Events, int Failures, int Malformed) Totals
    {
        get
        {
            lock (_gate) return (_summary.Events, _summary.Failures, _summary.Malformed);
        }
    }
}
```

`ScanWorker` gets simpler: it takes a `LiveDetector` instead of `Detection`, the sinks and `GeoLookup`, drops its own lock, and calls `detector.Process(evt)`, `detector.CountIgnored()`, `detector.CountMalformed(bad.Reason)`, `detector.Raise(watch, alert)` and, at the end, `detector.Flush()`. The whole file:

```csharp
using Microsoft.Extensions.Options;

namespace Sentinel.Service;

// The service's main loop: S17's follow mode, as a BackgroundService. The host starts it when the
// service starts and cancels `stop` when the service is asked to stop.
// meaning: every constructor parameter is supplied by dependency injection, from Program.cs's registrations.
// Since S21, events go through LiveDetector, which /ingest uses at the same time.
public sealed class ScanWorker(
    IOptions<WatchOptions> watchOptions,
    IOptions<SentinelConfig> settings,
    LiveDetector detector,
    TimeProvider time,
    ILogger<ScanWorker> log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stop)
    {
        string path = watchOptions.Value.LogPath;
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

        var tail = new LogTail(path, time);
        var watch = new QuietLogWatch(time, TimeSpan.FromSeconds(settings.Value.QuietAfterSeconds));
        Task watching = watch.RunAsync(alert => detector.Raise(watch, alert), stop);

        log.LogInformation("Watching {Path} ({Format}) with {Rules} rules", path, parser.Name, detector.Rules.Count);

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
                    detector.Process(evt);
                    break;
                case ParseResult.Ignored:
                    detector.CountIgnored();
                    break;
                case ParseResult.Malformed bad:
                    detector.CountMalformed(bad.Reason);
                    // The reason and line number, never the line itself: it's attacker-controlled text.
                    log.LogWarning("Malformed line {Line} in {Path}: {Reason}", lineNumber, path, bad.Reason);
                    break;
            }
        }

        await watching;
        detector.Flush();
        (int events, int failures, int malformed) = detector.Totals;
        log.LogInformation("Stopped after {Lines} lines from the log; {Events} events, {Failures} failures, {Malformed} malformed in all",
            lineNumber, events, failures, malformed);
    }
}
```

### Step 3: alerts with a status

`Sentinel.Service/AlertStore.cs`:

```csharp
using System.Text.Json.Serialization;

namespace Sentinel.Service;

// meaning: JsonStringEnumConverter on the enum = "Acknowledged" in JSON, not 1, both ways.
[JsonConverter(typeof(JsonStringEnumConverter<AlertStatus>))]
public enum AlertStatus { Open, Acknowledged, Resolved }

// An alert plus what the team has done about it. Mutable, so only AlertStore changes it, under its lock.
public sealed class StoredAlert(int id, Alert alert)
{
    public int Id { get; } = id;
    public Alert Alert { get; } = alert;
    public AlertStatus Status { get; set; } = AlertStatus.Open;
    public string? Note { get; set; }
    public string? UpdatedBy { get; set; }
    public DateTimeOffset? UpdatedAt { get; set; }
}

// The alerts the API serves, in memory. Bounded: the oldest are forgotten after `capacity`.
// (S22 replaces this with a database that remembers everything.)
public sealed class AlertStore(TimeProvider time, int capacity = 10_000)
{
    private readonly Lock _gate = new();
    private readonly Dictionary<int, StoredAlert> _byId = [];
    private readonly Queue<int> _order = new();
    private int _nextId = 1;

    public StoredAlert Add(Alert alert)
    {
        lock (_gate)
        {
            var stored = new StoredAlert(_nextId++, alert);
            _byId[stored.Id] = stored;
            _order.Enqueue(stored.Id);
            if (_order.Count > capacity)
                _byId.Remove(_order.Dequeue());
            return stored;
        }
    }

    // Newest first. Returns copies of the data (records), never the stored objects themselves,
    // so nobody outside the lock can see an alert half-way through an update.
    public List<AlertDto> List(Severity? severity, AlertStatus? status)
    {
        lock (_gate)
        {
            return [.. _byId.Values
                .Where(a => severity is null || a.Alert.Severity == severity)
                .Where(a => status is null || a.Status == status)
                .OrderByDescending(a => a.Id)
                .Select(AlertDto.From)];
        }
    }

    public AlertDto? Find(int id)
    {
        lock (_gate) return _byId.TryGetValue(id, out StoredAlert? a) ? AlertDto.From(a) : null;
    }

    public UpdateResult Update(int id, AlertStatus status, string? note, string by)
    {
        lock (_gate)
        {
            if (!_byId.TryGetValue(id, out StoredAlert? a)) return new UpdateResult.NotFound();
            // Work only moves forward: Open -> Acknowledged -> Resolved. A resolved alert stays
            // resolved; if the problem is back, that's a new alert.
            if (status < a.Status || a.Status == AlertStatus.Resolved)
                return new UpdateResult.Conflict($"Alert {id} is {a.Status}; it can't become {status}.");
            a.Status = status;
            a.Note = note ?? a.Note;
            a.UpdatedBy = by;
            a.UpdatedAt = time.GetUtcNow();
            return new UpdateResult.Updated(AlertDto.From(a));
        }
    }
}

// What an update can lead to, as a closed family (like S15's ParseResult).
public abstract record UpdateResult
{
    private UpdateResult() { }
    public sealed record Updated(AlertDto Alert) : UpdateResult;
    public sealed record NotFound : UpdateResult;
    public sealed record Conflict(string Reason) : UpdateResult;
}

// What the API sends: plain data, with the severity as text.
public sealed record AlertDto(
    int Id, string Severity, string Title, string Detail, string? Subject, DateTimeOffset At,
    AlertStatus Status, string? Note, string? UpdatedBy, DateTimeOffset? UpdatedAt)
{
    public static AlertDto From(StoredAlert a) => new(
        a.Id, a.Alert.Severity.ToString(), a.Alert.Title, a.Alert.Detail, a.Alert.Subject, a.Alert.At,
        a.Status, a.Note, a.UpdatedBy, a.UpdatedAt);
}
```

### Step 4: API keys

`Sentinel.Service/ApiKeys.cs`:

```csharp
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.Extensions.Options;

namespace Sentinel.Service;

// The "Api" section: who may call the API. Every key is a secret: user secrets or the environment,
// never appsettings.json.
public sealed class ApiOptions
{
    public const string Section = "Api";
    public List<ApiKey> Keys { get; set; } = [];
}

public sealed class ApiKey
{
    public string Name { get; set; } = "";   // who this key belongs to: shows up as UpdatedBy and in logs
    public string Role { get; set; } = "";   // "ingest" (log shippers) or "analyst" (people)
    public string Key { get; set; } = "";
}

public static class Roles
{
    public const string Ingest = "ingest";
    public const string Analyst = "analyst";
    public static readonly string[] All = [Ingest, Analyst];
}

public sealed class ApiOptionsValidator : IValidateOptions<ApiOptions>
{
    public ValidateOptionsResult Validate(string? name, ApiOptions options)
    {
        List<string> problems = [];
        if (options.Keys.Count == 0)
            problems.Add("Api:Keys is empty: nobody could use the API. Add keys with dotnet user-secrets (see S21).");
        foreach (ApiKey key in options.Keys)
        {
            if (string.IsNullOrWhiteSpace(key.Name)) problems.Add("Every Api:Keys entry needs a Name.");
            if (!Roles.All.Contains(key.Role)) problems.Add($"API key '{key.Name}': Role must be one of {string.Join(", ", Roles.All)}.");
            // 32 random characters can't be guessed; "password1" can.
            if (key.Key.Length < 32) problems.Add($"API key '{key.Name}': Key must be at least 32 characters.");
        }
        foreach (var repeated in options.Keys.GroupBy(k => k.Name, StringComparer.OrdinalIgnoreCase).Where(g => g.Count() > 1))
            problems.Add($"API key name '{repeated.Key}' is used more than once.");
        return problems.Count == 0 ? ValidateOptionsResult.Success : ValidateOptionsResult.Fail(problems);
    }
}

// Authentication: "who is this?" Reads the X-Api-Key header and, if it matches a configured key,
// says the caller is that key's Name with that key's Role. Whether they may do what they ask is
// decided afterwards, by authorization.
public sealed class ApiKeyHandler(
    IOptionsMonitor<AuthenticationSchemeOptions> schemeOptions,
    ILoggerFactory logging,
    UrlEncoder encoder,
    IOptions<ApiOptions> api) : AuthenticationHandler<AuthenticationSchemeOptions>(schemeOptions, logging, encoder)
{
    public const string SchemeName = "ApiKey";
    public const string Header = "X-Api-Key";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue(Header, out var values))
            return Task.FromResult(AuthenticateResult.NoResult());   // no key: anonymous

        byte[] presented = Encoding.UTF8.GetBytes(values.ToString());
        foreach (ApiKey key in api.Value.Keys)
        {
            // meaning: FixedTimeEquals takes the same time whether the first byte or the last one
            // differs, so an attacker can't find the key one character at a time by timing answers.
            if (CryptographicOperations.FixedTimeEquals(presented, Encoding.UTF8.GetBytes(key.Key)))
            {
                var identity = new ClaimsIdentity(
                    [new Claim(ClaimTypes.Name, key.Name), new Claim(ClaimTypes.Role, key.Role)], SchemeName);
                return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), SchemeName)));
            }
        }
        return Task.FromResult(AuthenticateResult.Fail("Unknown API key"));
    }
}
```

Keys are secrets, so they go in user secrets. A key must be long and random; this small tool makes one. Save it as `tools/newkey.cs` in the solution folder:

```csharp
// Prints a new random API key: 32 random bytes (256 bits) as 43 URL-safe characters.
// Run with: dotnet run --file tools/newkey.cs
using System.Buffers.Text;
using System.Security.Cryptography;

Console.WriteLine(Base64Url.EncodeToString(RandomNumberGenerator.GetBytes(32)));
```

Make two keys and store them, one for a log shipper and one for an analyst. On macOS or Linux, from the solution folder:

```bash
INGEST=$(dotnet run --file tools/newkey.cs)
ANALYST=$(dotnet run --file tools/newkey.cs)
cd Sentinel.Service
dotnet user-secrets set "Api:Keys:0:Name" "shipper-web01"
dotnet user-secrets set "Api:Keys:0:Role" "ingest"
dotnet user-secrets set "Api:Keys:0:Key" "$INGEST"
dotnet user-secrets set "Api:Keys:1:Name" "analyst-sam"
dotnet user-secrets set "Api:Keys:1:Role" "analyst"
dotnet user-secrets set "Api:Keys:1:Key" "$ANALYST"
```

In PowerShell, the first two lines are `$INGEST = dotnet run --file tools/newkey.cs` and the same for `$ANALYST`; the rest is the same. Keep this terminal open: `$INGEST` and `$ANALYST` are used below.

### Step 5: the endpoints

`Sentinel.Service/AlertsApi.cs`:

```csharp
using System.Security.Claims;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Sentinel.Service;

// The HTTP endpoints. Each handler is a small method; the typed results in its return type
// (Ok<...>, NotFound, ...) are also what the endpoint documents about itself.
public static class AlertsApi
{
    public const int MaxIngestBytes = 1024 * 1024;   // 1 MB of log lines per request
    public const int MaxNoteLength = 500;

    public static void MapAlertsApi(this IEndpointRouteBuilder app)
    {
        // Log shippers post lines here. Only "ingest" keys, and at most 30 requests a minute each.
        app.MapPost("/ingest", Ingest)
            .RequireAuthorization(Roles.Ingest)
            .RequireRateLimiting("ingest");

        // People look at alerts and record what they did. Only "analyst" keys.
        RouteGroupBuilder alerts = app.MapGroup("/alerts").RequireAuthorization(Roles.Analyst);
        alerts.MapGet("/", ListAlerts);
        alerts.MapGet("/{id:int}", GetAlert);
        alerts.MapPatch("/{id:int}", UpdateAlert);
    }

    // Raised = alerts the rules raised, before repeats are held back (S13): re-sent lines raise again.
    public sealed record IngestResult(int Lines, int Events, int Ignored, int Malformed, int Raised);

    // POST /ingest, body = log lines as text/plain, in any format Sentinel knows.
    private static async Task<Results<Ok<IngestResult>, BadRequest<string>, StatusCodeHttpResult>> Ingest(
        HttpRequest request, LiveDetector detector, CancellationToken cancel)
    {
        if (request.ContentType is not { } type || !type.StartsWith("text/plain", StringComparison.OrdinalIgnoreCase))
            return TypedResults.StatusCode(StatusCodes.Status415UnsupportedMediaType);
        if (request.ContentLength is > MaxIngestBytes)
            return TypedResults.StatusCode(StatusCodes.Status413PayloadTooLarge);

        // Read at most the limit, even if the client lied about the length (or didn't send one).
        using var reader = new StreamReader(request.Body);
        char[] buffer = new char[MaxIngestBytes + 1];
        int read = await reader.ReadBlockAsync(buffer, cancel);
        if (read > MaxIngestBytes)
            return TypedResults.StatusCode(StatusCodes.Status413PayloadTooLarge);
        // A final newline ends the last line; it doesn't start an empty one.
        string[] lines = new string(buffer, 0, read).TrimEnd('\r', '\n').Split('\n', StringSplitOptions.TrimEntries);

        string? first = lines.FirstOrDefault(l => l.Length > 0 && !l.StartsWith('#'));
        if (first is null || LogFormats.Detect(first) is not { } parser)
            return TypedResults.BadRequest($"No parser recognizes these lines. Known formats: {LogFormats.Names}");

        int events = 0, ignored = 0, malformed = 0, raised = 0;
        foreach (string line in lines)
        {
            switch (parser.Parse(line))
            {
                case ParseResult.Parsed(var evt):
                    events++;
                    raised += detector.Process(evt);
                    break;
                case ParseResult.Ignored:
                    ignored++;
                    detector.CountIgnored();
                    break;
                case ParseResult.Malformed bad:
                    malformed++;
                    detector.CountMalformed(bad.Reason);
                    break;
            }
        }
        return TypedResults.Ok(new IngestResult(lines.Length, events, ignored, malformed, raised));
    }

    // GET /alerts?severity=High&status=Open
    private static Ok<List<AlertDto>> ListAlerts(AlertStore store, Severity? severity, AlertStatus? status) =>
        TypedResults.Ok(store.List(severity, status));

    // GET /alerts/7
    private static Results<Ok<AlertDto>, NotFound> GetAlert(int id, AlertStore store) =>
        store.Find(id) is { } alert ? TypedResults.Ok(alert) : TypedResults.NotFound();

    // Status is text here, not AlertStatus: a value like "Closed" should get a clear 400 from us,
    // not a JSON error from the framework before our code runs.
    public sealed record AlertUpdate(string? Status, string? Note);

    // PATCH /alerts/7  { "status": "Acknowledged", "note": "Looking into it" }
    private static Results<Ok<AlertDto>, ValidationProblem, NotFound, Conflict<string>> UpdateAlert(
        int id, AlertUpdate update, AlertStore store, ClaimsPrincipal user)
    {
        Dictionary<string, string[]> errors = [];
        // meaning: Enum.IsDefined rules out numbers: TryParse alone would accept "7" as AlertStatus 7.
        if (!Enum.TryParse(update.Status, ignoreCase: true, out AlertStatus status) || !Enum.IsDefined(status))
            errors["status"] = ["Required: Open, Acknowledged or Resolved."];
        if (update.Note is { Length: > MaxNoteLength })
            errors["note"] = [$"At most {MaxNoteLength} characters."];
        if (errors.Count > 0)
            return TypedResults.ValidationProblem(errors);

        // Who made the change comes from the API key, never from the request body.
        string by = user.Identity?.Name ?? "unknown";
        return store.Update(id, status, update.Note, by) switch
        {
            UpdateResult.Updated(var alert) => TypedResults.Ok(alert),
            UpdateResult.Conflict(var reason) => TypedResults.Conflict(reason),
            _ => TypedResults.NotFound(),
        };
    }
}
```

### Step 6: `Program.cs`

```csharp
using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Authentication;
using Microsoft.Extensions.Options;
using Sentinel;
using Sentinel.Service;

// Since S21 a web application: the same host as S20 (configuration, logging, DI, lifetime),
// plus a web server and HTTP endpoints. ScanWorker still runs in the background.
var builder = WebApplication.CreateBuilder(args);
builder.Logging.AddSimpleConsole(o =>
{
    o.SingleLine = true;
    o.TimestampFormat = "HH:mm:ss ";
});

// Options, validated before anything starts (S20), now including the API keys.
builder.Services.AddOptions<SentinelConfig>()
    .Bind(builder.Configuration.GetSection("Sentinel"))
    .ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<SentinelConfig>, SentinelConfigValidator>();
builder.Services.AddOptions<WatchOptions>()
    .Bind(builder.Configuration.GetSection(WatchOptions.Section))
    .ValidateDataAnnotations()
    .ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<WatchOptions>, WatchOptionsValidator>();
builder.Services.AddOptions<ApiOptions>()
    .Bind(builder.Configuration.GetSection(ApiOptions.Section))
    .ValidateOnStart();
builder.Services.AddSingleton<IValidateOptions<ApiOptions>, ApiOptionsValidator>();

// Detection (S20), now shared by the worker and the API through LiveDetector.
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddSingleton<GeoLookup>();
builder.Services.AddSingleton(services =>
{
    SentinelConfig config = services.GetRequiredService<IOptions<SentinelConfig>>().Value;
    List<string> problems = [];
    return Detection.Build(config, problems)
           ?? throw new InvalidOperationException(string.Join("; ", problems));
});
builder.Services.AddSingleton<AlertStore>(services => new AlertStore(services.GetRequiredService<TimeProvider>()));
builder.Services.AddSingleton<LiveDetector>();

builder.Services.AddSingleton<IAlertSink, LoggerAlertSink>();
builder.Services.AddHttpClient("pager", http => http.Timeout = TimeSpan.FromSeconds(10));
builder.Services.AddSingleton<WebhookAlertSink>();
builder.Services.AddSingleton<IAlertSink>(services => services.GetRequiredService<WebhookAlertSink>());
builder.Services.AddHostedService(services => services.GetRequiredService<WebhookAlertSink>());
if (builder.Configuration["Sentinel:export:json"] is { Length: > 0 } jsonPath)
    builder.Services.AddSingleton<IAlertSink>(new JsonAlertSink(jsonPath));
builder.Services.AddHostedService<ScanWorker>();

// Who is calling (authentication), and what they may do (authorization).
builder.Services.AddAuthentication(ApiKeyHandler.SchemeName)
    .AddScheme<AuthenticationSchemeOptions, ApiKeyHandler>(ApiKeyHandler.SchemeName, null);
builder.Services.AddAuthorizationBuilder()
    .AddPolicy(Roles.Ingest, policy => policy.RequireRole(Roles.Ingest))
    .AddPolicy(Roles.Analyst, policy => policy.RequireRole(Roles.Analyst));

// At most 30 ingest requests a minute per API key. A shipper stuck in a retry loop (or a stolen
// key) can't flood the detector; everyone else's requests still get through.
builder.Services.AddRateLimiter(limits =>
{
    limits.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    limits.AddPolicy("ingest", http => RateLimitPartition.GetFixedWindowLimiter(
        partitionKey: http.User.Identity?.Name ?? "anonymous",
        factory: _ => new FixedWindowRateLimiterOptions { PermitLimit = 30, Window = TimeSpan.FromMinutes(1) }));
    limits.OnRejected = (context, _) =>
    {
        // Tell the client when to try again, in seconds, as HTTP's Retry-After header.
        if (context.Lease.TryGetMetadata(MetadataName.RetryAfter, out TimeSpan wait))
            context.HttpContext.Response.Headers.RetryAfter = ((int)Math.Ceiling(wait.TotalSeconds)).ToString();
        return ValueTask.CompletedTask;
    };
});

WebApplication app = builder.Build();

try
{
    app.Services.GetRequiredService<IStartupValidator>().Validate();
}
catch (Exception ex) when (ex is OptionsValidationException or AggregateException)
{
    IEnumerable<Exception> all = ex is AggregateException many ? many.InnerExceptions : [ex];
    foreach (OptionsValidationException invalid in all.OfType<OptionsValidationException>())
        foreach (string failure in invalid.Failures)
            Console.Error.WriteLine($"Configuration problem: {failure}");
    return 1;
}

// The order matters: find out who the caller is, then check what they may do, then count their requests.
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();
app.MapAlertsApi();

await app.RunAsync();
return 0;
```

## Run it

Start the service in one terminal (`cd Sentinel.Service`, then `dotnet run`). In the terminal with the keys, go back to the solution folder and save an attack as `attack.txt`:

```text
2026-12-22T10:00:01Z FAIL user=mlopez ip=198.51.100.40 method=password
2026-12-22T10:00:03Z FAIL user=mlopez ip=198.51.100.40 method=password
2026-12-22T10:00:05Z FAIL user=mlopez ip=198.51.100.40 method=password
2026-12-22T10:00:07Z FAIL user=mlopez ip=198.51.100.40 method=password
2026-12-22T10:00:09Z FAIL user=mlopez ip=198.51.100.40 method=password
2026-12-22T10:00:12Z OK user=mlopez ip=198.51.100.40 method=password
```

Then talk to the API. Each command below adds `-w ' -> %{http_code}\n'` to show the status code after the body; it's left out here to keep the lines short. With `API=http://localhost:5080`:

```text
$ curl -s $API/alerts
 -> 401

$ curl -s -H "X-Api-Key: not-a-real-key" $API/alerts
 -> 401

$ curl -s -H "X-Api-Key: $INGEST" $API/alerts
 -> 403

$ curl -s -H "X-Api-Key: $INGEST" -H 'Content-Type: application/json' --data '[]' $API/ingest
 -> 415

$ curl -s -H "X-Api-Key: $INGEST" -H 'Content-Type: text/plain' --data-binary 'hello world' $API/ingest
"No parser recognizes these lines. Known formats: Harbor portal (key=value); OpenSSH sshd (syslog, year 2026, UTC); VPN (CSV)" -> 400

$ curl -s -H "X-Api-Key: $INGEST" -H 'Content-Type: text/plain' --data-binary @attack.txt $API/ingest
{"lines":6,"events":6,"ignored":0,"malformed":0,"raised":2} -> 200

$ curl -s -H "X-Api-Key: $ANALYST" $API/alerts
[{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Open","note":null,"updatedBy":null,"updatedAt":null},{"id":1,"severity":"Medium","title":"Brute force","detail":"mlopez, 5 failures in 8s from 198.51.100.40","subject":"mlopez","at":"2026-12-22T10:00:09+00:00","status":"Open","note":null,"updatedBy":null,"updatedAt":null}] -> 200

$ curl -s -H "X-Api-Key: $ANALYST" "$API/alerts?severity=High"
[{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Open","note":null,"updatedBy":null,"updatedAt":null}] -> 200

$ curl -s -H "X-Api-Key: $ANALYST" $API/alerts/99
 -> 404

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Acknowledged","note":"Called mlopez: not them. Password reset."}' $API/alerts/2
{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Acknowledged","note":"Called mlopez: not them. Password reset.","updatedBy":"analyst-sam","updatedAt":"2026-12-22T09:53:04.3334538+00:00"} -> 200

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Resolved"}' $API/alerts/2
{"id":2,"severity":"High","title":"Possible account takeover","detail":"mlopez, 5 failures then success from 198.51.100.40 (US)","subject":"mlopez","at":"2026-12-22T10:00:12+00:00","status":"Resolved","note":"Called mlopez: not them. Password reset.","updatedBy":"analyst-sam","updatedAt":"2026-12-22T09:53:04.3439015+00:00"} -> 200

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Open"}' $API/alerts/2
"Alert 2 is Resolved; it can't become Open." -> 409

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"note":"no status"}' $API/alerts/1
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"status":["Required: Open, Acknowledged or Resolved."]}} -> 400

$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":"Closed"}' $API/alerts/1
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"status":["Required: Open, Acknowledged or Resolved."]}} -> 400

$ for i in $(seq 1 30); do curl -s -o /dev/null -w "%{http_code} " -H "X-Api-Key: $INGEST" -H "Content-Type: text/plain" --data-binary @attack.txt $API/ingest; done; echo
200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 200 429 429 429

$ curl -s -i -H "X-Api-Key: $INGEST" -H 'Content-Type: text/plain' --data-binary @attack.txt $API/ingest | grep -iE '^(HTTP|retry-after)'
HTTP/1.1 429 Too Many Requests
Retry-After: 60
```

Read it from the top:

- **401 Unauthorized**: no key, or a key Sentinel doesn't know. "I don't know who you are."
- **403 Forbidden**: a valid key in the wrong role. "I know who you are, and you can't do this."
- **415 Unsupported Media Type** and **400 Bad Request**: the shipper is allowed, but sent JSON instead of lines, then lines in no format Sentinel knows.
- **200 OK** for the attack: six events, two alerts raised, now in the store with ids 1 and 2, newest first.
- **404 Not Found** for an alert that doesn't exist.
- The analyst acknowledges alert 2 with a note, then resolves it. `updatedBy` is `analyst-sam`: it comes from the key.
- **409 Conflict**: a resolved alert can't be reopened. The request was understood and authorized; it conflicts with the alert's current state.
- **400** with a `ValidationProblem` body for a missing or unknown status: a standard JSON shape (RFC 9457) that says which field is wrong and why.
- **429 Too Many Requests** after 30 ingest requests in a minute (the three earlier ones count too), with `Retry-After: 60` telling the shipper when to try again.

Meanwhile, the service's own log:

```text
09:52:58 info: Microsoft.Hosting.Lifetime[14] Now listening on: http://localhost:5080
09:53:04 info: Sentinel.Service.ApiKeyHandler[12] AuthenticationScheme: ApiKey was challenged.
09:53:04 info: Sentinel.Service.ApiKeyHandler[7] ApiKey was not authenticated. Failure message: Unknown API key
09:53:04 info: Sentinel.Service.ApiKeyHandler[12] AuthenticationScheme: ApiKey was challenged.
09:53:04 info: Sentinel.Service.ApiKeyHandler[13] AuthenticationScheme: ApiKey was forbidden.
09:53:04 warn: Sentinel.Service.LoggerAlertSink[0] Medium alert: Brute force: mlopez, 5 failures in 8s from 198.51.100.40
09:53:04 fail: Sentinel.Service.LoggerAlertSink[0] High alert: Possible account takeover: mlopez, 5 failures then success from 198.51.100.40 (US)
09:53:04 warn: Sentinel.Service.WebhookAlertSink[0] Webhook on localhost unreachable: Connection refused (localhost:5099)
09:53:04 info: Microsoft.Hosting.Lifetime[0] Application is shutting down...
09:53:04 info: Sentinel.Service.ScanWorker[0] Stopped after 0 lines from the log; 168 events, 140 failures, 0 malformed in all
```

Failed and forbidden requests are logged by the authentication handler, alerts are logged as in S20, and the webhook catcher from S20 isn't running, so paging fails, gets logged, and detection carries on.

## How it works

### Minimal APIs

`app.MapPost("/ingest", Ingest)` connects a URL and an HTTP method to a method. ASP.NET Core fills the method's parameters from the request: `int id` from the route (`{id:int}` also rejects `/alerts/abc` with 404), `Severity? severity` from the query string, `AlertUpdate update` from the JSON body, and `AlertStore store`, `LiveDetector detector` and `ClaimsPrincipal user` from DI and the authenticated user. The return type `Results<Ok<AlertDto>, NotFound>` lists every result the endpoint can produce, which keeps the code honest and lets tools describe the API.

`MapGroup("/alerts").RequireAuthorization(Roles.Analyst)` applies the same prefix and the same rule to every endpoint in the group, so a new endpoint added there can't forget it.

### Authentication, then authorization

They're separate steps, run by separate middleware, in this order:

1. `UseAuthentication` runs `ApiKeyHandler`: no header means anonymous; a known key becomes a user with a name and a role; an unknown key is a failure.
2. `UseAuthorization` checks the endpoint's policy. An anonymous user gets a **challenge** (401); a known user without the role gets **forbidden** (403).

Keeping them apart means the endpoints never look at headers or keys: they ask for a role. Replacing API keys with something else later (S23 discusses options) changes the handler, not the endpoints.

The key comparison uses `CryptographicOperations.FixedTimeEquals`. An ordinary `==` stops at the first different character, so a key that starts with the right characters takes slightly longer to reject; with enough requests, an attacker can measure that and find the key a character at a time.

### Status codes are part of the contract

A client can't read your code; the status code is how it knows what to do next. 4xx means "the client should change something": retry with a key (401), stop trying (403), fix the request (400, 413, 415), refresh its view of the alert (409), wait (429). 5xx means "the server failed": retry later. Returning 200 with `{"error": "..."}` hides all of that from every tool that only checks the code.

### Rate limiting

`AddRateLimiter` with `GetFixedWindowLimiter` gives each partition (here, each key's name) 30 permits per one-minute window. `UseRateLimiter` comes **after** authentication, so the partition is the caller's name rather than "anonymous" for everyone. Each shipper gets its own budget: one stuck in a retry loop gets 429s while the others carry on.

### Memory and the store

`AlertStore` keeps at most 10,000 alerts and returns copies (`AlertDto` records) made inside its lock. Returning the `StoredAlert` objects themselves would let another thread change one while JSON is being written from it. Everything is lost when the service stops; S22 moves alerts into a database.

> [!PITFALL]
> **Trusting identity from the request body.** If `PATCH` accepted `"updatedBy": "analyst-sam"`, anyone with any analyst key could act in someone else's name. Identity comes from authentication, and only from there.

> [!PITFALL]
> **Unbounded input.** `/ingest` reads at most 1 MB, even if the client claims a smaller `Content-Length` or sends none. An endpoint that reads "the whole body" will one day be sent 10 GB. Every input needs a limit: body size, list length, note length, number of results.

> [!NOTE]
> The service uses plain HTTP on `localhost` only. An API key sent over plain HTTP on a network can be read by anyone in between, which is why S23 adds HTTPS before the service listens anywhere else.

> [!INTERVIEW]
> "Walk me through securing a small internal API." Authenticate every request (API keys or tokens, compared in constant time, stored as secrets), authorize by role with policies applied per route group, so new endpoints inherit them; validate all input and bound its size; return precise status codes (401 vs 403, 400 with problem details, 409 for state conflicts, 429 with Retry-After); rate limit per caller after authentication; take identity only from authentication, never the body; and log failures without logging secrets.

> [!CHALLENGE]
> 1. Write integration tests with `WebApplicationFactory<Program>` (package `Microsoft.AspNetCore.Mvc.Testing`): no key gives 401, each role gets 403 on the other role's endpoint, and ingested lines become alerts that an analyst can acknowledge. Don't let the tests use your user secrets.
> 2. Add `?limit=` to `GET /alerts`: 1 to 500, default 100.
> 3. Think about it: a shipper sends the same six lines three times after network errors. Each response says `"raised": 2`. How many alerts does `GET /alerts` show, and why?

> [!CHECK]
> - What's the difference between 401 and 403?
> - Why does `UseRateLimiter` come after `UseAuthentication`?
> - Why compare keys with `FixedTimeEquals`?
> - Where does `updatedBy` come from, and why not from the request?

## Solution: tests, a limit, and repeats

Try the challenge before reading this.

**1.** Add the package to the tests (the same version as the other ASP.NET Core packages):

```text
$ dotnet add Sentinel.Tests package Microsoft.AspNetCore.Mvc.Testing --version 10.0.16
```

`Sentinel.Tests/ApiTests.cs`:

```csharp
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Sentinel.Service;

namespace Sentinel.Tests;

// Challenge 1: the whole web app, started in memory by WebApplicationFactory. Requests go
// through routing, authentication, authorization and rate limiting exactly as in production,
// but without a network: the HttpClient talks to the app directly.
public sealed class ApiTests : IDisposable
{
    private const string IngestKey = "test-ingest-key-0123456789abcdefghijklmnop";
    private const string AnalystKey = "test-analyst-key-0123456789abcdefghijklmno";
    private readonly string _log = Path.GetTempFileName();
    private readonly WebApplicationFactory<Program> _factory;

    public ApiTests()
    {
        // meaning: WithWebHostBuilder changes the app for this test only. UseSetting values are
        // configuration, like appsettings.json, and win over it.
        _factory = new WebApplicationFactory<Program>().WithWebHostBuilder(web =>
        {
            // Not "Development": that would load the user secrets on this machine (real keys, the webhook).
            web.UseEnvironment("Testing");
            web.UseSetting("Watch:LogPath", _log);
            web.UseSetting("Sentinel:allowlist", "");
            web.UseSetting("Sentinel:blocklist", "");
            web.UseSetting("Api:Keys:0:Name", "test-shipper");
            web.UseSetting("Api:Keys:0:Role", "ingest");
            web.UseSetting("Api:Keys:0:Key", IngestKey);
            web.UseSetting("Api:Keys:1:Name", "test-analyst");
            web.UseSetting("Api:Keys:1:Role", "analyst");
            web.UseSetting("Api:Keys:1:Key", AnalystKey);
        });
    }

    public void Dispose()
    {
        _factory.Dispose();
        File.Delete(_log);
    }

    private HttpClient Client(string? key = null)
    {
        HttpClient client = _factory.CreateClient();
        if (key is not null) client.DefaultRequestHeaders.Add("X-Api-Key", key);
        return client;
    }

    [Fact]
    public async Task No_key_is_401()
    {
        var response = await Client().GetAsync("/alerts", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task A_shipper_key_cannot_read_alerts()
    {
        var response = await Client(IngestKey).GetAsync("/alerts", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }

    [Fact]
    public async Task An_analyst_key_cannot_ingest()
    {
        var response = await Client(AnalystKey).PostAsync("/ingest", new StringContent("x"), TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
    }

    [Fact]
    public async Task Ingested_attack_becomes_alerts_an_analyst_can_acknowledge()
    {
        CancellationToken cancel = TestContext.Current.CancellationToken;
        string lines = string.Join('\n',
            [.. Enumerable.Range(0, 5).Select(i => Scanner.Line(i, "FAIL", "jsmith")), Scanner.Line(10, "OK", "jsmith")]);

        var ingest = await Client(IngestKey).PostAsync("/ingest", new StringContent(lines), cancel);   // text/plain by default
        Assert.Equal(HttpStatusCode.OK, ingest.StatusCode);

        HttpClient analyst = Client(AnalystKey);
        List<AlertDto>? alerts = await analyst.GetFromJsonAsync<List<AlertDto>>("/alerts", cancel);
        Assert.NotNull(alerts);
        Assert.Equal(["Possible account takeover", "Brute force"], alerts.Select(a => a.Title));

        var patch = await analyst.PatchAsJsonAsync($"/alerts/{alerts[0].Id}", new { status = "Acknowledged" }, cancel);
        AlertDto? updated = await patch.Content.ReadFromJsonAsync<AlertDto>(cancel);
        Assert.Equal(AlertStatus.Acknowledged, updated!.Status);
        Assert.Equal("test-analyst", updated.UpdatedBy);
    }

    [Theory]
    [InlineData(0)]
    [InlineData(501)]
    public async Task Limit_must_be_sensible(int limit)
    {
        var response = await Client(AnalystKey).GetAsync($"/alerts?limit={limit}", TestContext.Current.CancellationToken);
        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    }
}
```

`WebApplicationFactory<Program>` runs the service's real `Program.cs` in memory. Since .NET 10 the `Program` class that top-level statements create is public, so the test project can name it. `UseEnvironment("Testing")` matters: in `Development`, user secrets are loaded, and the tests would quietly use your real keys and try your webhook. Empty `allowlist` and `blocklist` settings use the "empty means none" rule from Step 1. 58 tests pass.

**2.** In `AlertsApi.cs`:

```csharp
    // GET /alerts?severity=High&status=Open&limit=20
    // Challenge 2: newest first, at most `limit` (default 100). An API that can return everything
    // in one response will one day be asked to, by a script, at the worst moment.
    private static Results<Ok<List<AlertDto>>, ValidationProblem> ListAlerts(
        AlertStore store, Severity? severity, AlertStatus? status, int? limit)
    {
        if (limit is < 1 or > 500)
            return TypedResults.ValidationProblem(new Dictionary<string, string[]> { ["limit"] = ["From 1 to 500."] });
        return TypedResults.Ok(store.List(severity, status).Take(limit ?? 100).ToList());
    }
```

**3.** Two. Each `/ingest` request runs the lines through the rules again, and the rules raise both alerts again (that's what `raised` counts). But the de-duplicator from S13 holds back the same alert about the same subject within 15 minutes, so only the first two reach the store and the sinks. Re-sent lines are normal with log shippers, which retry when they're not sure a request arrived; without S13's de-duplication, every retry would page on-call again.

## Checkpoint

S21 done: Sentinel's service is a web API. Log shippers post lines with an `ingest` key, rate limited per key; analysts list, read and update alerts with an `analyst` key; every response has a status code that tells the client what happened; and the log worker and the API share one detector safely. Next: **S22, Cases and audit trail**.
