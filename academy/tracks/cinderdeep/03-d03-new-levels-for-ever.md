---
title: "D3: New levels for ever"
group: "Part 2: Levels from dice"
summary: Rooms and corridors from random numbers, dice that give the same level for the same seed, and a test that walks through 10,000 levels.
---
## Why

You've played the one level often enough to do it with your eyes closed. The game should make its own, a new one every time, five of them on top of each other.

Random levels bring two new problems:

- **Can it be finished?** A level where the lift is behind solid wall isn't hard. It's broken.
- **Can you get it back?** If a friend says "the game crashed on level 3", you need *that* level 3.

## First, the obvious way

Make each tile a wall with some chance, and put the lift in the far corner. How often can you get there? Here's a scratch program that tries 1,000 levels for each chance:

```csharp
foreach (int wallPercent in new[] { 20, 30, 40, 45 })
{
    int finishable = 0;
    for (ulong seed = 0; seed < 1_000; seed++)
    {
        var dice = new Dice(seed);
        var level = new Level(60, 18);
        foreach (Point at in level.Points())
            if (!dice.Chance(wallPercent)) level[at] = Tile.Floor;
        Point start = new(1, 1), lift = new(58, 16);
        level[start] = Tile.Floor;
        level[lift] = Tile.Lift;
        if (CanReach(level, start, lift)) finishable++;
    }
    Console.WriteLine($"{wallPercent}% walls: {finishable / 10.0:0.0}% of the levels can be finished");
}
```

```text
20% walls: 96.8% of the levels can be finished
30% walls: 64.1% of the levels can be finished
40% walls: 2.5% of the levels can be finished
45% walls: 0.0% of the levels can be finished
```

With few walls it's an empty hall, and still broken 3 times in 100. With enough walls to be interesting, hardly any level works.

So don't make noise and hope. **Build it so that it can't be broken**: place rooms, and join each room to the one before it with a corridor. Then every room can be reached, always.

## Pseudocode

- `Dice` give random numbers. The same seed gives the same numbers.
- Place two rooms, one in each half. Then try 60 more, and keep each one that doesn't touch another room.
- Dig an L-shaped corridor from each room to the one before it.
- Start in the first room. The lift goes in the room furthest away, or the core on the last level.
- Put drones on free floor, never in the first room.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/Dice.cs`

```csharp
namespace Cinderdeep.Core;

// Random numbers that are the same everywhere, for ever, for the same seed (the SplitMix64 algorithm).
// Not for passwords or keys: anyone who sees a few numbers can work out the rest.
public sealed class Dice(ulong seed)
{
    private ulong _state = seed;

    public ulong Next()
    {
        unchecked    // the multiplications are meant to overflow
        {
            _state += 0x9E3779B97F4A7C15;
            ulong mixed = _state;
            mixed = (mixed ^ (mixed >> 30)) * 0xBF58476D1CE4E5B9;
            mixed = (mixed ^ (mixed >> 27)) * 0x94D049BB133111EB;
            return mixed ^ (mixed >> 31);
        }
    }

    // From 0 up to, but not including, limit.
    public int Below(int limit)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(limit);
        return (int)Math.BigMul(Next(), (ulong)limit, out _);    // the top half of the product
    }

    // From low to high, both included.
    public int Between(int low, int high) => low + Below(high - low + 1);

    public bool Chance(int percent) => Below(100) < percent;

    public T Pick<T>(IReadOnlyList<T> options) => options[Below(options.Count)];
}
```

### Step 2: `Room.cs` and `LevelPlan.cs`

```csharp
namespace Cinderdeep.Core;

// A rectangle of floor. Left and Top are its first column and row, without the walls.
public readonly record struct Room(int Left, int Top, int Width, int Height)
{
    public Point Centre => new(Left + Width / 2, Top + Height / 2);

    // True if there wouldn't be at least one wall between them.
    public bool Touches(Room other) =>
        Left <= other.Left + other.Width && other.Left <= Left + Width &&
        Top <= other.Top + other.Height && other.Top <= Top + Height;

    public IEnumerable<Point> Points()
    {
        for (int y = Top; y < Top + Height; y++)
            for (int x = Left; x < Left + Width; x++)
                yield return new Point(x, y);
    }
}
```

```csharp
namespace Cinderdeep.Core;

