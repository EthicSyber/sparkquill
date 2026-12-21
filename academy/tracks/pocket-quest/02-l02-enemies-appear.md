---
title: "L2: Enemies appear"
group: "Arc 1: Objects First"
summary: enum, switch expressions, relational patterns, Random, static members, and the double and char types.
---
## Why

A hero with nothing to fight isn't a game. We need several *kinds* of enemy, each with its own stats, and a way to spawn a random one, with common slimes and rare dragons.

## Pseudocode

- An `EnemyKind` lists the kinds: Slime, Goblin, Skeleton, Dragon.
- Each kind has fixed stats: max HP, attack, crit chance, a map symbol, and a gold reward range.
- `Enemy.Spawn(kind)` builds an enemy with that kind's stats.
- `Enemy.SpawnRandom()` picks a kind by weighted chance (50% slime … 5% dragon).
- `RollDamage()` sometimes lands a critical hit for double damage.

## Code

Create `Enemy.cs`:

```csharp
namespace PocketQuest;

// meaning: enum = a named set of int constants (Slime = 0, Goblin = 1, ...).
public enum EnemyKind { Slime, Goblin, Skeleton, Dragon }

public class Enemy
{
    public EnemyKind Kind { get; }
    public int MaxHp { get; }
    public int Hp { get; private set; }
    public int Attack { get; }
    public double CritChance { get; }   // meaning: double = 64-bit floating-point number
    public char Symbol { get; }         // meaning: char = one character, written in single quotes 's'
    public int GoldReward { get; }
    public bool IsAlive => Hp > 0;

    // meaning: private constructor = only code inside Enemy can call `new Enemy(...)`.
    // Callers must go through Spawn, which knows the right stats.
    private Enemy(EnemyKind kind, int maxHp, int attack, double critChance, char symbol, int goldReward)
    {
        Kind = kind;
        MaxHp = maxHp;
        Hp = maxHp;
        Attack = attack;
        CritChance = critChance;
        Symbol = symbol;
        GoldReward = goldReward;
    }

    // meaning: static = belongs to the Enemy type itself, called as Enemy.Spawn(...), not on an instance.
    // meaning: switch expression = picks a value by matching kind against each arm.
    public static Enemy Spawn(EnemyKind kind) => kind switch
    {
        EnemyKind.Slime    => new Enemy(kind, 10,  2, 0.05, 's', Random.Shared.Next(5, 10)),
        EnemyKind.Goblin   => new Enemy(kind, 17,  4, 0.10, 'g', Random.Shared.Next(50, 100)),
        EnemyKind.Skeleton => new Enemy(kind, 25,  5, 0.15, 'k', Random.Shared.Next(120, 300)),
        EnemyKind.Dragon   => new Enemy(kind, 80, 12, 0.25, 'D', Random.Shared.Next(800, 1000)),
        _ => throw new ArgumentOutOfRangeException(nameof(kind))   // meaning: _ = "anything else"
    };

    public static Enemy SpawnRandom()
    {
        // meaning: Random.Shared = a ready-made, thread-safe random generator. NextDouble() is in [0.0, 1.0).
        double roll = Random.Shared.NextDouble();

        // meaning: relational patterns (< 0.50) inside a switch. Arms are checked top to bottom.
        EnemyKind kind = roll switch
        {
            < 0.50 => EnemyKind.Slime,      // 50%
            < 0.80 => EnemyKind.Goblin,     // 30%
            < 0.95 => EnemyKind.Skeleton,   // 15%
            _      => EnemyKind.Dragon      //  5%
        };
        return Spawn(kind);
    }

    public int RollDamage()
    {
        bool crit = Random.Shared.NextDouble() < CritChance;
        return crit ? Attack * 2 : Attack;   // meaning: ternary: condition ? valueIfTrue : valueIfFalse
    }

    public void TakeDamage(int amount)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(amount);
        Hp = Math.Max(0, Hp - amount);
    }

    public string Describe() => $"[{Symbol}] {Kind} ({Hp} HP)";
}
```

Try it in `Program.cs`:

```csharp
using PocketQuest;

for (int i = 0; i < 5; i++)
{
    var enemy = Enemy.SpawnRandom();
    Console.WriteLine($"{enemy.Describe()} hits for {enemy.RollDamage()}");
}
```

## How it works

### enum

An enum gives names to a fixed set of choices, so you write `EnemyKind.Dragon` instead of a magic number like `3`. Underneath it's an `int`. Printing it gives the name (`Dragon`), and `(int)EnemyKind.Dragon` gives `3`.

An enum can't carry data. A goblin's stats live in the switch, not in the enum. For choices that carry data, C# 15 has union types (L8).

> [!PITFALL]
> C# lets you cast any int to an enum, so `(EnemyKind)42` is legal and simply holds 42. Don't trust enum values that came from outside your code without checking them.

### Switch expressions

```csharp
value switch { pattern => result, pattern => result, _ => fallback }
```

It's an **expression**: it produces a value you can assign or return, so a whole `if/else if` ladder becomes one short table. Arms are tested top to bottom, and the first match wins. That's why `< 0.80` means "between 0.50 and 0.80": anything below 0.50 already matched the first arm.

> [!PITFALL]
> If the arms don't cover every possible value, the compiler only **warns** (CS8509). At runtime, an unmatched value throws `SwitchExpressionException`. Always handle `_`, either with a fallback value or with a `throw`.

### static members

`Spawn` doesn't need an existing enemy; it *creates* one. So it's `static`: you call it on the type, `Enemy.Spawn(...)`. A **static factory method** combined with a **private constructor** is a common pattern. It forces every caller through the one place that knows the right stats.

> [!NOTE]
> A `static` method belongs to the class, not to one object. A static factory such as `Enemy.Spawn(...)` is a named way to build an object when a plain constructor wouldn't say enough.

### Random

`Random.Shared` is a shared generator you can use from anywhere. `Next(min, max)` returns an int where **min is inclusive and max is exclusive**. So `Next(5, 10)` gives 5 to 9.

### double and char

- `double` holds decimals with about 15 digits of precision. It's fine for chances and physics, but use `decimal` for money (`0.1 + 0.2 == 0.3` is `false` with `double`).
- `char` is a single character in **single quotes**: `'s'`. `"s"` is a `string`, which is a different type.

### File-scoped namespaces

`namespace PocketQuest;` at the top puts everything in the file into that namespace, without an extra level of braces and indentation. Don't name a type the same as its namespace (e.g. a class `PocketQuest` in namespace `PocketQuest`), or the compiler gets confused about which one you mean.

> [!CHALLENGE]
> 1. Add a fifth kind, `Bat`, with low HP, high crit chance and the symbol `'b'`. What does the compiler tell you about `Spawn` before you add its arm?
> 2. Change `SpawnRandom` so bats appear 20% of the time. Make sure the percentages still add up to 100.

> [!CHECK]
> - Why is `Spawn` static, and why is the constructor private?
> - What happens at compile time and at runtime if a switch expression has no `_` arm and nothing matches?
> - `Random.Shared.Next(5, 10)`: can it return 10?

## Checkpoint

L2 done: enemies with kinds, stats, weighted spawning and crits. Next: **L3, The battle loop**.
