---
title: "L21: Quest Server"
group: "Arc 5: Real .NET"
summary: "ASP.NET Core minimal API: GET /heroes, POST /battle."
---
## Why

The game lives in one terminal on one computer. Put its rules behind a web address, and anything can play: a web page, a phone app, a friend's script. They send a request, and the server answers with JSON.

You won't rewrite a single rule. The server is another project that uses `PocketQuest.Core`, next to the console app. This is what the split in L19 was for.

## Pseudocode

- Core gets `AutoBattle`: a whole fight without anyone at the keyboard.
- `GET /heroes` lists the heroes, and `GET /heroes/3` shows one.
- `POST /heroes` makes one.
- `POST /battle` sends a hero into a fight, and reports what happened.
- For now, the heroes live in memory. The next lesson gives them a database.

## Walkthrough

This lesson starts from the end of L20.

### Step 1: `AutoBattle.cs`, in Core

```csharp
namespace PocketQuest.Core;

public sealed record BattleReport(bool Won, int Rounds, int HpLeft, int GoldWon, string? Loot);

// A whole fight without a keyboard. The hero drinks when things look bad, and never runs.
public static class AutoBattle
{
    public static BattleReport Fight(Hero hero, Enemy enemy)
    {
        ArgumentNullException.ThrowIfNull(hero);
        ArgumentNullException.ThrowIfNull(enemy);
        if (!hero.IsAlive) throw new InvalidOperationException($"{hero.Name} is dead and can't fight.");

        int rounds = 0;
        while (hero.IsAlive && enemy.IsAlive)
        {
            rounds++;
            hero.Effects.Tick(hero);
            if (!hero.IsAlive) break;

            int potion = hero.Bag.ToList().FindIndex(item => item is Potion);
            if (hero.Hp <= hero.MaxHp / 3 && potion >= 0)
                hero.Bag.TakeAt(potion).Use(hero);
            else
                hero.Strike(enemy);
            if (!enemy.IsAlive) break;

            hero.TakeDamage(enemy.RollAttack());
            if (hero.IsAlive && enemy.RollEffect() is StatusEffect effect) hero.Effects.Add(effect);
        }

        if (!hero.IsAlive) return new BattleReport(false, rounds, 0, 0, null);
        hero.AddGold(enemy.GoldReward);
        bool carried = enemy.Loot is Weapon loot && hero.TryCarry(loot);
        return new BattleReport(true, rounds, hero.Hp, enemy.GoldReward, carried ? enemy.Loot!.Name : null);
    }
}
```

It returns a report rather than printing one, so whoever calls it can decide how to show it.

### Step 2: The project

```bash
dotnet new web -o src/PocketQuest.Server
dotnet sln add --include-references false src/PocketQuest.Server
```

`web` is the smallest template for a web app. Its project file becomes:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <ItemGroup>
    <ProjectReference Include="../PocketQuest.Core/PocketQuest.Core.csproj" />
    <Using Include="PocketQuest.Core" />
  </ItemGroup>

</Project>
```

The first line says `Sdk.Web`. That's what brings ASP.NET Core in. The rest comes from your `Directory.Build.props`.

### Step 3: `Contracts.cs`

```csharp
namespace PocketQuest.Server;

// What goes over the wire. The game's own classes can change without breaking anyone who calls us.
public sealed record NewHero(string Name);

public sealed record HeroResponse(int Id, string Name, int Hp, int MaxHp, int Gold, string? Weapon, bool IsAlive)
{
    public static HeroResponse From(int id, Hero hero) =>
        new(id, hero.Name, hero.Hp, hero.MaxHp, hero.Gold, hero.EquippedWeapon?.Name, hero.IsAlive);
}

public sealed record BattleRequest(int HeroId, EnemyKind Enemy, bool Elite = false);
```

### Step 4: `HeroStore.cs`

```csharp
namespace PocketQuest.Server;

// Every hero on the server, in memory. Many requests can come in at once, so only one at a time gets to touch them.
public sealed class HeroStore
{
    private readonly Lock _gate = new();
    private readonly Dictionary<int, Hero> _heroes = [];
    private int _lastId;

    public List<HeroResponse> List(int minGold)
    {
        lock (_gate)
        {
            return _heroes
                .Where(pair => pair.Value.Gold >= minGold)
                .Select(pair => HeroResponse.From(pair.Key, pair.Value))
                .OrderByDescending(hero => hero.Gold)
                .ToList();
        }
    }

