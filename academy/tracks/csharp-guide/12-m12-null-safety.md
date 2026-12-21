---
title: "M12: Null safety"
group: "Part 2: Object-oriented C#"
summary: Nullable reference types and value types, null operators, flow analysis, nullable attributes and designing APIs without null surprises.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- `string` vs `string?`, and `int` vs `int?`
- The null operators: `?.`, `??`, `??=`, `is null`, `is not null` and `!`
- How the compiler's flow analysis decides what might be null
- Attributes like `[NotNullWhen]` that teach the compiler about your methods
- The Try pattern and the Null Object pattern
- Making null warnings fail the build

## The billion-dollar mistake

Tony Hoare called inventing `null` his "billion-dollar mistake": any reference might secretly be nothing, and the program only finds out when it crashes with a `NullReferenceException`.

Modern C# fixes this with **nullable reference types**. With `<Nullable>enable</Nullable>` in the `.csproj` (on in every new project):

- `string` means "never null".
- `string?` means "might be null".
- The compiler **warns** when you might use a null, or put null where it isn't allowed.

```csharp
string name = "Ada";
string? nickname = null;              // fine: the ? allows null
// string bad = null;                 // ⚠ CS8600: converting null to non-nullable type

Console.WriteLine(name.Length);       // fine
Console.WriteLine(nickname.Length);   // ⚠ CS8602: dereference of a possibly null reference
```

The warnings are your friend. Each one is a crash that hasn't happened yet.

## Value types: `int?`

`int`, `bool`, `DateTime` and other value types can never be null. Add `?` to get `Nullable<T>`, which can:

```csharp
int? age = null;
if (age.HasValue) Console.WriteLine(age.Value);
int years = age ?? 0;                 // a default when it's null
int? next = age + 1;                  // null + 1 is null ("lifted" operators)
```

> [!NOTE]
> `string?` is only a compiler annotation; at run time it's still a `string`. `int?` is a real different type, `Nullable<int>`, with `HasValue` and `Value`.

## The null operators

| Operator | Meaning | Example |
|---|---|---|
| `?.` | call only if not null; otherwise the result is null | `contact?.Email` |
| `?[]` | index only if not null | `lines?[0]` |
| `??` | use the right side if the left is null | `nickname ?? name` |
| `??=` | assign only if currently null | `cache ??= Load();` |
| `is null` / `is not null` | null tests that can't be fooled by operator overloads | `if (x is null) return;` |
| `!` (postfix) | "trust me, it's not null": silences the warning, adds no check | `FindOrNull(id)!` |

```csharp
string? input = Console.ReadLine();
string trimmed = input?.Trim() ?? "";            // null-safe, then a default
int length = input?.Length ?? 0;
string greeting = $"Hi, {input ?? "stranger"}";
```

C# 14 adds null-conditional **assignment**: `contact?.Phone = "555-0100";` only assigns when `contact` isn't null.

> [!PITFALL]
> `!` is a promise, not a check. If you're wrong, you still get a `NullReferenceException`, just later and with the warning that would have caught it switched off. Use it only when you know something the compiler can't.

## Flow analysis

The compiler tracks, line by line, whether each variable *might* be null:

```csharp
static int CountWords(string? text)
{
    // text might be null here: text.Split would warn

    if (string.IsNullOrWhiteSpace(text)) return 0;

    // the compiler now knows text is not null
    return text.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length;
}
```

It understands `if (x is null) return;`, `if (x != null)`, `x ??= ...`, `throw`, pattern matching (`if (x is string s)`) and guard helpers like `ArgumentNullException.ThrowIfNull(x)`.

## Teaching the compiler about your methods

`string.IsNullOrWhiteSpace` works above because it's marked with an attribute. You can mark your own methods the same way (namespace `System.Diagnostics.CodeAnalysis`):

```csharp
using System.Diagnostics.CodeAnalysis;

public static bool TryFind(string name, [NotNullWhen(true)] out Contact? found)
{
    found = _contacts.Find(c => c.Name.Equals(name, StringComparison.OrdinalIgnoreCase));
    return found is not null;
}

if (TryFind("ada", out var c))
    Console.WriteLine(c.Name);       // no warning: true means c isn't null
```

