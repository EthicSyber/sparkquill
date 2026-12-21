---
title: "M10: Properties and encapsulation"
group: "Part 2: Object-oriented C#"
summary: Properties and accessors, validation, computed properties, init and required, readonly, static members and static classes.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Why public fields are a trap, and what a property is
- `get`, `set`, `private set`, `init` and `required`
- Validating in setters and constructors, and the C# 14 `field` keyword
- Computed (read-only) properties
- `readonly` fields, `const` vs `static readonly`
- Static classes, and when `static` is a smell

## The trap with public fields

```csharp
public class Account { public decimal Balance; }

var acc = new Account();
acc.Balance = -1_000_000;      // nothing stops this
```

Any code anywhere can put the object into a nonsense state. **Encapsulation** means the object guards its own data: outsiders ask it to do things (`Deposit`, `Withdraw`) and it decides whether that's allowed.

## Properties

A **property** looks like a field from outside but runs code when read (`get`) or written (`set`).

```csharp
public class Account
{
    public decimal Balance { get; private set; }     // anyone can read, only Account can write

    public void Deposit(decimal amount)
    {
        if (amount <= 0) throw new ArgumentOutOfRangeException(nameof(amount), "Deposit must be positive.");
        Balance += amount;
    }
}

var acc = new Account();
acc.Deposit(50);
Console.WriteLine(acc.Balance);   // 50
// acc.Balance = 10;              // ❌ CS0272: the set accessor is inaccessible
```

`{ get; private set; }` is an **auto-property**: the compiler writes the hidden field for you.

### The property forms

| Form | Meaning |
|---|---|
| `{ get; set; }` | read and write from anywhere |
| `{ get; private set; }` | read anywhere, write only inside the class |
| `{ get; }` | read-only: set in the constructor or an initializer, then fixed |
| `{ get; init; }` | settable in an object initializer, then fixed |
| `=> expression` | computed on every read; no storage |

```csharp
public class Hero
{
    public string Name { get; }                       // fixed after construction
    public int Level { get; private set; } = 1;       // default value
    public int MaxHp => 50 + Level * 10;              // computed
    public string Title { get; init; } = "Adventurer";

    public Hero(string name) => Name = name;
    public void LevelUp() => Level++;
}

var h = new Hero("Ash") { Title = "Knight" };   // init works here...
// h.Title = "King";                            // ❌ ...but not later
h.LevelUp();
Console.WriteLine($"{h.Title} {h.Name} L{h.Level} {h.MaxHp} HP");   // Knight Ash L2 70 HP
```

> [!PYTHON]
> A property is Python's `@property` (and `@x.setter`) built into the language. `private set` has no Python equivalent; the closest is the `_balance` naming convention, which nothing enforces.

## Validation in setters

When a value can be set from outside but has rules, write the accessors out. Until C# 13 that meant declaring a backing field yourself:

```csharp
private string _name = "";
public string Name
{
    get => _name;
    set => _name = string.IsNullOrWhiteSpace(value)
        ? throw new ArgumentException("Name can't be blank.")
        : value.Trim();
}
```

C# 14 added the **`field` keyword**, which refers to the compiler's hidden backing field, so you don't declare one:

```csharp
public string Name
{
    get;
    set => field = string.IsNullOrWhiteSpace(value)
        ? throw new ArgumentException("Name can't be blank.")
        : value.Trim();
} = "Unnamed";
```

`value` is the incoming value inside `set` and `init`.

> [!HINT]
> Validate in **one** place. If the constructor sets `Name = name;` (the property, not a field), the setter's rules run for construction too.

## required members

`required` forces callers to set a property in the object initializer, with no constructor needed:

```csharp
public class Contact
{
    public required string Email { get; init; }
    public string? Phone { get; init; }
}

var c = new Contact { Email = "ada@example.com" };   // ✅
// var bad = new Contact();                         // ❌ CS9035: required member 'Email' must be set
```

## readonly, const and static readonly

```csharp
public class Bank
{
    public const int MaxAccounts = 1000;                     // compile-time constant, baked into callers
    public static readonly DateTime Opened = DateTime.Now;   // set once at run time
    private readonly List<Account> _accounts = [];          // the reference can't change; the list can

    public Bank() { /* readonly fields may be assigned here too */ }
}
```

| | Set when | Can be any type? |
|---|---|---|
| `const` | compile time | only numbers, `bool`, `char`, `string`, enums |
| `static readonly` | once, when the class is first used | yes |
| `readonly` (instance) | in the constructor | yes |

> [!PITFALL]
> `readonly` protects the **variable**, not the object it points to. `_accounts.Add(...)` still works; `_accounts = new()` doesn't. To expose a list that callers can't modify, return `IReadOnlyList<T>`.

## Static classes

A **static class** can't be instantiated and holds only static members. Use it for pure helpers that need no state:

```csharp
public static class Money
{
    public static string Format(decimal amount) => amount.ToString("C");
    public static decimal RoundToCents(decimal amount) => Math.Round(amount, 2, MidpointRounding.ToEven);
}

Console.WriteLine(Money.Format(12.5m));
```

`Math`, `Console`, `File` and `Path` are static classes.

> [!PITFALL]
> "Static is a smell" when a static class holds **changing data** or talks to the outside world (files, clock, network). Code that calls it can't be tested with a fake. Prefer an ordinary class you pass in (Module 26 covers dependency injection).

## Practice

**1.** Write a `Temperature` class with a `Celsius` property that refuses values below −273.15, and a computed `Fahrenheit` property.

