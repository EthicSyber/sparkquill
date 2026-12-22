---
title: "A12: Authorization"
group: "Part 3: Identity and security"
summary: Closed-by-default endpoints, roles, claims, policies, resource-based rules ("only your own notes"), and tests that prove who can do what.
decks: [http-status-codes]
---
## What you'll learn

- Why an API should be closed by default, and the one line that does it
- Roles, claims and policies, and when each is the right tool
- Resource-based authorization: rules that depend on *which* item, such as "only the owner may edit"
- When to answer 401, 403 or 404
- Why claims in a token are a snapshot, and what that means for changes
- Testing authorization rules, both on their own and through HTTP

A11 answered "who are you?" (**authentication**). This module answers "what may you do?" (**authorization**). The project is a notes API for many people: everyone sees only their own notes, an owner can share a note read-only, and admins can see everything.

## Who may do what

Authorization in ASP.NET Core always comes after authentication, in the same two lines of middleware from A11:

```csharp
// excerpt: Program.cs
app.UseAuthentication();   // reads the token and sets HttpContext.User
app.UseAuthorization();    // checks the endpoint's rules against that user
```

When a rule fails, the answer depends on who asked:

| Situation | Status | Means |
|---|---|---|
| No token, or a bad one | `401 Unauthorized` | "I don't know who you are: log in" |
| A valid token, but the rule says no | `403 Forbidden` | "I know who you are, and you may not" |
| A rule about an item the caller mustn't even know exists | `404 Not Found` | "there's nothing here for you" (more below) |

The names are historical: `401` really means *unauthenticated*.

## Closed by default

In A11, the Books API protected its writing endpoints with `.RequireAuthorization()`. That's opt-in: a new endpoint that forgets the call is open to the world, and nothing warns you. A **fallback policy** turns it around:

```csharp
// excerpt: Program.cs
builder.Services.AddAuthorizationBuilder()
    // Every endpoint needs a logged-in user unless it says otherwise: forgetting is safe.
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build());
```

The fallback policy applies to every endpoint that has no authorization rules of its own. Now the few endpoints that should be public say so, and everything else is closed:

```csharp
// excerpt: Endpoints.cs
var auth = app.MapGroup("/auth").AllowAnonymous();   // the only endpoints open to everyone
```

With that, `GET /notes` needs a token even though its code never mentions authorization:

```text
# No token at all: the fallback policy says 401, though /notes never asked for it.
$ curl -i http://localhost:5189/notes
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.2",
  "title": "Unauthorized",
  "status": 401,
  "traceId": "..."
}
```

> [!PITFALL]
> The fallback applies only where an endpoint has *no* rules. An endpoint with `.RequireAuthorization("Admin")` gets the Admin policy instead, not as well. That doesn't matter while the fallback only asks for a logged-in user (any policy needs one), but if you add more to the fallback, add it to your named policies too. Practice 3 runs into exactly this.

## Roles

A **role** is a named group of users: `admin`, `auditor`, `support`. Identity stores roles in its own tables once you add `AddRoles`:

```csharp
// excerpt: Program.cs
builder.Services.AddIdentityCore<IdentityUser>(o => { /* password and lockout rules as in A11 */ })
    .AddRoles<IdentityRole>()                                 // the AspNetRoles tables, and UserManager.AddToRoleAsync
    .AddEntityFrameworkStores<AppDb>();
```

`RoleManager<IdentityRole>` creates roles and `UserManager.AddToRoleAsync(user, "admin")` puts someone in one. The token service writes each of the user's roles into the token as a `role` claim, and the JWT options say which claim holds roles:

```csharp
// excerpt: Program.cs
o.MapInboundClaims = false;                          // keep "sub" and "role" as they are in the token
o.TokenValidationParameters = new TokenValidationParameters
{
    // ... issuer, audience and key as in A11 ...
    NameClaimType = "email",
    RoleClaimType = "role",                           // what IsInRole and RequireRole look at
};
```

Then `user.IsInRole("admin")` works in code, and a policy can require a role. Roles are coarse: they suit "staff can do this" and break down when you find yourself making `admin-but-only-for-europe`.

## Claims

A **claim** is a statement about the user: `sub` is their id, `email` their address, and you can add your own. Identity stores extra claims per user in `AspNetUserClaims`:

```csharp
// excerpt: Endpoints.cs
await users.AddClaimAsync(user, new Claim("feature", "sharing"));   // stored in AspNetUserClaims
```

The token service adds every stored claim to the token, next to the roles:

```csharp
// excerpt: Tokens.cs
foreach (var role in await users.GetRolesAsync(user)) claims.Add(new("role", role));
claims.AddRange(await users.GetClaimsAsync(user));
```

Claims suit facts about one person: which features they've paid for, which department they're in, whether their email is confirmed.

## Policies

A **policy** is a named rule that endpoints refer to. Endpoints say *which* rule (`"Admin"`) and the policy says *what* it means, so changing the meaning is one edit:

```csharp
// excerpt: Program.cs
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())
    .AddPolicy(Policies.Admin, p => p.RequireRole(Roles.Admin))
    .AddPolicy(Policies.CanShare, p => p.RequireClaim("feature", "sharing"));
```

Use them on an endpoint or a whole group:

```csharp
// excerpt: Endpoints.cs
var admin = app.MapGroup("/admin").RequireAuthorization(Policies.Admin);
```

Policies can require a role (`RequireRole`, any one of several), a claim (`RequireClaim`, optionally with allowed values), a check in code (`RequireAssertion(ctx => ...)`), or your own **requirement** with a **handler** class, for rules that need services such as the database (practice 3). When an endpoint has more than one, they *all* must pass. Controllers and Razor Pages use the same policies through an attribute: `[Authorize(Policy = "Admin")]`.

> [!TIP]
> Keep policy, role and claim names in constants (`Policies.Admin`, `Roles.Admin`) rather than repeating strings: a typo in `"Admn"` is a policy that doesn't exist, and that fails only when the endpoint is called.

## Resource-based authorization

"Only the owner may edit this note" can't be a policy on the endpoint, because the rule depends on the note, and the endpoint doesn't have the note until it loads it. That's **resource-based authorization**: load the item, then ask `IAuthorizationService` whether this user may do this to it.

The rules live in one **authorization handler**. Each operation is a requirement object, and the handler decides each one for a given note:

```csharp
// Authorization.cs
using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Authorization.Infrastructure;

public static class Roles
{
    public const string Admin = "admin";
}

public static class Policies
{
    public const string Admin = "Admin";                      // role-based
    public const string CanShare = "CanShare";               // claim-based
}

/// <summary>The things you can do to one note. Each is a requirement checked against that note.</summary>
public static class NoteOperations
{
    public static readonly OperationAuthorizationRequirement Read = new() { Name = nameof(Read) };
    public static readonly OperationAuthorizationRequirement Edit = new() { Name = nameof(Edit) };
    public static readonly OperationAuthorizationRequirement Delete = new() { Name = nameof(Delete) };
    public static readonly OperationAuthorizationRequirement Share = new() { Name = nameof(Share) };
}

/// <summary>Who may do what to a note: the rules in one place, easy to read and to test.</summary>
public sealed class NoteAuthorizationHandler : AuthorizationHandler<OperationAuthorizationRequirement, Note>
{
    protected override Task HandleRequirementAsync(
        AuthorizationHandlerContext context, OperationAuthorizationRequirement requirement, Note note)
    {
        string? userId = context.User.FindFirstValue("sub");
        bool owner = userId is not null && note.OwnerId == userId;
        bool sharedWithMe = userId is not null && note.Shares.Any(s => s.UserId == userId);
        bool admin = context.User.IsInRole(Roles.Admin);

        bool allowed = requirement.Name switch
        {
            nameof(NoteOperations.Read) => owner || sharedWithMe || admin,
            nameof(NoteOperations.Edit) => owner,             // admins can read and delete, but not put words in your mouth
            nameof(NoteOperations.Delete) => owner || admin,
            nameof(NoteOperations.Share) => owner,
            _ => false,                                       // an operation nobody wrote a rule for is refused
        };
        if (allowed) context.Succeed(requirement);
        return Task.CompletedTask;
    }
}
```

