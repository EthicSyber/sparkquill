---
title: "T5: A spreadsheet in the terminal"
group: "Part 2: Tools that keep and connect"
summary: A parser that takes formulas apart, unions that keep every case in view, and a graph that works out only what changed.
---
## Why

A spreadsheet looks like a table, but inside it's a small programming language. You write `=B4/30`, and it's worked out again whenever B4 changes, or anything that B4 depends on.

```text
              A           B
  1        Rent         900
  2        Food       340.5
  3      Trains          75
  4       Total      1315.5
  5     Per day       43.85
> B1=1000
Worked out again: B1, B4, B5
```

Two big ideas are in here: **reading a language**, and **knowing what depends on what**. Compilers, build tools and web frameworks run on the same two.

## First, the obvious way

To know the value of a cell, work out its formula. If that mentions other cells, work those out first:

```csharp
double Value(string cell) => Evaluate(formulas[cell]);    // Evaluate calls Value for each cell it needs
```

Put 1 in A1, `=A1+A1` in A2, `=A2+A2` in A3, and so on. Each cell asks for the one above it twice. Here's how often a value is worked out:

```text
A10: 1,023 calculations, 2 ms
A20: 1,048,575 calculations, 1 ms
A30: 1,073,741,823 calculations, 1891 ms
```

Each row doubles the work. A40 would take about half an hour, for 40 cells. And if A1 says `=A3`, it goes round for ever, until the program crashes.

So the values have to be kept, and worked out in the right order, each one once.

## Pseudocode

To read a formula:

- A **sum** is products with `+` or `-` between them.
- A **product** is factors with `*` or `/` between them.
- A **factor** is a number, a cell, a function, a minus with a factor behind it, or a whole sum in brackets.

When a cell changes:

- Take its formula apart, and note which cells it uses.
- Find everything that depends on the cell, directly or through others.
- Work out those that don't wait for anybody. Each finished cell may set others free.
- Whoever is still waiting at the end is part of a circle.

## Walkthrough

### Step 1: the projects

```console
$ mkdir Cells && cd Cells
$ dotnet new sln -n Cells
$ dotnet new console -n Cells
$ dotnet new xunit -n Cells.Tests
$ dotnet sln add Cells Cells.Tests
$ dotnet add Cells.Tests reference Cells
```

In `Cells/Cells.csproj`, give the program a short name, inside `<PropertyGroup>`:

```xml
<AssemblyName>cells</AssemblyName>
```

Delete `UnitTest1.cs`.

This lesson uses unions, which came with C# 15 and .NET 11.

### Step 2: `Cells/Address.cs`

```csharp
namespace Cells;

// Names of cells: one letter for the column, then a row from 1 to 99.
public static class Address
{
    public static bool IsValid(string name) =>
        name.Length is 2 or 3 && name[0] is >= 'A' and <= 'Z' && int.TryParse(name.AsSpan(1), out int row) && row is >= 1 and <= 99 && name[1] != '0';

    // Every cell in the rectangle between two corners, in reading order.
    public static IReadOnlyList<string> Range(string from, string to)
    {
        (int firstRow, int lastRow) = (int.Parse(from.AsSpan(1)), int.Parse(to.AsSpan(1)));
        List<string> cells = [];
        for (int row = Math.Min(firstRow, lastRow); row <= Math.Max(firstRow, lastRow); row++)
            for (char column = (char)Math.Min(from[0], to[0]); column <= Math.Max(from[0], to[0]); column++)
                cells.Add($"{column}{row}");
        return cells;
    }
}
```

### Step 3: `Cells/Formula.cs`

