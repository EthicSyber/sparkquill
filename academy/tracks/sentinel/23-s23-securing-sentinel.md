---
title: "S23: Securing Sentinel itself"
group: "Arc 5: Sentinel as a service"
summary: Structured logging without leaks, input validation, OWASP basics for your own API.
decks: [pentest-plus, web-dev]
---
## Why

Sentinel watches other systems for attacks. Now it's a web API holding alerts that name people and addresses, with keys that let you change those alerts, so it's a target too. A security tool that gets broken into is worse than none: the attacker reads what you know, closes the alerts about themselves, and you trust the silence.

Before adding anything, look at what S22 does with one mistake. An analyst sends a broken JSON body while the service runs with `dotnet run` (which uses the Development environment):

```text
$ curl -s -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":' http://localhost:5080/alerts/1
Microsoft.AspNetCore.Http.BadHttpRequestException: Failed to read parameter "AlertUpdate update" from the request body a…
…
HEADERS
Accept: */*
Host: localhost:5080
User-Agent: curl/8.5.0
Content-Type: application/json
Content-Length: 10
X-Api-Key: <the analyst's whole key>
```

The answer is ASP.NET Core's developer exception page: the exception, the stack trace, and every request header, **including the API key**, sent back over plain HTTP. On a developer's laptop that's useful. On a server someone started with `dotnet run`, or with `DOTNET_ENVIRONMENT=Development` left in a script, every error hands the key to anyone who can see the traffic.

This lesson goes through Sentinel the way an attacker or an auditor would, and fixes what it finds:

- **Errors** that tell clients what went wrong and nothing about the inside.
- **Logs** that record security events without ever recording a secret.
- **Limits** on everything a client sends.
- **HTTPS only**, and response headers that switch off what the API never uses.
- A **threat model**: a list of what could go wrong, what stops it, and what doesn't yet. And tests that keep those answers true.

## Pseudocode

- Errors: problem details everywhere; a crash says "500" and a trace id, the details go to the log.
- Logging: a request log without headers or bodies; warnings for unknown keys (with a fingerprint, never the key) and for every refused request.
- Limits: 64 KB per request body, except 1 MB for `/ingest`.
- Transport: listen on HTTPS only; no `Server` header; `nosniff`, `no-store`, a CSP that allows nothing.
- Tests: every endpoint needs authorization; the shipper key is refused everywhere but `/ingest`; errors are problem details; no key ever appears in the log; a crash leaks nothing.

## Code

This lesson starts from the end of S22, including its challenge.

### Step 1: security events in the log

The service logs alerts, but not attacks on itself: an unknown key or a refused request leaves no trace a person would notice. `Sentinel.Service/SecurityLog.cs`:

```csharp
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Authorization.Policy;

namespace Sentinel.Service;

// Security events: the things someone investigating an attack on Sentinel itself will look for.
// meaning: [LoggerMessage] makes the compiler write each method's body. The message template is
// checked once, at build time, and nothing is formatted unless that log level is switched on.
public static partial class SecurityLog
{
    [LoggerMessage(EventId = 4001, Level = LogLevel.Warning,
        Message = "Rejected an unknown API key from {RemoteIp} (fingerprint {Fingerprint})")]
    public static partial void UnknownKey(ILogger log, string remoteIp, string fingerprint);

    [LoggerMessage(EventId = 4003, Level = LogLevel.Warning,
        Message = "{Caller} ({Role}) was refused {Method} {Path}")]
    public static partial void Refused(ILogger log, string caller, string role, string method, string path);

    // A short, one-way fingerprint of a key: enough to tell "the same wrong key, 400 times" from
    // "400 different keys", and to match it against a key you suspect leaked. Never the key itself,
    // nor any part of it.
    public static string Fingerprint(string key) =>
        Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(key)))[..8];
}

// Authorization's answer goes through this. It logs every 403, then lets the default handler
// send the response as before.
public sealed class LoggingAuthorizationResultHandler(ILogger<LoggingAuthorizationResultHandler> log)
    : IAuthorizationMiddlewareResultHandler
{
    private readonly AuthorizationMiddlewareResultHandler _default = new();

    public Task HandleAsync(RequestDelegate next, HttpContext context, AuthorizationPolicy policy,
        PolicyAuthorizationResult result)
    {
        if (result.Forbidden)
            SecurityLog.Refused(log, context.User.Identity?.Name ?? "unknown",
                context.User.FindFirstValue(ClaimTypes.Role) ?? "none", context.Request.Method, context.Request.Path);
        return _default.HandleAsync(next, context, policy, result);
    }
}
```

