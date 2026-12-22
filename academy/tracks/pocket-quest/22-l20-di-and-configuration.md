---
title: "L20: Dependency injection & configuration"
group: "Arc 5: Real .NET"
summary: IServiceCollection, lifetimes and appsettings.json.
---
## Why

Look at what `Program.cs` does before you can take a single step. It finds the map, makes the dungeon, the hero, the achievements and the autosaver, connects them, and handles Ctrl+C. It also decides that the hero has 40 HP, that saving happens every 30 seconds, and where the map is. To change any of those, you need the source code and a compiler.

Every real program has these two problems: **putting the parts together**, and **settings**. .NET has a standard answer to both, called the **generic host**. ASP.NET Core is built on it, so what you learn here is also the start of your web server.

## Pseudocode

- `GameSettings` holds the numbers. `appsettings.json` fills them in, and they're checked before the game starts.
- `Program.cs` only says *what exists and how long it lives*. A **container** makes the objects, and hands each one what it needs.
- The autosaver becomes a background service. The host starts it, and stops it when the game ends or you press Ctrl+C.
- The rest of `Program.cs` becomes two classes: `GameLoop`, one adventure from start to report, and `Exploration`, walking around.
- After an adventure, you can play again.

## Walkthrough

This lesson starts from the end of L19.

### Step 1: Packages

```bash
dotnet add src/PocketQuest.Cli package Microsoft.Extensions.Hosting
dotnet add src/PocketQuest.Cli package Microsoft.Extensions.Options.DataAnnotations
```

They're only for the console app. Core stays free of them.

### Step 2: `GameSettings.cs`, in Core

```csharp
using System.ComponentModel.DataAnnotations;

namespace PocketQuest.Core;

// The numbers you'd want to change without compiling. appsettings.json fills them in.
public sealed class GameSettings
{
    [Required]
    public string HeroName { get; set; } = "Ari";

    [Range(1, 500)]
    public int MaxHp { get; set; } = 40;

    [Range(0, 5)]
    public int Potions { get; set; } = 2;

    [Required]
    public string Map { get; set; } = "maps/caves.txt";

    [Range(1, 3600)]
    public int AutoSaveSeconds { get; set; } = 30;
}
```

`[Range(1, 500)]` is an attribute, like `[JsonDerivedType]` in L16. It does nothing by itself. Something else reads it and does the checking.

`Adventure.Start` uses the settings instead of its own numbers:

```csharp
public static Adventure Start(Dungeon dungeon, GameSettings settings, Random? dice = null)
{
    ArgumentNullException.ThrowIfNull(dungeon);
    ArgumentNullException.ThrowIfNull(settings);
    dice ??= Random.Shared;
    var hero = new Hero(settings.HeroName, settings.MaxHp, dice);
    for (int i = 0; i < settings.Potions; i++)
        hero.TryCarry(new Potion(10));
    hero.TryCarry(new Antidote());
    return new Adventure(hero, dungeon, [], dice);
}
```

If you wrote `AdventureTests` in L19, give `Start` a `new GameSettings()` there.

### Step 3: `appsettings.json`, next to `Program.cs`

```json
{
  "Game": {
    "HeroName": "Ari",
    "MaxHp": 40,
    "Potions": 2,
    "Map": "maps/caves.txt",
    "AutoSaveSeconds": 30
  },
  "Logging": {
    "LogLevel": {
      "Default": "Warning",
      "Microsoft.Extensions.Hosting.Internal.Host": "None"
    }
  }
}
```

It has to be copied next to the program, like the maps. In `PocketQuest.Cli.csproj`:

```xml
<None Update="maps/**;appsettings.json" CopyToOutputDirectory="PreserveNewest" />
```

### Step 4: `AutoSaver.cs` learns to forget

Until now, the autosaver had stopped by the time the save file was deleted. If you can play again, it's still running. It might write the file just after you deleted it. So the autosaver does the deleting itself, and a **semaphore** makes sure that it only does one of the two at a time:

```csharp
namespace PocketQuest.Core;

// Saves the game every so often, while the player plays.
public sealed class AutoSaver(string path, TimeSpan interval)
{
    // The newest snapshot that hasn't been written, or null. The game puts it here; the timer takes it.
    private SaveGame? _waiting;

    // Lets one task through at a time, so the file is never written and deleted at once.
    private readonly SemaphoreSlim _gate = new(1);

    public string? Problem { get; private set; }

    public void Update(SaveGame game) => Interlocked.Exchange(ref _waiting, game);

    // This adventure is over: don't save it, and remove what was saved.
    public async Task ForgetAsync()
    {
        await _gate.WaitAsync();
        try
        {
            _waiting = null;
            File.Delete(path);
        }
        finally
        {
            _gate.Release();
        }
    }

    public async Task RunAsync(CancellationToken stop)
    {
        using var timer = new PeriodicTimer(interval);
        try
        {
            while (await timer.WaitForNextTickAsync(stop))
                await SaveIfNewAsync();
        }
        catch (OperationCanceledException)
        {
            // Asked to stop. That's not a problem.
        }
        await SaveIfNewAsync();    // whatever happened since the last tick
    }

    private async Task SaveIfNewAsync()
    {
        await _gate.WaitAsync();
        try
        {
            if (Interlocked.Exchange(ref _waiting, null) is not SaveGame game) return;
            await SaveFile.WriteAsync(path, game);
            Problem = null;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            Problem = ex.Message;    // the next snapshot will try again
        }
        finally
        {
            _gate.Release();
        }
    }
}
```

`new(1)` means there's one place inside. `WaitAsync` waits for it, and `Release` in a `finally` always gives it back. You can't use `lock` here, because C# doesn't allow `await` inside a `lock`.

### Step 5: `AutoSaveService.cs`, in the console app

```csharp
using Microsoft.Extensions.Hosting;

namespace PocketQuest.Cli;

// Lets the host start and stop the autosaver.
public sealed class AutoSaveService(AutoSaver autoSaver) : BackgroundService
{
    protected override Task ExecuteAsync(CancellationToken stoppingToken) => autoSaver.RunAsync(stoppingToken);
}
```

### Step 6: `Exploration.cs`

This is the middle of the old `Program.cs`, as a class. The variables became fields, and the local functions became private methods. Not much else changed.

