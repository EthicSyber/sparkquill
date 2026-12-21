---
title: "M15: Generics"
group: "Part 3: Collections and functional C#"
summary: Generic methods and classes, type inference, constraints, generic interfaces, variance, and why generics avoid boxing.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Why generics exist: one piece of code, many types, full type safety
- Writing generic methods and letting the compiler infer `T`
- Writing generic classes and interfaces
- Constraints: `class`, `struct`, `notnull`, `new()`, base classes and interfaces
- Generic math with `INumber<T>`
- Covariance and contravariance (`out` and `in`) in plain words
- Boxing, and how generics avoid it

## The problem generics solve

Say you want a method that returns the larger of two values. Without generics you'd write one per type:

```csharp
static int MaxInt(int a, int b) => a > b ? a : b;
static double MaxDouble(double a, double b) => a > b ? a : b;
static string MaxString(string a, string b) => string.Compare(a, b) > 0 ? a : b;
```

Or one that takes `object`, which loses type safety (you could pass an `int` and a `string`) and forces casts. **Generics** let you write it once with a *type parameter*:

```csharp
static T Max<T>(T a, T b) where T : IComparable<T>
    => a.CompareTo(b) > 0 ? a : b;

Console.WriteLine(Max(3, 7));             // 7
Console.WriteLine(Max("pear", "apple"));  // pear
Console.WriteLine(Max(2.5, -1.0));        // 2.5
// Max(3, "x");                           // compile error: no single T fits
```

`T` is a placeholder. At each call the compiler works out (*infers*) what `T` is from the arguments, and checks everything as if you'd written that exact type. You've used generics since M8: `List<int>` is the generic class `List<T>` with `T = int`.

> [!PYTHON]
> Python is dynamically typed, so every function is "generic" by default; type hints add `def first[T](xs: list[T]) -> T` (3.12+) for the checker only. In C# the type parameter is real: the compiler checks it and the runtime creates specialised code for value types.

## Generic methods

```csharp
static void Swap<T>(ref T a, ref T b) => (a, b) = (b, a);

static T[] Repeat<T>(T value, int count)
{
    var result = new T[count];
    Array.Fill(result, value);
    return result;
}

int x = 1, y = 2;
Swap(ref x, ref y);                       // T inferred as int
string[] dashes = Repeat("-", 3);         // T inferred as string
var empty = Repeat<double>(0, 2);         // spelled out explicitly
```

You can name type parameters anything, but convention is `T` for one, or `TKey`, `TValue`, `TResult` when there are several.

## Generic classes

```csharp
public sealed class Box<T>(T value)
{
    public T Value { get; private set; } = value;
    public void Replace(T newValue) => Value = newValue;
    public override string ToString() => $"Box({Value})";
}

var b = new Box<int>(41);
b.Replace(b.Value + 1);
Console.WriteLine(b);                     // Box(42)
```

A more useful example, a stack with a fixed capacity:

```csharp
public sealed class BoundedStack<T>(int capacity)
{
    private readonly T[] _items = new T[capacity];
    public int Count { get; private set; }

    public bool TryPush(T item)
    {
        if (Count == _items.Length) return false;
        _items[Count++] = item;
        return true;
    }

    public bool TryPop(out T item)
    {
        if (Count == 0) { item = default!; return false; }
        item = _items[--Count];
        _items[Count] = default!;          // don't keep a reference alive
        return true;
    }
}
```

`default` is "the zero value of T": `0` for numbers, `false` for `bool`, `null` for reference types.

## Constraints

Inside `Max<T>` we call `a.CompareTo(b)`. The compiler only allows that because of `where T : IComparable<T>`. Without a constraint, `T` could be anything, so you can only do what *every* type can do (`ToString`, `Equals`, assign it, pass it on).

| Constraint | Means T must be… | Lets you… |
|---|---|---|
| `where T : class` | a reference type | compare with `null`, use `as` |
| `where T : struct` | a non-nullable value type | use `T?` as `Nullable<T>` |
| `where T : notnull` | any non-nullable type | use T as a dictionary key safely |
| `where T : new()` | have a parameterless constructor | write `new T()` |
| `where T : Animal` | `Animal` or a subclass | call `Animal` members |
| `where T : IShape` | implement the interface | call interface members |
| `where T : unmanaged` | a plain value type with no references | low-level memory work |

