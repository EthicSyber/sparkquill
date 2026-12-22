---
title: "A19: Testing web apps"
group: "Part 5: Production"
summary: Unit tests for services, integration tests with WebApplicationFactory, test databases, and testing auth.
decks: [web-dev]
---
## What you'll learn

- What to unit test, and what to test through HTTP
- Unit tests for a service, with a real in-memory database and a fake clock
- `WebApplicationFactory<Program>`: the whole app in memory
- Giving tests their own environment, settings, database and clock
- Testing authenticated endpoints: with real tokens, and with a test login
- Testing that forged tokens are refused, and that errors are ProblemDetails
- Reading what failing tests tell you, and fixing the app

Every module since A12 has had tests. This one is about writing them on purpose, for an app that was written without any: the **Books API from A11**, with registration, login, JSON Web Tokens with refresh tokens, and book endpoints. The tests found two bugs and one surprise in it, and this module shows each one.

## What to test where

| | Unit tests | Integration tests |
|---|---|---|
| Test | one class, called directly | the app, through HTTP |
| Example here | `TokenService`: issuing and redeeming tokens | `POST /auth/login`, `DELETE /books/5` |
| Catches | logic mistakes in that class | wiring: routes, binding, validation, auth, middleware, the database, status codes |
| Speed | microseconds to milliseconds | milliseconds (the app starts once per test class) |
| When it fails | points at the class | points at a behaviour; the cause may be anywhere |

Unit-test classes with real logic in them (rules, calculations, state machines like refresh-token rotation). Integration-test every endpoint's promises, because most web app bugs live in the wiring: a missing `RequireAuthorization`, a validation step never registered, a 404 that should be a 403. Both kinds were needed here; all three problems below were found by integration tests.

## The app under test

The A11 Books API, after the fixes this module makes (marked with comments). `BooksApi/Program.cs`:

```csharp
// Program.cs
using System.ComponentModel.DataAnnotations;
using System.Security.Claims;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;

var builder = WebApplication.CreateBuilder(args);

var jwt = builder.Configuration.GetSection("Jwt").Get<JwtOptions>() ?? new JwtOptions();
if (jwt.Key.Length < 32)
    throw new InvalidOperationException("Jwt:Key must be at least 32 characters. Set it with dotnet user-secrets.");

builder.Services.AddProblemDetails();
builder.Services.AddValidation();   // found by A19's tests: books were saved without checking them
builder.Services.AddSingleton(jwt);
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddScoped<TokenService>();
builder.Services.AddDbContext<AppDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Books")));

// Identity: users, password hashing and lockout, stored with EF Core. No cookies or UI.
builder.Services.AddIdentityCore<IdentityUser>(o =>
    {
        o.User.RequireUniqueEmail = true;
        o.Password.RequiredLength = 12;                      // length beats composition rules (NIST 800-63B)
        o.Password.RequireDigit = false;
        o.Password.RequireUppercase = false;
        o.Password.RequireLowercase = false;
        o.Password.RequireNonAlphanumeric = false;
        o.Lockout.MaxFailedAccessAttempts = 5;
        o.Lockout.DefaultLockoutTimeSpan = TimeSpan.FromMinutes(15);
    })
    .AddEntityFrameworkStores<AppDb>();

// Authentication: "who are you?", from a JWT in the Authorization header.
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.MapInboundClaims = false;                          // keep "sub" as "sub"
        o.TokenValidationParameters = new TokenValidationParameters
        {
            ValidIssuer = jwt.Issuer,
            ValidAudience = jwt.Audience,
            IssuerSigningKey = jwt.SigningKey(),
            ValidAlgorithms = [SecurityAlgorithms.HmacSha256],
            ClockSkew = TimeSpan.FromSeconds(30),            // the default is 5 minutes
        };
    });
// Check token lifetimes on the app's TimeProvider. Without this, JwtBearer uses the
// system clock, and a test that moves a fake clock can't expire a token.
builder.Services.AddOptions<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme)
    .Configure<TimeProvider>((o, time) => o.TokenValidationParameters.LifetimeValidator =
        (notBefore, expires, _, p) =>
        {
            DateTime now = time.GetUtcNow().UtcDateTime;
            return expires is not null                                   // a token must expire
                && expires.Value > now - p.ClockSkew
                && (notBefore is null || notBefore.Value <= now + p.ClockSkew);
        });
builder.Services.AddAuthorization();

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseAuthentication();
app.UseAuthorization();

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<AppDb>().Database.MigrateAsync();
}

var auth = app.MapGroup("/auth");

auth.MapPost("/register", async (Credentials input, UserManager<IdentityUser> users) =>
{
    var user = new IdentityUser { UserName = input.Email, Email = input.Email };
    var result = await users.CreateAsync(user, input.Password);   // hashes the password
    if (!result.Succeeded)
        return Results.ValidationProblem(result.Errors.GroupBy(e => e.Code)
            .ToDictionary(g => g.Key, g => g.Select(e => e.Description).ToArray()));
    return Results.Created($"/users/{user.Id}", new { user.Id, user.Email });
});

auth.MapPost("/login", async (Credentials input, UserManager<IdentityUser> users, TokenService tokens,
                              ILogger<Program> log) =>
{
    var user = await users.FindByEmailAsync(input.Email);
    if (user is null)
    {
        log.LogInformation("Login failed: unknown email");
        return BadLogin();
    }
    if (await users.IsLockedOutAsync(user))
    {
        log.LogWarning("Login refused: {UserId} is locked out", user.Id);
        return BadLogin();
    }
    if (!await users.CheckPasswordAsync(user, input.Password))
    {
        await users.AccessFailedAsync(user);                  // counts towards lockout
        log.LogInformation("Login failed: wrong password for {UserId}", user.Id);
        return BadLogin();
    }
    await users.ResetAccessFailedCountAsync(user);
    return Results.Ok(await tokens.IssueAsync(user));
});

auth.MapPost("/refresh", async (RefreshRequest input, TokenService tokens, UserManager<IdentityUser> users,
                                ILogger<Program> log) =>
{
    var (userId, reused) = await tokens.RedeemAsync(input.RefreshToken);
    if (reused) log.LogWarning("Refresh token reused: all sessions revoked");
    if (userId is null || await users.FindByIdAsync(userId) is not { } user || await users.IsLockedOutAsync(user))
        return Results.Problem(statusCode: 401, title: "Invalid refresh token");
    return Results.Ok(await tokens.IssueAsync(user));
});

app.MapGet("/me", (ClaimsPrincipal user) => new
{
    Id = user.FindFirstValue("sub"),
    Email = user.FindFirstValue("email"),
    Expires = DateTimeOffset.FromUnixTimeSeconds(long.Parse(user.FindFirstValue("exp")!)),
}).RequireAuthorization();

var books = app.MapGroup("/books");
books.MapGet("/", async (AppDb db) =>
    await db.Books.AsNoTracking().OrderBy(b => b.Id).Select(b => new { b.Id, b.Title, b.Author, b.Year }).ToListAsync());

// Writing needs a logged-in user: one call protects the whole group.
var write = books.MapGroup("").RequireAuthorization();
write.MapPost("/", async (BookInput input, AppDb db, ClaimsPrincipal user) =>
{
    var book = new Book { Title = input.Title, Author = input.Author, Year = input.Year, AddedBy = user.FindFirstValue("sub") };
    db.Books.Add(book);
    await db.SaveChangesAsync();
    return Results.Created($"/books/{book.Id}", new { book.Id, book.Title, book.AddedBy });
});
// Found by A19's tests: any signed-in user could delete anyone's book. Now only whoever
// added it can; anyone else gets the same 404 as for a book that doesn't exist (A12).
write.MapDelete("/{id:int}", async (int id, AppDb db, ClaimsPrincipal user) =>
    await db.Books.Where(b => b.Id == id && b.AddedBy == user.FindFirstValue("sub")).ExecuteDeleteAsync() == 1
        ? Results.NoContent()
        : Results.NotFound());

app.Run();

static IResult BadLogin() =>
    Results.Problem(statusCode: 401, title: "Invalid email or password");   // same answer for every failure

public sealed record Credentials(string Email, string Password);
public sealed record RefreshRequest(string RefreshToken);
public sealed record BookInput(
    [property: Required, StringLength(200)] string Title,
    [property: Required, StringLength(120)] string Author,
    int Year) : IValidatableObject
{
    public IEnumerable<ValidationResult> Validate(ValidationContext context)
    {
        int thisYear = (context.GetService(typeof(TimeProvider)) as TimeProvider ?? TimeProvider.System).GetUtcNow().Year;
        if (Year < 1450 || Year > thisYear)
            yield return new ValidationResult($"Year must be between 1450 and {thisYear}.", [nameof(Year)]);
    }
}
```

