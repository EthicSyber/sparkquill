---
title: "L6 Part 2: virtual and override"
group: "Arc 2: Abstractions"
summary: Polymorphism: one Describe() on Character that each subclass overrides.
---
## Why

Look at how the battle loop prints the two fighters:

```csharp
Console.WriteLine($"\n{hero.Status()}   vs   {enemy.Describe()}");
```

`Hero.Status()` and `Enemy.Describe()` do the same job, "show me this character in one line", under two different names. Both even build the same `{Hp}/{MaxHp} HP` part by hand. Now that both inherit from `Character`, that job belongs on `Character`: one method name that works for **any** character, where each kind of character can still say more about itself.

## Pseudocode

- `Character` gets a `Describe()` with a default body: `30/30 HP`.
- `Hero` replaces it with its own version: name, the default text, and the weapon.
- `Enemy` replaces it too: symbol, elite prefix, kind, and the default text in brackets.
- `Hero.Status()` disappears; the battle loop calls `Describe()` on both.
- A `List<Character>` can then describe a whole line-up without knowing who's who.

## Walkthrough

### Step 1: `Character.cs`, add a virtual method

Add these two members at the end of the class:

```csharp
// meaning: virtual = subclasses MAY replace this method with their own version (override).
// This body is the default: what a character looks like if a subclass doesn't say more.
public virtual string Describe() => $"{Hp}/{MaxHp} HP";

// meaning: override = replace a virtual method from the parent. ToString() is virtual on
// `object`, the parent of every class, so string interpolation like $"{hero}" now uses Describe().
public override string ToString() => Describe();
```

### Step 2: `Hero.cs`, replace `Status()`

Delete `Status()` and add:

```csharp
// meaning: override = this replaces Character.Describe for heroes.
// meaning: base.Describe() = call the PARENT's version: "30/30 HP". Python: super().describe()
public override string Describe() => $"{Name}: {base.Describe()}, {EquippedWeapon?.Name ?? "bare fists"}";
```

### Step 3: `Enemy.cs`, override `Describe()`

`Enemy` already has a `Describe()`. Add `override`, and let the parent build the HP part:

```csharp
public override string Describe()
{
    string prefix = IsElite ? "Elite " : "";
    return $"[{Stats.Symbol}] {prefix}{Kind} ({base.Describe()})";
}
```

### Step 4: `Program.cs`, one name for both

```csharp
Console.WriteLine($"\n{hero.Describe()}   vs   {enemy.Describe()}");
```

Run it. The game looks exactly as before, which is the point of a refactor:

```text
A wild [g] Goblin (17/17 HP) appears!

Ari: 30/30 HP, bare fists   vs   [g] Goblin (17/17 HP)
1) Attack  2) Potion (10g)  3) Run > 1
You hit the Goblin for 6.
The Goblin hits you for 4.
```

### Step 5: The lab (paste at the top of `Program.cs`, after `using PocketQuest;`, run it once, then delete it)

```csharp
List<Character> lineup = [new Hero("Ari", 30), Enemy.Spawn(EnemyKind.Goblin), Enemy.Spawn(EnemyKind.Dragon, elite: true)];
lineup[1].TakeDamage(5);
foreach (Character c in lineup)
    Console.WriteLine(c.Describe());   // each object runs ITS OWN Describe
Console.WriteLine($"Interpolation calls ToString: {lineup[0]}");
```

```text
Ari: 30/30 HP, bare fists
[g] Goblin (12/17 HP)
[D] Elite Dragon (160/160 HP)
Interpolation calls ToString: Ari: 30/30 HP, bare fists
```

Every variable in that loop is a `Character`, yet each line came out differently.

## How it works

### Polymorphism

In L6 Part 1, the **variable's** type decided what you could call: through a `Character` variable you can't call `Heal`. For a `virtual` method, the **object's** type decides which *version* runs. When `c.Describe()` runs, .NET looks at the actual object (a `Hero`, an `Enemy`) and calls that class's override. That's **polymorphism**, "many shapes": one call, the right behaviour for each kind of object.

It's what makes the lab's loop possible. The loop doesn't know or care what's in the list. When you add a `Boss` or an `Npc` later, it just needs its own `override`, and every loop, list and method that works with `Character` handles it with no changes.

### `virtual`, `override` and `abstract`

| Keyword | Where | Means |
|---|---|---|
| `virtual` | parent | "here's a default; subclasses may replace it" |
| `abstract` | parent (in an abstract class) | "no default; every subclass **must** provide one" |
| `override` | child | "this replaces the parent's virtual or abstract method" |
| `base.Method()` | child | "also run the parent's version" |

Choose `virtual` when there's a sensible default, as with `Describe()`. Choose `abstract` when there isn't one, as in this lesson's challenge.

### `ToString()` was virtual all along

