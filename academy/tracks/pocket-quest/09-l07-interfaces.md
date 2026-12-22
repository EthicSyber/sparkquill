---
title: "L7: Interfaces"
group: "Arc 2: Abstractions"
summary: IAttackable, IUsable and default interface methods.
---
## Why

Two new things are coming to Pocket Quest, and neither is a character:

- **Crates** you can smash for gold. A crate takes damage and breaks, but it doesn't attack, has no HP and can't be poisoned.
- **A bag** of items: potions, antidotes, and more later. Each item does something different when used, but the menu should list them all the same way.

`Character` can't help with either. A crate isn't a character, so making it inherit from `Character` would give it `RollAttack`, `Effects` and HP it doesn't want. And a potion has nothing in common with a character at all. What the game needs is a way to say "**anything** that can take a hit" and "**anything** that can be used", without forcing those things into one family tree.

That's what an **interface** is: a contract that says what something can do, with no say in what it is.

## Pseudocode

- An `IAttackable` interface: `IsAlive`, `TakeDamage(amount)`, `Describe()`.
- `Character` implements it (it already has all three); so does a new `Crate`.
- `Hero.Strike(IAttackable target)` hits anything attackable: enemies and crates use the same method.
- An `IUsable` interface: a `Name`, `Use(hero)`, and a `MenuLabel` with a default body.
- `Potion` and `Antidote` implement `IUsable`. The hero carries a `List<IUsable>` bag.
- The battle menu becomes `1) Attack  2) Bag  3) Run`. After a victory you may find a potion, or a crate to smash.

## Walkthrough

This lesson starts from the end of L6 Part 3 **including its challenge** (bleeding skeletons and stacking effects).

### Step 1: `IAttackable.cs`, the first interface

```csharp
namespace PocketQuest;

// meaning: interface = a contract. Any class that says ": IAttackable" promises to have these
// members. An interface holds no data (no fields) and has no constructor.
public interface IAttackable
{
    bool IsAlive { get; }
    void TakeDamage(int amount);
    string Describe();
}
```

Interface names start with `I` by convention, and the members have no `public` and no body: they're automatically public, and each class that implements the interface writes the body.

### Step 2: `Character.cs`, sign the contract

```csharp
// meaning: ": IAttackable" = every Character keeps the IAttackable contract. It already has
// IsAlive, TakeDamage and Describe, so there's nothing new to write.
public abstract class Character : IAttackable
```

Build it. Nothing else changes: `Character` already had all three members, so `Hero` and `Enemy` are now `IAttackable` too.

### Step 3: `Crate.cs`, something attackable that isn't a character

```csharp
namespace PocketQuest;

// A crate isn't a Character (no attack, no effects), but you can still smash it.
public sealed class Crate : IAttackable
{
    public int Durability { get; private set; }
    public int Gold { get; }
    public bool IsBroken => Durability == 0;

    public Crate(int durability, int gold)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(durability);
        ArgumentOutOfRangeException.ThrowIfNegative(gold);
        Durability = durability;
        Gold = gold;
    }

    // meaning: explicit implementation = this member only exists when you use the crate AS an
    // IAttackable. "Alive" is odd for a crate, so its own public word is IsBroken.
    bool IAttackable.IsAlive => !IsBroken;

    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        Durability = Math.Max(0, Durability - amount);
    }

    public string Describe() => IsBroken ? "a smashed crate" : $"a wooden crate ({Durability} durability)";
}
```

### Step 4: `Hero.cs`, one `Strike` for everything

```csharp
// Works on anything attackable: enemies, crates, and whatever comes later.
public int Strike(IAttackable target)
{
    ArgumentNullException.ThrowIfNull(target);
    int dealt = RollAttack();
    target.TakeDamage(dealt);
    return dealt;
}
```

The parameter's type is the interface. `Strike` doesn't know about goblins or crates; it only knows the contract.

### Step 5: `IUsable.cs`, `Potion.cs` and `Antidote.cs`

```csharp
namespace PocketQuest;

public interface IUsable
{
    string Name { get; }

    // Returns a message saying what happened.
    string Use(Hero hero);

    // meaning: default interface method = a member WITH a body. A class that doesn't write its own
    // MenuLabel gets this one.
    string MenuLabel => Name;
}
```