```csharp
using System.Globalization;

namespace Cells;

// A formula, taken apart. "1+A1*2" becomes Add(1, Multiply(A1, 2)).
public union Formula(Number, Ref, Negate, Operation, Call);

public sealed record Number(double Value);
public sealed record Ref(string Cell);
public sealed record Negate(Formula Inner);
public sealed record Operation(char Sign, Formula Left, Formula Right);
public sealed record Call(string Function, IReadOnlyList<string> Cells);    // SUM(A1:A3)

public sealed class FormulaException(string message, int position) : Exception(message)
{
    public int Position { get; } = position;
}

// Reads a formula from left to right. Each method reads one kind of thing and leaves off right behind it.
public sealed class Parser
{
    private const int MaxDepth = 100;

    private readonly string _text;
    private int _at;
    private int _depth;

    private Parser(string text) => _text = text;

    public static Formula Parse(string text)
    {
        var parser = new Parser(text);
        Formula formula = parser.Sum();
        if (parser.Next() != '\0') throw parser.Problem($"'{parser.Next()}' wasn't expected here");
        return formula;
    }

    // Sum = Product, then any number of: + or - and another Product
    private Formula Sum()
    {
        if (++_depth > MaxDepth) throw Problem("Too many brackets inside each other");
        Formula left = Product();
        while (Next() is '+' or '-')
        {
            char sign = Take();
            left = new Operation(sign, left, Product());
        }
        _depth--;
        return left;
    }

    // Product = Factor, then any number of: * or / and another Factor
    private Formula Product()
    {
        Formula left = Factor();
        while (Next() is '*' or '/')
        {
            char sign = Take();
            left = new Operation(sign, left, Factor());
        }
        return left;
    }

    // Factor = a number, a cell, a function, -Factor, or a whole Sum in brackets
    private Formula Factor()
    {
        char next = Next();
        if (char.IsAsciiDigit(next) || next == '.') return new Number(ReadNumber());
        if (char.IsAsciiLetter(next)) return ReadName();
        if (next == '-')
        {
            Take();
            if (++_depth > MaxDepth) throw Problem("Too many minus signs");
            Formula inner = Factor();
            _depth--;
            return new Negate(inner);
        }
        if (next == '(')
        {
            Take();
            Formula inner = Sum();
            Expect(')');
            return inner;
        }
        throw Problem(next == '\0' ? "The formula stops too early" : $"'{next}' wasn't expected here");
    }

    private double ReadNumber()
    {
        int start = _at;
        while (_at < _text.Length && (char.IsAsciiDigit(_text[_at]) || _text[_at] == '.')) _at++;
        string digits = _text[start.._at];
        if (double.TryParse(digits, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out double value)) return value;
        _at = start;
        throw Problem($"'{digits}' isn't a number");
    }

    private Formula ReadName()
    {
        int start = _at;
        string name = ReadWord();
        if (Next() != '(')
        {
            if (Address.IsValid(name)) return new Ref(name);
            _at = start;
            throw Problem($"'{name}' isn't a cell");
        }
        if (name is not ("SUM" or "MIN" or "MAX" or "COUNT"))
        {
            _at = start;
            throw Problem($"There's no function '{name}'");
        }
        Take();
        Next();
        string from = ReadWord(), to = from;
        if (Next() == ':')
        {
            Take();
            Next();
            to = ReadWord();
        }
        if (!Address.IsValid(from) || !Address.IsValid(to)) throw Problem($"{name} needs a range such as A1:A9");
        Expect(')');
        return new Call(name, Address.Range(from, to));
    }

    private string ReadWord()
    {
        int start = _at;
        while (_at < _text.Length && char.IsAsciiLetterOrDigit(_text[_at])) _at++;
        return _text[start.._at].ToUpperInvariant();
    }

    // Skips spaces and looks at what comes next, without taking it. '\0' is the end.
    private char Next()
    {
        while (_at < _text.Length && _text[_at] == ' ') _at++;
        return _at < _text.Length ? _text[_at] : '\0';
    }

    private char Take() => _text[_at++];

    private void Expect(char wanted)
    {
        if (Next() != wanted) throw Problem($"A '{wanted}' is missing");
        Take();
    }

    private FormulaException Problem(string message) => new(message, _at);
}
```