In `ApiKeys.cs`, log the unknown key just before `ApiKeyHandler` gives up:

```csharp
        // A security event: someone sent a key we don't know. Log where from, and a fingerprint so
        // repeats can be counted, but never the key: a typo of a real key is almost the real key.
        SecurityLog.UnknownKey(Logger, Context.Connection.RemoteIpAddress?.ToString() ?? "unknown", SecurityLog.Fingerprint(values.ToString()));
        return Task.FromResult(AuthenticateResult.Fail("Unknown API key"));
```

### Step 2: security headers

`Sentinel.Service/SecurityHeaders.cs`:

```csharp
namespace Sentinel.Service;

// Response headers that close doors this API never uses. Sentinel only ever answers with JSON
// for programs, so everything a browser might do with a response is switched off.
public static class SecurityHeaders
{
    public static IApplicationBuilder UseSecurityHeaders(this IApplicationBuilder app) =>
        app.Use(async (context, next) =>
        {
            // meaning: OnStarting runs just before the headers are sent, so these are added to every
            // response, including the 401s, 403s and 429s that other middleware sends.
            context.Response.OnStarting(() =>
            {
                var headers = context.Response.Headers;
                headers.XContentTypeOptions = "nosniff";             // JSON is JSON: never guess it's a script
                headers.ContentSecurityPolicy = "default-src 'none'; frame-ancestors 'none'";   // no scripts, styles, frames
                headers.CacheControl = "no-store";                  // alerts name people: no copies in caches
                headers["Referrer-Policy"] = "no-referrer";
                return Task.CompletedTask;
            });
            await next(context);
        });
}
```

### Step 3: errors, limits and the request log

In `Program.cs`, after `AddSimpleConsole`:

```csharp
// The web server itself (S23): don't announce what it is, and refuse request bodies over 64 KB
// before reading them. /ingest raises its own limit to 1 MB.
builder.WebHost.ConfigureKestrel(kestrel =>
{
    kestrel.AddServerHeader = false;
    kestrel.Limits.MaxRequestBodySize = 64 * 1024;
});

// Errors (S23): every error is RFC 9457 "problem details" JSON, in every environment, with no
// stack traces or exception messages. The details go to the log, where only the team sees them.
builder.Services.AddProblemDetails();
// A body that isn't valid JSON is the client's mistake: a 400 problem, never an exception page.
builder.Services.Configure<RouteHandlerOptions>(o => o.ThrowOnBadRequest = false);

// A request log (S23): method, path, status and time. No headers (the API key is one), no
// bodies (log lines, notes and case summaries hold user names and addresses).
builder.Services.AddHttpLogging(o =>
{
    o.LoggingFields = HttpLoggingFields.RequestMethod | HttpLoggingFields.RequestPath |
                      HttpLoggingFields.ResponseStatusCode | HttpLoggingFields.Duration;
    o.CombineLogs = true;   // one line per request
});
```

register the 403 logger after the authorization policies:

```csharp
builder.Services.AddSingleton<IAuthorizationMiddlewareResultHandler, LoggingAuthorizationResultHandler>();   // log every 403 (S23)
```

and put the new middleware in front of the old (add `using Microsoft.AspNetCore.Authorization;` and `using Microsoft.AspNetCore.HttpLogging;` at the top):

```csharp
// The order matters. Outermost first: headers on every response, the request log, errors as
// problem details (including the bare 401s, 403s and 404s), then who the caller is, what they
// may do, and how often.
app.UseSecurityHeaders();
app.UseHttpLogging();
app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();
```

`/ingest` keeps its 1 MB. In `AlertsApi.cs` (add `using Microsoft.AspNetCore.Mvc;`):

```csharp
        app.MapPost("/ingest", Ingest)
            .RequireAuthorization(Roles.Ingest)
            .RequireRateLimiting("ingest")
            // meaning: endpoint metadata that raises the server's body limit for this endpoint only:
            // 1 MB of log lines here, 64 KB everywhere else (S23).
            .WithMetadata(new RequestSizeLimitAttribute(MaxIngestBytes));
```

