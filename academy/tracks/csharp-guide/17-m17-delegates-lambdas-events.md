---
title: "M17: Delegates, lambdas and events"
group: "Part 3: Collections and functional C#"
summary: Func and Action, lambdas, closures, custom delegates, multicast, events, and the observer pattern.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- What a delegate is: a variable that holds a method
- `Func<…>`, `Action<…>` and `Predicate<T>`
- Lambdas, from one-liners to blocks, and static lambdas
- Closures: lambdas that remember variables (and the trap that comes with it)
- Multicast delegates
- Events: declaring, raising, subscribing and unsubscribing safely
- The strategy and observer patterns, done the C# way

## Methods as values

So far, data went into variables and code went into methods. A **delegate** lets a variable hold *code*: a reference to a method that you can pass around and call later.

```csharp
static int Double(int x) => x * 2;
static int Square(int x) => x * x;

Func<int, int> transform = Double;     // the variable holds a method
Console.WriteLine(transform(5));       // 10
transform = Square;
Console.WriteLine(transform(5));       // 25
```

You've already used this: `list.RemoveAll(t => t.StartsWith('c'))` (M16) passes a piece of code to `RemoveAll`, which calls it once per item.

## The built-in delegate types

| Type | Shape | Example |
|---|---|---|
| `Action` | no parameters, no result | `Action beep = () => Console.Beep();` |
| `Action<T1, T2…>` | parameters, no result | `Action<string> log = Console.WriteLine;` |
| `Func<TResult>` | no parameters, returns a value | `Func<DateTime> now = () => DateTime.Now;` |
| `Func<T1, T2…, TResult>` | parameters, returns (last type is the result) | `Func<int, int, int> add = (a, b) => a + b;` |
| `Predicate<T>` | one parameter, returns `bool` | `Predicate<int> isEven = n => n % 2 == 0;` |

`Func` and `Action` cover almost everything, with up to 16 parameters.

## Lambdas

A **lambda** is an inline, nameless method. `=>` reads as "goes to".

```csharp
Func<int, bool> isAdult = age => age >= 18;              // one parameter
Func<int, int, int> max = (a, b) => a > b ? a : b;       // several
Func<string> greet = () => "hi";                          // none
Action<string> shout = text =>                            // block body
{
    var upper = text.ToUpperInvariant();
    Console.WriteLine($"{upper}!");
};
Func<double, double> half = static x => x / 2;            // static: can't capture anything (cheaper, safer)
var parse = (string s) => int.Parse(s);                   // natural type: inferred as Func<string, int>
```

> [!PYTHON]
> C# lambdas are like Python's `lambda`, but they can have full block bodies with several statements, so you rarely need a named inner function just because the logic has two lines.

## Passing behaviour: the strategy pattern

Accepting a delegate parameter lets the *caller* choose part of the algorithm:

```csharp
static List<T> Filter<T>(IEnumerable<T> items, Func<T, bool> keep)
{
    var result = new List<T>();
    foreach (var item in items)
        if (keep(item)) result.Add(item);
    return result;
}

int[] temps = [12, 25, 31, 8, 19];
var hot = Filter(temps, t => t > 24);          // [25, 31]
var cold = Filter(temps, t => t < 10);         // [8]

Func<decimal, decimal> pricing = DateTime.Today.DayOfWeek == DayOfWeek.Tuesday
    ? p => p * 0.9m                             // Tuesday discount
    : p => p;
Console.WriteLine(pricing(20m));
```

In older OOP code this needed an `IFilter` interface and a class per rule. With delegates, a one-method interface usually becomes a `Func`.

## Closures

A lambda can use variables from the method around it. It **captures** the variable itself, not a copy of its value:

```csharp
int calls = 0;
Func<int, int> counted = x => { calls++; return x * 2; };
counted(1); counted(2);
Console.WriteLine(calls);                      // 2: the lambda changed the outer variable

static Func<int> MakeCounter()
{
    int count = 0;                             // lives on after MakeCounter returns
    return () => ++count;
}
var next = MakeCounter();
Console.WriteLine($"{next()} {next()} {next()}");   // 1 2 3
```