`Data.cs` and `Tokens.cs` are unchanged from A11.

## The test project

`BooksApi.Tests/BooksApi.Tests.csproj`, next to the API with the same `global.json` as before:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <OutputType>Exe</OutputType>
  </PropertyGroup>

  <ItemGroup>
    <Using Include="Xunit" />
    <PackageReference Include="xunit.v3.mtp-v2" Version="4.0.4" />
    <PackageReference Include="Microsoft.AspNetCore.Mvc.Testing" Version="10.0.16" />
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="10.11.1" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\BooksApi\BooksApi.csproj" />
  </ItemGroup>

</Project>
```

The API's `Program.cs` has no `public partial class Program;` line, and `WebApplicationFactory<Program>` still compiles: since .NET 10, a source generator makes the top-level `Program` class public for tests. (Older apps needed the line, which is why earlier modules have it; it does no harm.)

## Unit tests: `TokenService`

`TokenService` needs an `AppDb`, options and a clock. Real SQLite, kept in memory for as long as the test's connection is open, is faster to set up than a fake and behaves like the real thing. `FakeTimeProvider` makes 14 days pass in no time.

```csharp
// BooksApi.Tests/TokenServiceTests.cs (generated)
using Microsoft.AspNetCore.Identity;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Time.Testing;
using Microsoft.IdentityModel.JsonWebTokens;

namespace BooksApi.Tests;

// Unit tests: TokenService on its own, with a real (in-memory) database and a fake clock.
// No web server, no HTTP: fast, and a failure points straight at the class.
public sealed class TokenServiceTests : IDisposable
{
    readonly SqliteConnection _connection = new("Data Source=:memory:");
    readonly AppDb _db;
    readonly FakeTimeProvider _time = new(new DateTimeOffset(2026, 12, 22, 9, 0, 0, TimeSpan.Zero));
    readonly TokenService _tokens;
    readonly IdentityUser _ana = new() { Id = "user-ana", UserName = "ana@example.com", Email = "ana@example.com" };

    public TokenServiceTests()
    {
        _connection.Open();   // ":memory:" lives as long as this connection
        _db = new AppDb(new DbContextOptionsBuilder<AppDb>().UseSqlite(_connection).Options);
        _db.Database.EnsureCreated();
        _tokens = new TokenService(new JwtOptions { Key = new string('k', 32) }, _db, _time);
    }

    [Fact]
    public async Task An_access_token_names_the_user_and_lasts_15_minutes()
    {
        TokenPair pair = await _tokens.IssueAsync(_ana);

        var jwt = new JsonWebToken(pair.AccessToken);
        Assert.Equal("user-ana", jwt.Subject);
        Assert.Equal("ana@example.com", jwt.GetClaim("email").Value);
        Assert.Equal(_time.GetUtcNow().UtcDateTime.AddMinutes(15), jwt.ValidTo);
        Assert.Equal(900, pair.ExpiresIn);
    }

