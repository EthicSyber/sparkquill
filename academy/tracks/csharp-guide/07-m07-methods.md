---
title: "M7: Methods"
group: "Part 1: Foundations"
summary: Declaring and calling methods, parameters and return values, optional and named arguments, overloading, params, ref/out/in, tuples, expression bodies, local functions, recursion and scope.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Why methods exist, and how to declare and call them
- Return values and `void`
- Optional, named and `params` parameters
- Overloading: same name, different parameters
- `ref`, `out` and `in`: passing variables themselves
- Returning several values with tuples
- Expression-bodied methods, local functions and recursion
- Scope: where a variable can be seen

## Why methods

A method gives a **name** to a piece of logic. That buys you three things:

1. **Reuse**: write it once, call it from many places.
2. **Readability**: `if (IsValidEmail(input))` explains itself; twenty lines of string checks don't.
3. **Testability**: a method with inputs and an output can be tested on its own (Module 24).

## Declaring and calling

```csharp
//  return type   name        parameters
static double     CircleArea(double radius)
{
    return Math.PI * radius * radius;   // return sends a value back to the caller
}

double area = CircleArea(2.5);          // call it with an argument
Console.WriteLine(area);                 // 19.634954084936208
```

- The **return type** says what comes back. `void` means nothing comes back.
- **Parameters** are the inputs, each with a type and a name.
- `return` ends the method immediately. Every path through a non-`void` method must return a value (or the compiler reports CS0161).

```csharp
static void Greet(string name)          // void: does something, returns nothing
{
    if (string.IsNullOrWhiteSpace(name)) return;   // return with no value: just leave
    Console.WriteLine($"Hello, {name}!");
}
```

### Where methods live

In `Program.cs` with top-level statements, methods you write at the bottom are **local functions** of the hidden `Main`. That's fine for small programs. In other files, methods live inside a class:

```csharp
public static class Geometry
{
    public static double CircleArea(double radius) => Math.PI * radius * radius;
}

double a = Geometry.CircleArea(3);
```

`static` means you call it on the class itself, without creating an object. Methods that belong to an object (non-static) arrive in Module 9.

## Parameters are copies

Arguments are passed **by value**: the method gets its own copy of the variable.

```csharp
static void Double(int n) { n *= 2; }

int x = 5;
Double(x);
Console.WriteLine(x);    // 5: the method changed its copy, not x
```

(For reference types, the *reference* is copied, so the method can change the object it points to. Module 11 covers this.)

## Optional and named arguments

```csharp
static string Pad(string text, int width = 10, char fill = ' ')   // defaults make parameters optional
    => text.PadRight(width, fill);

Pad("hi");                      // width 10, fill ' '
Pad("hi", 5);                   // fill ' '
Pad("hi", fill: '.');           // named argument: skip width, set fill
Pad(width: 4, text: "hi");      // any order when named
```

> [!HINT]
> Named arguments make calls with `bool` or number literals readable: `SendEmail(to, subject, isUrgent: true)` beats `SendEmail(to, subject, true)`. Use them freely.

Optional parameters must come after required ones, and their defaults must be compile-time constants.

## params: any number of arguments

```csharp
static int Sum(params int[] numbers)
{
    int total = 0;
    foreach (int n in numbers) total += n;
    return total;
}

Sum();             // 0
Sum(1, 2, 3);      // 6
Sum([4, 5]);       // 9: an array works too
```

## Overloading

Several methods can share a name if their parameter lists differ:

```csharp
public static class Shapes
{
    public static double Area(double radius) => Math.PI * radius * radius;      // circle
    public static double Area(double width, double height) => width * height;  // rectangle
}

Shapes.Area(2);        // calls the first
Shapes.Area(3, 4);     // calls the second
```

The return type alone can't distinguish overloads.

