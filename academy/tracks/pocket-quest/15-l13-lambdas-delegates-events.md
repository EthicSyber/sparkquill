---
title: "L13: Lambdas, delegates, events"
group: "Arc 3: Collections & LINQ"
summary: Func/Action, a Died event, closures.
---
## Why

You want achievements: *First blood* for the first enemy, *Close call* for surviving with almost no HP. Where does that code go?

It could go in `TakeDamage`. But then `Character` has to know about achievements, and next week about sounds, and after that about a log. Every new idea means opening the same class again.

Turn it round. Let `Character` announce "I was hit" and "I died", and let anyone who's interested listen. `Character` doesn't know who's listening, or whether anyone is.

To do that you need to hand a **method** to another object and say "call this when it happens". That's what this lesson is about.

## Pseudocode

- `Character` gets two events: `Damaged` (with the amount) and `Died`.
- Gold and loot are given out by a method that listens to each enemy's `Died`.
- `Achievements` listens to the hero and the enemies.
- Each thing the player can do is a `Command`: a key, a name, a method to run, and a method that says whether it's possible now. The big `switch` goes, and the prompt only shows what you can do.

## Walkthrough

This lesson starts from the end of L12.

### Step 1: `Character.cs`, two events

Replace `TakeDamage`:

```csharp
// meaning: event = a list of methods to call when something happens. Anyone can add one
// with +=. Only this class can raise it.
public event Action<int>? Damaged;    // the int is the amount
public event Action? Died;
```

```csharp
public void TakeDamage(int amount)
{
    ArgumentOutOfRangeException.ThrowIfNegative(amount);
    if (!IsAlive) return;             // nobody dies twice
    Hp = Math.Max(0, Hp - amount);
    Damaged?.Invoke(amount);          // ?. because with no subscribers an event is null
    if (!IsAlive) Died?.Invoke();
}
```

`Action<int>` is the type of "a method that takes an `int` and returns nothing". `Invoke` calls every method on the list.

### Step 2: `Battle.cs`, listen while fighting

```csharp
public static Outcome Fight(Hero hero, Enemy enemy)
{
    void ShowHit(int amount) => Console.WriteLine($"You hit the {enemy.Kind} for {amount}.");

    enemy.Damaged += ShowHit;
    try
    {
        return FightRounds(hero, enemy);
    }
    finally
    {
        enemy.Damaged -= ShowHit;    // or the next fight with this enemy shows every hit twice
    }
}
```

The loop you had in `Fight` becomes `private static Outcome FightRounds(Hero hero, Enemy enemy)`. In it, the `case "1"` no longer prints, because the event does:

```csharp
case "1":
    hero.Strike(enemy);
    if (!enemy.IsAlive) return Outcome.Won;
    break;
```

And when the enemy hits, print first and hit second:

```csharp
Console.WriteLine($"The {enemy.Kind} hits you for {hit}.");
```

```csharp
hero.TakeDamage(hit);
```

The order matters now. Listeners run *inside* `TakeDamage`, so anything they print comes before the next line of `FightRounds`.

### Step 3: `Achievements.cs`

```csharp
namespace PocketQuest;

// Listens to the game and hands out achievements. Nothing in the game knows it exists.
public sealed class Achievements
{
    private readonly HashSet<string> _earned = [];

    public event Action<string>? Earned;

    public void Watch(Hero hero, IEnumerable<Enemy> enemies)
    {
        hero.Damaged += _ =>
        {
            if (hero.IsAlive && hero.Hp <= 5) Earn("Close call");
        };
        foreach (Enemy enemy in enemies)
        {
            enemy.Died += () =>
            {
                Earn("First blood");
                if (enemy.IsElite) Earn("Giant slayer");
            };
        }
    }

    private void Earn(string name)
    {
        if (_earned.Add(name))    // false if it's already there, so each is earned once
            Earned?.Invoke(name);
    }
}
```

`_ =>` means "there's a value here, but I don't need it".

### Step 4: `Command.cs`

```csharp
namespace PocketQuest;

// Something the player can type.
// meaning: Action = a method that takes nothing and returns nothing, kept in a variable.
// meaning: Func<bool> = a method that takes nothing and returns a bool.
public sealed record Command(string Key, string Label, Action Run, Func<bool> CanRun);
```

### Step 5: `Dungeon.cs`

One line, so others can go through the rooms:

```csharp
public IEnumerable<Room> Rooms => _rooms.Values;
```

