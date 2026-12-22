---
title: "L15: Errors"
group: "Arc 4: Robustness"
summary: Exceptions, try/catch/finally, custom exceptions, and when to use a Result union instead.
---
## Why

The map lives inside `Program.cs`. Move it to a text file, and anyone can draw their own caves without touching the code.

But a file is something you don't control. It might not be there. It might have an `x` where no room is called `x`. It might be empty. Right now, a missing file would greet the player with this:

```text
Unhandled exception. System.IO.FileNotFoundException: Could not find file '/home/ari/PocketQuest/nothere.txt'.
   at Interop.ThrowExceptionForIoErrno(ErrorInfo errorInfo, String path, Boolean isDirError)
   ...
```

That's useful to you and useless to them. This lesson is about telling two kinds of trouble apart, and dealing with each in the right place.

## Pseudocode

- `MapReader.Load(path)` reads a map file and builds the dungeon. If the map is wrong, it throws a `MapException` with the line and column.
- `Program.cs` catches what it can explain, prints one clear sentence, and ends with exit code 1.
- Walking into rock and finding a locked door are **not** errors. They happen all the time. `Move` returns a `MoveResult`: moved, locked or blocked.

## Walkthrough

This lesson starts from the end of L14, and uses .NET 11 (`dotnet --version` should start with 11).

### Step 1: `maps/caves.txt`, the map

Make a folder called `maps` next to `Program.cs`, with this file in it:

```text
  a K
g.f.g
s . b
@.s
```

The program runs from its `bin` folder, so the map has to be copied there. Your `PocketQuest.csproj` becomes:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>

  <ItemGroup>
    <None Update="maps/**" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>

</Project>
```

### Step 2: `MapException.cs`

```csharp
namespace PocketQuest;

// The map file has a mistake in it, and this says where.
// meaning: ": Exception" = a new kind of exception, so a catch can ask for exactly this one.
public sealed class MapException : Exception
{
    public int Line { get; }
    public int Column { get; }

    public MapException(string problem, int line, int column, Exception? inner = null)
        : base($"Line {line}, column {column}: {problem}", inner)
    {
        Line = line;
        Column = column;
    }
}
```

`: base(...)` gives the message to `Exception`, which stores it in `Message`.

### Step 3: `MapReader.cs`

`Build` and `CreateRoom` move here from `Program.cs`. Delete them there.

```csharp
namespace PocketQuest;

// Turns a text map into a dungeon. A space is solid rock, and @ is the start.
public static class MapReader
{
    // Throws MapException if the map is wrong, and IOException if the file can't be read.
    public static Dungeon Load(string path) => Build(File.ReadAllLines(path));

    public static Dungeon Build(IReadOnlyList<string> rows)
    {
        ArgumentNullException.ThrowIfNull(rows);
        Dictionary<(int X, int Y), Room> rooms = [];
        (int X, int Y)? start = null;
        for (int y = 0; y < rows.Count; y++)
        {
            for (int x = 0; x < rows[y].Length; x++)
            {
                char symbol = rows[y][x];
                if (symbol == ' ') continue;
                if (symbol == '@')
                {
                    if (start is not null) throw new MapException("a second @. There can only be one start.", y + 1, x + 1);
                    start = (x, y);
                }
                try
                {
                    rooms[(x, y)] = CreateRoom(symbol);
                }
                catch (ArgumentOutOfRangeException ex)
                {
                    // meaning: the last argument is the inner exception: what really happened, kept for whoever debugs this.
                    throw new MapException($"no room is called '{symbol}'.", y + 1, x + 1, ex);
                }
            }
        }
        if (start is null) throw new MapException("the map has no @, so there's nowhere to start.", Math.Max(1, rows.Count), 1);
        return new Dungeon(rooms, start.Value);
    }