```csharp
namespace PocketQuest;

public sealed record Potion(int Amount) : IUsable
{
    public string Name => "Potion";

    public string Use(Hero hero)
    {
        hero.Heal(Amount);
        return $"Glug glug. +{Amount} HP.";
    }

    // Potion writes its own MenuLabel instead of taking the default.
    public string MenuLabel => $"{Name} (+{Amount} HP)";
}
```

```csharp
namespace PocketQuest;

public sealed record Antidote : IUsable
{
    public string Name => "Antidote";

    public string Use(Hero hero) =>
        hero.Effects.Remove("Poison") ? "The poison fades." : "You weren't poisoned. It tastes awful.";
}
```

Records can implement interfaces just like classes. Both items are records because an item is a value: one `Potion(10)` is as good as another.

### Step 6: `Hero.cs`, a bag

```csharp
// The bag holds anything usable: potions, antidotes, and whatever comes later.
public List<IUsable> Bag { get; } = [];
```

### Step 7: `Program.cs`, the bag and the crates

Replace `PotionCost` and `PotionHeal` with two chances, and fill the bag at the start:

```csharp
const double CrateChance = 0.30;
const double PotionFindChance = 0.25;

var hero = new Hero("Ari", maxHp: 30);
hero.AddGold(20);
hero.Bag.AddRange([new Potion(10), new Potion(10), new Antidote()]);
```

The menu and the first two cases of the `switch`:

```csharp
Console.Write("1) Attack  2) Bag  3) Run > ");
```

```csharp
case 1:
    int dealt = hero.Strike(enemy);
    Console.WriteLine($"You hit the {enemy.Kind} for {dealt}.");
    break;
case 2:
    if (!UseFromBag(hero)) continue;   // nothing used: the enemy doesn't get a turn
    break;
```

After a victory, after the loot:

```csharp
if (Random.Shared.NextDouble() < PotionFindChance)
{
    hero.Bag.Add(new Potion(10));
    Console.WriteLine("You find a Potion and put it in your bag.");
}
if (Random.Shared.NextDouble() < CrateChance)
    SmashCrate(hero, new Crate(durability: Random.Shared.Next(6, 15), gold: Random.Shared.Next(5, 30)));
```

And two local functions at the very end of the file:

```csharp
// Lists the bag and uses one item. Returns false if nothing was used.
static bool UseFromBag(Hero hero)
{
    if (hero.Bag.Count == 0)
    {
        Console.WriteLine("Your bag is empty!");
        return false;
    }
    for (int i = 0; i < hero.Bag.Count; i++)
    {
        // meaning: MenuLabel is reached through IUsable, so the default body works for any item.
        IUsable item = hero.Bag[i];
        Console.WriteLine($"  {i + 1}) {item.MenuLabel}");
    }
    Console.Write("Use which? (Enter to cancel) > ");
    if (!int.TryParse(Console.ReadLine(), out int pick) || pick < 1 || pick > hero.Bag.Count)
        return false;
    IUsable chosen = hero.Bag[pick - 1];
    hero.Bag.RemoveAt(pick - 1);
    Console.WriteLine(chosen.Use(hero));
    return true;
}

static void SmashCrate(Hero hero, Crate crate)
{
    Console.Write($"You find {crate.Describe()}. Smash it? (y/n) > ");
    if (Console.ReadLine()?.Trim().ToLowerInvariant() != "y") return;
    while (!crate.IsBroken)
    {
        int dealt = hero.Strike(crate);   // the same Strike that hits enemies
        Console.WriteLine($"You hit it for {dealt}. Now it's {crate.Describe()}.");
    }
    hero.AddGold(crate.Gold);
    Console.WriteLine($"+{crate.Gold}g from the crate!");
}
```

Run it. Open the bag, then win a fight or two until a crate turns up:

```text
Ari: 30/30 HP, bare fists   vs   [s] Slime (10/10 HP)
1) Attack  2) Bag  3) Run > 2
  1) Potion (+10 HP)
  2) Potion (+10 HP)
  3) Antidote
Use which? (Enter to cancel) > 3
You weren't poisoned. It tastes awful.
The Slime hits you for 2.
Poison! 2 damage a turn for 3 turns.
```

```text
Ari: 16/30 HP, bare fists   vs   [g] Goblin (5/17 HP)
1) Attack  2) Bag  3) Run > 1
You hit the Goblin for 6.
Victory! +73g
You find a wooden crate (12 durability). Smash it? (y/n) > y
You hit it for 6. Now it's a wooden crate (6 durability).
You hit it for 6. Now it's a smashed crate.
+26g from the crate!
```

