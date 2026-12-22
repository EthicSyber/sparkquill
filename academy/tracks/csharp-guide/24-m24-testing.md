---
title: "M24: Unit testing"
group: "Part 4: Robust code"
summary: xUnit, Arrange-Act-Assert, Facts and Theories, testing exceptions, test doubles, and designing code to be testable.
decks: [csharp]
labs: [dotnet-cli-workflow]
---
## What you'll learn

- What a unit test is, and what it buys you
- A solution with a library and an xUnit test project, and `dotnet test`
- `[Fact]`, `[Theory]` and `[InlineData]`, and the Arrange-Act-Assert shape
- Asserting values, collections and exceptions, including async ones
- Fakes, stubs and spies through interfaces
- Testing code that depends on the clock or on randomness
- What makes code hard to test, and how to fix it

## Why test?

So far you have checked your programs by running them and reading the output. That works once. It stops working the day you change something: did the change break the calculator's memory? The password tips? The order processor's retry? You'd have to run every scenario again by hand, and nobody does.

A **unit test** is a small method that runs one piece of your code with known input and checks the result. A test project holds hundreds of them, and `dotnet test` runs them all in a second or two. Then you can change code without fear: if the tests still pass, the behaviour they describe still works.

Tests pay you back three ways:

- **Safety**: a change that breaks something fails a test straight away, not in front of a user.
- **Design**: code that is easy to test is usually better code: small pieces, clear inputs and outputs, no hidden dependencies.
- **Documentation**: a test named `Common_passwords_score_zero_whatever_the_case` says exactly what the code promises, and it can't go out of date, because it runs.

## A solution with a test project

Tests live in their own project, next to the code they test. A **solution** (`.slnx`) groups the projects so one command builds and tests them all. This module uses **xUnit.net v3**, the most widely used test framework for .NET. Install its project templates once:

```bash
dotnet new install xunit.v3.templates
```

Then build the shape every tested .NET app has: the code in `src/`, the tests in `tests/`:

```bash
mkdir Toolbox && cd Toolbox
dotnet new sln -n Toolbox                                  # Toolbox.slnx
dotnet new classlib -n Toolbox -o src/Toolbox              # the code under test
dotnet new xunit3 -n Toolbox.Tests -o tests/Toolbox.Tests  # the tests
dotnet sln add src/Toolbox tests/Toolbox.Tests
dotnet add tests/Toolbox.Tests reference src/Toolbox       # the tests can see the library
```

The `xunit3` template also writes a `global.json` next to the solution, which tells `dotnet test` to use the newer Microsoft Testing Platform:

```json
{
  "test": {
    "runner": "Microsoft.Testing.Platform"
  }
}
```

Delete the template's `Class1.cs` and `UnitTest1.cs`, and you have an empty, tested-by-nothing solution. M25 goes deeper into solutions and project references; here you only need the one reference from the tests to the library.

> [!NOTE]
> Test code is code you can't ship but must keep. Name it like the code it tests: `Calculator` is tested by `CalculatorTests`, in a folder layout that mirrors `src/`.

## Your first test: a Fact

The M5 password checker scored passwords inside its input loop. A loop that reads the keyboard can't be tested by a method call, so the first job is to pull the scoring out into a method that takes a string and **returns** a result. This is the library version (the rules are exactly M5's):

```csharp
// src/Toolbox/PasswordChecker.cs
namespace Toolbox;

public enum Rating { Weak, Okay, Strong }

public record PasswordReport(int Score, Rating Rating, IReadOnlyList<string> Tips);

/// <summary>The M5 password checker, with the scoring pulled out of the input loop.</summary>
public static class PasswordChecker
{
    static readonly string[] Common =
        ["password", "123456", "12345678", "qwerty", "letmein", "welcome", "admin", "iloveyou", "monkey", "dragon"];

    public static PasswordReport Check(string password)
    {
        ArgumentNullException.ThrowIfNull(password);
        bool hasLower = password.Any(char.IsLower);
        bool hasUpper = password.Any(char.IsUpper);
        bool hasDigit = password.Any(char.IsDigit);
        bool hasSymbol = password.Any(c => !char.IsLetterOrDigit(c) && !char.IsWhiteSpace(c));
        bool hasTriple = Enumerable.Range(2, Math.Max(0, password.Length - 2))
            .Any(i => password[i] == password[i - 1] && password[i] == password[i - 2]);
        bool isCommon = Common.Contains(password, StringComparer.OrdinalIgnoreCase);

        int score = (password.Length >= 8 ? 1 : 0) + (password.Length >= 12 ? 1 : 0)
                  + (hasLower ? 1 : 0) + (hasUpper ? 1 : 0) + (hasDigit ? 1 : 0) + (hasSymbol ? 1 : 0);
        if (hasTriple) score = Math.Max(0, score - 1);
        if (isCommon) score = 0;

        var tips = new List<string>();
        if (isCommon) tips.Add("this is one of the most common passwords; never use it");
        if (password.Length < 8) tips.Add("use at least 8 characters");
        else if (password.Length < 12) tips.Add("12+ characters makes it much stronger");
        if (!hasLower) tips.Add("add a lowercase letter");
        if (!hasUpper) tips.Add("add an uppercase letter");
        if (!hasDigit) tips.Add("add a digit");
        if (!hasSymbol) tips.Add("add a symbol");
        if (hasTriple) tips.Add("avoid 3 identical characters in a row");

        Rating rating = score <= 2 ? Rating.Weak : score <= 4 ? Rating.Okay : Rating.Strong;
        return new PasswordReport(score, rating, tips);
    }
}
```

A test is a public method marked `[Fact]` in a public class. This one checks that a long, mixed password gets full marks:

```csharp
// tests/Toolbox.Tests/PasswordCheckerTests.cs (excerpt)
namespace Toolbox.Tests;

public class PasswordCheckerTests
{
    [Fact]
    public void A_long_mixed_password_is_strong()
    {
        // Arrange
        string password = "Tr0ub4dor&3-horse";

        // Act
        PasswordReport report = PasswordChecker.Check(password);

        // Assert
        Assert.Equal(6, report.Score);
        Assert.Equal(Rating.Strong, report.Rating);
        Assert.Empty(report.Tips);
    }
}
```

Every good test has the same three parts, **Arrange-Act-Assert**:

1. **Arrange**: set up the input and anything the code needs.
2. **Act**: call the one thing you're testing. Usually one line.
3. **Assert**: check what came back. A failed `Assert` throws, and the test fails.

The name is a sentence about behaviour, not `Test1`. When it fails in six months, the name alone should tell you what broke. Underscores make long names readable; xUnit shows them as they are.

> [!TIP]
> `Assert.Equal(expected, actual)` takes the **expected** value first. Swap them and a failure message tells you the opposite of the truth.

## Theories: one test, many inputs

Common passwords must score 0 whatever their case. That's one rule with many examples. Rather than copy the test, write a `[Theory]` with one `[InlineData]` per case; xUnit runs it once for each, passing the values as arguments:

```csharp
// tests/Toolbox.Tests/PasswordCheckerTests.cs (excerpt)
[Theory]
[InlineData("password")]
[InlineData("PASSWORD")]
[InlineData("LetMeIn")]
public void Common_passwords_score_zero_whatever_the_case(string password)
{
    PasswordReport report = PasswordChecker.Check(password);

    Assert.Equal(0, report.Score);
    Assert.Contains("this is one of the most common passwords; never use it", report.Tips);
}
```

A theory can take the expected values too, which turns a table of examples into a test. Each row tests one more rule, and the comments say which:

```csharp
// tests/Toolbox.Tests/PasswordCheckerTests.cs (excerpt)
[Theory]
[InlineData("abc", 1, Rating.Weak)]              // lower only
[InlineData("abcdefgh", 2, Rating.Weak)]         // 8+ and lower
[InlineData("abcdefgH1", 4, Rating.Okay)]        // 8+, lower, upper, digit
[InlineData("abcdefgH1!", 5, Rating.Strong)]
[InlineData("aaabcdefgH1!", 5, Rating.Strong)]   // 12+ earns one, the triple loses one
public void Score_counts_each_rule(string password, int score, Rating rating)
{
    PasswordReport report = PasswordChecker.Check(password);

    Assert.Equal(score, report.Score);
    Assert.Equal(rating, report.Rating);
}
```

`[InlineData]` only takes constants (strings, numbers, enums, `null`). For objects, use `[MemberData(nameof(Cases))]` with a static `TheoryData<...>` property; the idea is the same.

## Running the tests

From the solution folder:

```bash
dotnet test
```

```text
Running tests from /Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64)
/Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64) passed (843ms)

Test run summary: Passed!
  total: 54
  failed: 0
  succeeded: 54
  skipped: 0
  duration: 1s 142ms
```

That's the whole suite you'll build in this module: 54 tests in about a second. Run it after every change. To run part of it, filter by class or method:

```bash
dotnet test --filter-class "Toolbox.Tests.CalculatorTests"
dotnet test --filter-method "*Common_passwords*"
```

### When a test fails

Break something on purpose to see what failure looks like. Change one expected value in a calculator test from 43 to 42 and run it:

```text
failed Toolbox.Tests.CalculatorTests.M_means_the_last_result (4ms)
  from /Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64)
  Assert.Equal() Failure: Values differ
  Expected: 42
  Actual:   43
    at Toolbox.Tests.CalculatorTests.M_means_the_last_result() in /Users/you/code/Toolbox/tests/Toolbox.Tests/CalculatorTests.cs:54
    at System.Reflection.MethodBaseInvoker.InterpretedInvoke_Method(Object obj, IntPtr* args)
    at System.Reflection.MethodBaseInvoker.InvokeWithNoArgs(Object obj, BindingFlags invokeAttr)
/Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64) failed with 1 error(s) (1s 042ms)
Exit code: 2

Test run summary: Failed!
  total: 16
  failed: 1
  succeeded: 15
  skipped: 0
  duration: 1s 346ms
Test run completed with non-success exit code: 2. At least one test failed. See: https://aka.ms/testingplatform/exitcodes
```

You get the test's name, what it expected and what it got, and the file and line of the failing assert. The run's exit code is non-zero, which is what makes a build server (M30) stop a broken change.

> [!PITFALL]
> A test you have never seen fail might not test anything. When you write a test for a bug, run it **before** the fix and watch it fail; then fix the code and watch it pass. That proves the test can catch the bug.

## Asserting the right thing

| Check | Assert |
|---|---|
| Equal values | `Assert.Equal(expected, actual)`; `Assert.NotEqual` |
| Doubles | `Assert.Equal(0.3, result, precision: 10)` (decimal places) |
| True or false | `Assert.True(ok, "message if it fails")`, `Assert.False` |
| Null | `Assert.Null(x)`, `Assert.NotNull(x)` |
| Collections | `Assert.Equal([1, 2, 3], list)`, `Assert.Empty`, `Assert.Contains`, `Assert.DoesNotContain` |
| Exactly one item | `var only = Assert.Single(list)` (returns it) |
| Text | `Assert.StartsWith`, `Assert.EndsWith`, `Assert.Matches(regex, s)` |
| Type | `var e = Assert.IsType<Enemy>(x)` (exact type), `Assert.IsAssignableFrom<T>` |
| Exceptions | `var ex = Assert.Throws<ArgumentException>(() => ...)` |
| Async exceptions | `await Assert.ThrowsAsync<T>(() => SomethingAsync())` |

**Doubles.** Floating-point arithmetic is binary, so `0.1 + 0.2` is `0.30000000000000004`, and `Assert.Equal(0.3, result)` fails. Compare to a number of decimal places instead:

```csharp
// tests/Toolbox.Tests/CalculatorTests.cs (excerpt)
[Fact]
public void Decimals_are_close_not_equal()
{
    _calc.TryEvaluate("0.1 + 0.2", out double result, out _);

    Assert.NotEqual(0.3, result);          // binary floating point: 0.30000000000000004
    Assert.Equal(0.3, result, precision: 10);
}
```

**Exceptions.** `Assert.Throws<T>` runs the lambda and passes only if it throws exactly `T` (not a subclass; use `Assert.ThrowsAny<T>` for that). It returns the exception, so you can check its details:

```csharp
// tests/Toolbox.Tests/ProcessorTests.cs (excerpt)
var ex = Assert.Throws<ArgumentException>(() => processor.Process(OrderOf("XX-99", 1)));

Assert.Equal("order", ex.ParamName);
Assert.StartsWith("Order 1: unknown product XX-99", ex.Message);
```

Test the **failure paths** as carefully as the happy path. In M20 you decided which problems are bugs (they throw) and which are expected (they become outcomes). Tests are where that decision gets written down for good.

> [!TIP]
> One behaviour per test, but as many asserts as that behaviour needs. "Charges the total and takes the stock" can assert the charge and the stock; it shouldn't also test retries.

## Designing code you can test

Look at what made the M5 and M7 programs hard to test, and what changed in the library versions:

| Hard to test | Easy to test |
|---|---|
| Reads `Console.ReadLine` and writes `Console.WriteLine` inside the logic | Takes input as parameters and **returns** a result; the console code just calls it |
| Keeps state in local variables of `Main` (the calculator's memory) | Keeps state in an object you can create fresh for each test |
| Calls `DateTime.Now` | Asks a `TimeProvider` it was given |
| Calls `new Random()` or `Random.Shared` inside | Takes a `Random` it was given |
| Creates its dependencies with `new` (a real payment gateway) | Takes an **interface** in its constructor |
| Talks to a real file, database or network | Talks to an interface; a test passes a fake |

The calculator shows the first two. Its input loop became a `TryEvaluate` method on a `Calculator` object that owns its memory and history; the M7 `Main` would now be a few lines that read a line, call `TryEvaluate` and print:

```csharp
// src/Toolbox/Calculator.cs
using System.Globalization;

namespace Toolbox;

/// <summary>The M7 calculator without the console: one line in, a result or an error out.</summary>
public class Calculator
{
    public const int HistorySize = 10;
    readonly Queue<double> _history = new();

    public double Memory { get; private set; }
    public IReadOnlyCollection<double> History => _history;

    /// <summary>Evaluates "a op b", "op a" or with m for the last result. Never throws for bad input.</summary>
    public bool TryEvaluate(string line, out double result, out string error)
    {
        result = 0;
        string[] parts = (line ?? "").Split(' ', StringSplitOptions.RemoveEmptyEntries);
        bool ok;
        if (parts.Length == 2 && TryParseOperand(parts[1], out double x))
            ok = TryCalculate(parts[0], x, double.NaN, out result, out error);
        else if (parts.Length == 3 && TryParseOperand(parts[0], out double a) && TryParseOperand(parts[2], out double b))
            ok = TryCalculate(parts[1], a, b, out result, out error);
        else
        {
            error = "I don't understand that";
            return false;
        }
        if (!ok) return false;

        Memory = result;
        _history.Enqueue(result);
        if (_history.Count > HistorySize) _history.Dequeue();
        return true;
    }

    bool TryParseOperand(string text, out double value)
    {
        if (text.Equals("m", StringComparison.OrdinalIgnoreCase))
        {
            value = Memory;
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
            case "/" or "%" when b == 0: error = "can't divide by zero"; return false;
            case "/": result = a / b; return true;
            case "%": result = a % b; return true;
            case "sqrt" when a < 0: error = "can't take the square root of a negative number"; return false;
            case "sqrt": result = Math.Sqrt(a); return true;
            case "abs": result = Math.Abs(a); return true;
            default: error = $"unknown operator '{op}'"; return false;
        }
    }
}
```

xUnit creates a **new instance of the test class for every test**, so a field initialised in the class is fresh each time and tests can't leak memory or history into each other:

```csharp
// tests/Toolbox.Tests/CalculatorTests.cs (excerpt)
public class CalculatorTests
{
    readonly Calculator _calc = new();   // xUnit makes a new instance of this class for every test

    [Fact]
    public void M_means_the_last_result()
    {
        _calc.TryEvaluate("6 * 7", out _, out _);

        _calc.TryEvaluate("m + 1", out double result, out _);

        Assert.Equal(43, result);
    }
}
```

## Test doubles: fakes, stubs and spies

The M20 order processor charged cards through a `PaymentGateway` it was handed. A test can't use a real card gateway, and the pretend one has its failures wired to particular card numbers. To control the gateway from a test, the processor needs to depend on what a gateway **does**, not on one particular class. That's an interface:

```csharp
// src/Toolbox/Orders/Model.cs (excerpt)
/// <summary>Anything that can charge a card. Tests pass a fake one.</summary>
public interface IPaymentGateway
{
    /// <summary>Returns a charge id, or throws GatewayException.</summary>
    string Charge(string card, decimal amount);
}

public class PaymentGateway : IPaymentGateway { /* as in M20 */ }
```

and the processor's constructor takes `IPaymentGateway gateway` instead of `PaymentGateway gateway`. Nothing else changes. Now a test can pass its own gateway. A class written for a test, standing in for a real dependency, is a **test double**, and the common kinds have names:

- a **stub** returns canned answers ("this time, time out; next time, succeed");
- a **spy** records how it was called, so the test can assert on it ("charged once, for 99.98");
- a **fake** is a working but simple version (an in-memory list instead of a database).

This one is a stub and a spy at once. It answers from a script of functions, one per call, and keeps a list of every call:

```csharp
// tests/Toolbox.Tests/ProcessorTests.cs (excerpt)
class FakeGateway(params Func<string>[] script) : IPaymentGateway
{
    public List<(string Card, decimal Amount)> Calls { get; } = [];

    public string Charge(string card, decimal amount)
    {
        Calls.Add((card, amount));
        return script[Math.Min(Calls.Count, script.Length) - 1]();   // the last answer repeats
    }

    public static string Ok() => "ch_test";
    public static string Timeout() => throw new GatewayException("gateway timeout", isTransient: true);
    public static string Declined() => throw new GatewayException("card_declined", isTransient: false);
}
```

With it, the retry rule from M20 becomes three short, exact tests:

```csharp
// tests/Toolbox.Tests/ProcessorTests.cs (excerpt)
[Fact]
public void A_timeout_is_retried_until_it_works()
{
    var gateway = new FakeGateway(FakeGateway.Timeout, FakeGateway.Timeout, FakeGateway.Ok);
    var (processor, _) = Make(gateway);

    Outcome outcome = processor.Process(OrderOf("MS-02", 1));

    Assert.True(outcome.Ok);
    Assert.Equal(3, gateway.Calls.Count);
    Assert.Equal(2, processor.Retries);
}
```

> [!NOTE]
> Libraries such as NSubstitute and Moq generate doubles for you (`Substitute.For<IPaymentGateway>()`), which saves typing once you have many interfaces. Write a few by hand first: then you'll know exactly what the library is doing.

## Time and randomness

Code that reads the clock gives a different answer every time you run it, and a test can't wait 30 days to see a trial expire. .NET's answer is `TimeProvider`: an abstract class with `GetUtcNow()`, `GetLocalNow()`, timers and delays. Production code takes a `TimeProvider` and is given `TimeProvider.System`; a test gives it a `FakeTimeProvider` (from the `Microsoft.Extensions.TimeProvider.Testing` package) whose clock moves only when the test says so:

```csharp
// src/Toolbox/TrialLicense.cs
namespace Toolbox;

/// <summary>A 30-day trial. It asks a TimeProvider for "now", so a test can move the clock.</summary>
public class TrialLicense(DateTimeOffset startedAt, TimeProvider clock)
{
    public static readonly TimeSpan Length = TimeSpan.FromDays(30);

    public DateTimeOffset EndsAt => startedAt + Length;
    public bool IsExpired => clock.GetUtcNow() >= EndsAt;

    public int DaysLeft
    {
        get
        {
            TimeSpan left = EndsAt - clock.GetUtcNow();
            return left <= TimeSpan.Zero ? 0 : (int)Math.Ceiling(left.TotalDays);
        }
    }
}
```

```bash
dotnet add tests/Toolbox.Tests package Microsoft.Extensions.TimeProvider.Testing
```

```csharp
// tests/Toolbox.Tests/TimeAndRandomTests.cs (excerpt)
[Fact]
public void It_expires_exactly_thirty_days_later()
{
    var clock = new FakeTimeProvider(Start);
    var trial = new TrialLicense(Start, clock);

    clock.Advance(TimeSpan.FromDays(30) - TimeSpan.FromSeconds(1));
    Assert.False(trial.IsExpired);
    Assert.Equal(1, trial.DaysLeft);

    clock.Advance(TimeSpan.FromSeconds(1));
    Assert.True(trial.IsExpired);
    Assert.Equal(0, trial.DaysLeft);
}
```

The test checks the exact edge, one second before and at 30 days, and runs in microseconds.

**Randomness** works the same way: take the `Random` as a parameter. A `Random` made with a seed, `new Random(42)`, produces the same sequence every run, so a test is repeatable:

```csharp
// src/Toolbox/PasswordGenerator.cs
namespace Toolbox;

/// <summary>Makes random passwords. The Random comes in from outside, so a test can pass a seeded one.</summary>
public class PasswordGenerator(Random random)
{
    const string Lower = "abcdefghijkmnopqrstuvwxyz";
    const string Upper = "ABCDEFGHJKLMNPQRSTUVWXYZ";
    const string Digits = "23456789";
    const string Symbols = "!@#$%^&*-_=+?";

    public string Generate(int length = 16)
    {
        ArgumentOutOfRangeException.ThrowIfLessThan(length, 12);
        string all = Lower + Upper + Digits + Symbols;
        // One of each kind first, so every password has all four...
        var chars = new List<char> { Pick(Lower), Pick(Upper), Pick(Digits), Pick(Symbols) };
        while (chars.Count < length)
        {
            char next = Pick(all);
            if (chars.Count >= 2 && chars[^1] == next && chars[^2] == next) continue;   // never 3 in a row
            chars.Add(next);
        }
        // ...then shuffle, so they are not always at the front.
        for (int i = chars.Count - 1; i > 0; i--)
        {
            int j = random.Next(i + 1);
            (chars[i], chars[j]) = (chars[j], chars[i]);
        }
        return new string([.. chars]);
    }

    char Pick(string from) => from[random.Next(from.Length)];
}
```

The best test for random output checks a **property** that must hold for every output, over many outputs: every generated password is 16 characters and rates Strong with the checker from earlier. A thousand seeded runs take a few milliseconds:

```csharp
// tests/Toolbox.Tests/TimeAndRandomTests.cs (excerpt)
[Fact]
public void Every_password_it_makes_is_strong()
{
    var generator = new PasswordGenerator(new Random(2026));

    for (int i = 0; i < 1000; i++)
    {
        string password = generator.Generate();
        Assert.Equal(16, password.Length);
        Assert.Equal(Rating.Strong, PasswordChecker.Check(password).Rating);
    }
}
```

> [!PITFALL]
> `System.Random` is predictable by design, which is what makes it testable. For real secrets (passwords, tokens, keys) production code should use `RandomNumberGenerator`, which can't be predicted. A good design takes the source of randomness as a parameter, so tests can still pass a seeded one.

## What not to test

- **The framework.** Don't test that `List<T>.Add` adds. Test your code's decisions.
- **Private methods directly.** Test them through the public method that uses them. If a private method is so complex that it needs its own tests, it's asking to be its own class.
- **Implementation details.** Assert what the code promises (the score, the outcome, the stock), not how it gets there. Tests that check internals break every time you refactor, and you'll stop trusting them.
- **Trivial code.** A property with a plain `get; set;` doesn't need a test. A property with a rule does.

## Practice

**1.** `Slug.From(title)` turns a title into a URL-safe slug: lower case, ASCII letters and digits kept, every run of anything else becomes one `-`, and no `-` at either end. Write a theory that pins down at least five cases, including an empty title and a title with no letters at all.

:::solution
```csharp
// src/Toolbox/Practice/Slug.cs
using System.Text;

namespace Toolbox.Practice;

public static class Slug
{
    /// <summary>"Hello, World!" becomes "hello-world".</summary>
    public static string From(string title)
    {
        var sb = new StringBuilder();
        foreach (char c in title.ToLowerInvariant())
        {
            if (char.IsAsciiLetterOrDigit(c)) sb.Append(c);
            else if (sb.Length > 0 && sb[^1] != '-') sb.Append('-');
        }
        return sb.ToString().TrimEnd('-');
    }
}
```

```csharp
// tests/Toolbox.Tests/Practice/SlugTests.cs
using Toolbox.Practice;

namespace Toolbox.Tests.Practice;

public class SlugTests
{
    [Theory]
    [InlineData("Hello, World!", "hello-world")]
    [InlineData("  C# 14 -- what's new?  ", "c-14-what-s-new")]
    [InlineData("already-a-slug", "already-a-slug")]
    [InlineData("Ünïcode Çafé", "n-code-af")]
    [InlineData("!!!", "")]
    [InlineData("", "")]
    public void Makes_url_safe_slugs(string title, string expected)
    {
        Assert.Equal(expected, Slug.From(title));
    }
}
```

The `Ünïcode Çafé` row documents a real decision: letters outside ASCII are dropped. A test that writes it down means nobody changes it by accident.
:::

**2.** Test this async method: that it counts words across lines, that a `null` reader throws `ArgumentNullException`, and that a cancelled token stops it.

```csharp
// src/Toolbox/Practice/WordCounter.cs (excerpt)
public static async Task<int> CountAsync(TextReader reader, CancellationToken ct = default)
```

:::hint
Test methods can be `async Task`. Use `await Assert.ThrowsAsync<T>(...)`, and `ThrowsAnyAsync` for cancellation: the method may throw `TaskCanceledException`, a subclass of `OperationCanceledException`.
:::

:::solution
```csharp
// src/Toolbox/Practice/WordCounter.cs
namespace Toolbox.Practice;

public static class WordCounter
{
    public static async Task<int> CountAsync(TextReader reader, CancellationToken ct = default)
    {
        ArgumentNullException.ThrowIfNull(reader);
        int words = 0;
        while (await reader.ReadLineAsync(ct) is string line)
            words += line.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length;
        return words;
    }
}
```

```csharp
// tests/Toolbox.Tests/Practice/WordCounterTests.cs
using Toolbox.Practice;

namespace Toolbox.Tests.Practice;

public class WordCounterTests
{
    [Fact]
    public async Task Counts_words_on_every_line()
    {
        using var reader = new StringReader("the quick brown\n\n  fox  jumps ");

        int words = await WordCounter.CountAsync(reader, TestContext.Current.CancellationToken);

        Assert.Equal(5, words);
    }

    [Fact]
    public async Task A_null_reader_is_refused()
    {
        await Assert.ThrowsAsync<ArgumentNullException>(
            () => WordCounter.CountAsync(null!, TestContext.Current.CancellationToken));
    }

    [Fact]
    public async Task It_stops_when_cancelled()
    {
        using var reader = new StringReader("one two three");
        using var cts = new CancellationTokenSource();
        cts.Cancel();

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => WordCounter.CountAsync(reader, cts.Token));
    }
}
```

xUnit v3 gives every test a token, `TestContext.Current.CancellationToken`, that fires if the run is stopped. Its analyzers warn when you call a method that takes a token without passing one (`warning xUnit1051`), so pass it everywhere except the test that is about cancellation.
:::

**3.** This greeting can't be tested, because the answer depends on when the test runs:

```csharp
// excerpt
static string Greet(string name) =>
    DateTime.Now.Hour < 12 ? $"Good morning, {name}" : DateTime.Now.Hour < 18 ? $"Good afternoon, {name}" : $"Good evening, {name}";
```

Make it testable and test the edges: 11:59 is morning, 12:00 is afternoon, 18:00 is evening.

:::solution
```csharp
// src/Toolbox/Practice/Greeter.cs
namespace Toolbox.Practice;

public class Greeter(TimeProvider clock)
{
    public string Greet(string name)
    {
        int hour = clock.GetLocalNow().Hour;
        string part = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
        return $"{part}, {name}";
    }
}
```

```csharp
// tests/Toolbox.Tests/Practice/GreeterTests.cs
using Microsoft.Extensions.Time.Testing;
using Toolbox.Practice;

namespace Toolbox.Tests.Practice;

public class GreeterTests
{
    [Theory]
    [InlineData(0, "Good morning, Ada")]
    [InlineData(11, "Good morning, Ada")]
    [InlineData(12, "Good afternoon, Ada")]
    [InlineData(17, "Good afternoon, Ada")]
    [InlineData(18, "Good evening, Ada")]
    [InlineData(23, "Good evening, Ada")]
    public void Greets_by_the_hour(int hour, string expected)
    {
        var clock = new FakeTimeProvider(new DateTimeOffset(2026, 12, 22, hour, 30, 0, TimeSpan.Zero));
        clock.SetLocalTimeZone(TimeZoneInfo.Utc);

        Assert.Equal(expected, new Greeter(clock).Greet("Ada"));
    }
}
```

`GetLocalNow()` uses the provider's time zone, so the test sets it to UTC; otherwise the result would depend on the machine's zone, which is exactly the kind of hidden input this module is about. Reading the clock once, into `hour`, also fixes a quiet bug in the original: it read `DateTime.Now` twice, and the hour could change between the two reads.
:::

## Project: Test the toolbox

> [!PROJECT]
> Write a test suite for three programs from earlier modules, after reshaping each one so it can be tested:
> 1. the **M5 password checker**: `PasswordChecker.Check(string)` returning a `PasswordReport` (score, rating, tips), with facts and theories for every scoring rule, the tips, common passwords and `null`;
> 2. the **M7 calculator**: a `Calculator` class with `TryEvaluate(line, out result, out error)`, `Memory` and `History`; test every operator, every error message, `m`, that a failed line leaves memory alone, and that history keeps the last ten;
> 3. the **M20 order processor**: depend on an `IPaymentGateway` interface, and with a fake gateway test a charge, out of stock (never charged), a retried timeout, giving up after three timeouts (stock put back), a decline (never retried), and input bugs that throw;
> 4. a **trial licence** that expires after 30 days, tested with `FakeTimeProvider`, and a **password generator** taking a `Random`, tested for repeatability and for always producing strong passwords.

:::hint
Start with the reshaping, not the tests. For each program, ask "what goes in, what comes out?" and make that a method. Then each test is three lines: make the input, call the method, check the output.
:::

:::hint
For the processor, write a small helper that builds a processor around a fake gateway with known stock (`Make(gateway, keyboards: 1)`), so each test only says what is special about it.
:::

:::solution Project solution
The solution layout:

```text
Toolbox/
├── Toolbox.slnx
├── global.json
├── src/Toolbox/
│   ├── Toolbox.csproj
│   ├── PasswordChecker.cs
│   ├── Calculator.cs
│   ├── PasswordGenerator.cs
│   ├── TrialLicense.cs
│   └── Orders/                 Exceptions.cs, Model.cs, Processor.cs, Result.cs from M20
└── tests/Toolbox.Tests/
    ├── Toolbox.Tests.csproj
    ├── PasswordCheckerTests.cs
    ├── CalculatorTests.cs
    ├── ProcessorTests.cs
    └── TimeAndRandomTests.cs
```

`PasswordChecker.cs`, `Calculator.cs`, `TrialLicense.cs` and `PasswordGenerator.cs` are shown above. The M20 files move into `Orders/` with the namespace `Toolbox.Orders`; `Model.cs` gains the `IPaymentGateway` interface, and `Processor`'s constructor takes `IPaymentGateway gateway`. The test project file, after `dotnet add package`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>

  <ItemGroup>
    <Content Include="xunit.runner.json" CopyToOutputDirectory="PreserveNewest" />
  </ItemGroup>

  <ItemGroup>
    <Using Include="Xunit" />
  </ItemGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Extensions.TimeProvider.Testing" Version="11.1.0" />
    <PackageReference Include="xunit.v3.mtp-v2" Version="4.0.4" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="..\..\src\Toolbox\Toolbox.csproj" />
  </ItemGroup>

</Project>
```

The tests:

```csharp
// tests/Toolbox.Tests/PasswordCheckerTests.cs
namespace Toolbox.Tests;

public class PasswordCheckerTests
{
    [Fact]
    public void A_long_mixed_password_is_strong()
    {
        // Arrange
        string password = "Tr0ub4dor&3-horse";

        // Act
        PasswordReport report = PasswordChecker.Check(password);

        // Assert
        Assert.Equal(6, report.Score);
        Assert.Equal(Rating.Strong, report.Rating);
        Assert.Empty(report.Tips);
    }

    [Theory]
    [InlineData("password")]
    [InlineData("PASSWORD")]
    [InlineData("LetMeIn")]
    public void Common_passwords_score_zero_whatever_the_case(string password)
    {
        PasswordReport report = PasswordChecker.Check(password);

        Assert.Equal(0, report.Score);
        Assert.Contains("this is one of the most common passwords; never use it", report.Tips);
    }

    [Theory]
    [InlineData("abc", 1, Rating.Weak)]              // lower only
    [InlineData("abcdefgh", 2, Rating.Weak)]         // 8+ and lower
    [InlineData("abcdefgH1", 4, Rating.Okay)]        // 8+, lower, upper, digit
    [InlineData("abcdefgH1!", 5, Rating.Strong)]
    [InlineData("aaabcdefgH1!", 5, Rating.Strong)]   // 12+ earns one, the triple loses one
    public void Score_counts_each_rule(string password, int score, Rating rating)
    {
        PasswordReport report = PasswordChecker.Check(password);

        Assert.Equal(score, report.Score);
        Assert.Equal(rating, report.Rating);
    }

    [Fact]
    public void Tips_say_what_is_missing()
    {
        PasswordReport report = PasswordChecker.Check("abcdefgh");

        Assert.Equal(
            ["12+ characters makes it much stronger", "add an uppercase letter", "add a digit", "add a symbol"],
            report.Tips);
    }

    [Fact]
    public void Null_is_a_bug_not_a_weak_password()
    {
        Assert.Throws<ArgumentNullException>(() => PasswordChecker.Check(null!));
    }
}
```

```csharp
// tests/Toolbox.Tests/CalculatorTests.cs
namespace Toolbox.Tests;

public class CalculatorTests
{
    readonly Calculator _calc = new();   // xUnit makes a new instance of this class for every test

    [Theory]
    [InlineData("2 + 3", 5)]
    [InlineData("12.5 * 4", 50)]
    [InlineData("2 ^ 8", 256)]
    [InlineData("7 % 3", 1)]
    [InlineData("sqrt 81", 9)]
    [InlineData("abs -4.5", 4.5)]
    public void Evaluates_operators(string line, double expected)
    {
        bool ok = _calc.TryEvaluate(line, out double result, out string error);

        Assert.True(ok, error);
        Assert.Equal(expected, result);
    }

    [Fact]
    public void Decimals_are_close_not_equal()
    {
        _calc.TryEvaluate("0.1 + 0.2", out double result, out _);

        Assert.NotEqual(0.3, result);          // binary floating point: 0.30000000000000004
        Assert.Equal(0.3, result, precision: 10);
    }

    [Theory]
    [InlineData("1 / 0", "can't divide by zero")]
    [InlineData("5 % 0", "can't divide by zero")]
    [InlineData("sqrt -1", "can't take the square root of a negative number")]
    [InlineData("2 ? 3", "unknown operator '?'")]
    [InlineData("hello", "I don't understand that")]
    [InlineData("", "I don't understand that")]
    public void Bad_input_is_an_error_not_an_exception(string line, string message)
    {
        bool ok = _calc.TryEvaluate(line, out _, out string error);

        Assert.False(ok);
        Assert.Equal(message, error);
    }

    [Fact]
    public void M_means_the_last_result()
    {
        _calc.TryEvaluate("6 * 7", out _, out _);

        _calc.TryEvaluate("m + 1", out double result, out _);

        Assert.Equal(43, result);
    }

    [Fact]
    public void A_failed_line_leaves_memory_alone()
    {
        _calc.TryEvaluate("10 + 5", out _, out _);

        _calc.TryEvaluate("m / 0", out _, out _);

        Assert.Equal(15, _calc.Memory);
    }

    [Fact]
    public void History_keeps_the_last_ten()
    {
        for (int i = 1; i <= 12; i++) _calc.TryEvaluate($"{i} + 0", out _, out _);

        Assert.Equal(Calculator.HistorySize, _calc.History.Count);
        Assert.Equal([3, 4, 5, 6, 7, 8, 9, 10, 11, 12], _calc.History);
    }
}
```

```csharp
// tests/Toolbox.Tests/ProcessorTests.cs
using Toolbox.Orders;

namespace Toolbox.Tests;

/// <summary>A stub: answers from a script instead of a real gateway, and records every call (a spy).</summary>
class FakeGateway(params Func<string>[] script) : IPaymentGateway
{
    public List<(string Card, decimal Amount)> Calls { get; } = [];

    public string Charge(string card, decimal amount)
    {
        Calls.Add((card, amount));
        return script[Math.Min(Calls.Count, script.Length) - 1]();   // the last answer repeats
    }

    public static string Ok() => "ch_test";
    public static string Timeout() => throw new GatewayException("gateway timeout", isTransient: true);
    public static string Declined() => throw new GatewayException("card_declined", isTransient: false);
}

public class ProcessorTests
{
    static readonly Dictionary<string, decimal> Prices = new() { ["KB-01"] = 49.99m, ["MS-02"] = 19.99m };
    static Order OrderOf(string sku, int quantity) => new(1, "Ada", "4242", [new OrderLine(sku, quantity)]);

    static (Processor, Inventory) Make(FakeGateway gateway, int keyboards = 5)
    {
        var inventory = new Inventory(new() { ["KB-01"] = keyboards, ["MS-02"] = 10 });
        return (new Processor(inventory, gateway, Prices), inventory);
    }

    [Fact]
    public void Charges_the_total_and_takes_the_stock()
    {
        var gateway = new FakeGateway(FakeGateway.Ok);
        var (processor, inventory) = Make(gateway);

        Outcome outcome = processor.Process(OrderOf("KB-01", 2));

        Assert.True(outcome.Ok);
        Assert.Equal(("4242", 99.98m), Assert.Single(gateway.Calls));
        Assert.Equal(3, inventory.Available("KB-01"));
    }

    [Fact]
    public void Out_of_stock_is_an_outcome_and_never_charges()
    {
        var gateway = new FakeGateway(FakeGateway.Ok);
        var (processor, _) = Make(gateway, keyboards: 1);

        Outcome outcome = processor.Process(OrderOf("KB-01", 2));

        Assert.False(outcome.Ok);
        Assert.Equal("Order 1: only 1 of KB-01 left, 2 requested", outcome.Detail);
        Assert.Empty(gateway.Calls);
    }

    [Fact]
    public void A_timeout_is_retried_until_it_works()
    {
        var gateway = new FakeGateway(FakeGateway.Timeout, FakeGateway.Timeout, FakeGateway.Ok);
        var (processor, _) = Make(gateway);

        Outcome outcome = processor.Process(OrderOf("MS-02", 1));

        Assert.True(outcome.Ok);
        Assert.Equal(3, gateway.Calls.Count);
        Assert.Equal(2, processor.Retries);
    }

    [Fact]
    public void Three_timeouts_give_up_and_put_the_stock_back()
    {
        var gateway = new FakeGateway(FakeGateway.Timeout);
        var (processor, inventory) = Make(gateway);

        Outcome outcome = processor.Process(OrderOf("KB-01", 2));

        Assert.False(outcome.Ok);
        Assert.Equal(3, gateway.Calls.Count);
        Assert.Equal(5, inventory.Available("KB-01"));
    }

    [Fact]
    public void A_decline_is_not_retried()
    {
        var gateway = new FakeGateway(FakeGateway.Declined);
        var (processor, _) = Make(gateway);

        Outcome outcome = processor.Process(OrderOf("KB-01", 1));

        Assert.False(outcome.Ok);
        Assert.Single(gateway.Calls);
        Assert.Equal("Order 1: payment declined (card_declined)", outcome.Detail);
    }

    [Fact]
    public void A_bad_order_is_a_bug_and_throws()
    {
        var (processor, _) = Make(new FakeGateway(FakeGateway.Ok));

        var ex = Assert.Throws<ArgumentException>(() => processor.Process(OrderOf("XX-99", 1)));

        Assert.Equal("order", ex.ParamName);
        Assert.StartsWith("Order 1: unknown product XX-99", ex.Message);
    }

    [Fact]
    public void Quantity_zero_throws_out_of_range()
    {
        var (processor, _) = Make(new FakeGateway(FakeGateway.Ok));

        Assert.Throws<ArgumentOutOfRangeException>(() => processor.Process(OrderOf("KB-01", 0)));
    }
}
```

```csharp
// tests/Toolbox.Tests/TimeAndRandomTests.cs
using Microsoft.Extensions.Time.Testing;

namespace Toolbox.Tests;

public class TrialLicenseTests
{
    static readonly DateTimeOffset Start = new(2026, 12, 1, 9, 0, 0, TimeSpan.Zero);

    [Fact]
    public void A_new_trial_has_thirty_days()
    {
        var clock = new FakeTimeProvider(Start);
        var trial = new TrialLicense(Start, clock);

        Assert.False(trial.IsExpired);
        Assert.Equal(30, trial.DaysLeft);
    }

    [Fact]
    public void It_expires_exactly_thirty_days_later()
    {
        var clock = new FakeTimeProvider(Start);
        var trial = new TrialLicense(Start, clock);

        clock.Advance(TimeSpan.FromDays(30) - TimeSpan.FromSeconds(1));
        Assert.False(trial.IsExpired);
        Assert.Equal(1, trial.DaysLeft);

        clock.Advance(TimeSpan.FromSeconds(1));
        Assert.True(trial.IsExpired);
        Assert.Equal(0, trial.DaysLeft);
    }
}

public class PasswordGeneratorTests
{
    [Fact]
    public void The_same_seed_gives_the_same_password()
    {
        string a = new PasswordGenerator(new Random(42)).Generate();
        string b = new PasswordGenerator(new Random(42)).Generate();

        Assert.Equal(a, b);
    }

    [Fact]
    public void Every_password_it_makes_is_strong()
    {
        var generator = new PasswordGenerator(new Random(2026));

        for (int i = 0; i < 1000; i++)
        {
            string password = generator.Generate();
            Assert.Equal(16, password.Length);
            Assert.Equal(Rating.Strong, PasswordChecker.Check(password).Rating);
        }
    }

    [Fact]
    public void Too_short_is_refused()
    {
        var generator = new PasswordGenerator(new Random(1));

        var ex = Assert.Throws<ArgumentOutOfRangeException>(() => generator.Generate(8));
        Assert.Equal("length", ex.ParamName);
    }
}
```

```bash
dotnet test
```

```text
Running tests from /Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64)
/Users/you/code/Toolbox/tests/Toolbox.Tests/bin/Debug/net10.0/Toolbox.Tests.dll (net10.0|x64) passed (843ms)

