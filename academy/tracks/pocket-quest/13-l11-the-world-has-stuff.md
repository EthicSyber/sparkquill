---
title: "L11: The world has stuff"
group: "Arc 3: Collections & LINQ"
summary: List<T>, Dictionary<K,V>, HashSet<T> and collection expressions.
---
## Why

So far the game is a queue of monsters. It's time for a place: caves with rooms, passages, a camp to rest at, weapons to find, and a Skeleton King guarding the way out.

That needs three different questions answered, over and over:

- *What's lying in this room?* Things in order, and they come and go.
- *Which room is at (2, 1)?* Find something by its position.
- *Have I been here?* Yes or no.

C# has a collection for each. Choosing the right one makes the code short and fast. Choosing the wrong one means searching through lists by hand.

## Pseudocode

- A `Room` has a name, perhaps an enemy, a crate or a fire, and a `List<IItem>` on the floor.
- A `Dungeon` has a `Dictionary` from position to room, and a `HashSet` of visited positions.
- `TryMove(direction)` moves if there's a room that way. `Draw()` shows the map so far.
- The map is written as text, one character per room, and turned into rooms at the start.
- The main loop: show the room, fight if you must, then go, take, smash, use, or quit.

## Walkthrough

This lesson starts from the end of L10. `Program.cs` changes completely, so keep a copy of the old one.

### Step 1: move the battle out

The battle loop and the menus are still good, but they're stuck inside `Program.cs`. Move them into two static classes, so any room can use them. This is mostly cutting and pasting.

`Battle.cs`:

```csharp
namespace PocketQuest;

public enum Outcome { Won, Fled, Died }

// The battle loop from Program.cs, moved here so it can be used from any room.
public static class Battle
{
    public static Outcome Fight(Hero hero, Enemy enemy)
    {
        Console.WriteLine($"{enemy.Describe()} is here!");
        while (true)
        {
            foreach (string message in hero.Effects.Tick(hero))
                Console.WriteLine(message);
            if (!hero.IsAlive) return Outcome.Died;

            Console.WriteLine($"\n{hero.HpBar} {hero.Describe()}");
            Console.WriteLine($"{enemy.HpBar} {enemy.Describe()}");
            Console.Write("1) Attack  2) Bag  3) Weapons  4) Run > ");
            switch (Console.ReadLine())
            {
                case "1":
                    Console.WriteLine($"You hit the {enemy.Kind} for {hero.Strike(enemy)}.");
                    if (!enemy.IsAlive) return Outcome.Won;
                    break;
                case "2":
                    if (!Menus.UseFromBag(hero)) continue;   // nothing used: the enemy doesn't get a turn
                    break;
                case "3":
                    if (!Menus.ChangeWeapon(hero)) continue;
                    break;
                case "4" or null:
                    Console.WriteLine("You run back the way you came!");
                    return Outcome.Fled;
                default:
                    Console.WriteLine("Type a number from 1 to 4.");
                    continue;
            }

            int hit = enemy.RollAttack();
            hero.TakeDamage(hit);
            Console.WriteLine($"The {enemy.Kind} hits you for {hit}.");
            if (enemy.RollEffect() is StatusEffect effect)
            {
                hero.Effects.Add(effect);
                Console.WriteLine($"{effect.Name}! {effect.DamagePerTurn} damage a turn for {"turn".Counted(effect.TurnsLeft)}.");
            }
        }
    }
}
```

It gives back an `Outcome` and leaves the rest to the caller. The gold and loot now belong to the room.

`Menus.cs` gets `Pick`, `UseFromBag` and `ChangeWeapon` from the bottom of `Program.cs`, and a `SmashCrate` that no longer asks first:

```csharp
namespace PocketQuest;

// Menus and actions, moved here from the bottom of Program.cs.
public static class Menus
{
    // Lists any inventory and asks for one item. Returns its index, or -1 if the player cancels.
    // meaning: a generic method. The compiler works out T from the argument.
    private static int Pick<T>(string title, Inventory<T> items) where T : IItem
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

    public static bool UseFromBag(Hero hero)
    {
        int index = Pick("Bag", hero.Bag);
        if (index < 0) return false;
        Console.WriteLine(hero.Bag.TakeAt(index).Use(hero));
        return true;
    }

    public static bool ChangeWeapon(Hero hero)
    {
        int index = Pick("Weapon pack", hero.Weapons);
        if (index < 0) return false;
        hero.EquipFromPack(index);
        Console.WriteLine($"You ready the {hero.EquippedWeapon?.Name}.");
        return true;
    }

    public static void SmashCrate(Hero hero, Crate crate)
    {
        while (!crate.IsBroken)
        {
            int dealt = hero.Strike(crate);
            Console.WriteLine($"You hit it for {dealt}. Now it's {crate.Describe()}.");
        }
        hero.AddGold(crate.Gold);
        Console.WriteLine($"+{crate.Gold}g from the crate!");
    }
}
```