    // Returns null if the name is taken.
    public HeroResponse? Add(string name)
    {
        lock (_gate)
        {
            if (_heroes.Values.Any(hero => hero.Name.Equals(name, StringComparison.OrdinalIgnoreCase))) return null;
            var hero = new Hero(name, maxHp: 40);
            hero.TryCarry(new Potion(10));
            hero.TryCarry(new Potion(10));
            _heroes[++_lastId] = hero;
            return HeroResponse.From(_lastId, hero);
        }
    }

    // Does something with one hero, while nobody else can. Returns default if there's no such hero.
    public T? Use<T>(int id, Func<Hero, T> work)
    {
        lock (_gate)
        {
            return _heroes.TryGetValue(id, out Hero? hero) ? work(hero) : default;
        }
    }
}
```

### Step 5: `HeroEndpoints.cs`

```csharp
using Microsoft.AspNetCore.Http.HttpResults;

namespace PocketQuest.Server;

public static class HeroEndpoints
{
    public static void MapHeroes(this WebApplication app)
    {
        RouteGroupBuilder heroes = app.MapGroup("/heroes");
        heroes.MapGet("/", List);
        heroes.MapGet("/{id:int}", Find);
        heroes.MapPost("/", Create);
    }

    // GET /heroes?minGold=100
    private static Ok<List<HeroResponse>> List(HeroStore store, int minGold = 0) =>
        TypedResults.Ok(store.List(minGold));

    // GET /heroes/3
    private static Results<Ok<HeroResponse>, NotFound> Find(int id, HeroStore store) =>
        store.Use(id, hero => HeroResponse.From(id, hero)) is HeroResponse found
            ? TypedResults.Ok(found)
            : TypedResults.NotFound();

    // POST /heroes with { "name": "Ari" }
    private static Results<Created<HeroResponse>, BadRequest<string>, Conflict<string>> Create(NewHero request, HeroStore store)
    {
        string name = request.Name.Trim();
        if (name.Length is 0 or > 20) return TypedResults.BadRequest("A name has 1 to 20 characters.");
        return store.Add(name) is HeroResponse hero
            ? TypedResults.Created($"/heroes/{hero.Id}", hero)
            : TypedResults.Conflict($"There's already a hero called {name}.");
    }
}
```

### Step 6: `BattleEndpoints.cs`

```csharp
using Microsoft.AspNetCore.Http.HttpResults;

namespace PocketQuest.Server;

public static class BattleEndpoints
{
    public static void MapBattle(this WebApplication app) => app.MapPost("/battle", Fight);

    // POST /battle with { "heroId": 1, "enemy": "Goblin" }
    private static Results<Ok<BattleReport>, NotFound, Conflict<string>> Fight(BattleRequest request, HeroStore store, Random dice)
    {
        return store.Use<Results<Ok<BattleReport>, NotFound, Conflict<string>>>(request.HeroId, hero =>
        {
            if (!hero.IsAlive) return TypedResults.Conflict($"{hero.Name} is dead.");
            Enemy enemy = Enemy.Spawn(request.Enemy, request.Elite, dice);
            return TypedResults.Ok(AutoBattle.Fight(hero, enemy));
        }) ?? TypedResults.NotFound();
    }
}
```

### Step 7: `Program.cs`

```csharp
using System.Text.Json.Serialization;
using PocketQuest.Server;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<HeroStore>();
builder.Services.AddSingleton(Random.Shared);
builder.Services.ConfigureHttpJsonOptions(options =>
{
    options.SerializerOptions.Converters.Add(new JsonStringEnumConverter(allowIntegerValues: false));    // "Goblin", not 1
    options.SerializerOptions.RespectNullableAnnotations = true;
    options.SerializerOptions.RespectRequiredConstructorParameters = true;
});

WebApplication app = builder.Build();
app.MapHeroes();
app.MapBattle();
app.Run();
```

`WebApplication.CreateBuilder` is the host from L20 with a web server added. `builder.Services` is the same container, and `appsettings.json` works the same way.

### Step 8: `quests.http`, and try it

Visual Studio and Rider can send requests from a `.http` file, and so can VS Code with the *REST Client* extension. Put this next to `Program.cs`, with the port that `dotnet run` shows you:

```http
@server = http://localhost:5102

### Make a hero
POST {{server}}/heroes
Content-Type: application/json

{ "name": "Ari" }

### Everyone with some gold
GET {{server}}/heroes?minGold=1

### One hero
GET {{server}}/heroes/1

### Fight
POST {{server}}/battle
Content-Type: application/json

{ "heroId": 1, "enemy": "Goblin" }

### An enemy that doesn't exist
POST {{server}}/battle
Content-Type: application/json

