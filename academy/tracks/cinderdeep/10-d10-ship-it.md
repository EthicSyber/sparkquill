---
title: "D10: Ship it"
group: "Part 4: A game to share"
summary: Draw only what changed, handle a window that changes size, and publish the game as one small file that needs nothing installed.
labs: [dotnet-cli-workflow]
---
## Why

The game works on your computer, in your terminal, with your .NET SDK. Your friend has none of these. This lesson makes a file you can send.

And two rough edges have to go first. Over a slow connection, such as SSH to a server, drawing the whole window for every step is sluggish. And if someone makes the window smaller while playing, the picture falls apart.

## Pseudocode

- Remember the lines on the screen. Send only the lines that are different.
- If the window has changed size, forget everything and draw it all again. If it's too small, say so.
- Give the program a name and a version.
- Publish it as native code: one file, no .NET needed.

## Walkthrough

### Step 1: `src/Cinderdeep/FrameWriter.cs`

```csharp
using System.Text;

namespace Cinderdeep;

// Knows what's on the screen, and works out the shortest way to the next picture: only the lines that changed.
public sealed class FrameWriter
{
    private string[] _shown = [];

    // What to send to the terminal. Every line of the frame must bring its own colours.
    public string Update(string frame)
    {
        string[] lines = frame.ReplaceLineEndings("\n").Split('\n');
        var output = new StringBuilder();
        for (int row = 0; row < lines.Length; row++)
        {
            if (row < _shown.Length && _shown[row] == lines[row]) continue;
            output.Append($"\e[{row + 1};1H{lines[row]}\e[K");    // to the start of this line; the first line is 1
        }
        if (lines.Length < _shown.Length) output.Append($"\e[{lines.Length + 1};1H\e[J");    // the old picture was longer
        _shown = lines;
        return output.ToString();
    }

    // After this, everything is drawn again: the terminal has lost its picture.
    public void Forget() => _shown = [];
}
```

### Step 2: `Terminal.cs` uses it

New fields:

```csharp
private const int MinimumWidth = 80, MinimumHeight = 26;

private readonly FrameWriter _writer = new();
private (int, int) _size;
```

and `Draw`:

```csharp
// One string, one write: the window never shows half a frame.
public void Draw(string frame)
{
    (int Width, int Height) size = (Console.WindowWidth, Console.WindowHeight);
    if (size != _size)
    {
        _size = size;
        _writer.Forget();
        Console.Write("\e[2J");    // a new size: clear once, then draw everything
    }
    bool fits = size.Width >= MinimumWidth && size.Height >= MinimumHeight;
    Console.Write(_writer.Update(fits ? frame : $"Please make the window at least {MinimumWidth} by {MinimumHeight}."));
}
```

### Step 3: every line on its own

`Screen` sent a colour code only when the colour changed, even across lines. That's no longer good enough: a line that's drawn alone would get whatever colour came last. At the start of each row in `Render`:

```csharp
if (at.X == 0)
{
    if (at.Y > 0) frame.Append(s_colour ? $"{Reset}\n" : "\n");
    current = null;    // every line brings its own colours, so it can be drawn on its own
}
```

### Step 4: a name and a version

`src/Cinderdeep/Cinderdeep.csproj`:

```xml
﻿<Project Sdk="Microsoft.NET.Sdk">

  <ItemGroup>
    <ProjectReference Include="..\Cinderdeep.Core\Cinderdeep.Core.csproj" />
  </ItemGroup>

  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <AssemblyName>cinderdeep</AssemblyName>
    <Version>1.0.0</Version>
    <PublishAot>true</PublishAot>
    <InvariantGlobalization>true</InvariantGlobalization>
  </PropertyGroup>

</Project>
```

In `Program.cs`, one more case, and a line in the usage text:

```csharp
case ["--version"]:
    Console.WriteLine($"cinderdeep {typeof(GameFiles).Assembly.GetName().Version!.ToString(3)}, rules {Game.RulesVersion}");
    return 0;
```

### Step 5: tests for the writer

`FrameWriter` gets text and gives text, so it can be tested without a terminal. The test project needs to see it:

```bash
dotnet add tests/Cinderdeep.Tests reference src/Cinderdeep
```

```csharp
namespace Cinderdeep.Tests;

public class FrameWriterTests
{
    [Fact]
    public void Only_lines_that_changed_are_sent()
    {
        var writer = new FrameWriter();
        Assert.Equal("\e[1;1Hone\e[K\e[2;1Htwo\e[K\e[3;1Hthree\e[K", writer.Update("one\ntwo\nthree"));

        Assert.Equal("\e[2;1H2\e[K", writer.Update("one\n2\nthree"));
        Assert.Equal("", writer.Update("one\n2\nthree"));
    }

    [Fact]
    public void What_is_left_of_a_longer_picture_is_cleared()
    {
        var writer = new FrameWriter();
        writer.Update("one\ntwo\nthree");

        Assert.Equal("\e[2;1H\e[J", writer.Update("one"));
    }

    [Fact]
    public void After_Forget_everything_is_drawn_again()
    {
        var writer = new FrameWriter();
        writer.Update("one");
        writer.Forget();

        Assert.Equal("\e[1;1Hone\e[K", writer.Update("one"));
    }
}
```

