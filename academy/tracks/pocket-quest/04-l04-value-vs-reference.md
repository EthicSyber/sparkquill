---
title: "L4: Value vs reference"
group: "Arc 1: Objects First"
summary: class vs struct vs record, what gets copied and what gets shared, with expressions, optional parameters and named arguments.
---
## Why

`Enemy`'s constructor takes six arguments in a row: `(kind, 10, 2, 0.05, 's', gold)`. It's easy to swap two of them without noticing. We'll group the stats into one `EnemyStats` **record**. That leads straight into the question every C# interview asks: when you assign or pass something, what gets **copied** and what gets **shared**?

## Pseudocode

- An `EnemyStats` record holds MaxHp, Attack, CritChance, Symbol and a gold range.
- `Enemy` takes `(kind, stats)` and rolls its gold from the range.
- Elite enemies (10% chance) get double HP and +5 attack, built with `with`.
- A short lab shows class, struct and record behavior side by side.

## Code

### Step 1: The record (new file `EnemyStats.cs`)

```csharp
namespace PocketQuest;

// meaning: positional record. The parameters become public init-only properties,
// and you get value equality, a readable ToString and `with` support for free.
public record EnemyStats(int MaxHp, int Attack, double CritChance, char Symbol, int MinGold, int MaxGold);
```

### Step 2: Enemy uses it (`Enemy.cs`, everything below the enum)

```csharp
public class Enemy
{
    private const double EliteChance = 0.10;
    private const int EliteHpMultiplier = 2;
    private const int EliteAttackBonus = 5;

    public EnemyKind Kind { get; }
    public EnemyStats Stats { get; }
    public bool IsElite { get; }
    public int Hp { get; private set; }
    public int GoldReward { get; }

    public bool IsAlive => Hp > 0;

    private Enemy(EnemyKind kind, EnemyStats stats, bool isElite)
    {
        Kind = kind;
        Stats = stats;
        IsElite = isElite;
        Hp = stats.MaxHp;
        GoldReward = Random.Shared.Next(stats.MinGold, stats.MaxGold);
    }

    public static EnemyStats StatsFor(EnemyKind kind) => kind switch
    {
        //                                  hp  atk  crit  sym  gold range
        EnemyKind.Slime    => new EnemyStats(10,  2, 0.05, 's',   5,   10),
        EnemyKind.Goblin   => new EnemyStats(17,  4, 0.10, 'g',  50,  100),
        EnemyKind.Skeleton => new EnemyStats(25,  5, 0.15, 'k', 120,  300),
        EnemyKind.Dragon   => new EnemyStats(80, 12, 0.25, 'D', 800, 1000),
        _ => throw new ArgumentOutOfRangeException(nameof(kind))
    };

    // meaning: optional parameter. Callers can leave `elite` out, and it defaults to false.
    public static Enemy Spawn(EnemyKind kind, bool elite = false)
    {
        EnemyStats stats = StatsFor(kind);
        if (elite)
        {
            // meaning: `with` makes a COPY of the record with some properties changed.
            stats = stats with { MaxHp = stats.MaxHp * EliteHpMultiplier, Attack = stats.Attack + EliteAttackBonus };
        }
        return new(kind, stats, elite);   // meaning: target-typed new: the type comes from the return type
    }

    public static Enemy SpawnRandom()
    {
        double roll = Random.Shared.NextDouble();
        EnemyKind kind = roll switch
        {
            < 0.50 => EnemyKind.Slime,
            < 0.80 => EnemyKind.Goblin,
            < 0.95 => EnemyKind.Skeleton,
            _      => EnemyKind.Dragon
        };
        bool elite = Random.Shared.NextDouble() < EliteChance;   // a separate roll from the kind roll
        return Spawn(kind, elite);
    }

    public int RollDamage()
    {
        bool crit = Random.Shared.NextDouble() < Stats.CritChance;
        return crit ? Stats.Attack * 2 : Stats.Attack;
    }

    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        Hp = Math.Max(0, Hp - amount);
    }

    public string Describe()
    {
        string prefix = IsElite ? "Elite " : "";   // note the space inside "Elite "
        return $"[{Stats.Symbol}] {prefix}{Kind} ({Hp} HP)";
    }
}
```

Callers can now use a **named argument**, which reads far better than a bare `true`:

```csharp
var boss = Enemy.Spawn(EnemyKind.Dragon, elite: true);
```

### Step 3: The lab (paste at the bottom of `Program.cs`, run it once, then delete it)