### Step 4: HTTPS only

In `appsettings.json`, replace the `Urls` line, and quieten the authentication handler's own chatter (our warnings still show) and switch the request log on:

```json
  // Only this machine, and only HTTPS: API keys never cross a network in plain text (S23).
  // In development the certificate is the .NET development certificate; in production see S24.
  "Urls": "https://localhost:5443",
```

```json
      "Microsoft.AspNetCore.HttpLogging": "Information",
      "Sentinel.Service.ApiKeyHandler": "Warning",
```

The .NET SDK makes a development certificate for `localhost`. Trust it on your machine, and export its public part so `curl` can check it:

```text
$ dotnet dev-certs https --trust
$ dotnet dev-certs https --export-path ~/sentinel-dev.pem --format PEM --no-password
```

On Linux `--trust` only covers some programs; `curl --cacert ~/sentinel-dev.pem` works everywhere. The export also writes `~/sentinel-dev.key`, the private key: it stays on your machine, and nothing in this lesson needs it.

### Step 5: tests for the guarantees

The S21 API tests built the app in their constructor. The new tests need the same, plus every log message, so it moves to a class of its own. `Sentinel.Tests/TestApp.cs`:

```csharp
using System.Collections.Concurrent;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace Sentinel.Tests;

// The whole service in memory, like ApiTests (S21), with two keys, a fresh database, and every
// log message it writes kept in Logs so tests can read them.
public sealed class TestApp : IDisposable
{
    public const string IngestKey = "test-ingest-key-0123456789abcdefghijklmnop";
    public const string AnalystKey = "test-analyst-key-0123456789abcdefghijklmno";
    private readonly string _log = Path.GetTempFileName();
    private readonly string _database = Path.Combine(Path.GetTempPath(), $"sentinel-test-{Guid.NewGuid():N}.db");
    private readonly WebApplicationFactory<Program> _factory;
    public ConcurrentQueue<string> Logs { get; } = new();

    public TestApp(Action<IServiceCollection>? replace = null)
    {
        _factory = new WebApplicationFactory<Program>().WithWebHostBuilder(web =>
        {
            web.UseEnvironment("Testing");
            web.UseSetting("Watch:LogPath", _log);
            web.UseSetting("ConnectionStrings:Sentinel", $"Data Source={_database};Pooling=False");
            web.UseSetting("Sentinel:allowlist", "");
            web.UseSetting("Sentinel:blocklist", "");
            web.UseSetting("Api:Keys:0:Name", "test-shipper");
            web.UseSetting("Api:Keys:0:Role", "ingest");
            web.UseSetting("Api:Keys:0:Key", IngestKey);
            web.UseSetting("Api:Keys:1:Name", "test-analyst");
            web.UseSetting("Api:Keys:1:Role", "analyst");
            web.UseSetting("Api:Keys:1:Key", AnalystKey);
            // Every category, every level: if a key is ever written anywhere, the tests see it.
            web.ConfigureLogging(logging => logging.SetMinimumLevel(LogLevel.Trace).AddProvider(new CaptureProvider(Logs)));
            if (replace is not null) web.ConfigureTestServices(replace);
        });
    }

    public IServiceProvider Services => _factory.Services;

    public HttpClient Client(string? key = null)
    {
        HttpClient client = _factory.CreateClient();
        if (key is not null) client.DefaultRequestHeaders.Add("X-Api-Key", key);
        return client;
    }

    public void Dispose()
    {
        _factory.Dispose();
        File.Delete(_log);
        File.Delete(_database);
    }

    private sealed class CaptureProvider(ConcurrentQueue<string> logs) : ILoggerProvider
    {
        public ILogger CreateLogger(string category) => new Capture(category, logs);
        public void Dispose() { }
    }

    private sealed class Capture(string category, ConcurrentQueue<string> logs) : ILogger
    {
        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;
        public bool IsEnabled(LogLevel level) => true;
        public void Log<TState>(LogLevel level, EventId id, TState state, Exception? error, Func<TState, Exception?, string> format) =>
            logs.Enqueue($"{level} {category}: {format(state, error)} {error}");
    }
}
```

