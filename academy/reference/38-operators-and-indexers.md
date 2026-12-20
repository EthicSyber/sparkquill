---
title: Operator overloading, indexers and conversions
group: Types and objects
summary: Giving your own types +, ==, comparison and conversion operators, writing indexers, implementing IEquatable and IComparable, and generic math.
---
## Arithmetic operators

```csharp
public readonly record struct Vec(double X, double Y)
{
    public static Vec operator +(Vec a, Vec b) => new(a.X + b.X, a.Y + b.Y);
    public static Vec operator -(Vec a, Vec b) => new(a.X - b.X, a.Y - b.Y);
    public static Vec operator *(Vec v, double k) => new(v.X * k, v.Y * k);
    public static Vec operator -(Vec v) => new(-v.X, -v.Y);           // unary minus
    public double Length => Math.Sqrt(X * X + Y * Y);
}

var move = new Vec(1, 2) + new Vec(3, 4) * 2;    // (7, 10)
move += new Vec(1, 1);                            // += comes free from +
```

Operators are `public static`, and at least one parameter must be the type itself. You can't invent new symbols or overload `&&`, `||`, `=`, `.` or `?:`.

## Equality

Records and record structs already implement `==`, `!=`, `Equals` and `GetHashCode` by value. For a plain class or struct, implement them together:

```csharp
public sealed class Sku(string code) : IEquatable<Sku>
{
    public string Code { get; } = code.ToUpperInvariant();

    public bool Equals(Sku? other) => other is not null && Code == other.Code;
    public override bool Equals(object? obj) => Equals(obj as Sku);
    public override int GetHashCode() => Code.GetHashCode();
    public static bool operator ==(Sku? a, Sku? b) => a is null ? b is null : a.Equals(b);
    public static bool operator !=(Sku? a, Sku? b) => !(a == b);
}
```

> [!PITFALL]
> Override `Equals` without `GetHashCode` and your objects break as dictionary keys and in `HashSet<T>` (warning CS0659).

## Ordering with IComparable

```csharp
public readonly record struct Version3(int Major, int Minor, int Patch) : IComparable<Version3>
{
    public int CompareTo(Version3 o) =>
        (Major, Minor, Patch).CompareTo((o.Major, o.Minor, o.Patch));   // tuples compare in order

    public static bool operator <(Version3 a, Version3 b) => a.CompareTo(b) < 0;
    public static bool operator >(Version3 a, Version3 b) => a.CompareTo(b) > 0;
    public static bool operator <=(Version3 a, Version3 b) => a.CompareTo(b) <= 0;
    public static bool operator >=(Version3 a, Version3 b) => a.CompareTo(b) >= 0;
}

List<Version3> vs = [new(1, 10, 0), new(1, 2, 3)];
vs.Sort();                         // uses CompareTo
```

## Conversions

```csharp
public readonly record struct Celsius(double Degrees)
{
    public static implicit operator Celsius(double d) => new(d);          // safe, no data lost
    public static explicit operator int(Celsius c) => (int)Math.Round(c.Degrees);  // lossy: needs a cast
}

Celsius t = 21.5;          // implicit
int whole = (int)t;        // explicit
```

Use `implicit` only when the conversion can't fail and loses nothing.

## Indexers

```csharp
public class Grid<T>(int width, int height)
{
    private readonly T[] _cells = new T[width * height];

    public T this[int x, int y]
    {
        get => _cells[Index(x, y)];
        set => _cells[Index(x, y)] = value;
    }

    public T this[(int X, int Y) p]                 // overloads by parameter type
    {
        get => this[p.X, p.Y];
        set => this[p.X, p.Y] = value;
    }

    private int Index(int x, int y)
    {
        if ((uint)x >= (uint)width || (uint)y >= (uint)height)
            throw new ArgumentOutOfRangeException(nameof(x), $"({x}, {y}) is off the grid.");
        return y * width + x;
    }
}

var map = new Grid<char>(10, 5);
map[2, 3] = '#';
```

Give a type a `Count` (or `Length`) property and an `int` indexer, and `^1` works on it. Add a `Slice(int start, int length)` method and ranges like `[1..3]` work too.

## Generic math (C# 11+)

```csharp
static T Average<T>(IReadOnlyList<T> xs) where T : INumber<T>
{
    T sum = T.Zero;
    foreach (T x in xs) sum += x;
    return sum / T.CreateChecked(xs.Count);
}

Average([1.5, 2.5]);    // 2   (double)
Average([2, 4, 9]);     // 5   (int)
```

`INumber<T>` lives in `System.Numerics`; it's how `Math`-style code works for every numeric type at once.
