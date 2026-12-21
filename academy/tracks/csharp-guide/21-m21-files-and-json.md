---
title: "M21: Files, streams and JSON"
group: "Part 4: Robust code"
summary: File, Directory and Path, streams, readers and writers, IDisposable, CSV (and CSV injection), System.Text.Json with options, attributes and source generation, and crash-safe saves.
decks: [csharp]
---
## What you'll learn

- `File`, `Directory` and `Path` for everyday file work
- Streams, readers and writers, and when to use them instead of `File.ReadAllText`
- `using`, `IDisposable` and `IAsyncDisposable`, and writing a disposable class
- CSV done properly, and the CSV injection attack
- System.Text.Json: serialising records, options, attributes, `JsonNode`, and source generation
- Saving files so a crash can never leave them half-written

## File, Directory and Path

The static `File`, `Directory` and `Path` classes cover most everyday needs in one line each:

```csharp
string dir = Path.Combine(Path.GetTempPath(), "m21-demo");
Directory.CreateDirectory(dir);                          // fine if it already exists

string file = Path.Combine(dir, "todo.txt");
File.WriteAllText(file, "Buy milk\n");
File.AppendAllLines(file, ["Call Ada", "Write tests"]);

Console.WriteLine(File.ReadAllText(file).Length);        // characters
Console.WriteLine(File.ReadAllLines(file)[^1]);          // last line
Console.WriteLine(Path.GetFileName(file));
Console.WriteLine(Path.GetExtension(file));
Console.WriteLine(Path.ChangeExtension(file, ".bak").EndsWith("todo.bak"));
Console.WriteLine(Directory.GetFiles(dir, "*.txt").Length);
```

```text
30
Write tests
todo.txt
.txt
True
1
```

Always build paths with `Path.Combine` instead of gluing strings with `"/"` or `"\"`: it uses the right separator for the operating system. `Path.GetTempPath()` is a writable scratch folder on every OS, and `Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData)` is the right place for an app's own files.

`ReadAllText` and `ReadAllLines` load the whole file into memory. For big files, use `File.ReadLines`, which streams one line at a time (M19 showed the difference: 49 MB versus out of memory).

## Streams, readers and writers

Underneath, every file is a **stream** of bytes: a `FileStream`. Text needs an encoding to turn characters into bytes, which is what `StreamReader` and `StreamWriter` add (UTF-8 by default):

```csharp
string path = Path.Combine(Path.GetTempPath(), "numbers.txt");

using (var writer = new StreamWriter(path))                // a TextWriter over a FileStream
{
    for (int i = 1; i <= 5; i++)
        writer.WriteLine($"{i},{i * i}");
}                                                          // flushed and closed here

long sum = 0;
using (var reader = new StreamReader(path))
{
    while (reader.ReadLine() is { } line)
    {
        var parts = line.Split(',');
        sum += long.Parse(parts[1]);
    }
}
Console.WriteLine($"sum of squares: {sum}");
Console.WriteLine($"{new FileInfo(path).Length} bytes");
```

```text
sum of squares: 55
22 bytes
```

Use readers and writers when you produce or consume a file piece by piece: writing a report line by line, parsing a large file, or writing to something that isn't a file, because the same `TextWriter` code works for `Console.Out`, a `StringWriter` or a network stream. The project's Markdown export takes a `TextWriter` for exactly that reason.

> [!PITFALL]
> A `StreamWriter` buffers what you write and only sends it to the file when the buffer fills, when you call `Flush`, or when it's disposed. Forget the `using` and the end of your file is silently missing.

## using, IDisposable and IAsyncDisposable

A class that holds something the garbage collector doesn't manage (an open file, a socket, a database connection) implements `IDisposable`, whose `Dispose` method releases it. `using` calls `Dispose` for you, even when an exception is thrown. Your own class should do the same when it owns a disposable:

