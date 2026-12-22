---
title: "A21: Capstone: full-stack Expense Tracker"
group: "Part 5: Production"
summary: Design and build a production-quality API with EF Core, accounts, validation, error handling, logging, reports, tests and deployment, plus a JavaScript front end.
decks: [web-dev]
---
## What you'll learn

- Designing an API and its data model before writing it
- Accounts with ASP.NET Core Identity's ready-made endpoints, signed in with a cookie or a token
- Making sure every user only ever sees their own data
- Validation, ProblemDetails and logging, all the way to the browser
- Reports with LINQ that PostgreSQL runs: monthly totals and totals by category
- A JavaScript front end served by the API, safe against script injection
- Integration tests on a real PostgreSQL database
- Deploying API and front end together, with the setup from A20

This is the last module of the track, and it uses most of it: minimal APIs (A1-A3), EF Core (A6-A9), accounts and authorization (A11-A12), security (A13), testing (A19) and deployment (A20). There's nothing new to learn about C# here. What's new is putting it all together, and the problems that only show up when you do.

## What you're building

An **Expense Tracker** for many people at once. Each person:

- creates an account and signs in
- adds expenses (date, amount, category, description), sees a month's list, and deletes mistakes
- sees the month's totals by category, and the year's totals by month

Nobody can see or change anyone else's expenses, whatever they send. Run through Compose, it looks roughly like this in Chrome after adding eight expenses (one of them with a description that tries to run a script):

```text
Expense Tracker                                   ana@example.com  [Sign out]
Month [December 2026]

This month
Date        Category   Description                        Amount
2026-12-20  Fun        <img src=x onerror="alert(1)">       9.99  [Delete]
2026-12-18  Fun        Concert tickets                     64.99  [Delete]
2026-12-12  Transport  Bus pass                            45.00  [Delete]
2026-12-09  Food       Lunch with Sam                      12.50  [Delete]
2026-12-04  Food       Groceries                           38.15  [Delete]
2026-12-01  Housing    December rent                      950.00  [Delete]

By category                          This year
Housing    ██████████████  950.00    2026-11  ████████████  1012.40
Fun        █                74.98    2026-12  █████████████ 1120.63
Food       █                50.65
Transport  █                45.00
Total: 1120.63
```

## The design

Write the endpoints down before any code. It's quicker to change a table than a program.

| Method and path | Does | Who |
|---|---|---|
| `POST /api/account/register`, `/login`, `/refresh`, `GET /manage/info`, ... | accounts (from Identity) | anyone |
| `POST /api/account/logout` | signs out (deletes the cookie) | signed in |
| `GET /api/categories` | the list of categories | anyone |
| `GET /api/expenses?month=2026-12` | one month's expenses, newest first | signed in: own only |
| `GET /api/expenses/{id}` | one expense | own only, else `404` |
| `POST /api/expenses` | adds one: `201` with `Location`, or `400` with field errors | signed in |
| `PUT /api/expenses/{id}` | changes one: `204`, `400` or `404` | own only |
| `DELETE /api/expenses/{id}` | deletes one: `204` or `404` | own only |
| `GET /api/reports/months?year=2026` | total and count per month | own only |
| `GET /api/reports/categories?month=2026-12` | total per category, biggest first, and the month's total | own only |
| `GET /health/live`, `/health/ready` | for Docker and load balancers (A20) | anyone |
| `GET /` | the front end | anyone |

Decisions made here, before coding:

- **Money is `decimal`,** stored as `numeric(10,2)`. Never `double`: `0.1 + 0.2` isn't `0.3` in binary floating point, and a report that's off by a cent is wrong.
- **Dates are `DateOnly`.** An expense happens on a day, not at an instant, so there's no time zone to get wrong.
- **Categories are a fixed list** in code. A table of categories per user is a good next step (see the challenge), but not needed to start.
- **Someone else's expense is `404`,** exactly like one that doesn't exist, so ids can't be probed (A12).
- **The front end is served by the API,** from the same origin. No CORS to configure, and the browser can sign in with a cookie.

## The project

```text
expenses/
├── compose.yaml, compose.override.yaml, Caddyfile, make-secrets.sh   (as in A20)
├── Expenses.slnx, global.json, README.md
├── ExpenseApi/
│   ├── Program.cs, Data.cs, Contracts.cs, HealthProbe.cs
│   ├── appsettings.json, appsettings.Production.json, Dockerfile, .dockerignore
│   ├── Migrations/
│   └── wwwroot/  index.html, app.css, app.js
└── ExpenseApi.Tests/
    └── ExpensesApp.cs, AccountTests.cs, ExpenseTests.cs, ReportTests.cs
```

`ExpenseApi/ExpenseApi.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <UserSecretsId>expense-api</UserSecretsId>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.EntityFrameworkCore.Design" Version="10.0.16">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
    <PackageReference Include="Npgsql.EntityFrameworkCore.PostgreSQL" Version="10.0.4" />
    <PackageReference Include="Microsoft.AspNetCore.Identity.EntityFrameworkCore" Version="10.0.16" />
    <PackageReference Include="Microsoft.Extensions.Diagnostics.HealthChecks.EntityFrameworkCore" Version="10.0.16" />
  </ItemGroup>

</Project>
```

## The data model

`ExpenseApi/Data.cs`:

```csharp
// Data.cs
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;

public sealed class Expense
{
    public int Id { get; set; }
    public required string OwnerId { get; set; }            // the IdentityUser who added it
    public DateOnly Date { get; set; }
    public decimal Amount { get; set; }
    public required string Category { get; set; }
    public required string Description { get; set; }
}

public static class Categories
{
    public static readonly string[] All = ["Food", "Housing", "Transport", "Bills", "Health", "Fun", "Other"];
}

// IdentityDbContext adds the AspNetUsers table and the rest of Identity's tables.
public sealed class AppDb(DbContextOptions<AppDb> options) : IdentityDbContext<IdentityUser>(options)
{
    public DbSet<Expense> Expenses => Set<Expense>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        base.OnModelCreating(model);                         // Identity's tables first

        model.Entity<Expense>(e =>
        {
            e.Property(x => x.Amount).HasPrecision(10, 2);   // numeric(10,2): exact, never a float
            e.Property(x => x.Category).HasMaxLength(20);
            e.Property(x => x.Description).HasMaxLength(100);
            e.HasIndex(x => new { x.OwnerId, x.Date });      // "this user's expenses in this month"
            e.HasOne<IdentityUser>().WithMany()
             .HasForeignKey(x => x.OwnerId)
             .OnDelete(DeleteBehavior.Cascade);              // deleting a user deletes their expenses
            e.ToTable(t => t.HasCheckConstraint("CK_Expense_Amount", "\"Amount\" > 0"));
        });
    }
}
```

`IdentityDbContext<IdentityUser>` brings Identity's tables (`AspNetUsers` and friends) into the same database, so an expense can have a real foreign key to its owner. `OnDelete(Cascade)` means deleting an account deletes its expenses with it (practice 3). The index on `(OwnerId, Date)` matches the question almost every endpoint asks: "this user's expenses in this date range". `dotnet ef migrations add InitialCreate` made the migration, as in A20.

## Accounts

A11 built registration, login and refresh tokens by hand, which is the best way to understand them. For an app, Identity has the same thing ready-made: `AddIdentityApiEndpoints<IdentityUser>()` and `MapIdentityApi<IdentityUser>()` add `/register`, `/login`, `/refresh`, password reset, two-factor and `/manage/info` endpoints, with password hashing, lockout after failed attempts, and ProblemDetails errors.

`/login` signs in two ways:

- **`/login`** returns a **bearer token** (and a refresh token) as JSON. Mobile apps, scripts and the tests use this, with `Authorization: Bearer ...`.
- **`/login?useCookies=true`** sets a **cookie** instead. Browsers use this: the browser sends it by itself with every request to the same site.

The front end uses the cookie, because of what the cookie is:

- **`HttpOnly`**: JavaScript can't read it. If an attacker ever got a script into the page, it still couldn't steal the sign-in. A token kept in `localStorage` or `sessionStorage` can be read by any script on the page.
- **`Secure`**: sent over HTTPS only. Behind Caddy, the app knows requests came over HTTPS from the forwarded headers (A20), so it sets this by itself.
- **`SameSite=Strict`**: the browser doesn't send it with requests that start on another site, which stops **cross-site request forgery** (CSRF): another site making your browser post to this one, signed in as you.

Two more things stop CSRF here, so no single one has to be perfect. The API accepts only `application/json` bodies (a form on another site can only send form data or plain text, which gets `415`), and the browser doesn't let another site's scripts send JSON to this one without a CORS permission the API never gives.

`RequireAuthorization()` on the `/api` group means signed in by either way. Because they're API endpoints, the answer without a sign-in is `401`, not a redirect to a login page; a test checks that.

Password rules: at least 15 characters and nothing else required. Length makes passwords hard to guess; rules like "one symbol" make them hard to remember, and people work around them in predictable ways. NIST's guidelines (SP 800-63B) say the same: no composition rules, and at least 15 characters when a password is the only thing needed to sign in.

## Validation

`ExpenseApi/Contracts.cs`:

```csharp
// Contracts.cs: what goes in and out of the API.
using System.ComponentModel.DataAnnotations;

public sealed record ExpenseInput(
    DateOnly Date,
    decimal Amount,
    [property: Required, StringLength(20)] string Category,
    [property: Required, StringLength(100)] string Description) : IValidatableObject
{
    public IEnumerable<ValidationResult> Validate(ValidationContext context)
    {
        var clock = context.GetService(typeof(TimeProvider)) as TimeProvider ?? TimeProvider.System;
        var today = DateOnly.FromDateTime(clock.GetUtcNow().UtcDateTime);

        if (Amount <= 0 || Amount > 1_000_000)
            yield return new("Amount must be more than 0 and at most 1,000,000.", [nameof(Amount)]);
        if (decimal.Round(Amount, 2) != Amount)
            yield return new("Amount can have at most 2 decimal places.", [nameof(Amount)]);
        if (Category is not null && !Categories.All.Contains(Category))
            yield return new($"Category must be one of: {string.Join(", ", Categories.All)}.", [nameof(Category)]);
        if (Date > today.AddDays(1))     // a day's grace: the user's "today" may be ahead of UTC
            yield return new("Date can't be in the future.", [nameof(Date)]);
        if (Date.Year < 2000)
            yield return new("Date must be in 2000 or later.", [nameof(Date)]);
    }
}

public sealed record ExpenseView(int Id, DateOnly Date, decimal Amount, string Category, string Description);
public sealed record MonthTotal(string Month, decimal Total, int Count);
public sealed record CategoryTotal(string Category, decimal Total, int Count);
public sealed record CategoryReport(string Month, decimal Total, List<CategoryTotal> Categories);
```

`AddValidation()` checks the attributes and then `Validate`, before the endpoint runs, and answers `400` with every problem by field name. The date check allows a day's grace, because the server works in UTC and someone in Auckland is already in tomorrow.

## The API

`ExpenseApi/Program.cs`:

```csharp
// Program.cs
using System.Globalization;
using System.Security.Claims;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using Microsoft.AspNetCore.HttpOverrides;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Npgsql;

if (args.Contains("--health")) return await HealthProbe.RunAsync("http://localhost:8080/health/ready");

var builder = WebApplication.CreateBuilder(args);
builder.Configuration.AddKeyPerFile("/run/secrets", optional: true);

// ---- Services --------------------------------------------------------------------------
builder.Services.AddProblemDetails();
builder.Services.AddValidation();
builder.Services.AddSingleton(TimeProvider.System);

var connection = new NpgsqlConnectionStringBuilder(builder.Configuration.GetConnectionString("Expenses"))
{
    Password = builder.Configuration["Db:Password"]
        ?? throw new InvalidOperationException("Db:Password is not set. See README.md for where it comes from."),
    GssEncryptionMode = GssEncryptionMode.Disable,
};
builder.Services.AddDbContext<AppDb>(options => options.UseNpgsql(connection.ConnectionString));

// Accounts: ASP.NET Core Identity with its ready-made API endpoints. Browsers sign in with a
// cookie; other clients (and the tests) can ask for a bearer token instead.
builder.Services.AddIdentityApiEndpoints<IdentityUser>(options =>
{
    options.User.RequireUniqueEmail = true;
    options.Password.RequiredLength = 15;              // NIST SP 800-63B: 15+ when it is the only factor
    options.Password.RequireNonAlphanumeric = false;
    options.Password.RequireUppercase = false;
    options.Password.RequireDigit = false;
    options.Lockout.MaxFailedAccessAttempts = 5;
})
.AddEntityFrameworkStores<AppDb>();

builder.Services.ConfigureApplicationCookie(options =>
{
    options.Cookie.Name = "expenses";
    options.Cookie.SameSite = SameSiteMode.Strict;     // never sent with requests from other sites
    options.ExpireTimeSpan = TimeSpan.FromHours(8);
});
builder.Services.AddAuthorization();

builder.Services.AddHealthChecks().AddDbContextCheck<AppDb>("database", tags: ["ready"]);
builder.Services.Configure<ForwardedHeadersOptions>(options =>
{
    options.ForwardedHeaders = ForwardedHeaders.XForwardedFor | ForwardedHeaders.XForwardedProto;
    options.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("172.16.0.0/12"));
    options.KnownIPNetworks.Add(System.Net.IPNetwork.Parse("10.0.0.0/8"));
});

var app = builder.Build();

if (args.Contains("--migrate"))
{
    using var scope = app.Services.CreateScope();
    var db = scope.ServiceProvider.GetRequiredService<AppDb>();
    var pending = (await db.Database.GetPendingMigrationsAsync()).ToList();
    await db.Database.MigrateAsync();
    app.Logger.LogInformation("Applied {Count} migration(s): {Names}", pending.Count, string.Join(", ", pending));
    return 0;
}

// ---- Middleware ------------------------------------------------------------------------
app.UseForwardedHeaders();
app.UseExceptionHandler();
app.UseStatusCodePages();

// The front end loads nothing from anywhere else, so the browser may run nothing from anywhere else.
app.Use(async (context, next) =>
{
    var headers = context.Response.Headers;
    headers.ContentSecurityPolicy = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";
    headers.XContentTypeOptions = "nosniff";
    headers["Referrer-Policy"] = "no-referrer";
    await next(context);
});

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<AppDb>().Database.MigrateAsync();
}

app.UseDefaultFiles();     // "/" serves wwwroot/index.html
app.UseStaticFiles();

app.MapHealthChecks("/health/live", new HealthCheckOptions { Predicate = _ => false });
app.MapHealthChecks("/health/ready", new HealthCheckOptions { Predicate = check => check.Tags.Contains("ready") });

// ---- Accounts --------------------------------------------------------------------------
// /api/account/register, /login, /refresh, /manage/info and more, all from Identity.
app.MapGroup("/api/account").MapIdentityApi<IdentityUser>();

var api = app.MapGroup("/api").RequireAuthorization();

api.MapPost("/account/logout", async (SignInManager<IdentityUser> signIn) =>
{
    await signIn.SignOutAsync();
    return Results.NoContent();
});

api.MapGet("/categories", () => Categories.All).AllowAnonymous();

// ---- Expenses: every query starts from "this user's expenses" -------------------------
var expenses = api.MapGroup("/expenses");

expenses.MapGet("/", async (string? month, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
{
    if (!Month.TryParse(month, clock, out var first)) return Month.Invalid();
    return Results.Ok(await db.Expenses
        .Where(e => e.OwnerId == user.Id() && e.Date >= first && e.Date < first.AddMonths(1))
        .OrderByDescending(e => e.Date).ThenByDescending(e => e.Id)
        .Select(e => new ExpenseView(e.Id, e.Date, e.Amount, e.Category, e.Description))
        .ToListAsync());
});

expenses.MapGet("/{id:int}", async (int id, ClaimsPrincipal user, AppDb db) =>
    await db.Expenses
        .Where(e => e.Id == id && e.OwnerId == user.Id())
        .Select(e => new ExpenseView(e.Id, e.Date, e.Amount, e.Category, e.Description))
        .FirstOrDefaultAsync() is { } found
        ? Results.Ok(found)
        : Results.NotFound());

expenses.MapPost("/", async (ExpenseInput input, ClaimsPrincipal user, AppDb db, ILogger<Program> log) =>
{
    var expense = new Expense
    {
        OwnerId = user.Id(), Date = input.Date, Amount = input.Amount,
        Category = input.Category, Description = input.Description.Trim(),
    };
    db.Expenses.Add(expense);
    await db.SaveChangesAsync();
    log.LogInformation("User {UserId} added expense {ExpenseId} ({Category})", expense.OwnerId, expense.Id, expense.Category);
    return Results.Created($"/api/expenses/{expense.Id}",
        new ExpenseView(expense.Id, expense.Date, expense.Amount, expense.Category, expense.Description));
});

expenses.MapPut("/{id:int}", async (int id, ExpenseInput input, ClaimsPrincipal user, AppDb db) =>
{
    // Someone else's expense gets the same 404 as one that doesn't exist (A12).
    int changed = await db.Expenses
        .Where(e => e.Id == id && e.OwnerId == user.Id())
        .ExecuteUpdateAsync(set => set
            .SetProperty(e => e.Date, input.Date)
            .SetProperty(e => e.Amount, input.Amount)
            .SetProperty(e => e.Category, input.Category)
            .SetProperty(e => e.Description, input.Description.Trim()));
    return changed == 1 ? Results.NoContent() : Results.NotFound();
});

expenses.MapDelete("/{id:int}", async (int id, ClaimsPrincipal user, AppDb db, ILogger<Program> log) =>
{
    int deleted = await db.Expenses.Where(e => e.Id == id && e.OwnerId == user.Id()).ExecuteDeleteAsync();
    if (deleted == 0) return Results.NotFound();
    log.LogInformation("User {UserId} deleted expense {ExpenseId}", user.Id(), id);
    return Results.NoContent();
});

// ---- Reports ---------------------------------------------------------------------------
api.MapGet("/reports/months", async (int? year, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
{
    int y = year ?? clock.GetUtcNow().Year;
    var rows = await db.Expenses
        .Where(e => e.OwnerId == user.Id() && e.Date.Year == y)
        .GroupBy(e => e.Date.Month)
        .Select(g => new { Month = g.Key, Total = g.Sum(e => e.Amount), Count = g.Count() })
        .OrderBy(r => r.Month)
        .ToListAsync();
    return Results.Ok(rows.Select(r => new MonthTotal($"{y}-{r.Month:00}", r.Total, r.Count)));
});

api.MapGet("/reports/categories", async (string? month, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
{
    if (!Month.TryParse(month, clock, out var first)) return Month.Invalid();
    var rows = await db.Expenses
        .Where(e => e.OwnerId == user.Id() && e.Date >= first && e.Date < first.AddMonths(1))
        .GroupBy(e => e.Category)
        .Select(g => new { Category = g.Key, Total = g.Sum(e => e.Amount), Count = g.Count() })
        .OrderByDescending(r => r.Total).ThenBy(r => r.Category)    // sort before making records (see "Reports")
        .ToListAsync();
    var categories = rows.Select(r => new CategoryTotal(r.Category, r.Total, r.Count)).ToList();
    return Results.Ok(new CategoryReport(first.ToString("yyyy-MM"), categories.Sum(c => c.Total), categories));
});

await app.RunAsync();
return 0;

static class UserExtensions
{
    extension(ClaimsPrincipal user)
    {
        /// <summary>The signed-in user's id. Only call this behind RequireAuthorization.</summary>
        public string Id() => user.FindFirstValue(ClaimTypes.NameIdentifier)
            ?? throw new InvalidOperationException("No signed-in user.");
    }
}

static class Month
{
    /// <summary>Reads "2026-12" as 1 December 2026; no value means this month.</summary>
    public static bool TryParse(string? text, TimeProvider clock, out DateOnly first)
    {
        if (string.IsNullOrEmpty(text))
        {
            var now = clock.GetUtcNow();
            first = new DateOnly(now.Year, now.Month, 1);
            return true;
        }
        return DateOnly.TryParseExact(text, "yyyy-MM", CultureInfo.InvariantCulture, DateTimeStyles.None, out first)
            && first.Year >= 2000;
    }

    public static IResult Invalid() => Results.ValidationProblem(
        new Dictionary<string, string[]> { ["month"] = ["Use the form YYYY-MM, from 2000 on."] });
}
```

