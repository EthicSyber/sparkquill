---
title: Switch expressions and pattern matching
group: Control flow and patterns
summary: Constant, relational, logical, type, property, positional and list patterns, in switch expressions and with is.
---
## Switch expression

```csharp
string label = hp switch
{
    0           => "dead",
    < 10        => "critical",
    >= 10 and < 30 => "hurt",
    _           => "healthy"          // discard: matches anything
};
```

It produces a value, arms are tested top to bottom, and the first match wins. A non-exhaustive switch gives warning **CS8509**, and at runtime an unmatched value throws `SwitchExpressionException`.

## The patterns

| Pattern | Example | Matches when |
|---|---|---|
| constant | `case 3`, `"OK" =>` | equals the constant |
| relational | `< 0.5`, `>= 400` | comparison is true |
| logical | `>= 400 and < 500`, `"a" or "b"`, `not null` | combines patterns |
| type | `Weapon w =>` | value is that type (and not null) |
| property | `{ Bonus: > 5 }`, `{ Kind: EnemyKind.Dragon, IsElite: true }` | properties match |
| positional | `(0, 0) =>`, `Point(var x, 0)` | deconstructed parts match |
| list | `[]`, `[var only]`, `[first, .., last]` | list shape matches |
| var | `var x` | always; captures the value |
| discard | `_` | always |

## Examples

```csharp
// type + property patterns
string Describe(object item) => item switch
{
    Weapon { Bonus: >= 10 } w => $"legendary {w.Name}",
    Weapon w                  => w.Name,
    null                      => "nothing",
    _                         => "unknown item"
};

// tuple (positional) patterns: FizzBuzz
string Fizz(int i) => (i % 3, i % 5) switch
{
    (0, 0) => "FizzBuzz",
    (0, _) => "Fizz",
    (_, 0) => "Buzz",
    _      => i.ToString()
};

// list patterns
string Shape(int[] xs) => xs switch
{
    []                 => "empty",
    [var only]         => $"one: {only}",
    [var a, .., var b] when a == b => "same ends",
    [_, .. var rest]   => $"{rest.Length} after the first"
};

// with is
if (enemy is { IsElite: true, Kind: EnemyKind.Dragon }) Console.WriteLine("Run.");
if (input is not ("1" or "2" or "3")) Console.WriteLine("Type 1, 2 or 3.");
```

`when` adds an extra condition to an arm: `Weapon w when w.Bonus > hero.Attack => ...`.

> [!NOTE]
> A `switch` *expression* returns a value, and patterns combine with `and`, `or` and `not`, plus relational patterns such as `< 10`, so most `if/else if` ladders collapse into one readable table.

> [!PITFALL]
> Order matters: `_` or a broad pattern placed first makes the later arms unreachable (error CS8510). Put specific arms before general ones.
