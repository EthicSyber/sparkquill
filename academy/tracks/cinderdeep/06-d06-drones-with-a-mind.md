---
title: "D6: Drones with a mind"
group: "Part 3: Minds"
summary: Patrol, hunt and search as a union type, eyes in front, noise that travels round corners, and sneaking up from behind.
decks: [csharp]
---
## Why

A drone sees you, comes the shortest way, and shocks. Leave its sight for one moment, and it stops as if you'd never existed. It's a perfect hunter with no memory.

A good guard is more human: it walks its round, half asleep. It has a back. It comes to look when it hears something. When it loses you, it looks around for a while, then gives up. Every one of those is something you can **use**, and that's what makes a stealth game.

## Pseudocode

A drone is always doing one of three things:

| State | What it knows | What it does | What comes next |
|---|---|---|---|
| Patrol | a target | walks there, one step every two turns | there: search |
| Hunt | the last place it knows of | goes there, shocks if you're next to it | there, and nobody: search |
| Search | turns left | stays, and turns round | no turns left: patrol somewhere else |

- From any state: if it sees you, it hunts. If it hears something, it hunts towards the sound.
- On patrol it sees only what's in front of it. When hunting it looks all around.
- Ramming makes noise. A drone that isn't hunting is destroyed by one hit.

## Walkthrough

### Step 1: `src/Cinderdeep.Core/Mind.cs`

```csharp
namespace Cinderdeep.Core;

// What a drone is busy with. Each state carries only what it needs.
// meaning: union = a value that is exactly one of these types.
public union Mind(Patrol, Hunt, Search);

public sealed record Patrol(Point Target);       // on its round, half asleep
public sealed record Hunt(Point LastKnown);      // after something it saw or heard
public sealed record Search(int TurnsLeft);      // it was here a moment ago...
```

### Step 2: `src/Cinderdeep.Core/Drone.cs`

```csharp
namespace Cinderdeep.Core;

// A security drone. Nobody told it that the data centre burned down.
public sealed class Drone(Point position, Mind mind)
{
    public const int Damage = 2;
    public const int FullArmour = 2;
    public const int SightRadius = 9;

    public Point Position { get; private set; } = position;
    public Point Facing { get; private set; } = Point.South;
    public Mind Mind { get; internal set; } = mind;
    public int Armour { get; internal set; } = FullArmour;
    public bool IsDestroyed => Armour <= 0;
    public bool IsHunting => Mind is Hunt;

    // Is this place in front of the drone, and near enough? Walls are somebody else's business.
    // A hunting drone looks all around.
    public bool Watches(Point place)
    {
        Point gap = place - Position;
        bool near = gap.X * gap.X + gap.Y * gap.Y <= SightRadius * SightRadius;
        bool inFront = gap.X * Facing.X + gap.Y * Facing.Y > 0;
        return near && (inFront || IsHunting);
    }

    internal void Move(Point step)
    {
        Position += step;
        Facing = step;
    }

    internal void TurnRight() => Facing = new Point(-Facing.Y, Facing.X);
}
```

### Step 3: places to patrol

A `LevelPlan` gets one more list, and the generator fills it with the middle of every room:

```csharp
namespace Cinderdeep.Core;

// A level that's ready to play: the map, where everyone starts, and the places the drones look after.
public sealed record LevelPlan(Level Level, Point Start, IReadOnlyList<Point> Drones, IReadOnlyList<Point> PatrolPoints)
{
    // @ is the probe, d is a drone and p is a place to patrol. Without a p, the drones stay where they are.
    public static LevelPlan Parse(string picture)
    {
        (Level level, ILookup<char, Point> marks) = Level.Parse(picture);
        List<Point> drones = [.. marks['d']];
        List<Point> patrolPoints = [.. marks['p'].DefaultIfEmpty(drones.FirstOrDefault())];
        return new LevelPlan(level, marks['@'].Single(), drones, patrolPoints);
    }
}
```

```csharp
return new LevelPlan(level, start, [.. drones], rooms.ConvertAll(room => room.Centre));
```

### Step 4: `Game.cs`

New numbers and a field:

```csharp
private const int RamNoise = 12;        // steps
private const int SearchTurns = 4;      // once round
```

```csharp
private const int SightRadius = Drone.SightRadius;    // as far as the drones
private IReadOnlyList<Point> _patrolPoints = [];
```

In `Enter`, every drone starts on patrol:

```csharp
_patrolPoints = plan.PatrolPoints;
_drones.AddRange(plan.Drones.Select(at => new Drone(at, new Patrol(_dice.Pick(_patrolPoints)))));
```

In `Step`, the drones no longer share a map:

```csharp
foreach (Drone drone in _drones)
{
    RunDrone(drone);
    if (Status != GameStatus.Playing) break;
}
```

`Ram` changes, `MakeNoise` is new, and `RunDrone` and `StepTowards` take the place of `MoveDrone`:

```csharp
private void Ram(Drone drone)
{
    // A drone that hasn't noticed you has its back panel open.
    drone.Armour -= drone.IsHunting ? 1 : Drone.FullArmour;
    if (drone.IsDestroyed) _drones.Remove(drone);
    _news.Add(drone.IsDestroyed ? "The drone breaks apart." : "You ram the drone. It dents.");
    MakeNoise(Probe, RamNoise);
}

// Sound goes round corners, but not through walls. Everyone who hears it comes to look.
private void MakeNoise(Point source, int reach)
{
    var sound = new DistanceMap(Level, [source], at => Level.IsOpen(at) ? 1 : null);
    foreach (Drone drone in _drones.Where(drone => sound[drone.Position] <= reach)) drone.Mind = new Hunt(source);
}

private void RunDrone(Drone drone)
{
    // If we can't see it, it can't see us. If we can, it depends on where it's looking.
    if (Visible.Contains(drone.Position) && drone.Watches(Probe))
    {
        bool isNew = !drone.IsHunting;
        drone.Mind = new Hunt(Probe);
        if (isNew)
        {
            _news.Add("A drone has seen you!");
            return;    // it needs this turn to wake up
        }
    }

    switch (drone.Mind)
    {
        case Hunt when drone.Position.StepsTo(Probe) == 1:
            LoseCharge(Drone.Damage, $"A drone shocks you: -{Drone.Damage} charge.");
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
            if (Turn % 2 == 0) break;    // on patrol they save power: one step every two turns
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
```

### Step 5: show what they think

In `Screen.cs`, a drone becomes an arrow that shows where it's looking. Amber is on patrol, purple is searching, red is hunting:

```csharp
if (game.DroneAt(at) is { } drone)
    return (Arrow(drone.Facing), drone.Mind switch { Patrol => Amber, Search => Magenta, Hunt => Red });
```

```csharp
return (Arrow(drone.Facing), drone.Mind switch { Patrol => Amber, Search => Magenta, Hunt => Red });
```

and a colour: `Magenta = "\e[1;95m"`.

```text
                   #.........###....#
                   #.........# #....#
                ########.##### #....#
               ........→@#     ###.##
                ############     #.#
```

This one came down the corridor on its round, and it's right next to you. It hasn't noticed you yet. It will next turn, so hit it now.

### Step 6: tests

The tests from before need drones that already know where you are. Tests may do something the program may not: set a drone's mind. In `Cinderdeep.Core.csproj`:

```xml
<ItemGroup>
  <InternalsVisibleTo Include="Cinderdeep.Tests" />
</ItemGroup>
```

Then `internal` things are visible to that one project. In `GameTests.cs`:

```csharp
// The drones in the picture know where the probe is.
private static Game Start(string picture)
{
    Game game = StartUnseen(picture);
    foreach (Drone drone in game.Drones) drone.Mind = new Hunt(game.Probe);
    return game;
}

// The drones in the picture are on patrol, and look south.
private static Game StartUnseen(string picture) => new(LevelPlan.Parse(picture));
```

`A_drone_behind_a_wall_stays_where_it_is` uses `StartUnseen`. The new ones:

```csharp
[Fact]
public void A_patrol_does_not_see_what_is_behind_it()
{
    Game behind = StartUnseen("@\n.\nd\n."), inFront = StartUnseen("d\n.\n@");

    behind.Step(Command.Wait);
    inFront.Step(Command.Wait);

    Assert.False(behind.Drones[0].IsHunting);
    Assert.True(inFront.Drones[0].IsHunting);
    Assert.Equal(["A drone has seen you!"], inFront.News);
}

[Fact]
public void Ramming_from_behind_destroys_a_drone_at_once()
{
    Game game = StartUnseen("@\nd\n.");

    game.Step(Command.South);

    Assert.Empty(game.Drones);
}

[Fact]
public void Noise_goes_round_corners_but_not_through_walls()
{
    Game game = StartUnseen("""
        @d#d
        .####
        ....d
        """);

    game.Step(Command.East);

    Assert.Equal([new Point(3, 0), new Point(3, 2)], game.Drones.Select(drone => drone.Position));
    Assert.Equal([false, true], game.Drones.Select(drone => drone.IsHunting));
}

[Fact]
public void A_drone_that_loses_you_looks_round_and_goes_back_to_its_patrol()
{
    Game game = Start("""
        p...d
        ####.
        #@#..
        """);
    Drone drone = game.Drones.Single();
    drone.Mind = new Hunt(new Point(4, 1));
    List<string> minds = [];

    for (int turn = 0; turn < 8; turn++)
    {
        game.Step(Command.Wait);
        minds.Add(drone.Mind.Value!.GetType().Name);
    }

    Assert.Equal(["Hunt", "Search", "Search", "Search", "Search", "Search", "Patrol", "Patrol"], minds);
}
```