// A level that's ready to play: the map, and where everyone starts.
public sealed record LevelPlan(Level Level, Point Start, IReadOnlyList<Point> Drones)
{
    // @ is the probe and d is a drone.
    public static LevelPlan Parse(string picture)
    {
        (Level level, ILookup<char, Point> marks) = Level.Parse(picture);
        return new LevelPlan(level, marks['@'].Single(), [.. marks['d']]);
    }
}
```

### Step 3: the core of the data centre

In `Level.cs`, add `Core` to the enum, and `*` to both switches:

```csharp
public enum Tile { Wall, Floor, Lift, Core }
```

```csharp
Tile.Core => '*',
```

```csharp
'*' => Tile.Core,
```

If you forget one, the round-trip test from D1 tells you.

### Step 4: `src/Cinderdeep.Core/LevelGenerator.cs`

```csharp
namespace Cinderdeep.Core;

public static class LevelGenerator
{
    public const int Width = 60, Height = 18;
    public const int LastDepth = 5;
    private const int Attempts = 60;

    public static LevelPlan Create(int depth, Dice dice)
    {
        var level = new Level(Width, Height);
        List<Room> rooms = PlaceRooms(dice);
        foreach (Room room in rooms)
            foreach (Point at in room.Points()) level[at] = Tile.Floor;

        // Joining each room to the one before it means every room can be reached from every other.
        for (int i = 1; i < rooms.Count; i++) Dig(level, rooms[i - 1].Centre, rooms[i].Centre, dice);

        Point start = rooms[0].Centre;
        Room goal = rooms.Skip(1).MaxBy(room => room.Centre.StepsTo(start));
        level[goal.Centre] = depth == LastDepth ? Tile.Core : Tile.Lift;

        List<Point> free = rooms.Skip(1).SelectMany(room => room.Points()).Where(at => level[at] == Tile.Floor).ToList();
        var drones = new HashSet<Point>();
        while (drones.Count < depth + 2) drones.Add(dice.Pick(free));
        return new LevelPlan(level, start, [.. drones]);
    }

    private static List<Room> PlaceRooms(Dice dice)
    {
        // The first two always fit: one in each half. So there's always a start and a goal.
        List<Room> rooms = [RandomRoom(dice, 1, Width / 2 - 1), RandomRoom(dice, Width / 2 + 1, Width - 1)];
        for (int attempt = 0; attempt < Attempts; attempt++)
        {
            Room room = RandomRoom(dice, 1, Width - 1);
            if (!rooms.Any(room.Touches)) rooms.Add(room);
        }
        return rooms;
    }

    // Somewhere between the columns left and right. Right isn't included.
    private static Room RandomRoom(Dice dice, int left, int right)
    {
        int width = dice.Between(4, 11), height = dice.Between(3, 5);
        return new Room(dice.Between(left, right - width), dice.Between(1, Height - 1 - height), width, height);
    }

    // An L-shaped corridor.
    private static void Dig(Level level, Point from, Point to, Dice dice)
    {
        Point corner = dice.Chance(50) ? new Point(to.X, from.Y) : new Point(from.X, to.Y);
        DigStraight(level, from, corner);
        DigStraight(level, corner, to);
    }

    private static void DigStraight(Level level, Point from, Point to)
    {
        Point step = new(Math.Sign(to.X - from.X), Math.Sign(to.Y - from.Y));
        for (Point at = from; ; at += step)
        {
            level[at] = Tile.Floor;
            if (at == to) return;
        }
    }
}
```

### Step 5: `Game.cs` goes down

The game now makes its levels. The fields and constructors change:

```csharp
private const int LiftRecharge = 5;

private readonly Dice _dice;
private readonly List<Drone> _drones = [];
private readonly List<string> _news = [];

