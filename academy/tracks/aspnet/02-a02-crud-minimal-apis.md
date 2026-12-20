---
title: "A2: CRUD with minimal APIs"
group: "Part 1: The web and APIs"
summary: Create, read, update and delete with POST, GET, PUT, PATCH and DELETE; JSON request bodies; request vs response models; TypedResults; route groups; and organizing endpoints into their own file.
decks: [http-status-codes]
---
## What you'll learn

- The four CRUD operations and the HTTP method for each
- Reading a JSON **request body** into a C# record
- Why request models and response models are separate types
- `201 Created` with a `Location` header, `204 No Content`, and `404`
- PUT (replace) vs PATCH (partial update)
- `TypedResults` and `Results<...>` for type-safe responses
- Route groups, and moving endpoints out of `Program.cs`
- A thread-safe in-memory store

**C# you'll use:** records and `with` (Guide M11), `ConcurrentDictionary` (M16), lambdas (M17), extension methods.

## CRUD and HTTP

| Operation | Method and route | Success | Failure |
|---|---|---|---|
| list | `GET /books` | `200` + array | — |
| read one | `GET /books/{id}` | `200` + item | `404` |
| create | `POST /books` + body | `201` + item + `Location` | `400` |
| replace | `PUT /books/{id}` + full body | `200` + item (or `204`) | `404`, `400` |
| change part | `PATCH /books/{id}` + partial body | `200` + item | `404`, `400` |
| delete | `DELETE /books/{id}` | `204` | `404` |

Resource URLs use **plural nouns** (`/books`, `/books/3`), and the **method** says what to do. Avoid verbs in URLs like `/getBook` or `/deleteBook?id=3`.

## Reading a JSON body

```csharp
public record CreateBookRequest(string Title, string Author, int Year);

app.MapPost("/books", (CreateBookRequest request) =>
{
    // request.Title, request.Author, request.Year are filled from the JSON body
    return Results.Ok(request);
});
```

A complex-type parameter (a record or class) on a POST, PUT or PATCH endpoint is read from the **JSON body**. Names match case-insensitively, so `{"title": "..."}` fills `Title`.

```bash
curl -i -X POST http://localhost:5240/books \
     -H "Content-Type: application/json" \
     -d '{"title":"Refactoring","author":"Martin Fowler","year":2018}'
```

> [!PITFALL]
> Malformed JSON gives an automatic `400`. But **missing** properties don't: `{"author":"x"}` binds with `Title = null` and `Year = 0`, even though `Title` is a non-nullable `string`. Nullable reference types are compile-time only. Validation (A3) closes this gap.

## Request models vs the domain model

```csharp
public record Book(int Id, string Title, string Author, int Year, bool IsRead);   // what you store and return

public record CreateBookRequest(string Title, string Author, int Year);          // what a client may send
```

Why not accept `Book` directly in `POST`? Because then the client could choose the `Id`, or set `IsRead` on creation, or (in real apps) set `IsAdmin` or `Price`. Accepting a separate request type is how you control exactly which fields a client may set. Letting clients write fields they shouldn't is a real vulnerability called **over-posting** (or mass assignment).

> [!HINT]
> Name them by purpose: `CreateXRequest`, `UpdateXRequest`, and `XResponse` when the response shape differs from your stored model. More types, but each one says exactly what it's for.

## 201 Created, 204 No Content, 404

```csharp
app.MapPost("/books", (CreateBookRequest r, BookStore store) =>
{
    Book book = store.Add(r);
    return Results.Created($"/books/{book.Id}", book);   // 201 + Location: /books/3 + the book
});

app.MapDelete("/books/{id:int}", (int id, BookStore store) =>
    store.Remove(id) ? Results.NoContent() : Results.NotFound());   // 204 or 404
```

The `Location` header tells the client where the new resource lives. `204 No Content` says "done, nothing to send back".

## PUT vs PATCH

**PUT replaces** the whole resource: the client sends every field. **PATCH changes some fields**: the client sends only what changes. A simple way to model PATCH is a request where every property is nullable, so `null` means "leave it alone":

```csharp
public record PatchBookRequest(string? Title, string? Author, int? Year, bool? IsRead);

Book updated = current with
{
    Title = p.Title ?? current.Title,
    Author = p.Author ?? current.Author,
    Year = p.Year ?? current.Year,
    IsRead = p.IsRead ?? current.IsRead
};
```

`with` (Guide M11) copies the record, changing only the listed properties, and `??` keeps the old value when the patch didn't include one.

> [!HINT]
> This null-means-unchanged approach can't express "set this field **to** null". When you need that, the standard formats are JSON Merge Patch and JSON Patch. For most APIs, the simple version is plenty.

## TypedResults

`Results.Ok(x)` returns `IResult`, which hides what the endpoint can return. `TypedResults.Ok(x)` returns a specific type, `Ok<Book>`, and a `Results<...>` union lists every possibility:

```csharp
using Microsoft.AspNetCore.Http.HttpResults;

group.MapGet("/{id:int}", Results<Ok<Book>, NotFound> (int id, BookStore store) =>
    store.Find(id) is Book book ? TypedResults.Ok(book) : TypedResults.NotFound());
```

The return type is written **before the lambda's parameters**. The benefits: the compiler checks you only return what you declared, unit tests can inspect results without HTTP, and OpenAPI documentation learns every response automatically.

## Route groups and organizing endpoints

`Program.cs` gets crowded fast. Group related endpoints under a common prefix, and move them into their own file as an **extension method**:

```csharp
// BookEndpoints.cs
public static class BookEndpoints
{
    public static IEndpointRouteBuilder MapBookEndpoints(this IEndpointRouteBuilder routes)
    {
        RouteGroupBuilder group = routes.MapGroup("/books");
        group.MapGet("/", ...);              // GET /books
        group.MapGet("/{id:int}", ...);      // GET /books/5
        group.MapPost("/", ...);             // POST /books
        return routes;
    }
}

// Program.cs
app.MapBookEndpoints();
```

Groups also let you apply things to every endpoint at once later: `group.RequireAuthorization()` (A12), filters (A5), and OpenAPI tags.

## A thread-safe in-memory store

A web server handles many requests **at the same time**, on different threads. A plain `Dictionary` or `List` shared between requests can be corrupted by simultaneous writes.

```csharp
public class BookStore
{
    private readonly ConcurrentDictionary<int, Book> _books = new();   // safe for concurrent access
    private int _nextId;

    public Book Add(CreateBookRequest r)
    {
        int id = Interlocked.Increment(ref _nextId);   // atomic ++: two requests never get the same id
        var book = new Book(id, r.Title, r.Author, r.Year, IsRead: false);
        _books[id] = book;
        return book;
    }
}

builder.Services.AddSingleton<BookStore>();   // one shared instance; injected into endpoints (A4 explains DI)
```

> [!PITFALL]
> `_nextId++` is a read, an add and a write. Two requests can read the same value and create two books with the same id. `Interlocked.Increment` does it as one indivisible step. In-memory stores are for learning; A8 replaces this with a database, which handles concurrency for you.

## Practice

**1.** Add `GET /books?author=...` that filters by author (case-insensitive), and returns everything when `author` is missing.

:::solution
```csharp
group.MapGet("/", (BookStore store, string? author) =>
    author is null
        ? store.All()
        : store.All().Where(b => b.Author.Contains(author, StringComparison.OrdinalIgnoreCase)));
```
:::

**2.** A client sends `PATCH /books/1` with `{"isRead": true}`. What's in the response? And what would `PUT /books/1` with the same body do?

:::answer
PATCH returns book 1 with only `isRead` changed. PUT expects the full resource, so `title` and `author` would bind as `null` and `year` as `0`, replacing the real values. That's why PUT needs validation (A3) or a client that always sends every field.
:::

**3.** Why does `DELETE /books/3` return `204` the first time and `404` the second? Is DELETE still idempotent?

:::answer
The first call removes it; the second finds nothing. DELETE is still idempotent, because the **state of the server** is the same after one call or ten (book 3 is gone). Idempotency is about the effect, not about identical responses.
:::

## Project: Books API

> [!PROJECT]
> Build a complete CRUD API for books:
> - `Book(Id, Title, Author, Year, IsRead)` as the stored model; separate `CreateBookRequest`, `UpdateBookRequest` and `PatchBookRequest` records
> - A thread-safe `BookStore` registered as a singleton, seeded with two books
> - All six endpoints from the CRUD table, using `TypedResults`, in a `MapBookEndpoints` extension method with a `/books` route group
>
> Test it with this sequence and check each status code: list, get 1, get 99 (404), create (201 + Location), replace, patch `isRead`, filter by author, delete (204), delete again (404).

:::hint
Put the records, the store and the endpoint class in a second file, `Books.cs`. `Program.cs` then only registers the store and calls `app.MapBookEndpoints()`.
:::

:::hint
For PATCH, find the current book first: `if (store.Find(id) is not Book current) return TypedResults.NotFound();`, then build the updated copy with `with`.
:::

:::solution Project solution
`Program.cs`:

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<BookStore>();
var app = builder.Build();

app.MapGet("/", () => "Books API. See /books");
app.MapBookEndpoints();

app.Run();
```

`Books.cs`:

```csharp
using System.Collections.Concurrent;
using Microsoft.AspNetCore.Http.HttpResults;

public record Book(int Id, string Title, string Author, int Year, bool IsRead);

public record CreateBookRequest(string Title, string Author, int Year);
public record UpdateBookRequest(string Title, string Author, int Year, bool IsRead);
public record PatchBookRequest(string? Title, string? Author, int? Year, bool? IsRead);

public class BookStore
{
    private readonly ConcurrentDictionary<int, Book> _books = new();
    private int _nextId;