Test run summary: Passed!
  total: 54
  failed: 0
  succeeded: 54
  skipped: 0
  duration: 1s 142ms
```

(54 tests including the practice ones; 39 without them.)
:::

> [!CHALLENGE]
> Measure what your tests cover. Run `dotnet add tests/Toolbox.Tests package Microsoft.Testing.Extensions.CodeCoverage`, then `dotnet test -- --coverage --coverage-output-format cobertura`, and open the report. Find a line in `Calculator` or `Processor` that no test runs, and decide whether it needs a test or shouldn't exist. Coverage tells you what is **not** tested; a high number doesn't prove the asserts are good.

## Quick reference

| Need | Use |
|---|---|
| Templates (once) | `dotnet new install xunit.v3.templates` |
| A test project | `dotnet new xunit3 -n App.Tests -o tests/App.Tests`, then `dotnet add tests/App.Tests reference src/App` |
| Run tests | `dotnet test`; `--filter-class "Ns.ClassTests"`, `--filter-method "*Name*"` |
| One case | `[Fact] public void Does_something()` |
| Many cases | `[Theory]` + `[InlineData(1, "a")]` per case; `[MemberData]` + `TheoryData<...>` for objects |
| Shape | Arrange, Act, Assert; one behaviour per test |
| Exceptions | `Assert.Throws<T>(() => ...)`, `await Assert.ThrowsAsync<T>(...)`, `ThrowsAny` for subclasses |
| Fresh state | a field in the test class (a new instance per test) |
| Replace a dependency | an interface + a hand-written fake, stub or spy |
| Control time | take a `TimeProvider`; test with `FakeTimeProvider` and `Advance` |
| Control randomness | take a `Random`; test with `new Random(seed)` |
| The test's token | `TestContext.Current.CancellationToken` |

## Self-check

**Q1.** What are the three parts of a well-shaped test, and why should the middle one usually be a single line?

:::answer
Arrange (set up the input and dependencies), Act (call the code under test) and Assert (check the result). Act is one line because a test should exercise one behaviour: if it calls several things, a failure doesn't tell you which one broke.
:::

**Q2.** When would you use a `[Theory]` instead of a `[Fact]`?

:::answer
When one rule should hold for several inputs: the theory is written once and runs once per `[InlineData]` row, so adding a case is one line, and each row passes or fails on its own.
:::

**Q3.** Why does the order processor take an `IPaymentGateway` instead of a `PaymentGateway`?

:::answer
So anything that implements the interface can be passed in. Production passes the real gateway; a test passes a fake that times out or declines exactly when the test wants, and records the calls. Depending on an interface instead of a concrete class is what makes the processor testable without a real card network.
:::

**Q4.** A method calls `DateTime.Now` to decide whether a coupon has expired. Why is that hard to test, and what's the fix?

:::answer
The result depends on when the test runs, so the test either can't check the expiry edge or starts failing on a certain date. The fix is to take a `TimeProvider` (production passes `TimeProvider.System`) and, in the test, a `FakeTimeProvider` set to the exact moment you want, moved with `Advance`.
:::

**Q5.** Why should you watch a new test fail before you make it pass?

:::answer
A test that has never failed may not test anything: a wrong assert, a test that never runs the code, or a theory with the wrong data all pass. Seeing it fail for the right reason proves it can catch the bug it's there for.
:::
