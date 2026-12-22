---
title: "L14: Iterators"
group: "Arc 3: Collections & LINQ"
summary: IEnumerable<T> and yield return: a dungeon generator.
labs: [pocket-quest-collections]
---
## Why

You beat the Skeleton King, and the game ends. It would be nice to go on: stairs behind the throne, and rooms below that get worse and worse until you run or fall.

How many rooms should you make? You don't know. A list needs an answer, and any number is either too few or a waste. What you want is something that makes the **next** room when you ask for it, and never runs out.

A method with `yield return` does that. It's called an **iterator**.

## Pseudocode

- `Depths.Rooms(random)` gives rooms for ever: goblins first, then skeletons too, more elites the deeper you go, and a fire on every fourth level.
- After the throne room, `foreach` over the depths until the hero runs or falls. Count the rooms cleared.
- `Inventory<T>` becomes something you can `foreach` over and query directly.
- `Dungeon` gets an iterator for the rooms next to a place.

## Walkthrough

This lesson starts from the end of L13.

### Step 1: `Depths.cs`

```csharp
namespace PocketQuest;

// Below the caves, the rooms never end.
public static class Depths
{
    public static IEnumerable<Room> Rooms(Random random)
    {
        ArgumentNullException.ThrowIfNull(random);    // checked at once: this method has no yield
        return Generate(random);
    }

    // meaning: yield return = hand over one value and pause here. The next time someone asks for
    // a value, carry on from this exact spot, with every variable as it was.
    private static IEnumerable<Room> Generate(Random random)
    {
        for (int depth = 1; ; depth++)                // no end condition: it really never ends
        {
            if (depth % 4 == 0)
            {
                yield return new Room($"Depth {depth}: a landing with a fire", hasFire: true);
                continue;
            }
            EnemyKind kind = depth < 4 || random.Chance(0.5) ? EnemyKind.Goblin : EnemyKind.Skeleton;
            bool elite = random.Chance(depth * 0.03);  // the deeper, the worse
            yield return new Room($"Depth {depth}", Enemy.Spawn(kind, elite));
        }
    }
}
```

Look at the `for`: it has no condition in the middle. In an ordinary method that would hang the game. Here it's fine, because the method stops at each `yield return` and only goes on when it's asked.

### Step 2: `Program.cs`, down the stairs

When the exit's guard is beaten:

```csharp
if (room.IsExit)
{
    ending = "The way out is open. You win!";
    Console.Write("Behind the throne, stairs lead down. Follow them? (y/n) > ");
    if (Console.ReadLine()?.Trim().ToLowerInvariant() == "y") Descend();
    break;
}
```

And next to the other methods:

```csharp
// Down and down, until the hero runs or falls.
void Descend()
{
    int cleared = 0;
    foreach (Room room in Depths.Rooms(Random.Shared))
    {
        Console.WriteLine($"\n{room.Name}.");
        if (room.TryRest(hero)) Console.WriteLine("You rest until you're well.");
        if (room.Enemy is Enemy enemy)
        {
            enemy.Died += () => CollectReward(room, enemy);
            if (Battle.Fight(hero, enemy) != Outcome.Won) break;
            TakeAll(hero, room);
        }
        cleared++;
    }
    ending += $" You cleared {"room".Counted(cleared)} of the depths.";
}
```

It's an ordinary `foreach` over something endless. `break` is the way out.

### Step 3: `Inventory.cs`, let `foreach` in

Until now you've read an inventory through `Items`. If `Inventory<T>` is an `IEnumerable<T>` itself, `foreach` and all of LINQ work on it directly. Add `using System.Collections;` at the top, then:

```csharp
public sealed class Inventory<T> : IEnumerable<T> where T : IItem
```

and in place of `Items`:

```csharp
// meaning: GetEnumerator = what foreach and LINQ ask for. We already have a list that can
// do it, so pass the question on.
public IEnumerator<T> GetEnumerator() => _items.GetEnumerator();

// An older version of the same interface, from before generics, also has to be there.
IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
```

`Report.ShowThings` gets shorter:

```csharp
IEnumerable<IItem> things = hero.Bag
    .Concat<IItem>(hero.Weapons)
    .OrderByDescending(item => item.Value)
    .ThenBy(item => item.Name);
```

### Step 4: `Dungeon.cs`, a small iterator

```csharp
// The rooms next to a place, one at a time.
private IEnumerable<(int X, int Y)> ExitsFrom((int X, int Y) place)
{
    foreach (Direction direction in Enum.GetValues<Direction>())
    {
        (int X, int Y) next = Neighbour(place, direction);
        if (_rooms.ContainsKey(next)) yield return next;
    }
}
```

