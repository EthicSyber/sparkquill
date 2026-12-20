---
title: "L3: The battle loop"
group: "Arc 1: Objects First"
summary: while loops, reading input, int.TryParse with out, switch statements, break vs continue, and const.
---
## Why

Now the hero and enemies need to actually fight. The game loops: an enemy appears, the player picks an action each turn, and that repeats until the enemy or the hero falls. Then the next enemy appears, in an endless dungeon.

## Pseudocode

- Outer loop: while the hero is alive and hasn't fled, spawn an enemy.
- Inner loop: while both are alive, show the status and ask for 1) Attack, 2) Potion, 3) Run.
- Bad input: say so and ask again; the enemy doesn't get a turn.
- After the player's move, a living enemy hits back.
- Count kills, and print a summary at the end.

## Code

Replace `Program.cs` (first add `TrySpendGold` to `Hero` if you didn't finish the L1 challenge):

```csharp
using PocketQuest;

const int PotionCost = 10;   // meaning: const = a compile-time constant; it can never change
const int PotionHeal = 10;

var hero = new Hero("Ari", maxHp: 30);
hero.AddGold(20);
int kills = 0;
bool fled = false;

while (hero.IsAlive && !fled)                           // outer loop: one enemy per pass
{
    var enemy = Enemy.SpawnRandom();
    Console.WriteLine($"\nA wild {enemy.Describe()} appears!");

    while (hero.IsAlive && enemy.IsAlive && !fled)      // inner loop: one turn per pass
    {
        Console.WriteLine($"\n{hero.Status()}   vs   {enemy.Describe()}");
        Console.Write($"1) Attack  2) Potion ({PotionCost}g)  3) Run > ");

        // meaning: string? = "a string or null". ReadLine returns null at end of input.
        string? input = Console.ReadLine();

        // meaning: TryParse returns true/false; on success the number lands in the `out` variable.
        if (!int.TryParse(input, out int choice))
        {
            Console.WriteLine("Type 1, 2 or 3.");
            continue;   // meaning: skip the rest of this turn and loop again
        }

        // meaning: switch statement: runs one block of code. Each case must end in break/continue/return/throw.
        switch (choice)
        {
            case 1:
                enemy.TakeDamage(6);
                Console.WriteLine($"You hit the {enemy.Kind} for 6.");
                break;            // leaves the SWITCH; the code below it still runs
            case 2:
                if (!hero.TrySpendGold(PotionCost))
                {
                    Console.WriteLine("Not enough gold!");
                    continue;     // a wasted choice; the enemy doesn't attack
                }
                hero.Heal(PotionHeal);
                Console.WriteLine($"Glug glug. +{PotionHeal} HP.");
                break;
            case 3:
                Console.WriteLine("You flee!");
                fled = true;
                continue;         // back to the loop condition, which now sees fled
            default:
                Console.WriteLine("Type 1, 2 or 3.");
                continue;
        }

        if (enemy.IsAlive)
        {
            int hit = enemy.RollDamage();
            hero.TakeDamage(hit);
            Console.WriteLine($"The {enemy.Kind} hits you for {hit}.");
        }
    }

    if (!enemy.IsAlive)
    {
        kills++;
        hero.AddGold(enemy.GoldReward);
        Console.WriteLine($"Victory! +{enemy.GoldReward}g");
    }
}

Console.WriteLine(hero.IsAlive ? $"\nYou escaped with {hero.Gold}g." : "\nYou have fallen...");
Console.WriteLine($"Enemies defeated: {kills}");
```

## How it works

### Loops

`while (condition) { }` checks the condition before each pass. C# also has `for (int i = 0; i < n; i++)`, `foreach (var x in items)` and `do { } while (condition);` (which always runs at least once). The condition must be a real `bool`. There's no truthiness, so `while (enemy)` doesn't compile.

### Reading input safely

`Console.ReadLine()` returns `string?`, which means it can be `null`. Never call `int.Parse` on user input, because it throws on `"abc"`. Use `int.TryParse(input, out int choice)` instead:

- It returns `true` and puts the number in `choice`, or it returns `false`.
- `out int choice` declares the variable right there in the call.
- It accepts `null` safely and just returns `false`.

> [!PYTHON]
> Python's version is `try: n = int(s) except ValueError: ...`. C# prefers the **Try pattern**, `bool TryX(..., out result)`, because failing on bad user input is *expected*, and exceptions are slow and noisy for expected cases. You already wrote one: `TrySpendGold`.

### The `break` trap

This is the most important thing in this lesson. **Inside a `switch`, `break` leaves the switch, not the loop.**

```csharp
case 3:
    Console.WriteLine("You flee!");
    break;      // ❌ leaves only the switch. The enemy attacks and the fight goes on!
```

`continue`, on the other hand, applies to the loop around the switch. That's why the working version sets `fled = true` and then uses `continue`. The loop condition sees the flag and both loops end.

> [!PITFALL]
> In C# every `case` must end with `break`, `continue`, `return` or `throw`. If one doesn't, it's a compile error, so there's no accidental fall-through into the next case like in C or JavaScript.

### switch statement vs switch expression

- **Switch expression** (L2): produces a *value*. `var x = kind switch { ... };`
- **Switch statement** (here): runs *actions*. `switch (choice) { case 1: ...; break; }`

Use a switch when you're choosing between fixed values like 1, 2 and 3. Use `if`/`else` when each branch tests a different condition.

### const

`const int PotionCost = 10;` names a magic number. The compiler copies the value into every place it's used, so it must be known at compile time. A value computed at runtime (like `DateTime.Now`) can't be `const`; use `readonly` for that.

> [!CHALLENGE]
> 1. Make the hero's attack a `const int HeroAttack = 6;` and use it in case 1, so the number appears once.
> 2. Print a different final message for "fled" and for "fell", and show how many turns the whole run took.

> [!CHECK]
> - Inside a switch inside a loop, what does `break` exit? What does `continue` do?
> - Why `int.TryParse` instead of `int.Parse` for user input?
> - Why doesn't the enemy attack when the player types `abc`?

## Checkpoint

L3 done: an endless dungeon with input handling, a working flee, potions and a kill counter. Next: **L4, Value vs reference**.