The antidote was wasted, and the slime poisoned Ari straight after. Timing matters.

### Step 8: The lab (paste at the top of `Program.cs`, after `using PocketQuest;`, run it once, then delete it)

```csharp
List<IAttackable> targets = [new Hero("Ari", 30), Enemy.Spawn(EnemyKind.Slime), new Crate(durability: 8, gold: 12)];
foreach (IAttackable target in targets)
{
    target.TakeDamage(5);
    Console.WriteLine($"{target.Describe()}  (alive: {target.IsAlive})");
}

List<IUsable> bag = [new Potion(10), new Antidote()];
foreach (IUsable item in bag)
    Console.WriteLine($"{item.Name,-9} menu: {item.MenuLabel}");

var tester = new Hero("Ari", 30);
tester.Effects.Add(new StatusEffect("Poison", 2, 3));
tester.TakeDamage(12);
foreach (IUsable item in bag)
    Console.WriteLine(item.Use(tester));
Console.WriteLine(tester);
```

```text
Ari: 25/30 HP, bare fists  (alive: True)
[s] Slime (5/10 HP)  (alive: True)
a wooden crate (3 durability)  (alive: True)
Potion    menu: Potion (+10 HP)
Antidote  menu: Antidote
Glug glug. +10 HP.
The poison fades.
Ari: 28/30 HP, bare fists
```

A hero, a slime and a crate share one list, because all three keep the `IAttackable` contract. The crate answers `IsAlive` through its explicit implementation. `Antidote` never wrote a `MenuLabel`, so it got the default.

## How it works

### A contract, not a family

Inheritance says what something **is**: a `Hero` is a `Character`, and gets everything a character has. An interface says what something **can do**, and nothing else. `Crate` and `Character` are unrelated classes that both happen to keep the `IAttackable` contract, so any code written against `IAttackable` (a `Strike` method, a list of targets) works with both.

A class can have only **one** parent class, but it can implement **any number** of interfaces. Later, a `Door` might be `IAttackable` and `ILockable`; a `Merchant` might be a `Character` and `ITrader`.

### Explicit implementation

`Crate` writes `bool IAttackable.IsAlive => !IsBroken;`, naming the interface in front of the member. That member is only reachable through an `IAttackable`:

```csharp
var crate = new Crate(durability: 8, gold: 12);
Console.WriteLine(crate.IsAlive);                  // doesn't compile
Console.WriteLine(((IAttackable)crate).IsAlive);   // True
```

```text
error CS1061: 'Crate' does not contain a definition for 'IsAlive' and no accessible extension method 'IsAlive' accepting a first argument of type 'Crate' could be found (are you missing a using directive or an assembly reference?)
```

Use explicit implementation when an interface's word doesn't fit the class's own vocabulary (a crate is "broken", not "dead"), or when two interfaces both demand a member with the same name and the class needs a different body for each.

### Default interface methods

`MenuLabel => Name;` gives `IUsable` a member **with** a body. Implementers can write their own (`Potion` does) or take the default (`Antidote` does). Like explicit members, a default member belongs to the interface, so it's reached through the interface type:

```csharp
var antidote = new Antidote();
Console.WriteLine(antidote.MenuLabel);   // doesn't compile: CS1061, 'Antidote' does not contain a definition for 'MenuLabel'
IUsable usable = antidote;
Console.WriteLine(usable.MenuLabel);     // Antidote
```

That's no problem in practice, because the code that lists items (the bag menu) works with `IUsable` anyway. Default methods were added to C# so an interface can **grow** without breaking every class that implements it: add a member with a default body, and old implementers still compile.

> [!PITFALL]
> **An interface can't keep a promise for you.** `IAttackable` says `TakeDamage(int amount)` exists; it can't say "and never goes below zero" or "throws on negative amounts". Each implementer has to do that itself, which is why `Crate.TakeDamage` repeats the checks from `Character`. When every implementer must follow the same rule, write it once (in a shared helper, or in an abstract base class if they really are one family).

> [!PITFALL]
> **Changing an interface breaks its implementers.** Add a member without a default body, say `int Weight { get; }` on `IUsable`, and every item class stops compiling (`CS0535: 'Antidote' does not implement interface member 'IUsable.Weight'`) until it writes one. Keep interfaces small, and give new members a default body when you can.

### Interface or abstract class?

| | Interface | Abstract class |
|---|---|---|
| A class can have | any number | only one |
| Holds data (fields) | no | yes |
| Constructors | no | yes |
| Shared code | default methods only | any members |
| Says | what something **can do** | what something **is**, plus shared code |
| Pocket Quest example | `IAttackable`, `IUsable` | `Character` |

