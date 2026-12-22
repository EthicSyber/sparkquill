---
title: "L8: Items as unions (C# 15)"
group: "Arc 2: Abstractions"
summary: Union types, closed hierarchies and exhaustive pattern matching.
---
## Why

Enemies in Pocket Quest can only drop weapons, because `Loot` is a `Weapon?`. You want them to drop potions too, and keys, and you want locked chests with a mix of things inside.

What type is "a weapon or a potion or a key"? These three have almost nothing in common. You hold a weapon, you drink a potion, and a key opens something. An interface like `IUsable` works when different things share an **ability**. Here they share only one fact: each is something you can find.

C# 15 has a type for exactly that. A **union** says: "a value of this type is one of these, and nothing else". Because the list is complete, the compiler can check that your code deals with every kind. Forget one, and the program doesn't build.

## Pseudocode

- `Key(Opens)`: a new record.
- `Item` = `Weapon` or `Potion` or `Key`. It has a `Label` for the player and a `Price`, each worked out with a `switch`.
- `Enemy.Loot` becomes an `Item?`. Slimes drop chest keys.
- `Hero.Take(item)`: a better weapon goes in your hand, a potion in the bag, and a key on the key ring.
- `Chest`: a list of items. `Rattle()` hints at what's inside, so the player can decide whether it's worth a key.

## Walkthrough

> [!NOTE]
> **Work on a copy.** L9 solves the same problem in another way and carries on from L7, so what you build here is a side quest. Copy your project folder, open the copy, and keep the original for L9. (On a Mac or Linux: `cp -r PocketQuest PocketQuest-L8`.)

### Step 1: C# 15

Unions came with C# 15, which is part of .NET 11. Check that you have it:

```console
$ dotnet --version
11.0.101
```

Any version that starts with 11 will do. In the copy's `PocketQuest.csproj`, change the target and add one line:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <WarningsAsErrors>CS8509</WarningsAsErrors>
  </PropertyGroup>

</Project>
```

A `switch` that misses a case normally gives a **warning**, number CS8509. Warnings are easy to scroll past, so `WarningsAsErrors` turns this one into an error. Now a forgotten case can't reach a player.

### Step 2: `Key.cs` and `Item.cs`

```csharp
namespace PocketQuest;

public sealed record Key(string Opens);
```

```csharp
namespace PocketQuest;

// meaning: union = an Item is exactly one of these three. Nothing else, and never two at once.
public union Item(Weapon, Potion, Key)
{
    public string Label => this switch
    {
        Weapon weapon => $"{weapon.Name} (+{weapon.Bonus} attack)",
        Potion potion => $"Potion (+{potion.Amount} HP)",
        Key key => $"a {key.Opens} key"
    };

    // What a merchant would pay.
    // meaning: Weapon { Bonus: >= 8 } = a property pattern: a weapon whose Bonus is 8 or more.
    public int Price => this switch
    {
        Weapon { Bonus: >= 8 } => 500,
        Weapon { Bonus: var bonus } => bonus * 15,
        Potion { Amount: var amount } => amount,
        Key => 5
    };
}
```

`public union Item(Weapon, Potion, Key)` is the whole declaration. The three types didn't have to change, and they don't know that `Item` exists. You can add methods and computed properties in the braces, as here.

Neither `switch` has a `_ =>` line at the end. For an `int` or a `string` you'd need one, because nobody can list every value. For `Item` the list is three long.

You never write `new Item(...)`. Anything that's a `Weapon`, a `Potion` or a `Key` turns into an `Item` when an `Item` is needed:

```csharp
Item[] found = [new Weapon("Iron Axe", 5), new Potion(12), new Key("chest"), new Weapon("Dragon Fang", 10)];
foreach (Item item in found)
    Console.WriteLine($"{item.Label,-26} {item.Price,4}g");
