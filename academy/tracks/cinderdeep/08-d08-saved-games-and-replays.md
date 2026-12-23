---
title: "D8: Saved games and replays"
group: "Part 4: A game to share"
summary: Save the commands instead of the state, replay a whole game, notice when it goes differently, and get bug reports you can play.
decks: [csharp]
---
## Why

A game takes a while now, and closing the window throws it away. You need saved games.

The usual way is to write down everything: every tile, every drone with its mind and its energy, the items, the dice, what's explored. That's a lot of code, and each new field in D9 would have to be added in two more places. Forget one, and a loaded game is *slightly* different. Those bugs are awful.

Remember the sentence from D2: **the same commands on the same level always give the same game.** So don't save the game. Save the seed and the commands, and play it again.

## Pseudocode

- The game keeps a list of every command that took a turn.
- A recording is the version of the rules, the seed, and the commands as letters.
- To load: start a new game with that seed, and do all the commands.
- Every 25 turns, note a **fingerprint** of the whole state. If a replay has a different fingerprint, something isn't the same any more, and you know roughly where.
- Save after every key. When the game ends, keep it as the last game, to watch.
- When the program crashes, save too. That file *is* the bug report.

## Walkthrough

### Step 1: `Game.cs` keeps a history

`Dice` gets one line, so that the fingerprint can include it:

```csharp
internal ulong State => _state;
```

In `Game`, a version, two lists and three properties:

```csharp
// Goes up with every change that makes old games play differently.
public const int RulesVersion = 1;
```

```csharp
private readonly List<Command> _history = [];
private readonly List<string> _checkpoints = [];
```

```csharp
public ulong Seed { get; }
public IReadOnlyList<Command> History => _history;       // every command that took a turn
public IReadOnlyList<string> Checkpoints => _checkpoints;
```

Both constructors start with `Seed = seed;`. `Step` is now short, and the rest of the turn moves to `FinishTurn`:

```csharp
// Does one thing, then lets every drone do one thing.
// Returns false if it wasn't possible: then no time passes.
public bool Step(Command command)
{
    if (Status != GameStatus.Playing) return false;
    _news.Clear();
    _history.Add(command);    // before anything can go wrong, so that a crash is in the recording too
    if (!Act(command))
    {
        _history.RemoveAt(_history.Count - 1);
        return false;
    }
    Turn++;
    FinishTurn();
    if (Turn % Recording.CheckpointEvery == 0) _checkpoints.Add(Fingerprint());
    return true;
}

// Everything that decides how the game goes on, squeezed into 16 characters.
private string Fingerprint()
{
    var state = new StringBuilder($"{Depth} {Charge} {Probe} {_dice.State} {Status}\n{Level}\n");
    foreach (Drone drone in _drones) state.Append($"{drone.Kind.Name} {drone.Position} {drone.Facing} {drone.Mind.Value} {drone.Armour}\n");
    return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(state.ToString())))[..16];
}

private void FinishTurn()
{
    if (Level[Probe] == Tile.Embers) LoseCharge(EmberDamage, $"The embers burn: -{EmberDamage} charge.");
    if (Status != GameStatus.Playing) return;
    switch (Level[Probe])
    {
        case Tile.Core:
            Status = GameStatus.Escaped;
            _news.Add("You have the core. The winch pulls you out.");
            return;
        case Tile.Lift:
            Depth++;
            Enter(LevelGenerator.Create(Depth, _dice));
            Charge = Math.Min(FullCharge, Charge + LiftRecharge);
            _news.Add($"The lift goes down to level {Depth}. Its socket still has some power.");
            return;
    }
    PickUp();
    LookAround();
    RunDecoy();
    foreach (Drone drone in _drones)
    {
        RunDrone(drone);
        if (Status != GameStatus.Playing) return;
    }
}
```

`SHA256` and `StringBuilder` need `using System.Security.Cryptography;` and `using System.Text;`.

### Step 2: `src/Cinderdeep.Core/Recording.cs`

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Cinderdeep.Core;

// A whole game: where it started and every command since. Playing it again gives the game itself.
public sealed record Recording(int RulesVersion, ulong Seed, string Commands, IReadOnlyList<string> Checkpoints)
{
    public const int CheckpointEvery = 25;    // turns
    private const string Letters = ".nswepd";    // in the order of the enum Command

    public static Recording Of(Game game) =>
        new(Game.RulesVersion, game.Seed, string.Concat(game.History.Select(command => Letters[(int)command])), [.. game.Checkpoints]);

    // The game after the last command. Everything on the way is played, not stored.
    public Game Play()
    {
        Game game = Begin();
        foreach (Command command in Decode()) PlayOne(game, command);
        return game;
    }

