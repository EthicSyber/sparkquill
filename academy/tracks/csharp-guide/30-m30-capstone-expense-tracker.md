---
title: "M30: Capstone: ship the Expense Tracker"
group: "Part 5: Building apps"
summary: Bring it together: error handling end to end, integration tests, security basics, secrets, publishing and containers, and a production checklist.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- How one error travels from Core to the screen, and where each layer handles it
- Integration tests that run the whole API in memory with `WebApplicationFactory`
- Security basics against the OWASP API Security Top 10: an API key, secrets, rate limits, validation
- Publishing: framework-dependent, self-contained, and as a container image
- Updating a production database with a migration bundle
- A checklist for "ready for production"

This is the last step of the Expense Tracker. By the end, it's an app you could run for real: a Core library with the rules, a database, an API that only lets the right caller change anything, a web UI that copes when things go wrong, 43 tests, and container images that start with one command.

## The finished solution

```text
ExpenseTracker/
├── ExpenseTracker.slnx, Directory.Build.props, Directory.Packages.props, .editorconfig, .gitignore
├── dotnet-tools.json                 dotnet-ef, pinned for everyone (M28)
├── compose.yaml                      the API and the web app together (practice 2)
├── src/
│   ├── ExpenseTracker.Core/          domain, rules, ExpenseService, stores, options (M25, M26)
│   ├── ExpenseTracker.Data/          EF Core, migrations, the SQLite store (M28)
│   ├── ExpenseTracker.Cli/           the command line (M25, M26)
│   ├── ExpenseTracker.Api/           the REST API (M27, and this module)
│   └── ExpenseTracker.Web/           the Blazor UI (M29, and this module)
└── tests/
    └── ExpenseTracker.Tests/         unit, database, client and integration tests
```

`dotnet new gitignore` wrote the standard .NET `.gitignore` (it already ignores `bin/`, `obj/` and `.env`); four lines at the end keep local databases and publish output out of Git:

```text
# excerpt: .gitignore
*.db
*.db-shm
*.db-wal
out/
```

## Errors, end to end

Every layer has one job when something goes wrong, and no layer does another's:

| Layer | Expected problem | What it does |
|---|---|---|
| Core | broken rule, missing expense | throws `ExpenseValidationException` / `NotFoundException` (M25) |
| Data | someone else saved first | EF throws `DbUpdateConcurrencyException` (M28) |
| API | the app's own exceptions, unreadable JSON | the exception handler answers 400 / 404 problem details; anything else is a bare 500, logged (M27) |
| API | no key, or too many writes | 401 / 429 problem details (this module) |
| Web client | 404, validation problem | `null`, or `ApiValidationException` with the field errors (M29) |
| Web form | the API's field errors | shown under each field (M29) |
| Web layout | anything else, such as the API being down | an error boundary shows a clear message and a "Try again" button (this module) |

The new piece is the last row. Blazor's `ErrorBoundary` catches exceptions from the components inside it, while they render or run their lifecycle methods, and shows its `ErrorContent` instead of breaking the whole app with the yellow "An unhandled error has occurred" bar. Wrapping `@Body` in the layout puts one around every page:

```razor
@* src/ExpenseTracker.Web/Components/Layout/MainLayout.razor *@
@inherits LayoutComponentBase

<header class="top">
    <span class="brand">Expense Tracker</span>
    <nav>
        <NavLink href="" Match="NavLinkMatch.All">Summary</NavLink>
        <NavLink href="expenses" Match="NavLinkMatch.All">Expenses</NavLink>
        <NavLink href="expenses/new">Add expense</NavLink>
    </nav>
</header>

<main>
    @* Anything that fails while showing a page lands here, instead of breaking the whole app. *@
    <ErrorBoundary @ref="_errors">
        <ChildContent>@Body</ChildContent>
        <ErrorContent Context="ex">
            <div class="problem">
                <h1>Something went wrong</h1>
                @if (ex is HttpRequestException)
                {
                    <p>The Expense Tracker API isn't answering. Is it running? Your data is safe; try again in a moment.</p>
                }
                else
                {
                    <p>This page hit an error it didn't expect. It has been logged.</p>
                }
                <button @onclick="() => _errors?.Recover()">Try again</button>
            </div>
        </ErrorContent>
    </ErrorBoundary>
</main>

<div id="blazor-error-ui" data-nosnippet>
    An unhandled error has occurred.
    <a href="." class="reload">Reload</a>
    <span class="dismiss">🗙</span>
</div>

@code {
    ErrorBoundary? _errors;

    // A new page starts with a clean slate, even if the last one failed.
    protected override void OnParametersSet() => _errors?.Recover();
}
```

With the web app running and the API stopped, clicking "Summary" now shows "Something went wrong" and "The Expense Tracker API isn't answering. Is it running? Your data is safe; try again in a moment.", with the menu still working. Restart the API and "Try again" brings the page back.

## Integration tests

The unit tests from M24 to M29 test pieces on their own. An **integration test** sends real HTTP requests through the whole API: routing, the API key, JSON binding, validation, the exception handler, the service, EF Core and a real database. It catches the mistakes that live *between* the pieces, like the middleware order bug in M27.

`WebApplicationFactory<Program>` (package `Microsoft.AspNetCore.Mvc.Testing`) starts the API in memory and gives you an `HttpClient` wired straight into it: no port, no network. A subclass sets up the test's own world, with settings that override `appsettings.json`:

```csharp
// tests/ExpenseTracker.Tests/Api/ApiFactory.cs
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;

namespace ExpenseTracker.Tests.Api;

/// <summary>
/// Starts the real API in memory, with its own SQLite file and a known API key.
/// Requests go straight into the app: no port, no network.
/// </summary>
public sealed class ApiFactory : WebApplicationFactory<Program>
{
    public const string Key = "test-key-0123456789abcdef0123456789abcdef";

    /// <summary>Low, so a test can reach the limit quickly.</summary>
    public const int WritesPerMinute = 5;

    readonly string _database = Path.Combine(Path.GetTempPath(), $"expenses-test-{Guid.NewGuid():N}.db");

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("ConnectionStrings:Expenses", $"Data Source={_database};Pooling=False");
        builder.UseSetting("Api:Key", Key);
        builder.UseSetting("Api:WritesPerMinute", WritesPerMinute.ToString(System.Globalization.CultureInfo.InvariantCulture));
    }

    /// <summary>A client that sends the API key, like the web app does.</summary>
    public HttpClient CreateTrustedClient()
    {
        HttpClient client = CreateClient();
        client.DefaultRequestHeaders.Add("X-Api-Key", Key);
        return client;
    }

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        File.Delete(_database);
    }
}
```

`UseEnvironment("Testing")` means neither the Development settings nor the Development-only behaviour apply, so the tests see the API as production would. Each test class instance makes its own factory, so each test gets its own fresh, migrated, seeded database file.

```csharp
// tests/ExpenseTracker.Tests/Api/ApiTests.cs
using System.Net;
using System.Net.Http.Json;
using ExpenseTracker.Core.Domain;
using Microsoft.AspNetCore.Http;

namespace ExpenseTracker.Tests.Api;

/// <summary>
/// The whole stack at once: HTTP, routing, the API key, validation, the exception handler,
/// the service, EF Core and a real SQLite database. One fresh API (and database) per test.
/// </summary>
public sealed class ApiTests : IAsyncDisposable
{
    readonly ApiFactory _api = new();
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public ValueTask DisposeAsync() => _api.DisposeAsync();

    static ExpenseInput Cinema => new(new DateOnly(2026, 12, 20), 19.99m, 4, "Cinema with Sam");

    [Fact]
    public async Task The_summary_comes_from_the_seeded_database()
    {
        var summary = await _api.CreateClient().GetFromJsonAsync<MonthSummary>("/api/summary/2026/12", _ct);

        Assert.Equal(1381.84m, summary!.Total);
        Assert.Equal("Home", summary.Categories[0].Category);
    }

    [Fact]
    public async Task Adding_returns_201_with_a_Location_that_works()
    {
        using var client = _api.CreateTrustedClient();

        using var response = await client.PostAsJsonAsync("/api/expenses", Cinema, _ct);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var added = await client.GetFromJsonAsync<Expense>(response.Headers.Location, _ct);
        Assert.Equal("Cinema with Sam", added!.Description);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("wrong-key")]
    public async Task Writes_without_the_right_key_are_401_and_change_nothing(string? key)
    {
        using var client = _api.CreateClient();
        if (key is not null) client.DefaultRequestHeaders.Add("X-Api-Key", key);

        using var post = await client.PostAsJsonAsync("/api/expenses", Cinema, _ct);
        using var delete = await client.DeleteAsync("/api/expenses/1", _ct);

        Assert.Equal(HttpStatusCode.Unauthorized, post.StatusCode);
        Assert.Equal(HttpStatusCode.Unauthorized, delete.StatusCode);
        Assert.NotNull(await client.GetFromJsonAsync<Expense>("/api/expenses/1", _ct));
    }

    [Fact]
    public async Task Broken_rules_are_a_validation_problem_with_every_field()
    {
        using var client = _api.CreateTrustedClient();

        using var response = await client.PostAsJsonAsync("/api/expenses",
            new ExpenseInput(new DateOnly(2099, 1, 1), -5m, 9, ""), _ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType!.MediaType);
        var problem = await response.Content.ReadFromJsonAsync<HttpValidationProblemDetails>(_ct);
        Assert.Equal(["amount", "date", "description", "categoryId"], problem!.Errors.Keys);
    }

    [Fact]
    public async Task Unreadable_JSON_is_a_400_without_internal_details()
    {
        using var client = _api.CreateTrustedClient();

        using var response = await client.PostAsync("/api/expenses",
            new StringContent("""{ "date": "yesterday" }""", System.Text.Encoding.UTF8, "application/json"), _ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        string body = await response.Content.ReadAsStringAsync(_ct);
        Assert.DoesNotContain("ExpenseTracker.Core", body, StringComparison.Ordinal);   // not Development: no type names
    }

    [Fact]
    public async Task Too_many_writes_in_a_minute_are_429()
    {
        using var client = _api.CreateTrustedClient();
        var codes = new List<HttpStatusCode>();

        for (int i = 0; i <= ApiFactory.WritesPerMinute; i++)
        {
            using var response = await client.DeleteAsync($"/api/expenses/{i + 1}", _ct);
            codes.Add(response.StatusCode);
        }

        Assert.All(codes[..^1], c => Assert.Equal(HttpStatusCode.NoContent, c));
        Assert.Equal(HttpStatusCode.TooManyRequests, codes[^1]);
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/api/categories", _ct)).StatusCode);   // reads aren't limited
    }

    [Fact]
    public async Task Health_is_reported_for_load_balancers()
    {
        using var response = await _api.CreateClient().GetAsync("/health", _ct);

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Equal("Healthy", await response.Content.ReadAsStringAsync(_ct));
    }
}
```

