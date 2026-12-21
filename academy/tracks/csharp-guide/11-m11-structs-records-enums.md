---
title: "M11: Structs, records and enums"
group: "Part 2: Object-oriented C#"
summary: Value vs reference types in depth, structs, records and with, equality, enums and flags, tuples and deconstruction.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Value types vs reference types: copying vs sharing, and passing to methods
- `struct` and `readonly struct`, and when they're the right choice
- `record` and `record struct`: value equality, `with` and printing for free
- Enums, `[Flags]`, and parsing safely
- Tuples and deconstruction
- How to choose between class, struct and record

## Copy or share?

Every C# type is either a **reference type** or a **value type**.

| | Reference types | Value types |
|---|---|---|
| Examples | `class`, `record`, `string`, arrays, `List<T>` | `int`, `double`, `bool`, `DateTime`, `struct`, `enum`, tuples |
| A variable holds | an arrow to an object | the data itself |
| `b = a` | both point at one object | `b` is an independent copy |
| Can be `null`? | yes (`string?`) | only as `int?` |

```csharp
var c1 = new PointClass { X = 1 };
var c2 = c1;  c2.X = 9;
Console.WriteLine(c1.X);    // 9: shared

var s1 = new PointStruct { X = 1 };
var s2 = s1;  s2.X = 9;
Console.WriteLine(s1.X);    // 1: copied

class PointClass { public int X; }
struct PointStruct { public int X; }
```

The same thing happens when you pass a value to a method: a struct arrives as a copy, so the method can't change the caller's variable (unless you use `ref`, Module 7).

## Structs

A **struct** is a small value type. Good structs are:

- small (a few fields, roughly 16 bytes or less),
- logically one value (a point, a colour, an amount of money),
- **immutable**: mark them `readonly` so nothing can change after creation.

```csharp
public readonly struct Rgb
{
    public byte R { get; }
    public byte G { get; }
    public byte B { get; }

    public Rgb(byte r, byte g, byte b) => (R, G, B) = (r, g, b);

    public Rgb Darker() => new((byte)(R * 0.8), (byte)(G * 0.8), (byte)(B * 0.8));   // returns a new value
    public override string ToString() => $"#{R:X2}{G:X2}{B:X2}";
}

var orange = new Rgb(255, 128, 0);
Console.WriteLine($"{orange} → {orange.Darker()}");    // #FF8000 → #CC6600
```

> [!PITFALL]
> Mutable structs cause confusing bugs: `list[0].X = 5` won't compile for a `List<PointStruct>` (CS1612) because `list[0]` returns a **copy**. Keep structs `readonly` and you never meet this.

## Records

A **record** is a type built for data. One line gives you a constructor, read-only properties, value equality, a readable `ToString`, deconstruction and `with`:

```csharp
public record Product(string Sku, string Name, decimal Price);

var a = new Product("P-1", "Lamp", 19.99m);
var b = new Product("P-1", "Lamp", 19.99m);

Console.WriteLine(a == b);                 // True: same values = equal
Console.WriteLine(ReferenceEquals(a, b));  // False: still two objects
Console.WriteLine(a);                      // Product { Sku = P-1, Name = Lamp, Price = 19.99 }

var sale = a with { Price = 14.99m };      // copy with one change; a is untouched
var (sku, name, price) = sale;             // deconstruct
```

Records can have a body with extra members and validation:

```csharp
public record Product(string Sku, string Name, decimal Price)
{
    public decimal Price { get; init; } = Price >= 0 ? Price : throw new ArgumentOutOfRangeException(nameof(Price));
    public bool IsCheap => Price < 10m;
}
```

| Kind | Type | Equality |
|---|---|---|
| `record` (or `record class`) | reference | by value |
| `record struct` | value | by value |
| `readonly record struct` | value, immutable | by value |
| `class` | reference | by reference (same object) |
| `struct` | value | by value (field by field, slower unless you override) |

Use `readonly record struct` for tiny values like money or coordinates:

```csharp
public readonly record struct Money(decimal Amount, string Currency)
{
    public static Money operator +(Money x, Money y) =>
        x.Currency == y.Currency ? new(x.Amount + y.Amount, x.Currency)
                                 : throw new InvalidOperationException("Currencies differ.");
    public override string ToString() => $"{Amount:0.00} {Currency}";
}
```

## Enums

An **enum** is a named set of integer constants. Use one whenever a value is "one of a fixed list".

