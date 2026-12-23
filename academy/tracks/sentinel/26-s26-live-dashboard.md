---
title: "Extra: A live dashboard"
group: "Arc 6: Extras"
summary: A web page that shows alerts as they happen - server-sent events, a sign-in cookie, a strict Content Security Policy, attacker-written text shown safely, and a page that says when it has stopped.
decks: [csharp, web-dev]
---
## Why

Harbor's IT team reads Sentinel's alerts with `curl`. That works for someone who's already looking. It doesn't help the person who would have noticed at 10:36 that somebody had just got into an account, had it been on a screen in the room.

The team asks for one page: what needs someone now, whether the attacks are getting worse, and buttons to say "I've got this one". Everyone who has it open must see the same thing, without pressing reload.

This page is also the most attractive target Sentinel has ever had. It runs in a browser where people are signed in, and it shows text that attackers wrote. So most of the work here is about two questions:

- Who may see it, and who may press its buttons?
- **How would you notice that it stopped working?** A frozen dashboard that shows zero alerts looks exactly like a quiet night.

## Pseudocode

- `/`: a page, a script and a style sheet. Public, with no data in them.
- `POST /signin`: an analyst's API key in, a cookie out.
- `GET /dashboard/stream`: a response that never ends. It sends the whole state of the dashboard now, then again whenever something was saved, and at least every 10 seconds.
- The page draws the latest state, and says so when nothing has arrived for 25 seconds.
- The buttons use `PATCH /alerts/{id}` from S21, now with the cookie.

## Code

This extra starts from the end of the hashing extra. New files go in two new folders of `Sentinel.Service`: `Dashboard` for the C#, and `wwwroot` for the files the browser gets.

### Step 1: something changed

`Sentinel.Service/Dashboard/DashboardFeed.cs`:

```csharp
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace Sentinel.Service.Dashboard;

// Tells every open dashboard "something changed". It carries no data: whoever wakes up reads the
// current state from the database, so a page can never drift away from what's really stored.
// meaning: a SaveChangesInterceptor is called by EF Core after every successful save. New alerts,
// acknowledgements and cases all end in a save, so this one class hears about all of them, and so
// will anything added later.
public sealed class DashboardFeed : SaveChangesInterceptor
{
    // meaning: a TaskCompletionSource is a task you finish by hand. Every waiting page awaits the
    // same one; finishing it wakes them all. RunContinuationsAsynchronously = the pages carry on
    // on their own threads, not inside the save that woke them.
    private TaskCompletionSource _next = NewSource();

    // Completes at the next change. Take it BEFORE reading the database: then a change that
    // lands while you're reading completes the task you already hold, and isn't missed.
    public Task NextChange => Volatile.Read(ref _next).Task;

    public override int SavedChanges(SaveChangesCompletedEventData data, int result)
    {
        Changed();
        return result;
    }

    public override ValueTask<int> SavedChangesAsync(SaveChangesCompletedEventData data, int result, CancellationToken cancel = default)
    {
        Changed();
        return ValueTask.FromResult(result);
    }

    // meaning: Interlocked.Exchange swaps in a fresh source and hands back the old one in a single
    // step, so two saves at the same moment can't both get the same one.
    private void Changed() => Interlocked.Exchange(ref _next, NewSource()).TrySetResult();

    private static TaskCompletionSource NewSource() => new(TaskCreationOptions.RunContinuationsAsynchronously);
}
```

### Step 2: everything the page shows

`Sentinel.Service/Dashboard/DashboardReader.cs`:

```csharp
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Diagnostics.HealthChecks;
using Sentinel.Service.Data;

namespace Sentinel.Service.Dashboard;

// Everything the page shows, in one message. The page draws whatever the latest one says and keeps
// nothing else, so a page that was offline for an hour is right again after a single message.
public sealed record DashboardState(
    DateTimeOffset At, List<CheckDto> Checks, int Events, int Malformed, OpenCounts Open,
    List<HourDto> Hours, List<AlertDto> Alerts, List<CaseRow> Cases);

public sealed record CheckDto(string Name, string Status, string? Detail);
public sealed record OpenCounts(int High, int Medium, int Low);
public sealed record HourDto(DateTimeOffset Start, int High, int Medium, int Low);
public sealed record CaseRow(int Id, string Title, string Owner, DateTimeOffset OpenedAt, int Alerts, int Unresolved);

public sealed class DashboardReader(
    IDbContextFactory<SentinelDb> databases, HealthCheckService health, LiveDetector detector, TimeProvider time)
{
    public const int MaxAlerts = 100;
    public const int ChartHours = 24;
    private const int MaxChartAlerts = 5000;

    public async Task<DashboardState> ReadAsync(CancellationToken cancel)
    {
        DateTimeOffset now = time.GetUtcNow();
        await using SentinelDb db = await databases.CreateDbContextAsync(cancel);

        // The numbers count every unresolved alert, not only the ones in the list below.
        Dictionary<Severity, int> open = await db.Alerts.Where(a => a.Status != AlertStatus.Resolved)
            .GroupBy(a => a.Severity)
            .Select(g => new { g.Key, Count = g.Count() })
            .ToDictionaryAsync(g => g.Key, g => g.Count, cancel);

        // What needs someone first: unresolved, most severe, then newest. A High alert from this
        // morning stays above a hundred new Low ones. Severity is stored as text, and "High" sorts
        // before "Low" before "Medium", so the order is spelled out. (EF turns it into SQL's CASE.)
        List<AlertRecord> alerts = await db.Alerts.AsNoTracking()
            .Where(a => a.Status != AlertStatus.Resolved)
            .OrderBy(a => a.Severity == Severity.High ? 0 : a.Severity == Severity.Medium ? 1 : 2)
            .ThenByDescending(a => a.Id)
            .Take(MaxAlerts)
            .ToListAsync(cancel);

        List<CaseRow> cases = await db.Cases.AsNoTracking()
            .Where(c => c.Status == CaseStatus.Open)
            .OrderByDescending(c => c.Id)
            .Select(c => new CaseRow(c.Id, c.Title, c.Owner, c.OpenedAt,
                c.Alerts.Count, c.Alerts.Count(a => a.Status != AlertStatus.Resolved)))
            .Take(20)
            .ToListAsync(cancel);

        HealthReport report = await health.CheckHealthAsync(check => check.Tags.Contains("ready"), cancel);
        (int events, _, int malformed) = detector.Totals;

        return new DashboardState(now,
            [.. report.Entries.Select(e => new CheckDto(e.Key, e.Value.Status.ToString(), e.Value.Description))],
            events, malformed,
            new OpenCounts(open.GetValueOrDefault(Severity.High), open.GetValueOrDefault(Severity.Medium), open.GetValueOrDefault(Severity.Low)),
            await ReadHoursAsync(db, now, cancel),
            [.. alerts.Select(AlertDto.From)], cases);
    }

    // Alerts per hour, resolved ones too: what happened doesn't change because someone dealt with it.
    private static async Task<List<HourDto>> ReadHoursAsync(SentinelDb db, DateTimeOffset now, CancellationToken cancel)
    {
        // EF Core can't compare DateTimeOffset values inside SQLite, so the newest alerts' times
        // are read (two columns, not whole rows) and counted here.
        var recent = await db.Alerts.OrderByDescending(a => a.Id).Take(MaxChartAlerts)
            .Select(a => new { a.At, a.Severity }).ToListAsync(cancel);

        // One entry per hour, including the empty ones: a gap must look like a gap.
        DateTimeOffset thisHour = StartOfHour(now);
        ILookup<DateTimeOffset, Severity> byHour = recent.ToLookup(a => StartOfHour(a.At), a => a.Severity);
        return [.. Enumerable.Range(0, ChartHours)
            .Select(i => thisHour.AddHours(i - ChartHours + 1))
            .Select(hour => new HourDto(hour,
                byHour[hour].Count(s => s == Severity.High),
                byHour[hour].Count(s => s == Severity.Medium),
                byHour[hour].Count(s => s == Severity.Low)))];
    }

    private static DateTimeOffset StartOfHour(DateTimeOffset at) =>
        new(at.UtcDateTime.Date.AddHours(at.UtcDateTime.Hour), TimeSpan.Zero);
}
```

### Step 3: the stream

`Sentinel.Service/Dashboard/DashboardApi.cs`:

```csharp
using System.Net.ServerSentEvents;
using System.Runtime.CompilerServices;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Sentinel.Service.Dashboard;

public static class DashboardApi
{
    // A message at least this often, even when nothing happens. The page uses it to notice silence.
    public static readonly TimeSpan Heartbeat = TimeSpan.FromSeconds(10);

    // And at most one a second. An attack that raises 50 alerts at once is one redraw, not 50.
    public static readonly TimeSpan Pause = TimeSpan.FromSeconds(1);

    // The page itself: wwwroot/index.html at "/", its script, its styles. No data in any of them.
    public static void UseDashboardFiles(this WebApplication app)
    {
        app.UseDefaultFiles();
        app.UseStaticFiles(new StaticFileOptions
        {
            OnPrepareResponse = file => file.Context.Response.Headers.ContentSecurityPolicy = SecurityHeaders.PagePolicy,
        });
    }

    public static void MapDashboard(this IEndpointRouteBuilder app) =>
        app.MapGet("/dashboard/stream", Stream)
            .RequireAuthorization(Roles.Analyst)
            .RequireRateLimiting("stream");

    // GET /dashboard/stream: a response that never ends. meaning: server-sent events = text/event-stream,
    // one "data: ..." block per message, over an ordinary HTTP response.
    private static ServerSentEventsResult<DashboardState> Stream(
        HttpContext http, DashboardFeed feed, DashboardReader reader, TimeProvider time,
        IHostApplicationLifetime host, CancellationToken aborted)
    {
        // An open stream was allowed once, when it started. Without this it would go on after the
        // sign-in ran out.
        DateTimeOffset? until = http.Features.Get<IAuthenticateResultFeature>()?.AuthenticateResult?.Properties?.ExpiresUtc;
        return TypedResults.ServerSentEvents(States(feed, reader, time, until, host.ApplicationStopping, aborted));
    }

    private static async IAsyncEnumerable<SseItem<DashboardState>> States(
        DashboardFeed feed, DashboardReader reader, TimeProvider time, DateTimeOffset? until,
        CancellationToken stopping, [EnumeratorCancellation] CancellationToken aborted)
    {
        // Three reasons to stop: the page was closed, the service is stopping, the sign-in ran out.
        // Without `stopping`, one open page would hold up every restart for 30 seconds.
        using var expired = until is { } end && end > time.GetUtcNow()
            ? new CancellationTokenSource(end - time.GetUtcNow(), time)
            : new CancellationTokenSource();
        using var any = CancellationTokenSource.CreateLinkedTokenSource(aborted, stopping, expired.Token);

        while (true)
        {
            Task changed = feed.NextChange;   // before reading: see DashboardFeed
            if (await ReadOrStop(reader, any.Token) is not { } state) yield break;
            // Reconnect after 3 seconds if the connection drops: the browser does it by itself.
            yield return new SseItem<DashboardState>(state, "state") { ReconnectionInterval = TimeSpan.FromSeconds(3) };
            if (!await Wait(changed, time, any.Token)) yield break;
        }
    }

    // meaning: C# doesn't allow `yield return` inside try/catch, so the parts that can be cancelled
    // are methods of their own that turn "cancelled" into an answer.
    private static async Task<DashboardState?> ReadOrStop(DashboardReader reader, CancellationToken stop)
    {
        try { return await reader.ReadAsync(stop); }
        catch (OperationCanceledException) when (stop.IsCancellationRequested) { return null; }
    }

    // Waits for a change or the heartbeat, whichever is first. False = stop.
    private static async Task<bool> Wait(Task changed, TimeProvider time, CancellationToken stop)
    {
        try
        {
            await Task.Delay(Pause, time, stop);
            await changed.WaitAsync(Heartbeat - Pause, time, stop);
            return true;
        }
        catch (TimeoutException) { return true; }
        catch (OperationCanceledException) { return false; }
    }
}
```

### Step 4: signing in

So far only `ApiKeyHandler` checks keys. Now the sign-in has to do it as well, and two copies of a security check are one too many. In `ApiKeys.cs`, replace the `ApiKeyHandler` class with these two:

```csharp
// The one place that compares keys (S26): used by the X-Api-Key header and by the dashboard's sign-in.
public sealed class ApiKeyStore(IOptions<ApiOptions> api, TimeProvider time, ILogger<ApiKeyStore> log)
{
    // The key's entry, or null if it's unknown or expired. Both are security events, so both are logged.
    public ApiKey? Check(string presented, HttpContext http)
    {
        byte[] bytes = Encoding.UTF8.GetBytes(presented);
        foreach (ApiKey key in api.Value.Keys)
        {
            // meaning: FixedTimeEquals takes the same time whether the first byte or the last one
            // differs, so an attacker can't find the key one character at a time by timing answers.
            if (!CryptographicOperations.FixedTimeEquals(bytes, Encoding.UTF8.GetBytes(key.Key)))
                continue;
            if (!IsExpired(key)) return key;
            SecurityLog.ExpiredKey(log, key.Name, key.Expires!.Value);
            return null;
        }
        // Log where from, and a fingerprint so repeats can be counted, but never the key: a typo of
        // a real key is almost the real key.
        SecurityLog.UnknownKey(log, http.Connection.RemoteIpAddress?.ToString() ?? "unknown", SecurityLog.Fingerprint(presented));
        return null;
    }

    // Is the key someone signed in with still in the configuration, unchanged and not expired?
    public bool StillGood(string? name, string? fingerprint) =>
        api.Value.Keys.Any(k => k.Name == name && SecurityLog.Fingerprint(k.Key) == fingerprint && !IsExpired(k));

    private bool IsExpired(ApiKey key) => key.Expires is { } expires && time.GetUtcNow() >= expires;
}

// Authentication: "who is this?" Reads the X-Api-Key header and, if it matches a configured key,
// says the caller is that key's Name with that key's Role. Whether they may do what they ask is
// decided afterwards, by authorization.
public sealed class ApiKeyHandler(
    IOptionsMonitor<AuthenticationSchemeOptions> schemeOptions,
    ILoggerFactory logging,
    UrlEncoder encoder,
    ApiKeyStore keys) : AuthenticationHandler<AuthenticationSchemeOptions>(schemeOptions, logging, encoder)
{
    public const string SchemeName = "ApiKey";
    public const string Header = "X-Api-Key";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue(Header, out var values))
            return Task.FromResult(AuthenticateResult.NoResult());   // no key: anonymous
        if (keys.Check(values.ToString(), Context) is not { } key)
            return Task.FromResult(AuthenticateResult.Fail("Unknown or expired API key"));

        var identity = new ClaimsIdentity(
            [new Claim(ClaimTypes.Name, key.Name), new Claim(ClaimTypes.Role, key.Role)], SchemeName);
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), SchemeName)));
    }
}
```

`Sentinel.Service/Dashboard/SignIn.cs`:

```csharp
using System.Security.Claims;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Http.HttpResults;

namespace Sentinel.Service.Dashboard;

// Signing in to the dashboard: an analyst's API key, once, in exchange for a cookie. The page never
// keeps the key: anything a page's script can read, an injected script can steal.
public static class SignIn
{
    public const string Scheme = "Cookie";
    public static readonly TimeSpan Lifetime = TimeSpan.FromHours(8);   // one shift
    private const string KeyClaim = "key-fingerprint";

    public static void AddSentinelAuthentication(this IServiceCollection services)
    {
        const string either = "KeyOrCookie";
        services.AddAuthentication(either)
            // meaning: a policy scheme does no work itself; it picks the scheme that will. A request
            // with an X-Api-Key header is judged by that key alone, even if it has a cookie too.
            .AddPolicyScheme(either, null, scheme => scheme.ForwardDefaultSelector = http =>
                http.Request.Headers.ContainsKey(ApiKeyHandler.Header) ? ApiKeyHandler.SchemeName : Scheme)
            .AddScheme<AuthenticationSchemeOptions, ApiKeyHandler>(ApiKeyHandler.SchemeName, null)
            .AddCookie(Scheme, cookie =>
            {
                // meaning: the __Host- prefix makes the browser refuse the cookie unless it's Secure,
                // for this exact host and for every path.
                cookie.Cookie.Name = "__Host-sentinel";
                cookie.Cookie.Path = "/";
                cookie.Cookie.HttpOnly = true;                            // no script can read it
                cookie.Cookie.SecurePolicy = CookieSecurePolicy.Always;   // never over plain HTTP
                cookie.Cookie.SameSite = SameSiteMode.Strict;             // not sent with other sites' requests
                cookie.ExpireTimeSpan = Lifetime;
                cookie.SlidingExpiration = false;
                // The API answers 401 and 403. The default is a redirect to a login page.
                cookie.Events.OnRedirectToLogin = context => Status(context.Response, StatusCodes.Status401Unauthorized);
                cookie.Events.OnRedirectToAccessDenied = context => Status(context.Response, StatusCodes.Status403Forbidden);
                // On every request: is the key behind this cookie still valid? A key that was removed,
                // replaced or has expired takes its sign-ins with it.
                cookie.Events.OnValidatePrincipal = context =>
                {
                    var keys = context.HttpContext.RequestServices.GetRequiredService<ApiKeyStore>();
                    if (!keys.StillGood(context.Principal?.Identity?.Name, context.Principal?.FindFirstValue(KeyClaim)))
                        context.RejectPrincipal();
                    return Task.CompletedTask;
                };
            });

        static Task Status(HttpResponse response, int code)
        {
            response.StatusCode = code;
            return Task.CompletedTask;
        }
    }

    public static void MapSignIn(this IEndpointRouteBuilder app)
    {
        app.MapPost("/signin", Enter).AllowAnonymous().RequireRateLimiting("signin");
        app.MapGet("/session", (ClaimsPrincipal user) => TypedResults.Ok(new SessionDto(user.Identity?.Name ?? "unknown")))
            .RequireAuthorization(Roles.Analyst);
        app.MapDelete("/session", () => TypedResults.SignOut(authenticationSchemes: [Scheme]))
            .RequireAuthorization(Roles.Analyst);
    }

    public sealed record SignInRequest(string? Key);
    public sealed record SessionDto(string Name);

    // POST /signin  { "key": "..." }. In the body, never in the URL: URLs end up in logs and history.
    private static async Task<Results<Ok<SessionDto>, ProblemHttpResult>> Enter(
        SignInRequest request, HttpContext http, ApiKeyStore keys, TimeProvider time, ILogger<ApiKeyStore> log)
    {
        if (keys.Check(request.Key ?? "", http) is not { } key)
            return TypedResults.Problem("That key isn't valid.", statusCode: StatusCodes.Status401Unauthorized);
        if (key.Role != Roles.Analyst)
            return TypedResults.Problem("That key belongs to a log shipper, not a person.", statusCode: StatusCodes.Status403Forbidden);

        var identity = new ClaimsIdentity(
            [new Claim(ClaimTypes.Name, key.Name), new Claim(ClaimTypes.Role, key.Role),
             new Claim(KeyClaim, SecurityLog.Fingerprint(key.Key))], Scheme);
        DateTimeOffset until = time.GetUtcNow() + Lifetime;
        if (key.Expires is { } expires && expires < until) until = expires;   // never longer than the key
        await http.SignInAsync(Scheme, new ClaimsPrincipal(identity), new AuthenticationProperties { ExpiresUtc = until });
        SecurityLog.SignedIn(log, key.Name, http.Connection.RemoteIpAddress?.ToString() ?? "unknown");
        return TypedResults.Ok(new SessionDto(key.Name));
    }

    // Browsers attach cookies by themselves, so a request with a good cookie may not be the user's
    // idea: another page may have sent it (cross-site request forgery). SameSite=Strict stops other
    // sites, but every port on localhost and every subdomain of your domain is the SAME site.
    // meaning: Sec-Fetch-Site is set by the browser and no script can change it. "same-origin" =
    // our own page. API keys don't need this: no browser ever sends one by itself.
    public static void UseSameOriginForCookies(this WebApplication app) =>
        app.Use(async (http, next) =>
        {
            HttpRequest request = http.Request;
            bool changes = !HttpMethods.IsGet(request.Method) && !HttpMethods.IsHead(request.Method);
            string site = request.Headers["Sec-Fetch-Site"].ToString();
            if (changes && http.User.Identity?.AuthenticationType == Scheme && site != "same-origin")
            {
                ILogger log = http.RequestServices.GetRequiredService<ILogger<ApiKeyStore>>();
                SecurityLog.CrossSite(log, request.Method, request.Path, http.User.Identity.Name ?? "unknown", site is "" ? "not said" : site);
                http.Response.StatusCode = StatusCodes.Status403Forbidden;
                return;   // UseStatusCodePages adds the problem details
            }
            await next(http);
        });
}
```

