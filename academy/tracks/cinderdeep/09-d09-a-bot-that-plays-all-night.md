---
title: "D9: A bot that plays all night"
group: "Part 4: A game to share"
summary: Hundreds of games in parallel, a bug that 61 tests missed, and difficulty as something you measure instead of guess.
labs: [csharp-linq-drills]
---
## Why

Is the game too hard? Too easy? You can't tell. You've played it a hundred times and know every trick. Your friends will play it twice.

Changing numbers by feeling is slow. You change one, play for ten minutes, die to bad luck, and change it back. What you need is a player who's always equally good, never bored, and plays hundreds of games in the time it takes to make coffee.

All the parts are there. The core has no window. `Step` takes a command. The autopilot knows the way.

## Pseudocode

- Put the numbers that decide the difficulty into a `Rules` record.
- A bot looks at the game and chooses a command, using only what a player could see.
- Play 500 games for each set of rules, on all processor cores.
- Print how many were won, and where the others ended.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/Rules.cs`

```csharp
namespace Cinderdeep.Core;

// The numbers that decide how hard the game is, in one place, so that they can be tried out.
public sealed record Rules
{
    public static readonly Rules Standard = new();

    public int LiftRecharge { get; init; } = 5;
    public int CellCharge { get; init; } = 6;
    public int CellsPerLevel { get; init; } = 1;
    public int ExtraDrones { get; init; } = 4;    // on top of the level's number
    public bool RamStuns { get; init; }           // a rammed drone misses its next turn
}
```

These are the numbers this lesson *ends* with. For now, put in what the game had: `CellsPerLevel` is 2 and `ExtraDrones` is 2.

In `Game.cs`, the constants `LiftRecharge` and `CellCharge` go, and the constructor takes the rules:

```csharp
public Game(ulong seed, Rules? rules = null)
{
    _rules = rules ?? Rules.Standard;
    Seed = seed;
    _dice = new Dice(seed);
    Enter(LevelGenerator.Create(Depth, _dice, _rules));
}
```

The other constructor starts with `_rules = Rules.Standard;`. Use `_rules.LiftRecharge`, `_rules.CellCharge` and `LevelGenerator.Create(Depth, _dice, _rules)` where the old ones were. `Ram` gets one line, for an old question:

```csharp
if (_rules.RamStuns) drone.StunnedTurns = 1;
```

And the generator:

```csharp
var drones = new List<DroneStart>();
for (int i = 0; i < depth + rules.ExtraDrones && free.Count > rules.CellsPerLevel + 1; i++) drones.Add(new DroneStart(DroneKind.Roll(depth, dice), TakeOne(free, dice)));

var items = new Dictionary<Point, Item>();
for (int i = 0; i < rules.CellsPerLevel; i++) items[TakeOne(free, dice)] = Item.Cell;
items[TakeOne(free, dice)] = dice.Chance(50) ? Item.Pulse : Item.Decoy;
```

with `Create(int depth, Dice dice, Rules? rules = null)`, and `rules ??= Rules.Standard;` as its first line.

### Step 2: a project for the bot

```bash
dotnet new console -n Cinderdeep.Balance -o tools/Cinderdeep.Balance
dotnet sln add tools/Cinderdeep.Balance
dotnet add tools/Cinderdeep.Balance reference src/Cinderdeep.Core
dotnet add tests/Cinderdeep.Tests reference tools/Cinderdeep.Balance
```

`tools/Cinderdeep.Balance/Bot.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Balance;

// Plays by simple rules, and sees only what a player sees.
public sealed class Bot(bool looksAround)
{
    public Command Decide(Game game)
    {
        List<Drone> inSight = game.Drones.Where(drone => game.Visible.Contains(drone.Position)).ToList();
        List<Drone> awake = inSight.Where(drone => drone.IsHunting && drone.StunnedTurns == 0).ToList();

        // Two against one, or something big: that's what pulses are for.
        bool isTrouble = awake.Count > 1 || awake.Any(drone => drone.Armour > 2);
        if (isTrouble && game.InBag(Item.Pulse) > 0) return Command.UsePulse;

        // Next to a drone: ram it. The one that falls first, first.
        Drone? near = inSight.Where(drone => drone.Position.StepsTo(game.Probe) == 1)
            .OrderBy(drone => drone.IsHunting ? drone.Armour : 0).FirstOrDefault();
        if (near is not null) return Towards(near.Position - game.Probe);

        // Something is coming. Let it take the last step, so that we get the first hit.
        if (awake.Any(drone => drone.Position.StepsTo(game.Probe) == 2)) return Command.Wait;

        Command? next = looksAround
            ? Autopilot.Explore(game) ?? Autopilot.GoToExit(game)
            : Autopilot.GoToExit(game) ?? Autopilot.Explore(game);
        return next ?? Command.Wait;
    }