    // The same, but stops after every turn, so that someone can watch.
    public IEnumerable<Game> Watch()
    {
        Game game = Begin();
        yield return game;
        foreach (Command command in Decode())
        {
            PlayOne(game, command);
            yield return game;
        }
    }

    private Game Begin()
    {
        if (RulesVersion != Game.RulesVersion)
            throw new RecordingException($"This game was recorded with version {RulesVersion} of the rules, and this is version {Game.RulesVersion}.");
        return new Game(Seed);
    }

    private IEnumerable<Command> Decode()
    {
        foreach (char letter in Commands)
        {
            int index = Letters.IndexOf(letter);
            if (index < 0) throw new RecordingException($"'{letter}' isn't a command.");
            yield return (Command)index;
        }
    }

    private void PlayOne(Game game, Command command)
    {
        if (!game.Step(command)) throw new RecordingException($"The command '{Letters[(int)command]}' isn't possible after turn {game.Turn}.");
        int last = game.Checkpoints.Count - 1;
        if (last >= 0 && last < Checkpoints.Count && game.Checkpoints[last] != Checkpoints[last])
            throw new RecordingException($"The game went differently somewhere in turns {last * CheckpointEvery + 1} to {(last + 1) * CheckpointEvery}.");
    }

    public string ToJson() => JsonSerializer.Serialize(this, RecordingJson.Default.Recording);

    public static Recording FromJson(string json)
    {
        try
        {
            return JsonSerializer.Deserialize(json, RecordingJson.Default.Recording) ?? throw new RecordingException("The file is empty.");
        }
        catch (JsonException problem)
        {
            throw new RecordingException("This isn't a recorded game, or the file is damaged.", problem);
        }
    }
}

public sealed class RecordingException(string message, Exception? inner = null) : Exception(message, inner);

[JsonSourceGenerationOptions(
    PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase,
    UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    RespectRequiredConstructorParameters = true,
    RespectNullableAnnotations = true)]
[JsonSerializable(typeof(Recording))]
internal sealed partial class RecordingJson : JsonSerializerContext;
```

### Step 3: `src/Cinderdeep/GameFiles.cs`

```csharp
using Cinderdeep.Core;

namespace Cinderdeep;

// Where games are kept: the one you're playing, the last one that ended, and one that crashed.
public sealed class GameFiles(string folder)
{
    public static GameFiles Default { get; } = new(Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData, Environment.SpecialFolderOption.Create), "Cinderdeep"));

    public string Current => Path.Combine(folder, "current.json");
    public string Last => Path.Combine(folder, "last.json");
    public string Crash => Path.Combine(folder, "crash.json");

    public void Save(Game game, string path)
    {
        Directory.CreateDirectory(folder);
        // First write a new file, then put it in the place of the old one. If the power goes
        // in between, there's still a whole file: the old one.
        string temporary = path + ".new";
        File.WriteAllText(temporary, Recording.Of(game).ToJson());
        File.Move(temporary, path, overwrite: true);
    }

    public static Recording Read(string path) => Recording.FromJson(File.ReadAllText(path));

    // The game that was left, or null if there's none.
    public Game? Continue() => File.Exists(Current) ? Read(Current).Play() : null;

    // The game is over: it can be watched, but not played on.
    public void Finish(Game game)
    {
        Save(game, Last);
        File.Delete(Current);
    }
}
```

### Step 4: `src/Cinderdeep/Program.cs`

```csharp
using Cinderdeep;
using Cinderdeep.Core;

const string Usage = """
    cinderdeep                  go on with the game you left, or start a new one
    cinderdeep 42               start the game with seed 42
    cinderdeep --replay FILE    watch a recorded game
    """;

GameFiles files = GameFiles.Default;
Game game;
Recording? replay = null;
try
{
    switch (args)
    {
        case []:
            game = files.Continue() ?? new Game((ulong)Random.Shared.Next());
            break;
        case ["--replay", string path]:
            replay = GameFiles.Read(path);
            game = replay.Play();    // finds problems now, not halfway through the show
            break;
        case [string text] when ulong.TryParse(text, out ulong seed):
            game = new Game(seed);
            break;
        default:
            Console.Error.WriteLine(Usage);
            return 2;
    }
}
catch (Exception problem) when (problem is RecordingException or IOException or UnauthorizedAccessException)
{
    Console.Error.WriteLine($"Can't open the game: {problem.Message}");
    return 1;
}

if (!Terminal.IsAvailable)
{
    Console.Error.WriteLine("Cinderdeep needs a real terminal window: it can't read keys from a file or a pipe.");
    return 2;
}

