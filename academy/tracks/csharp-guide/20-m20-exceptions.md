---
title: "M20: Exceptions and error handling"
group: "Part 4: Robust code"
summary: How exceptions work, try/catch/finally, catch order, filters, rethrowing, custom exceptions, guard clauses, and exceptions vs Try vs Result.
decks: [csharp]
---
## What you'll learn

- How an exception travels up the call stack
- `try`, `catch` and `finally`, catch order, and `when` filters
- `throw;` versus `throw ex;`, and wrapping with an inner exception
- Choosing a built-in exception, and writing your own
- Guard clauses with the `ThrowIf` helpers
- When to throw, when to use the Try pattern, and when to return a Result
- Last-chance handlers, and why you never swallow errors

## How an exception travels

When something goes wrong that the current method can't deal with, it **throws** an exception: an object describing the problem. The method stops at that line, and so does every method that called it, one after another up the **call stack**, until a `catch` that matches is found:

```csharp
static int ParseAge(string text)
{
    Console.WriteLine($"  ParseAge(\"{text}\")");
    return int.Parse(text);                        // throws FormatException for "ten"
}

static int AgeNextYear(string text)
{
    Console.WriteLine("  AgeNextYear starts");
    int age = ParseAge(text);
    Console.WriteLine("  AgeNextYear finishes");   // skipped when ParseAge throws
    return age + 1;
}

try
{
    Console.WriteLine(AgeNextYear("41"));
    Console.WriteLine(AgeNextYear("ten"));
}
catch (FormatException ex)
{
    Console.WriteLine($"Caught: {ex.Message}");
}
```

```text
  AgeNextYear starts
  ParseAge("41")
  AgeNextYear finishes
42
  AgeNextYear starts
  ParseAge("ten")
Caught: The input string 'ten' was not in a correct format.
```

For `"ten"`, `int.Parse` threw a `FormatException`. `ParseAge` didn't catch it, so it stopped; `AgeNextYear` didn't either, so "AgeNextYear finishes" never printed. The `catch` at the top handled it. If nothing catches an exception, the program ends with "Unhandled exception" and the **stack trace**: the list of methods it passed through, which is the first thing to read when debugging.

> [!PYTHON]
> Same model as Python's `raise` and `try`/`except`/`finally`. `catch (FormatException ex)` is `except ValueError as ex`, `throw;` is a bare `raise`, and an inner exception is `raise ... from ex`. C# has no `else` clause on `try`.

## try, catch, finally

A `try` can have several `catch` blocks. They're checked **in order**, and the first one whose type matches (including subclasses) wins, so put specific exceptions before general ones. `finally` runs whether the `try` succeeded, threw, or returned:

```csharp
static string FirstLine(string path)
{
    try
    {
        using var reader = new StreamReader(path);
        return reader.ReadLine() ?? "(empty)";
    }
    catch (FileNotFoundException)
    {
        return "(no such file)";
    }
    catch (UnauthorizedAccessException)
    {
        return "(not allowed)";
    }
    catch (IOException ex)                          // the base class goes last
    {
        return $"(I/O error: {ex.Message})";
    }
    finally
    {
        Console.WriteLine($"  checked {path}");
    }
}

File.WriteAllText("notes.txt", "Buy milk\nCall Ada");
Console.WriteLine(FirstLine("notes.txt"));
Console.WriteLine(FirstLine("missing.txt"));
```

```text
  checked notes.txt
Buy milk
  checked missing.txt
(no such file)
```

`FileNotFoundException` derives from `IOException`, so its `catch` has to come first; the compiler refuses to build the other order (error CS0160: a previous catch clause already catches all exceptions of this type). `using` is a `try`/`finally` written for you: the reader is disposed even when `ReadLine` throws.

## Exception filters: catch ... when

A `when` clause adds a condition to a `catch`. If it's false, that `catch` is skipped as if it didn't match, and the search goes on:

```csharp
using System.Net;

static void Fetch(int status) =>
    throw new HttpRequestException($"Server said {status}", null, (HttpStatusCode)status);

foreach (var status in new[] { 503, 404 })
{
    try
    {
        Fetch(status);
    }
    catch (HttpRequestException ex) when (ex.StatusCode == HttpStatusCode.ServiceUnavailable)
    {
        Console.WriteLine("503: try again later");
    }
    catch (HttpRequestException ex)
    {
        Console.WriteLine($"Giving up: {ex.Message}");
    }
}
```

```text
503: try again later
Giving up: Server said 404
```

Filters are the clean way to retry only **transient** failures (a 503, a timeout) and let everything else through, which the project uses. A filter runs before the stack unwinds, so a debugger or crash dump still shows where the exception started.

## Rethrowing: throw; versus throw ex;

Sometimes you catch an exception to do something (log it, undo a change) and then let it continue. Write `throw;`, not `throw ex;`:

```csharp
foreach (var action in new Action[] { Config.RethrowRight, Config.RethrowWrong })
{
    try { action(); }
    catch (Exception ex)
    {
        string top = ex.StackTrace!.Split('\n')[0].Trim();
        Console.WriteLine($"{action.Method.Name,-12} trace starts {top[..top.IndexOf(" in ")]}");
    }
}

static class Config
{
    static void Load() => throw new InvalidOperationException("config missing");

    public static void RethrowRight()
    {
        try { Load(); }
        catch (InvalidOperationException) { throw; }          // keeps the original stack trace
    }

    public static void RethrowWrong()
    {
        try { Load(); }
        catch (InvalidOperationException ex) { throw ex; }    // restarts the trace here
    }
}
```

```text
RethrowRight trace starts at Config.Load()
RethrowWrong trace starts at Config.RethrowWrong()
```

`throw ex;` throws the same object again, but resets its stack trace to the current line, so the trace no longer shows where the problem really happened (`Load`). The compiler warns about it (CA2200).

To add context, throw a **new** exception and pass the original as its **inner exception**:

```csharp
static int ReadPort(string text)
{
    try
    {
        return int.Parse(text);
    }
    catch (FormatException ex)
    {
        throw new InvalidOperationException($"Port setting '{text}' is not a number", ex);
    }
}

try
{
    ReadPort("eighty");
}
catch (InvalidOperationException ex)
{
    Console.WriteLine(ex.Message);
    Console.WriteLine($"  because: {ex.InnerException?.GetType().Name}: {ex.InnerException?.Message}");
}
```

```text
Port setting 'eighty' is not a number
  because: FormatException: The input string 'eighty' was not in a correct format.
```

The outer message says what the program was doing; the inner one says what failed underneath. Logging the whole exception (`ex.ToString()`) prints both, with both stack traces.

## Choosing an exception

Use a built-in exception when one fits. Callers already know them:

| Situation | Throw |
|---|---|
| An argument is `null` | `ArgumentNullException` |
| An argument is out of its allowed range | `ArgumentOutOfRangeException` |
| An argument is wrong in another way | `ArgumentException` |
| The object isn't in a state where this call makes sense | `InvalidOperationException` |
| The operation isn't supported by this type | `NotSupportedException` |
| A key or item doesn't exist | `KeyNotFoundException` |
| The work was cancelled | `OperationCanceledException` (M23) |

Never throw `Exception`, `SystemException` or `NullReferenceException` yourself: they say nothing about what went wrong, and catching them catches everything else too.

Write your **own** exception when callers need to handle that failure specifically, usually because it's part of your domain: an order that can't be fulfilled, a payment that's declined. Derive from `Exception` (or a base class of your own), end the name in `Exception`, and give it properties with the details:

```csharp
// Exceptions.cs (excerpt)
public sealed class OutOfStockException(int orderId, string sku, int requested, int available)
    : OrderException(orderId, $"Order {orderId}: only {available} of {sku} left, {requested} requested")
{
    public string Sku { get; } = sku;
    public int Requested { get; } = requested;
    public int Available { get; } = available;
}
```

## Guard clauses

