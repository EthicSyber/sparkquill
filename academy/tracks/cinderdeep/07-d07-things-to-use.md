---
title: "D7: Things to use"
group: "Part 3: Minds"
summary: Charge cells, pulses and decoys, three kinds of drone read from a checked JSON file, and speed as saved-up energy.
decks: [csharp]
---
## Why

You can run, hide and ram. Every level asks the same questions, so your answers become a habit. More variety means two things: **more kinds of drone**, so that you have to look before you act, and **things to use**, so that you have a choice.

There's a trap here. Each new kind of drone could become a subclass with its own code. Ten kinds later you'd have ten classes that differ in four numbers. Numbers are **data**, and data belongs in a file.

## Pseudocode

- A kind of drone is a name and some numbers: armour, damage, sight, speed, alarm, the first level it appears on, and how common it is.
- The kinds are in `drones.json`, inside the program. If anything in it is wrong, the game says what, and doesn't start.
- Items lie on the floor. A cell charges you when you walk over it. A pulse stops every drone in view for 5 turns. A decoy makes noise where you drop it, for 7 turns.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/drones.json`

```json
[
  { "name": "sentry", "armour": 2, "damage": 2, "sight": 9, "speed": 100, "alarm": 0, "fromLevel": 1, "weight": 6 },
  { "name": "lookout", "armour": 1, "damage": 0, "sight": 12, "speed": 100, "alarm": 20, "fromLevel": 2, "weight": 3 },
  { "name": "warden", "armour": 4, "damage": 4, "sight": 6, "speed": 50, "alarm": 0, "fromLevel": 3, "weight": 3 }
]
```

A **sentry** is the drone you know. A **lookout** sees further than you do and does no damage, but its siren wakes everything within 20 steps. A **warden** is slow and short-sighted, and five of its hits end the game.

The file goes inside the program, so that nobody can lose it. In `Cinderdeep.Core.csproj`:

```xml
<ItemGroup>
  <EmbeddedResource Include="drones.json" LogicalName="drones.json" />
  <InternalsVisibleTo Include="Cinderdeep.Tests" />
</ItemGroup>
```

### Step 2: `src/Cinderdeep.Core/DroneKind.cs`

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;

namespace Cinderdeep.Core;

// Everything that makes one kind of drone different from another. The numbers are in drones.json.
public sealed record DroneKind(
    string Name,
    int Armour,       // how many hits it takes
    int Damage,       // charge per shock
    int Sight,        // in tiles
    int Speed,        // 100 is one action per turn, 50 is one every two turns
    int Alarm,        // how far its siren carries when it sees you; 0 is no siren
    int FromLevel,    // not seen above this level
    int Weight)       // how common it is, compared to the others
{
    public static IReadOnlyList<DroneKind> All { get; } = Load();

    private static IReadOnlyList<DroneKind> Load()
    {
        using Stream file = typeof(DroneKind).Assembly.GetManifestResourceStream("drones.json")
            ?? throw new InvalidOperationException("drones.json is missing from the build. Is it an EmbeddedResource?");
        return Parse(file);
    }

    internal static IReadOnlyList<DroneKind> Parse(Stream json)
    {
        List<DroneKind> kinds = JsonSerializer.Deserialize(json, DroneJson.Default.ListDroneKind) ?? [];
        foreach (DroneKind kind in kinds)
        {
            Check(kind, kind.Armour > 0, "armour must be at least 1");
            Check(kind, kind.Damage >= 0, "damage can't be negative");
            Check(kind, kind.Sight is >= 1 and <= 20, "sight must be from 1 to 20");
            Check(kind, kind.Speed is >= 10 and <= 100, "speed must be from 10 to 100");
            Check(kind, kind.Alarm >= 0, "alarm can't be negative");
            Check(kind, kind.Weight > 0, "weight must be at least 1");
        }
        if (!kinds.Any(kind => kind.FromLevel <= 1)) throw new InvalidDataException("drones.json: at least one drone needs fromLevel 1.");
        return kinds;
    }

    private static void Check(DroneKind kind, bool isRight, string rule)
    {
        if (!isRight) throw new InvalidDataException($"drones.json, {kind.Name}: {rule}.");
    }

    // A kind with weight 6 comes up twice as often as one with weight 3.
    public static DroneKind Roll(int depth, Dice dice)
    {
        List<DroneKind> possible = All.Where(kind => kind.FromLevel <= depth).ToList();
        int roll = dice.Below(possible.Sum(kind => kind.Weight));
        foreach (DroneKind kind in possible)
        {
            roll -= kind.Weight;
            if (roll < 0) return kind;
        }
        throw new InvalidOperationException("The weights don't add up.");    // can't happen
    }
}

// Writes the JSON code at build time: no reflection, and typing mistakes in the file are errors.
[JsonSourceGenerationOptions(
    PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase,
    UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
    RespectRequiredConstructorParameters = true,
    RespectNullableAnnotations = true)]
[JsonSerializable(typeof(List<DroneKind>))]
internal sealed partial class DroneJson : JsonSerializerContext;
```