### Step 4: `Cells/Sheet.cs`

```csharp
using System.Globalization;

namespace Cells;

public union CellValue(Text, Amount, Error);

public sealed record Text(string Content);
public sealed record Amount(double Number);
public sealed record Error(string Code);    // #DIV/0, #VALUE, #CYCLE

public sealed class Sheet
{
    private readonly Dictionary<string, string> _source = [];
    private readonly Dictionary<string, Formula> _formulas = [];
    private readonly Dictionary<string, CellValue> _values = [];
    private readonly Dictionary<string, HashSet<string>> _usedBy = [];    // A1 → the cells whose formula mentions A1

    public IEnumerable<string> Cells => _source.Keys;
    public string Source(string cell) => _source.GetValueOrDefault(cell, "");
    public CellValue this[string cell] => _values.GetValueOrDefault(cell, new Text(""));

    // Puts something in a cell, and gives back every cell whose value was worked out again.
    public IReadOnlyList<string> Set(string cell, string content)
    {
        if (!Address.IsValid(cell)) throw new ArgumentException($"'{cell}' isn't a cell.", nameof(cell));
        // Take it apart first: if the formula is wrong, nothing has changed yet.
        Formula? formula = content.StartsWith('=') ? Parser.Parse(content[1..]) : (Formula?)null;

        if (_formulas.Remove(cell, out Formula old))
            foreach (string used in Uses(old)) _usedBy[used].Remove(cell);
        if (content == "") _source.Remove(cell);
        else _source[cell] = content;
        if (formula is { } parsed)
        {
            _formulas[cell] = parsed;
            foreach (string used in Uses(parsed))
            {
                if (!_usedBy.TryGetValue(used, out HashSet<string>? users)) _usedBy[used] = users = [];
                users.Add(cell);
            }
        }
        return Recalculate(cell);
    }

    private List<string> Recalculate(string changed)
    {
        // Everything that depends on the changed cell, directly or through others.
        HashSet<string> affected = [changed];
        var waiting = new Queue<string>(affected);
        while (waiting.TryDequeue(out string? cell))
            foreach (string user in _usedBy.GetValueOrDefault(cell, []))
                if (affected.Add(user)) waiting.Enqueue(user);

        // For each: how many of the affected cells does it still have to wait for?
        Dictionary<string, int> waitsFor = affected.ToDictionary(cell => cell, cell =>
            _formulas.TryGetValue(cell, out Formula formula) ? Uses(formula).Count(affected.Contains) : 0);

        List<string> order = [];
        var ready = new Queue<string>(affected.Where(cell => waitsFor[cell] == 0));
        while (ready.TryDequeue(out string? cell))
        {
            _values[cell] = Calculate(cell);
            order.Add(cell);
            foreach (string user in _usedBy.GetValueOrDefault(cell, []))
                if (--waitsFor[user] == 0) ready.Enqueue(user);
        }

        // Whoever is still waiting waits for itself, or for a cell that does.
        foreach (string cell in affected.Where(cell => waitsFor[cell] > 0))
        {
            _values[cell] = new Error("#CYCLE");
            order.Add(cell);
        }
        return order;
    }

    private static HashSet<string> Uses(Formula formula) => formula switch
    {
        Number => [],
        Ref(var cell) => [cell],
        Negate(var inner) => Uses(inner),
        Operation(_, var left, var right) => [.. Uses(left), .. Uses(right)],
        Call(_, var cells) => [.. cells],
    };

    private CellValue Calculate(string cell)
    {
        if (_formulas.TryGetValue(cell, out Formula formula)) return Evaluate(formula);
        string source = Source(cell);
        return double.TryParse(source, NumberStyles.Float, CultureInfo.InvariantCulture, out double number) && double.IsFinite(number)
            ? new Amount(number)
            : new Text(source);
    }

    private CellValue Evaluate(Formula formula) => formula switch
    {
        Number(var number) => new Amount(number),
        Ref(var cell) => this[cell],
        Negate(var inner) => Combine(new Amount(0), Evaluate(inner), '-'),
        Operation(var sign, var left, var right) => Combine(Evaluate(left), Evaluate(right), sign),
        Call(var function, var cells) => Aggregate(function, cells.Select(cell => this[cell]).ToList()),
    };

    private static CellValue Combine(CellValue left, CellValue right, char sign)
    {
        if (left is Error first) return first;    // an error spreads to everyone who uses it
        if (right is Error second) return second;
        if (AsNumber(left) is not { } a || AsNumber(right) is not { } b) return new Error("#VALUE");
        double result = sign switch
        {
            '+' => a + b,
            '-' => a - b,
            '*' => a * b,
            '/' => a / b,
            _ => throw new ArgumentOutOfRangeException(nameof(sign), sign, "Not a sign."),
        };
        if (sign == '/' && b == 0) return new Error("#DIV/0");
        return double.IsFinite(result) ? new Amount(result) : new Error("#NUM");
    }

    // An empty cell counts as 0, as in every spreadsheet. Other text isn't a number.
    private static double? AsNumber(CellValue value) => value switch
    {
        Amount(var number) => number,
        Text("") => 0,
        _ => null,
    };

    // Functions skip text and empty cells.
    private static CellValue Aggregate(string function, List<CellValue> values)
    {
        foreach (CellValue value in values)
            if (value is Error error) return error;
        List<double> numbers = values.Select(value => value is Amount(var number) ? number : (double?)null).OfType<double>().ToList();
        return new Amount(function switch
        {
            "COUNT" => numbers.Count,
            _ when numbers.Count == 0 => 0,
            "SUM" => numbers.Sum(),
            "MIN" => numbers.Min(),
            "MAX" => numbers.Max(),
            _ => throw new ArgumentOutOfRangeException(nameof(function), function, "Not a function."),
        });
    }
}
```

