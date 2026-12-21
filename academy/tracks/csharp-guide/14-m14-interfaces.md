---
title: "M14: Interfaces"
group: "Part 2: Object-oriented C#"
summary: Defining and implementing interfaces, programming to abstractions, default and static interface members, explicit implementation, and built-in interfaces.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Interfaces as contracts, and implementing several at once
- When to choose an interface and when an abstract class
- The built-in interfaces you'll use constantly: `IComparable<T>`, `IEquatable<T>`, `IEnumerable<T>`, `IDisposable`
- Default interface members and static abstract members
- Explicit implementation
- Programming to an interface so code is easy to change and to test

## A contract, not a family

An **interface** lists members a type promises to have. It holds no data (no fields) and, normally, no code.

```csharp
public interface INotifier
{
    string Channel { get; }
    void Send(string to, string message);
}

public sealed class ConsoleNotifier : INotifier
{
    public string Channel => "console";
    public void Send(string to, string message) => Console.WriteLine($"[to {to}] {message}");
}
```

A class says "I implement this" with the same `:` as inheritance. Unlike base classes, a type can implement **many** interfaces:

```csharp
public sealed class Message : IComparable<Message>, IEquatable<Message> { /* ... */ }
```

Interface names start with `I` by convention.

## Programming to an interface

The real benefit shows up in the code that **uses** the interface:

```csharp
public sealed class AlarmService(INotifier notifier)
{
    public void Trigger(string reason) => notifier.Send("on-call", $"ALARM: {reason}");
}

new AlarmService(new ConsoleNotifier()).Trigger("disk 95% full");
```

`AlarmService` doesn't know or care how messages travel. Tomorrow you can pass an email notifier, a Slack notifier, or in a test a fake that just records messages, and `AlarmService` doesn't change at all. That idea, **depend on abstractions, not concrete classes**, is called *dependency inversion*. Module 26 shows how ASP.NET Core wires it up automatically.

## Interface or abstract class?

| | Interface | Abstract class |
|---|---|---|
| How many per type? | many | one |
| Fields / state? | no | yes |
| Constructors? | no | yes |
| Shared code? | only default members (below) | yes, freely |
| Expresses | "CAN DO" (`IComparable`, `IDisposable`) | "IS-A" family with shared state |

Start with an interface. Reach for an abstract class when several implementations genuinely share state and code.

## Built-in interfaces you'll use constantly

| Interface | Implement it to | Used by |
|---|---|---|
| `IComparable<T>` | define a natural order (`CompareTo`) | `List.Sort()`, `Array.Sort`, `OrderBy(x => x)` |
| `IEquatable<T>` | define equality without boxing | `Dictionary`, `HashSet`, `Contains` |
| `IEnumerable<T>` | be loopable with `foreach` | `foreach`, LINQ |
| `IDisposable` | free resources now (`Dispose`) | `using` statements |
| `IComparer<T>` / `IEqualityComparer<T>` | provide an *external* ordering or equality | sorting and dictionaries with custom rules |

```csharp
public sealed class Message(string text, int priority, DateTime sent) : IComparable<Message>
{
    public string Text { get; } = text;
    public int Priority { get; } = priority;
    public DateTime Sent { get; } = sent;

    public int CompareTo(Message? other)
    {
        if (other is null) return 1;
        int byPriority = other.Priority.CompareTo(Priority);           // higher priority first
        return byPriority != 0 ? byPriority : Sent.CompareTo(other.Sent); // then oldest first
    }
}

List<Message> inbox = [new("lunch?", 1, DateTime.Now), new("server down", 5, DateTime.Now)];
inbox.Sort();          // uses CompareTo
```

### IDisposable and using

```csharp
public sealed class LogFile(string path) : IDisposable
{
    private readonly StreamWriter _writer = new(path, append: true);
    public void Write(string line) => _writer.WriteLine($"{DateTime.Now:HH:mm:ss} {line}");
    public void Dispose() => _writer.Dispose();    // flush and close the file
}

using (var log = new LogFile("app.log"))
{
    log.Write("started");
}                                                   // Dispose runs here, even if an exception was thrown

using var log2 = new LogFile("app.log");           // declaration form: disposed at the end of the scope
```

## Default interface members

An interface can supply a body for a member. Implementers get it for free and can replace it:

```csharp
public interface INotifier
{
    string Channel { get; }
    void Send(string to, string message);
    void SendAll(IEnumerable<string> recipients, string message)    // default implementation
    {
        foreach (string to in recipients) Send(to, message);
    }
}
```