### Step 3: `Item.cs` and `Drone.cs`

```csharp
namespace Cinderdeep.Core;

public enum Item
{
    Cell,     // charges the probe when you walk over it
    Pulse,    // stops every drone in view for a while
    Decoy,    // makes noise where you leave it
}
```

```csharp
namespace Cinderdeep.Core;

// A security drone. Nobody told it that the data centre burned down.
public sealed class Drone(DroneKind kind, Point position, Mind mind)
{
    private const int ActionCost = 100;
    private int _energy;

    public DroneKind Kind { get; } = kind;
    public Point Position { get; private set; } = position;
    public Point Facing { get; private set; } = Point.South;
    public Mind Mind { get; internal set; } = mind;
    public int Armour { get; internal set; } = kind.Armour;
    public int StunnedTurns { get; internal set; }
    public bool IsDestroyed => Armour <= 0;
    public bool IsHunting => Mind is Hunt;

    // Is this place in front of the drone, and near enough? Walls are somebody else's business.
    // A hunting drone looks all around.
    public bool Watches(Point place)
    {
        Point gap = place - Position;
        bool near = gap.X * gap.X + gap.Y * gap.Y <= Kind.Sight * Kind.Sight;
        bool inFront = gap.X * Facing.X + gap.Y * Facing.Y > 0;
        return near && (inFront || IsHunting);
    }

    // Saves up energy, and says whether there's enough for an action now.
    internal bool IsReady()
    {
        _energy += Mind is Patrol ? Kind.Speed / 2 : Kind.Speed;    // on patrol they save power
        if (_energy < ActionCost) return false;
        _energy -= ActionCost;
        return true;
    }

    internal void Move(Point step)
    {
        Position += step;
        Facing = step;
    }

    internal void TurnRight() => Facing = new Point(-Facing.Y, Facing.X);
}
```

### Step 4: levels with things in them

`LevelPlan.cs`:

```csharp
namespace Cinderdeep.Core;

public readonly record struct DroneStart(DroneKind Kind, Point At);

// A level that's ready to play: the map, where everyone starts, the places the drones look after,
// and what lies around.
public sealed record LevelPlan(
    Level Level,
    Point Start,
    IReadOnlyList<DroneStart> Drones,
    IReadOnlyList<Point> PatrolPoints,
    IReadOnlyDictionary<Point, Item> Items)
{
    // @ is the probe and p is a place to patrol. Without a p, the drones stay where they are.
    // Drones: d is a sentry, l is a lookout, w is a warden. Items: c is a cell, u is a pulse, y is a decoy.
    public static LevelPlan Parse(string picture)
    {
        (Level level, ILookup<char, Point> marks) = Level.Parse(picture);
        List<DroneStart> drones =
        [
            .. DroneKind.All.SelectMany(kind => marks[kind.Name == "sentry" ? 'd' : kind.Name[0]].Select(at => new DroneStart(kind, at))),
        ];
        List<Point> patrolPoints = [.. marks['p'].DefaultIfEmpty(drones.FirstOrDefault().At)];
        var items = new Dictionary<Point, Item>();
        foreach (Point at in marks['c']) items[at] = Item.Cell;
        foreach (Point at in marks['u']) items[at] = Item.Pulse;
        foreach (Point at in marks['y']) items[at] = Item.Decoy;
        return new LevelPlan(level, marks['@'].Single(), drones, patrolPoints, items);
    }
}
```

In `LevelGenerator.Create`, everything from the drones on:

```csharp
    List<Point> free = rooms.Skip(1).SelectMany(room => room.Points()).Where(at => level[at] == Tile.Floor).ToList();
    var drones = new List<DroneStart>();
    for (int i = 0; i < depth + 2 && free.Count > 3; i++) drones.Add(new DroneStart(DroneKind.Roll(depth, dice), TakeOne(free, dice)));

    var items = new Dictionary<Point, Item>
    {
        [TakeOne(free, dice)] = Item.Cell,
        [TakeOne(free, dice)] = Item.Cell,
        [TakeOne(free, dice)] = dice.Chance(50) ? Item.Pulse : Item.Decoy,
    };
    return new LevelPlan(level, start, drones, rooms.ConvertAll(room => room.Centre), items);
}

// Picks a place and takes it off the list, so that nothing else ends up there.
private static Point TakeOne(List<Point> places, Dice dice)
{
    int index = dice.Below(places.Count);
    Point at = places[index];
    places.RemoveAt(index);
    return at;
}
```

### Step 5: `Game.cs`

A lot of small changes, so here's the whole file:

```csharp
using System.Diagnostics.CodeAnalysis;

namespace Cinderdeep.Core;

public enum Command { Wait, North, South, West, East, UsePulse, UseDecoy }

public enum GameStatus { Playing, Escaped, Destroyed }

// The rules of Cinderdeep. It knows nothing about keys, colours or windows.
public sealed class Game
{
    public const int FullCharge = 20;
    private const int SightRadius = 9;
    private const int CellCharge = 6;
    private const int PulseTurns = 5;
    private const int DecoyTurns = 8;
    private const int DecoyNoise = 15;      // steps

    private const int LiftRecharge = 5;
    private const int EmberDamage = 1;
    private const int RamNoise = 12;        // steps
    private const int SearchTurns = 4;      // once round

    private readonly Dice _dice;
    private readonly List<Drone> _drones = [];
    private readonly List<string> _news = [];
    private readonly HashSet<Point> _explored = [];
    private readonly Dictionary<Point, Item> _items = [];
    private readonly Dictionary<Item, int> _bag = [];
    private IReadOnlyList<Point> _patrolPoints = [];
    private HashSet<Point> _inLine = [];    // in line of sight, at any distance a drone might see
    private (Point At, int TurnsLeft)? _decoy;

    public Game(ulong seed)
    {
        _dice = new Dice(seed);
        Enter(LevelGenerator.Create(Depth, _dice));
    }

    // Starts on a level of your own. The levels below it still come from the dice.
    public Game(LevelPlan plan, ulong seed = 0)
    {
        _dice = new Dice(seed);
        Enter(plan);
    }

    public Level Level { get; private set; }
    public int Depth { get; private set; } = 1;
    public Point Probe { get; private set; }
    public int Charge { get; private set; } = FullCharge;    // health and battery in one
    public int Turn { get; private set; }
    public GameStatus Status { get; private set; }
    public IReadOnlyList<Drone> Drones => _drones;
    public IReadOnlyList<string> News => _news;              // what happened in the last turn

    public IReadOnlyDictionary<Point, Item> Items => _items;  // lying around on this level
    public int InBag(Item item) => _bag.GetValueOrDefault(item);

    public IReadOnlySet<Point> Visible { get; private set; }    // what the probe sees now
    public IReadOnlySet<Point> Explored => _explored;         // what it has ever seen on this level

    // meaning: MemberNotNull = after this method, these are certain to have a value.
    [MemberNotNull(nameof(Level), nameof(Visible))]
    private void Enter(LevelPlan plan)
    {
        if (!plan.Level.IsOpen(plan.Start)) throw new ArgumentException($"The probe can't start inside a wall, at {plan.Start}.", nameof(plan));
        Level = plan.Level;
        Probe = plan.Start;
        _drones.Clear();
        _patrolPoints = plan.PatrolPoints;
        _drones.AddRange(plan.Drones.Select(drone => new Drone(drone.Kind, drone.At, new Patrol(_dice.Pick(_patrolPoints)))));
        _items.Clear();
        foreach ((Point at, Item item) in plan.Items) _items[at] = item;
        _decoy = null;
        _explored.Clear();
        LookAround();
    }

    [MemberNotNull(nameof(Visible))]
    private void LookAround()
    {
        _inLine = Sight.From(Level, Probe, Math.Max(SightRadius, DroneKind.All.Max(kind => kind.Sight)));
        Visible = _inLine.Where(at => IsNear(at, SightRadius)).ToHashSet();
        _explored.UnionWith(Visible);
    }

    // Does one thing, then lets every drone do one thing.
    // Returns false if it wasn't possible: then no time passes.
    public bool Step(Command command)
    {
        if (Status != GameStatus.Playing) return false;
        _news.Clear();
        if (!Act(command)) return false;

        Turn++;
        if (Level[Probe] == Tile.Embers) LoseCharge(EmberDamage, $"The embers burn: -{EmberDamage} charge.");
        if (Status != GameStatus.Playing) return true;
        switch (Level[Probe])
        {
            case Tile.Core:
                Status = GameStatus.Escaped;
                _news.Add("You have the core. The winch pulls you out.");
                return true;
            case Tile.Lift:
                Depth++;
                Enter(LevelGenerator.Create(Depth, _dice));
                Charge = Math.Min(FullCharge, Charge + LiftRecharge);
                _news.Add($"The lift goes down to level {Depth}. Its socket still has some power.");
                return true;
        }
        PickUp();
        LookAround();
        RunDecoy();
        foreach (Drone drone in _drones)
        {
            RunDrone(drone);
            if (Status != GameStatus.Playing) break;
        }
        return true;
    }

    private bool Act(Command command)
    {
        switch (command)
        {
            case Command.Wait: return true;
            case Command.UsePulse: return UsePulse();
            case Command.UseDecoy: return UseDecoy();
        }

        Point target = Probe + command switch
        {
            Command.North => Point.North,
            Command.South => Point.South,
            Command.West => Point.West,
            Command.East => Point.East,
            _ => throw new ArgumentOutOfRangeException(nameof(command), command, "The probe doesn't know this command."),
        };
        if (DroneAt(target) is { } drone)
        {
            Ram(drone);
            return true;
        }
        if (!Level.IsOpen(target)) return false;
        Probe = target;
        return true;
    }

    private void PickUp()
    {
        if (!_items.Remove(Probe, out Item item)) return;
        if (item == Item.Cell)
        {
            Charge = Math.Min(FullCharge, Charge + CellCharge);
            _news.Add($"A charge cell: +{CellCharge} charge.");
            return;
        }
        _bag[item] = InBag(item) + 1;
        _news.Add($"You pick up a {item.ToString().ToLowerInvariant()}.");
    }

    // Takes one out of the bag. False if there's none.
    private bool TakeFromBag(Item item)
    {
        if (InBag(item) == 0) return false;
        _bag[item]--;
        return true;
    }

    private bool UsePulse()
    {
        if (!TakeFromBag(Item.Pulse)) return false;
        foreach (Drone drone in _drones.Where(drone => Visible.Contains(drone.Position))) drone.StunnedTurns = PulseTurns;
        _news.Add("A white flash. Everything in sight stops.");
        return true;
    }

    private bool UseDecoy()
    {
        if (!TakeFromBag(Item.Decoy)) return false;
        _decoy = (Probe, DecoyTurns);
        _news.Add("The decoy starts to count down. Get away from it.");
        return true;
    }

    private void RunDecoy()
    {
        if (_decoy is not (var at, var turnsLeft)) return;
        if (turnsLeft < DecoyTurns) MakeNoise(at, DecoyNoise);    // silent in the turn you drop it
        _decoy = turnsLeft > 1 ? (at, turnsLeft - 1) : null;
    }

    private void Ram(Drone drone)
    {
        // A drone that hasn't noticed you has its back panel open.
        drone.Armour -= drone.IsHunting ? 1 : drone.Armour;
        if (drone.IsDestroyed) _drones.Remove(drone);
        _news.Add(drone.IsDestroyed ? $"The {drone.Kind.Name} breaks apart." : $"You ram the {drone.Kind.Name}. It dents.");
        MakeNoise(Probe, RamNoise);
    }

    // Sound goes round corners, but not through walls. Everyone who hears it comes to look.
    private void MakeNoise(Point source, int reach)
    {
        var sound = new DistanceMap(Level, [source], at => Level.IsOpen(at) ? 1 : null);
        foreach (Drone drone in _drones.Where(drone => sound[drone.Position] <= reach)) drone.Mind = new Hunt(source);
    }

    private bool IsNear(Point at, int radius)
    {
        Point gap = at - Probe;
        return gap.X * gap.X + gap.Y * gap.Y <= radius * radius;
    }

    private void LoseCharge(int amount, string news)
    {
        Charge = Math.Max(0, Charge - amount);
        _news.Add(news);
        if (Charge == 0) Status = GameStatus.Destroyed;
    }

    private void RunDrone(Drone drone)
    {
        if (drone.StunnedTurns > 0)
        {
            drone.StunnedTurns--;
            return;
        }

        // With a wall between us, it can't see us. Without one, it depends on where it's looking.
        if (_inLine.Contains(drone.Position) && drone.Watches(Probe))
        {
            bool isNew = !drone.IsHunting;
            drone.Mind = new Hunt(Probe);
            if (isNew)
            {
                _news.Add($"A {drone.Kind.Name} has seen you!");
                if (drone.Kind.Alarm > 0)
                {
                    _news.Add("Its siren howls.");
                    MakeNoise(Probe, drone.Kind.Alarm);
                }
                return;    // it needs this turn to wake up
            }
        }

        if (!drone.IsReady()) return;
        switch (drone.Mind)
        {
            case Hunt when drone.Position.StepsTo(Probe) == 1 && drone.Kind.Damage > 0:
                LoseCharge(drone.Kind.Damage, $"A {drone.Kind.Name} shocks you: -{drone.Kind.Damage} charge.");
                break;
            case Hunt(var lastKnown):
                if (!StepTowards(drone, lastKnown)) drone.Mind = new Search(SearchTurns);
                break;
            case Search(0):
                drone.Mind = new Patrol(_dice.Pick(_patrolPoints));
                break;
            case Search(var turnsLeft):
                drone.TurnRight();
                drone.Mind = new Search(turnsLeft - 1);
                break;
            case Patrol(var target):
                if (!StepTowards(drone, target)) drone.Mind = new Search(SearchTurns);
                break;
        }
    }

    // False if it's there, or can't come any closer.
    private bool StepTowards(Drone drone, Point target)
    {
        if (drone.Position == target) return false;
        var map = new DistanceMap(Level, [target], DroneCost);
        if (map.StepFrom(drone.Position, at => at != Probe && DroneAt(at) is null) is not { } step) return false;
        drone.Move(step);
        return true;
    }

    // Drones don't cross embers: the heat blinds them.
    private int? DroneCost(Point at) => Level[at] is Tile.Wall or Tile.Embers ? null : 1;

    public Drone? DroneAt(Point at) => _drones.Find(drone => drone.Position == at);
}
```