    private static Command Towards(Point step) =>
        step == Point.North ? Command.North :
        step == Point.South ? Command.South :
        step == Point.West ? Command.West : Command.East;
}
```

### Step 3: `tools/Cinderdeep.Balance/Program.cs`

```csharp
using System.Diagnostics;
using Cinderdeep.Balance;
using Cinderdeep.Core;

const int Games = 500;
const int TurnLimit = 5_000;

var before = new Rules { ExtraDrones = 2, CellsPerLevel = 2 };
(string Name, Bot Bot, Rules Rules)[] trials =
[
    ("before: straight for the lift", new Bot(looksAround: false), before),
    ("before: looks at everything", new Bot(looksAround: true), before),
    ("... one cell per level", new Bot(looksAround: true), before with { CellsPerLevel = 1 }),
    ("... and one drone more", new Bot(looksAround: true), before with { CellsPerLevel = 1, ExtraDrones = 3 }),
    ("now: straight for the lift", new Bot(looksAround: false), Rules.Standard),
    ("now: looks at everything", new Bot(looksAround: true), Rules.Standard),
    ("... if ramming stunned", new Bot(looksAround: true), Rules.Standard with { RamStuns = true }),
];

var watch = Stopwatch.StartNew();
Console.WriteLine($"{"",-30}   won  ended on level 1    2    3    4    5   turns  stuck");
foreach ((string name, Bot bot, Rules rules) in trials)
{
    var games = new Game[Games];
    Parallel.For(0, Games, i => games[i] = Play(new Game((ulong)i, rules), bot));

    int won = games.Count(game => game.Status == GameStatus.Escaped);
    var lost = games.Where(game => game.Status == GameStatus.Destroyed).CountBy(game => game.Depth).ToDictionary();
    string levels = string.Concat(Enumerable.Range(1, 5).Select(depth => $"{lost.GetValueOrDefault(depth) * 100.0 / Games,4:0}%"));
    int stuck = games.Count(game => game.Status == GameStatus.Playing);
    Console.WriteLine($"{name,-30} {won * 100.0 / Games,4:0}%              {levels} {games.Average(game => game.Turn),7:0} {stuck,6}");
}
Console.WriteLine($"{Games * trials.Length:N0} games in {watch.Elapsed.TotalSeconds:0.0} s");

static Game Play(Game game, Bot bot)
{
    while (game.Status == GameStatus.Playing && game.Turn < TurnLimit)
        if (!game.Step(bot.Decide(game))) throw new InvalidOperationException($"Seed {game.Seed}, turn {game.Turn}: the bot chose something impossible.");
    return game;
}
```

Start it with `dotnet run -c Release --project tools/Cinderdeep.Balance`. The `-c Release` matters: a Debug build is several times slower.

## The first run

The very first run, with 1,000 games each and the old rules:

```text
                               won  ended on level 1    2    3    4    5   turns  stuck
goes straight for the lift     89%                 0%   0%   1%   2%   6%     668     23
looks at everything first      87%                 0%   0%   0%   3%   5%    1089     49
```

Look at the last column before anything else. 49 games never ended: after 5,000 turns the bot was still walking. This is one of them:

```text
seed 48 hist NSNSNSNSNSNS
...
    #.........######            ...........#######.####     
    #.................~         ......................#     
