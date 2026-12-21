---
title: "A9: Relationships, queries and performance"
group: "Part 2: Data"
summary: One-to-many and many-to-many, navigation properties, Include, projection with Select, pagination, N+1, indexes and concurrency tokens.
decks: [http-status-codes]
---
## What you'll learn

- Modelling one-to-many and many-to-many relationships, with foreign keys and navigation properties
- Loading related data: `Include`, and projection with `Select` (usually better)
- Pagination: why `Skip`/`Take` slows down, and keyset pagination
- The N+1 problem, and how to see it in your logs
- Indexes, and reading the SQL EF Core sends
- Optimistic concurrency: two requests changing the same row at once

## Relationships

A8's Books API had one table. Real data is connected: an author writes many books, a book has many tags and each tag is on many books, a member borrows books. EF Core models a relationship with two things:

- a **foreign key** property, the column that holds the other row's id (`AuthorId`);
- **navigation properties**, which let you walk from one object to another (`book.Author`, `author.Books`).

```csharp
// excerpt from Data.cs
public sealed class Author
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public List<Book> Books { get; } = [];                 // one author, many books
}

public sealed class Book
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public int AuthorId { get; set; }                       // foreign key
    public Author Author { get; set; } = null!;             // navigation to the "one" side
    public List<Tag> Tags { get; } = [];                    // many-to-many
}

public sealed class Tag
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public List<Book> Books { get; } = [];
}
```

EF Core finds most of this by convention (a property called `AuthorId` next to one called `Author` is a foreign key). Say it explicitly in `OnModelCreating` when you want to choose the delete behaviour or just make it obvious:

```csharp
model.Entity<Book>(b =>
{
    b.HasOne(x => x.Author).WithMany(a => a.Books)
     .HasForeignKey(x => x.AuthorId)
     .OnDelete(DeleteBehavior.Restrict);            // can't delete an author who has books
    b.HasMany(x => x.Tags).WithMany(t => t.Books);  // EF creates the BookTag join table
});
```

| Relationship | Example | In the database |
|---|---|---|
| One-to-many | author → books | `Books.AuthorId` references `Authors.Id` |
| Many-to-many | books ↔ tags | a join table `BookTag(BooksId, TagsId)` |
| One-to-one | user → profile | `Profiles.UserId`, with a unique index |
| Many-to-many with data | member ↔ book, **with dates** | an entity of its own: `Loan` |

When the link itself has data (when was it borrowed? when is it due?), it's no longer a plain many-to-many: make it an entity, like `Loan`, with two one-to-many relationships.

> [!PITFALL]
> The default delete behaviour for a required relationship is **cascade**: deleting an author deletes all their books, and every loan of those books. That's right for "an order and its lines", and a nasty surprise for "an author and a library". Choose `Restrict` when children should block the delete.

## Loading related data

Navigation properties are **not** loaded automatically. Query a book and `book.Author` is `null` (or, with the `null!` trick, a crash waiting to happen). There are two ways to get related data:

**`Include`** loads whole related entities along with the main one:

```csharp
var loan = await db.Loans.Include(l => l.Book).FirstOrDefaultAsync(l => l.Id == id);
loan.Book.OnLoan--;                                  // Book is loaded and tracked, ready to change
```

**Projection** with `Select` asks for exactly the columns you need, walking navigations freely, and EF turns it into joins:

```csharp
var items = await db.Books
    .OrderBy(b => b.Id)
    .Take(20)
    .Select(b => new BookSummary(b.Id, b.Title, b.Year, b.Author.Name,
                                 b.Tags.Select(t => t.Name).ToList(), b.Copies - b.OnLoan))
    .ToListAsync();
```

Use `Include` when you're going to **change** the entities. For **reading** (most GET endpoints), project into a DTO: it's one query, fetches only what the response needs, isn't tracked, and you can't accidentally return an entity with a password hash on it.

