---
title: "L6 Part 1: The Character base class"
group: "Arc 2: Abstractions"
summary: Inheritance, abstract classes, protected, : base(...) and constructor order, and variable type vs object type.
---
## Why

Open `Hero.cs` and `Enemy.cs` side by side. Both contain this:

```csharp
public int Hp { get; private set; }
public bool IsAlive => Hp > 0;
public void TakeDamage(int amount)
{
    ArgumentOutOfRangeException.ThrowIfNegative(amount);
    Hp = Math.Max(0, Hp - amount);
}
```

That's the same code twice. If you add armor to `TakeDamage` later, you'll have to remember both copies, and sooner or later you'll miss one. Heroes and enemies are both *kinds of character*, so we'll give them a common parent that holds the shared parts once.

## Pseudocode

- An `abstract class Character` holds `MaxHp`, `Hp`, `IsAlive` and `TakeDamage`.
- Subclasses may change `Hp` (`Hero.Heal` needs to), but the outside world may only read it.
- `Hero` inherits from `Character` and drops its own copies; its constructor passes `maxHp` up.
- `Enemy` does the same (your challenge).

## Walkthrough: Hero

### Step 1: Create `Character.cs` (a new file next to `Hero.cs`)

```csharp
namespace PocketQuest;

// meaning: abstract class = a class you can't create directly; it exists to be inherited.
// `new Character(...)` is a compile error (CS0144). Only subclasses like Hero can be created.
public abstract class Character
{
    public int MaxHp { get; }

    // meaning: protected set = anyone can READ Hp, only Character and its subclasses can WRITE it.
    public int Hp { get; protected set; }

    public bool IsAlive => Hp > 0;

    // meaning: protected constructor = only subclasses can call it, via `: base(...)`.
    protected Character(int maxHp)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(maxHp);   // a character born with 0 HP is dead
        MaxHp = maxHp;
        Hp = maxHp;
    }

    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        Hp = Math.Max(0, Hp - amount);
    }
}
```

### Step 2: `Hero.cs`, the class declaration line

```csharp
public class Hero : Character   // meaning: `: Character` = Hero inherits from Character. Python: class Hero(Character):
```

### Step 3: `Hero.cs`, delete the duplicates

Remove `MaxHp`, `Hp`, `IsAlive` and the whole `TakeDamage` method. `Character` provides them now.

### Step 4: `Hero.cs`, the constructor

```csharp
// meaning: `: base(maxHp)` calls Character's constructor FIRST, passing maxHp up.
// Python: super().__init__(max_hp), except C# forces it to run before the body.
public Hero(string name, int maxHp) : base(maxHp)
{
    Name = name;   // MaxHp = ... and Hp = ... are gone: Character already did them
}
```

### Step 5: Leave everything else alone

`Heal`, `Revive`, `Status` and `EquipIfBetter` still use `Hp`, `MaxHp` and `IsAlive`, and they keep working because `Hero` *inherited* those members. `Heal` can still assign `Hp = ...` because the setter is `protected`. Run `dotnet build` to check.

## How it works

### "is-a"

After Step 2, a `Hero` **is a** `Character`, so this compiles:

```csharp
Character c = new Hero("Ari", 45);   // ✅ a Hero IS a Character
c.TakeDamage(5);                     // ✅ Character has TakeDamage
// c.Heal(5);                        // ❌ CS1061: Character has no Heal
```

The **object** in memory is still a full `Hero`. The **variable's** type decides what you can call through it, and a `Character` variable only sees what `Character` declares. Going down needs a check:

```csharp
// Hero h = c;                       // ❌ CS0266: the compiler can't be sure this Character is a Hero
if (c is Hero h) h.Heal(5);          // ✅ check at runtime, then use it as a Hero
```

Going **up** (Hero to Character) is always safe, so it's automatic. Going **down** might fail, so you check with `is`.

### When to use `Character` as a type

Normally you just write `var hero = new Hero(...)`. A `Hero` variable gets everything, inherited members included. Use `Character` as a type only where the code should work for **any** kind of character:

```csharp
static void Poison(Character target) => target.TakeDamage(3);   // works for heroes AND enemies

List<Character> everyone = [hero, enemy];
foreach (var c in everyone) c.TakeDamage(1);
```

