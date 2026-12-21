---
title: "A5: Middleware and the request pipeline"
group: "Part 1: The web and APIs"
summary: How the pipeline works, built-in middleware and its order, writing custom middleware, short-circuiting, and endpoint filters.
decks: [http-status-codes]
---
## What you'll learn

- The request pipeline as a chain of nested functions
- The built-in middleware and the order it must go in
- Writing inline middleware with `app.Use`, and class-based middleware
- Short-circuiting a request
- Endpoint filters: middleware for one endpoint or group
- Request timing and correlation IDs

## The pipeline

Every request passes through a chain of **middleware**: small components that each get a chance to act **before** and **after** the rest of the chain. The endpoint you mapped sits at the very end.

```text
request  →  [ exception handler → HTTPS redirect → routing → auth → your middleware → endpoint ]
response ←  [ exception handler ← HTTPS redirect ← routing ← auth ← your middleware ← endpoint ]
```

Each middleware is like a function that receives the request and a `next` delegate. It can:

- do something, then call `next` to pass the request on,
- do something **after** `next` returns (the response is on its way back),
- or **not** call `next` at all and answer the request itself (short-circuit).

```csharp
var app = WebApplication.CreateBuilder(args).Build();

app.Use(async (context, next) =>
{
    Console.WriteLine($"→ {context.Request.Method} {context.Request.Path}");
    await next(context);                                   // everything later in the pipeline runs here
    Console.WriteLine($"← {context.Response.StatusCode}");
});

app.MapGet("/", () => "hello");
app.Run();
```

> [!PYTHON]
> Exactly like a Starlette/FastAPI `@app.middleware("http")` function, or a Django middleware's `__call__`: do work, `await call_next(request)`, do more work.

## Order matters

Middleware runs in the order you **add** it. The usual order, which the templates follow:

```csharp
app.UseExceptionHandler();      // 1. outermost: catches exceptions from everything below
app.UseHsts();                  //    (production only) tell browsers to use HTTPS
app.UseHttpsRedirection();      // 2. http → https
app.UseStaticFiles();           // 3. serve wwwroot/ files and stop there
app.UseRouting();               // 4. work out which endpoint matches (implicit if you omit it)
app.UseCors();                  // 5. CORS headers, after routing
app.UseAuthentication();        // 6. who are you?
app.UseAuthorization();         // 7. are you allowed? (needs routing + authentication first)
app.UseRateLimiter();           // 8. throttling, per endpoint policy
// 9. endpoints: app.MapGet(...), app.MapGroup(...)
```

> [!PITFALL]
> `UseAuthorization()` before `UseAuthentication()` means every request looks anonymous, so `[Authorize]` endpoints return 401 even with a valid token. If something "just doesn't work", check the order first.

| Middleware | What it does |
|---|---|
| `UseExceptionHandler` | turns unhandled exceptions into a 500 response (ProblemDetails with `AddProblemDetails`) |
| `UseStatusCodePages` | gives empty 4xx/5xx responses a body |
| `UseHttpsRedirection` | redirects http to https |
| `UseStaticFiles` | serves files from `wwwroot/` |
| `UseCors` | adds cross-origin headers for browsers |
| `UseAuthentication` / `UseAuthorization` | sign-in and permission checks (A11, A12) |
| `UseRateLimiter` | limits requests per client or endpoint |
| `UseResponseCompression` | gzip/brotli responses |
| `UseOutputCache` | caches whole responses (A10) |

## Short-circuiting

A middleware that doesn't call `next` ends the request right there:

```csharp
app.Use(async (context, next) =>
{
    if (context.Request.Headers.ContainsKey("X-Block-Me"))
    {
        context.Response.StatusCode = StatusCodes.Status403Forbidden;
        await context.Response.WriteAsync("Blocked.");
        return;                                            // no next(): later middleware and the endpoint never run
    }
    await next(context);
});
```

> [!PITFALL]
> Once the response has **started** (headers sent, usually because something wrote to the body), you can't change the status code or headers any more. Set headers before calling `next`, or use `context.Response.OnStarting(...)` to set them at the last moment.

## Class-based middleware

For anything bigger than a few lines, or anything that needs services, write a class:

```csharp
public sealed class ServerHeaderMiddleware(RequestDelegate next)
{
    public async Task InvokeAsync(HttpContext context, ILogger<ServerHeaderMiddleware> log)   // services can be method parameters
    {
        context.Response.OnStarting(() =>
        {
            context.Response.Headers["X-Powered-By"] = "SparkQuill Books";
            return Task.CompletedTask;
        });
        await next(context);
    }
}

app.UseMiddleware<ServerHeaderMiddleware>();
```

