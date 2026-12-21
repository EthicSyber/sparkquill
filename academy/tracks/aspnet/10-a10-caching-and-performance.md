---
title: "A10: Caching and performance"
group: "Part 2: Data"
summary: In-memory, distributed and output caching, HybridCache, response compression, and measuring before optimizing.
decks: [http-status-codes]
---
## What you'll learn

- Measuring first: load tests, percentiles, query counts and `dotnet-counters`
- The kinds of cache, and which layer each one saves
- `HybridCache`: in-memory plus distributed caching, with stampede protection
- Output caching for whole responses
- Invalidation: expiry, tags, and keeping cached data honest
- Response compression, and when not to use it

## Measure before you optimise

"It feels slow" isn't something you can fix, and a cache in the wrong place adds bugs without adding speed. Before changing anything, measure:

- **Throughput**: requests per second the server can handle.
- **Latency percentiles**: p50 (the typical request) and p95 or p99 (the slow ones your unluckiest users get). An average hides the slow tail.
- **What each request costs**: database queries, bytes sent, allocations.

A small load tester is about 30 lines with what you learned in M23: `Parallel.ForEachAsync` with a concurrency limit, a `Stopwatch` per request, and a sort to find the percentiles. The project's `load.cs` runs as a file-based app:

```bash
dotnet run load.cs -- http://localhost:5000/books 500 20     # 500 requests, 20 at a time
```

For a running server, `dotnet-counters` shows live numbers (requests per second, GC, thread pool queue length, exceptions):

```bash
dotnet tool install --global dotnet-counters
dotnet-counters monitor -n LibraryApi --counters Microsoft.AspNetCore.Hosting,System.Runtime
```

> [!WARNING]
> Measure a **Release** build (`dotnet run -c Release`), with logging at its production level, against realistic data. Debug builds and `Information`-level EF logging can be several times slower and point you at the wrong problem.

### Making a laptop look like production

SQLite runs inside the app, so a query costs microseconds. A real database is on another machine, and every command pays a network round trip, often 1 to 5 ms. The project has a tiny interceptor that adds that delay, switched on with `Database:LatencyMs`, so the measurements below include it:

```csharp
public sealed class SlowDatabase(TimeSpan latency) : DbCommandInterceptor
{
    public override async ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result,
        CancellationToken ct = default)
    {
        await Task.Delay(latency, ct);
        return result;
    }
}
```

## Where a cache can sit

| Cache | Stores | Saves | Lives in |
|---|---|---|---|
| Browser / HTTP cache (`Cache-Control`) | responses | the whole request | the client |
| **Output cache** | whole responses | your endpoint code, queries and serialisation | the server |
| **`HybridCache`** / `IMemoryCache` | data (objects) | the database call | server memory, plus Redis or SQL Server if configured |
| Database | query plans, pages | disk reads | the database |

The rule of thumb: cache as close to the user as you safely can. A response that's the same for everyone (a public book list) can be output-cached. Data that's shared but shown differently, or mixed with per-user parts, is cached as data.

## HybridCache

`HybridCache` (in the `Microsoft.Extensions.Caching.Hybrid` package) is the modern way to cache data in ASP.NET Core. It replaces hand-written `IMemoryCache` and `IDistributedCache` code with one call:

```csharp
builder.Services.AddHybridCache(options => options.DefaultEntryOptions = new HybridCacheEntryOptions
{
    Expiration = TimeSpan.FromMinutes(5),          // in the distributed cache, if there is one
    LocalCacheExpiration = TimeSpan.FromMinutes(5) // in this server's memory
});
```

```csharp
var author = await cache.GetOrCreateAsync(
    $"author:{id}",                                  // the key: everything the result depends on
    async token => await LoadAuthor(db, id, token),  // runs only on a miss
    tags: ["books"],                                 // for invalidating groups of entries
    cancellationToken: ct);
```

What it adds over a plain dictionary:

- **Two levels.** Entries live in the server's memory (fast) and, if you register a distributed cache such as Redis (`AddStackExchangeRedisCache`), there too, so several servers share it and a restart doesn't empty it.
- **Stampede protection.** When a popular entry expires, a hundred requests can miss at once and all hit the database together. `HybridCache` lets **one** of them run the factory while the others wait for its result.
- **Tags**, to remove many related entries at once.
- **Serialisation** handled for you when values go to the distributed cache.

The stampede protection is easy to see. After a loan clears the cache, 50 simultaneous requests for the author report:

```text
$ curl -s localhost:5000/stats
{"queries":10}
$ for i in $(seq 50); do curl -s -o /dev/null localhost:5000/reports/authors & done; wait
$ curl -s localhost:5000/stats
{"queries":11}
```

One query for 50 requests. With caching turned off, the same test went from 4 to 54: one query each.

> [!PITFALL]
> The cache key must include **everything** the result depends on. Cache `/orders` under the key `"orders"` and every user sees the first user's orders. Put the user id (and any other input) in the key, and never output-cache responses that depend on who's asking.

## Output caching

Output caching stores the whole HTTP response and replays it, so later requests never reach your endpoint at all:

```csharp
builder.Services.AddOutputCache(options =>
{
    options.AddPolicy("books", policy => policy
        .Expire(TimeSpan.FromSeconds(60))
        .SetVaryByQuery("after", "pageSize", "tag")    // a separate entry per page and filter
        .Tag("books"));
});

app.UseOutputCache();
app.MapGet("/books", ...).CacheOutput("books");
```

By default it only caches `GET` and `HEAD` requests that return `200` and aren't authenticated, and it doesn't cache responses that set cookies, which keeps you out of the worst trouble. It's in-memory per server; `AddStackExchangeRedisOutputCache` shares it through Redis.

## Invalidation

There are two hard problems in computer science: cache invalidation, naming things, and off-by-one errors. A cache that serves stale data is a bug, so decide for each entry how it stays honest:

- **Expiry**: the entry is thrown away after a time. Simple and safe when a little staleness is fine (a report can be a minute old).
- **Explicit removal** when the data changes: remove the key, or a whole **tag**.
- **Both**: remove on change, and expire anyway as a safety net in case some change path forgets.

The project does both. Borrowing a book changes "available copies", which appears in the book list, the author page and the report, so the loan endpoint clears everything tagged `books` from both caches:

```csharp
await cache.RemoveByTagAsync("books", ct);
await outputCache.EvictByTagAsync("books", ct);
```

```text
$ curl -s localhost:5000/authors/7
{"id":7,"name":"Margaret Lovelace","books":[{"id":62,"title":"The Engine of Garden","year":1905,"available":3},...
$ curl -s -X POST localhost:5000/loans -H 'Content-Type: application/json' -d '{"bookId":62,"memberId":1}'
{"id":1,"title":"The Engine of Garden","dueAt":"2027-01-11T04:27:11.2200171Z","left":2}
$ curl -s localhost:5000/authors/7
{"id":7,"name":"Margaret Lovelace","books":[{"id":62,"title":"The Engine of Garden","year":1905,"available":2},...
```

> [!NOTE]
> Invalidation only reaches caches the app knows about. A response that went out with `Cache-Control: public, max-age=3600` can sit in a browser or CDN for an hour whatever you do on the server. Use long client-side lifetimes only for things that never change at that URL, such as versioned static files.

## Response compression

JSON compresses very well. One page of 100 books:

```text
$ for e in identity gzip br; do curl -s -H "Accept-Encoding: $e" -o /dev/null -w "$e %{size_download} bytes\n" 'localhost:5000/books?pageSize=100'; done
identity 11455 bytes
gzip 1838 bytes
br 1951 bytes
```