- **`user.Id()`.** An extension block (C# 14) on `ClaimsPrincipal`. Every expense query starts with `e.OwnerId == user.Id()`; EF Core evaluates `user.Id()` before sending the query, and sends the value as a parameter.
- **`ExecuteUpdateAsync` and `ExecuteDeleteAsync`** change or delete in one SQL statement, with the owner in the `WHERE`. There's no "load it, check the owner, then change it" to get wrong.
- **Logs** name the user by id, never by email, and never log amounts or descriptions: logs are kept longer and read by more people than the data itself.
- **The content security policy** says the page may only load scripts, styles and data from its own origin. Even if HTML got into the page, an inline `<script>` or `onerror=` wouldn't run.
- **`HealthProbe.cs`, `--migrate`, secret files and forwarded headers** are exactly as in A20.

## Reports with LINQ

The month report groups in the database:

```csharp
// excerpt: ExpenseApi/Program.cs
api.MapGet("/reports/months", async (int? year, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
{
    int y = year ?? clock.GetUtcNow().Year;
    var rows = await db.Expenses
        .Where(e => e.OwnerId == user.Id() && e.Date.Year == y)
        .GroupBy(e => e.Date.Month)
        .Select(g => new { Month = g.Key, Total = g.Sum(e => e.Amount), Count = g.Count() })
        .OrderBy(r => r.Month)
        .ToListAsync();
    return Results.Ok(rows.Select(r => new MonthTotal($"{y}-{r.Month:00}", r.Total, r.Count)));
});
```

EF Core turns that into one SQL query (printed with `ToQueryString()`; the owner and year are sent as parameters), so at most twelve rows come back, however many expenses there are:

```sql
SELECT e0."Key" AS "Month", COALESCE(sum(e0."Amount"), 0.0) AS "Total", count(*)::int AS "Count"
FROM (
    SELECT e."Amount", date_part('month', e."Date")::int AS "Key"
    FROM "Expenses" AS e
    WHERE e."OwnerId" = @me AND date_part('year', e."Date")::int = @y
) AS e0
GROUP BY e0."Key"
ORDER BY e0."Key"
```

The category report was first written like this:

```csharp
// excerpt: the first version, which failed
.GroupBy(e => e.Category)
.Select(g => new CategoryTotal(g.Key, g.Sum(e => e.Amount), g.Count()))
.OrderByDescending(r => r.Total).ThenBy(r => r.Category)
```

and every test that used it failed with `The LINQ expression ... .OrderByDescending(e1 => e1.Total) could not be translated`. EF Core can't see inside a constructor call, so after `new CategoryTotal(...)` it no longer knows that `Total` is the sum. Selecting an anonymous object (`new { Category = g.Key, Total = ..., Count = ... }`), sorting, and making the records after `ToListAsync` fixed it. When you sort or filter after a `Select`, select something EF Core can see into.

## The front end

`ExpenseApi/wwwroot/index.html`:

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Expense Tracker</title>
  <link rel="stylesheet" href="app.css">
  <script type="module" src="app.js"></script>
</head>
<body>
  <header>
    <h1>Expense Tracker</h1>
    <p id="who" hidden><span id="email"></span> <button id="sign-out" type="button">Sign out</button></p>
  </header>

  <main>
    <section id="sign-in" hidden>
      <h2>Sign in</h2>
      <form id="account-form">
        <label>Email <input name="email" type="email" autocomplete="username" required></label>
        <label>Password <input name="password" type="password" autocomplete="current-password" minlength="15" required></label>
        <p class="buttons">
          <button type="submit" name="action" value="login">Sign in</button>
          <button type="submit" name="action" value="register" class="secondary">Create account</button>
        </p>
        <ul class="errors" role="alert"></ul>
      </form>
    </section>

    <section id="tracker" hidden>
      <form id="month-form">
        <label>Month <input id="month" type="month" required></label>
      </form>

      <h2>Add an expense</h2>
      <form id="add-form">
        <label>Date <input name="date" type="date" required></label>
        <label>Amount <input name="amount" type="number" min="0.01" step="0.01" required></label>
        <label>Category <select name="category" required></select></label>
        <label class="wide">Description <input name="description" maxlength="100" required></label>
        <p class="buttons"><button type="submit">Add</button></p>
        <ul class="errors" role="alert"></ul>
      </form>

      <h2>This month</h2>
      <table>
        <thead><tr><th>Date</th><th>Category</th><th>Description</th><th class="money">Amount</th><th></th></tr></thead>
        <tbody id="expenses"></tbody>
      </table>
      <p id="empty" hidden>No expenses this month yet.</p>

      <h2>By category</h2>
      <ul id="categories" class="bars"></ul>
      <p>Total: <strong id="total">0.00</strong></p>

      <h2>This year</h2>
      <ul id="months" class="bars"></ul>
    </section>
  </main>
</body>
</html>
```

`ExpenseApi/wwwroot/app.js`:

```js
// app.js: the Expense Tracker's front end. Same origin as the API, signed in with a cookie.
const $ = (selector) => document.querySelector(selector);
const money = (amount) => amount.toFixed(2);

class SignedOut extends Error {}

// Calls the API. Throws SignedOut on 401, and an Error with the API's messages on other failures.
async function api(path, { method = "GET", body } = {}) {
  const response = await fetch(path, {
    method,
    headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 401) throw new SignedOut();
  if (!response.ok) throw await problemFrom(response);
  const text = await response.text();      // some answers (204, a cookie sign-in) have no body
  return text ? JSON.parse(text) : null;
}

// ProblemDetails (RFC 9457) into an Error with a list of messages.
async function problemFrom(response) {
  let messages = [`Something went wrong (${response.status}).`];
  if ((response.headers.get("Content-Type") ?? "").includes("json")) {
    const problem = await response.json();
    messages = problem.errors ? Object.values(problem.errors).flat() : [problem.detail ?? problem.title];
  }
  return Object.assign(new Error(messages.join(" ")), { messages });
}

function showErrors(list, error) {
  list.replaceChildren(...(error?.messages ?? (error ? [error.message] : [])).map((text) => {
    const item = document.createElement("li");
    item.textContent = text;
    return item;
  }));
}

function showSignedIn(email) {
  $("#sign-in").hidden = email !== null;
  $("#tracker").hidden = $("#who").hidden = email === null;
  $("#email").textContent = email ?? "";
}

// ---- Accounts ----------------------------------------------------------------------------
$("#account-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const errors = form.querySelector(".errors");
  const account = { email: form.email.value, password: form.password.value };
  try {
    if (event.submitter.value === "register") await api("/api/account/register", { method: "POST", body: account });
    await api("/api/account/login?useCookies=true", { method: "POST", body: account });
    form.reset();
    showErrors(errors, null);
    await start();
  } catch (error) {
    showErrors(errors, error instanceof SignedOut ? new Error("Wrong email or password.") : error);
  }
});

$("#sign-out").addEventListener("click", async () => {
  await api("/api/account/logout", { method: "POST" }).catch(() => {});
  showSignedIn(null);
});

// ---- Expenses ----------------------------------------------------------------------------
async function refresh() {
  const month = $("#month").value;
  const [expenses, report, months] = await Promise.all([
    api(`/api/expenses?month=${month}`),
    api(`/api/reports/categories?month=${month}`),
    api(`/api/reports/months?year=${month.slice(0, 4)}`),
  ]);

  $("#expenses").replaceChildren(...expenses.map(expenseRow));
  $("#empty").hidden = expenses.length > 0;
  $("#categories").replaceChildren(...report.categories.map((c) => bar(c.category, c.total, report.total)));
  $("#total").textContent = money(report.total);
  const top = Math.max(0, ...months.map((m) => m.total));
  $("#months").replaceChildren(...months.map((m) => bar(m.month, m.total, top)));
}

function expenseRow(expense) {
  const row = document.createElement("tr");
  for (const [text, className] of [[expense.date], [expense.category], [expense.description], [money(expense.amount), "money"]]) {
    const cell = row.insertCell();
    cell.textContent = text;            // textContent, never innerHTML: descriptions are user input
    if (className) cell.className = className;
  }
  const remove = document.createElement("button");
  remove.type = "button";
  remove.textContent = "Delete";
  remove.setAttribute("aria-label", `Delete ${expense.description}`);
  remove.addEventListener("click", async () => {
    await api(`/api/expenses/${expense.id}`, { method: "DELETE" });
    await refresh();
  });
  row.insertCell().append(remove);
  return row;
}

function bar(label, value, max) {
  const item = document.createElement("li");
  const name = document.createElement("span");
  name.textContent = label;
  const meter = document.createElement("meter");
  meter.max = max || 1;
  meter.value = value;
  const amount = document.createElement("span");
  amount.className = "money";
  amount.textContent = money(value);
  item.append(name, meter, amount);
  return item;
}

$("#add-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const errors = form.querySelector(".errors");
  try {
    await api("/api/expenses", {
      method: "POST",
      body: {
        date: form.date.value,
        amount: Number(form.amount.value),
        category: form.category.value,
        description: form.description.value,
      },
    });
    showErrors(errors, null);
    form.amount.value = form.description.value = "";
    $("#month").value = form.date.value.slice(0, 7);    // show the month it went into
    await refresh();
  } catch (error) {
    if (error instanceof SignedOut) return showSignedIn(null);
    showErrors(errors, error);
  }
});