### Step 2: `Hero.cs`, carry anything

Rooms hold any `IItem`, so the hero needs one method that finds the right place for it. This replaces `PickUp`:

```csharp
// Finds the right place for any item. Returns false if there's no room for it.
public bool TryCarry(IItem item)
{
    ArgumentNullException.ThrowIfNull(item);
    switch (item)
    {
        case Weapon weapon when EquippedWeapon is null:
            EquippedWeapon = weapon;
            return true;
        case Weapon weapon:
            return Weapons.TryAdd(weapon);
        case IUsable usable:
            return Bag.TryAdd(usable);
        default:
            return false;
    }
}
```

### Step 3: `Direction.cs`

```csharp
namespace PocketQuest;

public enum Direction { North, East, South, West }

public static class DirectionExtensions
{
    extension(Direction direction)
    {
        // How far one step moves you. North is up the map, so Y gets smaller.
        public (int X, int Y) Step => direction switch
        {
            Direction.North => (0, -1),
            Direction.East  => (1, 0),
            Direction.South => (0, 1),
            Direction.West  => (-1, 0),
            _ => throw new ArgumentOutOfRangeException(nameof(direction))
        };
    }
}
```

`(int X, int Y)` is a **tuple**: two values that travel together, with names, and no class to write. The extension property is last lesson's trick, because an `enum` can't have members of its own.

### Step 4: `Room.cs`

```csharp
namespace PocketQuest;

public sealed class Room
{
    public string Name { get; }
    public Enemy? Enemy { get; }
    public Crate? Crate { get; init; }
    public bool IsExit { get; init; }
    public bool HasFire { get; private set; }

    // What's lying on the floor.
    public List<IItem> Items { get; } = [];

    public Room(string name, Enemy? enemy = null, bool hasFire = false)
    {
        Name = name;
        Enemy = enemy;
        HasFire = hasFire;
    }

    public bool IsSafe => Enemy is null or { IsAlive: false };

    // A fire heals once, then burns out.
    public bool TryRest(Hero hero)
    {
        ArgumentNullException.ThrowIfNull(hero);
        if (!HasFire) return false;
        hero.Heal(hero.MaxHp);
        HasFire = false;
        return true;
    }
}
```

The `List<IItem>` is the right choice for the floor: things have an order, there can be two of the same potion, and they get added and removed.

### Step 5: `Dungeon.cs`

```csharp
using System.Text;

namespace PocketQuest;

public sealed class Dungeon
{
    // meaning: Dictionary<TKey, TValue> = look up a value by its key. Here: which room is at (x, y)?
    // meaning: (int X, int Y) = a tuple: two values travelling together.
    private readonly Dictionary<(int X, int Y), Room> _rooms;

    // meaning: HashSet<T> = a collection with no duplicates, and a very fast "is it in here?".
    private readonly HashSet<(int X, int Y)> _visited = [];

    public (int X, int Y) Position { get; private set; }
    public Room Current => _rooms[Position];
    public int RoomCount => _rooms.Count;
    public int VisitedCount => _visited.Count;

    private (int X, int Y) _previous;

    public Dungeon(Dictionary<(int X, int Y), Room> rooms, (int X, int Y) start)
    {
        ArgumentNullException.ThrowIfNull(rooms);
        if (!rooms.ContainsKey(start))
            throw new ArgumentException($"There's no room at the start, {start}.", nameof(start));
        _rooms = rooms;
        Position = start;
        _previous = start;
        _visited.Add(start);
    }

    public bool TryMove(Direction direction)
    {
        (int X, int Y) next = Neighbour(Position, direction);
        if (!_rooms.ContainsKey(next)) return false;
        _previous = Position;
        Position = next;
        _visited.Add(next);    // does nothing if it's already there
        return true;
    }

    public void GoBack() => Position = _previous;

    public List<Direction> Exits()
    {
        List<Direction> exits = [];
        foreach (Direction direction in Enum.GetValues<Direction>())
            if (_rooms.ContainsKey(Neighbour(Position, direction)))
                exits.Add(direction);
        return exits;
    }

    // @ is you, . is a room you've seen, ! still has an enemy, ? is next to one you've been in.
    public string Draw()
    {
        HashSet<(int X, int Y)> known = [.. _visited];
        foreach ((int X, int Y) place in _visited)
            foreach (Direction direction in Enum.GetValues<Direction>())
                known.Add(Neighbour(place, direction));
        known.IntersectWith(_rooms.Keys);    // keep only the places that are really rooms

        int width = 0, height = 0;
        foreach (var (x, y) in _rooms.Keys)
        {
            width = Math.Max(width, x + 1);
            height = Math.Max(height, y + 1);
        }

        var map = new StringBuilder();
        for (int y = 0; y < height; y++)
        {
            string line = "";
            for (int x = 0; x < width; x++)
                line += Symbol((x, y), known) + " ";
            map.AppendLine(line.TrimEnd());
        }
        return map.ToString();
    }

    private char Symbol((int X, int Y) place, HashSet<(int X, int Y)> known)
    {
        if (place == Position) return '@';
        if (!known.Contains(place)) return ' ';
        if (!_visited.Contains(place)) return '?';
        return _rooms[place].IsSafe ? '.' : '!';
    }

    private static (int X, int Y) Neighbour((int X, int Y) place, Direction direction)
    {
        var (dx, dy) = direction.Step;
        return (place.X + dx, place.Y + dy);
    }
}
```