```csharp
namespace PocketQuest.Cli;

// The part where you walk around. Made with `new` for each adventure, because it needs a live one.
public sealed class Exploration
{
    private readonly Adventure _adventure;
    private readonly AutoSaver _autoSaver;
    private readonly List<Command> _commands;
    private bool _playing = true;
    private string _ending = "You leave the caves.";

    private Hero Hero => _adventure.Hero;
    private Dungeon Dungeon => _adventure.Dungeon;

    public Exploration(Adventure adventure, AutoSaver autoSaver)
    {
        _adventure = adventure;
        _autoSaver = autoSaver;
        Hero.Died += () => _ending = "You have fallen...";
        adventure.EnemyBeaten += enemy => Console.WriteLine($"Victory! +{enemy.GoldReward}g");
        _commands =
        [
            new("n", "north", () => Move(Direction.North), () => Dungeon.Look(Direction.North) is not null),
            new("e", "east", () => Move(Direction.East), () => Dungeon.Look(Direction.East) is not null),
            new("s", "south", () => Move(Direction.South), () => Dungeon.Look(Direction.South) is not null),
            new("w", "west", () => Move(Direction.West), () => Dungeon.Look(Direction.West) is not null),
            new("t", "take", () => TakeAll(Dungeon.Current), () => Dungeon.Current.Items.Count > 0),
            new("m", "smash", () => Menus.SmashCrate(Hero, Dungeon.Current.Crate!), () => Dungeon.Current.Crate is { IsBroken: false }),
            new("b", "bag", () => Menus.UseFromBag(Hero), () => Hero.Bag.Count > 0),
            new("p", "weapons", () => Menus.ChangeWeapon(Hero), () => Hero.Weapons.Count > 0),
            new("i", "inventory", () => Report.ShowThings(Hero), () => true),
            new("q", "save and quit", () => { _ending = "See you soon."; _playing = false; }, () => true),
        ];
    }

    // Plays until the adventure ends or the player quits. Returns the last words.
    public string Run()
    {
        while (_playing && Hero.IsAlive)
        {
            Room room = Dungeon.Current;
            Console.WriteLine($"\n{room.Name}.");
            if (room.Enemy is { IsAlive: true } enemy)
            {
                Outcome outcome = Battle.Fight(Hero, enemy);
                if (outcome == Outcome.Fled) Dungeon.GoBack();
                if (outcome != Outcome.Won) continue;
                if (room.IsExit)
                {
                    _ending = "The way out is open. You win!";
                    Console.Write("Behind the throne, stairs lead down. Follow them? (y/n) > ");
                    if (Console.ReadLine()?.Trim().ToLowerInvariant() == "y") Descend();
                    break;
                }
            }
            if (room.TryRest(Hero))
                Console.WriteLine("A fire is still burning. You rest until you're well.");

            _autoSaver.Update(_adventure.Save());
            if (_autoSaver.Problem is string problem) Console.WriteLine($"(The game isn't being saved. {problem})");

            Look();
            Ask();
        }
        return _ending;
    }

    // Down and down, until the hero runs or falls.
    private void Descend()
    {
        int cleared = 0;
        foreach (Room room in _adventure.Descend())
        {
            Console.WriteLine($"\n{room.Name}.");
            if (room.TryRest(Hero)) Console.WriteLine("You rest until you're well.");
            if (room.Enemy is Enemy enemy)
            {
                if (Battle.Fight(Hero, enemy) != Outcome.Won) break;
                TakeAll(room);
            }
            cleared++;
        }
        _ending += $" You cleared {"room".Counted(cleared)} of the depths.";
    }

    private void Ask()
    {
        List<Command> possible = _commands.Where(command => command.CanRun()).ToList();
        Console.Write($"{string.Join(", ", possible.Select(command => $"{command.Key} {command.Label}"))} > ");
        string key = Console.ReadLine()?.Trim().ToLowerInvariant() ?? "q";
        Command? chosen = possible.Find(command => command.Key == key);
        if (chosen is null) Console.WriteLine("You can't do that here.");
        else chosen.Run();
    }

    private void Move(Direction direction)
    {
        string? problem = Dungeon.Move(direction, Hero.HasKey) switch
        {
            Moved => null,
            Locked locked => $"The door is locked. You need the {locked.Key} key.",
            Blocked => "Solid rock."
        };
        if (problem is not null) Console.WriteLine(problem);
    }

    private void Look()
    {
        Console.WriteLine(Dungeon.Draw());
        foreach (IItem item in Dungeon.Current.Items)
            Console.WriteLine($"On the floor: {item.MenuLabel}");
        if (Dungeon.Current.Crate is { IsBroken: false } crate)
            Console.WriteLine($"In the corner: {crate.Describe()}");
    }

    private void TakeAll(Room room)
    {
        // A copy, because removing from a list while looping over it throws.
        IItem[] found = [.. room.Items];
        foreach (IItem item in found)
        {
            if (Hero.TryCarry(item))
            {
                room.Items.Remove(item);
                Console.WriteLine($"You take the {item.Name}.");
            }
            else
            {
                Console.WriteLine($"No room for the {item.Name}.");
            }
        }
    }
}
```

### Step 7: `GameLoop.cs`

```csharp
using Microsoft.Extensions.Options;

namespace PocketQuest.Cli;

// One adventure, from "continue?" to the final report.
public sealed class GameLoop(
    Dungeon dungeon,
    Achievements achievements,
    AutoSaver autoSaver,
    IOptions<GameSettings> settings,
    Random dice)
{
    // Returns true if the adventure is over, and false if the player left it for later.
    public async Task<bool> PlayAsync()
    {
        Adventure adventure = OfferToContinue() ?? Adventure.Start(dungeon, settings.Value, dice);
        var exploration = new Exploration(adventure, autoSaver);

        achievements.Earned += name => Console.WriteLine($"*** {name} ***");
        achievements.Watch(adventure.Hero, dungeon.Rooms.Select(room => room.Enemy).OfType<Enemy>());

        Console.WriteLine("Somewhere in these caves, a Skeleton King guards the way out.");
        string ending = exploration.Run();

        if (adventure.IsOver) await autoSaver.ForgetAsync();
        else autoSaver.Update(adventure.Save());

        Console.WriteLine($"\n{ending}\n{adventure.Hero}, {adventure.Hero.Gold}g");
        Report.ShowKills(adventure.Kills);
        Console.WriteLine($"You saw {dungeon.VisitedCount} of {dungeon.RoomCount} rooms.");
        return adventure.IsOver;
    }

    private Adventure? OfferToContinue()
    {
        try
        {
            if (SaveFile.Read(SaveFile.DefaultPath) is not SaveGame game) return null;
            Console.Write($"{game.Hero.Name} has a saved game from {game.SavedAt.LocalDateTime:d MMM HH:mm}. Continue? (y/n) > ");
            if (Console.ReadLine()?.Trim().ToLowerInvariant() != "y") return null;
            return Adventure.Continue(game, dungeon, dice);
        }
        catch (Exception ex) when (ex is SaveException or IOException or UnauthorizedAccessException)
        {
            Console.WriteLine($"Can't use the saved game. {ex.Message} Starting a new one.");
            return null;
        }
    }
}
```