> [!PITFALL]
> Because lambdas capture *variables*, a `for` loop can surprise you:
> every lambda below shares the single variable `i`, which is 3 by the time they run.

```csharp
var actions = new List<Action>();
for (int i = 0; i < 3; i++)
    actions.Add(() => Console.Write(i));       // prints 333
foreach (var a in actions) a();

for (int i = 0; i < 3; i++)
{
    int copy = i;                              // a fresh variable each time round
    actions.Add(() => Console.Write(copy));    // prints 012
}
```

`foreach` gives you a fresh variable each iteration, so it doesn't have this problem.

## Custom delegate types and multicast

You can declare your own delegate type with meaningful parameter names:

```csharp
public delegate bool Validator(string input, out string error);
```

Delegates are **multicast**: `+=` adds another method to the invocation list, `-=` removes one, and calling the delegate calls them all in order.

```csharp
Action<string> notify = msg => Console.WriteLine($"console: {msg}");
notify += msg => Console.WriteLine($"audit log: {msg}");
notify("backup finished");                     // both run
```

(For a `Func` with several targets, only the last return value is kept, so multicast is mainly useful with `Action`-like delegates, which is exactly what events are.)

## Events

An **event** is a delegate field with guard rails: outside code can only `+=` (subscribe) and `-=` (unsubscribe). Only the owning class can raise it. That stops a subscriber from accidentally wiping out everyone else's handlers with `=` or firing the event itself.

```csharp
public sealed class Thermostat
{
    private double _temperature;

    public event EventHandler<TemperatureChangedEventArgs>? TemperatureChanged;

    public double Temperature
    {
        get => _temperature;
        set
        {
            if (value == _temperature) return;
            var old = _temperature;
            _temperature = value;
            OnTemperatureChanged(new TemperatureChangedEventArgs(old, value));
        }
    }

    private void OnTemperatureChanged(TemperatureChangedEventArgs e)
        => TemperatureChanged?.Invoke(this, e);  // ?. : no subscribers means null
}

public sealed class TemperatureChangedEventArgs(double oldValue, double newValue) : EventArgs
{
    public double OldValue { get; } = oldValue;
    public double NewValue { get; } = newValue;
}
```

Subscribing:

```csharp
var t = new Thermostat();
t.TemperatureChanged += (sender, e) => Console.WriteLine($"{e.OldValue} → {e.NewValue}");
t.Temperature = 21.5;                          // 0 → 21.5
```

The .NET conventions:

- The event type is `EventHandler` or `EventHandler<TArgs>`; handlers get `(object? sender, TArgs e)`.
- The args class ends in `EventArgs` (it can be a record or derive from `EventArgs`).
- Event names describe what happened: `Changed`, `Completed`, `Closing`.
- A `protected virtual void OnX(...)` (or `private` in a sealed class) raises it.

### Unsubscribing

An event keeps a reference to every subscriber. If a short-lived object subscribes to a long-lived one and never unsubscribes, it can't be garbage-collected: a classic memory leak.

```csharp
void Handler(object? s, TemperatureChangedEventArgs e) => Console.WriteLine(e.NewValue);
t.TemperatureChanged += Handler;
// ...later
t.TemperatureChanged -= Handler;               // works: same method
```

> [!PITFALL]
> `t.TemperatureChanged -= (s, e) => Console.WriteLine(e.NewValue);` does **nothing**: that's a brand-new lambda, not the one you added. Keep a reference to the handler (a named method or a variable) if you'll ever need to unsubscribe. A common pattern is to return an `IDisposable` from `Subscribe` that unsubscribes in `Dispose`.

## The observer pattern

Events *are* the observer pattern: one object (the subject) announces changes, and any number of observers react, without the subject knowing who they are. UI frameworks, file watchers (`FileSystemWatcher.Changed`), timers (`System.Timers.Timer.Elapsed`) and game engines all use it. In ASP.NET Core you'll meet the same idea as middleware callbacks and `IHostApplicationLifetime` events.

## Practice

**1.** Write `static Func<double, double> Compose(Func<double, double> f, Func<double, double> g)` that returns a function computing `g(f(x))`. Use it to build "add 10%, then round to 2 decimals".