The constructor runs **once** (middleware is effectively a singleton), so put scoped services like a `DbContext` in the `InvokeAsync` parameters, not the constructor.

A tidy convention is an extension method, so `Program.cs` reads like the built-ins:

```csharp
public static class ServerHeaderExtensions
{
    public static IApplicationBuilder UseServerHeader(this IApplicationBuilder app) =>
        app.UseMiddleware<ServerHeaderMiddleware>();
}
```

## Endpoint filters

Middleware runs for **every** request. An **endpoint filter** runs only for the endpoints you attach it to, and it can see the endpoint's **arguments** after binding:

```csharp
books.MapPost("/", (CreateBookRequest request, IBookRepository repo) => { /* ... */ })
     .AddEndpointFilter(async (ctx, next) =>
     {
         var request = ctx.GetArgument<CreateBookRequest>(0);
         if (request.Year > DateTime.UtcNow.Year)
             return Results.ValidationProblem(new Dictionary<string, string[]>
             {
                 ["year"] = ["A book can't be published in the future."],
             });
         return await next(ctx);
     });
```

Attach a filter to a whole group with `app.MapGroup("/admin").AddEndpointFilter(...)`.

| Use | When |
|---|---|
| middleware | applies to all (or most) requests: logging, headers, exceptions, correlation IDs |
| endpoint filter | applies to specific endpoints and needs their arguments: extra validation, auditing a write |

## Practice

**1.** Write inline middleware that adds an `X-Response-Time-Ms` header to every response.

:::solution
```csharp
app.Use(async (context, next) =>
{
    long start = Stopwatch.GetTimestamp();
    context.Response.OnStarting(() =>
    {
        double ms = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        context.Response.Headers["X-Response-Time-Ms"] = ms.ToString("0.0", CultureInfo.InvariantCulture);
        return Task.CompletedTask;
    });
    await next(context);
});
```
`OnStarting` sets the header just before the response begins, which is the last moment headers can still change. Add `using System.Diagnostics;` and `using System.Globalization;`.
:::

**2.** Add a "maintenance mode" switch: when `Maintenance:Enabled` is true in configuration, every request except `GET /health` gets a `503` with a `Retry-After: 120` header.

:::solution
```csharp
app.MapGet("/health", () => "ok");

app.Use(async (context, next) =>
{
    bool on = context.RequestServices.GetRequiredService<IConfiguration>().GetValue("Maintenance:Enabled", false);
    if (on && !context.Request.Path.StartsWithSegments("/health"))
    {
        context.Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
        context.Response.Headers.RetryAfter = "120";
        await context.Response.WriteAsync("Down for maintenance. Back soon.");
        return;
    }
    await next(context);
});
```
Middleware added with `app.Use` runs before endpoint execution no matter where the `Map` call sits, because endpoints always run at the end of the pipeline.
:::

## Project: Request inspector

> [!PROJECT]
> Add three pieces of middleware to the Books API from A4:
> 1. **Correlation ID**: read `X-Correlation-Id` from the request if it's a sensible value (1–64 letters, digits or dashes), otherwise create one with `Guid.NewGuid().ToString("n")`. Put it on the response header, in `HttpContext.Items`, and in a logging scope so every log line for the request carries it.
> 2. **Timing**: measure each request and log `METHOD path → status in N ms` at Information, or Warning when it takes longer than a configurable `Inspector:SlowMs` (default 500).
> 3. **Errors**: `UseExceptionHandler` plus `AddProblemDetails`, so an exception returns ProblemDetails that include the correlation ID.
>
> Add `GET /slow` (waits 800 ms) and `GET /boom` (throws) to test it.

:::hint
`using (log.BeginScope("CorrelationId:{CorrelationId}", id))` around `await next(context)` adds the id to every log line written during the request, as a readable label in the console and as a named field in structured logs. Turn on scopes for the console with `builder.Logging.AddSimpleConsole(o => o.IncludeScopes = true);`.
:::

:::hint
`AddProblemDetails(o => o.CustomizeProblemDetails = ctx => ctx.ProblemDetails.Extensions["correlationId"] = ctx.HttpContext.Items["CorrelationId"])` adds a field to every problem response.
:::

