---
title: "L17: Async"
group: "Arc 4: Robustness"
summary: "Task, async/await and cancellation: an autosave timer."
---
## Why

The game only saves when you quit. Close the window by accident, and the last half hour is gone. It should save itself every 30 seconds.

But look at what the program is doing most of the time: it's standing still in `Console.ReadLine()`, waiting for you to type. While it waits there, it can't do anything else. Someone else has to keep an eye on the clock.

That's a very common shape. Programs spend a lot of their time *waiting*: for a person, a disk, a database, another server. **Async** code lets the rest carry on in the meantime.

## Pseudocode

- After each move, the game puts a snapshot of itself on a small "to be saved" shelf.
- An `AutoSaver` runs beside the game. Every 30 seconds it takes what's on the shelf, if there's anything, and writes it.
- When the game ends, it tells the autosaver to stop, and waits for the last save.
- Ctrl+C does the same: save first, then end.

## Walkthrough

This lesson starts from the end of L16. Do the lab first this time, because it shows the idea with nothing else in the way.

### Step 1: The lab (a scratch `Program.cs`)

```csharp
using System.Diagnostics;

var watch = Stopwatch.StartNew();
void Log(string text) => Console.WriteLine($"{Math.Round(watch.ElapsedMilliseconds / 50.0) * 50,4} ms  {text}");

async Task<int> ScoutAsync(string place, int ms)
{
    Log($"scouting the {place}");
    await Task.Delay(ms);
    Log($"back from the {place}");
    return ms / 100;
}

// One after another.
int a = await ScoutAsync("caves", 300);
int b = await ScoutAsync("tower", 200);
Log($"found {a + b} things");

// Together.
watch.Restart();
Task<int> caves = ScoutAsync("caves", 300);
Task<int> tower = ScoutAsync("tower", 200);
Log("both have set off");
int[] found = await Task.WhenAll(caves, tower);
Log($"found {found.Sum()} things");

// Stop early.
watch.Restart();
using (var stop = new CancellationTokenSource(TimeSpan.FromMilliseconds(250)))
{
    using var timer = new PeriodicTimer(TimeSpan.FromMilliseconds(100));
    try
    {
        while (await timer.WaitForNextTickAsync(stop.Token)) Log("tick");
    }
    catch (OperationCanceledException)
    {
        Log("stopped");
    }
}

// An exception waits in the task until you await it.
watch.Restart();
Task trap = FallAsync();
Log($"the trap's status: {trap.Status}");
try { await trap; }
catch (InvalidOperationException ex) { Log(ex.Message); }

static async Task FallAsync()
{
    await Task.Yield();
    throw new InvalidOperationException("The floor gives way.");
}
```

```text
   0 ms  scouting the caves
 300 ms  back from the caves
 300 ms  scouting the tower
 500 ms  back from the tower
 500 ms  found 5 things
   0 ms  scouting the caves
   0 ms  scouting the tower
   0 ms  both have set off
 200 ms  back from the tower
 300 ms  back from the caves
 300 ms  found 5 things
 100 ms  tick
 200 ms  tick
 300 ms  stopped
   0 ms  the trap's status: WaitingForActivation
   0 ms  The floor gives way.
```

The times are rounded to 50 ms, and yours may be a step off. *stopped* really came at about 250 ms.

One after another took 500 ms. Together took 300, as long as the slowest one. Nobody worked faster. There was just less standing around.

### Step 2: `SaveFile.cs`, wait without blocking

`Write` becomes `WriteAsync`:

```csharp
public static async Task WriteAsync(string path, SaveGame game)
{
    Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);

    // Write a new file first, then swap it in. If the power goes halfway, the old save is still whole.
    string temporary = path + ".new";
    // meaning: await using = like using, for things that also take time to close.
    await using (FileStream stream = File.Create(temporary))
    {
        await JsonSerializer.SerializeAsync(stream, game, Options);
    }
    File.Move(temporary, path, overwrite: true);
}
```

Three things changed: `async Task` in the first line, `await using` on the stream, and `await` with `SerializeAsync`. `Read` can stay as it is. It runs once, before the game starts, and there's nothing else to do meanwhile.

### Step 3: `AutoSaver.cs`