:::solution
```csharp
static Func<double, double> Compose(Func<double, double> f, Func<double, double> g) => x => g(f(x));

var withTax = Compose(p => p * 1.1, p => Math.Round(p, 2));
Console.WriteLine(withTax(19.99));             // 21.99
```
:::

**2.** Make a `Dictionary<string, Func<double, double, double>>` calculator for `+ - * /` and evaluate `"6 * 7"`.

:::solution
```csharp
var ops = new Dictionary<string, Func<double, double, double>>
{
    ["+"] = (a, b) => a + b,
    ["-"] = (a, b) => a - b,
    ["*"] = (a, b) => a * b,
    ["/"] = (a, b) => b == 0 ? double.NaN : a / b,
};
var parts = "6 * 7".Split(' ');
Console.WriteLine(ops[parts[1]](double.Parse(parts[0]), double.Parse(parts[2])));   // 42
```
:::

**3.** Why can't outside code write `thermostat.TemperatureChanged = null;`?

:::answer
Because it's declared with `event`. Outside the class, an event only allows `+=` and `-=`. That protects other subscribers, and only the owner can raise it.
:::

## Project: Stock price alerts

> [!PROJECT]
> Build a stock alert console app:
> 1. `StockTicker` holds prices for a few symbols and raises `PriceChanged` (with `EventHandler<PriceChangedEventArgs>`: symbol, old price, new price, percent change) whenever `Update(symbol, price)` changes a price.
> 2. `AlertBook` lets you add rules as lambdas: `Add("AAPL above 200", e => e.Symbol == "AAPL" && e.NewPrice > 200)`. When a rule matches it prints the alert once, then stays quiet until the rule stops matching (no spam).
> 3. A second subscriber logs every change as a line of history.
> 4. `Subscribe` returns an `IDisposable`; disposing it unsubscribes. Show that after disposing the logger, changes are no longer logged.
> 5. Drive it with a list of simulated price updates.

:::hint
`AlertBook` keeps a `List<(string Name, Func<PriceChangedEventArgs, bool> Rule)>` and a `HashSet<string>` of rules that are currently "firing". A rule alerts when it matches and isn't in the set; it leaves the set when it stops matching.
:::

:::hint
A small private class `Unsubscriber(Action onDispose) : IDisposable` that calls `onDispose()` in `Dispose()` is all you need: `return new Unsubscriber(() => PriceChanged -= handler);`.
:::

:::solution Project solution
```csharp
var ticker = new StockTicker();
var alerts = new AlertBook();
alerts.Add("AAPL above 200", e => e.Symbol == "AAPL" && e.NewPrice > 200m);
alerts.Add("Any drop over 5%", e => e.PercentChange < -5m);
alerts.Add("MSFT under 400", e => e.Symbol == "MSFT" && e.NewPrice < 400m);

var history = new List<string>();
using var alertSubscription = ticker.Subscribe(alerts.Check);
var logSubscription = ticker.Subscribe((_, e) => history.Add($"{e.Symbol} {e.OldPrice} -> {e.NewPrice} ({e.PercentChange:+0.0;-0.0}%)"));

(string Symbol, decimal Price)[] feed =
[
    ("AAPL", 195m), ("MSFT", 410m), ("AAPL", 201.5m), ("AAPL", 203m),
    ("MSFT", 380m), ("AAPL", 199m), ("AAPL", 202m), ("MSFT", 380m),
];

for (int i = 0; i < feed.Length; i++)
{
    if (i == 6)
    {
        logSubscription.Dispose();
        Console.WriteLine("(history logger unsubscribed)");
    }
    ticker.Update(feed[i].Symbol, feed[i].Price);
}

Console.WriteLine("\nHistory:");
history.ForEach(line => Console.WriteLine($"  {line}"));
```

