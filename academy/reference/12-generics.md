---
title: Generics
group: Types and objects
summary: Generic classes and methods, type inference, constraints, and covariance/contravariance.
---
## Generic classes

```csharp
public class Inventory<T>                     // T = a type parameter, filled in by the user
{
    private readonly List<T> _items = [];
    public void Add(T item) => _items.Add(item);
    public T this[int index] => _items[index];   // indexer
    public int Count => _items.Count;
}

var weapons = new Inventory<Weapon>();
weapons.Add(new Weapon("Bone Sword", 4));
// weapons.Add("text");   ❌ CS1503: only Weapons allowed
```

## Generic methods and inference

```csharp
public static T Max<T>(T a, T b) where T : IComparable<T> => a.CompareTo(b) >= 0 ? a : b;

Max(3, 7);            // T inferred as int → 7
Max("apple", "pear"); // T = string → "pear"
```

## Constraints

| Constraint | Means T must… |
|---|---|
| `where T : class` | be a reference type |
| `where T : struct` | be a non-nullable value type |
| `where T : notnull` | be non-nullable |
| `where T : new()` | have a public parameterless constructor |
| `where T : IItem` | implement `IItem` |
| `where T : Character` | be `Character` or derive from it |
| `where T : unmanaged` | be a struct with no references (for low-level code) |

Combine them: `where T : Character, IAttackable, new()`.

## Why generics, not `object`?

```csharp
List<int> fast = [1, 2, 3];               // stores ints directly
System.Collections.ArrayList slow = [1, 2, 3];   // stores object: every int is BOXED (heap copy)
int x = (int)slow[0]!;                     // and needs a cast back
```

Generics give type safety at compile time and no boxing for value types.

## Variance

```csharp
IEnumerable<string> names = ["a", "b"];
IEnumerable<object> objs = names;   // ✅ covariant: IEnumerable<out T>
// List<object> list = new List<string>();   ❌ List<T> is invariant: you could Add(42) to it
Action<object> printAny = o => Console.WriteLine(o);
Action<string> printStr = printAny;  // ✅ contravariant: Action<in T>
```

> [!PYTHON]
> Like `class Inventory(Generic[T])` with `TypeVar("T", bound=IItem)`, except C# enforces it at compile time and creates real specialized types at runtime, so `Inventory<int>` doesn't box.
