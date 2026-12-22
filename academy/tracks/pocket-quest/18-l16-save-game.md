---
title: "L16: Save game"
group: "Arc 4: Robustness"
summary: File I/O, System.Text.Json, using and IDisposable.
---
## Why

Close the game, and everything's gone: the gold, the Silver Blade, the ten rooms you explored. Objects live in memory, and memory is cleared when the program ends.

To keep them, you turn them into text, write the text to a file, and next time do the reverse. Turning objects into text or bytes is called **serializing**. We'll use **JSON**, a text format that nearly every language and tool can read.

The tricky part is what goes wrong between saving and loading. The power fails halfway. Someone edits the file. You change the game, and last month's save has fields missing. A good save system expects all of that.

## Pseudocode

- `SaveGame` is a plain record with everything worth keeping, and a version number.
- `Hero`, `Room` and `Dungeon` can each make their part of it, and be restored from it.
- `SaveFile` writes and reads the file. If the file can't be used, it throws a `SaveException` that says why.
- *Quit* becomes *save and quit*. At the start, the game offers to continue.
- When the hero dies or wins, the save is deleted.

## Walkthrough

This lesson starts from the end of L15.

### Step 1: `SaveGame.cs`, what to keep

```csharp
namespace PocketQuest;

// Everything a saved game needs, as plain data. No behaviour, no events, nothing that's worked out.
public sealed record SaveGame(
    int Version,
    DateTimeOffset SavedAt,
    HeroState Hero,
    Place Position,
    List<RoomState> Rooms,
    List<Kill> Kills)
{
    public const int CurrentVersion = 2;
}

public sealed record HeroState(
    string Name,
    int MaxHp,
    int Hp,
    int Gold,
    Weapon? EquippedWeapon,
    List<IItem> Bag,
    List<Weapon> Weapons,
    List<string> Keys,
    List<StatusEffect>? Effects = null);    // new in version 2, so an older file won't have it

public sealed record RoomState(Place Place, bool Visited, bool EnemyBeaten, bool CrateBroken, bool HasFire, List<IItem> Items);

// JSON has no tuples, so a position is written with names.
public sealed record Place(int X, int Y);
```

Why not save the `Dungeon` itself? Because it's full of things that don't belong in a file: events with listeners, private fields, enemies with behaviour. A separate, plain type also means you can change the game's classes without breaking everyone's saves.

### Step 2: `IItem.cs`, tell the kinds apart

A bag is a list of `IItem`, and in the file each one has to say what it is:

```csharp
using System.Text.Json.Serialization;

namespace PocketQuest;

// Anything the hero can carry.
// meaning: [ ... ] above a type = an attribute: a note for other code to read. These tell the
// JSON serializer what to call each kind of item, so it knows what to make when it reads one back.
[JsonDerivedType(typeof(Weapon), "weapon")]
[JsonDerivedType(typeof(Potion), "potion")]
[JsonDerivedType(typeof(Antidote), "antidote")]
[JsonDerivedType(typeof(Bandage), "bandage")]
[JsonDerivedType(typeof(Key), "key")]
public interface IItem
{
    string Name { get; }
    int Value { get; }              // what a merchant would pay, in gold
    string MenuLabel => Name;       // moved here from IUsable: every item can be in a menu
}
```

### Step 3: Each class saves its own part

In `StatusEffects.cs`, let others see the list:

```csharp
public IReadOnlyList<StatusEffect> Active => _active;
```

In `Hero.cs`:

```csharp
public HeroState Save() =>
    new(Name, MaxHp, Hp, Gold, EquippedWeapon, [.. Bag], [.. Weapons], [.. _keys], [.. Effects.Active]);
```

```csharp
// meaning: a static method that makes a Hero, because a constructor always starts at full HP.
public static Hero Restore(HeroState state)
{
    var hero = new Hero(state.Name, state.MaxHp)
    {
        Hp = Math.Clamp(state.Hp, 1, state.MaxHp),
        Gold = state.Gold,
        EquippedWeapon = state.EquippedWeapon
    };
    foreach (IItem item in state.Bag) hero.TryCarry(item);
    foreach (Weapon weapon in state.Weapons) hero.Weapons.TryAdd(weapon);
    foreach (string key in state.Keys) hero._keys.Add(key);
    foreach (StatusEffect effect in state.Effects ?? []) hero.Effects.Add(effect);
    return hero;
}
```

