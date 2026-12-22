---
title: "L5: Nothing is something"
group: "Arc 1: Objects First"
summary: Nullable reference types, ?. and ??, ??=, int? vs string?, the is declaration pattern, and short-circuit ||.
labs: [pocket-quest-objects-first]
---
## Why

Enemies should sometimes drop a weapon, and the hero should be able to equip one. But a hero might have **no** weapon, and an enemy might drop **nothing**. "Nothing" needs a type of its own, so the compiler can stop you from using a weapon that isn't there.

## Pseudocode

- A `Weapon` record has a name and an attack bonus.
- The hero has an `EquippedWeapon` that may be empty. Attack = base 6 + the weapon's bonus (0 bare-handed).
- `EquipIfBetter` equips a weapon only if it's strictly better, and says whether it did.
- Each enemy kind may drop a weapon: 30% of the time, and always for elites.
- Remember the first weapon found in the run, then print it at the end.

## Code

### Step 1: `Weapon.cs`

```csharp
namespace PocketQuest;

public record Weapon(string Name, int Bonus);
```

### Step 2: Hero gets a weapon slot (`Hero.cs`)

Add these to the class. Group constants first, then stored properties, then computed ones:

```csharp
private const int BaseAttack = 6;

// meaning: Weapon? = "a Weapon or null". Plain Weapon would mean "never null".
public Weapon? EquippedWeapon { get; private set; }

// meaning: ?. = "if EquippedWeapon is null, the whole thing is null"; ?? = "if null, use 0".
public int Attack => BaseAttack + (EquippedWeapon?.Bonus ?? 0);

public bool EquipIfBetter(Weapon weapon)
{
    ArgumentNullException.ThrowIfNull(weapon);
    if (EquippedWeapon is not null && EquippedWeapon.Bonus >= weapon.Bonus)
        return false;                 // >= : an equal weapon is NOT an upgrade
    EquippedWeapon = weapon;
    return true;
}

public string Status() => $"{Name}: {Hp}/{MaxHp} HP, {EquippedWeapon?.Name ?? "bare fists"}";
```

### Step 3: Enemies drop loot (`Enemy.cs`)

```csharp
private const double LootChance = 0.30;

public Weapon? Loot { get; }

// in the constructor:
Loot = RollLoot(kind, isElite);

private static Weapon? RollLoot(EnemyKind kind, bool isElite)
{
    Weapon? drop = kind switch
    {
        EnemyKind.Goblin   => new Weapon("Rusty Dagger", 2),
        EnemyKind.Skeleton => new Weapon("Bone Sword", 4),
        EnemyKind.Dragon   => new Weapon("Dragon Fang", 10),
        _ => null                      // slimes carry nothing
    };
    // meaning: || short-circuits. If isElite is true, NextDouble() is never called.
    return isElite || Random.Shared.NextDouble() < LootChance ? drop : null;
}
```

### Step 4: Pick up loot in the battle loop (`Program.cs`)

```csharp
Weapon? firstFind = null;

// ... in the victory block:
if (enemy.Loot is Weapon loot)        // meaning: declaration pattern: null check + new variable
{
    Console.WriteLine($"It dropped a {loot.Name} (+{loot.Bonus})!");
    Console.WriteLine(hero.EquipIfBetter(loot) ? "Equipped!" : "You keep your current weapon.");
    firstFind ??= loot;               // meaning: assign only if firstFind is still null
}

// ... at the end:
Console.WriteLine($"First weapon found: {firstFind?.Name ?? "nothing"}");
```

Also change the attack case to use `hero.Attack` instead of the fixed 6.

## How it works

### Nullable reference types

With `<Nullable>enable</Nullable>` on (it is, by default):

- `Weapon` means **never null**. The compiler warns if you might assign null to it.
- `Weapon?` means **might be null**. The compiler warns (CS8602) if you use it without checking first.

These are compile-time **warnings**, not runtime checks. Ignore them and you get a `NullReferenceException` at runtime. Turn them into errors in the `.csproj` with `<WarningsAsErrors>nullable</WarningsAsErrors>`.

> [!NOTE]
> `Weapon?` says "this may be null", and the compiler checks every use on every build.

### Flow analysis

After a null check, the compiler knows the value isn't null:

```csharp
if (EquippedWeapon is not null && EquippedWeapon.Bonus >= weapon.Bonus)   // no warning on .Bonus
```

### The null operators

| Operator | Meaning | Example |
|---|---|---|
| `a?.b` | `a.b`, or `null` if `a` is null | `EquippedWeapon?.Name` |
| `a ?? b` | `a`, or `b` if `a` is null | `name ?? "bare fists"` |
| `a ??= b` | set `a` to `b` only if `a` is null | `firstFind ??= loot` |
| `x is T t` | null check + type check + new variable | `if (enemy.Loot is Weapon loot)` |
| `x!` | "trust me, not null": switches the warning off | avoid it; every use needs a reason |

### `int?` vs `string?`: two mechanisms behind one symbol

`Bonus` is a plain `int`, which can never be null. So with no weapon, what's the **type** of `EquippedWeapon?.Bonus`? It's `int?`: the `?.` operator lifts the result so it has room for null.

```csharp
Weapon? w = null;
var a = w?.Bonus;        // int?  → null
// int b = w?.Bonus;     // ❌ CS0266: can't convert int? to int
int c = w?.Bonus ?? 0;   // int   → 0. ?? supplies the fallback AND unwraps int? to int
```

The two kinds of `?` are different things:

- `int?` is `Nullable<int>`, a real **struct** with a value and a `HasValue` flag.
- `string?` is still a plain reference; the `?` is only a compiler annotation.

### Short-circuit `||` and `&&`

`a || b` skips `b` when `a` is already true. `a && b` skips `b` when `a` is already false. Swapping the operands of `isElite || roll` gives the **same result**, but `roll || isElite` would roll the dice even for elites, where the roll can't change anything. Put the cheap, side-effect-free check first.

```csharp
if (weapon != null && weapon.Bonus > 5) { }   // swap the order → NullReferenceException
```

> [!PITFALL]
> `EquipIfBetter` written with `>` instead of `>=` "upgrades" to an equal weapon and returns `true`, which contradicts the method name. Read your conditions out loud against the name.

> [!INTERVIEW]
> "What's `int?`?" `Nullable<int>`, a struct. "Is `string?` the same?" No, it's an annotation the compiler checks; at runtime it's still just a `string` reference.

> [!CHALLENGE]
> 1. Give slimes a weak drop (`Sticky Club`, +1), so "elites always drop" really is always.
> 2. Predict the value **and the type** of `hero.EquippedWeapon?.Bonus` before anything is equipped, then check it with `Console.WriteLine` and by hovering in your editor.

> [!CHECK]
> - What's the type of `hero.EquippedWeapon?.Bonus`, and why can `Attack` still be a plain `int`?
> - Does `roll || isElite` give a different result from `isElite || roll`? What *does* differ?
> - What does `if (enemy.Loot is Weapon loot)` do in one step?
> - When (if ever) is `!` acceptable?

## Checkpoint

L5 done: weapons, loot drops, null-safe operators and `int?`. Next: **L6, Character base class**.
