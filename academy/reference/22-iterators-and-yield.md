---
title: Iterators and yield
group: Control flow and patterns
summary: Writing lazy sequences with yield return, yield break, infinite generators, async iterators with IAsyncEnumerable, and the deferred-execution traps.
---
## yield return

A method that returns `IEnumerable<T>` and uses `yield return` is an **iterator**. It produces items one at a time, only when the caller asks for the next one.

```csharp
static IEnumerable<int> Evens(int max)
{
    for (int i = 0; i <= max; i += 2)
        yield return i;              // hand back one item, pause here
}

foreach (int n in Evens(6)) Console.Write($"{n} ");   // 0 2 4 6
```

## yield break and infinite sequences

```csharp
static IEnumerable<string> LinesUntilBlank(TextReader reader)
{
    while (reader.ReadLine() is string line)
    {
        if (line.Length == 0) yield break;   // stop the sequence
        yield return line;
    }
}

static IEnumerable<long> Fibonacci()
{
    (long a, long b) = (0, 1);
    while (true)                              // infinite is fine: callers take what they need
    {
        yield return a;
        (a, b) = (b, a + b);
    }
}

var first10 = Fibonacci().Take(10).ToList();
```

## Lazy means "runs later"

```csharp
static IEnumerable<int> Checked(int[] xs)
{
    ArgumentNullException.ThrowIfNull(xs);   // ⚠ doesn't run until the first MoveNext!
    foreach (var x in xs) yield return x;
}

var seq = Checked(null!);    // no exception yet
seq.First();                 // ArgumentNullException here
```

Fix: validate in an outer method and put the `yield` in a local function.

```csharp
static IEnumerable<int> CheckedNow(int[] xs)
{
    ArgumentNullException.ThrowIfNull(xs);   // runs immediately
    return Iterate(xs);

    static IEnumerable<int> Iterate(int[] xs) { foreach (var x in xs) yield return x; }
}
```

> [!PITFALL]
> Every `foreach` over an iterator runs it again from the start. If it reads a file or a database, call `.ToList()` once and reuse the list.

## Async iterators

```csharp
static async IAsyncEnumerable<string> PollAsync(Uri url, [EnumeratorCancellation] CancellationToken ct = default)
{
    using HttpClient http = new();
    while (!ct.IsCancellationRequested)
    {
        yield return await http.GetStringAsync(url, ct);
        await Task.Delay(TimeSpan.FromSeconds(5), ct);
    }
}

await foreach (string body in PollAsync(new("https://example.com")).WithCancellation(token))
    Console.WriteLine(body.Length);
```

`[EnumeratorCancellation]` lives in `System.Runtime.CompilerServices`. `System.Linq` (from .NET 10) includes LINQ operators for `IAsyncEnumerable<T>` such as `Where`, `Select` and `ToListAsync`.

## Rules

- `yield` can't appear in a `catch` or `finally` block, or in a method with `ref`/`out` parameters.
- `yield return` inside `try { } finally { }` is allowed; the `finally` runs when the loop ends or the caller stops early (`break`, `First()`).
- An iterator's return type must be `IEnumerable<T>`, `IEnumerator<T>`, `IAsyncEnumerable<T>` or `IAsyncEnumerator<T>`.

> [!PYTHON]
> This is Python's generator (`yield`). `yield break` is a bare `return` in a generator, and `IAsyncEnumerable` is an async generator with `async for` spelled `await foreach`.