| Attribute | Tells the compiler |
|---|---|
| `[NotNullWhen(true)]` | this `out` value isn't null when the method returns `true` |
| `[MaybeNullWhen(false)]` | this `out` value may be null when the method returns `false` |
| `[NotNull]` | after this call, the argument isn't null (it throws otherwise) |
| `[MemberNotNull(nameof(_x))]` | after this method runs, field `_x` is set |
| `[return: NotNullIfNotNull(nameof(s))]` | returns non-null whenever `s` is non-null |

## Designing without null surprises

Three patterns keep null out of the places it hurts:

**1. Return empty, not null, for collections.**

```csharp
public IReadOnlyList<string> Tags => _tags ?? [];      // callers can always foreach
```

**2. The Try pattern for lookups that can fail.**

```csharp
if (dict.TryGetValue(key, out var value)) { /* use value */ }
if (int.TryParse(text, out int n)) { /* use n */ }
```

**3. The Null Object pattern: a harmless stand-in.**

```csharp
public interface ILog { void Write(string message); }
public sealed class ConsoleLog : ILog { public void Write(string m) => Console.WriteLine(m); }
public sealed class NoLog : ILog { public static readonly NoLog Instance = new(); public void Write(string m) { } }

public class Importer(ILog? log = null)
{
    private readonly ILog _log = log ?? NoLog.Instance;    // never null inside the class
    public void Run() => _log.Write("Importing…");
}
```

## Make warnings errors

Warnings are easy to ignore. In the `.csproj`:

```xml
<Nullable>enable</Nullable>
<WarningsAsErrors>nullable</WarningsAsErrors>
```

Now a possible null dereference stops the build. On an old codebase, turn it on file by file with `#nullable enable` at the top.

> [!PYTHON]
> Like adding type hints with `Optional[str]` (`str | None`) and running a strict type checker, except the C# compiler checks every build and the hints are on by default.

## Practice

**1.** Fix every warning without using `!`:

```csharp
string? ReadName() => Console.ReadLine();
string name = ReadName();
Console.WriteLine(name.ToUpper());
```

:::solution
```csharp
string? ReadName() => Console.ReadLine();
string name = ReadName() ?? "";                 // or: ask again until it isn't null or blank
Console.WriteLine(name.ToUpper());
```
:::

**2.** Write `static string Initials(string first, string? middle, string last)` that returns `"A. B. C."` or `"A. C."` when there's no middle name (null or blank).

:::solution
```csharp
Console.WriteLine(Initials("Ada", null, "Lovelace"));       // A. L.
Console.WriteLine(Initials("Grace", "Brewster", "Hopper"));  // G. B. H.

static string Initials(string first, string? middle, string last) =>
    string.IsNullOrWhiteSpace(middle)
        ? $"{first[0]}. {last[0]}."
        : $"{first[0]}. {middle[0]}. {last[0]}.";
```
After `IsNullOrWhiteSpace` returns false, the compiler knows `middle` isn't null, so `middle[0]` has no warning.
:::

## Project: Contacts lookup

> [!PROJECT]
> Build a contacts book where most fields are optional:
> - `Contact` record: `Name` (required) and optional `Email`, `Phone` and `Address`. `Address` is its own record with optional `Line2`.
> - `ContactBook` with `Add`, `TryFind(string name, out Contact? contact)` marked `[NotNullWhen(true)]`, and `Search(string part)` that returns an empty list (never null) when nothing matches.
> - A loop that asks for a name and prints only the fields that are present.
>
> The finished program must compile with **zero** nullable warnings, without any `!`.

:::hint
Print optional fields with a helper: `static void Line(string label, string? value) { if (!string.IsNullOrWhiteSpace(value)) Console.WriteLine($"  {label,-8}{value}"); }`.
:::

:::hint
For the nested address, `c.Address?.City` is `string?`, and `c.Address is { } a` gives you a non-null `a` inside the `if`.
:::

