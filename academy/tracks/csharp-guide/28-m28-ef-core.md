---
title: "M28: Databases with EF Core"
group: "Part 5: Building apps"
summary: Entity Framework Core with SQLite, DbContext, relationships, migrations, tracking, Include and the N+1 problem, concurrency and transactions.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- What an ORM does, and how EF Core maps classes to tables
- A `DbContext`, `DbSet`s, and configuring the model: lengths, precision, indexes and relationships
- Migrations: creating the database from your model and changing it safely
- Querying with LINQ, and reading the SQL it becomes
- Tracking versus `AsNoTracking`, and updates and deletes
- `Include`, projections, and the N+1 problem
- Optimistic concurrency, and what a transaction guarantees

Step 4 of the Expense Tracker: a SQLite database behind the same `IExpenseStore` interface, with migrations to create and change it. The API keeps every endpoint exactly as it was; only the store underneath changes.

## From objects to tables

A JSON file is fine for one person's expenses. A database is what you want once the data grows, or several people or requests use it at once: it reads only the rows a query needs, keeps an index so it can find them fast, enforces rules (an expense must point to a real category), and makes each change all-or-nothing.

Databases speak SQL. **Entity Framework Core** (EF Core) is .NET's **ORM**, object-relational mapper: it maps your classes to tables, turns your LINQ queries into SQL, and turns the rows that come back into objects. You still need to know what SQL it writes, because that's where performance lives, and this module shows the SQL for every query.

This module uses **SQLite**: a whole database in one file, with nothing to install or run. EF Core supports PostgreSQL, SQL Server, MySQL and others through other **providers**, and almost all of this module carries over unchanged.

> [!NOTE]
> The SQL track on this site teaches SQL itself. You don't need it for this module, but reading a few of its lessons makes the SQL below easier to follow.

## A Data project

The database code gets its own project, so Core still knows nothing about databases (M25's rule: references point towards Core). The API references it; the EF Core command-line tool, `dotnet ef`, is installed as a **local tool**, recorded in `dotnet-tools.json` at the solution root so everyone who clones the solution gets the same version with `dotnet tool restore`:

```text
$ dotnet new classlib -n ExpenseTracker.Data -o src/ExpenseTracker.Data
The template "Class Library" was created successfully.
$ dotnet sln add src/ExpenseTracker.Data
Project `src/ExpenseTracker.Data/ExpenseTracker.Data.csproj` added to the solution.
$ dotnet reference add src/ExpenseTracker.Core --project src/ExpenseTracker.Data
Reference `..\ExpenseTracker.Core\ExpenseTracker.Core.csproj` added to the project.
$ dotnet reference add src/ExpenseTracker.Data --project src/ExpenseTracker.Api
Reference `..\ExpenseTracker.Data\ExpenseTracker.Data.csproj` added to the project.
$ dotnet package add Microsoft.EntityFrameworkCore.Sqlite --version 10.0.16 --project src/ExpenseTracker.Data
info : PackageReference for package 'Microsoft.EntityFrameworkCore.Sqlite' added to '/Users/you/code/ExpenseTracker/src/ExpenseTracker.Data/ExpenseTracker.Data.csproj' and PackageVersion added to central package management file '/Users/you/code/ExpenseTracker/Directory.Packages.props'.
$ dotnet package add Microsoft.EntityFrameworkCore.Design --version 10.0.16 --project src/ExpenseTracker.Api
info : PackageReference for package 'Microsoft.EntityFrameworkCore.Design' added to '/Users/you/code/ExpenseTracker/src/ExpenseTracker.Api/ExpenseTracker.Api.csproj' and PackageVersion added to central package management file '/Users/you/code/ExpenseTracker/Directory.Packages.props'.
$ dotnet new tool-manifest
The template "Dotnet local tool manifest file" was created successfully.

$ dotnet tool install dotnet-ef --version 10.0.16
You can invoke the tool from this directory using the following commands: 'dotnet tool run dotnet-ef' or 'dotnet dotnet-ef'.
Tool 'dotnet-ef' (version '10.0.16') was successfully installed. Entry is added to the manifest file /Users/you/code/ExpenseTracker/dotnet-tools.json.
```

`Microsoft.EntityFrameworkCore.Sqlite` is the provider, and brings EF Core with it. `Microsoft.EntityFrameworkCore.Design` is only needed by `dotnet ef` at design time, so it goes in the **startup project**, the app that `dotnet ef` builds and runs to find your settings. Here is the API's project file afterwards:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <ItemGroup>
    <PackageReference Include="Microsoft.AspNetCore.OpenApi" />
    <PackageReference Include="Microsoft.EntityFrameworkCore.Design">
      <IncludeAssets>runtime; build; native; contentfiles; analyzers; buildtransitive</IncludeAssets>
      <PrivateAssets>all</PrivateAssets>
    </PackageReference>
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\ExpenseTracker.Core\ExpenseTracker.Core.csproj" />
    <ProjectReference Include="..\ExpenseTracker.Data\ExpenseTracker.Data.csproj" />
  </ItemGroup>

</Project>
```

## The DbContext

A `DbContext` is a session with the database. Its `DbSet<T>` properties are the tables, and `OnModelCreating` describes everything EF can't work out from the classes alone:

```csharp
// src/ExpenseTracker.Data/ExpenseDbContext.cs
using ExpenseTracker.Core.Domain;
using Microsoft.EntityFrameworkCore;

namespace ExpenseTracker.Data;

/// <summary>The database session: the tables, and how the classes map onto them.</summary>
public sealed class ExpenseDbContext(DbContextOptions<ExpenseDbContext> options) : DbContext(options)
{
    public DbSet<Category> Categories => Set<Category>();
    public DbSet<Expense> Expenses => Set<Expense>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Category>(category =>
        {
            category.Property(c => c.Name).HasMaxLength(50);
            category.HasIndex(c => c.Name).IsUnique();
            category.Property(c => c.MonthlyBudget).HasPrecision(10, 2);
        });

        modelBuilder.Entity<Expense>(expense =>
        {
            expense.Property(e => e.Description).HasMaxLength(200);   // the same limit as the rules
            expense.Property(e => e.Amount).HasPrecision(10, 2);

            // Every expense belongs to one category. Restrict: a category with expenses can't be deleted.
            expense.HasOne(e => e.Category)
                .WithMany()
                .HasForeignKey(e => e.CategoryId)
                .OnDelete(DeleteBehavior.Restrict);

            expense.HasIndex(e => e.Date);   // most queries pick a month
            expense.HasIndex(e => new { e.CategoryId, e.Date });   // "this category, this month"

            // A hidden column that changes on every update, for optimistic concurrency.
            expense.Property<int>("Version").IsConcurrencyToken();
        });
    }

    public override Task<int> SaveChangesAsync(bool acceptAllChangesOnSuccess, CancellationToken cancellationToken = default)
    {
        foreach (var entry in ChangeTracker.Entries<Expense>().Where(e => e.State == EntityState.Modified))
            entry.Property<int>("Version").CurrentValue++;
        return base.SaveChangesAsync(acceptAllChangesOnSuccess, cancellationToken);
    }
}
```

EF works most things out by **convention**: a property named `Id` is the primary key, and the database generates it; `CategoryId` next to a `Category` property is a foreign key. The rest is configuration:

- **Lengths** (`HasMaxLength`) become column sizes on databases that have them, and limits EF checks.
- **Precision** for money: `HasPrecision(10, 2)` means up to 10 digits, 2 after the point.
- **Indexes** make lookups fast. The unique index on `Name` also means two categories can't share a name.
- The **relationship**: every expense has one category, and a category has many expenses. `OnDelete(Restrict)` means deleting a category that still has expenses fails, instead of silently deleting them too (`Cascade`).
- `Version` is a **shadow property**: a column in the table with no property in the class. It's for concurrency, later in this module.

For that relationship, `Expense` gained one property: a `Category` navigation, which EF fills when a query asks for it. It's marked `[JsonIgnore]`, so the API's JSON doesn't change:

```csharp
// src/ExpenseTracker.Core/Domain/Expense.cs
using System.Text.Json.Serialization;