Look at how little searching there is. "Is there a room that way?" is `ContainsKey`. "Have I been here?" is `Contains`. "Remember this place" is `Add`, which quietly does nothing if it's already there.

`IntersectWith` keeps only what's in both collections. The neighbours of a visited room include solid rock, and this removes it.

### Step 6: `Program.cs`

```csharp
using PocketQuest;

// meaning: [ ... ] = a collection expression. The type on the left decides what it makes.
string[] map =
[
    "  a K",
    "g.f.g",
    "s . b",
    "@.s  ",
];
IItem[] starterKit = [new Potion(10), new Potion(10), new Antidote()];

var hero = new Hero("Ari", maxHp: 40);
foreach (IItem item in starterKit)
    hero.TryCarry(item);

Dungeon dungeon = Build(map);
int kills = 0;
bool playing = true;

Console.WriteLine("Somewhere in these caves, a Skeleton King guards the way out.");
while (playing && hero.IsAlive)
{
    Room room = dungeon.Current;
    Console.WriteLine($"\n{room.Name}.");

    // meaning: { IsAlive: true } enemy = not null, alive, and call it enemy.
    if (room.Enemy is { IsAlive: true } enemy)
    {
        Outcome outcome = Battle.Fight(hero, enemy);
        if (outcome == Outcome.Died) break;
        if (outcome == Outcome.Fled)
        {
            dungeon.GoBack();
            continue;
        }
        kills++;
        hero.AddGold(enemy.GoldReward);
        Console.WriteLine($"Victory! +{enemy.GoldReward}g");
        if (room.IsExit)
        {
            Console.WriteLine("The way out is open. You win!");
            break;
        }
        if (enemy.Loot is Weapon loot) room.Items.Add(loot);
        if (Random.Shared.Chance(0.4)) room.Items.Add(new Potion(10));
    }
    if (room.TryRest(hero))
        Console.WriteLine("A fire is still burning. You rest until you're well.");

    Look(dungeon);
    Console.Write("Go n/e/s/w, (t)ake, s(m)ash, (b)ag, wea(p)ons, (q)uit > ");
    switch (Console.ReadLine()?.Trim().ToLowerInvariant())
    {
        case "n": Move(dungeon, Direction.North); break;
        case "e": Move(dungeon, Direction.East); break;
        case "s": Move(dungeon, Direction.South); break;
        case "w": Move(dungeon, Direction.West); break;
        case "t": TakeAll(hero, room); break;
        case "b": Menus.UseFromBag(hero); break;
        case "p": Menus.ChangeWeapon(hero); break;
        case "m" when room.Crate is { IsBroken: false } crate: Menus.SmashCrate(hero, crate); break;
        case "q" or null: playing = false; break;
        default: Console.WriteLine("You can't do that here."); break;
    }
}

Console.WriteLine($"\n{hero}, {hero.Gold}g");
Console.WriteLine($"You beat {"foe".Counted(kills)} and saw {dungeon.VisitedCount} of {dungeon.RoomCount} rooms.");

static void Look(Dungeon dungeon)
{
    Console.WriteLine(dungeon.Draw());
    foreach (IItem item in dungeon.Current.Items)
        Console.WriteLine($"On the floor: {item.MenuLabel}");
    if (dungeon.Current.Crate is { IsBroken: false } crate)
        Console.WriteLine($"In the corner: {crate.Describe()}");
    Console.WriteLine($"Exits: {string.Join(", ", dungeon.Exits())}");
}

static void Move(Dungeon dungeon, Direction direction)
{
    if (!dungeon.TryMove(direction))
        Console.WriteLine("Solid rock.");
}

static void TakeAll(Hero hero, Room room)
{
    // meaning: [.. x] = spread: a new array with everything in x. We loop over the copy, because
    // removing from room.Items while looping over room.Items would throw.
    IItem[] found = [.. room.Items];
    foreach (IItem item in found)
    {
        if (hero.TryCarry(item))
        {
            room.Items.Remove(item);
            Console.WriteLine($"You take the {item.Name}.");
        }
        else
        {
            Console.WriteLine($"No room for the {item.Name}.");
        }
    }
}

// Turns the text map into rooms. A space is solid rock, and @ is the start.
static Dungeon Build(string[] rows)
{
    Dictionary<(int X, int Y), Room> rooms = [];
    (int X, int Y) start = (0, 0);
    for (int y = 0; y < rows.Length; y++)
    {
        for (int x = 0; x < rows[y].Length; x++)
        {
            char symbol = rows[y][x];
            if (symbol == ' ') continue;
            rooms[(x, y)] = CreateRoom(symbol);
            if (symbol == '@') start = (x, y);
        }
    }
    return new Dungeon(rooms, start);
}

static Room CreateRoom(char symbol) => symbol switch
{
    '@' => new Room("The cave mouth"),
    '.' => new Room("A bare passage"),
    'f' => new Room("An old camp", hasFire: true),
    's' => new Room("A dripping cellar", Enemy.Spawn(EnemyKind.Slime)),
    'g' => new Room("A guard post", Enemy.Spawn(EnemyKind.Goblin)) { Crate = new Crate(durability: 10, gold: 25) },
    'a' => new Room("An armoury") { Items = { new Weapon("Iron Axe", 5), new Bandage() } },
    'b' => new Room("A ruined chapel") { Items = { new Weapon("Silver Blade", 12), new Potion(25) } },
    'K' => new Room("The throne room", Enemy.Spawn(EnemyKind.Skeleton, elite: true)) { IsExit = true },
    _ => throw new ArgumentException($"Unknown room '{symbol}'.", nameof(symbol))
};
```

