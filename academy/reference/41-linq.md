---
title: LINQ
group: Collections and LINQ
summary: Filtering, projecting, sorting, grouping, aggregating, First vs Single, deferred execution and query syntax.
---
## Sample data

```csharp
record Item(string Name, string Kind, int Value);

List<Item> loot =
[
    new("Rusty Dagger", "Weapon", 5), new("Bone Sword", "Weapon", 30),
    new("Potion", "Consumable", 10),  new("Dragon Fang", "Weapon", 400),
    new("Elixir", "Consumable", 80)
];
```

## The core operators

```csharp
loot.Where(i => i.Value > 20)                     // filter
loot.Select(i => i.Name)                          // map / project
loot.OrderByDescending(i => i.Value).ThenBy(i => i.Name)
loot.Skip(2).Take(2)                              // paging
loot.Distinct()   loot.DistinctBy(i => i.Kind)
loot.Count(i => i.Kind == "Weapon")               // 3
loot.Sum(i => i.Value)                            // 525
loot.Average(i => i.Value)   loot.Max(i => i.Value)
loot.MaxBy(i => i.Value)                          // the Dragon Fang item itself
loot.Any(i => i.Value > 100)                      // true
loot.All(i => i.Value > 0)                        // true
loot.Select((item, index) => $"{index}: {item.Name}")
```

## Finding one item

| Method | 0 matches | 1 match | 2+ matches |
|---|---|---|---|
| `First(pred)` | throws | item | first item |
| `FirstOrDefault(pred)` | `null` / default | item | first item |
| `Single(pred)` | throws | item | **throws** |
| `SingleOrDefault(pred)` | default | item | **throws** |

Use `Single` when duplicates would be a bug (finding by unique id), and `First` when any match will do.

## Grouping and dictionaries

```csharp
foreach (var group in loot.GroupBy(i => i.Kind))
    Console.WriteLine($"{group.Key}: {group.Count()} items, {group.Sum(i => i.Value)}g");
// Weapon: 3 items, 435g
// Consumable: 2 items, 90g

Dictionary<string, Item> byName = loot.ToDictionary(i => i.Name);
ILookup<string, Item> byKind = loot.ToLookup(i => i.Kind);
var counts = loot.CountBy(i => i.Kind);              // KeyValuePair<string, int>s (.NET 9+)
```

## Flattening and joining

```csharp
List<List<string>> tagsPerPost = [["c#", "linq"], ["c#", "async"]];
var allTags = tagsPerPost.SelectMany(t => t).Distinct();   // c#, linq, async

var pairs = heroes.Join(weapons, h => h.WeaponId, w => w.Id, (h, w) => (h.Name, w.Name));
var zipped = names.Zip(scores);                            // (name, score) tuples
```

## Deferred execution

```csharp
var source = new List<int> { 1, 2, 3 };
var big = source.Where(n => n > 1);   // nothing has run yet: big is a recipe
source.Add(10);
Console.WriteLine(big.Count());       // 3: 2, 3 and 10. The query runs NOW, on the current list.

var snapshot = source.Where(n => n > 1).ToList();   // runs once, stores the results
```

> [!PITFALL]
> Enumerating the same query twice runs it twice (multiple enumeration). That's slow, and wrong if the source changed or reads a file or database. Call `.ToList()` once when you'll reuse the results.

## Query syntax

```csharp
var names = from i in loot
            where i.Kind == "Weapon"
            orderby i.Value descending
            select i.Name;
```

It compiles to the same method calls. Method syntax is more common in modern code.

> [!PYTHON]
> `Where` + `Select` is a list comprehension `[i.name for i in loot if i.value > 20]`, but lazy like a generator expression. `SelectMany` is a nested comprehension; `GroupBy` is like `itertools.groupby` without needing to sort first.