`Hp` and `Gold` have setters that only the class itself can use. `Restore` is inside the class, so it can.

In `Room.cs`, `Enemy` gets a private setter (`{ get; private set; }`), and:

```csharp
public RoomState Save(Place place, bool visited) =>
    new(place, visited, EnemyBeaten: Enemy is { IsAlive: false }, CrateBroken: Crate is { IsBroken: true }, HasFire, [.. Items]);
```

```csharp
// Makes a fresh room look the way it was left.
public void Restore(RoomState state)
{
    if (state.EnemyBeaten) Enemy = null;
    if (state.CrateBroken) Crate?.TakeDamage(Crate.Durability);
    HasFire = state.HasFire;
    Items.Clear();
    Items.AddRange(state.Items);
}
```

And in `Dungeon.cs`:

```csharp
public List<RoomState> SaveRooms() =>
    [.. _rooms.Select(pair => pair.Value.Save(new Place(pair.Key.X, pair.Key.Y), _visited.Contains(pair.Key)))];
```

```csharp
// Throws SaveException, and changes nothing, if the saved rooms don't fit this map.
public void Restore(Place position, IReadOnlyList<RoomState> rooms)
{
    if (!rooms.Select(state => state.Place).Append(position).All(place => _rooms.ContainsKey((place.X, place.Y))))
        throw new SaveException("It's from a different map.");

    foreach (RoomState state in rooms)
    {
        var key = (state.Place.X, state.Place.Y);
        _rooms[key].Restore(state);
        if (state.Visited) _visited.Add(key);
    }
    Position = _previous = (position.X, position.Y);
}
```

`Restore` checks everything first and changes things second. If it stopped halfway, you'd have half of one game and half of another.

### Step 4: `SaveFile.cs`

```csharp
using System.Text.Json;

namespace PocketQuest;

// Writes and reads saved games. The only class that knows they're JSON.
public static class SaveFile
{
    private static readonly JsonSerializerOptions Options = new()
    {
        WriteIndented = true,
        IgnoreReadOnlyProperties = true,    // Value and MenuLabel are worked out, so there's no need to save them
        RespectNullableAnnotations = true,  // null where the record says "never null" is a mistake in the file
        RespectRequiredConstructorParameters = true,    // and so is a missing one
    };

    // A folder for this user's data: ~/Library/Application Support on a Mac, AppData\Local on Windows.
    public static string DefaultPath => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PocketQuest", "save.json");

    public static void Write(string path, SaveGame game)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);

        // Write a new file first, then swap it in. If the power goes halfway, the old save is still whole.
        string temporary = path + ".new";
        // meaning: using = close this when the method ends, even if something throws.
        using (FileStream stream = File.Create(temporary))
        {
            JsonSerializer.Serialize(stream, game, Options);
        }
        File.Move(temporary, path, overwrite: true);
    }

    // Returns null if there's no saved game. Throws SaveException if there is one and it can't be used.
    public static SaveGame? Read(string path)
    {
        if (!File.Exists(path)) return null;
        try
        {
            using FileStream stream = File.OpenRead(path);
            SaveGame? game = JsonSerializer.Deserialize<SaveGame>(stream, Options);
            if (game is null) throw new SaveException("The file is empty.");
            if (game.Version > SaveGame.CurrentVersion)
                throw new SaveException($"It was made by a newer version of the game (save version {game.Version}).");
            if (game.Hero.MaxHp < 1 || game.Hero.Gold < 0)
                throw new SaveException("The numbers in it make no sense.");
            return game;
        }
        catch (JsonException ex)
        {
            throw new SaveException("It isn't a saved game, or it's damaged.", ex);
        }
    }
}

// meaning: a class can take its constructor's parameters right here, like a record.
public sealed class SaveException(string message, Exception? inner = null) : Exception(message, inner);
```

### Step 5: `Program.cs`

After the map has loaded, the hero and the list of kills come from the save, if there is one:

```csharp
SaveGame? saved = OfferToContinue();
Hero hero = saved is null ? NewHero() : Hero.Restore(saved.Hero);
List<Kill> kills = saved?.Kills ?? [];
```

Delete the old `starterKit`, `hero` and `kills`. The quit command becomes:

```csharp
new("q", "save and quit", SaveAndQuit, () => true),
```

