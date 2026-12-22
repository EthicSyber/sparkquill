---
title: "L10: Extension members"
group: "Arc 2: Abstractions"
summary: Adding behavior to types you don't own.
---
## Why

`Random.Shared.NextDouble() < LootChance` appears all over the game. It means "30% of the time", but you have to work that out each time you read it. `Random.Shared.Chance(LootChance)` would say it. Only, `Random` belongs to .NET. You can't open it and add a method.

There's a second case. You'd like a health bar, `[######----]`, next to every character. `Character` *is* yours, but a bar made of `#` signs is about the console, not about being a character. Later in this track the same `Character` runs on a web server, where that makes no sense.

**Extension members** solve both. You write a method or property in a class of your own, and use it as if it belonged to the other type.

## Pseudocode

- `Random` gets `Chance(probability)` and `Pick(options)`.
- `string` gets `Counted(n)`: "1 turn", "3 turns".
- `Character` gets `HpBar`, a property, in a file about display.
- `Weapon?` gets `NameOrFists`, which works even on `null`.
- Use them everywhere the longer version was.

## Walkthrough

This lesson starts from the end of L9.

### Step 1: `RandomExtensions.cs`

```csharp
namespace PocketQuest;

// Extension members live in a static class. The class name is hardly ever written.
public static class RandomExtensions
{
    // meaning: an extension block. Everything inside is added to Random, and `random` is the
    // object it's called on.
    extension(Random random)
    {
        // True this often: 0.3 is 30% of the time.
        public bool Chance(double probability) => random.NextDouble() < probability;

        public T Pick<T>(IReadOnlyList<T> options)
        {
            ArgumentOutOfRangeException.ThrowIfZero(options.Count);
            return options[random.Next(options.Count)];
        }
    }
}
```

The `extension(Random random)` block names the type you're adding to, and gives you a name for the object. Inside, you write ordinary members.

Now use it. In `Enemy.cs`, `Hero.cs` and `Program.cs`, every `Random.Shared.NextDouble() < X` becomes `Random.Shared.Chance(X)`:

```csharp
bool elite = Random.Shared.Chance(EliteChance);
```

```csharp
return isElite || Random.Shared.Chance(LootChance) ? drop : null;
```

There are eight. Your editor's Find will take you to each one.

### Step 2: `TextExtensions.cs`

```csharp
namespace PocketQuest;

public static class TextExtensions
{
    extension(string word)
    {
        // "turn".Counted(1) is "1 turn", and "turn".Counted(3) is "3 turns".
        public string Counted(int count) => count == 1 ? $"1 {word}" : $"{count} {word}s";
    }
}
```

In `StatusEffects.cs`, this replaces `{left} {(left == 1 ? "turn" : "turns")}`:

```csharp
messages.Add($"{effect.Name} deals {effect.DamagePerTurn} damage ({"turn".Counted(left)} left).");
```

And in `Program.cs`:

```csharp
Console.WriteLine($"{effect.Name}! {effect.DamagePerTurn} damage a turn for {"turn".Counted(effect.TurnsLeft)}.");
```

```csharp
Console.WriteLine($"You beat {"foe".Counted(kills)}.");
```

```csharp
Console.WriteLine($"Your things are worth {hero.Bag.TotalValue() + hero.Weapons.TotalValue()}g. You have {"potion".Counted(hero.Bag.CountOf<Potion>())} left.");
```

It says `foe` because `"enemy".Counted(2)` would be "2 enemys". The method only knows one rule of English, so give it words that follow it.

### Step 3: `DisplayExtensions.cs`

```csharp
namespace PocketQuest;

// How things look in the console. The game's own classes don't need to know.
public static class DisplayExtensions
{
    private const int BarWidth = 10;

    extension(Character character)
    {
        // meaning: an extension PROPERTY. It's worked out each time: an extension can't store anything.
        public string HpBar
        {
            get
            {
                // Round up, so anyone still alive shows at least one #.
                int filled = (int)Math.Ceiling(BarWidth * (double)character.Hp / character.MaxHp);
                return $"[{new string('#', filled)}{new string('-', BarWidth - filled)}]";
            }
        }
    }

    // meaning: Weapon? = this one may be called on null.
    extension(Weapon? weapon)
    {
        public string NameOrFists => weapon?.Name ?? "bare fists";
    }
}
```