```csharp
using (var log = new AuditLog("audit.txt"))
{
    log.Write("user signed in");
    log.Write("settings changed");
}
Console.WriteLine(File.ReadAllText("audit.txt").TrimEnd());

class AuditLog : IDisposable
{
    readonly StreamWriter _writer;
    int _count;
    bool _disposed;

    public AuditLog(string path) => _writer = new StreamWriter(path, append: false);

    public void Write(string message)
    {
        ObjectDisposedException.ThrowIf(_disposed, this);
        _writer.WriteLine($"[{++_count}] {message}");
    }

    public void Dispose()
    {
        if (_disposed) return;                           // safe to call twice
        _writer.WriteLine("[end]");
        _writer.Dispose();
        _disposed = true;
    }
}
```

```text
[1] user signed in
[2] settings changed
[end]
```

Three habits make `Dispose` robust: make it safe to call twice, make other methods throw `ObjectDisposedException` afterwards (`ObjectDisposedException.ThrowIf` is the one-liner), and dispose what you own. Types whose clean-up is asynchronous (flushing to a network, closing a database connection) implement `IAsyncDisposable`, and you write `await using var x = ...;` (M23 covers `await`).

> [!NOTE]
> `using var x = ...;` calls `Dispose` when the variable goes out of scope, even if an exception is thrown. Any type that implements `IDisposable` works with `using`.

## CSV, properly

CSV looks easy until a value contains a comma:

```csharp
string line = "Ada,\"Lovelace, Countess\",1815";

Console.WriteLine(line.Split(',').Length);               // wrong: splits inside the quotes
Console.WriteLine(string.Join(" | ", ParseCsvLine(line)));

static List<string> ParseCsvLine(string text)
{
    var fields = new List<string>();
    var field = new System.Text.StringBuilder();
    bool quoted = false;
    for (int i = 0; i < text.Length; i++)
    {
        char c = text[i];
        if (quoted)
        {
            if (c == '"' && i + 1 < text.Length && text[i + 1] == '"') { field.Append('"'); i++; }
            else if (c == '"') quoted = false;
            else field.Append(c);
        }
        else if (c == '"') quoted = true;
        else if (c == ',') { fields.Add(field.ToString()); field.Clear(); }
        else field.Append(c);
    }
    fields.Add(field.ToString());
    return fields;
}
```

```text
4
Ada | Lovelace, Countess | 1815
```

The rules (RFC 4180): a field containing a comma, a quote or a line break is wrapped in double quotes, and a quote inside it is doubled (`""`). Splitting on `,` breaks on the first such field. For anything beyond simple exports, use a library such as **CsvHelper**, which also handles headers and type conversion.

> [!WARNING]
> **CSV injection.** Spreadsheet programs treat a cell starting with `=`, `+`, `-` or `@` as a formula. If your app exports what users typed and someone typed `=HYPERLINK("http://evil.example","click")`, the person who opens the export in Excel gets a live link, and older formula tricks could run commands. When exporting user data to CSV, prefix such cells with a `'` so they're shown as text. The project's CSV export does this.

## JSON with System.Text.Json

`System.Text.Json` is built into .NET. `JsonSerializer.Serialize` turns an object into JSON and `Deserialize<T>` turns JSON back into an object; records work perfectly:

```csharp
using System.Text.Json;

var book = new Book("The Pragmatic Programmer", ["Hunt", "Thomas"], 1999, 4.6m);

string json = JsonSerializer.Serialize(book);
Console.WriteLine(json);

var options = new JsonSerializerOptions(JsonSerializerDefaults.Web) { WriteIndented = true };
Console.WriteLine(JsonSerializer.Serialize(book, options));

Book? back = JsonSerializer.Deserialize<Book>("""{"title":"SICP","authors":["Abelson","Sussman"],"year":1985,"rating":4.7}""", options);
Console.WriteLine(back);

record Book(string Title, string[] Authors, int Year, decimal Rating);
```

