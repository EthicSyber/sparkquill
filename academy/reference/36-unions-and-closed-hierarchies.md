---
title: Union types and closed hierarchies
group: Types and objects
summary: C# 15 union types and closed classes, exhaustive switches with no default arm, and how they compare to enums, base classes and the OneOf pattern.
---
New in **C# 15 / .NET 11**. A **union** says "this value is exactly one of these types", and the compiler holds you to it: a `switch` that misses a case is a warning, and you don't need a `_ =>` fallback.

## Declaring a union

```csharp
public record Cat(string Name, int Lives);
public record Dog(string Name, bool GoodBoy);
public record Bird(string Name, bool CanTalk);

public union Pet(Cat, Dog, Bird);       // the case types don't need a shared base type
```

## Making and matching values

```csharp
Pet pet = new Dog("Rex", GoodBoy: true);   // each case converts to Pet implicitly

string Describe(Pet pet) => pet switch
{
    Dog d  => $"{d.Name} the dog",
    Cat c  => $"{c.Name} the cat ({c.Lives} lives)",
    Bird b => $"{b.Name} the bird",
};                                           // exhaustive: no _ => arm needed
```

Add a fourth case to `Pet` and every `switch` that forgot it gets a warning. That's the whole point: the compiler finds every place you need to update.

## What a union is under the hood

- The compiler turns `union Pet(...)` into a small **struct** marked `[Union]` that implements `IUnion`.
- It holds one value in `pet.Value` (type `object?`). Prefer pattern matching to reading `Value` directly.
- Case types can be anything, value types included: `public union IntOrString(int, string);` (an `int` case is boxed).
- `default(Pet)` holds nothing. If an empty union can reach a `switch`, add a `null => ...` arm rather than `_ =>`: a catch-all would also swallow cases you add later and hide the warning.

```csharp
Pet nobody = default;
string who = nobody switch
{
    Dog d => d.Name,
    Cat c => c.Name,
    Bird b => b.Name,
    null => "no pet",
};
```

## Members on a union

A union can have a body with methods and computed properties, but no fields or auto-properties of its own.

```csharp
public record Meters(double Value);
public record Feet(double Value);

public union Length(Meters, Feet)
{
    public double TotalMeters => this switch
    {
        Meters m => m.Value,
        Feet f => f.Value * 0.3048,
        _ => throw new InvalidOperationException("The Length has no value."),
    };
}
```

## Generic unions: results without exceptions

```csharp
public record Ok<T>(T Value);
public record Fail(string Message);
public union Result<T>(Ok<T>, Fail);

static Result<int> ParseLevel(string text) =>
    int.TryParse(text, out int n) && n is >= 1 and <= 50
        ? new Ok<int>(n)
        : new Fail($"'{text}' is not a level from 1 to 50");

Console.WriteLine(ParseLevel("12") switch
{
    Ok<int> ok => $"level {ok.Value}",
    Fail f => f.Message,
});
```

## Closed hierarchies

When the cases **should** share a base type (common properties, a shared method), mark the base `closed`. It's implicitly abstract, and only types in the same assembly can derive from it, so the compiler knows the full list.

```csharp
public closed record class JobStatus;
public record class Queued : JobStatus;
public record class Running(int PercentComplete) : JobStatus;
public record class Done(TimeSpan Took) : JobStatus;
public record class Failed(string Reason) : JobStatus;

string Show(JobStatus s) => s switch
{
    Queued => "waiting",
    Running r => $"{r.PercentComplete}%",
    Done d => $"done in {d.Took.TotalSeconds:0.0}s",
    Failed f => $"failed: {f.Reason}",
};
```

## Which one?

| You want | Use |
|---|---|
| A fixed list of names with no data | `enum` |
| A fixed list of shapes, each with its own data | `union` |
| A fixed list that shares members (a base method, an `Id`) | `closed` base class or record |
| Anyone (other assemblies too) may add new kinds | an ordinary `abstract` class or `interface` |

## JSON

System.Text.Json in .NET 11 can serialise and deserialise unions. As with polymorphic classes, the JSON needs a type discriminator to come back as the right case; check the "System.Text.Json union support" docs for the attributes your version needs.

> [!PYTHON]
> A union is `Cat | Dog | Bird` in a type hint, except C# enforces it: `match` with a missing case won't silently fall through.

> [!RUST]
> Close to a Rust `enum` with data, and `switch` exhaustiveness works like `match`. The difference: each case is its own named type that you can also use on its own.

> [!NOTE]
> Older code gets the same effect with the OneOf NuGet package or a private-constructor base class. Prefer the language feature for new code on .NET 11.
