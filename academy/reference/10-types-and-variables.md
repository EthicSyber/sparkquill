---
title: Types and variables
group: Basics
summary: Built-in types, literals, var, const vs readonly, conversions and casts, and decimal vs double.
---
## Built-in types

| C# | .NET type | Size | Example literal | Use it for |
|---|---|---|---|---|
| `bool` | `Boolean` | 1 byte | `true`, `false` | yes/no flags |
| `int` | `Int32` | 32-bit | `42`, `1_000_000`, `0xFF` | everyday whole numbers |
| `long` | `Int64` | 64-bit | `42L` | big counts, file sizes, timestamps |
| `double` | `Double` | 64-bit float | `0.25`, `1e-3` | measurements and science |
| `float` | `Single` | 32-bit float | `0.25f` | graphics, game engines |
| `decimal` | `Decimal` | 128-bit base-10 | `19.99m` | money |
| `char` | `Char` | 16-bit UTF-16 | `'a'`, `'\n'` | one UTF-16 character |
| `string` | `String` | reference | `"text"` | text |
| `object` | `Object` | reference | — | anything (rarely what you want) |

`int` overflows silently by default: `int.MaxValue + 1` wraps to `int.MinValue`. Wrap code in `checked { }` to throw instead.

## Declaring variables

```csharp
int hp = 30;               // explicit type
var name = "Ari";          // inferred: string. Still statically typed.
string? title = null;      // may be null (see Null handling)
int gold;                  // declared, not assigned...
// Console.WriteLine(gold);   ❌ CS0165: use of unassigned local variable
```

> [!NOTE]
> A C# variable has **one type for its whole life**: `var x = 5; x = "hi";` is a compile error. `var` doesn't mean "any type"; it means "the compiler works out the type from the value".

## const vs readonly

```csharp
const int MaxLevel = 50;                       // compile-time constant, baked into callers
static readonly DateTime Started = DateTime.Now; // set once at runtime, then fixed

public class Hero
{
    private readonly Random _rng;              // can only be assigned in the constructor
    public Hero(Random rng) => _rng = rng;
}
```

Use `const` for true constants (numbers, strings). Use `readonly` for anything computed at runtime, or any object.

## Conversions

```csharp
int i = 42;
long l = i;                  // implicit: widening, can't lose data
double d = i;                // implicit
int back = (int)3.99;        // explicit cast: truncates to 3
int r = (int)Math.Round(3.5); // 4 (banker's rounding: Math.Round(2.5) is 2!)

int n = int.Parse("42");               // throws FormatException on bad input
bool ok = int.TryParse("4x", out int m); // false, m = 0. Use this for user input.
string s = 42.ToString();
double x = Convert.ToDouble("3.5");
```

## decimal vs double

```csharp
Console.WriteLine(0.1 + 0.2 == 0.3);     // False: binary floating point
Console.WriteLine(0.1m + 0.2m == 0.3m);  // True: decimal is exact for base-10 values
```

Use `decimal` for money; `double` for measurements, chances and math.

> [!PITFALL]
> `5 / 2` is `2`, because integer division truncates. Write `5 / 2.0` or `(double)a / b` to get `2.5`.

> [!INTERVIEW]
> "Value type vs reference type?" Value types (`int`, `double`, `bool`, `struct`, `enum`) are copied on assignment. Reference types (`class`, `string`, arrays, `record`) are shared through a reference. `string` is a reference type that behaves like a value because it's immutable.