Console.WriteLine($"{found.Sum(item => item.Price)}g in all");
```

```text
Iron Axe (+5 attack)         75g
Potion (+12 HP)              12g
a chest key                   5g
Dragon Fang (+10 attack)    500g
592g in all
```

### Step 3: patterns that look inside

Each line of those switches starts with a **pattern**: a description that the value either fits or doesn't.

| Pattern | Fits when | Example |
|---|---|---|
| Type pattern | it's that type; you can name it | `Weapon weapon` |
| Property pattern | its properties fit too | `Weapon { Bonus: >= 8 }` |
| `var` in a pattern | always; it gives the part a name | `Potion { Amount: var amount }` |
| List pattern | the list has this shape | `[.., Key]` |

The lines are tried from the top, and the first one that fits wins. That's why `Weapon { Bonus: >= 8 }` comes before the line for other weapons. The other way round, no weapon would ever reach it, and the compiler tells you so.

List patterns read well once you know three signs: `[]` is an empty list, `[_]` is a list with exactly one thing, and `..` stands for any number of things, even none.

### Step 4: `Chest.cs`

```csharp
namespace PocketQuest;

public sealed class Chest(IReadOnlyList<Item> items)
{
    public IReadOnlyList<Item> Items { get; } = items;

    // What you can tell by shaking it.
    // meaning: [ ... ] in a pattern looks at a list: how many items, and what they are. ".." is "any number of others".
    public string Rattle() => Items switch
    {
        [] => "It's empty.",
        [Potion] => "Something gurgles.",
        [Weapon { Bonus: >= 8 }, ..] => "It's heavy, and it glows a little.",
        [_] => "One thing slides around.",
        [.., Key] => "Among other things, something jingles.",
        _ => $"There are {Items.Count} things in it."
    };

    public static Chest Fill(Random random)
    {
        List<Item> items = [];
        if (random.NextDouble() < 0.10) items.Add(new Weapon("Silver Blade", 8));
        if (random.NextDouble() < 0.60) items.Add(new Potion(random.Next(5, 21)));
        if (random.NextDouble() < 0.40) items.Add(new Weapon("Iron Axe", 5));
        if (random.NextDouble() < 0.30) items.Add(new Key("chest"));
        return new Chest(items);
    }
}
```

`Rattle` on six different chests:

```text
[]                              It's empty.
[Potion]                        Something gurgles.
[Key]                           One thing slides around.
[Silver Blade (+8), Potion]     It's heavy, and it glows a little.
[Potion, Iron Axe, Key]         Among other things, something jingles.
[Potion, Iron Axe]              There are 2 things in it.
```

This `switch` does need its `_` line. A chest can hold any number of items in any order, and nobody can list all of those.

### Step 5: `Hero.cs` takes anything

Under `Bag`, or anywhere among the properties:

```csharp
public int Keys { get; private set; }
```

And two methods at the end of the class:

```csharp
// Finds the right place for any item, and says what happened.
public string Take(Item item)
{
    switch (item)
    {
        case Weapon weapon:
            return EquipIfBetter(weapon) ? $"You ready the {weapon.Name}." : $"The {weapon.Name} is no better than yours. You leave it.";
        case Potion potion:
            Bag.Add(potion);
            return "The potion goes in your bag.";
        case Key:
            Keys++;
            return $"Now you have {Keys} key{(Keys == 1 ? "" : "s")}.";
        case null:
            throw new ArgumentException("There's nothing in this item.", nameof(item));
    }
}
```

```csharp
public bool TryUseKey()
{
    if (Keys == 0) return false;
    Keys--;
    return true;
}
```

`Take` uses a `switch` **statement**, because each kind needs a few lines of work. The `case null` is explained below.

### Step 6: `Enemy.cs` drops items

Change the type of `Loot`:

```csharp
public Item? Loot { get; }
```

And let slimes drop something:

```csharp
private static Item? RollLoot(EnemyKind kind, bool isElite)
{
    Item? drop = kind switch
    {
        EnemyKind.Slime    => new Key("chest"),
        EnemyKind.Goblin   => new Weapon("Rusty Dagger", 2),
        EnemyKind.Skeleton => new Weapon("Bone Sword", 4),
        EnemyKind.Dragon   => new Weapon("Dragon Fang", 10),
        _ => null
    };
    return isElite || Random.Shared.NextDouble() < LootChance ? drop : null;
}
```

### Step 7: `Program.cs`

Add the chance at the top:

```csharp
const double ChestChance = 0.40;
```

Replace the `if (enemy.Loot is Weapon loot)` block, and add the chest after it:

```csharp
if (enemy.Loot is { } loot)
{
    Console.WriteLine($"It dropped something: {loot.Label}.");
    Console.WriteLine(hero.Take(loot));
    if (loot is Weapon weapon) firstFind ??= weapon;
}
if (Random.Shared.NextDouble() < ChestChance)
    FindChest(hero, Chest.Fill(Random.Shared));
