---
title: "M8: Arrays, indices and ranges"
group: "Part 1: Foundations"
summary: Creating and using arrays, bounds, copying vs sharing, the Array helpers, indices and ranges, 2D and jagged arrays, and classic array algorithms. Ends with the Part 1 capstone project.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- Creating arrays and reading and writing their elements
- Why arrays are fixed-size, and what "out of range" means
- That assigning an array **shares** it, and how to copy one
- `Array.Sort`, `Reverse`, `IndexOf`, `Fill`, `Resize` and friends
- Indices (`^1`) and ranges (`1..3`)
- Two-dimensional and jagged arrays
- The core algorithms every programmer writes: sum, min/max, search, count, reverse

## Creating arrays

An array holds a **fixed number** of elements of **one type**, numbered from 0.

```csharp
int[] scores = new int[5];               // 5 ints, all 0 (default values)
string[] names = new string[3];          // 3 strings, all null
int[] primes = [2, 3, 5, 7, 11];         // collection expression (C# 12+)
string[] days = { "Mon", "Tue", "Wed" }; // older initializer syntax: same result
var letters = new[] { 'a', 'b', 'c' };   // type inferred: char[]
```

```csharp
scores[0] = 90;                 // write
int first = scores[0];          // read
int count = scores.Length;      // 5: Length is fixed for the array's whole life
int last = scores[scores.Length - 1];   // or scores[^1]
```

> [!PITFALL]
> Indexes run from `0` to `Length - 1`. `scores[5]` on a 5-element array throws **IndexOutOfRangeException** at runtime. The compiler can't catch it. When you write a loop, `i < scores.Length` (never `<=`) keeps you in bounds.

## Looping over arrays

```csharp
for (int i = 0; i < primes.Length; i++)
    Console.WriteLine($"#{i}: {primes[i]}");      // when you need the index

foreach (int p in primes)
    Console.WriteLine(p);                        // when you only need the values
```

The `foreach` variable is **read-only**: `foreach (int p in primes) p = 0;` doesn't compile. To change elements, use a `for` loop with an index.

## Arrays are reference types

```csharp
int[] a = [1, 2, 3];
int[] b = a;            // b points at THE SAME array
b[0] = 99;
Console.WriteLine(a[0]);  // 99: a changed too

int[] copy = (int[])a.Clone();   // a real, separate copy
int[] copy2 = a[..];             // a full range also makes a copy
int[] copy3 = [.. a];            // so does spreading into a new array
copy[0] = 1;                     // a is unaffected
```

The same applies when you pass an array to a method: the method gets the same array, and can change its elements.

```csharp
static void ZeroOut(int[] values) { for (int i = 0; i < values.Length; i++) values[i] = 0; }
ZeroOut(a);    // a is now [0, 0, 0]
```

> [!HINT]
> If a method changes an array it was given, say so in its name (`SortInPlace`, `FillWithZeros`). Surprising changes to an argument are one of the hardest bugs to track down.

## The Array helpers

```csharp
int[] nums = [5, 3, 9, 1, 7];

Array.Sort(nums);                 // [1, 3, 5, 7, 9]   sorts IN PLACE
Array.Reverse(nums);              // [9, 7, 5, 3, 1]
int pos = Array.IndexOf(nums, 5); // 2  (-1 if not found)
bool has = Array.Exists(nums, n => n > 8);   // true (n => ... is a lambda, Module 17)
Array.Fill(nums, 0);              // [0, 0, 0, 0, 0]
Array.Resize(ref nums, 7);        // a NEW array of 7, old values copied, then assigned to nums
Array.Copy(source, dest, length); // copy elements between arrays
int[] empty = Array.Empty<int>(); // or []

string[] names = ["Cy", "Ada", "Bo"];
int[] ages = [30, 36, 25];
Array.Sort(names, ages);          // sorts names AND moves ages along with them
// names: [Ada, Bo, Cy]   ages: [36, 25, 30]
```

> [!HINT]
> Need an array that grows? Don't call `Array.Resize` in a loop. `List<T>` (Module 16) grows automatically and is what you'll use most of the time. Arrays shine when the size is known and fixed.