Every class inherits from `object`, and `object.ToString()` is `virtual`. Its default prints the type's name, `PocketQuest.Hero`, which is useless. Overriding it means `$"{hero}"`, `Console.WriteLine(hero)` and the debugger's watch window all show something meaningful. Records (L4) write a `ToString()` override for you; classes don't.

> [!PYTHON]
> In Python **every** method can be overridden, and there's no keyword: a subclass just defines a method with the same name. C# makes both sides opt in: the parent says `virtual` ("this may change") and the child says `override` ("I'm changing it on purpose"). `ToString()` is C#'s `__str__`, and `base.Describe()` is `super().describe()`.

> [!PITFALL]
> **Forgetting `override`.** Write `public string Describe()` in `Hero`, without `override`, and it still compiles, with a warning:
>
> ```text
> warning CS0114: 'Hero.Describe()' hides inherited member 'Character.Describe()'. To make the current member override that implementation, add the override keyword. Otherwise add the new keyword.
> ```
>
> Now `Hero` has two unrelated methods that happen to share a name, and which one runs depends on the **variable's** type:
>
> ```csharp
> var hero = new Hero("Ari", 30);
> Character asCharacter = hero;
> Console.WriteLine(hero.Describe());          // Ari: 30/30 HP, bare fists
> Console.WriteLine(asCharacter.Describe());   // 30/30 HP     ← the same object!
> ```
>
> The lab's loop would print `30/30 HP` for the hero. Never ignore CS0114. Adding `new` instead silences the warning but keeps the hiding; it's almost never what you want.

> [!PITFALL]
> **Overriding a method that isn't `virtual`.** If `Character.Describe()` is a plain method, `override` in a subclass is an error: `CS0506: cannot override inherited member 'Character.Describe()' because it is not marked virtual, abstract, or override`. The parent decides what may be overridden.

### Why not make everything virtual?

A `virtual` method is a promise: "subclasses may change this, and my other code will still work when they do". Every virtual method is a place a subclass can break the parent's assumptions. `TakeDamage` stays non-virtual on purpose: the "HP never goes below 0" rule should hold for every character, and no subclass should be able to skip it. Make methods virtual when you have a reason to. Part 3 goes further with `sealed`.

> [!CHALLENGE]
> 1. Add `public abstract int RollAttack();` to `Character`. Then try `dotnet build`: what does the compiler say, and why?
> 2. Implement it in `Enemy` (hint: you already have a method that does this job under another name) and in `Hero`, where the hero hits for `Attack` with a 10% chance of a critical hit for double.
> 3. Change the battle loop to use `hero.RollAttack()` and `enemy.RollAttack()`.
> 4. Think about it: why is `RollAttack` abstract while `Describe` is virtual?

> [!CHECK]
> - In `Character c = hero; c.Describe();`, which version runs, and what decides that?
> - What's the difference between `virtual` and `abstract`?
> - What does `base.Describe()` do, and why use it in `Enemy.Describe()` rather than writing `{Hp}/{MaxHp} HP` again?
> - What does warning CS0114 mean, and what goes wrong if you ignore it?

## Solution: RollAttack

Try the challenge before reading this.

**1.** After adding the abstract method, the build fails until both subclasses provide one:

```text
error CS0534: 'Enemy' does not implement inherited abstract member 'Character.RollAttack()'
```

That's the point of `abstract`: the compiler won't let you forget.

**2.** `Character.cs`:

```csharp
// meaning: abstract method = no body here; every non-abstract subclass MUST override it.
public abstract int RollAttack();
```

`Enemy.cs`: rename `RollDamage` and add `override`. The body doesn't change:

```csharp
public override int RollAttack()
{
    bool crit = Random.Shared.NextDouble() < Stats.CritChance;
    return crit ? Stats.Attack * 2 : Stats.Attack;
}
```

`Hero.cs`:

```csharp
private const double CritChance = 0.10;

public override int RollAttack()
{
    bool crit = Random.Shared.NextDouble() < CritChance;
    return crit ? Attack * 2 : Attack;
}
```

**3.** `Program.cs`:

```csharp
case 1:
    int dealt = hero.RollAttack();
    enemy.TakeDamage(dealt);
    Console.WriteLine($"You hit the {enemy.Kind} for {dealt}.");
    break;
```

and `int hit = enemy.RollAttack();` for the enemy's turn.

**4.** Every character can be described, and "HP so far" is a sensible default, so `Describe` is `virtual`. There's no sensible default attack for "a character": a hero's depends on their weapon, an enemy's on its stats. Making it `abstract` forces every new kind of character to decide.

## Checkpoint

L6 Part 2 done: one `Describe()` on `Character`, overridden by `Hero` and `Enemy`; `ToString()` overridden; `Status()` gone; an abstract `RollAttack()` (if you did the challenge). Next: **L6 Part 3**, `sealed` and when inheritance is the wrong tool.