> [!NOTE]
> `WebApplicationFactory<Program>` needs to name the API's `Program` class, which the compiler generates from the top-level statements in `Program.cs`. In .NET 10 that class is public, so the test project can use it directly. The test project also references the web app, which has its own `Program`; the `Aliases="web"` on that project reference (and `extern alias web;` in its test file) keeps the two apart.

```text
Running tests from /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64)
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64) passed (3s 901ms)
Test run summary: Passed!
  total: 43
  failed: 0
  succeeded: 43
  skipped: 0
  duration: 4s 304ms
```

## Security basics

The **OWASP API Security Top 10** (2023 edition) lists the commonest ways APIs get broken into. Here's each one, and where the Expense Tracker stands:

| Risk | What it means | In the Expense Tracker |
|---|---|---|
| API1 Broken object level authorization | user A can read user B's thing by changing an id | one owner, so no per-user data yet; a multi-user version must check ownership on every id |
| API2 Broken authentication | weak or missing proof of who is calling | an API key on every write, compared in fixed time |
| API3 Broken object property level authorization | a client sets fields it shouldn't (say, `id`) | input is `ExpenseInput`, which has no `Id`; output never includes the `Category` navigation |
| API4 Unrestricted resource consumption | one caller floods the API | writes limited per client; descriptions capped at 200 characters |
| API5 Broken function level authorization | a reader can call admin functions | reads are open, every write needs the key |
| API6 Sensitive business flows | automating a flow to abuse it | not applicable to this app |
| API7 Server-side request forgery | the API fetches a URL an attacker chose | the API never fetches URLs |
| API8 Security misconfiguration | debug output, stack traces, open docs | no stack traces in responses; OpenAPI only in Development; parser details only in Development |
| API9 Improper inventory management | forgotten old endpoints | one documented API, described by OpenAPI |
| API10 Unsafe consumption of APIs | trusting another API's data | the web app treats the API's answers as data and handles failures |

Two classics aren't on that list because the frameworks already handle them: **SQL injection** (EF Core always sends values as parameters, M28) and **cross-site scripting** (Razor encodes everything it writes into a page, M29). Both stay handled as long as you don't build SQL from strings or write raw HTML yourself.

### An API key for writes

The app has one owner, so it doesn't need user accounts. It does need to stop *anyone* who can reach it from changing your data. An **API key** is a long random secret that callers send in a header. An **endpoint filter** checks it before the handler runs:

```csharp
// src/ExpenseTracker.Api/ApiKey.cs
using System.Security.Cryptography;
using System.Text;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Api;

/// <summary>The "Api" configuration section. The key is a secret: user secrets in development, an environment variable in production.</summary>
public sealed class ApiKeyOptions
{
    public const string Section = "Api";
    public const string Header = "X-Api-Key";

    public string Key { get; set; } = "";
}

/// <summary>An endpoint filter: the request must carry the right key in the X-Api-Key header, or it gets a 401.</summary>
public sealed class ApiKeyFilter(IOptions<ApiKeyOptions> options) : IEndpointFilter
{
    readonly byte[] _key = Encoding.UTF8.GetBytes(options.Value.Key);

    public async ValueTask<object?> InvokeAsync(EndpointFilterInvocationContext context, EndpointFilterDelegate next)
    {
        string sent = context.HttpContext.Request.Headers[ApiKeyOptions.Header].ToString();
        // FixedTimeEquals takes as long for a nearly-right key as for a wrong one,
        // so an attacker can't guess the key one character at a time by timing the answers.
        if (!CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(sent), _key))
            return TypedResults.Problem(
                statusCode: StatusCodes.Status401Unauthorized,
                title: "A valid API key is required.",
                detail: $"Send it in the {ApiKeyOptions.Header} header.");
        return await next(context);
    }
}

public static class ApiKeyExtensions
{
    public static IServiceCollection AddApiKey(this IServiceCollection services, IConfiguration configuration)
    {
        services.AddOptions<ApiKeyOptions>()
            .Bind(configuration.GetSection(ApiKeyOptions.Section))
            .Validate(o => o.Key.Length >= 32, "Api:Key must be set, and at least 32 characters long.")
            .ValidateOnStart();
        services.AddSingleton<ApiKeyFilter>();
        return services;
    }

    /// <summary>
    /// Only callers with the API key may use this endpoint (or every endpoint in this group),
    /// and only so many times a minute.
    /// </summary>
    public static TBuilder RequireApiKey<TBuilder>(this TBuilder builder) where TBuilder : IEndpointConventionBuilder =>
        builder.AddEndpointFilter<TBuilder, ApiKeyFilter>()
            .RequireRateLimiting(RateLimits.Writes)
            .ProducesProblem(StatusCodes.Status401Unauthorized)
            .ProducesProblem(StatusCodes.Status429TooManyRequests);
}
```

`RequireApiKey()` goes on the POST, PUT and DELETE endpoints in `ExpenseEndpoints.cs`. A write without it:

```text
$ curl -i -X DELETE http://localhost:5080/api/expenses/1
HTTP/1.1 401 Unauthorized
Content-Type: application/problem+json
Server: Kestrel
Transfer-Encoding: chunked

{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"A valid API key is required.","status":401,"detail":"Send it in the X-Api-Key header.","traceId":"00-1bb4fe4bc512f86a29a88259d295f372-c6430fd8f3b78043-00"}
```

The web app sends the key with every request from its typed client, set up in `Program.cs`:

```csharp
// excerpt: src/ExpenseTracker.Web/Program.cs
builder.Services.AddHttpClient<ExpenseApiClient>(client =>
{
    client.BaseAddress = new Uri(apiBase);
    client.DefaultRequestHeaders.Add("X-Api-Key", apiKey);   // every call carries the key; only writes need it
});
```

> [!TIP]
> An API key is right for one trusted caller, like this web app. For many people with their own accounts, use ASP.NET Core Identity or an identity provider with tokens; the ASP.NET track's lessons on Identity and JWT cover that, and the rest of this design (filters on route groups, problem details) stays the same.

### Secrets

The key is a secret, so it's never in `appsettings.json` or in Git. In development, both apps get the same key from **user secrets** (M26), which the host reads in the Development environment:

```text
$ key=$(openssl rand -hex 32)
$ dotnet user-secrets set "Api:Key" "$key" --project src/ExpenseTracker.Api
Successfully saved Api:Key to the secret store.
$ dotnet user-secrets set "ExpenseApi:ApiKey" "$key" --project src/ExpenseTracker.Web
Successfully saved ExpenseApi:ApiKey to the secret store.
```

`openssl rand -hex 32` makes 32 random bytes, written as 64 hex characters. `AddApiKey` validates on start that the key is at least 32 characters, so an app with no key, or a weak one, refuses to start instead of running unprotected.

