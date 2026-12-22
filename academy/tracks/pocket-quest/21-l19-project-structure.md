---
title: "L19: Real project structure"
group: "Arc 4: Robustness"
summary: Solutions, class libraries, namespaces, NuGet, internal vs public.
---
## Why

The game has 37 files in one folder. Some are rules: what a hit does, when a door opens. Others are about the console: menus, colours, `Console.ReadLine`.

Soon you'll build a web server that uses the same rules, and it has no console. If `Hero` and `Menus` are in the same project, the server gets both.

So split it. The rules go into a **class library**: a project that makes a `.dll` for others to use, and can't be started by itself. The console app uses it. The tests use it. In L21, the server will too.

## Pseudocode

- `PocketQuest.Core`: the rules. Nothing in it reads from the keyboard or writes to the screen.
- `PocketQuest.Cli`: the console app. It uses Core.
- `PocketQuest.Tests`: uses Core.
- A new class, `Adventure`, takes over the last rules that are still in `Program.cs`: the starter kit, the rewards, and what goes into a saved game.
- Saving is Core's own business, so those methods become `internal`.
- A package from NuGet draws the health bars in colour.

## Walkthrough

This lesson starts from the end of L18. If you use Git, commit first. You're going to move nearly every file.

### Step 1: The folders

From the folder that has `PocketQuest` and `PocketQuest.Tests` in it:

```text
PocketQuest.slnx
Directory.Build.props
src/
  PocketQuest.Core/
  PocketQuest.Cli/
    maps/caves.txt
tests/
  PocketQuest.Tests/
```

```bash
mkdir -p src tests
dotnet new classlib -o src/PocketQuest.Core
mv PocketQuest src/PocketQuest.Cli
mv PocketQuest.Tests tests/
mv src/PocketQuest.Cli/PocketQuest.csproj src/PocketQuest.Cli/PocketQuest.Cli.csproj
```

On Windows, make the same moves in your editor or in File Explorer. Delete `Class1.cs`, and every `bin` and `obj` folder: they hold paths from before the move.

Now move every `.cs` file from `PocketQuest.Cli` to `PocketQuest.Core`, **except** these six: `Battle.cs`, `Command.cs`, `DisplayExtensions.cs`, `Menus.cs`, `Program.cs` and `Report.cs`. They're the ones that talk to the player.

> [!PITFALL]
> **Don't call it `PocketQuest.Console`.** Inside a namespace with that name, `Console.WriteLine` means *the namespace* `PocketQuest.Console`, and nothing compiles. The same goes for names like `PocketQuest.System`. `Cli` is short for *command-line interface*.

### Step 2: The project files

What's the same for all three goes in one place. .NET looks for this file in every folder above a project:

```xml
<Project>
  <!-- Settings for every project in this folder and below. -->
  <PropertyGroup>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
  </PropertyGroup>
</Project>
```

`TreatWarningsAsErrors` is a promise to yourself. A forgotten union case is now an error, not a line that scrolls past.

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <ItemGroup>
    <InternalsVisibleTo Include="PocketQuest.Tests" />
  </ItemGroup>

</Project>
```

```xml
<!-- src/PocketQuest.Cli/PocketQuest.Cli.csproj -->
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="../PocketQuest.Core/PocketQuest.Core.csproj" />
    <Using Include="PocketQuest.Core" />
    <None Update="maps/**" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>

</Project>
```

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <IsPackable>false</IsPackable>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="coverlet.collector" Version="6.0.4" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.14.1" />
    <PackageReference Include="xunit" Version="2.9.3" />
    <PackageReference Include="xunit.runner.visualstudio" Version="3.1.5" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="../../src/PocketQuest.Core/PocketQuest.Core.csproj" />
    <Using Include="Xunit" />
    <Using Include="PocketQuest.Core" />
  </ItemGroup>

</Project>
```

`<Using Include="PocketQuest.Core" />` puts `using PocketQuest.Core;` in every file of that project.

### Step 3: The solution

A **solution** is a list of projects that belong together, so that one command builds or tests them all.

```bash
dotnet new sln -n PocketQuest
dotnet sln add --include-references false src/PocketQuest.Core src/PocketQuest.Cli tests/PocketQuest.Tests
```

```xml
<Solution>
  <Folder Name="/src/">
    <Project Path="src/PocketQuest.Cli/PocketQuest.Cli.csproj" />
    <Project Path="src/PocketQuest.Core/PocketQuest.Core.csproj" />
  </Folder>
  <Folder Name="/tests/">
    <Project Path="tests/PocketQuest.Tests/PocketQuest.Tests.csproj" />
  </Folder>
</Solution>
```