In `Hero.Describe`, `{EquippedWeapon?.Name ?? "bare fists"}` becomes `{EquippedWeapon.NameOrFists}`. In `Program.cs`, the line that shows both fighters becomes two:

```csharp
Console.WriteLine($"\n{hero.HpBar} {hero.Describe()}");
```

```csharp
Console.WriteLine($"{enemy.HpBar} {enemy.Describe()}");
```

`Hero` and `Enemy` both get the bar, because both are a `Character`.

Run it:

```text
A wild [k] Skeleton (25/25 HP) appears!

[##########] Ari: 30/30 HP, bare fists
[##########] [k] Skeleton (25/25 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
You hit the Skeleton for 12.
The Skeleton hits you for 5.
Bleed! 1 damage a turn for 4 turns.
Bleed deals 1 damage (3 turns left).

[########--] Ari: 24/30 HP, bleed 3, bare fists
[######----] [k] Skeleton (13/25 HP)
1) Attack  2) Bag  3) Weapons  4) Run > 1
```

### Step 4: The lab (a scratch `Program.cs`; keep your real one safe)

```csharp
using PocketQuest;

var ari = new Hero("Ari", 30);
foreach (int damage in new[] { 0, 10, 19, 1 })
{
    ari.TakeDamage(damage);
    Console.WriteLine($"{ari.HpBar} {ari}");
}

Weapon? nothing = null;
Console.WriteLine(nothing.NameOrFists);                // no crash: the extension gets the null
Console.WriteLine("turn".Counted(1) + ", " + "turn".Counted(3));

// The same call, written the way the compiler sees it.
Console.WriteLine(TextExtensions.Counted("turn", 3));

int hits = 0;
for (int i = 0; i < 100_000; i++)
    if (Random.Shared.Chance(0.3)) hits++;
Console.WriteLine($"Chance(0.3) was true {hits / 1000.0:F1}% of the time");
Console.WriteLine(Random.Shared.Pick(["Goblin", "Slime", "Skeleton"]));

// The type's own members always win.
Console.WriteLine("Rusty Dagger".Older());
Console.WriteLine("Rusty Dagger".ToUpper());

static class Demo
{
    // The older form: a static method whose first parameter says "this".
    public static string Older(this string text) => $"old {text}";

    extension(string text)
    {
        public string ToUpper() => "never called";
    }
}
```

```text
[##########] Ari: 30/30 HP, bare fists
[#######---] Ari: 20/30 HP, bare fists
[#---------] Ari: 1/30 HP, bare fists
[----------] Ari: 0/30 HP, bare fists
bare fists
1 turn, 3 turns
3 turns
Chance(0.3) was true 30.2% of the time
Skeleton
old Rusty Dagger
RUSTY DAGGER
```

`Pick` and the percentage change from run to run.

## How it works

### Nothing is really added

`Random` hasn't changed. When the compiler sees `"turn".Counted(3)`, it looks for `Counted` on `string`, doesn't find it, and then looks through the extensions it can see. It turns your call into an ordinary static one: `TextExtensions.Counted("turn", 3)`. The lab calls it both ways and gets the same answer.

Three things follow from that:

- **The type's own members win.** The lab's own `ToUpper` is never called, because `string` already has one. There's no warning. If a later version of .NET gives `Random` its own `Chance(double)`, your calls quietly switch to it.
- **You can call one on `null`.** `nothing.NameOrFists` works, because `nothing` is only passed as a value. A normal member would throw a `NullReferenceException`. Only do this when the name makes it obvious, as `NameOrFists` does.
- **You can't reach private or protected parts.** An extension is outside code. `Hp` has a protected setter, so an extension that tries `character.Hp = character.MaxHp` gets:

```text
error CS0272: The property or indexer 'Character.Hp' cannot be used in this context because the set accessor is inaccessible
```

