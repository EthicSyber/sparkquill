---
title: "M5: Strings and text"
group: "Part 1: Foundations"
summary: Immutability, escapes, verbatim and raw strings, interpolation and formatting, searching, slicing, splitting, comparing safely, char tests and StringBuilder.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- What a string really is, and why it can never change
- Escape sequences, verbatim strings and raw string literals
- Interpolation, alignment and format specifiers
- Searching, slicing, splitting, joining, trimming and padding
- Comparing strings correctly (case, culture)
- Looping over characters and testing them
- Building strings efficiently with `StringBuilder`

## What a string is

A `string` is an **immutable** sequence of `char`s. *Immutable* means no method ever changes a string; methods return a **new** string.

```csharp
string s = "hello";
s.ToUpper();               // creates "HELLO", then throws it away
Console.WriteLine(s);      // hello
s = s.ToUpper();           // keep the result by assigning it
Console.WriteLine(s);      // HELLO
```

> [!PITFALL]
> `name.Trim();` on its own line does nothing useful. It's the most common string bug: always assign or use the result.

Strings are reference types, but `==` compares their **contents**, so in practice they behave like values.

## Writing strings in code

```csharp
string tab     = "Name\tAge";                  // \t tab
string lines   = "line 1\nline 2";             // \n newline
string quote   = "She said \"hi\"";            // \" quote
string slash   = "C:\\temp\\file.txt";         // \\ backslash
string unicode = "caf\u00E9";                  // café

string path    = @"C:\temp\file.txt";          // verbatim @"...": backslashes are literal
string vquote  = @"She said ""hi""";           // inside @"", a quote is doubled

string json = """
    {
      "name": "Ada",
      "role": "engineer"
    }
    """;                                        // raw literal: no escapes at all
```

Raw string literals (`"""`) are the cleanest way to embed JSON, SQL, HTML or regular expressions. The closing `"""` sets the indentation: whitespace to its left is removed from every line.

## Interpolation and formatting

```csharp
string name = "Ada"; int age = 36; decimal salary = 98500m; double rate = 0.0725;

$"{name} is {age}"                  // Ada is 36
$"{age + 1} next year"              // any expression works
$"{salary:C0}"                      // $98,500
$"{rate:P2}"                        // 7.25%
$"[{name,8}]"                       // [     Ada]   right-aligned in 8
$"[{name,-8}]"                      // [Ada     ]   left-aligned in 8
$"{DateTime.Today:yyyy-MM-dd}"      // 2026-11-27
$"{{literal braces}}"               // {literal braces}

string json2 = $$"""{ "name": "{{name}}" }""";   // raw + interpolation: holes use {{ }}
```

Older code uses `string.Format("{0} is {1}", name, age)` or `+` concatenation. Interpolation is clearer; prefer it.

## Length and indexing

```csharp
string word = "keyboard";
word.Length            // 8
word[0]                // 'k'   (a char)
word[^1]               // 'd'   last
word[..3]              // "key" (a string)
word[3..]              // "board"
word[2..5]             // "ybo" (end index excluded)
word.Substring(3, 2)   // "bo": start 3, length 2
// word[0] = 'K';      ❌ CS0200: strings are read-only
```

## Searching

```csharp
string text = "The quick brown fox";
text.Contains("quick")                       // True
text.Contains("QUICK", StringComparison.OrdinalIgnoreCase)   // True
text.StartsWith("The")                       // True
text.EndsWith("fox")                         // True
text.IndexOf('q')                            // 4
text.IndexOf("brown")                        // 10
text.IndexOf("cat")                          // -1 when not found
text.LastIndexOf('o')                        // 17
```

> [!HINT]
> `IndexOf` returns `-1` when nothing matches. Always check for `-1` before using the result as a position, or you'll slice from the wrong place.

## Changing (into new strings)

```csharp
"  padded  ".Trim()          // "padded"   also TrimStart(), TrimEnd()
"--x--".Trim('-')            // "x"
"Hello".ToUpperInvariant()   // "HELLO"    also ToLowerInvariant()
"a-b-c".Replace("-", "+")    // "a+b+c"
"42".PadLeft(5, '0')         // "00042"
"Hi".PadRight(5) + "|"       // "Hi   |"
"Hello".Insert(5, "!")       // "Hello!"
"Hello".Remove(1, 3)         // "Ho"
new string('=', 10)          // "=========="
string.Concat("a", "b", "c") // "abc"
```

## Splitting and joining

```csharp
string csv = "red, green,,blue ";
string[] parts = csv.Split(',');
// ["red", " green", "", "blue "]

string[] clean = csv.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
// ["red", "green", "blue"]

string[] words = "one  two three".Split(' ', StringSplitOptions.RemoveEmptyEntries);
string[] lines = text.Split('\n');
string[] kv = "key=value=more".Split('=', 2);   // ["key", "value=more"]: at most 2 pieces

string joined = string.Join(", ", clean);     // "red, green, blue"
```

## Checking for empty

```csharp
string.IsNullOrEmpty(s)        // null or ""
string.IsNullOrWhiteSpace(s)   // null, "", or only spaces/tabs/newlines (usually what you want)
```