$("#month").addEventListener("change", () => refresh().catch(handle));

function handle(error) {
  if (error instanceof SignedOut) showSignedIn(null);
  else console.error(error);
}

// ---- Start -------------------------------------------------------------------------------
async function start() {
  const today = new Date().toLocaleDateString("en-CA");     // YYYY-MM-DD in the user's time zone
  $("#month").value = today.slice(0, 7);
  $("#add-form").date.value = today;
  const [info, categories] = await Promise.all([api("/api/account/manage/info"), api("/api/categories")]);
  $("#add-form").category.replaceChildren(...categories.map((name) => new Option(name)));
  showSignedIn(info.email);
  await refresh();
}

start().catch(handle);
```

`ExpenseApi/wwwroot/app.css`:

```css
:root { color-scheme: light dark; --accent: #0b7a75; font-family: system-ui, sans-serif; }
body { max-width: 46rem; margin: 0 auto; padding: 1rem; line-height: 1.5; }
header { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 1rem; }
h1 { color: var(--accent); margin: 0; }
h2 { margin-top: 2rem; font-size: 1.15rem; }
form { display: flex; flex-wrap: wrap; gap: 0.75rem 1rem; align-items: end; }
label { display: grid; gap: 0.25rem; font-size: 0.9rem; }
label.wide { flex: 1 1 16rem; }
input, select, button { font: inherit; padding: 0.35rem 0.5rem; }
button { background: var(--accent); color: white; border: 1px solid var(--accent); border-radius: 0.3rem; cursor: pointer; }
button.secondary, td button { background: transparent; color: var(--accent); }
.buttons { display: flex; gap: 0.5rem; margin: 0; }
.errors { color: #c62828; width: 100%; margin: 0; padding-left: 1.2rem; }
.errors:empty { display: none; }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 0.35rem 0.5rem; border-bottom: 1px solid #8884; }
.money { text-align: right; font-variant-numeric: tabular-nums; }
.bars { list-style: none; padding: 0; display: grid; gap: 0.3rem; }
.bars li { display: grid; grid-template-columns: 7rem 1fr 6rem; gap: 0.75rem; align-items: center; }
meter { width: 100%; }
```

- **One `api()` function** for every call: it sends JSON, turns `401` into "show the sign-in form", and turns ProblemDetails into readable messages, so each form shows the API's own words.
- **`textContent`, never `innerHTML`,** for anything a user typed. The description `<img src=x onerror="alert(1)">` shows as text in the table above; Chrome found no `img` element in the table and no dialog opened.
- **No inline script or style,** so the content security policy can forbid them. `<meter>` draws the bars with no style attributes at all.
- **The browser checks too** (`required`, `min`, `minlength`), for quick feedback. The API checks everything again, because anyone can send requests without the page.

## Tests on a real database

Tests should run on the database the app uses. SQLite in memory (A19) is quick, but it isn't PostgreSQL: the report query above might have worked there, and failed in production. These tests use the PostgreSQL from `compose.yaml`, with **a new database for each test class**, deleted afterwards.

`ExpenseApi.Tests/ExpensesApp.cs`:

```csharp
// ExpensesApp.cs
using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Time.Testing;

namespace ExpenseApi.Tests;

// The whole app in memory, on a real PostgreSQL database of its own.
// Needs the database from compose.yaml: docker compose up -d db
public sealed class ExpensesApp : WebApplicationFactory<Program>
{
    // A new database for every instance, dropped again at the end.
    readonly string _database = $"expenses_test_{Guid.NewGuid():N}";

    // A fixed "now", so reports and date checks give the same answers every day.
    public FakeTimeProvider Time { get; } = new(new DateTimeOffset(2026, 12, 15, 12, 0, 0, TimeSpan.Zero));

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("ConnectionStrings:Expenses", $"Host=localhost;Port=5433;Database={_database};Username=expenses");
        builder.UseSetting("Db:Password", DatabasePassword());
        builder.ConfigureTestServices(services => services.AddSingleton<TimeProvider>(Time));
    }

    protected override IHost CreateHost(IHostBuilder builder)
    {
        IHost host = base.CreateHost(builder);
        using IServiceScope scope = host.Services.CreateScope();
        scope.ServiceProvider.GetRequiredService<AppDb>().Database.Migrate();   // creates the database too
        return host;
    }

    public async Task<HttpClient> SignedInAsync(string email, string password = "correct horse battery")
    {
        HttpClient client = CreateClient();
        CancellationToken ct = TestContext.Current.CancellationToken;
        (await client.PostAsJsonAsync("/api/account/register", new { email, password }, ct)).EnsureSuccessStatusCode();
        var login = await client.PostAsJsonAsync("/api/account/login", new { email, password }, ct);
        login.EnsureSuccessStatusCode();
        var token = (await login.Content.ReadFromJsonAsync<AccessTokenResponse>(ct))!;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token.AccessToken);
        return client;
    }

    public override async ValueTask DisposeAsync()
    {
        using (IServiceScope scope = Services.CreateScope())
            await scope.ServiceProvider.GetRequiredService<AppDb>().Database.EnsureDeletedAsync();
        await base.DisposeAsync();
    }

    // TEST_DB_PASSWORD if set (as in CI), else the password file next to compose.yaml.
    static string DatabasePassword()
    {
        if (Environment.GetEnvironmentVariable("TEST_DB_PASSWORD") is { Length: > 0 } fromEnvironment)
            return fromEnvironment;
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir is not null; dir = dir.Parent)
        {
            string file = Path.Combine(dir.FullName, "secrets", "db_password.txt");
            if (File.Exists(file)) return File.ReadAllText(file).Trim();
        }
        throw new InvalidOperationException("No database password: run ./make-secrets.sh, or set TEST_DB_PASSWORD.");
    }
}