`AuthorizationHandler<TRequirement, TResource>` runs only when the resource is a `Note`, and it never throws or returns a status: it calls `context.Succeed(requirement)` or doesn't. Register it once:

```csharp
// excerpt: Program.cs
builder.Services.AddSingleton<IAuthorizationHandler, NoteAuthorizationHandler>();
```

Every endpoint that touches one note goes through the same helper:

```csharp
// excerpt: Endpoints.cs
var note = await db.Notes.Include(n => n.Shares).SingleOrDefaultAsync(n => n.Id == id);
if (note is null || !(await auth.AuthorizeAsync(user, note, NoteOperations.Read)).Succeeded)
    return (null, Results.NotFound());
if (operation != NoteOperations.Read && !(await auth.AuthorizeAsync(user, note, operation)).Succeeded)
    return (null, Results.Forbid());
```

### 404 or 403?

If Bob asks for note 1 and gets `403`, he has learned that note 1 exists. With guessable ids, he could count everyone's notes, or watch someone's grow. So:

- a caller who may not even **read** the item gets `404`, the same as for an id that doesn't exist;
- a caller who may read it but not do *this* (Bob, on a note shared with him, trying to edit) gets `403`, because he can already see it, and "forbidden" is the honest, useful answer.

```text
# Bob asks for Ada's note, and tries to change it.
$ curl -i http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB"
HTTP/1.1 404 Not Found
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "traceId": "..."
}
$ curl -i -X PUT http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" -d '{"title":"Mine now","body":""}'
HTTP/1.1 404 Not Found
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "traceId": "..."
}
```

This is the **API1: Broken object level authorization** risk at the top of the OWASP API Security Top 10: an API that checks *that* you're logged in, but not *whether this object is yours*.

### Lists are filtered, not checked

For a list, don't load everything and run the handler on each item: filter in the query, so the database only returns rows the caller may read:

```csharp
// excerpt: Endpoints.cs
.Where(n => n.OwnerId == me || n.Shares.Any(s => s.UserId == me))
```

That puts the read rule in two places, the handler and this query. Keep them side by side in your head (and in your tests): a test that checks "Bob's list is empty" and "Bob gets 404" catches either one drifting.

> [!PITFALL]
> Take the owner from the token, never from the request body. If `POST /notes` accepted an `ownerId`, anyone could write notes as anyone else. The project's last test sends an `ownerId` on purpose and checks it's ignored.

## Claims are a snapshot

A JWT is checked by its signature alone: the API doesn't look anything up. That's what makes tokens fast, and it means the claims inside are a **snapshot** from the moment of login. Watch Ada get the sharing feature:

```text
$ curl -i -X POST http://localhost:5189/admin/users/ada@example.com/features/sharing -H "Authorization: Bearer $ADMIN"
HTTP/1.1 204 No Content
# Ada's old token still says she has no feature: claims are a snapshot, taken at login.
$ curl -i -X POST http://localhost:5189/notes/1/shares -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"email":"bob@example.com"}'
HTTP/1.1 403 Forbidden
$ ADA=$(curl -s -X POST http://localhost:5189/auth/login -H "Content-Type: application/json" -d '{"email":"ada@example.com","password":"..."}' | jq -r .token)
$ curl -i http://localhost:5189/me -H "Authorization: Bearer $ADA"
HTTP/1.1 200 OK
{
  "id": "0f3be6ed-f691-43a6-a8c1-19ce39054156",
  "email": "ada@example.com",
  "roles": [],
  "features": [
    "sharing"
  ]
}
$ curl -i -X POST http://localhost:5189/notes/1/shares -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"email":"bob@example.com"}'
HTTP/1.1 204 No Content
```

Her old token still said "no sharing" until she logged in again. The same goes the other way, which matters more: if you take a role *away*, the old token keeps it until it expires. That's one reason A11 kept access tokens short (15 minutes). When a change must take effect at once, such as a stolen account, the API has to check something it can change: practice 3 does that with Identity's security stamp.

## Testing authorization rules

Authorization rules are among the most important code in an app and the easiest to break without noticing, because a wrong rule usually *works* for the person testing it. Test them twice.

**The rules on their own.** The handler is a plain class: make a `ClaimsPrincipal`, a note and a context, and run it. A table of who, what, and the expected answer covers every rule in a few lines:

```csharp
// NoteRulesTests.cs: the rules on their own, with no server, database or tokens.
using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;

public class NoteRulesTests
{
    static readonly Note AdasNote = new()
    {
        OwnerId = "ada",
        Title = "Loop ideas",
        Shares = [new NoteShare { UserId = "bob" }],
    };

    static ClaimsPrincipal User(string id, params string[] roles)
    {
        var claims = new List<Claim> { new("sub", id) };
        claims.AddRange(roles.Select(r => new Claim("role", r)));
        // An identity counts as logged in only when it has an authentication type.
        return new ClaimsPrincipal(new ClaimsIdentity(claims, "test", "sub", "role"));
    }

    static async Task<bool> Allowed(ClaimsPrincipal user, string operation)
    {
        var requirement = operation switch
        {
            "Read" => NoteOperations.Read,
            "Edit" => NoteOperations.Edit,
            "Delete" => NoteOperations.Delete,
            _ => NoteOperations.Share,
        };
        var context = new AuthorizationHandlerContext([requirement], user, AdasNote);
        await new NoteAuthorizationHandler().HandleAsync(context);
        return context.HasSucceeded;
    }

    [Theory]
    [InlineData("ada", "Read", true)]                     // the owner can do everything
    [InlineData("ada", "Edit", true)]
    [InlineData("ada", "Delete", true)]
    [InlineData("ada", "Share", true)]
    [InlineData("bob", "Read", true)]                     // shared with Bob: read only
    [InlineData("bob", "Edit", false)]
    [InlineData("bob", "Delete", false)]
    [InlineData("bob", "Share", false)]
    [InlineData("eve", "Read", false)]                    // a stranger can do nothing
    [InlineData("eve", "Delete", false)]
    public async Task People_get_what_the_rules_say(string who, string operation, bool expected) =>
        Assert.Equal(expected, await Allowed(User(who), operation));

    [Theory]
    [InlineData("Read", true)]
    [InlineData("Delete", true)]
    [InlineData("Edit", false)]
    [InlineData("Share", false)]
    public async Task Admins_read_and_delete_but_never_edit(string operation, bool expected) =>
        Assert.Equal(expected, await Allowed(User("root", Roles.Admin), operation));
}
```

