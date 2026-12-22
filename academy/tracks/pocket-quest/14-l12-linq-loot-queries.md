---
title: "L12: LINQ loot queries"
group: "Arc 3: Collections & LINQ"
summary: Where, Select, OrderBy, GroupBy, First/Any and deferred execution.
---
## Why

The hero has a bag, a weapon pack and a list of victories. The player has questions. What am I carrying, most valuable first? Which enemies paid best? What's all this worth?

You can answer each with a loop, a counter and an `if`. You've written a few. But the loop says *how* to find the answer, and you have to read all of it to see *what* it's looking for.

**LINQ** (say "link") is a set of methods for asking questions about collections. `_items.Sum(item => item.Value)` says what it wants, on one line.

## Pseudocode

- `Inventory<T>`: `TotalValue`, `MostValuable` and `CountOf` become one line each.
- A `Kill` record for each victory: kind, elite or not, gold.
- `Report.ShowThings`: both containers together, most valuable first, with a total.
- `Report.ShowKills`: grouped by kind, with a count and the gold for each, and the best prize.
- A new command, `(i)nventory`, and the kill report at the end.

## Walkthrough

This lesson starts from the end of L11 **including its challenge** (keys and kill counts), and with L9's `MostValuable`.

### Step 1: `Inventory.cs`, loops into queries

Replace `TotalValue`, `MostValuable` and `CountOf`:

```csharp
// Everything inside, to read but not to change.
public IReadOnlyList<T> Items => _items;

public int TotalValue() => _items.Sum(item => item.Value);

// The most valuable item, or null if there are none.
public T? MostValuable() => _items.MaxBy(item => item.Value);

// meaning: a generic METHOD has its own type parameter, chosen on each call:
// bag.CountOf<Potion>().
public int CountOf<TKind>() where TKind : T => _items.OfType<TKind>().Count();
```

`item => item.Value` is a **lambda**: a tiny method without a name. Read it as "given an item, its value". You used them with `Find` and `RemoveAll` in `StatusEffects`. The next lesson looks at them properly.

`IReadOnlyList<T>` lets other code look through the items without being able to add any behind the inventory's back.

### Step 2: `Kill.cs`

```csharp
namespace PocketQuest;

// One line of the hero's story: what was beaten, and what it was worth.
public sealed record Kill(EnemyKind Kind, bool IsElite, int Gold);
```

### Step 3: `Report.cs`

```csharp
namespace PocketQuest;

// Questions about the hero's things and victories. Each one is a query.
public static class Report
{
    public static void ShowThings(Hero hero)
    {
        // Two inventories, one list, most valuable first.
        IEnumerable<IItem> things = hero.Bag.Items
            .Concat<IItem>(hero.Weapons.Items)
            .OrderByDescending(item => item.Value)
            .ThenBy(item => item.Name);

        foreach (IItem item in things)
            Console.WriteLine($"{item.Value,5}g  {item.MenuLabel}");
        Console.WriteLine($"{things.Sum(item => item.Value),5}g  in total");
    }

    public static void ShowKills(IReadOnlyList<Kill> kills)
    {
        if (!kills.Any())
        {
            Console.WriteLine("You beat nobody.");
            return;
        }

        // meaning: GroupBy = sort things into groups by a key. Each group has a Key and is a
        // sequence itself, so you can count it, add it up, or loop over it.
        var byKind = kills
            .GroupBy(kill => kill.Kind)
            .Select(group => new { Kind = group.Key, Count = group.Count(), Gold = group.Sum(kill => kill.Gold) })
            .OrderByDescending(row => row.Gold);

        foreach (var row in byKind)
            Console.WriteLine($"{row.Kind,-9} {row.Count} beaten, {row.Gold}g");

        Kill best = kills.MaxBy(kill => kill.Gold)!;    // not empty: checked above
        Console.WriteLine($"Best prize: {best.Gold}g from {(best.IsElite ? "an elite" : "a")} {best.Kind}");
    }
}
```

`new { Kind = ..., Count = ... }` makes an **anonymous type**: a small object for use right here, without writing a record for it. It has no name, so this is a place where you need `var`.

### Step 4: `Dungeon.cs`

```csharp
public List<Direction> Exits() =>
    Enum.GetValues<Direction>()
        .Where(direction => _rooms.ContainsKey(Neighbour(Position, direction)))
        .ToList();
```

And in `Draw`, everything before `var map` becomes:

```csharp
// meaning: SelectMany = each visited place gives four neighbours, all joined into one sequence.
HashSet<(int X, int Y)> known = _visited
    .SelectMany(place => Enum.GetValues<Direction>().Select(direction => Neighbour(place, direction)))
    .Concat(_visited)
    .Where(_rooms.ContainsKey)
    .ToHashSet();

int width = _rooms.Keys.Max(place => place.X) + 1;
int height = _rooms.Keys.Max(place => place.Y) + 1;
```

