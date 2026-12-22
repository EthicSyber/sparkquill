---
title: "L9: Generic inventory"
group: "Arc 2: Abstractions"
summary: Inventory<T>, generic methods and constraints.
---
## Why

The bag from L7 is a `List<IUsable>`, and it has two problems. It has no limit, so a patient hero can carry forty potions. And weapons can't go in it, because you don't *use* a weapon, so every weapon you replace is lost.

The hero needs a second container: a pack for weapons, with its own limit. You could write a `Bag` class and a `WeaponPack` class, but they'd be the same code twice, with one word changed: the type of thing inside.

A **generic** class has a blank where that type goes. You write `Inventory<T>` once, and fill in the blank each time you use it: `Inventory<IUsable>` for the bag, `Inventory<Weapon>` for the pack.

## Pseudocode

- An `IItem` interface: `Name`, `Value` and `MenuLabel`. `IUsable` builds on it, and `Weapon` implements it.
- `Inventory<T>` holds up to `capacity` things of type `T`, where `T` must be an `IItem`.
- `TryAdd` says no when it's full. `TakeAt` removes one and gives it to you. `TotalValue` adds up what it's all worth.
- The hero has a `Bag` and a `Weapons` pack. A dropped weapon goes in your hand, then in the pack, and if that's full you sell it.
- The menu becomes `1) Attack  2) Bag  3) Weapons  4) Run`. One generic method shows either container.

## Walkthrough

This lesson starts from the end of L7 **including its challenge** (`Bandage`). It doesn't need L8.

### Step 1: `IItem.cs`, what every item has

```csharp
namespace PocketQuest;

// Anything the hero can carry.
public interface IItem
{
    string Name { get; }
    int Value { get; }              // what a merchant would pay, in gold
    string MenuLabel => Name;       // moved here from IUsable: every item can be in a menu
}
```

Now `IUsable` only has to say what's special about usable things:

```csharp
namespace PocketQuest;

// meaning: an interface can build on another one. Every IUsable is also an IItem, so it has
// Name, Value and MenuLabel as well as Use.
public interface IUsable : IItem
{
    // Returns a message saying what happened.
    string Use(Hero hero);
}
```

### Step 2: the items

Each usable item needs a `Value`. In `Potion`, `Antidote` and `Bandage`, under `Name`:

```csharp
public int Value => Amount;    // Potion
public int Value => 8;         // Antidote
public int Value => 5;         // Bandage
```

`Weapon` was only a name and a bonus. Now it's an item too:

```csharp
namespace PocketQuest;

public sealed record Weapon(string Name, int Bonus) : IItem
{
    public int Value => Bonus * 15;
    public string MenuLabel => $"{Name} (+{Bonus} attack)";
}
```

### Step 3: `Inventory.cs`, the generic class

```csharp
namespace PocketQuest;

// meaning: <T> = a type parameter: a blank for a type, filled in by whoever uses the class.
// Inventory<Weapon> is this class with T = Weapon.
// meaning: where T : IItem = a constraint: T must be an IItem, so Name, Value and MenuLabel exist.
public sealed class Inventory<T> where T : IItem
{
    private readonly List<T> _items = [];

    public int Capacity { get; }
    public int Count => _items.Count;
    public bool IsFull => Count == Capacity;

    public Inventory(int capacity)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(capacity);
        Capacity = capacity;
    }

    // meaning: an indexer = lets you write bag[0], like a list.
    public T this[int index] => _items[index];

    // Returns false, and changes nothing, if there's no room.
    public bool TryAdd(T item)
    {
        ArgumentNullException.ThrowIfNull(item);
        if (IsFull) return false;
        _items.Add(item);
        return true;
    }

    public T TakeAt(int index)
    {
        T item = _items[index];
        _items.RemoveAt(index);
        return item;
    }

    public int TotalValue()
    {
        int total = 0;
        foreach (T item in _items)
            total += item.Value;    // allowed because of the constraint
        return total;
    }

    // meaning: a generic METHOD has its own type parameter, chosen on each call:
    // bag.CountOf<Potion>().
    public int CountOf<TKind>() where TKind : T
    {
        int count = 0;
        foreach (T item in _items)
            if (item is TKind) count++;
        return count;
    }
}
```

Read `T` as "whatever type this inventory is for". It's used like any type name: a `List<T>` inside, a `T` going into `TryAdd`, a `T` coming out of `TakeAt`.