try
{
    using var terminal = new Terminal();
    if (replay is not null)
    {
        foreach (Game moment in replay.Watch())
        {
            terminal.Draw(Screen.Render(moment));
            Thread.Sleep(80);
            if (Console.KeyAvailable) break;
        }
        return 0;
    }
    while (game.Status == GameStatus.Playing)
    {
        terminal.Draw(Screen.Render(game));
        ConsoleKeyInfo key = terminal.ReadKey();
        if (key.Key == ConsoleKey.Q || key is { Key: ConsoleKey.C, Modifiers: ConsoleModifiers.Control }) break;
        if (key.KeyChar == 'o') Walk(terminal, Autopilot.Explore);
        else if (key.KeyChar == '>') Walk(terminal, Autopilot.GoToExit);
        else if (Keys.ToCommand(key) is { } command) game.Step(command);
        files.Save(game, files.Current);    // every time, so that closing the window loses nothing
    }
}
catch (Exception crash)
{
    // By now the window is back to normal, so this can be read.
    Console.Error.WriteLine($"Cinderdeep crashed. This is a bug:\n{crash}");
    files.Save(game, files.Crash);
    Console.Error.WriteLine($"Please send this file along. It has every step up to the crash:\n{files.Crash}");
    return 1;
}

Console.WriteLine(game.Status switch
{
    GameStatus.Escaped => $"You got the core out in {game.Turn} turns, with {game.Charge} charge left.",
    GameStatus.Destroyed => $"The probe went dark on level {game.Depth}, after {game.Turn} turns.",
    _ => $"You left level {game.Depth} after {game.Turn} turns.",
});
if (game.Status == GameStatus.Playing)
{
    Console.WriteLine("The game is saved. Start Cinderdeep again to go on.");
}
else
{
    files.Finish(game);
    Console.WriteLine($"Seed {game.Seed}. To watch the game: cinderdeep --replay \"{files.Last}\"");
}
return 0;

// Lets the autopilot walk until there's something to decide.
void Walk(Terminal terminal, Func<Game, Command?> advice)
{
    do
    {
        if (advice(game) is not { } command || !game.Step(command)) return;
        terminal.Draw(Screen.Render(game));
        Thread.Sleep(20);    // slow enough to follow
    }
    while (game.Status == GameStatus.Playing && game.News.Count == 0 && !DroneInSight() && !Console.KeyAvailable);
}

bool DroneInSight() => game.Drones.Any(drone => game.Visible.Contains(drone.Position));
```

Play a few steps, press `q`, and start again without a seed: you're back where you were. This is the whole file for a game of 13 turns:

```json
{"rulesVersion":1,"seed":1,"commands":"eeeeennnneeen","checkpoints":[]}
```

### Step 5: `RecordingTests.cs`

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class RecordingTests
{
    // Presses random keys, as a cat on the keyboard would.
    private static Game PlayRandomly(ulong seed, int turns)
    {
        var game = new Game(seed);
        var cat = new Dice(seed + 1_000_000);
        while (game.Turn < turns && game.Status == GameStatus.Playing)
            game.Step(cat.Chance(60) ? Autopilot.Explore(game) ?? Command.Wait : (Command)cat.Below(7));
        return game;
    }

    [Fact]
    public void A_replay_ends_exactly_where_the_game_did()
    {
        for (ulong seed = 0; seed < 50; seed++)
        {
            Game game = PlayRandomly(seed, 150);

            Game again = Recording.FromJson(Recording.Of(game).ToJson()).Play();

            Assert.Equal((game.Turn, game.Depth, game.Charge, game.Probe, game.Status), (again.Turn, again.Depth, again.Charge, again.Probe, again.Status));
            Assert.Equal(game.Checkpoints, again.Checkpoints);
            Assert.Equal(game.Explored.Count, again.Explored.Count);
        }
    }

    [Fact]
    public void A_different_game_is_noticed_and_placed()
    {
        Game longGame = Enumerable.Range(0, 50).Select(seed => PlayRandomly((ulong)seed, 100)).First(game => game.Turn == 100);
        Recording recording = Recording.Of(longGame);
        List<string> checkpoints = [.. recording.Checkpoints];
        checkpoints[1] = "0000000000000000";

        var problem = Assert.Throws<RecordingException>(() => (recording with { Checkpoints = checkpoints }).Play());

        Assert.Equal("The game went differently somewhere in turns 26 to 50.", problem.Message);
    }

    [Theory]
    [InlineData("", "This isn't a recorded game, or the file is damaged.")]
    [InlineData("null", "The file is empty.")]
    [InlineData("""{"rulesVersion":1}""", "This isn't a recorded game, or the file is damaged.")]
    [InlineData("""{"rulesVersion":0,"seed":1,"commands":"","checkpoints":[]}""", "This game was recorded with version 0 of the rules, and this is version 1.")]
    [InlineData("""{"rulesVersion":1,"seed":1,"commands":".x","checkpoints":[]}""", "'x' isn't a command.")]
    [InlineData("""{"rulesVersion":1,"seed":1,"commands":"p","checkpoints":[]}""", "The command 'p' isn't possible after turn 0.")]
    public void A_bad_file_is_refused(string json, string message)
    {
        var problem = Assert.Throws<RecordingException>(() => Recording.FromJson(json).Play());

        Assert.Equal(message, problem.Message);
    }

    [Fact]
    public void Steps_that_take_no_time_are_not_recorded()
    {
        var game = new Game(LevelPlan.Parse("@.#"));

        game.Step(Command.West);
        game.Step(Command.East);
        game.Step(Command.East);

        Assert.Equal([Command.East], game.History);
    }
}
```