### Step 5: `Program.cs`

`kills` is a list of what happened now, not a count:

```csharp
List<Kill> kills = [];
```

```csharp
kills.Add(new Kill(enemy.Kind, enemy.IsElite, enemy.GoldReward));
```

Keep what happened, and you can ask new questions about it later. A count can only ever answer one.

Add `(i)nventory` to the prompt, a case for it, and the report at the end in place of the `foreach`:

```csharp
case "i": Report.ShowThings(hero); break;
```

```csharp
Report.ShowKills(kills);
```

Run it, and look at your things before the throne room:

```text
Go n/e/s/w, (t)ake, s(m)ash, (b)ag, wea(p)ons, (i)nventory, (q)uit > i
   75g  Iron Axe (+5 attack)
   25g  Potion (+25 HP)
   10g  Potion (+10 HP)
   10g  Potion (+10 HP)
    8g  Antidote
    5g  Bandage (+4 HP, stops bleeding)
  133g  in total
```

```text
The way out is open. You win!

Ari: 30/40 HP, Silver Blade, 336g
Skeleton  1 beaten, 277g
Goblin    1 beaten, 54g
Slime     1 beaten, 5g
Best prize: 277g from an elite Skeleton
You saw 10 of 13 rooms.
```

### Step 6: The lab (a scratch `Program.cs`)

```csharp
using PocketQuest;

List<IItem> loot =
[
    new Weapon("Rusty Dagger", 2), new Potion(10), new Weapon("Bone Sword", 4),
    new Antidote(), new Potion(25), new Weapon("Iron Axe", 5),
];

// Filter, transform, sort.
IEnumerable<string> names = loot
    .Where(item => item.Value >= 10)
    .OrderBy(item => item.Value)
    .Select(item => $"{item.Name} {item.Value}g");
Console.WriteLine(string.Join(", ", names));

// The same query in query syntax.
IEnumerable<string> same =
    from item in loot
    where item.Value >= 10
    orderby item.Value
    select $"{item.Name} {item.Value}g";
Console.WriteLine($"Same answer: {names.SequenceEqual(same)}");

// Questions with one answer.
Console.WriteLine($"Any weapon? {loot.Any(item => item is Weapon)}. All worth something? {loot.All(item => item.Value > 0)}");
Console.WriteLine($"Best weapon: {loot.OfType<Weapon>().MaxBy(weapon => weapon.Bonus)?.Name}");
foreach (var (kind, count) in loot.CountBy(item => item.GetType().Name))
    Console.WriteLine($"  {kind}: {count}");

// First, FirstOrDefault, Single.
Console.WriteLine(loot.First(item => item is Potion).MenuLabel);
Console.WriteLine(loot.FirstOrDefault(item => item is Bandage)?.Name ?? "no bandage");
Try(() => loot.First(item => item is Bandage));
Try(() => loot.Single(item => item is Potion));

// Deferred: writing a query doesn't run it.
Console.WriteLine("-- writing the query");
var watched = loot.Where(item => { Console.Write($"[{item.Name}] "); return item is Weapon; });
Console.WriteLine("-- counting");
Console.WriteLine(watched.Count());
Console.WriteLine("-- first");
Console.WriteLine(watched.First().Name);

// So it sees later changes, and ToList takes a picture.
var potions = loot.OfType<Potion>();
List<Potion> picture = potions.ToList();
loot.Add(new Potion(10));
Console.WriteLine($"query: {potions.Count()}, list: {picture.Count}");

static void Try(Func<IItem> question)
{
    try { Console.WriteLine(question().Name); }
    catch (InvalidOperationException ex) { Console.WriteLine(ex.Message); }
}
```

```text
Potion 10g, Potion 25g, Rusty Dagger 30g, Bone Sword 60g, Iron Axe 75g
Same answer: True
Any weapon? True. All worth something? True
Best weapon: Iron Axe
  Weapon: 3
  Potion: 2
  Antidote: 1
Potion (+10 HP)
no bandage
Sequence contains no matching element
Sequence contains more than one matching element
-- writing the query
-- counting
[Rusty Dagger] [Potion] [Bone Sword] [Antidote] [Potion] [Iron Axe] 3
-- first
[Rusty Dagger] Rusty Dagger
query: 3, list: 2
```

## How it works

### A pipeline

Most LINQ methods take a sequence and give back a new one, so you can chain them. Read a query from top to bottom, one step per line:

| Step | What comes out |
|---|---|
| `loot` | all six things |
| `.Where(item => item.Value >= 10)` | the five worth at least 10g |
| `.OrderBy(item => item.Value)` | the same five, cheapest first |
| `.Select(item => $"{item.Name} {item.Value}g")` | five strings |

None of them changes `loot`. The original list stays as it was.

### The ones you'll use most