### Step 6: keys, screen and autopilot

`Keys.cs` gets two lines:

```csharp
ConsoleKey.P => Command.UsePulse,
ConsoleKey.D => Command.UseDecoy,
```

`Screen.cs` shows items, your bag, and every drone in view, in words:

```csharp
using System.Text;
using Cinderdeep.Core;

namespace Cinderdeep;

// Turns a game into text. It only reads the game: drawing never changes anything.
public static class Screen
{
    private const string Reset = "\e[0m", Dim = "\e[90m", Bright = "\e[37m";
    private const string Cyan = "\e[1;96m", Red = "\e[1;91m", Magenta = "\e[1;95m", Amber = "\e[93m", Ember = "\e[38;5;208m", Green = "\e[1;92m";

    // https://no-color.org: set NO_COLOR to anything to switch colours off.
    private static readonly bool s_colour = string.IsNullOrEmpty(Environment.GetEnvironmentVariable("NO_COLOR"));

    public static string Render(Game game)
    {
        var frame = new StringBuilder();
        string? current = null;
        foreach (Point at in game.Level.Points())
        {
            if (at.X == 0 && at.Y > 0) frame.Append('\n');
            (char symbol, string colour) = Look(game, at);
            if (s_colour && colour != current) frame.Append(current = colour);    // only when it changes
            frame.Append(symbol);
        }
        if (s_colour) frame.Append(Reset);
        frame.Append($"\n\nCharge {Bar(game.Charge, Game.FullCharge)} {game.Charge}/{Game.FullCharge}   Level {game.Depth}   Turn {game.Turn}");
        frame.Append($"   Pulses {game.InBag(Item.Pulse)}   Decoys {game.InBag(Item.Decoy)}");
        frame.Append($"\n{string.Join(' ', game.News)}");
        foreach (Drone drone in game.Drones.Where(drone => game.Visible.Contains(drone.Position)))
            frame.Append($"\n{Arrow(drone.Facing)} {Describe(drone)}");
        return frame.Append("\n\narrows move, space waits, p pulse, d decoy, o explores, > to lift, q quits").ToString();
    }

    private static (char Symbol, string Colour) Look(Game game, Point at)
    {
        if (at == game.Probe) return ('@', Cyan);
        Tile tile = game.Level[at];
        if (!game.Visible.Contains(at))
            return game.Explored.Contains(at) ? (Level.Symbol(tile), Dim) : (' ', Dim);
        if (game.DroneAt(at) is { } drone)
            return (Arrow(drone.Facing), drone.StunnedTurns > 0 ? Dim : drone.Mind switch { Patrol => Amber, Search => Magenta, Hunt => Red });
        if (game.Items.TryGetValue(at, out Item item)) return (Symbol(item), Green);
        return (Level.Symbol(tile), tile switch
        {
            Tile.Lift or Tile.Core => Amber,
            Tile.Embers => Ember,
            _ => Bright,
        });
    }

    private static char Symbol(Item item) => item switch
    {
        Item.Cell => '+',
        Item.Pulse => '!',
        Item.Decoy => '?',
        _ => throw new ArgumentOutOfRangeException(nameof(item), item, "This item has no symbol."),
    };

    // In words as well as in colour, for players who can't tell the colours apart.
    private static string Describe(Drone drone) => $"{drone.Kind.Name}, armour {drone.Armour}, " + (drone.StunnedTurns > 0
        ? $"stunned for {drone.StunnedTurns}"
        : drone.Mind switch { Patrol => "on patrol", Search => "looking around", Hunt => "hunting" });

    private static char Arrow(Point facing) =>
        facing == Point.North ? '↑' : facing == Point.South ? '↓' : facing == Point.West ? '←' : '→';

    private static string Bar(int value, int full) => $"[{new string('=', value)}{new string(' ', full - value)}]";
}
```

