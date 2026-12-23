---
title: "D0: A window of your own"
group: "Part 1: A place to be"
summary: Take over the terminal, read keys without Enter, move an @ around, and always give the window back.
labs: [dotnet-cli-workflow]
---
## Why

A normal console program prints a line, then another below it. A game can't work like that. It needs to own the whole window, draw over what it drew before, and react to a key the moment you press it, without waiting for Enter.

It also has to **give the window back**. A program that crashes with the cursor hidden leaves you typing blind.

By the end of this lesson an `@` walks around a room, and whatever happens, your terminal comes back the way it was.

## Pseudocode

- Take over the window: switch to a second, empty screen and hide the cursor.
- Repeat: draw everything, wait for one key, change the position.
- `q` stops.
- When it's over, for any reason: show the cursor and switch back.

## Walkthrough

### Step 1: the project

```bash
mkdir cinderdeep && cd cinderdeep
dotnet new sln -n Cinderdeep
dotnet new console -n Cinderdeep -o src/Cinderdeep
dotnet sln add src/Cinderdeep
dotnet new gitignore
```

### Step 2: `src/Cinderdeep/Terminal.cs`

```csharp
using System.Text;

namespace Cinderdeep;

// Borrows the whole terminal window, and gives it back as it was.
// Use it with `using`, so that it's given back even when something goes wrong.
public sealed class Terminal : IDisposable
{
    private const string Enter = "\e[?1049h\e[?25l";    // a second, empty screen; cursor hidden
    private const string Leave = "\e[0m\e[?25h\e[?1049l";    // colours off, cursor back, first screen back

    private bool _open = true;

    // False if input or output is a file or a pipe: then there are no keys to read.
    public static bool IsAvailable => !Console.IsInputRedirected && !Console.IsOutputRedirected;

    public Terminal()
    {
        Console.OutputEncoding = Encoding.UTF8;
        Console.TreatControlCAsInput = true;    // Ctrl+C arrives as a key, so we can leave tidily
        AppDomain.CurrentDomain.ProcessExit += OnExit;
        Console.Write(Enter);
    }

    // One string, one write: the window never shows half a frame.
    public void Draw(string frame) => Console.Write("\e[H" + frame.ReplaceLineEndings("\e[K\r\n") + "\e[J");

    public ConsoleKeyInfo ReadKey() => Console.ReadKey(intercept: true);

    public void Dispose()
    {
        if (!_open) return;
        _open = false;
        AppDomain.CurrentDomain.ProcessExit -= OnExit;
        Console.Write(Leave);
        Console.TreatControlCAsInput = false;
    }

    private void OnExit(object? sender, EventArgs e) => Dispose();
}
```

The odd strings are **escape codes**. A terminal prints what you send it, except when a piece of text starts with the escape character, `\e` in C#. Then it's an order:

| Code | Order |
|---|---|
| `\e[?1049h` / `\e[?1049l` | go to the second screen / go back to the first |
| `\e[?25l` / `\e[?25h` | hide the cursor / show it |
| `\e[H` | cursor to the top left corner |
| `\e[K` | clear from the cursor to the end of the line |
| `\e[J` | clear from the cursor to the end of the screen |
| `\e[0m` | normal colours |

Editors such as `nano` and `vim` use the same second screen. That's why your earlier commands are still there when you close them.

### Step 3: `src/Cinderdeep/Program.cs`

```csharp
using System.Text;
using Cinderdeep;

const int Width = 40, Height = 12;
int x = Width / 2, y = Height / 2;
int moves = 0;

if (!Terminal.IsAvailable)
{
    Console.Error.WriteLine("Cinderdeep needs a real terminal window: it can't read keys from a file or a pipe.");
    return 2;
}

try
{
    using var terminal = new Terminal();
    while (true)
    {
        terminal.Draw(Frame());
        ConsoleKeyInfo key = terminal.ReadKey();
        if (key.Key == ConsoleKey.Q || key is { Key: ConsoleKey.C, Modifiers: ConsoleModifiers.Control }) break;

        (int dx, int dy) = key.Key switch
        {
            ConsoleKey.UpArrow or ConsoleKey.K => (0, -1),
            ConsoleKey.DownArrow or ConsoleKey.J => (0, 1),
            ConsoleKey.LeftArrow or ConsoleKey.H => (-1, 0),
            ConsoleKey.RightArrow or ConsoleKey.L => (1, 0),
            _ => (0, 0),
        };
        if ((dx, dy) != (0, 0) && !IsWall(x + dx, y + dy))
        {
            x += dx;
            y += dy;
            moves++;
        }
    }
}
catch (Exception crash)
{
    // By now the window is back to normal, so this can be read.
    Console.Error.WriteLine($"Cinderdeep crashed. This is a bug:\n{crash}");
    return 1;
}

Console.WriteLine($"Moves made: {moves}");
return 0;

bool IsWall(int column, int row) => column is 0 or Width - 1 || row is 0 or Height - 1;

string Frame()
{
    var frame = new StringBuilder();
    for (int row = 0; row < Height; row++)
    {
        for (int column = 0; column < Width; column++)
            frame.Append((column, row) == (x, y) ? '@' : IsWall(column, row) ? '#' : '.');
        frame.Append('\n');
    }
    return frame.Append($"\nMoves: {moves}   arrows or hjkl to move, q to quit").ToString();
}
```

