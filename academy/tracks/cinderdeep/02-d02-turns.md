---
title: "D2: Turns, and something that hunts you"
group: "Part 1: A place to be"
summary: One method that plays one turn, drones that come closer and shock, and tests written as pictures.
---
## Why

A maze without danger is a walk. This lesson adds drones, and with them the rule at the heart of every turn-based game: **you do one thing, then everyone else does one thing**.

The rules will live in one method, `Step`. It gets a command and plays one turn. It doesn't know which key you pressed, or that there are keys at all. A test can call it, and later so can a saved game, a replay and a bot.

## Pseudocode

- A `Command` is wait, north, south, west or east.
- `Step(command)`:
  - Do what the command says. Moving into a drone rams it. Moving into a wall isn't possible: no time passes.
  - If the probe is on the lift, it has escaped.
  - Otherwise each drone does one thing: next to you, it shocks. Within 8 steps, it comes closer. Otherwise it waits.
- The probe has 20 charge. A shock takes 2. At 0, it's over.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/Drone.cs`

```csharp
namespace Cinderdeep.Core;

// A security drone. Nobody told it that the data centre burned down.
public sealed class Drone(Point position)
{
    public const int Damage = 2;

    public Point Position { get; internal set; } = position;
    public int Armour { get; internal set; } = 2;
    public bool IsDestroyed => Armour <= 0;
}
```

`internal set` means that only the core can move or damage a drone. The program that draws can look, but not touch.

### Step 2: `src/Cinderdeep.Core/Game.cs`

```csharp
namespace Cinderdeep.Core;

public enum Command { Wait, North, South, West, East }

public enum GameStatus { Playing, Escaped, Destroyed }

// The rules of Cinderdeep. It knows nothing about keys, colours or windows.
public sealed class Game
{
    public const int FullCharge = 20;
    private const int DroneSight = 8;

    private readonly List<Drone> _drones;
    private readonly List<string> _news = [];

    public Game(Level level, Point start, IEnumerable<Point> drones)
    {
        if (!level.IsOpen(start)) throw new ArgumentException($"The probe can't start inside a wall, at {start}.", nameof(start));
        Level = level;
        Probe = start;
        _drones = drones.Select(at => new Drone(at)).ToList();
    }

    public Level Level { get; }
    public Point Probe { get; private set; }
    public int Charge { get; private set; } = FullCharge;    // health and battery in one
    public int Turn { get; private set; }
    public GameStatus Status { get; private set; }
    public IReadOnlyList<Drone> Drones => _drones;
    public IReadOnlyList<string> News => _news;              // what happened in the last turn

    // Does one thing, then lets every drone do one thing.
    // Returns false if it wasn't possible: then no time passes.
    public bool Step(Command command)
    {
        if (Status != GameStatus.Playing) return false;
        _news.Clear();
        if (!Act(command)) return false;

        Turn++;
        if (Level[Probe] == Tile.Lift)
        {
            Status = GameStatus.Escaped;
            return true;
        }
        foreach (Drone drone in _drones)
        {
            MoveDrone(drone);
            if (Status != GameStatus.Playing) break;
        }
        return true;
    }

    private bool Act(Command command)
    {
        if (command == Command.Wait) return true;

        Point target = Probe + command switch
        {
            Command.North => Point.North,
            Command.South => Point.South,
            Command.West => Point.West,
            Command.East => Point.East,
            _ => throw new ArgumentOutOfRangeException(nameof(command), command, "The probe doesn't know this command."),
        };
        if (DroneAt(target) is { } drone)
        {
            Ram(drone);
            return true;
        }
        if (!Level.IsOpen(target)) return false;
        Probe = target;
        return true;
    }

    private void Ram(Drone drone)
    {
        drone.Armour--;
        if (drone.IsDestroyed) _drones.Remove(drone);
        _news.Add(drone.IsDestroyed ? "The drone breaks apart." : "You ram the drone. It dents.");
    }

    private void MoveDrone(Drone drone)
    {
        int distance = drone.Position.StepsTo(Probe);
        if (distance > DroneSight) return;
        if (distance == 1)
        {
            Charge = Math.Max(0, Charge - Drone.Damage);
            _news.Add($"A drone shocks you: -{Drone.Damage} charge.");
            if (Charge == 0) Status = GameStatus.Destroyed;
            return;
        }

        // Close the bigger gap first. If something is in the way, try the other direction.
        Point gap = Probe - drone.Position;
        Point sideways = new(Math.Sign(gap.X), 0), upOrDown = new(0, Math.Sign(gap.Y));
        Point[] steps = Math.Abs(gap.X) >= Math.Abs(gap.Y) ? [sideways, upOrDown] : [upOrDown, sideways];
        foreach (Point step in steps)
        {
            Point target = drone.Position + step;
            if (step == default || !Level.IsOpen(target) || DroneAt(target) is not null) continue;
            drone.Position = target;
            return;
        }
    }

    public Drone? DroneAt(Point at) => _drones.Find(drone => drone.Position == at);
}
```

