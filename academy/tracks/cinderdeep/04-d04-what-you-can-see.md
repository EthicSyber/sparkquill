---
title: "D4: What you can see"
group: "Part 2: Levels from dice"
summary: Line of sight with shadowcasting, exact fractions, a map that remembers, colours, and a promise tested on every pair of tiles.
---
## Why

You see the whole level from the first turn: every drone, every corridor, the lift. Nothing can surprise you, and there's nowhere to hide.

After this lesson you see what's in your line of sight. What you've seen before stays on the map, in grey, but without the drones: that's what you *remember*. And the drones play by the same rule. If you can't see one, it can't see you.

## First, the obvious way

To find out whether A can see B, walk along a straight line from A to B, and stop at a wall. There's a well-known recipe for such a line on a grid, called **Bresenham's line**. It's short and fast, and it has a flaw. A line on a grid has to be rounded to whole tiles, and from B to A it's sometimes rounded the other way.

On the level with seed 0, for every pair of floor tiles within 9 tiles of each other, a scratch program asked both ways:

```text
seen: 21519, one way only: 1202 (5.6%), first: seed 0: Point { X = 4, Y = 2 } and Point { X = 6, Y = 6 }
shadowcasting, one way only: 0
```

One pair in 18 is wrong. In the game, that's a drone that shoots at you from a place where you see nothing. Players don't call that a rounding error. They call it cheating.

The second line is the method in this lesson.

## Pseudocode

- Look in four directions. In each, go through the rows of tiles, near to far.
- Keep track of how wide the view still is, as two slopes: the left edge and the right edge.
- A wall in a row cuts the view. What's behind it isn't looked at any more. The parts to its left and right go on, each with their own edges.
- A wall is visible if any part of it is in view. A floor is visible only if its **middle** is.

## Walkthrough

### Step 1: `Point.cs` learns to multiply

```csharp
public static Point operator *(Point a, int times) => new(a.X * times, a.Y * times);
```

### Step 2: `src/Cinderdeep.Core/Sight.cs`

```csharp
namespace Cinderdeep.Core;

// What can be seen from a place: symmetric shadowcasting, after Albert Ford.
// "Symmetric" is a promise: on open tiles, if A sees B then B sees A.
public static class Sight
{
    public static HashSet<Point> From(Level level, Point eye, int radius)
    {
        var seen = new HashSet<Point> { eye };
        // The view is cut into four triangles. Forward is away from the eye, sideways is across.
        Scan(level, eye, radius, seen, forward: Point.North, sideways: Point.East);
        Scan(level, eye, radius, seen, forward: Point.South, sideways: Point.East);
        Scan(level, eye, radius, seen, forward: Point.West, sideways: Point.South);
        Scan(level, eye, radius, seen, forward: Point.East, sideways: Point.South);
        return seen;
    }

    private static void Scan(Level level, Point eye, int radius, HashSet<Point> seen, Point forward, Point sideways)
    {
        var waiting = new Stack<Row>([new Row(1, new Slope(-1, 1), new Slope(1, 1))]);
        while (waiting.TryPop(out Row row))
        {
            if (row.Distance > radius) continue;
            bool? wasWall = null;    // the tile before this one; null at the start of the row
            Slope start = row.Start;
            for (int across = start.TimesRoundedUp(row.Distance); across <= row.End.TimesRoundedDown(row.Distance); across++)
            {
                Point at = eye + forward * row.Distance + sideways * across;
                bool isWall = !level.IsOpen(at);
                bool inRange = row.Distance * row.Distance + across * across <= radius * radius;
                // A wall shows if any part of it is in view, a floor only if its middle is.
                bool middleInView = start.IsAtOrBefore(across, row.Distance) && row.End.IsAtOrAfter(across, row.Distance);
                if (inRange && (isWall || middleInView)) seen.Add(at);

                Slope edge = new(2 * across - 1, 2 * row.Distance);    // the left edge of this tile
                if (wasWall == true && !isWall) start = edge;          // out of a shadow
                if (wasWall == false && isWall) waiting.Push(new Row(row.Distance + 1, start, edge));    // into one
                wasWall = isWall;
            }
            if (wasWall == false) waiting.Push(new Row(row.Distance + 1, start, row.End));
        }
    }

    // One line of tiles across the triangle, from the slope Start to the slope End.
    private readonly record struct Row(int Distance, Slope Start, Slope End);

    // How far across for each step forward, as an exact fraction. A double would be off by a hair, and
    // a hair decides whether you can see someone.
    private readonly record struct Slope(int Across, int Forward)
    {
        // The nearest whole number to this slope times distance. A half goes up, or down.
        public int TimesRoundedUp(int distance) => FloorDivide(2 * distance * Across + Forward, 2 * Forward);
        public int TimesRoundedDown(int distance) => -FloorDivide(Forward - 2 * distance * Across, 2 * Forward);

        public bool IsAtOrBefore(int across, int distance) => across * Forward >= distance * Across;
        public bool IsAtOrAfter(int across, int distance) => across * Forward <= distance * Across;

        // Integer division in C# rounds towards zero. Here -1/2 has to become -1.
        private static int FloorDivide(int a, int b) => a >= 0 ? a / b : -((-a + b - 1) / b);
    }
}
```