And in `Autopilot.cs`, `Explore` also walks to items it can see:

```csharp
// Towards the nearest item in view, or place next to something unknown. Null when there's neither.
public static Command? Explore(Game game) => Towards(game, game.Explored.Where(at => IsFrontier(game, at) || (game.Visible.Contains(at) && game.Items.ContainsKey(at))));
```

### Step 7: tests

`DroneKindTests.cs`:

```csharp
using System.Text;
using System.Text.Json;
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class DroneKindTests
{
    private const string Good = """[{ "name": "sentry", "armour": 2, "damage": 2, "sight": 9, "speed": 100, "alarm": 0, "fromLevel": 1, "weight": 6 }]""";

    private static IReadOnlyList<DroneKind> Parse(string json) => DroneKind.Parse(new MemoryStream(Encoding.UTF8.GetBytes(json)));

    [Fact]
    public void The_file_in_the_game_is_right()
    {
        Assert.Equal(["sentry", "lookout", "warden"], DroneKind.All.Select(kind => kind.Name));
    }

    [Theory]
    [InlineData("\"speed\": 100", "\"speed\": 0", "drones.json, sentry: speed must be from 10 to 100.")]
    [InlineData("\"armour\": 2", "\"armour\": 0", "drones.json, sentry: armour must be at least 1.")]
    [InlineData("\"fromLevel\": 1", "\"fromLevel\": 2", "drones.json: at least one drone needs fromLevel 1.")]
    public void A_wrong_number_is_named(string from, string to, string message)
    {
        var problem = Assert.Throws<InvalidDataException>(() => Parse(Good.Replace(from, to)));

        Assert.Equal(message, problem.Message);
    }

    [Theory]
    [InlineData("\"speed\"", "\"sped\"")]
    [InlineData("\"weight\": 6", "\"weight\": \"6\"")]
    [InlineData(", \"alarm\": 0", "")]
    public void A_typing_mistake_is_an_error(string from, string to)
    {
        Assert.Throws<JsonException>(() => Parse(Good.Replace(from, to)));
    }

    [Fact]
    public void Kinds_come_up_as_often_as_their_weight_says()
    {
        var dice = new Dice(5);
        Dictionary<string, int> counts = Enumerable.Range(0, 12_000).Select(_ => DroneKind.Roll(5, dice).Name).CountBy(name => name).ToDictionary();

        Assert.InRange(counts["sentry"], 5_800, 6_200);     // 6 of 12
        Assert.InRange(counts["lookout"], 2_800, 3_200);    // 3 of 12
        Assert.InRange(counts["warden"], 2_800, 3_200);     // 3 of 12
        Assert.All(Enumerable.Range(0, 100), _ => Assert.Equal("sentry", DroneKind.Roll(1, dice).Name));
    }
}
```