## Indices and ranges

```csharp
int[] x = [10, 20, 30, 40, 50];

x[^1]       // 50      ^1 = "1 from the end"
x[^2]       // 40
x[1..3]     // [20, 30]       start included, end excluded
x[..2]      // [10, 20]       from the start
x[3..]      // [40, 50]       to the end
x[^2..]     // [40, 50]       the last two
x[..]       // a full copy
```

A range on an array creates a **new array** (a copy). Strings support the same syntax.

> [!PYTHON]
> `x[^1]` is Python's `x[-1]`, and `x[1..3]` is `x[1:3]`. There's no step (`x[::2]`) and no negative index without `^`. Unlike a Python list, an array can't grow: `append` doesn't exist.

## Two-dimensional arrays

A rectangular grid:

```csharp
int[,] grid = new int[3, 4];           // 3 rows, 4 columns
grid[1, 2] = 7;

int rows = grid.GetLength(0);           // 3
int cols = grid.GetLength(1);           // 4

char[,] board =
{
    { 'X', 'O', ' ' },
    { ' ', 'X', ' ' },
    { 'O', ' ', 'X' }
};

for (int r = 0; r < board.GetLength(0); r++)
{
    for (int c = 0; c < board.GetLength(1); c++)
        Console.Write(board[r, c]);
    Console.WriteLine();
}
```

## Jagged arrays

An array of arrays, where each row can have a different length:

```csharp
int[][] triangle = new int[4][];
for (int r = 0; r < triangle.Length; r++)
{
    triangle[r] = new int[r + 1];          // row r has r+1 elements
    triangle[r][0] = triangle[r][r] = 1;
    for (int c = 1; c < r; c++)
        triangle[r][c] = triangle[r - 1][c - 1] + triangle[r - 1][c];
}
// Pascal's triangle: [1] [1,1] [1,2,1] [1,3,3,1]
```

| | `int[,]` (2D) | `int[][]` (jagged) |
|---|---|---|
| shape | always rectangular | each row its own length |
| access | `a[r, c]` | `a[r][c]` |
| size | `GetLength(0)`, `GetLength(1)` | `a.Length`, `a[r].Length` |

## Classic algorithms

You'll replace most of these with LINQ one-liners in Module 18, but writing them once by hand teaches you what those one-liners do.

```csharp
int[] data = [4, 8, 15, 16, 23, 42];

// sum and average
int sum = 0;
foreach (int d in data) sum += d;
double average = (double)sum / data.Length;

// min and max
int min = data[0], max = data[0];
foreach (int d in data)
{
    if (d < min) min = d;
    if (d > max) max = d;
}

// linear search: index of the first match, or -1
int Find(int[] values, int target)
{
    for (int i = 0; i < values.Length; i++)
        if (values[i] == target) return i;
    return -1;
}

// count matches
int evens = 0;
foreach (int d in data) if (d % 2 == 0) evens++;

// reverse in place: swap from both ends toward the middle
for (int i = 0, j = data.Length - 1; i < j; i++, j--)
    (data[i], data[j]) = (data[j], data[i]);
```

> [!HINT]
> Starting `min` and `max` at `data[0]` (not at `0`) is deliberate: if every value were negative, starting `max` at `0` would give the wrong answer. Alternatively, start at `int.MaxValue` / `int.MinValue`.

## Practice

**1.** Read 5 numbers into an array, then print them in reverse order and their average.

:::solution
```csharp
double[] values = new double[5];
for (int i = 0; i < values.Length; i++)
{
    Console.Write($"Number {i + 1}: ");
    while (!double.TryParse(Console.ReadLine(), out values[i]))
        Console.Write("  Not a number, try again: ");
}

double total = 0;
for (int i = values.Length - 1; i >= 0; i--)
{
    Console.Write(values[i] + " ");
    total += values[i];
}
Console.WriteLine($"\nAverage: {total / values.Length:F2}");
```
`out values[i]` writes straight into the array element.
:::