This method is called **symmetric shadowcasting**. Albert Ford described it, and his explanation with moving pictures is worth looking up.

### Step 3: `Game.cs` looks around

`DroneSight` goes, and this comes in its place:

```csharp
private const int SightRadius = 9;    // for the probe and the drones alike
```

A new field, two new properties, and a method:

```csharp
private readonly HashSet<Point> _explored = [];
```

```csharp
public IReadOnlySet<Point> Visible { get; private set; }    // what the probe sees now
public IReadOnlySet<Point> Explored => _explored;         // what it has ever seen on this level
```

```csharp
// meaning: MemberNotNull = after this method, these are certain to have a value.
[MemberNotNull(nameof(Level), nameof(Visible))]
private void Enter(LevelPlan plan)
{
    if (!plan.Level.IsOpen(plan.Start)) throw new ArgumentException($"The probe can't start inside a wall, at {plan.Start}.", nameof(plan));
    Level = plan.Level;
    Probe = plan.Start;
    _drones.Clear();
    _drones.AddRange(plan.Drones.Select(at => new Drone(at)));
    _explored.Clear();
    LookAround();
}

[MemberNotNull(nameof(Visible))]
private void LookAround()
{
    Visible = Sight.From(Level, Probe, SightRadius);
    _explored.UnionWith(Visible);
}
```

In `Step`, call `LookAround();` just before the drones move. And in `MoveDrone`, the check on the distance becomes:

```csharp
if (!Visible.Contains(drone.Position)) return;    // if we can't see it, it can't see us
```

### Step 4: `src/Cinderdeep/Screen.cs`, in colour

```csharp
using System.Text;
using Cinderdeep.Core;

namespace Cinderdeep;

// Turns a game into text. It only reads the game: drawing never changes anything.
public static class Screen
{
    private const string Reset = "\e[0m", Dim = "\e[90m", Bright = "\e[37m";
    private const string Cyan = "\e[1;96m", Red = "\e[1;91m", Amber = "\e[93m";

    // https://no-color.org: set NO_COLOR to anything to switch colours off.
    private static readonly bool s_colour = string.IsNullOrEmpty(Environment.GetEnvironmentVariable("NO_COLOR"));

    public static string Render(Game game)
    {
        var frame = new StringBuilder();
        string? current = null;
        foreach (Point at in game.Level.Points())
        {
            if (at.X == 0 && at.Y > 0) frame.Append('\n');
            (char symbol, string colour) = Look(game, at);
            if (s_colour && colour != current) frame.Append(current = colour);    // only when it changes
            frame.Append(symbol);
        }
        if (s_colour) frame.Append(Reset);
        frame.Append($"\n\nCharge {Bar(game.Charge, Game.FullCharge)} {game.Charge}/{Game.FullCharge}   Level {game.Depth}   Turn {game.Turn}");
        frame.Append($"\n{string.Join(' ', game.News)}");
        return frame.Append("\n\narrows or hjkl to move, space to wait, q to quit").ToString();
    }

    private static (char Symbol, string Colour) Look(Game game, Point at)
    {
        if (at == game.Probe) return ('@', Cyan);
        Tile tile = game.Level[at];
        if (!game.Visible.Contains(at))
            return game.Explored.Contains(at) ? (Level.Symbol(tile), Dim) : (' ', Dim);
        if (game.DroneAt(at) is not null) return ('d', Red);
        return (Level.Symbol(tile), tile is Tile.Lift or Tile.Core ? Amber : Bright);
    }

    private static string Bar(int value, int full) => $"[{new string('=', value)}{new string(' ', full - value)}]";
}
```