It doesn't make a dungeon, an autosaver or achievements. It says in its constructor that it needs them.

### Step 8: `Program.cs`, all of it

```csharp
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;
using PocketQuest.Cli;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(new HostApplicationBuilderSettings
{
    Args = args,
    ContentRootPath = AppContext.BaseDirectory,    // where appsettings.json is, wherever you start the game from
});

builder.Services.AddOptions<GameSettings>()
    .Bind(builder.Configuration.GetSection("Game"), binder => binder.ErrorOnUnknownConfiguration = true)
    .ValidateDataAnnotations()
    .ValidateOnStart();

// One for the whole program.
builder.Services.AddSingleton(Random.Shared);
builder.Services.AddSingleton(services => new AutoSaver(
    SaveFile.DefaultPath,
    TimeSpan.FromSeconds(services.GetRequiredService<IOptions<GameSettings>>().Value.AutoSaveSeconds)));
builder.Services.AddHostedService<AutoSaveService>();

// A new one for each adventure.
builder.Services.AddScoped(services => MapReader.Load(
    Path.Combine(AppContext.BaseDirectory, services.GetRequiredService<IOptions<GameSettings>>().Value.Map)));
builder.Services.AddScoped<Achievements>();
builder.Services.AddScoped<GameLoop>();

using IHost host = builder.Build();
try
{
    await host.StartAsync();    // checks the settings, and starts the autosaver
}
catch (Exception ex) when (ex is OptionsValidationException or InvalidOperationException)
{
    Console.WriteLine($"There's a mistake in the settings. {ex.Message}");
    return 1;
}

try
{
    // The game waits for keys most of the time. Ctrl+C has to get through while it does, so wait for both.
    Task playing = Task.Run(PlayUntilDoneAsync);
    Task stopping = Task.Delay(Timeout.Infinite, host.Services.GetRequiredService<IHostApplicationLifetime>().ApplicationStopping);
    await Task.WhenAny(playing, stopping);

    await host.StopAsync();    // the autosaver does its last save here
    if (playing.IsCompleted) await playing;    // if the game failed, this throws what went wrong
}
catch (MapException ex)
{
    Console.WriteLine($"There's a mistake in the map. {ex.Message}");
    return 1;
}
catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
{
    Console.WriteLine($"Can't read a file the game needs. {ex.Message}");
    return 1;
}

if (host.Services.GetRequiredService<AutoSaver>().Problem is string problem)
    Console.WriteLine($"This game couldn't be saved. {problem}");
return 0;

async Task PlayUntilDoneAsync()
{
    bool again;
    do
    {
        using IServiceScope scope = host.Services.CreateScope();
        bool over = await scope.ServiceProvider.GetRequiredService<GameLoop>().PlayAsync();
        again = over && AskAgain();
    }
    while (again);
}

static bool AskAgain()
{
    Console.Write("\nPlay again? (y/n) > ");
    return Console.ReadLine()?.Trim().ToLowerInvariant() == "y";
}
```

Play a round, quit, and continue. It's the same game. Now change it without compiling:

```bash
dotnet run --project src/PocketQuest.Cli -- --Game:HeroName=Bo --Game:MaxHp=80
```

And get it wrong:

| Setting | What the game says |
|---|---|
| `--Game:MaxHp=0` | There's a mistake in the settings. DataAnnotation validation failed for 'GameSettings' members: 'MaxHp' with the error: 'The field MaxHp must be between 1 and 500.'. |
| `--Game:MaxHp=lots` | There's a mistake in the settings. Failed to convert configuration value 'lots' at 'Game:MaxHp' to type 'System.Int32'. |
| `--Game:Map=nothere.txt` | Can't read a file the game needs. Could not find file '...nothere.txt'. |

### Step 9: The lab (a scratch console project with the `Microsoft.Extensions.Hosting` package)