Run it with `dotnet run --project src/Cinderdeep`, and walk around with the arrow keys:

```text
########################################
#......................................#
#......................................#
#......................................#
#......................................#
#......................................#
#......................................#
#.....................@................#
#......................................#
#......................................#
#......................................#
########################################

Moves: 5   arrows or hjkl to move, q to quit
```

Press `q`. The room is gone, your old prompt is back, and below it is one new line: `Moves made: 5`.

> [!NOTE]
> The letters `h`, `j`, `k` and `l` for left, down, up and right come from the editor `vi`. Roguelikes have used them for over forty years, because your hand stays in one place.

## How it works

### The loop

Nearly every game is this loop: **draw, read, change**, again and again. An action game doesn't wait at "read", and goes round 60 times a second. Ours waits for you, so it uses no processor time while you think.

Notice what the loop doesn't do: it never changes one character on the screen. It changes `x` and `y`, then draws everything from scratch. The screen is always a picture of the variables, so it can't get out of step with them.

### Why one string

`Draw` could print character by character. With a room of 480 tiles that's 480 separate writes, and the terminal may show the window after any of them, half old and half new. You'd see that as **flicker**. One string goes out in one write.

`Draw` also doesn't clear the screen first. Clearing makes everything blank for a moment, which flickers too. It goes to the top left corner and writes over the old picture. `\e[K` after each line removes what's left of a longer old line.

### Giving the window back

There are four ways out of this program:

| Way out | What gives the window back |
|---|---|
| you press `q` | the end of the `using` |
| an exception | the end of the `using`, on the way to the `catch` |
| Ctrl+C | arrives as an ordinary key, so the same as `q` |
| the system asks it to stop (closing the window, `kill`) | the `ProcessExit` event |

Normally Ctrl+C ends a program at once, and nothing after that runs, not even `finally`. `TreatControlCAsInput` turns it into a key.

`Dispose` checks `_open` first, because it can be called twice: once by `ProcessExit` and once by the `using`. Calling `Dispose` a second time should always be harmless.

> [!TIP]
> If a program of yours does leave the terminal in a mess, type `reset` and press Enter, even if you can't see what you type. On Windows, open a new tab.

> [!PITFALL]
> **Console programs aren't always connected to a console.** With `echo q | dotnet run`, or in a build server, there's no keyboard to read a key from, and `Console.ReadKey` throws an exception. `Terminal.IsAvailable` checks this first, and the program says so in plain words. It then returns 2, so that a script can tell that it didn't work.

> [!CHALLENGE]
> 1. Leave a trail: a `,` wherever the `@` has been.
> 2. Put `throw new Exception("test");` in the loop, after `ReadKey`, and run it. Then remove the whole `catch` (put `finally { }` in its place, because a `try` can't stand alone) and run it again. Where did the message go?

> [!CHECK]
> - What does a terminal do when it receives `\e[H`?
> - Why does `Draw` send one long string and not many short ones?
> - Name two ways to leave a program that skip the code after the loop.
> - Why does the loop draw the whole room when only two characters changed?

## Solution: a trail, and a crash

Try the challenge before reading this.

**1.** Remember every place you leave. Below `int moves = 0;`:

```csharp
HashSet<(int X, int Y)> trail = [];
```

before `x += dx;`:

```csharp
trail.Add((x, y));
```

and in `Frame`:

```csharp
frame.Append((column, row) == (x, y) ? '@' : IsWall(column, row) ? '#' : trail.Contains((column, row)) ? ',' : '.');
```

You didn't draw a comma when the `@` moved. You added to what the program *knows*, and the picture followed. That's the advantage of drawing everything from the variables.

**2.** With the `catch`, the window comes back first and the crash is printed on your normal screen, where you can read it.

Without it, the game vanishes and there's no message at all. It *was* printed, but too early. When nobody catches an exception, .NET prints it straight away, **before** the `using` on the way out runs. So the message went to the second screen, and a moment later that screen was gone. The `catch` changes the order: first `Dispose`, then your message. (.NET doesn't even promise to run `Dispose` after an exception that nobody catches, so don't count on it.)

Any program that takes over the window needs a `catch` like this one, or its bugs will be invisible.

## Checkpoint

D0 done: the game owns the window, reads keys at once, and gives everything back. Next: **D1, A map is a grid**, where the room gets walls worth walking around.