Choose an **abstract class** when the classes truly are one family that shares data and code (`Hero` and `Enemy` share HP, effects and `TakeDamage`). Choose an **interface** when unrelated things need to be used the same way (crates and characters can both be hit; potions and antidotes can both be used). Many designs use both, like `Character`: an abstract class that implements an interface.

> [!INTERVIEW]
> "What's the difference between an interface and an abstract class?" An interface is a contract with no state that any class can add (as many as it likes); an abstract class is a partial base class with state, constructors and shared code, and a class can have only one. Then: "When would you use each?" Interfaces for capabilities across unrelated types and for swapping implementations (and for testing with fakes, which you'll do later in the track); abstract classes for a real family that shares code. Mentioning that default interface methods exist so interfaces can evolve without breaking implementers is a bonus.

> [!CHALLENGE]
> 1. Add a `Bandage` item: it heals 4 HP and stops **Bleed**. Give it a `MenuLabel` that says both. Put one in the starting bag.
> 2. Add a `Door : IAttackable` with 20 strength that ignores any hit below 8 (too weak to dent it). Use an explicit `IsAlive`, as `Crate` does, with `IsOpen` as the door's own word.
> 3. Think about it: why not make an abstract class `Attackable` with `IsAlive`, `TakeDamage` and `Describe`, and have both `Character` and `Crate` inherit from it?

> [!CHECK]
> - How many interfaces can a class implement? How many classes can it inherit from?
> - Why does `crate.IsAlive` fail to compile when `((IAttackable)crate).IsAlive` works?
> - `Antidote` doesn't write `MenuLabel`. What does `IUsable item = new Antidote(); item.MenuLabel` return?
> - `Hero.Strike` takes an `IAttackable`. What has to be true of a new class for `Strike` to hit it?

## Solution: Bandage and Door

Try the challenge before reading this.

**1.** `Bandage.cs`:

```csharp
namespace PocketQuest;

public sealed record Bandage : IUsable
{
    private const int HealAmount = 4;

    public string Name => "Bandage";

    public string Use(Hero hero)
    {
        hero.Heal(HealAmount);
        bool stopped = hero.Effects.Remove("Bleed");
        return stopped ? $"+{HealAmount} HP, and the bleeding stops." : $"+{HealAmount} HP.";
    }

    public string MenuLabel => $"{Name} (+{HealAmount} HP, stops bleeding)";
}
```

Add `new Bandage()` to the `AddRange` at the start. On a bleeding hero at 20/30 HP:

```text
Bandage (+4 HP, stops bleeding)
+4 HP, and the bleeding stops.
Ari: 24/30 HP, bare fists
```

Nothing else changed: the bag menu, `UseFromBag` and the battle loop all work with `IUsable`, so they handle a brand-new item without being touched.

**2.** `Door.cs`:

```csharp
namespace PocketQuest;

// A heavy door: weak hits bounce off.
public sealed class Door : IAttackable
{
    private const int MinimumHit = 8;

    public int Strength { get; private set; } = 20;
    public bool IsOpen => Strength == 0;

    bool IAttackable.IsAlive => !IsOpen;

    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        if (amount < MinimumHit) return;   // too weak to dent it
        Strength = Math.Max(0, Strength - amount);
    }

    public string Describe() => IsOpen ? "a broken door" : $"a heavy door ({Strength} strength)";
}
```

Hitting it for 6, 12, 7 and 12 through an `IAttackable` variable:

```text
hit  6: a heavy door (20 strength), still standing: True
hit 12: a heavy door (8 strength), still standing: True
hit  7: a heavy door (8 strength), still standing: True
hit 12: a broken door, still standing: False
```

Each implementer decides what "taking damage" means for it. The contract only promises that the method exists.

**3.** `Character` would then have to inherit from `Attackable`, which works today, but it uses up the one parent a class is allowed. And `Crate` would inherit whatever else lands in `Attackable` over time. The bigger reason: crates and characters aren't a family. They only share one **ability**, and abilities are what interfaces are for.

## Checkpoint

L7 done: `IAttackable` on characters and crates, one `Strike` for both, `IUsable` potions and antidotes with a default `MenuLabel`, and a bag in the battle menu. Next: **L8, Items as unions**, where weapons, potions and keys become one closed set of item kinds that the compiler can check.