> [!NOTE]
> Including two collections (`Include(a => a.Books).Include(a => a.Awards)`) in one query multiplies the rows: 10 books × 10 awards = 100 rows for one author. That's called **cartesian explosion**. `AsSplitQuery()` tells EF to run one query per collection instead.

## Pagination

A8 paged with `Skip((page - 1) * pageSize).Take(pageSize)`, which becomes `LIMIT 20 OFFSET 20000` on page 1,001. To skip 20,000 rows the database still has to find and count them, so later pages get slower and slower. And if a row is inserted while someone is paging, everything shifts by one: they see a row twice, or miss one.

**Keyset pagination** (also called seek or cursor pagination) asks for "the next 20 after the last id you saw" instead:

```csharp
var items = await db.Books
    .Where(b => b.Id > after)       // uses the primary key index: a jump, not a scan
    .OrderBy(b => b.Id)
    .Take(pageSize)
    .ToListAsync();
int? next = items.Count == pageSize ? items[^1].Id : null;   // the client sends this back as ?after=
```

Every page costs the same, and inserts don't shift anything. The price: no "jump to page 57", just next (and, with a reversed query, previous). That's exactly what infinite scrolling and API clients need.

| | Offset (`Skip`/`Take`) | Keyset (`Where Id > after`) |
|---|---|---|
| Page 1,000 | slow: skips 20,000 rows | as fast as page 1 |
| Rows inserted while paging | duplicates or gaps | stable |
| Jump to page N | yes | no |
| Good for | small admin tables | APIs, feeds, big tables |

To page by something other than the id, such as newest first, order by that column **and** the id as a tie-breaker, and seek on both: `.Where(b => b.Year < lastYear || (b.Year == lastYear && b.Id > lastId))`.

## The N+1 problem

This is the most common performance bug in data-backed apps. It looks innocent:

```csharp
foreach (var author in await db.Authors.Take(25).ToListAsync())              // 1 query
{
    var books = await db.Books.Where(b => b.AuthorId == author.Id).ToListAsync();   // + 1 per author
    rows.Add(new AuthorStats(author.Name, books.Count, books.Min(b => b.Year), books.Max(b => b.Year)));
}
```

One query for the list, then one more **per row**: 26 queries for 25 authors, and 1,001 for a page of 1,000. Each is fast, but every one is a round trip to the database, and with a database on another server those add up. The fix is to ask for everything in one query:

```csharp
await db.Authors.OrderBy(a => a.Id).Take(25)
    .Select(a => new AuthorStats(a.Name, a.Books.Count, a.Books.Min(b => b.Year), a.Books.Max(b => b.Year)))
    .ToListAsync();
```

In the project, both versions are endpoints, and a small interceptor adds an `X-Query-Count` header to every response:

```text
$ curl -s -o /dev/null -D - localhost:5000/reports/authors-slow | grep X-Query
X-Query-Count: 26
$ curl -s -o /dev/null -D - localhost:5000/reports/authors | grep X-Query
X-Query-Count: 1
```

Even with SQLite in the same process, where a round trip costs almost nothing, the N+1 version took 15 to 23 ms and the single query 2 to 3 ms. Against a database server on the network, multiply the difference by the round-trip time.

> [!TIP]
> Turn on EF Core's command logging in development and **read it**. A page that logs dozens of near-identical `SELECT`s is N+1. Set it in `appsettings.Development.json`: `"Microsoft.EntityFrameworkCore.Database.Command": "Information"`.

## Reading the SQL

With command logging on, every query shows its SQL and how long it took. This is the book list filtered by tag, from `GET /books?after=20&pageSize=2&tag=poetry`:

```sql
SELECT "b1"."Id", "b1"."Title", "b1"."Year", "a"."Name", "a"."Id", "s"."Name", "s"."BooksId", "s"."TagsId", "s"."Id", "b1"."Copies" - "b1"."OnLoan"
FROM (
    SELECT "b"."Id", "b"."AuthorId", "b"."Copies", "b"."OnLoan", "b"."Title", "b"."Year"
    FROM "Books" AS "b"
    WHERE "b"."Id" > @after AND EXISTS (
        SELECT 1
        FROM "BookTag" AS "b0"
        INNER JOIN "Tags" AS "t" ON "b0"."TagsId" = "t"."Id"
        WHERE "b"."Id" = "b0"."BooksId" AND "t"."Name" = @tag)
    ORDER BY "b"."Id"
    LIMIT @p
) AS "b1"
INNER JOIN "Authors" AS "a" ON "b1"."AuthorId" = "a"."Id"
LEFT JOIN (
    SELECT "t0"."Name", "b2"."BooksId", "b2"."TagsId", "t0"."Id"
    FROM "BookTag" AS "b2"
    INNER JOIN "Tags" AS "t0" ON "b2"."TagsId" = "t0"."Id"
) AS "s" ON "b1"."Id" = "s"."BooksId"
ORDER BY "b1"."Id", "a"."Id", "s"."BooksId", "s"."TagsId"
```

`b.Tags.Any(...)` became `EXISTS`, `b.Author.Name` an `INNER JOIN`, the tag list a `LEFT JOIN`, and `Copies - OnLoan` is computed by the database. The values are parameters (`@after`, `@tag`), never pasted into the SQL, so there's no SQL injection. (Values show as `?` in logs unless you turn on `EnableSensitiveDataLogging()`, which you should only do on your own machine.)

### Indexes

An **index** lets the database find rows by a column without reading the whole table, like the index at the back of a book. Primary keys and foreign keys get one automatically. Add your own for columns you filter or sort by often:

```csharp
b.HasIndex(x => x.Title);                                   // search and sort by title
m.HasIndex(x => x.Email).IsUnique();                        // fast lookup, and no duplicates
l.HasIndex(x => new { x.MemberId, x.ReturnedAt });          // "this member's open loans"
```

The composite index serves `WHERE MemberId = @id AND ReturnedAt IS NULL` directly. Indexes aren't free: each one makes inserts and updates a little slower and takes space, so add them for real queries, not "just in case".

## Optimistic concurrency

Two people borrow the last copy of a book at the same moment. Both requests load the book, both see `OnLoan = 2` of 3 copies, both add one, both save `OnLoan = 3`: two loans, but the count only went up by one.

A **concurrency token** stops this. Mark a property as one, change it on every update, and EF adds it to the `WHERE` clause:

```csharp
b.Property(x => x.Version).IsConcurrencyToken();
```

```sql
UPDATE "Books" SET "OnLoan" = @p0, "Version" = @p1
WHERE "Id" = @p2 AND "Version" = @p3
RETURNING 1;
```

If someone else saved first, the version no longer matches, no row is updated, and `SaveChangesAsync` throws `DbUpdateConcurrencyException`. Catch it and return `409 Conflict` (or reload and retry). It's called **optimistic** because nothing is locked: you assume conflicts are rare and detect the ones that happen.

> [!NOTE]
> On SQL Server, use a `byte[]` property with `[Timestamp]` (a `rowversion` column), which the database updates by itself. PostgreSQL has the hidden `xmin` column. SQLite has neither, so the project increments an `int` by hand.

A **check constraint** is a last line of defence that holds even if a bug skips your C# checks:

```csharp
b.ToTable(t => t.HasCheckConstraint("CK_Book_OnLoan", "OnLoan >= 0 AND OnLoan <= Copies"));
```

## Practice

**1.** Return the 10 members with the most loans ever, with their loan count, in one query.

:::solution
```csharp
var top = await db.Members
    .OrderByDescending(m => m.Loans.Count)
    .Take(10)
    .Select(m => new { m.Name, Loans = m.Loans.Count })
    .ToListAsync();
```

