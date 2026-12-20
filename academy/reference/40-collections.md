---
title: Collections
group: Collections and LINQ
summary: Arrays, List, Dictionary, HashSet, Queue, Stack, collection expressions and choosing the right one.
---
## Choosing

| Need | Use | Lookup cost |
|---|---|---|
| ordered items, index access, add at end | `List<T>` | by index O(1), search O(n) |
| fixed size, fastest index access | `T[]` (array) | O(1) |
| look up a value by key | `Dictionary<TKey, TValue>` | O(1) average |
| unique items, fast "contains?" | `HashSet<T>` | O(1) average |
| first in, first out | `Queue<T>` | — |
| last in, first out (undo) | `Stack<T>` | — |
| always sorted by key | `SortedDictionary` / `SortedSet` | O(log n) |
| priority order | `PriorityQueue<TElement, TPriority>` | O(log n) |
| read-only view to hand out | `IReadOnlyList<T>` / `IReadOnlyDictionary<K,V>` | — |

## Collection expressions (C# 12+)

```csharp
int[] a = [1, 2, 3];
List<string> names = ["Ari", "Bo"];
HashSet<char> vowels = ['a', 'e', 'i', 'o', 'u'];
int[] both = [..a, 4, 5];          // spread
List<int> empty = [];
```

## List<T>

```csharp
var bag = new List<string> { "potion" };
bag.Add("sword");
bag.Insert(0, "map");
bag.Remove("potion");              // first match; returns bool
bag.RemoveAt(0);
bag.RemoveAll(i => i.StartsWith('s'));
bool has = bag.Contains("map");
int at = bag.IndexOf("map");       // -1 if missing
bag.Sort();
int n = bag.Count;                 // Count for lists, Length for arrays
```

## Dictionary<TKey, TValue>

```csharp
var gold = new Dictionary<string, int> { ["Ari"] = 20 };
gold["Bo"] = 5;                          // add or overwrite
gold.Add("Cy", 1);                       // throws if "Cy" already exists
gold.TryAdd("Cy", 9);                    // false, no exception

// int x = gold["Zed"];                   ❌ KeyNotFoundException
if (gold.TryGetValue("Zed", out int z)) { }
int safe = gold.GetValueOrDefault("Zed");          // 0

gold["Ari"] = gold.GetValueOrDefault("Ari") + 10;  // increment-or-create

foreach (var (name, amount) in gold) Console.WriteLine($"{name}: {amount}");

var users = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);  // case-insensitive keys
```

## HashSet<T>

```csharp
var seen = new HashSet<string>();
seen.Add("room1");                 // returns false if it was already there
var a = new HashSet<int> { 1, 2, 3 };
a.IntersectWith([2, 3, 4]);        // a = {2, 3}
a.UnionWith([9]);                  // a = {2, 3, 9}
a.ExceptWith([2]);                 // a = {3, 9}
```

## Queue and Stack

```csharp
var q = new Queue<int>([1, 2]); q.Enqueue(3); int first = q.Dequeue();   // 1
var s = new Stack<int>();       s.Push(1);    int top = s.Pop();         // 1
if (q.TryPeek(out int next)) { }
```

> [!PYTHON]
> `List<T>` = `list`, `Dictionary` = `dict`, `HashSet` = `set`, `Queue` = `collections.deque` used FIFO, `Stack` = a list with `append`/`pop`. The differences: one element type per collection, and a missing key **throws** unless you use `TryGetValue` (like `dict.get`).

> [!PITFALL]
> Dictionary keys and HashSet items rely on `Equals` and `GetHashCode`. Records and strings work out of the box. A plain class key compares by **reference**, so two "equal" objects are different keys. Never change a key's data after adding it.