    private static Room CreateRoom(char symbol) => symbol switch
    {
        '@' => new Room("The cave mouth"),
        '.' => new Room("A bare passage"),
        'f' => new Room("An old camp", hasFire: true),
        's' => new Room("A dripping cellar", Enemy.Spawn(EnemyKind.Slime)),
        'g' => new Room("A guard post", Enemy.Spawn(EnemyKind.Goblin)) { Crate = new Crate(durability: 10, gold: 25) },
        'a' => new Room("An armoury") { Items = { new Weapon("Iron Axe", 5), new Bandage(), new Key("throne") } },
        'b' => new Room("A ruined chapel") { Items = { new Weapon("Silver Blade", 12), new Potion(25) } },
        'K' => new Room("The throne room", Enemy.Spawn(EnemyKind.Skeleton, elite: true)) { IsExit = true, NeedsKey = "throne" },
        _ => throw new ArgumentOutOfRangeException(nameof(symbol), symbol, "Unknown room.")
    };
}
```

### Step 4: `MoveResult.cs`

```csharp
namespace PocketQuest;

// What can happen when you try to walk somewhere. None of these is an error: they're all part of the game.
public sealed record Moved(Room Room);
public sealed record Locked(string Key);
public sealed record Blocked;

// meaning: union = a value that is exactly one of these types, and the compiler knows the whole list.
public union MoveResult(Moved, Locked, Blocked);
```

### Step 5: `Dungeon.cs`

`TryMove` could only say yes or no. Replace it with:

```csharp
// hasKey answers "does the hero have the key with this name?"
public MoveResult Move(Direction direction, Func<string, bool> hasKey)
{
    ArgumentNullException.ThrowIfNull(hasKey);
    if (Look(direction) is not Room room) return new Blocked();
    if (room.NeedsKey is string key && !hasKey(key)) return new Locked(key);

    _previous = Position;
    Position = Neighbour(Position, direction);
    _visited.Add(Position);    // does nothing if it's already there
    return new Moved(room);
}
```

The method says it returns a `MoveResult`, and you return a `Blocked`. C# wraps it for you.

### Step 6: `Program.cs`

Replace the `string[] map` at the top with:

```csharp
// meaning: args = the words typed after the program's name. "dotnet run -- my-map.txt" plays another map.
string path = args.Length > 0 ? args[0] : Path.Combine(AppContext.BaseDirectory, "maps", "caves.txt");
Dungeon dungeon;
```

```csharp
try
{
    dungeon = MapReader.Load(path);
}
```

```csharp
catch (MapException ex)
{
    Console.WriteLine($"There's a mistake in {Path.GetFileName(path)}. {ex.Message}");
    return 1;
}
```

```csharp
// meaning: when = an exception filter: only catch it if this is true.
catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
{
    Console.WriteLine($"Can't read the map. {ex.Message}");
    return 1;
}
```

Those four pieces follow each other directly. Delete `Dungeon dungeon = Build(map);` further down. After the last `Console.WriteLine` of the main part, before the methods, add:

```csharp
return 0;
```

`return` in `Program.cs` sets the **exit code**, the number a program leaves behind for whoever started it. 0 means it went well.

And `Move` asks what happened:

```csharp
void Move(Direction direction)
{
    string? problem = dungeon.Move(direction, hero.HasKey) switch
    {
        Moved => null,
        Locked locked => $"The door is locked. You need the {locked.Key} key.",
        Blocked => "Solid rock."
    };
    if (problem is not null) Console.WriteLine(problem);
}
```

Play it once to see that nothing changed. Then break it on purpose. Put this in `bad.txt`:

```text
@.
.x
```

```bash
dotnet run -- bad.txt
```

```text
There's a mistake in bad.txt. Line 2, column 2: no room is called 'x'.
```

```bash
dotnet run -- nothere.txt
```

```text
Can't read the map. Could not find file '/home/ari/PocketQuest/nothere.txt'.
```

Try an empty file too, and a map with two `@`.

### Step 7: The lab (a scratch `Program.cs`, run with `dotnet run -c Release`)

```csharp
using System.Diagnostics;
using PocketQuest;

// Which catch? The first one that fits.
foreach (string name in new[] { "missing.txt", "bad.txt", "fine.txt" })
{
    try
    {
        Console.WriteLine($"opening {name}");
        Open(name);
        Console.WriteLine("  it worked");
    }
    catch (FileNotFoundException ex)
    {
        Console.WriteLine($"  no such file: {ex.FileName}");
    }
    catch (MapException ex) when (ex.Line > 100)
    {
        Console.WriteLine("  never here: the filter says no");
    }
    catch (MapException ex)
    {
        Console.WriteLine($"  {ex.Message} (because: {ex.InnerException?.GetType().Name})");
    }
    finally
    {
        Console.WriteLine("  closing");
    }
}