### Step 5: `Cells/Program.cs`

```csharp
using System.Globalization;
using Cells;

var sheet = new Sheet();
string? file = args.Length > 0 ? args[0] : null;
if (file is not null && File.Exists(file))
{
    foreach (string line in File.ReadLines(file))
        if (line.Split('=', 2) is [string cell, string content]) Try(cell.Trim(), content.Trim());
}
Show();

while (true)
{
    Console.Write("> ");
    string? line = Console.ReadLine()?.Trim();
    if (line is null or "quit") break;
    if (line == "") continue;
    if (line == "save" && file is not null)
    {
        File.WriteAllLines(file, sheet.Cells.Order(StringComparer.Ordinal).Select(cell => $"{cell} = {sheet.Source(cell)}"));
        Console.WriteLine($"Saved {file}.");
        continue;
    }
    if (line.Split('=', 2) is not [string name, string content])
    {
        Console.WriteLine($"{line.ToUpperInvariant()}: {sheet.Source(line.ToUpperInvariant())}");
        continue;
    }
    if (Try(name.Trim(), content.Trim())) Show();
}

bool Try(string cell, string content)
{
    try
    {
        IReadOnlyList<string> changed = sheet.Set(cell.ToUpperInvariant(), content);
        if (changed.Count > 1) Console.WriteLine($"Worked out again: {string.Join(", ", changed)}");
        return true;
    }
    catch (FormulaException problem)
    {
        Console.WriteLine($"  {content}\n  {new string(' ', problem.Position + 1)}^ {problem.Message}.");
    }
    catch (ArgumentException problem)
    {
        Console.WriteLine($"  {problem.Message}");
    }
    return false;
}

void Show()
{
    if (!sheet.Cells.Any()) return;
    char lastColumn = sheet.Cells.Max(cell => cell[0]);
    int lastRow = sheet.Cells.Max(cell => int.Parse(cell.AsSpan(1)));
    Console.WriteLine("   " + string.Concat(Enumerable.Range('A', lastColumn - 'A' + 1).Select(column => $"{(char)column,12}")));
    for (int row = 1; row <= lastRow; row++)
        Console.WriteLine($"{row,3}" + string.Concat(Enumerable.Range('A', lastColumn - 'A' + 1).Select(column => $"{Display(sheet[$"{(char)column}{row}"]),12}")));
}

static string Display(CellValue value) => value switch
{
    Text(var text) => text.Length > 11 ? text[..10] + "…" : text,
    Amount(var number) => Math.Round(number, 4).ToString("0.####", CultureInfo.InvariantCulture),
    Error(var code) => code,
};
```