```csharp
public enum Category { Electronics, Books, Garden, Toys }    // 0, 1, 2, 3

Category c = Category.Books;
Console.WriteLine(c);              // Books
Console.WriteLine((int)c);         // 1

string label = c switch
{
    Category.Electronics => "⚡",
    Category.Books => "📚",
    _ => "📦",
};
```

### Parsing safely

```csharp
if (Enum.TryParse("garden", ignoreCase: true, out Category parsed) && Enum.IsDefined(parsed))
    Console.WriteLine(parsed);     // Garden

Enum.TryParse("42", out Category weird);   // ⚠ succeeds! weird == (Category)42
```

> [!PITFALL]
> `Enum.TryParse` accepts any number, even one with no name. Always add `Enum.IsDefined` when the text comes from a user or a file.

### Flags

When a value can be **several** options at once, use `[Flags]` with powers of two:

```csharp
[Flags]
public enum Tag { None = 0, Sale = 1, New = 2, Fragile = 4, Heavy = 8 }

Tag t = Tag.New | Tag.Fragile;     // combine with |
Console.WriteLine(t);              // New, Fragile
Console.WriteLine(t.HasFlag(Tag.Fragile));   // True
t &= ~Tag.Fragile;                 // remove a flag
```

## Tuples and deconstruction

For a quick group of values that doesn't deserve a type, use a tuple:

```csharp
static (int Count, decimal Total) Summarise(Product[] items)
{
    decimal total = 0;
    foreach (var p in items) total += p.Price;
    return (items.Length, total);
}

var (count, total) = Summarise([new("A", "Lamp", 20m), new("B", "Mug", 5m)]);
```

More in [tuples and deconstruction](/reference/tuples-and-deconstruction).

## Choosing

| You're modelling | Use |
|---|---|
| a thing with identity that changes over time (an account, a player) | `class` |
| data compared by its values (a product line, a DTO, an event) | `record` |
| a tiny immutable value (money, a coordinate, a colour) | `readonly record struct` |
| one of a fixed list of names | `enum` |
| several on/off options | `[Flags] enum` |
| a throwaway pair from a method | tuple |

> [!NOTE]
> A `record` is a data class with value equality, and `with` makes a changed copy. An `enum` is a set of named numbers, and `[Flags]` lets one value hold several of them at once.

## Practice

**1.** Make a `readonly record struct Point(int X, int Y)` with a `DistanceTo(Point other)` method. Show that two points with the same coordinates are equal and work as dictionary keys.

:::solution
```csharp
var visits = new Dictionary<Point, int>();
visits[new Point(1, 2)] = 1;
visits[new Point(1, 2)] += 1;                  // same key: value equality
Console.WriteLine(visits[new(1, 2)]);          // 2
Console.WriteLine(new Point(0, 0).DistanceTo(new(3, 4)));   // 5

public readonly record struct Point(int X, int Y)
{
    public double DistanceTo(Point o) => Math.Sqrt(Math.Pow(X - o.X, 2) + Math.Pow(Y - o.Y, 2));
}
```
:::

**2.** Ask the user for a day name and print whether it's a weekend, using `DayOfWeek` (a built-in enum) and `Enum.TryParse`.

:::solution
```csharp
Console.Write("Day: ");
string? text = Console.ReadLine();
if (Enum.TryParse(text, ignoreCase: true, out DayOfWeek day) && Enum.IsDefined(day) && !int.TryParse(text, out _))
    Console.WriteLine(day is DayOfWeek.Saturday or DayOfWeek.Sunday ? "Weekend!" : "Weekday.");
else
    Console.WriteLine("That's not a day.");
```
The extra `!int.TryParse` refuses input like `3`, which `Enum.TryParse` would otherwise accept as Wednesday.
:::

## Project: Inventory system

> [!PROJECT]
> Model a shop's inventory:
> - `Money` as a `readonly record struct` (amount + currency) with `+` and a tidy `ToString`.
> - `Category` enum and `[Flags] Tag` enum (`Sale`, `New`, `Fragile`, `Heavy`).
> - `Product` record: `Sku`, `Name`, `Category`, `Price` (`Money`), `Tags`.
>
> Load a hard-coded array of products (include two that are accidentally identical), then: report duplicates using value equality, print the stock grouped by category, list every `Fragile` item, and apply a 20% sale to `Toys` using `with`, printing before and after.

:::hint
A `HashSet<Product>` uses record equality: `if (!seen.Add(p))` means `p` is a duplicate.
:::

:::hint
Loop over `Enum.GetValues<Category>()` to print the groups in order, and inside it loop over products whose `Category` matches.
:::