**2.** Rotate an array one step to the right: `[1, 2, 3, 4]` → `[4, 1, 2, 3]`. Then do it with ranges in one line.

:::solution
```csharp
int[] a = [1, 2, 3, 4];

int last = a[^1];
for (int i = a.Length - 1; i > 0; i--) a[i] = a[i - 1];
a[0] = last;
Console.WriteLine(string.Join(", ", a));      // 4, 1, 2, 3

int[] b = [1, 2, 3, 4];
int[] rotated = [b[^1], .. b[..^1]];
Console.WriteLine(string.Join(", ", rotated)); // 4, 1, 2, 3
```
:::

**3.** Print a 10 × 10 multiplication table stored in a 2D array.

:::solution
```csharp
int[,] table = new int[10, 10];
for (int r = 0; r < 10; r++)
    for (int c = 0; c < 10; c++)
        table[r, c] = (r + 1) * (c + 1);

for (int r = 0; r < 10; r++)
{
    for (int c = 0; c < 10; c++) Console.Write($"{table[r, c],4}");
    Console.WriteLine();
}
```
:::

## Project (Part 1 capstone): Grade book

> [!PROJECT]
> This project uses everything from Part 1. Ask how many students there are (1–50). For each, read a name (not blank) and a score from 0 to 100 (decimals allowed). Then print:
> 1. A **report** sorted by score, highest first: rank, name, score with 1 decimal, and letter grade (A ≥ 90, B ≥ 80, C ≥ 70, D ≥ 60, F below).
> 2. **Statistics**: average, median, highest (with name), lowest (with name), and how many passed (≥ 60).
> 3. A **histogram** with one row per letter, drawn with `█`, one block per student.
>
> Structure it into methods: `ReadCount`, `ReadName`, `ReadScore`, `LetterFor`, `Median`, `PrintReport`, `PrintStats`, `PrintHistogram`.

```text
How many students? 4
Student 1 name: Ada
Ada's score: 93.5
...
RANK  NAME          SCORE  GRADE
   1  Ada            93.5  A
   2  Linus          81.0  B
   3  Grace          77.0  C
   4  Ken            52.0  F

Average 75.9 · Median 79.0 · Passed 3/4
Highest: Ada (93.5) · Lowest: Ken (52.0)

A  █
B  █
C  █
D
F  █
```

:::hint
Keep two parallel arrays, `string[] names` and `double[] scores`. `Array.Sort(scores, names)` sorts ascending and keeps the names aligned; then `Array.Reverse` both arrays for highest-first.
:::

:::hint
The median of a **sorted** array: if the length is odd, it's the middle element `a[n / 2]`; if even, it's the average of `a[n / 2 - 1]` and `a[n / 2]`. Sort a *copy* if you don't want to disturb the original.
:::

:::hint
For the histogram, count grades with an `int[] counts = new int[5];` indexed by `"ABCDF".IndexOf(letter)`.
:::