`Sentinel.Tests/SecurityTests.cs`:

```csharp
using System.Net;
using System.Text;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Authorization.Policy;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.Metadata;
using Microsoft.AspNetCore.Routing;
using Microsoft.AspNetCore.Server.Kestrel.Core;
using Microsoft.Extensions.Options;
using Sentinel.Service;
using Microsoft.Extensions.DependencyInjection;

namespace Sentinel.Tests;

// S23: the guarantees from the threat model, written down as tests so they stay true.
public sealed class SecurityTests : IDisposable
{
    private readonly TestApp _app = new();
    private static CancellationToken Cancel => TestContext.Current.CancellationToken;

    public void Dispose() => _app.Dispose();

    private static StringContent Json(string json) => new(json, Encoding.UTF8, "application/json");

    [Fact]
    public void Every_endpoint_requires_authorization()
    {
        // meaning: EndpointDataSource lists every endpoint the app mapped. A new endpoint added
        // next year without RequireAuthorization fails this test, instead of going live open.
        var endpoints = _app.Services.GetRequiredService<EndpointDataSource>().Endpoints.OfType<RouteEndpoint>().ToList();
        Assert.NotEmpty(endpoints);
        Assert.All(endpoints, endpoint =>
        {
            Assert.True(endpoint.Metadata.GetOrderedMetadata<IAuthorizeData>().Any(),
                $"{endpoint.DisplayName} has no authorization policy");
            Assert.Null(endpoint.Metadata.GetMetadata<IAllowAnonymous>());
        });
    }

    [Theory]
    [InlineData("GET", "/alerts")]
    [InlineData("GET", "/alerts/1")]
    [InlineData("PATCH", "/alerts/1")]
    [InlineData("GET", "/cases")]
    [InlineData("POST", "/cases")]
    [InlineData("GET", "/audit")]
    public async Task A_shipper_key_is_refused_everything_but_ingest(string method, string path)
    {
        var request = new HttpRequestMessage(new HttpMethod(method), path) { Content = Json("{}") };
        var response = await _app.Client(TestApp.IngestKey).SendAsync(request, Cancel);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);
        Assert.Contains(_app.Logs, line => line.Contains($"test-shipper (ingest) was refused {method} {path}"));
    }

    [Theory]
    [InlineData(null, HttpStatusCode.Unauthorized)]
    [InlineData(TestApp.IngestKey, HttpStatusCode.Forbidden)]
    [InlineData(TestApp.AnalystKey, HttpStatusCode.NotFound)]
    public async Task Errors_are_problem_details_with_security_headers(string? key, HttpStatusCode expected)
    {
        var response = await _app.Client(key).GetAsync("/alerts/999", Cancel);
        Assert.Equal(expected, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType?.MediaType);
        Assert.Equal("nosniff", response.Headers.GetValues("X-Content-Type-Options").Single());
        Assert.Equal("no-store", response.Headers.CacheControl?.ToString());
        Assert.Contains("default-src 'none'", response.Headers.GetValues("Content-Security-Policy").Single());
    }

    [Fact]
    public async Task Broken_json_is_a_plain_400()
    {
        var response = await _app.Client(TestApp.AnalystKey).PatchAsync("/alerts/1", Json("{\"status\":"), Cancel);
        string body = await response.Content.ReadAsStringAsync(Cancel);
        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType?.MediaType);
        Assert.DoesNotContain("Exception", body);
    }

    [Fact]
    public void Body_limits_are_set()
    {
        // The in-memory test server isn't Kestrel, so it doesn't enforce Kestrel's limits: check
        // that they're configured. (Run it in the lesson shows Kestrel answering 413.)
        KestrelServerOptions kestrel = _app.Services.GetRequiredService<IOptions<KestrelServerOptions>>().Value;
        Assert.Equal(64 * 1024, kestrel.Limits.MaxRequestBodySize);
        Assert.False(kestrel.AddServerHeader);

        var ingest = _app.Services.GetRequiredService<EndpointDataSource>().Endpoints
            .Single(e => e is RouteEndpoint { RoutePattern.RawText: "/ingest" });
        Assert.Equal(AlertsApi.MaxIngestBytes, ingest.Metadata.GetMetadata<IRequestSizeLimitMetadata>()?.MaxRequestBodySize);
    }

    [Fact]
    public async Task Keys_never_reach_the_log()
    {
        const string typo = "test-analyst-key-0123456789abcdefghijklmnX";   // one character off
        await _app.Client(TestApp.AnalystKey).GetAsync("/alerts", Cancel);
        await _app.Client(TestApp.AnalystKey).PatchAsync("/alerts/1", Json("{\"status\":"), Cancel);
        await _app.Client(TestApp.IngestKey).GetAsync("/audit", Cancel);
        await _app.Client(typo).GetAsync("/alerts", Cancel);

        Assert.Contains(_app.Logs, line => line.Contains("Rejected an unknown API key"));
        Assert.All(_app.Logs, line =>
        {
            Assert.DoesNotContain(TestApp.AnalystKey, line);
            Assert.DoesNotContain(TestApp.IngestKey, line);
            Assert.DoesNotContain(typo, line);
        });
    }

    [Fact]
    public async Task A_crash_tells_the_client_nothing()
    {
        // Make authorization throw, as a bug deep in the app would, with a message no client should see.
        using var app = new TestApp(services =>
            services.AddSingleton<IAuthorizationMiddlewareResultHandler, ThrowingHandler>());
        var response = await app.Client(TestApp.AnalystKey).GetAsync("/alerts", Cancel);
        string body = await response.Content.ReadAsStringAsync(Cancel);

        Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType?.MediaType);
        Assert.DoesNotContain("/srv/sentinel", body);
        Assert.Contains(app.Logs, line => line.Contains("/srv/sentinel"));   // the team still gets the details
    }

    private sealed class ThrowingHandler : IAuthorizationMiddlewareResultHandler
    {
        public Task HandleAsync(RequestDelegate next, HttpContext context, AuthorizationPolicy policy, PolicyAuthorizationResult result) =>
            throw new InvalidOperationException("Can't open /srv/sentinel/secrets.json");
    }
}
```