Combine them with commas, class/struct first and `new()` last:

```csharp
public interface IEntity { int Id { get; set; } }

static T Create<T>(int id) where T : class, IEntity, new()
    => new T { Id = id };
```

> [!HINT]
> Add constraints only when the body needs them. Every constraint narrows who can call your code.

## Generic interfaces

Interfaces can be generic too, and that's where generics shine for application code:

```csharp
public interface IRepository<T> where T : IEntity
{
    T Add(T item);
    T? Find(int id);
    IReadOnlyList<T> All();
    bool Remove(int id);
}
```

Every entity type gets the same, fully typed repository: `IRepository<Book>.Find` returns a `Book?`, not an `object`. The project builds this.

## Generic math

Since .NET 7, numeric types implement interfaces like `INumber<T>`, so you can write maths once for every number type:

```csharp
using System.Numerics;

static T Sum<T>(IEnumerable<T> values) where T : INumber<T>
{
    T total = T.Zero;
    foreach (var v in values) total += v;
    return total;
}

static T Average<T>(IReadOnlyCollection<T> values) where T : INumber<T>
    => Sum(values) / T.CreateChecked(values.Count);

Console.WriteLine(Sum([1, 2, 3]));            // 6
Console.WriteLine(Average([1.5, 2.5]));       // 2
Console.WriteLine(Sum([0.1m, 0.2m]));         // 0.3
```

`T.Zero` and `T.CreateChecked` are *static abstract* interface members (M14).

## Variance: `out` and `in`

Is a `List<string>` a `List<object>`? **No**: if it were, you could add an `int` to a list of strings through the `object` view. But reading-only interfaces are safe:

```csharp
IEnumerable<string> names = ["Ada", "Linus"];
IEnumerable<object> things = names;          // OK: IEnumerable<out T> only hands T out
```

- **`out T` (covariance)**: the interface only *returns* `T`. A sequence of cats can be used as a sequence of animals. Examples: `IEnumerable<out T>`, `IReadOnlyList<out T>`, `Func<out TResult>`.
- **`in T` (contravariance)**: the interface only *takes* `T`. Something that can compare any animal can compare cats. Examples: `IComparer<in T>`, `Action<in T>`.

```csharp
Action<object> log = o => Console.WriteLine(o);
Action<string> logText = log;                 // OK: Action<in T>
```

You'll mostly *use* variance rather than declare it. Declare `out`/`in` on your own interfaces only when the interface fits the rule.

## Why generics are fast: boxing

Storing an `int` in an `object` variable **boxes** it: the runtime allocates a small object on the heap and copies the value in. Getting it out (*unboxing*) needs a cast.

```csharp
var old = new System.Collections.ArrayList();   // pre-generics collection of object
old.Add(42);                 // boxes
int n = (int)old[0]!;        // unboxes; a wrong cast fails at run time

var modern = new List<int>();
modern.Add(42);              // no boxing: List<int> stores real ints
int m = modern[0];           // no cast
```

For value types, the runtime generates a separate, specialised version of `List<T>` for each `T`, so a `List<int>` is as fast as a hand-written int list. Avoid the old `ArrayList` and `Hashtable` in new code.

> [!PITFALL]
> Generic code that calls `Equals(object)` or uses `object` parameters can box behind your back. Prefer `IEquatable<T>` and `EqualityComparer<T>.Default.Equals(a, b)`, which don't.

## Practice

**1.** Write `static T? FirstOrNone<T>(IEnumerable<T> items, Func<T, bool> match)` that returns the first item that matches, or `default`.

