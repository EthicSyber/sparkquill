---
title: "M4: Operators, expressions and Math"
group: "Part 1: Foundations"
summary: Arithmetic, integer division and remainder, precedence, increments, comparison and logical operators, short-circuiting, bitwise basics, the ternary operator and the Math class.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- The arithmetic operators, and the two that surprise people: `/` and `%`
- Operator precedence, and when to add parentheses
- `++`, `--` and compound assignment
- Comparison and logical operators, and short-circuit evaluation
- Bitwise operators and shifts (enough to read flag code)
- The conditional operator `?:`
- The `Math` class

## Expressions

An **expression** is anything that produces a value: `42`, `x`, `x + 1`, `Math.Max(a, b)`, `age >= 18`. A **statement** does something: `total = x + 1;`. Most of programming is combining small expressions into bigger ones.

## Arithmetic

| Operator | Meaning | `int` example | `double` example |
|---|---|---|---|
| `+` | add | `7 + 2` → `9` | `7.0 + 2` → `9.0` |
| `-` | subtract | `7 - 2` → `5` | |
| `*` | multiply | `7 * 2` → `14` | |
| `/` | divide | `7 / 2` → **`3`** | `7.0 / 2` → `3.5` |
| `%` | remainder | `7 % 2` → `1` | `7.5 % 2` → `1.5` |

### Integer division

When **both** sides are integers, `/` throws away the fraction. That's often exactly what you want:

```csharp
int totalMinutes = 135;
int hours = totalMinutes / 60;     // 2
int minutes = totalMinutes % 60;   // 15
Console.WriteLine($"{hours}h {minutes}m");   // 2h 15m
```

### The remainder operator `%`

`a % b` is what's left after dividing `a` by `b`. It's useful far beyond math class:

```csharp
bool isEven = n % 2 == 0;                // even/odd
int lastDigit = n % 10;                   // 1234 % 10 → 4
int next = (index + 1) % items.Length;    // wrap around: ..., 8, 9, 0, 1, ...
bool everyFifth = i % 5 == 0;             // do something every 5th time
```

> [!PITFALL]
> In C#, the remainder has the **sign of the left side**: `-7 % 3` is `-1`, not `2` as in Python. To wrap negative numbers into a range, use `((n % m) + m) % m`.

## Precedence

From highest (done first) to lowest:

| Level | Operators |
|---|---|
| primary | `x.y`, `f(x)`, `a[i]`, `x++`, `x--`, `new` |
| unary | `-x`, `!x`, `++x`, `--x`, `(T)x` |
| multiplicative | `*`, `/`, `%` |
| additive | `+`, `-` |
| shift | `<<`, `>>` |
| relational | `<`, `>`, `<=`, `>=`, `is`, `as` |
| equality | `==`, `!=` |
| logical AND | `&` then `^` then `\|` |
| conditional AND | `&&` |
| conditional OR | `\|\|` |
| null-coalescing | `??` |
| conditional | `?:` |
| assignment | `=`, `+=`, `??=`, … |

```csharp
int r = 2 + 3 * 4;        // 14, not 20
int s = (2 + 3) * 4;      // 20
bool t = a > 0 && b > 0 || c > 0;   // means (a > 0 && b > 0) || c > 0
```

> [!HINT]
> You don't need to memorize this table. Remember "`* / %` before `+ -`", "comparisons before `&&` before `||`", and add parentheses whenever *you* had to think about it. Parentheses cost nothing and save the next reader (often you).

## Assignment, compound assignment, increments

```csharp
int score = 10;
score += 5;     // score = score + 5   → 15
score -= 3;     // → 12
score *= 2;     // → 24
score /= 5;     // → 4 (integer division)
score %= 3;     // → 1

score++;        // add 1
score--;        // subtract 1
```

`x++` (postfix) gives the **old** value and then adds one; `++x` (prefix) adds one and gives the **new** value:

```csharp
int a = 5;
int b = a++;    // b = 5, a = 6
int c = ++a;    // a = 7, c = 7
```

> [!HINT]
> Only use `++` and `--` as a statement on their own line (`count++;`) or in a `for` loop header. Inside bigger expressions they're a classic source of off-by-one bugs.

## Comparison

`==`, `!=`, `<`, `>`, `<=`, `>=` all produce a `bool`.