### Step 6: `Cells.Tests/SheetTests.cs`

```csharp
namespace Cells.Tests;

public class SheetTests
{
    private static object? Value(string formula, params (string Cell, string Content)[] cells)
    {
        var sheet = new Sheet();
        foreach ((string cell, string content) in cells) sheet.Set(cell, content);
        sheet.Set("Z99", formula);
        return Show(sheet["Z99"]);
    }

    private static object? Show(CellValue value) => value switch { Amount(var number) => number, Text(var text) => text, Error(var code) => code };

    [Theory]
    [InlineData("=1+2*3", 7.0)]
    [InlineData("=(1+2)*3", 9.0)]
    [InlineData("=10-2-3", 5.0)]
    [InlineData("=100/10/2", 5.0)]
    [InlineData("=-2*-3", 6.0)]
    [InlineData("=2--3", 5.0)]
    [InlineData("= 1.5 + .5 ", 2.0)]
    [InlineData("=1/0", "#DIV/0")]
    [InlineData("hello", "hello")]
    [InlineData("1e3", 1000.0)]
    public void Formulas_follow_the_rules_of_arithmetic(string formula, object expected) => Assert.Equal(expected, Value(formula));

    [Theory]
    [InlineData("=SUM(A1:B2)", 6.0)]
    [InlineData("=COUNT(A1:B2)", 3.0)]
    [InlineData("=max(b2:a1)", 3.0)]
    [InlineData("=A1+C9", 1.0)]
    [InlineData("=A1+B1", "#VALUE")]
    public void Cells_and_ranges(string formula, object expected) =>
        Assert.Equal(expected, Value(formula, ("A1", "1"), ("B1", "two"), ("A2", "2"), ("B2", "3")));

    [Theory]
    [InlineData("=1+", "The formula stops too early", 2)]
    [InlineData("=(1+2", "A ')' is missing", 4)]
    [InlineData("=1 2", "'2' wasn't expected here", 2)]
    [InlineData("=1.2.3", "'1.2.3' isn't a number", 0)]
    [InlineData("=2*FOO(A1)", "There's no function 'FOO'", 2)]
    [InlineData("=1+AB12", "'AB12' isn't a cell", 2)]
    public void A_mistake_is_named_and_placed(string formula, string message, int position)
    {
        var problem = Assert.Throws<FormulaException>(() => new Sheet().Set("A1", formula));

        Assert.Equal((message, position), (problem.Message, problem.Position));
    }

    [Fact]
    public void A_wrong_formula_leaves_the_old_one_in_place()
    {
        var sheet = new Sheet();
        sheet.Set("A1", "=1+1");

        Assert.Throws<FormulaException>(() => sheet.Set("A1", "=1+"));

        Assert.Equal(2.0, Show(sheet["A1"]));
        Assert.Equal("=1+1", sheet.Source("A1"));
    }

    [Fact]
    public void Only_what_depends_on_the_change_is_worked_out_again()
    {
        var sheet = new Sheet();
        sheet.Set("A1", "1");
        sheet.Set("B1", "=A1*2");
        sheet.Set("C1", "=A1+B1");
        sheet.Set("D1", "=5");

        Assert.Equal(["A1", "B1", "C1"], sheet.Set("A1", "10"));
        Assert.Equal(30.0, Show(sheet["C1"]));
    }

    [Fact]
    public void A_cycle_is_an_error_until_it_is_broken()
    {
        var sheet = new Sheet();
        sheet.Set("A1", "=B1+1");
        sheet.Set("B1", "=C1");
        sheet.Set("C1", "=A1");
        sheet.Set("D1", "=A1");
        Assert.All(new[] { "A1", "B1", "C1", "D1" }, cell => Assert.Equal("#CYCLE", Show(sheet[cell])));

        sheet.Set("C1", "5");

        Assert.Equal(6.0, Show(sheet["D1"]));
    }

    [Fact]
    public void A_cell_that_uses_itself_is_a_cycle()
    {
        var sheet = new Sheet();
        sheet.Set("A1", "=A1+1");

        Assert.Equal("#CYCLE", Show(sheet["A1"]));
    }

    [Fact]
    public void A_long_chain_is_quick_and_deep_brackets_are_refused()
    {
        var sheet = new Sheet();
        sheet.Set("A1", "1");
        for (int row = 2; row <= 60; row++) sheet.Set($"A{row}", $"=A{row - 1}+A{row - 1}");

        Assert.Equal(Math.Pow(2, 59), Show(sheet["A60"]));
        Assert.Throws<FormulaException>(() => sheet.Set("B1", "=" + new string('(', 100_000)));
        Assert.Throws<FormulaException>(() => sheet.Set("B1", "=" + new string('-', 100_000) + "1"));
    }
}
```

