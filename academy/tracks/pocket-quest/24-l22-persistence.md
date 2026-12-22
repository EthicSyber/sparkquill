---
title: "L22: Persistence"
group: "Arc 5: Real .NET"
summary: EF Core + SQLite and migrations.
---
## Why

Stop the server, and the heroes are gone. A file per hero, as in L16, would keep them. But then try *the ten richest heroes*: open every file, read it all, sort. And if two requests save at the same time, one overwrites the other.

A **database** is made for this. It finds things without reading everything, keeps several changes together, and refuses two heroes with the same name, whatever your code does.

**SQLite** is a complete database in one file, with no server to install. **EF Core** (Entity Framework Core) turns your C# classes into its tables, and your LINQ into its language, SQL.

## Pseudocode

- `HeroRow` and `BattleRow` are what the tables hold.
- `QuestDb` is the way in.
- A *migration* builds the tables, and later changes them without losing anything.
- The endpoints use `QuestDb` instead of `HeroStore`, which goes.
- A version number stops two fights from overwriting each other.

## Walkthrough

This lesson starts from the end of L21.

### Step 1: Packages, and a tool

```bash
dotnet add src/PocketQuest.Server package Microsoft.EntityFrameworkCore.Sqlite
dotnet add src/PocketQuest.Server package Microsoft.EntityFrameworkCore.Design
dotnet new tool-manifest
dotnet tool install dotnet-ef
```

The last two write `dotnet-tools.json`. It says which tools this repository uses, so a colleague gets the same ones with `dotnet tool restore`.

### Step 2: Core opens a door

In L19 you made `Hero.Save` and `Hero.Restore` internal, because only `Adventure` used them. Now the server needs to keep a hero without a dungeon. Make them `public` again. That isn't a failure: you open a door when someone needs it. While you're there, give `Restore` some dice:

```csharp
public static Hero Restore(HeroState state, Random? dice = null)
{
    ArgumentNullException.ThrowIfNull(state);
    var hero = new Hero(state.Name, state.MaxHp, dice)
    {
        Hp = Math.Clamp(state.Hp, 0, state.MaxHp),
```

`Adventure.Continue` can pass its own dice on now: `Hero.Restore(game.Hero, dice)`.

There's also a bug in it. It used to say `Math.Clamp(state.Hp, 1, ...)`, so a dead hero came back with 1 HP. In the console game nobody noticed, since a dead hero's save is deleted. On the server, death would last until the next request. Write the test first, with `[Fact]` above it:

```csharp
public void A_dead_hero_stays_dead()
{
    var hero = new Hero("Ari", maxHp: 40);
    hero.TakeDamage(40);

    Assert.False(Hero.Restore(hero.Save()).IsAlive);
}
```

In `SaveFile.cs`, make the JSON options public, so the server can use the same ones: `public static JsonSerializerOptions Options { get; } = new()`.

### Step 3: `HeroRow.cs` and `BattleRow.cs`

```csharp
namespace PocketQuest.Server;

// A hero as the database keeps them. What we search and sort by has its own column. The rest is JSON.
public sealed class HeroRow
{
    public int Id { get; private set; }
    public string Name { get; private set; } = "";
    public int Hp { get; private set; }
    public int Gold { get; private set; }
    public HeroState State { get; private set; } = null!;    // EF fills it in

    // Goes up with every change, so two requests can't both build on the same old hero.
    public int Version { get; private set; }

    public List<BattleRow> Battles { get; } = [];

    private HeroRow() { }    // for EF

    public HeroRow(Hero hero)
    {
        Name = hero.Name;
        Update(hero);
    }

    public Hero ToHero(Random? dice = null) => Hero.Restore(State, dice);

    public void Update(Hero hero)
    {
        State = hero.Save();
        Hp = hero.Hp;
        Gold = hero.Gold;
        Version++;
    }
}
```

```csharp
namespace PocketQuest.Server;

public sealed class BattleRow
{
    public int Id { get; private set; }
    public int HeroRowId { get; private set; }    // which hero. EF knows from the name.
    public EnemyKind Enemy { get; private set; }
    public bool Won { get; private set; }
    public int GoldWon { get; private set; }
    public DateTime FoughtAt { get; private set; }    // UTC

    private BattleRow() { }    // for EF

    public BattleRow(EnemyKind enemy, BattleReport report, DateTime foughtAt)
    {
        Enemy = enemy;
        Won = report.Won;
        GoldWon = report.GoldWon;
        FoughtAt = foughtAt;
    }
}
```

### Step 4: `QuestDb.cs`