`m.Loans.Count` inside the query becomes a `COUNT(*)` subquery; nothing is loaded into memory except the 10 results.
:::

**2.** Spot the N+1:

```csharp
var books = await db.Books.Take(50).ToListAsync();
foreach (var book in books)
{
    var author = await db.Authors.FindAsync(book.AuthorId);
    Console.WriteLine($"{book.Title} by {author!.Name}");
}
```

:::answer
One query for the books, then a `FindAsync` per book: up to 51 queries. (`FindAsync` skips the database for authors already tracked, so it may be fewer, but it's still one per distinct author.) Project instead: `db.Books.Take(50).Select(b => new { b.Title, Author = b.Author.Name })`, one query with a join.
:::

**3.** Page loans newest first with keyset pagination, given the last `LoanedAt` and `Id` the client saw.

:::solution
```csharp
var page = await db.Loans
    .Where(l => l.LoanedAt < lastLoanedAt || (l.LoanedAt == lastLoanedAt && l.Id < lastId))
    .OrderByDescending(l => l.LoanedAt).ThenByDescending(l => l.Id)
    .Take(20)
    .Select(l => new { l.Id, l.LoanedAt, l.Book.Title })
    .ToListAsync();
```

The `Id` tie-breaker matters: two loans can have the same time, and without it one could be skipped. An index on `(LoanedAt, Id)` makes it fast.
:::

## Project: Library API

> [!PROJECT]
> Build a Library API with EF Core and SQLite:
> 1. Entities `Author`, `Book`, `Tag`, `Member` and `Loan`: authors have many books (deleting an author with books is refused), books and tags are many-to-many, and a loan connects a member and a book with dates.
> 2. A seeder that fills an empty database with 100 authors, about 1,000 books and 20 members, the same every time.
> 3. `GET /books?after=&pageSize=&tag=` with keyset pagination, returning author name, tags and available copies in **one** query.
> 4. `GET /authors/{id}` with their books, `GET /members/{id}/loans` with open loans.
> 5. `GET /reports/authors-slow` (N+1, on purpose) and `GET /reports/authors` (one query), and an `X-Query-Count` header on every response.
> 6. `POST /loans` and `POST /loans/{id}/return`, keeping `Book.OnLoan` right even when two loans race, with a concurrency token and a check constraint.

:::hint
To count queries, derive from `DbCommandInterceptor` and override `ReaderExecutingAsync` and `NonQueryExecutingAsync`. Keep the count in an `AsyncLocal<T>`, which follows the request through every `await`, and add the header in `Response.OnStarting`.
:::

:::hint
To test the race, give the loan request a demo-only `pauseMs` that waits between reading the book and saving, then fire two requests at once with `curl ... & curl ...`.
:::

:::solution Project solution
Create the project and add EF Core:

```bash
dotnet new web -n LibraryApi
cd LibraryApi
dotnet add package Microsoft.EntityFrameworkCore.Sqlite
dotnet add package Microsoft.EntityFrameworkCore.Design
```

```csharp
// Data.cs
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Storage.ValueConversion;

public sealed class Author
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public List<Book> Books { get; } = [];                 // one author, many books
}

public sealed class Book
{
    public int Id { get; set; }
    public required string Title { get; set; }
    public int Year { get; set; }
    public int Copies { get; set; } = 1;
    public int OnLoan { get; set; }                         // how many copies are out now
    public int Version { get; set; }                        // concurrency token

    public int AuthorId { get; set; }                       // foreign key
    public Author Author { get; set; } = null!;             // navigation to the "one" side
    public List<Tag> Tags { get; } = [];                    // many-to-many
    public List<Loan> Loans { get; } = [];
}

public sealed class Tag
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public List<Book> Books { get; } = [];
}

public sealed class Member
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public required string Email { get; set; }
    public List<Loan> Loans { get; } = [];
}

public sealed class Loan
{
    public int Id { get; set; }
    public int BookId { get; set; }
    public Book Book { get; set; } = null!;
    public int MemberId { get; set; }
    public Member Member { get; set; } = null!;
    public DateTime LoanedAt { get; set; }                  // UTC
    public DateTime DueAt { get; set; }
    public DateTime? ReturnedAt { get; set; }
}

public sealed class LibraryDb(DbContextOptions<LibraryDb> options) : DbContext(options)
{
    public DbSet<Author> Authors => Set<Author>();
    public DbSet<Book> Books => Set<Book>();
    public DbSet<Tag> Tags => Set<Tag>();
    public DbSet<Member> Members => Set<Member>();
    public DbSet<Loan> Loans => Set<Loan>();

    // SQLite has no date type, and reads every DateTime back as Kind.Unspecified.
    // All our times are UTC, so say so when reading them (M22).
    protected override void ConfigureConventions(ModelConfigurationBuilder config) =>
        config.Properties<DateTime>().HaveConversion<UtcConverter>();

    sealed class UtcConverter() : ValueConverter<DateTime, DateTime>(
        toDb => toDb.ToUniversalTime(), fromDb => DateTime.SpecifyKind(fromDb, DateTimeKind.Utc));

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Author>().Property(a => a.Name).HasMaxLength(120);

        model.Entity<Book>(b =>
        {
            b.Property(x => x.Title).HasMaxLength(200);
            b.HasIndex(x => x.Title);
            b.HasOne(x => x.Author).WithMany(a => a.Books)
             .HasForeignKey(x => x.AuthorId)
             .OnDelete(DeleteBehavior.Restrict);            // can't delete an author who has books
            b.HasMany(x => x.Tags).WithMany(t => t.Books);  // EF creates the BookTag join table
            b.Property(x => x.Version).IsConcurrencyToken();
            b.ToTable(t => t.HasCheckConstraint("CK_Book_OnLoan", "OnLoan >= 0 AND OnLoan <= Copies"));
        });

        model.Entity<Tag>().HasIndex(t => t.Name).IsUnique();

        model.Entity<Member>(m =>
        {
            m.Property(x => x.Email).HasMaxLength(254);
            m.HasIndex(x => x.Email).IsUnique();
        });

        model.Entity<Loan>(l =>
        {
            l.HasOne(x => x.Book).WithMany(b => b.Loans).HasForeignKey(x => x.BookId);
            l.HasOne(x => x.Member).WithMany(m => m.Loans).HasForeignKey(x => x.MemberId);
            l.HasIndex(x => new { x.MemberId, x.ReturnedAt });   // "this member's open loans"
        });
    }
}
```

```csharp
// Seed.cs
using Microsoft.EntityFrameworkCore;

public static class Seed
{
    /// <summary>Fills an empty database with made-up data: the same data every time.</summary>
    public static async Task RunAsync(DbContext context, bool _, CancellationToken ct)
    {
        if (await context.Set<Author>().AnyAsync(ct)) return;

        var random = new Random(7);
        string[] first = ["Ada", "Alan", "Grace", "Linus", "Barbara", "Ken", "Margaret", "Dennis", "Radia", "Donald"];
        string[] last = ["Lovelace", "Turing", "Hopper", "Torvalds", "Liskov", "Thompson", "Hamilton", "Ritchie", "Perlman", "Knuth"];
        string[] words = ["Secret", "Garden", "Code", "River", "Night", "Machine", "Winter", "Signal", "Glass", "Engine", "Paper", "Storm"];
        var tags = new[] { "fiction", "history", "science", "computing", "poetry", "travel" }
            .Select(name => new Tag { Name = name }).ToList();

        var authors = new List<Author>();
        for (int i = 0; i < 100; i++)
        {
            var author = new Author { Name = $"{first[i % 10]} {last[i / 10]}" };
            for (int j = 0, n = random.Next(5, 16); j < n; j++)
            {
                var book = new Book
                {
                    Title = $"The {words[random.Next(words.Length)]} of {words[random.Next(words.Length)]}",
                    Year = random.Next(1900, 2027),
                    Copies = random.Next(1, 4),
                };
                book.Tags.Add(tags[random.Next(tags.Count)]);
                if (random.Next(3) == 0) book.Tags.Add(tags[random.Next(tags.Count)]);
                author.Books.Add(book);
            }
            authors.Add(author);
        }
        context.AddRange(authors);
        context.AddRange(Enumerable.Range(1, 20).Select(i =>
            new Member { Name = $"Member {i}", Email = $"member{i}@example.com" }));
        await context.SaveChangesAsync(ct);
    }
}
```

```csharp
// QueryCounter.cs
using System.Data.Common;
using Microsoft.EntityFrameworkCore.Diagnostics;

/// <summary>Counts the SQL commands EF Core runs, so each response can report it.</summary>
public sealed class QueryCounter : DbCommandInterceptor
{
    static readonly AsyncLocal<StrongBox> _current = new();
    sealed class StrongBox { public int Count; }

    public static void Start() => _current.Value = new StrongBox();
    public static int Count => _current.Value?.Count ?? 0;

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
        if (_current.Value is { } box) Interlocked.Increment(ref box.Count);
    }
}
```

```csharp
// Program.cs
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddProblemDetails();
builder.Services.AddSingleton(TimeProvider.System);
builder.Services.AddDbContext<LibraryDb>(options => options
    .UseSqlite(builder.Configuration.GetConnectionString("Library"))
    .AddInterceptors(new QueryCounter())
    .UseAsyncSeeding(Seed.RunAsync));

var app = builder.Build();
app.UseExceptionHandler();
app.UseStatusCodePages();

// Every response says how many SQL commands it took.
app.Use(async (context, next) =>
{
    QueryCounter.Start();
    context.Response.OnStarting(() =>
    {
        context.Response.Headers["X-Query-Count"] = QueryCounter.Count.ToString();
        return Task.CompletedTask;
    });
    await next(context);
});

if (app.Environment.IsDevelopment())
{
    using var scope = app.Services.CreateScope();
    await scope.ServiceProvider.GetRequiredService<LibraryDb>().Database.MigrateAsync();
}

// Keyset pagination: "the next 20 after id X". Fast on page 1 and page 1000 alike.
app.MapGet("/books", async (LibraryDb db, int after = 0, int pageSize = 20, string? tag = null) =>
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

// One author with their books: a projection, so one query and only the columns we need.
app.MapGet("/authors/{id:int}", async (int id, LibraryDb db) =>
    await db.Authors
        .Where(a => a.Id == id)
        .Select(a => new
        {
            a.Id,
            a.Name,
            Books = a.Books.OrderBy(b => b.Year).Select(b => new { b.Id, b.Title, b.Year }).ToList(),
        })
        .FirstOrDefaultAsync() is { } author
        ? Results.Ok(author)
        : Results.NotFound());

// The same report two ways: the N+1 way, and the right way.
app.MapGet("/reports/authors-slow", async (LibraryDb db) =>
{
    var rows = new List<AuthorStats>();
    foreach (var author in await db.Authors.OrderBy(a => a.Id).Take(25).ToListAsync())
    {
        var books = await db.Books.Where(b => b.AuthorId == author.Id).ToListAsync();   // one query per author
        rows.Add(new AuthorStats(author.Name, books.Count, books.Min(b => b.Year), books.Max(b => b.Year)));
    }
    return rows;
});

app.MapGet("/reports/authors", async (LibraryDb db) =>
    await db.Authors.OrderBy(a => a.Id).Take(25)
        .Select(a => new AuthorStats(a.Name, a.Books.Count, a.Books.Min(b => b.Year), a.Books.Max(b => b.Year)))
        .ToListAsync());

app.MapGet("/members/{id:int}/loans", async (int id, LibraryDb db) =>
    await db.Loans
        .Where(l => l.MemberId == id && l.ReturnedAt == null)
        .OrderBy(l => l.DueAt)
        .Select(l => new { l.Id, l.Book.Title, Author = l.Book.Author.Name, l.DueAt })
        .ToListAsync());

app.MapPost("/loans", async (LoanRequest request, LibraryDb db, TimeProvider clock) =>
{
    var book = await db.Books.FindAsync(request.BookId);
    if (book is null) return Results.NotFound();
    if (!await db.Members.AnyAsync(m => m.Id == request.MemberId))
        return Results.Problem(statusCode: 400, title: "No such member");
    if (book.OnLoan >= book.Copies)
        return Results.Problem(statusCode: 409, title: "No copies left", detail: $"All {book.Copies} copies of {book.Title} are on loan.");

    if (request.PauseMs > 0) await Task.Delay(request.PauseMs);   // demo only: widens the race window

    var now = clock.GetUtcNow().UtcDateTime;
    book.OnLoan++;
    book.Version++;                       // UPDATE ... WHERE Id = @id AND Version = @old
    var loan = new Loan { Book = book, MemberId = request.MemberId, LoanedAt = now, DueAt = now.AddDays(21) };
    db.Loans.Add(loan);
    try
    {
        await db.SaveChangesAsync();
    }
    catch (DbUpdateConcurrencyException)
    {
        return Results.Problem(statusCode: 409, title: "Changed by someone else",
                               detail: "Another loan of this book was saved first. Try again.");
    }
    return Results.Created($"/loans/{loan.Id}", new { loan.Id, book.Title, loan.DueAt, Left = book.Copies - book.OnLoan });
});

app.MapPost("/loans/{id:int}/return", async (int id, LibraryDb db, TimeProvider clock) =>
{
    var loan = await db.Loans.Include(l => l.Book).FirstOrDefaultAsync(l => l.Id == id);
    if (loan is null) return Results.NotFound();
    if (loan.ReturnedAt is not null) return Results.Problem(statusCode: 409, title: "Already returned");

    loan.ReturnedAt = clock.GetUtcNow().UtcDateTime;
    loan.Book.OnLoan--;
    loan.Book.Version++;
    await db.SaveChangesAsync();
    return Results.NoContent();
});

app.Run();

public sealed record BookSummary(int Id, string Title, int Year, string Author, List<string> Tags, int Available);
public sealed record AuthorStats(string Author, int Books, int First, int Latest);
public sealed record LoanRequest(int BookId, int MemberId, int PauseMs = 0);
```

`appsettings.json` is the same as A8's, with `"Library": "Data Source=library.db"`. Create the migration and run:

```bash
dotnet ef migrations add InitialCreate
dotnet run
```

Try it:

```text
$ curl -s 'localhost:5000/books?after=20&pageSize=2&tag=poetry'
{"items":[{"id":22,"title":"The Code of Engine","year":2017,"author":"Grace Lovelace","tags":["poetry"],"available":3},{"id":32,"title":"The River of Secret","year":1947,"author":"Linus Lovelace","tags":["poetry"],"available":2}],"next":32}
$ curl -s -X POST localhost:5000/loans -H 'Content-Type: application/json' -d '{"bookId":2,"memberId":3}'
{"id":1,"title":"The Paper of Paper","dueAt":"2027-01-11T04:24:20.0552196Z","left":2}
$ curl -s localhost:5000/members/3/loans
[{"id":1,"title":"The Paper of Paper","author":"Ada Lovelace","dueAt":"2027-01-11T04:24:20.0552196Z"}]
```

Two loans of the same book at the same moment (each waits 500 ms between reading and saving):

```text
$ curl -s -X POST localhost:5000/loans -H 'Content-Type: application/json' -d '{"bookId":5,"memberId":4,"pauseMs":500}' &
$ curl -s -X POST localhost:5000/loans -H 'Content-Type: application/json' -d '{"bookId":5,"memberId":5,"pauseMs":500}'
{"id":3,"title":"The Secret of Machine","dueAt":"2027-01-11T04:24:30.5472977Z","left":2}
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.10","title":"Changed by someone else","status":409,"detail":"Another loan of this book was saved first. Try again.","traceId":"00-c0cac094b18aac3b905d8e62afee4691-b76ac0c1df85d4db-00"}
$ curl -s 'localhost:5000/books?after=4&pageSize=1'
{"items":[{"id":5,"title":"The Secret of Machine","year":1991,"author":"Ada Lovelace","tags":["fiction","history"],"available":2}],"next":5}
```

One loan, and the count is right: 3 copies, 2 available. Without the concurrency token, both requests succeed and `available` still says 2 with two copies out.

The `dueAt` values end in `Z` because of the `UtcConverter`: SQLite has no date type, so without it EF reads times back with `Kind = Unspecified` and the JSON has no time zone (M22).
:::

> [!CHALLENGE]
> Add `GET /books/offset?page=` with `Skip`/`Take`, seed 200,000 books, and time page 1 and page 9,000 of both endpoints with `curl -w '%{time_total}'`. Then add `GET /books?sort=year` with keyset pagination on `(Year, Id)`, and an index to match.

## Quick reference

| You want | Write |
|---|---|
| One-to-many | `HasOne(b => b.Author).WithMany(a => a.Books).HasForeignKey(b => b.AuthorId)` |
| Many-to-many | `HasMany(b => b.Tags).WithMany(t => t.Books)` |
| Block deleting parents | `.OnDelete(DeleteBehavior.Restrict)` |
| Load related entities to change | `db.Loans.Include(l => l.Book)` |
| Read related data | `.Select(b => new Dto(b.Title, b.Author.Name, b.Tags.Select(t => t.Name).ToList()))` |
| Two collections, no explosion | `.Include(...).Include(...).AsSplitQuery()` |
| Keyset page | `.Where(x => x.Id > after).OrderBy(x => x.Id).Take(n)` |
| Index / unique / composite | `HasIndex(x => x.A)`, `.IsUnique()`, `HasIndex(x => new { x.A, x.B })` |
| Concurrency token | `Property(x => x.Version).IsConcurrencyToken()`, catch `DbUpdateConcurrencyException` |
| Check constraint | `ToTable(t => t.HasCheckConstraint("CK_Name", "sql"))` |
| See the SQL | log `Microsoft.EntityFrameworkCore.Database.Command` at `Information`, or `query.ToQueryString()` |

## Self-check

**Q1.** What's the N+1 problem, and how do you spot it?

:::answer
Loading a list with one query, then running one more query for each item in it (often hidden in a loop or a lazy-loaded navigation property). It shows up in the logs as many near-identical `SELECT`s for one request. Fix it with a projection or `Include` that gets everything in one query.
:::

**Q2.** Why does `Skip(20000).Take(20)` get slow, and what's the alternative?

:::answer
The database has to walk past the 20,000 skipped rows before returning 20, so each later page costs more. Keyset pagination (`Where(x => x.Id > lastSeenId).OrderBy(x => x.Id).Take(20)`) jumps straight to the right place using an index, so every page costs the same.
:::

**Q3.** When would you use `Include`, and when `Select`?

:::answer
`Include` when you need whole, tracked entities because you're going to change and save them. `Select` (projection) for reading: one query, only the columns the response needs, no tracking, and no risk of exposing fields you didn't mean to.
:::

**Q4.** What does a concurrency token do?

:::answer
EF adds the token's original value to the `WHERE` clause of every `UPDATE` and `DELETE`. If another request changed the row (and the token) in the meantime, no row matches, and `SaveChanges` throws `DbUpdateConcurrencyException` instead of silently overwriting the other change.
:::