namespace ExpenseTracker.Core.Domain;

public class Expense
{
    public int Id { get; set; }
    public DateOnly Date { get; set; }
    public decimal Amount { get; set; }
    public string Description { get; set; } = "";
    public int CategoryId { get; set; }

    /// <summary>
    /// The category itself, when a database query asks for it (M28). Never sent as JSON:
    /// clients get CategoryId, and the categories from their own endpoint.
    /// </summary>
    [JsonIgnore]
    public Category? Category { get; set; }
}

/// <summary>What a caller sends to add or change an expense. The service checks it before anything is stored.</summary>
public record ExpenseInput(DateOnly Date, decimal Amount, int CategoryId, string Description);

/// <summary>Which expenses to list. Every part is optional.</summary>
public record ExpenseFilter(DateOnly? From = null, DateOnly? To = null, int? CategoryId = null);
```

## Migrations

A **migration** is a C# class that changes the database's shape: create a table, add a column, add an index. `dotnet ef migrations add` compares your model with the last migration's snapshot and writes the difference for you:

```text
$ dotnet ef migrations add Initial --project src/ExpenseTracker.Data --startup-project src/ExpenseTracker.Api
Build started...
Build succeeded.
Done. To undo this action, use 'ef migrations remove'
```

```csharp
// src/ExpenseTracker.Data/Migrations/20261222035249_Initial.cs (generated)
using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace ExpenseTracker.Data.Migrations
{
    /// <inheritdoc />
    public partial class Initial : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.CreateTable(
                name: "Categories",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    Name = table.Column<string>(type: "TEXT", maxLength: 50, nullable: false),
                    MonthlyBudget = table.Column<decimal>(type: "TEXT", precision: 10, scale: 2, nullable: true)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Categories", x => x.Id);
                });

            migrationBuilder.CreateTable(
                name: "Expenses",
                columns: table => new
                {
                    Id = table.Column<int>(type: "INTEGER", nullable: false)
                        .Annotation("Sqlite:Autoincrement", true),
                    Date = table.Column<DateOnly>(type: "TEXT", nullable: false),
                    Amount = table.Column<decimal>(type: "TEXT", precision: 10, scale: 2, nullable: false),
                    Description = table.Column<string>(type: "TEXT", maxLength: 200, nullable: false),
                    CategoryId = table.Column<int>(type: "INTEGER", nullable: false),
                    Version = table.Column<int>(type: "INTEGER", nullable: false)
                },
                constraints: table =>
                {
                    table.PrimaryKey("PK_Expenses", x => x.Id);
                    table.ForeignKey(
                        name: "FK_Expenses_Categories_CategoryId",
                        column: x => x.CategoryId,
                        principalTable: "Categories",
                        principalColumn: "Id",
                        onDelete: ReferentialAction.Restrict);
                });

            migrationBuilder.CreateIndex(
                name: "IX_Categories_Name",
                table: "Categories",
                column: "Name",
                unique: true);

            migrationBuilder.CreateIndex(
                name: "IX_Expenses_CategoryId",
                table: "Expenses",
                column: "CategoryId");

            migrationBuilder.CreateIndex(
                name: "IX_Expenses_Date",
                table: "Expenses",
                column: "Date");
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropTable(
                name: "Expenses");

            migrationBuilder.DropTable(
                name: "Categories");
        }
    }
}
```

Read every migration before you apply it: it's code that changes your data, and EF can only guess your intent. `Up` applies the change and `Down` undoes it. The generated files sit in `Migrations/` and are committed with the code; the `.Designer.cs` and `ModelSnapshot` files are EF's own records.

### Changing the model

Most queries ask for one category in one month, so an index on `(CategoryId, Date)` helps. One line in `OnModelCreating`:

```csharp
// excerpt: ExpenseDbContext.OnModelCreating
expense.HasIndex(e => new { e.CategoryId, e.Date });   // "this category, this month"
```

Then a second migration. EF noticed something clever: the new index starts with `CategoryId`, so it can do the foreign key's job too, and the old single-column index is dropped:

```csharp
// src/ExpenseTracker.Data/Migrations/20261222035541_CategoryDateIndex.cs (generated)
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace ExpenseTracker.Data.Migrations
{
    /// <inheritdoc />
    public partial class CategoryDateIndex : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_Expenses_CategoryId",
                table: "Expenses");

            migrationBuilder.CreateIndex(
                name: "IX_Expenses_CategoryId_Date",
                table: "Expenses",
                columns: new[] { "CategoryId", "Date" });
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_Expenses_CategoryId_Date",
                table: "Expenses");

            migrationBuilder.CreateIndex(
                name: "IX_Expenses_CategoryId",
                table: "Expenses",
                column: "CategoryId");
        }
    }
}
```

But the build failed after this migration:

```text
/Users/you/code/ExpenseTracker/src/ExpenseTracker.Data/Migrations/20261222035541_CategoryDateIndex.cs(20,26): error CA1861: Prefer 'static readonly' fields over constant array arguments if the called method is called repeatedly and is not mutating the passed array
```

That's M25's analyzers, judging code that `dotnet ef` wrote. Generated code shouldn't be edited by hand (the next `migrations add` might rewrite it), so instead the `.editorconfig` tells the analyzers it's generated, and they skip it:

```ini
# .editorconfig
root = true