// throw or throw ex?
try { Trap.Rethrow(); } catch (Exception ex) { Console.WriteLine("throw;     " + Where(ex)); }
try { Trap.RethrowEx(); } catch (Exception ex) { Console.WriteLine("throw ex;  " + Where(ex)); }

// A result instead of an exception.
Dungeon dungeon = MapReader.Build(["@g"]);
foreach (Direction direction in new[] { Direction.West, Direction.East })
{
    string text = dungeon.Move(direction, _ => false) switch
    {
        Moved moved => $"now in {moved.Room.Name}",
        Locked locked => $"needs the {locked.Key} key",
        Blocked => "solid rock"
    };
    Console.WriteLine($"{direction}: {text}");
}

// What does throwing cost?
Console.WriteLine($"10,000 failed Parse:    {Time(() => { try { int.Parse("x"); } catch (FormatException) { } }):F1} ms");
Console.WriteLine($"10,000 failed TryParse: {Time(() => int.TryParse("x", out _)):F1} ms");

static void Open(string name)
{
    if (name == "missing.txt") throw new FileNotFoundException("Not here.", name);
    if (name == "bad.txt") MapReader.Build(["@.", ".x"]);
}

static string Where(Exception ex) =>
    string.Join(" < ", new StackTrace(ex).GetFrames().Select(frame => frame.GetMethod()?.Name).Where(name => name is "Dig" or "Rethrow" or "RethrowEx"));

static double Time(Action work)
{
    var watch = Stopwatch.StartNew();
    for (int i = 0; i < 10_000; i++) work();
    return watch.Elapsed.TotalMilliseconds;
}

static class Trap
{
    static void Dig() => throw new InvalidOperationException("The floor gives way.");

    public static void Rethrow()
    {
        try { Dig(); }
        catch (InvalidOperationException) { throw; }
    }

    public static void RethrowEx()
    {
        try { Dig(); }
        catch (InvalidOperationException ex) { throw ex; }
    }
}
```

```text
opening missing.txt
  no such file: missing.txt
  closing
opening bad.txt
  Line 2, column 2: no room is called 'x'. (because: ArgumentOutOfRangeException)
  closing
opening fine.txt
  it worked
  closing
