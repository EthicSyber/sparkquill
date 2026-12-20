---
title: async and await
group: Robustness
summary: Task and Task<T>, await, running work concurrently, cancellation, async streams, and the classic mistakes.
---
## The mental model

`await` means: "start this operation; while it's waiting (on disk, network or a timer), give the thread back so it can do other work; continue here when it's done." Async is about **not blocking while waiting**, not about using more CPU.

```csharp
async Task<string> LoadAsync(string path)          // returns Task<string>: a promise of a string
{
    string text = await File.ReadAllTextAsync(path); // the thread is free while the disk works
    return text.Trim();
}

string s = await LoadAsync("save.json");            // top-level statements can await directly
```

| Return type | Use for |
|---|---|
| `Task` | async work with no result |
| `Task<T>` | async work producing a `T` |
| `ValueTask<T>` | hot paths that often finish synchronously (advanced) |
| `async void` | **only** event handlers |
| `IAsyncEnumerable<T>` | a stream of results over time |

## Concurrency

```csharp
// one after another: ~3 seconds
await Task.Delay(1000); await Task.Delay(1000); await Task.Delay(1000);

// all at once: ~1 second
Task<string> a = DownloadAsync("a"), b = DownloadAsync("b"), c = DownloadAsync("c");
string[] results = await Task.WhenAll(a, b, c);

Task<string> first = await Task.WhenAny(a, b);   // whichever finishes first
```

## Cancellation

```csharp
using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(5));   // cancel after 5s

try
{
    await ScanAsync(cts.Token);
}
catch (OperationCanceledException)
{
    Console.WriteLine("Cancelled.");
}

async Task ScanAsync(CancellationToken ct)
{
    while (true)
    {
        ct.ThrowIfCancellationRequested();
        await Task.Delay(500, ct);          // pass the token down to everything that accepts one
    }
}
```

## Timers and async streams

```csharp
using var timer = new PeriodicTimer(TimeSpan.FromSeconds(30));
while (await timer.WaitForNextTickAsync(ct)) await AutosaveAsync(ct);

async IAsyncEnumerable<int> CountAsync([EnumeratorCancellation] CancellationToken ct = default)
{
    for (int i = 0; ; i++) { await Task.Delay(100, ct); yield return i; }
}
await foreach (int n in CountAsync(ct)) { }
```

## Classic mistakes

| Mistake | Why it hurts | Instead |
|---|---|---|
| `async void DoWork()` | exceptions crash the process; can't be awaited | `async Task` |
| `task.Result` / `task.Wait()` | blocks the thread; can deadlock in UI apps | `await task` |
| forgetting `await` (warning CS4014) | the work runs unobserved and errors vanish | always await, or store the task |
| `await` inside a loop for independent work | serial when it could be parallel | `Task.WhenAll` |
| ignoring the `CancellationToken` | shutdown hangs | pass `ct` everywhere |

> [!PYTHON]
> Very close to `asyncio`: `async def` → `async Task`, `await` → `await`, `asyncio.gather` → `Task.WhenAll`, `asyncio.sleep` → `Task.Delay`. Differences: .NET has a thread pool, so continuations may run on another thread, and there's no event loop for you to start.