```csharp
// class: assignment copies the REFERENCE. Both variables point at one object.
var h1 = new Hero("Ari", 30);
var h2 = h1;
h2.TakeDamage(10);
Console.WriteLine(h1.Hp);            // 20: h1 changed too. Same object.
Console.WriteLine(h1 == h2);         // True: same object (reference equality)

// struct: assignment copies the whole VALUE.
var p1 = new Point(1, 2);
var p2 = p1;
p2.X = 99;
Console.WriteLine(p1.X);             // 1: p1 is untouched. Separate copy.

// record: still a reference type, but == compares the VALUES.
var a = new EnemyStats(10, 2, 0.05, 's', 5, 10);
var b = new EnemyStats(10, 2, 0.05, 's', 5, 10);
Console.WriteLine(a == b);           // True: same values (value equality)
Console.WriteLine(ReferenceEquals(a, b)); // False: two separate objects
Console.WriteLine(a);                // EnemyStats { MaxHp = 10, Attack = 2, ... }

struct Point(int x, int y)           // meaning: struct = a value type
{
    public int X = x;
    public int Y = y;
}
```

## How it works

### The cheat table

| | `class` | `struct` | `record` | `record struct` |
|---|---|---|---|---|
| Kind of type | reference | value | reference | value |
| `b = a` copies | the reference (shared object) | the whole value | the reference | the whole value |
| `==` compares | identity (same object?) | not defined unless you write it | values | values |
| `with` | no | yes | yes | yes |
| Use for | things with identity and changing state (`Hero`) | small values (`Point`) | immutable data (`EnemyStats`) | small immutable values |

### Keep two terms apart

People mix these up constantly, including in interviews:

- **Value type** is about *copying*. A `struct` (and `int`, `double`, `bool`) is copied whole when you assign it or pass it.
- **Value equality** is about *comparing*. A `record` compares by its values, but it's still a **reference type**: `b = a` shares one object.

### Choosing class vs record

The choice comes down to one question: does this thing **change over time and have an identity**, or is it **fixed data**?

- `Hero` has state that changes (HP, gold) and an identity: two heroes both named "Ari" with 30 HP are still two different heroes. → **class**
- `EnemyStats` is a fixed description. Two stat blocks with the same numbers really are interchangeable. → **record**

> [!PYTHON]
> Python only has references: every assignment shares the object. A C# `struct` has no Python equivalent; it's copied like an `int`. A `record` is close to `@dataclass(frozen=True)`, and `with` is like `dataclasses.replace(stats, attack=4)`.

> [!RUST]
> C# has no ownership or borrowing. Reference types live on the heap and the **garbage collector** frees them once nothing references them. Value types are copied, like a Rust type that's `Copy`.

### `with`

Record properties are `init`-only, so `stats.Attack = 7` is a compile error. `with` makes a new record with the changes, and the original stays the same, so the base `StatsFor(Goblin)` stats are never altered when you create an elite goblin.

### Optional parameters vs `out`

To pass a value **into** a method, use a normal parameter, optionally with a default (`bool elite = false`). `out` only sends values **out** of a method (like `TryParse`'s result). Using `out` for an input is a common beginner mix-up.

> [!PITFALL]
> **No truthiness:** `if (stats)` is error CS0029, because a condition must be a real `bool`. Write `if (stats is not null)` or `if (elite)` when `elite` is a `bool`.

> [!INTERVIEW]
> "What's the difference between a class and a struct?" Reference type vs value type: what assignment copies, where the data usually lives (heap vs inline/stack), and that structs should be small and ideally immutable. Then: "and a record?" A record adds value equality and `with`, and it's still a class underneath unless it's a `record struct`.

> [!CHALLENGE]
> 1. Make `StartingHp` a `const` in `Program.cs` and tune it so the game feels fair with elites around.
> 2. Write two sentences on whether `Hero` could be a record. What would break? (Think about `==` and about using a hero as a `Dictionary` key.)

> [!CHECK]
> - What does `var b = a;` do for a class? For a struct?
> - Two `new Hero("Ari", 30)` objects: what does `==` return? Two equal `EnemyStats`?
> - Why build an elite with `stats with { ... }` instead of changing `Stats.Attack`?
> - Is a record a value type?

## Checkpoint

L4 done: `EnemyStats` record, elites via `with`, named and optional parameters, and the class/struct/record mental model. Next: **L5, Nothing is something**.
