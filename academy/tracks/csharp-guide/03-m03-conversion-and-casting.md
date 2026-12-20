---
title: "M3: Type conversion and casting"
group: "Part 1: Foundations"
summary: Implicit and explicit conversions, what casts lose, rounding, arithmetic promotion, parsing text safely, Convert, culture, and boxing.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- When C# converts types for you, and when you must ask with a **cast**
- Exactly what a cast loses: truncation, wrapping, precision
- Rounding properly: `Round`, `Floor`, `Ceiling`, `Truncate`
- Why `byte + byte` is an `int`
- Turning text into numbers: `Parse`, `TryParse`, `Convert`, and culture
- Turning numbers into text: `ToString` and format strings
- Boxing and unboxing, and `is` / `as` for reference types

## Implicit conversions: safe and automatic

If a conversion **can never lose information**, C# does it for you. These are *widening* conversions: a smaller box fits into a bigger box.

```csharp
int i = 42;
long l = i;          // int → long: every int fits in a long
double d = i;        // int → double: exact
decimal m = i;       // int → decimal: exact
float f = 3;         // int literal → float
```

```text
sbyte → short → int → long → float → double
byte  → short/ushort → int/uint → long/ulong
char  → ushort/int/uint/long/...
int, long → decimal
```

> [!PITFALL]
> "Implicit" doesn't always mean "exact". `int` and `long` convert to `float` (and `long` to `double`) implicitly, but large values lose precision: `float f = 16_777_217;` stores `16777216`. A `float` only has about 7 significant digits.

## Explicit conversions: casts

If a conversion **might lose information**, the compiler refuses until you write a **cast**: `(TargetType)value`. The cast says "I know, do it anyway."

```csharp
double price = 9.99;
// int whole = price;        ❌ CS0266: cannot implicitly convert double to int (an explicit conversion exists)
int whole = (int)price;      // 9
```

### What a cast loses

| Cast | What happens | Example |
|---|---|---|
| floating → integer | the fraction is **cut off** (toward zero) | `(int)3.99` → `3`, `(int)-3.99` → `-3` |
| bigger int → smaller int | the extra bits are **dropped** (wraps) | `int n = 300; (byte)n` → `44` |
| floating out of range → integer | clamps to min/max, `NaN` → `0` (.NET 9+) | `(int)1e20` → `2147483647` |
| `double` → `float` | precision drops to ~7 digits | `(float)0.123456789` → `0.12345679` |
| `double` ↔ `decimal` | must be explicit both ways | `(decimal)0.1` → `0.1m` |

Why 44? `300` in binary needs 9 bits; a `byte` keeps only the lowest 8, so 300 − 256 = 44.

```csharp
int n = 300;
byte b = (byte)n;                    // 44, silently
byte safe = checked((byte)n);        // throws OverflowException instead
// byte c = (byte)300;               ❌ CS0221: the compiler catches it when the value is a constant
```

> [!HINT]
> If a narrowing cast *could* be out of range and that would be a bug, cast inside `checked(...)`. A crash with a clear `OverflowException` beats a silently wrong number every time.

### char and int

```csharp
int code = 'A';             // implicit: 65
char letter = (char)97;     // explicit: 'a'
int digit = '7' - '0';      // 7: chars subtract as numbers
char next = (char)('a' + 1); // 'b': 'a' + 1 is an int, so it needs a cast back
```

## Rounding properly

A cast **truncates**. If you want rounding, ask for it:

| Method | 2.5 | 3.5 | −2.5 | Rule |
|---|---|---|---|---|
| `(int)x` | 2 | 3 | −2 | cut toward zero |
| `Math.Truncate(x)` | 2 | 3 | −2 | cut toward zero (returns `double`) |
| `Math.Floor(x)` | 2 | 3 | −3 | down |
| `Math.Ceiling(x)` | 3 | 4 | −2 | up |
| `Math.Round(x)` | **2** | **4** | −2 | to the nearest *even* number on a tie ("banker's rounding") |
| `Math.Round(x, MidpointRounding.AwayFromZero)` | 3 | 4 | −3 | the rounding you learned at school |

```csharp
decimal total = 10.125m;
decimal cents = Math.Round(total, 2, MidpointRounding.AwayFromZero);   // 10.13
int stars = (int)Math.Round(4.6);                                      // 5 (Round returns double; cast it)
```

