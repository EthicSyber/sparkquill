---
title: "L18: Tests"
group: "Arc 4: Robustness"
summary: xUnit, Arrange-Act-Assert, testing the combat math.
labs: [pocket-quest-robustness]
---
## Why

How do you know that a dead hero can't be healed? You'd have to die, open the bag, and try a potion. How do you know that version 1 saves still load? You'd have to keep one around, and remember to try it. After every change. Nobody does.

A **test** is a small program that checks one thing about your code and says yes or no. You write it once. Then you have a few dozen of them, they all run in a second or two, and you can change anything and know right away what broke.

There's one problem to solve first. The game is full of dice, and you can't check an answer that's different each time.

## Pseudocode

- Characters no longer reach for `Random.Shared` themselves. They're **given** their dice, and use `Random.Shared` if they get none.
- A second project, `PocketQuest.Tests`, uses the game's classes.
- `LoadedDice` always roll the same.
- Tests for combat, the dungeon and saved games.

## Walkthrough

This lesson starts from the end of L17.

### Step 1: Give the characters their dice

In `Character.cs`, a property, and one more constructor parameter:

```csharp
// Where this character's luck comes from. Tests hand in dice that always roll the same.
protected Random Dice { get; }
```

```csharp
protected Character(int maxHp, Random? dice)
{
    ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maxHp);
    MaxHp = maxHp;
    Hp = maxHp;
    Dice = dice ?? Random.Shared;
}
```

In `Hero.cs`, the constructor passes them on, and `RollAttack` uses them:

```csharp
public Hero(string name, int maxHp, Random? dice = null) : base(maxHp, dice)
{
    Name = name;
}
```

```csharp
public override int RollAttack()
{
    bool crit = Dice.Chance(CritChance);
    return crit ? Attack * 2 : Attack;
}
```

`Random? dice = null` means that `new Hero("Ari", maxHp: 40)` still works everywhere.

`Enemy.cs` has more of them. The constructor and both `Spawn` methods get the dice:

```csharp
private Enemy(EnemyKind kind, EnemyStats stats, bool isElite, Random? dice) : base(stats.MaxHp, dice)
{
    Kind = kind;
    Stats = stats;
    IsElite = isElite;
    GoldReward = Dice.Next(stats.MinGold, stats.MaxGold + 1);    // Next never returns its second number
    Loot = RollLoot(kind);
}
```

```csharp
public static Enemy Spawn(EnemyKind kind, bool elite = false, Random? dice = null)
{
    EnemyStats stats = StatsFor(kind);
    if (elite)
        stats = stats with { MaxHp = stats.MaxHp * EliteHpMultiplier, Attack = stats.Attack + EliteAttackBonus };
    return new(kind, stats, elite, dice);
}
```

```csharp
public static Enemy SpawnRandom(Random? dice = null)
{
    dice ??= Random.Shared;
    double roll = dice.NextDouble();
    EnemyKind kind = roll switch
    {
        < 0.50 => EnemyKind.Slime,
        < 0.80 => EnemyKind.Goblin,
        < 0.95 => EnemyKind.Skeleton,
        _      => EnemyKind.Dragon
    };
    bool elite = dice.Chance(EliteChance);
    return Spawn(kind, elite, dice);
}
```

`RollLoot` isn't `static` any more, and uses `IsElite` and `Dice`:

```csharp
private Weapon? RollLoot(EnemyKind kind)
{
    Weapon? drop = kind switch
    {
        EnemyKind.Goblin   => new Weapon("Rusty Dagger", 2),
        EnemyKind.Skeleton => new Weapon("Bone Sword", 4),
        EnemyKind.Dragon   => new Weapon("Dragon Fang", 10),
        _ => null
    };
    return IsElite || Dice.Chance(LootChance) ? drop : null;
}
```

In `RollAttack` and `RollEffect`, write `Dice` where it says `Random.Shared`. In `Depths.cs`, pass the dice you already have: `Enemy.Spawn(kind, elite, random)`.

> [!NOTE]
> Type the `GoldReward` line exactly as you had it before: `Dice.Next(stats.MinGold, stats.MaxGold)`, without the `+ 1`. You're about to find out why it's there.

### Step 2: The test project

Tests live in a project of their own, next to the game's folder:

```bash
cd ..
dotnet new xunit -n PocketQuest.Tests
dotnet add PocketQuest.Tests reference PocketQuest
```

```text
PocketQuest/          the game
PocketQuest.Tests/    the tests
```

**xUnit** is the test library. Delete the example, `UnitTest1.cs`.