```text
$ dotnet test
…
  Sentinel.Tests  Total: 75, Errors: 0, Failed: 0, Skipped: 0
```

## Run it

Start the service, and with the keys from S21 in `$INGEST` and `$ANALYST`, and `$TYPO` holding the analyst key with its last character changed, repeat the mistake from the start of the lesson, and a few more:

```text
$ curl -s -i --cacert ~/sentinel-dev.pem -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data '{"status":' $API/alerts/1
HTTP/2 400
content-type: application/problem+json
cache-control: no-store
x-content-type-options: nosniff
content-security-policy: default-src 'none'; frame-ancestors 'none'
referrer-policy: no-referrer

{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"Bad Request","status":400,"traceId":"00-…"}
$ curl -s --cacert ~/sentinel-dev.pem -w ' -> %{http_code}\n' $API/alerts
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Unauthorized","status":401,"traceId":"00-…"} -> 401

$ curl -s --cacert ~/sentinel-dev.pem -w ' -> %{http_code}\n' -H "X-Api-Key: $INGEST" $API/audit
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.4","title":"Forbidden","status":403,"traceId":"00-…"} -> 403

$ curl -s --cacert ~/sentinel-dev.pem -w ' -> %{http_code}\n' -H "X-Api-Key: $TYPO" $API/alerts
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Unauthorized","status":401,"traceId":"00-…"} -> 401

$ curl -s --cacert ~/sentinel-dev.pem -w ' -> %{http_code}\n' -X PATCH -H "X-Api-Key: $ANALYST" -H 'Content-Type: application/json' --data @big.json $API/alerts/1
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.14","title":"Content Too Large","status":413,"traceId":"00-…"} -> 413

$ curl -s http://localhost:5080/alerts; echo "exit code $?"
exit code 7
```

The broken JSON is now a plain **400** problem with every security header and nothing else. The other mistakes are problems too, the 100 KB note is refused before it's read (**413**), and plain HTTP isn't answered at all: `curl` exit code 7 means it couldn't connect. The service log, meanwhile, recorded what a defender needs:

```text
10:06:35 info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[9] Request and Response: Method: PATCH Path: /alerts/1 StatusCode: 400 Duration: 51.7743
10:06:35 info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[9] Request and Response: Method: GET Path: /alerts StatusCode: 401 Duration: 6.2232
10:06:35 warn: Sentinel.Service.LoggingAuthorizationResultHandler[4003] shipper-web01 (ingest) was refused GET /audit
10:06:35 info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[9] Request and Response: Method: GET Path: /audit StatusCode: 403 Duration: 10.3551
10:06:35 warn: Sentinel.Service.ApiKeyHandler[4001] Rejected an unknown API key from 127.0.0.1 (fingerprint ea67e59e)
10:06:35 info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[9] Request and Response: Method: GET Path: /alerts StatusCode: 401 Duration: 5.9456
10:06:35 info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[9] Request and Response: Method: PATCH Path: /alerts/1 StatusCode: 413 Duration: 3.6124
```

One line per request, with no headers and no bodies; the shipper reaching for the audit trail, by name; and the wrong key from `127.0.0.1`, as a fingerprint. Search the log for either key and you find nothing (so does the `Keys_never_reach_the_log` test).

## How it works

### Problem details, and errors that don't talk

`AddProblemDetails` registers a service that writes errors as `application/problem+json` (RFC 9457): `type`, `title`, `status`, plus a `traceId` that's also in the log, so a user's report can be matched to the details. Three pieces use it:

- `UseExceptionHandler()` catches any exception from later middleware or an endpoint, logs it in full, and answers **500** with a problem. Because it's in the pipeline in every environment, the developer page (which `WebApplication` puts outside everything in Development) never sees an exception to show.
- `UseStatusCodePages()` gives a body to responses that have none: the bare 401, 403, 404 and 413.
- `ThrowOnBadRequest = false`: in Development, minimal APIs normally throw when a body can't be read, to make debugging easy; that throw is what reached the developer page. Now a broken body is a 400 in every environment.

What a problem never contains: exception messages, stack traces, file paths, SQL. They help attackers map the inside of a service, and the `A_crash_tells_the_client_nothing` test makes sure a path in an exception message stays in the log.

### What to log, and what never to

The security events are the ones someone investigating will search for: **who was refused what**, and **who tried a key we don't know, from where**. `[LoggerMessage]` gives each a fixed event id (4001, 4003), which log tools can filter and alert on.

Never logged: keys and passwords (a typo of a key is almost the key), request headers (the key is one), and request bodies (log lines name users and addresses, notes and summaries say anything). `HttpLogging` would log headers if asked. It redacts those it doesn't know, but "don't ask" is the safer rule. The key **fingerprint** is a hash, cut to 8 hex characters: enough to see that 400 failures were one key, or to check a suspected leaked key, without being usable as a key. (The fingerprint of a *real* key would let someone with the log confirm a guess; it's only logged for keys that matched nothing.)

### Limits

Every input needs a size. Kestrel refuses bodies over its limit while reading them, before any of our code runs, so a client can't make the service read 30 MB (Kestrel's default) to reject a 500-character note. The ingest limit comes from endpoint **metadata**: the routing middleware sees `IRequestSizeLimitMetadata` on the endpoint and raises the limit for that request only.

### HTTPS, and the headers

An API key over plain HTTP can be read by anyone on the path: a shared Wi-Fi network, a compromised router, a mirror port. HTTPS encrypts it, and the certificate proves the server is the one you meant. For browsers, sites redirect HTTP to HTTPS and send HSTS; for an API, a redirect is too late (the key went out in the first, plain request), so Sentinel simply doesn't listen on HTTP.

The headers matter if a browser ever opens an API response, say an analyst clicking a link to `/alerts/7`: `nosniff` stops a browser treating JSON as a script, the CSP allows no scripts, styles or frames at all, `no-store` keeps alerts out of browser and proxy caches, and `no-referrer` keeps URLs to yourself. Dropping `Server: Kestrel` hides nothing from a determined attacker, but there's no reason to announce it.

### The threat model

A **threat model** asks, for each part of a system: what can go wrong, what stops it, and what's left. **STRIDE** is a checklist for the "what can go wrong":