    [Fact]
    public async Task Only_a_hash_of_the_refresh_token_is_stored()
    {
        TokenPair pair = await _tokens.IssueAsync(_ana);

        RefreshToken stored = await _db.RefreshTokens.SingleAsync(TestContext.Current.CancellationToken);
        Assert.NotEqual(pair.RefreshToken, stored.TokenHash);
        Assert.Equal(64, stored.TokenHash.Length);   // SHA-256 in hex
        Assert.Equal(44, pair.RefreshToken.Length);  // 32 random bytes in Base64
    }

    [Fact]
    public async Task A_refresh_token_works_once()
    {
        TokenPair pair = await _tokens.IssueAsync(_ana);

        Assert.Equal(("user-ana", false), await _tokens.RedeemAsync(pair.RefreshToken));
        Assert.Equal((null, true), await _tokens.RedeemAsync(pair.RefreshToken));
    }

    [Fact]
    public async Task Reusing_a_refresh_token_revokes_every_session_of_that_user()
    {
        TokenPair laptop = await _tokens.IssueAsync(_ana);
        TokenPair phone = await _tokens.IssueAsync(_ana);
        await _tokens.RedeemAsync(laptop.RefreshToken);

        await _tokens.RedeemAsync(laptop.RefreshToken);   // replayed: stolen?

        Assert.Equal((null, true), await _tokens.RedeemAsync(phone.RefreshToken));
    }

    [Fact]
    public async Task A_refresh_token_expires_after_14_days()
    {
        TokenPair pair = await _tokens.IssueAsync(_ana);

        _time.Advance(TimeSpan.FromDays(14));

        Assert.Equal((null, false), await _tokens.RedeemAsync(pair.RefreshToken));
    }

    [Fact]
    public async Task An_unknown_refresh_token_is_refused()
    {
        Assert.Equal((null, false), await _tokens.RedeemAsync("not-a-token"));
    }

    public void Dispose()
    {
        _db.Dispose();
        _connection.Dispose();
    }
}
```

Each test class instance gets its own connection, so each test has its own empty database.

## The app in memory: `WebApplicationFactory`

`WebApplicationFactory<Program>` starts the real app (its `Program.cs`, its services, its middleware) on an in-memory server, and `CreateClient()` returns an `HttpClient` that talks to it without a network. Overriding `ConfigureWebHost` changes what the app sees before it starts. `BooksApi.Tests/BooksApp.cs`:

```csharp
// BooksApi.Tests/BooksApp.cs (generated)
using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Time.Testing;

namespace BooksApi.Tests;

// The whole API in memory, with its own database, key and clock.
public sealed class BooksApp : WebApplicationFactory<Program>
{
    // A named in-memory database lives as long as one connection to it is open.
    readonly string _connectionString = $"Data Source=books-{Guid.NewGuid():N};Mode=Memory;Cache=Shared";
    readonly SqliteConnection _keepAlive;

    public FakeTimeProvider Time { get; } = new(DateTimeOffset.UtcNow);

    public BooksApp()
    {
        _keepAlive = new SqliteConnection(_connectionString);
        _keepAlive.Open();
    }

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");   // not Development: no user secrets from this machine
        builder.UseSetting("ConnectionStrings:Books", _connectionString);
        builder.UseSetting("Jwt:Key", "test-key-test-key-test-key-test-key!");   // 36 characters, used only here
        builder.ConfigureTestServices(services => services.AddSingleton<TimeProvider>(Time));
    }

    // The app only migrates in Development, so the tests do it once the host exists.
    protected override IHost CreateHost(IHostBuilder builder)
    {
        IHost host = base.CreateHost(builder);
        using IServiceScope scope = host.Services.CreateScope();
        scope.ServiceProvider.GetRequiredService<AppDb>().Database.Migrate();
        return host;
    }

    public async Task<HttpClient> SignedInAsync(string email, string password = "correct horse battery")
    {
        HttpClient client = CreateClient();
        CancellationToken ct = TestContext.Current.CancellationToken;
        (await client.PostAsJsonAsync("/auth/register", new { email, password }, ct)).EnsureSuccessStatusCode();
        var login = await client.PostAsJsonAsync("/auth/login", new { email, password }, ct);
        login.EnsureSuccessStatusCode();
        var tokens = (await login.Content.ReadFromJsonAsync<TokenPair>(ct))!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", tokens.AccessToken);
        return client;
    }

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        await _keepAlive.DisposeAsync();
    }
}
```

What each part is for:

- **`UseEnvironment("Testing")`.** The factory's default environment is Development. Development loads **user secrets** (A4) from the machine running the tests, so a test could pass on your laptop because of a secret that CI doesn't have, or worse, use your real keys. A separate environment loads only what the tests give it.
- **`UseSetting`.** Settings the tests choose, applied early enough that `Program.cs` sees them when it reads `Jwt:Key` before `Build()`. The key is a test-only value, so it can be in the code.
- **Its own database.** Left alone, the app would use `books.db` in the project folder: the same file you use when running the app by hand, shared by every test. A **named in-memory SQLite database** (`Mode=Memory;Cache=Shared`) lives as long as at least one connection to it is open, which is why the factory keeps one open. Every factory gets a new name, so test classes never see each other's data.
- **Migrations.** The app only migrates in Development, so the factory migrates once the host exists, in `CreateHost`. That also tests the real migrations, not just the model.
- **`ConfigureTestServices`.** Runs after the app's own registrations, so it replaces them: here the clock.

## Time

The first version of the expiry test advanced the fake clock 16 minutes and expected `401` from `/me`. It got `200`. `TokenService` issues tokens on the app's `TimeProvider`, but **JwtBearer checks expiry on the system clock**, which hadn't moved. `TokenValidationParameters` has a `TimeProvider` property, but it isn't public in Microsoft.IdentityModel 8.19.2 (the version JwtBearer 10.0.16 uses). The fix is a lifetime check that uses the app's clock:

```csharp
// excerpt: BooksApi/Program.cs
// Check token lifetimes on the app's TimeProvider. Without this, JwtBearer uses the
// system clock, and a test that moves a fake clock can't expire a token.
builder.Services.AddOptions<JwtBearerOptions>(JwtBearerDefaults.AuthenticationScheme)
    .Configure<TimeProvider>((o, time) => o.TokenValidationParameters.LifetimeValidator =
        (notBefore, expires, _, p) =>
        {
            DateTime now = time.GetUtcNow().UtcDateTime;
            return expires is not null                                   // a token must expire
                && expires.Value > now - p.ClockSkew
                && (notBefore is null || notBefore.Value <= now + p.ClockSkew);
        });