`Draw` can use it, and no longer has to throw away the solid rock:

```csharp
HashSet<(int X, int Y)> known = _visited
    .SelectMany(ExitsFrom)
    .Concat(_visited)
    .ToHashSet();
```

Win the game, and take the stairs:

```text
Behind the throne, stairs lead down. Follow them? (y/n) > y

Depth 1.
[g] Goblin (17/17 HP) is here!

[#######---] Ari: 26/40 HP, Silver Blade
[##########] [g] Goblin (17/17 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Goblin for 18.
Victory! +94g
You take the Potion.
```

```text
The way out is open. You win! You cleared 18 rooms of the depths.
Ari: 15/40 HP, Silver Blade, 2169g
Skeleton  6 beaten, 1384g
Goblin    10 beaten, 777g
Slime     1 beaten, 8g
Best prize: 298g from an elite Skeleton
You saw 10 of 13 rooms.
```

### Step 5: The lab (a scratch `Program.cs`)

```csharp
using PocketQuest;

// Watch when an iterator's code runs.
static IEnumerable<int> Countdown(int from)
{
    Console.WriteLine("  (starting)");
    try
    {
        for (int n = from; n > 0; n--)
        {
            Console.WriteLine($"  (about to give {n})");
            yield return n;
        }
        Console.WriteLine("  (ran out)");
    }
    finally
    {
        Console.WriteLine("  (cleaning up)");
    }
}

Console.WriteLine("Calling it");
IEnumerable<int> numbers = Countdown(3);
Console.WriteLine("Looping, and leaving early");
foreach (int n in numbers)
{
    Console.WriteLine($"got {n}");
    if (n == 2) break;
}

// What foreach does for you.
Console.WriteLine("By hand");
using (IEnumerator<int> e = Countdown(1).GetEnumerator())
{
    while (e.MoveNext())
        Console.WriteLine($"got {e.Current}");
}

// Endless is fine, as long as you only take what you need.
foreach (Room room in Depths.Rooms(new Random(7)).Take(4))
    Console.WriteLine(room.Enemy is null ? room.Name : $"{room.Name}: {room.Enemy}");
Console.WriteLine(Depths.Rooms(Random.Shared).First(room => room.HasFire).Name);

// Every loop starts again, and random rooms come out different.
IEnumerable<Room> rooms = Depths.Rooms(Random.Shared);
Console.WriteLine($"Same first room twice? {ReferenceEquals(rooms.First(), rooms.First())}");

// A check inside an iterator is late.
static IEnumerable<int> Late(int count)
{
    ArgumentOutOfRangeException.ThrowIfNegative(count);
    for (int i = 0; i < count; i++) yield return i;
}
IEnumerable<int> wrong = Late(-1);
Console.WriteLine("Late(-1) didn't complain");
Try(() => wrong.Count());
Try(() => Depths.Rooms(null!));

static void Try(Action action)
{
    try { action(); }
    catch (ArgumentException ex) { Console.WriteLine($"{ex.GetType().Name}: {ex.Message.Split('\n')[0]}"); }
}
```

```text
Calling it
Looping, and leaving early
  (starting)
  (about to give 3)
got 3
  (about to give 2)
got 2
  (cleaning up)
By hand
  (starting)
  (about to give 1)
got 1
  (ran out)
  (cleaning up)
Depth 1: [g] Goblin (17/17 HP)
Depth 2: [g] Goblin (17/17 HP)
Depth 3: [g] Goblin (17/17 HP)
Depth 4: a landing with a fire
Depth 4: a landing with a fire
Same first room twice? False
Late(-1) didn't complain
ArgumentOutOfRangeException: count ('-1') must be a non-negative value. (Parameter 'count')
ArgumentNullException: Value cannot be null. (Parameter 'random')
```

## How it works

### Pausing in the middle

Calling an iterator **doesn't run it**. In the lab, "Calling it" is followed by "Looping", with nothing in between. You get an object that's ready to start.

Each time round the `foreach`, the code runs from where it stopped to the next `yield return`:

| The loop | The iterator |
|---|---|
| asks for the first value | starts, prints "starting", gives 3, pauses |
| prints "got 3", asks again | carries on after the `yield return`, gives 2, pauses |
| prints "got 2", leaves with `break` | runs its `finally`: "cleaning up" |

The variable `n` keeps its value between visits. The compiler does this by turning your method into a small class, with the variables as fields and a note of where it stopped.

This is why LINQ waits, too (L12). `Where` is a `foreach` with a `yield return` inside.

### What `foreach` does

The lab's "By hand" part is what the compiler writes for a `foreach`:

1. Call `GetEnumerator()` on the collection. You get an **enumerator**: something that remembers one position.
2. Call `MoveNext()`. It returns `false` when there's nothing left.
3. Read `Current`.
4. Go back to 2. At the end, however you leave, `Dispose` it. That's what runs the `finally`.

`IEnumerable<T>` is the interface that promises `GetEnumerator`. Lists, arrays, sets, queries, iterators, and now your `Inventory<T>` all keep that promise, so one `foreach` works for all of them.

### Three traps

> [!PITFALL]
> **Checks come late.** In the lab, `Late(-1)` was wrong, and nothing happened until something looped over it. That could be far away, in another file. `Depths.Rooms(null!)` complains at once, because `Rooms` has no `yield`: it does the check, then calls the iterator. Do the same for any public iterator that checks its arguments.

> [!PITFALL]
> **Each loop starts again.** An iterator's result isn't a list. Loop over `Depths.Rooms(...)` twice and you get two different dungeons. That's why the lab says `Same first room twice? False`. If you need the same ones again, keep them: `.Take(10).ToList()`.

> [!PITFALL]
> **Some methods never come back.** `Count`, `ToList`, `OrderBy`, `Max` and `Last` need to see everything, so on an endless sequence they run until memory is full or you stop the program. `First`, `Take`, `Any`, `Where` and `Select` are fine.

### When to write one

- The values are made or read one at a time, and there may be a lot of them: rooms, lines of a big file, pages from a website.
- Whoever asks may stop early.
- Going through a structure is fiddly, and you want to write it once (`ExitsFrom`).

For a small, fixed set of results, return a list. It's simpler, and it can be used twice.

> [!INTERVIEW]
> "What does `yield return` do?" It makes the method an iterator: the caller gets an `IEnumerable<T>`, and the method's code runs in pieces, pausing at each `yield return` until the next value is wanted. Benefits: nothing is made that isn't used, and memory stays small. The trap to mention: argument checks don't run until someone starts looping.

> [!CHALLENGE]
> 1. Write an extension on `IEnumerable<T>`, `Until(isLast)`, that gives items up to **and including** the first one that matches. LINQ's `TakeWhile` stops *before* it.
> 2. Write `Dungeon.Nearest()`: every room, nearest first, with the number of steps to each. How far is the throne room from the start?
> 3. Think about it: could `Depths.Rooms` return a `List<Room>`? What would have to change?

> [!CHECK]
> - What happens when you *call* a method that has `yield return` in it?
> - Name the two members of an enumerator that `foreach` uses for each item.
> - Why does `Depths.Rooms(null!)` fail at once, when `Late(-1)` doesn't?
> - Is `Depths.Rooms(Random.Shared).Count()` a good idea?

## Solution: until, and the nearest rooms

Try the challenge before reading this.

**1.** `SequenceExtensions.cs`:

```csharp
namespace PocketQuest;

public static class SequenceExtensions
{
    extension<T>(IEnumerable<T> source)
    {
        // Items up to AND including the first one that matches.
        public IEnumerable<T> Until(Func<T, bool> isLast)
        {
            foreach (T item in source)
            {
                yield return item;
                if (isLast(item)) yield break;
            }
        }
    }
}
```

`yield break` ends the sequence. Here are the depths, down to the first fire:

```text
Depth 1
Depth 2
Depth 3
Depth 4: a landing with a fire
```

**2.** In `Dungeon.cs`:

```csharp
// Every room you can reach from here, nearest first, with how many steps away it is.
public IEnumerable<(Room Room, int Steps)> Nearest()
{
    HashSet<(int X, int Y)> seen = [Position];
    Queue<((int X, int Y) Place, int Steps)> waiting = new([(Position, 0)]);
    while (waiting.TryDequeue(out var next))
    {
        yield return (_rooms[next.Place], next.Steps);
        foreach (var exit in ExitsFrom(next.Place))
            if (seen.Add(exit)) waiting.Enqueue((exit, next.Steps + 1));
    }
}
```

A `Queue` holds the rooms still to look at. The first in is the first out, so everything one step away comes before anything two steps away. This is called a **breadth-first search**. `seen` makes sure no room is queued twice.

```text
An old camp: 4 steps
The throne room: 7 steps
```

Because it's an iterator, `dungeon.Nearest().First(found => found.Room.HasFire)` stops searching at the nearest fire.

**3.** You'd have to say how many rooms, and all of them would be made before the first fight, including the ones nobody reaches.

## Checkpoint

L14 done: endless depths made one room at a time, an inventory you can `foreach` over, and Arc 3 is finished. Practise it in the lab [Pocket Quest: collections and LINQ](/labs/pocket-quest-collections). Next: **L15, Errors**, where things go wrong on purpose, and the game copes.