The map is drawn with letters, and `CreateRoom` says what each one means. To change the dungeon, change the picture.

Run it and explore:

```text
An old camp.
A fire is still burning. You rest until you're well.
    ?
  ? @ ?
?   .
. . .

Exits: North, East, South, West
Go n/e/s/w, (t)ake, s(m)ash, (b)ag, wea(p)ons, (q)uit > n

An armoury.
    @
  ? . ?
?   .
. . .

On the floor: Iron Axe (+5 attack)
On the floor: Bandage (+4 HP, stops bleeding)
Exits: South
Go n/e/s/w, (t)ake, s(m)ash, (b)ag, wea(p)ons, (q)uit > t
You take the Iron Axe.
You take the Bandage.
```

A `?` is a place you know about but haven't been to. After the chapel, Ari goes for the throne room:

```text
The throne room.
[k] Elite Skeleton (50/50 HP) is here!

[##########] Ari: 40/40 HP, Silver Blade
[##########] [k] Elite Skeleton (50/50 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Skeleton for 18.
The Skeleton hits you for 10.

[########--] Ari: 30/40 HP, Silver Blade
[#######---] [k] Elite Skeleton (32/50 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Skeleton for 18.
The Skeleton hits you for 10.

[#####-----] Ari: 20/40 HP, Silver Blade
[###-------] [k] Elite Skeleton (14/50 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Skeleton for 18.
Victory! +174g
The way out is open. You win!

Ari: 20/40 HP, Silver Blade, 300g
You beat 3 foes and saw 10 of 13 rooms.
```

A small program played the dungeon for us. Going from the armoury straight to the throne, it won 1 game out of 12. When it fetched the Silver Blade first, it won 11 out of 12. Exploring pays.

### Step 7: The lab (a scratch `Program.cs`)