builder.Services.AddAuthorization();
```

A custom check replaces the built-in one entirely, so it must do everything the built-in one did: refuse tokens without an expiry, and allow the clock skew both ways. The forged-token tests below include a token with no `exp`, to prove it does.

The lockout test hit the same wall from the other side: **ASP.NET Core Identity reads the system clock** for lockouts, and has no `TimeProvider` to replace. A fake clock can't end a lockout, so that test checks the end time Identity stored instead. When a library won't take your clock, test what it recorded.

## Testing authentication

`BooksApi.Tests/AuthTests.cs`:

```csharp
// BooksApi.Tests/AuthTests.cs (generated)
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

namespace BooksApi.Tests;

public sealed class AuthTests : IAsyncDisposable
{
    readonly BooksApp _app = new();
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    [Fact]
    public async Task A_short_password_is_refused_with_the_reason()
    {
        var client = _app.CreateClient();

        var response = await client.PostAsJsonAsync("/auth/register", new { email = "ana@example.com", password = "short" }, Ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await response.Content.ReadFromJsonAsync<ValidationProblemDetails>(Ct);
        Assert.Equal(["Passwords must be at least 12 characters."], problem!.Errors["PasswordTooShort"]);
    }

    [Fact]
    public async Task An_email_can_only_register_once()
    {
        var client = _app.CreateClient();
        await client.PostAsJsonAsync("/auth/register", new { email = "ana@example.com", password = "correct horse battery" }, Ct);

        var again = await client.PostAsJsonAsync("/auth/register", new { email = "ANA@example.com", password = "another long password" }, Ct);

        Assert.Equal(HttpStatusCode.BadRequest, again.StatusCode);
        Assert.Contains("DuplicateEmail", (await again.Content.ReadFromJsonAsync<ValidationProblemDetails>(Ct))!.Errors.Keys);
    }

    [Fact]
    public async Task A_wrong_password_and_an_unknown_email_get_the_same_answer()
    {
        await _app.SignedInAsync("ana@example.com");
        var client = _app.CreateClient();

        var wrongPassword = await client.PostAsJsonAsync("/auth/login", new { email = "ana@example.com", password = "not her password" }, Ct);
        var unknownEmail = await client.PostAsJsonAsync("/auth/login", new { email = "nobody@example.com", password = "not her password" }, Ct);

        Assert.Equal(HttpStatusCode.Unauthorized, wrongPassword.StatusCode);
        Assert.Equal(HttpStatusCode.Unauthorized, unknownEmail.StatusCode);
        Assert.Equal("application/problem+json", wrongPassword.Content.Headers.ContentType!.MediaType);
        var a = await wrongPassword.Content.ReadFromJsonAsync<ProblemDetails>(Ct);
        var b = await unknownEmail.Content.ReadFromJsonAsync<ProblemDetails>(Ct);
        Assert.Equal("Invalid email or password", a!.Title);
        Assert.Equal(a.Title, b!.Title);
    }

    [Fact]
    public async Task Five_wrong_passwords_lock_the_account_for_15_minutes()
    {
        await _app.SignedInAsync("ana@example.com");
        var client = _app.CreateClient();
        for (int i = 0; i < 5; i++)
            await client.PostAsJsonAsync("/auth/login", new { email = "ana@example.com", password = "guess number " + i }, Ct);

        var right = new { email = "ana@example.com", password = "correct horse battery" };
        Assert.Equal(HttpStatusCode.Unauthorized, (await client.PostAsJsonAsync("/auth/login", right, Ct)).StatusCode);

        // Identity reads the system clock, not TimeProvider, so a fake clock can't end the lockout.
        // Check the end time it stored instead.
        using IServiceScope scope = _app.Services.CreateScope();
        var users = scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
        DateTimeOffset? end = await users.GetLockoutEndDateAsync((await users.FindByEmailAsync("ana@example.com"))!);
        Assert.InRange(end!.Value - DateTimeOffset.UtcNow, TimeSpan.FromMinutes(14), TimeSpan.FromMinutes(15));
    }

    [Fact]
    public async Task Me_needs_a_token()
    {
        var anonymous = _app.CreateClient();
        var refused = await anonymous.GetAsync("/me", Ct);
        Assert.Equal(HttpStatusCode.Unauthorized, refused.StatusCode);
        Assert.Equal("Bearer", refused.Headers.WwwAuthenticate.Single().Scheme);

        var ana = await _app.SignedInAsync("ana@example.com");
        var me = await ana.GetFromJsonAsync<Dictionary<string, object>>("/me", Ct);
        Assert.Equal("ana@example.com", me!["email"].ToString());
    }

    [Fact]
    public async Task An_access_token_stops_working_after_15_minutes()
    {
        var ana = await _app.SignedInAsync("ana@example.com");

        _app.Time.Advance(TimeSpan.FromMinutes(15));   // expired, but within the 30-second skew
        Assert.Equal(HttpStatusCode.OK, (await ana.GetAsync("/me", Ct)).StatusCode);

        _app.Time.Advance(TimeSpan.FromSeconds(31));
        Assert.Equal(HttpStatusCode.Unauthorized, (await ana.GetAsync("/me", Ct)).StatusCode);
    }

    [Fact]
    public async Task A_refresh_gives_a_new_pair_and_a_replay_ends_every_session()
    {
        var client = _app.CreateClient();
        var login = new { email = "ana@example.com", password = "correct horse battery" };
        await client.PostAsJsonAsync("/auth/register", login, Ct);
        TokenPair first = (await (await client.PostAsJsonAsync("/auth/login", login, Ct)).Content.ReadFromJsonAsync<TokenPair>(Ct))!;

        var refreshed = await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = first.RefreshToken }, Ct);
        TokenPair second = (await refreshed.Content.ReadFromJsonAsync<TokenPair>(Ct))!;
        Assert.NotEqual(first.RefreshToken, second.RefreshToken);