### Step 3: `LoadedDice.cs`

```csharp
namespace PocketQuest.Tests;

// Dice that always roll the same. 0 is the lowest roll there is, and 0.999 nearly the highest.
public sealed class LoadedDice(double roll) : Random
{
    public override double NextDouble() => roll;
    public override int Next(int minValue, int maxValue) => minValue + (int)((maxValue - minValue) * roll);
}
```

It's a `Random`, so it fits everywhere a `Random` is asked for. `Random` lets you override its methods, and `Chance` from L10 calls `NextDouble` inside.

### Step 4: `CombatTests.cs`

```csharp
namespace PocketQuest.Tests;

public class CombatTests
{
    // A crit happens when the roll is BELOW the chance. So 0 always crits, and 0.999 never does.
    private static readonly Random AlwaysCrit = new LoadedDice(0);
    private static readonly Random NeverCrit = new LoadedDice(0.999);

    [Fact]
    public void Strike_takes_the_attack_off_the_enemys_hp()
    {
        // Arrange
        var hero = new Hero("Ari", maxHp: 40, NeverCrit);
        Enemy slime = Enemy.Spawn(EnemyKind.Slime, dice: NeverCrit);

        // Act
        hero.Strike(slime);

        // Assert
        Assert.Equal(4, slime.Hp);
    }

    [Fact]
    public void A_critical_hit_does_double_damage()
    {
        var hero = new Hero("Ari", maxHp: 40, AlwaysCrit);

        Assert.Equal(12, hero.RollAttack());
    }

    [Theory]
    [InlineData(30, 10)]
    [InlineData(39, 1)]
    [InlineData(40, 0)]
    [InlineData(500, 0)]
    public void Hp_never_goes_below_zero(int damage, int hpLeft)
    {
        var hero = new Hero("Ari", maxHp: 40);

        hero.TakeDamage(damage);

        Assert.Equal(hpLeft, hero.Hp);
    }

    [Fact]
    public void Nobody_dies_twice()
    {
        var hero = new Hero("Ari", maxHp: 40);
        int deaths = 0;
        hero.Died += () => deaths++;

        hero.TakeDamage(40);
        hero.TakeDamage(40);

        Assert.Equal(1, deaths);
    }

    [Fact]
    public void The_dead_cant_be_healed()
    {
        var hero = new Hero("Ari", maxHp: 40);
        hero.TakeDamage(40);

        Assert.Throws<InvalidOperationException>(() => hero.Heal(10));
    }

    [Theory]
    [InlineData(EnemyKind.Slime)]
    [InlineData(EnemyKind.Goblin)]
    [InlineData(EnemyKind.Skeleton)]
    [InlineData(EnemyKind.Dragon)]
    public void The_best_roll_gives_the_most_gold(EnemyKind kind)
    {
        Enemy enemy = Enemy.Spawn(kind, dice: new LoadedDice(0.999));

        Assert.Equal(Enemy.StatsFor(kind).MaxGold, enemy.GoldReward);
    }
}
```

### Step 5: `DungeonTests.cs` and `SaveFileTests.cs`

```csharp
namespace PocketQuest.Tests;

public class DungeonTests
{
    [Fact]
    public void A_wrong_symbol_is_reported_with_its_place()
    {
        var ex = Assert.Throws<MapException>(() => MapReader.Build(["@.", ".x"]));

        Assert.Equal((2, 2), (ex.Line, ex.Column));
    }

    [Fact]
    public void A_locked_door_keeps_you_out()
    {
        Dungeon dungeon = MapReader.Build(["@K"]);

        MoveResult result = dungeon.Move(Direction.East, hasKey: _ => false);

        Assert.True(result is Locked { Key: "throne" });
        Assert.Equal((0, 0), dungeon.Position);
    }

    [Fact]
    public void The_right_key_opens_it()
    {
        Dungeon dungeon = MapReader.Build(["@K"]);

        dungeon.Move(Direction.East, hasKey: name => name == "throne");

        Assert.Equal((1, 0), dungeon.Position);
    }
}
```