```csharp
bool adult = age >= 18;
bool same = name == "Ada";                  // strings compare by content
bool sameIgnoreCase = string.Equals(name, "ada", StringComparison.OrdinalIgnoreCase);
```

> [!PITFALL]
> `=` assigns; `==` compares. C# protects you a lot: `if (x = 5)` is a compile error, because `x = 5` is an `int`, not a `bool`. (Only with `bool` variables could you write `if (done = true)` by mistake, so compare bools directly: `if (done)`.)

## Logical operators

| Operator | Meaning | Short-circuits? |
|---|---|---|
| `!a` | not | — |
| `a && b` | and | yes: skips `b` if `a` is false |
| `a \|\| b` | or | yes: skips `b` if `a` is true |
| `a ^ b` | exclusive or: true if exactly one is true | no |
| `a & b`, `a \| b` | and / or that always evaluates both sides | no |

Short-circuiting lets the left side **guard** the right:

```csharp
if (count > 0 && total / count > 10) { }      // never divides by zero
if (name != null && name.Length > 3) { }      // never touches a null
```

> [!HINT]
> Put the cheap, safe check first and the expensive or risky one second. The order changes what runs, even when it doesn't change the result.

## The conditional operator

`condition ? valueIfTrue : valueIfFalse` is an `if/else` that produces a value:

```csharp
string label = score >= 50 ? "pass" : "fail";
int abs = n < 0 ? -n : n;
Console.WriteLine($"{count} item{(count == 1 ? "" : "s")}");   // parentheses needed inside {}
```

Both results must be the same type, or convertible to one. Keep it to simple choices; nested `?:` gets unreadable fast, and a `switch` expression (Module 6) is clearer.

## Bitwise operators and shifts

These work on the individual bits of integers. You'll mostly meet them in flags, permissions, colors and hashing.

```csharp
int a = 0b_1100;   // 12
int b = 0b_1010;   // 10
Console.WriteLine(Convert.ToString(a & b, 2));   // 1000   AND: bits set in both
Console.WriteLine(Convert.ToString(a | b, 2));   // 1110   OR: bits set in either
Console.WriteLine(Convert.ToString(a ^ b, 2));   // 110    XOR: bits set in exactly one
Console.WriteLine(1 << 4);                        // 16     shift left = multiply by 2⁴
Console.WriteLine(256 >> 2);                      // 64     shift right = divide by 2²

const int Read = 1, Write = 2, Delete = 4;        // flags: one bit each
int perms = Read | Write;                          // combine
bool canWrite = (perms & Write) != 0;              // test
perms &= ~Write;                                    // remove (~ flips every bit)
```

Module 11 shows the nicer way to do flags with `[Flags]` enums.

## The Math class

```csharp
Math.Abs(-5)              // 5
Math.Max(3, 9)            // 9
Math.Min(3, 9)            // 3
Math.Clamp(15, 0, 10)     // 10: force into a range
Math.Pow(2, 10)           // 1024 (a double)
Math.Sqrt(16)             // 4
Math.Round(2.567, 2)      // 2.57
Math.Floor(2.9)           // 2     Math.Ceiling(2.1) → 3
Math.PI                   // 3.14159…
Math.Sign(-8)             // -1
int.IsPow2(64)            // True (.NET 7+)
double.Lerp(0, 100, 0.25) // 25 (.NET 7+): linear interpolation
```

> [!PYTHON]
> `//` (floor division) doesn't exist; `/` on two ints already truncates (toward zero, unlike Python's floor). `**` doesn't exist; use `Math.Pow`. `and`/`or`/`not` are `&&`/`||`/`!`. There's no chained comparison: `0 < x < 10` must be written `0 < x && x < 10`, or with a pattern, `x is > 0 and < 10`.

## Practice

**1.** Given a number of seconds (e.g. `100000`), print it as days, hours, minutes and seconds.

:::hint
Peel off the biggest unit first with `/`, then keep the leftover with `%`. A day is 86,400 seconds.
:::

:::solution
```csharp
int total = 100_000;
int days = total / 86_400;
int hours = total % 86_400 / 3_600;
int minutes = total % 3_600 / 60;
int seconds = total % 60;
Console.WriteLine($"{days}d {hours}h {minutes}m {seconds}s");   // 1d 3h 46m 40s
```
:::