```

North, south, north, south, for ever. Not a bug in the bot. A bug in **the game**, and it has been there since D7: press `o` in the wrong place and the probe walks to and fro until you press another key.

`Explore` went to items that are *visible*. The nearest one is round a corner, so the probe takes a step towards it. Now the corner hides it. It's no longer a goal, so the nearest unknown place is, and that's one step back. From there, the item is visible again.

61 tests didn't find that. They explored 50 levels without drones and were lucky. The bot tried 2,000 whole games.

The fix is to remember. In `Autopilot.Explore`, an item counts once you've seen it. (`Towards` only goes where you've been able to see, so there's still no peeking.)

```csharp
// Towards the nearest item we've seen, or place next to something unknown. Null when there's neither.
public static Command? Explore(Game game) => Towards(game, game.Explored.Where(at => IsFrontier(game, at) || game.Items.ContainsKey(at)));
```

`Screen` should remember it as well, in grey, or the player knows less than the autopilot:

```csharp
if (!game.Explored.Contains(at)) return (' ', Dim);
if (!game.Visible.Contains(at)) return (game.Items.TryGetValue(at, out Item seen) ? Symbol(seen) : Level.Symbol(tile), Dim);
```

And two tests. One small, for exactly this bug, in `AutopilotTests.cs`:

```csharp
[Fact]
public void It_remembers_an_item_that_is_out_of_view()
{
    var game = new Game(LevelPlan.Parse("@#c\n..."));
    foreach (Command command in new[] { Command.South, Command.East, Command.West, Command.North }) game.Step(command);
    Assert.DoesNotContain(new Point(2, 0), game.Visible);

    Assert.Equal(Command.South, Autopilot.Explore(game));
}
```

and one wide, for the next one, `BotTests.cs`:

```csharp
using Cinderdeep.Balance;
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class BotTests
{
    // Not whether the bot wins: whether every game comes to an end, with everything in its place on the way.
    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public void Every_game_ends_and_nobody_stands_in_a_wall(bool looksAround)
    {
        var bot = new Bot(looksAround);
        for (ulong seed = 0; seed < 20; seed++)
        {
            var game = new Game(seed, new Rules { ExtraDrones = 1 });    // few drones, so that games are long
            while (game.Status == GameStatus.Playing)
            {
                Assert.True(game.Turn < 3_000, $"seed {seed} never ends");
                Assert.True(game.Step(bot.Decide(game)), $"seed {seed}, turn {game.Turn}: not possible");

                List<Point> places = [game.Probe, .. game.Drones.Select(drone => drone.Position)];
                Assert.Equal(places.Count, places.Distinct().Count());
                Assert.True(places.TrueForAll(game.Level.IsOpen), $"seed {seed}, turn {game.Turn}: someone is in a wall");
                Assert.InRange(game.Charge, 0, Game.FullCharge);
            }
        }
    }
}
```

```text
Passed!  - Failed:     0, Passed:    64, Skipped:     0, Total:    64
```

## Now the balance

```text
                                 won  ended on level 1    2    3    4    5   turns  stuck