```

`enemy.Loot is { } loot` means "if there is any loot at all, call it `loot`". Inside, `loot is Weapon weapon` asks the narrower question.

At the bottom of the file:

```csharp
static void FindChest(Hero hero, Chest chest)
{
    Console.WriteLine($"There's a locked chest here. You shake it. {chest.Rattle()}");
    if (hero.Keys == 0)
    {
        Console.WriteLine("You have no key.");
        return;
    }
    Console.Write($"Use one of your keys ({hero.Keys})? (y/n) > ");
    if (Console.ReadLine()?.Trim().ToLowerInvariant() != "y" || !hero.TryUseKey()) return;
    foreach (Item item in chest.Items)
        Console.WriteLine($"  {item.Label}, worth {item.Price}g. {hero.Take(item)}");
}
```

## Run it

```console
$ dotnet run
```

From one game, with the fights left out:

```text
It dropped something: a chest key.
Now you have 1 key.
There's a locked chest here. You shake it. Among other things, something jingles.
Use one of your keys (1)? (y/n) > y
  Potion (+8 HP), worth 8g. The potion goes in your bag.
  a chest key, worth 5g. Now you have 1 key.
```

"Something jingles" meant that this chest would pay back the key.

## An empty item

A union is a small struct with one slot for the value. Every struct has a `default`, and the default `Item` has an empty slot:

```csharp
Item nothing = default;
Console.WriteLine($"empty: {nothing is null}");
Console.WriteLine(nothing.Label);
```

```text
empty: True
Unhandled exception. System.Runtime.CompilerServices.SwitchExpressionException: Non-exhaustive switch expression failed to match its input.
```

The compiler doesn't warn about this one. You'd get an empty `Item` from `default`, or from an array made with `new Item[5]` and not filled in. In Pocket Quest neither happens, so `Label` leaves it out, and an exception is the right answer to a bug.

In `Take`, the compiler does insist. It must return a string for every path, and the empty item is a path. That's what `case null` is for.

## When the kinds do share something: `closed`

Suppose every kind of treasure has a `Name` and a `Price`. In a union you'd write those in each record. A base record can hold them once, and C# 15 lets you **close** it:

```csharp
Treasure[] things = [new Blade("Iron Axe", 60, 5), new Brew("Potion", 12, 10)];
foreach (Treasure thing in things)
    Console.WriteLine($"{thing.Name}, {thing.Price}g: {Use(thing)}");

static string Use(Treasure thing) => thing switch
{
    Blade blade => $"hold it for +{blade.Bonus}",
    Brew brew => $"drink it for +{brew.Amount} HP"
};