{ "heroId": 1, "enemy": "Unicorn" }
```

```bash
dotnet run --project src/PocketQuest.Server
```

Send them one after another. The first one answers:

```text
HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8
Location: /heroes/1

{"id":1,"name":"Ari","hp":40,"maxHp":40,"gold":0,"weapon":null,"isAlive":true}
```

A fight:

```text
{"won":true,"rounds":3,"hpLeft":32,"goldWon":99,"loot":"Rusty Dagger"}
```

And the unicorn gets a `400 Bad Request`.

### Step 9: Test the whole server

```bash
dotnet add tests/PocketQuest.Tests reference src/PocketQuest.Server
dotnet add tests/PocketQuest.Tests package Microsoft.AspNetCore.Mvc.Testing
```

```csharp
using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace PocketQuest.Tests;

public sealed class ServerTests : IDisposable
{
    // The real server, in memory: no port, no network. Only the dice are different.
    private readonly WebApplicationFactory<Program> _server = new WebApplicationFactory<Program>().WithWebHostBuilder(host =>
        host.ConfigureTestServices(services => services.AddSingleton<Random>(new LoadedDice(0.999))));

    private readonly HttpClient _client;

    public ServerTests() => _client = _server.CreateClient();

    public void Dispose() => _server.Dispose();

    [Fact]
    public async Task A_new_hero_can_be_found_where_the_answer_says()
    {
        HttpResponseMessage made = await _client.PostAsJsonAsync("/heroes", new { name = "Ari" });

        Assert.Equal(HttpStatusCode.Created, made.StatusCode);
        JsonElement hero = await _client.GetFromJsonAsync<JsonElement>(made.Headers.Location);
        Assert.Equal("Ari", hero.GetProperty("name").GetString());
    }

    [Fact]
    public async Task Winning_a_battle_pays()
    {
        await _client.PostAsJsonAsync("/heroes", new { name = "Ari" });

        HttpResponseMessage fought = await _client.PostAsJsonAsync("/battle", new { heroId = 1, enemy = "Goblin" });

        Assert.Equal(HttpStatusCode.OK, fought.StatusCode);
        JsonElement hero = await _client.GetFromJsonAsync<JsonElement>("/heroes/1");
        Assert.Equal(100, hero.GetProperty("gold").GetInt32());
    }

    [Theory]
    [InlineData("""{ "heroId": 99, "enemy": "Goblin" }""", HttpStatusCode.NotFound)]
    [InlineData("""{ "heroId": 1, "enemy": "Unicorn" }""", HttpStatusCode.BadRequest)]
    [InlineData("""{ "enemy": "Goblin" }""", HttpStatusCode.BadRequest)]
    public async Task A_battle_that_makes_no_sense_is_refused(string json, HttpStatusCode expected)
    {
        await _client.PostAsJsonAsync("/heroes", new { name = "Ari" });
        using var body = new StringContent(json, System.Text.Encoding.UTF8, "application/json");

        HttpResponseMessage response = await _client.PostAsync("/battle", body);

        Assert.Equal(expected, response.StatusCode);
    }
}
```

`WebApplicationFactory<Program>` starts your real `Program.cs` inside the test. The requests go through everything a real one would, except the network. `ConfigureTestServices` runs after your own setup, so the loaded dice win.

## How it works

### Where the arguments come from

You never read a request yourself. ASP.NET Core looks at each parameter of the method and fills it in:

| Parameter | Comes from |
|---|---|
| `int id`, and the route has `{id:int}` | the **route**: `/heroes/3` |
| `int minGold = 0` | the **query**: `/heroes?minGold=100` |
| `NewHero request` | the **body**, read as JSON |
| `HeroStore store`, `Random dice` | the **container** |

If something doesn't fit, your method never runs. `?minGold=lots` gives a 400. `/heroes/abc` gives a 404, because `{id:int}` only matches numbers, so there's no such address.

The two `Respect...` settings are old friends from L16. A request is a file from a stranger. Without them, `{}` would give you a `NewHero` whose `Name` is `null`, and `request.Name.Trim()` would crash.

### Status codes

The number tells a program what happened, without reading the text.

| Code | Means | Here |
|---|---|---|
| 200 OK | here's your answer | a list, a hero, a battle |
| 201 Created | made it, and `Location` says where it is | a new hero |
| 400 Bad Request | I can't make sense of this | an unknown enemy |
| 404 Not Found | there's no such thing | hero 99 |
| 409 Conflict | I understand, but not in this state | the name is taken, the hero is dead |

A **lost** battle is a 200. The request worked. The dragon did, too.

`Results<Ok<HeroResponse>, NotFound>` lists every answer the method can give. The compiler doesn't let you return anything else. `TypedResults` makes them.

### GET and POST

A `GET` only looks. It must never change anything, because browsers, search engines and caches send them whenever they like. Whatever changes something is a `POST` (or `PUT`, `PATCH`, `DELETE`). If a battle were a `GET`, a browser that loads the page early would send your hero to the dragon.

### Many requests at once

In the console, one thing happened at a time. A server handles many requests **at the same moment**, on different threads. Try this in a scratch project:

```csharp
// A thousand requests, each paying one hero 1 gold a hundred times.
int gold = 0;
await PayAsync(() => gold++);
Console.WriteLine($"without a lock: {gold:N0}g");