:::solution Project solution
```csharp
using System.Diagnostics;
using System.Text.RegularExpressions;

var builder = WebApplication.CreateBuilder(args);
builder.Logging.AddSimpleConsole(o => { o.IncludeScopes = true; o.SingleLine = true; });
builder.Services.AddProblemDetails(o => o.CustomizeProblemDetails = ctx =>
    ctx.ProblemDetails.Extensions["correlationId"] = ctx.HttpContext.Items[CorrelationIdMiddleware.ItemKey]);

var app = builder.Build();

app.UseMiddleware<CorrelationIdMiddleware>();     // outermost: everything below gets the id
app.UseMiddleware<TimingMiddleware>();
app.UseExceptionHandler();

app.MapGet("/", () => "Books API with a request inspector");
app.MapGet("/slow", async () => { await Task.Delay(800); return "finally"; });
app.MapGet("/boom", string () => throw new InvalidOperationException("Something broke."));

app.Run();

public sealed partial class CorrelationIdMiddleware(RequestDelegate next, ILogger<CorrelationIdMiddleware> log)
{
    public const string Header = "X-Correlation-Id";
    public const string ItemKey = "CorrelationId";

    [GeneratedRegex("^[A-Za-z0-9-]{1,64}$")]
    private static partial Regex Valid();

    public async Task InvokeAsync(HttpContext context)
    {
        string? incoming = context.Request.Headers[Header];
        string id = incoming is not null && Valid().IsMatch(incoming) ? incoming : Guid.NewGuid().ToString("n");

        context.Items[ItemKey] = id;
        context.Response.OnStarting(() =>
        {
            context.Response.Headers[Header] = id;
            return Task.CompletedTask;
        });

        using (log.BeginScope("CorrelationId:{CorrelationId}", id))
        {
            await next(context);
        }
    }
}

public sealed class TimingMiddleware(RequestDelegate next, ILogger<TimingMiddleware> log, IConfiguration config)
{
    private readonly int _slowMs = config.GetValue("Inspector:SlowMs", 500);

    public async Task InvokeAsync(HttpContext context)
    {
        long start = Stopwatch.GetTimestamp();
        try
        {
            await next(context);
        }
        finally
        {
            double ms = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
            var level = ms > _slowMs ? LogLevel.Warning : LogLevel.Information;
            log.Log(level, "{Method} {Path} → {Status} in {Ms:0} ms",
                context.Request.Method, context.Request.Path, context.Response.StatusCode, ms);
        }
    }
}
```

Try it:

```bash
curl -si localhost:5000/ | grep -i correlation
curl -si localhost:5000/ -H 'X-Correlation-Id: my-test-1' | grep -i correlation   # echoes your id
curl -s localhost:5000/slow                                                      # Warning in the log
curl -s localhost:5000/boom | jq                                                 # 500 problem with correlationId
```
The id is validated before it's trusted: an attacker can't inject newlines or huge values into your logs through the header. `TimingMiddleware` logs in `finally`, so even requests that throw get timed (the exception handler sits **inside** it and turns the exception into a 500 first).
:::

> [!CHALLENGE]
> Make the correlation ID flow to outgoing calls: add a `DelegatingHandler` for `HttpClient` that copies `HttpContext.Items["CorrelationId"]` into the `X-Correlation-Id` header of every request your API makes.

## Quick reference

| Task | Code |
|---|---|
| inline middleware | `app.Use(async (ctx, next) => { ...; await next(ctx); ... });` |
| class middleware | `class M(RequestDelegate next) { Task InvokeAsync(HttpContext ctx) }` + `app.UseMiddleware<M>()` |
| short-circuit | set the status, write the body, `return;` without `next` |
| set headers safely | `ctx.Response.OnStarting(() => { ...; return Task.CompletedTask; })` |
| per-request data | `ctx.Items["Key"] = value;` |
| endpoint filter | `.AddEndpointFilter(async (ctx, next) => { ...; return await next(ctx); })` |
| filter argument | `ctx.GetArgument<T>(index)` |
| errors as ProblemDetails | `AddProblemDetails()` + `app.UseExceptionHandler()` |

More: [minimal APIs](/reference/minimal-apis), [logging](/reference/logging).

## Self-check

**Q1.** Your API returns 401 for a valid token. What's the first thing to check?

:::answer
The middleware order: `UseAuthentication()` must come before `UseAuthorization()`, and both after routing and before the endpoints.
:::

**Q2.** Why can't you set a response header after `await next(context)` in some requests?

:::answer
If the endpoint already started writing the body, the headers have been sent. Use `Response.OnStarting` to set headers just before they go out, or set them before calling `next`.
:::

**Q3.** When is an endpoint filter a better choice than middleware?

:::answer
When the logic applies only to certain endpoints and needs their bound arguments (for example, extra validation of a request body), rather than to every request.
:::
