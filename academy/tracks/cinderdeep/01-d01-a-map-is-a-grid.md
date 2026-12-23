---
title: "D1: A map is a grid"
group: "Part 1: A place to be"
summary: Points, tiles and levels, read from a picture, in a project that knows nothing about the console.
labs: [dotnet-cli-workflow]
---
## Why

The room in D0 is a formula: "wall if it's on the edge". A real level has rooms, corridors and corners, so it has to be **data**.

There's a second reason to stop and tidy up. In a few lessons this game will have drones that see and think. You'll want tests for that, and a test can't press keys or read a window. So from now on the game has two parts: a **core** with the rules, which never touches the console, and a thin program that draws and reads keys.

## Pseudocode

- A `Point` is a place, or a step. Points can be added.
- A `Tile` is wall, floor or lift.
- A `Level` is a rectangle of tiles. Ask for any point: outside the map is wall.
- A level can be read from a picture made of text, and turned back into one.
- In the picture, a character that isn't a tile marks a place, such as `@` for the start.

## Walkthrough

### Step 1: three projects

```bash
dotnet new classlib -n Cinderdeep.Core -o src/Cinderdeep.Core
dotnet new xunit -n Cinderdeep.Tests -o tests/Cinderdeep.Tests
dotnet sln add src/Cinderdeep.Core tests/Cinderdeep.Tests
dotnet add src/Cinderdeep reference src/Cinderdeep.Core
dotnet add tests/Cinderdeep.Tests reference src/Cinderdeep.Core
rm src/Cinderdeep.Core/Class1.cs tests/Cinderdeep.Tests/UnitTest1.cs
```

The program and the tests both use the core. The core uses neither.

### Step 2: `src/Cinderdeep.Core/Point.cs`

```csharp
namespace Cinderdeep.Core;

// A place on the map, or a step from one place to another. Y grows downwards, like lines of text.
public readonly record struct Point(int X, int Y)
{
    public static readonly Point North = new(0, -1);
    public static readonly Point South = new(0, 1);
    public static readonly Point West = new(-1, 0);
    public static readonly Point East = new(1, 0);

    public static readonly IReadOnlyList<Point> Directions = [North, South, West, East];

    public static Point operator +(Point a, Point b) => new(a.X + b.X, a.Y + b.Y);
    public static Point operator -(Point a, Point b) => new(a.X - b.X, a.Y - b.Y);

    // How many steps apart, when you can't move diagonally.
    public int StepsTo(Point other) => Math.Abs(X - other.X) + Math.Abs(Y - other.Y);
}
```

### Step 3: `src/Cinderdeep.Core/Level.cs`

```csharp
using System.Text;

namespace Cinderdeep.Core;

public enum Tile { Wall, Floor, Lift }

// One floor of the data centre: a rectangle of tiles.
public sealed class Level
{
    private readonly Tile[] _tiles;    // row after row, in one array

    public Level(int width, int height)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(width);
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(height);
        (Width, Height) = (width, height);
        _tiles = new Tile[width * height];    // all Wall, because Wall is 0
    }

    public int Width { get; }
    public int Height { get; }

    // Everything outside the map is wall, so nobody has to check the edges.
    public Tile this[Point at]
    {
        get => Contains(at) ? _tiles[at.Y * Width + at.X] : Tile.Wall;
        set
        {
            if (!Contains(at)) throw new ArgumentOutOfRangeException(nameof(at), at, $"The level is {Width} by {Height}.");
            _tiles[at.Y * Width + at.X] = value;
        }
    }

    public bool Contains(Point at) => at.X >= 0 && at.X < Width && at.Y >= 0 && at.Y < Height;

    public bool IsOpen(Point at) => this[at] != Tile.Wall;

    public IEnumerable<Point> Points()
    {
        for (int y = 0; y < Height; y++)
            for (int x = 0; x < Width; x++)
                yield return new Point(x, y);
    }

    public static char Symbol(Tile tile) => tile switch
    {
        Tile.Wall => '#',
        Tile.Floor => '.',
        Tile.Lift => '>',
        _ => throw new ArgumentOutOfRangeException(nameof(tile), tile, "This tile has no symbol."),
    };

    private static Tile? FromSymbol(char symbol) => symbol switch
    {
        '#' => Tile.Wall,
        '.' => Tile.Floor,
        '>' => Tile.Lift,
        _ => null,
    };

    // Reads a level from a picture. A character that isn't a tile, such as @, marks a place on the floor.
    public static (Level Level, ILookup<char, Point> Marks) Parse(string picture)
    {
        string[] rows = picture.ReplaceLineEndings("\n").Trim('\n').Split('\n');
        var level = new Level(rows.Max(row => row.Length), rows.Length);
        var marks = new List<(char Mark, Point At)>();
        foreach (Point at in level.Points())
        {
            char symbol = at.X < rows[at.Y].Length ? rows[at.Y][at.X] : '#';    // a short row ends in wall
            Tile? tile = FromSymbol(symbol);
            level[at] = tile ?? Tile.Floor;
            if (tile is null) marks.Add((symbol, at));
        }
        return (level, marks.ToLookup(mark => mark.Mark, mark => mark.At));
    }

    public override string ToString()
    {
        var text = new StringBuilder();
        foreach (Point at in Points())
        {
            if (at.X == 0 && at.Y > 0) text.Append('\n');
            text.Append(Symbol(this[at]));
        }
        return text.ToString();
    }
}
```