`ItemTests.cs`:

```csharp
using Cinderdeep.Core;

namespace Cinderdeep.Tests;

public class ItemTests
{
    private static Game Start(string picture) => new(LevelPlan.Parse(picture));

    [Fact]
    public void A_cell_never_charges_above_full()
    {
        Game game = Start("@c");

        game.Step(Command.East);

        Assert.Equal(Game.FullCharge, game.Charge);
        Assert.Empty(game.Items);
    }

    [Fact]
    public void Using_something_you_do_not_have_takes_no_time()
    {
        Game game = Start("@.");

        Assert.False(game.Step(Command.UsePulse));
        Assert.False(game.Step(Command.UseDecoy));
        Assert.Equal(0, game.Turn);
    }

    [Fact]
    public void A_pulse_stops_a_drone_for_five_turns()
    {
        Game game = Start("""
            d#
            @u
            """);
        Drone drone = game.Drones.Single();
        drone.Mind = new Hunt(game.Probe);
        game.Step(Command.East);
        game.Step(Command.UsePulse);
        int charge = game.Charge;

        for (int turn = 0; turn < 4; turn++) game.Step(Command.Wait);

        Assert.Equal(charge, game.Charge);
        Assert.Equal(0, drone.StunnedTurns);
        Assert.Equal(0, game.InBag(Item.Pulse));
    }

    [Fact]
    public void A_decoy_calls_drones_away_from_you()
    {
        Game game = Start("""
            @y.......
            .#######.
            .########
            ....l....
            """);
        game.Step(Command.East);
        game.Step(Command.UseDecoy);
        game.Step(Command.Wait);

        Hunt hunt = Assert.IsType<Hunt>(game.Drones.Single().Mind.Value);
        Assert.Equal(new Point(1, 0), hunt.LastKnown);
    }

    [Fact]
    public void A_warden_acts_every_second_turn_and_hits_hard()
    {
        Game game = Start("@w");
        game.Drones.Single().Mind = new Hunt(game.Probe);
        List<int> charge = [];

        for (int turn = 0; turn < 4; turn++)
        {
            game.Step(Command.Wait);
            charge.Add(game.Charge);
        }

        Assert.Equal([20, 16, 16, 12], charge);
    }

    [Fact]
    public void A_lookout_wakes_the_others_but_does_no_harm()
    {
        Game game = Start("""
            l#d..
            .#.#.
            @....
            """);

        game.Step(Command.Wait);

        Assert.Contains("Its siren howls.", game.News);
        Assert.All(game.Drones, drone => Assert.True(drone.IsHunting));
        Assert.Equal(Game.FullCharge, game.Charge);
    }
}
```