:::solution Project solution
```csharp
const double PassMark = 60;

int count = ReadCount("How many students? ", 1, 50);
string[] names = new string[count];
double[] scores = new double[count];

for (int i = 0; i < count; i++)
{
    names[i] = ReadName($"Student {i + 1} name: ");
    scores[i] = ReadScore($"{names[i]}'s score: ");
}

// Sort both arrays by score (ascending), then flip to highest-first.
Array.Sort(scores, names);
Array.Reverse(scores);
Array.Reverse(names);

Console.WriteLine();
PrintReport(names, scores);
Console.WriteLine();
PrintStats(names, scores, PassMark);
Console.WriteLine();
PrintHistogram(scores);

static int ReadCount(string prompt, int min, int max)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);   // input ended: stop, don't loop forever
        if (int.TryParse(line, out int n) && n >= min && n <= max) return n;
        Console.WriteLine($"  Enter a whole number from {min} to {max}.");
    }
}

static string ReadName(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);
        string name = line.Trim();
        if (name.Length > 0) return name;
        Console.WriteLine("  The name can't be blank.");
    }
}

static double ReadScore(string prompt)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);
        if (double.TryParse(line, out double s) && s is >= 0 and <= 100) return s;
        Console.WriteLine("  Enter a score from 0 to 100.");
    }
}

static char LetterFor(double score) => score switch
{
    >= 90 => 'A',
    >= 80 => 'B',
    >= 70 => 'C',
    >= 60 => 'D',
    _ => 'F'
};

static double Median(double[] values)
{
    double[] sorted = [.. values];     // copy, so the caller's array isn't reordered
    Array.Sort(sorted);
    int n = sorted.Length;
    return n % 2 == 1 ? sorted[n / 2] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
}

static void PrintReport(string[] names, double[] scores)
{
    Console.WriteLine($"{"RANK",4}  {"NAME",-12}  {"SCORE",5}  GRADE");
    for (int i = 0; i < names.Length; i++)
        Console.WriteLine($"{i + 1,4}  {names[i],-12}  {scores[i],5:F1}  {LetterFor(scores[i])}");
}

static void PrintStats(string[] names, double[] scores, double passMark)
{
    double total = 0;
    int passed = 0, hi = 0, lo = 0;
    for (int i = 0; i < scores.Length; i++)
    {
        total += scores[i];
        if (scores[i] >= passMark) passed++;
        if (scores[i] > scores[hi]) hi = i;
        if (scores[i] < scores[lo]) lo = i;
    }

    Console.WriteLine($"Average {total / scores.Length:F1} · Median {Median(scores):F1} · Passed {passed}/{scores.Length}");
    Console.WriteLine($"Highest: {names[hi]} ({scores[hi]:F1}) · Lowest: {names[lo]} ({scores[lo]:F1})");
}

static void PrintHistogram(double[] scores)
{
    const string Letters = "ABCDF";
    int[] counts = new int[Letters.Length];
    foreach (double s in scores)
        counts[Letters.IndexOf(LetterFor(s))]++;

    for (int i = 0; i < Letters.Length; i++)
        Console.WriteLine($"{Letters[i]}  {new string('█', counts[i])}");
}
```
`{scores[i],5:F1}` combines an alignment (`,5`) with a format (`:F1`). Keeping parallel arrays aligned is fiddly and error-prone. Module 9 replaces them with a `Student` class, and Module 18 replaces the loops with LINQ. Keep this version; you'll refactor it twice.
:::

> [!CHALLENGE]
> Add a "curve" option: shift every score up so the average becomes 75, capped at 100. And print the standard deviation: the square root of the average squared distance from the mean.

## Quick reference

| Task | Code |
|---|---|
| create | `int[] a = new int[5];` / `int[] a = [1, 2, 3];` |
| length | `a.Length` |
| last element | `a[^1]` |
| slice (copy) | `a[1..3]`, `a[..^1]` |
| copy | `[.. a]`, `(int[])a.Clone()` |
| sort in place | `Array.Sort(a)` |
| sort two arrays together | `Array.Sort(keys, values)` |
| find | `Array.IndexOf(a, x)` (−1 if missing) |
| fill | `Array.Fill(a, 0)` |
| print | `string.Join(", ", a)` |
| 2D | `int[,] g = new int[r, c]; g[i, j]` |
| jagged | `int[][] j = new int[r][]; j[i][k]` |

## Self-check

**Q1.** After `int[] b = a; b[0] = 5;`, what is `a[0]`? Why?

:::answer
`5`. Arrays are reference types, so `b` and `a` refer to the same array. Copy with `[.. a]` or `Clone()` to get an independent one.
:::

**Q2.** What does `x[1..^1]` give for `[1, 2, 3, 4, 5]`?

:::answer
`[2, 3, 4]`: from index 1 up to (but not including) the last element.
:::

**Q3.** When would you choose a jagged array over a 2D array?

:::answer
When rows have different lengths (like Pascal's triangle or a list of lines of varying length), or when you want to pass or replace whole rows independently.
:::

## Part 1 complete

You can now write real console programs: typed data, safe conversions, text handling, decisions, loops, methods and arrays. **Part 2** turns these programs into designs: classes and objects replace parallel arrays, and you'll start modeling problems the way professional C# code does.