### Step 4: `Hero.cs`, two containers from one class

Replace the old `Bag`:

```csharp
// Two inventories from one class. The compiler keeps weapons out of the bag, and potions
// out of the weapon pack.
public Inventory<IUsable> Bag { get; } = new(capacity: 6);
public Inventory<Weapon> Weapons { get; } = new(capacity: 3);
```

Replace `EquipIfBetter`. Nothing is thrown away any more, and the player decides what to hold:

```csharp
// Swaps the weapon in hand for one from the pack.
public void EquipFromPack(int index)
{
    Weapon chosen = Weapons.TakeAt(index);
    if (EquippedWeapon is Weapon old)
        Weapons.TryAdd(old);    // there's room: we just took one out
    EquippedWeapon = chosen;
}
```

```csharp
// Holds it if the hero's hands are empty, then tries the pack. Returns what happened.
public string PickUp(Weapon weapon)
{
    ArgumentNullException.ThrowIfNull(weapon);
    if (EquippedWeapon is null)
    {
        EquippedWeapon = weapon;
        return "You hold it tight.";
    }
    if (Weapons.TryAdd(weapon))
        return $"It goes in your pack ({Weapons.Count}/{Weapons.Capacity}).";
    AddGold(weapon.Value);
    return $"Your pack is full, so you sell it for {weapon.Value}g.";
}
```

### Step 5: `Program.cs`, one menu for both

The start, where the bag was filled with `AddRange`:

```csharp
foreach (IUsable item in new IUsable[] { new Potion(10), new Potion(10), new Antidote(), new Bandage() })
    hero.Bag.TryAdd(item);
```

At the bottom of the file, replace `UseFromBag` with these three:

```csharp
// Lists any inventory and asks for one item. Returns its index, or -1 if the player cancels.
// meaning: a generic method. The compiler works out T from the argument.
static int Pick<T>(string title, Inventory<T> items) where T : IItem
{
    if (items.Count == 0)
    {
        Console.WriteLine($"{title}: empty!");
        return -1;
    }
    Console.WriteLine($"{title} ({items.Count}/{items.Capacity})");
    for (int i = 0; i < items.Count; i++)
        Console.WriteLine($"  {i + 1}) {items[i].MenuLabel}");
    Console.Write("Which one? (Enter to cancel) > ");
    bool valid = int.TryParse(Console.ReadLine(), out int pick) && pick >= 1 && pick <= items.Count;
    return valid ? pick - 1 : -1;
}
```

```csharp
static bool UseFromBag(Hero hero)
{
    int index = Pick("Bag", hero.Bag);
    if (index < 0) return false;
    Console.WriteLine(hero.Bag.TakeAt(index).Use(hero));
    return true;
}
```

```csharp
static bool ChangeWeapon(Hero hero)
{
    int index = Pick("Weapon pack", hero.Weapons);
    if (index < 0) return false;
    hero.EquipFromPack(index);
    Console.WriteLine($"You ready the {hero.EquippedWeapon?.Name}.");
    return true;
}
```

`Pick` knows nothing about potions or weapons. It works for any inventory, because every `T` has a `MenuLabel`.

Then the battle menu. Change the prompt, and make the error messages say `Type a number from 1 to 4.`:

```csharp
Console.Write("1) Attack  2) Bag  3) Weapons  4) Run > ");
```

```csharp
case 3:
    if (!ChangeWeapon(hero)) continue;
    break;
case 4:
    Console.WriteLine("You flee!");
    fled = true;
    continue;
```

After a victory:

```csharp
if (enemy.Loot is Weapon loot)
{
    Console.WriteLine($"It dropped a {loot.Name} (+{loot.Bonus})!");
    Console.WriteLine(hero.PickUp(loot));
    firstFind ??= loot;
}
```

```csharp
if (Random.Shared.NextDouble() < PotionFindChance)
{
    Console.WriteLine(hero.Bag.TryAdd(new Potion(10))
        ? "You find a Potion and put it in your bag."
        : "You find a Potion, but your bag is full.");
}
```

And one more line at the end:

```csharp
Console.WriteLine($"Your things are worth {hero.Bag.TotalValue() + hero.Weapons.TotalValue()}g. Potions left: {hero.Bag.CountOf<Potion>()}.");
```

Run it. Weapons don't drop often, so it may take a few fights:

```text
Ari: 16/30 HP, Rusty Dagger   vs   [g] Goblin (1/17 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Goblin for 8.
Victory! +59g
It dropped a Rusty Dagger (+2)!
It goes in your pack (1/3).

A wild [s] Elite Slime (20/20 HP) appears!

Ari: 16/30 HP, Rusty Dagger   vs   [s] Elite Slime (20/20 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 3
Weapon pack (1/3)
  1) Rusty Dagger (+2 attack)
Which one? (Enter to cancel) > 1
You ready the Rusty Dagger.
The Slime hits you for 7.
```

Ari swapped one rusty dagger for another, and paid 7 HP for it. Changing weapons takes your turn.

### Step 6: The lab (put it at the top of `Program.cs`, run it once, then delete it)

```csharp
using PocketQuest;

var bag = new Inventory<IUsable>(capacity: 3);
Console.WriteLine(bag.TryAdd(new Potion(10)));
Console.WriteLine(bag.TryAdd(new Antidote()));
Console.WriteLine(bag.TryAdd(new Potion(25)));
Console.WriteLine(bag.TryAdd(new Bandage()));        // no room
Console.WriteLine($"{bag.Count}/{bag.Capacity}, worth {bag.TotalValue()}g. Potions: {bag.CountOf<Potion>()}");

var rack = new Inventory<Weapon>(capacity: 2);
rack.TryAdd(new Weapon("Bone Sword", 4));
Weapon first = rack[0];                              // a Weapon, no cast needed
Console.WriteLine($"{first.Name}: +{first.Bonus}, worth {rack.TotalValue()}g");
Console.WriteLine($"{bag.GetType().Name} and {rack.GetType().Name} share a class: {bag.GetType() == rack.GetType()}");

// Before generics: a list of object holds anything, so mistakes wait until the game is running.
List<object> oldBag = [new Potion(10), "a fish"];
try
{
    foreach (object thing in oldBag)
        Console.WriteLine(((IUsable)thing).Name);
}
catch (InvalidCastException ex)
{
    Console.WriteLine(ex.Message);
}

// And numbers in it get boxed: each one becomes its own object.
static long Allocated(Action work)
{
    long before = GC.GetAllocatedBytesForCurrentThread();
    work();
    return GC.GetAllocatedBytesForCurrentThread() - before;
}
long typed = Allocated(() => { var list = new List<int>(100_000); for (int i = 0; i < 100_000; i++) list.Add(i); });
long boxed = Allocated(() => { var list = new List<object>(100_000); for (int i = 0; i < 100_000; i++) list.Add(i); });
Console.WriteLine($"List<int>: {typed:N0} bytes. List<object>: {boxed:N0} bytes.");
```

```text
True
True
True
False
3/3, worth 43g. Potions: 2
Bone Sword: +4, worth 60g
Inventory`1 and Inventory`1 share a class: False
Potion
Unable to cast object of type 'System.String' to type 'PocketQuest.IUsable'.
List<int>: 400,056 bytes. List<object>: 3,200,056 bytes.
```

## How it works

### One class, many types