```text
Passed!  - Failed:     0, Passed:    67, Skipped:     0, Total:    67
```

### Step 6: publish

Native code needs the system's own linker. On a Mac that's `xcode-select --install`, on Ubuntu `sudo apt install clang zlib1g-dev`, and on Windows the "Desktop development with C++" part of Visual Studio. Then:

```bash
dotnet publish src/Cinderdeep -r osx-arm64 -o publish
```

| Computer | `-r` |
|---|---|
| Mac with an M chip | `osx-arm64` |
| Linux, Intel or AMD | `linux-x64` |
| Windows | `win-x64` |

```bash
./publish/cinderdeep --version
```

```text
cinderdeep 1.0.0, rules 2
```

Send the file `cinderdeep`. The files next to it (`.dbg` or `.dSYM`, and `.pdb`) are for debugging: keep them, they aren't needed to play.

> [!NOTE]
> You can only publish native code **for the system you're on**: a Mac makes the Mac version. For all three, use three computers, or GitHub Actions with a job for each system. And a Mac refuses a downloaded program from a developer it doesn't know. Your friend can allow it with `xattr -d com.apple.quarantine cinderdeep`, if they trust you.

## How it works

### Less to send

How much does `FrameWriter` save? A scratch program let the bot play 20 games and counted:

```text
15262 frames. Everything: 1,659 bytes a frame. Changed lines: 774.
```

About half. That's less than you might hope: each step changes what you *see*, and the edge of the view runs through many lines. When you wait, or walk down a corridor, it's only a few lines.

You could go further and send only the *characters* that changed. Large terminal programs do. But then you need to know which colour is active at each place, and a cursor code for every jump. Lines are a good place to stop: a third of the code, half of the bytes. Note what made it easy: `Render` still draws everything from the game, as in D0. The clever part sits at the very end, where it can't break anything else.

### Three ways to publish

Measured on this computer, a Linux machine:

| | Size | `--version` takes | Needs .NET installed |
|---|---|---|---|
| Ordinary build | small, several files | 22 ms | yes |
| One file with .NET inside | 78 MB | 21 ms | no |
| **Native AOT** | 2.8 MB | 2 ms | no |

A normal .NET program is stored in a language between C# and machine code. The runtime translates it while it runs. **AOT** means *ahead of time*: the translation happens when you publish. No translator is needed at the player's end, and everything the program never uses is left out.

There's a price. Code that looks at types while running (**reflection**) may not find them any more, because unused things are gone. Ordinary `JsonSerializer` calls work that way. Ours don't: since D7 and D8, the JSON code is written at build time, by `JsonSerializerContext`. That's why publishing gave no warnings at all.

> [!PITFALL]
> **Take AOT warnings seriously.** `warning IL2026` or `IL3050` means: "this may work now and fail in the published program". The tests won't notice, because they run the ordinary build. So always play the *published* file before you send it: start a game, quit, continue it, and watch a replay.

### Before you send it

- [ ] A README with a picture, the keys, and how to report a bug (with `crash.json`)
- [ ] The version number, raised, and a Git tag with the same number
- [ ] All tests pass
- [ ] The published file starts on a computer that has never had .NET

> [!CHALLENGE]
> 1. Newer terminals can hold back the picture until you're done: `\e[?2026h` starts an update and `\e[?2026l` ends it. Terminals that don't know the codes ignore them. Add them to `Draw`. Should you send anything when nothing changed?
> 2. Draw a level of your own as a text file, and let the game start with it: `cinderdeep --level my-level.txt`. What can be wrong with such a file?

> [!CHECK]
> - Why must every line bring its own colours now?
> - What does `Forget` do, and when is it called?
> - What does AOT leave out, and what can go wrong because of it?
> - Why should you test the published file, when all tests pass?

## Solution: all at once, and your own levels

Try the challenge before reading this.

**1.** At the end of `Draw`:

```csharp
string update = _writer.Update(fits ? frame : $"Please make the window at least {MinimumWidth} by {MinimumHeight}.");
if (update.Length > 0) Console.Write($"\e[?2026h{update}\e[?2026l");
```

**2.** `LevelPlan.Parse(File.ReadAllText(path))` and `new Game(plan)` do nearly all the work: the format from D1 turns out to be a level editor. What can be wrong:

| Mistake | What happens now |
|---|---|
| no `@`, or two | `Single` throws, with a message only a programmer understands |
| no lift | a level that can't be finished |
| 5,000 columns | wider than any window |
| the lift is walled in | the flood fill from D3 would find it |

So check these four, and say what's wrong in plain words, as `DroneKind` does. One more thing: a recording holds a seed, not a level. A game on your own level can't be replayed unless the recording also holds the text of the level. Either add that, or don't save such games.

## Checkpoint

Cinderdeep is done. You started with an `@` in an empty room. Now there are levels without end that can always be finished, eyes and ears that play fair, drones with minds, replays, a referee that plays all night, and one small file to give away. Nearly every part of it is useful outside games: grids and graphs, state machines, data you can trust, event sourcing, simulation, and a core that doesn't care what's around it.

Where next? Make it yours: a new drone, a new item, a level with a story. Or put the core behind a web page. It never knew that it was running in a terminal.