```csharp
using PocketQuest;

// Dictionary: look something up by its key.
Dictionary<string, int> prices = new() { ["Potion"] = 10, ["Bone Sword"] = 60 };
prices["Antidote"] = 8;                 // adds
prices["Potion"] = 12;                  // replaces
Console.WriteLine(prices["Potion"]);
Console.WriteLine(prices.TryGetValue("Map", out int price) ? $"{price}g" : "not for sale");
try
{
    Console.WriteLine(prices["Map"]);
}
catch (KeyNotFoundException ex)
{
    Console.WriteLine(ex.Message);
}

// HashSet: each value once.
HashSet<(int X, int Y)> visited = [(0, 0), (1, 0)];
Console.WriteLine(visited.Add((1, 1)));
Console.WriteLine(visited.Add((1, 0)));      // already there
Console.WriteLine($"{visited.Count} places, been to (1, 1): {visited.Contains((1, 1))}");

// Collection expressions: the same brackets make different collections.
int[] array = [1, 2, 3];
List<int> list = [.. array, 4, .. array];
HashSet<int> set = [.. list];
Console.WriteLine(string.Join(" ", list));
Console.WriteLine(string.Join(" ", set));

// Changing a list while looping over it.
List<IItem> floor = [new Potion(10), new Weapon("Iron Axe", 5), new Bandage()];
try
{
    foreach (IItem item in floor)
    {
        floor.Remove(item);
        Console.WriteLine($"Took the {item.Name}.");
    }
}
catch (InvalidOperationException ex)
{
    Console.WriteLine(ex.Message);
}
Console.WriteLine($"{"item".Counted(floor.Count)} left on the floor");

// How much faster is a HashSet?
List<int> manyList = [];
for (int i = 0; i < 20_000; i++) manyList.Add(i);
HashSet<int> manySet = [.. manyList];
Console.WriteLine($"List:    {Time(() => { foreach (int i in manyList) manyList.Contains(i); })} ms");
Console.WriteLine($"HashSet: {Time(() => { foreach (int i in manyList) manySet.Contains(i); })} ms");

static double Time(Action work)
{
    var watch = System.Diagnostics.Stopwatch.StartNew();
    work();
    return Math.Round(watch.Elapsed.TotalMilliseconds, 2);
}
```

```text
12
not for sale
The given key 'Map' was not present in the dictionary.
True
False
3 places, been to (1, 1): True
1 2 3 4 1 2 3
1 2 3 4
Took the Potion.
Collection was modified; enumeration operation may not execute.
2 items left on the floor
List:    30.1 ms
HashSet: 2 ms
```

## How it works

### Which collection?

| You need | Use | In the game |
|---|---|---|
| Things in order, duplicates allowed | `List<T>` | items on the floor |
| Find a value by a key | `Dictionary<TKey, TValue>` | the room at (2, 1) |
| Each thing once, "is it in here?" | `HashSet<T>` | visited places |
| A fixed number of things | array, `T[]` | the rows of the map |
| First in, first out | `Queue<T>` | not yet: turns in a bigger battle, perhaps |

### Why they're fast

`List.Contains` starts at the beginning and compares until it finds a match. With 20,000 items, that's 10,000 comparisons on average, every time.

`HashSet` and `Dictionary` work out a number from the value, its **hash code** (L6 Part 3), and that number says where to look. It goes more or less straight there, however many items there are. The lab's 20,000 lookups took 30.1 ms in a list and 2 ms in a set. Your times will differ, and the gap grows with the size.

Tuples make good keys because they compare by **value** (L4): two `(2, 1)`s are equal and have the same hash code. An ordinary class compares by reference, so a new `Position(2, 1)` object would never be found. A `record` would work.

### Reading a dictionary

| Write | If the key is missing |
|---|---|
| `prices["Map"]` | throws `KeyNotFoundException` |
| `prices.TryGetValue("Map", out int price)` | returns `false` |
| `prices.GetValueOrDefault("Map")` | gives `0` (or `null` for classes) |
| `prices["Map"] = 5` | adds it |
| `prices.Add("Map", 5)` | adds it, and throws if it *was* there |

`Current => _rooms[Position]` uses the throwing one on purpose. The hero is always in a room, so a missing one would be a bug, and you'd want to know.

### Collection expressions

`[1, 2, 3]` makes whatever the left side asks for: an array, a list, a set. `[]` is an empty one. `..` **spreads** another collection out inside: `[.. array, 4, .. array]`.