**2.** Write one expression that's `true` when `year` is a leap year: divisible by 4, but not by 100 unless also by 400.

:::solution
```csharp
int year = 2024;
bool leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
Console.WriteLine(leap);   // True; 1900 → False; 2000 → True
```
(.NET also has `DateTime.IsLeapYear(year)`, but writing it yourself is good practice with `%`, `&&` and `||`.)
:::

**3.** Sum the digits of a positive integer (e.g. `4096` → 19) using only `%`, `/` and a loop.

:::solution
```csharp
int n = 4096, sum = 0;
while (n > 0)
{
    sum += n % 10;   // last digit
    n /= 10;         // drop the last digit
}
Console.WriteLine(sum);   // 19
```
:::

## Project: Change maker

> [!PROJECT]
> A cashier tool. Ask for the amount due and the amount paid (decimals, e.g. `12.37` and `20`). Print the change, then the fewest bills and coins that make it up, using $20, $10, $5, $1, 25¢, 10¢, 5¢ and 1¢. Skip denominations with a count of zero. Reject payments that are too small.

```text
Amount due: 12.37
Amount paid: 20
Change: $7.63
  1 × $5
  2 × $1
  2 × 25¢
  1 × 10¢
  3 × 1¢
```

:::hint
Convert the change to **whole cents** first: `int cents = (int)Math.Round(change * 100);`. Integer `/` and `%` then do all the work, with no floating-point surprises.
:::

:::hint
Store the denominations (in cents) and their labels in two arrays and loop over them. Arrays are covered in Module 8; `int[] values = [2000, 1000, 500, 100, 25, 10, 5, 1];` is all you need.
:::

:::solution Project solution
```csharp
decimal due = ReadMoney("Amount due: ");
decimal paid = ReadMoney("Amount paid: ");

if (paid < due)
{
    Console.WriteLine($"Not enough: still owed {due - paid:C}.");
    return;
}

decimal change = paid - due;
Console.WriteLine($"Change: {change:C}");

int cents = (int)Math.Round(change * 100);          // work in whole cents from here on
int[] values = [2000, 1000, 500, 100, 25, 10, 5, 1];
string[] labels = ["$20", "$10", "$5", "$1", "25¢", "10¢", "5¢", "1¢"];

for (int i = 0; i < values.Length; i++)
{
    int count = cents / values[i];   // how many of this denomination fit
    cents %= values[i];              // what's left for the smaller ones
    if (count > 0)
        Console.WriteLine($"  {count} × {labels[i]}");
}

static decimal ReadMoney(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);   // input ended: stop, don't loop forever
        if (decimal.TryParse(line, out decimal amount) && amount >= 0)
            return amount;
        Console.WriteLine("  Enter an amount like 12.37");
    }
}
```
`{change:C}` uses your machine's currency settings: `$` on a US Mac, `€` in Germany. This "take as many of the biggest as fit, then move on" approach is called a **greedy algorithm**. It's optimal for US coins, though not for every coin system.
:::

## Quick reference

| Task | Code |
|---|---|
| whole-number division | `a / b` (both `int`) |
| remainder | `a % b` |
| even? | `n % 2 == 0` |
| wrap an index | `(i + 1) % length` |
| add to a variable | `x += 5;` |
| guard then use | `x != null && x.Length > 0` |
| choose a value | `cond ? a : b` |
| clamp | `Math.Clamp(v, min, max)` |
| power, root | `Math.Pow(b, e)`, `Math.Sqrt(x)` |
| test a flag bit | `(flags & Bit) != 0` |

## Self-check

**Q1.** What are `17 / 5`, `17 % 5`, `-17 % 5` and `17 / 5.0`?

:::answer
`3`, `2`, `-2` (the sign follows the left side), `3.4`.
:::

**Q2.** Why is `if (list != null && list.Count > 0)` safe, but `if (list.Count > 0 && list != null)` isn't?

:::answer
`&&` evaluates left to right and stops at the first `false`. In the first version a null list stops the check before `.Count` runs; in the second, `.Count` runs first and throws `NullReferenceException`.
:::

**Q3.** After `int a = 3; int b = a++ + ++a;`, what are `a` and `b`?

:::answer
`a` is 5, `b` is 8 (3 + 5): `a++` gives 3 and makes `a` 4, then `++a` makes it 5 and gives 5. This is exactly why you shouldn't write code like it.
:::