A **guard clause** checks an argument at the top of a method and throws straight away, so bad input fails loudly at the cause rather than as a confusing error later. .NET has one-line helpers that fill in the parameter name:

```csharp
static decimal Discount(decimal price, int percent, string? code)
{
    ArgumentOutOfRangeException.ThrowIfNegative(price);
    ArgumentOutOfRangeException.ThrowIfGreaterThan(percent, 100);
    ArgumentException.ThrowIfNullOrWhiteSpace(code);
    return price * (100 - percent) / 100;
}

Console.WriteLine(Discount(80m, 25, "SPRING"));
try { Discount(80m, 150, "SPRING"); }
catch (ArgumentOutOfRangeException ex) { Console.WriteLine(ex.Message); }
try { Discount(80m, 10, " "); }
catch (ArgumentException ex) { Console.WriteLine(ex.Message); }
```

```text
60
percent ('150') must be less than or equal to '100'. (Parameter 'percent')
Actual value was 150.
The value cannot be an empty string or composed entirely of whitespace. (Parameter 'code')
```

The family: `ArgumentNullException.ThrowIfNull`, `ArgumentException.ThrowIfNullOrEmpty` and `ThrowIfNullOrWhiteSpace`, and `ArgumentOutOfRangeException.ThrowIfNegative`, `ThrowIfZero`, `ThrowIfNegativeOrZero`, `ThrowIfGreaterThan`, `ThrowIfLessThan`, `ThrowIfEqual` and friends. `ObjectDisposedException.ThrowIf` covers using an object after `Dispose`.

## Exceptions, Try, or Result?

