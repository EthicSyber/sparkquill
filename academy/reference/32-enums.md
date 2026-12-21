---
title: Enums
group: Types and objects
summary: Declaring enums, converting to and from strings and ints, flags, and validating values.
---
## Basics

```csharp
public enum EnemyKind { Slime, Goblin, Skeleton, Dragon }       // 0, 1, 2, 3
public enum HttpStatus { Ok = 200, NotFound = 404, Error = 500 } // explicit values

EnemyKind k = EnemyKind.Goblin;
int n = (int)k;                         // 1
string s = k.ToString();                // "Goblin"
EnemyKind[] all = Enum.GetValues<EnemyKind>();
```

## Parsing

```csharp
if (Enum.TryParse("dragon", ignoreCase: true, out EnemyKind parsed))
    Console.WriteLine(parsed);          // Dragon

bool valid = Enum.IsDefined((EnemyKind)42);   // false
```

> [!PITFALL]
> `(EnemyKind)42` is legal and simply holds 42, and so does `Enum.TryParse("42", ...)`. Validate values that come from outside with `Enum.IsDefined` before trusting them.

## Flags

```csharp
[Flags]
public enum Permission { None = 0, Read = 1, Write = 2, Delete = 4, All = Read | Write | Delete }

var p = Permission.Read | Permission.Write;
p.HasFlag(Permission.Write)   // true
p.ToString()                  // "Read, Write"
```

Flags values must be powers of two so they can be combined bit by bit.

## In switches

```csharp
char symbol = kind switch
{
    EnemyKind.Slime => 's',
    EnemyKind.Goblin => 'g',
    EnemyKind.Skeleton => 'k',
    EnemyKind.Dragon => 'D',
    _ => throw new ArgumentOutOfRangeException(nameof(kind))   // still needed: any int could arrive
};
```

> [!PITFALL]
> A C# enum is a named `int`. Its members can't carry their own data or methods, and any `int` can be cast to the enum, even one with no name. For variants with data, use records or C# 15 unions.
