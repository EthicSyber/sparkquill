---
title: "M13: Inheritance and polymorphism"
group: "Part 2: Object-oriented C#"
summary: Base classes, abstract and virtual members, override, base, sealed, casting through hierarchies, and composition vs inheritance.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Deriving a class with `: Base`, constructor order and `base(...)`
- `virtual`, `override`, `abstract` and `sealed`
- Polymorphism: one variable type, many behaviours
- Upcasting, downcasting, `is`, `as` and type patterns
- Overriding `ToString`, `Equals` and `GetHashCode`
- Why "composition over inheritance" is usually the better default

## Deriving a class

A derived class **inherits** every member of its base class and can add more.

```csharp
public class Animal
{
    public string Name { get; }
    public Animal(string name) => Name = name;
    public void Sleep() => Console.WriteLine($"{Name} is asleep.");
}

public class Dog : Animal                       // Dog IS-AN Animal
{
    public Dog(string name) : base(name) { }    // pass the name up to Animal's constructor
    public void Fetch() => Console.WriteLine($"{Name} fetches the ball.");
}

var rex = new Dog("Rex");
rex.Sleep();     // inherited
rex.Fetch();     // Dog's own
```

**Constructor order**: the base constructor always runs first, then the derived one. If the base has no parameterless constructor, the derived class must call one with `: base(...)`.

C# allows only **one** base class. (Interfaces, next module, have no such limit.)

## virtual and override

Mark a member `virtual` when subclasses may replace it, and `override` to replace it:

```csharp
public class Animal
{
    public string Name { get; }
    public Animal(string name) => Name = name;
    public virtual string Speak() => "...";
}

public class Dog(string name) : Animal(name)
{
    public override string Speak() => "Woof";
}

public class Cat(string name) : Animal(name)
{
    public override string Speak() => "Meow";
}
```

Call the base version from inside an override with `base.Member()`:

```csharp
public class LoudDog(string name) : Dog(name)
{
    public override string Speak() => base.Speak().ToUpper() + "!!!";   // WOOF!!!
}
```

## Polymorphism

Here's the payoff. A variable typed as the **base** class can hold any derived object, and calling a virtual member runs the **object's** version:

```csharp
Animal[] zoo = [new Dog("Rex"), new Cat("Tom"), new LoudDog("Max")];
foreach (Animal a in zoo)
    Console.WriteLine($"{a.Name}: {a.Speak()}");
// Rex: Woof
// Tom: Meow
// Max: WOOF!!!
```

The loop never asks "what kind of animal is this?". Add a `Cow` next year and this loop works unchanged. That's **polymorphism** ("many shapes").

## abstract

An **abstract** class is a base that's incomplete on purpose: you can't `new` it, and its `abstract` members have no body, so every concrete subclass **must** override them.

```csharp
public abstract class Shape
{
    public abstract double Area { get; }                 // no body: subclasses must supply it
    public abstract double Perimeter { get; }
    public virtual string Describe() => $"{GetType().Name}: area {Area:F2}, perimeter {Perimeter:F2}";
}

public sealed class Circle(double radius) : Shape
{
    public double Radius { get; } = radius;
    public override double Area => Math.PI * Radius * Radius;
    public override double Perimeter => 2 * Math.PI * Radius;
}

// var s = new Shape();      // ❌ CS0144: cannot create an instance of the abstract type
```

| Keyword | On a class | On a member |
|---|---|---|
| `abstract` | can't be created; may have abstract members | no body; must be overridden |
| `virtual` | — | has a body; may be overridden |
| `override` | — | replaces a virtual or abstract member |
| `sealed` | can't be inherited from | (with `override`) can't be overridden further |

> [!HINT]
> Seal classes by default (`public sealed class`). Opening a class for inheritance is a design decision: you're promising subclasses won't break when you change it.

### Hiding with `new` (and why to avoid it)

If a derived class declares a member with the same name **without** `override`, it *hides* the base one, and you get warning CS0108. Hidden members aren't polymorphic: which one runs depends on the variable's type, not the object's. It's almost always a bug; add `override` (and `virtual` in the base) instead.

## Casting through a hierarchy

```csharp
Animal a = new Dog("Rex");         // upcast: always safe, implicit

if (a is Dog d) d.Fetch();         // type pattern: test and cast in one step ✅

Dog? maybe = a as Dog;             // null if it isn't a Dog
Dog sure = (Dog)a;                 // throws InvalidCastException if it isn't

string sound = a switch
{
    LoudDog => "very loud",        // most specific first
    Dog => "dog",
    Cat => "cat",
    _ => "unknown",
};
```

> [!PITFALL]
> A chain of `if (x is Dog) ... else if (x is Cat) ...` scattered through your code usually means a missing virtual method. Put the behaviour **on the class** and let polymorphism pick it.

## Overriding object's members

Every class inherits from `object`, which has `ToString`, `Equals` and `GetHashCode`:

```csharp
public sealed class Card(string rank, string suit)
{
    public string Rank { get; } = rank;
    public string Suit { get; } = suit;

    public override string ToString() => $"{Rank} of {Suit}";

    public override bool Equals(object? obj) => obj is Card c && c.Rank == Rank && c.Suit == Suit;
    public override int GetHashCode() => HashCode.Combine(Rank, Suit);   // equal objects, equal hashes
}
```

Override `Equals` and `GetHashCode` **together**. Records (Module 11) generate both for you, which is usually the easier route.

## Composition over inheritance

Inheritance says "IS-A". It's tempting to use it just to reuse code, and that's where it goes wrong:

```csharp
// ❌ A Stack is not a List: now callers can Insert in the middle
public class Stack<T> : List<T> { public void Push(T x) => Add(x); }

// ✅ A Stack HAS a List: only the operations you choose are exposed
public class Stack2<T>
{
    private readonly List<T> _items = [];
    public void Push(T x) => _items.Add(x);
    public T Pop() { T x = _items[^1]; _items.RemoveAt(_items.Count - 1); return x; }
    public int Count => _items.Count;
}
```

Rules of thumb:

- Use inheritance for a genuine IS-A family where the base defines behaviour every member shares (shapes, game entities).
- Use **composition** (a field holding another object) to reuse code.
- Keep hierarchies shallow: two levels is common, four is a warning sign.
- If the set of kinds is fixed and known, a C# 15 [union or closed hierarchy](/reference/unions-and-closed-hierarchies) may fit better.

> [!PYTHON]
> Like Python classes with `super()`, except members aren't overridable unless marked `virtual`, and only single inheritance is allowed. `abstract` is `abc.ABC` with `@abstractmethod`, enforced at compile time.

## Practice

**1.** Make an abstract `Employee` with `Name` and abstract `decimal MonthlyPay()`. Add `Salaried` (annual salary / 12) and `Hourly` (hours × rate, with time-and-a-half over 160 hours). Print a payroll for a mixed array.

:::solution
```csharp
Employee[] staff = [new Salaried("Ada", 96_000m), new Hourly("Ken", 25m, 170)];
foreach (var e in staff) Console.WriteLine($"{e.Name,-6} {e.MonthlyPay(),10:C}");

public abstract class Employee(string name)
{
    public string Name { get; } = name;
    public abstract decimal MonthlyPay();
}

public sealed class Salaried(string name, decimal annual) : Employee(name)
{
    public override decimal MonthlyPay() => Math.Round(annual / 12, 2);
}

public sealed class Hourly(string name, decimal rate, int hours) : Employee(name)
{
    public override decimal MonthlyPay()
    {
        int regular = Math.Min(hours, 160);
        int overtime = Math.Max(hours - 160, 0);
        return regular * rate + overtime * rate * 1.5m;
    }
}
```
:::

**2.** What does this print, and why?

```csharp
Base b = new Derived();
Console.WriteLine(b.A() + b.B());
class Base { public virtual string A() => "base-A "; public string B() => "base-B"; }
class Derived : Base { public override string A() => "derived-A "; public new string B() => "derived-B"; }
```

:::answer
`derived-A base-B`. `A` is virtual and overridden, so the object's version runs. `B` is hidden with `new`, not overridden, so the **variable's** type (`Base`) decides.
:::

## Project: Shape studio

> [!PROJECT]
> Build an abstract `Shape` with `Area`, `Perimeter`, a `Name`, and an abstract `char[,] Draw()` that returns an ASCII preview. Implement `Circle`, `Rectangle` and `Triangle` (right-angled, given base and height). Then:
> 1. print every shape's description, sorted by area (largest first);
> 2. print the total area and perimeter;
> 3. draw each preview;
> 4. reject invalid sizes (zero or negative) in constructors.
>
> The printing code must never check which kind of shape it has.

:::hint
`Array.Sort(shapes, (a, b) => b.Area.CompareTo(a.Area))` sorts any shape by area without knowing its type.
:::

:::hint
For the circle drawing, fill a `(2r+1) × (2r+1)` grid and mark a cell when `x*x + y*y <= r*r` (with `x` and `y` measured from the centre). Characters are about twice as tall as wide, so doubling the columns makes it rounder.
:::

