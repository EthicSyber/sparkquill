---
title: Methods and parameters
group: Basics
summary: Declaring methods, return values, optional and named arguments, params, ref/out/in, overloading, local functions and recursion.
---
## Anatomy of a method

```csharp
//  access  modifiers  return type  name     parameters
    public  static     int          Clamp(   int value, int min, int max)
    {
        if (value < min) return min;
        return value > max ? max : value;
    }

public static int Square(int x) => x * x;      // expression body: one expression, no braces
public void Log(string message) { }            // void: returns nothing
```

In a top-level `Program.cs` you can write `static int Square(int x) => x * x;` anywhere among the statements; it becomes a local function of the hidden `Main`.

## Optional and named arguments

```csharp
static string Greet(string name, string greeting = "Hello", bool shout = false)
{
    string text = $"{greeting}, {name}!";
    return shout ? text.ToUpperInvariant() : text;
}

Greet("Ash");                        // Hello, Ash!
Greet("Ash", "Yo");                  // Yo, Ash!
Greet("Ash", shout: true);           // HELLO, ASH!  skip the middle one by naming
Greet(greeting: "Hey", name: "Bo");  // any order when named
```

Defaults must be compile-time constants (`null`, numbers, strings, `default`).

## params: any number of arguments

```csharp
static int Sum(params int[] values) => values.Sum();
Sum();            // 0
Sum(1, 2, 3);     // 6
Sum([4, 5]);      // also fine

static void Log(string format, params ReadOnlySpan<object?> args) { }   // C# 13+: any collection type, no array allocation
```

## ref, out and in

| Modifier | Caller writes | The method may | Typical use |
|---|---|---|---|
| (none) | `F(x)` | read a copy | almost everything |
| `ref` | `F(ref x)` | read and change the caller's variable | swapping, big structs you update |
| `out` | `F(out var x)` | must assign before returning | `TryParse` patterns |
| `in` | `F(in x)` or `F(x)` | read only, no copy | large readonly structs |

```csharp
static void Swap(ref int a, ref int b) => (a, b) = (b, a);
int x = 1, y = 2;
Swap(ref x, ref y);                         // x = 2, y = 1

static bool TryParseLevel(string text, out int level)
{
    level = 0;
    return int.TryParse(text, out level) && level is >= 1 and <= 50;
}
if (TryParseLevel("12", out int lvl)) Console.WriteLine(lvl);
```

> [!PYTHON]
> Python has no `ref`/`out`; you'd return a tuple. C# can do that too (see [tuples](/reference/tuples-and-deconstruction)), and modern code often prefers it to `out` except in `TryX` methods.

## Overloading

```csharp
static double Area(double radius) => Math.PI * radius * radius;
static double Area(double width, double height) => width * height;

Area(2);        // circle
Area(2, 3);     // rectangle
```

Overloads must differ in parameter types or count; the return type alone isn't enough (CS0111).

## Local functions and recursion

```csharp
static long Factorial(int n)
{
    if (n < 0) throw new ArgumentOutOfRangeException(nameof(n));
    return Go(n);

    static long Go(int k) => k <= 1 ? 1 : k * Go(k - 1);   // static: can't capture locals by accident
}
```

Deep recursion (tens of thousands of levels) can overflow the stack, which crashes the process; use a loop or an explicit `Stack<T>` for deep trees.

## Returning several things

```csharp
static (int Min, int Max) Range(IEnumerable<int> xs) => (xs.Min(), xs.Max());
var (lo, hi) = Range([4, 9, 1]);         // lo = 1, hi = 9
```

## Generic methods

```csharp
static T Pick<T>(IReadOnlyList<T> items) => items[Random.Shared.Next(items.Count)];
string colour = Pick(["red", "green"]);  // T inferred as string
```

More in [generics](/reference/generics).

> [!TIP]
> Keep methods short enough to read without scrolling, name them with a verb (`LoadSave`, `TryMove`), and prefer returning values over changing parameters.