// Every kind has a Name and a Price, so they live in the base.
public closed record Treasure(string Name, int Price);
public record Blade(string Name, int Price, int Bonus) : Treasure(Name, Price);
public record Brew(string Name, int Price, int Amount) : Treasure(Name, Price);
```

```text
Iron Axe, 60g: hold it for +5
Potion, 12g: drink it for +10 HP
```

`closed` means that only this project can add kinds of `Treasure`. So here too the compiler knows them all, and the `switch` needs no `_` line. With an ordinary `abstract` record it would, since another project could add a kind you've never heard of.

| You have | Use |
|---|---|
| A fixed list of names, with no data | `enum` (`EnemyKind`) |
| A fixed list of different things, each with its own data | `union` (`Item`) |
| A fixed list of things that share data or code | `closed` base record or class |
| An open list: anyone may add another | `interface` or `abstract` class (`IUsable`) |

There's a trade between the last row and the others. With an interface, adding a new **kind** is easy: write one class, and nothing else changes. With a union, adding a new **operation** is easy: write one `switch`, and the records stay as they are. Ask yourself which you'll add more often.

> [!PITFALL]
> Don't add `_ => ...` to a `switch` over a union "to be safe". It makes the code complete for ever, whatever you add to the union later. The compiler goes quiet, and the new kind gets whatever the `_` line says.

> [!PITFALL]
> `enemy.Loot is Item loot` doesn't compile: "An expression of type 'Item' cannot be handled by a pattern of type 'Item'". Patterns look at the thing **inside** the union, and that's a `Weapon`, a `Potion` or a `Key`, never an `Item`. Use `is { } loot`.

> [!PITFALL]
> `Console.WriteLine(item)` prints `PocketQuest.Item`, not the weapon's details. The union has its own `ToString`, and it's the plain one. Print `item.Label`, as here, or `item.Value`, which is the object inside.

> [!INTERVIEW]
> "What is a discriminated union, and why use one?" A type whose value is exactly one of a fixed set of types, each with its own data. The benefit is **exhaustiveness**: the compiler finds every `switch` that forgot a case, so adding a case gives you a list of places to change. Before C# 15, people used an abstract record with a few subclasses, or a library called OneOf. The abstract record needs a `_` line, so it loses that check.

> [!CHALLENGE]
> 1. Add `Bandage` from L7's challenge to `Item`, and nothing else. Build. How many places does the compiler send you to?
> 2. Fix them all. Let chests contain bandages, and give a chest with only a bandage its own rattle.
> 3. Think about it: which place did the compiler **not** tell you about, and why?

> [!CHECK]
> - What can an `Item` hold, and who enforces that?
> - Why does `Label` need no `_` line, when `Rattle` does?
> - What does `Weapon { Bonus: >= 8 }` check, and why must it come first?
> - When would you pick a `closed` record instead of a union?

## Solution: bandages

Try the challenge before reading this.

**1.** Three. With `public union Item(Weapon, Potion, Key, Bandage)`:

```text
Hero.cs(83,19): error CS0161: 'Hero.Take(Item)': not all code paths return a value
Item.cs(6,33): error CS8509: The switch expression does not handle all possible values of its input type (it is not exhaustive). For example, the pattern 'PocketQuest.Bandage' is not covered.
Item.cs(15,30): error CS8509: The switch expression does not handle all possible values of its input type (it is not exhaustive). For example, the pattern 'PocketQuest.Bandage' is not covered.
```

`Take` is caught in a different way, because it's a `switch` statement. The compiler only noticed since `Take` must return something. In a `void` method, a `switch` statement that forgets a kind does nothing for it, and nobody tells you. When it matters, use a `switch` expression.

**2.** `Item.cs`:

```csharp
public union Item(Weapon, Potion, Key, Bandage)
{
    public string Label => this switch
    {
        Weapon weapon => $"{weapon.Name} (+{weapon.Bonus} attack)",
        Potion potion => $"Potion (+{potion.Amount} HP)",
        Key key => $"a {key.Opens} key",
        Bandage bandage => bandage.MenuLabel
    };

    // What a merchant would pay.
    // meaning: Weapon { Bonus: >= 8 } = a property pattern: a weapon whose Bonus is 8 or more.
    public int Price => this switch
    {
        Weapon { Bonus: >= 8 } => 500,
        Weapon { Bonus: var bonus } => bonus * 15,
        Potion { Amount: var amount } => amount,
        Key or Bandage => 5
    };
}
```

`Key or Bandage` fits either one. In `Hero.Take`:

```csharp
case Bandage bandage:
    Bag.Add(bandage);
    return "The bandage goes in your bag.";
```

In `Chest.cs`, a line in `Rattle` and one in `Fill`:

```csharp
[Bandage] => "Something soft slides around.",
```

```csharp
if (random.NextDouble() < 0.50) items.Add(new Bandage());
```

**3.** `Rattle`. It has a `_` line, so it was already complete: a lone bandage was "One thing slides around". That's true, but you had to remember it yourself. `Chest.Fill` stayed quiet too. The compiler knows which kinds must be **handled**. It can't know which ones you want to **create**.

## Checkpoint

L8 done: weapons, potions and keys in one `Item` union, a `switch` for each question about them, property and list patterns, locked chests, and a build that fails when a kind is forgotten. Unions come back in L15, for moves that can go three ways. Next, in your **original** project: **L9, Generic inventory**, where the bag gets a limit and weapons get a pack of their own.
