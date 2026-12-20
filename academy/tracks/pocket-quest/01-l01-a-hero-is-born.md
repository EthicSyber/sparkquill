---
title: "L1: A Hero is born"
group: "Arc 1: Objects First"
summary: Your first class. Properties with get, init and private set, a constructor, methods, var and string interpolation.
decks: [csharp]
labs: [csharp-repl-basics]
---
## Why

Every RPG needs a hero. The hero has a name, hit points and gold, and things happen to it: it takes damage, heals and spends money. A **class** bundles that data and behavior together, and it protects the data so the rest of the program can't put the hero into an impossible state such as negative HP.

## Pseudocode

- A `Hero` has a `Name` (fixed), a `MaxHp` (fixed), `Hp` and `Gold` (these change).
- Creating a hero needs a name and a max HP, and the hero starts at full HP.
- `TakeDamage` lowers HP but never below 0. `Heal` raises HP but never above max.
- `IsAlive` is true while HP is above 0.
- `Status()` returns a one-line summary.

## Code

Create `Hero.cs` next to `Program.cs`:

```csharp
namespace PocketQuest;   // meaning: file-scoped namespace. Everything in this file belongs to PocketQuest.

public class Hero        // meaning: class = a blueprint for objects. public = usable from any file.
{
    // meaning: a property. { get; } = readable by anyone, set only in the constructor.
    public string Name { get; }
    public int MaxHp { get; }

    // meaning: private set = anyone can read Hp, only code inside Hero can change it.
    public int Hp { get; private set; }
    public int Gold { get; private set; }   // ints start at 0, so no "= 0" needed

    // meaning: expression-bodied property. Recomputed every time you read it.
    public bool IsAlive => Hp > 0;

    // meaning: constructor. Same name as the class, no return type; runs on `new Hero(...)`.
    public Hero(string name, int maxHp)
    {
        Name = name;
        MaxHp = maxHp;
        Hp = maxHp;
    }

    // meaning: method. void = returns nothing.
    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);   // meaning: guard clause, throws on bad input
        Hp = Math.Max(0, Hp - amount);
    }

    public void Heal(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        if (!IsAlive)
            throw new InvalidOperationException($"{Name} is dead. Use Revive, not Heal.");
        Hp = Math.Min(MaxHp, Hp + amount);
    }

    public void Revive(int hp)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(hp);
        if (IsAlive)
            throw new InvalidOperationException($"{Name} is already alive.");
        Hp = Math.Min(MaxHp, hp);
    }

    public void AddGold(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        Gold += amount;
    }

    // meaning: expression-bodied method; $"..." = string interpolation.
    public string Status() => $"{Name}: {Hp}/{MaxHp} HP, {Gold}g";
}
```

Replace `Program.cs`:

```csharp
using PocketQuest;   // meaning: import the namespace so we can write Hero instead of PocketQuest.Hero

var hero = new Hero("Ari", maxHp: 30);   // meaning: var = the compiler infers the type (Hero)
Console.WriteLine(hero.Status());        // Ari: 30/30 HP, 0g

hero.TakeDamage(12);
hero.AddGold(15);
Console.WriteLine(hero.Status());        // Ari: 18/30 HP, 15g

hero.Heal(100);
Console.WriteLine(hero.Status());        // Ari: 30/30 HP, 15g  (capped at MaxHp)

// hero.Hp = 999;   // ❌ CS0272: the set accessor is inaccessible (private set)
```

## How it works

### Properties: the three access levels

| Declaration | Read | Write | Use it when |
|---|---|---|---|
| `{ get; }` | everyone | only in the constructor | the value is fixed for the object's life (`Name`) |
| `{ get; init; }` | everyone | constructor **or** object initializer `new Hero { Name = "Ari" }` | callers set it once at creation |
| `{ get; private set; }` | everyone | only inside the class | the class changes it through its own methods (`Hp`) |

If the constructor always sets the value, `{ get; }` is tighter than `init`, because `init` would also let a caller override it in an object initializer.

> [!PYTHON]
> A property is like Python's `@property`, but you rarely write the getter body: `{ get; private set; }` gives you a hidden field plus the access rules in one line. And the rules are *enforced*. In Python, `hero.hp = 999` always works; in C# it's a compile error.

### Constructors

The constructor's job is to leave the object in a **valid state**. After `new Hero("Ari", 30)`, `Hp` is already 30, so no code can ever see a half-built hero. It's Python's `__init__`, except `self.` is implicit: `Hp = maxHp` means `this.Hp = maxHp`.

### `var` is still static typing

`var hero = new Hero(...)` means "the compiler, work out the type". `hero` is a `Hero` forever: `hero = "text";` is a compile error. Use `var` when the type is obvious from the right-hand side.

### Guard clauses

```csharp
ArgumentOutOfRangeException.ThrowIfNegative(amount);
```

Check bad input at the top of a method and throw immediately. Which exception to throw depends on what's wrong:

- `ArgumentOutOfRangeException`: the **argument** is bad (a negative amount).
- `InvalidOperationException`: the argument is fine but the **object** is in the wrong state for this call (healing a dead hero).

### Default values

Fields and properties start at their type's default: `0` for numbers, `false` for `bool`, `null` for reference types. `public int Gold { get; private set; } = 0;` is redundant.

> [!PITFALL]
> The classic bug in this lesson is `Hp = Math.Min(MaxHp, amount);`. That sets HP *to* the heal amount instead of *adding* it. It's always `Math.Min(MaxHp, Hp + amount)`.

> [!INTERVIEW]
> "Why use properties instead of public fields?" Properties let you control access (`private set`), add validation later without changing callers, and they're required by most .NET libraries (JSON serialization, data binding).

> [!CHALLENGE]
> 1. Add `public bool TrySpendGold(int cost)`: if the hero has enough gold, subtract it and return `true`; otherwise change nothing and return `false`.
> 2. In `Program.cs`, try to spend more gold than the hero has, and print a message based on the result.

> [!CHECK]
> - What's the difference between `{ get; }`, `{ get; init; }` and `{ get; private set; }`?
> - Why does `Heal` throw `InvalidOperationException` and not `ArgumentOutOfRangeException` for a dead hero?
> - Is `var x = 5; x = "hi";` legal? Why not?

## Checkpoint

L1 done: `Hero` class with properties, a constructor, guarded methods and `Status()`. Next: **L2, Enemies appear**.
