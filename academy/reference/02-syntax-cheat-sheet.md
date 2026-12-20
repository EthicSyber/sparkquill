---
title: C# syntax cheat sheet
group: Start here
summary: The shape of every common C# construct on one page, from variables and loops to records, LINQ, async and pattern matching.
---
Each block is valid C# 15. Follow the links for the full story.

## Program and output

```csharp
// Program.cs with top-level statements: no class or Main needed
using System.Text;                       // import a namespace

Console.WriteLine("Hello");              // print a line
Console.Write("No newline ");
string? name = Console.ReadLine();       // read a line (null at end of input)
Console.Error.WriteLine("to stderr");
return 0;                                // exit code (optional)
```

## Variables and types

```csharp
int hp = 10;                 // whole numbers (also long, short, byte)
double speed = 1.5;          // floating point (also float)
decimal price = 9.99m;       // money: m suffix
bool alive = true;
char grade = 'A';
string name = "Ash";
var level = 3;               // inferred: int
const int MaxLevel = 50;     // compile-time constant
int? maybe = null;           // nullable value type
string? nick = null;         // nullable reference (with <Nullable>enable</Nullable>)
```

More: [types and variables](/reference/types-and-variables).

## Operators

```csharp
a + b   a - b   a * b   a / b   a % b       // 7 / 2 is 3 for ints; 7 / 2.0 is 3.5
a == b  a != b  a < b   a <= b  a > b  a >= b
x && y  x || y  !x                            // short-circuit logic
n++  n--  n += 5  n ??= 0                     // ??= assigns only if null
nick ?? "anon"    hero?.Name    list?[0]      // null operators
alive ? "up" : "down"                         // conditional
items[^1]    items[1..3]                      // last item, a slice
```

More: [operators](/reference/operators).

## Strings

```csharp
$"HP {hp}/{max}"          $"{price:C}"   $"{ratio:P1}"   $"{n,5}"
@"C:\no\escapes"          """raw "quotes" here"""
name.ToUpper()  name.Trim()  name.Contains("sh")  name.Split(',')
string.Join(", ", names)  string.IsNullOrWhiteSpace(s)
```

More: [strings](/reference/strings).

## Decisions

```csharp
if (hp <= 0) { Console.WriteLine("KO"); }
else if (hp < 5) { Console.WriteLine("Low"); }
else { Console.WriteLine("OK"); }

string label = hp switch
{
    <= 0 => "KO",
    < 5 => "Low",
    _ => "OK",
};

if (obj is string { Length: > 0 } text) Console.WriteLine(text);
```

More: [control flow](/reference/control-flow), [pattern matching](/reference/pattern-matching).

## Loops

```csharp
for (int i = 0; i < 10; i++) { }
foreach (string item in items) { }
while (running) { }
do { } while (again);

outer: foreach (var row in grid)              // C# 15 labeled break / continue
    foreach (var cell in row)
        if (cell == 0) continue outer;
```

## Methods

```csharp
static int Add(int a, int b) => a + b;                 // expression body
static void Greet(string name, string greeting = "Hi") // optional parameter
    => Console.WriteLine($"{greeting}, {name}");
static bool TryHalf(int n, out int half) { half = n / 2; return n % 2 == 0; }
static int Sum(params int[] values) => values.Sum();

Greet(greeting: "Yo", name: "Ash");                    // named arguments
if (TryHalf(10, out int h)) Console.WriteLine(h);
```

More: [methods and parameters](/reference/methods-and-parameters).

## Collections

```csharp
int[] nums = [3, 1, 2];
List<string> names = ["Ash", "Bo"];
Dictionary<string, int> scores = new() { ["Ash"] = 10 };
HashSet<int> seen = [];
names.Add("Cy");   scores["Bo"] = 7;   seen.Add(3);
if (scores.TryGetValue("Ash", out int s)) { }
```

More: [collections](/reference/collections).

## LINQ

```csharp
var top = players
    .Where(p => p.Score > 50)
    .OrderByDescending(p => p.Score)
    .Select(p => p.Name)
    .Take(3)
    .ToList();
```

More: [LINQ](/reference/linq).

## Classes, records, structs, enums

```csharp
public class Hero(string name)               // primary constructor
{
    public string Name { get; } = name;
    public int Hp { get; private set; } = 10;
    public void Hit(int dmg) => Hp = Math.Max(0, Hp - dmg);
}

public record Item(string Name, int Value);      // value equality, with, ToString
public readonly record struct Point(int X, int Y);
public enum Mood { Calm, Angry }
public interface IDamageable { void Hit(int dmg); }
public union Shape(Circle, Square);              // C# 15 union
```

More: [classes](/reference/classes-and-properties), [records and structs](/reference/records-and-structs), [unions](/reference/unions-and-closed-hierarchies).

## Errors

```csharp
try { int n = int.Parse(text); }
catch (FormatException ex) { Console.Error.WriteLine(ex.Message); }
finally { Console.WriteLine("done"); }

ArgumentNullException.ThrowIfNull(hero);
throw new InvalidOperationException("Not ready.");
```

More: [exceptions](/reference/exceptions).

## Async

```csharp
using HttpClient http = new();
string body = await http.GetStringAsync("https://example.com");
await Task.Delay(500);
Task<int>[] jobs = [CountAsync("a"), CountAsync("b")];
int[] counts = await Task.WhenAll(jobs);
```

More: [async and await](/reference/async-await).

## Files and JSON

```csharp
string text = File.ReadAllText("notes.txt");
File.WriteAllLines("out.txt", lines);
string json = JsonSerializer.Serialize(item);
Item? back = JsonSerializer.Deserialize<Item>(json);
```

More: [files and JSON](/reference/files-and-json).