### Step 3: keys and screen, each in its own file

`src/Cinderdeep/Keys.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep;

public static class Keys
{
    // Null means: this key does nothing.
    public static Command? ToCommand(ConsoleKeyInfo key) => key.Key switch
    {
        ConsoleKey.UpArrow or ConsoleKey.K => Command.North,
        ConsoleKey.DownArrow or ConsoleKey.J => Command.South,
        ConsoleKey.LeftArrow or ConsoleKey.H => Command.West,
        ConsoleKey.RightArrow or ConsoleKey.L => Command.East,
        ConsoleKey.Spacebar => Command.Wait,
        _ => null,
    };
}
```

`src/Cinderdeep/Screen.cs`:

```csharp
using System.Text;
using Cinderdeep.Core;

namespace Cinderdeep;

// Turns a game into text. It only reads the game: drawing never changes anything.
public static class Screen
{
    public static string Render(Game game)
    {
        var frame = new StringBuilder();
        foreach (Point at in game.Level.Points())
        {
            if (at.X == 0 && at.Y > 0) frame.Append('\n');
            frame.Append(SymbolAt(game, at));
        }
        frame.Append($"\n\nCharge {Bar(game.Charge, Game.FullCharge)} {game.Charge}/{Game.FullCharge}   Turn {game.Turn}");
        frame.Append($"\n{string.Join(' ', game.News)}");
        return frame.Append("\n\narrows or hjkl to move, space to wait, q to quit").ToString();
    }

    private static char SymbolAt(Game game, Point at) =>
        at == game.Probe ? '@' : game.DroneAt(at) is not null ? 'd' : Level.Symbol(game.Level[at]);

    private static string Bar(int value, int full) => $"[{new string('=', value)}{new string(' ', full - value)}]";
}
```

### Step 4: `src/Cinderdeep/Program.cs`

What's left is short: read a key, play a turn, draw.

```csharp
using Cinderdeep;
using Cinderdeep.Core;

(Level level, ILookup<char, Point> marks) = Level.Parse("""
    ########################################
    #......#...............#...............#
    #......#...............#...............#
    #..@...#...#########...#...#####..d....#
    #..........#...d...#.......#...#.......#
    #......#...#.......#...#...#...#.......#
    #####.##...#.......#...#...##.##.......#
    #..........#...........#...............#
    #..........#.......#...............d...#
    #......#...#########...#............>..#
    #......#...............#...............#
    ########################################
    """);
var game = new Game(level, marks['@'].Single(), marks['d']);

if (!Terminal.IsAvailable)
{
    Console.Error.WriteLine("Cinderdeep needs a real terminal window: it can't read keys from a file or a pipe.");
    return 2;
}

try
{
    using var terminal = new Terminal();
    while (game.Status == GameStatus.Playing)
    {
        terminal.Draw(Screen.Render(game));
        ConsoleKeyInfo key = terminal.ReadKey();
        if (key.Key == ConsoleKey.Q || key is { Key: ConsoleKey.C, Modifiers: ConsoleModifiers.Control }) break;
        if (Keys.ToCommand(key) is { } command) game.Step(command);
    }
}
catch (Exception crash)
{
    // By now the window is back to normal, so this can be read.
    Console.Error.WriteLine($"Cinderdeep crashed. This is a bug:\n{crash}");
    return 1;
}

Console.WriteLine(game.Status switch
{
    GameStatus.Escaped => $"You reached the lift in {game.Turn} turns, with {game.Charge} charge left.",
    GameStatus.Destroyed => $"The probe went dark after {game.Turn} turns.",
    _ => $"You left after {game.Turn} turns.",
});
return 0;
```