> [!NOTE]
> Without `--include-references false`, .NET SDK 11.0.101 adds Core a second time as something the others need, and stops with "Solution folder 'src' already contains a project with the filename...".

### Step 4: Namespaces

A namespace follows the folder it's in. Use find and replace in your editor: `namespace PocketQuest;` becomes `namespace PocketQuest.Core;` in Core, and `namespace PocketQuest.Cli;` in the console app. `Program.cs` starts with `using PocketQuest.Cli;`.

`DisplayExtensions` had two things in it. `NameOrFists` is used by `Hero.Describe`, so it goes to Core:

```csharp
namespace PocketQuest.Core;

public static class WeaponExtensions
{
    extension(Weapon? weapon)
    {
        public string NameOrFists => weapon?.Name ?? "bare fists";
    }
}
```

### Step 5: `Adventure.cs`, in Core

```csharp
namespace PocketQuest.Core;

// One trip into the dungeon: who, where, and what's been beaten.
public sealed class Adventure
{
    private readonly Random _dice;
    private readonly List<Kill> _kills;

    public Hero Hero { get; }
    public Dungeon Dungeon { get; }
    public IReadOnlyList<Kill> Kills => _kills;

    public bool IsOver => !Hero.IsAlive || Dungeon.Current is { IsExit: true, IsSafe: true };

    // Raised after the hero has the gold.
    public event Action<Enemy>? EnemyBeaten;

    private Adventure(Hero hero, Dungeon dungeon, List<Kill> kills, Random dice)
    {
        Hero = hero;
        Dungeon = dungeon;
        _kills = kills;
        _dice = dice;
        foreach (Room room in dungeon.Rooms) CollectRewardsFrom(room);
    }

    public static Adventure Start(Dungeon dungeon, Random? dice = null)
    {
        ArgumentNullException.ThrowIfNull(dungeon);
        dice ??= Random.Shared;
        var hero = new Hero("Ari", maxHp: 40, dice);
        foreach (IItem item in (IItem[])[new Potion(10), new Potion(10), new Antidote()])
            hero.TryCarry(item);
        return new Adventure(hero, dungeon, [], dice);
    }

    // Throws SaveException if the saved game doesn't fit this dungeon.
    public static Adventure Continue(SaveGame game, Dungeon dungeon, Random? dice = null)
    {
        ArgumentNullException.ThrowIfNull(game);
        ArgumentNullException.ThrowIfNull(dungeon);
        dungeon.Restore(game.Position, game.Rooms);
        return new Adventure(Hero.Restore(game.Hero), dungeon, [.. game.Kills], dice ?? Random.Shared);
    }

    public SaveGame Save() => new(
        SaveGame.CurrentVersion, DateTimeOffset.Now, Hero.Save(),
        new Place(Dungeon.Position.X, Dungeon.Position.Y), Dungeon.SaveRooms(), [.. _kills]);

    // The rooms below the throne, ready to be fought in.
    public IEnumerable<Room> Descend()
    {
        foreach (Room room in Depths.Rooms(_dice))
        {
            CollectRewardsFrom(room);
            yield return room;
        }
    }

    private void CollectRewardsFrom(Room room)
    {
        if (room.Enemy is not Enemy enemy) return;
        enemy.Died += () =>
        {
            _kills.Add(new Kill(enemy.Kind, enemy.IsElite, enemy.GoldReward));
            Hero.AddGold(enemy.GoldReward);
            if (enemy.Loot is Weapon loot) room.Items.Add(loot);
            if (_dice.Chance(0.4)) room.Items.Add(new Potion(10));
            EnemyBeaten?.Invoke(enemy);
        };
    }
}
```

The constructor is private. There are two ways to begin an adventure, and both have a name.

Nobody outside Core has to know how a hero is saved now. Change `public` to `internal` on `Hero.Save`, `Hero.Restore`, `Room.Save`, `Room.Restore`, `Dungeon.SaveRooms`, `Dungeon.Restore` and `StatusEffects.Active`.

### Step 6: `Program.cs` gets shorter

After the map has loaded:

```csharp
Adventure adventure = OfferToContinue() ?? Adventure.Start(dungeon);
Hero hero = adventure.Hero;
```

Then:

- The `foreach` that called `CollectReward` becomes one line:

```csharp
adventure.EnemyBeaten += enemy => Console.WriteLine($"Victory! +{enemy.GoldReward}g");
```