In `GameTests.cs`, the messages now say `sentry`, and `Drone.Damage` becomes a constant in the test. In `LevelGeneratorTests.cs`, the check on the drones covers everything that has a place:

```csharp
List<Point> taken = [plan.Start, .. plan.Drones.Select(drone => drone.At), .. plan.Items.Keys];
Assert.All(taken, at => Assert.Equal(Tile.Floor, plan.Level[at]));
Assert.Distinct(taken);
```

```text
Passed!  - Failed:     0, Passed:    52, Skipped:     0, Total:    52
```

## How it works

### Data, not subclasses

Ask what's different between two kinds of drone. If the answer is a **number**, it goes into the file. If it's **behaviour**, it needs code. The lookout looked like behaviour: it screams. But "how far its alarm carries" is a number, and for the others it's 0. So there's no lookout anywhere in `Game.cs`. A new kind is one new line of JSON.

### A file you can trust

A file is written by hand, so it has typing mistakes. The worst ones don't crash: `"sped": 50` would be ignored, the speed would quietly be 0, and the warden would never move. You'd notice weeks later, or never.

Three settings turn silent mistakes into errors:

| Setting | Catches |
|---|---|
| `UnmappedMemberHandling = Disallow` | a name that doesn't exist, such as `"sped"` |
| `RespectRequiredConstructorParameters` | a missing value, which would become 0 |
| `RespectNullableAnnotations` | `null` where the code expects text |