## Comparing strings

| You want | Write |
|---|---|
| exact match | `a == b` |
| ignore case (ids, commands, file names) | `string.Equals(a, b, StringComparison.OrdinalIgnoreCase)` |
| sort order for people to read | `string.Compare(a, b, StringComparison.CurrentCulture)` |
| sort order, ignoring culture | `string.CompareOrdinal(a, b)` or `StringComparer.Ordinal` |

`Compare` returns a negative number if `a` comes first, `0` if equal, and positive if `b` comes first.

> [!PITFALL]
> Avoid comparing with `a.ToLower() == b.ToLower()`. It allocates two new strings, and with some cultures it's simply wrong (in Turkish, `"I".ToLower()` isn't `"i"`). Use `OrdinalIgnoreCase`.

## Working character by character

```csharp
string password = "Tr0ub4dor&3";
int digits = 0, upper = 0, symbols = 0;

foreach (char c in password)
{
    if (char.IsDigit(c)) digits++;
    else if (char.IsUpper(c)) upper++;
    else if (!char.IsLetterOrDigit(c)) symbols++;
}
```

| Test | True for |
|---|---|
| `char.IsDigit(c)` | `0`–`9` (and other scripts' digits) |
| `char.IsLetter(c)` | letters in any language |
| `char.IsLetterOrDigit(c)` | either |
| `char.IsUpper(c)` / `IsLower(c)` | case |
| `char.IsWhiteSpace(c)` | space, tab, newline… |
| `char.IsPunctuation(c)` | `. , ! ?` and friends |
| `char.IsAsciiLetter(c)` / `IsAsciiDigit(c)` | only English letters/digits (.NET 7+) |

## StringBuilder

Because strings are immutable, `+=` in a loop creates a brand-new string every time: slow for large loops. A `StringBuilder` grows one buffer instead:

```csharp
using System.Text;

var sb = new StringBuilder();
for (int i = 1; i <= 5; i++)
{
    sb.Append(i);
    if (i < 5) sb.Append(", ");
}
sb.AppendLine();
sb.Insert(0, "Numbers: ");
string result = sb.ToString();   // "Numbers: 1, 2, 3, 4, 5\n"
```

> [!HINT]
> For a handful of pieces, `+` or interpolation is fine and clearer. Reach for `StringBuilder` when you build a string inside a loop, or from hundreds of pieces.

> [!PYTHON]
> Strings are immutable in both languages. Slicing is `s[2..5]` instead of `s[2:5]`; `s.Split(',')` and `string.Join(", ", parts)` replace `s.split(',')` and `", ".join(parts)`. There's no `in` operator: use `Contains`. `StringBuilder` plays the role of building a list and calling `"".join(...)`.

## Practice

**1.** Ask for a full name and print the initials in capitals (`ada king lovelace` → `A.K.L.`).

:::hint
Split on spaces (removing empty entries), then take `[0]` of each word.
:::

:::solution
```csharp
Console.Write("Full name: ");
string[] names = (Console.ReadLine() ?? "").Split(' ', StringSplitOptions.RemoveEmptyEntries);
string initials = "";
foreach (string n in names)
    initials += char.ToUpper(n[0]) + ".";
Console.WriteLine(initials);
```
:::

**2.** Is a phrase a palindrome, ignoring case, spaces and punctuation? (`"A man, a plan, a canal: Panama"` → yes.)

:::hint
Build a cleaned string of only letters and digits, lowercased, then compare it with its reverse. `new string(cleaned.Reverse().ToArray())` reverses a string (LINQ, Module 18).
:::

:::solution
```csharp
string phrase = "A man, a plan, a canal: Panama";
var sb = new System.Text.StringBuilder();
foreach (char c in phrase)
    if (char.IsLetterOrDigit(c)) sb.Append(char.ToLowerInvariant(c));

string cleaned = sb.ToString();
string reversed = new string(cleaned.Reverse().ToArray());
Console.WriteLine(cleaned == reversed ? "Palindrome" : "Not a palindrome");
```
:::

**3.** Mask an email for display: `ada.lovelace@example.com` → `a***********@example.com` (keep the first character and the domain).

:::solution
```csharp
string email = "ada.lovelace@example.com";
int at = email.IndexOf('@');
string masked = at > 1
    ? email[0] + new string('*', at - 1) + email[at..]
    : email;
Console.WriteLine(masked);
```
:::

## Project: Password strength checker

> [!PROJECT]
> Read passwords in a loop (blank line to quit) and score each one from 0 to 6:
> - +1 for length ≥ 8, and another +1 for length ≥ 12
> - +1 each for containing a lowercase letter, an uppercase letter, a digit, and a symbol
> - The score drops to 0 if the password is in a small list of common passwords (case-insensitive)
> - −1 (minimum 0) if any character repeats 3 or more times in a row (`aaa`, `111`)
>
> Print the score, a rating (0–2 Weak, 3–4 Okay, 5–6 Strong), and a list of tips for what's missing. Never print the password back in full: show it masked, like `T*********3`.

```text
Password (blank to quit): Summer2026
S********6  score 4/6: Okay
  Tip: 12+ characters makes it much stronger
  Tip: add a symbol
```

:::hint
Loop over the characters once and set four `bool` flags: `hasLower`, `hasUpper`, `hasDigit`, `hasSymbol`. A symbol is `!char.IsLetterOrDigit(c)`.
:::

:::hint
For "3 in a row", compare `pw[i]` with `pw[i - 1]` and `pw[i - 2]`, starting at `i = 2`.
:::

:::hint
Keep the common passwords in an array and check them with a loop and `string.Equals(..., StringComparison.OrdinalIgnoreCase)`.
:::

:::solution Project solution
```csharp
string[] common = ["password", "123456", "12345678", "qwerty", "letmein", "welcome", "admin", "iloveyou", "monkey", "dragon"];

while (true)
{
    Console.Write("Password (blank to quit): ");
    string pw = Console.ReadLine() ?? "";
    if (pw.Length == 0) break;

    bool hasLower = false, hasUpper = false, hasDigit = false, hasSymbol = false;
    foreach (char c in pw)
    {
        if (char.IsLower(c)) hasLower = true;
        else if (char.IsUpper(c)) hasUpper = true;
        else if (char.IsDigit(c)) hasDigit = true;
        else if (!char.IsWhiteSpace(c)) hasSymbol = true;
    }

    bool hasTriple = false;
    for (int i = 2; i < pw.Length; i++)
        if (pw[i] == pw[i - 1] && pw[i] == pw[i - 2]) { hasTriple = true; break; }

    bool isCommon = false;
    foreach (string bad in common)
        if (string.Equals(pw, bad, StringComparison.OrdinalIgnoreCase)) { isCommon = true; break; }

    int score = 0;
    if (pw.Length >= 8) score++;
    if (pw.Length >= 12) score++;
    if (hasLower) score++;
    if (hasUpper) score++;
    if (hasDigit) score++;
    if (hasSymbol) score++;
    if (hasTriple) score = Math.Max(0, score - 1);
    if (isCommon) score = 0;

    string rating = score <= 2 ? "Weak" : score <= 4 ? "Okay" : "Strong";
    Console.WriteLine($"{Mask(pw)}  score {score}/6: {rating}");

    if (isCommon) Console.WriteLine("  Tip: this is one of the most common passwords; never use it");
    if (pw.Length < 8) Console.WriteLine("  Tip: use at least 8 characters");
    else if (pw.Length < 12) Console.WriteLine("  Tip: 12+ characters makes it much stronger");
    if (!hasLower) Console.WriteLine("  Tip: add a lowercase letter");
    if (!hasUpper) Console.WriteLine("  Tip: add an uppercase letter");
    if (!hasDigit) Console.WriteLine("  Tip: add a digit");
    if (!hasSymbol) Console.WriteLine("  Tip: add a symbol");
    if (hasTriple) Console.WriteLine("  Tip: avoid 3 identical characters in a row");
}

static string Mask(string s) =>
    s.Length <= 2 ? new string('*', s.Length) : s[0] + new string('*', s.Length - 2) + s[^1];
```
In real systems, length matters far more than character classes, and a breach-list check matters most of all. This scoring is a learning exercise, not a security standard.
:::

> [!CHALLENGE]
> Add a check for passwords that contain the user's name (ask for it first), and for keyboard runs like `qwerty` or `12345` anywhere inside the password.

## Quick reference

| Task | Code |
|---|---|
| length, char at, last char | `s.Length`, `s[i]`, `s[^1]` |
| slice | `s[start..end]`, `s.Substring(start, len)` |
| find | `s.IndexOf("x")` (−1 if missing), `s.Contains("x")` |
| case-insensitive match | `s.Equals(t, StringComparison.OrdinalIgnoreCase)` |
| trim, upper | `s.Trim()`, `s.ToUpperInvariant()` |
| split cleanly | `s.Split(',', StringSplitOptions.RemoveEmptyEntries \| StringSplitOptions.TrimEntries)` |
| join | `string.Join(", ", items)` |
| pad | `s.PadLeft(5, '0')` |
| repeat a char | `new string('*', n)` |
| null or blank? | `string.IsNullOrWhiteSpace(s)` |
| build in a loop | `StringBuilder.Append(...)`, then `.ToString()` |
| multi-line / JSON | `"""..."""` |

## Self-check

**Q1.** Why doesn't `s.Replace("a", "b");` change `s`?

:::answer
Strings are immutable. `Replace` returns a new string; you must assign it: `s = s.Replace("a", "b");`.
:::

**Q2.** What does `"a,,b".Split(',')` return, and how do you drop the empty item?

:::answer
`["a", "", "b"]`. Pass `StringSplitOptions.RemoveEmptyEntries`.
:::

**Q3.** When is `StringBuilder` worth it?

:::answer
When you build a string in a loop or from many pieces. Each `+=` on a string copies the whole thing into a new string, so it gets slow as the text grows.
:::