        var replay = await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = first.RefreshToken }, Ct);
        Assert.Equal(HttpStatusCode.Unauthorized, replay.StatusCode);
        var afterReplay = await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = second.RefreshToken }, Ct);
        Assert.Equal(HttpStatusCode.Unauthorized, afterReplay.StatusCode);
    }

    // Tokens an attacker might try. Each must be refused.
    public static TheoryData<string> ForgedTokens()
    {
        DateTime now = DateTime.UtcNow;
        var claims = new ClaimsIdentity([new Claim("sub", "user-x"), new Claim("email", "x@example.com")]);
        string Sign(string key, bool expires = true) => new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Issuer = "books-api", Audience = "books-api", Subject = claims,
            NotBefore = now, Expires = expires ? now.AddMinutes(5) : null,
            SigningCredentials = new SigningCredentials(new SymmetricSecurityKey(Encoding.UTF8.GetBytes(key)), SecurityAlgorithms.HmacSha256),
        });
        string right = "test-key-test-key-test-key-test-key!";
        string unsigned = Base64UrlEncoder.Encode("""{"alg":"none","typ":"JWT"}""") + "." +
                          Base64UrlEncoder.Encode($$"""{"sub":"user-x","iss":"books-api","aud":"books-api","exp":{{new DateTimeOffset(now.AddMinutes(5)).ToUnixTimeSeconds()}}}""") + ".";
        var handler = new JsonWebTokenHandler { SetDefaultTimesOnTokenCreation = false };
        string neverExpires = handler.CreateToken(new SecurityTokenDescriptor
        {
            Issuer = "books-api", Audience = "books-api", Subject = claims,
            SigningCredentials = new SigningCredentials(new SymmetricSecurityKey(Encoding.UTF8.GetBytes(right)), SecurityAlgorithms.HmacSha256),
        });
        return new TheoryData<string>
        {
            Sign("another-key-another-key-another-key!"),   // signed with a key we don't use
            unsigned,                                        // "alg": "none"
            neverExpires,                                    // no "exp" at all
            Sign(right)[..^4] + "AAAA",                      // signature changed
        };
    }

    [Theory]
    [MemberData(nameof(ForgedTokens))]
    public async Task Forged_tokens_are_refused(string token)
    {
        var client = _app.CreateClient();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        Assert.Equal(HttpStatusCode.Unauthorized, (await client.GetAsync("/me", Ct)).StatusCode);
    }

    [Fact]
    public async Task A_token_made_with_the_right_key_is_accepted()   // so the forged-token tests prove something
    {
        DateTime now = _app.Time.GetUtcNow().UtcDateTime;
        string token = new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Issuer = "books-api", Audience = "books-api",
            Subject = new ClaimsIdentity([new Claim("sub", "user-x"), new Claim("email", "x@example.com")]),
            NotBefore = now, Expires = now.AddMinutes(5),
            SigningCredentials = new SigningCredentials(
                new SymmetricSecurityKey(Encoding.UTF8.GetBytes("test-key-test-key-test-key-test-key!")), SecurityAlgorithms.HmacSha256),
        });
        var client = _app.CreateClient();
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);

        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/me", Ct)).StatusCode);
    }

    public ValueTask DisposeAsync() => _app.DisposeAsync();
}
```

- **Real logins.** `SignedInAsync` registers and logs in through the API and puts the token on the client, so these tests cover the whole path a real client takes.
- **ProblemDetails.** The tests read error bodies as `ProblemDetails` and `ValidationProblemDetails` (from `Microsoft.AspNetCore.Mvc`), and check `Content-Type: application/problem+json`, because clients rely on that format.
- **Forged tokens.** A `[Theory]` sends tokens an attacker might try: signed with another key, `"alg": "none"`, no expiry, a changed signature. All must get `401`. A test that only ever sees `401` proves nothing if *every* token gets `401`, so one more test signs a token correctly and expects `200`.

## Testing as a signed-in user, quickly

Logging in for every test of the book endpoints works, but it ties those tests to registration, passwords and tokens: a change to login rules would break tests about books. A **test authentication handler** signs in whoever a header names. `BooksApi.Tests/FakeUserTests.cs`:

```csharp
// BooksApi.Tests/FakeUserTests.cs (generated)
using System.Net;
using System.Net.Http.Json;
using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace BooksApi.Tests;