:::solution Project solution
```csharp
Product[] stock =
[
    new("T-1", "Robot kit", Category.Toys, new(49.99m, "USD"), Tag.New | Tag.Fragile),
    new("B-1", "C# in Depth", Category.Books, new(39.00m, "USD"), Tag.None),
    new("G-1", "Hose 20m", Category.Garden, new(24.50m, "USD"), Tag.Heavy),
    new("E-1", "USB lamp", Category.Electronics, new(12.00m, "USD"), Tag.Sale),
    new("T-2", "Puzzle 1000", Category.Toys, new(15.00m, "USD"), Tag.None),
    new("B-1", "C# in Depth", Category.Books, new(39.00m, "USD"), Tag.None),     // accidental duplicate
];

var seen = new HashSet<Product>();
foreach (var p in stock)
    if (!seen.Add(p)) Console.WriteLine($"Duplicate: {p.Sku} {p.Name}");

foreach (Category cat in Enum.GetValues<Category>())
{
    Console.WriteLine($"\n{cat}");
    var total = new Money(0, "USD");
    foreach (var p in seen)
    {
        if (p.Category != cat) continue;
        Console.WriteLine($"  {p.Sku,-4} {p.Name,-14} {p.Price,12}  {p.Tags}");
        total += p.Price;
    }
    Console.WriteLine($"  {"total",-19} {total,12}");
}

Console.WriteLine("\nFragile:");
foreach (var p in seen)
    if (p.Tags.HasFlag(Tag.Fragile)) Console.WriteLine($"  {p.Name}");

Console.WriteLine("\nToy sale:");
foreach (var p in seen)
{
    if (p.Category != Category.Toys) continue;
    var sale = p with { Price = p.Price with { Amount = Math.Round(p.Price.Amount * 0.8m, 2) }, Tags = p.Tags | Tag.Sale };
    Console.WriteLine($"  {p.Name}: {p.Price} → {sale.Price} ({sale.Tags})");
}

public enum Category { Electronics, Books, Garden, Toys }

[Flags]
public enum Tag { None = 0, Sale = 1, New = 2, Fragile = 4, Heavy = 8 }

public readonly record struct Money(decimal Amount, string Currency)
{
    public static Money operator +(Money x, Money y) =>
        x.Currency == y.Currency ? new(x.Amount + y.Amount, x.Currency)
                                 : throw new InvalidOperationException($"Can't add {x.Currency} and {y.Currency}.");
    public override string ToString() => $"{Amount:0.00} {Currency}";
}

public record Product(string Sku, string Name, Category Category, Money Price, Tag Tags);
```
`with` works on the record struct too: `p.Price with { Amount = ... }` makes a new `Money`, then `p with { Price = ... }` makes a new `Product`. Nothing is modified in place, so the original stock is untouched.
:::

> [!CHALLENGE]
> Add a `Money.Parse("12.50 USD")` static method that throws a clear `FormatException` for bad input, and load the stock from a CSV file.

## Quick reference

| Task | Code |
|---|---|
| immutable struct | `public readonly struct Rgb { ... }` |
| data record | `public record Product(string Sku, decimal Price);` |
| tiny value | `public readonly record struct Money(decimal Amount, string Currency);` |
| copy with changes | `p with { Price = 10m }` |
| enum | `public enum Category { Books, Toys }` |
| enum ↔ int | `(int)c`, `(Category)1` |
| parse enum safely | `Enum.TryParse(s, true, out Category c) && Enum.IsDefined(c)` |
| flags | `[Flags] enum Tag { None = 0, A = 1, B = 2 }`, `t.HasFlag(Tag.A)` |
| all enum values | `Enum.GetValues<Category>()` |

More: [records and structs](/reference/records-and-structs), [enums](/reference/enums).

## Self-check

**Q1.** Two `class` objects with identical fields: is `a == b`? What about two records?

:::answer
For classes, `==` is false unless they're the same object. For records, `==` compares values, so it's true.
:::

**Q2.** Why should structs usually be `readonly`?

:::answer
Because structs are copied all the time (assignments, method calls, `list[i]`). Changing a copy silently does nothing to the original, which causes confusing bugs. If they can't change, copies are harmless.
:::

**Q3.** Why do `[Flags]` values use 1, 2, 4, 8 rather than 1, 2, 3, 4?

:::answer
Each value must be a separate bit so they can be combined with `|` and tested with `HasFlag` without overlapping. `3` would mean "1 and 2 together".
:::
