---
title: Strings and formatting
group: Basics
summary: Interpolation and format specifiers, verbatim and raw strings, common methods, comparison, and StringBuilder.
---
## Interpolation and formatting

```csharp
string name = "Ari"; int hp = 18; double crit = 0.155; decimal price = 1234.5m;

$"{name} has {hp} HP"           // Ari has 18 HP
$"{crit:P1}"                     // 15.5 %
$"{price:C}"                     // $1,234.50 (depends on culture)
$"{price:N2}"                    // 1,234.50
$"{hp:D4}"                       // 0018
$"[{name,-6}]"                   // [Ari   ]  left-align in 6
$"[{hp,5}]"                      // [   18]  right-align in 5
$"{DateTime.Now:yyyy-MM-dd HH:mm}"
$"{{braces}}"                    // {braces}
```

## Special string literals

```csharp
string path  = @"C:\games\save.json";    // verbatim: backslashes are literal
string quote = "She said \"hi\"";         // escaped quotes
string json  = """
    { "name": "Ari", "hp": 18 }
    """;                                   // raw string literal: no escaping, indentation trimmed
string raw   = $$"""{ "hp": {{hp}} }""";  // raw + interpolation: {{ }} holes, single { stays literal
```

## Common methods

```csharp
var s = "  Hello, World  ";
s.Trim()                       // "Hello, World"
s.ToUpperInvariant()           // "  HELLO, WORLD  "
s.Contains("World")            // true
s.StartsWith("  He")           // true
s.IndexOf(',')                 // 7
s.Replace("World", "C#")
s.Trim().Split(", ")           // ["Hello", "World"]
"a,b,,c".Split(',', StringSplitOptions.RemoveEmptyEntries)  // ["a", "b", "c"]
string.Join(" | ", ["a", "b"]) // "a | b"
s.Trim()[..5]                  // "Hello" (range)
string.IsNullOrWhiteSpace(s)   // false
```

Strings are **immutable**: every method returns a new string, and the original never changes.

## Comparing

```csharp
a == b                                                 // ordinal, case-sensitive
string.Equals(a, b, StringComparison.OrdinalIgnoreCase) // case-insensitive
a.Equals(b, StringComparison.OrdinalIgnoreCase)
```

Use `Ordinal` / `OrdinalIgnoreCase` for identifiers, file paths, keys and protocol text. Use culture-aware comparison only for sorting text shown to people.

## Building strings in a loop

```csharp
var sb = new System.Text.StringBuilder();
for (int i = 0; i < 1000; i++) sb.Append(i).Append(',');
string result = sb.ToString();
```

Concatenating with `+=` in a big loop creates a new string every time. `StringBuilder` grows one buffer instead.

> [!TIP]
> `$"..."` fills in `{values}`, `@"..."` turns off backslash escapes (handy for Windows paths), and raw `"""` strings need no escapes at all. To glue a list together, `string.Join(", ", items)` puts the separator first.

> [!PITFALL]
> `ToUpper()` and `ToLower()` use the current culture. In Turkish, `"i".ToUpper()` is `"İ"`. Use `ToUpperInvariant()` for anything that isn't display text.
