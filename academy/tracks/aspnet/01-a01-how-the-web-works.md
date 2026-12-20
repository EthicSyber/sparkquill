---
title: "A1: How the web works, and your first ASP.NET Core app"
group: "Part 1: The web and APIs"
summary: HTTP requests and responses, methods, status codes, headers and JSON; what ASP.NET Core is; your first minimal API with routes, parameters and results; testing with curl and .http files.
decks: [http-status-codes, osi-model]
---
## What you'll learn

- What really happens when a browser or app talks to a server
- HTTP methods, URLs, headers, bodies and status codes
- What ASP.NET Core is: Kestrel, the host and the request pipeline
- Creating, running and reloading a web project
- Minimal API endpoints: routes, route parameters, query strings and results
- Testing endpoints with `curl` and `.http` files

## Requests and responses

The web is a conversation. A **client** (a browser, a phone app, `curl`, another server) sends an HTTP **request**, and a **server** sends back exactly one **response**.

```text
GET /quotes/2 HTTP/1.1                      ← method, path, version
Host: localhost:5240                        ← headers: metadata about the request
Accept: application/json
                                            ← blank line; GET has no body

HTTP/1.1 200 OK                             ← status code and reason
Content-Type: application/json; charset=utf-8
Content-Length: 72
                                            ← blank line, then the body
{"id":2,"text":"Talk is cheap. Show me the code.","author":"Linus Torvalds"}
```

That's all HTTP is: text in a well-defined shape (HTTP/2 and HTTP/3 encode it more efficiently, but the ideas are identical). Every web framework, ASP.NET Core included, exists to turn requests into responses.

### URLs

```text
https://shop.example.com:443/products/42?color=red&size=m#reviews
└─┬─┘   └──────┬───────┘ └┬┘ └────┬────┘ └───────┬───────┘ └──┬──┘
scheme       host        port   path        query string    fragment (browser only)
```

### Methods

| Method | Meaning | Has a body? | Safe to repeat? |
|---|---|---|---|
| `GET` | read something | no | yes |
| `POST` | create something / run an action | yes | **no** (twice = two orders) |
| `PUT` | replace something entirely | yes | yes |
| `PATCH` | change part of something | yes | not necessarily |
| `DELETE` | remove something | usually no | yes |

"Safe to repeat" is called **idempotent**: doing it twice has the same effect as doing it once. It matters when networks retry requests.

### Status codes

| Range | Meaning | The ones you'll use most |
|---|---|---|
| 2xx | success | `200 OK`, `201 Created`, `204 No Content` |
| 3xx | go somewhere else | `301 Moved Permanently`, `302 Found`, `304 Not Modified` |
| 4xx | **the client** made a mistake | `400 Bad Request`, `401 Unauthorized` (not logged in), `403 Forbidden` (logged in, not allowed), `404 Not Found`, `409 Conflict`, `422 Unprocessable Entity`, `429 Too Many Requests` |
| 5xx | **the server** failed | `500 Internal Server Error`, `503 Service Unavailable` |

> [!HINT]
> The 4xx vs 5xx split is about **blame**. A missing quote is `404` (the client asked for something that doesn't exist); a crashed database is `500` (not the client's fault). Getting this right makes your API debuggable for everyone who calls it.

### Headers and JSON

Headers carry metadata: `Content-Type` (what format the body is), `Accept` (what format the client wants), `Authorization` (credentials), `Cache-Control` and many more. APIs mostly exchange **JSON**, and ASP.NET Core converts your C# objects to and from JSON automatically.

> [!PYTHON]
> If you've used Flask or FastAPI, minimal APIs will feel familiar: `app.MapGet("/quotes", ...)` is `@app.get("/quotes")`. The differences: everything is typed, the compiler checks your handlers, and ASP.NET Core is one of the fastest web frameworks available.

## What ASP.NET Core is

```text
request ──▶ Kestrel ──▶ middleware ──▶ middleware ──▶ routing ──▶ your endpoint
  (TCP)    (web server)   (logging,       (auth,        (picks a      (returns a
                          errors, ...)    static files)  handler)      result)
response ◀────────────────────────────────────────────────────────────────┘
```

- **Kestrel** is the built-in web server. It listens on a port and speaks HTTP.
- **The host** (`WebApplication`) starts Kestrel, loads configuration, sets up logging and dependency injection.
- **The pipeline** is a chain of *middleware*. Each piece can look at the request, pass it on, and look at the response on the way back (module A5).
- **Endpoints** are your handlers: the code that produces a response for a route.

