---
title: "A8: EF Core basics"
group: "Part 2: Data"
summary: DbContext, entities, SQLite and SQL Server providers, migrations, CRUD, LINQ queries, tracking, and async data access.
decks: [http-status-codes]
---
## What you'll learn

- What an ORM is, and what Entity Framework Core does for you
- Entities, `DbContext` and `DbSet<T>`
- Providers and connection strings: SQLite for learning, SQL Server or PostgreSQL in production
- Configuring the model: keys, required fields, lengths, unique indexes
- Migrations: add, apply, remove, and why they're code you commit
- CRUD with `SaveChangesAsync`, and LINQ queries translated to SQL
- Tracking vs `AsNoTracking`, and seeding data
- Async all the way, and the mistakes that make data access slow

## Why an ORM?

Until now the Books API kept its data in a `Dictionary`, so every restart wiped it. A database fixes that, but talking SQL by hand means writing `INSERT`/`SELECT` strings, mapping every column to a property, and keeping the schema in sync with your classes.

**Entity Framework Core** is an *object-relational mapper* (ORM): you write C# classes and LINQ, and EF Core generates the SQL, runs it, and turns rows back into objects.

```csharp
var recent = await db.Books
    .Where(b => b.Year >= 2000)
    .OrderBy(b => b.Title)
    .ToListAsync();
```

becomes, for SQLite:

```sql
SELECT "b"."Id", "b"."Author", "b"."Isbn", "b"."Title", "b"."Year"
FROM "Books" AS "b"
WHERE "b"."Year" >= 2000
ORDER BY "b"."Title"
```

The LINQ you learned in M18 is the query language. The difference: on a `DbSet`, the lambdas are translated to SQL and run **in the database**, not in your process.

> [!NOTE]
> EF Core is an ORM (object-relational mapper): classes stand for tables, a `DbContext` tracks the changes you make to loaded objects, and migrations keep the database schema in step with your classes.

## Setting up

```bash
dotnet add package Microsoft.EntityFrameworkCore.Sqlite
dotnet add package Microsoft.EntityFrameworkCore.Design     # needed by the migration tools
dotnet tool install --global dotnet-ef                      # once per machine
```

Package versions follow .NET: EF Core 11 for .NET 11. For SQL Server use `Microsoft.EntityFrameworkCore.SqlServer`, for PostgreSQL `Npgsql.EntityFrameworkCore.PostgreSQL`; the rest of your code stays the same.

## Entities and the DbContext

An **entity** is a class whose instances are rows:

```csharp
public sealed class Book
{
    public int Id { get; set; }                    // "Id" is the primary key by convention
    public required string Title { get; set; }
    public required string Author { get; set; }
    public int Year { get; set; }
    public string? Isbn { get; set; }              // nullable property → nullable column
}
```

The **DbContext** is your session with the database. Each `DbSet<T>` is a table:

```csharp
public sealed class LibraryDb(DbContextOptions<LibraryDb> options) : DbContext(options)
{
    public DbSet<Book> Books => Set<Book>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Book>(b =>
        {
            b.Property(x => x.Title).HasMaxLength(200);
            b.Property(x => x.Author).HasMaxLength(120);
            b.HasIndex(x => x.Isbn).IsUnique();
        });
    }
}
```

`required` and non-nullable reference types become `NOT NULL` columns. `OnModelCreating` adds what conventions can't guess: lengths, indexes, table names, relationships (A9 covers relationships).

Register it with DI, reading the connection string from configuration:

```csharp
builder.Services.AddDbContext<LibraryDb>(options =>
    options.UseSqlite(builder.Configuration.GetConnectionString("Library")));
```

```json
{ "ConnectionStrings": { "Library": "Data Source=library.db" } }
```

`AddDbContext` registers the context as **scoped**: one instance per HTTP request (A4), which is exactly how long a `DbContext` should live.

> [!WARNING]
> Real database connection strings contain passwords. Keep them out of `appsettings.json` in source control: use user secrets in development and environment variables or a secret store in production (A4).