public Game(ulong seed)
{
    _dice = new Dice(seed);
    Enter(LevelGenerator.Create(Depth, _dice));
}

// Starts on a level of your own. The levels below it still come from the dice.
public Game(LevelPlan plan, ulong seed = 0)
{
    _dice = new Dice(seed);
    Enter(plan);
}

public Level Level { get; private set; }
public int Depth { get; private set; } = 1;
public Point Probe { get; private set; }
public int Charge { get; private set; } = FullCharge;    // health and battery in one
public int Turn { get; private set; }
public GameStatus Status { get; private set; }
public IReadOnlyList<Drone> Drones => _drones;
public IReadOnlyList<string> News => _news;              // what happened in the last turn

// meaning: MemberNotNull = after this method, Level is certain to have a value.
[MemberNotNull(nameof(Level))]
private void Enter(LevelPlan plan)
{
    if (!plan.Level.IsOpen(plan.Start)) throw new ArgumentException($"The probe can't start inside a wall, at {plan.Start}.", nameof(plan));
    Level = plan.Level;
    Probe = plan.Start;
    _drones.Clear();
    _drones.AddRange(plan.Drones.Select(at => new Drone(at)));
}
```

Put `using System.Diagnostics.CodeAnalysis;` at the top of the file. In `Step`, the `if` about the lift becomes:

```csharp
switch (Level[Probe])
{
    case Tile.Core:
        Status = GameStatus.Escaped;
        _news.Add("You have the core. The winch pulls you out.");
        return true;
    case Tile.Lift:
        Depth++;
        Enter(LevelGenerator.Create(Depth, _dice));
        Charge = Math.Min(FullCharge, Charge + LiftRecharge);
        _news.Add($"The lift goes down to level {Depth}. Its socket still has some power.");
        return true;
}
```

### Step 6: a seed on the command line

In `Program.cs`, the map goes. This comes in its place:

```csharp
ulong seed = (ulong)Random.Shared.Next();
if (args.Length > 0 && !ulong.TryParse(args[0], out seed))
{
    Console.Error.WriteLine($"'{args[0]}' isn't a seed. Give a whole number, such as 42, or nothing for a random one.");
    return 2;
}
var game = new Game(seed);
```

and the end tells you how to come back:

```csharp
Console.WriteLine(game.Status switch
{
    GameStatus.Escaped => $"You got the core out in {game.Turn} turns, with {game.Charge} charge left.",
    GameStatus.Destroyed => $"The probe went dark on level {game.Depth}, after {game.Turn} turns.",
    _ => $"You left level {game.Depth} after {game.Turn} turns.",
});
Console.WriteLine($"To play the same levels again: dotnet run --project src/Cinderdeep {seed}");
return 0;
```

In `Screen.cs`, show the level next to the turn: `Level {game.Depth}   Turn {game.Turn}`.

```bash
dotnet run --project src/Cinderdeep 42
```

```text
############################################################
############################################.........#######
############################################.........#######
###################..................................#######
###################........###.###........##.........#.....#
######....................................############.....#
######....@....###.........###.###........#...d#######.....#
######.........###.........###.#######.####....#######.....#
########.#.#######.###########.........................#####
######.....#######.###########.#######.####...d#######.#####
######.....#######.###########.#####....##############.#####
######.......................................#######....####
######.......................................#######....####
##############........#####......###....#.d..#######..>.####
###########################......###....############....####
###########################......###########################
###########################......###########################
############################################################

Charge [====================] 20/20   Level 1   Turn 0
```

Your seed 42 gives this level too, on any computer.

### Step 7: tests

`Reaching_the_lift_wins...` no longer holds: now the core wins, and the lift goes down. In `GameTests.cs`, `Start` becomes one line, and the last test makes way for two new ones:

```csharp
private static Game Start(string picture) => new(LevelPlan.Parse(picture));
```

```csharp
[Fact]
public void Taking_the_core_wins_before_the_drones_can_answer()
{
    Game game = Start("@*d");

    game.Step(Command.East);

    Assert.Equal(GameStatus.Escaped, game.Status);
    Assert.Equal(Game.FullCharge, game.Charge);
}