gold = 0;
Lock gate = new();
await PayAsync(() => { lock (gate) gold++; });
Console.WriteLine($"with a lock:    {gold:N0}g");

static Task PayAsync(Action pay) =>
    Task.WhenAll(Enumerable.Range(0, 1000).Select(_ => Task.Run(() =>
    {
        for (int i = 0; i < 100; i++) pay();
    })));
```

```text
without a lock: 56,075g
with a lock:    100,000g
```

Nearly half the gold is gone, and it's a different amount each time. `gold++` is three steps: read, add, write. Two threads read 5, both write 6, and one payment never happened.

A `lock` lets one thread in at a time. That's why nobody gets a `Hero` out of the store. You hand `Use` some work, and it runs inside the lock.

> [!PITFALL]
> **A singleton on a web server is shared by every request.** `HeroStore` is a singleton, so everything in it needs a lock, or a type made for this. Forgetting that gives you bugs that never show up while you're testing alone.

### Contracts

`HeroResponse` repeats some of `Hero`. Why not send the `Hero`? Because then every public property is part of your API. Rename one in Core, and you break every program that calls you. Add a secret one, and you publish it. The contract is the promise, and it only changes when you decide so.

> [!INTERVIEW]
> "What's the difference between 400, 404 and 409?" The request makes no sense, the thing doesn't exist, or it exists but its state doesn't allow this. And "Why use DTOs instead of returning your entities?" To keep what you promise separate from how you work inside, and to never send more than you meant to.

> [!CHALLENGE]
> 1. Add `POST /heroes/{id}/rest`: a bed for the night costs 10 gold and heals completely. Think about what can go wrong, and which code fits.
> 2. Add `GET /enemies`, which lists every kind with its numbers.
> 3. Think about it: a phone sends `POST /battle`, and the connection drops before the answer arrives. The app sends it again. What happened to the hero, and what could you do about it?

> [!CHECK]
> - Which parameter comes from the body, and how does ASP.NET Core know?
> - What does `Location` tell the caller?
> - Why is losing a battle not an error code?
> - Why doesn't `HeroStore` have a method that returns a `Hero`?

## Solution: a bed for the night

Try the challenge before reading this.

**1.** In `MapHeroes`:

```csharp
heroes.MapPost("/{id:int}/rest", Rest);
app.MapGet("/enemies", ListEnemies);
```

```csharp
// POST /heroes/3/rest: a night at the inn, for 10 gold
private static Results<Ok<HeroResponse>, NotFound, Conflict<string>> Rest(int id, HeroStore store) =>
    store.Use<Results<Ok<HeroResponse>, NotFound, Conflict<string>>>(id, hero =>
    {
        if (!hero.IsAlive) return TypedResults.Conflict($"{hero.Name} is dead. A bed won't help.");
        if (!hero.TrySpendGold(10)) return TypedResults.Conflict("A bed costs 10 gold.");
        hero.Heal(hero.MaxHp);
        return TypedResults.Ok(HeroResponse.From(id, hero));
    }) ?? TypedResults.NotFound();
```

Dead, or too poor: both are 409. The request is fine, the hero's state isn't.

**2.**

```csharp
// GET /enemies
private static Ok<Dictionary<EnemyKind, EnemyStats>> ListEnemies() =>
    TypedResults.Ok(Enum.GetValues<EnemyKind>().ToDictionary(kind => kind, Enemy.StatsFor));
```

**3.** The hero fought twice. The server can't tell a repeat from a second wish. The usual cure is an **idempotency key**: the app makes up a random id for each battle it wants, and sends the same id when it tries again. The server remembers the ids it has handled, and gives the first answer once more. Payment services work this way.

## Checkpoint

L21 done: a web server with four endpoints, on top of rules you wrote for a console game. Stop it, though, and every hero is gone. Next: **L22, Persistence**, with a real database.