### Step 4: `src/Cinderdeep/Program.cs`

`Terminal.cs` stays as it is. The program gets a map:

```csharp
using System.Text;
using Cinderdeep;
using Cinderdeep.Core;

(Level level, ILookup<char, Point> marks) = Level.Parse("""
    ########################################
    #......#...............#...............#
    #......#...............#...............#
    #..@...#...#########...#...#####.......#
    #..........#.......#.......#...#.......#
    #......#...#.......#...#...#...#.......#
    #####.##...#.......#...#...##.##.......#
    #..........#...........#...............#
    #..........#.......#...................#
    #......#...#########...#............>..#
    #......#...............#...............#
    ########################################
    """);
Point player = marks['@'].Single();
int moves = 0;

if (!Terminal.IsAvailable)
{
    Console.Error.WriteLine("Cinderdeep needs a real terminal window: it can't read keys from a file or a pipe.");
    return 2;
}

try
{
    using var terminal = new Terminal();
    while (level[player] != Tile.Lift)
    {
        terminal.Draw(Frame());
        ConsoleKeyInfo key = terminal.ReadKey();
        if (key.Key == ConsoleKey.Q || key is { Key: ConsoleKey.C, Modifiers: ConsoleModifiers.Control }) break;

        Point? step = key.Key switch
        {
            ConsoleKey.UpArrow or ConsoleKey.K => Point.North,
            ConsoleKey.DownArrow or ConsoleKey.J => Point.South,
            ConsoleKey.LeftArrow or ConsoleKey.H => Point.West,
            ConsoleKey.RightArrow or ConsoleKey.L => Point.East,
            _ => null,
        };
        if (step is { } direction && level.IsOpen(player + direction))
        {
            player += direction;
            moves++;
        }
    }
}
catch (Exception crash)
{
    // By now the window is back to normal, so this can be read.
    Console.Error.WriteLine($"Cinderdeep crashed. This is a bug:\n{crash}");
    return 1;
}

Console.WriteLine(level[player] == Tile.Lift ? $"You reached the lift in {moves} moves." : $"Moves made: {moves}");
return 0;

string Frame()
{
    var frame = new StringBuilder();
    foreach (Point at in level.Points())
    {
        if (at.X == 0 && at.Y > 0) frame.Append('\n');
        frame.Append(at == player ? '@' : Level.Symbol(level[at]));
    }
    return frame.Append($"\n\nMoves: {moves}   arrows or hjkl to move, q to quit").ToString();
}
```

Walk out of the first room and down the corridor:

```text
########################################
#......#...............#...............#
#......#...............#...............#
#......#...#########...#...#####.......#
#..........#.......#.......#...#.......#
#......#...#.......#...#...#...#.......#
#####@##...#.......#...#...##.##.......#
#..........#...........#...............#
#..........#.......#...................#
#......#...#########...#............>..#
#......#...............#...............#
########################################

Moves: 5   arrows or hjkl to move, q to quit
```

