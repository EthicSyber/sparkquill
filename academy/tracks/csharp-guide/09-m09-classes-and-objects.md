---
title: "M9: Classes and objects"
group: "Part 2: Object-oriented C#"
summary: Defining classes, fields, constructors, methods, this, object lifetime and the garbage collector.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Why classes beat parallel arrays
- Fields, constructors, methods and `this`
- Constructor chaining and primary constructors
- Instance vs `static` members
- Object initializers
- What a reference is, what `null` means, and what the garbage collector does
- How to split code into files and namespaces

## Why classes?

At the end of Part 1 the grade book kept `string[] names` and `double[] scores` side by side. Sort one without the other and every name points at the wrong score. The data that belongs together lived apart.

A **class** puts it back together. It's a blueprint: it says what data each object holds (**fields**) and what it can do (**methods**). Each **object** (an **instance**) made from it has its own copy of the data.

```csharp
public class Student
{
    public string Name;          // fields: data each Student object carries
    public double Score;

    public string Letter()       // a method: behaviour that uses the object's own data
    {
        if (Score >= 90) return "A";
        if (Score >= 80) return "B";
        if (Score >= 70) return "C";
        if (Score >= 60) return "D";
        return "F";
    }
}

Student ada = new Student();     // create an object with "new"
ada.Name = "Ada";
ada.Score = 93.5;
Console.WriteLine($"{ada.Name}: {ada.Letter()}");    // Ada: A
```

Now one `Student[]` (or a `List<Student>`, Module 16) replaces both arrays, and sorting can never split a name from its score.

> [!NOTE]
> Public fields are fine for this first step. Module 10 swaps them for **properties**, which is what real C# code uses.

## Constructors

A **constructor** runs when you write `new`. It has the class's name and no return type. Use it to make sure every object starts in a valid state.

```csharp
public class Student
{
    public string Name;
    public double Score;

    public Student(string name, double score)
    {
        if (string.IsNullOrWhiteSpace(name))
            throw new ArgumentException("A student needs a name.", nameof(name));
        Name = name.Trim();
        Score = Math.Clamp(score, 0, 100);
    }
}

var grace = new Student("Grace", 77);        // can't forget the name now
// var nobody = new Student();               // ❌ CS7036: there's no parameterless constructor any more
```

If you write no constructor at all, C# gives you a hidden empty one. Write any constructor and that free one disappears.

### `this`

Inside a class, `this` means "the object this method was called on". You need it when a parameter has the same name as a field:

```csharp
public Student(string Name, double Score)
{
    this.Name = Name;        // field = parameter
    this.Score = Score;
}
```

Most C# code avoids the clash with naming: fields `_camelCase` (private) or `PascalCase` (public), parameters `camelCase`.

### Constructor chaining

One constructor can call another with `: this(...)`, so validation lives in one place:

```csharp
public class Student
{
    public string Name;
    public double Score;

    public Student(string name, double score) { Name = name; Score = score; }
    public Student(string name) : this(name, 0) { }       // a new student starts at 0
}
```

### Primary constructors (C# 12+)

For small classes, put the parameters on the class line. They're in scope everywhere in the class body:

```csharp
public class Greeter(string greeting)
{
    public string Greet(string name) => $"{greeting}, {name}!";
}

Console.WriteLine(new Greeter("Hey").Greet("Linus"));    // Hey, Linus!
```

> [!HINT]
> Primary constructor parameters aren't fields you can see from outside. If you need the value as data, copy it into a field or property: `public string Name { get; } = name;`.

## Instance vs static

**Instance** members belong to each object: every `Student` has its own `Score`. **Static** members belong to the class itself, shared by everyone. You call them on the class name.

```csharp
public class Student
{
    public static int Created;             // one counter for the whole class
    public const double PassMark = 60;     // const is automatically static

    public string Name;
    public double Score;

    public Student(string name, double score)
    {
        Name = name;
        Score = score;
        Created++;
    }

    public bool Passed() => Score >= PassMark;

    public static Student Parse(string line)          // a "factory": builds a Student from text
    {
        string[] parts = line.Split(',');
        return new Student(parts[0].Trim(), double.Parse(parts[1]));
    }
}

var s = Student.Parse("Ken, 52");
Console.WriteLine($"{s.Passed()} {Student.Created} {Student.PassMark}");   // False 1 60
```

A static method can't use instance fields directly (there's no `this`); it has to be given an object.

> [!PITFALL]
> Static fields that change (like `Created`) are shared global state. They're handy for counters and caches but make code harder to test. Keep them rare.

## Object initializers

When fields or properties are public, you can set several in one expression:

```csharp
var linus = new Student("Linus", 81) { /* more settable members here */ };
var point = new Point { X = 3, Y = 4 };

public class Point { public int X; public int Y; }
```

## References and null

A class variable doesn't hold the object; it holds a **reference** (an arrow) to an object on the heap. Copying the variable copies the arrow, not the object:

```csharp
var a = new Student("Ada", 93);
var b = a;            // b points at the SAME object
b.Score = 50;
Console.WriteLine(a.Score);    // 50 (same object)
```

This is exactly how arrays behaved in Module 8. A variable that points at nothing is `null`:

```csharp
Student? maybe = null;              // the ? says "null is allowed here"
Console.WriteLine(maybe?.Name);     // ?. stops at null instead of crashing
// Console.WriteLine(maybe.Name);   // 💥 NullReferenceException (and a compiler warning)
```

Module 12 is all about null safety.

### The garbage collector

You never free objects yourself. When nothing references an object any more, the **garbage collector** (GC) reclaims its memory later:

```csharp
var temp = new Student("Temp", 0);
temp = null;          // nothing points at that Student now; the GC will clean it up
```

Things like files and network connections need closing *now*, not "eventually". That's what `using` and `IDisposable` are for (Module 21).

> [!PYTHON]
> Same model as Python: variables are references, `None` is `null`, and memory is collected for you. Differences: fields are declared up front with types (no adding `self.whatever` on the fly), and the constructor is named after the class instead of `__init__`.

## Organizing code: one class per file

As soon as a program has a few classes, give each its own file, named after the class, with a namespace:

```text
GradeBook/
  GradeBook.csproj
  Program.cs          ← top-level statements: the entry point
  Student.cs
  GradeBook.cs
```

```csharp
// Student.cs
namespace GradeBook;

public class Student { /* ... */ }
```

```csharp
// Program.cs
using GradeBook;

var book = new GradeBook.GradeBook();   // when the namespace and class share a name, qualify it
```

See [namespaces and usings](/reference/namespaces-and-usings) for the rules.

## Practice

**1.** Write a `Dice` class with a `Sides` field set by the constructor (default 6) and a `Roll()` method returning a number from 1 to `Sides`. Roll a d6 and a d20 five times each.

:::solution
```csharp
var d6 = new Dice();
var d20 = new Dice(20);
for (int i = 0; i < 5; i++)
    Console.WriteLine($"d6: {d6.Roll(),2}   d20: {d20.Roll(),2}");

public class Dice
{
    public int Sides;
    public Dice(int sides = 6)
    {
        if (sides < 2) throw new ArgumentOutOfRangeException(nameof(sides), "A die needs at least 2 sides.");
        Sides = sides;
    }
    public int Roll() => Random.Shared.Next(1, Sides + 1);   // upper bound is exclusive
}
```
:::

**2.** Write a `Counter` class with `Increment()`, `Reset()` and a `Count` field, plus a static `TotalIncrements` shared by all counters. Show that two counters have separate counts but one total.

:::solution
```csharp
var a = new Counter();
var b = new Counter();
a.Increment(); a.Increment(); b.Increment();
Console.WriteLine($"{a.Count} {b.Count} {Counter.TotalIncrements}");   // 2 1 3

public class Counter
{
    public static int TotalIncrements;
    public int Count;
    public void Increment() { Count++; TotalIncrements++; }
    public void Reset() => Count = 0;
}
```
:::

**3.** Predict the output, then run it:

```csharp
var p = new Point { X = 1 };
var q = p;
q.X = 9;
Console.WriteLine(p.X);
public class Point { public int X; }
```

:::answer
`9`. `p` and `q` reference the same object. If `Point` were a `struct` (Module 11), `q` would be a copy and it would print `1`.
:::

## Project: Grade book 2.0

> [!PROJECT]
> Refactor the Part 1 capstone. Same input and the same report, statistics and histogram, but:
> - a `Student` class holds `Name` and `Score` and knows its own `Letter()` and `Passed()`;
> - a `GradeBook` class holds a `Student[]` and has `Add`, `SortedByScore()`, `Average()`, `Median()`, `Best()`, `Worst()` and `CountByLetter()`;
> - `Program.cs` only reads input and prints.
>
> No parallel arrays anywhere.

:::hint
`GradeBook` can keep a `Student[] _students` plus an `int _count`, and grow the array with `Array.Resize(ref _students, _students.Length * 2)` when it's full. (Module 16 replaces this with `List<Student>`.)
:::

:::hint
To sort students by score without LINQ, copy the filled part of the array and use `Array.Sort(copy, (x, y) => y.Score.CompareTo(x.Score))`: the lambda compares two students, highest first. Lambdas get their own module (M17); for now, read it as "compare by score, reversed".
:::

:::solution Project solution
```csharp
// Student.cs
public class Student
{
    public const double PassMark = 60;
    public string Name;
    public double Score;

    public Student(string name, double score)
    {
        if (string.IsNullOrWhiteSpace(name)) throw new ArgumentException("Name is required.", nameof(name));
        if (score is < 0 or > 100) throw new ArgumentOutOfRangeException(nameof(score), "Score must be 0 to 100.");
        Name = name.Trim();
        Score = score;
    }

    public bool Passed() => Score >= PassMark;

    public string Letter() => Score switch
    {
        >= 90 => "A",
        >= 80 => "B",
        >= 70 => "C",
        >= 60 => "D",
        _ => "F",
    };
}
```