```csharp
using System.Text.Json;
using Microsoft.EntityFrameworkCore;

namespace PocketQuest.Server;

// meaning: DbContext = one conversation with the database. Each request gets its own.
public sealed class QuestDb(DbContextOptions<QuestDb> options) : DbContext(options)
{
    public DbSet<HeroRow> Heroes => Set<HeroRow>();
    public DbSet<BattleRow> Battles => Set<BattleRow>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<HeroRow>(hero =>
        {
            hero.Property(h => h.Name).HasMaxLength(20).UseCollation("NOCASE");    // "ari" and "Ari" are the same name
            hero.HasIndex(h => h.Name).IsUnique();
            hero.Property(h => h.Version).IsConcurrencyToken();
            hero.Property(h => h.State).HasConversion(
                state => JsonSerializer.Serialize(state, SaveFile.Options),
                json => JsonSerializer.Deserialize<HeroState>(json, SaveFile.Options)!);
        });
        model.Entity<BattleRow>(battle =>
        {
            battle.Property(b => b.Enemy).HasConversion<string>().HasMaxLength(20);
            // SQLite doesn't remember that a time is UTC, so say it again when it comes back.
            battle.Property(b => b.FoughtAt).HasConversion(time => time, time => DateTime.SpecifyKind(time, DateTimeKind.Utc));
        });
    }
}
```

### Step 5: `Contracts.cs`

A list doesn't need everything. Two new records, and `From` reads a row:

```csharp
// One line in a list.
public sealed record HeroSummary(int Id, string Name, int Gold, bool IsAlive, int Victories);
```

```csharp
public sealed record HeroResponse(int Id, string Name, int Hp, int MaxHp, int Gold, string? Weapon, bool IsAlive)
{
    public static HeroResponse From(HeroRow row) =>
        new(row.Id, row.Name, row.Hp, row.State.MaxHp, row.Gold, row.State.EquippedWeapon?.Name, row.Hp > 0);
}
```

```csharp
public sealed record BattleSummary(EnemyKind Enemy, bool Won, int GoldWon, DateTime FoughtAt);
```

### Step 6: The endpoints

Delete `HeroStore.cs`.

```csharp
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;

namespace PocketQuest.Server;

public static class HeroEndpoints
{
    public static void MapHeroes(this WebApplication app)
    {
        RouteGroupBuilder heroes = app.MapGroup("/heroes");
        heroes.MapGet("/", ListAsync);
        heroes.MapGet("/{id:int}", FindAsync);
        heroes.MapGet("/{id:int}/battles", ListBattlesAsync);
        heroes.MapPost("/", CreateAsync);
    }

    // GET /heroes?minGold=100
    private static async Task<Ok<List<HeroSummary>>> ListAsync(QuestDb db, CancellationToken stop, int minGold = 0) =>
        TypedResults.Ok(await db.Heroes
            .Where(hero => hero.Gold >= minGold)
            .OrderByDescending(hero => hero.Gold)
            .Select(hero => new HeroSummary(hero.Id, hero.Name, hero.Gold, hero.Hp > 0, hero.Battles.Count(battle => battle.Won)))
            .Take(100)
            .ToListAsync(stop));

    // GET /heroes/3
    private static async Task<Results<Ok<HeroResponse>, NotFound>> FindAsync(int id, QuestDb db, CancellationToken stop) =>
        await db.Heroes.AsNoTracking().FirstOrDefaultAsync(hero => hero.Id == id, stop) is HeroRow row
            ? TypedResults.Ok(HeroResponse.From(row))
            : TypedResults.NotFound();

    // GET /heroes/3/battles: the last twenty, newest first
    private static async Task<Ok<List<BattleSummary>>> ListBattlesAsync(int id, QuestDb db, CancellationToken stop) =>
        TypedResults.Ok(await db.Battles
            .Where(battle => battle.HeroRowId == id)
            .OrderByDescending(battle => battle.Id)
            .Select(battle => new BattleSummary(battle.Enemy, battle.Won, battle.GoldWon, battle.FoughtAt))
            .Take(20)
            .ToListAsync(stop));

    // POST /heroes with { "name": "Ari" }
    private static async Task<Results<Created<HeroResponse>, BadRequest<string>, Conflict<string>>> CreateAsync(
        NewHero request, QuestDb db, CancellationToken stop)
    {
        string name = request.Name.Trim();
        if (name.Length is 0 or > 20) return TypedResults.BadRequest("A name has 1 to 20 characters.");

        var hero = new Hero(name, maxHp: 40);
        hero.TryCarry(new Potion(10));
        hero.TryCarry(new Potion(10));
        var row = new HeroRow(hero);
        db.Heroes.Add(row);
        try
        {
            await db.SaveChangesAsync(stop);
        }
        catch (DbUpdateException ex) when (ex.InnerException is SqliteException { SqliteExtendedErrorCode: 2067 })    // not unique
        {
            return TypedResults.Conflict($"There's already a hero called {name}.");
        }
        return TypedResults.Created($"/heroes/{row.Id}", HeroResponse.From(row));
    }
}
```