```text
{"Title":"The Pragmatic Programmer","Authors":["Hunt","Thomas"],"Year":1999,"Rating":4.6}
{
  "title": "The Pragmatic Programmer",
  "authors": [
    "Hunt",
    "Thomas"
  ],
  "year": 1999,
  "rating": 4.6
}
Book { Title = SICP, Authors = System.String[], Year = 1985, Rating = 4.7 }
```

`JsonSerializerDefaults.Web` gives the conventions of web APIs: camelCase names and case-insensitive reading. Create one `JsonSerializerOptions` and reuse it: building a new one for each call is slow, because the serializer caches its work per options object.

**Attributes** control single properties. With records, put them on the generated property with `[property: ...]`:

```csharp
using System.Text.Json;
using System.Text.Json.Serialization;

var user = new User(7, "ada", "s3cret-hash", Role.Admin, null);
var options = new JsonSerializerOptions
{
    DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
    Converters = { new JsonStringEnumConverter() },
};
Console.WriteLine(JsonSerializer.Serialize(user, options));

enum Role { Reader, Editor, Admin }

record User(
    [property: JsonPropertyName("user_id")] int Id,
    string Name,
    [property: JsonIgnore] string PasswordHash,
    Role Role,
    string? Nickname);
```

```text
{"user_id":7,"Name":"ada","Role":"Admin"}
```

`JsonPropertyName` renames, `JsonIgnore` leaves a property out (never serialise password hashes or secrets), `WhenWritingNull` skips nulls, and `JsonStringEnumConverter` writes enums as names instead of numbers.

**Bad input** throws `JsonException`, with the path and position of the problem:

```csharp
using System.Text.Json;

string[] samples =
[
    """{"Title":"Dune","Authors":["Herbert"],"Year":1965,"Rating":4.3}""",
    """{"Title":"Dune","Year":"nineteen sixty-five"}""",
    """{"Title":"Dune",""",
];

foreach (var text in samples)
{
    try
    {
        var b = JsonSerializer.Deserialize<Book>(text);
        Console.WriteLine($"OK: {b!.Title}, {b.Year}");
    }
    catch (JsonException ex)
    {
        Console.WriteLine($"Bad JSON: {ex.Message}");
    }
}

record Book(string Title, string[] Authors, int Year, decimal Rating);
```

```text
OK: Dune, 1965
Bad JSON: The JSON value could not be converted to Book. Path: $.Year | LineNumber: 0 | BytePositionInLine: 44.
Bad JSON: Expected start of a property name or value, but instead reached end of data. Path: $ | LineNumber: 0 | BytePositionInLine: 15.
```

For JSON whose shape you don't know in advance, or when you only need one value, skip the classes: `JsonNode` is an editable tree and `JsonDocument` a fast read-only one:

```csharp
using System.Text.Json;
using System.Text.Json.Nodes;

string json = """{"name":"sparkquill","version":"1.17.0","dependencies":{"node":">=20"},"keywords":["quiz","study"]}""";

JsonNode root = JsonNode.Parse(json)!;
Console.WriteLine(root["dependencies"]!["node"]);
Console.WriteLine(root["keywords"]!.AsArray().Count);

root["version"] = "1.18.0";                              // edit in place
root["private"] = true;
Console.WriteLine(root.ToJsonString());

using JsonDocument doc = JsonDocument.Parse(json);       // read-only, faster
Console.WriteLine(doc.RootElement.GetProperty("name").GetString());
```

```text
>=20
2
{"name":"sparkquill","version":"1.18.0","dependencies":{"node":"\u003E=20"},"keywords":["quiz","study"],"private":true}
sparkquill
```

The `\u003E` is `>`: by default the serializer escapes characters that matter in HTML, so JSON pasted into a web page can't break out of a `<script>` tag. It's still valid JSON and reads back as `>`.

## Source-generated JSON

By default the serializer inspects your types with **reflection** at run time. A **source generator** can write that code at compile time instead: faster start-up, less memory, and it works with trimming and native AOT, where reflection-based JSON is switched off:

```csharp
// Model.cs (excerpt)
[JsonSourceGenerationOptions(WriteIndented = true, PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase)]
[JsonSerializable(typeof(JournalFile))]
internal partial class JournalJson : JsonSerializerContext;

// then, anywhere:
var journal = JsonSerializer.Deserialize(stream, JournalJson.Default.JournalFile);
```

> [!NOTE]
> .NET 10's file-based apps (`dotnet run app.cs`, a single file with no project) are published as native AOT by default, so `JsonSerializer.Serialize(book)` compiles but throws at run time asking for a `JsonSerializerContext`. Use source generation there, or add `#:property PublishAot=false` at the top of the file. Normal projects made with `dotnet new console` use reflection unless you turn on AOT.

## Saving without losing data

`File.WriteAllText(path, json)` first empties the file, then writes. If the program crashes, the power fails or the disk fills in between, the user's data is gone: the old version is truncated and the new one incomplete. A **crash-safe save** never touches the real file until the new one is complete:

1. write everything to a temporary file next to it (`journal.json.tmp`);
2. flush it to the disk with `Flush(flushToDisk: true)`, so it isn't only in the operating system's cache;
3. swap it in with `File.Replace(temp, path, backup)`, which replaces the file in one step and keeps the previous version as a backup; for the very first save, `File.Move`.

```csharp
// Store.cs (excerpt)
using (var stream = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
{
    JsonSerializer.Serialize(stream, journal, JournalJson.Default.JournalFile);
    stream.Flush(flushToDisk: true);                  // really on the disk, not just in a cache
}
if (File.Exists(Path))
    File.Replace(temp, Path, Path + ".bak");          // atomic swap, previous version kept as .bak
else
    File.Move(temp, Path);
```

At every moment, either the old file or the new one is complete on disk. Keep the temporary file in the **same folder**: a rename is only atomic within one file system. Also store a **version number** in the file, so a later version of your app can recognise and upgrade old files instead of failing on them.

## Practice

**1.** Count the words in every `.txt` file under a folder (including subfolders) and print the largest three.

:::solution
```csharp
string root = Path.Combine(Path.GetTempPath(), "m21-practice");
Directory.CreateDirectory(Path.Combine(root, "sub"));
File.WriteAllText(Path.Combine(root, "a.txt"), "one two three");
File.WriteAllText(Path.Combine(root, "sub", "b.txt"), "four five six seven eight");
File.WriteAllText(Path.Combine(root, "c.md"), "not counted");

var counts = Directory.EnumerateFiles(root, "*.txt", SearchOption.AllDirectories)
    .Select(f => (File: Path.GetRelativePath(root, f),
                  Words: File.ReadAllText(f).Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries).Length))
    .OrderByDescending(x => x.Words)
    .Take(3);
foreach (var (file, words) in counts) Console.WriteLine($"{words,5}  {file}");
```

`Split((char[]?)null, ...)` splits on any whitespace. `EnumerateFiles` is lazy, like `ReadLines`; `GetFiles` builds the whole array first.
:::

**2.** Save a `List<Settings>` to JSON and load it back, where `Settings` is `record Settings(string Theme, int FontSize, bool Sounds)`. Use camelCase names and indented output.

:::solution
```csharp
using System.Text.Json;

var options = new JsonSerializerOptions(JsonSerializerDefaults.Web) { WriteIndented = true };
List<Settings> profiles = [new("dark", 14, true), new("light", 16, false)];

string path = Path.Combine(Path.GetTempPath(), "profiles.json");
File.WriteAllText(path, JsonSerializer.Serialize(profiles, options));
var loaded = JsonSerializer.Deserialize<List<Settings>>(File.ReadAllText(path), options)!;
Console.WriteLine(loaded.SequenceEqual(profiles));    // True: records compare by value

record Settings(string Theme, int FontSize, bool Sounds);
```
:::