public sealed record AccessTokenResponse(string TokenType, string AccessToken, long ExpiresIn, string RefreshToken);
public sealed record ExpenseView(int Id, DateOnly Date, decimal Amount, string Category, string Description);
```

The clock is fixed at 15 December 2026, so "this month" and "the future" mean the same every day the tests run.

`ExpenseApi.Tests/AccountTests.cs`:

```csharp
// AccountTests.cs
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc;

namespace ExpenseApi.Tests;

public sealed class AccountTests(ExpensesApp app) : IClassFixture<ExpensesApp>
{
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    [Fact]
    public async Task A_short_password_is_refused()
    {
        var response = await app.CreateClient().PostAsJsonAsync("/api/account/register",
            new { email = "short@example.com", password = "abc123" }, _ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await response.Content.ReadFromJsonAsync<ValidationProblemDetails>(_ct);
        Assert.Contains("PasswordTooShort", problem!.Errors.Keys);
    }

    [Theory]
    [InlineData("/api/expenses")]
    [InlineData("/api/reports/months")]
    [InlineData("/api/account/manage/info")]
    public async Task Without_signing_in_the_answer_is_401_not_a_redirect(string url)
    {
        var client = app.CreateClient(new() { AllowAutoRedirect = false });
        var response = await client.GetAsync(url, _ct);
        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public async Task A_browser_signs_in_with_a_cookie_that_scripts_cannot_read()
    {
        // The test client's cookie jar checks expiry on the real clock, and these cookies expire
        // on the app's fake one, so this test handles the cookie itself.
        var client = app.CreateClient(new() { HandleCookies = false });
        await client.PostAsJsonAsync("/api/account/register", new { email = "cookie@example.com", password = "correct horse battery" }, _ct);

        var login = await client.PostAsJsonAsync("/api/account/login?useCookies=true",
            new { email = "cookie@example.com", password = "correct horse battery" }, _ct);

        Assert.Equal(HttpStatusCode.OK, login.StatusCode);
        string setCookie = Assert.Single(login.Headers.GetValues("Set-Cookie"));
        Assert.StartsWith("expenses=", setCookie);
        Assert.Contains("httponly", setCookie);
        Assert.Contains("samesite=strict", setCookie);
        string cookie = setCookie.Split(';')[0];

        var list = new HttpRequestMessage(HttpMethod.Get, "/api/expenses") { Headers = { { "Cookie", cookie } } };
        Assert.Equal(HttpStatusCode.OK, (await client.SendAsync(list, _ct)).StatusCode);

        // Signing out tells the browser to delete the cookie.
        var logout = new HttpRequestMessage(HttpMethod.Post, "/api/account/logout") { Headers = { { "Cookie", cookie } } };
        var loggedOut = await client.SendAsync(logout, _ct);
        Assert.Equal(HttpStatusCode.NoContent, loggedOut.StatusCode);
        Assert.Contains(loggedOut.Headers.GetValues("Set-Cookie"),
            c => c.StartsWith("expenses=;") && c.Contains("expires=Thu, 01 Jan 1970"));
    }

    [Fact]
    public async Task Only_JSON_is_accepted_so_a_plain_form_from_another_site_cannot_add_expenses()
    {
        var client = await app.SignedInAsync("forms@example.com");
        var response = await client.PostAsync("/api/expenses",
            new StringContent("""{"date":"2026-12-01","amount":5,"category":"Food","description":"x"}""",
                              System.Text.Encoding.UTF8, "text/plain"), _ct);
        Assert.Equal(HttpStatusCode.UnsupportedMediaType, response.StatusCode);
    }

    [Fact]
    public async Task Pages_come_with_a_content_security_policy()
    {
        var response = await app.CreateClient().GetAsync("/", _ct);
        response.EnsureSuccessStatusCode();
        Assert.Equal("text/html", response.Content.Headers.ContentType!.MediaType);
        Assert.Contains("default-src 'self'", response.Headers.GetValues("Content-Security-Policy").Single());
        Assert.Equal("nosniff", response.Headers.GetValues("X-Content-Type-Options").Single());
    }
}
```

`ExpenseApi.Tests/ExpenseTests.cs`:

```csharp
// ExpenseTests.cs
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc;

namespace ExpenseApi.Tests;

public sealed class ExpenseTests(ExpensesApp app) : IClassFixture<ExpensesApp>
{
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    static object Lunch(string date = "2026-12-10") =>
        new { date, amount = 12.50m, category = "Food", description = "Lunch" };

    [Fact]
    public async Task An_added_expense_is_in_its_months_list()
    {
        var ana = await app.SignedInAsync("ana@example.com");

        var created = await ana.PostAsJsonAsync("/api/expenses", Lunch(), _ct);

        Assert.Equal(HttpStatusCode.Created, created.StatusCode);
        var expense = (await created.Content.ReadFromJsonAsync<ExpenseView>(_ct))!;
        Assert.Equal($"/api/expenses/{expense.Id}", created.Headers.Location!.ToString());

        var december = await ana.GetFromJsonAsync<List<ExpenseView>>("/api/expenses?month=2026-12", _ct);
        Assert.Contains(december!, e => e.Id == expense.Id && e.Amount == 12.50m);
        var november = await ana.GetFromJsonAsync<List<ExpenseView>>("/api/expenses?month=2026-11", _ct);
        Assert.DoesNotContain(november!, e => e.Id == expense.Id);
    }

    [Theory]
    [InlineData("2026-12-10", 0, "Food", "Lunch", "Amount")]
    [InlineData("2026-12-10", -5, "Food", "Lunch", "Amount")]
    [InlineData("2026-12-10", 1.999, "Food", "Lunch", "Amount")]
    [InlineData("2026-12-10", 5, "Snacks", "Lunch", "Category")]
    [InlineData("2026-12-10", 5, "Food", "", "Description")]
    [InlineData("2027-01-20", 5, "Food", "Lunch", "Date")]     // the tests' "today" is 2026-12-15
    [InlineData("1999-12-31", 5, "Food", "Lunch", "Date")]
    public async Task Bad_expenses_are_refused_with_the_field_named(
        string date, decimal amount, string category, string description, string field)
    {
        var client = await app.SignedInAsync($"bad-{Guid.NewGuid():N}@example.com");

        var response = await client.PostAsJsonAsync("/api/expenses", new { date, amount, category, description }, _ct);

        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await response.Content.ReadFromJsonAsync<ValidationProblemDetails>(_ct);
        Assert.Contains(field, problem!.Errors.Keys);
    }

    [Fact]
    public async Task Nobody_can_see_change_or_delete_someone_elses_expense()
    {
        var owner = await app.SignedInAsync("owner@example.com");
        var other = await app.SignedInAsync("other@example.com");
        var expense = (await (await owner.PostAsJsonAsync("/api/expenses", Lunch(), _ct))
            .Content.ReadFromJsonAsync<ExpenseView>(_ct))!;
        string url = $"/api/expenses/{expense.Id}";

        Assert.Equal(HttpStatusCode.NotFound, (await other.GetAsync(url, _ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await other.PutAsJsonAsync(url, Lunch("2026-12-01"), _ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await other.DeleteAsync(url, _ct)).StatusCode);
        Assert.Empty((await other.GetFromJsonAsync<List<ExpenseView>>("/api/expenses?month=2026-12", _ct))!);

        // ...and it's all still there for its owner.
        var mine = await owner.GetFromJsonAsync<ExpenseView>(url, _ct);
        Assert.Equal(new DateOnly(2026, 12, 10), mine!.Date);
    }

    [Fact]
    public async Task The_owner_can_change_and_delete_an_expense()
    {
        var client = await app.SignedInAsync("changer@example.com");
        var expense = (await (await client.PostAsJsonAsync("/api/expenses", Lunch(), _ct))
            .Content.ReadFromJsonAsync<ExpenseView>(_ct))!;
        string url = $"/api/expenses/{expense.Id}";

        var update = await client.PutAsJsonAsync(url,
            new { date = "2026-12-11", amount = 14.20m, category = "Food", description = "  Lunch with Sam  " }, _ct);
        Assert.Equal(HttpStatusCode.NoContent, update.StatusCode);
        Assert.Equal(new ExpenseView(expense.Id, new DateOnly(2026, 12, 11), 14.20m, "Food", "Lunch with Sam"),
                     await client.GetFromJsonAsync<ExpenseView>(url, _ct));

        Assert.Equal(HttpStatusCode.NoContent, (await client.DeleteAsync(url, _ct)).StatusCode);
        var gone = await client.GetAsync(url, _ct);
        Assert.Equal(HttpStatusCode.NotFound, gone.StatusCode);
        Assert.Equal("application/problem+json", gone.Content.Headers.ContentType!.MediaType);
    }

    [Theory]
    [InlineData("december")]
    [InlineData("2026-13")]
    [InlineData("1999-12")]
    public async Task A_bad_month_is_a_400(string month)
    {
        var client = await app.SignedInAsync($"month-{Guid.NewGuid():N}@example.com");
        var response = await client.GetAsync($"/api/expenses?month={month}", _ct);
        Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
        var problem = await response.Content.ReadFromJsonAsync<ValidationProblemDetails>(_ct);
        Assert.Contains("month", problem!.Errors.Keys);
    }
}
```

`ExpenseApi.Tests/ReportTests.cs`:

```csharp
// ReportTests.cs
using System.Net.Http.Json;

namespace ExpenseApi.Tests;

public sealed class ReportTests(ExpensesApp app) : IClassFixture<ExpensesApp>
{
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public sealed record MonthTotal(string Month, decimal Total, int Count);
    public sealed record CategoryTotal(string Category, decimal Total, int Count);
    public sealed record CategoryReport(string Month, decimal Total, List<CategoryTotal> Categories);

    async Task<HttpClient> WithExpensesAsync(string email)
    {
        var client = await app.SignedInAsync(email);
        (string Date, decimal Amount, string Category)[] rows =
        [
            ("2026-10-03", 900.00m, "Housing"),
            ("2026-11-03", 900.00m, "Housing"),
            ("2026-11-14", 0.10m, "Food"),
            ("2026-11-15", 0.20m, "Food"),
            ("2026-12-01", 12.10m, "Food"),
            ("2026-12-02", 7.25m, "Food"),
            ("2026-12-03", 0.65m, "Food"),
            ("2026-12-05", 45.00m, "Transport"),
            ("2026-12-06", 45.00m, "Bills"),
            ("2025-12-24", 60.00m, "Fun"),        // last year: not in 2026's report
        ];
        foreach (var (date, amount, category) in rows)
            (await client.PostAsJsonAsync("/api/expenses",
                new { date, amount, category, description = $"{category} on {date}" }, _ct)).EnsureSuccessStatusCode();
        return client;
    }

    [Fact]
    public async Task Monthly_totals_cover_one_year_in_month_order()
    {
        var client = await WithExpensesAsync("months@example.com");

        var months = await client.GetFromJsonAsync<List<MonthTotal>>("/api/reports/months?year=2026", _ct);

        Assert.Equal(
            [new("2026-10", 900.00m, 1), new("2026-11", 900.30m, 3), new("2026-12", 110.00m, 5)],
            months);
    }

    [Fact]
    public async Task Category_totals_are_exact_biggest_first_ties_by_name()
    {
        var client = await WithExpensesAsync("categories@example.com");

        var report = await client.GetFromJsonAsync<CategoryReport>("/api/reports/categories?month=2026-12", _ct);

        Assert.Equal("2026-12", report!.Month);
        Assert.Equal(110.00m, report.Total);
        Assert.Equal(
            [new("Bills", 45.00m, 1), new("Transport", 45.00m, 1), new("Food", 20.00m, 3)],
            report.Categories);
    }

    [Fact]
    public async Task No_month_means_this_month()
    {
        var client = await WithExpensesAsync("this-month@example.com");
        var report = await client.GetFromJsonAsync<CategoryReport>("/api/reports/categories", _ct);
        Assert.Equal("2026-12", report!.Month);     // the tests' clock says 15 December 2026
    }

    [Fact]
    public async Task Reports_only_count_your_own_expenses()
    {
        await WithExpensesAsync("busy@example.com");
        var newcomer = await app.SignedInAsync("newcomer@example.com");

        Assert.Empty((await newcomer.GetFromJsonAsync<List<MonthTotal>>("/api/reports/months?year=2026", _ct))!);
        var report = await newcomer.GetFromJsonAsync<CategoryReport>("/api/reports/categories?month=2026-12", _ct);
        Assert.Equal(0m, report!.Total);
        Assert.Empty(report.Categories);
    }
}
```

The sums are chosen to catch floating point: `12.10 + 7.25 + 0.65` must be exactly `20.00`, and `900.00 + 0.10 + 0.20` exactly `900.30`.

The first run (trimmed):

```text
failed ExpenseApi.Tests.ReportTests.Category_totals_are_exact_biggest_first_ties_by_name
failed ExpenseApi.Tests.ReportTests.Reports_only_count_your_own_expenses
failed ExpenseApi.Tests.ReportTests.No_month_means_this_month
  System.InvalidOperationException: The LINQ expression '...
            .OrderByDescending(e1 => e1.Total)' could not be translated.
failed ExpenseApi.Tests.AccountTests.A_browser_signs_in_with_a_cookie_that_scripts_cannot_read
  Expected: OK
  Actual:   Unauthorized
  total: 24
  succeeded: 20
```

Three report tests found the LINQ problem described above. The cookie test found a problem with the test itself: the cookie expired at 20:00 on 15 December, eight hours after the app's fake "now", and the test client's cookie jar, which uses the real clock, threw it away as already expired. The app was right. The test now sends the cookie itself.

After the fixes:

```text
$ docker compose up -d db
$ dotnet test
Running tests from /Users/you/code/expenses/ExpenseApi.Tests/bin/Debug/net10.0/ExpenseApi.Tests.dll (net10.0|x64)
Test run summary: Passed!
  total: 24
  failed: 0
  succeeded: 24
  skipped: 0
  duration: 6s 032ms
```

To check the tests can fail, four bugs were put in one at a time: no owner check when reading one expense, no `AddValidation()`, no `SameSite=Strict`, and no owner check in the category report. Each made at least one test fail.

## Deploying

The `Dockerfile`, `Caddyfile`, `compose.override.yaml` and `make-secrets.sh` are the ones from A20 with the names changed. `compose.yaml`:

```yaml
# compose.yaml: the Expense Tracker, its database, and a reverse proxy in front.
name: expenses

services:
  db:
    image: postgres:18
    environment:
      POSTGRES_DB: expenses
      POSTGRES_USER: expenses
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets: [db_password]
    volumes:
      - dbdata:/var/lib/postgresql          # the data outlives the container
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U expenses -d expenses"]
      interval: 5s
      timeout: 3s
      retries: 10
    restart: unless-stopped

  # Runs once: applies migrations, then exits.
  migrate:
    build: ./ExpenseApi
    image: expenses-api:1.0
    command: ["--migrate"]
    environment: &api-env
      ConnectionStrings__Expenses: "Host=db;Database=expenses;Username=expenses"
    secrets: &api-secrets
      - source: db_password
        target: Db__Password                # read as the setting Db:Password
    depends_on:
      db: { condition: service_healthy }

  api:
    image: expenses-api:1.0
    environment: *api-env
    secrets: *api-secrets
    depends_on:
      migrate: { condition: service_completed_successfully }
    healthcheck:
      test: ["CMD", "dotnet", "/app/ExpenseApi.dll", "--health"]
      interval: 10s
      timeout: 5s
      retries: 3
      start_period: 10s
    restart: unless-stopped
    # No "ports": only the proxy can reach the API.

  proxy:
    image: caddy:2
    ports:
      - "127.0.0.1:8080:80"
      - "127.0.0.1:8443:443"
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro
      - caddydata:/data                     # certificates
    depends_on:
      api: { condition: service_healthy }
    restart: unless-stopped

secrets:
  db_password:
    file: ./secrets/db_password.txt

volumes:
  dbdata:
  caddydata:
```

```bash
cd /Users/you/code/expenses
./make-secrets.sh
docker compose up -d --build
```

The front end is in the API's `wwwroot`, so it's in the same image: one thing to build, version and deploy. Driven in Chrome at `https://localhost:8443`, through Caddy:

- A 5-character password got "Passwords must be at least 15 characters." from the API.
- An amount of 0 got "Amount must be more than 0 and at most 1,000,000."
- After eight expenses, the totals were as shown at the top: 1120.63 for December, 1012.40 for November.
- Reloading the page kept the sign-in. The cookie was `HttpOnly`, `Secure` and `SameSite=Strict`, and `document.cookie` was empty: scripts can't see it.
- After signing out and reloading, the sign-in form showed.

## Practice

**1. Export to CSV.** Add `GET /api/expenses/export.csv?month=2026-12`, which downloads the month as `expenses-2026-12.csv`. Make sure a description like `=HYPERLINK("http://example.com")` can't run as a formula when the file is opened in a spreadsheet.

:::hint
Spreadsheets treat a cell starting with `=`, `+`, `-` or `@` as a formula. Putting `'` in front makes it text. Fields with commas, quotes or line breaks go in double quotes, with `"` written as `""`. `Results.File(bytes, "text/csv", fileDownloadName: ...)` sets the download name.
:::

:::solution
```csharp
// excerpt: ExpenseApi/Program.cs
// Practice 1: this month as a CSV file.
expenses.MapGet("/export.csv", async (string? month, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
{
    if (!Month.TryParse(month, clock, out var first)) return Month.Invalid();
    var rows = await db.Expenses
        .Where(e => e.OwnerId == user.Id() && e.Date >= first && e.Date < first.AddMonths(1))
        .OrderBy(e => e.Date).ThenBy(e => e.Id)
        .ToListAsync();
    var csv = new System.Text.StringBuilder("Date,Category,Description,Amount\r\n");
    foreach (var e in rows)
        csv.Append($"{e.Date:yyyy-MM-dd},{Csv.Field(e.Category)},{Csv.Field(e.Description)},{e.Amount.ToString(CultureInfo.InvariantCulture)}\r\n");
    return Results.File(System.Text.Encoding.UTF8.GetBytes(csv.ToString()), "text/csv",
                        fileDownloadName: $"expenses-{first:yyyy-MM}.csv");
});

static class Csv
{
    /// <summary>One CSV field: quoted if needed, and never something a spreadsheet would run.</summary>
    public static string Field(string value)
    {
        // A field starting with = + - @ (or tab or CR) is a formula to Excel and its friends.
        if (value.Length > 0 && "=+-@\t\r".Contains(value[0])) value = "'" + value;
        return value.IndexOfAny([',', '"', '\r', '\n']) >= 0 ? $"\"{value.Replace("\"", "\"\"")}\"" : value;
    }
}
```

```csharp
// excerpt: ExpenseApi.Tests/PracticeTests.cs
    [Fact]
    public async Task The_CSV_export_is_safe_to_open_in_a_spreadsheet()
    {
        var client = await app.SignedInAsync("csv@example.com");
        foreach (var (date, description) in new[] { ("2026-12-02", "Coffee, large"), ("2026-12-01", "=HYPERLINK(\"http://example.com\")"), ("2026-12-03", "Said \"hi\"") })
            (await client.PostAsJsonAsync("/api/expenses", new { date, amount = 3.5m, category = "Food", description }, _ct)).EnsureSuccessStatusCode();

        var response = await client.GetAsync("/api/expenses/export.csv?month=2026-12", _ct);

        Assert.Equal("text/csv", response.Content.Headers.ContentType!.MediaType);
        Assert.Equal("expenses-2026-12.csv", response.Content.Headers.ContentDisposition!.FileName);
        Assert.Equal(
            "Date,Category,Description,Amount\r\n" +
            "2026-12-01,Food,\"'=HYPERLINK(\"\"http://example.com\"\")\",3.50\r\n" +
            "2026-12-02,Food,\"Coffee, large\",3.50\r\n" +
            "2026-12-03,Food,\"Said \"\"hi\"\"\",3.50\r\n",
            await response.Content.ReadAsStringAsync(_ct));
    }
```

Amounts use `CultureInfo.InvariantCulture`, so `3.50` never becomes `3,50` (which would split into two columns) on a server set to another language.
:::

**2. Cookie or token?** Why does the front end sign in with a cookie, while the tests (and a mobile app) use bearer tokens?

:::answer
In a browser, an `HttpOnly` cookie can't be read by scripts, so a script injected into the page couldn't steal it; a token has to be stored somewhere scripts can read. `SameSite=Strict` and JSON-only endpoints stop other sites from using the cookie. Outside a browser there are no other sites and no injected scripts, and a token in a header is simpler to send, so tests and apps use tokens. Identity's `/login` does both.
:::

**3. Delete my account.** Add `DELETE /api/account`, which deletes the signed-in user, all their expenses, and signs them out. Test that the expenses are gone and the old password no longer works.

:::hint
`UserManager<IdentityUser>.GetUserAsync(user)` finds the account and `DeleteAsync` deletes it. The foreign key's `OnDelete(Cascade)` takes care of the expenses.
:::

:::solution
```csharp
// excerpt: ExpenseApi/Program.cs
// Practice 3: delete my account, and with it every expense (the foreign key cascades).
api.MapDelete("/account", async (ClaimsPrincipal user, UserManager<IdentityUser> users,
                                 SignInManager<IdentityUser> signIn, ILogger<Program> log) =>
{
    var account = await users.GetUserAsync(user);
    if (account is null) return Results.NotFound();
    var result = await users.DeleteAsync(account);
    if (!result.Succeeded) return Results.Problem("The account could not be deleted.");
    await signIn.SignOutAsync();
    log.LogInformation("User {UserId} deleted their account", account.Id);
    return Results.NoContent();
});
```

```csharp
// excerpt: ExpenseApi.Tests/PracticeTests.cs
    [Fact]
    public async Task Deleting_an_account_deletes_its_expenses_and_its_sign_in()
    {
        var client = await app.SignedInAsync("leaving@example.com");
        (await client.PostAsJsonAsync("/api/expenses", new { date = "2026-12-01", amount = 9m, category = "Fun", description = "Film" }, _ct)).EnsureSuccessStatusCode();

        Assert.Equal(HttpStatusCode.NoContent, (await client.DeleteAsync("/api/account", _ct)).StatusCode);

        using var scope = app.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<AppDb>();
        Assert.False(await db.Users.AnyAsync(u => u.Email == "leaving@example.com", _ct));
        Assert.False(await db.Expenses.AnyAsync(e => e.Description == "Film", _ct));
        var login = await app.CreateClient().PostAsJsonAsync("/api/account/login",
            new { email = "leaving@example.com", password = "correct horse battery" }, _ct);
        Assert.Equal(HttpStatusCode.Unauthorized, login.StatusCode);
    }
```

With both practices, all 26 tests pass.
:::

## Project: Expense Tracker

> [!PROJECT]
> Build the Expense Tracker:
> 1. The design first: endpoints, who may call them, and what each answers.
> 2. The data model, with `decimal` money, `DateOnly` dates and an owner on every expense.
> 3. Accounts with Identity's API endpoints; cookie sign-in for the browser.
> 4. Validation with field errors, ProblemDetails for every error, and logs without personal data.
> 5. Month and category reports computed by the database.
> 6. A front end served by the API, with a content security policy and no `innerHTML` for user data.
> 7. Integration tests on PostgreSQL, including "nobody can touch someone else's expenses".
> 8. Deployment with Compose and Caddy, as in A20.

:::hint
Build it in the order of the list, and write the tests for each step as you go. "Nobody can see someone else's expense" is the most important test in the project: write it before the endpoints it tests.
:::

:::solution Project solution
Everything is shown above. The `Dockerfile`, `.dockerignore`, `HealthProbe.cs`, `appsettings.Production.json`, `Caddyfile`, `compose.override.yaml` and `make-secrets.sh` are A20's, with `LibraryApi` and `library` renamed. `README.md`:

```markdown
# Expense Tracker

An API with accounts, validation and reports, and a JavaScript front end, served together.

## Run everything (as on a server)

    ./make-secrets.sh          # once: creates secrets/db_password.txt
    docker compose up -d --build

Then open https://localhost:8443 (your browser will warn about Caddy's local certificate).

## Develop and test

    docker compose up -d db
    dotnet test                # each test class gets its own database
    cd ExpenseApi
    dotnet user-secrets set Db:Password "$(cat ../secrets/db_password.txt)"
    dotnet run                 # http://localhost:5190
```
:::

> [!CHALLENGE]
> Add monthly **budgets**: each user sets an amount per category (a new table, with a unique index on user and category), the category report shows spent against budget, and the front end colours a category over budget (`<meter>` has `high` and `optimum` for this). Then add editing to the front end, using the `PUT` endpoint, and rate limiting on `/api/account/login` (A12).

## Quick reference

| You want | Write |
|---|---|
| Ready-made account endpoints | `AddIdentityApiEndpoints<IdentityUser>(options)`, `MapGroup("/api/account").MapIdentityApi<IdentityUser>()` |
| Identity's tables in your database | `class AppDb : IdentityDbContext<IdentityUser>` and `base.OnModelCreating(model)` |
| Browser sign-in | `POST /login?useCookies=true`; `ConfigureApplicationCookie(o => o.Cookie.SameSite = SameSiteMode.Strict)` |
| The signed-in user's id | `user.FindFirstValue(ClaimTypes.NameIdentifier)` |
| Exact money | `decimal`, with `HasPrecision(10, 2)` |
| Group in the database | `.GroupBy(...).Select(g => new { g.Key, Total = g.Sum(...) })`, then sort, then map to records |
| Change or delete only your own | `.Where(e => e.Id == id && e.OwnerId == me).ExecuteUpdateAsync(...)` |
| Serve a front end | files in `wwwroot`, `UseDefaultFiles()`, `UseStaticFiles()` |
| Only your own scripts may run | `Content-Security-Policy: default-src 'self'` |
| User text in the page | `element.textContent = text` |
| Tests on PostgreSQL | a new database name per factory, `Migrate()` in `CreateHost`, `EnsureDeletedAsync()` in `DisposeAsync` |

## Self-check

**1.** Why does every expense query include `e.OwnerId == user.Id()`, even for `GET /api/expenses/{id}`, where the id is already unique?

:::answer
Because the id comes from the request, and anyone can send any id. Without the owner in the query, any signed-in user could read, change or delete anyone's expense by trying ids. With it, someone else's expense simply isn't found.
:::

**2.** Why `decimal` for amounts and not `double`?

:::answer
`double` is binary floating point, which can't represent most decimal fractions exactly: `0.1 + 0.2` gives `0.30000000000000004`. Sums of many amounts drift. `decimal` stores decimal digits exactly, and PostgreSQL's `numeric(10,2)` does too.
:::

**3.** What three things stop another website from adding expenses with your sign-in?

:::answer
The cookie is `SameSite=Strict`, so the browser doesn't send it with requests that start on another site. The API only accepts JSON, which a plain HTML form can't send. And a script on another site can't send JSON here without a CORS permission the API doesn't give.
:::

**4.** A description is `<script>alert(1)</script>`. What stops it running in the page?

:::answer
The front end puts descriptions in the page with `textContent`, so they're shown as text and never read as HTML. Even if a mistake let HTML in, the content security policy (`default-src 'self'`, with no `'unsafe-inline'`) stops inline scripts and event handlers from running.
:::

**5.** Why do these tests use PostgreSQL rather than SQLite in memory?

:::answer
Because the app runs on PostgreSQL. Databases differ in what SQL they accept, how they compare text, how they store dates and numbers, and which LINQ queries EF Core can translate for them. A test on a different database can pass while the real one fails.
:::