## Migrations

A **migration** is generated C# that changes the database schema from one version to the next.

```bash
dotnet ef migrations add InitialCreate     # compare the model with the last snapshot, write a migration
dotnet ef database update                  # apply pending migrations to the database
dotnet ef migrations script                # the SQL, for a DBA or a deployment pipeline
dotnet ef migrations remove                # undo the last migration if it hasn't been applied
```

`migrations add` creates a `Migrations/` folder with the migration and a model snapshot. **Commit them**: they are the history of your schema. Change an entity (add a `Genre` property), run `migrations add AddGenre`, then `database update`, and the table gains a column without losing data.

> [!HINT]
> In development you can apply migrations at startup with `db.Database.MigrateAsync()`. In production, prefer running `dotnet ef database update` (or the generated SQL script, or a migration bundle) as a deliberate deployment step, so a bad migration can't take down every instance as it starts.

## CRUD

```csharp
// Create
var book = new Book { Title = "Dune", Author = "Frank Herbert", Year = 1965 };
db.Books.Add(book);
await db.SaveChangesAsync();            // INSERT; book.Id is now set

// Read
Book? found = await db.Books.FindAsync(id);                         // by primary key
var page = await db.Books.AsNoTracking().OrderBy(b => b.Id).Skip(20).Take(10).ToListAsync();

// Update
found!.Year = 1966;
await db.SaveChangesAsync();            // UPDATE only the changed column

// Delete
db.Books.Remove(found);
await db.SaveChangesAsync();            // DELETE

// Bulk operations, no loading (EF Core 7+)
await db.Books.Where(b => b.Year < 1900).ExecuteDeleteAsync();
await db.Books.Where(b => b.Author == "Anon").ExecuteUpdateAsync(s => s.SetProperty(b => b.Author, "Unknown"));
```

`SaveChangesAsync` runs every pending change in **one transaction**: all succeed, or none do.

## Change tracking and `AsNoTracking`

Entities you load are **tracked**: the context remembers their original values, so `SaveChanges` knows what to update. That's what makes "load, change a property, save" work.

Tracking costs memory and time, and read-only queries don't need it:

```csharp
var list = await db.Books.AsNoTracking().ToListAsync();   // faster for read-only endpoints
```

Rule of thumb: `AsNoTracking()` for GET endpoints that just return data; tracked queries when you'll modify and save.

## Queries that run in the database

```csharp
string term = "tolkien";
var matches = await db.Books
    .AsNoTracking()
    .Where(b => EF.Functions.Like(b.Author, $"%{term}%") || b.Title.Contains(term))
    .Select(b => new { b.Id, b.Title })                   // only fetch the columns you need
    .ToListAsync();

int total = await db.Books.CountAsync();
bool exists = await db.Books.AnyAsync(b => b.Isbn == isbn);
```

The `term` value is sent as a **parameter**, never pasted into the SQL, so this is safe from SQL injection.

> [!PITFALL]
> Calling `.ToList()` (or `.AsEnumerable()`) *before* `.Where` loads the whole table into memory and filters in C#. Keep `Where`, `OrderBy`, `Skip`, `Take` and `Select` before the `ToListAsync()` so the database does the work. And if a lambda calls your own C# method, EF can't translate it and throws "could not be translated": rewrite it with translatable operations.

To see the SQL EF generates, call `.ToQueryString()` on a query, or log the `Microsoft.EntityFrameworkCore.Database.Command` category at `Information`.

## Seeding

EF Core 9+ has a seeding hook that runs during `Migrate` / `EnsureCreated`:

```csharp
options.UseSqlite(connectionString)
       .UseAsyncSeeding(async (context, _, ct) =>
       {
           var books = context.Set<Book>();
           if (!await books.AnyAsync(ct))
           {
               books.AddRange(
                   new Book { Title = "The Pragmatic Programmer", Author = "Hunt & Thomas", Year = 1999 },
                   new Book { Title = "Clean Code", Author = "Robert C. Martin", Year = 2008 });
               await context.SaveChangesAsync(ct);
           }
       });
```