```console
$ dotnet test
Passed!  - Failed:     0, Passed:    26, Skipped:     0, Total:    26
```

### Step 7: a budget

Save this as `budget.txt`:

```text
A1 = Rent
B1 = 900
A2 = Food
B2 = 340.5
A3 = Trains
B3 = 75
A4 = Total
B4 = =SUM(B1:B3)
A5 = Per day
B5 = =B4/30
```

```console
$ dotnet run --project Cells -- budget.txt
```

Type `B1=1000` to change a cell, `B4` to see its formula, `save`, or `quit`. Then make a circle, with `B1==B5*2`:

```text
> B1==B5*2
Worked out again: B1, B4, B5
              A           B
  1        Rent      #CYCLE
  2        Food       340.5
  3      Trains          75
  4       Total      #CYCLE
  5     Per day      #CYCLE
```

Give B1 a number again, and everything recovers.

## How it works

### The rules are the methods

`Sum` calls `Product`, `Product` calls `Factor`, and `Factor` calls `Sum` for brackets. That's why it's called a **recursive descent parser**. The order of the calls is the order of arithmetic: a product is complete before the sum sees it, so `1+2*3` is 7 without any special rule.

`1+2*3` becomes this:

```text
Operation +
├── Number 1
└── Operation *
    ├── Number 2
    └── Number 3
```

The loop inside `Sum` matters too. `10-2-3` is read as `(10-2)-3`, which is 5. If `Sum` called itself for the right-hand side, you'd get `10-(2-3)`, which is 11.

### Where the mistake is

Each problem knows its position, so the program can point at it:

```text
> B3==(1+2*3
  =(1+2*3
         ^ A ')' is missing.
```

`Set` takes the formula apart *before* it changes anything. After a mistake, the cell still has its old content.

### Two unions

A `Formula` is one of five things, and a `CellValue` one of three. When you add a sixth kind of formula, the compiler warns you at every `switch` expression that doesn't know it yet. Here, that's `Uses` and `Evaluate`.

An error is a value like any other. Whoever uses a cell with `#DIV/0` gets `#DIV/0` too, so you can follow it back to where it came from.

### The right order