Before the ending is printed:

```csharp
if (!hero.IsAlive || dungeon.Current is { IsExit: true, IsSafe: true })
    File.Delete(SaveFile.DefaultPath);    // this adventure is over
```

And at the bottom, four methods:

```csharp
static Hero NewHero()
{
    var hero = new Hero("Ari", maxHp: 40);
    foreach (IItem item in (IItem[])[new Potion(10), new Potion(10), new Antidote()])
        hero.TryCarry(item);
    return hero;
}
```

```csharp
// Returns the saved game, already put back into the dungeon, or null to start again.
SaveGame? OfferToContinue()
{
    try
    {
        if (SaveFile.Read(SaveFile.DefaultPath) is not SaveGame game) return null;
        Console.Write($"{game.Hero.Name} has a saved game from {game.SavedAt.LocalDateTime:d MMM HH:mm}. Continue? (y/n) > ");
        if (Console.ReadLine()?.Trim().ToLowerInvariant() != "y") return null;
        dungeon.Restore(game.Position, game.Rooms);
        return game;
    }
    catch (Exception ex) when (ex is SaveException or IOException or UnauthorizedAccessException)
    {
        Console.WriteLine($"Can't use the saved game. {ex.Message} Starting a new one.");
        return null;
    }
}
```

```csharp
void SaveAndQuit()
{
    try
    {
        SaveFile.Write(SaveFile.DefaultPath, Snapshot());
        ending = "Saved. See you soon.";
        playing = false;
    }
    catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
    {
        Console.WriteLine($"The game couldn't be saved. {ex.Message}");
    }
}
```

```csharp
SaveGame Snapshot() => new(
    SaveGame.CurrentVersion, DateTimeOffset.Now, hero.Save(),
    new Place(dungeon.Position.X, dungeon.Position.Y), dungeon.SaveRooms(), [.. kills]);
```

Walk to the camp, quit, and start again:

```text
n north, e east, s south, w west, b bag, i inventory, q save and quit > q

Saved. See you soon.
Ari: 40/40 HP, bare fists, 7g
```

```text
Ari has a saved game from 22 Dec 22:15. Continue? (y/n) > y
Somewhere in these caves, a Skeleton King guards the way out.

An old camp.
    ?
  ? @ ?
?   .
. . .
```

The rooms you'd seen are still on the map.

### Step 6: Look inside, then break it

Open `save.json`. The folder depends on your system: `~/Library/Application Support/PocketQuest` on a Mac, `%LOCALAPPDATA%\PocketQuest` on Windows, `~/.local/share/PocketQuest` on Linux. It starts like this:

```json
{
  "Version": 2,
  "SavedAt": "2026-12-22T22:15:12.0454545+00:00",
  "Hero": {
    "Name": "Ari",
    "MaxHp": 40,
    "Hp": 40,
    "Gold": 7,
    "EquippedWeapon": null,
    "Bag": [
      {
        "$type": "potion",
        "Amount": 10
      },
```

Now be the thing that goes wrong. Change something, start the game, and see what it says:

| What you do | What the game says after "Can't use the saved game." |
|---|---|
| Delete the second half of the file | It isn't a saved game, or it's damaged. |
| Change `"potion"` to `"cake"` | It isn't a saved game, or it's damaged. |
| Change `"Version"` to `3` | It was made by a newer version of the game (save version 3). |
| Change `"MaxHp"` to `0` | The numbers in it make no sense. |
| Change a room's `"X"` to `99`, and answer `y` | It's from a different map. |

Each time, a new game starts instead of a crash.

## How it works

### `using`, and things that must be closed

An open file is something you borrowed from the operating system. The garbage collector clears up memory, but it does that when it feels like it, and until then another program may not be able to use the file.

A class that holds something like that implements `IDisposable`, an interface with one method, `Dispose`. `using` calls it for you, at a moment you can point to:

```csharp
using (FileStream stream = File.Create(temporary))
{
    JsonSerializer.Serialize(stream, game, Options);
}   // closed here

using FileStream stream = File.OpenRead(path);   // closed when the block it's in ends
```

It's shorthand for `try` and `finally`, so it also closes the file when something throws. `Write` uses the first form because the file has to be closed **before** it can be moved.

### Never write over the only good copy

`File.Create(path)` empties the file first. If the program is killed before it finishes writing, the old save is gone and the new one is half a file.