    public BookStore()
    {
        Add(new CreateBookRequest("The Pragmatic Programmer", "Hunt & Thomas", 1999));
        Add(new CreateBookRequest("Clean Code", "Robert C. Martin", 2008));
    }

    public IEnumerable<Book> All() => _books.Values.OrderBy(b => b.Id);
    public Book? Find(int id) => _books.GetValueOrDefault(id);

    public Book Add(CreateBookRequest r)
    {
        int id = Interlocked.Increment(ref _nextId);
        var book = new Book(id, r.Title, r.Author, r.Year, IsRead: false);
        _books[id] = book;
        return book;
    }

    public bool Replace(Book book)
    {
        if (!_books.ContainsKey(book.Id)) return false;
        _books[book.Id] = book;
        return true;
    }

    public bool Remove(int id) => _books.TryRemove(id, out _);
}

public static class BookEndpoints
{
    public static IEndpointRouteBuilder MapBookEndpoints(this IEndpointRouteBuilder routes)
    {
        RouteGroupBuilder group = routes.MapGroup("/books");

        group.MapGet("/", (BookStore store, string? author) =>
            author is null
                ? store.All()
                : store.All().Where(b => b.Author.Contains(author, StringComparison.OrdinalIgnoreCase)));

        group.MapGet("/{id:int}", Results<Ok<Book>, NotFound> (int id, BookStore store) =>
            store.Find(id) is Book book ? TypedResults.Ok(book) : TypedResults.NotFound());

        group.MapPost("/", Created<Book> (CreateBookRequest request, BookStore store) =>
        {
            Book book = store.Add(request);
            return TypedResults.Created($"/books/{book.Id}", book);
        });

        group.MapPut("/{id:int}", Results<Ok<Book>, NotFound> (int id, UpdateBookRequest r, BookStore store) =>
        {
            var book = new Book(id, r.Title, r.Author, r.Year, r.IsRead);
            return store.Replace(book) ? TypedResults.Ok(book) : TypedResults.NotFound();
        });

        group.MapPatch("/{id:int}", Results<Ok<Book>, NotFound> (int id, PatchBookRequest p, BookStore store) =>
        {
            if (store.Find(id) is not Book current) return TypedResults.NotFound();
            Book updated = current with
            {
                Title = p.Title ?? current.Title,
                Author = p.Author ?? current.Author,
                Year = p.Year ?? current.Year,
                IsRead = p.IsRead ?? current.IsRead
            };
            store.Replace(updated);
            return TypedResults.Ok(updated);
        });

        group.MapDelete("/{id:int}", Results<NoContent, NotFound> (int id, BookStore store) =>
            store.Remove(id) ? TypedResults.NoContent() : TypedResults.NotFound());

        return routes;
    }
}
```

`books.http` to test it:

```text
@base = http://localhost:5240

GET {{base}}/books
###
GET {{base}}/books/99
###
POST {{base}}/books
Content-Type: application/json

{ "title": "Refactoring", "author": "Martin Fowler", "year": 2018 }
###
PATCH {{base}}/books/3
Content-Type: application/json

{ "isRead": true }
###
DELETE {{base}}/books/3
```

Expected: `200`, `404`, `201` with `Location: /books/3`, `200` with `"isRead":true`, `204`.
:::

> [!CHALLENGE]
> Add `GET /books/stats` returning the total, the number read, and the oldest and newest years. Then try `POST /books` with `{"author":"x"}`: the book is created with a `null` title. Keep that request handy; A3 fixes it.

## Quick reference

| Task | Code |
|---|---|
| read a JSON body | a record parameter on `MapPost` / `MapPut` / `MapPatch` |
| 201 with Location | `TypedResults.Created($"/items/{id}", item)` |
| 204 | `TypedResults.NoContent()` |
| typed union return | `Results<Ok<T>, NotFound> (int id, ...) => ...` |
| route group | `var g = app.MapGroup("/books"); g.MapGet("/", ...)` |
| endpoints in a file | `static IEndpointRouteBuilder MapXEndpoints(this IEndpointRouteBuilder r)` |
| shared service | `builder.Services.AddSingleton<Store>();` + a `Store store` parameter |
| atomic id | `Interlocked.Increment(ref _nextId)` |

## Self-check

**Q1.** Why accept `CreateBookRequest` instead of `Book` in `POST /books`?

:::answer
So the client can only set the fields it's allowed to set. Accepting `Book` would let it choose the `Id` or set server-controlled fields (over-posting).
:::

**Q2.** What's the difference between PUT and PATCH?

:::answer
PUT replaces the whole resource with what's sent; PATCH changes only the fields included in the request.
:::

**Q3.** Why `ConcurrentDictionary` and `Interlocked.Increment` in a singleton store?

:::answer
The singleton is shared by all requests, which run concurrently on different threads. Plain collections and `++` aren't safe under concurrent writes; these types make each operation atomic.
:::