`_usedBy` holds the arrows backwards: from a cell to those that need it. From the changed cell, `Recalculate` follows them to find everybody affected. Then it counts, for each, how many affected cells it's still waiting for. Whoever is at 0 can be worked out, and takes one off the count of everybody who was waiting for it.

This is called a **topological sort**. Each cell is worked out once, so the chain of 60 cells in the last test takes no time. And cells in a circle never reach 0, which is how you find them, without going round even once.

### Too deep

> [!PITFALL]
> A method that calls itself needs a little memory for each call. With 100,000 opening brackets in a formula, it runs out, and .NET ends the whole program. You can't catch that. So the parser counts how deep it is, and refuses after 100.

## Challenge

> [!CHALLENGE]
> Add powers: `2^3` is 8. Two things make it interesting:
>
> - `2*3^2` is 18, so a power binds more tightly than a product.
> - `2^3^2` is 2^(3^2), which is 512. Powers are read from the right, unlike everything else here.
>
> What should `-2^2` be? In mathematics it's -4. Excel says 4. Decide, and write a test for it.

> [!CHECK]
> 1. Why does `1+2*3` give 7 without a rule about which comes first?
> 2. What does `_usedBy["B4"]` contain in the budget?
> 3. How does the sheet notice a circle?
> 4. Why is the formula read before the old one is removed?

## Solution: powers

A new level goes between the factor and its parts. `Factor` keeps the minus, and what's left of it is now called `Atom`:

```csharp
// Factor = -Factor, or a Power
private Formula Factor()
{
    if (Next() != '-') return Power();
    Take();
    if (++_depth > MaxDepth) throw Problem("Too many signs");
    Formula inner = Factor();
    _depth--;
    return new Negate(inner);
}

// Power = Atom, then maybe ^ and a Factor. The Factor may have a ^ of its own, so 2^3^2 is 2^(3^2).
private Formula Power()
{
    Formula left = Atom();
    if (Next() != '^') return left;
    char sign = Take();
    if (++_depth > MaxDepth) throw Problem("Too many signs");
    Formula right = Factor();
    _depth--;
    return new Operation(sign, left, right);
}

// Atom = a number, a cell, a function, or a whole Sum in brackets
private Formula Atom()
{
    char next = Next();
    if (char.IsAsciiDigit(next) || next == '.') return new Number(ReadNumber());
    if (char.IsAsciiLetter(next)) return ReadName();
    if (next == '(')
    {
        Take();
        Formula inner = Sum();
        Expect(')');
        return inner;
    }
    throw Problem(next == '\0' ? "The formula stops too early" : $"'{next}' wasn't expected here");
}
```

`Sum` and `Product` use a loop, and that reads from the left. `Power` calls `Factor`, which may come back to `Power`, and that reads from the right. Because the minus is outside the power, `-2^2` is -4. And because the right-hand side is a `Factor`, `2^-1` works.

In `Sheet.Combine`, add one line:

```csharp
'^' => Math.Pow(a, b),
```

And in the tests:

```csharp
[InlineData("=2*3^2", 18.0)]
[InlineData("=2^3^2", 512.0)]
[InlineData("=-2^2", -4.0)]
[InlineData("=2^-1", 0.5)]
[InlineData("=(0-1)^.5", "#NUM")]
```

`Power` calls itself through `Factor`, so it has to count its depth too. `=2^2^2^2...` with 100,000 powers is refused, like the brackets.

## Self-check answers

1. `Sum` asks `Product` for each of its parts, and `Product` takes the whole `2*3`.
2. Only B5. B4 is the sum, and B5 is the one that uses it.
3. Cells in a circle wait for each other, so their count never gets to 0.
4. If there's a mistake in it, nothing has changed yet, and the old formula still works.

## Checkpoint

- [ ] `dotnet test` passes.
- [ ] You've changed a number in the budget, and only the cells that need it were worked out again.
- [ ] You've made a circle and broken it again.
- [ ] You can draw the tree for `(1+2)*-A1`.