An extension can't store anything either. `public int Luck { get; set; }` in the block gives `CS9282: This member is not allowed in an extension block`. Extension properties are always worked out from what's there.

### The `using` matters

Extensions are found through their **namespace**. Leave `using PocketQuest;` out of a file, and:

```text
error CS1061: 'string' does not contain a definition for 'Counted' and no accessible extension method 'Counted' accepting a first argument of type 'string' could be found (are you missing a using directive or an assembly reference?)
```

That last question is the clue. `Where`, `Select` and the rest of LINQ (L12) are extensions too, from `System.Linq`.

### The older form

Extension blocks arrived in C# 14. Before that there were only extension **methods**, with `this` in front of the first parameter. You'll see them in nearly all existing code, and they still work:

```csharp
public static bool Chance(this Random random, double probability) => random.NextDouble() < probability;
```

| | `this` parameter | Extension block |
|---|---|---|
| Methods | yes | yes |
| Properties | no | yes |
| Static members, such as `Weapon.Something` | no | yes |
| How you call it | the same | the same |

You don't need to rewrite old ones. Use blocks for new code.

### When not to

> [!PITFALL]
> **Don't use an extension to avoid changing your own class.** If `Heal` were an extension, `Hp` would need a public setter for it to work, and then anyone could set HP to anything. When a method needs a class's private parts or protects its rules, it's a member. When it only *looks at* public parts, and only some users of the class want it, an extension is fine.

> [!PITFALL]
> **Common types are crowded.** An extension on `string`, `int` or `object` appears in the editor's suggestions for every string in the program. `"Ari".Counted(3)` compiles, and gives "3 Aris". Keep them few, and name them so they'd be hard to misuse.

> [!INTERVIEW]
> "What's an extension method?" A static method that's called as if it were a member of its first parameter's type. The type isn't changed, the choice is made by the compiler, and the type's own members always win. The best-known example is LINQ. Mentioning that C# 14 added extension properties and blocks shows you keep up.

> [!CHALLENGE]
> 1. Add an extension property `IsInDanger` to `Character`: alive, with less than a quarter of its HP.
> 2. Add a `Listed` property to `IReadOnlyList<string>`, so `["North", "East", "West"]` gives "North, East and West". What should an empty list give?
> 3. Think about it: `Describe()` is a member of `Character`, but `HpBar` is an extension. Is that the right way round?

> [!CHECK]
> - You didn't change `Random`. So what does `Random.Shared.Chance(0.3)` really call?
> - What happens if your extension has the same name and parameters as one of the type's own methods?
> - Why can `NameOrFists` be used on `null`?
> - Why can't an extension property have a value of its own?

## Solution: danger, and a list in words

Try the challenge before reading this.

**1.** In the `Character` block of `DisplayExtensions.cs`:

```csharp
public bool IsInDanger => character.IsAlive && character.Hp * 4 < character.MaxHp;
```

At 8/30 HP it's `False`, and at 7/30 it's `True`. `Hp * 4 < MaxHp` avoids dividing whole numbers, which would throw the fraction away: `30 / 4` is 7, not 7.5.

**2.** A new block in the same class:

```csharp
extension(IReadOnlyList<string> words)
{
    // ["a", "b", "c"] becomes "a, b and c".
    public string Listed => words.Count switch
    {
        0 => "nothing",
        1 => words[0],
        _ => $"{string.Join(", ", words.Take(words.Count - 1))} and {words[^1]}"
    };
}
```

```text
North, East and West
North
nothing
```

It works on arrays, on `List<string>`, and on anything else that's an `IReadOnlyList<string>`. "nothing" is one good answer for an empty list. An empty string is another, if you'd rather decide where you use it.

**3.** It's a fair question. `Describe` is about display too. But it's also `virtual`: heroes and enemies need different versions, and an extension can't be overridden. That's a good reason for it to be a member.

## Checkpoint

L10 done: extensions on `Random`, `string`, `Character` and `Weapon?`, and health bars in every fight. Next: **L11, The world has stuff**, where the endless fights become a dungeon you can walk around.