[Fact]
public void The_lift_goes_one_level_down_and_recharges_a_little()
{
    Game game = Start("""
        #>#
        d@#
        """);
    for (int turn = 0; turn < 4; turn++) game.Step(Command.Wait);
    Assert.Equal(12, game.Charge);

    game.Step(Command.North);

    Assert.Equal(2, game.Depth);
    Assert.Equal(17, game.Charge);
    Assert.Equal(GameStatus.Playing, game.Status);
}
```

Then two new files, `DiceTests.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class DiceTests
{
    // Known numbers, published with the algorithm. If these change, every seed and every saved game breaks.
    [Fact]
    public void The_numbers_never_change()
    {
        var dice = new Dice(1234567);

        Assert.Equal(6457827717110365317UL, dice.Next());
        Assert.Equal(3203168211198807973UL, dice.Next());
        Assert.Equal(9817491932198370423UL, dice.Next());
    }

    [Fact]
    public void Every_side_comes_up_about_as_often()
    {
        var dice = new Dice(1);
        int[] counts = new int[6];

        for (int roll = 0; roll < 60_000; roll++) counts[dice.Below(6)]++;

        Assert.All(counts, count => Assert.InRange(count, 9_600, 10_400));
    }

    [Fact]
    public void Between_includes_both_ends()
    {
        var dice = new Dice(7);
        HashSet<int> seen = [.. Enumerable.Range(0, 200).Select(_ => dice.Between(3, 5))];

        Assert.Equal([3, 4, 5], seen.Order());
    }
}
```

and `LevelGeneratorTests.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class LevelGeneratorTests
{
    // Every tile you can walk to from start.
    private static HashSet<Point> Reachable(Level level, Point start)
    {
        var seen = new HashSet<Point> { start };
        var waiting = new Queue<Point>([start]);
        while (waiting.TryDequeue(out Point at))
        {
            foreach (Point next in Point.Directions.Select(step => at + step))
                if (level.IsOpen(next) && seen.Add(next)) waiting.Enqueue(next);
        }
        return seen;
    }

    [Fact]
    public void Every_open_tile_can_be_reached()
    {
        for (ulong seed = 0; seed < 10_000; seed++)
        {
            int depth = (int)(seed % LevelGenerator.LastDepth) + 1;
            LevelPlan plan = LevelGenerator.Create(depth, new Dice(seed));

            HashSet<Point> reachable = Reachable(plan.Level, plan.Start);

            Assert.True(plan.Level.Points().Where(plan.Level.IsOpen).All(reachable.Contains), $"seed {seed} has a closed-off part");
            Tile goal = depth == LevelGenerator.LastDepth ? Tile.Core : Tile.Lift;
            Assert.Single(plan.Level.Points(), at => plan.Level[at] == goal);
            Assert.All(plan.Drones, drone => Assert.Equal(Tile.Floor, plan.Level[drone]));
            Assert.DoesNotContain(plan.Start, plan.Drones);
        }
    }

    [Fact]
    public void The_edge_of_the_map_is_always_wall()
    {
        for (ulong seed = 0; seed < 1_000; seed++)
        {
            Level level = LevelGenerator.Create(1, new Dice(seed)).Level;
            Assert.All(level.Points().Where(at => at.X == 0 || at.Y == 0 || at.X == level.Width - 1 || at.Y == level.Height - 1),
                at => Assert.Equal(Tile.Wall, level[at]));
        }
    }

    [Fact]
    public void The_same_seed_gives_the_same_level()
    {
        LevelPlan first = LevelGenerator.Create(3, new Dice(42)), second = LevelGenerator.Create(3, new Dice(42));

        Assert.Equal(first.Level.ToString(), second.Level.ToString());
        Assert.Equal(first.Drones, second.Drones);
        Assert.NotEqual(first.Level.ToString(), LevelGenerator.Create(3, new Dice(43)).Level.ToString());
    }
}
```

```text
Passed!  - Failed:     0, Passed:    21, Skipped:     0, Total:    21, Duration: 2 s
```

## How it works

### Dice with a memory

Random numbers in a program aren't random. `Dice` keeps one number, `_state`. Each roll adds a constant to it and stirs the result until it looks like noise. Start from the same number and you get the same noise. The starting number is the **seed**.

.NET has `new Random(42)`, which works the same way. But Microsoft's documentation says the numbers it gives for a seed may change in a new version of .NET. For most programs that's fine. Here it would change every level, and in D8 it would break every saved game. Ten lines of our own can't change behind our back. `The_numbers_never_change` checks them against the numbers published for this algorithm.

> [!WARNING]
> Neither `Dice` nor `Random` may be used for passwords, keys or tokens. Someone who sees a few numbers can calculate the next ones. For secrets use `RandomNumberGenerator`, in `System.Security.Cryptography`.

### From a huge number to a small one

`Next` gives a number between 0 and about 18 quintillion. To get 0 to 5, most people write `Next() % 6`. `Below` multiplies instead: number × 6, then keeps only the top half of the 128-bit product. Think of the huge number as a fraction between 0 and 1. Six times that fraction, rounded down, is 0 to 5. It's quicker than dividing, and it uses the best-stirred bits.

### One set of dice, in one order

Every random choice takes the next number, so **the order is part of the result**. If you swap two lines in `LevelGenerator`, every seed gives a different level. That's not a bug, but after you've given the game to others, it means that seed 42 isn't their seed 42 any more.

> [!PITFALL]
> **Never let the order of a `HashSet` or `Dictionary` decide something random.** `drones` is a `HashSet<Point>`, and its order isn't promised. Here the positions are chosen before it matters, but if you rolled a kind for each drone while looping over the set, a new version of .NET could change your levels. When order matters, use a `List`.

### Proof, and a proof of the proof

"Each room is joined to the one before it, so everything is connected" is an argument. The test checks it on 10,000 levels, with a **flood fill**: start at the probe, and colour every open tile you can walk to. If any open tile stays uncoloured, the test fails and names the seed.

Why test what you've already argued? Try it: change `rooms[i - 1]` to `rooms[i / 2]`. Still connected, and the test agrees. Change `i = 1` to `i = 2`. That looks harmless, and the test stops at once: `seed 3 has a closed-off part`.

> [!CHALLENGE]
> 1. Big rooms are boring. In rooms at least 7 wide and 5 high, put a pillar one step in from each corner. Which test must still pass, and why does it?
> 2. Why are the first two rooms placed separately, one in each half?

> [!CHECK]
> - What does a seed decide?
> - Why doesn't the game use `new Random(seed)`?
> - What does the flood fill test prove, and what does it not?
> - Why is making the level correct better than making levels until one is correct?

## Solution: pillars

Try the challenge before reading this.

**1.** In `Create`, after the loop that makes the floors and before the corridors:

```csharp
foreach (Room room in rooms.Where(room => room.Width >= 7 && room.Height >= 5))
{
    int right = room.Left + room.Width - 2, bottom = room.Top + room.Height - 2;
    foreach (int x in new[] { room.Left + 1, right })
        foreach (int y in new[] { room.Top + 1, bottom }) level[new Point(x, y)] = Tile.Wall;
}
```

```text
###################..................................#######
###################.#....#.###.###........##.........#.....#
######....................................############.....#
######....@....###..#....#.###.###........#....#######.....#
######.........###.........###.#######.####d...#######.....#
```

`Every_open_tile_can_be_reached` still passes: there's floor all the way round each pillar, so you can always walk past it. And because the corridors are dug afterwards, a corridor cuts through a pillar instead of being blocked by it. Do it after the corridors and you'd have to think much harder.

**2.** The generator needs a start and a goal. If only one room fitted, `MaxBy` would have nothing to choose from. Random placing *almost* always gives two rooms, and "almost" would be a crash that nobody can explain. With one room in each half, the case can't happen.

## Checkpoint

D3 done: five levels from one number, every one of them can be finished, and any of them can be made again. Next: **D4, What you can see**, because a map that shows every drone has no surprises.