**3.** Why is `File.WriteAllText(path, json)` risky for a user's only copy of their data, and what's the fix?

:::answer
It truncates the existing file before writing the new content, so a crash, power cut or full disk part-way through leaves a broken or empty file. Write to a temporary file in the same folder, flush it to disk, then replace the original in one step (`File.Replace`, or `File.Move` with overwrite), keeping a backup.
:::

## Project: Journal app

> [!PROJECT]
> Build `Journal`, a command-line diary that keeps its entries in `journal.json`:
> 1. `add TEXT [--tags a,b]` adds a timestamped entry; `list` shows them all; `search WORD` finds entries whose text or tags match, ignoring case;
> 2. `export FILE.md` writes a Markdown journal grouped by day; `export FILE.csv` writes CSV with proper quoting and formula injection defused;
> 3. the file has a version number, and a file from a newer version, or broken JSON, gives a clear error and exit code 1 instead of a crash;
> 4. every save is crash-safe (temporary file, flush, replace, `.bak` backup);
> 5. JSON uses a source-generated `JsonSerializerContext`.

:::hint
Use list patterns on `args` for the commands: `case ["add", var text, .. var rest]` and `case ["search", var word]`. M12 and M13 covered patterns.
:::

:::hint
Catch only the exceptions a user can cause (`IOException`, `UnauthorizedAccessException`, `InvalidDataException`, `JsonException`) in one place in `Program.cs`, with a `when` filter, and print `ex.Message`. Anything else is a bug and should crash with its stack trace.
:::

:::solution Project solution
Create the project with `dotnet new console -n Journal`, then add these files.

```csharp
// Model.cs
using System.Text.Json.Serialization;

namespace Journal;

public record Entry(DateTimeOffset Written, string Text, IReadOnlyList<string> Tags);

public record JournalFile(int Version, List<Entry> Entries)
{
    public const int CurrentVersion = 1;
    public static JournalFile Empty() => new(CurrentVersion, []);
}

/// <summary>Source-generated JSON code: no reflection at run time, and it works with trimming and AOT.</summary>
[JsonSourceGenerationOptions(WriteIndented = true, PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase)]
[JsonSerializable(typeof(JournalFile))]
internal partial class JournalJson : JsonSerializerContext;
```

```csharp
// Store.cs
using System.Text.Json;

namespace Journal;

public class Store(string path)
{
    public string Path { get; } = path;

    public JournalFile Load()
    {
        if (!File.Exists(Path)) return JournalFile.Empty();
        using var stream = File.OpenRead(Path);
        var journal = JsonSerializer.Deserialize(stream, JournalJson.Default.JournalFile)
            ?? throw new InvalidDataException($"{Path} is empty");
        if (journal.Version != JournalFile.CurrentVersion)
            throw new InvalidDataException($"{Path} has version {journal.Version}; this app reads {JournalFile.CurrentVersion}");
        return journal;
    }

    /// <summary>Crash-safe save: write a temporary file, flush it to disk, then swap it in.</summary>
    public void Save(JournalFile journal)
    {
        string temp = Path + ".tmp";
        using (var stream = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
        {
            JsonSerializer.Serialize(stream, journal, JournalJson.Default.JournalFile);
            stream.Flush(flushToDisk: true);                  // really on the disk, not just in a cache
        }
        if (File.Exists(Path))
            File.Replace(temp, Path, Path + ".bak");          // atomic swap, previous version kept as .bak
        else
            File.Move(temp, Path);
    }
}
```