```text
Passed!  - Failed:     0, Passed:    38, Skipped:     0, Total:    38
```

## How it works

### A state machine

"Always in exactly one state, with rules for what comes next" is a **state machine**. You've met many: a traffic light, a door with a lock, an order that's paid, then sent, then delivered.

The alternative creeps in by itself: `bool isHunting`, `bool isSearching`, `Point? lastKnown`, `int searchTurns`. Four fields can be combined in ways that mean nothing. What is a drone that's hunting *and* searching? What does `lastKnown` mean on patrol? Sooner or later one of these happens, and it's a bug that nobody can explain.

### States with data

With an `enum`, you'd have the three states, but the target, the last place and the turns would still be loose fields. The **union** `Mind` puts each piece of data into the state it belongs to. A `Patrol` has a target. A `Search` has turns left, and no target, because there isn't one. A combination that makes no sense can't be written down.

The patterns take the data out in the same line in which they check the state:

| Pattern | Matches |
|---|---|
| `Hunt when ...StepsTo(Probe) == 1` | a hunt, and only if we're next to it |
| `Hunt(var lastKnown)` | any other hunt; `lastKnown` gets its value |
| `Search(0)` | a search with no turns left |
| `Search(var turnsLeft)` | any other search |

They're tried from top to bottom, so the special case comes first.

> [!PITFALL]
> **A `switch` with `case` doesn't check that it's complete.** In `Screen`, `drone.Mind switch { Patrol => ..., Search => ..., Hunt => ... }` is an *expression*. Add a fourth state and the compiler warns you there. `RunDrone` uses a `switch` *statement*, and a state without a `case` simply does nothing. The challenge shows both.

### A turn to react

When a drone sees you for the first time, it uses up its turn. Without that, turning a corner in front of a drone would cost you charge before you could press a key. With it, you see `A drone has seen you!` and have one decision to make: run, or hit first.

### Sound is a distance map too

Noise isn't a circle. A drone behind a wall, 3 tiles away as the crow flies and 40 on foot, shouldn't hear a bump. `MakeNoise` starts a `DistanceMap` at the source, and everyone within 12 *steps* comes to look. That's one line of new idea, thanks to a class that knows nothing about drones.

Whoever comes doesn't know where **you** are. It knows where the *noise* was. If you've moved on, it finds an empty place, and you find its back.

> [!TIP]
> Try this: stand beside a doorway, out of sight, and wait for a drone on its round. When it has walked past, you're behind it. One hit. But that makes noise as well, so don't stay.

> [!CHALLENGE]
> 1. Some drones should be switched off until they hear something. Add a state `Sleep` to the union, and only that. Build. What does the compiler say, and what doesn't it say?
> 2. Finish it: 1 drone in 3 starts asleep. It doesn't see, but it hears.

> [!CHECK]
> - Why is `TurnsLeft` in `Search` and not a field of `Drone`?
> - A drone hears you ram another one. You walk away. Where does it go?
> - Why does the drone wait one turn after it sees you?
> - What does `InternalsVisibleTo` do?

## Solution: asleep

Try the challenge before reading this.

**1.**

```csharp
public union Mind(Patrol, Hunt, Search, Sleep);

public sealed record Sleep;
```

One warning, in `Screen.cs`:

```text
warning CS8509: The switch expression does not handle all possible values of its input type (it is not exhaustive). For example, the pattern 'Cinderdeep.Core.Sleep' is not covered.
```

It says nothing about `RunDrone`. There, a sleeping drone falls through all the cases and does nothing. This time that's just what you want. Next time it may not be, so when you add a state, look for `case` yourself.

**2.** In `Screen`, `Sleep => Dim`. In `Enter`:

```csharp
Mind mind = _dice.Chance(33) ? new Sleep() : new Patrol(_dice.Pick(_patrolPoints));
```

(with a `foreach` that adds the drones one by one). A sleeper mustn't see you, so `Watches` needs one more condition: `return Mind is not Sleep && near && (inFront || IsHunting);`. Hearing works already: `MakeNoise` sets `Hunt`, whatever the state was. After that it never sleeps again. Once awake, it's an ordinary drone.

## Checkpoint

D6 done: drones patrol, hear, hunt, search and give up, and you can use every bit of it. Next: **D7, Things to use**, and drones that aren't all the same.