```csharp
namespace PocketQuest;

// Saves the game every so often, while the player plays.
public sealed class AutoSaver(string path, TimeSpan interval)
{
    // The newest snapshot that hasn't been written, or null. The game puts it here; the timer takes it.
    private SaveGame? _waiting;

    public string? Problem { get; private set; }

    // meaning: Interlocked.Exchange = swap in a new value and get the old one, in a single step, so
    // two threads can never both get the same snapshot.
    public void Update(SaveGame game) => Interlocked.Exchange(ref _waiting, game);

    // meaning: async = this method can pause with await, and hands back a Task: a promise to finish.
    public async Task RunAsync(CancellationToken stop)
    {
        using var timer = new PeriodicTimer(interval);
        try
        {
            while (await timer.WaitForNextTickAsync(stop))
                await SaveIfNewAsync();
        }
        catch (OperationCanceledException)
        {
            // Asked to stop. That's not a problem.
        }
        await SaveIfNewAsync();    // whatever happened since the last tick
    }

    private async Task SaveIfNewAsync()
    {
        if (Interlocked.Exchange(ref _waiting, null) is not SaveGame game) return;
        try
        {
            await SaveFile.WriteAsync(path, game);
            Problem = null;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            Problem = ex.Message;    // the next snapshot will try again
        }
    }
}
```

### Step 4: `Program.cs`

Just before the "Somewhere in these caves" line, start it:

```csharp
// The autosaver runs beside the game until we tell it to stop.
var autoSaver = new AutoSaver(SaveFile.DefaultPath, TimeSpan.FromSeconds(30));
using var stop = new CancellationTokenSource();
Task saving = autoSaver.RunAsync(stop.Token);
Console.CancelKeyPress += (_, e) =>
{
    e.Cancel = true;      // don't end the program yet: save first
    stop.Cancel();
    saving.Wait();
    Environment.Exit(0);
};
```

There's no `await` in front of `autoSaver.RunAsync(...)`. The method starts, reaches its first `await`, and hands back a `Task`. The game goes on, and keeps the task for later.

In the main loop, before `Look(dungeon);`:

```csharp
autoSaver.Update(Snapshot());
if (autoSaver.Problem is string problem) Console.WriteLine($"(The game isn't being saved. {problem})");
```

After the loop, before the save is deleted for a finished game:

```csharp
// Stop the autosaver, and wait for its last save.
if (hero.IsAlive) autoSaver.Update(Snapshot());
await stop.CancelAsync();
await saving;
if (autoSaver.Problem is string lost) ending += $" This game couldn't be saved. {lost}";
```

Quitting is now simple, because the autosaver always does the last save. Delete `SaveAndQuit`, and change the command:

```csharp
new("q", "save and quit", () => { ending = "See you soon."; playing = false; }, () => true),
```

To test it, change `FromSeconds(30)` to `FromSeconds(1)`. Start a game, take one step, wait two seconds, and close the terminal window without quitting. Start again:

```text
Ari has a saved game from 22 Dec 22:31. Continue? (y/n) >
```

Then try Ctrl+C right after a step. It saves too. Put the 30 back when you're done.

## How it works

### What `await` does

`await` means: *if this isn't finished yet, leave the method here, and carry on from this line when it is.*

Follow the "together" part of the lab:

| Time | What happens |
|---|---|
| 0 ms | `ScoutAsync("caves", 300)` prints, reaches its `await`, and hands back an unfinished task |
| 0 ms | `ScoutAsync("tower", 200)` does the same |
| 0 ms | The main code prints *both have set off*, then waits for both tasks |
| 200 ms | The tower's timer goes off. That method carries on after its `await`, and finishes |
| 300 ms | The same for the caves. Both are done, so the main code carries on |

During those waits, **no thread is standing there**. A timer or the disk reports back when it's ready. That's why one server can have thousands of requests waiting on a database at once.

So `async` doesn't mean "on another thread", and it doesn't make one job faster. For heavy *calculation*, you'd use `Task.Run`, which does put the work on another thread.

### The three return types

| | Use it for |
|---|---|
| `Task` | An async method with no result |
| `Task<int>` | One that gives an `int`. `await` unwraps it |
| `void` | Only for event handlers that must be `void`. See the pitfall |

The name ends in `Async`, so that callers know to `await` it.

### Exceptions wait too

In the lab, `FallAsync` fails and nothing happens, until the `await`. The exception is kept in the task, and `await` throws it, so an ordinary `try` and `catch` works.

The other side of that: if you never `await` a task, you never hear that it failed. Forget one, and the compiler helps when you're inside an async method:

```text
warning CS4014: Because this call is not awaited, execution of the current method continues before the call is completed. Consider applying the 'await' operator to the result of the call.
```

Our `saving` task is awaited after the main loop. A failed write shouldn't wait that long, so `SaveIfNewAsync` catches it, and the game mentions it on the next move.

### Cancelling is asking