> [!PITFALL]
> `Math.Round(2.5)` is `2`, not `3`. The default is banker's rounding, which avoids bias when summing many rounded values. For invoices and grades, say what you mean with `MidpointRounding.AwayFromZero`.

## Arithmetic promotion

When an operator mixes types, C# converts the narrower one first:

```csharp
int a = 5;
double b = 2;
var r1 = a / b;        // double 2.5: a is promoted to double
var r2 = a / 2;        // int 2: both ints, integer division
var r3 = a / 2.0;      // double 2.5
var r4 = (double)a / 2;   // 2.5: cast first, THEN divide
var r5 = (double)(a / 2); // 2.0: divide as ints first, then cast. Too late!
```

Small integer types are always promoted to `int` for arithmetic:

```csharp
byte x = 1, y = 2;
// byte z = x + y;      ❌ CS0266: x + y is an int
byte z = (byte)(x + y);  // OK
```

> [!HINT]
> Order matters: `5 / 2 * 2.0` is `4` (the `5 / 2` happens first, as ints), while `5 / 2.0 * 2` is `5`. When a division should keep its fraction, make one side a `double` *before* dividing.

## Text to numbers: parsing

User input, files and web requests give you **strings**. Turning them into numbers is *parsing*.

### Parse: when bad input is a bug

```csharp
int age = int.Parse("42");       // 42
int spaced = int.Parse(" 42 ");  // 42: surrounding spaces are allowed
// int.Parse("4.0")              → FormatException
// int.Parse("abc")              → FormatException
// int.Parse("99999999999")      → OverflowException
// int.Parse(null)               → ArgumentNullException
```

### TryParse: when bad input is expected

```csharp
Console.Write("Age? ");
string? input = Console.ReadLine();

if (int.TryParse(input, out int age))
{
    Console.WriteLine($"Next year you'll be {age + 1}.");
}
else
{
    Console.WriteLine("That's not a whole number.");
}
```

`TryParse` returns `true` or `false` and puts the result in the `out` variable (0 when it fails). It never throws, and it accepts `null`. **Use `TryParse` for anything a person typed.**

Every number type has both, as do `bool`, `char`, `DateTime`, `Guid` and enums:

```csharp
double.TryParse("3.14", out double pi);
decimal.TryParse("19.99", out decimal price);
bool.TryParse("true", out bool flag);     // "True"/"true"/"TRUE" work; "yes" and "1" don't
```

### Culture: the hidden trap

How a number is written depends on the country. In Germany, `3,5` means three and a half and `1.000` means a thousand.

```csharp
using System.Globalization;

double.Parse("3,5", new CultureInfo("de-DE"));              // 3.5
double.Parse("3.5", CultureInfo.InvariantCulture);          // 3.5, on every machine
int.Parse("1,000", NumberStyles.AllowThousands, CultureInfo.InvariantCulture);   // 1000
```

Without a culture argument, parsing uses the machine's regional settings. The same code can work on your Mac and fail on a server.

> [!HINT]
> The rule of thumb: text a **person** typed → parse with the current culture (their settings). Text a **machine** wrote (files, JSON, logs, config) → parse with `CultureInfo.InvariantCulture`.

### Convert

The `Convert` class converts between many types, with slightly different rules from casts:

```csharp
Convert.ToInt32("42");        // 42 (like int.Parse)
Convert.ToInt32(null as string); // 0: null becomes 0 instead of throwing
Convert.ToInt32(3.5);         // 4: Convert ROUNDS (banker's), a cast truncates
Convert.ToInt32(2.5);         // 2: banker's rounding again
Convert.ToBoolean(1);         // true
Convert.ToString(255, 2);     // "11111111" (base 2)
Convert.ToInt32("ff", 16);    // 255 (from hex)
```

> [!PITFALL]
> `(int)3.5` is `3`, but `Convert.ToInt32(3.5)` is `4`. Pick one deliberately. Prefer `TryParse` for strings, an explicit `Math.Round` + cast for numbers, and use `Convert` mainly for base conversions.

## Numbers to text: ToString and format strings

```csharp
double ratio = 0.4567;
decimal money = 1234.5m;
int id = 42;

ratio.ToString("P1")      // "45.7%"     percent, 1 decimal
money.ToString("C")       // "$1,234.50" currency (culture-dependent)
money.ToString("N2")      // "1,234.50"  number with separators
money.ToString("F0")      // "1235"      fixed, 0 decimals (rounds)
id.ToString("D5")         // "00042"     pad with zeros
id.ToString("X")          // "2A"        hexadecimal
ratio.ToString("0.00")    // "0.46"      custom pattern
money.ToString(CultureInfo.InvariantCulture)   // "1234.5" for files and APIs
$"{money:N2} | {ratio:P0}"                     // same formats inside interpolation
```