:::solution
```csharp
static T? FirstOrNone<T>(IEnumerable<T> items, Func<T, bool> match)
{
    foreach (var item in items)
        if (match(item)) return item;
    return default;
}

Console.WriteLine(FirstOrNone(["fig", "kiwi"], s => s.StartsWith('k')));   // kiwi
Console.WriteLine(FirstOrNone([1, 3, 5], n => n % 2 == 0));                 // 0 (default int)
```
For value types `default` is `0`, which may be a real answer. That's why .NET's own `FirstOrDefault` has a `TryGet`-style cousin in many APIs, and why the project uses `T?` with `class` entities.
:::

**2.** Write a generic `Pair<TFirst, TSecond>` record with a `Swap()` method returning `Pair<TSecond, TFirst>`.

:::solution
```csharp
public sealed record Pair<TFirst, TSecond>(TFirst First, TSecond Second)
{
    public Pair<TSecond, TFirst> Swap() => new(Second, First);
}

var p = new Pair<string, int>("age", 36);
Console.WriteLine(p.Swap());                 // Pair { First = 36, Second = age }
```
:::

**3.** Why doesn't this compile, and how do you fix it?

```csharp
static T Biggest<T>(T[] items)
{
    T best = items[0];
    foreach (var i in items) if (i > best) best = i;
    return best;
}
```

:::answer
`>` isn't defined for "any T". Add a constraint that provides comparison: `where T : IComparable<T>` and use `i.CompareTo(best) > 0`, or for numbers `where T : INumber<T>`, which does provide `>`.
:::

## Project: Generic repository

> [!PROJECT]
> Build a small library catalogue that stores three kinds of entity, `Book`, `Member` and `Loan`, with **one** generic repository class.
> 1. `IEntity` has `int Id { get; set; }`.
> 2. `InMemoryRepository<T> : IRepository<T> where T : class, IEntity` assigns increasing ids on `Add`, and has `Find`, `All`, `Update` (returns `false` if the id is unknown) and `Remove`.
> 3. Add a generic `Where(Func<T, bool>)` query method.
> 4. In `Program.cs`, add a few books and members, lend a book (a `Loan` with `BookId`, `MemberId`, `Due`), list overdue loans with the book title and member name, and remove a member.
> 5. Write a generic helper `PrintTable<T>(string title, IEnumerable<T> rows)` that prints any entity using its `ToString()`.

:::hint
Keep the items in a `Dictionary<int, T>` and a `private int _nextId = 1;`. `Add` sets `item.Id = _nextId++` before storing it, which is why `IEntity.Id` needs a setter.
:::

:::hint
Records make good entities here: `public sealed record Book(string Title, string Author) : IEntity { public int Id { get; set; } }`. The `Id` property lives in the body so it's settable after creation.
:::

:::solution Project solution
```csharp
var books = new InMemoryRepository<Book>();
var members = new InMemoryRepository<Member>();
var loans = new InMemoryRepository<Loan>();

var dune = books.Add(new Book("Dune", "Frank Herbert"));
var hobbit = books.Add(new Book("The Hobbit", "J. R. R. Tolkien"));
books.Add(new Book("Neuromancer", "William Gibson"));
var ada = members.Add(new Member("Ada", "ada@example.com"));
var ken = members.Add(new Member("Ken", "ken@example.com"));

var today = new DateOnly(2026, 12, 21);
loans.Add(new Loan(dune.Id, ada.Id, today.AddDays(-3)));
loans.Add(new Loan(hobbit.Id, ken.Id, today.AddDays(10)));

Printer.PrintTable("Books", books.All());
Printer.PrintTable("Members", members.All());

Console.WriteLine("\nOverdue loans");
foreach (var loan in loans.Where(l => l.Due < today))
{
    var book = books.Find(loan.BookId);
    var member = members.Find(loan.MemberId);
    Console.WriteLine($"  {book?.Title} borrowed by {member?.Name}, due {loan.Due:yyyy-MM-dd}");
}

Console.WriteLine($"\nUpdate unknown book: {books.Update(new Book("Ghost", "Nobody") { Id = 99 })}");
Console.WriteLine($"Remove Ken: {members.Remove(ken.Id)}, members left: {members.All().Count}");
```