### Step 5: `tests/Cinderdeep.Tests/LevelTests.cs`

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class LevelTests
{
    [Fact]
    public void A_picture_becomes_a_level_and_back()
    {
        const string picture = """
            #####
            #..>#
            #####
            """;

        (Level level, _) = Level.Parse(picture);

        Assert.Equal((5, 3), (level.Width, level.Height));
        Assert.Equal(Tile.Lift, level[new Point(3, 1)]);
        Assert.Equal(picture.ReplaceLineEndings("\n"), level.ToString());
    }

    [Fact]
    public void Every_tile_survives_the_round_trip()
    {
        foreach (Tile tile in Enum.GetValues<Tile>())
        {
            (Level level, _) = Level.Parse(Level.Symbol(tile).ToString());
            Assert.Equal(tile, level[new Point(0, 0)]);
        }
    }

    [Fact]
    public void Other_characters_mark_places_on_the_floor()
    {
        (Level level, ILookup<char, Point> marks) = Level.Parse("""
            ######
            #@.dd#
            ######
            """);

        Assert.Equal(new Point(1, 1), marks['@'].Single());
        Assert.Equal([new Point(3, 1), new Point(4, 1)], marks['d']);
        Assert.Equal(Tile.Floor, level[new Point(1, 1)]);
    }

    [Theory]
    [InlineData(-1, 0)]
    [InlineData(0, -1)]
    [InlineData(5, 0)]
    [InlineData(0, 3)]
    public void Outside_the_map_is_wall(int x, int y)
    {
        var level = new Level(5, 3);
        foreach (Point at in level.Points()) level[at] = Tile.Floor;

        Assert.Equal(Tile.Wall, level[new Point(x, y)]);
        Assert.Throws<ArgumentOutOfRangeException>(() => level[new Point(x, y)] = Tile.Floor);
    }

    [Fact]
    public void Short_rows_are_filled_up_with_wall()
    {
        (Level level, _) = Level.Parse("....\n..");

        Assert.Equal("....\n..##", level.ToString());
    }
}
```

```bash
dotnet test
```

```text
Passed!  - Failed:     0, Passed:     8, Skipped:     0, Total:     8
```

## How it works

### A point is a value

`Point` is a `readonly record struct`:

- **struct**: it's two numbers, copied like a number. A level has over a thousand points, and none of them is an object the garbage collector has to look after.
- **record**: `==`, `GetHashCode` and `ToString` come for free, and compare X and Y. So a `Point` works in a `HashSet` or as a `Dictionary` key.
- **readonly**: nobody can change half of it. You make a new one, as you would with a number.

The `+` operator makes the rest of the code read like the idea: `player + Point.North`.

`X` grows to the right and `Y` grows **downwards**, because that's the order in which text is written. North is therefore `Y - 1`. Mixing that up is the classic first bug in any grid game. Here it can only be wrong in one place, so it's quickly found.

### Two dimensions in one array

`_tiles` is a plain array, row after row. For a level 5 wide:

| Point | Calculation | Index |
|---|---|---|
| (0, 0) | 0 × 5 + 0 | 0 |
| (4, 0) | 0 × 5 + 4 | 4 |
| (0, 1) | 1 × 5 + 0 | 5 |
| (3, 2) | 2 × 5 + 3 | 13 |

C# also has real two-dimensional arrays, `Tile[,]`. One array is simpler to copy and compare, and the calculation is hidden in a single place anyway: the **indexer**, `this[Point at]`. Outside `Level`, you write `level[point]` and never think about it.

### Outside is wall

Reading outside the map gives `Wall`. That one decision removes an edge check from all the code that follows: walking, seeing, path finding. *Writing* outside the map is always a mistake, so that throws an exception.

> [!PITFALL]
> **Without `Contains`, the calculation can give a valid index for an invalid point.** In a map 5 wide, the point (5, 0) becomes index 5. That's a real tile: (0, 1), on the next row. No exception, just a player who walks out on the right and comes in on the left. The test `Outside_the_map_is_wall` covers all four sides.

### The core has no console

Try `Console.WriteLine` in `Level.cs`: it compiles. Nothing stops you except the rule, so be strict with yourself. What you get for it is in the tests: eight of them, in under a tenth of a second, without a window.

> [!INTERVIEW]
> "How do you make code testable?" Separate what it decides from what it touches. Decisions go in classes that get values and give values. The console, files, clocks and networks stay in a thin layer around them.

> [!CHALLENGE]
> 1. Add a `Door` to the `Tile` enum, and only there. Build, then run the tests. Who notices? Now finish it, with `+` as its symbol.
> 2. Write `IEnumerable<Point> Find(Tile tile)` for `Level`, and a test for it.

> [!CHECK]
> - Why does `new Tile[width * height]` give a level full of walls?
> - What's the index of (2, 3) in a level that's 10 wide?
> - Why is `Point` a struct and `Level` a class?
> - Which project may use `Console`?

## Solution: a door, and finding tiles

Try the challenge before reading this.

**1.** It builds, with no warning at all. The tests notice:

```text
Failed Cinderdeep.Tests.LevelTests.Every_tile_survives_the_round_trip
 System.ArgumentOutOfRangeException : This tile has no symbol. (Parameter 'tile')
```

That test goes through *every* value of the enum, including ones that didn't exist when it was written. Add `Tile.Door => '+'` to `Symbol` and `'+' => Tile.Door` to `FromSymbol`, and it passes. If you forget the second one, it fails again.

**2.**

```csharp
public IEnumerable<Point> Find(Tile tile) => Points().Where(at => this[at] == tile);
```

```csharp
[Fact]
public void Find_gives_every_place_with_that_tile()
{
    (Level level, _) = Level.Parse(">.#\n..>");

    Assert.Equal([new Point(0, 0), new Point(2, 1)], level.Find(Tile.Lift));
}
```

You can take the door out again. The game won't use it.

## Checkpoint

D1 done: levels are data, read from pictures, in a core that can be tested without a window. Next: **D2, Turns**, where you're no longer alone.