```csharp
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.EntityFrameworkCore;

namespace PocketQuest.Server;

public static class BattleEndpoints
{
    public static void MapBattle(this WebApplication app) => app.MapPost("/battle", FightAsync);

    // POST /battle with { "heroId": 1, "enemy": "Goblin" }
    private static async Task<Results<Ok<BattleReport>, NotFound, Conflict<string>>> FightAsync(
        BattleRequest request, QuestDb db, Random dice, TimeProvider time, CancellationToken stop)
    {
        if (await db.Heroes.FirstOrDefaultAsync(hero => hero.Id == request.HeroId, stop) is not HeroRow row)
            return TypedResults.NotFound();
        if (row.Hp == 0) return TypedResults.Conflict($"{row.Name} is dead.");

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
            return TypedResults.Conflict($"{row.Name} is in another fight right now. Try again.");
        }
        return TypedResults.Ok(report);
    }
}
```

`CancellationToken stop` is filled in by ASP.NET Core. It's cancelled when the caller hangs up, so the database can stop looking.

### Step 7: `Program.cs` and `appsettings.json`

Add `using Microsoft.EntityFrameworkCore;`. In place of the `HeroStore` line:

```csharp
builder.Services.AddDbContext<QuestDb>(options =>
    options.UseSqlite(builder.Configuration.GetConnectionString("Quest")));
builder.Services.AddSingleton(TimeProvider.System);
```

and right after `builder.Build()`:

```csharp
using (IServiceScope scope = app.Services.CreateScope())
{
    // Brings the database up to date, and makes it if it isn't there.
    await scope.ServiceProvider.GetRequiredService<QuestDb>().Database.MigrateAsync();
}
```

```json
{
  "ConnectionStrings": {
    "Quest": "Data Source=quest.db"
  },
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*"
}
```

### Step 8: The first migration

```bash
dotnet ef migrations add Initial --project src/PocketQuest.Server
```

It writes a C# file in `Migrations` that makes the tables. Read it. Here's the middle:

```csharp
name: "Heroes",
columns: table => new
{
    Id = table.Column<int>(type: "INTEGER", nullable: false)
        .Annotation("Sqlite:Autoincrement", true),
    Name = table.Column<string>(type: "TEXT", maxLength: 20, nullable: false, collation: "NOCASE"),
    Hp = table.Column<int>(type: "INTEGER", nullable: false),
    Gold = table.Column<int>(type: "INTEGER", nullable: false),
    State = table.Column<string>(type: "TEXT", nullable: false),
    Version = table.Column<int>(type: "INTEGER", nullable: false)
},
constraints: table =>
{
    table.PrimaryKey("PK_Heroes", x => x.Id);
});
```

Add `*.db*` to your `.gitignore`: the migrations belong in Git, the data doesn't. Then run the server, make a hero, fight, stop it, start it again, and ask for `/heroes`:

```text
[{"id":1,"name":"Ari","gold":71,"isAlive":true,"victories":1}]
```

### Step 9: The tests get a file each

In `ServerTests`, each test needs its own database. The top of the class becomes:

```csharp
private readonly string _folder = Directory.CreateTempSubdirectory("pocketquest-").FullName;
```

```csharp
// The real server, in memory: no port, no network. Only the dice and the database file are different.
public ServerTests()
{
    _server = new WebApplicationFactory<Program>().WithWebHostBuilder(host =>
    {
        host.UseSetting("ConnectionStrings:Quest", $"Data Source={Path.Combine(_folder, "test.db")};Pooling=False");
        host.ConfigureTestServices(services => services.AddSingleton<Random>(new LoadedDice(0.999)));
    });
    _client = _server.CreateClient();
}
```

```csharp
public void Dispose()
{
    _server.Dispose();
    Directory.Delete(_folder, recursive: true);
}
```

`_server` is now set in the constructor, so its field is just `private readonly WebApplicationFactory<Program> _server;`. And one new `[Fact]`, for two fights at once:

```csharp
public async Task Two_fights_at_once_dont_overwrite_each_other()
{
    await _client.PostAsJsonAsync("/heroes", new { name = "Ari" });

    HttpResponseMessage[] fights = await Task.WhenAll(Enumerable.Range(0, 10)
        .Select(_ => _client.PostAsJsonAsync("/battle", new { heroId = 1, enemy = "Slime" })));

    int won = fights.Count(fight => fight.IsSuccessStatusCode);
    JsonElement hero = await _client.GetFromJsonAsync<JsonElement>("/heroes/1");
    Assert.Equal(won * 10, hero.GetProperty("gold").GetInt32());
}
```

### Step 10: The lab (a scratch project that refers to `PocketQuest.Server`)

```csharp
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Diagnostics;

// A database in memory, which lasts as long as this connection is open.
using var connection = new SqliteConnection("Data Source=:memory:");
connection.Open();
int queries = 0;
DbContextOptions<QuestDb> options = new DbContextOptionsBuilder<QuestDb>()
    .UseSqlite(connection)
    .LogTo(_ => queries++, [RelationalEventId.CommandExecuted])    // counts every query
    .Options;

using (var db = new QuestDb(options))
{
    db.Database.Migrate();
    for (int i = 1; i <= 50; i++)
    {
        var hero = new Hero($"Hero {i}", maxHp: 5_000);
        var row = new HeroRow(hero);
        for (int fight = 0; fight < 4; fight++)
            row.Battles.Add(new BattleRow(EnemyKind.Slime, AutoBattle.Fight(hero, Enemy.Spawn(EnemyKind.Slime)), DateTime.UtcNow));
        row.Update(hero);
        db.Heroes.Add(row);
    }
    db.SaveChanges();
}

Measure("a query for each hero", db =>
{
    int victories = 0;
    foreach (HeroRow hero in db.Heroes.ToList())
        victories += db.Battles.Count(battle => battle.HeroRowId == hero.Id && battle.Won);
    return victories;
});

Measure("Include", db =>
    db.Heroes.Include(hero => hero.Battles).ToList().Sum(hero => hero.Battles.Count(battle => battle.Won)));

Measure("Include, no tracking", db =>
    db.Heroes.AsNoTracking().Include(hero => hero.Battles).ToList().Sum(hero => hero.Battles.Count(battle => battle.Won)));

Measure("Select what you need", db =>
    db.Heroes.Select(hero => hero.Battles.Count(battle => battle.Won)).ToList().Sum());

using (var db = new QuestDb(options))
    Console.WriteLine("\n" + db.Heroes.Where(hero => hero.Gold > 20).OrderBy(hero => hero.Name).Select(hero => hero.Name).ToQueryString());

void Measure(string name, Func<QuestDb, int> work)
{
    using var db = new QuestDb(options);
    queries = 0;
    int victories = work(db);
    Console.WriteLine($"{name,-22} {victories} victories, {queries,2} queries, {db.ChangeTracker.Entries().Count(),3} objects tracked");
}
```

```text
a query for each hero  200 victories, 51 queries,  50 objects tracked
Include                200 victories,  1 queries, 250 objects tracked
Include, no tracking   200 victories,  1 queries,   0 objects tracked
Select what you need   200 victories,  1 queries,   0 objects tracked

SELECT "h"."Name"
FROM "Heroes" AS "h"
WHERE "h"."Gold" > 20
ORDER BY "h"."Name"
```

## How it works

### LINQ becomes SQL

`db.Heroes.Where(hero => hero.Gold > 20)` looks like L12. But the lambda never runs. EF Core *reads* it, writes the SQL you see above, and the database does the work. Like every query, it waits until you ask for results. Here that's `ToListAsync`.

So where you put `ToListAsync` matters. Before `Where`, it would load every hero into memory, and then throw most of them away.

### Tracking

When you load a `HeroRow`, the context keeps a copy of how it was. `SaveChangesAsync` compares, and writes what's different. You never write `UPDATE`.

If you only want to show something, that copy is wasted. `AsNoTracking()` leaves it out, and a `Select` into another type never needs it.

`SaveChangesAsync` is also a **transaction**: the hero and the battle are both saved, or neither. There's never a victory in the list without the gold.

### N+1

The first version in the lab asks for all heroes, then asks once more for each of them. 50 heroes, 51 queries. With 5,000 heroes it's 5,001, and the page takes seconds. It's the most common reason that a program with a database is slow, and it's easy to miss, because the code looks innocent.

`Include` loads the battles in the same query. `Select` is better still when you only want a number or a few columns: the database counts, and sends you 50 numbers rather than 200 battles.

### Columns or JSON?

`Gold` and `Hp` have their own columns, because you search and sort by them. The bag, the weapons and the effects are JSON in one column, `State`. No query asks for them, so tables of their own would only be work.

The price is that `Gold` is stored twice. That's why the setters are private, and `Update` is the only way to change a row. One method keeps both in step.

