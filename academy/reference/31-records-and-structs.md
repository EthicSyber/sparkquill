---
title: Records, structs and equality
group: Types and objects
summary: class vs struct vs record vs record struct, with expressions, value vs reference equality, and when to pick which.
---
## The four kinds

```csharp
public class Hero { }                               // reference type, identity equality
public struct Point { public int X; public int Y; } // value type, copied on assignment
public record EnemyStats(int MaxHp, int Attack);    // reference type, VALUE equality
public record struct Position(int X, int Y);        // value type, value equality
public readonly record struct Money(decimal Amount, string Currency);   // immutable value type
```

| | assignment copies | `==` compares | `with` | typical use |
|---|---|---|---|---|
| `class` | reference | identity | — | entities with changing state |
| `struct` | value | (not defined by default) | yes | tiny value bundles |
| `record` | reference | values | yes | immutable data, DTOs, events |
| `record struct` | value | values | yes | small immutable values, keys |

## What records generate

```csharp
var a = new EnemyStats(10, 2);
var b = new EnemyStats(10, 2);

a == b                      // True: value equality
ReferenceEquals(a, b)       // False: two objects
a.ToString()                // "EnemyStats { MaxHp = 10, Attack = 2 }"
var (hp, atk) = a;          // deconstruction
var elite = a with { MaxHp = 20 };   // non-destructive copy
```

Positional parameters become `init`-only properties, so `a.MaxHp = 5` doesn't compile.

## Records with a body

```csharp
public record Weapon(string Name, int Bonus)
{
    public bool IsLegendary => Bonus >= 10;
    public static Weapon Fists { get; } = new("Fists", 0);
}
```

## Value semantics in practice

```csharp
var p1 = new Point { X = 1 };
var p2 = p1;  p2.X = 99;        // p1.X is still 1

var list = new List<Point> { p1 };
// list[0].X = 5;                 ❌ CS1612: list[0] returns a COPY. Changing it would be lost.
list[0] = list[0] with { X = 5 }; // replace the element instead
```

## Choosing

- Has an identity and changing state (a hero, an open file, a bank account)? → **class**
- Fixed data where two equal copies are interchangeable (stats, an event, a request)? → **record**
- Small (≤ ~16 bytes), short-lived, created a lot (coordinates, keys)? → **readonly record struct**

> [!NOTE]
> A `record` is a data class with value equality built in, and `with` copies it with some properties changed. A `struct` is copied whenever you assign it, while a class variable holds a reference to one shared object.

> [!INTERVIEW]
> "Is a record a value type?" No, a `record` is a class with value-based equality. Only `record struct` is a value type. Mixing up *value type* (about copying) and *value equality* (about comparing) is the most common answer that loses points.

> [!PITFALL]
> A record containing a `List<T>` compares the **list reference**, not its contents. Two records with equal-looking lists are not `==`.