```csharp
public interface IEntity
{
    int Id { get; set; }
}

public interface IRepository<T> where T : class, IEntity
{
    T Add(T item);
    T? Find(int id);
    IReadOnlyList<T> All();
    IEnumerable<T> Where(Func<T, bool> predicate);
    bool Update(T item);
    bool Remove(int id);
}

public sealed class InMemoryRepository<T> : IRepository<T> where T : class, IEntity
{
    private readonly Dictionary<int, T> _items = [];
    private int _nextId = 1;

    public T Add(T item)
    {
        ArgumentNullException.ThrowIfNull(item);
        item.Id = _nextId++;
        _items.Add(item.Id, item);
        return item;
    }

    public T? Find(int id) => _items.GetValueOrDefault(id);

    public IReadOnlyList<T> All() => [.. _items.Values];

    public IEnumerable<T> Where(Func<T, bool> predicate)
    {
        foreach (var item in _items.Values)
            if (predicate(item)) yield return item;
    }

    public bool Update(T item)
    {
        if (!_items.ContainsKey(item.Id)) return false;
        _items[item.Id] = item;
        return true;
    }

    public bool Remove(int id) => _items.Remove(id);
}
```

```csharp
public sealed record Book(string Title, string Author) : IEntity
{
    public int Id { get; set; }
}

public sealed record Member(string Name, string Email) : IEntity
{
    public int Id { get; set; }
}

public sealed record Loan(int BookId, int MemberId, DateOnly Due) : IEntity
{
    public int Id { get; set; }
}

public static class Printer
{
    public static void PrintTable<T>(string title, IEnumerable<T> rows) where T : IEntity
    {
        Console.WriteLine($"\n{title}");
        foreach (var row in rows)
            Console.WriteLine($"  #{row.Id,-3} {row}");
    }
}
```

Output:

```text

Books
  #1   Book { Title = Dune, Author = Frank Herbert, Id = 1 }
  #2   Book { Title = The Hobbit, Author = J. R. R. Tolkien, Id = 2 }
  #3   Book { Title = Neuromancer, Author = William Gibson, Id = 3 }

Members
  #1   Member { Name = Ada, Email = ada@example.com, Id = 1 }
  #2   Member { Name = Ken, Email = ken@example.com, Id = 2 }

Overdue loans
  Dune borrowed by Ada, due 2026-12-18

Update unknown book: False
Remove Ken: True, members left: 1
```
:::

> [!CHALLENGE]
> Add a `JsonFileRepository<T>` that implements the same interface but saves to `data/{typeof(T).Name}.json` with `System.Text.Json`. `Program.cs` should only change on the line that creates the repositories. That's the payoff of programming to a generic interface, and exactly what A8 does with EF Core.

## Quick reference

| You want | Write |
|---|---|
| A generic method | `static T Echo<T>(T x) => x;` |
| A generic class | `class Box<T> { public T Value; }` |
| Several type parameters | `class Pair<TKey, TValue>` |
| The zero value | `default` / `default(T)` |
| Require comparison | `where T : IComparable<T>` |
| Require a reference type with `new()` | `where T : class, new()` |
| Number maths for any type | `where T : INumber<T>`, `T.Zero`, `T.One` |
| Read-only variance | `interface IReader<out T>` |
| Write-only variance | `interface IWriter<in T>` |

## Self-check

**Q1.** What does the compiler do with `Max(3, 7)` when `Max` is `static T Max<T>(T a, T b)`?

:::answer
It infers `T = int` from the arguments and type-checks the call as `Max<int>(int, int)`. At run time, value-type instantiations get their own specialised code, so there's no boxing.
:::

**Q2.** Why can you assign an `IEnumerable<string>` to an `IEnumerable<object>`, but not a `List<string>` to a `List<object>`?

:::answer
`IEnumerable<out T>` is covariant: it only hands items out, so treating strings as objects is safe. `List<T>` also accepts items (`Add`), so allowing it would let you add a non-string to a list of strings. Classes can't be variant at all; only interfaces and delegates can.
:::

**Q3.** When do you need the `new()` constraint?

:::answer
When the generic code creates instances with `new T()`. Without it, the compiler can't know that `T` has a public parameterless constructor.
:::