And two more events in `SecurityLog.cs`:

```csharp
    // S26: people signing in to the dashboard, and requests another site tried to send with their cookie.
    [LoggerMessage(EventId = 4005, Level = LogLevel.Information,
        Message = "{Name} signed in to the dashboard from {RemoteIp}")]
    public static partial void SignedIn(ILogger log, string name, string remoteIp);

    [LoggerMessage(EventId = 4006, Level = LogLevel.Warning,
        Message = "Refused {Method} {Path} with {Name}'s cookie: sent from another site ({Site})")]
    public static partial void CrossSite(ILogger log, string method, string path, string name, string site);
```

### Step 5: headers for a page

In S23 every response forbade everything a browser could do. That's still right for the API, but a page needs its own script and styles. `SecurityHeaders.cs` is now:

```csharp
namespace Sentinel.Service;

// Response headers that close doors Sentinel never uses. The API answers with JSON for programs, so
// everything a browser might do with a response is switched off. The dashboard's own files (S26) get
// a policy with exactly what the page needs.
public static class SecurityHeaders
{
    public const string ApiPolicy = "default-src 'none'; frame-ancestors 'none'";   // no scripts, styles, frames

    // Scripts, styles, pictures and connections from this server only: no inline code, no other site.
    // meaning: require-trusted-types-for 'script' = the browser refuses innerHTML = "text" and its
    // relatives, so a mistake with an attacker's text becomes an error instead of a script that runs.
    public const string PagePolicy =
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; " +
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'";

    public static IApplicationBuilder UseSecurityHeaders(this IApplicationBuilder app) =>
        app.Use(async (context, next) =>
        {
            // meaning: OnStarting runs just before the headers are sent, so these are added to every
            // response, including the 401s, 403s and 429s that other middleware sends.
            context.Response.OnStarting(() =>
            {
                var headers = context.Response.Headers;
                headers.XContentTypeOptions = "nosniff";             // JSON is JSON: never guess it's a script
                if (headers.ContentSecurityPolicy.Count == 0)        // the dashboard's files have set their own
                    headers.ContentSecurityPolicy = ApiPolicy;
                headers.CacheControl = "no-store";                  // alerts name people: no copies in caches
                headers["Referrer-Policy"] = "no-referrer";
                return Task.CompletedTask;
            });
            await next(context);
        });
}
```

### Step 6: put it together

In `Program.cs`, add `using Sentinel.Service.Dashboard;` and remove `using Microsoft.AspNetCore.Authentication;`. The database registration becomes:

```csharp
// Since S26 every save also wakes the open dashboards, through the DashboardFeed interceptor.
builder.Services.AddSingleton<DashboardFeed>();
builder.Services.AddSingleton<DashboardReader>();
builder.Services.AddDbContextFactory<SentinelDb>((services, db) => db
    .UseSqlite(builder.Configuration.GetConnectionString("Sentinel"))
    .AddInterceptors(services.GetRequiredService<DashboardFeed>()));
```

The two authentication lines (`AddAuthentication` and `AddScheme`) become:

```csharp
// Who is calling (authentication), and what they may do (authorization). Programs send an API key
// with every request; the dashboard's users send it once and get a cookie (S26, SignIn.cs).
builder.Services.AddSingleton<ApiKeyStore>();
builder.Services.AddSentinelAuthentication();
```

Two more limits, in `AddRateLimiter`, before `OnRejected`:

```csharp
    // S26: ten sign-ins a minute per address, and five open dashboards per person.
    limits.AddPolicy("signin", http => RateLimitPartition.GetFixedWindowLimiter(
        partitionKey: http.Connection.RemoteIpAddress?.ToString() ?? "unknown",
        factory: _ => new FixedWindowRateLimiterOptions { PermitLimit = 10, Window = TimeSpan.FromMinutes(1) }));
    limits.AddPolicy("stream", http => RateLimitPartition.GetConcurrencyLimiter(
        partitionKey: http.User.Identity?.Name ?? "anonymous",
        factory: _ => new ConcurrencyLimiterOptions { PermitLimit = 5 }));
```

And the pipeline, where the order matters as much as before:

```csharp
app.UseSecurityHeaders();
app.UseHttpLogging();
app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseDashboardFiles();   // S26: wwwroot, the same for everyone and with nothing secret in it
app.UseAuthentication();
app.UseSameOriginForCookies();   // S26: after "who", before anything is done
app.UseAuthorization();
app.UseRateLimiter();
app.MapAlertsApi();
app.MapCasesApi();
app.MapSignIn();
app.MapDashboard();
```

In `appsettings.json`, the reason for quietening Data Protection has changed, so the comment does too:

```json
      // Data Protection encrypts the dashboard's sign-in cookie (S26). In the container its keys live
      // in memory only, and it warns about that at every start. It means a restart signs everyone
      // out, which is fine here.
      "Microsoft.AspNetCore.DataProtection": "Error",
```

The container from S24 needs no change: `dotnet publish` copies `wwwroot` by itself, and nothing here writes to the disk. Do tell the runbook's readers that the page exists, that sign-ins last 8 hours, that a restart ends them, and what `No data since` means.

### Step 7: the page

`Sentinel.Service/wwwroot/index.html`. There's no script and no style inside it, only links to files:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Sentinel</title>
  <link rel="icon" href="icon.svg">
  <link rel="stylesheet" href="dashboard.css">
  <script type="module" src="dashboard.js"></script>
