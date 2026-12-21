---
title: "A4: Dependency injection and configuration"
group: "Part 1: The web and APIs"
summary: Registering services, lifetimes, constructor and parameter injection, appsettings.json, environments, IOptions and user secrets.
decks: [csharp]
---
## What you'll learn

- What the DI container does, and why you want it
- Singleton, scoped and transient lifetimes, and the "captive dependency" trap
- Injecting services into endpoints and into other services
- Where configuration comes from: `appsettings.json`, environments, environment variables, the command line
- The options pattern, with validation at start-up
- User secrets for local development

## Why dependency injection?

In A2 the endpoints used a `BookStore` class directly. That works, but every endpoint is welded to that one class: in-memory storage, forever. Swapping to a database, or using a fake in a test, means editing every endpoint.

**Dependency injection** (DI) fixes this in two steps:

1. Code asks for **what it needs** (usually an interface) instead of creating it.
2. A **container**, set up once in `Program.cs`, decides **which class** provides it and how long it lives.

```csharp
public interface IBookRepository
{
    IEnumerable<Book> All();
    Book? Find(int id);
    Book Add(CreateBookRequest request);
    bool Remove(int id);
}

builder.Services.AddSingleton<IBookRepository, InMemoryBookRepository>();   // the one line that chooses

app.MapGet("/books/{id:int}", (int id, IBookRepository repo) =>              // the endpoint just asks
    repo.Find(id) is Book b ? Results.Ok(b) : Results.NotFound());
```

Change the registration to `SqlBookRepository` in A8 and no endpoint changes.

> [!PYTHON]
> FastAPI's `Depends(get_repo)` is the same idea. ASP.NET Core matches by **type** instead of by a function, and manages lifetimes for you.

## Lifetimes

| Method | You get | Typical services |
|---|---|---|
| `AddSingleton<I, T>()` | one instance for the whole app | in-memory stores, caches, `TimeProvider`, settings |
| `AddScoped<I, T>()` | one instance **per HTTP request** | `DbContext`, a unit of work, "current user" info |
| `AddTransient<I, T>()` | a new instance **every time** it's asked for | small, cheap, stateless helpers |

```csharp
builder.Services.AddSingleton(TimeProvider.System);                     // an existing instance
builder.Services.AddScoped<IAuditLog, RequestAuditLog>();
builder.Services.AddTransient<IPriceCalculator, PriceCalculator>();
```

> [!PITFALL]
> **Captive dependency**: a singleton that takes a scoped service in its constructor keeps that one scoped instance alive forever, shared by every request. With a `DbContext` that means data from one user leaking into another's request and threading errors. In Development, ASP.NET Core checks this at start-up and throws *"Cannot consume scoped service … from singleton …"*. Fix it by making the outer service scoped too, or by creating a scope inside it with `IServiceScopeFactory`.

A quick way to choose: if it holds **no state**, anything works (prefer singleton). If it holds **per-request** state, scoped. If it holds **app-wide** state, singleton, and make it thread-safe.

## Injecting into services

Services can depend on other services; the container builds the whole chain.

```csharp
public sealed class PriceCalculator(IOptions<ShopOptions> options, TimeProvider clock) : IPriceCalculator
{
    public decimal PriceFor(Book book)
    {
        decimal basePrice = options.Value.BasePrice;
        bool weekend = clock.GetLocalNow().DayOfWeek is DayOfWeek.Saturday or DayOfWeek.Sunday;
        return weekend ? basePrice * 0.9m : basePrice;
    }
}
```

Endpoint parameters work out where to come from on their own: route values, query string, body, or **services** (anything registered). If a type is ambiguous, mark it with `[FromServices]`.

## Configuration

Settings live outside the code, so the same build can run with different values in Development and Production.

```json
// appsettings.json
{
  "Books": {
    "DefaultPageSize": 10,
    "MaxPageSize": 50,
    "MaxBooks": 500,
    "ReadOnly": false
  },
  "Logging": { "LogLevel": { "Default": "Information" } }
}
```

