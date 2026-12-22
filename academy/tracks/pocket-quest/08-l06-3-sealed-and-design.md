---
title: "L6 Part 3: sealed, and when not to inherit"
group: "Arc 2: Abstractions"
summary: Closing hierarchies with sealed, object's virtual methods, and composition over inheritance.
---
## Why

Slimes are about to become poisonous. A slime's hit can poison the hero, who then loses 2 HP at the start of each round for 3 rounds.

The first idea most people have is a new class: `PoisonedHero : Hero`. But follow that road for a minute. Skeletons will make heroes bleed, so you'd need `BleedingHero`. A hero who is poisoned **and** bleeding needs `PoisonedBleedingHero`. Enemies can be poisoned too: `PoisonedEnemy`, `PoisonedEliteEnemy`... Every new effect doubles the number of classes. Worse, a hero who drinks an antidote stops being poisoned, but an object can never change its class. Once it's created as a `PoisonedHero`, it stays one.

Poison is something a character **has** for a while, not something a character **is**. This lesson gives `Character` a small component that tracks effects, and closes the class hierarchy with `sealed` so nobody is tempted to grow it the wrong way.

## Pseudocode

- Mark `Hero` and `Enemy` as `sealed`: nothing may inherit from them.
- Seal `ToString()` on `Character`, so every character shows itself through `Describe()`.
- A `StatusEffect` record: name, damage per turn, turns left.
- A `StatusEffects` class that holds a character's effects: add, remove, check, and `Tick` (each effect hurts once and counts down).
- Every `Character` **has** a `StatusEffects`. `Describe()` lists active effects.
- Slimes sometimes poison on a hit; at the start of each round, the hero's effects tick.

## Walkthrough

### Step 1: `Hero.cs` and `Enemy.cs`, seal the classes

```csharp
// meaning: sealed class = no class may inherit from this one.
public sealed class Hero : Character
```

```csharp
public sealed class Enemy : Character
```

Try it: add a file with `public class Paladin : Hero { public Paladin() : base("Pal", 40) { } }` and build:

```text
error CS0509: 'Paladin': cannot derive from sealed type 'Hero'
```

