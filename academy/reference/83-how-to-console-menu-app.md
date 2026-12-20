---
title: "How to: build a console menu app"
group: How to
summary: A complete to-do style console app with a main menu loop, commands, saving to JSON, and a clean split between the UI and the logic you can test.
---
A pattern you'll reuse for inventory managers, flashcard tools and small games: a loop that shows a menu, runs a command and saves.

## The logic (no Console calls here)

```csharp
public record TaskItem(int Id, string Title, bool Done = false);

public sealed class TaskList
{
    private readonly List<TaskItem> _items;
    public TaskList(IEnumerable<TaskItem>? items = null) => _items = [.. items ?? []];

    public IReadOnlyList<TaskItem> Items => _items;

    public TaskItem Add(string title)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(title);
        var item = new TaskItem(_items.Count == 0 ? 1 : _items.Max(t => t.Id) + 1, title.Trim());
        _items.Add(item);
        return item;
    }

    public bool Toggle(int id)
    {
        int i = _items.FindIndex(t => t.Id == id);
        if (i < 0) return false;
        _items[i] = _items[i] with { Done = !_items[i].Done };
        return true;
    }

    public bool Remove(int id) => _items.RemoveAll(t => t.Id == id) > 0;
}
```

Because `TaskList` never touches the console or the disk, it's trivial to unit test (see [testing](/reference/testing)).

## Saving and loading

```csharp
using System.Text.Json;

public static class Storage
{
    private static readonly JsonSerializerOptions Options = new() { WriteIndented = true };

    public static TaskList Load(string path)
    {
        if (!File.Exists(path)) return new TaskList();
        try
        {
            var items = JsonSerializer.Deserialize<List<TaskItem>>(File.ReadAllText(path), Options);
            return new TaskList(items);
        }
        catch (JsonException)
        {
            File.Copy(path, path + ".bad", overwrite: true);        // keep the broken file for inspection
            Console.Error.WriteLine($"{path} was damaged; starting fresh (saved a copy as .bad).");
            return new TaskList();
        }
    }

    public static void Save(string path, TaskList list)
    {
        string tmp = path + ".tmp";
        File.WriteAllText(tmp, JsonSerializer.Serialize(list.Items, Options));
        File.Move(tmp, path, overwrite: true);                       // atomic-ish: never a half-written file
    }
}
```

## The menu loop

```csharp
const string SavePath = "tasks.json";
TaskList tasks = Storage.Load(SavePath);

while (true)
{
    Console.WriteLine();
    foreach (var t in tasks.Items)
        Console.WriteLine($"  [{(t.Done ? 'x' : ' ')}] {t.Id,3}  {t.Title}");
    if (tasks.Items.Count == 0) Console.WriteLine("  (nothing yet)");

    Console.Write("\n[a]dd  [t]oggle  [r]emove  [q]uit > ");
    string? choice = Console.ReadLine()?.Trim().ToLowerInvariant();

    switch (choice)
    {
        case null or "q":
            Storage.Save(SavePath, tasks);
            return;
        case "a":
            Console.Write("Title: ");
            string? title = Console.ReadLine();
            if (!string.IsNullOrWhiteSpace(title)) tasks.Add(title);
            break;
        case "t" or "r":
            Console.Write("Id: ");
            if (!int.TryParse(Console.ReadLine(), out int id)) { Console.WriteLine("Not a number."); break; }
            bool ok = choice == "t" ? tasks.Toggle(id) : tasks.Remove(id);
            if (!ok) Console.WriteLine($"No task {id}.");
            break;
        default:
            Console.WriteLine("Unknown command.");
            break;
    }
    Storage.Save(SavePath, tasks);
}
```

## Ideas to extend it

- Validate input with the helpers from [reading console input](/reference/how-to-read-console-input).
- Add a due date (`DateOnly?`) and sort overdue tasks first.
- Accept commands from `args` too (`todo add "Buy milk"`) so it works in scripts; see [command-line tools](/reference/how-to-cli-tool).
- Swap the JSON file for SQLite with [EF Core](/reference/ef-core).
