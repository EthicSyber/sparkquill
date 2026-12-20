---
title: "How to: read and validate console input"
group: How to
summary: Ask for text, numbers, yes/no and a choice from a list, re-prompt on bad input, handle Ctrl+Z / Ctrl+D (end of input), and keep it all in a small reusable helper.
---
## The problem

`Console.ReadLine()` returns `string?`: it's `null` when input ends (Ctrl+D on macOS/Linux, Ctrl+Z then Enter on Windows, or a piped file running out). `int.Parse` throws on bad text. You want a prompt that **asks again** instead of crashing.

## The helper

```csharp
public static class Ask
{
    public static string Text(string prompt, bool allowEmpty = false)
    {
        while (true)
        {
            Console.Write($"{prompt}: ");
            string? line = Console.ReadLine();
            if (line is null) throw new EndOfStreamException("Input ended.");
            line = line.Trim();
            if (line.Length > 0 || allowEmpty) return line;
            Console.WriteLine("  Please type something.");
        }
    }

    public static int Int(string prompt, int min = int.MinValue, int max = int.MaxValue)
    {
        while (true)
        {
            string text = Text($"{prompt} ({min}-{max})");
            if (int.TryParse(text, out int n) && n >= min && n <= max) return n;
            Console.WriteLine($"  '{text}' isn't a whole number from {min} to {max}.");
        }
    }

    public static bool YesNo(string prompt, bool? fallback = null)
    {
        string hint = fallback switch { true => "Y/n", false => "y/N", null => "y/n" };
        while (true)
        {
            string text = Text($"{prompt} [{hint}]", allowEmpty: fallback is not null).ToLowerInvariant();
            switch (text)
            {
                case "y" or "yes": return true;
                case "n" or "no": return false;
                case "" when fallback is bool d: return d;
            }
            Console.WriteLine("  Answer y or n.");
        }
    }

    public static T Choose<T>(string prompt, IReadOnlyList<T> options, Func<T, string>? label = null)
    {
        label ??= o => o?.ToString() ?? "";
        for (int i = 0; i < options.Count; i++)
            Console.WriteLine($"  {i + 1}. {label(options[i])}");
        return options[Int(prompt, 1, options.Count) - 1];
    }
}
```

## Using it

```csharp
try
{
    string name = Ask.Text("Hero name");
    int level = Ask.Int("Starting level", 1, 10);
    string cls = Ask.Choose("Class", ["Warrior", "Mage", "Rogue"]);
    bool hard = Ask.YesNo("Hard mode?", fallback: false);
    Console.WriteLine($"{name}, level {level} {cls}{(hard ? " (hard)" : "")}");
}
catch (EndOfStreamException)
{
    Console.WriteLine();
    Console.WriteLine("Bye!");
}
```

## Numbers and culture

`double.TryParse("1.5")` reads `1.5` in the US but fails in Germany, where the decimal mark is a comma. For input that should mean the same everywhere (files, commands), pass the invariant culture:

```csharp
using System.Globalization;
double.TryParse(text, NumberStyles.Float, CultureInfo.InvariantCulture, out double d);
```

For a person typing at a prompt, the default (their own culture) is usually what they expect.

## Secrets: hide what's typed

```csharp
static string ReadSecret(string prompt)
{
    Console.Write($"{prompt}: ");
    var sb = new StringBuilder();
    while (true)
    {
        var key = Console.ReadKey(intercept: true);          // don't echo
        if (key.Key == ConsoleKey.Enter) break;
        if (key.Key == ConsoleKey.Backspace) { if (sb.Length > 0) sb.Length--; continue; }
        if (!char.IsControl(key.KeyChar)) sb.Append(key.KeyChar);
    }
    Console.WriteLine();
    return sb.ToString();
}
```

`Console.ReadKey` needs a real terminal; it throws when input is redirected from a file (check `Console.IsInputRedirected`).

> [!TIP]
> For rich prompts (arrow-key menus, colours, tables), the Spectre.Console package does all of this for you: `AnsiConsole.Prompt(new SelectionPrompt<string>().AddChoices("Warrior", "Mage"))`.