## Your first app

```bash
dotnet new web -n QuoteApi
cd QuoteApi
dotnet watch
```

`dotnet new web` creates the smallest possible web app. `Program.cs`:

```csharp
var builder = WebApplication.CreateBuilder(args);   // 1. configure services, settings, logging
var app = builder.Build();                          // 2. build the app

app.MapGet("/", () => "Hello World!");              // 3. map an endpoint: GET / returns text

app.Run();                                          // 4. start listening (blocks until Ctrl+C)
```

The terminal shows the URL (e.g. `http://localhost:5xxx`; the port is in `Properties/launchSettings.json`). Open it in a browser and you'll see `Hello World!`. With `dotnet watch`, saving `Program.cs` reloads the app automatically.

> [!PITFALL]
> **Order matters in `Program.cs`.** Services are registered on `builder.Services` **before** `builder.Build()`; endpoints and middleware are added to `app` **after** it, and `app.Run()` comes last. Code after `app.Run()` doesn't run until the app shuts down.

## Endpoints and results

What an endpoint returns decides the response:

| Return | Response |
|---|---|
| a `string` | `200`, `text/plain` |
| an object, record or list | `200`, serialized as JSON (camelCase property names) |
| `Results.Ok(x)` | `200` with `x` as JSON |
| `Results.NotFound(x)` | `404` |
| `Results.BadRequest(x)` | `400` |
| `Results.Created(url, x)` | `201` with a `Location` header |
| `Results.NoContent()` | `204` |
| `Results.Problem(...)` | an RFC 9457 error body (module A6) |

```csharp
app.MapGet("/time", () => new { utc = DateTimeOffset.UtcNow });   // anonymous object → JSON
```

### Route parameters and constraints

```csharp
app.MapGet("/quotes/{id:int}", (int id) => $"You asked for quote {id}");
```

`{id}` captures part of the path, and the handler's parameter with the same name receives it, already converted to `int`. The `:int` **constraint** means `/quotes/abc` doesn't match this route at all, so the client gets a 404 instead of an error. Other constraints include `:guid`, `:min(1)`, `:alpha` and `:length(3,20)`.

### Query strings

```csharp
app.MapGet("/quotes/search", (string? author) => ...);   // GET /quotes/search?author=knuth
```

Simple parameters that aren't in the route come from the **query string**. Make them nullable (`string?`) when they're optional; a missing non-nullable one gives an automatic `400`.

## Testing your API

**curl** (built into macOS):

```bash
curl http://localhost:5240/quotes            # GET
curl -i http://localhost:5240/quotes/99      # -i shows status line and headers
curl -X POST http://localhost:5240/quotes \
     -H "Content-Type: application/json" \
     -d '{"text":"...","author":"..."}'      # POST with a JSON body (module A2)
```

**A `.http` file** (VS Code with the REST Client extension, or Rider, run requests with a click):

```text
@base = http://localhost:5240

GET {{base}}/quotes

###
GET {{base}}/quotes/99
```

> [!HINT]
> Always look at the **status code**, not just the body. An API that returns `200` with `{"error": "not found"}` breaks every client that checks the status, which is all of them.

## Practice

**1.** Add `GET /hello/{name}` that returns `Hello, <name>!`, and `GET /add?a=2&b=3` that returns `{ "sum": 5 }`.

:::solution
```csharp
var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

app.MapGet("/hello/{name}", (string name) => $"Hello, {name}!");
app.MapGet("/add", (int a, int b) => new { sum = a + b });

app.Run();
```
Try `/add?a=2` (no `b`): you get an automatic `400 Bad Request`, because `b` is a required `int`.
:::

**2.** What status code fits each case? (a) Login required; (b) logged in but not an admin; (c) creating a user whose email already exists; (d) the database is down; (e) a new order was created.

:::answer
(a) `401 Unauthorized`; (b) `403 Forbidden`; (c) `409 Conflict`; (d) `503 Service Unavailable` (or `500`); (e) `201 Created`, with a `Location` header pointing to the new order.
:::

**3.** Use `curl -i` on `/quotes/abc` in the project below. Why 404 and not 400?

:::answer
The `{id:int}` constraint means the route doesn't match `abc` at all, so no endpoint handles the request and routing returns `404`. Without the constraint, the binder would fail to convert `abc` to `int` and return `400`.
:::

## Project: Quote API