In production, the same keys come from **environment variables**: `Api__Key` for the API and `ExpenseApi__ApiKey` for the web app, set by whatever runs the app (the container commands below, a cloud host's settings page, or a secret store such as Azure Key Vault or a Kubernetes secret).

### A limit on writes

`RequireApiKey()` also applies a **rate limit**: each client address may make 30 writes a minute (`Api:WritesPerMinute`), and the 31st gets `429 Too Many Requests`. ASP.NET Core's rate limiter does the counting:

```csharp
// src/ExpenseTracker.Api/RateLimits.cs
using System.Threading.RateLimiting;

namespace ExpenseTracker.Api;

/// <summary>A limit on writes per client, so one caller (or a stolen key in a loop) can't flood the database.</summary>
public static class RateLimits
{
    public const string Writes = "writes";

    public static IServiceCollection AddWriteRateLimit(this IServiceCollection services, IConfiguration configuration)
    {
        int perMinute = configuration.GetValue("Api:WritesPerMinute", 30);
        services.AddRateLimiter(options =>
        {
            options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            // A separate allowance for each client address.
            options.AddPolicy(Writes, http => RateLimitPartition.GetFixedWindowLimiter(
                http.Connection.RemoteIpAddress?.ToString() ?? "unknown",
                _ => new FixedWindowRateLimiterOptions { PermitLimit = perMinute, Window = TimeSpan.FromMinutes(1) }));
        });
        return services;
    }
}
```

`app.UseRateLimiter()` comes after `UseStatusCodePages()` in the pipeline, so a 429 gets a problem-details body like every other error. The integration test above sets the limit to 5 and checks that the sixth delete is refused while reads carry on.

The API's `Program.cs`, complete:

```csharp
// src/ExpenseTracker.Api/Program.cs
using ExpenseTracker.Api;
using ExpenseTracker.Api.Practice;
using ExpenseTracker.Core;
using ExpenseTracker.Data;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddExpenseTrackerDatabase(builder.Configuration);   // first, so its store wins
builder.Services.AddExpenseTracker(builder.Configuration);
builder.Services.AddProblemDetails();                                  // errors as RFC 9457 problem details
builder.Services.AddExceptionHandler<ExpenseTrackerExceptionHandler>(); // our exceptions -> 400 / 404
builder.Services.AddOpenApi();                                         // describes the API at /openapi/v1.json
builder.Services.AddApiKey(builder.Configuration);                     // writes need X-Api-Key (M30)
builder.Services.AddWriteRateLimit(builder.Configuration);             // at most Api:WritesPerMinute writes per client
builder.Services.AddHealthChecks();                                    // GET /health for load balancers and containers

var app = builder.Build();

app.UseRequestLog();         // our own middleware, first, so it sees every request's final status code
app.UseSecurityHeaders();    // practice 1
app.UseExceptionHandler();   // catches exceptions from everything after it
app.UseStatusCodePages();    // gives bodiless errors (like a 404 for an unknown URL) a problem-details body
app.UseRateLimiter();        // after the status-code pages, so a 429 gets a problem-details body too

if (app.Environment.IsDevelopment())
    app.MapOpenApi();

app.MapExpenseEndpoints();
app.MapHealthChecks("/health");

await app.Services.MigrateExpenseDatabaseAsync();   // create or update the database before any request

app.Run();
```

## Publishing

`dotnet run` builds and runs for development. To ship, you **publish**: compile in Release mode and copy everything the app needs into one folder. There are three common shapes.

### Framework-dependent

The default. The folder holds your code and its packages; the machine it runs on needs the .NET runtime installed.

```text
$ dotnet publish src/ExpenseTracker.Api -c Release -o out/api
  ExpenseTracker.Core -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/bin/Release/net10.0/ExpenseTracker.Core.dll
  ExpenseTracker.Data -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Data/bin/Release/net10.0/ExpenseTracker.Data.dll
  ExpenseTracker.Api -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Api/bin/Release/net10.0/ExpenseTracker.Api.dll
  ExpenseTracker.Api -> /Users/you/code/ExpenseTracker/out/api/
```

Run it with `dotnet out/api/ExpenseTracker.Api.dll`. The folder is 39 MB, mostly SQLite's native library for every operating system, since it could run anywhere. Add `-r osx-arm64` (a **runtime identifier**) and only the Apple Silicon one is kept: 8.3 MB.

### Self-contained

`--self-contained` copies the .NET runtime into the folder too, so the machine needs nothing installed. You choose the platform with `-r`:

```text
$ dotnet publish src/ExpenseTracker.Api -c Release -r osx-arm64 --self-contained -o out/api-osx-arm64
  ExpenseTracker.Api -> /Users/you/code/ExpenseTracker/out/api-osx-arm64/
```

That folder is 121 MB in 351 files, and `ExpenseTracker.Api` in it is a native Apple Silicon program (`./ExpenseTracker.Api` starts it). Bigger, but nothing to install, and each app carries the exact runtime it was tested with. `-r linux-x64`, `win-x64` and others build for other platforms from any machine.

### A container image

A **container image** packages the app with a minimal Linux and the .NET runtime; Docker, Podman or any cloud container service runs it the same way everywhere. The .NET SDK builds images itself, with no `Dockerfile`. The image's name comes from one property in the API's project file:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <!-- Where `dotnet user-secrets` keeps this project's secrets (Development only). -->
    <UserSecretsId>0d869f36-74dc-4efb-a7bb-731351cac24d</UserSecretsId>
    <!-- For `dotnet publish -t:PublishContainer`: the image's name. -->
    <ContainerRepository>expense-tracker-api</ContainerRepository>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Design">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
    <ProjectReference Include="..\ExpenseTracker.Data\ExpenseTracker.Data.csproj" />
  </ItemGroup>

</Project>
```

```text
$ dotnet publish src/ExpenseTracker.Api -c Release -t:PublishContainer
  ExpenseTracker.Core -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Core/bin/Release/net10.0/ExpenseTracker.Core.dll
  ExpenseTracker.Data -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Data/bin/Release/net10.0/ExpenseTracker.Data.dll
  ExpenseTracker.Api -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Api/bin/Release/net10.0/ExpenseTracker.Api.dll
  ExpenseTracker.Api -> /Users/you/code/ExpenseTracker/src/ExpenseTracker.Api/bin/Release/net10.0/publish/
  Building image 'expense-tracker-api' with tags 'latest' on top of base image 'mcr.microsoft.com/dotnet/aspnet:10.0'.
  Pushed image 'expense-tracker-api:latest' to local registry via 'docker'.
```

The image is based on `mcr.microsoft.com/dotnet/aspnet:10.0`, listens on port 8080, and runs as a non-root user named `app`, which is safer: a break-in to the app doesn't get root in the container.

That safety showed up straight away. The first run had no settings beyond the key:

```text
$ docker run -d --name expense-api -p 8081:8080 -e Api__Key="$API_KEY" expense-tracker-api
$ docker logs expense-api
fail: Microsoft.EntityFrameworkCore.Database.Connection[20004]
      An error occurred using the connection to database 'main' on server 'expenses.db'.
Unhandled exception. Microsoft.Data.Sqlite.SqliteException (0x80004005): SQLite Error 14: 'unable to open database file'.
```

The database file `expenses.db` would go in `/app`, which belongs to root, and the `app` user can't write there. The database belongs in a **volume** anyway, so it outlives the container. A named volume mounted on the `app` user's home folder takes that folder's owner, so the app can write to it:

```text
$ export API_KEY=$(openssl rand -hex 32)
$ docker run -d --name expense-api -p 8081:8080 \
  -v expense-data:/home/app \
  -e ConnectionStrings__Expenses="Data Source=/home/app/expenses.db" \
  -e Api__Key="$API_KEY" \
  expense-tracker-api
2501dcb27598
$ curl http://localhost:8081/health
Healthy
$ curl -X POST http://localhost:8081/api/expenses -H "X-Api-Key: $API_KEY" -H "Content-Type: application/json" \
    -d '{"date":"2026-12-20","amount":19.99,"categoryId":4,"description":"Cinema with Sam"}'
{"id":13,"date":"2026-12-20","amount":19.99,"description":"Cinema with Sam","categoryId":4}
$ docker rm -f expense-api
expense-api
$ docker run -d --name expense-api ...   # the same command again
56f3cb16b7e0
$ curl http://localhost:8081/api/expenses/13
{"id":13,"date":"2026-12-20","amount":19.99,"description":"Cinema with Sam","categoryId":4}
$ docker logs expense-api
info: Microsoft.Hosting.Lifetime[14]
      Now listening on: http://0.0.0.0:8080
info: Microsoft.Hosting.Lifetime[0]
      Application started. Press Ctrl+C to shut down.
info: Microsoft.Hosting.Lifetime[0]
      Hosting environment: Production
info: Microsoft.Hosting.Lifetime[0]
      Content root path: /app
info: ExpenseTracker.Api.Requests[1481453885]
      GET /api/expenses/13 -> 200 in 146.2 ms
```

Expense 13 survived the container being removed and replaced, because it lives in the `expense-data` volume. And the production log is short: no SQL, because `appsettings.json` now sets `Microsoft.EntityFrameworkCore` to `Warning`. (Before that line was added, every start logged every migration and every query at Information level.)

## Updating a production database

The API applies migrations when it starts, which is fine for one copy of a small app. With several copies starting at once, or a database a team reviews changes to, you apply migrations as a separate step. M28's `migrations script` gives you SQL. A **migration bundle** is a single program that applies them:

```text
$ ./out/efbundle --connection "Data Source=/srv/expenses/expenses.db"
Unable to create a 'DbContext' of type 'ExpenseTracker.Data.ExpenseDbContext'. The exception 'Unable to resolve service for type 'Microsoft.EntityFrameworkCore.DbContextOptions`1[ExpenseTracker.Data.ExpenseDbContext]' while attempting to activate 'ExpenseTracker.Data.ExpenseDbContext'.' was thrown while attempting to create an instance. For the different patterns supported at design time, see https://go.microsoft.com/fwlink/?linkid=851728
```

The first bundle couldn't even create the context. `dotnet ef` normally builds the context by starting the API and reading its settings, and the bundle, run from a different folder without `appsettings.json`, found `ExpenseTracker:Storage` unset, so the Data project registered nothing. The fix is a **design-time factory**: a class in the Data project that `dotnet ef` and bundles use to create the context directly, with no app and no settings:

```csharp
// src/ExpenseTracker.Data/DesignTimeDbContextFactory.cs
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace ExpenseTracker.Data;

/// <summary>
/// How `dotnet ef` and migration bundles create the context: directly, without starting the app
/// or reading its settings. A bundle's --connection option replaces this connection string.
/// </summary>
public sealed class DesignTimeDbContextFactory : IDesignTimeDbContextFactory<ExpenseDbContext>
{
    public ExpenseDbContext CreateDbContext(string[] args) =>
        new(new DbContextOptionsBuilder<ExpenseDbContext>().UseSqlite("Data Source=expenses.db").Options);
}
```

```text
$ dotnet ef migrations bundle --project src/ExpenseTracker.Data --startup-project src/ExpenseTracker.Api -o out/efbundle
Build started...
Build succeeded.
Building bundle...
Done. Migrations Bundle: /Users/you/code/ExpenseTracker/out/efbundle
Don't forget to copy appsettings.json alongside your bundle if you need it to apply migrations.
$ ./out/efbundle --connection "Data Source=/srv/expenses/expenses.db"
Acquiring an exclusive lock for migration application. See https://aka.ms/efcore-docs-migrations-lock for more information if this takes too long.
Applying migration '20261222035249_Initial'.
Applying migration '20261222035541_CategoryDateIndex'.
Done.
$ ./out/efbundle --connection "Data Source=/srv/expenses/expenses.db"   # again
Acquiring an exclusive lock for migration application. See https://aka.ms/efcore-docs-migrations-lock for more information if this takes too long.
No migrations were applied. The database is already up to date.
Done.
```

Running it twice is safe: it applies only what's missing. A deployment runs the bundle first, then starts the new version of the app.

## A production checklist

Before you call an app ready, go down this list. Each line is something the Expense Tracker does, or a decision to make knowingly:

- [x] **Configuration** in `appsettings.json`, per-environment files, and environment variables; nothing machine-specific in code (M26)
- [x] **Secrets** never in Git: user secrets in development, environment variables or a secret store in production; the app refuses to start without them
- [x] **Validation** of every input at the API, with clear problem details (M25, M27)
- [x] **Errors** never leak stack traces or internal names; every failure is logged with a `traceId` (M27)
- [x] **Logging** at Information for the app, Warning for chatty frameworks, logs to standard output or error (M26)
- [x] **Health** endpoint for whatever runs the app (`/health`)
- [x] **Database** changes as reviewed migrations, applied by a bundle or at start-up; backups of the volume (M28)
- [x] **Tests**: unit tests for the rules, database tests against real SQLite, integration tests through HTTP (43 in all)
- [x] **Security**: authentication on writes, rate limits, non-root container, packages checked with `dotnet package list --vulnerable` (M25)
- [ ] **HTTPS**: the containers speak plain HTTP on 8080. In production, put them behind something that adds HTTPS (a cloud load balancer, or a reverse proxy such as Caddy or nginx), and never send the API key over plain HTTP across a network you don't control
- [ ] **Continuous integration**: run `dotnet test` and `dotnet package list --vulnerable` on every push (GitHub Actions or similar)
- [ ] **Monitoring**: someone is told when `/health` fails or errors pile up

## Practice

**1. Security headers.** Add middleware to the API that sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and a `Content-Security-Policy` of `default-src 'none'; frame-ancestors 'none'` on every response, including errors. Test it with the `ApiFactory`.

:::hint
M27's practice 2 had the same problem: headers must be set before the response starts, so set them in `Response.OnStarting`. To cover error responses too, add the middleware near the front of the pipeline, before the exception handler.
:::

:::solution
```csharp
// src/ExpenseTracker.Api/Practice/SecurityHeaders.cs
namespace ExpenseTracker.Api.Practice;

/// <summary>Practice 1: headers that tell browsers to be careful with what this API sends.</summary>
public static class SecurityHeaders
{
    public static IApplicationBuilder UseSecurityHeaders(this IApplicationBuilder app) =>
        app.Use(async (context, next) =>
        {
            context.Response.OnStarting(() =>
            {
                var headers = context.Response.Headers;
                headers["X-Content-Type-Options"] = "nosniff";                 // JSON is JSON, never guessed to be HTML or script
                headers["X-Frame-Options"] = "DENY";                           // never shown inside another site's frame
                headers["Referrer-Policy"] = "no-referrer";                    // don't leak our URLs to other sites
                headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'";   // an API serves no page content
                return Task.CompletedTask;
            });
            await next(context);
        });
}
```

```csharp
// tests/ExpenseTracker.Tests/Practice/SecurityHeadersTests.cs
using ExpenseTracker.Tests.Api;

namespace ExpenseTracker.Tests.Practice;

public sealed class SecurityHeadersTests : IAsyncDisposable
{
    readonly ApiFactory _api = new();

    public ValueTask DisposeAsync() => _api.DisposeAsync();

    [Theory]
    [InlineData("/api/categories")]    // a normal answer
    [InlineData("/api/expenses/99")]   // an error answer gets them too
    public async Task Every_response_carries_the_headers(string url)
    {
        using var response = await _api.CreateClient().GetAsync(url, TestContext.Current.CancellationToken);

        Assert.Equal("nosniff", Assert.Single(response.Headers.GetValues("X-Content-Type-Options")));
        Assert.Equal("DENY", Assert.Single(response.Headers.GetValues("X-Frame-Options")));
    }
}
```

It's wired in with `app.UseSecurityHeaders();` right after `UseRequestLog()` in the `Program.cs` above.
:::

**2. Both apps with one command.** Build an image for the web app too, and write a `compose.yaml` that runs the API (with its volume) and the web app (on port 8090), giving both the same key from an `API_KEY` variable. Then add an expense through the web app in a browser.

:::hint
`dotnet publish src/ExpenseTracker.Web -c Release -t:PublishContainer -p:ContainerRepository=expense-tracker-web` builds the web image without editing its project file. Inside compose, each service is reachable by its name, so the web app's API address is `http://api:8080/`.
:::

:::solution
```yaml
# compose.yaml: the API and the web app together. Start with `docker compose up -d`.
# API_KEY comes from your shell or from a .env file next to this one (never commit .env).
services:
  api:
    image: expense-tracker-api
    environment:
      ConnectionStrings__Expenses: "Data Source=/home/app/expenses.db"
      Api__Key: ${API_KEY:?Set API_KEY first}
    volumes:
      - expense-data:/home/app
    # No healthcheck here: the .NET runtime images have no curl or wget to run one with.
    # A cloud host or Kubernetes calls GET /health itself.

  web:
    image: expense-tracker-web
    ports:
      - "8090:8080"
    environment:
      ExpenseApi__BaseAddress: "http://api:8080/"   # the service name is its host name inside compose
      ExpenseApi__ApiKey: ${API_KEY:?Set API_KEY first}
    depends_on:
      - api

volumes:
  expense-data:
```

```text
$ docker compose up -d
 Network expensetracker_default Creating
 Volume expensetracker_expense-data Creating
 Volume expensetracker_expense-data Created
 Network expensetracker_default Created
 Container expensetracker-api-1 Creating
 Container expensetracker-api-1 Created
 Container expensetracker-web-1 Creating
 Container expensetracker-web-1 Created
 Container expensetracker-api-1 Starting
 Container expensetracker-api-1 Started
 Container expensetracker-web-1 Starting
 Container expensetracker-web-1 Started
```

```text
$ docker compose ps
SERVICE   IMAGE                 STATUS          PORTS
api       expense-tracker-api   Up 8 seconds    8080/tcp
web       expense-tracker-web   Up 56 seconds   0.0.0.0:8090->8080/tcp
```

Adding "Coffee beans" for $8.50 through `http://localhost:8090` saved it, and the list showed 9 expenses for December, $1,390.34.

The first version had a `healthcheck` that ran `curl -f http://localhost:8080/health` inside the API container, and compose soon reported:

```text
api Up 40 seconds (unhealthy)
web Up 40 seconds
```

The .NET runtime images are kept small, and curl isn't in them, so the check itself failed, not the API. Leave container health checks to the platform's HTTP probes, which call `/health` from outside.
:::

**3. Which risk?** Name the OWASP API risk each change protects against: (a) rate-limiting writes; (b) answering a bad JSON body without the parser's message outside Development; (c) taking `ExpenseInput` instead of `Expense` in POST and PUT; (d) requiring the API key on DELETE.

:::answer
(a) API4 Unrestricted resource consumption. (b) API8 Security misconfiguration: internal details help attackers. (c) API3 Broken object property level authorization: a client can't set `Id` or other fields it shouldn't. (d) API2 Broken authentication and API5 Broken function level authorization: only a caller who proved who it is may use the functions that change data.
:::

## Project: Expense Tracker, final

> [!PROJECT]
> Finish the Expense Tracker:
> 1. Protect every write with an API key from configuration (at least 32 characters, checked on start, compared in fixed time), and limit writes per client; send the key from the web app's typed client.
> 2. Keep both apps' keys in user secrets for development, and in environment variables in production.
> 3. Wrap the web app's pages in an error boundary that explains an unreachable API, with "Try again".
> 4. Add `/health`, quiet EF Core's logs in production, and a design-time factory so migration bundles work.
> 5. Write integration tests with `WebApplicationFactory`: the seeded summary, a 201 with a working `Location`, 401 without the key, the validation problem, unreadable JSON, the rate limit and health.
> 6. Publish the API as a framework-dependent folder, a self-contained build for your own machine, and a container image, and run the image with a volume so data survives a new container.

:::hint
Do the integration tests first, before the security work: then each new rule (the key, the limit) arrives with a test that proves it, and the earlier tests show you didn't break the happy path.
:::

:::hint
If the container exits straight away with "unable to open database file", the app can't write where the connection string points. Use a volume, and a path the `app` user owns.
:::

:::solution Project solution
The files new or changed in this module are all shown above: `ApiKey.cs`, `RateLimits.cs`, the API's `Program.cs` and project file, `MainLayout.razor`, `DesignTimeDbContextFactory.cs`, `ApiFactory.cs`, `ApiTests.cs` and `compose.yaml`. The other changes are small:

- `ExpenseEndpoints.cs`: `.RequireApiKey()` after each of `MapPost`, `MapPut` and `MapDelete`.
- The web app's `Program.cs`: reads `ExpenseApi:ApiKey` (and stops with a clear message if it's missing) and adds the header, as in the excerpt above.
- The API's `appsettings.json`: `"Microsoft.EntityFrameworkCore": "Warning"` under `Logging:LogLevel`.
- The test project: the `Microsoft.AspNetCore.Mvc.Testing` package, a reference to the API, and `Aliases="web"` on the web app's reference.
- `app.css`: a `.problem` style for the error boundary's message.