```csharp
// Export.cs
using System.Globalization;
using System.Text;

namespace Journal;

public static class Export
{
    public static void ToMarkdown(IEnumerable<Entry> entries, TextWriter writer)
    {
        writer.WriteLine("# Journal");
        foreach (var day in entries.OrderBy(e => e.Written).GroupBy(e => DateOnly.FromDateTime(e.Written.LocalDateTime)))
        {
            writer.WriteLine();
            writer.WriteLine($"## {day.Key.ToString("dddd d MMMM yyyy", CultureInfo.InvariantCulture)}");
            foreach (var e in day)
            {
                writer.WriteLine();
                string tags = e.Tags.Count > 0 ? "  " + string.Join(" ", e.Tags.Select(t => "#" + t)) : "";
                writer.WriteLine($"**{e.Written.LocalDateTime:HH:mm}**{tags}");
                writer.WriteLine();
                writer.WriteLine(e.Text);
            }
        }
    }

    /// <summary>CSV for spreadsheets: quoted fields, and formulas defused (CSV injection).</summary>
    public static void ToCsv(IEnumerable<Entry> entries, TextWriter writer)
    {
        writer.WriteLine("written,tags,text");
        foreach (var e in entries.OrderBy(e => e.Written))
            writer.WriteLine(string.Join(",", Field(e.Written.ToString("O")), Field(string.Join(" ", e.Tags)), Field(e.Text)));
    }

    static string Field(string value)
    {
        if (value.Length > 0 && "=+-@\t\r".Contains(value[0]))
            value = "'" + value;                              // a spreadsheet would run it as a formula
        return "\"" + value.Replace("\"", "\"\"") + "\"";
    }
}
```

```csharp
// Program.cs
using Journal;

var store = new Store(Environment.GetEnvironmentVariable("JOURNAL_FILE") ?? "journal.json");

try
{
    switch (args)
    {
        case ["add", var text, .. var rest]:
        {
            var tags = rest is ["--tags", var list] ? list.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries) : [];
            var journal = store.Load();
            journal.Entries.Add(new Entry(DateTimeOffset.Now, text, tags));
            store.Save(journal);
            Console.WriteLine($"Saved entry {journal.Entries.Count} to {store.Path}");
            return 0;
        }
        case ["list"]:
            foreach (var e in store.Load().Entries)
                Console.WriteLine($"{e.Written.LocalDateTime:yyyy-MM-dd HH:mm}  {e.Text}{(e.Tags.Count > 0 ? "  [" + string.Join(", ", e.Tags) + "]" : "")}");
            return 0;
        case ["search", var word]:
        {
            var hits = store.Load().Entries
                .Where(e => e.Text.Contains(word, StringComparison.OrdinalIgnoreCase)
                         || e.Tags.Contains(word, StringComparer.OrdinalIgnoreCase))
                .ToList();
            foreach (var e in hits) Console.WriteLine($"{e.Written.LocalDateTime:yyyy-MM-dd}  {e.Text}");
            Console.WriteLine($"{hits.Count} match(es)");
            return 0;
        }
        case ["export", var file]:
        {
            var entries = store.Load().Entries;
            using var writer = new StreamWriter(file);
            if (file.EndsWith(".csv", StringComparison.OrdinalIgnoreCase)) Export.ToCsv(entries, writer);
            else Export.ToMarkdown(entries, writer);
            Console.WriteLine($"Exported {entries.Count} entries to {file}");
            return 0;
        }
    }
}
catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or System.Text.Json.JsonException)
{
    Console.Error.WriteLine($"journal: {ex.Message}");
    return 1;
}

Console.Error.WriteLine("usage: journal add TEXT [--tags a,b] | list | search WORD | export FILE.md|FILE.csv");
return 2;
```