**Through HTTP.** `WebApplicationFactory<Program>` (package `Microsoft.AspNetCore.Mvc.Testing`) starts the whole API in memory, and the tests register and log in real users. These catch what the handler tests can't: an endpoint that forgets to call the check, or a policy on the wrong group. A19 covers this kind of test in depth.

```csharp
// ApiFactory.cs: the whole API in memory, with its own database file and secrets.
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;

public sealed class ApiFactory : WebApplicationFactory<Program>
{
    public const string AdminEmail = "admin@example.com", AdminPassword = "test admin password";
    readonly string _db = Path.Combine(Path.GetTempPath(), $"notes-test-{Guid.NewGuid():N}.db");

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Testing");
        builder.UseSetting("ConnectionStrings:Notes", $"Data Source={_db};Pooling=False");
        builder.UseSetting("Jwt:Key", "a test-only signing key that is long enough");
        builder.UseSetting("Admin:Email", AdminEmail);
        builder.UseSetting("Admin:Password", AdminPassword);
        builder.UseSetting("Database:MigrateOnStart", "true");
    }

    public override async ValueTask DisposeAsync()
    {
        await base.DisposeAsync();
        File.Delete(_db);
    }
}
```

One test is worth calling out: `Only_the_auth_endpoints_allow_anonymous_callers` lists every endpoint in the app and fails if one outside `/auth/` is open. A new public endpoint has to be added deliberately, with the test updated to say so.

## Practice

**1. An auditor role.** Add an `auditor` role that can read every note (including `GET /admin/notes`) but can't delete, edit or change features. Write a test.

:::hint
Two places change: the handler's `Read` rule, and the policy on `GET /admin/notes`, which now needs "admin *or* auditor" while the rest of `/admin` stays admin-only. `RequireRole` with two roles means "any of these".
:::

:::solution
In `Authorization.cs`, a new role and policy name, and the auditor in the read rule only:

```csharp
// excerpt: Authorization.cs
public const string Auditor = "auditor";        // in Roles
public const string ReadAll = "ReadAll";        // in Policies

bool auditor = context.User.IsInRole(Roles.Auditor);
// ...
nameof(NoteOperations.Read) => owner || sharedWithMe || admin || auditor,
```

In `Program.cs`, the policy:

```csharp
// excerpt: Program.cs
.AddPolicy(Policies.ReadAll, p => p.RequireRole(Roles.Admin, Roles.Auditor))   // either role
```

And in `Endpoints.cs`, `GET /admin/notes` moves out of the admin group, so it doesn't need both policies:

```csharp
// excerpt: Endpoints.cs
app.MapGet("/admin/notes", async (AppDb db) =>
    await db.Notes.AsNoTracking().OrderBy(n => n.Id)
        .Select(n => new { n.Id, n.Title, n.OwnerId, Shares = n.Shares.Count }).ToListAsync())
    .RequireAuthorization(Policies.ReadAll);
```