| Threat | In Sentinel | What stops it | What's left |
| --- | --- | --- | --- |
| **S**poofing | Someone uses a stolen key | One key per shipper and person; keys compared in constant time; unknown keys logged | A stolen key works until replaced (the challenge adds expiry) |
| **T**ampering | Forged log lines sent to `/ingest`; edited audit history | Only ingest keys can send; audit trail append-only (S22) | A stolen ingest key can frame an innocent address (challenge 2) |
| **R**epudiation | "I never closed that case" | Every change audited with the actor from the key (S22) | Shared keys would make the actor meaningless: never share them |
| **I**nformation disclosure | Keys in errors or logs; alerts read by the wrong people | Problem details, log tests, HTTPS, analyst role, `no-store` | The SQLite file is readable by anyone with access to the machine (S24) |
| **D**enial of service | Floods, huge bodies, slow requests | Rate limit per key, body limits, Kestrel's timeouts | One ingest key can still fill the database with alerts: watch it (S24) |
| **E**levation of privilege | A shipper key reading or changing alerts; a new endpoint with no check | Roles per route group; tests that every endpoint has a policy and that the shipper is refused | Two roles only: no "read-only analyst" yet |

The "what's left" column is the useful one. It's the list of known risks you've chosen to accept for now, and the plan for later lessons.

> [!PITFALL]
> **Running a server in the Development environment.** It turns on the developer exception page, user secrets and more detailed logging. `dotnet run` uses `launchSettings.json`, which sets Development. A real deployment runs the published program with no environment set, which means Production (S24).

> [!PITFALL]
> **"Temporary" debug logging of request headers or bodies.** It's added to chase a bug, and stays, and the log fills with keys and personal data that are then copied to every log system and backup. The `Keys_never_reach_the_log` test catches it the day it's added.

> [!NOTE]
> The OWASP API Security Top 10 is a list of the most common ways APIs are attacked. This lesson and S21 cover the big ones for Sentinel: broken authentication and function-level authorization (keys, roles, the endpoint test), unrestricted resource consumption (limits, rate limits) and security misconfiguration (errors, headers, HTTPS). Object-level authorization (may *this* analyst see *this* alert?) doesn't apply yet, because every analyst may see every alert.

> [!INTERVIEW]
> "How would you secure an internal API?" HTTPS only; authenticate every request (per-client keys or tokens, in secrets, compared in constant time); authorize every endpoint, and test that none is left open; validate and limit all input; return generic errors and log the details; log security events without secrets; rate limit; and threat-model it, keeping a list of what's not covered yet.

> [!CHALLENGE]
> 1. Make API keys expire: an optional `Expires` on each key; an expired key is refused (401) with a warning naming the key, and the service warns at every start about keys expiring within 14 days. Test it on a fake clock.
> 2. Think about it: someone steals the shipper key from web01. What could they do with `/ingest`, and what would you record to find out afterwards which alerts came from their lines?

> [!CHECK]
> - What did S22's developer exception page send back, and which three settings stop it?
> - Why is a key's fingerprint logged instead of the key, and only for unknown keys?
> - Why doesn't an API redirect HTTP to HTTPS?
> - What does the `Every_endpoint_requires_authorization` test protect against?

## Solution: expiring keys, and a stolen shipper key

Try the challenge before reading this.