```csharp
public sealed record PriceChangedEventArgs(string Symbol, decimal OldPrice, decimal NewPrice)
{
    public decimal PercentChange => OldPrice == 0 ? 0 : Math.Round((NewPrice - OldPrice) / OldPrice * 100, 1);
}

public sealed class StockTicker
{
    private readonly Dictionary<string, decimal> _prices = new(StringComparer.OrdinalIgnoreCase);

    public event EventHandler<PriceChangedEventArgs>? PriceChanged;

    public void Update(string symbol, decimal price)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(price);
        var old = _prices.GetValueOrDefault(symbol);
        if (old == price) return;                       // no change, no event
        _prices[symbol] = price;
        if (old != 0) PriceChanged?.Invoke(this, new PriceChangedEventArgs(symbol, old, price));
    }

    public IDisposable Subscribe(EventHandler<PriceChangedEventArgs> handler)
    {
        PriceChanged += handler;
        return new Unsubscriber(() => PriceChanged -= handler);
    }

    private sealed class Unsubscriber(Action onDispose) : IDisposable
    {
        private Action? _onDispose = onDispose;
        public void Dispose()
        {
            _onDispose?.Invoke();
            _onDispose = null;                          // safe to call twice
        }
    }
}

public sealed class AlertBook
{
    private readonly List<(string Name, Func<PriceChangedEventArgs, bool> Rule)> _rules = [];
    private readonly HashSet<string> _firing = [];

    public void Add(string name, Func<PriceChangedEventArgs, bool> rule) => _rules.Add((name, rule));

    public void Check(object? sender, PriceChangedEventArgs e)
    {
        foreach (var (name, rule) in _rules)
        {
            if (rule(e))
            {
                if (_firing.Add(name))                  // Add returns false if already firing
                    Console.WriteLine($"ALERT {name}: {e.Symbol} {e.OldPrice} -> {e.NewPrice}");
            }
            else
            {
                _firing.Remove(name);
            }
        }
    }
}
```

Output (the first price for each symbol only sets the starting point):

```text
ALERT AAPL above 200: AAPL 195 -> 201.5
ALERT Any drop over 5%: MSFT 410 -> 380
ALERT MSFT under 400: MSFT 410 -> 380
(history logger unsubscribed)
ALERT AAPL above 200: AAPL 199 -> 202

History:
  AAPL 195 -> 201.5 (+3.3%)
  AAPL 201.5 -> 203 (+0.7%)
  MSFT 410 -> 380 (-7.3%)
  AAPL 203 -> 199 (-2.0%)
```

Notice "AAPL above 200" fires at 201.5, stays quiet at 203, resets when the price drops to 199, and fires again at 202. The rules are evaluated per event, so "MSFT under 400" goes quiet again when an AAPL change arrives; a challenge below fixes that.
:::

> [!CHALLENGE]
> Make rule state per symbol (a `HashSet<(string Rule, string Symbol)>`) and only re-evaluate rules for the symbol that changed, so an AAPL update can't reset an MSFT alert. Then add `Func<PriceChangedEventArgs, string>` message formatters so each rule chooses its own wording.

## Quick reference

| You want | Write |
|---|---|
| A method in a variable | `Func<int, int> f = Double;` |
| A lambda | `x => x * 2`, `(a, b) => a + b`, `() => 42` |
| A block lambda | `x => { var y = x * 2; return y; }` |
| A lambda that captures nothing | `static x => x + 1` |
| Several handlers | `action += Other;` |
| Declare an event | `public event EventHandler<MyArgs>? Happened;` |
| Raise it | `Happened?.Invoke(this, args);` |
| Subscribe / unsubscribe | `obj.Happened += Handler;` / `-= Handler;` |

## Self-check

**Q1.** What's the difference between `Func<int, bool>` and `Predicate<int>`?

:::answer
They have the same shape (take an `int`, return `bool`) but are different types, so you can't assign one to the other directly. Most modern APIs, including LINQ, use `Func`; some older `List<T>` methods (`FindAll`, `RemoveAll`) use `Predicate`.
:::

**Q2.** Why did the `for` loop lambdas print `333`?

:::answer
All three lambdas captured the same loop variable `i`, not its value at the time. They ran after the loop ended, when `i` was 3. Copying `i` into a new variable inside the loop gives each lambda its own.
:::

**Q3.** What problem does `event` solve compared with a public delegate field?

:::answer
With a public delegate, any code could replace all handlers (`=`), clear them, or invoke the delegate itself. `event` limits outsiders to subscribing and unsubscribing, so only the owner raises it and subscribers can't interfere with each other.
:::