The test (with practice 3's below it) passes along with the project's 22:

```csharp
// PracticeTests.cs (practices 1 and 3)
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Identity;
using Microsoft.Extensions.DependencyInjection;

public sealed class PracticeTests : IAsyncLifetime
{
    readonly ApiFactory _factory = new();
    static CancellationToken Ct => TestContext.Current.CancellationToken;

    public ValueTask InitializeAsync() => ValueTask.CompletedTask;
    public ValueTask DisposeAsync() => _factory.DisposeAsync();

    async Task<HttpClient> UserAsync(string email, string? role = null)
    {
        var client = _factory.CreateClient();
        const string password = "a long enough password";
        (await client.PostAsJsonAsync("/auth/register", new Credentials(email, password), Ct)).EnsureSuccessStatusCode();
        if (role is not null)
        {
            using var scope = _factory.Services.CreateScope();
            var roles = scope.ServiceProvider.GetRequiredService<RoleManager<IdentityRole>>();
            if (!await roles.RoleExistsAsync(role)) await roles.CreateAsync(new IdentityRole(role));
            var users = scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
            await users.AddToRoleAsync((await users.FindByEmailAsync(email))!, role);
        }
        var login = await client.PostAsJsonAsync("/auth/login", new Credentials(email, password), Ct);
        var token = (await login.Content.ReadFromJsonAsync<AccessToken>(Ct))!.Token;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);
        return client;
    }

    [Fact]
    public async Task An_auditor_reads_everything_and_changes_nothing()
    {
        var ada = await UserAsync("ada@example.com");
        var auditor = await UserAsync("audit@example.com", Roles.Auditor);
        var id = (await (await ada.PostAsJsonAsync("/notes", new NoteInput("Loop ideas", ""), Ct))
            .Content.ReadFromJsonAsync<NoteView>(Ct))!.Id;

        Assert.Equal(HttpStatusCode.OK, (await auditor.GetAsync("/admin/notes", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await auditor.GetAsync($"/notes/{id}", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.Forbidden, (await auditor.DeleteAsync($"/notes/{id}", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.Forbidden, (await auditor.PostAsync("/admin/users/ada@example.com/features/sharing", null, Ct)).StatusCode);
    }

    [Fact]
    public async Task Revoking_stops_tokens_that_were_already_issued()
    {
        var bob = await UserAsync("bob@example.com");
        var admin = await UserAsync("root@example.com", Roles.Admin);
        Assert.Equal(HttpStatusCode.OK, (await bob.GetAsync("/notes", Ct)).StatusCode);

        Assert.Equal(HttpStatusCode.NoContent, (await admin.PostAsync("/admin/users/bob@example.com/revoke", null, Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.Forbidden, (await bob.GetAsync("/notes", Ct)).StatusCode);   // the token is still valid; it's just out of date

        Assert.Equal(HttpStatusCode.NoContent, (await admin.PostAsync("/admin/users/root@example.com/revoke", null, Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.Forbidden, (await admin.GetAsync("/admin/notes", Ct)).StatusCode);   // named policies need it too
    }
}
```
:::

**2. 403 or 404?** For each, which status should the API answer, and why? (a) Eve asks for Ada's private note. (b) Bob deletes a note Ada shared with him. (c) Ada asks for note 999, which doesn't exist. (d) Ada, not an admin, calls `GET /admin/notes`.

:::answer
(a) 404: Eve may not even know it exists. (b) 403: Bob can see the note, so hiding it gains nothing, and "forbidden" tells him why. (c) 404, the same answer as (a), which is the point: Eve can't tell (a) from (c). (d) 403: the endpoint's existence isn't a secret (it's in the API's documentation), so there's nothing to hide.
:::

**3. Log someone out now.** An admin finds that Bob's account was stolen. Add `POST /admin/users/{email}/revoke` so that every token Bob already has stops working at once, while new logins work.

:::hint
Identity gives every user a **security stamp**, a random value that `UserManager.UpdateSecurityStampAsync(user)` replaces (changing a password does it too). Put the stamp in the token as a claim, and add a requirement whose handler compares it with the stamp in the database. The handler needs `UserManager`, so register it as scoped.
:::

:::hint
Remember the pitfall from "Closed by default": a requirement in the fallback policy doesn't reach endpoints with a named policy. Add it to those too, or a revoked admin token would still reach `/admin`.
:::

:::solution
The requirement and its handler:

```csharp
// CurrentToken.cs (practice 3)
using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Identity;

/// <summary>The token must have been issued since the account's last security change.</summary>
public sealed class CurrentTokenRequirement : IAuthorizationRequirement;

public sealed class CurrentTokenHandler(UserManager<IdentityUser> users) : AuthorizationHandler<CurrentTokenRequirement>
{
    protected override async Task HandleRequirementAsync(AuthorizationHandlerContext context, CurrentTokenRequirement requirement)
    {
        string? id = context.User.FindFirstValue("sub"), stamp = context.User.FindFirstValue("stamp");
        if (id is null || stamp is null) return;              // not succeeding is enough: the request is refused
        var user = await users.FindByIdAsync(id);
        if (user is not null && await users.GetSecurityStampAsync(user) == stamp)
            context.Succeed(requirement);
    }
}
```

In `Tokens.cs`, one more claim:

```csharp
// excerpt: Tokens.cs
new("stamp", await users.GetSecurityStampAsync(user)),   // changes when the account's security changes
```

In `Program.cs`, the requirement in every policy, and the handler registered:

```csharp
// excerpt: Program.cs
builder.Services.AddAuthorizationBuilder()
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().AddRequirements(new CurrentTokenRequirement()).Build())
    .AddPolicy(Policies.Admin, p => p.RequireRole(Roles.Admin).AddRequirements(new CurrentTokenRequirement()))
    .AddPolicy(Policies.ReadAll, p => p.RequireRole(Roles.Admin, Roles.Auditor).AddRequirements(new CurrentTokenRequirement()))
    .AddPolicy(Policies.CanShare, p => p.RequireClaim("feature", "sharing").AddRequirements(new CurrentTokenRequirement()));
builder.Services.AddSingleton<IAuthorizationHandler, NoteAuthorizationHandler>();
builder.Services.AddScoped<IAuthorizationHandler, CurrentTokenHandler>();   // scoped: it uses the database
```

And the endpoint:

```csharp
// excerpt: Endpoints.cs
app.MapPost("/admin/users/{email}/revoke", async (string email, UserManager<IdentityUser> users) =>
{
    var user = await users.FindByEmailAsync(email);
    if (user is null) return Results.NotFound();
    await users.UpdateSecurityStampAsync(user);       // every token issued before now stops working
    return Results.NoContent();
}).RequireAuthorization(Policies.Admin);
```

`Revoking_stops_tokens_that_were_already_issued` in the test above checks it, including the admin case that the second hint warns about. The price is one database lookup per request, which is why tokens don't do this by default; many apps accept a short token lifetime instead, and check the stamp only where it matters most.
:::

## Project: Multi-user notes API

> [!PROJECT]
> Build a notes API for many people:
> 1. Identity with roles, JWT login as in A11 (no refresh tokens needed), and every endpoint closed unless it's under `/auth`.
> 2. `GET /notes` lists the notes you own or that are shared with you; `POST /notes` creates one, owned by you.
> 3. `GET`, `PUT` and `DELETE /notes/{id}`: the owner can do everything, someone it's shared with can only read, an admin can read and delete but not edit, and anyone else gets `404`.
> 4. `POST /notes/{id}/shares` shares a note with another account by email; only the owner can, and only if their account has the `sharing` feature claim.
> 5. `GET /admin/notes` and `POST /admin/users/{email}/features/sharing` for admins; an admin account is created at start-up from user secrets.
> 6. Tests: the rules on their own as a table, and the main journeys through HTTP.

:::hint
Write the handler and its table of tests first. Once "who may do what" is settled on paper, the endpoints are mostly one call to a shared helper.
:::

:::hint
`ClaimsIdentity` needs an authentication type (any string, such as `"test"`) to count as logged in. Without one, `IsAuthenticated` is false and every rule fails, which can look like a bug in the rules.
:::

:::solution Project solution
Create the solution, the projects and the packages:

```bash
mkdir NotesApi && cd NotesApi
dotnet new sln --format slnx
dotnet new web -n NotesApi
cd NotesApi
dotnet add package Microsoft.EntityFrameworkCore.Sqlite --version 10.0.16
dotnet add package Microsoft.EntityFrameworkCore.Design --version 10.0.16
dotnet add package Microsoft.AspNetCore.Identity.EntityFrameworkCore --version 10.0.16
dotnet add package Microsoft.AspNetCore.Authentication.JwtBearer --version 10.0.16
dotnet add package Microsoft.Bcl.Cryptography --version 10.0.16
dotnet user-secrets init
dotnet user-secrets set "Jwt:Key" "$(openssl rand -base64 48)"
dotnet user-secrets set "Admin:Email" "admin@example.com"
dotnet user-secrets set "Admin:Password" "correct horse battery staple"
cd ..
```

```csharp
// Data.cs
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;

public sealed class Note
{
    public int Id { get; set; }
    public required string OwnerId { get; set; }             // the user id ("sub") of whoever wrote it
    public required string Title { get; set; }
    public string Body { get; set; } = "";
    public DateTime UpdatedAt { get; set; }
    public List<NoteShare> Shares { get; set; } = [];        // people who may read it
}

/// <summary>One person a note is shared with, read-only.</summary>
public sealed class NoteShare
{
    public int NoteId { get; set; }
    public required string UserId { get; set; }
}

public sealed class AppDb(DbContextOptions<AppDb> options) : IdentityDbContext<IdentityUser>(options)
{
    public DbSet<Note> Notes => Set<Note>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        base.OnModelCreating(model);
        model.Entity<Note>(n =>
        {
            n.Property(x => x.Title).HasMaxLength(200);
            n.Property(x => x.Body).HasMaxLength(10_000);
            n.HasIndex(x => x.OwnerId);                       // "my notes" is the commonest query
            n.Property(x => x.UpdatedAt)                      // SQLite keeps no time zone: say it's UTC on the way back
                .HasConversion(v => v, v => DateTime.SpecifyKind(v, DateTimeKind.Utc));
        });
        model.Entity<NoteShare>(s =>
        {
            s.HasKey(x => new { x.NoteId, x.UserId });       // shared with someone at most once
            s.HasIndex(x => x.UserId);
        });
    }
}
```

```csharp
// Tokens.cs
using System.Security.Claims;
using System.Text;
using Microsoft.AspNetCore.Identity;
using Microsoft.IdentityModel.JsonWebTokens;
using Microsoft.IdentityModel.Tokens;

public sealed class JwtOptions
{
    public string Issuer { get; set; } = "notes-api";
    public string Audience { get; set; } = "notes-api";
    public string Key { get; set; } = "";                     // at least 32 bytes; from user secrets or a vault
    public int AccessMinutes { get; set; } = 15;

    public SymmetricSecurityKey SigningKey() => new(Encoding.UTF8.GetBytes(Key));
}

public sealed record AccessToken(string Token, int ExpiresIn);

public sealed class TokenService(JwtOptions options, UserManager<IdentityUser> users, TimeProvider clock)
{
    public async Task<AccessToken> IssueAsync(IdentityUser user)
    {
        var now = clock.GetUtcNow().UtcDateTime;
        List<Claim> claims =
        [
            new(JwtRegisteredClaimNames.Sub, user.Id),
            new(JwtRegisteredClaimNames.Email, user.Email!),
            new(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString()),
        ];
        // Roles and the user's own claims go into the token, so checking them needs no database call.
        // The token is a snapshot: a change shows up at the next login.
        foreach (var role in await users.GetRolesAsync(user)) claims.Add(new("role", role));
        claims.AddRange(await users.GetClaimsAsync(user));

        string token = new JsonWebTokenHandler().CreateToken(new SecurityTokenDescriptor
        {
            Issuer = options.Issuer,
            Audience = options.Audience,
            Subject = new ClaimsIdentity(claims),
            NotBefore = now,
            Expires = now.AddMinutes(options.AccessMinutes),
            SigningCredentials = new SigningCredentials(options.SigningKey(), SecurityAlgorithms.HmacSha256),
        });
        return new AccessToken(token, options.AccessMinutes * 60);
    }
}
```

`Authorization.cs` is shown in full under "Resource-based authorization" above.

```csharp
// Seed.cs
using Microsoft.AspNetCore.Identity;

public static class Seed
{
    /// <summary>Creates the admin role, and an admin account from configuration if one is set.</summary>
    public static async Task AdminAsync(IServiceProvider services, IConfiguration config)
    {
        var roles = services.GetRequiredService<RoleManager<IdentityRole>>();
        if (!await roles.RoleExistsAsync(Roles.Admin))
            await roles.CreateAsync(new IdentityRole(Roles.Admin));

        string? email = config["Admin:Email"], password = config["Admin:Password"];
        if (string.IsNullOrEmpty(email) || string.IsNullOrEmpty(password)) return;

        var users = services.GetRequiredService<UserManager<IdentityUser>>();
        var admin = await users.FindByEmailAsync(email);
        if (admin is null)
        {
            admin = new IdentityUser { UserName = email, Email = email };
            var created = await users.CreateAsync(admin, password);
            if (!created.Succeeded)
                throw new InvalidOperationException("Admin account: " + string.Join(" ", created.Errors.Select(e => e.Description)));
        }
        if (!await users.IsInRoleAsync(admin, Roles.Admin))
            await users.AddToRoleAsync(admin, Roles.Admin);
    }
}
```

```csharp
// Program.cs
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authorization;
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
builder.Services.AddDbContext<AppDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Notes")));

builder.Services.AddIdentityCore<IdentityUser>(o =>
    {
        o.User.RequireUniqueEmail = true;
        o.Password.RequiredLength = 12;
        o.Password.RequireDigit = false;
        o.Password.RequireUppercase = false;
        o.Password.RequireLowercase = false;
        o.Password.RequireNonAlphanumeric = false;
        o.Lockout.MaxFailedAccessAttempts = 5;
    })
    .AddRoles<IdentityRole>()                                 // the AspNetRoles tables, and UserManager.AddToRoleAsync
    .AddEntityFrameworkStores<AppDb>();

builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(o =>
    {
        o.MapInboundClaims = false;                          // keep "sub" and "role" as they are in the token
        o.TokenValidationParameters = new TokenValidationParameters
        {
            ValidIssuer = jwt.Issuer,
            ValidAudience = jwt.Audience,
            IssuerSigningKey = jwt.SigningKey(),
            ValidAlgorithms = [SecurityAlgorithms.HmacSha256],
            ClockSkew = TimeSpan.FromSeconds(30),
            NameClaimType = "email",
            RoleClaimType = "role",                           // what IsInRole and RequireRole look at
        };
    });

// Authorization: "what may you do?"
builder.Services.AddAuthorizationBuilder()
    // Every endpoint needs a logged-in user unless it says otherwise: forgetting is safe.
    .SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())
    .AddPolicy(Policies.Admin, p => p.RequireRole(Roles.Admin))
    .AddPolicy(Policies.CanShare, p => p.RequireClaim("feature", "sharing"));
builder.Services.AddSingleton<IAuthorizationHandler, NoteAuthorizationHandler>();

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseAuthentication();
app.UseAuthorization();

if (app.Configuration.GetValue<bool>("Database:MigrateOnStart"))
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<AppDb>().Database.MigrateAsync();
    await Seed.AdminAsync(scope.ServiceProvider, app.Configuration);
}

app.MapAuthEndpoints();
app.MapNoteEndpoints();
app.MapAdminEndpoints();

app.Run();
```

```csharp
// Endpoints.cs
using System.Security.Claims;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Authorization.Infrastructure;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;

public sealed record Credentials(string Email, string Password);
public sealed record NoteInput(string Title, string Body);
public sealed record ShareInput(string Email);
public sealed record NoteView(int Id, string Title, string Body, string OwnerId, DateTime UpdatedAt, bool Mine);

public static class Endpoints
{
    public static void MapAuthEndpoints(this WebApplication app)
    {
        var auth = app.MapGroup("/auth").AllowAnonymous();   // the only endpoints open to everyone

        auth.MapPost("/register", async (Credentials input, UserManager<IdentityUser> users) =>
        {
            var user = new IdentityUser { UserName = input.Email, Email = input.Email };
            var result = await users.CreateAsync(user, input.Password);
            if (!result.Succeeded)
                return Results.ValidationProblem(result.Errors.GroupBy(e => e.Code)
                    .ToDictionary(g => g.Key, g => g.Select(e => e.Description).ToArray()));
            return Results.Created($"/users/{user.Id}", new { user.Id, user.Email });
        });

        auth.MapPost("/login", async (Credentials input, UserManager<IdentityUser> users, TokenService tokens) =>
        {
            var user = await users.FindByEmailAsync(input.Email);
            if (user is null || await users.IsLockedOutAsync(user)) return BadLogin();
            if (!await users.CheckPasswordAsync(user, input.Password))
            {
                await users.AccessFailedAsync(user);
                return BadLogin();
            }
            await users.ResetAccessFailedCountAsync(user);
            return Results.Ok(await tokens.IssueAsync(user));
        });

        app.MapGet("/me", (ClaimsPrincipal user) => new
        {
            Id = user.FindFirstValue("sub"),
            Email = user.Identity?.Name,
            Roles = user.FindAll("role").Select(c => c.Value),
            Features = user.FindAll("feature").Select(c => c.Value),
        });                                                   // no RequireAuthorization: the fallback policy covers it
    }

    public static void MapNoteEndpoints(this WebApplication app)
    {
        var notes = app.MapGroup("/notes");

        // A list is filtered in the query, not checked note by note: you only ever get rows you may read.
        notes.MapGet("/", async (ClaimsPrincipal user, AppDb db) =>
        {
            string me = UserId(user);
            return await db.Notes.AsNoTracking()
                .Where(n => n.OwnerId == me || n.Shares.Any(s => s.UserId == me))
                .OrderByDescending(n => n.UpdatedAt)
                .Select(n => new NoteView(n.Id, n.Title, n.Body, n.OwnerId, n.UpdatedAt, n.OwnerId == me))
                .ToListAsync();
        });

        notes.MapGet("/{id:int}", async (int id, ClaimsPrincipal user, AppDb db, IAuthorizationService auth) =>
        {
            var (note, denied) = await LoadAsync(id, user, db, auth, NoteOperations.Read);
            return denied ?? Results.Ok(View(note!, user));
        });

        notes.MapPost("/", async (NoteInput input, ClaimsPrincipal user, AppDb db, TimeProvider clock) =>
        {
            var note = new Note
            {
                OwnerId = UserId(user),                       // from the token, never from the request body
                Title = input.Title,
                Body = input.Body,
                UpdatedAt = clock.GetUtcNow().UtcDateTime,
            };
            db.Notes.Add(note);
            await db.SaveChangesAsync();
            return Results.Created($"/notes/{note.Id}", View(note, user));
        });

        notes.MapPut("/{id:int}", async (int id, NoteInput input, ClaimsPrincipal user, AppDb db,
                                         IAuthorizationService auth, TimeProvider clock) =>
        {
            var (note, denied) = await LoadAsync(id, user, db, auth, NoteOperations.Edit);
            if (denied is not null) return denied;
            note!.Title = input.Title;
            note.Body = input.Body;
            note.UpdatedAt = clock.GetUtcNow().UtcDateTime;
            await db.SaveChangesAsync();
            return Results.Ok(View(note, user));
        });

        notes.MapDelete("/{id:int}", async (int id, ClaimsPrincipal user, AppDb db, IAuthorizationService auth,
                                            ILogger<Note> log) =>
        {
            var (note, denied) = await LoadAsync(id, user, db, auth, NoteOperations.Delete);
            if (denied is not null) return denied;
            if (note!.OwnerId != UserId(user))
                log.LogWarning("Admin {AdminId} deleted note {NoteId} owned by {OwnerId}", UserId(user), note.Id, note.OwnerId);
            db.Notes.Remove(note);
            await db.SaveChangesAsync();
            return Results.NoContent();
        });

        // Two checks: the policy (has this account got the sharing feature?) and the note (is it yours?).
        notes.MapPost("/{id:int}/shares", async (int id, ShareInput input, ClaimsPrincipal user, AppDb db,
                                                 IAuthorizationService auth, UserManager<IdentityUser> users) =>
        {
            var (note, denied) = await LoadAsync(id, user, db, auth, NoteOperations.Share);
            if (denied is not null) return denied;
            var friend = await users.FindByEmailAsync(input.Email);
            if (friend is null)
                return Results.ValidationProblem(new Dictionary<string, string[]> { ["email"] = ["No account has that email."] });
            if (friend.Id != note!.OwnerId && !note.Shares.Any(s => s.UserId == friend.Id))
            {
                note.Shares.Add(new NoteShare { UserId = friend.Id });
                await db.SaveChangesAsync();
            }
            return Results.NoContent();
        }).RequireAuthorization(Policies.CanShare);
    }

    public static void MapAdminEndpoints(this WebApplication app)
    {
        var admin = app.MapGroup("/admin").RequireAuthorization(Policies.Admin);

        admin.MapGet("/notes", async (AppDb db) =>
            await db.Notes.AsNoTracking().OrderBy(n => n.Id)
                .Select(n => new { n.Id, n.Title, n.OwnerId, Shares = n.Shares.Count }).ToListAsync());

        admin.MapPost("/users/{email}/features/{feature}", async (string email, string feature,
                                                                 UserManager<IdentityUser> users) =>
        {
            if (feature is not "sharing") return Results.NotFound();
            var user = await users.FindByEmailAsync(email);
            if (user is null) return Results.NotFound();
            var current = await users.GetClaimsAsync(user);
            if (!current.Any(c => c.Type == "feature" && c.Value == feature))
                await users.AddClaimAsync(user, new Claim("feature", feature));   // stored in AspNetUserClaims
            return Results.NoContent();
        });
    }

    /// <summary>
    /// Loads a note and checks one operation on it. Someone who may not even read the note gets 404,
    /// so they can't find out which ids exist; someone who may read it but not do this gets 403.
    /// </summary>
    static async Task<(Note? Note, IResult? Denied)> LoadAsync(int id, ClaimsPrincipal user, AppDb db,
        IAuthorizationService auth, OperationAuthorizationRequirement operation)
    {
        var note = await db.Notes.Include(n => n.Shares).SingleOrDefaultAsync(n => n.Id == id);
        if (note is null || !(await auth.AuthorizeAsync(user, note, NoteOperations.Read)).Succeeded)
            return (null, Results.NotFound());
        if (operation != NoteOperations.Read && !(await auth.AuthorizeAsync(user, note, operation)).Succeeded)
            return (null, Results.Forbid());
        return (note, null);
    }

    static string UserId(ClaimsPrincipal user) =>
        user.FindFirstValue("sub") ?? throw new InvalidOperationException("No sub claim: is the endpoint anonymous?");

    static NoteView View(Note n, ClaimsPrincipal user) =>
        new(n.Id, n.Title, n.Body, n.OwnerId, n.UpdatedAt, n.OwnerId == UserId(user));

    static IResult BadLogin() => Results.Problem(statusCode: 401, title: "Invalid email or password");
}
```

`appsettings.json` (no secrets in it), and `appsettings.Development.json`, which turns on migrating at start-up:

```json
{
  "ConnectionStrings": { "Notes": "Data Source=notes.db" },
  "Jwt": { "Issuer": "notes-api", "Audience": "notes-api", "AccessMinutes": 15 },
  "Logging": { "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning", "Microsoft.EntityFrameworkCore": "Warning" } },
  "AllowedHosts": "*"
}
```

```json
{
  "Database": { "MigrateOnStart": true }
}
```

Create the migration and run:

```bash
dotnet ef migrations add InitialCreate --project NotesApi
dotnet run --project NotesApi
```

The whole session, with `curl` (tokens shortened; the passwords are left out of the login lines):

```text
# Three people sign up. The admin account was created at start-up from user secrets.
$ curl -i -X POST http://localhost:5189/auth/register -H "Content-Type: application/json" -d '{"email":"ada@example.com","password":"analytical engines"}'
HTTP/1.1 201 Created
$ curl -i -X POST http://localhost:5189/auth/register -H "Content-Type: application/json" -d '{"email":"bob@example.com","password":"difference engines"}'
HTTP/1.1 201 Created
$ ADA=$(curl -s -X POST http://localhost:5189/auth/login -H "Content-Type: application/json" -d '{"email":"ada@example.com","password":"..."}' | jq -r .token)
$ BOB=$(curl -s -X POST http://localhost:5189/auth/login -H "Content-Type: application/json" -d '{"email":"bob@example.com","password":"..."}' | jq -r .token)
$ ADMIN=$(curl -s -X POST http://localhost:5189/auth/login -H "Content-Type: application/json" -d '{"email":"admin@example.com","password":"..."}' | jq -r .token)
# No token at all: the fallback policy says 401, though /notes never asked for it.
$ curl -i http://localhost:5189/notes
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.2",
  "title": "Unauthorized",
  "status": 401,
  "traceId": "..."
}
# Ada writes a note. The owner comes from her token, not from the body.
$ curl -i -X POST http://localhost:5189/notes -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"title":"Loop ideas","body":"Use the cards twice."}'
HTTP/1.1 201 Created
Location: /notes/1
{
  "id": 1,
  "title": "Loop ideas",
  "body": "Use the cards twice.",
  "ownerId": "0f3be6ed-f691-43a6-a8c1-19ce39054156",
  "updatedAt": "2026-12-22T04:29:30.6446357Z",
  "mine": true
}
# Bob asks for Ada's note, and tries to change it.
$ curl -i http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB"
HTTP/1.1 404 Not Found
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "traceId": "..."
}
$ curl -i -X PUT http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" -d '{"title":"Mine now","body":""}'
HTTP/1.1 404 Not Found
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.5",
  "title": "Not Found",
  "status": 404,
  "traceId": "..."
}
# Bob's own list is empty.
$ curl -i http://localhost:5189/notes -H "Authorization: Bearer $BOB"
HTTP/1.1 200 OK
[]
# Ada tries to share: her account hasn't got the sharing feature.
$ curl -i -X POST http://localhost:5189/notes/1/shares -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"email":"bob@example.com"}'
HTTP/1.1 403 Forbidden
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.4",
  "title": "Forbidden",
  "status": 403,
  "traceId": "..."
}
# Only admins can see every note, or turn a feature on.
$ curl -i http://localhost:5189/admin/notes -H "Authorization: Bearer $ADA"
HTTP/1.1 403 Forbidden
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.4",
  "title": "Forbidden",
  "status": 403,
  "traceId": "..."
}
$ curl -i -X POST http://localhost:5189/admin/users/ada@example.com/features/sharing -H "Authorization: Bearer $ADMIN"
HTTP/1.1 204 No Content
# Ada's old token still says she has no feature: claims are a snapshot, taken at login.
$ curl -i -X POST http://localhost:5189/notes/1/shares -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"email":"bob@example.com"}'
HTTP/1.1 403 Forbidden
$ ADA=$(curl -s -X POST http://localhost:5189/auth/login -H "Content-Type: application/json" -d '{"email":"ada@example.com","password":"..."}' | jq -r .token)
$ curl -i http://localhost:5189/me -H "Authorization: Bearer $ADA"
HTTP/1.1 200 OK
{
  "id": "0f3be6ed-f691-43a6-a8c1-19ce39054156",
  "email": "ada@example.com",
  "roles": [],
  "features": [
    "sharing"
  ]
}
$ curl -i -X POST http://localhost:5189/notes/1/shares -H "Authorization: Bearer $ADA" -H "Content-Type: application/json" -d '{"email":"bob@example.com"}'
HTTP/1.1 204 No Content
# Now Bob can read it, but not change or delete it.
$ curl -i http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB"
HTTP/1.1 200 OK
{
  "id": 1,
  "title": "Loop ideas",
  "body": "Use the cards twice.",
  "ownerId": "0f3be6ed-f691-43a6-a8c1-19ce39054156",
  "updatedAt": "2026-12-22T04:29:30.6446357Z",
  "mine": false
}
$ curl -i -X PUT http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" -d '{"title":"Mine now","body":""}'
HTTP/1.1 403 Forbidden
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.4",
  "title": "Forbidden",
  "status": 403,
  "traceId": "..."
}
$ curl -i -X DELETE http://localhost:5189/notes/1 -H "Authorization: Bearer $BOB"
HTTP/1.1 403 Forbidden
# The admin can read everything and delete, but not edit.
$ curl -i http://localhost:5189/admin/notes -H "Authorization: Bearer $ADMIN"
HTTP/1.1 200 OK
[
  {
    "id": 1,
    "title": "Loop ideas",
    "ownerId": "0f3be6ed-f691-43a6-a8c1-19ce39054156",
    "shares": 1
  }
]
$ curl -i -X PUT http://localhost:5189/notes/1 -H "Authorization: Bearer $ADMIN" -H "Content-Type: application/json" -d '{"title":"Edited by admin","body":""}'
HTTP/1.1 403 Forbidden
$ curl -i -X POST http://localhost:5189/notes -H "Authorization: Bearer $BOB" -H "Content-Type: application/json" -d '{"title":"Buy milk","body":"and spam"}'
HTTP/1.1 201 Created
Location: /notes/2
{
  "id": 2,
  "title": "Buy milk",
  "body": "and spam",
  "ownerId": "7885ca76-9ca1-4b93-9a32-c26f18ac1c23",
  "updatedAt": "2026-12-22T04:29:31.1714934Z",
  "mine": true
}
$ curl -i -X DELETE http://localhost:5189/notes/2 -H "Authorization: Bearer $ADMIN"
HTTP/1.1 204 No Content
```

And in the server's log, the admin's delete of someone else's note:

```text
warn: Note[0]
      Admin a120bab5-7439-4455-b063-b8e107bdf636 deleted note 2 owned by 7885ca76-9ca1-4b93-9a32-c26f18ac1c23
```

For the tests, a test project next to the API (`global.json` at the solution's root selects the Microsoft Testing Platform runner; A19 explains the test runners):

```json
{
  "test": {
    "runner": "Microsoft.Testing.Platform"
  }
}
```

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
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\NotesApi\NotesApi.csproj" />
  </ItemGroup>

</Project>
```

```bash
dotnet sln add NotesApi/NotesApi.csproj NotesApi.Tests/NotesApi.Tests.csproj
```

`NoteRulesTests.cs` and `ApiFactory.cs` are shown above, under "Testing authorization rules".

```csharp
// ApiTests.cs: the same rules, through HTTP, with real users and real tokens.
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Routing;
using Microsoft.Extensions.DependencyInjection;

public sealed class ApiTests : IAsyncLifetime
{
    readonly ApiFactory _factory = new();
    HttpClient _ada = null!, _bob = null!, _admin = null!;
    int _adasNote;

    public async ValueTask InitializeAsync()
    {
        _ada = await LoginAsync("ada@example.com", "analytical engines", register: true);
        _bob = await LoginAsync("bob@example.com", "difference engines", register: true);
        _admin = await LoginAsync(ApiFactory.AdminEmail, ApiFactory.AdminPassword, register: false);
        var created = await _ada.PostAsJsonAsync("/notes", new NoteInput("Loop ideas", "Use the cards twice."), Ct);
        _adasNote = (await created.Content.ReadFromJsonAsync<NoteView>(Ct))!.Id;
    }

    public ValueTask DisposeAsync() => _factory.DisposeAsync();

    static CancellationToken Ct => TestContext.Current.CancellationToken;

    async Task<HttpClient> LoginAsync(string email, string password, bool register)
    {
        var client = _factory.CreateClient();
        if (register)
            (await client.PostAsJsonAsync("/auth/register", new Credentials(email, password), Ct)).EnsureSuccessStatusCode();
        var login = await client.PostAsJsonAsync("/auth/login", new Credentials(email, password), Ct);
        login.EnsureSuccessStatusCode();
        var token = (await login.Content.ReadFromJsonAsync<AccessToken>(Ct))!.Token;
        client.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);
        return client;
    }

    [Theory]
    [InlineData("/notes")]
    [InlineData("/me")]
    [InlineData("/admin/notes")]
    public async Task Nothing_but_auth_answers_without_a_token(string path)
    {
        var response = await _factory.CreateClient().GetAsync(path, Ct);
        Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode);
    }

    [Fact]
    public void Only_the_auth_endpoints_allow_anonymous_callers()
    {
        var endpoints = _factory.Services.GetRequiredService<EndpointDataSource>().Endpoints.OfType<RouteEndpoint>();
        var open = endpoints.Where(e => e.Metadata.GetMetadata<IAllowAnonymous>() is not null)
                            .Select(e => e.RoutePattern.RawText).ToList();
        Assert.NotEmpty(open);
        Assert.All(open, path => Assert.StartsWith("/auth/", path));
    }

    [Fact]
    public async Task A_stranger_gets_404_for_a_note_that_exists()
    {
        Assert.Equal(HttpStatusCode.NotFound, (await _bob.GetAsync($"/notes/{_adasNote}", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await _bob.DeleteAsync($"/notes/{_adasNote}", Ct)).StatusCode);
        Assert.Empty((await _bob.GetFromJsonAsync<NoteView[]>("/notes", Ct))!);
    }

    [Fact]
    public async Task Sharing_needs_the_feature_and_gives_read_only_access()
    {
        var share = new ShareInput("bob@example.com");
        Assert.Equal(HttpStatusCode.Forbidden, (await _ada.PostAsJsonAsync($"/notes/{_adasNote}/shares", share, Ct)).StatusCode);

        var grant = await _admin.PostAsync("/admin/users/ada@example.com/features/sharing", null, Ct);
        Assert.Equal(HttpStatusCode.NoContent, grant.StatusCode);
        var ada = await LoginAsync("ada@example.com", "analytical engines", register: false);   // a new token, with the claim
        Assert.Equal(HttpStatusCode.NoContent, (await ada.PostAsJsonAsync($"/notes/{_adasNote}/shares", share, Ct)).StatusCode);

        var read = await _bob.GetFromJsonAsync<NoteView>($"/notes/{_adasNote}", Ct);
        Assert.False(read!.Mine);
        var edit = await _bob.PutAsJsonAsync($"/notes/{_adasNote}", new NoteInput("Mine now", ""), Ct);
        Assert.Equal(HttpStatusCode.Forbidden, edit.StatusCode);
        Assert.Single((await _bob.GetFromJsonAsync<NoteView[]>("/notes", Ct))!);
    }

    [Fact]
    public async Task Admins_see_everything_and_delete_but_cannot_edit()
    {
        Assert.Equal(HttpStatusCode.Forbidden, (await _ada.GetAsync("/admin/notes", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await _admin.GetAsync("/admin/notes", Ct)).StatusCode);

        var edit = await _admin.PutAsJsonAsync($"/notes/{_adasNote}", new NoteInput("Edited by admin", ""), Ct);
        Assert.Equal(HttpStatusCode.Forbidden, edit.StatusCode);
        Assert.Equal(HttpStatusCode.NoContent, (await _admin.DeleteAsync($"/notes/{_adasNote}", Ct)).StatusCode);
        Assert.Equal(HttpStatusCode.NotFound, (await _ada.GetAsync($"/notes/{_adasNote}", Ct)).StatusCode);
    }

    [Fact]
    public async Task The_owner_comes_from_the_token()
    {
        var mine = await _bob.PostAsJsonAsync("/notes", new { title = "Mine", body = "", ownerId = "someone-else" }, Ct);
        var note = await mine.Content.ReadFromJsonAsync<NoteView>(Ct);
        Assert.True(note!.Mine);
    }
}
```

```text
$ dotnet test
Running tests from /Users/you/code/NotesApi/NotesApi.Tests/bin/Debug/net10.0/NotesApi.Tests.dll (net10.0|x64)
/Users/you/code/NotesApi/NotesApi.Tests/bin/Debug/net10.0/NotesApi.Tests.dll (net10.0|x64) passed (8s 793ms)
Test run summary: Passed!
  total: 22
  failed: 0
  succeeded: 22
  skipped: 0
  duration: 9s 095ms
```
:::

> [!CHALLENGE]
> Add groups: a user can create a group, add members, and share a note with a whole group. The read rule becomes "owner, or shared with me, or shared with a group I'm in, or admin". Update the handler, the list query and the table of tests together, and add an HTTP test where someone *leaves* a group and loses access straight away.

## Quick reference

| You want | Write |
|---|---|
| Closed by default | `AddAuthorizationBuilder().SetFallbackPolicy(new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build())` |
| Open one endpoint or group | `.AllowAnonymous()` |
| A named policy | `.AddPolicy("Admin", p => p.RequireRole("admin"))`, `RequireClaim("feature", "sharing")`, `RequireAssertion(...)` |
| Use a policy | `.RequireAuthorization("Admin")` on an endpoint or group; `[Authorize(Policy = "Admin")]` |
| Roles in Identity | `.AddRoles<IdentityRole>()`, `RoleManager.CreateAsync`, `UserManager.AddToRoleAsync` |
| Roles from a JWT | `RoleClaimType = "role"` in `TokenValidationParameters` |
| Check a role in code | `user.IsInRole("admin")` |
| Per-user claims | `UserManager.AddClaimAsync(user, new Claim(type, value))`, `GetClaimsAsync` |
| Rules about one item | `AuthorizationHandler<OperationAuthorizationRequirement, Note>`, `IAuthorizationService.AuthorizeAsync(user, note, op)` |
| Can't read it | `404`; can read but not do this: `Results.Forbid()` (`403`) |
| Your own requirement | `class R : IAuthorizationRequirement`, `AuthorizationHandler<R>`, `.AddRequirements(new R())` |
| Revoke tokens now | security stamp claim + a handler that compares it; `UserManager.UpdateSecurityStampAsync` |

## Self-check

**Q1.** What does a fallback policy do, and why is it safer than adding `.RequireAuthorization()` to each endpoint?

:::answer
It's the policy used by every endpoint that has no authorization rules of its own. With it requiring a logged-in user, a new endpoint is closed until someone deliberately opens it with `AllowAnonymous`. Adding `.RequireAuthorization()` endpoint by endpoint means a forgotten call is an open endpoint, and nothing tells you.
:::

**Q2.** Why can't "only the owner may edit a note" be a policy on the endpoint?

:::answer
Policies on an endpoint are checked before the handler runs, when the note hasn't been loaded, so they can't know who owns it. The rule depends on the resource, so it's checked after loading it, with `IAuthorizationService.AuthorizeAsync(user, note, operation)` and a handler for notes.
:::

**Q3.** Bob asks for a note that exists but isn't his. Why should he get 404 rather than 403?

:::answer
A 403 confirms the note exists. With guessable ids, Bob could probe which notes exist, count them, or watch them change. A 404 looks exactly like "no such note". (Once a note is shared with him, he may see it, so refusing an edit with 403 gives nothing away.)
:::

**Q4.** An admin removes Carol's `admin` role. Why can Carol still use admin endpoints for a while, and what are two ways to limit that?

:::answer
Her JWT was issued with a `role: admin` claim, and the API trusts the token's signature without looking anything up, so the claim stands until the token expires. Keep access tokens short-lived (minutes), and for changes that must apply at once, check something the server can change on each request, such as Identity's security stamp (practice 3).
:::

**Q5.** Why test authorization rules both with a table of handler tests and with HTTP tests?

:::answer
The handler tests check the rules themselves, fast and exhaustively: every person and every operation. The HTTP tests check the wiring: that each endpoint actually calls the check, that policies are on the right groups, that the fallback covers new endpoints. Either kind alone misses the other's bugs.
:::