**1.** In `ApiKeys.cs`, `ApiKey` gets `public DateTimeOffset? Expires { get; set; }`, and `ApiKeyHandler` takes a `TimeProvider time` as its last constructor parameter (it's already registered, since S20). Inside the matching branch:

```csharp
            if (CryptographicOperations.FixedTimeEquals(presented, Encoding.UTF8.GetBytes(key.Key)))
            {
                if (key.Expires is { } expires && time.GetUtcNow() >= expires)
                {
                    SecurityLog.ExpiredKey(Logger, key.Name, expires);
                    return Task.FromResult(AuthenticateResult.Fail("Expired API key"));
                }
```

Two more events in `SecurityLog`:

```csharp
    // Challenge 1: keys that expire.
    [LoggerMessage(EventId = 4002, Level = LogLevel.Warning,
        Message = "Refused API key {Name}: it expired at {Expires:u}")]
    public static partial void ExpiredKey(ILogger log, string name, DateTimeOffset expires);

    [LoggerMessage(EventId = 4004, Level = LogLevel.Warning,
        Message = "API key {Name} expires at {Expires:u}: make its replacement now")]
    public static partial void ExpiresSoon(ILogger log, string name, DateTimeOffset expires);
```

and in `Program.cs`, after the startup validation:

```csharp
// Challenge 1: a warning at every start for keys that expire within 14 days, while there's time.
DateTimeOffset now = app.Services.GetRequiredService<TimeProvider>().GetUtcNow();
ILogger startup = app.Services.GetRequiredService<ILoggerFactory>().CreateLogger("Sentinel.Service.ApiKeys");
foreach (ApiKey key in app.Services.GetRequiredService<IOptions<ApiOptions>>().Value.Keys)
    if (key.Expires is { } expires && expires - now < TimeSpan.FromDays(14))
        SecurityLog.ExpiresSoon(startup, key.Name, expires);
```

Set an expiry with user secrets (`dotnet user-secrets set "Api:Keys:1:Expires" "2026-12-30T00:00:00Z"`) and every start reminds you:

```text
10:07:18 warn: Sentinel.Service.ApiKeys[4004] API key analyst-sam expires at 2026-12-30 00:00:00Z: make its replacement now
```

`TestApp` gets a second, optional constructor parameter, `Dictionary<string, string>? settings`, passed to `UseSetting` one by one. `Sentinel.Tests/KeyExpiryTests.cs`:

```csharp
using System.Net;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Time.Testing;

namespace Sentinel.Tests;

// Challenge 1: keys with an expiry date, on a clock the test controls.
public sealed class KeyExpiryTests : IDisposable
{
    private static readonly DateTimeOffset Start = new(2026, 12, 22, 9, 0, 0, TimeSpan.Zero);
    private readonly FakeTimeProvider _clock = new(Start);
    private readonly TestApp _app;
    private static CancellationToken Cancel => TestContext.Current.CancellationToken;

    public KeyExpiryTests() =>
        _app = new TestApp(
            services => services.AddSingleton<TimeProvider>(_clock),
            new() { ["Api:Keys:1:Expires"] = "2026-12-29T09:00:00Z" });   // the analyst key: one week left

    public void Dispose() => _app.Dispose();

    [Fact]
    public async Task A_key_works_until_it_expires()
    {
        HttpClient analyst = _app.Client(TestApp.AnalystKey);
        Assert.Equal(HttpStatusCode.OK, (await analyst.GetAsync("/alerts", Cancel)).StatusCode);

        _clock.Advance(TimeSpan.FromDays(7));   // exactly the expiry moment
        Assert.Equal(HttpStatusCode.Unauthorized, (await analyst.GetAsync("/alerts", Cancel)).StatusCode);
        Assert.Contains(_app.Logs, line => line.Contains("Refused API key test-analyst: it expired at 2026-12-29 09:00:00Z"));
    }

    [Fact]
    public async Task Keys_without_a_date_never_expire()
    {
        _clock.Advance(TimeSpan.FromDays(3650));
        var response = await _app.Client(TestApp.IngestKey).GetAsync("/alerts", Cancel);
        Assert.Equal(HttpStatusCode.Forbidden, response.StatusCode);   // known (403), not unknown (401)
    }

    [Fact]
    public async Task Startup_warns_about_keys_expiring_soon()
    {
        await _app.Client().GetAsync("/alerts", Cancel);   // the first request starts the app
        Assert.Contains(_app.Logs, line => line.Contains("API key test-analyst expires at 2026-12-29 09:00:00Z"));
        Assert.DoesNotContain(_app.Logs, line => line.Contains("API key test-shipper expires"));
    }
}
```

78 tests pass.

**2.** They can send any lines they like, in any format Sentinel reads: invent a brute force from a partner's address to get it blocked, hide a real attack among thousands of fake successful logins, or fill the database with alerts until analysts stop reading them. Nothing in Sentinel today records which key sent the lines behind an alert. The fix is to keep that: an audit entry for every ingest request (key name, line count, alerts raised) and the ingest request's id on each alert it raised. Then "which alerts came from the stolen key, since when?" is one query, and those alerts can be reviewed together. Shipping logs over an authenticated channel that only the real host has (S24's runbook covers rotating the key) closes the rest.

## Checkpoint

S23 done: Sentinel answers every error with problem details and nothing more, logs who was refused and which unknown keys were tried without ever logging a key, limits every body, speaks only HTTPS with headers that switch off what it never uses, and has tests for each of those promises and a threat model listing what's still open. Next: **S24, Ship it**.