before: straight for the lift    91%                 0%   0%   1%   2%   6%     567      0
before: looks at everything      92%                 0%   0%   0%   2%   6%     891      0
... one cell per level           80%                 0%   0%   1%   4%  15%     883      0
... and one drone more           57%                 0%   0%   4%  14%  25%     825      0
now: straight for the lift       38%                 0%   1%   5%  22%  33%     507      0
now: looks at everything         35%                 0%   1%   7%  28%  29%     760      0
... if ramming stunned           99%                 0%   0%   0%   0%   0%     928      0
3,500 games in 36.4 s
```

Stuck: 0. And the rest is an answer to "is it too hard?". A simple bot that never sneaks, never uses a decoy and never runs away won **9 games out of 10**. A person who thinks would hardly ever lose. The game was far too easy, and nothing in the code tells you so.

One charge cell less and two drones more bring it down to about a third. The levels get steadily more dangerous, and hardly anyone dies on the first two, where a new player is still learning the keys. So that's the new `Standard`, and because old recordings now go differently, `RulesVersion` becomes **2** (also in `RecordingTests`).

The last line answers the question from D2: what if a rammed drone missed its next turn? It sounded like a small kindness. It wins 99% of all games.

## How it works

### What the bot is for

The bot isn't good, and it doesn't have to be. It's **always the same**. When 92% becomes 57%, the player hasn't changed, so the rules made the difference. It measures changes, not fun. For fun you still need people.

Two bots are better than one. They play in different ways, and if a rule helps only one of them, that tells you what the rule rewards. Here, looking into every corner is worth nothing: 35% against 38%. A pity, in a game about exploring. That's the challenge.

### How sure is 38%?

500 games are a sample. Play 500 others and you'd get 36% or 41%. As a rule of thumb, the true value is within `1 / √n` of what you measured: with 500 games, about 4 or 5 points either way. So 35% and 38% may well be the same. 92% and 57% are not.

For half the error you need **four times** as many games.

### Why it's quick

`Parallel.For` shares the games out over all cores. That's safe because the games have nothing in common: each has its own dice, its own level and its own place in the array. The bot is shared, but it has nothing that changes.

One more thing helped. Drones on patrol walk to the same few places again and again, and each step made a new `DistanceMap`. The level never changes, so neither does the map. Keep them:

```csharp
private readonly Dictionary<Point, DistanceMap> _maps = [];    // the level doesn't change, so neither do they
```

```csharp
// False if it's there, or can't come any closer.
private bool StepTowards(Drone drone, Point target)
{
    if (drone.Position == target) return false;
    if (!_maps.TryGetValue(target, out DistanceMap? map)) _maps[target] = map = new DistanceMap(Level, [target], DroneCost);
    if (map.StepFrom(drone.Position, at => at != Probe && DroneAt(at) is null) is not { } step) return false;
    drone.Move(step);
    return true;
}
```

and `_maps.Clear();` in `Enter`. The same 3,500 games went from 57 to 36 seconds. All results stayed exactly the same, which is what you want from a change that's only about speed.

> [!PITFALL]
> **Don't tune the game until the bot wins 50%.** The bot is a ruler, not a customer. If people sneak and use decoys, they'll do much better than it does. Watch two friends play before you trust any number here.

> [!INTERVIEW]
> "How do you find bugs that nobody thought of?" Let a program use the software in ways you didn't plan, and check things that must *always* be true: it ends, nobody stands in a wall, the charge is between 0 and 20. Names for relatives of this idea are fuzzing, simulation testing and property-based testing.

> [!CHALLENGE]
> 1. Make looking around worth it. Try `CellCharge` at 6, 9 and 12, for both bots. What do you find?
> 2. The bot has a decoy in its bag and never uses it. Teach it one trick, and measure whether it helps.

> [!CHECK]
> - Why does the bot use `game.Visible`, when it could read `game.Drones`?
> - You measured 40% with 100 games, then 46% with new rules. Is that better?
> - Why do the tests use fewer drones than the real game?
> - Why was `RulesVersion` raised, but not for the fix in `Autopilot`?

## Solution: are cells worth it?

Try the challenge before reading this.

**1.**

```text
                                 won  ended on level 1    2    3    4    5   turns  stuck
cell 6, straight on              38%                 0%   1%   5%  22%  33%     507      0
cell 6, looks around             35%                 0%   1%   7%  28%  29%     760      0
cell 9, straight on              46%                 0%   1%   5%  20%  28%     517      0
cell 9, looks around             44%                 0%   1%   6%  23%  25%     784      0
cell 12, straight on             50%                 0%   1%   4%  19%  25%     522      0
cell 12, looks around            50%                 0%   1%   6%  20%  24%     801      0
```

Bigger cells make the game easier for *both*, and looking around still isn't better. The reason is in the "turns" column: whoever looks around spends half as much time again among the drones, and pays for the bigger cell with extra fights. The number wasn't the problem. An honest answer from an experiment is often "not this". Something else has to make the corners worth it: a map of the next level, say, or drones that sleep until you come near.

**2.** There's no right answer, only a measured one. A first idea: when two or more drones are hunting and there's no pulse, drop the decoy and walk away with `Flee` from D5. If the number goes *down*, look at a recording and find out why. That's what they're for.

## Checkpoint

D9 done: the game has a fair difficulty, and you have the numbers to show it. Next: **D10, Ship it**, so that somebody else can lose to a warden.