## Boxing and unboxing

Every type can be stored in a variable of type `object`. For a value type, that requires **boxing**: copying the value into a new object on the heap.

```csharp
int n = 42;
object boxed = n;            // boxing: a heap copy of 42
int back = (int)boxed;       // unboxing: must cast to the EXACT type
// long wrong = (long)boxed; // InvalidCastException at runtime! It holds an int, not a long
long right = (int)boxed;     // unbox to int first, then widen to long
```

Boxing costs a memory allocation and later garbage collection. You'll rarely write it on purpose. It happens when value types go into `object` parameters or old non-generic collections, and generics (Module 15) exist largely to avoid it.

## Reference conversions: is, as and casts

For classes, a cast doesn't change the object; it changes how you're allowed to *view* it. Module 13 covers this with inheritance. The tools:

```csharp
object thing = "hello";

if (thing is string s)           // test and convert in one step (preferred)
    Console.WriteLine(s.Length);

string? maybe = thing as string; // null if it isn't a string (reference types only)
string sure = (string)thing;     // throws InvalidCastException if it isn't
```

> [!PYTHON]
> Python converts with `int("42")`, `float(x)`, `str(n)`, and it raises `ValueError` on bad input. C# has the same idea in `int.Parse`, plus the exception-free `TryParse`, which Python lacks. Python never truncates silently: `int(3.99)` is also `3`, but there's no wrapping, because Python ints have no fixed size.

## Practice

**1.** Predict, then check: `(int)7.9`, `(int)-7.9`, `Math.Round(7.5)`, `Math.Round(8.5)`, `Convert.ToInt32(7.5)`, `Math.Floor(-7.1)`.