> [!PROJECT]
> Build a read-only Quote API with an in-memory list of quotes (a `record Quote(int Id, string Text, string Author)`):
> - `GET /` → a short text description of the API
> - `GET /quotes` → all quotes as JSON
> - `GET /quotes/random` → one random quote
> - `GET /quotes/{id}` → one quote, or `404` with an error message
> - `GET /quotes/search?author=...` → quotes whose author contains the text (case-insensitive), or `400` if `author` is missing
> - `GET /health` → `{ "status": "healthy", "time": ... }`
>
> Test every endpoint with `curl -i` and check the status codes.

:::hint
`quotes.FirstOrDefault(q => q.Id == id)` returns `null` when nothing matches. Return `Results.NotFound(...)` in that case and `Results.Ok(quote)` otherwise.
:::

:::hint
Both branches of a `? :` must have the same type. `Results.Ok(...)` and `Results.NotFound(...)` both convert to `IResult`, so return those rather than a raw `quote` in one branch.
:::

:::solution Project solution
```csharp
var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

List<Quote> quotes =
[
    new(1, "Simplicity is prerequisite for reliability.", "Edsger W. Dijkstra"),
    new(2, "Talk is cheap. Show me the code.", "Linus Torvalds"),
    new(3, "Premature optimization is the root of all evil.", "Donald Knuth"),
];

app.MapGet("/", () => "Quote API. Try /quotes, /quotes/random or /quotes/1");

app.MapGet("/quotes", () => quotes);

app.MapGet("/quotes/random", () => quotes[Random.Shared.Next(quotes.Count)]);

app.MapGet("/quotes/{id:int}", (int id) =>
{
    Quote? quote = quotes.FirstOrDefault(q => q.Id == id);
    return quote is null
        ? Results.NotFound(new { error = $"No quote with id {id}" })
        : Results.Ok(quote);
});

app.MapGet("/quotes/search", (string? author) =>
    string.IsNullOrWhiteSpace(author)
        ? Results.BadRequest(new { error = "Pass ?author=..." })
        : Results.Ok(quotes.Where(q => q.Author.Contains(author, StringComparison.OrdinalIgnoreCase))));

app.MapGet("/health", () => Results.Ok(new { status = "healthy", time = DateTimeOffset.UtcNow }));

app.Run();

record Quote(int Id, string Text, string Author);
```

Expected results:

```text
GET /quotes/2                    → 200 {"id":2,"text":"Talk is cheap. Show me the code.","author":"Linus Torvalds"}
GET /quotes/99                   → 404 {"error":"No quote with id 99"}
GET /quotes/abc                  → 404 (the :int constraint doesn't match)
GET /quotes/search?author=dijk   → 200 [{"id":1, ...}]
GET /quotes/search               → 400 {"error":"Pass ?author=..."}
```

The JSON uses camelCase (`id`, `text`), the convention for JSON, even though the C# properties are PascalCase. The record declaration goes at the bottom because type declarations must follow top-level statements.
:::

> [!CHALLENGE]
> Add `GET /quotes/count` and `GET /authors` (distinct author names, sorted). Then remove the `:int` constraint from `/quotes/{id}`: does `/quotes/count` still work, and what does `/quotes/abc` return now? Try it, then look up "route precedence" on Microsoft Learn.

## Quick reference

| Task | Code |
|---|---|
| new web project | `dotnet new web -n Name` |
| run with reload | `dotnet watch` |
| text endpoint | `app.MapGet("/", () => "hi");` |
| JSON endpoint | `app.MapGet("/x", () => new { a = 1 });` |
| route parameter | `"/items/{id:int}"` + `(int id) => ...` |
| optional query | `(string? q) => ...` |
| 404 / 400 / 201 | `Results.NotFound(x)`, `Results.BadRequest(x)`, `Results.Created(url, x)` |
| see headers | `curl -i URL` |

## Self-check

**Q1.** What's the difference between a 4xx and a 5xx status code?

:::answer
4xx means the client sent something wrong (bad input, not found, not allowed). 5xx means the server failed while handling a valid request.
:::

**Q2.** Why is `POST` not idempotent, and why does that matter?

:::answer
Each `POST` usually creates something new, so sending it twice creates two things (two orders, two payments). It matters because networks and clients retry requests; idempotent methods are safe to retry, and `POST` needs extra care such as idempotency keys.
:::

**Q3.** In `Program.cs`, what goes before `builder.Build()` and what goes after it?

:::answer
Before: service registration and configuration (`builder.Services...`). After: middleware and endpoints on `app`, then `app.Run()` last.
:::