```text
$ dotnet run -- add "Finished M20 on exceptions; when filters are neat" --tags csharp,study
Saved entry 1 to journal.json
$ dotnet run -- add "Walked to the lake. 12 km." --tags outside
Saved entry 2 to journal.json
$ dotnet run -- add '=HYPERLINK("http://evil.example","click")' --tags test
Saved entry 3 to journal.json
$ dotnet run -- search CSHARP
2026-12-21  Finished M20 on exceptions; when filters are neat
1 match(es)
$ dotnet run -- export journal.csv && cat journal.csv
Exported 3 entries to journal.csv
written,tags,text
"2026-12-21T04:10:54.4992431+00:00","csharp study","Finished M20 on exceptions; when filters are neat"
"2026-12-21T04:10:54.6670261+00:00","outside","Walked to the lake. 12 km."
"2026-12-21T04:10:54.7428956+00:00","test","'=HYPERLINK(""http://evil.example"",""click"")"
$ ls
journal.csv  journal.json  journal.json.bak
$ echo '{"version": 2, "entries": []}' > new.json && JOURNAL_FILE=new.json dotnet run -- list
journal: new.json has version 2; this app reads 1
```

The Markdown export looks like this:

```markdown
# Journal

## Monday 21 December 2026

**04:10**  #csharp #study

Finished M20 on exceptions; when filters are neat

**04:10**  #outside

Walked to the lake. 12 km.
```
:::

> [!CHALLENGE]
> Add `import FILE.csv`, which reads the CSV export back (with the quote rules above, and removing the `'` that defused formulas), skips entries already in the journal, and reports how many it added. Then make the journal file **encrypted at rest** with a password, using `System.Security.Cryptography.AesGcm` and a key derived with `Rfc2898DeriveBytes.Pbkdf2`.

## Quick reference

| Need | Use |
|---|---|
| Whole small file | `File.ReadAllText`, `File.WriteAllText`, `File.ReadAllLines` |
| Big file, line by line | `File.ReadLines(path)` |
| Write piece by piece | `using var w = new StreamWriter(path); w.WriteLine(...)` |
| Build a path | `Path.Combine(dir, name)`, `Path.GetFileName`, `Path.ChangeExtension` |
| Files in a folder tree | `Directory.EnumerateFiles(dir, "*.txt", SearchOption.AllDirectories)` |
| Release a resource | `using var x = ...;` or `await using var x = ...;` |
| Object to JSON and back | `JsonSerializer.Serialize(obj, options)`, `Deserialize<T>(json, options)` |
| Web-style JSON | `new JsonSerializerOptions(JsonSerializerDefaults.Web)` |
| Rename or skip a property | `[property: JsonPropertyName("x")]`, `[property: JsonIgnore]` |
| JSON of unknown shape | `JsonNode.Parse(json)["a"]["b"]` |
| Fast, AOT-friendly JSON | a `partial class : JsonSerializerContext` with `[JsonSerializable(typeof(T))]` |
| Crash-safe save | write `.tmp`, `Flush(true)`, `File.Replace(tmp, path, backup)` |
| CSV a spreadsheet won't execute | quote fields, double quotes, prefix `= + - @` with `'` |

## Self-check

**Q1.** When should you use `File.ReadLines` instead of `File.ReadAllLines`?

:::answer
When the file may be large, or when you only need part of it. `ReadLines` streams lines lazily, so memory stays constant and you can stop early; `ReadAllLines` reads the whole file into an array first.
:::

**Q2.** Why does `JsonSerializer.Serialize(user)` need a `[JsonIgnore]` on `PasswordHash`?

:::answer
The serializer writes every public property by default. Without `[JsonIgnore]`, the password hash would end up in API responses, logs or exported files. Better still, don't put secrets on types you serialise at all: use a separate DTO with only the fields that should leave the program.
:::

**Q3.** What can go wrong when an app exports user-entered text to CSV, and how do you prevent it?

:::answer
CSV injection: a value starting with `=`, `+`, `-` or `@` is treated as a formula when the file is opened in a spreadsheet, so an attacker's text can create links or, in older setups, run commands. Quote every field and prefix such values with `'` so the spreadsheet shows them as text.
:::

**Q4.** Why does the crash-safe save write the temporary file in the same folder as the real one?

:::answer
Replacing or renaming a file is atomic only within one file system. A temporary file on a different drive or partition would have to be copied, and a crash during the copy could leave a half-written file again.
:::
