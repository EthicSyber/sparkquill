---
title: "A11: Authentication"
group: "Part 3: Identity and security"
summary: Cookies vs tokens, ASP.NET Core Identity, JWT bearer authentication, password hashing, and external logins at a glance.
decks: [http-status-codes]
---
## What you'll learn

- Authentication versus authorization, and how ASP.NET Core's pipeline handles both
- Cookies versus tokens, and which fits which kind of app
- Password storage: hashing, salts, slow hashes, and sensible password rules
- ASP.NET Core Identity: users, password hashing and lockout without writing them yourself
- JWT bearer tokens: what's inside one, how they're signed, and how to validate them
- Refresh tokens, rotation and reuse detection
- External logins (Microsoft, Google, GitHub) at a glance

## Who are you, and what may you do?

Two questions, two words that are easy to mix up:

- **Authentication** (authN): *who are you?* Checking a password, a token or a cookie, and turning it into a **user** (a `ClaimsPrincipal`).
- **Authorization** (authZ): *what may you do?* Deciding whether that user can call this endpoint or touch this record. That's A12.

The HTTP status codes follow the same split: **401 Unauthorized** really means "unauthenticated: I don't know who you are", and **403 Forbidden** means "I know who you are, and the answer is no".

In ASP.NET Core, two middlewares do the work:

```csharp
app.UseAuthentication();   // reads the cookie or token, sets HttpContext.User
app.UseAuthorization();    // checks endpoint requirements such as RequireAuthorization()
```

The user is a set of **claims**: name/value statements such as `sub = 35cee842-...` (subject: the user id), `email = ada@example.com` or `role = admin`. Endpoints read them from the `ClaimsPrincipal`:

```csharp
app.MapGet("/me", (ClaimsPrincipal user) => user.FindFirstValue("email")).RequireAuthorization();
```

## Cookies or tokens?

After a successful login, the server has to recognise the user on every later request. There are two common ways:

| | Cookie authentication | Bearer tokens (JWT) |
|---|---|---|
| How it travels | the browser sends a cookie automatically | the client adds `Authorization: Bearer <token>` |
| Best for | server-rendered sites, and SPAs on the same domain | APIs called by mobile apps, other servers, CLIs |
| Logout | delete the cookie; revoke server-side | the token stays valid until it expires |
| Main risk | CSRF (the browser sends it for any site's request) | theft: anyone holding the token is you |
| Protect with | `HttpOnly`, `Secure`, `SameSite`, antiforgery tokens | short lifetimes, HTTPS, never in `localStorage` if you can avoid it |

For a browser app talking to its own back end, a secure `HttpOnly` cookie is usually the safer choice: JavaScript (and so an XSS attack) can't read it. Tokens shine when the client isn't a browser. This module builds an API for any client, so it uses JWTs; A13 returns to cookies, CSRF and XSS.

## Storing passwords

Never store a password. Store a **hash**: a one-way function of it, so the database can check a login without being able to reveal the password, even to you or to someone who steals the database.

Not just any hash:

- **Salted**: a random value per user is mixed in, so two people with the same password get different hashes, and precomputed "rainbow tables" are useless.
- **Slow**: SHA-256 is designed to be fast, so an attacker with a GPU can try billions of guesses a second. Password hashes (PBKDF2, bcrypt, scrypt, Argon2) are deliberately slow and tunable.

ASP.NET Core Identity's `PasswordHasher` uses PBKDF2 with HMAC-SHA512, a 128-bit salt and 100,000 iterations (in .NET 7 and later), and stores the settings with each hash so they can be raised later: a user's hash is upgraded the next time they log in.

> [!TIP]
> Current guidance (NIST SP 800-63B) is: require **length** (at least 8, better 12 or more), allow long passphrases and every character, check new passwords against lists of breached passwords, and **don't** force symbol/digit/uppercase rules or regular changes. Those rules produce `Password1!` and sticky notes. The project sets Identity up this way.

## ASP.NET Core Identity

**Identity** is the built-in membership system: it stores users (in EF Core, by default), hashes passwords, validates them, locks accounts after repeated failures, and handles email confirmation, password resets, two-factor authentication and roles. You get the tables by deriving your context from `IdentityDbContext`:

```csharp
public sealed class AppDb(DbContextOptions<AppDb> options) : IdentityDbContext<IdentityUser>(options)
{
    public DbSet<Book> Books => Set<Book>();
}
```

An API that issues its own tokens only needs the core services, without cookies or UI pages:

```csharp
builder.Services.AddIdentityCore<IdentityUser>(o =>
    {
        o.User.RequireUniqueEmail = true;
        o.Password.RequiredLength = 12;
        o.Lockout.MaxFailedAccessAttempts = 5;
        o.Lockout.DefaultLockoutTimeSpan = TimeSpan.FromMinutes(15);
    })
    .AddEntityFrameworkStores<AppDb>();
```

`UserManager<IdentityUser>` then does the work: `CreateAsync(user, password)` validates and hashes, `CheckPasswordAsync` verifies, and `AccessFailedAsync` and `IsLockedOutAsync` drive lockout.

> [!NOTE]
> For a quick start, `builder.Services.AddIdentityApiEndpoints<IdentityUser>()` plus `app.MapIdentityApi<IdentityUser>()` gives you ready-made `/register`, `/login`, `/refresh` and more, with Identity's own (non-JWT) bearer tokens or cookies. Building the endpoints yourself, as below, shows what's going on inside, and is what you need when other services must validate your tokens.

## JSON Web Tokens

A **JWT** (say "jot") is three Base64URL-encoded parts joined by dots: `header.payload.signature`. Decoding the token from the project's login gives:

```json
{"alg": "HS256", "typ": "JWT"}
```

```json
{
  "aud": "books-api",
  "iss": "books-api",
  "exp": 1797828388,
  "nbf": 1797827488,
  "sub": "35cee842-cc18-41e9-9503-6a1857b05a3a",
  "email": "ada@example.com",
  "jti": "72860bdf-f055-4ba8-ab05-75ebbf9de721",
  "iat": 1797827488
}
```

The payload's claims say who the token is for (`sub`, `email`), who issued it (`iss`) and for whom (`aud`), and when it's valid (`nbf`, `exp`, as Unix seconds). The **signature** is an HMAC-SHA256 of the first two parts with a secret key only the server knows.

> [!WARNING]
> A JWT is **signed, not encrypted**. Anyone can decode the payload (paste one into a decoder and see), so never put secrets or personal data in it beyond what's needed. The signature only proves nobody changed it.

What the signature buys you: change one character of the payload, here swapping in `admin@example.com`, and the server rejects it, because only the key holder could have produced a matching signature:

```text
$ curl -s -i localhost:5000/me -H "Authorization: Bearer $FORGED" | grep -iE '^HTTP|www-auth'
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="invalid_token", error_description="The signature key was not found"
```

("The signature key was not found" means no key the server trusts produced that signature.) Validation is configured once, and every part matters:

```csharp
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.MapInboundClaims = false;                  // keep "sub" as "sub", not a long URI
        o.TokenValidationParameters = new TokenValidationParameters
        {
            ValidIssuer = jwt.Issuer,
            ValidAudience = jwt.Audience,
            IssuerSigningKey = jwt.SigningKey(),
            ValidAlgorithms = [SecurityAlgorithms.HmacSha256],   // refuse "none" and surprises
            ClockSkew = TimeSpan.FromSeconds(30),                // the default is 5 minutes
        };
    });
```

> [!PITFALL]
> The signing key is the keys to the kingdom: with it, anyone can mint a token for any user. Keep it out of `appsettings.json` and source control. Use `dotnet user-secrets` on your machine and a secret store (Azure Key Vault, AWS Secrets Manager, environment variables from your host) in production. For HS256, use at least 32 random bytes. When several services must check tokens, prefer an asymmetric algorithm (RS256 or ES256): only the issuer has the private key, and everyone else verifies with the public one.

## Token lifetime and refresh tokens

A JWT can't be revoked: the server checks the signature and the expiry, not a database. If one is stolen, it works until `exp`. So access tokens should be **short-lived**, 5 to 15 minutes.

Logging in every 15 minutes would be awful, so the login also returns a **refresh token**: a long random string, valid for days, that can be swapped for a new pair at `/auth/refresh`. Unlike the JWT it's checked against the database, so it *can* be revoked. The project hardens it in three ways:

1. **Stored hashed.** The database keeps a SHA-256 of the token (fine here: the token is 256 random bits, not a guessable password). A leaked database can't be used to log in.
2. **Rotation.** Each refresh token works once; using it returns a new one.
3. **Reuse detection.** If an already-used token comes back, someone has a copy: maybe the real user, maybe a thief. The server can't tell which, so it revokes all of that user's refresh tokens and everyone has to log in again.

## External logins

"Sign in with Microsoft/Google/GitHub" uses **OpenID Connect** (built on OAuth 2.0): your app redirects the user to the provider, they log in there, and the provider sends back a signed token that says who they are. You never see their password, and they get the provider's two-factor authentication for free.

```csharp
builder.Services.AddAuthentication()
    .AddMicrosoftAccount(o => { o.ClientId = "..."; o.ClientSecret = "..."; })
    .AddGoogle(o => { o.ClientId = "..."; o.ClientSecret = "..."; });
```

For an organisation's apps, a central identity provider (Microsoft Entra ID, Auth0, Keycloak, Duende IdentityServer) issues the tokens, and your API only validates them with `AddJwtBearer(o => o.Authority = "https://login.example.com/")`, which downloads the provider's public keys automatically. Running your own login system is real work; when you can, let a specialist do it.

## Practice

**1.** An endpoint should return 401 for some failures and 403 for others. Which is which?

:::answer
401 when the request has no valid credentials: no token, an expired one, or a bad signature. 403 when the credentials are fine but this user isn't allowed: a logged-in user trying to delete someone else's data, or a non-admin calling an admin endpoint.
:::

**2.** Write the endpoint that returns the current user's id and the time left on their token.

:::solution
```csharp
app.MapGet("/me/token", (ClaimsPrincipal user, TimeProvider clock) =>
{
    var expires = DateTimeOffset.FromUnixTimeSeconds(long.Parse(user.FindFirstValue("exp")!));
    return new { Id = user.FindFirstValue("sub"), Left = expires - clock.GetUtcNow() };
}).RequireAuthorization();
```

`RequireAuthorization()` guarantees the user is authenticated, so the claims exist. With `MapInboundClaims = false` they keep their JWT names.
:::

**3.** Your colleague stores JWTs in the browser's `localStorage` and puts the user's role and home address in the payload. What would you change?

:::answer
Take the address out: the payload is readable by anyone who sees the token, and it's not needed to authenticate. Keep only identifiers and what authorization needs. For a browser app, prefer an `HttpOnly`, `Secure`, `SameSite` cookie (from the same back end) over `localStorage`, which any script on the page, including an injected one, can read.
:::

## Project: Secure the Books API

> [!PROJECT]
> Build a Books API where anyone can read and only logged-in users can write:
> 1. Identity with EF Core and SQLite: unique emails, passwords of at least 12 characters with no composition rules, lockout after 5 failures for 15 minutes.
> 2. `POST /auth/register` returns `201`, or `400` with Identity's errors.
> 3. `POST /auth/login` returns a 15-minute JWT and a refresh token; every failure returns the same `401`, and the log says why.
> 4. `POST /auth/refresh` with rotation and reuse detection.
> 5. `GET /books` is public; `POST /books` and `DELETE /books/{id}` require a token, and a new book records who added it. `GET /me` shows the caller's claims.
> 6. The signing key comes from configuration and the app refuses to start without a strong one.

:::hint
`books.MapGroup("").RequireAuthorization()` makes a sub-group with the same prefix, so you can protect the writing endpoints in one place and leave `GET` public.
:::

:::hint
Create the access token with `JsonWebTokenHandler.CreateToken(new SecurityTokenDescriptor { ... })`, and the refresh token with `RandomNumberGenerator.GetBytes(32)`. Never use `Random` for anything security-related.
:::

:::solution Project solution
Create the project and add the packages:

```bash
dotnet new web -n BooksApi
cd BooksApi
dotnet add package Microsoft.EntityFrameworkCore.Sqlite
dotnet add package Microsoft.EntityFrameworkCore.Design
dotnet add package Microsoft.AspNetCore.Identity.EntityFrameworkCore
dotnet add package Microsoft.AspNetCore.Authentication.JwtBearer
dotnet user-secrets init
dotnet user-secrets set "Jwt:Key" "$(openssl rand -base64 48)"
```

> [!NOTE]
> When this lesson was written, the JWT packages pulled in an older `Microsoft.Bcl.Cryptography` with a published security advisory, and `dotnet build` warned `NU1903`. Check with `dotnet list package --vulnerable --include-transitive`, and if it lists something, reference the fixed version directly (`dotnet add package Microsoft.Bcl.Cryptography`), which overrides the transitive one.

```csharp
// Data.cs
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;

public sealed class Book
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public required string Author { get; set; }
    public int Year { get; set; }
    public string? AddedBy { get; set; }                     // user id of whoever added it
}

/// <summary>A long-lived token that can be swapped for a new access token, once.</summary>
public sealed class RefreshToken
{
    public int Id { get; set; }
    public required string UserId { get; set; }
    public required string TokenHash { get; set; }           // never store the token itself
    public DateTime ExpiresAt { get; set; }
    public DateTime? UsedAt { get; set; }
}

// IdentityDbContext adds the AspNetUsers, AspNetRoles, ... tables.
public sealed class AppDb(DbContextOptions<AppDb> options) : IdentityDbContext<IdentityUser>(options)
{
    public DbSet<Book> Books => Set<Book>();
    public DbSet<RefreshToken> RefreshTokens => Set<RefreshToken>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        base.OnModelCreating(model);                          // Identity's own configuration first
        model.Entity<Book>(b =>
        {
            b.Property(x => x.Title).HasMaxLength(200);
            b.Property(x => x.Author).HasMaxLength(120);
        });
        model.Entity<RefreshToken>().HasIndex(t => t.TokenHash).IsUnique();
    }
}
```

```csharp
// Tokens.cs
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using Microsoft.AspNetCore.Identity;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

public sealed class JwtOptions
{
    public string Issuer { get; set; } = "books-api";
    public string Audience { get; set; } = "books-api";
    public string Key { get; set; } = "";                     // at least 32 bytes; from user secrets or a vault
    public int AccessMinutes { get; set; } = 15;
    public int RefreshDays { get; set; } = 14;

    public SymmetricSecurityKey SigningKey() => new(Encoding.UTF8.GetBytes(Key));
}

public sealed record TokenPair(string AccessToken, int ExpiresIn, string RefreshToken);

public sealed class TokenService(JwtOptions options, AppDb db, TimeProvider clock)
{
    public async Task<TokenPair> IssueAsync(IdentityUser user)
    {
        var now = clock.GetUtcNow().UtcDateTime;
        Claim[] claims =
        [
            new(JwtRegisteredClaimNames.Sub, user.Id),
            new(JwtRegisteredClaimNames.Email, user.Email!),
            new(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString()),
        ];
        string accessToken = new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Issuer = options.Issuer,
            Audience = options.Audience,
            Subject = new ClaimsIdentity(claims),
            NotBefore = now,
            Expires = now.AddMinutes(options.AccessMinutes),
            SigningCredentials = new SigningCredentials(options.SigningKey(), SecurityAlgorithms.HmacSha256),
        });

        string refresh = Convert.ToBase64String(RandomNumberGenerator.GetBytes(32));   // 256 random bits
        db.RefreshTokens.Add(new RefreshToken
        {
            UserId = user.Id,
            TokenHash = Hash(refresh),
            ExpiresAt = now.AddDays(options.RefreshDays),
        });
        await db.SaveChangesAsync();

        return new TokenPair(accessToken, options.AccessMinutes * 60, refresh);
    }

    /// <summary>Swaps a refresh token for a new pair. Each refresh token works once.</summary>
    public async Task<(string? UserId, bool Reused)> RedeemAsync(string refreshToken)
    {
        var now = clock.GetUtcNow().UtcDateTime;
        string hash = Hash(refreshToken);
        var stored = db.RefreshTokens.SingleOrDefault(t => t.TokenHash == hash);
        if (stored is null || stored.ExpiresAt <= now) return (null, false);
        if (stored.UsedAt is not null)
        {
            // Someone is replaying an old token: maybe it was stolen. Log the user out everywhere.
            var all = db.RefreshTokens.Where(t => t.UserId == stored.UserId && t.UsedAt == null);
            foreach (var t in all) t.UsedAt = now;
            await db.SaveChangesAsync();
            return (null, true);
        }
        stored.UsedAt = now;
        await db.SaveChangesAsync();
        return (stored.UserId, false);
    }

    static string Hash(string token) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(token)));
}
```

```csharp
// Program.cs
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
write.MapDelete("/{id:int}", async (int id, AppDb db) =>
    await db.Books.Where(b => b.Id == id).ExecuteDeleteAsync() == 1 ? Results.NoContent() : Results.NotFound());

app.Run();

static IResult BadLogin() =>
    Results.Problem(statusCode: 401, title: "Invalid email or password");   // same answer for every failure

public sealed record Credentials(string Email, string Password);
public sealed record RefreshRequest(string RefreshToken);
public sealed record BookInput(string Title, string Author, int Year);
```

`appsettings.json` (no key in it):

```json
{
  "ConnectionStrings": { "Books": "Data Source=books.db" },
  "Jwt": { "Issuer": "books-api", "Audience": "books-api", "AccessMinutes": 15, "RefreshDays": 14 },
  "Logging": { "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning", "Microsoft.EntityFrameworkCore": "Warning" } },
  "AllowedHosts": "*"
}
```

Create the migration (Identity's tables included) and run:

```bash
dotnet ef migrations add InitialCreate
dotnet run
```

The whole flow, with `curl` (the requests are shortened to their names; each is a `POST` with a JSON body, or a `GET` with `-H "Authorization: Bearer $TOKEN"`):

```text
$ register short password
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"PasswordTooShort":["Passwords must be at least 12 characters."]},"traceId":"00-4ace201f7e9c8454cc7c52d19337f02d-870993582958793f-00"}
$ register
{"id":"35cee842-cc18-41e9-9503-6a1857b05a3a","email":"ada@example.com"}
$ register dup
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"DuplicateUserName":["Username 'ada@example.com' is already taken."],"DuplicateEmail":["Email 'ada@example.com' is already taken."]},"traceId":"00-1ae20fba71de207009b478d3913e414d-a797496a6286e9ad-00"}
$ post anon
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
$ login
{"accessToken":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ...","expiresIn":900,"refreshToken":"boAMtBZxD+RwhK05XL8SePyr8tCzr1OAT9+NSwRS6DI="}
$ me
{"id":"35cee842-cc18-41e9-9503-6a1857b05a3a","email":"ada@example.com","expires":"2026-12-21T04:46:28+00:00"}
$ post
{"id":1,"title":"Notes on the Analytical Engine","addedBy":"35cee842-cc18-41e9-9503-6a1857b05a3a"}
$ tampered
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer error="invalid_token", error_description="The signature key was not found"
$ refresh
{"accessToken":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ...","expiresIn":900,"refreshToken":"..."}
$ refresh reuse
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Invalid refresh token","status":401,"traceId":"00-0b63d2f727e39ccfed493c5b5367dd22-f86a2802450318b9-00"}
$ refresh new after reuse
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Invalid refresh token","status":401,"traceId":"00-ee33e43c27771a83e17a6f4715042ec2-e2b0f5c7f165832a-00"}
$ lockout (5 wrong passwords, then the right one)
401 401 401 401 401
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Invalid email or password","status":401,"traceId":"00-eb2d4542ce2a640fea4e7a82ff8b4ea6-f570b45f632e6531-00"}
$ unknown
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.2","title":"Invalid email or password","status":401,"traceId":"00-4a2e24e96d2923868b3a0392794242cf-b5123b0e68f11f54-00"}
```

The last two blocks are the lockout and an unknown email: the five wrong passwords lock the account, so the **right** password is refused too, and an attacker can't tell any of these failures apart. The server's log can:

```text
warn: Program[0]
      Refresh token reused: all sessions revoked
info: Program[0]
      Login failed: wrong password for 35cee842-cc18-41e9-9503-6a1857b05a3a
warn: Program[0]
      Login refused: 35cee842-cc18-41e9-9503-6a1857b05a3a is locked out
info: Program[0]
      Login failed: unknown email
```

Note "refresh new after reuse": the reuse of the first refresh token revoked the second one as well, so a thief who stole either is locked out.
:::

> [!CHALLENGE]
> Registration still reveals whether an email has an account ("Email 'ada@example.com' is already taken"), and so does timing: an unknown email returns faster because no password hash is checked. Fix both: make registration always answer "check your email" and send the message (or a "you already have an account" note) out of band, and run a dummy `PasswordHasher` check for unknown emails. Then add `POST /auth/logout`, which revokes the caller's refresh tokens.

## Quick reference

| You want | Write |
|---|---|
| Turn on auth | `app.UseAuthentication(); app.UseAuthorization();` |
| Require a logged-in user | `.RequireAuthorization()` on an endpoint or group |
| Read a claim | `user.FindFirstValue("sub")` from a `ClaimsPrincipal` parameter |
| Identity for an API | `AddIdentityCore<IdentityUser>(...).AddEntityFrameworkStores<AppDb>()` |
| Create / check a user | `UserManager.CreateAsync(user, pw)`, `CheckPasswordAsync`, `AccessFailedAsync`, `IsLockedOutAsync` |
| Validate JWTs | `AddAuthentication(JwtBearerDefaults.AuthenticationScheme).AddJwtBearer(...)` |
| Create a JWT | `new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor { ... })` |
| A random secret | `RandomNumberGenerator.GetBytes(32)` |
| Keep secrets out of git | `dotnet user-secrets set "Jwt:Key" "..."` |
| Tokens from a provider | `AddJwtBearer(o => o.Authority = "https://...")` |
| Vulnerable packages | `dotnet list package --vulnerable --include-transitive` |

## Self-check

**Q1.** Why should a login failure say "invalid email or password" rather than "no such user" or "wrong password"?

:::answer
Different messages let an attacker discover which emails have accounts (account enumeration), and then focus password guessing or phishing on them. One message for every failure, with the real reason in the server's log, gives the attacker nothing.
:::

**Q2.** Why is SHA-256 the wrong way to store passwords but fine for refresh tokens?

:::answer
Passwords are short and guessable, and SHA-256 is fast, so a stolen database could be cracked by trying billions of guesses a second; passwords need a slow, salted hash like PBKDF2. A refresh token is 256 random bits: there's nothing to guess, so a fast hash is enough to keep the stored value useless to a thief.
:::

**Q3.** Why keep access tokens short-lived?

:::answer
A JWT is checked by signature and expiry alone, so it can't be revoked. If one leaks, it works until it expires. A short lifetime limits the damage, while the revocable refresh token keeps the user logged in.
:::

**Q4.** What does `ValidAlgorithms = [SecurityAlgorithms.HmacSha256]` protect against?

:::answer
Algorithm confusion attacks, where a forged token's header names a different algorithm, such as `none` (no signature at all) or a public-key algorithm the attacker can abuse, hoping the server accepts whatever the token says. Pinning the expected algorithm means anything else is rejected.
:::