84% smaller with gzip. (Brotli usually wins, but ASP.NET Core's default Brotli level is the fastest one; set `BrotliCompressionProviderOptions.Level` to trade CPU for size.)

```csharp
builder.Services.AddResponseCompression();   // gzip and Brotli
app.UseResponseCompression();
```

In production, compression is often better done by the reverse proxy or CDN in front of the app (nginx, Azure Front Door, Cloudflare), which frees your app's CPU.

> [!WARNING]
> `AddResponseCompression` is **off for HTTPS** by default, because compressing secret data (such as a CSRF token) together with text an attacker can influence leaks information through the compressed size: the BREACH and CRIME attacks. Only turn on `EnableForHttps` for responses that don't mix secrets with user input.

## Async all the way, and other free wins

Before reaching for a cache, check the basics. They're often the real problem:

- **Async everywhere** (M23): one `.Result` on a hot path can starve the thread pool under load, and then *everything* is slow.
- **No N+1** (A9): count the queries per request.
- **Project** to DTOs instead of loading whole entities, and use `AsNoTracking` for reads.
- **Page** big lists, with keyset pagination for deep pages.
- **Index** the columns you filter and sort by.

## Practice

**1.** A product page shows the product (same for everyone) and "Hello, Ada" with her basket count. Which parts can you cache, and how?

:::answer
Not the whole response with output caching: it includes per-user content. Cache the **product data** with `HybridCache` under a key like `product:{id}`, and build the per-user parts on each request (or load them in the browser with a separate call). Invalidate the product entry when the product is edited.
:::

**2.** Cache the result of `GetExchangeRateAsync(from, to)` for 10 minutes with `HybridCache`.

:::solution
```csharp
decimal rate = await cache.GetOrCreateAsync(
    $"fx:{from}:{to}",
    async token => await rates.GetExchangeRateAsync(from, to, token),
    new HybridCacheEntryOptions { Expiration = TimeSpan.FromMinutes(10),
                                  LocalCacheExpiration = TimeSpan.FromMinutes(10) },
    cancellationToken: ct);
```

Both currencies are in the key. Without `to`, a request for USD to EUR could return the cached USD to GBP rate.
:::

**3.** Your load test shows p50 of 8 ms and p95 of 900 ms. What does that suggest, and what would you look at?

:::answer
Most requests are fast, but about 1 in 20 is very slow: something occasional, not the normal path. Look for cache misses (a slow query on a miss, or a stampede when an entry expires), thread-pool starvation from blocking calls (`dotnet-counters`, thread pool queue length), garbage collection pauses, lock contention, or a slow external call with no timeout.
:::

## Project: Speed up the Library API

> [!PROJECT]
> Start from your A9 Library API:
> 1. Write `load.cs`, a load tester that reports requests per second, p50, p95, failures and how many SQL commands the server ran (from a `/stats` endpoint).
> 2. Add a `SlowDatabase` interceptor (a 2 ms delay per command) behind the `Database:LatencyMs` setting, and a `Caching:Enabled` switch.
> 3. Measure `/books`, `/authors/7` and `/reports/authors` with caching off.
> 4. Add output caching to `/books` (varying by its query parameters), `HybridCache` to the author page and the report, all tagged `books`, and clear the tag when a loan is made.
> 5. Measure again, and check that a loan still shows up straight away.

:::hint
Read the server's query total from `/stats` before and after the run and subtract. A per-request counter can miss queries that `HybridCache` runs on a different async flow.
:::

:::solution Project solution
Add the package:

```bash
dotnet add package Microsoft.Extensions.Caching.Hybrid
```

`SlowDatabase.cs` is shown above. `QueryCounter.cs` gains a total:

```csharp
// QueryCounter.cs
using System.Data.Common;
using Microsoft.EntityFrameworkCore.Diagnostics;

/// <summary>
/// Counts the SQL commands EF Core runs: per request, so each response can report it, and in
/// total. (HybridCache can run its factory outside the request's async flow, so only the total
/// sees those queries.)
/// </summary>
public sealed class QueryCounter : DbCommandInterceptor
{
    static readonly AsyncLocal<StrongBox> _current = new();
    static long _total;
    sealed class StrongBox { public int Count; }

    public static void Start() => _current.Value = new StrongBox();
    public static int Count => _current.Value?.Count ?? 0;
    public static long Total => Interlocked.Read(ref _total);

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result,
        CancellationToken ct = default)
    {
        Tick();
        return base.ReaderExecutingAsync(command, eventData, result, ct);
    }

    public override ValueTask<InterceptionResult<int>> NonQueryExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<int> result,
        CancellationToken ct = default)
    {
        Tick();
        return base.NonQueryExecutingAsync(command, eventData, result, ct);
    }

    static void Tick()
    {
        Interlocked.Increment(ref _total);
        if (_current.Value is { } box) Interlocked.Increment(ref box.Count);
    }
}
```

```csharp
// Program.cs
using System.Diagnostics;
using Microsoft.AspNetCore.OutputCaching;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Caching.Hybrid;

var builder = WebApplication.CreateBuilder(args);
bool caching = builder.Configuration.GetValue("Caching:Enabled", true);
int latencyMs = builder.Configuration.GetValue("Database:LatencyMs", 0);

builder.Services.AddProblemDetails();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddDbContext<LibraryDb>(options =>
{
    options.UseSqlite(builder.Configuration.GetConnectionString("Library"))
           .AddInterceptors(new QueryCounter())
           .UseAsyncSeeding(Seed.RunAsync);
    if (latencyMs > 0) options.AddInterceptors(new SlowDatabase(TimeSpan.FromMilliseconds(latencyMs)));
});

builder.Services.AddHybridCache(options => options.DefaultEntryOptions = new HybridCacheEntryOptions
{
    Expiration = TimeSpan.FromMinutes(5),          // in the distributed cache, if there is one
    LocalCacheExpiration = TimeSpan.FromMinutes(5) // in this server's memory
});
builder.Services.AddOutputCache(options =>
{
    options.AddPolicy("books", policy => policy
        .Expire(TimeSpan.FromSeconds(60))
        .SetVaryByQuery("after", "pageSize", "tag")
        .Tag("books"));
});
builder.Services.AddResponseCompression();          // gzip and Brotli; off for HTTPS by default

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();
app.UseResponseCompression();

// Every response says how many SQL commands it took and how long the server spent on it.
app.Use(async (context, next) =>
{
    QueryCounter.Start();
    long started = Stopwatch.GetTimestamp();
    context.Response.OnStarting(() =>
    {
        context.Response.Headers["X-Query-Count"] = QueryCounter.Count.ToString();
        context.Response.Headers["Server-Timing"] = $"app;dur={Stopwatch.GetElapsedTime(started).TotalMilliseconds:0.0}";
        return Task.CompletedTask;
    });
    await next(context);
});
app.UseOutputCache();

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<LibraryDb>().Database.MigrateAsync();
}

// Output caching: the whole response is stored, and later requests never reach this code.
var books = app.MapGet("/books", async (LibraryDb db, int after = 0, int pageSize = 20, string? tag = null) =>
{
    pageSize = Math.Clamp(pageSize, 1, 100);
    var query = db.Books.Where(b => b.Id > after);
    if (tag is not null) query = query.Where(b => b.Tags.Any(t => t.Name == tag));

    var items = await query
        .OrderBy(b => b.Id)
        .Take(pageSize)
        .Select(b => new BookSummary(b.Id, b.Title, b.Year, b.Author.Name,
                                     b.Tags.Select(t => t.Name).ToList(), b.Copies - b.OnLoan))
        .ToListAsync();
    int? next = items.Count == pageSize ? items[^1].Id : null;
    return Results.Ok(new { items, next });
});
if (caching) books.CacheOutput("books");

// HybridCache: cache the data, not the response. One database trip per key, however many
// requests arrive at once (stampede protection).
app.MapGet("/authors/{id:int}", async (int id, LibraryDb db, HybridCache cache, CancellationToken ct) =>
{
    var author = caching
        ? await cache.GetOrCreateAsync($"author:{id}", async token => await LoadAuthor(db, id, token),
                                       tags: ["books"], cancellationToken: ct)
        : await LoadAuthor(db, id, ct);
    return author is null ? Results.NotFound() : Results.Ok(author);
});

app.MapGet("/reports/authors", async (LibraryDb db, HybridCache cache, CancellationToken ct) =>
    caching
        ? await cache.GetOrCreateAsync("report:authors", async token => await AuthorReport(db, token),
                                       new HybridCacheEntryOptions { Expiration = TimeSpan.FromMinutes(1),
                                                                     LocalCacheExpiration = TimeSpan.FromMinutes(1) },
                                       tags: ["books"], cancellationToken: ct)
        : await AuthorReport(db, ct));

app.MapPost("/loans", async (LoanRequest request, LibraryDb db, TimeProvider clock,
                             HybridCache cache, IOutputCacheStore outputCache, CancellationToken ct) =>
{
    var book = await db.Books.FindAsync([request.BookId], ct);
    if (book is null) return Results.NotFound();
    if (!await db.Members.AnyAsync(m => m.Id == request.MemberId, ct))
        return Results.Problem(statusCode: 400, title: "No such member");
    if (book.OnLoan >= book.Copies)
        return Results.Problem(statusCode: 409, title: "No copies left", detail: $"All {book.Copies} copies of {book.Title} are on loan.");

    var now = clock.GetUtcNow().UtcDateTime;
    book.OnLoan++;
    book.Version++;
    var loan = new Loan { Book = book, MemberId = request.MemberId, LoanedAt = now, DueAt = now.AddDays(21) };
    db.Loans.Add(loan);
    try
    {
        await db.SaveChangesAsync(ct);
    }
    catch (DbUpdateConcurrencyException)
    {
        return Results.Problem(statusCode: 409, title: "Changed by someone else",
                               detail: "Another loan of this book was saved first. Try again.");
    }

    // "Available" copies changed: throw away everything cached that shows it.
    await cache.RemoveByTagAsync("books", ct);
    await outputCache.EvictByTagAsync("books", ct);
    return Results.Created($"/loans/{loan.Id}", new { loan.Id, book.Title, loan.DueAt, Left = book.Copies - book.OnLoan });
});

app.MapGet("/stats", () => new { queries = QueryCounter.Total });

app.Run();

static Task<AuthorDetails?> LoadAuthor(LibraryDb db, int id, CancellationToken ct) =>
    db.Authors
        .Where(a => a.Id == id)
        .Select(a => new AuthorDetails(a.Id, a.Name,
            a.Books.OrderBy(b => b.Year).Select(b => new AuthorBook(b.Id, b.Title, b.Year, b.Copies - b.OnLoan)).ToList()))
        .FirstOrDefaultAsync(ct);

static Task<List<AuthorStats>> AuthorReport(LibraryDb db, CancellationToken ct) =>
    db.Authors.OrderBy(a => a.Id)
        .Select(a => new AuthorStats(a.Name, a.Books.Count, a.Books.Min(b => b.Year), a.Books.Max(b => b.Year),
                                     a.Books.Sum(b => b.OnLoan)))
        .ToListAsync(ct);

public sealed record BookSummary(int Id, string Title, int Year, string Author, List<string> Tags, int Available);
public sealed record AuthorBook(int Id, string Title, int Year, int Available);
public sealed record AuthorDetails(int Id, string Name, List<AuthorBook> Books);
public sealed record AuthorStats(string Author, int Books, int First, int Latest, int OnLoan);
public sealed record LoanRequest(int BookId, int MemberId);
```

`Data.cs` and `Seed.cs` are unchanged from A9. The load tester, in its own folder:

```csharp
// load.cs: a tiny load tester. Run it with: dotnet run load.cs -- URL [requests] [concurrency]
using System.Diagnostics;

string url = args.Length > 0 ? args[0] : "http://localhost:5000/";
int total = args.Length > 1 ? int.Parse(args[1]) : 500;
int concurrency = args.Length > 2 ? int.Parse(args[2]) : 20;

using var http = new HttpClient();
await http.GetAsync(url);                                  // warm up: JIT, connections, first query

var stats = new Uri(new Uri(url), "/stats");             // the server's running total of SQL commands
long queriesBefore = await QueryTotal();
var times = new double[total];
int failures = 0;
var clock = Stopwatch.StartNew();
await Parallel.ForEachAsync(Enumerable.Range(0, total), new ParallelOptions { MaxDegreeOfParallelism = concurrency },
    async (i, ct) =>
    {
        long start = Stopwatch.GetTimestamp();
        using var response = await http.GetAsync(url, ct);
        await response.Content.ReadAsByteArrayAsync(ct);
        times[i] = Stopwatch.GetElapsedTime(start).TotalMilliseconds;
        if (!response.IsSuccessStatusCode) Interlocked.Increment(ref failures);
    });
clock.Stop();
long queries = await QueryTotal() - queriesBefore;

Array.Sort(times);
Console.WriteLine($"{total} requests, {concurrency} at a time: {total / clock.Elapsed.TotalSeconds:0} req/s, " +
                  $"p50 {times[total / 2]:0.0} ms, p95 {times[(int)(total * 0.95)]:0.0} ms, " +
                  $"{queries} SQL commands, {failures} failed");

async Task<long> QueryTotal()
{
    using var doc = System.Text.Json.JsonDocument.Parse(await http.GetStringAsync(stats));
    return doc.RootElement.GetProperty("queries").GetInt64();
}
```

Run the server with caching off and a 2 ms database, and measure:

```text
$ ASPNETCORE_ENVIRONMENT=Development Caching__Enabled=false Database__LatencyMs=2 dotnet run
$ dotnet run load.cs -- http://localhost:5000/books 500 20
500 requests, 20 at a time: 1170 req/s, p50 15.9 ms, p95 28.3 ms, 500 SQL commands, 0 failed
$ dotnet run load.cs -- http://localhost:5000/authors/7 500 20
500 requests, 20 at a time: 2419 req/s, p50 7.8 ms, p95 12.4 ms, 500 SQL commands, 0 failed
$ dotnet run load.cs -- http://localhost:5000/reports/authors 500 20
500 requests, 20 at a time: 1128 req/s, p50 16.6 ms, p95 29.3 ms, 500 SQL commands, 0 failed
```

Then with caching on (`Database__LatencyMs=2` only):

```text
$ dotnet run load.cs -- http://localhost:5000/books 500 20
500 requests, 20 at a time: 12625 req/s, p50 1.1 ms, p95 3.1 ms, 0 SQL commands, 0 failed
$ dotnet run load.cs -- http://localhost:5000/authors/7 500 20
500 requests, 20 at a time: 5709 req/s, p50 2.7 ms, p95 5.9 ms, 0 SQL commands, 0 failed
$ dotnet run load.cs -- http://localhost:5000/reports/authors 500 20
500 requests, 20 at a time: 3262 req/s, p50 5.2 ms, p95 10.6 ms, 0 SQL commands, 0 failed
```

| Endpoint | Without caching | With caching | Why |
|---|---|---|---|
| `/books` | 1,170 req/s, p95 28 ms | 12,625 req/s, p95 3 ms | output cache: the endpoint never runs |
| `/authors/7` | 2,419 req/s, p95 12 ms | 5,709 req/s, p95 6 ms | `HybridCache`: no query, but still runs the endpoint and serialises JSON |
| `/reports/authors` | 1,128 req/s, p95 29 ms | 3,262 req/s, p95 11 ms | the same, for a bigger result |

Your numbers will differ, but the shape won't: output caching skips the most work, data caching skips the database, and both took the SQL commands from 500 to 0. The real gain grows with the database's distance: a 2 ms round trip is a fast network.
:::

> [!CHALLENGE]
> Run Redis in Docker (`docker run -p 6379:6379 redis`), add `Microsoft.Extensions.Caching.StackExchangeRedis` with `AddStackExchangeRedisCache`, and run two copies of the API on different ports. Show that an entry cached by one is used by the other. Then make a loan on one server and ask the other for the author page straight away: is it fresh? Each server also keeps its own in-memory copy for `LocalCacheExpiration`, so find out what your version of `HybridCache` does with tags across servers, and decide how short the local lifetime should be.

## Quick reference

| You want | Write |
|---|---|
| Data cache | `builder.Services.AddHybridCache()`, then `cache.GetOrCreateAsync(key, factory, tags: [...])` |
| Lifetime | `new HybridCacheEntryOptions { Expiration = ..., LocalCacheExpiration = ... }` |
| Share between servers | `AddStackExchangeRedisCache(o => o.Configuration = "...")` |
| Remove an entry / a group | `cache.RemoveAsync(key)`, `cache.RemoveByTagAsync(tag)` |
| Cache whole responses | `AddOutputCache`, `app.UseOutputCache()`, `.CacheOutput("policy")` |
| Vary and tag | `policy.SetVaryByQuery("page").Tag("books")` |
| Evict output | `IOutputCacheStore.EvictByTagAsync("books", ct)` |
| Compress | `AddResponseCompression()`, `app.UseResponseCompression()` |
| Live counters | `dotnet-counters monitor -n MyApp` |
| Server timing for the browser's dev tools | `Server-Timing: app;dur=12.3` header |

## Self-check

**Q1.** Why report p95 latency, not just the average?

:::answer
An average hides the slow tail: 19 requests at 5 ms and one at 1 second average 55 ms, which describes nobody. p95 says "1 in 20 requests is at least this slow", which is what your unluckiest users actually experience, and it's where problems like cache misses, GC pauses and thread-pool starvation show up.
:::

**Q2.** What's a cache stampede, and how does `HybridCache` prevent it?

:::answer
When a popular entry expires or is removed, many requests miss at the same moment and all run the expensive query together, which can overload the database exactly when it's busiest. `HybridCache` lets only one caller per key run the factory; the others wait for that result.
:::

**Q3.** When is output caching the wrong tool?

:::answer
When the response depends on who is asking (user-specific data, anything behind authentication), when it sets cookies, or when it must always be up to date and you can't invalidate it reliably. Cache the shared data with `HybridCache` instead and build the response per request.
:::

**Q4.** Why is response compression off for HTTPS by default?

:::answer
Compressing secrets together with attacker-influenced text can leak the secrets through the size of the compressed response (the BREACH and CRIME attacks). It's safe for responses with no secrets, and often better done by a reverse proxy or CDN.
:::
