---
title: Files, streams and JSON
group: Robustness
summary: Reading and writing files, paths, using and IDisposable, streaming big files, and System.Text.Json.
---
## Files and paths

```csharp
string dir  = Path.Combine(AppContext.BaseDirectory, "saves");   // never build paths with + "/"
string file = Path.Combine(dir, "hero.json");
Directory.CreateDirectory(dir);                                  // no-op if it exists

File.WriteAllText(file, "hello");
string text = File.ReadAllText(file);
File.AppendAllLines("log.txt", ["one", "two"]);
string[] lines = File.ReadAllLines("log.txt");                   // whole file in memory
foreach (string line in File.ReadLines("big.log")) { }           // streamed, one line at a time

File.Exists(file); File.Delete(file); File.Move(a, b, overwrite: true);
Path.GetFileName(file);       // "hero.json"
Path.GetExtension(file);      // ".json"
```

## using and IDisposable

```csharp
using (var writer = new StreamWriter("out.txt"))   // Dispose() runs at the closing brace
{
    writer.WriteLine("line 1");
}

using var reader = new StreamReader("out.txt");    // using declaration: disposed at the end of the scope
string? first = reader.ReadLine();
```

Anything holding an OS resource (a file, network connection or database connection) implements `IDisposable`. `using` guarantees `Dispose()` runs, even if an exception is thrown. Without it, the file can stay locked until the garbage collector gets around to it.

## Async file I/O

```csharp
string text = await File.ReadAllTextAsync(path, ct);
await File.WriteAllTextAsync(path, text, ct);
await foreach (string line in File.ReadLinesAsync(path, ct)) { }   // .NET 7+
```

## JSON with System.Text.Json

```csharp
using System.Text.Json;

record SaveGame(string Hero, int Hp, List<string> Inventory);

var options = new JsonSerializerOptions
{
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase   // Hp → "hp"
};

var save = new SaveGame("Ari", 18, ["potion", "map"]);
string json = JsonSerializer.Serialize(save, options);
// { "hero": "Ari", "hp": 18, "inventory": ["potion", "map"] }

SaveGame? loaded = JsonSerializer.Deserialize<SaveGame>(json, options);   // T? because "null" is valid JSON

await using var stream = File.Create("save.json");
await JsonSerializer.SerializeAsync(stream, save, options);
```

Reuse one `JsonSerializerOptions` instance; creating a new one per call is slow. Useful attributes: `[JsonPropertyName("hit_points")]`, `[JsonIgnore]`, and `[JsonConverter(typeof(JsonStringEnumConverter))]` to store enums as names.

> [!PYTHON]
> `File.ReadAllText` is `open(p).read()`, `using` is `with open(...) as f:`, `File.ReadLines` is iterating over a file object, and `JsonSerializer` is `json.dumps`/`json.loads`, but typed: you get a `SaveGame` back, not a `dict`.

> [!PITFALL]
> `File.ReadAllLines` on a multi-gigabyte log loads it all into memory. Use `File.ReadLines` (lazy) for anything that might be large.
