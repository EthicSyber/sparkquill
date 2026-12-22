---
title: "L23: Middleware & logging"
group: "Arc 5: Real .NET"
summary: ILogger, the request pipeline and validation.
---
## Why

In the console, you see what the game does. A server runs somewhere else, for people you don't know, while you sleep. Someone writes: "It said error yesterday evening." What do you look at?

And when something does go wrong, what does the *caller* get? Right now it's a text here, an empty answer there. A program can't do much with either.

This lesson gives the server a memory of what happened, one shape for every error, and a guard who checks requests at the door.

## Pseudocode

- Every request is logged on one line: what, the answer, how long it took. Every fight too.
- That happens in *middleware*: code that every request passes through.
- Every error, from a bad name to a crash, is a `ProblemDetails`.
- Rules like "a name has at most 20 characters" are written on the contract, and checked before your code runs.

## Walkthrough

This lesson starts from the end of L22.

### Step 1: `LogMessages.cs`

```csharp
namespace PocketQuest.Server;

// Every message the server logs, with its level and its named values. The compiler writes the methods.
public static partial class LogMessages
{
    [LoggerMessage(LogLevel.Information, "Hero {HeroId} fought a {Enemy}: won {Won} in {Rounds} rounds, {HpLeft} HP left")]
    public static partial void BattleFought(this ILogger logger, int heroId, EnemyKind enemy, bool won, int rounds, int hpLeft);

    [LoggerMessage(LogLevel.Warning, "Hero {HeroId} was changed by another request during a fight")]
    public static partial void BattleConflict(this ILogger logger, int heroId);

    [LoggerMessage(LogLevel.Information, "{Method} {Path} gave {Status} in {Milliseconds:F1} ms")]
    public static partial void RequestDone(this ILogger logger, string method, string path, int status, double milliseconds);
}
```

The class and the methods are `partial`: you write the first line, and the compiler writes the rest. It checks that each name in the message has a parameter.

### Step 2: `RequestLog.cs`

```csharp
using System.Diagnostics;

namespace PocketQuest.Server;

// meaning: middleware = code around every request. `next` is the rest of the pipeline.
public sealed class RequestLog(RequestDelegate next, ILogger<RequestLog> logger)
{
    public async Task InvokeAsync(HttpContext context)
    {
        long start = Stopwatch.GetTimestamp();
        context.Response.Headers["X-Request-Id"] = context.TraceIdentifier;    // before the answer starts

        await next(context);    // everything else the server does happens here

        logger.RequestDone(
            context.Request.Method,
            context.GetEndpoint() is RouteEndpoint route ? route.RoutePattern.RawText ?? "/" : "(no such page)",
            context.Response.StatusCode,
            Stopwatch.GetElapsedTime(start).TotalMilliseconds);
    }
}
```

### Step 3: `Problems.cs`

```csharp
using Microsoft.AspNetCore.Http.HttpResults;

namespace PocketQuest.Server;

public static class Problems
{
    public static ProblemHttpResult Conflict(string detail) =>
        TypedResults.Problem(detail, statusCode: StatusCodes.Status409Conflict);
}
```

### Step 4: Rules on the contract

In `Contracts.cs`, add `using System.ComponentModel.DataAnnotations;`:

```csharp
public sealed record NewHero(
    [Required]
    [StringLength(20)]
    [RegularExpression(@"[\p{L}\p{N}][\p{L}\p{N} '\-]*", ErrorMessage = "Use letters, digits, spaces, ' and -, and start with a letter or a digit.")]
    string Name);
```

```csharp
public sealed record BattleRequest([Range(1, int.MaxValue)] int HeroId, EnemyKind Enemy, bool Elite = false);
```

`\p{L}` is any letter in any language, so *Żaneta* and *李* can play too.

### Step 5: `Program.cs`

Before `builder.Build()`:

```csharp
builder.Services.AddValidation();        // checks the attributes in Contracts.cs before an endpoint runs
builder.Services.AddProblemDetails();    // one shape for every error
```

and right after it:

```csharp
app.UseMiddleware<RequestLog>();    // the outermost layer, so it sees every answer
app.UseExceptionHandler();          // an exception becomes a 500 without details
app.UseStatusCodePages();           // an empty 404 becomes a problem too
```

### Step 6: The endpoints

In `CreateAsync`, delete the check on the length of the name. It's done before you get there. Write `Problems.Conflict(...)` for `TypedResults.Conflict(...)`, and the return type becomes `Results<Created<HeroResponse>, ProblemHttpResult>`.

`FightAsync` also logs:

```csharp
private static async Task<Results<Ok<BattleReport>, NotFound, ProblemHttpResult>> FightAsync(
    BattleRequest request, QuestDb db, Random dice, TimeProvider time, ILogger<BattleRequest> logger, CancellationToken stop)
{
    if (await db.Heroes.FirstOrDefaultAsync(hero => hero.Id == request.HeroId, stop) is not HeroRow row)
        return TypedResults.NotFound();
    if (row.Hp == 0) return Problems.Conflict($"{row.Name} is dead.");

    Hero hero = row.ToHero(dice);
    BattleReport report = AutoBattle.Fight(hero, Enemy.Spawn(request.Enemy, request.Elite, dice));
    row.Update(hero);
    row.Battles.Add(new BattleRow(request.Enemy, report, time.GetUtcNow().UtcDateTime));
    try
    {
        await db.SaveChangesAsync(stop);    // the hero and the battle: both, or neither
    }
    catch (DbUpdateConcurrencyException)
    {
        logger.BattleConflict(row.Id);
        return Problems.Conflict($"{row.Name} is in another fight right now. Try again.");
    }
    logger.BattleFought(row.Id, request.Enemy, report.Won, report.Rounds, report.HpLeft);
    return TypedResults.Ok(report);
}
```

### Step 7: How much to log

In `appsettings.json`:

```json
{
  "ConnectionStrings": {
    "Quest": "Data Source=quest.db"
  },
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning",
      "Microsoft.EntityFrameworkCore": "Warning",
      "Microsoft.EntityFrameworkCore.Database.Command": "Critical",
      "Microsoft.EntityFrameworkCore.Update": "Critical"
    }
  },
  "AllowedHosts": "*"
}
```

EF Core logs every query, which is a lot. It also logs an error for each name that's taken, before you get to catch it. Those two are turned down. If saving fails for a reason you *don't* catch, you'll still see it, because the exception handler logs it.

### Step 8: Try it

```text
info: PocketQuest.Server.RequestLog[1048922150]
      POST /heroes/ gave 201 in 199.3 ms
info: PocketQuest.Server.RequestLog[1048922150]
      GET /heroes/{id:int} gave 404 in 39.0 ms
info: PocketQuest.Server.BattleRequest[515183688]
      Hero 1 fought a Slime: won True in 2 rounds, 38 HP left
info: PocketQuest.Server.RequestLog[1048922150]
      POST /battle gave 200 in 59.7 ms
```

A hero called `<script>`:

```json
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.5.1",
  "title": "One or more validation errors occurred.",
  "status": 400,
  "errors": {
    "Name": ["Use letters, digits, spaces, ' and -, and start with a letter or a digit."]
  },
  "traceId": "00-1e75b2c2d249874be0425b956429bc82-8a6db3b19e1eb614-02"
}
```

And a real crash. Stop the server, delete the `Battles` table with a database tool, start it, and fight:

```json
{
  "type": "https://tools.ietf.org/html/rfc9110#section-15.6.1",
  "title": "Internal Server Error",
  "status": 500,
  "traceId": "00-c2beaabe1c57e4ac2111d9580a3c2cd8-9f9ebc75e76f7235-02"
}
```

while the log has the whole story:

```text
fail: Microsoft.AspNetCore.Diagnostics.ExceptionHandlerMiddleware[1]
      An unhandled exception has occurred while executing the request.
      Microsoft.EntityFrameworkCore.DbUpdateException: An error occurred while saving the entity changes. See the inner exception for details.
       ---> Microsoft.Data.Sqlite.SqliteException (0x80004005): SQLite Error 1: 'no such table: Battles'.
```

Delete `quest.db` afterwards, and you'll get a fresh one.

### Step 9: Tests

In `ServerTests`, `StartWith` makes a server with any dice you like:

```csharp
private WebApplicationFactory<Program> StartWith(Random dice) => new WebApplicationFactory<Program>().WithWebHostBuilder(host =>
{
    host.UseSetting("ConnectionStrings:Quest", $"Data Source={Path.Combine(_folder, "test.db")};Pooling=False");
    host.ConfigureTestServices(services => services.AddSingleton(dice));
});
```

The constructor calls `StartWith(new LoadedDice(0.999))`. The new tests:

```csharp
[InlineData("")]
[InlineData("<script>")]
[InlineData("A name that goes on and on")]
public async Task A_bad_name_is_a_problem_with_the_name(string name)
{
    HttpResponseMessage response = await _client.PostAsJsonAsync("/heroes", new { name });

    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    Assert.Equal("application/problem+json", response.Content.Headers.ContentType?.MediaType);
    JsonElement problem = await response.Content.ReadFromJsonAsync<JsonElement>();
    Assert.True(problem.GetProperty("errors").TryGetProperty("Name", out _));
}
```

```csharp
public async Task A_bug_doesnt_tell_the_caller_our_secrets()
{
    await _client.PostAsJsonAsync("/heroes", new { name = "Ari" });
    using WebApplicationFactory<Program> broken = StartWith(new BrokenDice());

    HttpResponseMessage response = await broken.CreateClient().PostAsJsonAsync("/battle", new { heroId = 1, enemy = "Slime" });

    Assert.Equal(HttpStatusCode.InternalServerError, response.StatusCode);
    Assert.DoesNotContain("secret", await response.Content.ReadAsStringAsync());
}
```

```csharp
private sealed class BrokenDice : Random
{
    public override int Next(int minValue, int maxValue) => throw new InvalidOperationException("a secret detail");
}
```

The first one is a `[Theory]`, and the second a `[Fact]`.

## How it works

### The pipeline

A request passes through the middleware in the order you added it, reaches the endpoint, and the answer comes back through the same layers in **reverse**:

```text
request  ──▶ RequestLog ──▶ ExceptionHandler ──▶ StatusCodePages ──▶ your endpoint
answer   ◀── RequestLog ◀── ExceptionHandler ◀── StatusCodePages ◀──┘
```

What stands before `await next(context)` runs on the way in, and what stands after it on the way out. That's how `RequestLog` can measure the time.

The order matters. `RequestLog` is outside the exception handler, so when an endpoint crashes, it sees a finished 500. Swap the two, and the exception flies past the line that logs. I tried it: the crash is missing from the request log, and it's the one request you'd be looking for.

> [!PITFALL]
> **Set headers before `next`.** Once the first byte of the answer has been sent, the headers are gone. Changing them then throws an exception.

### Logs are data

It's tempting to write `logger.LogInformation($"Hero {id} fought a {enemy}")`. You'd get a sentence, and sentences are hard to search.

With named values, the message and the values stay apart. The console shows you a sentence. Set `Logging:Console:FormatterName` to `json`, as you would on a real server, and you see what's underneath:

```json
{
  "LogLevel": "Information",
  "Category": "PocketQuest.Server.BattleRequest",
  "Message": "Hero 1 fought a Slime: won True in 1 rounds, 40 HP left",
  "State": { "HeroId": 1, "Enemy": "Slime", "Won": true, "Rounds": 1, "HpLeft": 40 }
}
```

(It's all on one line, and I left out a few fields.) Now you can ask for *every fight of hero 1 that was lost*. This is called **structured logging**.

### Levels

| Level | For |
|---|---|
| `Debug` | details while you're looking for something |
| `Information` | normal events: a fight, a request |
| `Warning` | odd, but handled: two fights at once |
| `Error` | something failed, and somebody should look |
| `Critical` | the server can't go on |

`appsettings.json` says which level you want to see for each category, and a category is usually a class. If everything is an error, nobody looks at errors.

### What not to log

Passwords, tokens, whole requests, anything private. A log is copied to many places and kept for a long time.

`RequestLog` writes the route, `/heroes/{id:int}`, and not the address that was typed, for two reasons. All requests for a hero can be counted together. And what a stranger typed doesn't end up in your log. A name with a line break in it could otherwise fake a line of its own.

### One shape for every error

`ProblemDetails` is a standard (RFC 9457), so a client needs only one way to read errors. Yours come from four places: `Problems.Conflict`, the validation, `UseStatusCodePages` for empty 404s, and `UseExceptionHandler` for crashes.

The 500 says nothing about tables or SQLite. An attacker would love to know. The `traceId` is all the caller needs: they send it to you, and you find the same id in the log.

### Validation has two halves

Attributes check the **shape**: is there a name, is it too long. They need nothing but the request. *Is the name taken?* needs the database, so it stays in the endpoint, and it's a 409.

`AddValidation` checks before your method runs. By the time `CreateAsync` starts, the name is fine.

> [!INTERVIEW]
> "What is middleware, and why does the order matter?" Code around every request, each layer calling the next. A layer only sees what happens inside it, so an exception handler must be outside whatever may throw. And "Why not use string interpolation in log messages?" The values would be lost inside the text, and the text is built even when that level is switched off.

> [!CHALLENGE]
> 1. Someone's script sends a thousand fights a minute. ASP.NET Core has a **rate limiter** built in. Allow five fights per ten seconds for each address, and answer 429 after that.
> 2. Think about it: `BattleFought` logs the hero's id. The name would be nicer to read. Why the id?

> [!CHECK]
> - In which order do three middlewares see the answer?
> - What do you gain from `{HeroId}` in a message, compared with `$"{heroId}"`?
> - Why does the 500 say so little?
> - Which rules belong on the contract, and which in the endpoint?

## Solution: five fights in ten seconds

Try the challenge before reading this.

**1.** With `using System.Threading.RateLimiting;`:

```csharp
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddPolicy("battle", context => RateLimitPartition.GetFixedWindowLimiter(
        context.Connection.RemoteIpAddress?.ToString() ?? "unknown",    // each address has its own counter
        _ => new FixedWindowRateLimiterOptions { PermitLimit = 5, Window = TimeSpan.FromSeconds(10) }));
});
```

`app.UseRateLimiter();` goes after `UseStatusCodePages`, and the endpoint asks for the policy:

```csharp
app.MapPost("/battle", FightAsync).RequireRateLimiting("battle");
```

Five fights give 200, and the sixth:

```text
{"title":"Too Many Requests","status":429,"traceId":"00-19f893495053b392e2d24e65e1966977-793ac7878e57a405-02"}
```

`UseStatusCodePages` made that one, without being told. If your server is behind a proxy, every request seems to come from the proxy's address. ASP.NET Core's *forwarded headers* middleware sorts that out.

**2.** An id is short, never changes, and can't contain anything odd. A name was typed by a stranger, and may be a real person's. If you need it, look it up by the id.

## Checkpoint

L23 done: a server that tells you what it did, says clearly what's wrong with a request, and keeps its secrets when it crashes. Next: **L24, Ship it**, the last lesson. The game leaves your computer.