Seed 42 again, after four steps:

```text
     ############## ..
     #..............
     #........@#
     #.........#
     ###.#.#####
       . ..#
     #.....#
     #.....
     #.....
      ######

Charge [====================] 20/20   Level 1   Turn 4
```

Through the openings at the bottom you see a strip of the next room. Each step shows a different strip.

### Step 5: `tests/Cinderdeep.Tests/SightTests.cs`

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class SightTests
{
    // Draws what the @ sees. A ? is a tile it can't see.
    private static string View(string picture, int radius = 20)
    {
        LevelPlan plan = LevelPlan.Parse(picture);
        HashSet<Point> seen = Sight.From(plan.Level, plan.Start, radius);
        var rows = plan.Level.Points().GroupBy(at => at.Y, at =>
            at == plan.Start ? '@' : seen.Contains(at) ? Level.Symbol(plan.Level[at]) : '?');
        return string.Join('\n', rows.Select(row => string.Concat(row)));
    }

    [Fact]
    public void A_pillar_throws_a_shadow()
    {
        string view = View("""
            ...........
            ...........
            .@..#......
            ...........
            ...........
            """);

        Assert.Equal("""
            ...........
            ........???
            .@..#??????
            ........???
            ...........
            """.ReplaceLineEndings("\n"), view);
    }

    [Fact]
    public void You_see_through_a_door_but_not_round_it()
    {
        string view = View("""
            #########
            #...#...#
            #.@.....#
            #...#...#
            #########
            """);

        Assert.Equal("""
            #####????
            #...#?..#
            #.@.....#
            #...#?..#
            #####????
            """.ReplaceLineEndings("\n"), view);
    }

    [Fact]
    public void Nothing_is_seen_beyond_the_radius()
    {
        Assert.Equal("@...??", View("@.....", radius: 3));
    }

    [Fact]
    public void If_I_can_see_you_you_can_see_me()
    {
        for (ulong seed = 0; seed < 20; seed++)
        {
            Level level = LevelGenerator.Create(1, new Dice(seed)).Level;
            List<Point> open = level.Points().Where(level.IsOpen).ToList();
            Dictionary<Point, HashSet<Point>> views = open.ToDictionary(at => at, at => Sight.From(level, at, 9));

            foreach (Point me in open)
                foreach (Point you in views[me].Where(level.IsOpen))
                    Assert.True(views[you].Contains(me), $"seed {seed}: {me} sees {you}, but not the other way round");
        }
    }
}
```

And two in `GameTests.cs`:

```csharp
[Fact]
public void A_drone_behind_a_wall_stays_where_it_is()
{
    Game game = Start("@#d");

    game.Step(Command.Wait);

    Assert.Equal("@#d", Show(game));
    Assert.DoesNotContain(new Point(2, 0), game.Visible);
}