throw;     Dig < Rethrow
throw ex;  RethrowEx
West: solid rock
East: now in A guard post
10,000 failed Parse:    35.8 ms
10,000 failed TryParse: 0.3 ms
```

Your times will differ, but not by enough to close that gap. The compiler also warns about `throw ex;`, and you're about to see why.

## How it works

### What `throw` does

`throw` stops the method, right there. Then it stops the method that called it, and the one that called that, until it reaches a `try` with a `catch` that fits. If there's none, the program ends. That climb is called **unwinding the stack**.

So `CreateRoom` doesn't need to know who can explain the problem to the player, and nothing in between has to pass an error code along.

### Which `catch` runs

They're tried from top to bottom, and only the **first** one that fits runs. A `catch (Exception)` fits everything, so it has to come last. The compiler checks:

```text
error CS0160: A previous catch clause already catches all exceptions of this or of a super type ('Exception')
```

A **filter**, `when (...)`, makes a `catch` pickier. If it says `false`, the search goes on as if that `catch` weren't there. It's how you handle two unrelated types in one place: `when (ex is IOException or UnauthorizedAccessException)`.

`finally` runs on every way out: success, a caught exception, an uncaught one that something further out catches, or a `return`. Use it to put things back as they were, like the listener in `Fight`.

### `throw` against `throw ex`

Sometimes you catch an exception, do something, and send it on. The **stack trace** is the list of methods that shows where it came from:

- `throw;` keeps it. The lab shows `Dig < Rethrow`: the trouble was in `Dig`.
- `throw ex;` starts a new one. `Dig` is gone, and you'd be looking in the wrong place.

If you want to add information, throw a new exception and pass the old one along as the **inner exception**, as `MapReader` does. Then both stories survive.

### Your own exception, or one from .NET?

Use a built-in one when it says what you mean:

| Situation | Exception |
|---|---|
| An argument is wrong | `ArgumentException`, `ArgumentNullException`, `ArgumentOutOfRangeException` |
| It's the wrong moment for this call | `InvalidOperationException` |
| Text has the wrong format | `FormatException` |

Write your own when the caller needs to **catch exactly this**, or needs details that no built-in one has. `MapException` passes both tests: `Program.cs` treats it differently from a missing file, and it carries a line and a column.

> [!PITFALL]
> **Don't catch what you can't handle.** `catch (Exception) { }` makes the error message disappear, and leaves the problem. A bug that would have shown itself on this line turns up ten minutes later as something strange. Catch the types you have an answer for, and let the rest through.

### Exception or result?

Ask: *is this part of the plan?*

- A map file with a mistake in it shouldn't happen. The code that finds it can't fix it. **Throw.**
- Walking into rock is ordinary. The caller always has to deal with it. **Return it.**

A return value can't be overlooked as easily. `MoveResult` is a **union**: a value that is exactly one of the types you listed. A `switch` over it needs no `_` line, because the compiler knows the whole list. Leave out `Locked`, and it warns you (CS8509) that a case is missing. If you add a fourth outcome next month, that warning takes you to every place that needs to change.

An exception isn't in the method's signature, so nothing reminds you. That's why `Load` has a comment that says what it throws.

There's a speed difference too, and the lab measured it: a failed `int.Parse` took about 100 times as long as a failed `int.TryParse`. For one bad map, nobody notices. In a loop over a million lines, they do. That's what the `Try...` methods are for.

> [!INTERVIEW]
> "What's the difference between `throw` and `throw ex`?" `throw` keeps the original stack trace, and `throw ex` resets it to this line. Often followed by: "When would you *not* use an exception?" When the failure is an expected outcome that the caller has to handle anyway, such as wrong user input. Return a result, or use the `Try` pattern.

> [!CHALLENGE]
> 1. Write `ReadAmount(string text, int max)`, for a shop that asks how much gold you'll pay. It returns a union: an `Amount` with the gold, or a `BadInput` that says why. No exceptions.
> 2. Give `MapReader` a `TryLoad(path, out dungeon, out problem)` that returns `false` and a message instead of throwing. Don't write the reading code twice.
> 3. Think about it: is there *any* good place for `catch (Exception ex)`?

> [!CHECK]
> - Two `catch` blocks fit. Which one runs?
> - What's an inner exception for?
> - When does `finally` run?
> - Why is a locked door a `MoveResult` and not an exception?

## Solution: a result, and `TryLoad`

Try the challenge before reading this.

**1.**

```csharp
static AmountResult ReadAmount(string text, int max)
{
    if (!int.TryParse(text, out int gold)) return new BadInput($"'{text}' isn't a whole number.");
    if (gold < 1 || gold > max) return new BadInput($"Type a number from 1 to {max}.");
    return new Amount(gold);
}
```

```csharp
public sealed record Amount(int Gold);
public sealed record BadInput(string Why);
public union AmountResult(Amount, BadInput);
```

With `max` 50, the answers to `12`, `0` and `lots` print like this:

```text
12g
Type a number from 1 to 50.
'lots' isn't a whole number.
```

**2.** Let `Load` do the work, and turn its exceptions into an answer:

```csharp
public static bool TryLoad(string path, [NotNullWhen(true)] out Dungeon? dungeon, [NotNullWhen(false)] out string? problem)
{
    dungeon = null;
    problem = null;
    try
    {
        dungeon = Load(path);
        return true;
    }
    catch (Exception ex) when (ex is MapException or IOException or UnauthorizedAccessException)
    {
        problem = ex.Message;
        return false;
    }
}
```

`NotNullWhen` (add `using System.Diagnostics.CodeAnalysis;`) tells the compiler which of the two is safe to use after the check.

**3.** Yes, one: the outermost edge of the program. A server catches everything around each request, logs it with the full stack trace, and answers "something went wrong", so one bad request doesn't stop the rest. The difference from the pitfall is that it *reports* the problem. You'll build that in L23.

## Checkpoint

L15 done: maps come from files, mistakes in them are explained with a line and a column, and ordinary outcomes are values the compiler makes you handle. Next: **L16, Save game**, so closing the program doesn't cost you your Silver Blade.
