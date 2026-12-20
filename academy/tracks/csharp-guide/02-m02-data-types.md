---
title: "M2: Data types and variables"
group: "Part 1: Foundations"
summary: Every built-in type, its size and range, literals and suffixes, float vs double vs decimal, char, bool, var, const, default values and overflow.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Why C# has so many number types, and which one to pick
- Literals: how to write numbers, characters and text in code
- `float`, `double` and `decimal`, and why `0.1 + 0.2` isn't `0.3`
- `char` and `bool`
- Declaring variables, `var`, `const`, and default values
- Integer overflow and `checked`

## Why types exist

A **type** tells the compiler two things: how much memory a value needs, and which operations make sense on it. You can multiply two `int`s; you can't multiply two `bool`s. Because every variable has one fixed type, the compiler catches mistakes like `"5" * 2` before the program ever runs.

```csharp
int count = 3;            // type, name, value
count = 4;                // fine: still an int
// count = "four";        ❌ CS0029: cannot convert string to int
```

> [!PYTHON]
> In Python, *values* have types but variables don't: `x = 3` then `x = "three"` is fine. In C#, the **variable** has a type for its whole life.

## Integer types

| Type | Size | Range | Use it for |
|---|---|---|---|
| `sbyte` | 1 byte | −128 to 127 | rarely |
| `byte` | 1 byte | 0 to 255 | raw binary data, colors |
| `short` | 2 bytes | −32,768 to 32,767 | rarely (file formats) |
| `ushort` | 2 bytes | 0 to 65,535 | rarely |
| `int` | 4 bytes | about ±2.1 billion | **the default for whole numbers** |
| `uint` | 4 bytes | 0 to about 4.3 billion | interop, bit flags |
| `long` | 8 bytes | about ±9.2 quintillion | big counts, file sizes, timestamps |
| `ulong` | 8 bytes | 0 to about 18.4 quintillion | hashes, IDs |
| `nint` / `nuint` | 4 or 8 bytes | native size of the CPU | low-level interop |
| `Int128` / `UInt128` | 16 bytes | huge | very rare |
| `BigInteger` | grows | unlimited | cryptography, exact huge math |

Every number type knows its own limits:

```csharp
Console.WriteLine(int.MinValue);    // -2147483648
Console.WriteLine(int.MaxValue);    //  2147483647
Console.WriteLine(byte.MaxValue);   //  255
Console.WriteLine(sizeof(long));    //  8 (bytes)
```

> [!HINT]
> Use `int` unless you have a reason not to. Use `long` when values could pass 2 billion: milliseconds, bytes in a file, populations. The *u* (unsigned) types can't be negative, but they make arithmetic awkward (`a - b` can wrap around to a huge number), so avoid them for everyday counting.

## Floating-point and decimal

| Type | Size | Precision | Literal | Use it for |
|---|---|---|---|---|
| `float` | 4 bytes | ~7 digits | `1.5f` | graphics, games, ML (when memory matters) |
| `double` | 8 bytes | ~15–16 digits | `1.5` or `1.5d` | **the default for decimals**: science, measurements, percentages |
| `decimal` | 16 bytes | 28–29 digits, base 10 | `1.5m` | **money**, and anything that must match a calculator exactly |

```csharp
double d = 0.1 + 0.2;
decimal m = 0.1m + 0.2m;
Console.WriteLine(d == 0.3);       // False
Console.WriteLine(d);              // 0.30000000000000004
Console.WriteLine(m == 0.3m);      // True
```

**Why?** `double` stores numbers in binary. Just as 1/3 can't be written exactly in decimal (0.333…), 1/10 can't be written exactly in binary, so tiny errors creep in. `decimal` stores base-10 digits, so 0.1 is exact. It's slower and has a smaller range, which is fine for money.

> [!PITFALL]
> Never compare doubles with `==`. Compare with a tolerance: `Math.Abs(a - b) < 1e-9`. And never use `double` for money: rounding errors become missing cents.

Floating point has special values that integers don't:

```csharp
Console.WriteLine(1.0 / 0);          // ∞ (double.PositiveInfinity)
Console.WriteLine(0.0 / 0);          // NaN ("not a number")
Console.WriteLine(double.NaN == double.NaN);   // False! NaN equals nothing, not even itself
Console.WriteLine(double.IsNaN(0.0 / 0));      // True: the right way to check
// Console.WriteLine(1 / 0);         ❌ CS0020: integer division by a constant zero
```

Integer division by zero (at runtime) throws `DivideByZeroException`; floating-point division by zero gives infinity.

## Writing literals

```csharp
int million = 1_000_000;        // underscores are digit separators: ignored, just for reading
int hex = 0xFF;                 // 255 in hexadecimal
int bin = 0b1010_1010;          // 170 in binary
long big = 3_000_000_000L;      // L = long (without it, too big for int: CS1021)
uint u = 42u;                   // u = unsigned
float f = 3.14f;                // f = float (without it, 3.14 is a double: CS0664)
decimal price = 19.99m;         // m = decimal ("money")
double sci = 6.022e23;          // scientific notation: 6.022 × 10²³
```

| Suffix | Type |
|---|---|
| (none, whole) | `int` (or `long`/`uint`/`ulong` if too big for `int`) |
| (none, with `.`) | `double` |
| `L` | `long` |
| `U` / `UL` | `uint` / `ulong` |
| `f` | `float` |
| `m` | `decimal` |

> [!HINT]
> Write `L`, not `l`, for long literals: a lowercase `l` looks like the digit `1`.

## bool

```csharp
bool isAdmin = false;
bool canEdit = isAdmin || userId == ownerId;   // the result of a comparison is a bool
```

`bool` is only `true` or `false`. It is **not** a number: `if (1)` and `bool b = 0;` don't compile.

## char

A `char` is a single UTF-16 code unit, written in **single quotes**:

```csharp
char letter = 'A';
char newline = '\n';
char omega = 'Ω';            // Ω, by its Unicode number

Console.WriteLine((int)letter);    // 65: a char is a number underneath
Console.WriteLine((char)(letter + 2));   // C
Console.WriteLine(char.IsDigit('7'));    // True
Console.WriteLine(char.IsLetter('7'));   // False
Console.WriteLine(char.ToUpper('q'));    // Q
Console.WriteLine('7' - '0');            // 7: a classic trick to get a digit's value
```

> [!PITFALL]
> `'a'` is a `char`; `"a"` is a `string`. They're different types: `char c = "a";` is error CS0029. And some emoji and rare characters need **two** chars (a surrogate pair), so `"😀".Length` is `2`.

## string (a first look)

`string` holds text. It's a reference type, but it behaves like a value because it can never be changed in place. Module 5 covers it fully.

```csharp
string greeting = "Hello";
string empty = "";               // or string.Empty
int length = greeting.Length;    // 5
char first = greeting[0];        // 'H'
```

## Declaring variables

```csharp
int a;                 // declared, not yet assigned
a = 5;                 // assigned
int b = 10;            // declared and assigned
int x = 1, y = 2;      // several at once (keep it rare)

var total = 0;         // var: the compiler infers int from the value
var price = 9.99m;     // inferred decimal
var name = "Ada";      // inferred string
// var nothing;        ❌ CS0818: var needs a value to infer from
// var n = null;       ❌ CS0815: null has no type to infer
```

The compiler won't let you read a local variable before it's assigned:

```csharp
int score;
// Console.WriteLine(score);   ❌ CS0165: use of unassigned local variable
```

> [!HINT]
> When to use `var`? When the type is **obvious from the right-hand side**: `var list = new List<string>();` or `var price = 9.99m;`. Spell the type out when it isn't obvious: `int count = GetCount();` reads better than `var count = GetCount();`.

## Constants

```csharp
const double Pi = 3.14159265358979;
const int MaxPlayers = 4;
const string AppName = "Tracker";
// MaxPlayers = 5;               ❌ CS0131: can't assign to a constant
```

A `const` must be known at compile time: numbers, `bool`, `char` and `string` literals and expressions built from them. Values computed while the program runs (like `DateTime.Now`) can't be `const`. Use `readonly` fields for those (Module 10).

