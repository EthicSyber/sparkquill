---
title: Operators
group: Basics
summary: Arithmetic, comparison, logical short-circuiting, null operators, ternary, ranges and indices, is and as.
---
## Arithmetic and assignment

```csharp
7 / 2      // 3   integer division
7 % 2      // 1   remainder (negative for negative left side: -7 % 2 == -1)
7 / 2.0    // 3.5
x += 5; x -= 1; x *= 2; x /= 3; x++; x--;
```

## Comparison and logic

```csharp
a == b   a != b   a < b   a >= b
!flag
a && b   // b is skipped if a is false
a || b   // b is skipped if a is true
a & b    // both sides ALWAYS run (bitwise on ints, non-short-circuit on bools)
a ^ b    // exclusive or
```

Short-circuiting lets you guard: `if (weapon != null && weapon.Bonus > 5)`. Put the cheap, side-effect-free check first.

## Null operators

| Operator | Meaning |
|---|---|
| `a?.b` | `a.b`, or null if `a` is null (an `int` member becomes `int?`) |
| `a?[i]` | indexer that's null-safe |
| `a ?? b` | `a` unless null, else `b` |
| `a ??= b` | assign `b` only if `a` is null |
| `a!` | null-forgiving: silences the warning, checks nothing |

## Conditional

```csharp
string label = hp > 0 ? "alive" : "dead";
```

## Indices and ranges

```csharp
int[] a = [10, 20, 30, 40, 50];
a[^1]     // 50  (^1 = last)
a[1..3]   // [20, 30]  (end is exclusive)
a[..2]    // [10, 20]
a[^2..]   // [40, 50]
"Hello"[1..^1]   // "ell"
```

## Type operators

```csharp
obj is Hero                  // true/false
obj is Hero h                // test + declare h
obj is not null
obj as Hero                  // Hero, or null if it isn't one (reference types only)
(Hero)obj                    // cast: throws InvalidCastException if it isn't one
typeof(Hero)                 // the Type object
nameof(hp)                   // "hp": the name as a string, refactor-safe
```

> [!PYTHON]
> `&&` / `||` / `!` are `and` / `or` / `not`. `a ?? b` is like `a if a is not None else b`, which is **not** the same as `a or b`, because `0` and `""` are valid values in C#. `^1` is Python's `-1` index.

> [!PITFALL]
> `x = x++` leaves `x` unchanged. Never use `++` inside a bigger expression; put it on its own line.