## Async all the way

Database calls wait on I/O. The async methods (`ToListAsync`, `FindAsync`, `SaveChangesAsync`) free the thread while waiting, so the server can handle other requests. In ASP.NET Core, use the async versions everywhere, and never block with `.Result` or `.Wait()`.

> [!PITFALL]
> A `DbContext` is **not thread-safe**. Don't run two queries on the same context at once (for example with `Task.WhenAll`); await each one in turn, or use separate contexts.

## Practice

**1.** Write the query: the 5 newest books by a given author, newest first, read-only, returning only title and year.

:::solution
```csharp
var newest = await db.Books.AsNoTracking()
    .Where(b => b.Author == author)
    .OrderByDescending(b => b.Year)
    .Take(5)
    .Select(b => new { b.Title, b.Year })
    .ToListAsync();
```
:::

**2.** What's wrong here?

```csharp
var cheap = db.Books.ToList().Where(b => b.Year < 1950).Count();
```

:::answer
`ToList()` loads every book into memory first, then filters and counts in C#. Let the database do it: `await db.Books.CountAsync(b => b.Year < 1950)` sends one `SELECT COUNT(*) … WHERE` and returns a number. (It should also be async.)
:::

## Project: Books API with SQLite

> [!PROJECT]
> Replace the in-memory repository of your Books API (A4) with EF Core and SQLite:
> 1. A `Book` entity with `Title` (required, max 200), `Author` (required, max 120), `Year` and an optional, **unique** `Isbn`.
> 2. `LibraryDb` registered with `AddDbContext`, the connection string from configuration, and two seeded books.
> 3. An `InitialCreate` migration, applied at startup in Development only.
> 4. Endpoints, all async: `GET /books?page=&pageSize=&search=` (no tracking, paged, searching title and author), `GET /books/{id}`, `POST /books` (validation `400`, duplicate ISBN `409`), `PUT /books/{id}`, `DELETE /books/{id}`.
> 5. Data survives a restart.

:::hint
Check for a duplicate ISBN with `AnyAsync` before inserting; that gives a friendly `409`. The unique index is the safety net for two requests racing: catch `DbUpdateException` around `SaveChangesAsync` and return `409` there too.
:::

:::hint
For updates, load the entity (tracked), copy the new values onto it, and call `SaveChangesAsync`. EF only writes the columns that changed.
:::

:::solution Project solution
`appsettings.json`:

```json
{
  "ConnectionStrings": { "Library": "Data Source=library.db" },
  "Logging": { "LogLevel": { "Default": "Information", "Microsoft.AspNetCore": "Warning", "Microsoft.EntityFrameworkCore": "Warning" } },
  "AllowedHosts": "*"
}
```

`Program.cs`:

```csharp
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddDbContext<LibraryDb>(options => options
    .UseSqlite(builder.Configuration.GetConnectionString("Library"))
    .UseAsyncSeeding(async (context, _, ct) =>
    {
        var books = context.Set<Book>();
        if (!await books.AnyAsync(ct))
        {
            books.AddRange(
                new Book { Title = "The Pragmatic Programmer", Author = "Hunt & Thomas", Year = 1999, Isbn = "978-0201616224" },
                new Book { Title = "Clean Code", Author = "Robert C. Martin", Year = 2008, Isbn = "978-0132350884" });
            await context.SaveChangesAsync(ct);
        }
    }));

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<LibraryDb>().Database.MigrateAsync();
}

var books = app.MapGroup("/books");

books.MapGet("/", async (LibraryDb db, int page = 1, int pageSize = 10, string? search = null) =>
{
    page = Math.Max(page, 1);
    pageSize = Math.Clamp(pageSize, 1, 50);
    IQueryable<Book> query = db.Books.AsNoTracking();
    if (!string.IsNullOrWhiteSpace(search))
    {
        string pattern = $"%{search.Trim()}%";
        query = query.Where(b => EF.Functions.Like(b.Title, pattern) || EF.Functions.Like(b.Author, pattern));
    }
    int total = await query.CountAsync();
    var items = await query.OrderBy(b => b.Id).Skip((page - 1) * pageSize).Take(pageSize)
        .Select(b => BookDto.From(b)).ToListAsync();
    return Results.Ok(new { page, pageSize, total, items });
});

books.MapGet("/{id:int}", async (int id, LibraryDb db) =>
    await db.Books.AsNoTracking().FirstOrDefaultAsync(b => b.Id == id) is Book b
        ? Results.Ok(BookDto.From(b))
        : Results.NotFound());

books.MapPost("/", async (BookInput input, LibraryDb db) =>
{
    if (input.Validate() is { Count: > 0 } errors) return Results.ValidationProblem(errors);
    if (input.Isbn is not null && await db.Books.AnyAsync(b => b.Isbn == input.Isbn))
        return DuplicateIsbn(input.Isbn);

    var book = new Book { Title = input.Title!.Trim(), Author = input.Author!.Trim(), Year = input.Year, Isbn = input.Isbn };
    db.Books.Add(book);
    try { await db.SaveChangesAsync(); }
    catch (DbUpdateException) { return DuplicateIsbn(input.Isbn!); }   // lost a race with another request
    return Results.Created($"/books/{book.Id}", BookDto.From(book));
});

books.MapPut("/{id:int}", async (int id, BookInput input, LibraryDb db) =>
{
    if (input.Validate() is { Count: > 0 } errors) return Results.ValidationProblem(errors);
    var book = await db.Books.FindAsync(id);
    if (book is null) return Results.NotFound();
    if (input.Isbn is not null && await db.Books.AnyAsync(b => b.Isbn == input.Isbn && b.Id != id))
        return DuplicateIsbn(input.Isbn);

    (book.Title, book.Author, book.Year, book.Isbn) = (input.Title!.Trim(), input.Author!.Trim(), input.Year, input.Isbn);
    await db.SaveChangesAsync();
    return Results.Ok(BookDto.From(book));
});

books.MapDelete("/{id:int}", async (int id, LibraryDb db) =>
    await db.Books.Where(b => b.Id == id).ExecuteDeleteAsync() == 1 ? Results.NoContent() : Results.NotFound());

app.Run();

static IResult DuplicateIsbn(string isbn) =>
    Results.Problem(statusCode: 409, title: "Duplicate ISBN", detail: $"A book with ISBN {isbn} already exists.");
```

`Data.cs`:

```csharp
using Microsoft.EntityFrameworkCore;

public sealed class Book
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public required string Author { get; set; }
    public int Year { get; set; }
    public string? Isbn { get; set; }
}

public sealed class LibraryDb(DbContextOptions<LibraryDb> options) : DbContext(options)
{
    public DbSet<Book> Books => Set<Book>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Book>(b =>
        {
            b.Property(x => x.Title).HasMaxLength(200);
            b.Property(x => x.Author).HasMaxLength(120);
            b.Property(x => x.Isbn).HasMaxLength(20);
            b.HasIndex(x => x.Isbn).IsUnique();
        });
    }
}

public sealed record BookDto(int Id, string Title, string Author, int Year, string? Isbn)
{
    public static BookDto From(Book b) => new(b.Id, b.Title, b.Author, b.Year, b.Isbn);
}

public sealed record BookInput(string? Title, string? Author, int Year, string? Isbn)
{
    public Dictionary<string, string[]> Validate()
    {
        var errors = new Dictionary<string, string[]>();
        if (string.IsNullOrWhiteSpace(Title) || Title.Length > 200) errors["title"] = ["Title is required (at most 200 characters)."];
        if (string.IsNullOrWhiteSpace(Author) || Author.Length > 120) errors["author"] = ["Author is required (at most 120 characters)."];
        if (Year is < 1450 or > 2100) errors["year"] = ["Year must be between 1450 and 2100."];
        if (Isbn is { Length: > 20 }) errors["isbn"] = ["ISBN is at most 20 characters."];
        return errors;
    }
}
```