:::answer
`7`, `-7`, `8`, `8` (banker's: 8.5 goes to the even 8), `8`, `-8`.
:::

**2.** Compute an average without losing the fraction. Fix this: `int total = 7; int count = 2; double avg = total / count;` (it prints 3).

:::hint
The division happens as `int / int` before the result is stored in the `double`. Convert one side *before* dividing.
:::

:::solution
```csharp
int total = 7;
int count = 2;
double avg = (double)total / count;   // 3.5
Console.WriteLine(avg);
```
:::

**3.** Read a price from the user until they type a valid decimal, then print it with 2 decimals and the price including 8.25% tax, rounded away from zero to the cent.

:::hint
A `while (true)` loop with `break` once `decimal.TryParse` succeeds. Loops are covered properly in Module 6.
:::

:::solution
```csharp
decimal price;
while (true)
{
    Console.Write("Price: ");
    if (decimal.TryParse(Console.ReadLine(), out price) && price >= 0) break;
    Console.WriteLine("Please enter a non-negative number, like 19.99");
}

decimal withTax = Math.Round(price * 1.0825m, 2, MidpointRounding.AwayFromZero);
Console.WriteLine($"Price: {price:F2}  With tax: {withTax:F2}");
```
:::

**4.** Why does this crash, and how do you fix it? `object o = 3.0; int x = (int)o;`

:::answer
`o` holds a boxed **double**. Unboxing must use the exact type, so `(int)o` throws `InvalidCastException`. Unbox to `double` first, then convert: `int x = (int)(double)o;`.
:::

## Project: Unit converter

> [!PROJECT]
> Build a menu-driven converter:
> 1. km → miles
> 2. °C → °F
> 3. kg → lb
> 4. USD → EUR (use a fixed rate of 0.92, with `decimal`)
>
> The user picks an option and enters a value. Invalid input must never crash the program: re-ask until it's valid. Distances and weights print with 2 decimals, temperatures with 1, money rounded to the cent (away from zero). After each conversion, ask "Again? (y/n)".

```text
1) km → miles   2) °C → °F   3) kg → lb   4) USD → EUR
Choice: 2
Value: abc
  Not a number. Try again.
Value: 37
37 °C = 98.6 °F
Again? (y/n): n
```

:::hint
Write a small helper that keeps asking until `double.TryParse` succeeds, and another for `decimal`. That way the menu code stays short.
:::

:::hint
Formulas: miles = km × 0.621371; °F = °C × 9 / 5 + 32; lb = kg × 2.20462. Watch out: `9 / 5` is `1` in integer math! Write `9.0 / 5`.
:::

:::solution Project solution
```csharp
using System.Globalization;

const decimal UsdToEur = 0.92m;

do
{
    Console.WriteLine();
    Console.WriteLine("1) km → miles   2) °C → °F   3) kg → lb   4) USD → EUR");
    int choice = ReadInt("Choice: ", 1, 4);

    switch (choice)
    {
        case 1:
            double km = ReadDouble("Kilometres: ");
            Console.WriteLine($"{km:N2} km = {km * 0.621371:N2} miles");
            break;
        case 2:
            double c = ReadDouble("°C: ");
            double f = c * 9.0 / 5 + 32;       // 9.0, not 9: avoid integer division
            Console.WriteLine($"{c:F1} °C = {f:F1} °F");
            break;
        case 3:
            double kg = ReadDouble("Kilograms: ");
            Console.WriteLine($"{kg:N2} kg = {kg * 2.20462:N2} lb");
            break;
        case 4:
            decimal usd = ReadDecimal("USD: ");
            decimal eur = Math.Round(usd * UsdToEur, 2, MidpointRounding.AwayFromZero);
            Console.WriteLine($"{usd.ToString("C", CultureInfo.GetCultureInfo("en-US"))} = €{eur:N2}");
            break;
    }

    Console.Write("Again? (y/n): ");
} while ((Console.ReadLine() ?? "n").Trim().Equals("y", StringComparison.OrdinalIgnoreCase));

static double ReadDouble(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);   // input ended (Ctrl+D): stop, don't loop forever
        if (double.TryParse(line, out double value)) return value;
        Console.WriteLine("  Not a number. Try again.");
    }
}

static decimal ReadDecimal(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);
        if (decimal.TryParse(line, out decimal value) && value >= 0) return value;
        Console.WriteLine("  Enter a non-negative amount, like 19.99.");
    }
}

static int ReadInt(string prompt, int min, int max)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);
        if (int.TryParse(line, out int value) && value >= min && value <= max) return value;
        Console.WriteLine($"  Enter a whole number from {min} to {max}.");
    }
}
```
Why `decimal` for money but `double` for distances? Currency must round to exact cents; distances are measurements where tiny binary errors don't matter. The helper methods are previewed here; Module 7 covers methods properly.
:::

> [!CHALLENGE]
> Extend it: add the reverse direction for each conversion (miles → km and so on), and reject temperatures below absolute zero (−273.15 °C).

## Quick reference

| Task | Code |
|---|---|
| widen (automatic) | `long l = myInt;` |
| narrow (cast) | `int i = (int)myDouble;` (truncates) |
| narrow, fail loudly | `checked((byte)n)` |
| round to nearest, school style | `Math.Round(x, 2, MidpointRounding.AwayFromZero)` |
| keep the fraction when dividing | `(double)a / b` |
| parse user input | `int.TryParse(s, out int n)` |
| parse machine text | `double.Parse(s, CultureInfo.InvariantCulture)` |
| format | `x.ToString("N2")`, `$"{x:P1}"` |
| hex / binary | `Convert.ToString(n, 2)`, `n.ToString("X")`, `Convert.ToInt32("ff", 16)` |
| unbox | `(int)obj`, exact type only |
| safe reference cast | `if (obj is string s) ...` |

## Self-check

**Q1.** Why does `double → int` need a cast, but `int → double` doesn't?

:::answer
`int → double` can't lose anything, so it's implicit. `double → int` loses the fraction (and can be out of range), so C# makes you say you accept that, with a cast.
:::

**Q2.** What's the difference between `(int)2.7`, `Convert.ToInt32(2.7)` and `(int)Math.Round(2.7)`?

:::answer
`2` (truncates), `3` (rounds), `3` (rounds, then casts). `Convert.ToInt32` and `Math.Round` both use banker's rounding on exact .5 ties.
:::

**Q3.** When would you use `Parse` instead of `TryParse`?

:::answer
When bad input would be a bug rather than a normal event, for example a value your own program wrote, so an exception is the right response. For anything a user typed, use `TryParse`.
:::

**Q4.** Why can `(long)someObject` throw even when the object holds the number 42?

:::answer
If it holds a boxed `int`, unboxing must use the exact type `int`. Write `(long)(int)someObject`.
:::