A `CancellationTokenSource` is the button, and its `Token` is the lamp that everyone can see. `Cancel` doesn't stop anything by force. The code that holds the token has to look, and .NET's own async methods do: `WaitForNextTickAsync(stop)` ends with an `OperationCanceledException`.

That's why it's safe. `RunAsync` gets to finish what it's doing, and do one last save.

### Two things at once

Between ticks, the autosaver's code runs on another thread, while the game changes the hero. If it read the live `hero` at that moment, it could save a hero who has paid for something but doesn't have it yet. Or it could go through a list while the game adds to it, which throws an exception.

So the two never share anything that changes. The game makes a **snapshot**, with its own copies of the lists, and hands it over. Nobody changes a `SaveGame` after it's made. The only shared thing is the shelf, `_waiting`, and `Interlocked.Exchange` takes from it in a single step.

> [!PITFALL]
> **`async void` can end your program.** There's no task, so nobody can wait for it or catch its exception:
>
> ```text
> Unhandled exception. System.InvalidOperationException: The floor gives way.
> ```
>
> The caller had a `try` and `catch` around it. It didn't help. Write `async Task`.

> [!PITFALL]
> **`.Result` and `.Wait()` block.** They stop the whole thread until the task is done, which is what async was meant to avoid. In a desktop app it can be worse: the window's only thread waits for the task, and the task waits for that thread, forever. That's a **deadlock**. Use `await` all the way up. The one `saving.Wait()` in `Program.cs` is there because `CancelKeyPress` needs an ordinary method that doesn't return until the save is done. A console program has no such special thread, so it can't lock up that way.

> [!INTERVIEW]
> "Does `await` create a new thread?" No. It gives the current thread back while the work is waiting, and the rest of the method continues later, often on whichever pool thread is free. Another favourite: "Why avoid `async void`?" The caller can't await it, and an exception in it can't be caught, so it takes the process down.

> [!CHALLENGE]
> 1. A network drive can hang for a long time. Let `WriteAsync` take a `CancellationToken`, and have the autosaver give up on a save after 5 seconds.
> 2. Write a small program that checks every map in the `maps` folder **together**, and prints the number of rooms or the mistake for each one.
> 3. Think about it: `RunAsync` catches `OperationCanceledException` and does nothing with it. Doesn't that break the rule from L15 about empty catches?

> [!CHECK]
> - You call an async method without `await`. What do you get, and when does its code run?
> - Two tasks take 2 and 3 seconds. How long does `await Task.WhenAll(a, b)` take?
> - Why does the autosaver get a snapshot, and not the hero?
> - What does a cancellation token do to code that never looks at it?

## Solution: a time limit, and all maps at once

Try the challenge before reading this.

**1.** The token goes through to the method that does the waiting:

```csharp
public static async Task WriteAsync(string path, SaveGame game, CancellationToken stop = default)
```

```csharp
await JsonSerializer.SerializeAsync(stream, game, Options, stop);
```

In `SaveIfNewAsync`, a source that cancels itself:

```csharp
using var limit = new CancellationTokenSource(TimeSpan.FromSeconds(5));
await SaveFile.WriteAsync(path, game, limit.Token);
```

and `or OperationCanceledException` in the filter. Set the limit to `TimeSpan.FromTicks(1)` to see it happen:

```text
See you soon. This game couldn't be saved. A task was canceled.
```

Notice that the old save is still whole, because the half-written one was `save.json.new`.

**2.**

```csharp
using PocketQuest;

string[] paths = Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, "maps"));
string[] lines = await Task.WhenAll(paths.Order().Select(DescribeAsync));
foreach (string line in lines) Console.WriteLine(line);

static async Task<string> DescribeAsync(string path)
{
    string name = Path.GetFileName(path);
    try
    {
        string[] rows = await File.ReadAllLinesAsync(path);
        return $"{name}: {MapReader.Build(rows).RoomCount} rooms";
    }
    catch (MapException ex)
    {
        return $"{name}: {ex.Message}";
    }
}
```

With one broken map in the folder:

```text
broken.txt: Line 2, column 2: no room is called 'x'.
caves.txt: 13 rooms
```

`Select` starts them all, and `WhenAll` gives the answers in the same order as the tasks, whichever finished first. `DescribeAsync` catches its own `MapException`. Otherwise one bad map would make the `await` throw, and you'd lose the answers for the good ones.

**3.** No. That rule is about hiding problems. Here, the exception is the signal you asked for yourself, and there's an answer to it: leave the loop and do the last save. The comment tells the next reader so.

## Checkpoint

L17 done: the game saves itself while you play, stops cleanly, and never writes a half-changed hero. Next: **L18, Tests**, so that you can change all this without playing through the whole dungeon every time.