So `Write` makes `save.json.new`, finishes it, and then swaps it in with `File.Move`. Renaming a file within one folder is a single step on ordinary disks. At every moment there's a complete save on disk: the old one or the new one.

### What a serializer does, and doesn't

`JsonSerializer.Serialize` goes through the public properties and writes each one. `Deserialize` calls the constructor with the values it finds, matching them by name.

- `Value` on an item is worked out from other values, so it shouldn't be saved. `IgnoreReadOnlyProperties` skips it. A record's own parameters are kept.
- An `IItem` could be anything. `[JsonDerivedType]` adds a `$type` to each item and lists what's allowed.
- C#'s "this is never null" is only checked by the compiler, and the compiler never sees the file. `RespectNullableAnnotations` makes the serializer check as well, and `RespectRequiredConstructorParameters` refuses a file that leaves out something the record needs.

> [!PITFALL]
> **A file is input, even if your own program wrote it.** The serializer checks the *shape*: a number is a number. It doesn't know that a hero can't have 0 max HP. Check the values that your code depends on, just as you'd check what someone types.

### Versions

You will change the format. In this one, `Effects` came later: saves from version 1 have no such field. It has a default value, `null`, so an old file still loads, and `Restore` treats `null` as "no effects".

| The file is | What to do |
|---|---|
| older | Load it, and fill in what's missing. |
| the same | Load it. |
| newer | Refuse. You can't know what the new fields mean, and saving again would throw them away. |

**Adding** something with a default is easy. **Renaming** or changing what a number means isn't, because the old file still has the old name. That's when you use the version number, and convert. So put a version in the very first format you ever write. It costs one line, and you can't add it afterwards to files that already exist.

> [!INTERVIEW]
> "What does `using` do?" It calls `Dispose` when the block ends, even if an exception is thrown, because the compiler turns it into `try` and `finally`. A good follow-up to be ready for: "Doesn't the garbage collector do that?" It frees memory, at a time you can't predict. Files, network connections and locks need to be given back right away.

> [!CHALLENGE]
> 1. Quit after your first kill, continue, and beat another slime. *First blood* is announced again, because achievements aren't saved. Save them, as version 3, and make sure that version 2 saves still load.
> 2. If a save can't be used, the next save writes over it. Keep a copy as `save.json.old`, so a player can send it to you.
> 3. Think about it: some serializers write the full C# class name into the file, and create whatever class the file asks for. That needs no `[JsonDerivedType]` list. Why is it dangerous?

> [!CHECK]
> - Why is there a `SaveGame` record, rather than saving `Hero` directly?
> - What would happen without `[JsonDerivedType]` when you load a bag?
> - Why write to a second file and then move it?
> - A file has a newer version than the game knows. Why not just try?

## Solution: version 3

Try the challenge before reading this.

**1.** In `SaveGame`, one more parameter at the end, with a default, and a new version number:

```csharp
    List<Kill> Kills,
    List<string>? Achievements = null)    // new in version 3
{
    public const int CurrentVersion = 3;
}
```

`Achievements` lets you read what's been earned, and put it back quietly:

```csharp
public IReadOnlyCollection<string> All => _earned;
```

```csharp
// Puts back what was earned before, without announcing it again.
public void Restore(IEnumerable<string> names) => _earned.UnionWith(names);
```

In `Program.cs`, just before `achievements.Watch(...)`:

```csharp
achievements.Restore(saved?.Achievements ?? []);
```

and `[.. achievements.All]` goes at the end of `Snapshot`. A version 2 file has no list, so `?? []` starts with none.

**2.** In the `catch` of `OfferToContinue`:

```csharp
if (ex is SaveException) File.Copy(SaveFile.DefaultPath, SaveFile.DefaultPath + ".old", overwrite: true);
```

Only for `SaveException`. If the file couldn't be read at all, copying it won't work either.

**3.** Whoever can change the file decides which classes your program creates, and some classes do things when they're created or filled in, like starting a program or deleting a file. Attackers have used exactly this to take over servers. .NET's old `BinaryFormatter` worked that way, and it was removed for that reason. A short list of allowed names, like yours, can't be talked into anything else.

## Checkpoint

L16 done: the game saves and continues, survives a damaged file, and loads saves from older versions. Next: **L17, Async**, where the game saves itself while you're still deciding which way to go.