```csharp
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

// Three lifetimes.
var services = new ServiceCollection();
services.AddSingleton<Clock>();
services.AddScoped<Dungeon>();
services.AddTransient<Dice>();

using (ServiceProvider provider = services.BuildServiceProvider())
{
    for (int adventure = 1; adventure <= 2; adventure++)
    {
        using IServiceScope scope = provider.CreateScope();
        IServiceProvider from = scope.ServiceProvider;
        Console.WriteLine($"adventure {adventure}:");
        Console.WriteLine($"  {from.GetRequiredService<Clock>()}, {from.GetRequiredService<Clock>()}");
        Console.WriteLine($"  {from.GetRequiredService<Dungeon>()}, {from.GetRequiredService<Dungeon>()}");
        Console.WriteLine($"  {from.GetRequiredService<Dice>()}, {from.GetRequiredService<Dice>()}");
    }
    Console.WriteLine("closing the program");
}

// A singleton that wants a scoped service.
services.AddSingleton<Museum>();
try
{
    services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true, ValidateOnBuild = true });
}
catch (AggregateException ex)
{
    Console.WriteLine(ex.InnerExceptions[0].InnerException?.Message);
}

// Settings from several places. The last one wins.
IConfiguration settings = new ConfigurationBuilder()
    .AddInMemoryCollection(new Dictionary<string, string?> { ["Game:MaxHp"] = "40", ["Game:HeroName"] = "Ari" })
    .AddInMemoryCollection(new Dictionary<string, string?> { ["Game:MaxHp"] = "60" })
    .AddCommandLine(["--Game:MaxHp=80"])
    .Build();
Console.WriteLine($"{settings["Game:HeroName"]} has {settings["game:maxhp"]} HP");

abstract class Numbered
{
    private static readonly Dictionary<Type, int> Made = [];
    private readonly int _number;

    protected Numbered() => _number = Made[GetType()] = Made.GetValueOrDefault(GetType()) + 1;

    public override string ToString() => $"{GetType().Name} {_number}";
}

sealed class Clock : Numbered;
sealed class Dice : Numbered;
sealed class Museum(Dungeon dungeon) { public Dungeon Dungeon { get; } = dungeon; }
sealed class Dungeon : Numbered, IDisposable
{
    public void Dispose() => Console.WriteLine($"  {this} closed");
}
```

```text
adventure 1:
  Clock 1, Clock 1
  Dungeon 1, Dungeon 1
  Dice 1, Dice 2
  Dungeon 1 closed
adventure 2:
  Clock 1, Clock 1
  Dungeon 2, Dungeon 2
  Dice 3, Dice 4
  Dungeon 2 closed
closing the program
Cannot consume scoped service 'Dungeon' from singleton 'Museum'.
Ari has 80 HP
```

## How it works

### The container

`builder.Services` is a list of recipes. Nothing is made when you add one. Then `GetRequiredService<GameLoop>()` asks for a `GameLoop`, and the container:

1. looks at the constructor: it needs a `Dungeon`, an `Achievements`, an `AutoSaver`, settings and a `Random`
2. makes or finds each of those, and first whatever *they* need
3. calls the constructor

That's all it is: a machine that calls constructors in the right order. **Dependency injection** is the idea you met in L18, *don't fetch what you need, ask for it in the constructor*. The container is a tool that makes it convenient in a big program. You can do it by hand, too. Your tests do.

### How long things live

| | You get | In the game |
|---|---|---|
| **Singleton** | the same one every time | `Random`, `AutoSaver` |
| **Scoped** | one for each *scope* | `Dungeon`, `Achievements`, `GameLoop` |
| **Transient** | a new one every time you ask | small helpers with nothing to remember |

You decide what a scope is. Here it's one adventure: `CreateScope()` at the start, and `using` closes it at the end. "Play again" gives you a fresh dungeon with all its slimes alive, because it's a new scope. On a web server, a scope is one request.

When a scope closes, the container calls `Dispose` on everything it made for it. You can see it in the lab: *Dungeon 1 closed*.

> [!PITFALL]
> **A singleton must not hold on to a scoped service.** The singleton lives as long as the program, so it keeps the *first* dungeon forever, and every later adventure looks into the wrong one. It's called a **captive dependency**. The container can check for it. Set the environment variable `DOTNET_ENVIRONMENT` to `Development`, and the host refuses to start with the message from the lab.

