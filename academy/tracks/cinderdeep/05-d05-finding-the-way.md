---
title: "D5: Finding the way"
group: "Part 3: Minds"
summary: Distance maps with Dijkstra and PriorityQueue, floors that burn, drones that go round corners, and a key that explores for you.
decks: [csharp]
---
## Why

Drones still walk straight at you and get stuck on the first corner. Outwitting them is too easy. And walking down every corridor yourself, one key at a time, gets boring on level 3.

Both need the same thing: a way to answer "which step brings me closer?" for any place on the map.

There's something new to walk around, too: **embers**. Parts of the floor still glow. Crossing them costs you 1 charge per tile, and drones won't cross them at all. A burning room is a bad place to walk through, and a good place to hide behind.

## First, the obvious way

How bad is walking straight at the goal? A scratch program let 2,500 drones on 500 random levels walk to the start, once with the method from D2 and once with the one in this lesson:

```text
2500 drones. Straight at the probe: 38% arrive. With a distance map: 97%.
```

Six out of ten get stuck. (The last 3% stand behind embers, and there's no way round.)

## Pseudocode

- Write 0 on the goal. Everything else is "unreachable".
- Take the tile with the lowest number that you haven't dealt with. For each neighbour: its number is this number, plus what the step costs. If that's lower than what's there, write it down.
- Repeat until nothing is left.
- To walk: step to the neighbour with the lowest number. Repeat.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/DistanceMap.cs`

```csharp
namespace Cinderdeep.Core;

// How far every tile is from the nearest goal. Make it once, and anyone can walk to the goal
// by stepping to a neighbour with a lower number.
public sealed class DistanceMap
{
    public const int Unreachable = int.MaxValue;

    private readonly Level _level;
    private readonly int[] _distance;
    private readonly Func<Point, int?> _cost;

    // cost says what it takes to step onto a tile. Null means: can't go there.
    public DistanceMap(Level level, IEnumerable<Point> goals, Func<Point, int?> cost)
    {
        (_level, _cost) = (level, cost);
        _distance = new int[level.Width * level.Height];
        Array.Fill(_distance, Unreachable);

        // meaning: PriorityQueue = gives back the item with the lowest priority first.
        var waiting = new PriorityQueue<Point, int>();
        foreach (Point goal in goals)
        {
            this[goal] = 0;
            waiting.Enqueue(goal, 0);
        }
        while (waiting.TryDequeue(out Point at, out int distance))
        {
            if (distance > this[at]) continue;    // an old entry: we've found a shorter way since
            int next = distance + (cost(at) ?? 1);
            foreach (Point step in Point.Directions)
            {
                Point neighbour = at + step;
                if (next >= this[neighbour] || cost(neighbour) is null) continue;
                this[neighbour] = next;
                waiting.Enqueue(neighbour, next);
            }
        }
    }

    public int this[Point at]
    {
        get => _level.Contains(at) ? _distance[at.Y * _level.Width + at.X] : Unreachable;
        private set => _distance[at.Y * _level.Width + at.X] = value;
    }

    // The best step towards the goal, or null if there's none that brings you closer.
    public Point? StepFrom(Point at, Func<Point, bool> isFree)
    {
        Point? best = null;
        int bestDistance = this[at];
        foreach (Point step in Point.Directions)
        {
            Point neighbour = at + step;
            if (this[neighbour] == Unreachable || !isFree(neighbour)) continue;
            int distance = this[neighbour] + (_cost(neighbour) ?? 1);
            if (distance > bestDistance || (best is not null && distance == bestDistance)) continue;
            (best, bestDistance) = (step, distance);
        }
        return best;
    }
}
```

### Step 2: embers

In `Level.cs`, `Embers` joins the enum, with `~` as its symbol in both switches. In `LevelGenerator.cs`, some rooms still burn. A new constant:

```csharp
private const int EmberPercent = 40;    // of the rooms are still burning
```

In `Create`, before the line with `List<Point> free`:

```csharp
foreach (Room room in rooms.Skip(1))
    if (dice.Chance(EmberPercent)) ScatterEmbers(level, room, dice);
```

and the method:

```csharp
// A patch of glowing floor: a short random walk through the room.
private static void ScatterEmbers(Level level, Room room, Dice dice)
{
    List<Point> inside = room.Points().ToList();
    Point at = dice.Pick(inside);
    for (int i = dice.Between(3, 7); i > 0; i--)
    {
        if (level[at] == Tile.Floor) level[at] = Tile.Embers;
        Point next = at + dice.Pick(Point.Directions);
        if (inside.Contains(next)) at = next;
    }
}
```

Embers take floor away from the drones, so make sure the loop that places them can end:

```csharp
while (drones.Count < Math.Min(depth + 2, free.Count)) drones.Add(dice.Pick(free));
```

### Step 3: drones that find the way

In `Game.cs`, add `private const int EmberDamage = 1;`. In `Step`, right after `Turn++`:

```csharp
if (Level[Probe] == Tile.Embers) LoseCharge(EmberDamage, $"The embers burn: -{EmberDamage} charge.");
if (Status != GameStatus.Playing) return true;
```

and the loop over the drones gets a map:

```csharp
var chase = new DistanceMap(Level, [Probe], DroneCost);    // one map for all of them
foreach (Drone drone in _drones)
{
    MoveDrone(drone, chase);
    if (Status != GameStatus.Playing) break;
}
```

`MoveDrone` loses its clumsy half:

```csharp
private void LoseCharge(int amount, string news)
{
    Charge = Math.Max(0, Charge - amount);
    _news.Add(news);
    if (Charge == 0) Status = GameStatus.Destroyed;
}

private void MoveDrone(Drone drone, DistanceMap chase)
{
    int distance = drone.Position.StepsTo(Probe);
    if (!Visible.Contains(drone.Position)) return;    // if we can't see it, it can't see us
    if (distance == 1)
    {
        LoseCharge(Drone.Damage, $"A drone shocks you: -{Drone.Damage} charge.");
        return;
    }

    if (chase.StepFrom(drone.Position, at => DroneAt(at) is null) is { } step) drone.Position += step;
}

// Drones don't cross embers: the heat blinds them.
private int? DroneCost(Point at) => Level[at] is Tile.Wall or Tile.Embers ? null : 1;
```

### Step 4: `src/Cinderdeep.Core/Autopilot.cs`

The same class, used for the probe:

```csharp
namespace Cinderdeep.Core;

// Finds the way for the probe. It uses only what the probe has seen: no peeking.
public static class Autopilot
{
    private const int EmberCost = 8;    // walk up to 7 tiles further to save 1 charge

    // Towards the nearest place next to something unknown. Null when everything has been seen.
    public static Command? Explore(Game game) => Towards(game, game.Explored.Where(at => IsFrontier(game, at)));

    // Towards the lift or the core. Null if it hasn't been seen yet.
    public static Command? GoToExit(Game game) =>
        Towards(game, game.Explored.Where(at => game.Level[at] is Tile.Lift or Tile.Core));

    private static bool IsFrontier(Game game, Point at) =>
        game.Level.IsOpen(at) && Point.Directions.Any(step => !game.Explored.Contains(at + step));

    private static Command? Towards(Game game, IEnumerable<Point> goals)
    {
        var map = new DistanceMap(game.Level, goals, at => Cost(game, at));
        return map.StepFrom(game.Probe, at => game.DroneAt(at) is null || !game.Visible.Contains(at)) is { } step ? ToCommand(step) : null;
    }

    private static int? Cost(Game game, Point at) => !game.Explored.Contains(at) ? null : game.Level[at] switch
    {
        Tile.Wall => null,
        Tile.Embers => EmberCost,
        _ => 1,
    };

    private static Command ToCommand(Point step) =>
        step == Point.North ? Command.North :
        step == Point.South ? Command.South :
        step == Point.West ? Command.West : Command.East;
}
```

### Step 5: two new keys

In `Program.cs`, the last line of the loop becomes three:

```csharp
if (key.KeyChar == 'o') Walk(terminal, Autopilot.Explore);
else if (key.KeyChar == '>') Walk(terminal, Autopilot.GoToExit);
else if (Keys.ToCommand(key) is { } command) game.Step(command);
```

and at the end of the file:

```csharp
// Lets the autopilot walk until there's something to decide.
void Walk(Terminal terminal, Func<Game, Command?> advice)
{
    do
    {
        if (advice(game) is not { } command || !game.Step(command)) return;
        terminal.Draw(Screen.Render(game));
        Thread.Sleep(20);    // slow enough to follow
    }
    while (game.Status == GameStatus.Playing && game.News.Count == 0 && !DroneInSight() && !Console.KeyAvailable);
}

bool DroneInSight() => game.Drones.Any(drone => game.Visible.Contains(drone.Position));
```

In `Screen.cs`, give embers a colour, and mention the keys. `38;5;208` is orange, from the palette of 256 colours:

```csharp
private const string Cyan = "\e[1;96m", Red = "\e[1;91m", Amber = "\e[93m", Ember = "\e[38;5;208m";
```

```csharp
return (Level.Symbol(tile), tile switch
{
    Tile.Lift or Tile.Core => Amber,
    Tile.Embers => Ember,
    _ => Bright,
});
```

One press of `o` on the first level of seed 42:

```text
                  #######################
                  #.............@.........
     ##############........###.###......d
     #...................................
     #.........###.........###.###  .....
     #.........# #.........# #.#        #
     ###.#.##### #.######### #..
     #.....#     #.#         #.##
     #.....#######.########  #.#
     #......................  .
     #.....................   .
     #########........#####   .
             ##########       .
```

It walked until a drone came into view, and gave you back the controls. (Your level 42 looks a little different from the one in D3: the embers use up dice rolls too.)

### Step 6: tests

`DistanceMapTests.cs` draws the way it finds:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class DistanceMapTests
{
    private static int? Cost(Level level, Point at) => level[at] switch
    {
        Tile.Wall => null,
        Tile.Embers => 5,
        _ => 1,
    };

    // Follows the map from @ to the lift, and draws the way with commas.
    private static string Way(string picture)
    {
        LevelPlan plan = LevelPlan.Parse(picture);
        Point goal = plan.Level.Points().Single(at => plan.Level[at] == Tile.Lift);
        var map = new DistanceMap(plan.Level, [goal], at => Cost(plan.Level, at));
        string[] rows = plan.Level.ToString().Split('\n');
        for (Point at = plan.Start; map.StepFrom(at, _ => true) is { } step;)
        {
            at += step;
            if (at != goal) rows[at.Y] = rows[at.Y].Remove(at.X, 1).Insert(at.X, ",");
        }
        return string.Join('\n', rows);
    }

    [Fact]
    public void It_goes_round_a_wall()
    {
        string way = Way("""
            .....
            ..#..
            .@#.>
            ..#..
            """);

        Assert.Equal("""
            .,,,.
            .,#,.
            ..#,>
            ..#..
            """.ReplaceLineEndings("\n"), way);
    }

    [Fact]
    public void It_takes_a_detour_round_embers_only_if_there_is_one()
    {
        Assert.Equal("..~~>\n,.##,\n,,,,,", Way("@.~~>\n..##.\n....."));
        Assert.Equal(".,,,>", Way("@.~.>"));
    }

    [Fact]
    public void Tiles_without_a_way_are_unreachable()
    {
        LevelPlan plan = LevelPlan.Parse("@#>");
        var map = new DistanceMap(plan.Level, [new Point(2, 0)], at => Cost(plan.Level, at));

        Assert.Equal(DistanceMap.Unreachable, map[plan.Start]);
        Assert.Null(map.StepFrom(plan.Start, _ => true));
    }
}
```

`AutopilotTests.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class AutopilotTests
{
    [Fact]
    public void Exploring_finds_the_exit_and_then_every_corner()
    {
        for (ulong seed = 0; seed < 50; seed++)
        {
            LevelPlan plan = LevelGenerator.Create(1, new Dice(seed)) with { Drones = [] };
            var game = new Game(plan);

            // The lift would end the level, so the probe walks round it.
            while (Autopilot.Explore(game) is { } command && plan.Level[game.Probe + StepOf(command)] != Tile.Lift)
                Assert.True(game.Turn < 1_000 && game.Step(command), $"seed {seed} is stuck after {game.Turn} turns");

            Assert.True(Autopilot.GoToExit(game) is not null, $"seed {seed}: no exit found");
            while (game.Depth == 1) Assert.True(game.Step(Autopilot.GoToExit(game)!.Value));
        }
    }

    [Fact]
    public void It_knows_only_what_was_seen()
    {
        var game = new Game(LevelPlan.Parse("""
            @.........
            ########.#
            >.........
            """));

        Assert.Null(Autopilot.GoToExit(game));
        Assert.Equal(Command.East, Autopilot.Explore(game));
    }

    private static Point StepOf(Command command) => command switch
    {
        Command.North => Point.North,
        Command.South => Point.South,
        Command.West => Point.West,
        _ => Point.East,
    };
}
```

And two in `GameTests.cs`:

```csharp
[Fact]
public void A_drone_goes_round_embers()
{
    Game game = Start("""
        @~.d
        ....
        """);

    for (int turn = 0; turn < 4; turn++) game.Step(Command.Wait);

    Assert.Equal("@~..\nd...", Show(game));
}

[Fact]
public void Embers_burn_the_probe_and_keep_drones_away()
{
    Game game = Start("@~.d");

    for (int turn = 0; turn < 5; turn++) game.Step(Command.Wait);
    Assert.Equal("@~.d", Show(game));
    game.Step(Command.East);

    Assert.Equal(Game.FullCharge - 1, game.Charge);
    Assert.Equal(["The embers burn: -1 charge."], game.News);
}
```

```text
Passed!  - Failed:     0, Passed:    34, Skipped:     0, Total:    34
```

## How it works

### Water from the goal

Think of water that starts at the goal and spreads one tile at a time. The number on a tile is the time at which the water arrives:

```text
2 1 2 3
1 0 # 4
2 1 # 5
3 2 # 6
```

Stand anywhere, step to a lower number, and you're on a shortest way. You never have to plan the whole route.

If every step costs the same, an ordinary queue is enough: tiles come out in the order they went in, so the near ones come first. That's **breadth-first search**, and it's what `Reachable` in D3's tests does. With embers, steps cost different amounts. Then you must always take the tile with the **lowest number** next, not the oldest. That's **Dijkstra's algorithm**, and `PriorityQueue` does the choosing.

### Old entries

When a shorter way to a tile turns up, the tile goes into the queue a second time, with the lower number. The old entry stays there: `PriorityQueue` has no quick way to change one. So when an entry comes out, the first line of the loop checks whether it's still true, and skips it if not.

### One map, many drones

It's natural to calculate a route for each drone. Turn it round, and start at the *probe*: then one map answers the question for every drone at once. A map takes well under a tenth of a millisecond.

The autopilot goes one step further. `Explore` gives *every* tile next to something unknown as a goal, all with 0. The water starts in all these places at the same time, and the number on each tile is the distance to the **nearest** one. "Where's the nearest?" and "how do I get there?" are answered together.

### The price decides

The map doesn't know what embers are. It asks the `cost` function, and everyone brings their own:

| Who | Floor | Embers |
|---|---|---|
| Drone | 1 | can't |
| Autopilot | 1 | 8 |

So the autopilot walks up to 7 tiles further to save 1 charge, and still goes through the fire when there's no other way. "The shortest way" is always the shortest *by some measure*. Choosing the measure is part of the design.

> [!PITFALL]
> **Peeking.** `Autopilot` could read the whole level: `game.Level` is right there. Then `o` would walk to places you haven't discovered, and give away where the lift is. `Cost` treats everything that isn't explored as a wall. The test `It_knows_only_what_was_seen` keeps it honest.

> [!INTERVIEW]
> "What's the difference between breadth-first search, Dijkstra and A\*?" Breadth-first search is right when all steps cost the same. Dijkstra also handles different costs. A\* is Dijkstra with a hint: it looks first in the direction of the goal, so it does less work for **one** route. For many walkers with one goal, as here, a full Dijkstra map is better.

> [!CHALLENGE]
> 1. Write `Autopilot.Flee`, on the key `f`: one step to where the drones in view need the longest to reach you. Hint: what if the *drones* are the goals of a map?
> 2. Try it in the game. When does it go wrong?

> [!CHECK]
> - What does the number on a tile in a distance map mean?
> - When do you need a priority queue instead of an ordinary one?
> - Why does the map start at the probe, and not at each drone?
> - What would change if embers cost the autopilot 1?

## Solution: running away

Try the challenge before reading this.

**1.** In `Autopilot.cs`:

```csharp
// One step to where the drones in view need the longest to reach us. Null if standing still is best.
public static Command? Flee(Game game)
{
    IEnumerable<Point> drones = game.Drones.Select(drone => drone.Position).Where(game.Visible.Contains);
    var danger = new DistanceMap(game.Level, drones, at => game.Level.IsOpen(at) ? 1 : null);
    Point best = Point.Directions
        .Where(step => game.Level[game.Probe + step] is not (Tile.Wall or Tile.Embers) && game.DroneAt(game.Probe + step) is null)
        .Append(default)    // or stay
        .MaxBy(step => danger[game.Probe + step]);
    return best == default ? null : ToCommand(best);
}
```

The map says how far each tile is from the nearest drone. This time you look for the *highest* number. And a call in `Program.cs`, before the other keys:

```csharp
if (key.KeyChar == 'f' && Autopilot.Flee(game) is { } away) game.Step(away);
else if (key.KeyChar == 'o') Walk(terminal, Autopilot.Explore);
```

**2.** It runs into dead ends. Each step is the best *single* step, and the best single step may lead into a room with one door. Climbing to the highest number near you doesn't lead to the highest number there is. Going *down* a distance map never has this problem, because Dijkstra made sure that every tile except the goal has a lower neighbour.

## Checkpoint

D5 done: drones find you, the autopilot explores, and fire is something you can use. Next: **D6, Drones with a mind**, because now they're too good at it.