Create the migration and run:

```bash
dotnet ef migrations add InitialCreate
dotnet run
```

Try it:

```bash
curl -s 'localhost:5000/books?search=code'
curl -s -X POST localhost:5000/books -H 'Content-Type: application/json' -d '{"title":"Dune","author":"Frank Herbert","year":1965,"isbn":"978-0441013593"}'
curl -s -X POST localhost:5000/books -H 'Content-Type: application/json' -d '{"title":"Dune again","author":"F. H.","year":1965,"isbn":"978-0441013593"}'
curl -s -X PUT localhost:5000/books/3 -H 'Content-Type: application/json' -d '{"title":"Dune","author":"Frank Herbert","year":1966,"isbn":"978-0441013593"}'
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE localhost:5000/books/1
# stop and restart the app, then:
curl -s 'localhost:5000/books'
```

What comes back:

```text
{"page":1,"pageSize":10,"total":1,"items":[{"id":2,"title":"Clean Code","author":"Robert C. Martin","year":2008,"isbn":"978-0132350884"}]}
{"id":3,"title":"Dune","author":"Frank Herbert","year":1965,"isbn":"978-0441013593"}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.10","title":"Duplicate ISBN","status":409,"detail":"A book with ISBN 978-0441013593 already exists.","traceId":"00-b19bd5d35ee19dc2c0d8bb46cf9df316-9293439211f73bb5-00"}
{"id":3,"title":"Dune","author":"Frank Herbert","year":1966,"isbn":"978-0441013593"}
204
{"page":1,"pageSize":10,"total":2,"items":[{"id":2,"title":"Clean Code","author":"Robert C. Martin","year":2008,"isbn":"978-0132350884"},{"id":3,"title":"Dune","author":"Frank Herbert","year":1966,"isbn":"978-0441013593"}]}
```

After the restart, Dune (with its corrected year) is still there and book 1 is still gone: the data lives in `library.db`.
:::

> [!CHALLENGE]
> Add a `Genre` property, create an `AddGenre` migration, and look at the generated `Up` and `Down` methods. Then add a health check for the database with the `Microsoft.Extensions.Diagnostics.HealthChecks.EntityFrameworkCore` package: `builder.Services.AddHealthChecks().AddDbContextCheck<LibraryDb>()` (A7).

## Quick reference

| You want | Write |
|---|---|
| Register the context | `builder.Services.AddDbContext<Db>(o => o.UseSqlite(cs))` |
| A table | `public DbSet<Book> Books => Set<Book>();` |
| Configure columns | `model.Entity<Book>().Property(b => b.Title).HasMaxLength(200)` |
| Unique index | `model.Entity<Book>().HasIndex(b => b.Isbn).IsUnique()` |
| New migration / apply | `dotnet ef migrations add Name` / `dotnet ef database update` |
| Insert | `db.Add(entity); await db.SaveChangesAsync();` |
| Find by key | `await db.Books.FindAsync(id)` |
| Read-only query | `db.Books.AsNoTracking().Where(…).ToListAsync()` |
| Bulk delete / update | `ExecuteDeleteAsync()` / `ExecuteUpdateAsync(s => s.SetProperty(…))` |
| See the SQL | `query.ToQueryString()` |

## Self-check

**Q1.** Why is a `DbContext` registered as scoped?

:::answer
It's a unit of work: it tracks the entities one operation loaded and saves them together. One per request keeps tracking small and avoids sharing a non-thread-safe object between concurrent requests.
:::

**Q2.** When should you use `AsNoTracking()`?

:::answer
For read-only queries, such as GET endpoints returning data. It skips the change-tracking bookkeeping, which saves memory and time. Don't use it when you'll modify the entities and call `SaveChanges`.
:::

**Q3.** Why commit the `Migrations` folder?

:::answer
Migrations are the versioned history of your database schema. Everyone, every environment and the deployment pipeline needs the same migrations to build the same schema, and the snapshot is what the next `migrations add` compares against.
:::