</head>
<body>
  <header>
    <h1>Sentinel</h1>
    <p id="connection" role="status">Connecting</p>
    <div id="user" hidden>
      <span id="user-name"></span>
      <button type="button" id="sign-out">Sign out</button>
    </div>
  </header>

  <main id="sign-in" hidden>
    <form id="sign-in-form">
      <h2>Sign in</h2>
      <input type="text" autocomplete="username" value="sentinel" hidden>
      <label for="key">Your analyst API key</label>
      <input id="key" type="password" autocomplete="current-password" required>
      <button type="submit">Sign in</button>
      <p id="sign-in-problem" role="alert"></p>
    </form>
  </main>

  <main id="dashboard" hidden>
    <p id="problem" role="alert" hidden></p>
    <p id="news" class="visually-hidden" aria-live="polite"></p>

    <section aria-label="Now" class="tiles">
      <div class="tile high"><span class="label">▲ High, unresolved</span><strong id="open-high">0</strong></div>
      <div class="tile medium"><span class="label">◆ Medium, unresolved</span><strong id="open-medium">0</strong></div>
      <div class="tile low"><span class="label">● Low, unresolved</span><strong id="open-low">0</strong></div>
      <div class="tile"><span class="label">Events since start</span><strong id="events">0</strong><span class="note" id="malformed"></span></div>
    </section>

    <section class="panel">
      <h2>Can Sentinel see?</h2>
      <ul id="checks"></ul>
    </section>

    <section class="panel">
      <h2>Alerts per hour, last 24 hours</h2>
      <p class="legend"><span class="high">▲ High</span><span class="medium">◆ Medium</span><span class="low">● Low</span></p>
      <div id="chart"></div>
      <p id="chart-detail" class="note">Point at an hour for its numbers.</p>
      <details>
        <summary>The same numbers as a table</summary>
        <table><thead><tr><th>Hour</th><th>High</th><th>Medium</th><th>Low</th></tr></thead><tbody id="hours"></tbody></table>
      </details>
    </section>

    <section class="panel">
      <h2>Needs someone</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>Severity</th><th>Alert</th><th>When</th><th>Status</th><th>Do</th></tr></thead>
          <tbody id="alerts"></tbody>
        </table>
      </div>
      <p id="no-alerts" class="note" hidden>Nothing unresolved.</p>
    </section>

    <section class="panel">
      <h2>Open cases</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>Case</th><th>Title</th><th>Owner</th><th>Unresolved alerts</th></tr></thead>
          <tbody id="cases"></tbody>
        </table>
      </div>
      <p id="no-cases" class="note" hidden>No open cases.</p>
    </section>
  </main>
</body>
</html>
```

`Sentinel.Service/wwwroot/dashboard.js`:

```javascript
// The page keeps no data of its own. Each message from the server holds everything it shows, and
// draw() makes the page say that. Every word from the server is set with textContent: user names
// and details come from log lines, and attackers write log lines.

const STALE_AFTER = 25_000;   // the server sends something every 10 seconds, so two are missing
const SYMBOLS = { High: "▲", Medium: "◆", Low: "●" };
const $ = id => document.getElementById(id);

let stream = null;
let lastMessage = null;      // when the latest message arrived, on this computer's clock
let known = null;            // ids of the alerts already on the page, to spot new ones
let retry = 0;

// --- Signing in and out ---

async function start() {
  try {
    const response = await fetch("/session");
    if (response.ok) return connect((await response.json()).name);
    if (response.status === 401 || response.status === 403) return showSignIn();
  } catch { /* the server can't be reached: try again below */ }
  clearTimeout(retry);
  retry = setTimeout(start, 5_000);
}

function showSignIn() {
  stream?.close();
  stream = lastMessage = known = null;
  $("dashboard").hidden = $("user").hidden = true;
  $("sign-in").hidden = false;
  document.title = "Sentinel";
  setConnection("Signed out", "");
  $("key").focus();
}

$("sign-in-form").addEventListener("submit", async event => {
  event.preventDefault();
  $("sign-in-problem").textContent = "";
  const response = await send("POST", "/signin", { key: $("key").value });
  $("key").value = "";       // the cookie takes over from here
  if (response.ok) connect((await response.json()).name);
  else $("sign-in-problem").textContent = await reason(response);
});

$("sign-out").addEventListener("click", async () => {
  await send("DELETE", "/session");
  showSignIn();
});

// --- The live connection ---

function connect(name) {
  $("sign-in").hidden = true;
  $("dashboard").hidden = $("user").hidden = false;
  $("user-name").textContent = name;
  stream?.close();
  stream = new EventSource("/dashboard/stream");
  stream.addEventListener("state", event => {
    lastMessage = Date.now();
    draw(JSON.parse(event.data));
    checkAge();
  });
  stream.addEventListener("error", () => {
    // CONNECTING: the connection dropped and the browser is already trying again. CLOSED: the
    // server answered with an error, such as 401 after the sign-in ran out, and the browser has
    // given up. EventSource doesn't say which error, so ask /session.
    if (stream?.readyState === EventSource.CLOSED) {
      clearTimeout(retry);
      retry = setTimeout(start, 1_000);
    }
  });
}

// An open connection proves nothing: a frozen server keeps its connections. Only messages count.
function checkAge() {
  if (!stream) return;
  const stale = lastMessage === null || Date.now() - lastMessage > STALE_AFTER;
  $("dashboard").classList.toggle("stale", stale);
  if (lastMessage === null) setConnection("Connecting", "");
  else if (stale) setConnection(`No data since ${clock(lastMessage)}. The numbers below are old.`, "lost");
  else setConnection(`Live, updated ${clock(lastMessage)}`, "live");
}
setInterval(checkAge, 1_000);

function setConnection(text, style) {
  $("connection").className = style;
  if ($("connection").textContent !== text) $("connection").textContent = text;
}

// --- Drawing ---

function draw(state) {
  $("open-high").textContent = state.open.high;
  $("open-medium").textContent = state.open.medium;
  $("open-low").textContent = state.open.low;
  $("events").textContent = state.events.toLocaleString();
  $("malformed").textContent = state.malformed ? `${state.malformed.toLocaleString()} lines couldn't be read` : "";
  // The number in the tab, for when Sentinel is one of twenty.
  document.title = state.open.high ? `(${state.open.high}) Sentinel` : "Sentinel";

  $("checks").replaceChildren(...state.checks.map(check =>
    element("li", check.status === "Healthy" ? "" : "bad",
      `${check.status === "Healthy" ? "✓" : "▲"} ${check.name}: ${check.status}${check.detail ? `. ${check.detail}` : ""}`)));

  drawAlerts(state.alerts);
  drawChart(state.hours);

  $("cases").replaceChildren(...state.cases.map(c => row([
    `#${c.id}`, c.title, c.owner, `${c.unresolved} of ${c.alerts}`])));
  $("no-cases").hidden = state.cases.length > 0;
}

function drawAlerts(alerts) {
  const fresh = known === null ? [] : alerts.filter(alert => !known.has(alert.id));
  known = new Set([...known ?? [], ...alerts.map(alert => alert.id)]);

  // Redrawing removes the button that has the keyboard focus: remember which one, and give it back.
  const focused = document.activeElement?.dataset?.action;
  $("alerts").replaceChildren(...alerts.map(alert => {
    const what = element("td", "", alert.title);
    what.append(element("span", "detail", alert.detail));
    if (alert.note) what.append(element("span", "detail", `Note: ${alert.note}`));
    const actions = element("td");
    if (alert.status === "Open") actions.append(action(alert, "Acknowledge", "Acknowledged"));
    actions.append(action(alert, "Resolve", "Resolved"));
    const line = element("tr", fresh.includes(alert) ? "new" : "");
    const severity = element("td");
    severity.append(element("span", `mark ${alert.severity.toLowerCase()}`, `${SYMBOLS[alert.severity]} ${alert.severity}`));
    line.append(severity, what, element("td", "", when(alert.at)),
      element("td", "", alert.caseId ? `${alert.status}, case #${alert.caseId}` : alert.status), actions);
    return line;
  }));
  if (focused) {
    const same = document.querySelector(`[data-action="${CSS.escape(focused)}"]`);
    const sameAlert = document.querySelector(`[data-action^="${CSS.escape(focused.split(" ")[0])} "]`);
    (same ?? sameAlert ?? document.querySelector("[data-action]"))?.focus();
  }
  $("no-alerts").hidden = alerts.length > 0;

  // For screen readers: one short sentence, not the whole table again.
  if (fresh.length) $("news").textContent = `${fresh.length} new: ${fresh[0].severity}, ${fresh[0].title}`;
}

function action(alert, label, status) {
  const button = element("button", "", label);
  button.type = "button";
  button.dataset.action = `${alert.id} ${status}`;
  button.setAttribute("aria-label", `${label} alert ${alert.id}: ${alert.title}`);
  let sending = false;   // not button.disabled: that would drop the keyboard focus
  button.addEventListener("click", async () => {
    if (sending) return;
    sending = true;
    const response = await send("PATCH", `/alerts/${alert.id}`, { status });
    // On success there's nothing to do: the save wakes the stream, and the next message has the
    // new status, on this page and on everyone else's.
    $("problem").hidden = response.ok;
    if (!response.ok) {
      $("problem").textContent = `Alert ${alert.id} wasn't changed: ${await reason(response)}`;
      sending = false;
    }
  });
  return button;
}

const WIDTH = 960, HEIGHT = 190, LEFT = 32, BOTTOM = 22, TOP = 8;