Exceptions are for **exceptional** situations: things that shouldn't happen in normal operation, or that the code at hand can't sensibly deal with. When failure is an ordinary, expected answer (the user typed something that isn't a number), use the **Try pattern**: return `bool` and pass the result out:

```csharp
string[] inputs = ["42", "forty-two", "", "2147483648"];

foreach (var text in inputs)
{
    if (int.TryParse(text, out int value))
        Console.WriteLine($"'{text}' -> {value}");
    else
        Console.WriteLine($"'{text}' is not an int");
}
```

```text
'42' -> 42
'forty-two' is not an int
'' is not an int
'2147483648' is not an int
```

Besides being clearer, it's much faster. Throwing builds an object and captures a stack trace:

```csharp
using System.Diagnostics;

const int N = 100_000;
var clock = Stopwatch.StartNew();
int bad = 0;
for (int i = 0; i < N; i++)
{
    try { int.Parse("oops"); }
    catch (FormatException) { bad++; }
}
Console.WriteLine($"Parse + catch:  {clock.Elapsed.TotalMilliseconds,7:F1} ms");

clock.Restart();
bad = 0;
for (int i = 0; i < N; i++)
    if (!int.TryParse("oops", out _)) bad++;
Console.WriteLine($"TryParse:       {clock.Elapsed.TotalMilliseconds,7:F1} ms");
```

```text
Parse + catch:    294.2 ms
TryParse:           2.2 ms
```

A third option, popular in functional code, is a **Result** type: a value that holds either a success or an error, so the method's signature says it can fail and the caller can't forget to check. C# doesn't have one built in, but a small one takes a dozen lines (the project has one). A rule of thumb:

| Use | When |
|---|---|
| Throw | a bug (bad arguments), a broken assumption, or a failure this code can't handle (disk full, network down) |
| Try pattern | failure is common and the caller decides (parsing input, looking up a key) |
| Result | failure is a normal outcome with details, especially across several steps |

## Don't swallow errors

The worst exception handling is an empty `catch`:

```csharp
try { File.Delete("important.db"); } catch { }
```

It compiles without a warning, and it hides every failure, including bugs, forever. Catch only what you can handle, as close as possible to where you can handle it, and let the rest reach a place that logs it. For anything that reaches the top, .NET has a last-chance hook:

```csharp
// Program.cs (excerpt)
AppDomain.CurrentDomain.UnhandledException += (_, e) =>
    Console.Error.WriteLine($"FATAL: {e.ExceptionObject}");   // last-chance log; the app still exits
```

It can log, but it can't rescue the program: after it runs, the process ends. In ASP.NET Core (M27), `UseExceptionHandler` turns unhandled exceptions into a 500 response and a log entry instead.

## Practice

**1.** What does this print?

```csharp
static int Check()
{
    try
    {
        Console.WriteLine("try");
        return 1;
    }
    finally
    {
        Console.WriteLine("finally");
    }
}

Console.WriteLine(Check());
```

:::answer
`try`, `finally`, `1`. The `return` value is computed, then the `finally` runs before the method actually returns.
:::

**2.** Write `ReadSetting(Dictionary<string, string> settings, string key)` that returns the value, and throws an `InvalidOperationException` mentioning the key when it's missing, with the original `KeyNotFoundException` as the inner exception.

:::solution
```csharp
static string ReadSetting(Dictionary<string, string> settings, string key)
{
    try
    {
        return settings[key];
    }
    catch (KeyNotFoundException ex)
    {
        throw new InvalidOperationException($"Setting '{key}' is missing from the config", ex);
    }
}

var settings = new Dictionary<string, string> { ["port"] = "8080" };
Console.WriteLine(ReadSetting(settings, "port"));
try { ReadSetting(settings, "host"); }
catch (InvalidOperationException ex) { Console.WriteLine($"{ex.Message} ({ex.InnerException!.GetType().Name})"); }
```

`settings.TryGetValue(key, out var value)` would avoid the inner exception entirely; this exercise is about wrapping.
:::

**3.** Retry a flaky operation up to 3 times, but only for `TimeoutException`, using a `when` filter. Any other exception must escape on the first try.

:::solution
```csharp
int calls = 0;
string Flaky()
{
    calls++;
    if (calls < 3) throw new TimeoutException($"attempt {calls} timed out");
    return "done";
}

for (int attempt = 1; ; attempt++)
{
    try
    {
        Console.WriteLine(Flaky());
        break;
    }
    catch (TimeoutException ex) when (attempt < 3)
    {
        Console.WriteLine($"retrying after: {ex.Message}");
    }
}
```

On the third attempt the filter is false, so a third timeout would escape to the caller instead of looping forever.
:::

## Project: Order processor

> [!PROJECT]
> Build `OrderProcessor`, which takes a batch of orders through stock reservation and card payment:
> 1. custom exceptions: an abstract `OrderException` with the order id, `OutOfStockException` (SKU, requested, available) and `PaymentDeclinedException` (reason, with the gateway's exception as inner);
> 2. guard clauses: a missing customer, an empty order, a quantity of 0 or less, or an unknown product are **bugs in the input** and throw argument exceptions that are not caught;
> 3. a pretend payment gateway that declines some cards, times out on others, and is "down" for one; transient failures are retried up to 3 attempts with a `when` filter;
> 4. if payment fails, the stock reservation is undone (`catch { Release; throw; }`) and the order is reported as failed with its reason;
> 5. a report of every order, the number of retries, and the stock left; then the same stock check written with a `Result<T>` instead of an exception;
> 6. a last-chance `UnhandledException` handler, demonstrated by an order with an unknown product.

:::hint
Separate **expected** failures from **bugs**. Every expected failure is an `OrderException`, so `Process` can catch that one base class and turn it into an outcome, while `ArgumentException`s fly past it.
:::

:::hint
The retry loop is `for (int attempt = 1; ; attempt++)` with `return` on success, `catch (GatewayException ex) when (ex.IsTransient && attempt < MaxAttempts)` to retry, and a second `catch (GatewayException ex)` that wraps it in a `PaymentDeclinedException`.
:::

:::solution Project solution
Create the project with `dotnet new console -n OrderProcessor`, then add these files.

```csharp
// Exceptions.cs
namespace OrderProcessor;

/// <summary>Base class for every expected order failure. Catch this to handle them all.</summary>
public abstract class OrderException(int orderId, string message, Exception? inner = null)
    : Exception(message, inner)
{
    public int OrderId { get; } = orderId;
}

public sealed class OutOfStockException(int orderId, string sku, int requested, int available)
    : OrderException(orderId, $"Order {orderId}: only {available} of {sku} left, {requested} requested")
{
    public string Sku { get; } = sku;
    public int Requested { get; } = requested;
    public int Available { get; } = available;
}

public sealed class PaymentDeclinedException(int orderId, string reason, Exception? inner = null)
    : OrderException(orderId, $"Order {orderId}: payment declined ({reason})", inner)
{
    public string Reason { get; } = reason;
}

/// <summary>A gateway problem that may go away if we try again.</summary>
public sealed class GatewayException(string message, bool isTransient) : Exception(message)
{
    public bool IsTransient { get; } = isTransient;
}
```

```csharp
// Model.cs
namespace OrderProcessor;

public record OrderLine(string Sku, int Quantity);

public record Order(int Id, string Customer, string Card, IReadOnlyList<OrderLine> Lines);

public class Inventory(Dictionary<string, int> stock)
{
    public int Available(string sku) => stock.GetValueOrDefault(sku);

    /// <summary>Takes every line out of stock, or none of them.</summary>
    public void Reserve(Order order)
    {
        foreach (var line in order.Lines)
        {
            int have = Available(line.Sku);
            if (have < line.Quantity)
                throw new OutOfStockException(order.Id, line.Sku, line.Quantity, have);
        }
        foreach (var line in order.Lines) stock[line.Sku] -= line.Quantity;
    }

    public void Release(Order order)
    {
        foreach (var line in order.Lines) stock[line.Sku] += line.Quantity;
    }
}

/// <summary>A pretend card gateway with predictable failures, for the demo.</summary>
public class PaymentGateway
{
    readonly Dictionary<string, int> _timeoutsLeft = new() { ["4000-0000-0000-0119"] = 2 };   // fails twice, then works

    public string Charge(string card, decimal amount)
    {
        if (card.EndsWith("0002")) throw new GatewayException("card_declined: insufficient funds", isTransient: false);
        if (_timeoutsLeft.TryGetValue(card, out var left) && left > 0)
        {
            _timeoutsLeft[card] = left - 1;
            throw new GatewayException("gateway timeout", isTransient: true);
        }
        if (card == "4000-0000-0000-0666") throw new GatewayException("gateway down for maintenance", isTransient: true);
        return $"ch_{Math.Abs(HashCode.Combine(card, amount)) % 100000:D5}";
    }
}
```

```csharp
// Processor.cs
namespace OrderProcessor;

public record Outcome(int OrderId, bool Ok, string Detail);

public class Processor(Inventory inventory, PaymentGateway gateway, IReadOnlyDictionary<string, decimal> prices)
{
    const int MaxAttempts = 3;
    public int Retries { get; private set; }

    public Outcome Process(Order order)
    {
        Validate(order);                                       // bugs in the input: let them fly
        try
        {
            inventory.Reserve(order);
            try
            {
                var charge = ChargeWithRetry(order);
                return new Outcome(order.Id, true, $"charged {Total(order):C} ({charge})");
            }
            catch
            {
                inventory.Release(order);                      // undo the reservation...
                throw;                                         // ...and keep the original exception
            }
        }
        catch (OrderException ex)                              // expected failures become outcomes
        {
            return new Outcome(order.Id, false, ex.Message);
        }
    }

    string ChargeWithRetry(Order order)
    {
        for (int attempt = 1; ; attempt++)
        {
            try
            {
                return gateway.Charge(order.Card, Total(order));
            }
            catch (GatewayException ex) when (ex.IsTransient && attempt < MaxAttempts)
            {
                Retries++;                                     // filter matched: try again
            }
            catch (GatewayException ex)
            {
                throw new PaymentDeclinedException(order.Id, ex.Message, inner: ex);
            }
        }
    }

    decimal Total(Order order) => order.Lines.Sum(l => prices[l.Sku] * l.Quantity);

    void Validate(Order order)
    {
        ArgumentNullException.ThrowIfNull(order);
        ArgumentException.ThrowIfNullOrWhiteSpace(order.Customer);
        if (order.Lines.Count == 0)
            throw new ArgumentException($"Order {order.Id} has no lines", nameof(order));
        foreach (var line in order.Lines)
        {
            ArgumentOutOfRangeException.ThrowIfNegativeOrZero(line.Quantity);
            if (!prices.ContainsKey(line.Sku))
                throw new ArgumentException($"Order {order.Id}: unknown product {line.Sku}", nameof(order));
        }
    }
}
```

```csharp
// Result.cs
namespace OrderProcessor;

/// <summary>Success with a value, or failure with an error message. No exceptions.</summary>
public readonly record struct Result<T>
{
    public T? Value { get; }
    public string? Error { get; }
    public bool IsOk => Error is null;

    Result(T? value, string? error) { Value = value; Error = error; }

    public static Result<T> Ok(T value) => new(value, null);
    public static Result<T> Fail(string error) => new(default, error);
}

public static class ResultInventory
{
    /// <summary>The Try-style version of Inventory.Reserve: failure is a normal return value.</summary>
    public static Result<Order> TryReserve(this Inventory inventory, Order order)
    {
        foreach (var line in order.Lines)
        {
            int have = inventory.Available(line.Sku);
            if (have < line.Quantity)
                return Result<Order>.Fail($"Order {order.Id}: only {have} of {line.Sku} left, {line.Quantity} requested");
        }
        inventory.Reserve(order);
        return Result<Order>.Ok(order);
    }
}
```

```csharp
// Program.cs
using System.Globalization;
using OrderProcessor;

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("en-US");
AppDomain.CurrentDomain.UnhandledException += (_, e) =>
    Console.Error.WriteLine($"FATAL: {e.ExceptionObject}");   // last-chance log; the app still exits

var prices = new Dictionary<string, decimal> { ["KB-01"] = 49.99m, ["MS-02"] = 19.99m, ["MN-27"] = 189m };
var inventory = new Inventory(new() { ["KB-01"] = 5, ["MS-02"] = 10, ["MN-27"] = 1 });
var processor = new Processor(inventory, new PaymentGateway(), prices);

Order[] orders =
[
    new(1001, "Ada",   "4242-4242-4242-4242", [new("KB-01", 2), new("MS-02", 1)]),
    new(1002, "Linus", "4000-0000-0000-0002", [new("MN-27", 1)]),          // declined
    new(1003, "Grace", "4242-4242-4242-4242", [new("MN-27", 1)]),          // gets the monitor back
    new(1004, "Ken",   "4000-0000-0000-0119", [new("MS-02", 3)]),          // two timeouts, then OK
    new(1005, "Barb",  "4242-4242-4242-4242", [new("KB-01", 9)]),          // out of stock
    new(1006, "Dennis","4000-0000-0000-0666", [new("MS-02", 1)]),          // gateway down
];

var outcomes = orders.Select(processor.Process).ToList();
foreach (var o in outcomes)
    Console.WriteLine($"{(o.Ok ? "OK  " : "FAIL")} {o.OrderId}  {o.Detail}");
Console.WriteLine($"{outcomes.Count(o => o.Ok)} processed, {outcomes.Count(o => !o.Ok)} failed, {processor.Retries} retries");
Console.WriteLine($"Stock left: KB-01 {inventory.Available("KB-01")}, MS-02 {inventory.Available("MS-02")}, MN-27 {inventory.Available("MN-27")}");

// The same stock check without exceptions:
var check = inventory.TryReserve(new Order(1007, "Ada", "4242-4242-4242-4242", [new("MN-27", 1)]));
Console.WriteLine(check.IsOk ? "Reserved 1007" : $"Result: {check.Error}");

// A bug in the input is not an order failure: it should stop the program.
processor.Process(new Order(1008, "Ada", "4242-4242-4242-4242", [new("XX-99", 1)]));
```

```text
$ dotnet run
OK   1001  charged $119.97 (ch_17183)
FAIL 1002  Order 1002: payment declined (card_declined: insufficient funds)
OK   1003  charged $189.00 (ch_35405)
OK   1004  charged $59.97 (ch_84338)
FAIL 1005  Order 1005: only 3 of KB-01 left, 9 requested
FAIL 1006  Order 1006: payment declined (gateway down for maintenance)
3 processed, 3 failed, 4 retries
Stock left: KB-01 3, MS-02 6, MN-27 0
Result: Order 1007: only 0 of MN-27 left, 1 requested
FATAL: System.ArgumentException: Order 1008: unknown product XX-99 (Parameter 'order')
   at OrderProcessor.Processor.Validate(Order order) in .../Processor.cs:line 65
   at OrderProcessor.Processor.Process(Order order) in .../Processor.cs:line 13
   at Program.<Main>$(String[] args) in .../Program.cs:line 34
Unhandled exception. System.ArgumentException: Order 1008: unknown product XX-99 (Parameter 'order')
...
```

(The file paths in the stack traces are shortened.) Order 1003 gets the only monitor because 1002's reservation was released when its card was declined. The charge ids depend on .NET's per-process hash seed, so yours will differ. The final crash is the point of the last order: an unknown product is a bug in the caller's data, so it's logged and stops the program instead of being reported as an ordinary failed order.
:::

> [!CHALLENGE]
> Add a `--dry-run` flag that runs every check without charging, and write the report to `report.json` (M21 covers JSON). Then make the gateway's timeouts random with a seeded `Random`, add exponential back-off between retries (`await Task.Delay(100 * 2^attempt)` once you've done M23), and count how many orders succeed only because of a retry.

## Quick reference

| Need | Use |
|---|---|
| Handle a failure | `try { ... } catch (SpecificException ex) { ... }` |
| Always run clean-up | `finally { ... }`, or `using` for `IDisposable` |
| Catch only sometimes | `catch (HttpRequestException ex) when (ex.StatusCode == ...)` |
| Let it continue after logging | `throw;` (never `throw ex;`) |
| Add context | `throw new InvalidOperationException("what we were doing", ex);` |
| Check arguments | `ArgumentNullException.ThrowIfNull(x)`, `ArgumentOutOfRangeException.ThrowIfNegative(n)` |
| Expected, common failure | `bool TryX(..., out T result)` |
| Failure as a value | a `Result<T>` type with `IsOk`, `Value`, `Error` |
| Your own exception | `class XException(...) : Exception(message)` with detail properties |
| Log what nothing caught | `AppDomain.CurrentDomain.UnhandledException += ...` |

## Self-check

**Q1.** In what order must `catch (IOException)` and `catch (FileNotFoundException)` appear, and why?

:::answer
`FileNotFoundException` first. Catch blocks are checked in order and `FileNotFoundException` is a kind of `IOException`, so a general `IOException` block first would always win; the compiler reports the specific one as unreachable (CS0160).
:::

**Q2.** What's the difference between `throw;` and `throw ex;` inside a `catch`?

:::answer
`throw;` rethrows the current exception with its original stack trace. `throw ex;` throws the same object but resets the stack trace to the current line, hiding where the error really started.
:::

**Q3.** `int.Parse` on user input in a loop that runs a million times, with a `catch (FormatException)` for bad values. What would you change, and why?

:::answer
Use `int.TryParse`. Bad input is expected here, not exceptional, and throwing and catching costs far more than a failed `TryParse` (about 100 times more in this module's measurement). The code is also clearer.
:::

**Q4.** Why does the project let an unknown product crash the program but report an out-of-stock order as a normal failure?

:::answer
Running out of stock is a normal business outcome that the processor knows how to handle: undo, report, move on. An unknown product means the input itself is wrong (a bug upstream), and continuing could hide that bug or corrupt data. Failing loudly, with a log, gets it fixed.
:::
