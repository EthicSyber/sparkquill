---
title: "M16: Collections"
group: "Part 3: Collections and functional C#"
summary: List, Dictionary, HashSet, Queue, Stack, PriorityQueue, sorted and read-only collections, and choosing by complexity.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- `List<T>` in depth: capacity, searching, sorting, removing safely
- `Dictionary<TKey, TValue>`: lookups with `TryGetValue`, counting and grouping patterns, custom comparers
- `HashSet<T>` and set operations
- `Queue<T>`, `Stack<T>` and `PriorityQueue<TElement, TPriority>`
- Sorted, read-only, immutable and frozen collections
- Big-O in plain words, and how to pick the right collection

## Why more than arrays?

Arrays (M8) have a fixed length. Real programs need collections that grow, find things by key, refuse duplicates or hand items out in order. All the ones in this module live in `System.Collections.Generic` (already imported in a new project) and are generic (M15), so they're type-safe and don't box.

## `List<T>`: a growable array

```csharp
List<string> tasks = ["write", "test"];   // collection expression
tasks.Add("ship");
tasks.Insert(0, "plan");
tasks.AddRange(["celebrate", "rest"]);
tasks.Remove("rest");                     // first match; returns bool
tasks.RemoveAt(0);
tasks.RemoveAll(t => t.StartsWith('c'));   // returns how many were removed

Console.WriteLine(tasks.Count);           // 3
Console.WriteLine(tasks[^1]);             // ship (index from the end)
Console.WriteLine(tasks.Contains("test")); // True
Console.WriteLine(tasks.IndexOf("ship"));  // 2
Console.WriteLine(string.Join(", ", tasks[1..])); // test, ship  (a range makes a copy)
```

Searching and sorting:

```csharp
List<int> scores = [72, 95, 58, 88];
scores.Sort();                            // in place: 58, 72, 88, 95
scores.Sort((a, b) => b.CompareTo(a));    // descending
int idx = scores.FindIndex(s => s < 60);  // first failing score
bool anyPerfect = scores.Exists(s => s == 100);
List<int> passed = scores.FindAll(s => s >= 60);
```

> [!PITFALL]
> Never remove from a list inside a `foreach` over that same list: you get `InvalidOperationException: Collection was modified`. Use `RemoveAll(predicate)`, or loop backwards with `for (int i = list.Count - 1; i >= 0; i--)`.

Under the hood a `List<T>` holds an array with spare room (`Capacity`). When it fills up, it allocates one twice as large and copies. If you know the size in advance, `new List<T>(capacity: 10_000)` avoids the copies.

## `Dictionary<TKey, TValue>`: look up by key

```csharp
Dictionary<string, int> stock = new()
{
    ["apple"] = 12,
    ["pear"] = 0,
};
stock["kiwi"] = 5;                         // add or replace
stock.Add("fig", 3);                       // add; throws if the key exists
bool added = stock.TryAdd("fig", 9);       // false, no exception

if (stock.TryGetValue("apple", out int apples))
    Console.WriteLine($"{apples} apples");

int plums = stock.GetValueOrDefault("plum");   // 0
stock.Remove("pear");

foreach (var (fruit, count) in stock)          // deconstruct KeyValuePair
    Console.WriteLine($"{fruit}: {count}");
```

> [!PITFALL]
> `stock["plum"]` throws `KeyNotFoundException` if the key is missing. Use `TryGetValue` when absence is normal. And checking `ContainsKey` then indexing does **two** lookups where `TryGetValue` does one.

### Counting and grouping patterns

```csharp
string[] words = "the cat and the hat and the bat".Split(' ');

var counts = new Dictionary<string, int>();
foreach (var w in words)
    counts[w] = counts.GetValueOrDefault(w) + 1;      // the counting idiom

var byLength = new Dictionary<int, List<string>>();
foreach (var w in words)
{
    if (!byLength.TryGetValue(w.Length, out var list))
        byLength[w.Length] = list = [];
    list.Add(w);
}
```