// Signs in whoever the X-Test-User header names. For tests only: it skips
// passwords and tokens entirely, so the tests about books don't depend on them.
public sealed class TestAuthHandler(IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
    : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
{
    public const string SchemeName = "Test";

    protected override Task<AuthenticateResult> HandleAuthenticateAsync()
    {
        if (!Request.Headers.TryGetValue("X-Test-User", out var id))
            return Task.FromResult(AuthenticateResult.NoResult());
        var identity = new ClaimsIdentity([new Claim("sub", id.ToString()), new Claim("email", $"{id}@example.com")], SchemeName);
        return Task.FromResult(AuthenticateResult.Success(new AuthenticationTicket(new ClaimsPrincipal(identity), SchemeName)));
    }
}

public sealed class FakeUserTests : IAsyncDisposable
{
    readonly BooksApp _app = new();
    readonly WebApplicationFactory<Program> _withFakeUsers;
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    public FakeUserTests() =>
        _withFakeUsers = _app.WithWebHostBuilder(b => b.ConfigureTestServices(services =>
            services.AddAuthentication(TestAuthHandler.SchemeName)   // becomes the default scheme
                    .AddScheme<AuthenticationSchemeOptions, TestAuthHandler>(TestAuthHandler.SchemeName, _ => { })));

    HttpClient As(string userId)
    {
        HttpClient client = _withFakeUsers.CreateClient();
        client.DefaultRequestHeaders.Add("X-Test-User", userId);
        return client;
    }

    [Fact]
    public async Task Only_the_user_who_added_a_book_can_delete_it()
    {
        var response = await As("user-1").PostAsJsonAsync("/books", new { title = "Dune", author = "Frank Herbert", year = 1965 }, Ct);
        string location = response.Headers.Location!.ToString();

        Assert.Equal(HttpStatusCode.NotFound, (await As("user-2").DeleteAsync(location, Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NoContent, (await As("user-1").DeleteAsync(location, Ct)).StatusCode);
    }

    [Fact]
    public async Task Without_the_header_nobody_is_signed_in()
    {
        var anonymous = _withFakeUsers.CreateClient();

        var response = await anonymous.PostAsJsonAsync("/books", new { title = "Dune", author = "Frank Herbert", year = 1965 }, Ct);

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    public async ValueTask DisposeAsync()
    {
        await _withFakeUsers.DisposeAsync();
        await _app.DisposeAsync();
    }
}
```

`AddAuthentication("Test")` in `ConfigureTestServices` makes the test scheme the default, so `RequireAuthorization()` authenticates with it. Use both kinds: real tokens for the tests about authentication, a test login for everything else.

## Testing the books

`BooksApi.Tests/BooksTests.cs`:

```csharp
// BooksApi.Tests/BooksTests.cs (generated)
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc;

namespace BooksApi.Tests;

public sealed class BooksTests : IAsyncDisposable
{
    readonly BooksApp _app = new();
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    sealed record BookRow(int Id, string Title, string Author, int Year);
    sealed record Added(int Id, string Title, string AddedBy);

    [Fact]
    public async Task Anyone_can_list_books()
    {
        var anonymous = _app.CreateClient();
        Assert.Empty((await anonymous.GetFromJsonAsync<List<BookRow>>("/books", Ct))!);
    }

    [Fact]
    public async Task Adding_a_book_needs_a_signed_in_user()
    {
        var anonymous = _app.CreateClient();

        var response = await anonymous.PostAsJsonAsync("/books", new { title = "Dune", author = "Frank Herbert", year = 1965 }, Ct);

        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task A_signed_in_user_adds_a_book_in_their_name()
    {
        var ana = await _app.SignedInAsync("ana@example.com");
        string anaId = (await ana.GetFromJsonAsync<Dictionary<string, object>>("/me", Ct))!["id"].ToString()!;

        var response = await ana.PostAsJsonAsync("/books", new { title = "Dune", author = "Frank Herbert", year = 1965 }, Ct);

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        var added = (await response.Content.ReadFromJsonAsync<Added>(Ct))!;
        Assert.Equal($"/books/{added.Id}", response.Headers.Location!.ToString());
        Assert.Equal(anaId, added.AddedBy);
        Assert.Equal([new BookRow(added.Id, "Dune", "Frank Herbert", 1965)], await _app.CreateClient().GetFromJsonAsync<List<BookRow>>("/books", Ct));
    }

    [Theory]
    [InlineData("", "Frank Herbert", 1965, "Title")]
    [InlineData("Dune", "", 1965, "Author")]
    [InlineData("Dune", "Frank Herbert", 1200, "Year")]
    [InlineData("Dune", "Frank Herbert", 3000, "Year")]
    public async Task A_book_with_bad_details_is_refused(string title, string author, int year, string field)
    {
        var ana = await _app.SignedInAsync("ana@example.com");

        var response = await ana.PostAsJsonAsync("/books", new { title, author, year }, Ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        Assert.Contains(field, (await response.Content.ReadFromJsonAsync<ValidationProblemDetails>(Ct))!.Errors.Keys);
    }

    [Fact]
    public async Task Deleting_a_book_that_doesnt_exist_is_a_404_problem()
    {
        var ana = await _app.SignedInAsync("ana@example.com");

        var response = await ana.DeleteAsync("/books/99", Ct);

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
        Assert.Equal("application/problem+json", response.Content.Headers.ContentType!.MediaType);
    }

    [Fact]
    public async Task Nobody_can_delete_someone_elses_book()
    {
        var ana = await _app.SignedInAsync("ana@example.com");
        var ben = await _app.SignedInAsync("ben@example.com");
        var added = (await (await ana.PostAsJsonAsync("/books", new { title = "Dune", author = "Frank Herbert", year = 1965 }, Ct))
            .Content.ReadFromJsonAsync<Added>(Ct))!;

        Assert.Equal(HttpStatusCode.NotFound, (await ben.DeleteAsync($"/books/{added.Id}", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NoContent, (await ana.DeleteAsync($"/books/{added.Id}", Ct)).StatusCode);
    }

    public ValueTask DisposeAsync() => _app.DisposeAsync();
}
```

## What the tests found

The first run, against the A11 code as it was:

```text
failed BooksApi.Tests.BooksTests.A_book_with_bad_details_is_refused(title: "", author: "Frank Herbert", year: 1965, field: "Title")
  Assert.Equal() Failure: Values differ
  Expected: BadRequest
  Actual:   Created
failed BooksApi.Tests.BooksTests.A_book_with_bad_details_is_refused(title: "Dune", author: "Frank Herbert", year: 1200, field: "Year")
  Expected: BadRequest
  Actual:   Created
failed BooksApi.Tests.BooksTests.A_book_with_bad_details_is_refused(title: "Dune", author: "Frank Herbert", year: 3000, field: "Year")
  Expected: BadRequest
  Actual:   Created
failed BooksApi.Tests.BooksTests.A_book_with_bad_details_is_refused(title: "Dune", author: "", year: 1965, field: "Author")
  Expected: BadRequest
  Actual:   Created
failed BooksApi.Tests.BooksTests.Nobody_can_delete_someone_elses_book
  Assert.Equal() Failure: Values differ
  Expected: NotFound
  Actual:   NoContent
failed BooksApi.Tests.AuthTests.Five_wrong_passwords_lock_the_account_for_15_minutes
  Assert.Equal() Failure: Values differ
  Expected: OK
  Actual:   Unauthorized
  total: 27
  succeeded: 21
```

1. **No validation.** A book with an empty title, no author or the year 3000 was saved. A11 never checked `BookInput`. The fix is `AddValidation()` with attributes on the record, and a rule for the year that reads the clock (`IValidatableObject`).
2. **Anyone could delete anyone's book.** `DELETE` only required *a* signed-in user. Now the `Where` also matches `AddedBy`, and someone else's book gets the same `404` as a missing one, as in A12.
3. **The lockout test** expected the lockout to end when the fake clock passed 15 minutes. That's the Identity clock described under "Time": a problem with the test, not the app.

Every test written to describe how the API *should* behave either passed or found something. That's the value of writing tests from the promises ("nobody can delete someone else's book") rather than from the code.

```text
$ dotnet test
Running tests from /Users/you/code/BooksApi.Tests/bin/Debug/net10.0/BooksApi.Tests.dll (net10.0|x64)

/Users/you/code/BooksApi.Tests/bin/Debug/net10.0/BooksApi.Tests.dll (net10.0|x64) passed (4s 537ms)

Test run summary: Passed!
  total: 29
  failed: 0
  succeeded: 29
  skipped: 0
  duration: 4s 773ms
```

## Practice

**1. Locked out means locked out.** The refresh endpoint checks for a lockout. Write a test that locks Ana's account (as an admin would, through `UserManager`) after she logs in, and shows that her refresh token no longer works.

:::hint
`_app.Services.CreateScope()` gives you the app's own services. `UserManager<IdentityUser>.SetLockoutEndDateAsync` locks an account until a time you choose.
:::

:::solution
```csharp
// excerpt: BooksApi.Tests/PracticeTests.cs
    // Practice 1
    [Fact]
    public async Task A_locked_out_user_cant_refresh_either()
    {
        var client = _app.CreateClient();
        var login = new { email = "ana@example.com", password = Password };
        await client.PostAsJsonAsync("/auth/register", login, Ct);
        TokenPair tokens = (await (await client.PostAsJsonAsync("/auth/login", login, Ct)).Content.ReadFromJsonAsync<TokenPair>(Ct))!;

        using (IServiceScope scope = _app.Services.CreateScope())
        {
            var users = scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
            var ana = (await users.FindByEmailAsync("ana@example.com"))!;
            await users.SetLockoutEndDateAsync(ana, DateTimeOffset.UtcNow.AddMinutes(15));   // as an admin would
        }

        var refresh = await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = tokens.RefreshToken }, Ct);

        Assert.Equal(HttpStatusCode.Unauthorized, refresh.StatusCode);
    }
```

It passed straight away: the API already does this. A test that passes first time still earns its place; it stops the check being removed later.
:::

**2. Whose secrets?** A test passes on your machine and fails in CI with "Jwt:Key must be at least 32 characters". The factory doesn't set an environment or a key. What's happening?

:::answer
`WebApplicationFactory` runs the app in Development by default, which loads user secrets. On your machine, your secrets have a `Jwt:Key`, so the app starts; CI has no user secrets, so it doesn't. The tests depended on your machine without saying so. Set a test environment (`UseEnvironment("Testing")`) and give the tests their own settings (`UseSetting("Jwt:Key", ...)`), so they run the same everywhere.
:::

**3. Nothing secret in the logs.** Write a test that registers, logs in (once wrongly), refreshes and replays a refresh token, with every log message at every level captured, and checks that no password and no token (not even a token's signature) appears in them.

:::hint
An `ILoggerProvider` of your own can collect every formatted message. Settings in `appsettings.json` set `Microsoft.AspNetCore` and `Microsoft.EntityFrameworkCore` to `Warning`; `AddFilter<YourProvider>(null, LogLevel.Trace)` is a rule for your provider only, and wins over them.
:::

:::solution
```csharp
// excerpt: BooksApi.Tests/PracticeTests.cs
using System.Collections.Concurrent;
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;

namespace BooksApi.Tests;

// Keeps every log message the app writes, formatted as it would appear.
public sealed class LogCapture : ILoggerProvider
{
    public ConcurrentQueue<string> Lines { get; } = new();
    public ILogger CreateLogger(string category) => new Logger(category, Lines);
    public void Dispose() { }

    sealed class Logger(string category, ConcurrentQueue<string> lines) : ILogger
    {
        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;
        public bool IsEnabled(LogLevel level) => true;   // everything, even Trace
        public void Log<TState>(LogLevel level, EventId id, TState state, Exception? ex, Func<TState, Exception?, string> format) =>
            lines.Enqueue($"{level} {category}: {format(state, ex)} {ex}");
    }
}

    // Practice 3
    [Fact]
    public async Task Passwords_and_tokens_never_reach_the_logs()
    {
        var logs = new LogCapture();
        await using var app = _app.WithWebHostBuilder(b => b.ConfigureTestServices(s =>
            s.AddLogging(l => l.AddProvider(logs).AddFilter<LogCapture>(null, LogLevel.Trace))));   // every category, every level
        var client = app.CreateClient();
        var login = new { email = "ana@example.com", password = Password };

        await client.PostAsJsonAsync("/auth/register", login, Ct);
        await client.PostAsJsonAsync("/auth/login", login with { password = "a wrong password!" }, Ct);
        TokenPair tokens = (await (await client.PostAsJsonAsync("/auth/login", login, Ct)).Content.ReadFromJsonAsync<TokenPair>(Ct))!;
        await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = tokens.RefreshToken }, Ct);
        await client.PostAsJsonAsync("/auth/refresh", new { refreshToken = tokens.RefreshToken }, Ct);   // a replay

        string all = string.Join("\n", logs.Lines);
        Assert.True(logs.Lines.Count > 50, "the capture should have seen plenty");
        Assert.DoesNotContain(Password, all);
        Assert.DoesNotContain("a wrong password!", all);
        Assert.DoesNotContain(tokens.RefreshToken, all);
        Assert.DoesNotContain(tokens.AccessToken, all);
        Assert.DoesNotContain(tokens.AccessToken.Split('.')[2], all);   // not even the signature
        Assert.Contains("Refresh token reused: all sessions revoked", all);
    }
```

The capture saw 849 messages (EF Core's SQL among them, with parameter values hidden, since sensitive data logging is off) and none contained a secret. To check the test can fail, the "wrong password" log line was changed for a moment to include `input.Password`: the test failed with "Sub-string found". With the original line, all 31 tests pass.

The first version used `SetMinimumLevel(LogLevel.Trace)` and the "plenty" check failed: the category rules in `appsettings.json` still applied, so the capture saw almost nothing, and the test would have passed whatever was logged. Check that a test can see what it's looking for.
:::

## Project: Test suite for the Books API

> [!PROJECT]
> Write tests for the A11 Books API:
> 1. Unit tests for `TokenService`: claims and lifetime of access tokens, hashed storage, single-use refresh tokens, revocation on replay, expiry.
> 2. A factory giving each test class its own environment, settings, migrated database and clock.
> 3. Integration tests for registration, login, lockout, `/me`, refresh rotation and forged tokens, with ProblemDetails bodies checked.
> 4. Book tests with real logins and with a test authentication handler, including who may add and delete.
> 5. Fix whatever the tests find.

:::hint
Write each test from a promise the API should keep, in plain words, before looking at the code that keeps it. Then run it.
:::

:::solution Project solution
All the code is shown above: `TokenServiceTests.cs`, `BooksApp.cs`, `AuthTests.cs`, `FakeUserTests.cs` and `BooksTests.cs`, with the fixes to `Program.cs`. 29 tests, 31 with the practices.
:::

> [!CHALLENGE]
> Make a test fail on purpose for each promise: comment out `RequireAuthorization()`, remove `AddValidation()`, drop the `AddedBy` check, change the lockout to 50 attempts, and so on. For each change, note which tests fail. Any change that no test catches shows a missing test: write it.

## Quick reference

| You want | Write |
|---|---|
| The app in memory | `class BooksApp : WebApplicationFactory<Program>`; `CreateClient()` |
| A test environment | `builder.UseEnvironment("Testing")` in `ConfigureWebHost` |
| A setting | `builder.UseSetting("Jwt:Key", "...")` |
| Replace a service | `builder.ConfigureTestServices(s => s.AddSingleton<TimeProvider>(fake))` |
| Work after the host starts | override `CreateHost(IHostBuilder)` and call `base.CreateHost` first |
| In-memory SQLite, shared | `Data Source=name;Mode=Memory;Cache=Shared` and keep one connection open |
| The app's services | `using var scope = app.Services.CreateScope();` |
| One-off changes | `app.WithWebHostBuilder(b => ...)` |
| A fake user | an `AuthenticationHandler` that reads a header; `AddAuthentication("Test").AddScheme<...>` |
| Error bodies | `ReadFromJsonAsync<ProblemDetails>()`, `ValidationProblemDetails` |
| JwtBearer on your clock | a `LifetimeValidator` using `TimeProvider` |

## Self-check

**1.** Why are the book tests integration tests rather than unit tests of the endpoint lambdas?

:::answer
The bugs that matter for endpoints are in the wiring: whether validation runs, whether authorization is required, which status code and body come back. Calling a lambda directly skips all of that. Through HTTP, the test sees what a client sees.
:::

**2.** Why does `BooksApp` keep a `SqliteConnection` open that it never uses?

:::answer
A named in-memory SQLite database is deleted when its last connection closes. EF Core opens and closes connections for each operation, so without one connection held open, the migrated database would vanish between requests.
:::

**3.** The expiry test advanced the fake clock 16 minutes and still got `200`. Why?

:::answer
The API issued the token on the fake clock, but JwtBearer validated it on the system clock, which hadn't moved. A lifetime check that uses the app's `TimeProvider` fixes it.
:::

**4.** Why is there a test that a correctly signed token is accepted?

:::answer
Without it, the forged-token tests would pass even if every token were refused (a wrong key in the test setup, say). The positive test proves the refusals are about the forgeries.
:::

**5.** When should you use the test authentication handler instead of logging in?

:::answer
For tests about something other than authentication, such as books. They stay short and fast, and don't break when login rules change. Tests about authentication itself use real logins and tokens.
:::