- `Snapshot()` becomes `adventure.Save()`, `kills` becomes `adventure.Kills`, and the test before `File.Delete` becomes `if (adventure.IsOver)`.
- `Descend` loops over `adventure.Descend()`, and no longer listens to each enemy.
- Delete `NewHero`, `Snapshot` and `CollectReward`.
- `OfferToContinue` returns an adventure:

```csharp
// Returns the saved adventure, or null to start a new one.
Adventure? OfferToContinue()
{
    try
    {
        if (SaveFile.Read(SaveFile.DefaultPath) is not SaveGame game) return null;
        Console.Write($"{game.Hero.Name} has a saved game from {game.SavedAt.LocalDateTime:d MMM HH:mm}. Continue? (y/n) > ");
        if (Console.ReadLine()?.Trim().ToLowerInvariant() != "y") return null;
        return Adventure.Continue(game, dungeon);
    }
    catch (Exception ex) when (ex is SaveException or IOException or UnauthorizedAccessException)
    {
        Console.WriteLine($"Can't use the saved game. {ex.Message} Starting a new one.");
        return null;
    }
}
```

### Step 7: Colour, from NuGet

**NuGet** is where .NET developers share libraries. This one is for good-looking console apps:

```bash
dotnet add src/PocketQuest.Cli package Spectre.Console
```

It adds one line to the project file, with an exact version:

```xml
<PackageReference Include="Spectre.Console" Version="0.57.2" />
```

`DisplayExtensions.cs` becomes:

```csharp
using Spectre.Console;

namespace PocketQuest.Cli;

// How things look in the console. The game's own classes don't need to know.
public static class DisplayExtensions
{
    private const int BarWidth = 20;

    extension(Character character)
    {
        // A coloured bar and a description, as Spectre.Console markup.
        public string StatusLine
        {
            get
            {
                double health = (double)character.Hp / character.MaxHp;
                string colour = health switch { > 0.5 => "green", > 0.25 => "yellow", _ => "red" };
                // Round up, so anyone still alive shows at least one block.
                int filled = (int)Math.Ceiling(BarWidth * health);
                string bar = $"[{colour}]{new string('█', filled)}[/][grey]{new string('░', BarWidth - filled)}[/]";
                return $"{bar} {Markup.Escape(character.Describe())}";
            }
        }
    }
}
```

and in `Battle.cs`, add `using Spectre.Console;` and replace the two lines that drew the bars:

```csharp
Console.WriteLine();
AnsiConsole.MarkupLine(hero.StatusLine);
AnsiConsole.MarkupLine(enemy.StatusLine);
```

```bash
dotnet build
dotnet test
dotnet run --project src/PocketQuest.Cli
```

```text
████████████████████ Ari: 38/40 HP, bare fists
████████░░░░░░░░░░░░ [s] Slime (4/10 HP)
```

In your terminal, Ari's bar is green and the slime's is yellow.

### Step 8: Prune the comments

The `// meaning:` comments explained C# to you. You know those words now, and a colleague does too. Search for `// meaning:` and delete them.

Keep the comments that say **why**. Three of the *meaning* comments had a *why* hidden in them, so rewrite those rather than losing it. For example, in `TakeAll`:

```csharp
// A copy, because removing from a list while looping over it throws.
IItem[] found = [.. room.Items];
```

## How it works

### Which way the arrows point

```text
PocketQuest.Cli ──────┐
                      ├──▶ PocketQuest.Core
PocketQuest.Tests ────┘
```

Core knows nothing about the others. It can't: .NET refuses two projects that refer to each other. So the split isn't only tidy, it's **enforced**. If someone tries to use `Menus` in `Hero`, it doesn't compile. Before today, only good intentions stood in the way.

It's also why Spectre.Console is in the console app and not in Core. Your server won't need coloured bars, and it won't get them.

How do you know which side something belongs on? Ask: *would a web version of the game need this?* Rewards, yes. A menu with numbers, no.

### `public` and `internal`

`public` means anyone who uses the library can call it. `internal` means only code in the same project can. For a library, everything public is a promise: change it, and you break someone. So make public what others need, and keep the rest `internal`.

Try `hero.Save()` in `Program.cs` now:

```text
error CS1061: 'Hero' does not contain a definition for 'Save' and no accessible extension method 'Save' accepting a first argument of type 'Hero' could be found (are you missing a using directive or an assembly reference?)
```

As far as the console app can tell, it doesn't exist.

The tests do use it, and they're a different project. `<InternalsVisibleTo Include="PocketQuest.Tests" />` lets that one project in. Use it for tests, and not as a way round your own rule.