All of M24 to M30's code is the same solution, grown step by step, and `dotnet test` at its root runs all 43 tests.
:::

> [!CHALLENGE]
> Make the Expense Tracker multi-user: each person signs in (ASP.NET Core Identity in the web app, or an external identity provider), every expense and category gets an `OwnerId`, and every query filters by the signed-in user. That last part is API1, the top risk on the list: write an integration test where user A asks for user B's expense by id and gets a 404, *before* you write the filter.

## Quick reference

| Need | Use |
|---|---|
| Catch UI errors | `<ErrorBoundary @ref="_errors"><ChildContent>...</ChildContent><ErrorContent Context="ex">...</ErrorContent></ErrorBoundary>`, `_errors.Recover()` |
| Integration tests | `WebApplicationFactory<Program>`; override `ConfigureWebHost` with `UseEnvironment`, `UseSetting`; `CreateClient()` |
| Check every write | an `IEndpointFilter`, `.AddEndpointFilter<T>()` on endpoints or a group |
| Compare secrets | `CryptographicOperations.FixedTimeEquals(a, b)` |
| Random key | `openssl rand -hex 32` |
| Rate limit | `AddRateLimiter(o => o.AddPolicy(...))`, `app.UseRateLimiter()`, `.RequireRateLimiting("name")` |
| Health | `AddHealthChecks()`, `app.MapHealthChecks("/health")` |
| Publish | `dotnet publish -c Release -o out/app`; `-r osx-arm64` for one platform; `--self-contained` to include .NET |
| Container image | `dotnet publish -c Release -t:PublishContainer`; `<ContainerRepository>` for the name |
| Run it | `docker run -d -p 8081:8080 -v data:/home/app -e Key__Name=value image` |
| Migrations in production | `IDesignTimeDbContextFactory<T>`; `dotnet ef migrations bundle -o out/efbundle`; `./efbundle --connection "..."` |
| Many containers | `compose.yaml` with `services`, `environment`, `volumes`; `docker compose up -d` |

