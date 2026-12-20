---
title: Classes, properties and constructors
group: Types and objects
summary: Fields vs properties, accessors, constructors and primary constructors, object initializers, required, static members.
---
## Anatomy of a class

```csharp
public class Hero
{
    private const int BaseAttack = 6;          // constant
    private readonly List<string> _log = [];   // field: private storage, _camelCase by convention

    public string Name { get; }                // read-only property (set in constructor)
    public int Hp { get; private set; }        // public read, private write
    public string? Title { get; init; }        // settable only at creation
    public bool IsAlive => Hp > 0;             // computed property

    public static int Created { get; private set; }   // shared by all heroes

    public Hero(string name, int hp)           // constructor
    {
        Name = name;
        Hp = hp;
        Created++;
    }

    public void TakeDamage(int amount) => Hp = Math.Max(0, Hp - amount);   // method
}
```

## Property forms

| Form | Meaning |
|---|---|
| `{ get; set; }` | read and write from anywhere |
| `{ get; private set; }` | anyone reads; only this class writes |
| `{ get; protected set; }` | anyone reads; this class and subclasses write |
| `{ get; init; }` | written only during construction or in an object initializer |
| `{ get; }` | written only in the constructor |
| `=> expr` | computed every time it's read; no storage |
| `{ get => _x; set => _x = Math.Max(0, value); }` | custom logic around a field |
| `{ get; set => field = Math.Max(0, value); }` | C# 14 `field` keyword: custom setter without declaring the field |

## Object initializers and `required`

```csharp
public class Weapon
{
    public required string Name { get; init; }   // the compiler forces callers to set it
    public int Bonus { get; init; }
}

var w = new Weapon { Name = "Bone Sword", Bonus = 4 };
// var bad = new Weapon { Bonus = 4 };   ❌ CS9035: required member 'Name' must be set
```

## Primary constructors (C# 12+)

```csharp
public class Greeter(string greeting)        // parameters available throughout the class
{
    public string Greet(string name) => $"{greeting}, {name}!";
}
```

The parameters are captured, not exposed as properties. For classes they're mutable captured variables; for public data, declare properties explicitly (or use a record).

## Constructor chaining

```csharp
public Hero(string name) : this(name, hp: 30) { }    // call another constructor in this class
public Hero(string name, int hp) : base(hp) { }      // call the parent's constructor
```

## static

```csharp
public static class Dice                       // static class: can't be instantiated
{
    public static int Roll(int sides) => Random.Shared.Next(1, sides + 1);
}
int r = Dice.Roll(6);
```

Static members belong to the type; there's one copy, shared by every instance.

> [!PYTHON]
> Fields and properties replace `self.x`. `this.` is implicit. The constructor is `__init__`. Static members are class attributes or `@staticmethod`s. Access modifiers are enforced, not conventions.

> [!PITFALL]
> A public field (`public int Hp;`) works, but it can't become read-only, validated or computed later without breaking callers. Expose properties, and keep fields private.