:::solution
```csharp
var t = new Temperature { Celsius = 21.5 };
Console.WriteLine($"{t.Celsius} °C = {t.Fahrenheit:F1} °F");

public class Temperature
{
    public const double AbsoluteZero = -273.15;
    public double Celsius
    {
        get;
        set => field = value < AbsoluteZero
            ? throw new ArgumentOutOfRangeException(nameof(value), "Below absolute zero.")
            : value;
    }
    public double Fahrenheit => Celsius * 9 / 5 + 32;
}
```
On a C# 13 or older project, declare `private double _celsius;` and use it in `get` and `set` instead of `field`.
:::

**2.** Make `Book` with required `Title` and `Author` (init-only) and an optional `Year`. Show that forgetting `Author` is a compile error.

:::solution
```csharp
var b = new Book { Title = "Dune", Author = "Frank Herbert", Year = 1965 };
// var bad = new Book { Title = "Dune" };   // CS9035
Console.WriteLine($"{b.Title} by {b.Author} ({b.Year})");

public class Book
{
    public required string Title { get; init; }
    public required string Author { get; init; }
    public int? Year { get; init; }
}
```
:::

## Project: Bank account

> [!PROJECT]
> Build an `Account` class whose balance can never go negative and can't be set from outside:
> - `Owner` (required, fixed) and `Number` (assigned automatically: `ACC-0001`, `ACC-0002`, …).
> - `Balance` readable from outside, changed only by `Deposit`, `Withdraw` and `TransferTo(Account other, decimal amount)`.
> - Every change is recorded as a line in a transaction log, exposed as `IReadOnlyList<string>`.
> - Bad amounts and overdrafts throw `ArgumentOutOfRangeException` or `InvalidOperationException` with clear messages.
>
> In `Program.cs`, open two accounts, move money around, try an overdraft inside `try`/`catch`, and print both logs.

:::hint
A `static int _next` field in `Account` gives each new account the next number: `Number = $"ACC-{++_next:D4}";`.
:::

:::hint
A transfer is a withdrawal from one account and a deposit into the other. Check everything **before** changing anything, so a failed transfer leaves both balances untouched.
:::

:::solution Project solution
```csharp
var alice = new Account { Owner = "Alice" };
var bob = new Account { Owner = "Bob" };

alice.Deposit(100m);
alice.TransferTo(bob, 30m);
bob.Withdraw(5m);

try { bob.Withdraw(1_000m); }
catch (InvalidOperationException ex) { Console.WriteLine($"Refused: {ex.Message}"); }

foreach (var acc in new[] { alice, bob })
{
    Console.WriteLine($"\n{acc.Number} {acc.Owner}: {acc.Balance:C}");
    foreach (string line in acc.Log) Console.WriteLine($"  {line}");
}

public class Account
{
    private static int _next;
    private readonly List<string> _log = [];

    public required string Owner { get; init; }
    public string Number { get; } = $"ACC-{++_next:D4}";
    public decimal Balance { get; private set; }
    public IReadOnlyList<string> Log => _log;

    public void Deposit(decimal amount)
    {
        RequirePositive(amount);
        Balance += amount;
        _log.Add($"deposit  {amount,10:C}  → {Balance:C}");
    }

    public void Withdraw(decimal amount)
    {
        RequirePositive(amount);
        if (amount > Balance)
            throw new InvalidOperationException($"{Number} has {Balance:C}; can't withdraw {amount:C}.");
        Balance -= amount;
        _log.Add($"withdraw {amount,10:C}  → {Balance:C}");
    }

    public void TransferTo(Account other, decimal amount)
    {
        ArgumentNullException.ThrowIfNull(other);
        if (ReferenceEquals(other, this)) throw new InvalidOperationException("Can't transfer to the same account.");
        Withdraw(amount);              // throws before anything changes if the money isn't there
        other.Deposit(amount);
        _log.Add($"  (sent to {other.Number})");
    }

    private static void RequirePositive(decimal amount)
    {
        if (amount <= 0) throw new ArgumentOutOfRangeException(nameof(amount), "Amount must be positive.");
    }
}
```
`decimal` (with the `m` suffix) is the right type for money: `0.1m + 0.2m` is exactly `0.3m`. Exposing `_log` as `IReadOnlyList<string>` means callers can read the history but never rewrite it.
:::

> [!CHALLENGE]
> Add a `SavingsAccount` rule: at most three withdrawals per month. You'll do this properly with inheritance in Module 13; for now, try it with a `bool IsSavings` property and notice how awkward it gets.

## Quick reference

| Task | Code |
|---|---|
| read-only from outside | `public decimal Balance { get; private set; }` |
| fixed after construction | `public string Name { get; }` |
| set once in an initializer | `{ get; init; }` |
| must be set | `public required string Email { get; init; }` |
| computed | `public int MaxHp => 50 + Level * 10;` |
| validate (C# 14+) | `set => field = value >= 0 ? value : throw ...;` |
| constant | `public const int Max = 10;` |
| run-time constant | `public static readonly TimeSpan Timeout = TimeSpan.FromSeconds(5);` |
| expose a list read-only | `public IReadOnlyList<T> Items => _items;` |

## Self-check

**Q1.** Why is `public decimal Balance { get; private set; }` better than `public decimal Balance;`?

:::answer
Outside code can read the balance but can't assign it. The only ways to change it are the class's own methods, which enforce the rules (no negative deposits, no overdrafts).
:::

**Q2.** What's the difference between `init` and `private set`?

:::answer
`init` lets *callers* set the value once, in an object initializer, and then it's fixed for everyone. `private set` lets *the class itself* change it at any time, and nobody else.
:::

**Q3.** A `readonly List<int> _items` field: can you call `_items.Add(5)`?

:::answer
Yes. `readonly` stops the field being pointed at a different list; the list object itself is still mutable.
:::