:::solution Project solution
```csharp
using System.Diagnostics.CodeAnalysis;

var book = new ContactBook();
book.Add(new Contact("Ada Lovelace", Email: "ada@example.com", Address: new Address("12 St James's Sq", null, "London")));
book.Add(new Contact("Grace Hopper", Phone: "555-0100"));
book.Add(new Contact("Linus Torvalds"));

while (true)
{
    Console.Write("\nName (blank to quit): ");
    string? query = Console.ReadLine();
    if (string.IsNullOrWhiteSpace(query)) break;

    if (book.TryFind(query, out var c))
    {
        Print(c);
        continue;
    }

    var matches = book.Search(query);
    if (matches.Count == 0) Console.WriteLine("  No one by that name.");
    else foreach (var m in matches) Console.WriteLine($"  Did you mean {m.Name}?");
}

static void Print(Contact c)
{
    Console.WriteLine(c.Name);
    Line("Email", c.Email);
    Line("Phone", c.Phone);
    if (c.Address is { } a)
    {
        Line("Address", a.Line1);
        Line("", a.Line2);
        Line("", a.City);
    }
    if (c.Email is null && c.Phone is null) Console.WriteLine("  (no way to reach them yet)");
}

static void Line(string label, string? value)
{
    if (!string.IsNullOrWhiteSpace(value)) Console.WriteLine($"  {label,-8}{value}");
}

public record Address(string Line1, string? Line2, string City);
public record Contact(string Name, string? Email = null, string? Phone = null, Address? Address = null);

public class ContactBook
{
    private readonly List<Contact> _contacts = [];

    public void Add(Contact c)
    {
        ArgumentNullException.ThrowIfNull(c);
        _contacts.Add(c);
    }

    public bool TryFind(string name, [NotNullWhen(true)] out Contact? contact)
    {
        contact = _contacts.Find(c => c.Name.Equals(name.Trim(), StringComparison.OrdinalIgnoreCase));
        return contact is not null;
    }

    public IReadOnlyList<Contact> Search(string part) =>
        _contacts.FindAll(c => c.Name.Contains(part.Trim(), StringComparison.OrdinalIgnoreCase));
}
```
Every place a value can be missing is marked `?`, and every place it's used checks first. The compiler verifies the whole program, so "no warnings" really does mean no null crashes from these fields.
:::

> [!CHALLENGE]
> Turn on `<WarningsAsErrors>nullable</WarningsAsErrors>`, then deliberately break one check and read the error. Then add a `Contact.WithEmail(string email)` method using `with`.

## Quick reference

| Task | Code |
|---|---|
| may be null | `string? s`, `int? n` |
| call if not null | `s?.Length` |
| default when null | `s ?? "none"` |
| assign if null | `s ??= "none";` |
| test | `if (s is null)`, `if (s is not null)` |
| test and name | `if (obj is Contact c)` |
| value type value | `n.HasValue`, `n.Value`, `n ?? 0` |
| guard | `ArgumentNullException.ThrowIfNull(arg);` |
| Try pattern | `bool TryX(..., [NotNullWhen(true)] out T? result)` |
| fail the build | `<WarningsAsErrors>nullable</WarningsAsErrors>` |

More: [null handling](/reference/null-handling).

## Self-check

**Q1.** With nullable reference types on, can a `string` variable ever hold null at run time?

:::answer
Yes, if something ignores the warnings (a `!`, old code, reflection or JSON deserialisation). The feature is compile-time checking, not a run-time guarantee, which is why public methods still use guard clauses.
:::

**Q2.** What's the difference between `x ?? y` and `x ??= y`?

:::answer
`x ?? y` is an expression that gives `y` when `x` is null and leaves `x` alone. `x ??= y` assigns `y` to `x` when `x` is null.
:::

**Q3.** Why is returning an empty list better than returning null?

:::answer
Callers can always `foreach`, `Count` or LINQ over it without a null check, and "nothing found" doesn't crash anything.
:::