Play it. The first drone, in the room in the middle, notices you quickly:

```text
########################################
#......#...............#...............#
#......#...............#...............#
#......#...#########...#...#####..d....#
#..........#.......#.......#...#.......#
#......#...#.......#...#...#...#.......#
#####.##..@#d......#...#...##.##.......#
#..........#...........#...............#
#..........#.......#...............d...#
#......#...#########...#............>..#
#......#...............#...............#
########################################

Charge [====================] 20/20   Turn 18


arrows or hjkl to move, space to wait, q to quit
```

It comes straight at you, and stops at the wall. There's a door a few steps away, but it doesn't look for one. It isn't clever. It will be, in D5.

### Step 5: `tests/Cinderdeep.Tests/GameTests.cs`

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class GameTests
{
    // @ is the probe and d is a drone.
    private static Game Start(string picture)
    {
        (Level level, ILookup<char, Point> marks) = Level.Parse(picture);
        return new Game(level, marks['@'].Single(), marks['d']);
    }

    private static string Show(Game game)
    {
        string[] rows = game.Level.ToString().Split('\n');
        foreach (Drone drone in game.Drones) Put(drone.Position, 'd');
        Put(game.Probe, '@');
        return string.Join('\n', rows);

        void Put(Point at, char symbol) => rows[at.Y] = rows[at.Y].Remove(at.X, 1).Insert(at.X, symbol.ToString());
    }

    [Fact]
    public void Walking_into_a_wall_takes_no_time()
    {
        Game game = Start("#@.d");

        Assert.False(game.Step(Command.West));

        Assert.Equal(0, game.Turn);
        Assert.Equal("#@.d", Show(game));
    }

    [Fact]
    public void A_drone_comes_closer_and_then_shocks()
    {
        Game game = Start("@..d");

        game.Step(Command.Wait);
        Assert.Equal("@.d.", Show(game));
        game.Step(Command.Wait);
        Assert.Equal("@d..", Show(game));
        Assert.Equal(Game.FullCharge, game.Charge);
        game.Step(Command.Wait);

        Assert.Equal(Game.FullCharge - Drone.Damage, game.Charge);
        Assert.Equal(["A drone shocks you: -2 charge."], game.News);
    }

    [Fact]
    public void Ramming_twice_destroys_a_drone()
    {
        Game game = Start("@d.");

        game.Step(Command.East);
        Assert.Single(game.Drones);
        game.Step(Command.East);

        Assert.Empty(game.Drones);
        Assert.Equal("@..", Show(game));
    }

    [Fact]
    public void Drones_never_share_a_tile()
    {
        Game game = Start("""
            #####dd
            @......
            #####dd
            """);

        for (int turn = 0; turn < 8; turn++)
        {
            game.Step(Command.Wait);
            Assert.Equal(game.Drones.Count, game.Drones.Select(drone => drone.Position).Distinct().Count());
            Assert.Null(game.DroneAt(game.Probe));
        }
    }

    [Fact]
    public void The_game_ends_when_the_charge_runs_out()
    {
        Game game = Start("@d");
        for (int turn = 0; turn < Game.FullCharge / Drone.Damage; turn++) Assert.True(game.Step(Command.Wait));

        Assert.Equal(GameStatus.Destroyed, game.Status);
        Assert.False(game.Step(Command.Wait));
    }

    [Fact]
    public void Reaching_the_lift_wins_at_once()
    {
        Game game = Start("@>d");

        game.Step(Command.East);

        Assert.Equal(GameStatus.Escaped, game.Status);
        Assert.Equal(Game.FullCharge, game.Charge);
    }
}
```

```text
Passed!  - Failed:     0, Passed:    14, Skipped:     0, Total:    14
```

## How it works

### Everything goes through `Step`

There is one way to make time pass. That makes it easy to say what a turn is:

| | Before | You | Drones | After |
|---|---|---|---|---|
| Turn 1 | `@..d` | wait | one step closer | `@.d.` |
| Turn 2 | `@.d.` | wait | one step closer | `@d..` |
| Turn 3 | `@d..` | wait | next to you: shock | `@d..`, charge 18 |

`Step` returns `false` when nothing happened, for example when you walk into a wall. A slip of the finger shouldn't give the drones a free turn.

There's also something `Step` *doesn't* contain: anything random, any clock, any console. The same commands on the same level always give the same game. Remember that sentence. In D8 it'll turn into saved games and replays, for almost no work.

### Tests you can see

`Assert.Equal("@.d.", Show(game))` says more than four asserts about coordinates would. When it fails, xUnit prints both pictures one above the other, and you see at once who's in the wrong place.

The level in each test is as small as it can be. To test that a drone shocks, you need a probe, a drone and three tiles.

### The order of things matters

Some rules are hidden in the order of the lines. In `Step`, the lift is checked *before* the drones move, so reaching it with your last bit of charge counts as winning. The other way round would be a rule too, just a meaner one. The test `Reaching_the_lift_wins_at_once` writes the choice down, so nobody changes it by accident.

> [!PITFALL]
> **Never remove from a list while a `foreach` goes through it.** `Ram` removes a drone from `_drones`. That works, because it runs before the loop over the drones starts. If a drone could be destroyed *during* that loop, for example by another drone, you'd get `InvalidOperationException: Collection was modified`. Then you'd mark it and clean up afterwards with `_drones.RemoveAll(drone => drone.IsDestroyed)`.

> [!CHALLENGE]
> 1. Ramming feels unfair: the drone shocks you back every time. Make a rammed drone miss its next turn. Write the test first.
> 2. Think about it: with your change, can a single drone ever hurt you if you attack first? Is that a problem?

> [!CHECK]
> - Which two classes know about `ConsoleKey`?
> - What does `Step` return when you walk into a wall, and why?
> - Why is the setter of `Drone.Position` `internal`?
> - Two drones want the same tile. What happens?

## Solution: a stunned drone

Try the challenge before reading this.

**1.** The test:

```csharp
[Fact]
public void A_rammed_drone_misses_one_turn()
{
    Game game = Start("@d");

    game.Step(Command.East);
    Assert.Equal(Game.FullCharge, game.Charge);
    game.Step(Command.Wait);

    Assert.Equal(Game.FullCharge - Drone.Damage, game.Charge);
}
```

In `Drone`:

```csharp
public bool IsStunned { get; internal set; }
```

At the top of `Ram`:

```csharp
drone.Armour--;
drone.IsStunned = true;
```

At the top of `MoveDrone`:

```csharp
if (drone.IsStunned)
{
    drone.IsStunned = false;
    return;
}
```

**2.** No. You ram, it misses a turn, you ram again, it's gone. One drone is no longer a danger at all, and only two at once are. That may be what you want, but it's a different game. A small rule can change everything, and you can't see that by reading it. In D9 you'll have a way to measure it. The walkthrough goes on without this change.

## Checkpoint

D2 done: one method plays one turn, drones chase you, and the tests are pictures. Next: **D3, New levels for ever**, because you already know this one by heart.