Because the type comes from the left, `var x = [1, 2, 3];` doesn't compile. There's nothing to say which collection you want.

### Don't change what you're looping over

The lab removed an item inside `foreach` over the same list. The first removal worked. Then the loop asked for the next item, saw that the list had changed, and threw:

```text
Collection was modified; enumeration operation may not execute.
```

It's a kindness. Items have moved up, so carrying on would skip some. `TakeAll` loops over a copy, `[.. room.Items]`, and removes from the real list. Other ways out:

- `floor.RemoveAll(item => ...)`, when a rule says which to remove. You used it in `StatusEffects`.
- A `for` loop **backwards**, as `Tick` does. Removing the last item doesn't move the ones you haven't reached.

> [!PITFALL]
> **Don't count on the order of a `Dictionary` or `HashSet`.** When you loop over one, the items often come out in the order you added them, so it looks reliable. It isn't promised, and it can change once something has been removed. If order matters, sort first (L12), or use a `List`.

> [!INTERVIEW]
> "When would you use a `HashSet` instead of a `List`?" When you mostly ask "is it in here?" or each value must appear once. Lookup is about the same speed at any size, O(1), while a list gets slower as it grows, O(n). A list wins when you need order, duplicates or an index, and for a handful of items the difference doesn't matter.

> [!CHALLENGE]
> 1. Lock the throne room. Add a `Key` item that opens it, lying in the armoury, and keep the hero's keys in the right kind of collection.
> 2. Count kills by kind: at the end, print "Slime: 2" and "Goblin: 1". Which collection?
> 3. Think about it: `_rooms` could be a two-dimensional array, `Room?[,]`. When would that be better, and when worse?

> [!CHECK]
> - Why is `_visited` a `HashSet` and not a `List`?
> - What's the difference between `prices["Map"]` and `TryGetValue("Map", ...)` when there's no map for sale?
> - Why does removing from a list inside `foreach` throw? Give one fix.
> - Why do tuples work as dictionary keys?

## Solution: keys and kill counts

Try the challenge before reading this.

**1.** `Key.cs`:

```csharp
namespace PocketQuest;

public sealed record Key(string Opens) : IItem
{
    public string Name => $"{Opens} key";
    public int Value => 0;
}
```

A `HashSet<string>` suits keys: the only question is "do I have it?", and a second copy is no use. In `Hero.cs`:

```csharp
private readonly HashSet<string> _keys = [];
```

```csharp
public bool HasKey(string name) => _keys.Contains(name);
```

and one more case in `TryCarry`:

```csharp
case Key key:
    _keys.Add(key.Opens);
    return true;
```

`Room` gets `public string? NeedsKey { get; init; }`, and `Dungeon` a way to look before moving:

```csharp
// The room that way, or null if it's rock.
public Room? Look(Direction direction) => _rooms.GetValueOrDefault(Neighbour(Position, direction));
```

In `Program.cs`, `Move` takes the hero too:

```csharp
static void Move(Hero hero, Dungeon dungeon, Direction direction)
{
    if (dungeon.Look(direction)?.NeedsKey is string key && !hero.HasKey(key))
    {
        Console.WriteLine($"The door is locked. You need the {key} key.");
        return;
    }
    if (!dungeon.TryMove(direction))
        Console.WriteLine("Solid rock.");
}
```

The armoury's `Items` gets `new Key("throne")`, and the throne room gets `NeedsKey = "throne"`:

```text
You take the throne key.
```

```text
The door is locked. You need the throne key.
```

**2.** A `Dictionary` from kind to count:

```csharp
Dictionary<EnemyKind, int> kills = [];
```

```csharp
kills[enemy.Kind] = kills.GetValueOrDefault(enemy.Kind) + 1;
```

```csharp
foreach ((EnemyKind kind, int count) in kills)
    Console.WriteLine($"{kind}: {count}");
```

`GetValueOrDefault` gives 0 the first time, so there's no special case. Next lesson does this in one line.

**3.** An array is a good fit for a full rectangle of rooms, and it's even faster. It wastes space when most of the map is rock, its size is fixed, and you'd have to check the edges yourself, or `rooms[-1, 0]` throws. The dictionary doesn't care: anywhere that isn't a room isn't there.

## Checkpoint

L11 done: a dungeon you can walk around, built from a `Dictionary`, a `HashSet` and lists, with a map that fills in as you go and a way to win. Next: **L12, LINQ loot queries**, where questions about collections take one line each.