[Fact]
public void What_you_have_seen_stays_on_the_map()
{
    Game game = Start("""
        @#.
        ...
        """);
    Point corner = new(2, 0);
    Assert.DoesNotContain(corner, game.Explored);

    foreach (Command command in new[] { Command.South, Command.East, Command.West, Command.North }) game.Step(command);

    Assert.DoesNotContain(corner, game.Visible);
    Assert.Contains(corner, game.Explored);
}
```

```text
Passed!  - Failed:     0, Passed:    27, Skipped:     0, Total:    27, Duration: 3 s
```

## How it works

### Shadows

Take this view to the east, with a pillar three tiles away:

```text
...........
........???
.@..#??????
........???
...........
```

The first rows are open. In row 3, the pillar cuts the view in two. The part above it goes on with a new right edge, the part below with a new left edge. Between them is the shadow, which gets wider with the distance, like a real one. No tile in the shadow is ever looked at. That's why this is fast: it does work only for what you see, and every tile is visited about once.

Each part that still has to be done waits on a `Stack`. A method that calls itself would work too. With a stack, there's no limit on how deep it can go.

### Why the middle

The promise is: *if A sees B, then B sees A*. The rule for a floor tile is that its middle must be in view, seen from the middle of the eye's tile. That's a straight line from middle to middle, and a line doesn't care which end you call the start. "Any part of it" would be a different rule: from A, a corner of B may be in view, while from B only a different corner of A is.

Walls get the kinder rule, because nobody looks back from a wall, and rooms with missing pieces of wall look bad.

### Why not `double`

The edges of the view are slopes such as 1/3 or 5/7. A `double` can't hold 1/3 exactly. Mostly you'd never notice. But "is this tile exactly on the edge?" comes up all the time on a grid, and then the last digit decides whether you see someone. `Slope` keeps the two whole numbers and compares with multiplication:

"Is a/b at least c/d?" is the same question as "is a × d at least c × b?", as long as b and d are positive. No division, no rounding, no surprises.

> [!PITFALL]
> **Dividing negative whole numbers.** In C#, `-1 / 2` is `0`, because division rounds towards zero. Half of our view is on the negative side, and there we need it to round *down*, to `-1`. Without `FloorDivide`, the left half of the view would be slightly different from the right half.

### A promise is a good test

`If_I_can_see_you_you_can_see_me` doesn't know what a correct view looks like. It checks a property that must hold for *every* view: tens of thousands of pairs on 20 levels. The pictures above it show that single cases are right. Both kinds are needed: a method that never sees anything would keep the promise perfectly.

And the promise pays off in `MoveDrone`. There's no calculation of what a drone sees. If the drone is in *our* view, we're in its view. One call to `Sight` answers it for all drones.

> [!INTERVIEW]
> "How do you test something when you don't know the right answer in advance?" Test properties: going there and back gives the same thing, order doesn't matter, nothing gets lost. It's called **property-based testing**, and libraries such as CsCheck and FsCheck generate the cases for you.

> [!CHALLENGE]
> 1. Make sneaking possible: drones see only 6 tiles far, and you still see 9.
> 2. Is the rule "if I can't see it, it can't see me" still true then? And the other way round?

> [!CHECK]
> - What's wrong with drawing a line from A to B to decide who sees whom?
> - When is a floor tile visible, and when is a wall?
> - What's the difference between `Visible` and `Explored`? Why aren't drones drawn on explored tiles?
> - Why does `Screen` add a colour code only when the colour changes?

## Solution: short-sighted drones

Try the challenge before reading this.

**1.** In `Game.cs`:

```csharp
private const int SightRadius = 9;
private const int DroneSightRadius = 6;
```

and in `MoveDrone`:

```csharp
Point apart = Probe - drone.Position;
bool near = apart.X * apart.X + apart.Y * apart.Y <= DroneSightRadius * DroneSightRadius;
if (!near || !Visible.Contains(drone.Position)) return;
```

There's no square root. "The distance is at most 6" and "the distance squared is at most 36" are the same question, and the second one stays in whole numbers. `Sight` uses the same trick for the radius.

**2.** The first is still true: 6 is less than 9, so a drone that you can't see is either behind something or too far away for both of you. The other way round no longer holds: a drone 8 tiles away is in your view, and you're not in its view. That's exactly the gap you can sneak through. If drones could see further than you, it would be the first rule that breaks, and the shortcut in `MoveDrone` would be wrong. D7 has a drone like that.

## Checkpoint

D4 done: you see what's in your line of sight, remember the rest, and share one fair rule with the drones. Next: **D5, Finding the way**, and the end of drones that run into walls.