:::solution Project solution
```csharp
Shape[] shapes = [new Rectangle(6, 3), new Circle(3), new Triangle(5, 4)];
Array.Sort(shapes, (a, b) => b.Area.CompareTo(a.Area));

double totalArea = 0, totalPerimeter = 0;
foreach (Shape s in shapes)
{
    Console.WriteLine(s);
    totalArea += s.Area;
    totalPerimeter += s.Perimeter;
}
Console.WriteLine($"Total area {totalArea:F2}, total perimeter {totalPerimeter:F2}\n");

foreach (Shape s in shapes)
{
    Console.WriteLine(s.Name);
    Print(s.Draw());
}

static void Print(char[,] grid)
{
    for (int r = 0; r < grid.GetLength(0); r++)
    {
        for (int c = 0; c < grid.GetLength(1); c++) Console.Write(grid[r, c]);
        Console.WriteLine();
    }
    Console.WriteLine();
}

public abstract class Shape
{
    public abstract string Name { get; }
    public abstract double Area { get; }
    public abstract double Perimeter { get; }
    public abstract char[,] Draw();

    public override string ToString() => $"{Name,-22} area {Area,7:F2}  perimeter {Perimeter,6:F2}";

    protected static double Positive(double value, string name) =>
        value > 0 ? value : throw new ArgumentOutOfRangeException(name, $"{name} must be greater than zero.");

    protected static char[,] Blank(int rows, int cols)
    {
        var g = new char[rows, cols];
        for (int r = 0; r < rows; r++) for (int c = 0; c < cols; c++) g[r, c] = ' ';
        return g;
    }
}

public sealed class Circle(double radius) : Shape
{
    public double Radius { get; } = Positive(radius, nameof(radius));
    public override string Name => $"Circle r={Radius}";
    public override double Area => Math.PI * Radius * Radius;
    public override double Perimeter => 2 * Math.PI * Radius;

    public override char[,] Draw()
    {
        int r = (int)Math.Round(Radius);
        var g = Blank(2 * r + 1, 4 * r + 2);
        for (int y = -r; y <= r; y++)
            for (int x = -r; x <= r; x++)
                if (x * x + y * y <= r * r) { g[y + r, 2 * (x + r)] = '#'; g[y + r, 2 * (x + r) + 1] = '#'; }
        return g;
    }
}

public sealed class Rectangle(double width, double height) : Shape
{
    public double Width { get; } = Positive(width, nameof(width));
    public double Height { get; } = Positive(height, nameof(height));
    public override string Name => $"Rectangle {Width}×{Height}";
    public override double Area => Width * Height;
    public override double Perimeter => 2 * (Width + Height);

    public override char[,] Draw()
    {
        int rows = (int)Math.Round(Height), cols = (int)Math.Round(Width) * 2;
        var g = Blank(rows, cols);
        for (int r = 0; r < rows; r++) for (int c = 0; c < cols; c++) g[r, c] = '#';
        return g;
    }
}

public sealed class Triangle(double @base, double height) : Shape
{
    public double Base { get; } = Positive(@base, nameof(@base));
    public double Height { get; } = Positive(height, nameof(height));
    public override string Name => $"Right triangle {Base}×{Height}";
    public override double Area => Base * Height / 2;
    public override double Perimeter => Base + Height + Math.Sqrt(Base * Base + Height * Height);

    public override char[,] Draw()
    {
        int rows = (int)Math.Round(Height), cols = (int)Math.Round(Base) * 2;
        var g = Blank(rows, cols);
        for (int r = 0; r < rows; r++)
        {
            int filled = (int)Math.Round((r + 1) * (double)cols / rows);
            for (int c = 0; c < filled; c++) g[r, c] = '#';
        }
        return g;
    }
}
```
`base` is a C# keyword, so the parameter is written `@base`. Shared helpers (`Positive`, `Blank`) are `protected static` in `Shape`: visible to subclasses, hidden from everyone else. The loops at the top only ever talk to `Shape`.
:::

> [!CHALLENGE]
> Add a `Square` that derives from `Rectangle`. Then ask yourself: should a `Square` let you set width and height separately? (Look up the Liskov substitution principle.)

## Quick reference

| Task | Code |
|---|---|
| derive | `class Dog : Animal` |
| call base constructor | `public Dog(string n) : base(n) { }` |
| allow override | `public virtual string Speak() => "...";` |
| override | `public override string Speak() => "Woof";` |
| call base version | `base.Speak()` |
| must override | `public abstract double Area { get; }` |
| stop inheritance | `public sealed class Circle` |
| test and cast | `if (a is Dog d)` |
| safe cast | `a as Dog` (null if not) |
| for subclasses only | `protected` |

More: [inheritance and interfaces](/reference/inheritance-and-interfaces).

## Self-check

**Q1.** What's the difference between `virtual` and `abstract`?

:::answer
A `virtual` member has a default body that subclasses *may* override. An `abstract` member has no body, and every concrete subclass *must* override it; only abstract classes can have abstract members.
:::

**Q2.** Why does `foreach (Animal a in zoo) a.Speak()` print different sounds?

:::answer
`Speak` is virtual, so the call is decided at run time by the actual object's type, not the variable's type. That's polymorphism.
:::

**Q3.** When should you prefer composition to inheritance?

:::answer
When the relationship is HAS-A or you just want to reuse some code. Inheritance exposes every public member of the base and ties the classes together tightly; a private field holding a helper object doesn't.
:::