| Question | Method |
|---|---|
| Which ones? | `Where` |
| Turn each into something else | `Select` |
| In what order? | `OrderBy`, `OrderByDescending`, then `ThenBy` for ties |
| In groups | `GroupBy`; `CountBy` when you only want the counts |
| Is there one? Are they all? | `Any`, `All` |
| How many? How much? | `Count`, `Sum`, `Average`, `Min`, `Max` |
| The item with the largest... | `MaxBy`, `MinBy` |
| Only this type | `OfType<Weapon>()` |
| The first few, or all but those | `Take`, `Skip` |
| Without repeats | `Distinct` |
| Two sequences as one | `Concat` |
| Make a real collection | `ToList`, `ToArray`, `ToHashSet`, `ToDictionary` |

`Max` and `MaxBy` are easy to mix up. `kills.Max(kill => kill.Gold)` gives the *amount*. `kills.MaxBy(kill => kill.Gold)` gives the *kill*.

### Query syntax

The lab writes one query twice. The second form, `from item in loot where ... select ...`, is **query syntax**. The compiler turns it into the same method calls. You'll meet it in older code, and some people like it for complicated joins. Method syntax is more common and covers everything, so this track uses it.

### Getting one item

| Method | None found | More than one |
|---|---|---|
| `First` | throws | gives the first |
| `FirstOrDefault` | `null` (or 0, for numbers) | gives the first |
| `Single` | throws | throws |
| `SingleOrDefault` | `null` (or 0) | throws |

Choose by what you know. "There may not be one" is `FirstOrDefault`. "There must be exactly one, and anything else is a bug" is `Single`. The messages in the lab, `Sequence contains no matching element` and `Sequence contains more than one matching element`, are what those bugs look like.

### Deferred execution

This is the part that surprises people. **Writing a query doesn't run it.** In the lab, nothing was printed between "writing the query" and "counting". A query is a description of what you want. It runs when something asks for the results: a `foreach`, or a method that needs an answer, such as `Count`, `First`, `Sum` or `ToList`.

Three things follow:

- **It only does what's needed.** `First` looked at one item and stopped.
- **It sees later changes.** `potions` was written when there were two. After adding a third, it counted 3. The list made with `ToList` still had 2.
- **It runs again each time.** The lab's `watched` went through the list for `Count`, and started again for `First`.

> [!PITFALL]
> **Running a slow query twice.** In `ShowThings`, `things` is used by the `foreach` and again by `Sum`, so everything is joined and sorted twice. For nine items, nobody will notice. If a query is slow, or reads a file or a database, add `ToList()` at the end and use the list.

> [!PITFALL]
> **`Count() > 0`.** On a plain sequence, `Count` goes through everything to give you a number, and then you only compare it with 0. `Any()` stops at the first item, and says what you mean.

> [!INTERVIEW]
> "What is deferred execution?" LINQ queries run when you go through the results, not when you write them. So they see later changes to the source, and run again each time they're used. `ToList` runs one now and keeps the answer. A good follow-up to have ready: `First` throws on an empty sequence, `FirstOrDefault` doesn't.

> [!CHALLENGE]
> 1. How much would the weapon pack bring in if you sold everything but the best weapon? One query.
> 2. After the kills, print each *kind* of elite you beat, once: "Elites beaten: Goblin, Skeleton", or "No elites".
> 3. Think about it: `ShowKills` checks `kills.Any()` first. What would happen on an empty list without that check?

> [!CHECK]
> - What does `loot.Where(item => item is Weapon)` do to `loot`?
> - When does a query run?
> - What's the difference between `Max` and `MaxBy`?
> - There may be no antidote in the bag. `First`, `FirstOrDefault` or `Single`?

## Solution: spare weapons and elites

Try the challenge before reading this.

**1.**

```csharp
int spare = hero.Weapons.Items.OrderByDescending(weapon => weapon.Bonus).Skip(1).Sum(weapon => weapon.Value);
```

With a Rusty Dagger, a Bone Sword and an Iron Axe in the pack, that's `90g`: 30 for the dagger and 60 for the sword.

**2.** In `ShowKills`:

```csharp
string elites = string.Join(", ", kills.Where(kill => kill.IsElite).Select(kill => kill.Kind).Distinct());
```

```csharp
Console.WriteLine(elites == "" ? "No elites" : $"Elites beaten: {elites}");
```

`Distinct` drops the repeats, so two elite goblins are one "Goblin".

**3.** `byKind` would be empty, so the loop would print nothing. `MaxBy` would return `null`, because `Kill` is a class, and `best.Gold` would throw a `NullReferenceException`. That's why there's a `!` on that line, and a comment saying why it's safe. (`Max` on an empty list of numbers throws straight away.)

## Checkpoint

L12 done: three loops became three lines, an inventory sorted by value, and a report of every victory grouped by kind. Next: **L13, Lambdas, delegates, events**, where the game starts telling you what happened, and other code can listen.