`Check` then looks at the values, and its messages name the file, the drone and the rule: `drones.json, sentry: speed must be from 10 to 100.` Someone who has never seen the code can fix that.

### Speed is saved-up energy

A warden acts every second turn. The quick way is `if (Turn % 2 == 0)`, and then half of all wardens move on the same turn, all together, for ever. And how would you do 75%?

Instead, every drone earns its `Speed` in energy each turn, and an action costs 100:

| Turn | Speed 75: energy before | Acts? | Left |
|---|---|---|---|
| 1 | 75 | no | 75 |
| 2 | 150 | yes | 50 |
| 3 | 125 | yes | 25 |
| 4 | 100 | yes | 0 |

Three actions in four turns, spread out evenly, in whole numbers. Roguelikes have done it this way for decades. Patrol fits in as well: on its round, a drone earns half.

### When a promise breaks

D4 said: if we can't see it, it can't see us. That was true because both saw 9 tiles far. A lookout sees 12. So `LookAround` now works out the line of sight as far as *any* drone can see, and keeps it as `_inLine`. What you see is the near part of that. The rule is still fair, it just has two parts now: is there a clear line, and is it near enough for *these* eyes?

When a shortcut depends on something being true, write down what. The comment in D4 did, and that's how this line was found.

> [!PITFALL]
> **`Random` choices by weight, with a list of names.** People often write `["sentry", "sentry", "lookout"]` and pick one. It works until the weights are 60 and 35. `Roll` takes one number below the total and walks along until it's used up. Each kind gets a stretch as long as its weight.

> [!CHALLENGE]
> 1. Add a `hound`: armour 1, damage 1, sight 7, speed **200**, from level 4, weight 2. The check refuses that speed. Why was that check a good idea? Make 200 work: two actions in one turn.
> 2. What's the first thing that would need code, not just a number: a drone that repairs others, one that sees through walls, or one that's invisible on embers?

> [!CHECK]
> - What happens if `drones.json` says `"armor": 2`?
> - A drone has speed 40. In which of the first five turns does it act?
> - Why does `Create` take places off the list as it uses them?
> - Why does the screen describe the drones in words, when the colours already show it?

## Solution: hounds

Try the challenge before reading this.

**1.** With speed 200, `IsReady` pays for one action per turn and the rest of the energy piles up, unused. The hound would be exactly as fast as a sentry, and the file would say otherwise. A limit in the check says honestly what the code can do.

To allow it, split earning from paying. In `Drone`:

```csharp
internal void GainEnergy() => _energy += Mind is Patrol ? Kind.Speed / 2 : Kind.Speed;    // on patrol they save power

// Pays for one action, if there's enough.
internal bool TryPay()
{
    if (_energy < ActionCost) return false;
    _energy -= ActionCost;
    return true;
}
```

In `Game.RunDrone`, the part from `if (!drone.IsReady()) return;` becomes a method of its own, called as often as there's energy:

```csharp
    drone.GainEnergy();
    while (Status == GameStatus.Playing && drone.TryPay()) Act(drone);
}

private void Act(Drone drone)
{
    switch (drone.Mind)
    // ... as before
```

Then the check may say 200. The test:

```csharp
[Fact]
public void A_hound_moves_two_tiles_a_turn()
{
    Game game = Start("@.....h");
    game.Drones.Single().Mind = new Hunt(game.Probe);

    game.Step(Command.Wait);

    Assert.Equal(new Point(4, 0), game.Drones.Single().Position);
}
```

**2.** The one that repairs others. It *does* something new, so it needs code. Seeing through walls is a yes or no that the sight check could read, and invisible on embers is one for `Screen` and the autopilot. Those need a little code once, and are data ever after.

The walkthrough goes on without the hound.

## Checkpoint

D7 done: three kinds of drone from a file that's checked, three items, and speed that isn't all or nothing. Next: **D8, Saved games and replays**, and the sentence from D2 that you were asked to remember.