> [!PITFALL]
> Overloading works for methods in a **class**, not for local functions. The methods you write at the bottom of a top-level `Program.cs` are local functions, so two of them named `Area` give error **CS0128** ("already defined"). Put overloads in a static class, as above.

## ref, out and in

Sometimes a method needs to work on the caller's **variable itself**, not a copy:

| Modifier | The method… | Caller must… |
|---|---|---|
| `ref` | can read **and** change the caller's variable | initialize it, and write `ref` at the call |
| `out` | **must** assign it before returning (it's an extra output) | write `out`; no need to initialize |
| `in` | can read it but not change it (passes big structs efficiently) | nothing special |

```csharp
static void Swap(ref int a, ref int b) => (a, b) = (b, a);

int p = 1, q = 2;
Swap(ref p, ref q);                 // p = 2, q = 1

static bool TryDivide(int a, int b, out int result)
{
    if (b == 0) { result = 0; return false; }
    result = a / b;
    return true;
}

if (TryDivide(10, 3, out int r)) Console.WriteLine(r);   // 3
```

> [!HINT]
> You already used `out` with `int.TryParse`. That's the main place you'll use it: the **Try pattern** (return `bool`, give the result through `out`). For everything else, returning a tuple is usually cleaner than `out`.

## Returning several values: tuples

```csharp
static (int Min, int Max, double Average) Stats(int[] values)
{
    int min = int.MaxValue, max = int.MinValue, sum = 0;
    foreach (int v in values)
    {
        min = Math.Min(min, v);
        max = Math.Max(max, v);
        sum += v;
    }
    return (min, max, (double)sum / values.Length);
}

var s = Stats([4, 8, 15, 16, 23, 42]);
Console.WriteLine($"{s.Min}..{s.Max}, avg {s.Average:F1}");

var (lo, hi, avg) = Stats([1, 2, 3]);   // deconstruct into separate variables
```

## Expression-bodied methods

A method that's just one expression can use `=>`:

```csharp
static bool IsEven(int n) => n % 2 == 0;
static string Shout(string s) => s.ToUpperInvariant() + "!";
```

## Local functions

A method declared **inside** another method can only be used there. It's handy for small helpers:

```csharp
static double Average(int[] values)
{
    if (values.Length == 0) return 0;
    return Total() / (double)values.Length;

    int Total()                      // local function: sees `values` from the enclosing method
    {
        int t = 0;
        foreach (int v in values) t += v;
        return t;
    }
}
```

Mark it `static` (`static int Total(int[] v)`) when it doesn't need the outer variables. That prevents accidentally capturing them.

## Recursion

A method that calls itself. Every recursive method needs a **base case** that stops it:

```csharp
static long Factorial(int n) => n <= 1 ? 1 : n * Factorial(n - 1);
Factorial(5);   // 120 = 5 × 4 × 3 × 2 × 1

static int CountDigits(int n) => n < 10 ? 1 : 1 + CountDigits(n / 10);
```

> [!PITFALL]
> Without a base case (or with very deep recursion, around tens of thousands of calls), the program crashes with a **StackOverflowException**, which can't be caught. For long chains, use a loop instead.

## Scope

A variable exists only inside the `{ }` block where it's declared:

```csharp
for (int i = 0; i < 3; i++)
{
    int squared = i * i;
}
// Console.WriteLine(i);        ❌ CS0103: i doesn't exist here
// Console.WriteLine(squared);  ❌ CS0103
```

You can't declare a local with the same name as one in an enclosing block (CS0136). That protects you from accidentally using the wrong one.

## Designing good methods

- **Name it with a verb** that says what it does: `CalculateTax`, `IsValidEmail`, `TryParseCommand`. A `bool` method reads well as a question: `IsEmpty`, `HasPermission`, `CanRetry`.
- **Do one thing.** If you need "and" to describe it, split it.
- **Prefer inputs → output** over reading and writing global state. Such *pure* methods are easy to test and reuse.
- **Keep it short**: if it doesn't fit on your screen, look for a piece to extract.
- **Document public methods** with `///` comments; editors show them on hover:

```csharp
/// <summary>Returns the price including sales tax, rounded to the cent.</summary>
/// <param name="price">Price before tax.</param>
/// <param name="rate">Tax rate, e.g. 0.0825 for 8.25%.</param>
static decimal WithTax(decimal price, decimal rate) =>
    Math.Round(price * (1 + rate), 2, MidpointRounding.AwayFromZero);
```

> [!PYTHON]
> `def f(x, y=2)` maps to `static int F(int x, int y = 2)`. Named arguments are like keyword arguments; `params int[]` is like `*args`. There's no `**kwargs`. Overloading doesn't exist in Python. Returning `(a, b)` works in both, but C# tuples have a fixed shape and optional names.

## Practice

**1.** Write `static bool IsPrime(int n)` and print every prime under 50.

:::hint
A number is prime if it's at least 2 and nothing from 2 up to its square root divides it evenly.
:::

:::solution
```csharp
for (int i = 0; i < 50; i++)
    if (IsPrime(i)) Console.Write(i + " ");

static bool IsPrime(int n)
{
    if (n < 2) return false;
    for (int d = 2; d * d <= n; d++)
        if (n % d == 0) return false;
    return true;
}
```
:::

**2.** Write two overloads of `Describe`: one taking an `int` (prints "even"/"odd"), one taking a `string` (prints its length).

:::hint
Overloads need to live in a class (see the pitfall above). A `static class Describer` at the bottom of `Program.cs` works.
:::

:::solution
```csharp
Console.WriteLine(Describer.Describe(7));        // 7 is odd
Console.WriteLine(Describer.Describe("hello"));  // "hello" has 5 characters

static class Describer
{
    public static string Describe(int n) => $"{n} is {(n % 2 == 0 ? "even" : "odd")}";
    public static string Describe(string s) => $"\"{s}\" has {s.Length} characters";
}
```
Type declarations like `static class Describer` must come **after** all top-level statements in `Program.cs`.
:::

**3.** Write a recursive `Power(double b, int e)` for non-negative `e`, without `Math.Pow`.

:::solution
```csharp
Console.WriteLine(Power(2, 10));   // 1024

static double Power(double b, int e) => e == 0 ? 1 : b * Power(b, e - 1);
```
:::

## Project: Calculator with memory

> [!PROJECT]
> Build a calculator REPL (read-eval-print loop). The user types lines like `12.5 * 4`, `2 ^ 8`, `sqrt 81` or `m + 3`, where `m` means "the last result". Commands: `help`, `history` (the last 10 results), `quit`.
>
> Structure it with methods: `TryParseOperand`, `TryCalculate`, and `PrintHelp`. `TryCalculate` must use the Try pattern (`bool` + `out double result` + `out string error`) and handle division by zero and unknown operators without exceptions.

```text
> 12.5 * 4
= 50
> m / 0
Error: can't divide by zero
> sqrt m
= 7.0710678118654755
> history
  50
  7.0710678118654755
> quit
```

:::hint
Split the line with `Split(' ', StringSplitOptions.RemoveEmptyEntries)`. Two parts means a unary operation (`sqrt 81`); three parts means a binary one (`12.5 * 4`).
:::

:::hint
`TryParseOperand(string text, double memory, out double value)`: if the text is `"m"`, the value is `memory`; otherwise use `double.TryParse` with `CultureInfo.InvariantCulture`.
:::

:::hint
For history without collections (those come in Module 16), use a fixed array of 10 plus a counter, and write at `count % 10`.
:::

:::solution Project solution
```csharp
using System.Globalization;

double memory = 0;
double[] history = new double[10];
int historyCount = 0;

Console.WriteLine("Calculator. Type 'help' for commands.");
while (true)
{
    Console.Write("> ");
    string line = (Console.ReadLine() ?? "quit").Trim();
    if (line.Length == 0) continue;

    switch (line.ToLowerInvariant())
    {
        case "quit":
            return;
        case "help":
            PrintHelp();
            continue;
        case "history":
            int start = Math.Max(0, historyCount - history.Length);
            for (int i = start; i < historyCount; i++)
                Console.WriteLine($"  {history[i % history.Length]}");
            continue;
    }

    string[] parts = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
    bool ok;
    double result;
    string error;

    if (parts.Length == 2 && TryParseOperand(parts[1], memory, out double x))
        ok = TryCalculate(parts[0], x, double.NaN, out result, out error);
    else if (parts.Length == 3 && TryParseOperand(parts[0], memory, out double a)
                               && TryParseOperand(parts[2], memory, out double b))
        ok = TryCalculate(parts[1], a, b, out result, out error);
    else
    {
        Console.WriteLine("Error: I don't understand that. Try 'help'.");
        continue;
    }

    if (!ok)
    {
        Console.WriteLine($"Error: {error}");
        continue;
    }

    memory = result;
    history[historyCount % history.Length] = result;
    historyCount++;
    Console.WriteLine($"= {result}");
}

static bool TryParseOperand(string text, double memory, out double value)
{
    if (text.Equals("m", StringComparison.OrdinalIgnoreCase))
    {
        value = memory;
        return true;
    }
    return double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out value);
}

static bool TryCalculate(string op, double a, double b, out double result, out string error)
{
    result = 0;
    error = "";

    switch (op.ToLowerInvariant())
    {
        case "+": result = a + b; return true;
        case "-": result = a - b; return true;
        case "*": result = a * b; return true;
        case "^": result = Math.Pow(a, b); return true;
        case "/" or "%" when b == 0:
            error = "can't divide by zero";
            return false;
        case "/": result = a / b; return true;
        case "%": result = a % b; return true;
        case "sqrt" when a < 0:
            error = "can't take the square root of a negative number";
            return false;
        case "sqrt": result = Math.Sqrt(a); return true;
        case "abs": result = Math.Abs(a); return true;
        default:
            error = $"unknown operator '{op}'";
            return false;
    }
}

static void PrintHelp()
{
    Console.WriteLine("  a + b, a - b, a * b, a / b, a % b, a ^ b");
    Console.WriteLine("  sqrt a, abs a");
    Console.WriteLine("  use m for the last result, e.g. 'm * 2'");
    Console.WriteLine("  history, help, quit");
}
```
Notice the `when` clauses: `case "/" or "%" when b == 0` runs before the plain `case "/"`, so the order of cases matters. `double` division by zero wouldn't throw (it gives infinity), but a calculator should still say no.
:::

## Quick reference

| Task | Code |
|---|---|
| method with result | `static int Add(int a, int b) => a + b;` |
| no result | `static void Log(string m) { ... }` |
| optional parameter | `int retries = 3` |
| named argument | `Send(to, urgent: true)` |
| any number of args | `params int[] values` |
| change caller's variable | `ref int x` + `ref` at the call |
| extra output | `out int result` (the Try pattern) |
| several results | `(int Min, int Max) Range(...)` |
| deconstruct | `var (lo, hi) = Range(...);` |
| helper inside a method | a local function, `static` if possible |

## Self-check

**Q1.** Why doesn't `static void AddOne(int n) { n++; }` change the caller's variable, and how would you make it?

:::answer
Arguments are passed by value, so the method changes its own copy. Use `ref int n` and call it with `AddOne(ref x)`, or better, return the new value: `x = AddOne(x)`.
:::

**Q2.** `ref` vs `out`: which one requires the variable to be initialized before the call, and which requires the method to assign it?

:::answer
`ref` requires initialization before the call. `out` requires the method to assign it before returning.
:::

**Q3.** What does every recursive method need?

:::answer
A base case that stops the recursion, and each recursive call must move closer to it.
:::