### Not everything belongs in the container

`GameLoop` makes its `Exploration` with `new`, and `MapReader` does the same with rooms. The container is for the parts the *program* is made of. Things that come and go with the *data*, such as heroes, potions and saved games, are ordinary objects.

### Settings come in layers

The host reads settings from several places, and **the last one wins**:

1. `appsettings.json`
2. `appsettings.Development.json`, if the environment is `Development`
3. environment variables: `Game__MaxHp=60`, with two underscores for the colon
4. the command line: `--Game:MaxHp=80`

So the file holds sensible defaults, and each machine can differ without anyone changing the file. That's also where secrets go on a server: in the environment or a secret store, never in a file you commit.

### Options, checked at the door

`IOptions<GameSettings>` hands the settings over as an object with types, rather than text. `ValidateOnStart` checks them **before** anything runs. Without it, `AutoSaveSeconds: 0` would only fail once the timer is made, far from the mistake.

`ErrorOnUnknownConfiguration` catches the mistake that's hardest to see. Write `MaxHitPoints` instead of `MaxHp`, and by default .NET says nothing. You'd get 40, and wonder why your change doesn't work.

### Starting and stopping

`StartAsync` starts every hosted service. `StopAsync` cancels their token and waits for them, so the autosaver does its last save, just as in L17.

The host also handles Ctrl+C, and turns it into a signal: `ApplicationStopping`. The game may be waiting in `Console.ReadLine`, which can't be cancelled. So `Program.cs` runs the game as a task and waits for whichever comes first: the end of the game, or the signal. Your own `CancelKeyPress` handler is gone.

`ContentRootPath` tells the host where to look for `appsettings.json`. Its default is the folder you happen to be *in*. Without that line, the game works with `dotnet run` from one folder and quietly uses the defaults from another.

> [!INTERVIEW]
> "Explain singleton, scoped and transient." One for the whole program, one per scope (per request on a web server), a new one each time. Then nearly always: "What happens if a singleton depends on a scoped service?" It captures the first one and keeps it past the end of its scope. Scope validation finds it, and it's on by default in development.

> [!CHALLENGE]
> 1. Add a `Seed` setting. With `--Game:Seed=7`, every game goes the same way, down to the gold. It's a great help when someone reports a bug.
> 2. Think about it: you could give every class an `IServiceProvider`, and let it ask for what it needs. One constructor parameter, forever. Why is that a bad trade?

> [!CHECK]
> - When does the container call `GameLoop`'s constructor?
> - Why is `Dungeon` scoped, and not a singleton?
> - `appsettings.json` says 40, and the command line says 80. Which is it?
> - What does `ValidateOnStart` save you from?

## Solution: a seed

Try the challenge before reading this.

**1.** In `GameSettings`:

```csharp
// The same seed gives the same luck. Leave it out for a new game each time.
public int? Seed { get; set; }
```

In `Program.cs`, the one `Random` that everybody shares:

```csharp
builder.Services.AddSingleton(services =>
    services.GetRequiredService<IOptions<GameSettings>>().Value.Seed is int seed ? new Random(seed) : Random.Shared);
```

That isn't enough yet. The hero's rolls repeat, but the enemies' don't: `MapReader` makes them, and it never got any dice. Give `Load`, `Build` and `CreateRoom` a `Random? dice = null` and pass it on to `Enemy.Spawn`. Then:

```csharp
builder.Services.AddScoped(services => MapReader.Load(
    Path.Combine(AppContext.BaseDirectory, services.GetRequiredService<IOptions<GameSettings>>().Value.Map),
    services.GetRequiredService<Random>()));
```

Now two games with the same seed and the same keys print exactly the same text. Anything that still reached for `Random.Shared` would show up as a difference.

A `Random` with a seed isn't safe to use from several threads at once, while `Random.Shared` is. That's fine here, since only the game rolls dice.

**2.** Today, `GameLoop`'s constructor tells you everything it needs, and the compiler checks that you gave it. With an `IServiceProvider`, it says "I need something", and you find out what when it's missing, while the game is running. Tests get harder too: you can't see what to prepare. This is called the **service locator** pattern, and it's a well-known thing to avoid.

## Checkpoint

L20 done: parts that say what they need, settings you can change without compiling, and a host that starts and stops it all. Next: **L21, Quest Server**, where the same rules answer over HTTP.