```csharp
// GradeBook.cs
public class GradeBook
{
    private Student[] _students = new Student[4];
    private int _count;

    public int Count => _count;

    public void Add(Student s)
    {
        if (_count == _students.Length) Array.Resize(ref _students, _students.Length * 2);
        _students[_count++] = s;
    }

    public Student[] SortedByScore()
    {
        Student[] copy = _students[.._count];
        Array.Sort(copy, (x, y) => y.Score.CompareTo(x.Score));
        return copy;
    }

    public double Average()
    {
        double total = 0;
        for (int i = 0; i < _count; i++) total += _students[i].Score;
        return _count == 0 ? 0 : total / _count;
    }

    public double Median()
    {
        Student[] s = SortedByScore();
        int n = s.Length;
        if (n == 0) return 0;
        return n % 2 == 1 ? s[n / 2].Score : (s[n / 2 - 1].Score + s[n / 2].Score) / 2;
    }

    public Student Best() => SortedByScore()[0];
    public Student Worst() => SortedByScore()[^1];

    public int CountPassed()
    {
        int n = 0;
        for (int i = 0; i < _count; i++) if (_students[i].Passed()) n++;
        return n;
    }

    public int[] CountByLetter()
    {
        int[] counts = new int[5];
        for (int i = 0; i < _count; i++) counts["ABCDF".IndexOf(_students[i].Letter())]++;
        return counts;
    }
}
```

```csharp
// Program.cs
var book = new GradeBook();
int count = ReadInt("How many students? ", 1, 50);
for (int i = 0; i < count; i++)
{
    string name = ReadName($"Student {i + 1} name: ");
    double score = ReadScore($"{name}'s score: ");
    book.Add(new Student(name, score));
}

Console.WriteLine("\nRANK  NAME          SCORE  GRADE");
Student[] sorted = book.SortedByScore();
for (int i = 0; i < sorted.Length; i++)
    Console.WriteLine($"{i + 1,4}  {sorted[i].Name,-12} {sorted[i].Score,6:F1}  {sorted[i].Letter()}");

Console.WriteLine($"\nAverage {book.Average():F1} · Median {book.Median():F1} · Passed {book.CountPassed()}/{book.Count}");
Console.WriteLine($"Highest: {book.Best().Name} ({book.Best().Score:F1}) · Lowest: {book.Worst().Name} ({book.Worst().Score:F1})\n");

int[] counts = book.CountByLetter();
for (int i = 0; i < 5; i++)
    Console.WriteLine($"{"ABCDF"[i]}  {new string('█', counts[i])}");

static int ReadInt(string prompt, int min, int max)
{
    while (true)
    {
        Console.Write(prompt);
        if (int.TryParse(Console.ReadLine(), out int n) && n >= min && n <= max) return n;
        Console.WriteLine($"  Enter a whole number from {min} to {max}.");
    }
}

static string ReadName(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? s = Console.ReadLine();
        if (!string.IsNullOrWhiteSpace(s)) return s.Trim();
        Console.WriteLine("  A name can't be blank.");
    }
}

static double ReadScore(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        if (double.TryParse(Console.ReadLine(), out double d) && d is >= 0 and <= 100) return d;
        Console.WriteLine("  Enter a score from 0 to 100.");
    }
}
```
The program file shrank to input and printing. Every rule about a student (valid name, letter grade, pass mark) lives in `Student`; every rule about the group lives in `GradeBook`. That split is the heart of object-oriented design.
:::

> [!CHALLENGE]
> Add `static GradeBook FromCsv(string path)` that reads `name,score` lines from a file, skipping bad lines with a warning that names the line number.

## Quick reference

| Task | Code |
|---|---|
| declare a class | `public class Student { ... }` |
| field | `public double Score;` |
| constructor | `public Student(string name) { Name = name; }` |
| chain constructors | `public Student() : this("Unknown") { }` |
| primary constructor | `public class Greeter(string greeting) { ... }` |
| create | `var s = new Student("Ada");` |
| static member | `public static int Created;` → `Student.Created` |
| object initializer | `new Point { X = 1, Y = 2 }` |
| null-safe access | `s?.Name` |

More detail: [classes and properties](/reference/classes-and-properties).

## Self-check

**Q1.** What's the difference between a class and an object?

:::answer
A class is the blueprint (what data and behaviour there is). An object is one instance built from it with `new`, with its own copy of the instance fields.
:::

**Q2.** Why might a constructor throw an exception?

:::answer
To refuse to build an invalid object. If `new Student("", 150)` throws, no code anywhere can hold a student without a name or with an impossible score.
:::

**Q3.** Can a `static` method read `Score`? Why or why not?

:::answer
Not directly. `Score` belongs to each object, and a static method isn't called on an object, so there's no `this`. It can read `someStudent.Score` if it's given a student.
:::

**Q4.** After `var b = a; b.Score = 0;`, did `a.Score` change?

:::answer
Yes, if `a` is a class: both variables reference the same object.
:::
