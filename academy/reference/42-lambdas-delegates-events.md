---
title: Lambdas, delegates and events
group: Collections and LINQ
summary: Func and Action, lambda syntax, closures, custom delegates, and events with subscribe and unsubscribe.
---
## Func and Action

```csharp
Func<int, int, int> add = (a, b) => a + b;     // takes two ints, returns an int (last type = return)
Func<int, bool> isEven = n => n % 2 == 0;
Func<string> now = () => DateTime.Now.ToString("T");
Action<string> log = msg => Console.WriteLine($"[log] {msg}");   // returns nothing
Action greet = () => Console.WriteLine("hi");

add(2, 3);        // 5
log("started");
```

Lambda forms: `x => expr`, `(x, y) => expr`, `() => expr`, `x => { statements; return value; }`, and `static x => ...` to forbid capturing.

## Functions as data

```csharp
var ops = new Dictionary<string, Func<double, double, double>>
{
    ["+"] = (a, b) => a + b,
    ["-"] = (a, b) => a - b,
    ["*"] = (a, b) => a * b,
};
double r = ops["*"](6, 7);   // 42
```

## Closures

A lambda captures **variables**, not their values at the time:

```csharp
Func<int> MakeCounter()
{
    int count = 0;
    return () => ++count;   // count lives on as long as the lambda does
}
var next = MakeCounter();
next(); next();             // 1, 2
```

## Events

```csharp
public class Character
{
    public event EventHandler<int>? Damaged;     // others subscribe; only this class can raise it
    public event Action? Died;

    public int Hp { get; private set; } = 10;

    public void TakeDamage(int amount)
    {
        Hp = Math.Max(0, Hp - amount);
        Damaged?.Invoke(this, amount);           // ?. = no subscribers, no call
        if (Hp == 0) Died?.Invoke();
    }
}

var c = new Character();
EventHandler<int> onHit = (sender, dmg) => Console.WriteLine($"Ouch, {dmg}!");
c.Damaged += onHit;                              // subscribe
c.Died += () => Console.WriteLine("Game over");
c.TakeDamage(4);
c.Damaged -= onHit;                              // unsubscribe (needs the same delegate instance)
```

`event` restricts outsiders to `+=` and `-=`: they can't invoke it or wipe out other subscribers with `=`.

## Custom delegate types

```csharp
public delegate bool Rule(AuthEvent e);          // a named function signature
Rule tooMany = e => e.IsFailure;
```

Most modern code uses `Func`/`Action` instead; named delegates help when the name documents intent.

> [!NOTE]
> A lambda can have a full statement body in `{ }`, not just one expression. `Func<int, bool>` is the type of "a function that takes an `int` and returns a `bool`". Events are a built-in way to notify any number of listeners.

> [!PITFALL]
> A long-lived object's event holds a reference to every subscriber, so a short-lived subscriber that never unsubscribes can't be garbage collected (a memory leak). Unsubscribe in `Dispose`.
