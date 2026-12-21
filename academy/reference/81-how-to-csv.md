---
title: "How to: read and write CSV files"
group: How to
summary: Parse a small CSV by hand safely, handle quoted fields, write CSV with proper escaping, stream big files line by line, and know when to use the CsvHelper package.
---
## Simple files: split by hand

When you control the file and fields never contain commas or quotes:

```csharp
record Score(string Player, int Points, DateOnly Date);

List<Score> scores = File.ReadLines("scores.csv")
    .Skip(1)                                          // header
    .Where(line => !string.IsNullOrWhiteSpace(line))
    .Select((line, i) =>
    {
        string[] f = line.Split(',');
        if (f.Length != 3 || !int.TryParse(f[1], out int pts) || !DateOnly.TryParse(f[2], CultureInfo.InvariantCulture, out var date))
            throw new FormatException($"Line {i + 2} is not 'player,points,yyyy-mm-dd': {line}");
        return new Score(f[0].Trim(), pts, date);
    })
    .ToList();
```

`File.ReadLines` streams one line at a time, so it works for huge files. `File.ReadAllLines` loads everything at once.

## Real CSV: quoted fields

Real-world CSV has fields like `"Smith, Jo"` and `"She said ""hi"""`. A small, correct parser:

```csharp
static List<string> ParseCsvLine(string line)
{
    var fields = new List<string>();
    var sb = new StringBuilder();
    bool quoted = false;
    for (int i = 0; i < line.Length; i++)
    {
        char c = line[i];
        if (quoted)
        {
            if (c == '"' && i + 1 < line.Length && line[i + 1] == '"') { sb.Append('"'); i++; }   // "" → "
            else if (c == '"') quoted = false;
            else sb.Append(c);
        }
        else if (c == '"') quoted = true;
        else if (c == ',') { fields.Add(sb.ToString()); sb.Clear(); }
        else sb.Append(c);
    }
    fields.Add(sb.ToString());
    return fields;
}
```

This handles one physical line. Fields with line breaks inside quotes need a reader that works across lines; at that point use CsvHelper (below).

## Writing CSV

```csharp
static string Escape(string field) =>
    field.IndexOfAny([',', '"', '\n', '\r']) >= 0 ? $"\"{field.Replace("\"", "\"\"")}\"" : field;

using var writer = new StreamWriter("out.csv");
writer.WriteLine("player,points,date");
foreach (var s in scores)
    writer.WriteLine(string.Join(",", Escape(s.Player), s.Points.ToString(CultureInfo.InvariantCulture), s.Date.ToString("yyyy-MM-dd")));
```

Always format numbers and dates with `CultureInfo.InvariantCulture` in files, or a German machine writes `1,5` and breaks the columns.

> [!PITFALL]
> Spreadsheet apps run cells that start with `=`, `+`, `-` or `@` as formulas. If you export user-supplied text for Excel, prefix such cells with `'` to stop CSV injection.

## CsvHelper for anything serious

```bash
dotnet add package CsvHelper
```

```csharp
using CsvHelper;

using var reader = new StreamReader("scores.csv");
using var csv = new CsvReader(reader, CultureInfo.InvariantCulture);
List<Score> rows = csv.GetRecords<Score>().ToList();        // maps headers to properties

using var w = new StreamWriter("out.csv");
using var outCsv = new CsvWriter(w, CultureInfo.InvariantCulture);
outCsv.WriteRecords(rows);
```

It handles quotes, line breaks in fields, headers, type conversion and bad-row reporting.

## Summaries with LINQ

```csharp
var best = scores
    .GroupBy(s => s.Player)
    .Select(g => new { Player = g.Key, Total = g.Sum(s => s.Points), Games = g.Count() })
    .OrderByDescending(x => x.Total);

foreach (var b in best) Console.WriteLine($"{b.Player,-12} {b.Total,6} in {b.Games} games");
```

> [!TIP]
> The hand-rolled parser shows what CSV involves. For real files with quoted commas and odd line endings, a library such as CsvHelper handles the edge cases for you.