Anything you add later that inherits from `Character`, such as a `Boss` or an `Npc`, works with this code with no changes.

### Constructor order

`new Hero("Ari", 45)` runs in this order:

1. `Hero(...)` is called; its `: base(45)` runs **before** the body.
2. `Character(45)`: the guard passes, `MaxHp = 45`, `Hp = 45`.
3. Back in `Hero`'s body: `Name = "Ari"`.

The parent is always fully built first. In Python you can call `super().__init__()` anywhere in the method, or forget it entirely. C# allows neither.

### Access modifiers so far

| Modifier | Who can use it | Python |
|---|---|---|
| `public` | everyone | a normal name |
| `protected` | the class and its subclasses | `_hp` (a convention, not enforced) |
| `private` | only the class itself | `__hp` (name-mangled, easy to get around) |

C# **enforces** these: `hero.Hp = 999` in `Program.cs` is a compile error.

### abstract vs Python's ABC

`abstract class Character` is like `class Character(ABC)`. Python only blocks direct creation when the class has an `@abstractmethod`; C# blocks `new Character(...)` even when nothing inside is abstract. It says what you mean: a generic "character" doesn't exist in the game, only heroes and enemies do.

### One parent only

A C# class inherits from exactly **one** class. `class Hero(Character, Shopper)` from Python isn't possible. C#'s answer for "this can also do X" is interfaces (L7).

> [!PITFALL]
> - **Forgetting `: base(maxHp)`:** `Character` has no parameterless constructor, so this fails with CS7036.
> - **`private set` in Character:** `Hero.Heal`'s `Hp = ...` fails with CS0272. `private` means *this class only*, so subclasses are excluded.
> - **Pulling up too much:** only move what's truly shared. `Heal` and `Revive` stay in `Hero`, because enemies don't heal. A base class full of "only some subclasses use this" members is a design smell.

> [!PITFALL]
> **Legal isn't the same as right.** After the refactor, `Enemy`'s constructor could still write `Hp = stats.MaxHp;`. It compiles (the setter is `protected`) and gives no warning. But `Character` already sets it, so you'd have two sources of truth for "a new character starts at full HP". If one changes, the other silently overrides it. The compiler tells you what's allowed; the code review decides what's right.

> [!CHALLENGE]
> 1. Make `Enemy` inherit from `Character`, delete its duplicate `Hp`, `IsAlive` and `TakeDamage`, and call the base constructor. **Hint:** the constructor receives `stats`, not `maxHp`. What do you pass to `base(...)`?
> 2. `Enemy` now has `MaxHp` for free. Use it in `Describe()` so it shows `(12/20 HP)`.
> 3. Think about it: should `Hp = stats.MaxHp;` stay, move, or disappear? Why?

> [!CHECK]
> - Can you write `new Character(45)`? Why not?
> - In `new Hero("Ari", 45)`, which constructor body runs first?
> - Why does `Hero h = someCharacter;` fail when `Character c = hero;` works?
> - Through a `Character` variable holding a `Hero`, can you call `Heal`? Does the object still have it?

## Solution: Enemy

Try the challenge before reading this.

```csharp
public class Enemy : Character
{
    // constants and Kind, Stats, IsElite, GoldReward, Loot as before. No Hp, IsAlive or TakeDamage.

    private Enemy(EnemyKind kind, EnemyStats stats, bool isElite) : base(stats.MaxHp)
    {
        Kind = kind;
        Stats = stats;
        IsElite = isElite;
        GoldReward = Random.Shared.Next(stats.MinGold, stats.MaxGold);
        Loot = RollLoot(kind, isElite);
    }

    public string Describe()
    {
        string prefix = IsElite ? "Elite " : "";
        return $"[{Stats.Symbol}] {prefix}{Kind} ({Hp}/{MaxHp} HP)";
    }
}
```

`base(stats.MaxHp)` receives the stats **after** `Spawn` applied the elite `with`, so an elite goblin starts at 34/34. If the doubling happened inside the constructor body instead, `Character` would already have set `Hp` from the un-doubled value. Constructor order matters.

## Checkpoint

L6 Part 1 done: `Character` base class; `Hero` and `Enemy` inherit `Hp`, `IsAlive` and `TakeDamage`. Next: **L6 Part 2**, which turns `Hero.Status()` and `Enemy.Describe()` into one overridable method.