(M18 shows LINQ's `CountBy` and `GroupBy`, which do this in one line.)

### Keys and comparers

A key must not change while it's in a dictionary, and must have sensible `Equals` and `GetHashCode` (records and strings do). To make string keys case-insensitive, pass a comparer:

```csharp
var users = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
{
    ["Ada"] = "admin",
};
Console.WriteLine(users["ADA"]);               // admin
```

> [!PYTHON]
> `Dictionary` is Python's `dict`, `HashSet` is `set`, `List` is `list`, and `Queue`/`Stack` are what you'd do with `collections.deque`. One difference: C# dictionaries don't promise to keep insertion order. Use `SortedDictionary` or `OrderedDictionary<TKey, TValue>` (.NET 9+) when order matters.

## `HashSet<T>`: unique items, fast membership

```csharp
HashSet<string> tags = ["csharp", "dotnet"];
tags.Add("csharp");                        // false: already there
Console.WriteLine(tags.Contains("dotnet")); // True, and fast however big the set is

HashSet<int> a = [1, 2, 3], b = [2, 3, 4];
var both = new HashSet<int>(a); both.IntersectWith(b);        // {2, 3}
var either = new HashSet<int>(a); either.UnionWith(b);        // {1, 2, 3, 4}
var onlyA = new HashSet<int>(a); onlyA.ExceptWith(b);         // {1}
Console.WriteLine(a.IsSubsetOf(either));                      // True
```

The `...With` methods change the set they're called on, which is why we copy first. Turning a big list into a set before many `Contains` checks can make code hundreds of times faster.

## Queues, stacks and priority queues

```csharp
var line = new Queue<string>();            // first in, first out
line.Enqueue("Ada"); line.Enqueue("Ken");
Console.WriteLine(line.Dequeue());         // Ada
Console.WriteLine(line.Peek());            // Ken (still in the queue)

var undo = new Stack<string>();            // last in, first out
undo.Push("type 'a'"); undo.Push("bold");
Console.WriteLine(undo.Pop());             // bold

var triage = new PriorityQueue<string, int>();  // lowest priority value first
triage.Enqueue("printer jam", 3);
triage.Enqueue("server down", 1);
triage.Enqueue("password reset", 2);
while (triage.TryDequeue(out var job, out var priority))
    Console.WriteLine($"P{priority}: {job}");   // server down, password reset, printer jam
```

`TryDequeue`/`TryPop`/`TryPeek` return `false` instead of throwing when empty.

## Sorted, read-only, immutable and frozen

| Type | Use it when |
|---|---|
| `SortedDictionary<K,V>` / `SortedSet<T>` | you need keys kept in order as you add and remove |
| `SortedList<K,V>` | sorted, mostly read, less memory |
| `LinkedList<T>` | many inserts/removes in the middle (rarely the right choice) |
| `IReadOnlyList<T>` / `IReadOnlyDictionary<K,V>` | you hand a collection out and callers mustn't change it |
| `ImmutableList<T>` … (`System.Collections.Immutable`) | every "change" returns a new collection; safe to share between threads |
| `FrozenDictionary<K,V>` / `FrozenSet<T>` (`System.Collections.Frozen`) | built once at startup, then read millions of times as fast as possible |

Exposing a read-only view:

```csharp
public sealed class Course
{
    private readonly List<string> _students = [];
    public IReadOnlyList<string> Students => _students;   // callers can read, not Add
    public void Enrol(string name) => _students.Add(name);
}
```

## Big-O: how cost grows

Big-O describes how the work grows as the collection gets bigger:

| Notation | Means | Example |
|---|---|---|
| O(1) | constant: the same however big | `dict[key]`, `set.Contains`, `list[i]`, `list.Add` |
| O(log n) | grows very slowly | `SortedDictionary` lookups, binary search, `PriorityQueue` |
| O(n) | proportional to size | `list.Contains`, `list.Remove(item)`, `list.Insert(0, x)` |
| O(n log n) | sorting | `list.Sort()` |
| O(n²) | a loop inside a loop | `list.Contains` inside a `foreach` over another list |

### Which collection?

| You need to… | Use |
|---|---|
| keep items in order, access by position | `List<T>` |
| find a value by a key | `Dictionary<K,V>` |
| ask "have I seen this?" or remove duplicates | `HashSet<T>` |
| process in arrival order | `Queue<T>` |
| undo / go back / walk a tree depth-first | `Stack<T>` |
| always take the most urgent next | `PriorityQueue<T,P>` |
| keep keys sorted | `SortedDictionary<K,V>` / `SortedSet<T>` |
| return data callers shouldn't modify | `IReadOnlyList<T>` / `IReadOnlyDictionary<K,V>` |

> [!HINT]
> If you're writing `list.Contains(x)` or `list.Find(x => x.Id == id)` inside a loop, that's the moment to reach for a `HashSet` or a `Dictionary`.

## Practice

**1.** Given `string[] log = ["ada", "ken", "ada", "lin", "ken", "ada"]`, print each user with their number of logins, most first.

:::solution
```csharp
string[] log = ["ada", "ken", "ada", "lin", "ken", "ada"];
var counts = new Dictionary<string, int>();
foreach (var user in log) counts[user] = counts.GetValueOrDefault(user) + 1;

var ordered = new List<KeyValuePair<string, int>>(counts);
ordered.Sort((x, y) => y.Value.CompareTo(x.Value));
foreach (var (user, n) in ordered) Console.WriteLine($"{user}: {n}");
```
:::

**2.** Use a `Stack<char>` to check whether brackets in a string like `"(a[b]{c})"` are balanced.

:::solution
```csharp
static bool Balanced(string text)
{
    var open = new Stack<char>();
    foreach (char c in text)
    {
        if (c is '(' or '[' or '{') open.Push(c);
        else if (c is ')' or ']' or '}')
        {
            char expected = c switch { ')' => '(', ']' => '[', _ => '{' };
            if (!open.TryPop(out char top) || top != expected) return false;
        }
    }
    return open.Count == 0;
}

Console.WriteLine(Balanced("(a[b]{c})"));  // True
Console.WriteLine(Balanced("(a[b)]"));     // False
```
:::

**3.** Two lists of 100,000 email addresses: which are in both? Why is `listA.Where(e => listB.Contains(e))` slow, and what's faster?

:::answer
`listB.Contains` scans the list, O(n), and it runs once per item of `listA`, so the whole thing is O(n²): ten billion comparisons. Put `listB` into a `HashSet<string>` first (O(n)), then each `Contains` is O(1): `new HashSet<string>(listA)` with `IntersectWith(listB)` does it in a fraction of a second.
:::

## Project: Library system

> [!PROJECT]
> Build a console library system:
> 1. Books are stored in a `Dictionary<string, Book>` keyed by ISBN, and members in a `Dictionary<int, Member>`.
> 2. `Borrow(isbn, memberId)` lends the book if it's free; otherwise the member joins that book's **waitlist**, a `Queue<int>` per ISBN (no duplicates in the queue).
> 3. `Return(isbn)` frees the book and lends it straight to the next member on the waitlist, if any.
> 4. Every loan is recorded in a history; use `HashSet<int>`s to answer "which members have borrowed both *Dune* and *Neuromancer*?" and "which members have never borrowed anything?".
> 5. Print the most-borrowed books using a `PriorityQueue` (top 3).
> 6. Unknown ISBNs or members give a clear message, never an exception.

:::hint
Keep `Dictionary<string, int> _onLoanTo` (ISBN → member id) for current loans, `Dictionary<string, Queue<int>> _waitlists`, and `Dictionary<string, HashSet<int>> _borrowers` (ISBN → every member who ever borrowed it). Then "both" is an `IntersectWith` of two of those sets.
:::

:::hint
For "top 3 most borrowed", enqueue each ISBN with priority `-count` (lowest value comes out first), or use `PriorityQueue` with a reversed comparer: `Comparer<int>.Create((a, b) => b.CompareTo(a))`.
:::

:::solution Project solution
```csharp
var lib = new Library();
lib.AddBook(new Book("978-0441013593", "Dune"));
lib.AddBook(new Book("978-0441569595", "Neuromancer"));
lib.AddBook(new Book("978-0547928227", "The Hobbit"));
foreach (var (id, name) in new[] { (1, "Ada"), (2, "Ken"), (3, "Lin"), (4, "Sam") })
    lib.AddMember(new Member(id, name));

Console.WriteLine(lib.Borrow("978-0441013593", 1));   // Ada gets Dune
Console.WriteLine(lib.Borrow("978-0441013593", 2));   // Ken waits
Console.WriteLine(lib.Borrow("978-0441013593", 2));   // already waiting
Console.WriteLine(lib.Borrow("978-0441569595", 1));   // Ada gets Neuromancer
Console.WriteLine(lib.Return("978-0441013593"));      // Dune goes to Ken
Console.WriteLine(lib.Return("978-0441569595"));
Console.WriteLine(lib.Borrow("978-0441569595", 2));   // Ken gets Neuromancer
Console.WriteLine(lib.Borrow("978-0547928227", 3));
Console.WriteLine(lib.Borrow("000", 1));
Console.WriteLine(lib.Borrow("978-0547928227", 99));

Console.WriteLine($"\nBorrowed both Dune and Neuromancer: {string.Join(", ", lib.BorrowedBoth("978-0441013593", "978-0441569595"))}");
Console.WriteLine($"Never borrowed: {string.Join(", ", lib.NeverBorrowed())}");
Console.WriteLine("Most borrowed:");
foreach (var (title, count) in lib.MostBorrowed(3))
    Console.WriteLine($"  {title,-12} {count}");
```

```csharp
public sealed record Book(string Isbn, string Title);
public sealed record Member(int Id, string Name);

public sealed class Library
{
    private readonly Dictionary<string, Book> _books = [];
    private readonly Dictionary<int, Member> _members = [];
    private readonly Dictionary<string, int> _onLoanTo = [];
    private readonly Dictionary<string, Queue<int>> _waitlists = [];
    private readonly Dictionary<string, HashSet<int>> _borrowers = [];
    private readonly Dictionary<string, int> _loanCounts = [];

    public void AddBook(Book book) => _books.Add(book.Isbn, book);
    public void AddMember(Member member) => _members.Add(member.Id, member);

    public string Borrow(string isbn, int memberId)
    {
        if (!_books.TryGetValue(isbn, out var book)) return $"No book with ISBN {isbn}.";
        if (!_members.TryGetValue(memberId, out var member)) return $"No member #{memberId}.";

        if (!_onLoanTo.ContainsKey(isbn))
        {
            Lend(isbn, memberId);
            return $"{member.Name} borrowed {book.Title}.";
        }
        if (_onLoanTo[isbn] == memberId) return $"{member.Name} already has {book.Title}.";

        if (!_waitlists.TryGetValue(isbn, out var queue))
            _waitlists[isbn] = queue = new Queue<int>();
        if (queue.Contains(memberId)) return $"{member.Name} is already waiting for {book.Title}.";
        queue.Enqueue(memberId);
        return $"{book.Title} is out; {member.Name} is #{queue.Count} on the waitlist.";
    }

    public string Return(string isbn)
    {
        if (!_books.TryGetValue(isbn, out var book)) return $"No book with ISBN {isbn}.";
        if (!_onLoanTo.Remove(isbn)) return $"{book.Title} wasn't on loan.";

        if (_waitlists.TryGetValue(isbn, out var queue) && queue.TryDequeue(out int next))
        {
            Lend(isbn, next);
            return $"{book.Title} returned and lent to {_members[next].Name} from the waitlist.";
        }
        return $"{book.Title} returned.";
    }

    public IEnumerable<string> BorrowedBoth(string isbnA, string isbnB)
    {
        var both = new HashSet<int>(_borrowers.GetValueOrDefault(isbnA) ?? []);
        both.IntersectWith(_borrowers.GetValueOrDefault(isbnB) ?? []);
        foreach (int id in both) yield return _members[id].Name;
    }

    public IEnumerable<string> NeverBorrowed()
    {
        var everyone = new HashSet<int>(_members.Keys);
        foreach (var set in _borrowers.Values) everyone.ExceptWith(set);
        foreach (int id in everyone) yield return _members[id].Name;
    }

    public IEnumerable<(string Title, int Count)> MostBorrowed(int top)
    {
        var queue = new PriorityQueue<string, int>(Comparer<int>.Create((a, b) => b.CompareTo(a)));
        foreach (var (isbn, count) in _loanCounts) queue.Enqueue(isbn, count);
        for (int i = 0; i < top && queue.TryDequeue(out var isbn, out int count); i++)
            yield return (_books[isbn].Title, count);
    }

    private void Lend(string isbn, int memberId)
    {
        _onLoanTo[isbn] = memberId;
        if (!_borrowers.TryGetValue(isbn, out var set)) _borrowers[isbn] = set = [];
        set.Add(memberId);
        _loanCounts[isbn] = _loanCounts.GetValueOrDefault(isbn) + 1;
    }
}
```

Output:

```text
Ada borrowed Dune.
Dune is out; Ken is #1 on the waitlist.
Ken is already waiting for Dune.
Ada borrowed Neuromancer.
Dune returned and lent to Ken from the waitlist.
Neuromancer returned.
Ken borrowed Neuromancer.
Lin borrowed The Hobbit.
No book with ISBN 000.
No member #99.

Borrowed both Dune and Neuromancer: Ada, Ken
Never borrowed: Sam
Most borrowed:
  Dune         2
  Neuromancer  2
  The Hobbit   1
```
:::

> [!CHALLENGE]
> Add due dates and a `SortedDictionary<DateOnly, List<string>>` of loans by due date, so "what's due this week?" walks the dictionary in order and stops early.

## Quick reference

| Collection | Add | Remove | Look up | Order |
|---|---|---|---|---|
| `List<T>` | `Add`, `Insert` | `Remove`, `RemoveAt`, `RemoveAll` | `[i]`, `Find`, `IndexOf` | insertion |
| `Dictionary<K,V>` | `[k] = v`, `Add`, `TryAdd` | `Remove` | `TryGetValue`, `GetValueOrDefault` | none promised |
| `HashSet<T>` | `Add` | `Remove` | `Contains` | none |
| `Queue<T>` | `Enqueue` | `Dequeue`, `TryDequeue` | `Peek` | FIFO |
| `Stack<T>` | `Push` | `Pop`, `TryPop` | `Peek` | LIFO |
| `PriorityQueue<T,P>` | `Enqueue(item, p)` | `Dequeue`, `TryDequeue` | `Peek` | lowest priority first |
| `SortedDictionary<K,V>` | `[k] = v` | `Remove` | `TryGetValue` | by key |

## Self-check

**Q1.** Why is `TryGetValue` better than `ContainsKey` followed by the indexer?

:::answer
It does one hash lookup instead of two, and it can't throw `KeyNotFoundException` if the key disappears in between (for example, when another part of the code removes it).
:::

**Q2.** You need to process support tickets so that the most urgent always comes next. Which collection?

:::answer
`PriorityQueue<Ticket, int>`, with the urgency as the priority (lower value first, or pass a reversed comparer).
:::

**Q3.** What's the cost of `list.Insert(0, x)` on a list of a million items, and why?

:::answer
O(n): every existing item must shift one place to make room at the front. If you add to the front often, use a `Queue`, a `LinkedList`, or add to the end and reverse your thinking.
:::