### Step 6: `Program.cs`

Everything from `Dungeon dungeon = ...` down to the first `static` method changes. First, who listens to what:

```csharp
Dungeon dungeon = Build(map);
List<Kill> kills = [];
bool playing = true;

// What happens when things happen.
string ending = "You leave the caves.";
hero.Died += () => ending = "You have fallen...";

foreach (Room room in dungeon.Rooms)
{
    if (room.Enemy is Enemy enemy)
        enemy.Died += () => CollectReward(room, enemy);
}

var achievements = new Achievements();
achievements.Earned += name => Console.WriteLine($"*** {name} ***");
achievements.Watch(hero, dungeon.Rooms.Select(room => room.Enemy).OfType<Enemy>());
```

The commands, and the main loop, which is now short:

```csharp
// What the player can do. Each command is a key, a name, what it does, and when it's allowed.
List<Command> commands =
[
    new("n", "north", () => Move(Direction.North), () => dungeon.Look(Direction.North) is not null),
    new("e", "east", () => Move(Direction.East), () => dungeon.Look(Direction.East) is not null),
    new("s", "south", () => Move(Direction.South), () => dungeon.Look(Direction.South) is not null),
    new("w", "west", () => Move(Direction.West), () => dungeon.Look(Direction.West) is not null),
    new("t", "take", () => TakeAll(hero, dungeon.Current), () => dungeon.Current.Items.Count > 0),
    new("m", "smash", () => Menus.SmashCrate(hero, dungeon.Current.Crate!), () => dungeon.Current.Crate is { IsBroken: false }),
    new("b", "bag", () => Menus.UseFromBag(hero), () => hero.Bag.Count > 0),
    new("p", "weapons", () => Menus.ChangeWeapon(hero), () => hero.Weapons.Count > 0),
    new("i", "inventory", () => Report.ShowThings(hero), () => true),
    new("q", "quit", () => playing = false, () => true),
];

Console.WriteLine("Somewhere in these caves, a Skeleton King guards the way out.");
while (playing && hero.IsAlive)
{
    Room room = dungeon.Current;
    Console.WriteLine($"\n{room.Name}.");
    if (room.Enemy is { IsAlive: true } enemy)
    {
        Outcome outcome = Battle.Fight(hero, enemy);
        if (outcome == Outcome.Fled) dungeon.GoBack();
        if (outcome != Outcome.Won) continue;
        if (room.IsExit)
        {
            ending = "The way out is open. You win!";
            break;
        }
    }
    if (room.TryRest(hero))
        Console.WriteLine("A fire is still burning. You rest until you're well.");

    Look(dungeon);
    Ask();
}

Console.WriteLine($"\n{ending}\n{hero}, {hero.Gold}g");
Report.ShowKills(kills);
Console.WriteLine($"You saw {dungeon.VisitedCount} of {dungeon.RoomCount} rooms.");
```

And three methods that use the variables above. They aren't `static`, because they need `hero`, `dungeon` and `kills`:

```csharp
void Ask()
{
    List<Command> possible = commands.Where(command => command.CanRun()).ToList();
    Console.Write($"{string.Join(", ", possible.Select(command => $"{command.Key} {command.Label}"))} > ");
    string key = Console.ReadLine()?.Trim().ToLowerInvariant() ?? "q";
    Command? chosen = possible.Find(command => command.Key == key);
    if (chosen is null) Console.WriteLine("You can't do that here.");
    else chosen.Run();
}
```

```csharp
void CollectReward(Room room, Enemy enemy)
{
    kills.Add(new Kill(enemy.Kind, enemy.IsElite, enemy.GoldReward));
    hero.AddGold(enemy.GoldReward);
    Console.WriteLine($"Victory! +{enemy.GoldReward}g");
    if (enemy.Loot is Weapon loot) room.Items.Add(loot);
    if (Random.Shared.Chance(0.4)) room.Items.Add(new Potion(10));
}
```

```csharp
void Move(Direction direction)
{
    if (dungeon.Look(direction)?.NeedsKey is string key && !hero.HasKey(key))
        Console.WriteLine($"The door is locked. You need the {key} key.");
    else
        dungeon.TryMove(direction);
}
```

Delete the old `static void Move`, and the `Exits:` line in `Look`, since the prompt shows them.

Run it:

```text
A dripping cellar.
[s] Slime (10/10 HP) is here!

[##########] Ari: 40/40 HP, bare fists
[##########] [s] Slime (10/10 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Slime for 6.
The Slime hits you for 2.

[##########] Ari: 38/40 HP, bare fists
[####------] [s] Slime (4/10 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Slime for 6.
Victory! +9g
*** First blood ***


?   ?
. . @

n north, w west, b bag, i inventory, q quit > n
```

```text
An armoury.
    @
  ? . ?
?   .
. . .

On the floor: Iron Axe (+5 attack)
On the floor: Bandage (+4 HP, stops bleeding)
On the floor: throne key
s south, t take, b bag, i inventory, q quit > t
```

The prompt changes with the room. There's no `t take` when there's nothing to take, and no way to walk into rock.

### Step 7: The lab (a scratch `Program.cs`, run with `dotnet run -c Release`)

```csharp
using PocketQuest;

// Methods in variables.
Func<int, int> twice = n => n * 2;
Func<int, int, int> larger = Math.Max;          // an ordinary method works too: no brackets
Action<string> shout = text => Console.WriteLine(text.ToUpper() + "!");
Console.WriteLine($"{twice(7)}, {larger(3, 9)}");
shout("victory");

// A closure: the lambda uses the variable itself, not a copy of its value.
int bonus = 1;
Func<int, int> attack = roll => roll + bonus;
bonus = 10;
Console.WriteLine(attack(5));

// Several subscribers, called in order.
var slime = Enemy.Spawn(EnemyKind.Slime);
int total = 0;
slime.Damaged += amount => total += amount;
slime.Damaged += amount => Console.WriteLine($"ouch, {amount}");
slime.Died += () => Console.WriteLine($"gone, after {total} damage");
slime.TakeDamage(4);
slime.TakeDamage(6);
slime.TakeDamage(6);                             // already dead: nothing happens

// Forgetting to unsubscribe.
var goblin = Enemy.Spawn(EnemyKind.Goblin);
void Show(int amount) => Console.WriteLine($"  hit for {amount}");
for (int fight = 1; fight <= 3; fight++)
{
    goblin.Damaged += Show;
    Console.WriteLine($"fight {fight}:");
    goblin.TakeDamage(1);
}
goblin.Damaged -= Show;                          // removes one of the three
Console.WriteLine("after one -=:");
goblin.TakeDamage(1);

// An event keeps its subscribers alive.
var hero = new Hero("Ari", 30);
WeakReference listener = Subscribe(hero);
GC.Collect();
GC.WaitForPendingFinalizers();
Console.WriteLine($"listener still in memory: {listener.IsAlive}");
GC.KeepAlive(hero);

[System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
static WeakReference Subscribe(Hero hero)
{
    var achievements = new Achievements();
    achievements.Watch(hero, []);
    return new WeakReference(achievements);
}
```

```text
14, 9
VICTORY!
15
ouch, 4
ouch, 6
gone, after 10 damage
fight 1:
  hit for 1
fight 2:
  hit for 1
  hit for 1
fight 3:
  hit for 1
  hit for 1
  hit for 1
after one -=:
  hit for 1
  hit for 1
listener still in memory: True
```

## How it works

### A method in a variable

A **delegate** is a type whose values are methods. You rarely need to declare one, because .NET has two families that cover nearly everything:

| Type | A method that... | Example |
|---|---|---|
| `Action` | takes nothing, returns nothing | `() => playing = false` |
| `Action<int>` | takes an `int`, returns nothing | `amount => total += amount` |
| `Func<bool>` | takes nothing, returns a `bool` | `() => hero.Bag.Count > 0` |
| `Func<int, int, int>` | takes two `int`s, returns an `int` | `Math.Max` |

In a `Func`, the **last** type is what comes back.

A **lambda** is a method you write on the spot. `item => item.Value` and `static int GetValue(IItem item) => item.Value` do the same job. You can also use the name of an ordinary method, without brackets: `enemy.Damaged += ShowHit`. With brackets you'd be calling it.

This is also what `Where` and `OrderBy` take. `Where` is a loop with a `Func<T, bool>` inside.

### Closures

The commands in `Program.cs` use `hero`, `dungeon` and `playing`, which aren't their own variables. A lambda can use what's around it, and it uses the **variable itself**, not a copy of the value it had. That's called a **closure**. In the lab, `attack` was written when `bonus` was 1, and gave 15 because `bonus` was 10 by the time it ran.