## Self-check

**Q1.** What can an integration test with `WebApplicationFactory` catch that the unit tests can't?

:::answer
Mistakes between the pieces: a missing registration, the wrong middleware order, an endpoint without the API key filter, JSON names that don't match, a migration that doesn't apply, an exception that isn't turned into the right status code. It sends real HTTP requests through the whole app, with a real database.
:::

**Q2.** Why does the API key filter use `CryptographicOperations.FixedTimeEquals` instead of `==`?

:::answer
`==` on strings stops at the first different character, so a key that's right for its first 10 characters takes slightly longer to reject than one that's wrong from the start. With enough requests, an attacker can measure that and find the key one character at a time. `FixedTimeEquals` always takes the same time.
:::

**Q3.** When would you publish self-contained rather than framework-dependent?

:::answer
When you can't (or don't want to) install the .NET runtime where the app runs, or want each app to carry the exact runtime it was tested with. The cost is size: 121 MB instead of 8 MB here, and you must publish separately for each platform. Containers usually use framework-dependent builds, because the base image already has the runtime.
:::

**Q4.** The container exits at once with "SQLite Error 14: unable to open database file". What's wrong, and what's the fix?

:::answer
The app runs as the non-root `app` user and the connection string points at `/app`, which belongs to root, so it can't create the file. Put the database on a volume at a path the `app` user owns (here, a named volume on `/home/app` and `ConnectionStrings__Expenses="Data Source=/home/app/expenses.db"`). The volume also keeps the data when the container is replaced.
:::

**Q5.** Why does the API refuse to start when `Api:Key` is missing or short, instead of starting without protection?

:::answer
An app that quietly starts unprotected looks fine until someone deletes your data. Validating the setting on start (`ValidateOnStart`) turns a forgotten secret into an immediate, clear error at deployment time, which is the cheapest moment to find it.
:::