```csharp
namespace PocketQuest.Tests;

// xUnit makes a new object of this class for every test. So the constructor runs before each one,
// and Dispose after it.
public sealed class SaveFileTests : IDisposable
{
    private readonly string _folder = Directory.CreateTempSubdirectory("pocketquest-").FullName;
    private string SavePath => Path.Combine(_folder, "save.json");

    public void Dispose() => Directory.Delete(_folder, recursive: true);

    private static SaveGame GameOf(Hero hero) =>
        new(SaveGame.CurrentVersion, DateTimeOffset.UnixEpoch, hero.Save(), new Place(0, 0), [], []);

    [Fact]
    public async Task A_hero_comes_back_the_way_they_were_saved()
    {
        var hero = new Hero("Ari", maxHp: 40);
        hero.TryCarry(new Weapon("Iron Axe", 5));
        hero.TryCarry(new Potion(10));
        hero.AddGold(75);
        hero.TakeDamage(13);

        await SaveFile.WriteAsync(SavePath, GameOf(hero));
        SaveGame? game = SaveFile.Read(SavePath);

        Assert.NotNull(game);
        Hero loaded = Hero.Restore(game.Hero);
        Assert.Equal(27, loaded.Hp);
        Assert.Equal(75, loaded.Gold);
        Assert.Equal(new Weapon("Iron Axe", 5), loaded.EquippedWeapon);
        Assert.Equal([new Potion(10)], loaded.Bag);
    }

    [Fact]
    public void No_file_means_no_saved_game() => Assert.Null(SaveFile.Read(SavePath));

    [Theory]
    [InlineData("")]
    [InlineData("""{ "Version": 2, "Hero": """)]
    [InlineData("""{ "Version": 2 }""")]
    public void A_damaged_file_gives_a_SaveException(string json)
    {
        File.WriteAllText(SavePath, json);

        Assert.Throws<SaveException>(() => SaveFile.Read(SavePath));
    }

    [Fact]
    public void A_version_1_file_still_loads()
    {
        File.WriteAllText(SavePath, """
            {
              "Version": 1, "SavedAt": "2026-12-01T18:00:00+00:00",
              "Hero": { "Name": "Ari", "MaxHp": 40, "Hp": 12, "Gold": 7, "EquippedWeapon": null, "Bag": [], "Weapons": [], "Keys": [] },
              "Position": { "X": 0, "Y": 0 }, "Rooms": [], "Kills": []
            }
            """);

        Assert.Equal(12, SaveFile.Read(SavePath)?.Hero.Hp);
    }
}
```

### Step 6: Run them

```bash
dotnet test PocketQuest.Tests
```

```text
  Failed PocketQuest.Tests.CombatTests.The_best_roll_gives_the_most_gold(kind: Slime) [3 ms]
  Error Message:
   Assert.Equal() Failure: Values differ
Expected: 10
Actual:   9
...
Failed!  - Failed:     4, Passed:    17, Skipped:     0, Total:    21, Duration: 89 ms - PocketQuest.Tests.dll (net11.0)
```

That's not a mistake in the test. It's a real bug. In L2 you learned that `Next(5, 10)` stops at 9. Then in L4 those numbers got names, and one of them was `MaxGold`. A slime with a `MaxGold` of 10 has never paid 10, and you'd never have noticed by playing. The test noticed because it checks what the name *promises*.

Fix it in `Enemy`'s constructor:

```csharp
GoldReward = Dice.Next(stats.MinGold, stats.MaxGold + 1);    // Next never returns its second number
```

```text
Passed!  - Failed:     0, Passed:    21, Skipped:     0, Total:    21, Duration: 89 ms - PocketQuest.Tests.dll (net11.0)
```

You may also see a line about `VSTEST_ARTIFACTS_DIRECTORY`. It's about where the tool keeps its temporary files, and does no harm.

### Step 7: Check that the tests can fail

A test that can't fail is worth nothing. In `Character.TakeDamage`, take out the `Math.Max`:

```csharp
Hp = Hp - amount;
```

```text
  Failed PocketQuest.Tests.CombatTests.Hp_never_goes_below_zero(damage: 500, hpLeft: 0) [< 1 ms]
  Error Message:
   Assert.Equal() Failure: Values differ
Expected: 0
Actual:   -460
```

One test failed, and its name tells you what you broke. Put the `Math.Max` back.

## How it works

### Three parts

Nearly every test has the same shape, called **Arrange, Act, Assert**:

1. **Arrange**: make the objects you need.
2. **Act**: do the one thing you're testing.
3. **Assert**: compare the result with what it should be.

The first test has the comments. Once you see the shape, blank lines are enough.

Name a test after the **rule** it checks, not after the method. `The_dead_cant_be_healed` is useful when it fails. `HealTest2` isn't.

### `Fact` and `Theory`

A `[Fact]` is one test. A `[Theory]` runs once for each `[InlineData]` line, with those values as arguments, and each run passes or fails on its own. That's how 13 methods gave 21 tests.