## Default values

Fields, array elements and `default(T)` start at the type's default:

| Type | Default |
|---|---|
| all number types | `0` |
| `bool` | `false` |
| `char` | `'\0'` (character zero) |
| reference types (`string`, classes) | `null` |

```csharp
int[] scores = new int[3];       // [0, 0, 0]
Console.WriteLine(default(bool)); // False
```

Local variables are the exception: they have no default, which is why `score` above was an error.

## Overflow

```csharp
int max = int.MaxValue;
int wrapped = max + 1;
Console.WriteLine(wrapped);       // -2147483648: it silently WRAPS AROUND

checked
{
    int boom = max + 1;           // throws OverflowException instead
}
```

By default, integer arithmetic wraps around silently, for speed. Wrap risky calculations in `checked { }`, or turn checking on for the whole project with `<CheckForOverflowUnderflow>true</CheckForOverflowUnderflow>` in the `.csproj`.

> [!PYTHON]
> Python integers never overflow; they just grow. C# integers have a fixed size. A total of milliseconds since 1970 overflows an `int` after about 25 days, which is a real bug that has happened in production.

## Value types and reference types (preview)

All the number types, `bool` and `char` are **value types**: a variable *contains* the value, and assigning copies it. `string`, arrays and classes are **reference types**: a variable contains a *reference* to an object elsewhere in memory. Module 11 covers this in depth.

```csharp
int a = 5;
int b = a;    // b gets a copy
b = 99;       // a is still 5
```

## Practice

**1.** Print the minimum and maximum of `short`, `long` and `decimal`, and the size in bytes of `char` and `double`.

:::solution
```csharp
Console.WriteLine($"short:   {short.MinValue} to {short.MaxValue}");
Console.WriteLine($"long:    {long.MinValue} to {long.MaxValue}");
Console.WriteLine($"decimal: {decimal.MinValue} to {decimal.MaxValue}");
Console.WriteLine($"char is {sizeof(char)} bytes, double is {sizeof(double)} bytes");
```
:::

**2.** Pick the best type for each, and say why: a person's age; the world population; a product price; the temperature in °C to one decimal; whether an email is verified; a file's size in bytes; a grade letter.