Delete the file again. `Character` stays open (it's `abstract`, so it exists to be inherited from), but its two concrete kinds are now the end of the line.

### Step 2: `Character.cs`, seal `ToString()`

Change the `ToString` override from L6 Part 2:

```csharp
// meaning: sealed override = subclasses can't override ToString again; they change Describe instead.
public sealed override string ToString() => Describe();
```

If `Hero` now tries `public override string ToString() => "hero";`, the build stops:

```text
error CS0239: 'Hero.ToString()': cannot override inherited member 'Character.ToString()' because it is sealed
```

That guarantees `$"{character}"` and `character.Describe()` always agree, whoever writes the next subclass.

### Step 3: `StatusEffect.cs`, a new file

```csharp
namespace PocketQuest;

// meaning: a record, so an effect is a value: "Poison, 2 a turn, 3 turns left".
public record StatusEffect(string Name, int DamagePerTurn, int TurnsLeft);
```

### Step 4: `StatusEffects.cs`, the component

```csharp
namespace PocketQuest;

// A component: one job (tracking effects), owned by a Character.
// meaning: sealed = no class can inherit from this one.
public sealed class StatusEffects
{
    private readonly List<StatusEffect> _active = [];

    public bool Any => _active.Count > 0;

    public bool Has(string name) => _active.Exists(e => e.Name == name);

    // Adding an effect you already have restarts it instead of stacking a second copy.
    public void Add(StatusEffect effect)
    {
        ArgumentNullException.ThrowIfNull(effect);
        _active.RemoveAll(e => e.Name == effect.Name);
        _active.Add(effect);
    }

    public bool Remove(string name) => _active.RemoveAll(e => e.Name == name) > 0;

    // One turn passes: each effect hurts its owner once, then counts down.
    public List<string> Tick(Character owner)
    {
        List<string> messages = [];
        for (int i = _active.Count - 1; i >= 0; i--)
        {
            StatusEffect effect = _active[i];
            owner.TakeDamage(effect.DamagePerTurn);
            int left = effect.TurnsLeft - 1;
            if (left == 0)
            {
                _active.RemoveAt(i);
                messages.Add($"{effect.Name} deals {effect.DamagePerTurn} damage and wears off.");
            }
            else
            {
                _active[i] = effect with { TurnsLeft = left };
                messages.Add($"{effect.Name} deals {effect.DamagePerTurn} damage ({left} {(left == 1 ? "turn" : "turns")} left).");
            }
        }
        return messages;
    }

    public override string ToString() => string.Join(", ", _active.Select(e => $"{e.Name.ToLowerInvariant()} {e.TurnsLeft}"));
}
```

The loop runs **backwards** (from the last index down to 0) because it may remove items as it goes. Removing item 2 while walking forwards would shift item 3 into slot 2, and the loop would skip it.

### Step 5: `Character.cs`, give every character the component

```csharp
public bool IsAlive => Hp > 0;

// meaning: composition = a Character HAS a StatusEffects, instead of being a PoisonedCharacter.
public StatusEffects Effects { get; } = new();
```

And make the default description mention active effects:

```csharp
public virtual string Describe() => Effects.Any ? $"{Hp}/{MaxHp} HP, {Effects}" : $"{Hp}/{MaxHp} HP";
```

`Hero` and `Enemy` both call `base.Describe()`, so they pick this up with no changes.

### Step 6: `Enemy.cs`, poisonous slimes

```csharp
private const double PoisonChance = 0.30;
```

```csharp
// Slimes are poisonous: sometimes a hit leaves poison behind.
public StatusEffect? RollEffect() =>
    Kind == EnemyKind.Slime && Random.Shared.NextDouble() < PoisonChance
        ? new StatusEffect("Poison", 2, 3)
        : null;
```

### Step 7: `Program.cs`, effects tick each round

At the top of the inner battle loop, before the status line:

```csharp
while (hero.IsAlive && enemy.IsAlive && !fled)
{
    foreach (string message in hero.Effects.Tick(hero))
        Console.WriteLine(message);
    if (!hero.IsAlive) break;
```

And after the enemy hits:

```csharp
Console.WriteLine($"The {enemy.Kind} hits you for {hit}.");
if (enemy.RollEffect() is StatusEffect effect)
{
    hero.Effects.Add(effect);
    Console.WriteLine($"{effect.Name}! {effect.DamagePerTurn} damage a turn for {effect.TurnsLeft} turns.");
}
```

Run it until a slime gets lucky:

```text
A wild [s] Slime (10/10 HP) appears!

Ari: 30/30 HP, bare fists   vs   [s] Slime (10/10 HP)
1) Attack  2) Potion (10g)  3) Run > 1
You hit the Slime for 6.
The Slime hits you for 2.
Poison! 2 damage a turn for 3 turns.
Poison deals 2 damage (2 turns left).

Ari: 26/30 HP, poison 2, bare fists   vs   [s] Slime (4/10 HP)
1) Attack  2) Potion (10g)  3) Run > 1
You hit the Slime for 6.
Victory! +8g

A wild [k] Skeleton (25/25 HP) appears!
Poison deals 2 damage (1 turn left).
```

The poison outlives the slime and carries into the next fight, because it belongs to the hero, not to the battle.

### Step 8: The lab (paste at the top of `Program.cs`, after `using PocketQuest;`, run it once, then delete it)

```csharp
var tester = new Hero("Ari", 30);
tester.Effects.Add(new StatusEffect("Poison", 2, 3));
Console.WriteLine(tester);
for (int turn = 1; turn <= 3; turn++)
{
    foreach (string message in tester.Effects.Tick(tester))
        Console.WriteLine($"  turn {turn}: {message}");
    Console.WriteLine($"  {tester}");
}
```

```text
Ari: 30/30 HP, poison 3, bare fists
  turn 1: Poison deals 2 damage (2 turns left).
  Ari: 28/30 HP, poison 2, bare fists
  turn 2: Poison deals 2 damage (1 turn left).
  Ari: 26/30 HP, poison 1, bare fists
  turn 3: Poison deals 2 damage and wears off.
  Ari: 24/30 HP, bare fists
```

The same `tester` object was poisoned and then wasn't. Its class never changed; one of its parts did.

## How it works

### `sealed`, two ways

| Where | Means | Error if broken |
|---|---|---|
| `sealed class Hero` | nothing may inherit from `Hero` | CS0509 |
| `sealed override string ToString()` | this override is final; subclasses may not override it again | CS0239 |

A class is a promise to everyone who inherits from it: "my methods will keep working however you extend me". Keeping that promise is real work, so only make a class open to inheritance when you've designed it for that. `sealed` says "I haven't, so don't". It also helps the runtime: calls on a sealed class never have to look for an override, so .NET can call them directly.

> [!TIP]
> A good default for classes you write in an application: `sealed`, unless the class is `abstract` or you've decided it should be a base class. Removing `sealed` later is easy and breaks nobody; adding it later breaks every class that already inherits.

### Every class inherits from `object`

`object` gives every class a handful of methods, and three of them are `virtual`:

| Method | Default for a class | Who overrides it in Pocket Quest |
|---|---|---|
| `ToString()` | the type's name, `PocketQuest.Hero` | `Character` (sealed), `StatusEffects` |
| `Equals(object?)` | **reference** equality: the same object? | records, automatically |
| `GetHashCode()` | a number for the object's identity | records, automatically |

For characters, reference equality is exactly right. Two goblins with the same HP are still two different goblins: hitting one mustn't hurt the other. Records are the opposite: two `Weapon("Bone Sword", 4)` values are interchangeable, so records compare their contents.

### `Equals` and `GetHashCode` go together

A `HashSet` or a `Dictionary` doesn't compare every item with `Equals`. It first uses `GetHashCode()` to pick a bucket, and only compares items in the same bucket. So there's a rule: **if two objects are `Equals`, they must return the same hash code.** Override `Equals` without `GetHashCode`, and equal objects land in different buckets and never get compared. This lab shows records doing it right and a class doing it wrong:

```csharp
// A class version of Weapon that overrides Equals but forgets GetHashCode.
public class WeaponClass(string name, int bonus)
{
    public string Name { get; } = name;
    public int Bonus { get; } = bonus;

    public override bool Equals(object? obj) =>
        obj is WeaponClass other && other.Name == Name && other.Bonus == Bonus;
}
```

```csharp
var sword1 = new Weapon("Bone Sword", 4);
var sword2 = new Weapon("Bone Sword", 4);
Console.WriteLine($"Records: {sword1 == sword2}, {sword1.GetHashCode() == sword2.GetHashCode()}");
HashSet<Weapon> chest = [sword1, sword2];
Console.WriteLine($"Weapons in the chest: {chest.Count}");

var goblin1 = Enemy.Spawn(EnemyKind.Goblin);
var goblin2 = Enemy.Spawn(EnemyKind.Goblin);
Console.WriteLine($"Two goblins: {goblin1.Describe()} and {goblin2.Describe()}, equal? {goblin1.Equals(goblin2)}");

var c1 = new WeaponClass("Bone Sword", 4);
var c2 = new WeaponClass("Bone Sword", 4);
HashSet<WeaponClass> broken = [c1, c2];
Console.WriteLine($"Class with Equals only: {c1.Equals(c2)}, but the set holds {broken.Count}");
```

```text
Records: True, True
Weapons in the chest: 1
Two goblins: [g] Goblin (17/17 HP) and [g] Goblin (17/17 HP), equal? False
Class with Equals only: True, but the set holds 2
```

The compiler warns about it too: `warning CS0659: 'WeaponClass' overrides Object.Equals(object o) but does not override Object.GetHashCode()`. When you want value equality, use a record and let the compiler write both methods. If you must write them yourself, base the hash on the same fields `Equals` compares: `HashCode.Combine(Name, Bonus)`.

### The "is-a" test, and why it isn't enough

Inheritance should pass the **is-a** test: a hero *is a* character, a goblin *is a* character. `PoisonedHero` seems to pass ("a poisoned hero is a hero") but fails three other tests:

1. **Does it last for the object's whole life?** A class is fixed when the object is created. Poison wears off; "hero" doesn't.
2. **Do the variations combine?** Poisoned, bleeding, elite, armoured... with subclasses, every combination needs its own class. With components, combinations are free.
3. **Can it be swapped at run time?** The `Effects` list can hold anything at any moment. A class can't.

When any answer is "no", reach for **composition**: give the class a part (a property holding another object) that does the varying job. Pocket Quest was already doing this: `IsElite` is a flag and `EquippedWeapon` is a part, not `EliteEnemy` or `SwordHero` subclasses.

### The fragile base class problem

Inheritance couples a subclass to the **inside** of its parent, not just its public methods. Suppose `Character` had a `virtual` `TakeDamage`, and an `ArmouredEnemy` overrode it to subtract 2 from every hit. Later someone changes `StatusEffects.Tick` to lower `Hp` directly, skipping `TakeDamage`. Nothing in `ArmouredEnemy` changed, but armour now blocks poison differently from swords. The parent changed in a way that looked private, and a subclass broke.

That's the **fragile base class problem**: the more a subclass relies on how its parent works inside, the more any change to the parent can break it. Keeping `TakeDamage` non-virtual (L6 Part 2), sealing `ToString`, and sealing the concrete classes all shrink the surface subclasses can depend on.

> [!PITFALL]
> **Removing items in a forward `for` loop.** `for (int i = 0; i < list.Count; i++) if (done) list.RemoveAt(i);` skips the item after every removal, because everything after it shifts down one place. Loop backwards, as `Tick` does, or use `list.RemoveAll(e => …)`. A `foreach` is worse: changing a `List` inside `foreach` throws `InvalidOperationException: Collection was modified`.

> [!INTERVIEW]
> "Inheritance or composition?" Inheritance for a true, permanent is-a relationship where the subclass can be used anywhere the parent is expected (`Hero` for `Character`). Composition for behaviour that varies, combines or changes at run time (effects, equipment, AI strategies). "Favour composition over inheritance" doesn't mean never inherit; it means inheritance must earn its place. Bonus points for mentioning the fragile base class problem and `sealed` by default.

> [!CHALLENGE]
> 1. Skeletons should sometimes cause **Bleed**: 1 damage a turn for 4 turns, with a 25% chance. Change `RollEffect` so slimes poison and skeletons bleed. (A `switch` expression with `when` is neat here.)
> 2. Right now, being poisoned again restarts the poison at 3 turns. Change `Add` so a repeated effect **adds** its turns instead, up to a maximum of 6.
> 3. Think about it: `StatusEffects` is `sealed`. If a teammate wanted a `StatusEffects` that also logs every tick to a file, how could they get that without inheriting from it?

> [!CHECK]
> - What's the difference between `sealed class` and `sealed override`?
> - Why is `PoisonedHero : Hero` a poor design, even though "a poisoned hero is a hero" sounds right?
> - Two `new Hero("Ari", 30)` objects: does `Equals` say they're equal? Two `new Weapon("Bone Sword", 4)`? Why the difference?
> - What goes wrong in a `HashSet` when a class overrides `Equals` but not `GetHashCode`?

## Solution: Bleed and stacking

Try the challenge before reading this.

**1.** `Enemy.cs`:

```csharp
private const double BleedChance = 0.25;
```

```csharp
public StatusEffect? RollEffect() => Kind switch
{
    EnemyKind.Slime when Random.Shared.NextDouble() < PoisonChance => new StatusEffect("Poison", 2, 3),
    EnemyKind.Skeleton when Random.Shared.NextDouble() < BleedChance => new StatusEffect("Bleed", 1, 4),
    _ => null
};
```

`Program.cs` doesn't change: it already prints the effect's own name, and `Tick` already handles any number of effects at once.

**2.** `StatusEffects.cs`:

```csharp
private const int MaxTurns = 6;

// Adding an effect you already have adds its turns, up to MaxTurns.
public void Add(StatusEffect effect)
{
    ArgumentNullException.ThrowIfNull(effect);
    StatusEffect? current = _active.Find(e => e.Name == effect.Name);
    if (current is not null)
    {
        _active.Remove(current);
        effect = effect with { TurnsLeft = Math.Min(MaxTurns, current.TurnsLeft + effect.TurnsLeft) };
    }
    _active.Add(effect);
}
```

Three poisons and a bleed in a row give `Ari: 30/30 HP, poison 6, bleed 4, bare fists`. `_active.Remove(current)` finds the item to remove with `Equals`, and because `StatusEffect` is a record, that compares the contents.

**3.** By composition again: write a `LoggingStatusEffects` class that **has** a `StatusEffects` inside it and forwards each call, writing a log line around `Tick`. Or, once you've met interfaces in the next lesson, define what a status-effect tracker can do as an interface and let both classes implement it.

## Checkpoint

L6 Part 3 done: `Hero` and `Enemy` sealed, `ToString()` sealed on `Character`, a `StatusEffects` component on every character, and poisonous slimes. Next: **L7, Interfaces**, where things that aren't characters at all (a crate, a potion) join the game.