Choose values where something changes. For *HP never goes below zero*, those are 39 (one left), 40 (exactly dead) and 500 (far too much). The gold bug was at an edge as well. Most bugs are.

### Being given what you need

The change to `Character` is small, and it's the most important one here. Before, a hero *fetched* luck from a place you couldn't get at. Now luck comes in through the constructor. The game leaves it out and gets the real thing, and a test hands in something it controls. This is called **dependency injection**, and L20 is about doing it for a whole program.

There are two ways to control luck:

- **Loaded dice**, when you want a certain thing to happen. *What if it's a critical hit?*
- **A seed**, `new Random(42)`, when you want a long, realistic run that's the same every time.

### Each test starts clean

xUnit makes a **new object** of the test class for each test. Fields are fresh, so no test can depend on what another left behind. Test classes also run **at the same time** as each other.

So a test must never use something shared, like the real save file. `SaveFileTests` makes its own temporary folder in a field, and `Dispose` deletes it afterwards, even if the test failed. That's also why `SaveFile` gets the path as an argument: if it always used `DefaultPath`, the tests would delete your game.

> [!PITFALL]
> **Two records with lists in them aren't equal, even with the same contents.** A record compares its parts, and a `List` only equals itself. `Assert.Equal(hero.Save(), hero.Save())` fails, with two lines in the message that look exactly the same. Compare the parts you care about, as the save test does, or use `Assert.Equivalent`, which looks inside.

### What to test

Test the rules: the combat math, what a wrong map does, what an old save does. Test every bug you find **before** you fix it, so it can't come back.

`Battle` and `Menus` have no tests, because they read from the keyboard and write to the screen. The less they decide themselves, the less that matters. In the next lesson, you'll draw that line properly.

> [!INTERVIEW]
> "How do you test code that uses random numbers, or the current time?" Don't let the code fetch them. Pass them in, and give the test a fixed version. For time, .NET has `TimeProvider` for exactly this. And "What makes a good unit test?" It checks one rule, it's fast, it gives the same answer each time, and its name says what broke.

> [!CHALLENGE]
> 1. Test the poison: a slime with the lowest roll leaves it, it hurts three times, and then it's gone.
> 2. Test that the same seed gives the same twenty enemies.
> 3. Think about it: a colleague tests critical hits by attacking 1,000 times with `Random.Shared` and checking that 80 to 120 of them were critical. What's wrong with that?

> [!CHECK]
> - What are the three parts of a test?
> - When would you use a `Theory`?
> - Why does `SaveFileTests` make a temporary folder?
> - You find a bug. What do you write first?

## Solution: poison and seeds

Try the challenge before reading this.

**1 and 2.**

```csharp
namespace PocketQuest.Tests;

public class EffectTests
{
    [Fact]
    public void A_low_roll_from_a_slime_poisons()
    {
        Enemy slime = Enemy.Spawn(EnemyKind.Slime, dice: new LoadedDice(0));

        Assert.Equal(new StatusEffect("Poison", 2, 3), slime.RollEffect());
    }

    [Fact]
    public void Poison_hurts_three_times_and_wears_off()
    {
        var hero = new Hero("Ari", maxHp: 40);
        hero.Effects.Add(new StatusEffect("Poison", 2, 3));

        for (int turn = 0; turn < 5; turn++)
            hero.Effects.Tick(hero);

        Assert.Equal(34, hero.Hp);
        Assert.False(hero.Effects.Any);
    }

    [Fact]
    public void The_same_seed_gives_the_same_enemies()
    {
        List<string> first = Meet(20, new Random(42));
        List<string> second = Meet(20, new Random(42));

        Assert.Equal(first, second);
    }

    private static List<string> Meet(int count, Random dice)
    {
        List<string> met = [];
        for (int i = 0; i < count; i++)
            met.Add(Enemy.SpawnRandom(dice).Describe());
        return met;
    }
}
```

The loop runs five turns, not three. If the poison didn't stop, the HP would be 30, and the test would catch it.

**3.** On average 100 are critical, but not always. By plain luck, it's outside 80 to 120 about once in thirty runs. A test that sometimes fails for no reason is called **flaky**, and it's worse than none: people learn to press "run again", and one day they do that to a real bug. Two tests with loaded dice check the same thing for certain.

## Checkpoint

L18 done: 21 tests, one real bug found and fixed, and a hero whose luck you control. Practise the last four lessons in the lab [Pocket Quest: errors, saves and async](/labs/pocket-quest-robustness). Next: **L19, Real project structure**, where the game's rules move out of the console app.