`Inventory<IUsable>` and `Inventory<Weapon>` are different types, made from one piece of code. The lab shows it: both are called ``Inventory`1`` inside .NET (the `1` means one type parameter), but they aren't the same type.

You've been using generics since L6: `List<T>` is one. Now you've written your own.

| You write | `T` is | `TryAdd` accepts | `inventory[0]` is |
|---|---|---|---|
| `Inventory<IUsable>` | `IUsable` | potions, antidotes, bandages | an `IUsable` |
| `Inventory<Weapon>` | `Weapon` | weapons | a `Weapon`, so `.Bonus` works |
| `Inventory<IItem>` | `IItem` | anything you can carry | an `IItem` |

A mistake is caught before the game runs. `hero.Bag.TryAdd(new Weapon("Bone Sword", 4))` gives:

```text
error CS1503: Argument 1: cannot convert from 'PocketQuest.Weapon' to 'PocketQuest.IUsable'
```

### Constraints

Without `where T : IItem`, `T` could be anything, including `int`. So inside the class the compiler would only let you do what works for *everything*. `TotalValue` wouldn't compile:

```text
error CS1061: 'T' does not contain a definition for 'Value' and no accessible extension method 'Value' accepting a first argument of type 'T' could be found (are you missing a using directive or an assembly reference?)
```

A constraint is a deal. Whoever uses the class may only fill in an `IItem`, and in return the code inside may use everything an `IItem` has. `Inventory<string>` breaks the deal:

```text
error CS0311: The type 'string' cannot be used as type parameter 'T' in the generic type or method 'Inventory<T>'. There is no implicit reference conversion from 'string' to 'PocketQuest.IItem'.
```

| Constraint | `T` must be |
|---|---|
| `where T : IItem` | that interface, or something that implements it |
| `where T : Character` | that class, or a class that inherits from it |
| `where T : class` | a reference type (L4) |
| `where T : struct` | a value type that can't be null |
| `where T : new()` | something you can create with `new T()` |

### Generic methods

`Pick<T>` is a method with its own blank. You never write `Pick<Weapon>(...)`, because the compiler can see it from `hero.Weapons`. That's **type inference**.

`CountOf<TKind>` has nothing to infer from: `TKind` isn't in its parameters. So you say it: `bag.CountOf<Potion>()`. Its constraint, `where TKind : T`, means you can only ask for things that could be in there. `hero.Bag.CountOf<Weapon>()` doesn't compile, which is right: the answer would always be 0.

### Why not just use `object`?

Every type is an `object`, so a `List<object>` can hold anything. C# worked like that before generics, and it has two costs:

- **Mistakes wait.** The lab put a fish in the bag, and nothing complained until the game tried to use it: `Unable to cast object of type 'System.String' to type 'PocketQuest.IUsable'.` You also need a cast every time you take something out.
- **Boxing.** An `int` in a list of `object` has to be wrapped in an object of its own on the heap. That's called **boxing**. For 100,000 numbers, the lab used 3.2 MB instead of 0.4 MB.

> [!PITFALL]
> **A `Potion` is an `IUsable`, but an `Inventory<Potion>` isn't an `Inventory<IUsable>`.** This doesn't compile (CS0029):
>
> ```csharp
> Inventory<IUsable> all = new Inventory<Potion>(3);
> ```
>
> If it did, `all.TryAdd(new Antidote())` would put an antidote in an inventory that only holds potions. Some read-only types, such as `IEnumerable<T>`, do allow it, because you can't add to them.

> [!INTERVIEW]
> "What are generics for?" Writing code once that works for many types, while the compiler still checks every use. Compared with `object`, you get no casts, no surprises at run time, and no boxing of value types. Be ready to explain a constraint: it limits what `T` can be, and in return lets the code use those members.

> [!CHALLENGE]
> 1. Add `MostValuable()` to `Inventory<T>`: it returns the item worth the most. What should it return when the inventory is empty?
> 2. Write a generic `Sell` method in `Program.cs` that sells one item from **either** container, given its index.
> 3. Think about it: could `Capacity` be left out, with the hero checking the count instead? What would go wrong?

> [!CHECK]
> - What does the `T` in `Inventory<T>` stand for, and when is it filled in?
> - Why does `TotalValue` need `where T : IItem`?
> - Why do you write `CountOf<Potion>()` but not `Pick<Weapon>(...)`?
> - Give two reasons to prefer `List<int>` to `List<object>` for numbers.

## Solution: most valuable, and selling

Try the challenge before reading this.

**1.** In `Inventory.cs`:

```csharp
// The most valuable item, or default if there are none.
public T? MostValuable()
{
    T? best = default;
    foreach (T item in _items)
        if (best is null || item.Value > best.Value) best = item;
    return best;
}
```

`T?` says "a `T`, or nothing". `default` is the empty value of any type: `null` for classes and records. So the caller writes `hero.Weapons.MostValuable()?.Name ?? "nothing"`.

**2.** In `Program.cs`:

```csharp
static void Sell<T>(Hero hero, Inventory<T> items, int index) where T : IItem
{
    T item = items.TakeAt(index);
    hero.AddGold(item.Value);
    Console.WriteLine($"Sold the {item.Name} for {item.Value}g.");
}
```

Selling a dagger from the pack and a potion from the bag, with one method:

```text
Sold the Rusty Dagger for 30g.
Sold the Potion for 10g.
```

**3.** Every place that adds something would have to remember to check, and sooner or later one won't. `Inventory` keeps its own rule, as `Hero` does with `Hp` (L1), so no code anywhere can overfill it.

## Checkpoint

L9 done: `IItem`, a generic `Inventory<T>` with a constraint, a bag and a weapon pack made from it, and one menu for both. Next: **L10, Extension members**, where you teach `Random` and `string` new tricks without touching their code.