:::answer
`int` (or `byte`, but `int` is simpler); `long` (over 8 billion doesn't fit an `int`); `decimal` (money); `double` (a measurement); `bool`; `long` (files can exceed 2 GB); `char`.
:::

**3.** Predict the output, then run it:

```csharp
int x = int.MaxValue;
Console.WriteLine(x + 1L);
Console.WriteLine(x + 1);
```

:::hint
What type does the `L` make the `1`? What happens to an `int` when you add a `long` to it?
:::

:::answer
`2147483648`: `1L` is a `long`, so `x` is widened to `long` before adding, and nothing overflows. Then `-2147483648`: both are `int`s, so the result wraps.

Why the variable? Written directly as `int.MaxValue + 1`, both values are constants, so the compiler evaluates it at compile time, sees the overflow, and refuses with error **CS0220**.
:::

## Project: Type explorer and precision lab

> [!PROJECT]
> Build a console program that teaches *you* about types. It prints three sections:
> 1. A table of every integer and floating type: name, size in bytes, minimum, maximum.
> 2. A precision lab: add 0.1 ten times using `float`, `double` and `decimal`, and show which one lands exactly on 1.
> 3. An overflow lab: show an `int` wrapping around, then the same addition inside `checked`, catching the exception.

Expected shape:

```text
TYPE      BYTES  MIN                       MAX
byte          1  0                         255
...
Adding 0.1 ten times:
  float   = 1.0000001   exact? False
  double  = 0.9999999999999999   exact? False
  decimal = 1.0   exact? True
Overflow lab:
  int.MaxValue + 1 = -2147483648 (wrapped!)
  checked: OverflowException caught
```

:::hint
Use `sizeof(byte)`, `byte.MinValue` and so on. For alignment use `{value,-10}` (left) and `{value,5}` (right).
:::

:::hint
Overflow needs a variable, not constants, or the compiler refuses to compile it. To catch the exception, wrap the `checked` block in `try { ... } catch (OverflowException) { ... }`. Exceptions are covered in depth in Module 20; this is all you need for now.
:::

:::solution Project solution
```csharp
Console.WriteLine($"{"TYPE",-8} {"BYTES",5}  {"MIN",-31} {"MAX"}");
Row("sbyte", sizeof(sbyte), sbyte.MinValue, sbyte.MaxValue);
Row("byte", sizeof(byte), byte.MinValue, byte.MaxValue);
Row("short", sizeof(short), short.MinValue, short.MaxValue);
Row("ushort", sizeof(ushort), ushort.MinValue, ushort.MaxValue);
Row("int", sizeof(int), int.MinValue, int.MaxValue);
Row("uint", sizeof(uint), uint.MinValue, uint.MaxValue);
Row("long", sizeof(long), long.MinValue, long.MaxValue);
Row("ulong", sizeof(ulong), ulong.MinValue, ulong.MaxValue);
Row("float", sizeof(float), float.MinValue, float.MaxValue);
Row("double", sizeof(double), double.MinValue, double.MaxValue);
Row("decimal", sizeof(decimal), decimal.MinValue, decimal.MaxValue);

Console.WriteLine();
Console.WriteLine("Adding 0.1 ten times:");
float f = 0; double d = 0; decimal m = 0;
for (int i = 0; i < 10; i++)
{
    f += 0.1f;
    d += 0.1;
    m += 0.1m;
}
Console.WriteLine($"  float   = {f}   exact? {f == 1f}");
Console.WriteLine($"  double  = {d}   exact? {d == 1.0}");
Console.WriteLine($"  decimal = {m}   exact? {m == 1m}");

Console.WriteLine();
Console.WriteLine("Overflow lab:");
int big = int.MaxValue;
int wrapped = big + 1;
Console.WriteLine($"  int.MaxValue + 1 = {wrapped} (wrapped!)");
try
{
    int boom = checked(big + 1);
    Console.WriteLine($"  checked: {boom}");
}
catch (OverflowException)
{
    Console.WriteLine("  checked: OverflowException caught");
}

// object parameters accept any type, so one method can print every row.
static void Row(string name, int bytes, object min, object max) =>
    Console.WriteLine($"{name,-8} {bytes,5}  {min,-31} {max}");
```
`checked(expression)` is the expression form of a `checked { }` block. The `Row` method takes `object` so it can accept every number type; Module 3 explains the *boxing* that happens when a value type is passed as `object`.
:::

## Quick reference

| Need | Type | Literal |
|---|---|---|
| whole number | `int` | `42`, `1_000` |
| big whole number | `long` | `42L` |
| decimal (science, %) | `double` | `0.5`, `1e-3` |
| money | `decimal` | `19.99m` |
| true/false | `bool` | `true` |
| one character | `char` | `'a'`, `'\n'` |
| text | `string` | `"hi"` |
| type's limits | `int.MaxValue`, `double.Epsilon` | |
| size in bytes | `sizeof(int)` | |
| compile-time constant | `const int Max = 10;` | |
| overflow checking | `checked(a + b)` | |

## Self-check

**Q1.** Why is `0.1 + 0.2 == 0.3` false for `double` but true for `decimal`?

:::answer
`double` is binary floating point; 0.1 has no exact binary representation, so small errors add up. `decimal` stores base-10 digits, so 0.1, 0.2 and 0.3 are exact.
:::

**Q2.** What's the default value of an `int` field, a `bool` field, and a `string` field? And of an unassigned local `int`?

:::answer
`0`, `false`, `null`. A local variable has no default; reading it before assigning is compile error CS0165.
:::

**Q3.** What does `int.MaxValue + 1` evaluate to at runtime (in a variable), and how do you make it throw instead?

:::answer
`int.MinValue` (−2,147,483,648): it wraps. Use `checked(...)` or a `checked { }` block, or enable overflow checking in the project.
:::