### A type with no `public` or `internal`

If you leave it out, a class is `internal`, and a member of a class is `private`. C# starts closed, and you open what you need.

### Packages are other people's code

A package runs with the same rights as your own program. Before you add one, look at its page on nuget.org: who makes it, when it was last updated, how many people use it. Then check now and then:

```bash
dotnet list package --vulnerable --include-transitive
dotnet list package --outdated
```

The first looks for known security problems, also in the packages that your packages use.

> [!PITFALL]
> **Someone else's text can mean something to a library.** In Spectre's markup, square brackets are commands: `[green]`. An enemy's description starts with `[s]`, and `[s]` happens to be Spectre's code for ~~crossed out~~. Without `Markup.Escape`, the first fight ends like this:
>
> ```text
> Unhandled exception. System.InvalidOperationException: Unbalanced markup stack. Did you forget to close a tag?
> ```
>
> It's the same kind of mistake as SQL injection, or a script in a web page's comments: *data* was read as *instructions*. Escape text on its way in.

> [!INTERVIEW]
> "What's the difference between `internal` and `private`?" `private` is for the class itself, `internal` for everything in the same project (strictly: the same **assembly**, the `.dll` it's compiled into). And "Why split an app into several projects?" So the compiler enforces which part may use which, and so that rules can be used and tested without the user interface.

> [!CHALLENGE]
> 1. `Adventure` can be tested without a keyboard. Check that beating a slime pays, and that a saved adventure continues in the same place.
> 2. Show the inventory as a Spectre `Table`.
> 3. Think about it: `Adventure.Start` says the hero is called Ari and has 40 HP. Is that a rule of the game?

> [!CHECK]
> - Why can't Core use a class from the console app?
> - What goes in `Directory.Build.props`?
> - Which is stricter: `internal` or `private`?
> - Why does `StatusLine` call `Markup.Escape`?

## Solution: testing an adventure, and a table

Try the challenge before reading this.

**1.**

```csharp
namespace PocketQuest.Tests;

public class AdventureTests
{
    private static readonly Random HighRolls = new LoadedDice(0.999);

    [Fact]
    public void Beating_a_slime_pays()
    {
        var adventure = Adventure.Start(MapReader.Build(["@s"]), HighRolls);
        adventure.Dungeon.Move(Direction.East, adventure.Hero.HasKey);
        Enemy slime = adventure.Dungeon.Current.Enemy!;

        while (slime.IsAlive) adventure.Hero.Strike(slime);

        Assert.Equal(slime.GoldReward, adventure.Hero.Gold);
        Assert.Equal([new Kill(EnemyKind.Slime, false, slime.GoldReward)], adventure.Kills);
    }

    [Fact]
    public void A_saved_adventure_continues_where_it_was()
    {
        string[] map = ["@.s"];
        var adventure = Adventure.Start(MapReader.Build(map), HighRolls);
        adventure.Dungeon.Move(Direction.East, adventure.Hero.HasKey);
        adventure.Hero.AddGold(12);

        var continued = Adventure.Continue(adventure.Save(), MapReader.Build(map), HighRolls);

        Assert.Equal((1, 0), continued.Dungeon.Position);
        Assert.Equal(12, continued.Hero.Gold);
        Assert.Equal(2, continued.Dungeon.VisitedCount);
    }
}
```

This is what the split was for. A whole adventure, from the first step to the saved game, runs in a few milliseconds with nobody typing.

**2.** In `Report.ShowThings`, instead of the loop and the total:

```csharp
var table = new Table().AddColumn("Item").AddColumn(new TableColumn("Worth").RightAligned());
foreach (IItem item in things)
    table.AddRow(Markup.Escape(item.MenuLabel), $"{item.Value}g");
table.Caption($"{things.Sum(item => item.Value)}g in total");
AnsiConsole.Write(table);
```

```text
┌─────────────────┬───────┐
│ Item            │ Worth │
├─────────────────┼───────┤
│ Potion (+10 HP) │   10g │
│ Potion (+10 HP) │   10g │
│ Antidote        │    8g │
└─────────────────┴───────┘
        28g in total
```

**3.** Not really. It's a **setting**. You'd like to change it without compiling, and perhaps have an easy and a hard version. That's where the next lesson starts.

## Checkpoint

L19 done: rules in a library, a console app on top, tests beside it, and Arc 4 is finished. Next: **L20, Dependency injection & configuration**, the way nearly every real .NET program is put together.
