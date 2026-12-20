---
title: Inheritance, interfaces and access modifiers
group: Types and objects
summary: Base classes, abstract, virtual/override, sealed, base(...), interfaces, default interface methods, and every access modifier.
---
## Inheritance

```csharp
public abstract class Character                // can't be created with new
{
    public int Hp { get; protected set; }
    protected Character(int maxHp) => Hp = maxHp;

    public abstract int RollAttack();          // no body: every subclass MUST implement it
    public virtual string Describe() => $"{Hp} HP";   // default body: subclasses MAY override it
}

public class Hero : Character                  // one base class only
{
    public string Name { get; }
    public Hero(string name, int hp) : base(hp) => Name = name;   // base ctor runs first

    public override int RollAttack() => 6;
    public override string Describe() => $"{Name}: {base.Describe()}";   // call the parent's version
}

public sealed class Boss : Hero                // sealed: nothing can inherit from Boss
{
    public Boss() : base("Boss", 200) { }
}
```

| Keyword | On a method | Meaning |
|---|---|---|
| `virtual` | base class | has a default body; may be overridden |
| `abstract` | base class (abstract) | no body; must be overridden |
| `override` | subclass | replaces the base version (runtime dispatch) |
| `sealed override` | subclass | overrides, and no further subclass may |
| `new` | subclass | **hides** the base member (no dispatch); usually a mistake |

## Polymorphism

```csharp
List<Character> party = [new Hero("Ari", 45), new Boss()];
foreach (var c in party)
    Console.WriteLine(c.Describe());   // runs Hero's override, decided at runtime by the real type
```

The **variable's** type decides what you may call; the **object's** type decides which override runs.

## Interfaces

```csharp
public interface IAttackable
{
    int Hp { get; }
    void TakeDamage(int amount);
    bool IsDestroyed => Hp <= 0;               // default interface method (has a body)
}

public class Crate : IAttackable, IComparable<Crate>   // many interfaces allowed
{
    public int Hp { get; private set; } = 5;
    public void TakeDamage(int amount) => Hp -= amount;
    public int CompareTo(Crate? other) => Hp.CompareTo(other?.Hp ?? 0);
}
```

**Abstract class or interface?** Use an abstract class to share *code and state* among closely related types ("is-a"). Use an interface for a *capability* that unrelated types can have ("can-do"). When in doubt, choose an interface.

## Access modifiers

| Modifier | Visible to |
|---|---|
| `public` | everyone |
| `private` | this type only (the default for members) |
| `protected` | this type and subclasses |
| `internal` | this assembly (project) only (the default for top-level types) |
| `protected internal` | this assembly **or** subclasses anywhere |
| `private protected` | subclasses **in this assembly** |
| `file` | this source file only (types only) |

## Casting through a hierarchy

```csharp
Character c = new Hero("Ari", 45);   // upcast: automatic
if (c is Hero h) h.Describe();       // safe downcast
var h2 = (Hero)c;                    // cast: throws InvalidCastException if wrong
```

> [!PYTHON]
> `class Hero : Character` is `class Hero(Character)`. `abstract` matches `ABC` / `@abstractmethod`; an interface is closest to `typing.Protocol`, except C# requires the class to say it implements it. There's no multiple class inheritance, so mixins become interfaces.

> [!PITFALL]
> Forgetting `override` on a method that matches a `virtual` one gives warning **CS0114**: your method *hides* the base one, so calls through a `Character` variable still run the base version.
