---
title: Tuples and deconstruction
group: Basics
summary: Value tuples with named elements, returning several values, deconstructing tuples and records, swapping, and when to use a record instead.
---
## Creating tuples

```csharp
(string, int) a = ("Ash", 10);                 // a.Item1, a.Item2
(string Name, int Hp) hero = ("Ash", 10);      // hero.Name, hero.Hp
var pos = (X: 3, Y: 4);                        // names inferred from the labels
var p2 = (hero.Name, hero.Hp);                 // names inferred: p2.Name, p2.Hp
```

Tuples are **value types** (`System.ValueTuple`): copied on assignment, compared by value.

```csharp
(1, "a") == (1, "a")     // true
```

## Returning several values

```csharp
static (int Wins, int Losses) Tally(IEnumerable<bool> results)
{
    int wins = results.Count(r => r);
    return (wins, results.Count() - wins);
}

var t = Tally([true, false, true]);
Console.WriteLine($"{t.Wins}-{t.Losses}");     // 2-1
```

## Deconstruction

```csharp
var (wins, losses) = Tally([true, true]);       // two new variables
(int w, _) = Tally([false]);                     // discard what you don't need

int x = 1, y = 2;
(x, y) = (y, x);                                 // swap without a temp

foreach (var (name, score) in scores)            // Dictionary entries deconstruct too
    Console.WriteLine($"{name}: {score}");
```

Records with positional parameters deconstruct for free:

```csharp
record Point(int X, int Y);
var (px, py) = new Point(3, 4);
```

Add deconstruction to your own class with a `Deconstruct` method:

```csharp
class Rgb(byte r, byte g, byte b)
{
    public void Deconstruct(out byte red, out byte green, out byte blue) => (red, green, blue) = (r, g, b);
}
var (r, g, b) = new Rgb(255, 128, 0);
```

## Tuples in patterns

```csharp
string Rps(string a, string b) => (a, b) switch
{
    ("rock", "scissors") or ("scissors", "paper") or ("paper", "rock") => "win",
    var (l, r) when l == r => "draw",
    _ => "lose",
};
```

## Tuple or record?

| Use a tuple when | Use a record when |
|---|---|
| the values live for one or two lines | the shape is passed around or stored |
| it's a private helper's return value | it's part of a public API |
| names are obvious from context | you want methods, validation or `ToString` |

> [!PYTHON]
> C# tuples feel like Python tuples with optional names, like a `NamedTuple` that needs no class. Unlike Python they have a fixed type per position: `(string, int)` can't hold `(int, int)`.