> [!PITFALL]
> A default member is only reachable through the **interface type**: `((INotifier)console).SendAll(...)` or a variable typed `INotifier`. Calling it on a `ConsoleNotifier` variable doesn't compile unless the class declares its own.

## Static abstract members

Interfaces can require **static** members too (C# 11+). It's how generic math works (`INumber<T>`, see [operators and indexers](/reference/operators-and-indexers)), and it's handy for "parse me from text" contracts:

```csharp
public interface IParsableCommand<TSelf> where TSelf : IParsableCommand<TSelf>
{
    static abstract TSelf Parse(string text);
}

public sealed record Move(int Dx, int Dy) : IParsableCommand<Move>
{
    public static Move Parse(string text)
    {
        var p = text.Split(',');
        return new(int.Parse(p[0]), int.Parse(p[1]));
    }
}

static T Read<T>(string text) where T : IParsableCommand<T> => T.Parse(text);
Move m = Read<Move>("2,-1");
```

The framework's own version is `IParsable<T>`: `int`, `double`, `DateTime` and `Guid` all implement it.

## Explicit implementation

When two interfaces have a member with the same name, or a member only makes sense through the interface, implement it **explicitly**:

```csharp
public interface IFile { void Save(); }
public interface ICloud { void Save(); }

public sealed class Document : IFile, ICloud
{
    void IFile.Save() => Console.WriteLine("saved to disk");
    void ICloud.Save() => Console.WriteLine("uploaded");
}

var doc = new Document();
// doc.Save();               // ❌ no public Save
((IFile)doc).Save();         // saved to disk
((ICloud)doc).Save();        // uploaded
```

> [!PYTHON]
> An interface is a `typing.Protocol` (or an `abc.ABC` with only abstract methods), with one big difference: C# checks it at compile time and a class must **declare** that it implements it. Duck typing doesn't count.

## Practice

**1.** Write an `IShape` interface with `Area` and `Name`, implement it on two records, and sort a list of `IShape` by area using a lambda.

:::solution
```csharp
List<IShape> shapes = [new Square(3), new Disc(2)];
shapes.Sort((a, b) => a.Area.CompareTo(b.Area));
foreach (var s in shapes) Console.WriteLine($"{s.Name}: {s.Area:F2}");

public interface IShape { double Area { get; } string Name { get; } }
public record Square(double Side) : IShape { public double Area => Side * Side; public string Name => "square"; }
public record Disc(double Radius) : IShape { public double Area => Math.PI * Radius * Radius; public string Name => "disc"; }
```
:::

**2.** Give `Temperature` (a record with `Celsius`) a natural order by implementing `IComparable<Temperature>`, then find the warmest reading with `Max()`.

:::solution
```csharp
Temperature[] readings = [new(12.5), new(19.0), new(7.25)];
Console.WriteLine(readings.Max());          // Temperature { Celsius = 19 }

public record Temperature(double Celsius) : IComparable<Temperature>
{
    public int CompareTo(Temperature? other) => other is null ? 1 : Celsius.CompareTo(other.Celsius);
}
```
`Max()` without a selector uses `IComparable<T>` to compare whole objects.
:::

## Project: Notification center

> [!PROJECT]
> Build a small notification system:
> - `INotifier` with `Channel` and `Send(Message message)`, plus a default `CanSend(Message)` that returns true.
> - Three implementations: `ConsoleNotifier` (coloured by priority), `FileNotifier` (appends to a log file, `IDisposable`) and `FakeSmsNotifier` (stores messages in a list and only accepts messages of 160 characters or fewer, by overriding `CanSend`).
> - `Message` with `Text`, `Priority` (1 to 5) and `Sent`, implementing `IComparable<Message>` (priority high to low, then oldest first).
> - `NotificationService` that takes any number of notifiers (`IEnumerable<INotifier>`), queues messages, and on `Flush()` sends them **in order** through every notifier that `CanSend` them, then reports what went where.
>
> `NotificationService` must not mention any concrete notifier class.

:::hint
The service can keep a `List<Message>` and call `Sort()` in `Flush`, because `Message` is comparable.
:::

:::hint
Because `CanSend` has a default body, `FakeSmsNotifier` implements it as a normal public method; the console and file notifiers don't mention it at all. Call it through the interface (`notifier.CanSend(m)` where `notifier` is an `INotifier`).
:::

:::solution Project solution
```csharp
using var file = new FileNotifier(Path.Combine(Path.GetTempPath(), "notifications.log"));
var sms = new FakeSmsNotifier();
var service = new NotificationService([new ConsoleNotifier(), file, sms]);

service.Queue(new Message("Weekly report is ready.", 1));
service.Queue(new Message("Disk on web-01 is 97% full!", 5));
service.Queue(new Message(new string('x', 200), 3));         // too long for SMS
service.Flush();

Console.WriteLine($"\nSMS outbox has {sms.Sent.Count} message(s).");

public sealed class Message(string text, int priority) : IComparable<Message>
{
    public string Text { get; } = string.IsNullOrWhiteSpace(text) ? throw new ArgumentException("Empty message.") : text;
    public int Priority { get; } = priority is >= 1 and <= 5 ? priority : throw new ArgumentOutOfRangeException(nameof(priority));
    public DateTime Sent { get; } = DateTime.Now;

    public int CompareTo(Message? other)
    {
        if (other is null) return 1;
        int p = other.Priority.CompareTo(Priority);
        return p != 0 ? p : Sent.CompareTo(other.Sent);
    }

    public override string ToString() => $"P{Priority} {Text}";
}

public interface INotifier
{
    string Channel { get; }
    void Send(Message message);
    bool CanSend(Message message) => true;
}

public sealed class ConsoleNotifier : INotifier
{
    public string Channel => "console";
    public void Send(Message m)
    {
        Console.ForegroundColor = m.Priority >= 4 ? ConsoleColor.Red : m.Priority >= 2 ? ConsoleColor.Yellow : ConsoleColor.Gray;
        Console.WriteLine($"[{Channel}] {m}");
        Console.ResetColor();
    }
}

public sealed class FileNotifier(string path) : INotifier, IDisposable
{
    private readonly StreamWriter _writer = new(path, append: true);
    public string Channel => "file";
    public void Send(Message m) => _writer.WriteLine($"{m.Sent:O} {m}");
    public void Dispose() => _writer.Dispose();
}

public sealed class FakeSmsNotifier : INotifier
{
    private readonly List<Message> _sent = [];
    public IReadOnlyList<Message> Sent => _sent;
    public string Channel => "sms";
    public bool CanSend(Message m) => m.Text.Length <= 160;
    public void Send(Message m) => _sent.Add(m);
}

public sealed class NotificationService(IEnumerable<INotifier> notifiers)
{
    private readonly List<INotifier> _notifiers = [.. notifiers];
    private readonly List<Message> _queue = [];

    public void Queue(Message m) => _queue.Add(m);

    public void Flush()
    {
        _queue.Sort();
        foreach (Message m in _queue)
        {
            var used = new List<string>();
            foreach (INotifier n in _notifiers)
            {
                if (!n.CanSend(m)) continue;
                n.Send(m);
                used.Add(n.Channel);
            }
            Console.WriteLine($"  → {m.Text[..Math.Min(m.Text.Length, 30)]} via {string.Join(", ", used)}");
        }
        _queue.Clear();
    }
}
```
`FakeSmsNotifier` is exactly what a unit test would use: no network, and you can inspect `Sent` afterwards. The service only ever sees `INotifier`, so adding email or Slack later means writing one new class and changing nothing else.
:::

> [!CHALLENGE]
> Add a `QuietHoursNotifier` that **wraps** another `INotifier` (composition) and only forwards priority 4+ messages between 22:00 and 07:00. Give it a `TimeProvider` so you can test it at any hour.

## Quick reference

| Task | Code |
|---|---|
| declare | `public interface INotifier { void Send(Message m); }` |
| implement | `class Sms : INotifier, IDisposable { ... }` |
| depend on it | `class Service(INotifier notifier)` |
| default member | `bool CanSend(Message m) => true;` |
| static abstract | `static abstract T Parse(string s);` |
| explicit | `void IFile.Save() { ... }` |
| natural order | `IComparable<T>.CompareTo` → `list.Sort()` |
| free resources | `IDisposable.Dispose` → `using var x = ...;` |

More: [inheritance and interfaces](/reference/inheritance-and-interfaces), [dependency injection](/reference/dependency-injection).

## Self-check

**Q1.** Can a class inherit from two classes? Implement two interfaces?

:::answer
One base class only, but any number of interfaces.
:::

**Q2.** Why does `NotificationService` take `IEnumerable<INotifier>` instead of three concrete notifier parameters?

:::answer
So it works with any number and any kind of notifier, including ones written later and fakes in tests, without changing its code.
:::

**Q3.** What does `IComparable<T>` give you for free?

:::answer
A natural order: `List<T>.Sort()`, `Array.Sort`, `Min()`, `Max()` and `OrderBy(x => x)` all use `CompareTo` without you passing a comparison.
:::