```text
Passed!  - Failed:     0, Passed:    61, Skipped:     0, Total:    61
```

## How it works

### Two ways to remember

| | Save the state | Save the commands |
|---|---|---|
| Size | everything there is | one letter per turn |
| New field in the game | must be saved and loaded too | nothing to do |
| Loading | quick | plays the whole game again |
| Change the rules | old files usually still load | old files become useless |
| Extra | | replays, bug reports, undo |

The second one is called **event sourcing**. Banks work like this: your balance isn't a number somebody typed, it's the sum of everything that ever happened to the account. Version control and databases use the same idea.

The price is in the fourth row. If a warden does 3 damage instead of 4, an old recording goes a different way. That's why there's a `RulesVersion`, and an honest message instead of a strange game.

### What "the same" needs

It works only because nothing outside the seed and the commands gets in:

- **Dice**, not `Random.Shared`. Your own, so they never change (D3).
- **No clock.** A rule such as "after 10 seconds" would end it.
- **No order that isn't promised.** `_items` is a `Dictionary`, so the game only ever *looks things up* in it. It never loops over it to decide something.
- **Whole numbers.** The last digit of a `double` can depend on the processor and the compiler.

You'll break one of these rules one day. That's what the fingerprints are for: `The game went differently somewhere in turns 26 to 50.` Without them you'd only see that turn 300 is wrong.

> [!NOTE]
> SHA-256 is far more than needed here: nobody is attacking the fingerprint. But it's built in, it gives the same result everywhere, and it needs no explanation. `string.GetHashCode()` would *not* work. .NET gives different numbers each time the program starts, on purpose.

### The command that crashed

`Step` writes the command down *before* doing it, and takes it back if nothing happened. The other way round looks more natural, and has one flaw: if the command throws an exception, it's missing from the history, and the replay stops one step before the interesting one.

With `crash.json` you don't have to ask "what did you do before that?". Run `--replay` in the debugger and watch it happen. As many times as you like.

### Never half a file

`File.WriteAllText` empties the file, then writes. If the power goes in between, the old game is gone and the new one isn't there. `Save` writes a new file next to it, then moves it into place. A move within one folder happens completely or not at all.

> [!PITFALL]
> **Everything in a file can be wrong.** It may be cut off, edited by hand, or not a game at all. `A_bad_file_is_refused` has six ways. All of them end in a `RecordingException` with a message for the player, and none of them in a crash.

> [!CHALLENGE]
> 1. Add `--from N` after the file name: start watching at turn N.
> 2. Your friend sends you `last.json`, and it says they won. Could they have cheated? What can the file prove, and what can't it?

> [!CHECK]
> - What's in a recording? What isn't?
> - Why does `RulesVersion` have to go up when you change a drone's damage?
> - Why is the command added to the history before it's carried out?
> - Name two things that would make a replay go differently.

## Solution: starting later

Try the challenge before reading this.

**1.** `Watch` gives you the game turn by turn, so LINQ can skip. In `Program.cs`, a variable `int from = 0;` and one more case:

```csharp
case ["--replay", string path, "--from", string turn] when int.TryParse(turn, out from) && from >= 0:
    replay = GameFiles.Read(path);
    game = replay.Play();
    break;
```

and then `foreach (Game moment in replay.Watch().Skip(from))`. The skipped turns are still played, just not drawn. There's no other way to get to turn N, and it's so fast that you won't notice.

**2.** The file proves that this seed and these commands lead to a win: you can replay it and see. It can't say who chose the commands, or how. A bot could have. Or your friend loaded the game 200 times and kept the best ending. Editing the *result* is useless, because the result isn't in the file. Games with prize money check exactly this way: the server gets the commands, never the score.

## Checkpoint

D8 done: games are saved with every key, can be watched, and crash with a full report. Next: **D9, A bot that plays all night**, because now you need to know whether the game is any good.
