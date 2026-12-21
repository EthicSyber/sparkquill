---
title: Null handling
group: Types and objects
summary: Nullable reference types, nullable value types, the null operators, flow analysis, attributes and the common warnings.
---
## Two kinds of nullable

```csharp
string  name  = "Ari";    // never null (the compiler checks this)
string? title = null;     // may be null: a compiler annotation; at runtime it's still a string reference

int  hp    = 0;           // never null
int? bonus = null;        // Nullable<int>: a real struct with HasValue and Value
```

```csharp
int? x = null;
x.HasValue                 // false
x.GetValueOrDefault()      // 0
x ?? -1                    // -1
// x.Value                 // throws InvalidOperationException when null
```

## Checking for null

```csharp
if (weapon is null) return;
if (weapon is not null) Use(weapon);
if (enemy.Loot is Weapon loot) Equip(loot);   // check + declare
ArgumentNullException.ThrowIfNull(weapon);    // guard clause
```

Prefer `is null` / `is not null` over `== null`. A class can overload `==`, but `is` can't be overloaded.

## The operators

```csharp
string label = hero.EquippedWeapon?.Name ?? "bare fists";
int bonus = hero.EquippedWeapon?.Bonus ?? 0;   // ?. lifts int to int?; ?? unwraps it
cache ??= LoadCache();                          // assign only if null
int len = name!.Length;                         // "trust me": avoid; needs a real reason
```

## Flow analysis

The compiler tracks null state through your code:

```csharp
string? s = Console.ReadLine();
// Console.WriteLine(s.Length);     ⚠️ CS8602: dereference of a possibly null reference
if (string.IsNullOrEmpty(s)) return;
Console.WriteLine(s.Length);       // fine: the compiler knows s isn't null here
```

## Common warnings

| Code | Meaning | Usual fix |
|---|---|---|
| CS8600 | converting null to a non-nullable type | make the target `T?`, or handle null |
| CS8602 | dereferencing something that may be null | check first, or use `?.` |
| CS8604 | passing a maybe-null value to a non-null parameter | check, or change the parameter |
| CS8618 | a non-nullable property isn't set by the constructor | set it, make it `required`, or make it `T?` |
| CS8625 | assigning a `null` literal to a non-nullable type | use `T?` |

## Helping the compiler

```csharp
using System.Diagnostics.CodeAnalysis;

public static bool TryFind(string id, [NotNullWhen(true)] out Hero? hero) { ... }
// after `if (TryFind(id, out var h))`, h is known to be non-null
```

Also useful: `[MaybeNullWhen(false)]`, `[NotNull]`, `[MemberNotNull(nameof(_x))]`.

> [!NOTE]
> `T?` tells the compiler "this may be null", and it warns you on every build where you use it without checking. `??` only replaces `null`: `0 ?? 5` is `0`.

> [!PITFALL]
> Nullable reference warnings are compile-time only. Ignore them and you still get `NullReferenceException` at runtime. Add `<WarningsAsErrors>nullable</WarningsAsErrors>` to make them impossible to ignore.