[*.cs]
indent_style = space
indent_size = 4

# Test names read as sentences: Add_refuses_invalid_input. Allow the underscores there only.
[tests/**.cs]
dotnet_diagnostic.CA1707.severity = none

# Migrations are written by `dotnet ef`, not by people: analyzers treat them as generated code and skip them.
[src/ExpenseTracker.Data/Migrations/**.cs]
generated_code = true
```

`migrations list` shows which migrations a database has had, and `migrations script` shows the exact SQL, from one migration to the latest:

```text
$ dotnet ef migrations list --project src/ExpenseTracker.Data --startup-project src/ExpenseTracker.Api
Build started...
Build succeeded.
20261222035249_Initial
20261222035541_CategoryDateIndex (Pending)
```

```text
$ dotnet ef migrations script Initial --project src/ExpenseTracker.Data --startup-project src/ExpenseTracker.Api
Build started...
Build succeeded.
BEGIN TRANSACTION;
DROP INDEX "IX_Expenses_CategoryId";

CREATE INDEX "IX_Expenses_CategoryId_Date" ON "Expenses" ("CategoryId", "Date");

INSERT INTO "__EFMigrationsHistory" ("MigrationId", "ProductVersion")
VALUES ('20261222035541_CategoryDateIndex', '10.0.16');

COMMIT;
```

> [!TIP]
> `migrations script` is how a production database is usually updated: the SQL goes through review and is run by your deployment, not by the app (M30). `dotnet ef migrations remove` undoes the last `add`, as long as it hasn't been applied anywhere yet. Once a migration has run on a shared database, never edit it: add a new one.

## Wiring it up

The Data project registers itself, like Core in M26. When `ExpenseTracker:Storage` is `Sqlite`, it adds the `DbContext` (scoped: one per request) and a scoped `EfExpenseStore`. It's called *before* `AddExpenseTracker`, whose `TryAddSingleton` then leaves the database store in place:

```csharp
// src/ExpenseTracker.Data/DependencyInjection.cs
using ExpenseTracker.Core;
using ExpenseTracker.Core.Storage;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

namespace ExpenseTracker.Data;

public static class DependencyInjection
{
    /// <summary>
    /// When ExpenseTracker:Storage is Sqlite, keeps expenses in the database named by the
    /// "Expenses" connection string. Call it before AddExpenseTracker.
    /// </summary>
    public static IServiceCollection AddExpenseTrackerDatabase(this IServiceCollection services, IConfiguration configuration)
    {
        if (configuration.GetValue<StorageKind>("ExpenseTracker:Storage") != StorageKind.Sqlite) return services;

        string connectionString = configuration.GetConnectionString("Expenses")
            ?? throw new InvalidOperationException("ConnectionStrings:Expenses is missing.");
        bool seed = configuration.GetValue("ExpenseTracker:SeedSampleData", true);

        services.AddDbContext<ExpenseDbContext>(options =>
        {
            options.UseSqlite(connectionString);
            if (seed)
            {
                // Runs after migrations are applied: all the sample rows in one SaveChanges, one transaction.
                options.UseAsyncSeeding((db, _, ct) => SeedAsync((ExpenseDbContext)db, ct));
                options.UseSeeding((db, _) => SeedAsync((ExpenseDbContext)db, default).GetAwaiter().GetResult());
            }
        });
        services.AddScoped<IExpenseStore, EfExpenseStore>();
        return services;
    }

    /// <summary>Brings the database up to the latest migration. Call it once at start-up.</summary>
    public static async Task MigrateExpenseDatabaseAsync(this IServiceProvider services, CancellationToken ct = default)
    {
        await using var scope = services.CreateAsyncScope();
        var db = scope.ServiceProvider.GetService<ExpenseDbContext>();
        if (db is not null) await db.Database.MigrateAsync(ct);
    }

    static async Task SeedAsync(ExpenseDbContext db, CancellationToken ct)
    {
        if (await db.Categories.AnyAsync(ct)) return;
        var (categories, expenses) = SampleData.Build();
        db.Categories.AddRange(categories);
        db.Expenses.AddRange(expenses);
        await db.SaveChangesAsync(ct);
    }
}
```

Two things here keep a promise from M26. **Seeding** now goes through EF's `UseAsyncSeeding`, which runs after the migrations: every sample row added, then *one* `SaveChangesAsync`. And `SaveChangesAsync` always runs in a **transaction**: all sixteen rows are stored, or none are. No more sixteen separate saves.

The hosted seeder from M26 also had to change, because of M26's captive-dependency rule. A hosted service is a singleton, and the store is now scoped, so the seeder creates its own scope:

```csharp
// src/ExpenseTracker.Core/Storage/SampleDataSeeder.cs
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

namespace ExpenseTracker.Core.Storage;

/// <summary>Runs once when the host starts: seeds an empty store if the options say so.</summary>
internal sealed class SampleDataSeeder(IServiceScopeFactory scopes, IOptions<ExpenseTrackerOptions> options) : IHostedService
{
    public async Task StartAsync(CancellationToken cancellationToken)
    {
        if (!options.Value.SeedSampleData) return;

        // A hosted service is a singleton, and a database store is scoped (M28),
        // so the seeder makes its own scope instead of taking the store in its constructor.
        await using AsyncServiceScope scope = scopes.CreateAsyncScope();
        var store = scope.ServiceProvider.GetRequiredService<IExpenseStore>();
        await SampleData.SeedAsync(store, cancellationToken);
    }

    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;
}
```

The API's settings choose SQLite and name the database file. Development logs every SQL command EF sends, which is how this module shows you the SQL:

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "ConnectionStrings": {
    "Expenses": "Data Source=expenses.db"
  },
  "ExpenseTracker": {
    "Storage": "Sqlite",
    "SeedSampleData": true
  }
}
```

```json
{
  "Logging": {
    "LogLevel": {
      "Microsoft.EntityFrameworkCore.Database.Command": "Information"
    }
  },
  "ConnectionStrings": {
    "Expenses": "Data Source=expenses.dev.db"
  }
}
```

`Program.cs` gains two lines: `AddExpenseTrackerDatabase`, and `await app.Services.MigrateExpenseDatabaseAsync()` just before `app.Run()`. The first start creates the database file, applies both migrations and seeds it:

```text
info: Microsoft.EntityFrameworkCore.Migrations[20402]
      Applying migration '20261222035249_Initial'.
info: Microsoft.EntityFrameworkCore.Migrations[20402]
      Applying migration '20261222035541_CategoryDateIndex'.
info: Microsoft.EntityFrameworkCore.Database.Command[20101]
      Executed DbCommand (3ms) [Parameters=[@p0='?' (DbType = Int32), @p1='?' (DbType = Decimal), @p2='?' (Size = 4)], CommandType='Text', CommandTimeout='30']
      INSERT INTO "Categories" ("Id", "MonthlyBudget", "Name")
      VALUES (@p0, @p1, @p2);
```

(and fifteen more `INSERT`s).

## Querying

The new store implements the same `IExpenseStore` as the memory and file stores:

```csharp
// src/ExpenseTracker.Data/EfExpenseStore.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Core.Storage;
using Microsoft.EntityFrameworkCore;

namespace ExpenseTracker.Data;

/// <summary>The store from M25, now backed by a database through EF Core. Scoped, like the DbContext it uses.</summary>
public sealed class EfExpenseStore(ExpenseDbContext db) : IExpenseStore
{
    // Reads use AsNoTracking: the results are only read, so EF needn't watch them for changes.
    public async Task<IReadOnlyList<Category>> GetCategoriesAsync(CancellationToken ct = default) =>
        await db.Categories.AsNoTracking().OrderBy(c => c.Name).ToListAsync(ct);

    public Task<Category?> FindCategoryAsync(int id, CancellationToken ct = default) =>
        db.Categories.AsNoTracking().FirstOrDefaultAsync(c => c.Id == id, ct);

    public async Task<Category> AddCategoryAsync(Category category, CancellationToken ct = default)
    {
        db.Categories.Add(category);
        await db.SaveChangesAsync(ct);   // the database picks the Id, and EF sets it on the object
        return category;
    }

    public async Task<IReadOnlyList<Expense>> ListAsync(ExpenseFilter filter, CancellationToken ct = default)
    {
        IQueryable<Expense> query = db.Expenses.AsNoTracking();
        // Each Where adds to the SQL; nothing runs until ToListAsync.
        if (filter.From is DateOnly from) query = query.Where(e => e.Date >= from);
        if (filter.To is DateOnly to) query = query.Where(e => e.Date <= to);
        if (filter.CategoryId is int categoryId) query = query.Where(e => e.CategoryId == categoryId);
        return await query.OrderBy(e => e.Date).ThenBy(e => e.Id).ToListAsync(ct);
    }

    public Task<Expense?> FindAsync(int id, CancellationToken ct = default) =>
        db.Expenses.AsNoTracking().FirstOrDefaultAsync(e => e.Id == id, ct);

    public async Task<Expense> AddAsync(Expense expense, CancellationToken ct = default)
    {
        db.Expenses.Add(expense);
        await db.SaveChangesAsync(ct);
        return expense;
    }

    public async Task<bool> UpdateAsync(Expense expense, CancellationToken ct = default)
    {
        // Load it tracked, change it, save: EF writes only the columns that changed,
        // and the Version check stops two people silently overwriting each other.
        Expense? stored = await db.Expenses.FindAsync([expense.Id], ct);
        if (stored is null) return false;
        stored.Date = expense.Date;
        stored.Amount = expense.Amount;
        stored.Description = expense.Description;
        stored.CategoryId = expense.CategoryId;
        await db.SaveChangesAsync(ct);
        return true;
    }

    public async Task<bool> DeleteAsync(int id, CancellationToken ct = default) =>
        await db.Expenses.Where(e => e.Id == id).ExecuteDeleteAsync(ct) > 0;   // one DELETE, no loading

    public async Task<IReadOnlyList<CategoryTotal>> TotalsByCategoryAsync(DateOnly first, DateOnly last, CancellationToken ct = default)
    {
        // One query: the database groups, adds up and sorts; only the totals come back.
        return await db.Expenses
            .Where(e => e.Date >= first && e.Date <= last)
            .GroupBy(e => new { e.CategoryId, e.Category!.Name, e.Category.MonthlyBudget })
            .OrderByDescending(g => g.Sum(e => e.Amount)).ThenBy(g => g.Key.Name)
            .Select(g => new CategoryTotal(g.Key.CategoryId, g.Key.Name, g.Sum(e => e.Amount), g.Key.MonthlyBudget))
            .ToListAsync(ct);
    }
}
```

A query on a `DbSet` is an `IQueryable<T>`: each `Where` or `OrderBy` adds to a description of a query, and nothing is sent to the database until something needs the results, here `ToListAsync`. That's why `ListAsync` can add filters one at a time. The API's `GET /api/expenses?from=2026-12-10&categoryId=4` becomes one SQL statement with exactly two conditions:

```text
info: Microsoft.EntityFrameworkCore.Database.Command[20101]
      Executed DbCommand (0ms) [Parameters=[@from='?' (DbType = Date), @categoryId='?' (DbType = Int32)], CommandType='Text', CommandTimeout='30']
      SELECT "e"."Id", "e"."Amount", "e"."CategoryId", "e"."Date", "e"."Description", "e"."Version"
      FROM "Expenses" AS "e"
      WHERE "e"."Date" >= @from AND "e"."CategoryId" = @categoryId
      ORDER BY "e"."Date", "e"."Id"
```

The values travel as **parameters** (`@from`, `@categoryId`), never pasted into the SQL text, so an attacker can't inject SQL through them. EF always does this for you.

The summary is a `GroupBy`, and the database does all the work; four rows come back, not every expense:

```text
info: Microsoft.EntityFrameworkCore.Database.Command[20101]
      Executed DbCommand (8ms) [Parameters=[@first='?' (DbType = Date), @last='?' (DbType = Date)], CommandType='Text', CommandTimeout='30']
      SELECT "e"."CategoryId", "c"."Name", COALESCE(ef_sum("e"."Amount"), '0.0'), "c"."MonthlyBudget"
      FROM "Expenses" AS "e"
      INNER JOIN "Categories" AS "c" ON "e"."CategoryId" = "c"."Id"
      WHERE "e"."Date" >= @first AND "e"."Date" <= @last
      GROUP BY "e"."CategoryId", "c"."Name", "c"."MonthlyBudget"
      ORDER BY COALESCE(ef_sum("e"."Amount"), '0.0') COLLATE EF_DECIMAL DESC, "c"."Name"
```

### Money in SQLite

SQLite has no decimal type. EF stores `decimal` as **text**, which keeps every digit exactly (a `double` would turn 0.1 + 0.2 into 0.30000000000000004), and gives SQLite its own helpers: `ef_sum` adds text decimals exactly, and `COLLATE EF_DECIMAL` sorts them as numbers. Look at what's in the file:

```text
$ sqlite3 src/ExpenseTracker.Api/expenses.dev.db "SELECT Id, Date, Amount, typeof(Amount), Version FROM Expenses WHERE Id IN (5, 11, 13);"
5|2026-12-01|950.0|text|0
11|2026-12-13|49.0|text|0
13|2026-12-20|19.99|text|0
```

Two things to remember. Trailing zeros aren't kept, so the API now answers `"amount": 49.0` where the memory store said `49.00`: the same number, written differently. And a tool that reads the file directly, such as `sqlite3`, sees text: `ORDER BY Amount` there would put `"950.0"` above `"1068.25"`. One of the tests checks that EF's sort gets this right. On PostgreSQL or SQL Server, `decimal` is a real numeric column and none of this applies.

### Tracking

When EF loads an entity normally, it **tracks** it: it keeps a copy of the original values, and `SaveChangesAsync` compares, finds what changed, and writes an `UPDATE` with only those columns. That's what `UpdateAsync` uses. For results you only read, `AsNoTracking()` skips the bookkeeping, which is faster and uses less memory; every read in the store uses it.

Adding is the same idea in reverse: `Add` marks the object as new, `SaveChangesAsync` sends the `INSERT`, and the generated `Id` comes back (`RETURNING "Id"`) and is set on the object:

```text
info: Microsoft.EntityFrameworkCore.Database.Command[20101]
      Executed DbCommand (0ms) [Parameters=[@p0='?' (DbType = Decimal), @p1='?' (DbType = Int32), @p2='?' (DbType = Date), @p3='?' (Size = 15), @p4='?' (DbType = Int32)], CommandType='Text', CommandTimeout='30']
      INSERT INTO "Expenses" ("Amount", "CategoryId", "Date", "Description", "Version")
      VALUES (@p0, @p1, @p2, @p3, @p4)
      RETURNING "Id";
```

`ExecuteDeleteAsync` (and `ExecuteUpdateAsync`) are different: they send one `DELETE` or `UPDATE` straight to the database, without loading or tracking anything. Fast, but they skip `SaveChanges`, so they also skip the version check below.

## Include, projections and N+1

Say you want December's expenses with their category names. The tempting way loads the expenses, then each one's category inside the loop. That sends **one query per row**, plus the first one: the **N+1 problem**. With 8 rows that's 9 queries; with 5,000 rows it's a slow page and a busy database. The tests below count the SQL commands each way sends, with a small **interceptor** that EF calls for every command:

```csharp
// tests/ExpenseTracker.Tests/Data/QueryCountTests.cs
using Microsoft.EntityFrameworkCore;

namespace ExpenseTracker.Tests.Data;

/// <summary>Three ways to list December's expenses with their category names, and how many queries each sends.</summary>
public sealed class QueryCountTests : IDisposable
{
    readonly TestDatabase _database = new();
    readonly CommandCounter _counter = new();
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public void Dispose() => _database.Dispose();

    static readonly DateOnly December = new(2026, 12, 1);

    [Fact]
    public async Task A_query_per_row_is_the_N_plus_1_problem()
    {
        using var db = _database.NewContext(_counter);

        var lines = new List<string>();
        foreach (var e in await db.Expenses.AsNoTracking().Where(e => e.Date >= December).ToListAsync(_ct))
        {
            var category = await db.Categories.AsNoTracking().SingleAsync(c => c.Id == e.CategoryId, _ct);
            lines.Add($"{e.Description} ({category.Name})");
        }

        Assert.Equal(8, lines.Count);
        Assert.Equal(1 + 8, _counter.Commands.Count);   // one for the list, then one per expense
    }

    [Fact]
    public async Task Include_loads_the_categories_in_the_same_query()
    {
        using var db = _database.NewContext(_counter);

        var lines = await db.Expenses.AsNoTracking()
            .Include(e => e.Category)
            .Where(e => e.Date >= December)
            .ToListAsync(_ct);

        Assert.Equal("Rent (Home)", $"{lines[0].Description} ({lines[0].Category!.Name})");
        Assert.Single(_counter.Commands);
        Assert.Contains("INNER JOIN \"Categories\"", _counter.Commands[0], StringComparison.Ordinal);
    }

    [Fact]
    public async Task A_projection_fetches_only_the_columns_it_needs()
    {
        using var db = _database.NewContext(_counter);

        var lines = await db.Expenses
            .Where(e => e.Date >= December)
            .Select(e => e.Description + " (" + e.Category!.Name + ")")
            .ToListAsync(_ct);

        Assert.Equal("Rent (Home)", lines[0]);
        Assert.Single(_counter.Commands);
    }
}
```

- `Include(e => e.Category)` loads the related rows **in the same query**, with a `JOIN`.
- A **projection** (`Select`) is often better still: the query fetches only the columns it uses, and nothing is tracked.

> [!PITFALL]
> N+1 never shows in a test with three rows. It shows in production, with real data. Log the SQL in Development (as this API does) and read it: a page that sends the same query again and again, with different ids, is N+1.

## Concurrency

Two people open the same expense in their browsers. One changes the amount and saves; the other changes the description and saves a minute later, with the *old* amount still in their copy. Without a check, the second save silently undoes the first. That's the **lost update**.

**Optimistic concurrency** catches it. The `Version` column is a **concurrency token**: EF includes its original value in every `UPDATE`'s `WHERE` clause, and the context's `SaveChangesAsync` adds one to it on every update. If someone else saved first, the version no longer matches, no row is updated, and EF throws `DbUpdateConcurrencyException` instead of overwriting:

```csharp
// tests/ExpenseTracker.Tests/Data/ConcurrencyTests.cs
using Microsoft.EntityFrameworkCore;

namespace ExpenseTracker.Tests.Data;

public sealed class ConcurrencyTests : IDisposable
{
    readonly TestDatabase _database = new();
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public void Dispose() => _database.Dispose();

    [Fact]
    public async Task The_second_of_two_overlapping_edits_is_refused()
    {
        // Two people open expense 6 at the same time.
        using var alice = _database.NewContext();
        using var bob = _database.NewContext();
        var hers = await alice.Expenses.SingleAsync(e => e.Id == 6, _ct);
        var his = await bob.Expenses.SingleAsync(e => e.Id == 6, _ct);

        hers.Amount = 90.00m;
        await alice.SaveChangesAsync(_ct);   // Version 0 -> 1

        his.Description = "Groceries and flowers";
        // Bob's UPDATE says "WHERE Id = 6 AND Version = 0", which matches no row now.
        await Assert.ThrowsAsync<DbUpdateConcurrencyException>(() => bob.SaveChangesAsync(_ct));

        using var check = _database.NewContext();
        var stored = await check.Expenses.SingleAsync(e => e.Id == 6, _ct);
        Assert.Equal((90.00m, "Groceries"), (stored.Amount, stored.Description));
    }
}
```

What to do on that exception is a product decision: usually, show the person the current values and let them choose again. SQL Server has a built-in `rowversion` column type that does the counting for you; on SQLite you count yourself, as the context above does.

### Transactions

A **transaction** groups changes so they all happen or none do. `SaveChangesAsync` uses one for everything it saves in a call, which covers most needs. When one piece of work needs several calls, start one yourself:

```csharp
// excerpt: moving every expense from one category to another, then deleting it
await using var transaction = await db.Database.BeginTransactionAsync(ct);
await db.Expenses.Where(e => e.CategoryId == from).ExecuteUpdateAsync(s => s.SetProperty(e => e.CategoryId, to), ct);
await db.Categories.Where(c => c.Id == from).ExecuteDeleteAsync(ct);
await transaction.CommitAsync(ct);   // without this, disposing the transaction rolls everything back
```

## Testing with a real database

EF Core has an "in-memory" provider, but it isn't a relational database: no foreign keys, no SQL, no real transactions, so tests can pass against it and fail on the real thing. Better: **SQLite in memory**, a real database that lives only as long as its connection. Each test gets a fresh one, built by the real migrations:

```csharp
// tests/ExpenseTracker.Tests/Data/TestDatabase.cs
using System.Data.Common;
using ExpenseTracker.Core.Storage;
using ExpenseTracker.Data;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace ExpenseTracker.Tests.Data;

/// <summary>
/// A real SQLite database that lives in memory for one test. The connection stays open,
/// because an in-memory SQLite database disappears when its last connection closes.
/// </summary>
public sealed class TestDatabase : IDisposable
{
    readonly SqliteConnection _connection = new("Data Source=:memory:");

    public TestDatabase(bool seed = true)
    {
        _connection.Open();
        using var db = NewContext();
        db.Database.Migrate();   // the real migrations, so the tests check them too
        if (seed)
        {
            var (categories, expenses) = SampleData.Build();
            db.Categories.AddRange(categories);
            db.Expenses.AddRange(expenses);
            db.SaveChanges();
        }
    }

    /// <summary>A new context on the same database, like a new web request would get.</summary>
    public ExpenseDbContext NewContext(params IInterceptor[] interceptors) =>
        new(new DbContextOptionsBuilder<ExpenseDbContext>()
            .UseSqlite(_connection)
            .AddInterceptors(interceptors)
            .Options);

    public void Dispose() => _connection.Dispose();
}

/// <summary>Counts the SQL commands a context sends, and keeps their text.</summary>
public sealed class CommandCounter : DbCommandInterceptor
{
    public List<string> Commands { get; } = [];

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(
        DbCommand command, CommandEventData eventData, InterceptionResult<DbDataReader> result,
        CancellationToken cancellationToken = default)
    {
        Commands.Add(command.CommandText);
        return base.ReaderExecutingAsync(command, eventData, result, cancellationToken);
    }
}
```

```csharp
// tests/ExpenseTracker.Tests/Data/EfExpenseStoreTests.cs
using ExpenseTracker.Core.Domain;
using ExpenseTracker.Data;

namespace ExpenseTracker.Tests.Data;

public sealed class EfExpenseStoreTests : IDisposable
{
    readonly TestDatabase _database = new();
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public void Dispose() => _database.Dispose();

    [Fact]
    public async Task Filters_are_combined_and_results_come_in_date_order()
    {
        using var db = _database.NewContext();
        var store = new EfExpenseStore(db);

        var fun = await store.ListAsync(new ExpenseFilter(From: new(2026, 12, 1), CategoryId: 4), _ct);

        Assert.Equal(["Board game", "Climbing day pass"], fun.Select(e => e.Description));
    }

    [Fact]
    public async Task Totals_are_exact_and_sorted_by_amount_not_by_text()
    {
        using var db = _database.NewContext();
        var store = new EfExpenseStore(db);
        await store.AddAsync(new Expense { Date = new(2026, 12, 18), Amount = 900m, CategoryId = 1, Description = "New laptop" }, _ct);

        var totals = await store.TotalsByCategoryAsync(new(2026, 12, 1), new(2026, 12, 31), _ct);

        // As text, "950.00" would sort above "1068.25".
        Assert.Equal(["Food", "Home", "Transport", "Fun"], totals.Select(t => t.Category));
        Assert.Equal(1068.25m, totals[0].Total);
    }

    [Fact]
    public async Task Update_and_delete_report_whether_the_expense_existed()
    {
        using var db = _database.NewContext();
        var store = new EfExpenseStore(db);
        var changed = new Expense { Id = 7, Date = new(2026, 12, 4), Amount = 14.20m, CategoryId = 1, Description = "Lunch with Sam and Ali" };

        Assert.True(await store.UpdateAsync(changed, _ct));
        Assert.False(await store.UpdateAsync(new Expense { Id = 99, Description = "x", CategoryId = 1 }, _ct));
        Assert.True(await store.DeleteAsync(7, _ct));
        Assert.False(await store.DeleteAsync(7, _ct));
    }

    [Fact]
    public async Task The_database_refuses_an_expense_in_a_missing_category()
    {
        using var db = _database.NewContext();
        var store = new EfExpenseStore(db);

        // The service checks this first; the foreign key is the last line of defence.
        var ex = await Assert.ThrowsAsync<Microsoft.EntityFrameworkCore.DbUpdateException>(() =>
            store.AddAsync(new Expense { Date = new(2026, 12, 1), Amount = 1m, CategoryId = 99, Description = "x" }, _ct));
        Assert.Contains("FOREIGN KEY constraint failed", ex.InnerException!.Message, StringComparison.Ordinal);
    }
}
```

```text
Running tests from /Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64)
/Users/you/code/ExpenseTracker/tests/ExpenseTracker.Tests/bin/Debug/net10.0/ExpenseTracker.Tests.dll (net10.0|x64) passed (2s 503ms)
Test run summary: Passed!
  total: 31
  failed: 0
  succeeded: 31
  skipped: 0
  duration: 2s 823ms
```

## Practice

**1. The biggest expenses.** Write `BiggestAsync(first, last, n)` as an extension method on `ExpenseDbContext`: the `n` largest expenses between two dates, biggest first. Check with the command counter that the database does the limiting (look for `LIMIT` in the SQL), not your program.

:::solution
```csharp
// src/ExpenseTracker.Data/Practice/Reports.cs
using ExpenseTracker.Core.Domain;
using Microsoft.EntityFrameworkCore;

namespace ExpenseTracker.Data.Practice;

public record MonthTotal(int Month, decimal Total);

public static class Reports
{
    /// <summary>Practice 1: the n biggest expenses between two dates, biggest first.</summary>
    public static async Task<List<Expense>> BiggestAsync(this ExpenseDbContext db, DateOnly first, DateOnly last, int n, CancellationToken ct = default) =>
        await db.Expenses.AsNoTracking()
            .Where(e => e.Date >= first && e.Date <= last)
            .OrderByDescending(e => e.Amount).ThenBy(e => e.Date)
            .Take(n)
            .ToListAsync(ct);

    /// <summary>Practice 2: the total for each month of a year that has any spending.</summary>
    public static async Task<List<MonthTotal>> MonthlyTotalsAsync(this ExpenseDbContext db, int year, CancellationToken ct = default) =>
        await db.Expenses
            .Where(e => e.Date.Year == year)
            .GroupBy(e => e.Date.Month)
            .OrderBy(g => g.Key)
            .Select(g => new MonthTotal(g.Key, g.Sum(e => e.Amount)))
            .ToListAsync(ct);
}
```

```csharp
// tests/ExpenseTracker.Tests/Practice/ReportsTests.cs
using ExpenseTracker.Data.Practice;
using ExpenseTracker.Tests.Data;

namespace ExpenseTracker.Tests.Practice;

public sealed class ReportsTests : IDisposable
{
    readonly TestDatabase _database = new();
    readonly CommandCounter _counter = new();
    readonly CancellationToken _ct = TestContext.Current.CancellationToken;

    public void Dispose() => _database.Dispose();

    [Fact]
    public async Task Biggest_expenses_come_first_and_only_n_of_them()
    {
        using var db = _database.NewContext(_counter);

        var top = await db.BiggestAsync(new(2026, 12, 1), new(2026, 12, 31), 3, _ct);

        Assert.Equal(["Rent", "Bus pass", "Groceries"], top.Select(e => e.Description));
        Assert.Contains("LIMIT @", Assert.Single(_counter.Commands), StringComparison.Ordinal);   // the database does the Take
    }

    [Fact]
    public async Task Monthly_totals_cover_only_months_with_spending()
    {
        using var db = _database.NewContext(_counter);

        var months = await db.MonthlyTotalsAsync(2026, _ct);

        Assert.Equal([new MonthTotal(11, 1095.90m), new MonthTotal(12, 1381.84m)], months);
        Assert.Single(_counter.Commands);
    }
}
```

The same file holds the solution to exercise 2.
:::

**2. A year by month.** Write `MonthlyTotalsAsync(year)`: one total per month that has any spending, in month order, in one query.

:::hint
`DateOnly` has `Year` and `Month` properties, and EF translates both. Group by `e.Date.Month`, then sort and project the groups.
:::

:::solution
`MonthlyTotalsAsync` is in the file above. With the sample data it gives November 2026, $1,095.90, and December 2026, $1,381.84.
:::

**3. Tracking or not?** For each, choose tracked or `AsNoTracking`, and say why: (a) the API's list of December's expenses; (b) loading an expense, changing its amount and saving; (c) a report that adds up a year of expenses.

:::answer
(a) `AsNoTracking`: the results are only turned into JSON, so tracking would be wasted work. (b) Tracked: EF needs the original values to know what changed and to check the version. (c) Neither: a `GroupBy` with `Sum` that returns totals, not entities, so there's nothing to track, and the database does the adding.
:::

## Project: Expense Tracker, step 4

> [!PROJECT]
> Give the Expense Tracker a database:
> 1. Add `ExpenseTracker.Data` with an `ExpenseDbContext` (lengths, money precision, a unique category name, a restricted foreign key, indexes on the date and on category plus date, and a `Version` concurrency token) and an `EfExpenseStore` implementing `IExpenseStore`, with no-tracking reads, tracked updates, and one-query totals sorted in the database.
> 2. Register them from `AddExpenseTrackerDatabase(configuration)` when `ExpenseTracker:Storage` is `Sqlite`, seed the sample data in one `SaveChanges`, and fix the hosted seeder so it works with a scoped store.
> 3. Create the database with migrations, applied at start-up, and add a second migration for the category and date index.
> 4. Test the store, the N+1 difference and concurrency against SQLite in memory, built from the real migrations.

:::hint
Start the API with Development SQL logging on and send every request in the `.http` file from M27. Read each SQL statement: is it one statement, does it fetch only what it needs, does the database do the adding up?
:::

:::hint
If the API says "Cannot consume scoped service 'IExpenseStore' from singleton", that's the seeder from M26: it still takes the store in its constructor.
:::

:::solution Project solution
Every new file is shown above: the Data project's `ExpenseDbContext.cs`, `EfExpenseStore.cs`, `DependencyInjection.cs` and both migrations; the changed `Expense.cs`, `SampleDataSeeder.cs` and `.editorconfig` in Core and the root; the API's project file and settings; and the tests. The rest of the changes:

`ExpenseTrackerOptions.cs` gains `Sqlite` in `StorageKind`, and Core's store factory throws a clear error if `Sqlite` is chosen but `AddExpenseTrackerDatabase` wasn't called. `SampleData` gains a `Build()` method that returns the sample rows with their ids, which both the database seeding and the old one-at-a-time `SeedAsync` use:

```csharp
// src/ExpenseTracker.Core/Storage/SampleData.cs
using System.Globalization;
using ExpenseTracker.Core.Domain;

namespace ExpenseTracker.Core.Storage;

/// <summary>A few categories and a month and a half of expenses, so a new store has something to show.</summary>
public static class SampleData
{
    /// <summary>The rows, with their ids, for a store that can add them all at once (like a database).</summary>
    public static (List<Category> Categories, List<Expense> Expenses) Build()
    {
        List<Category> categories =
        [
            new() { Id = 1, Name = "Food", MonthlyBudget = 400m },
            new() { Id = 2, Name = "Transport", MonthlyBudget = 120m },
            new() { Id = 3, Name = "Home" },
            new() { Id = 4, Name = "Fun", MonthlyBudget = 100m },
        ];
        (string Date, decimal Amount, int CategoryId, string Description)[] rows =
        [
            ("2026-11-03", 62.40m, 1, "Groceries"),
            ("2026-11-05", 45.00m, 2, "Bus pass top-up"),
            ("2026-11-14", 950.00m, 3, "Rent"),
            ("2026-11-20", 38.50m, 4, "Concert ticket"),
            ("2026-12-01", 950.00m, 3, "Rent"),
            ("2026-12-02", 84.15m, 1, "Groceries"),
            ("2026-12-04", 12.80m, 1, "Lunch with Sam"),
            ("2026-12-06", 60.00m, 2, "Train to the coast"),
            ("2026-12-09", 71.30m, 1, "Groceries"),
            ("2026-12-12", 64.99m, 4, "Board game"),
            ("2026-12-13", 49.00m, 4, "Climbing day pass"),
            ("2026-12-15", 89.60m, 2, "Bus pass"),
        ];
        var expenses = rows.Select((r, i) => new Expense
        {
            Id = i + 1,
            Date = DateOnly.Parse(r.Date, CultureInfo.InvariantCulture),
            Amount = r.Amount,
            CategoryId = r.CategoryId,
            Description = r.Description,
        }).ToList();
        return (categories, expenses);
    }

    /// <summary>Adds the sample rows through any store, one at a time. Only seeds an empty store.</summary>
    public static async Task SeedAsync(IExpenseStore store, CancellationToken ct = default)
    {
        if ((await store.GetCategoriesAsync(ct)).Count > 0) return;

        var (categories, expenses) = Build();
        foreach (var category in categories) await store.AddCategoryAsync(category, ct);
        foreach (var expense in expenses) await store.AddAsync(expense, ct);
    }
}
```

The API's `Program.cs`:

```csharp
// src/ExpenseTracker.Api/Program.cs
using ExpenseTracker.Api;
using ExpenseTracker.Core;
using ExpenseTracker.Data;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddExpenseTrackerDatabase(builder.Configuration);   // first, so its store wins
builder.Services.AddExpenseTracker(builder.Configuration);
builder.Services.AddProblemDetails();                                  // errors as RFC 9457 problem details
builder.Services.AddExceptionHandler<ExpenseTrackerExceptionHandler>(); // our exceptions -> 400 / 404
builder.Services.AddOpenApi();                                         // describes the API at /openapi/v1.json

var app = builder.Build();

app.UseRequestLog();         // our own middleware, first, so it sees every request's final status code
app.UseExceptionHandler();   // catches exceptions from everything after it
app.UseStatusCodePages();    // gives bodiless errors (like a 404 for an unknown URL) a problem-details body

if (app.Environment.IsDevelopment())
    app.MapOpenApi();

app.MapExpenseEndpoints();

await app.Services.MigrateExpenseDatabaseAsync();   // create or update the database before any request

app.Run();
```
:::

> [!CHALLENGE]
> Let the command-line app use the database too: reference the Data project, call `AddExpenseTrackerDatabase` and `MigrateExpenseDatabaseAsync`, and give it a connection string whose file is in the user's app-data folder (M26's `DefaultDataFile` shows how to find it). Then the CLI and the API can share one database file.

## Quick reference

| Need | Use |
|---|---|
| Packages | provider `Microsoft.EntityFrameworkCore.Sqlite` (Data); `Microsoft.EntityFrameworkCore.Design` (startup project) |
| The tool | `dotnet new tool-manifest`, `dotnet tool install dotnet-ef --version 10.0.16`; others run `dotnet tool restore` |
| Register | `services.AddDbContext<AppDb>(o => o.UseSqlite(connectionString))` (scoped) |
| Configure | `OnModelCreating`: `HasMaxLength`, `HasPrecision`, `HasIndex(...).IsUnique()`, `HasOne().WithMany().HasForeignKey().OnDelete(...)` |
| New migration | `dotnet ef migrations add Name --project src/App.Data --startup-project src/App.Api` |
| Apply | `await db.Database.MigrateAsync()` at start-up, or `dotnet ef database update`; for production, `dotnet ef migrations script` |
| Undo the last add | `dotnet ef migrations remove` (only if not applied anywhere) |
| Read | `db.Things.AsNoTracking().Where(...).OrderBy(...).ToListAsync(ct)` |
| Related rows | `.Include(e => e.Category)`, or `.Select(...)` only what you need |
| Change | load tracked, set properties, `SaveChangesAsync`; or `ExecuteUpdateAsync` / `ExecuteDeleteAsync` |
| Concurrency | `.IsConcurrencyToken()` (or `[Timestamp]`/`rowversion` on SQL Server); catch `DbUpdateConcurrencyException` |
| Transaction | `await using var tx = await db.Database.BeginTransactionAsync(ct); ... await tx.CommitAsync(ct);` |
| See the SQL | log category `Microsoft.EntityFrameworkCore.Database.Command` at `Information` |
| Test | SQLite `Data Source=:memory:` with an open connection, `Migrate()`, a new context per step |

## Self-check

**Q1.** What does a migration contain, and why should you read it before applying it?

:::answer
C# code (`Up` and `Down`) that changes the database's shape, generated from the difference between your model and the last snapshot. EF can only guess your intent: a renamed property can come out as "drop column, add column", which loses the data in it. Reading it, and the SQL from `migrations script`, catches that before it runs on real data.
:::

**Q2.** Listing 100 expenses with their category names sends 101 queries. What's the problem called, and give two fixes.

:::answer
The N+1 problem: one query for the list, then one per row for its category. Fix it with `Include(e => e.Category)`, which loads both with a join in one query, or with a projection (`Select`) that reads the name in the same query and fetches only the columns needed.
:::

**Q3.** Why does the store use `AsNoTracking()` for reads, but not in `UpdateAsync`?

:::answer
Tracking keeps the original values so `SaveChanges` can work out what changed; for data that's only read and sent as JSON, that's wasted time and memory. `UpdateAsync` needs it: EF compares the tracked values to write only the changed columns, and uses the tracked `Version` in the `WHERE` clause for the concurrency check.
:::

**Q4.** What does the `Version` concurrency token prevent, and what happens when it catches something?

:::answer
Lost updates: one person's save silently overwriting another's newer change. Each `UPDATE` includes `WHERE Version = <the version I loaded>`; if someone saved first, no row matches, nothing is written, and EF throws `DbUpdateConcurrencyException` so the app can show the current values instead.
:::

**Q5.** Why test against SQLite in memory rather than EF's in-memory provider?

:::answer
SQLite in memory is a real relational database: SQL, foreign keys, constraints and transactions all behave as they will in production, and the tests run the real migrations. The in-memory provider isn't relational at all, so a query or a constraint can pass there and fail against the real database.
:::