`WebApplication.CreateBuilder` reads these sources, **later ones overriding earlier ones**:

1. `appsettings.json`
2. `appsettings.{Environment}.json`
3. user secrets (Development only)
4. environment variables (`Books__MaxPageSize=20`, with two underscores)
5. command-line arguments (`--Books:MaxPageSize=20`)

The **environment** comes from `ASPNETCORE_ENVIRONMENT`; `dotnet run` sets it to `Development` via `Properties/launchSettings.json`. In code: `app.Environment.IsDevelopment()`.

```csharp
int max = builder.Configuration.GetValue("Books:MaxPageSize", 50);   // quick reads are fine at start-up
```

## The options pattern

For anything you use in more than one place, bind a section to a class:

```csharp
public sealed class BooksOptions
{
    public const string Section = "Books";

    [Range(1, 100)] public int DefaultPageSize { get; set; } = 10;
    [Range(1, 500)] public int MaxPageSize { get; set; } = 50;
    [Range(1, 100_000)] public int MaxBooks { get; set; } = 500;
    public bool ReadOnly { get; set; }
}

builder.Services.AddOptions<BooksOptions>()
    .Bind(builder.Configuration.GetSection(BooksOptions.Section))
    .ValidateDataAnnotations()
    .Validate(o => o.DefaultPageSize <= o.MaxPageSize, "DefaultPageSize can't exceed MaxPageSize.")
    .ValidateOnStart();
```

Then inject `IOptions<BooksOptions>` and read `.Value`. With `ValidateOnStart`, a typo in production config stops the app **at start-up** with a clear message, instead of failing on the first request that needs it.

| Inject | When it reloads | Use in |
|---|---|---|
| `IOptions<T>` | never (read once) | most code |
| `IOptionsSnapshot<T>` | per request | scoped services that should pick up edits |
| `IOptionsMonitor<T>` | live, with change callbacks | singletons that should pick up edits |

## User secrets

API keys and connection strings with passwords must never be committed. For local development:

```bash
dotnet user-secrets init
dotnet user-secrets set "Books:ApiKey" "dev-only-123"
dotnet user-secrets list
```

They're stored in your user profile, outside the repository, and read automatically in Development. In production use environment variables or a secret store.

More detail: [configuration and options](/reference/configuration-and-options), [dependency injection](/reference/dependency-injection).

## Practice

**1.** Register a `IGreeting` service with a `FriendlyGreeting` implementation and a `GET /hello/{name}` endpoint that uses it. Then switch to a `FormalGreeting` by changing one line.

:::solution
```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<IGreeting, FriendlyGreeting>();   // change to FormalGreeting here
var app = builder.Build();

app.MapGet("/hello/{name}", (string name, IGreeting greeting) => greeting.For(name));
app.Run();

public interface IGreeting { string For(string name); }
public sealed class FriendlyGreeting : IGreeting { public string For(string name) => $"Hey {name}!"; }
public sealed class FormalGreeting : IGreeting { public string For(string name) => $"Good day, {name}."; }
```
:::

**2.** Prove the lifetimes to yourself: register three services that each get a `Guid Id` in their constructor, one per lifetime. Write an endpoint that asks for **two** of each and returns all six ids. Call it twice.

:::solution
```csharp
builder.Services.AddSingleton<SingletonThing>();
builder.Services.AddScoped<ScopedThing>();
builder.Services.AddTransient<TransientThing>();

app.MapGet("/lifetimes", (SingletonThing s1, SingletonThing s2, ScopedThing sc1, ScopedThing sc2,
                          TransientThing t1, TransientThing t2) => new
{
    singleton = new[] { s1.Id, s2.Id },
    scoped = new[] { sc1.Id, sc2.Id },
    transient = new[] { t1.Id, t2.Id },
});

public sealed class SingletonThing { public Guid Id { get; } = Guid.NewGuid(); }
public sealed class ScopedThing { public Guid Id { get; } = Guid.NewGuid(); }
public sealed class TransientThing { public Guid Id { get; } = Guid.NewGuid(); }
```
Singleton ids are the same in both calls. Scoped ids match each other within one request but change between requests. Transient ids are always different.
:::