function drawChart(hours) {
  const total = hour => hour.high + hour.medium + hour.low;
  const top = niceTop(Math.max(...hours.map(total)));
  const y = value => TOP + (HEIGHT - TOP - BOTTOM) * (1 - value / top);
  const step = (WIDTH - LEFT) / hours.length;
  const svg = shape("svg", { viewBox: `0 0 ${WIDTH} ${HEIGHT}`, role: "img",
    "aria-label": `Alerts per hour: ${hours.reduce((sum, hour) => sum + total(hour), 0)} in the last 24 hours` });

  for (const value of [0, top / 2, top]) {
    svg.append(shape("line", { class: "grid", x1: LEFT, x2: WIDTH, y1: y(value), y2: y(value) }),
      shape("text", { x: LEFT - 8, y: y(value) + 4, "text-anchor": "end" }, value));
  }
  hours.forEach((hour, i) => {
    const group = shape("g", { class: "hour" });
    const x = LEFT + i * step;
    group.append(shape("rect", { class: "hit", x, y: TOP, width: step, height: HEIGHT - TOP - BOTTOM }));
    let below = 0;
    for (const severity of ["high", "medium", "low"]) {   // High at the bottom: the easiest place to compare
      if (!hour[severity]) continue;
      const from = y(below), to = y(below += hour[severity]);
      group.append(shape("rect", { class: severity, x: x + step * .2, width: step * .6, y: to, height: Math.max(from - to - 2, 2) }));
    }
    if (i % 3 === 2) svg.append(shape("text", { x: x + step / 2, y: HEIGHT - 6, "text-anchor": "middle" }, hourName(hour.start)));
    group.addEventListener("pointerenter", () => {
      $("chart-detail").textContent = `${hourName(hour.start)}: ${hour.high} high, ${hour.medium} medium, ${hour.low} low`;
    });
    svg.append(group);
  });
  const first = !$("chart").firstChild;
  $("chart").replaceChildren(svg);
  if (first) $("chart").scrollLeft = $("chart").scrollWidth;   // on a phone: start at "now"
  $("hours").replaceChildren(...hours.filter(total).map(hour => row([hourName(hour.start), hour.high, hour.medium, hour.low])));
}

// The next even number of 2, 4, 6, 10, 20, 40, 60, 100...: the middle line is then a whole number.
function niceTop(max) {
  for (let size = 1; ; size *= 10)
    for (const step of [2, 4, 6, 10])
      if (step * size >= max) return step * size;
}

// --- Small helpers ---

function element(tag, style = "", text = "") {
  const made = document.createElement(tag);
  if (style) made.className = style;
  made.textContent = text;   // never innerHTML: see the top of this file
  return made;
}

function row(cells) {
  const made = element("tr");
  made.append(...cells.map(cell => element("td", "", cell)));
  return made;
}

function shape(tag, attributes, text) {
  const made = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) made.setAttribute(name, value);
  if (text !== undefined) made.textContent = text;
  return made;
}

// Never throws: a server that can't be reached is an answer like any other.
async function send(method, url, body) {
  try {
    return await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) });
  } catch {
    return new Response("Sentinel can't be reached.", { status: 503 });
  }
}

// The API explains a refusal as problem details ({ "detail": ... }) or as a JSON string.
async function reason(response) {
  if (response.status === 429) return "Too many tries. Wait a minute.";
  const text = await response.text();
  try {
    const problem = JSON.parse(text);
    return typeof problem === "string" ? problem : problem.detail ?? problem.title;
  } catch { return text || `error ${response.status}`; }
}

const clock = time => new Date(time).toLocaleTimeString([], { hour12: false });
const hourName = start => new Date(start).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
const when = at => new Date(at).toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });

start();
```

`Sentinel.Service/wwwroot/dashboard.css`:

```css
:root {
  color-scheme: dark;
  --page: #0a0f1a;
  --panel: #111a2b;
  --line: #26344d;
  --text: #e6edf7;
  --quiet: #9fb0c8;
  --accent: #00c2e8;
  --high: #ff4d5e;
  --medium: #ffb020;
  --low: #7f8ea6;
}

* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; background: var(--page); color: var(--text); font: 1rem/1.5 system-ui, sans-serif; }
h1, h2 { margin: 0; line-height: 1.2; }
h1 { font-size: 1.25rem; }
h2 { font-size: 1rem; }

header { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem 1rem; padding: .75rem 1.25rem; border-bottom: 1px solid var(--line); }
#connection { margin: 0; color: var(--quiet); }
#connection.live::before { content: "● "; color: #35d399; }
#connection.lost { color: var(--medium); }
#connection.lost::before { content: "▲ "; }
#user { display: flex; gap: .75rem; align-items: center; margin-left: auto; }

main { max-width: 75rem; margin: 0 auto; padding: 1.25rem; display: grid; gap: 1rem; }
.panel, .tile, #sign-in-form { background: var(--panel); border: 1px solid var(--line); border-radius: .5rem; padding: 1rem; min-width: 0; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: 1rem; }
.tile { display: grid; align-content: start; }
.tile strong { font-size: 2rem; line-height: 1.3; }
.label, .note { color: var(--quiet); font-size: .875rem; }
.note { margin: .5rem 0 0; }
#problem { margin: 0; padding: .75rem 1rem; border: 1px solid var(--medium); border-radius: .5rem; }

/* Old numbers must not look like current ones. */
#dashboard.stale .tile, #dashboard.stale .panel { opacity: .5; }