### Two fights at once

There's no `lock` any more, and in a real system there might be several servers, so a lock in one of them wouldn't help. Two requests load Ari with 0 gold. Both win 10. Both write 10. One victory is lost.

`Version` prevents it. Because it's a **concurrency token**, EF Core adds it to the update:

```sql
UPDATE "Heroes" SET "Gold" = @p0, "Hp" = @p1, "State" = @p2, "Version" = @p3
WHERE "Id" = @p4 AND "Version" = @p5
```

*Change this hero, if it's still the version I read.* If someone was faster, no row matches, and you get a `DbUpdateConcurrencyException`. This is called **optimistic concurrency**: assume that it goes well, and notice when it doesn't.

Take the `IsConcurrencyToken` line out, and the new test fails. In one run, ten fights should have paid 100 gold, and Ari had 70:

```text
Expected: 100
Actual:   70
```

> [!PITFALL]
> **Don't check first and insert second.** "Is there an Ari? No? Then add one" has a gap between the question and the answer, and two requests can both slip through it. Let the database decide. The unique index refuses the second one, and you catch that. A hundred requests for the same name gave one `201` and ninety-nine `409`.

### Migrations

Each change to your classes gets a migration, and the database remembers which ones it has had. `Migrate` runs the missing ones, in order, and your data stays.

Read each one before you use it. EF Core can't tell a renamed property from one that was deleted while another was added, and *deleted* means the data goes too.

Running `Migrate` when the server starts is fine for one server and a small database. With several, they'd all try at once. There you'd run it as a separate step, before the new version goes live.

> [!INTERVIEW]
> "What's the N+1 problem, and how do you fix it?" One query for a list, then one more for each item in it. Load the related data with `Include`, or select just what you need, so that it's one query. "How do you stop two users from overwriting each other?" With a version column as a concurrency token. The update only works if the version is still the same.

> [!CHALLENGE]
> 1. "Try again" is something a program can do by itself. Let `FightAsync` try up to five times before it gives up.
> 2. Add `LastFoughtAt` to heroes, with a second migration. What does it say for heroes who are already there?

> [!CHECK]
> - When is the SQL sent to the database?
> - What does `AsNoTracking` save you?
> - Two properties hold Ari's gold. What keeps them the same?
> - What's in the migration's history table, and why?

## Solution: trying again, and a new column

Try the challenge before reading this.

**1.** The body of `FightAsync` becomes a loop:

```csharp
for (int attempt = 1; ; attempt++)
{
    if (await db.Heroes.FirstOrDefaultAsync(hero => hero.Id == request.HeroId, stop) is not HeroRow row)
        return TypedResults.NotFound();
    if (row.Hp == 0) return TypedResults.Conflict($"{row.Name} is dead.");

    Hero hero = row.ToHero(dice);
    BattleReport report = AutoBattle.Fight(hero, Enemy.Spawn(request.Enemy, request.Elite, dice));
    row.Update(hero);
    row.AddBattle(new BattleRow(request.Enemy, report, time.GetUtcNow().UtcDateTime));
    try
    {
        await db.SaveChangesAsync(stop);
        return TypedResults.Ok(report);
    }
    catch (DbUpdateConcurrencyException) when (attempt < 5)
    {
        db.ChangeTracker.Clear();    // forget the old hero and this fight, then start over
    }
    catch (DbUpdateConcurrencyException)
    {
        return TypedResults.Conflict($"{row.Name} is very busy. Try again later.");
    }
}
```

`ChangeTracker.Clear()` is the important line. Without it, EF Core would still hold the old hero, and give you that same one again. Notice that the fight is fought anew: the first one never happened.

**2.** In `HeroRow`, and call `AddBattle` from the endpoint:

```csharp
public DateTime? LastFoughtAt { get; private set; }    // null: never
```

```csharp
public void AddBattle(BattleRow battle)
{
    Battles.Add(battle);
    LastFoughtAt = battle.FoughtAt;
}
```

```bash
dotnet ef migrations add LastFoughtAt --project src/PocketQuest.Server
```

```csharp
migrationBuilder.AddColumn<DateTime>(
    name: "LastFoughtAt",
    table: "Heroes",
    type: "TEXT",
    nullable: true);
```

Heroes who were already there get `null`: we don't know. That's the honest answer, and the reason for the `?`. With a plain `DateTime`, EF Core would have needed a value for them, and picked the year 1.

## Checkpoint

L22 done: heroes and battles in a database, one query where a careless program sends fifty-one, and no lost gold. Next: **L23, Middleware & logging**, so you can see what your server is doing when you're not looking.