That's how `() => playing = false` can end the main loop from inside a list.

> [!PITFALL]
> **A `for` variable is shared by every lambda in the loop.** Put `() => Console.WriteLine(i)` in a list, three times in a `for (int i = 0; i < 3; i++)`, and all three print `3`. Copy it first: `int copy = i;`. A `foreach` variable is new each time round, so `foreach (Enemy enemy in enemies)` is safe.

### Events

An `event` is a delegate with a guard on it. Outside `Character`, all you can do is add a listener or remove one:

```text
error CS0070: The event 'Character.Damaged' can only appear on the left hand side of += or -= (except when used from within the type 'Character')
```

Without the word `event`, any code could write `hero.Damaged = null` and throw away everyone else's listeners, or raise it when nobody was hit.

Listeners are called one after another, in the order they were added, before `Invoke` returns. If one throws an exception, the rest aren't called.

> [!NOTE]
> Many .NET classes use `EventHandler<T>` instead of `Action<T>`. Such listeners get two values: who raised it, and an object with the details. It works the same way: `button.Click += (sender, e) => ...`. For events inside your own program, `Action` is simpler.

### Unsubscribing

Adding a listener and forgetting it causes two kinds of trouble.

**It runs more often than you think.** Without the `-=` in `Fight`, run from a slime, come back, and hit it once:

```text
You hit the Slime for 6.
You hit the Slime for 6.
```

There was one hit. The first fight's listener was still there. The `finally` makes sure it's removed however the fight ends.

**It stays in memory.** An event holds on to its listeners. As long as the hero exists, so does everything that's listening to the hero, even if nothing else uses it. The lab made an `Achievements`, let go of it, and asked the garbage collector to clean up: `listener still in memory: True`. Without the call to `Watch`, the same test says `False`. In a program that runs for days, that's a **memory leak**.

To remove a listener you need the same method again. That's why `ShowHit` has a name. This does nothing at all, because the second lambda is a different one:

```csharp
enemy.Damaged += amount => Console.WriteLine(amount);
enemy.Damaged -= amount => Console.WriteLine(amount);
```

When both last equally long, as the enemies and `CollectReward` do, you don't need to unsubscribe.

> [!INTERVIEW]
> "How can events cause a memory leak in C#?" The object with the event holds references to its listeners. If it lives a long time, they do too, until they unsubscribe with `-=`. Another common one: "What's a closure?" A lambda together with the outside variables it uses. It captures variables, not values.

> [!CHALLENGE]
> 1. Add an achievement, *Untouched*, for beating an enemy without being hit since the last one.
> 2. Write `CountIf(items, matches)` yourself, without LINQ: it counts the items for which `matches` says `true`. Make it work for any type.
> 3. Think about it: `Damaged` could be a plain `public Action<int>? Damaged`, without `event`. The game would run the same. Why bother?

> [!CHECK]
> - What does `Func<string, int>` describe?
> - What's the difference between `Damaged += ShowHit` and `Damaged += ShowHit(5)`?
> - A lambda uses a variable that changes later. Which value does it see when it runs?
> - Why does `Fight` unsubscribe in a `finally`?

## Solution: Untouched, and a counter

Try the challenge before reading this.

**1.** In `Watch`, before the loop:

```csharp
bool hurt = false;
hero.Damaged += _ => hurt = true;
```

and inside it, one more listener for each enemy:

```csharp
enemy.Died += () =>
{
    if (!hurt) Earn("Untouched");
    hurt = false;    // ready for the next enemy
};
```

Two lambdas share one local variable, long after `Watch` has returned. The closure keeps it alive.

**2.**

```csharp
static int CountIf<T>(IEnumerable<T> items, Func<T, bool> matches)
{
    int count = 0;
    foreach (T item in items)
        if (matches(item)) count++;
    return count;
}
```

`CountIf(rolls, roll => roll == 6)` counts the sixes, and `CountIf(enemies, enemy => enemy.IsAlive)` the enemies still standing. That's LINQ's `Count` with a condition: now you know there's no magic in it.

**3.** For the same reason `Hp` has a protected setter. It works until someone writes `=` where they meant `+=`, and every other listener is silently gone. `event` makes that a compile error.

## Checkpoint

L13 done: characters announce what happens to them, rewards and achievements listen, and every command is a small object that knows when it's allowed. Next: **L14, Iterators**, with stairs behind the throne that never stop going down.
