---
title: EF Core
group: .NET platform
summary: Entity Framework Core from zero: a DbContext, entities and relationships, migrations, querying with LINQ, adding, updating and deleting, tracking, and the classic performance traps.
---
## Setup

```bash
dotnet add package Microsoft.EntityFrameworkCore.Sqlite
dotnet add package Microsoft.EntityFrameworkCore.Design
dotnet tool install --global dotnet-ef
```

Swap `Sqlite` for `SqlServer`, `Npgsql.EntityFrameworkCore.PostgreSQL` or `InMemory` (tests only) as needed.

## Entities and a DbContext

```csharp
public class Player
{
    public int Id { get; set; }                         // "Id" or "PlayerId" = primary key by convention
    public required string Name { get; set; }
    public int Level { get; set; } = 1;
    public List<Item> Items { get; set; } = [];         // one player, many items
}

public class Item
{
    public int Id { get; set; }
    public required string Name { get; set; }
    public int Value { get; set; }
    public int PlayerId { get; set; }                   // foreign key
    public Player Player { get; set; } = null!;
}

public class GameDb(DbContextOptions<GameDb> options) : DbContext(options)
{
    public DbSet<Player> Players => Set<Player>();
    public DbSet<Item> Items => Set<Item>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Player>().HasIndex(p => p.Name).IsUnique();
        b.Entity<Player>().Property(p => p.Name).HasMaxLength(40);
    }
}
```

```csharp
builder.Services.AddDbContext<GameDb>(o => o.UseSqlite(builder.Configuration.GetConnectionString("Main")));
```

## Migrations

```bash
dotnet ef migrations add Initial        # writes C# describing the schema change
dotnet ef database update               # applies it
dotnet ef migrations add AddItemValue   # after changing your classes
dotnet ef migrations script             # SQL to review or hand to a DBA
```

Commit the `Migrations/` folder. Never edit a migration that has already run somewhere else; add a new one.

## Querying

```csharp
var top = await db.Players
    .Where(p => p.Level >= 10)
    .OrderByDescending(p => p.Level)
    .Select(p => new { p.Name, p.Level, ItemCount = p.Items.Count })   // only these columns
    .Take(10)
    .ToListAsync(ct);

Player? ash = await db.Players.Include(p => p.Items).FirstOrDefaultAsync(p => p.Name == "Ash", ct);
Player? byKey = await db.Players.FindAsync([42], ct);
```

LINQ on a `DbSet` is translated to SQL. If EF can't translate something (a call to your own C# method), it throws at run time rather than silently loading everything.

## Add, update, delete

```csharp
db.Players.Add(new Player { Name = "Bo" });
await db.SaveChangesAsync(ct);                        // one transaction

var p = await db.Players.FirstAsync(x => x.Name == "Bo", ct);
p.Level++;                                            // tracked: EF notices the change
await db.SaveChangesAsync(ct);

db.Players.Remove(p);
await db.SaveChangesAsync(ct);

// bulk, without loading rows (EF Core 7+)
await db.Items.Where(i => i.Value == 0).ExecuteDeleteAsync(ct);
await db.Players.Where(x => x.Level < 1).ExecuteUpdateAsync(s => s.SetProperty(x => x.Level, 1), ct);
```

## Tracking

Queries **track** entities by default so `SaveChanges` can detect edits. For read-only screens and APIs, turn it off:

```csharp
var list = await db.Players.AsNoTracking().ToListAsync(ct);
```

## Classic traps

| Trap | Fix |
|---|---|
| N+1 queries: looping and touching `p.Items` per player | `Include(p => p.Items)` or project with `Select` |
| `ToList()` too early, then filtering in memory | keep `Where`/`Select` before `ToListAsync` |
| One `DbContext` shared across threads or requests | register it scoped (the default) and never make it a singleton |
| Returning entities straight from an API | project to a DTO record: no cycles, no over-posting |
| Forgetting `await` on `SaveChangesAsync` | the change may never save; turn on warnings as errors |

> [!NOTE]
> EF Core is an ORM (object-relational mapper): it turns your classes into tables and your LINQ into SQL. A `DbContext` tracks the objects you load and saves their changes; migrations keep the database schema in step with your classes.