## Project: Books API refactor

> [!PROJECT]
> Refactor the A2 Books API:
> - Move storage behind an `IBookRepository` interface, implemented by `InMemoryBookRepository` (registered as a singleton; make it thread-safe).
> - Add `BooksOptions` bound from the `Books` section: `DefaultPageSize`, `MaxPageSize`, `MaxBooks`, `ReadOnly`. Validate at start-up.
> - `GET /books?page=&pageSize=` returns `{ page, pageSize, total, items }`, using the default page size and capping at the max.
> - `POST /books` returns `409` problem details when `MaxBooks` is reached, and every write endpoint returns `403` when `ReadOnly` is true.
> - Set `ReadOnly` to true with an environment variable and check that writes are refused without changing any code.

:::hint
Keep endpoints thin: each one takes `IBookRepository` and `IOptions<BooksOptions>` as parameters, checks the options, calls the repository, and returns a result.
:::

:::hint
`Results.Problem(statusCode: 409, title: "Library is full", detail: $"The limit is {max} books.")` produces a ProblemDetails response.
:::

:::hint
Try the read-only switch with `Books__ReadOnly=true dotnet run` (macOS and Linux) or `$env:Books__ReadOnly="true"; dotnet run` (PowerShell).
:::

:::solution Project solution
`appsettings.json`:

```json
{
  "Books": { "DefaultPageSize": 10, "MaxPageSize": 50, "MaxBooks": 500, "ReadOnly": false },
  "Logging": { "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning" } },
  "AllowedHosts": "*"
}
```

`Program.cs`:

```csharp
using System.ComponentModel.DataAnnotations;
using Microsoft.Extensions.Options;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddSingleton<IBookRepository, InMemoryBookRepository>();
builder.Services.AddOptions<BooksOptions>()
    .Bind(builder.Configuration.GetSection(BooksOptions.Section))
    .ValidateDataAnnotations()
    .Validate(o => o.DefaultPageSize <= o.MaxPageSize, "DefaultPageSize can't exceed MaxPageSize.")
    .ValidateOnStart();

var app = builder.Build();
var books = app.MapGroup("/books");

books.MapGet("/", (IBookRepository repo, IOptions<BooksOptions> options, int page = 1, int? pageSize = null) =>
{
    BooksOptions o = options.Value;
    int size = Math.Clamp(pageSize ?? o.DefaultPageSize, 1, o.MaxPageSize);
    page = Math.Max(page, 1);
    var all = repo.All().ToList();
    return Results.Ok(new { page, pageSize = size, total = all.Count, items = all.Skip((page - 1) * size).Take(size) });
});

books.MapGet("/{id:int}", (int id, IBookRepository repo) =>
    repo.Find(id) is Book b ? Results.Ok(b) : Results.NotFound());

books.MapPost("/", (CreateBookRequest request, IBookRepository repo, IOptions<BooksOptions> options) =>
{
    BooksOptions o = options.Value;
    if (o.ReadOnly) return ReadOnlyProblem();
    if (repo.Count >= o.MaxBooks)
        return Results.Problem(statusCode: 409, title: "Library is full", detail: $"The limit is {o.MaxBooks} books.");
    Book book = repo.Add(request);
    return Results.Created($"/books/{book.Id}", book);
});

books.MapDelete("/{id:int}", (int id, IBookRepository repo, IOptions<BooksOptions> options) =>
    options.Value.ReadOnly ? ReadOnlyProblem()
    : repo.Remove(id) ? Results.NoContent() : Results.NotFound());

app.Run();

static IResult ReadOnlyProblem() =>
    Results.Problem(statusCode: 403, title: "Read-only", detail: "This library is in read-only mode.");

public record Book(int Id, string Title, string Author, int Year);
public record CreateBookRequest(string Title, string Author, int Year);

public sealed class BooksOptions
{
    public const string Section = "Books";
    [Range(1, 100)] public int DefaultPageSize { get; set; } = 10;
    [Range(1, 500)] public int MaxPageSize { get; set; } = 50;
    [Range(1, 100_000)] public int MaxBooks { get; set; } = 500;
    public bool ReadOnly { get; set; }
}

public interface IBookRepository
{
    int Count { get; }
    IEnumerable<Book> All();
    Book? Find(int id);
    Book Add(CreateBookRequest request);
    bool Remove(int id);
}

public sealed class InMemoryBookRepository : IBookRepository
{
    private readonly Lock _gate = new();
    private readonly Dictionary<int, Book> _books = [];
    private int _nextId;

    public InMemoryBookRepository()
    {
        Add(new("The Pragmatic Programmer", "Hunt & Thomas", 1999));
        Add(new("Clean Code", "Robert C. Martin", 2008));
    }

    public int Count { get { lock (_gate) return _books.Count; } }

    public IEnumerable<Book> All() { lock (_gate) return _books.Values.OrderBy(b => b.Id).ToList(); }

    public Book? Find(int id) { lock (_gate) return _books.GetValueOrDefault(id); }

    public Book Add(CreateBookRequest r)
    {
        lock (_gate)
        {
            var book = new Book(++_nextId, r.Title, r.Author, r.Year);
            _books[book.Id] = book;
            return book;
        }
    }

    public bool Remove(int id) { lock (_gate) return _books.Remove(id); }
}
```