.tile.high { border-color: var(--high); }
.tile.medium { border-color: var(--medium); }
.mark { font-weight: 600; white-space: nowrap; }
.legend { display: flex; gap: 1rem; margin: .5rem 0; font-size: .875rem; }
.legend .high, .mark.high { color: var(--high); }
.legend .medium, .mark.medium { color: var(--medium); }
.legend .low, .mark.low { color: #a5b2c6; }

#checks { display: flex; flex-wrap: wrap; gap: .5rem 2rem; list-style: none; margin: .5rem 0 0; padding: 0; }
#checks .bad { color: var(--medium); }

#chart { overflow-x: auto; }
#chart svg { display: block; width: 100%; min-width: 38rem; height: auto; }
#chart text { fill: var(--quiet); font-size: 11px; }
#chart .grid { stroke: var(--line); }
#chart rect.high { fill: var(--high); }
#chart rect.medium { fill: var(--medium); }
#chart rect.low { fill: var(--low); }
#chart .hit { fill: transparent; }
#chart .hour:hover .hit { fill: #ffffff14; }

.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; margin-top: .5rem; }
th, td { text-align: left; vertical-align: top; padding: .5rem .75rem .5rem 0; border-bottom: 1px solid var(--line); }
th { color: var(--quiet); font-size: .875rem; font-weight: 500; }
td .detail { display: block; color: var(--quiet); font-size: .875rem; overflow-wrap: anywhere; }
tr.new { animation: arrive 4s ease-out; }
@keyframes arrive { from { background: #00c2e840; } }
@media (prefers-reduced-motion: reduce) { tr.new { animation: none; } }

button, input { font: inherit; color: inherit; border: 1px solid var(--line); border-radius: .375rem; padding: .375rem .75rem; background: #1a2740; }
button { cursor: pointer; }
button:hover { border-color: var(--accent); }
td button { white-space: nowrap; margin: 0 .5rem .25rem 0; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

#sign-in-form { display: grid; gap: .75rem; width: min(26rem, 100%); margin: 4rem auto; }
#sign-in-problem { margin: 0; color: var(--medium); }
#sign-in-problem:empty { display: none; }
.visually-hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
```

And `Sentinel.Service/wwwroot/icon.svg`, for the browser tab:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><path d="M16 2 28 7v9c0 7-5 12-12 14C9 28 4 23 4 16V7z" fill="#0b1220" stroke="#00c2e8" stroke-width="2"/><circle cx="16" cy="15" r="4" fill="#ff4d5e"/></svg>
```

### Step 8: tests

`SecurityTests` has a list of endpoints that anyone may call. It failed as soon as `/signin` existed, which is its job. Add it, on purpose:

```csharp
    // S24, and S26's sign-in: the only endpoints anyone may call without a key. Adding one means adding it here,
    // on purpose, where a reviewer will see it.
    private static readonly string[] Anonymous = ["/health/live", "/health/ready", "/signin"];
```

`TestApp` gets a client that behaves like a browser:

```csharp
    // S26: a client that behaves like a browser on our own page: HTTPS, it keeps cookies, and it
    // says where its requests come from.
    public HttpClient Browser(string site = "same-origin")
    {
        HttpClient client = _factory.CreateClient(new WebApplicationFactoryClientOptions { BaseAddress = new Uri("https://localhost") });
        client.DefaultRequestHeaders.Add("Sec-Fetch-Site", site);
        return client;
    }
```

`Sentinel.Tests/DashboardTests.cs`:

```csharp
using System.Net;
using System.Net.Http.Json;
using System.Net.ServerSentEvents;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Time.Testing;
using Sentinel.Service.Dashboard;

namespace Sentinel.Tests;

// S26: signing in, the live stream, and what each of them must refuse.
public sealed class DashboardTests : IDisposable
{
    private const string Attack = """
        2026-12-22T10:00:01Z FAIL user=mlopez ip=198.51.100.40 method=password
        2026-12-22T10:00:03Z FAIL user=mlopez ip=198.51.100.40 method=password
        2026-12-22T10:00:05Z FAIL user=mlopez ip=198.51.100.40 method=password
        2026-12-22T10:00:07Z FAIL user=mlopez ip=198.51.100.40 method=password
        2026-12-22T10:00:09Z FAIL user=mlopez ip=198.51.100.40 method=password
        """;

    private readonly TestApp _app = new();
    // Every wait in these tests ends after 20 seconds: a stream that stays silent is a failure, not a hang.
    private readonly CancellationTokenSource _limit = CancellationTokenSource.CreateLinkedTokenSource(TestContext.Current.CancellationToken);
    private CancellationToken Cancel => _limit.Token;

    public DashboardTests() => _limit.CancelAfter(TimeSpan.FromSeconds(20));

    public void Dispose()
    {
        _app.Dispose();
        _limit.Dispose();
    }

    private Task<HttpResponseMessage> SignIn(HttpClient browser, string key) =>
        browser.PostAsJsonAsync("/signin", new { key }, Cancel);

    private async Task<HttpClient> SignedIn(TestApp? app = null, string site = "same-origin")
    {
        HttpClient browser = (app ?? _app).Browser(site);
        (await SignIn(browser, TestApp.AnalystKey)).EnsureSuccessStatusCode();
        return browser;
    }

    private Task Ingest(string lines) =>
        _app.Client(TestApp.IngestKey).PostAsync("/ingest", new StringContent(lines, Encoding.UTF8, "text/plain"), Cancel);

    // The stream as a list of messages that never ends. meaning: ResponseHeadersRead = give me the
    // response as soon as it starts; the default waits for the whole body, which here never comes.
    private async IAsyncEnumerable<JsonElement> Stream(HttpClient browser)
    {
        using var response = await browser.GetAsync("/dashboard/stream", HttpCompletionOption.ResponseHeadersRead, Cancel);
        Assert.Equal("text/event-stream", response.Content.Headers.ContentType?.MediaType);
        await using Stream body = await response.Content.ReadAsStreamAsync(Cancel);
        await foreach (SseItem<string> item in SseParser.Create(body).EnumerateAsync(Cancel))
            yield return JsonDocument.Parse(item.Data).RootElement;
    }

    [Fact]
    public async Task Signing_in_gives_a_cookie_no_script_can_read()
    {
        var response = await SignIn(_app.Browser(), TestApp.AnalystKey);
        string cookie = response.Headers.GetValues("Set-Cookie").Single();
        Assert.StartsWith("__Host-sentinel=", cookie);
        Assert.Contains("httponly", cookie);
        Assert.Contains("secure", cookie);
        Assert.Contains("samesite=strict", cookie);
        Assert.DoesNotContain(TestApp.AnalystKey, cookie);
    }

    [Theory]
    [InlineData("not-a-key", HttpStatusCode.Unauthorized)]
    [InlineData("", HttpStatusCode.Unauthorized)]
    [InlineData(TestApp.IngestKey, HttpStatusCode.Forbidden)]   // a log shipper isn't a person
    public async Task Other_keys_get_no_cookie(string key, HttpStatusCode expected)
    {
        HttpClient browser = _app.Browser();
        var response = await SignIn(browser, key);
        Assert.Equal(expected, response.StatusCode);
        Assert.False(response.Headers.Contains("Set-Cookie"));
        Assert.Equal(HttpStatusCode.Unauthorized, (await browser.GetAsync("/session", Cancel)).StatusCode);
        Assert.All(_app.Logs, line => Assert.DoesNotContain(TestApp.IngestKey, line));
    }

    [Fact]
    public async Task The_eleventh_sign_in_in_a_minute_is_refused()
    {
        HttpClient browser = _app.Browser();
        for (int i = 0; i < 10; i++)
            Assert.Equal(HttpStatusCode.Unauthorized, (await SignIn(browser, $"guess-{i}")).StatusCode);
        Assert.Equal(HttpStatusCode.TooManyRequests, (await SignIn(browser, TestApp.AnalystKey)).StatusCode);
    }

    [Fact]
    public async Task After_signing_out_the_stream_is_closed()
    {
        HttpClient browser = await SignedIn();
        Assert.Equal(HttpStatusCode.OK, (await browser.GetAsync("/session", Cancel)).StatusCode);
        (await browser.DeleteAsync("/session", Cancel)).EnsureSuccessStatusCode();
        Assert.Equal(HttpStatusCode.Unauthorized, (await browser.GetAsync("/dashboard/stream", Cancel)).StatusCode);
    }

    [Fact]
    public async Task A_new_alert_and_a_colleagues_change_arrive_without_asking()
    {
        await using var messages = Stream(await SignedIn()).GetAsyncEnumerator(Cancel);
        await messages.MoveNextAsync();
        Assert.Equal(0, messages.Current.GetProperty("alerts").GetArrayLength());

        await Ingest(Attack);
        await messages.MoveNextAsync();
        JsonElement alert = messages.Current.GetProperty("alerts")[0];
        Assert.Equal("Open", alert.GetProperty("status").GetString());
        Assert.Contains("mlopez", alert.GetProperty("detail").GetString());

        // Someone else, with an API key, deals with it.
        await _app.Client(TestApp.AnalystKey).PatchAsJsonAsync("/alerts/1", new { status = "Resolved" }, Cancel);
        await messages.MoveNextAsync();
        Assert.Equal(0, messages.Current.GetProperty("alerts").GetArrayLength());
    }

    [Theory]
    [InlineData("same-origin", HttpStatusCode.OK)]
    [InlineData("same-site", HttpStatusCode.Forbidden)]    // another port on localhost, another subdomain
    [InlineData("cross-site", HttpStatusCode.Forbidden)]
    public async Task Only_our_own_page_can_change_things_with_the_cookie(string site, HttpStatusCode expected)
    {
        await Ingest(Attack);
        HttpClient browser = await SignedIn(site: site);
        var response = await browser.PatchAsJsonAsync("/alerts/1", new { status = "Acknowledged" }, Cancel);
        Assert.Equal(expected, response.StatusCode);
    }

    [Fact]
    public async Task The_sign_in_and_an_open_stream_end_with_the_key()
    {
        var clock = new FakeTimeProvider(DateTimeOffset.UtcNow);
        using var app = new TestApp(services => services.AddSingleton<TimeProvider>(clock),
            new() { ["Api:Keys:1:Expires"] = clock.GetUtcNow().AddHours(1).ToString("O") });
        HttpClient browser = await SignedIn(app);
        await using var messages = Stream(browser).GetAsyncEnumerator(Cancel);
        Assert.True(await messages.MoveNextAsync());

        clock.Advance(TimeSpan.FromMinutes(61));   // the sign-in would have lasted 8 hours; the key had 1 left
        while (await messages.MoveNextAsync()) { }   // ends, instead of running into the 20 seconds
        Assert.Equal(HttpStatusCode.Unauthorized, (await browser.GetAsync("/session", Cancel)).StatusCode);
    }

    [Fact]
    public async Task An_open_page_doesnt_hold_up_a_restart()
    {
        await using var messages = Stream(await SignedIn()).GetAsyncEnumerator(Cancel);
        Assert.True(await messages.MoveNextAsync());
        _app.Services.GetRequiredService<IHostApplicationLifetime>().StopApplication();
        while (await messages.MoveNextAsync()) { }
    }

    [Fact]
    public async Task Five_open_dashboards_per_person()
    {
        HttpClient browser = await SignedIn();
        List<HttpResponseMessage> open = [];
        for (int i = 0; i < 5; i++)
            open.Add(await browser.GetAsync("/dashboard/stream", HttpCompletionOption.ResponseHeadersRead, Cancel));
        Assert.All(open, response => Assert.Equal(HttpStatusCode.OK, response.StatusCode));
        Assert.Equal(HttpStatusCode.TooManyRequests, (await browser.GetAsync("/dashboard/stream", HttpCompletionOption.ResponseHeadersRead, Cancel)).StatusCode);
        open.ForEach(response => response.Dispose());
    }

    [Fact]
    public async Task The_page_is_public_and_locked_down()
    {
        var response = await _app.Browser().GetAsync("/", Cancel);
        string html = await response.Content.ReadAsStringAsync(Cancel);
        string policy = response.Headers.GetValues("Content-Security-Policy").Single();
        Assert.Equal("text/html", response.Content.Headers.ContentType?.MediaType);
        Assert.Contains("script-src 'self'", policy);
        Assert.DoesNotContain("unsafe", policy);
        Assert.Contains("require-trusted-types-for 'script'", policy);
        Assert.DoesNotContain("onclick", html);
    }

    [Fact]
    public async Task The_chart_has_every_hour_and_puts_alerts_in_theirs()
    {
        var clock = new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, 12, 30, 0, TimeSpan.Zero));
        using var app = new TestApp(services => services.AddSingleton<TimeProvider>(clock));
        await app.Client(TestApp.IngestKey).PostAsync("/ingest", new StringContent(Attack, Encoding.UTF8, "text/plain"), Cancel);
        DashboardState state = await app.Services.GetRequiredService<DashboardReader>().ReadAsync(Cancel);

        Assert.Equal(24, state.Hours.Count);
        Assert.Equal(new DateTimeOffset(2026, 12, 22, 12, 0, 0, TimeSpan.Zero), state.Hours[^1].Start);
        HourDto busy = Assert.Single(state.Hours, hour => hour.High + hour.Medium + hour.Low > 0);
        Assert.Equal(10, busy.Start.Hour);
    }
}
```

`dotnet test` now passes 108 tests.

### Step 9: something to look at

An empty dashboard teaches nothing. `tools/traffic.cs` sends a made-up day of logins to `/ingest`, then keeps adding lines to the log Sentinel follows:

```csharp
// Pretend portal traffic for trying the dashboard: a day of history through /ingest, then live
// lines appended to the log Sentinel follows. Run from the solution folder:
//   dotnet run --file tools/traffic.cs
// It only writes to Sentinel/data/live.log and to your own Sentinel on localhost.
using System.Text;

string log = Path.Combine("Sentinel", "data", "live.log");
if (!File.Exists(log))
{
    Console.Error.WriteLine($"{log} not found: run this from the solution folder.");
    return 1;
}
var random = new Random(26);   // the same numbers every run
string[] staff = ["mgarcia", "kpatel", "jsmith", "lchen", "deploy", "rjones"];
string[] targets = ["tnguyen", "awilson", "bcole", "hpark", "mlopez"];

if (Environment.GetEnvironmentVariable("INGEST") is { Length: > 0 } key)
{
    var history = new StringBuilder();
    DateTimeOffset now = DateTimeOffset.UtcNow;
    // Attacks at these many hours ago; the rest of the day is people logging in.
    int[] guessing = [22, 17, 9, 8, 3], stuffing = [9], takeover = [8], scripts = [15, 9, 2];
    for (int ago = 23; ago >= 1; ago--)
    {
        DateTimeOffset hour = now.AddHours(-ago);
        for (int i = 0; i < 8; i++) history.AppendLine(Line(hour.AddMinutes(i), "OK", staff[random.Next(staff.Length)], "192.0.2.15"));
        if (guessing.Contains(ago)) Guess(history, hour.AddMinutes(12), "lchen", $"203.0.113.{40 + ago}", 6);
        if (takeover.Contains(ago)) { Guess(history, hour.AddMinutes(20), "jsmith", "203.0.113.45", 5); history.AppendLine(Line(hour.AddMinutes(21), "OK", "jsmith", "203.0.113.45")); }
        if (stuffing.Contains(ago)) for (int i = 0; i < 12; i++) history.AppendLine(Line(hour.AddMinutes(25).AddSeconds(i * 3), "FAIL", $"member{i:000}", "198.51.100.66"));
        if (scripts.Contains(ago)) history.AppendLine(Line(hour.AddMinutes(30), "FAIL", "rjones", $"198.51.100.{ago}", "python-requests/2.32"));
    }
    using var http = new HttpClient();
    http.DefaultRequestHeaders.Add("X-Api-Key", key);
    HttpResponseMessage answer = await http.PostAsync("https://localhost:5443/ingest", new StringContent(history.ToString(), Encoding.UTF8, "text/plain"));
    Console.WriteLine($"History: {(int)answer.StatusCode} {await answer.Content.ReadAsStringAsync()}");
}

Console.WriteLine($"Writing to {log} (Ctrl+C to stop)");
for (int second = 0; ; second++)
{
    if (second % 3 == 0) Write(Line(DateTimeOffset.UtcNow, "OK", staff[random.Next(staff.Length)], "192.0.2.15"));
    if (second % 40 == 10)   // every 40 seconds, someone guesses a password
        for (int i = 0; i < 5; i++) Write(Line(DateTimeOffset.UtcNow, "FAIL", targets[second / 40 % targets.Length], $"203.0.113.{100 + second / 40}"));
    if (second == 20)        // and once, an attacker's browser calls itself a script
        Write(Line(DateTimeOffset.UtcNow, "FAIL", "rjones", "198.51.100.99", "curl/8<img/src=x/onerror=alert(1)>"));
    await Task.Delay(1000);
}

void Write(string line) => File.AppendAllText(log, line + "\n");
void Guess(StringBuilder to, DateTimeOffset start, string user, string ip, int times)
{
    for (int i = 0; i < times; i++) to.AppendLine(Line(start.AddSeconds(i * 4), "FAIL", user, ip));
}
static string Line(DateTimeOffset at, string outcome, string user, string ip, string? agent = null) =>
    $"{at.UtcDateTime:yyyy-MM-ddTHH:mm:ssZ} {outcome} user={user} ip={ip} method=password{(agent is null ? "" : $" ua={agent}")}";
```

> [!NOTE]
> The addresses are documentation addresses, the people don't exist, and the program only talks to your own Sentinel on `localhost`.

## Run it

Start the service as in S23. In a second terminal, from the solution folder, with the shipper's key in `$INGEST`:

```text
$ INGEST="$INGEST" dotnet run --file tools/traffic.cs
History: 200 {"lines":235,"events":235,"ignored":0,"malformed":0,"raised":12}
Writing to Sentinel/data/live.log (Ctrl+C to stop)
```

Open `https://localhost:5443/` and sign in with your analyst key. The page shows one High alert (an account takeover at the top of the list, though newer alerts exist), a day of columns with a cluster of attacks in one hour, and "Live, updated" with a time that moves. Within a minute a new brute force alert slides in, and you didn't touch anything.

Now try these. Each one is a promise the code makes:

1. **Open the page in two windows** and acknowledge an alert in one. The other follows within a second.
2. **Look for the user agent `curl/8<img/src=x/onerror=alert(1)>`** among the Low alerts. An attacker sent it, hoping it would become a picture tag that runs a script in the browser of whoever reads the alerts. On your page it's text, and nothing happens.
3. **Stop the traffic program and wait two minutes.** "Can Sentinel see?" changes to `log: Degraded`, and S17's "Log went quiet" alert arrives as High. The page is live, but Sentinel is blind.
4. **Stop the service** with Ctrl+C while the page is open. It stops at once. After 25 seconds the page turns pale: `No data since 18:13:52. The numbers below are old.` Start the service again, and the page recovers without you.

What the browser does, step by step, with `curl` in its place (the cookie is shortened):

```text
$ curl -s -i --cacert ~/sentinel-dev.pem -c cookies.txt -H 'Content-Type: application/json' --data "{\"key\":\"$ANALYST\"}" $API/signin
HTTP/2 200 
content-type: application/json; charset=utf-8
date: Wed, 23 Dec 2026 02:17:48 GMT
cache-control: no-store
expires: Thu, 01 Jan 1970 00:00:00 GMT
pragma: no-cache
set-cookie: __Host-sentinel=CfDJ8…; path=/; secure; samesite=strict; httponly
x-content-type-options: nosniff
content-security-policy: default-src 'none'; frame-ancestors 'none'
referrer-policy: no-referrer

{"name":"analyst-sam"}

$ curl -s --cacert ~/sentinel-dev.pem -b cookies.txt $API/session
{"name":"analyst-sam"}

$ curl -s -N -m 12 --cacert ~/sentinel-dev.pem -b cookies.txt $API/dashboard/stream | cut -c 1-160
event: state
data: {"at":"2026-12-23T02:17:49.3982473+00:00","checks":[{"name":"database","status":"Healthy","detail":null},{"name":"log","status":"Healthy","detail":null}],
retry: 3000

event: state
data: {"at":"2026-12-23T02:17:59.4005922+00:00","checks":[{"name":"database","status":"Healthy","detail":null},{"name":"log","status":"Healthy","detail":null}],
retry: 3000

$ curl -s --cacert ~/sentinel-dev.pem -b cookies.txt -X PATCH -H 'Sec-Fetch-Site: same-site' -H 'Content-Type: application/json' --data '{"status":"Resolved"}' $API/alerts/1
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.4","title":"Forbidden","status":403,"traceId":"00-…"}

$ curl -s --cacert ~/sentinel-dev.pem -w ' -> %{http_code}\n' $API/dashboard/stream
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Unauthorized","status":401,"traceId":"00-…"} -> 401
```

A script can't read the cookie (`httponly`), it never travels without encryption (`secure`), and other sites' requests don't carry it (`samesite=strict`). The stream sent a message at once and another 10 seconds later, with nothing happening in between. The `PATCH` had a perfectly good cookie and was still refused, because it said it came from another page on `localhost`. The service log has both sides of it:

```text
02:17:49 info: Sentinel.Service.ApiKeyStore[4005] analyst-sam signed in to the dashboard from 127.0.0.1
02:18:01 warn: Sentinel.Service.ApiKeyStore[4006] Refused PATCH /alerts/1 with analyst-sam's cookie: sent from another site (same-site)
```

Open the browser's developer tools, and try the attack yourself in the console:

```text
> document.body.innerHTML += "<b>x</b>"
Failed to set the 'innerHTML' property on 'Element': This document requires 'TrustedHTML' assignment.
> document.cookie
''
```

## How it works

### Server-sent events

HTTP normally has the browser ask and the server answer. To hear about news without asking every second, the server can simply not finish its answer. **Server-sent events** (SSE) is that idea with a small format: a response of type `text/event-stream`, with an `event:` line, a `data:` line and a blank line for each message. In the browser, `EventSource` reads it, and reconnects by itself when the connection drops. `TypedResults.ServerSentEvents`, new in .NET 10, writes it from an `IAsyncEnumerable`: every `yield return` is one message.

SSE only goes one way, from server to browser. That's enough here, since the buttons send ordinary requests. When both sides talk all the time (a chat, a game), use WebSockets, usually [through SignalR](/tracks/aspnet/a17-signalr).

`EventSource` can't send headers, so it can't send an API key in `X-Api-Key`. You'll see code that puts the key in the URL instead. Don't: URLs end up in server logs, proxies and the browser's history. This is one of the two reasons for the cookie. The other is that the page would have to keep the key somewhere, and whatever a page's script can read, an injected script can send away.

### Send the state, not the change

The stream could send "alert 14 was added" and "alert 9 was resolved". Then the page has to apply each change correctly, in order, and a page that missed three of them while the laptop was asleep would be wrong until someone reloads it.

This page gets everything, every time: about 4 KB. A page that has just opened, one that missed an hour and one that missed nothing are all right after the next message. That costs a few small queries per change, which is nothing for a team of three. For thousands of viewers you'd read the state once and share it, and at some point send changes after all.

Two details make it reliable. The stream takes `NextChange` **before** it reads the database, so a change that's saved during the read isn't lost: the task it's about to wait for is already finished. And `DashboardFeed` listens to EF Core's saves instead of being called by each endpoint, so nobody can add an endpoint next year and forget to call it.

### Noticing silence

A connection can be open and useless: the server froze, or a firewall between you and it dropped the connection without telling either side. In those cases `EventSource` reports no error. So the page only believes messages. The server promises one every 10 seconds, and when two in a row are missing, the page says since when, and fades the numbers so nobody reads them as current. Try it on macOS or Linux: `kill -STOP` the service's process id freezes it. The browser sees an open connection and nothing wrong, and the page complains after 25 seconds. `kill -CONT` wakes the service up again.

There are three different ways to go blind, and the page shows each: the page has lost the service (`No data since`), the service has lost the log (`log: Degraded`), and the log's format has changed (`lines couldn't be read`).

### The cookie, and requests you didn't mean

A cookie is sent by the browser, not by your script. That's the convenience and the danger: any page you visit can make your browser send a request to Sentinel, and the browser would add the cookie. This is **cross-site request forgery** (CSRF). Three things stop it here:

- `SameSite=Strict`: requests started by other sites don't carry the cookie.
- The API only accepts JSON, and a browser asks permission (a CORS preflight request) before it sends JSON to another origin. Sentinel never gives it.
- `Sec-Fetch-Site`, checked by `UseSameOriginForCookies`. "Same site" is wider than it sounds: `https://localhost:3000` is the same site as `https://localhost:5443`, and `blog.harbor.example` the same as `sentinel.harbor.example`. The header tells them apart, and scripts can't set it.

Requests with an API key skip this check. No browser adds that header by itself, so there's nothing to forge.

### Text from attackers

User names, user agents and paths in a log are written by whoever connects. Putting them in a page with `innerHTML` would let an attacker run scripts as the analyst who reads the alert: **stored cross-site scripting** (XSS), aimed at the security team. There are three layers here, and each works alone:

1. `textContent` shows text as text. The page uses nothing else.
2. `script-src 'self'`: even if a tag got into the page, the browser runs no inline script and no script from elsewhere.
3. `require-trusted-types-for 'script'`: the browser refuses `innerHTML` with a string. If someone adds it next year, it breaks on the first try, on their machine.

### Streams outlive decisions

Authorization runs when a request starts. An ordinary request is over in milliseconds; a stream can be open for days. So the stream itself has to know when to stop. It ends when the sign-in expires, and the sign-in never outlives the key. It ends when the service stops, too: without `ApplicationStopping`, one open page held up a restart for 30 seconds in a test. With it, the service stopped in 0.1 seconds.

> [!PITFALL]
> **Signing out ends the cookie in this browser, not a stolen copy of it.** A cookie like this one is valid by itself until it expires. If one may have leaked, replace the analyst's key and restart: `OnValidatePrincipal` compares the key's fingerprint, so every sign-in made with the old key stops. Systems with many users keep a list of sessions on the server to end them one by one.

> [!PITFALL]
> **Buffering.** A proxy in front of the service may collect a response before passing it on, and a stream never finishes. If messages arrive in clumps or not at all behind nginx, turn off `proxy_buffering` for `/dashboard/stream`. Over HTTP/1.1 a browser also opens at most six connections to a server, and each open dashboard uses one. HTTP/2, which Kestrel uses with HTTPS, doesn't have that limit.

> [!NOTE]
> In the container from S24, the keys that encrypt the cookie only live in memory, so a restart signs everyone out. Several copies of a service behind a load balancer would each reject the others' cookies: they need shared keys (`PersistKeysToDbContext`, for example).

> [!INTERVIEW]
> "How would you push live updates to a web page?" Server-sent events when only the server talks: plain HTTP, reconnecting built in, one endpoint. WebSockets when both sides do. Polling every few seconds is a fair answer for slow-moving data. Then say what happens when it breaks: how the client catches up after a gap, how it notices silence, how authentication ends an open connection, and what a server restart does.

> [!CHALLENGE]
> 1. The team opens cases with `curl` (S22). Let them do it from the page: tick alerts, type a title, press a button. Two things make this harder than it looks: the table is redrawn at every message, and a colleague may resolve an alert you've ticked.
> 2. Think about it: someone suggests hanging the dashboard on a big screen in the office, signed in all day with an analyst's key. What's wrong with that, and what would you build?

> [!CHECK]
> - Why does the server send a message every 10 seconds when nothing has happened?
> - What's gained by sending the whole state instead of each change?
> - Why isn't `SameSite=Strict` enough on its own?
> - Which three layers stop a user agent like `<img src=x onerror=...>`, and why have more than one?

## Solution: cases from the page, and the big screen

Try the challenge before reading this.

**1.** What's ticked is the one thing only this page knows, so it needs a place outside the table. In `index.html`, under the "Needs someone" heading:

```html
      <form id="case-form" hidden>
        <label for="case-title">Title of the new case</label>
        <input id="case-title" maxlength="200" required>
        <button type="submit" id="case-open">Open a case</button>
      </form>
```

In `dashboard.js`, with the other variables:

```javascript
const picked = new Set();    // alerts ticked for a new case: the one thing only this page knows
```

In `drawAlerts`, a tick box in front of the severity, for alerts that aren't in a case yet:

```javascript
    const severity = element("td");
    if (!alert.caseId) severity.append(tick(alert));
```

and before the comment about the keyboard focus:

```javascript
  // An alert that was resolved, or put in a case by someone else, can't be picked any more.
  const free = new Set(alerts.filter(alert => !alert.caseId).map(alert => alert.id));
  for (const id of picked) if (!free.has(id)) picked.delete(id);
  showCaseForm();
```

Then the new part:

```javascript
function tick(alert) {
  const box = element("input");
  box.type = "checkbox";
  box.checked = picked.has(alert.id);
  box.dataset.action = `${alert.id} pick`;   // keeps the focus through a redraw, like the buttons
  box.setAttribute("aria-label", `Pick alert ${alert.id} for a case: ${alert.title}`);
  box.addEventListener("change", () => {
    box.checked ? picked.add(alert.id) : picked.delete(alert.id);
    showCaseForm();
  });
  return box;
}

function showCaseForm() {
  $("case-form").hidden = picked.size === 0;
  $("case-open").textContent = `Open a case with ${picked.size} alert${picked.size === 1 ? "" : "s"}`;
}

$("case-form").addEventListener("submit", async event => {
  event.preventDefault();
  const response = await send("POST", "/cases", { title: $("case-title").value, alertIds: [...picked] });
  $("problem").hidden = response.ok;
  if (!response.ok) {
    $("problem").textContent = `The case wasn't opened: ${await reason(response)}`;
    return;
  }
  $("case-title").value = "";
  picked.clear();
  showCaseForm();   // the table and the list of cases follow with the next message
});
```

And in `dashboard.css`:

```css
#case-form { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .75rem; margin-top: .75rem; }
#case-form input { flex: 1 1 14rem; }
td input[type="checkbox"] { width: 1.1rem; height: 1.1rem; margin: 0 .5rem 0 0; vertical-align: middle; accent-color: var(--accent); }
```

The ticks survive a redraw because `tick` asks `picked` whether the box is ticked. The title survives because the form isn't in the table. If someone else puts the same alert in a case a moment before you, the API answers **409**, and the page shows its reason: `Alert 9 is already in case 1.` Nothing on the server had to change: S22's rules, its audit trail and its tests cover the button too. The entry in the audit trail has the analyst's name, because the cookie carries it.

**2.** Anyone who walks past can press the buttons as that analyst, so the audit trail stops telling the truth. The screen shows member names and addresses to visitors. And the sign-in ends after 8 hours, so somebody will ask for one that never does. Build a third role, `screen`, whose key can open a stream and nothing else, with its own smaller state: counts, the chart and the health checks, with no names. Leaving data out on the server is what protects it; hiding it in the page's CSS wouldn't. Give the key an expiry date and let it reach the service only from that screen's address.

## Checkpoint

The extra is done: alerts appear on a page seconds after the log line, everyone sees the same state, and the page says so when it stops. Analysts sign in once and work from the page, and an attacker's text stays text. Sentinel went from reading one log line in S1 to a service that people can watch. For the same idea in other tools, see [the dashboard in KQL and Microsoft Sentinel](/tracks/kql-hunting/k10-security-dashboard) and [the one in Python](/tracks/python-projects/p10-log-dashboard).