Try it:

```bash
curl -s 'localhost:5000/books?pageSize=1' | jq
curl -s -X POST localhost:5000/books -H 'Content-Type: application/json' -d '{"title":"Dune","author":"Frank Herbert","year":1965}'
Books__ReadOnly=true dotnet run       # then the POST above returns 403
Books__MaxPageSize=0 dotnet run       # refuses to start: MaxPageSize must be between 1 and 500
```
`All()` returns a **copy** (`ToList()` inside the lock), so callers can page through it while other requests add books. The `Lock` type (.NET 9+) is the modern replacement for `lock (someObject)`.
:::

> [!CHALLENGE]
> Add a scoped `IRequestClock` that captures `TimeProvider.GetUtcNow()` once per request, and use it to stamp `AddedAt` on new books. Then try registering it as a singleton and see what the start-up check says when a scoped service depends on it the wrong way round.

## Quick reference

| Task | Code |
|---|---|
| register | `builder.Services.AddScoped<IRepo, SqlRepo>();` |
| register an instance | `builder.Services.AddSingleton(TimeProvider.System);` |
| inject into an endpoint | `(int id, IRepo repo) => ...` |
| inject into a class | `public sealed class Svc(IRepo repo)` |
| read a value | `builder.Configuration.GetValue("Books:MaxPageSize", 50)` |
| bind options | `AddOptions<T>().Bind(config.GetSection("X")).ValidateDataAnnotations().ValidateOnStart()` |
| use options | `IOptions<T> options` → `options.Value` |
| override by env var | `Books__MaxPageSize=20` |
| check environment | `app.Environment.IsDevelopment()` |
| local secrets | `dotnet user-secrets set "Key" "value"` |

## Self-check

**Q1.** Why should the endpoints take `IBookRepository` rather than `InMemoryBookRepository`?

:::answer
So the storage can be swapped (a database in A8, a fake in tests) by changing one registration line, without touching any endpoint.
:::

**Q2.** What's wrong with a singleton that takes a `DbContext` in its constructor?

:::answer
`DbContext` is scoped. The singleton would capture one context for the life of the app and share it between all requests and threads: a captive dependency. ASP.NET Core detects it in Development and refuses to start.
:::

**Q3.** `appsettings.json` says `MaxPageSize: 50` and the environment has `Books__MaxPageSize=20`. Which wins?

:::answer
20. Environment variables are loaded after the JSON files, and later sources override earlier ones.
:::
