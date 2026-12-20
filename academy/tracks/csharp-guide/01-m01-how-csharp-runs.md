---
title: "M1: How C# runs, and your first program"
group: "Part 1: Foundations"
summary: What happens between your code and the CPU, the project files, Console input and output, comments, and reading compiler errors.
decks: [csharp]
labs: [dotnet-cli-workflow, csharp-repl-basics]
---
## What you'll learn

- How C# source becomes a running program (compiler, IL, runtime, JIT)
- What's in a project, and the commands you'll use every day
- Writing to and reading from the console
- Comments, statements, blocks and naming conventions
- How to read a compiler error without panicking

## From source code to running program

When you run `dotnet run`, four things happen:

1. **Compile.** The C# compiler (Roslyn) reads every `.cs` file in the project, checks types, and produces **IL** (Intermediate Language), a CPU-independent bytecode, packed into a `.dll` file.
2. **Load.** The .NET **runtime** (the CLR) loads that `.dll`.
3. **JIT.** As each method is called for the first time, the **just-in-time compiler** turns its IL into real machine code for your CPU (Apple Silicon, Intel, etc.).
4. **Run.** The machine code runs, and the **garbage collector** frees memory you no longer use.

```text
 Program.cs ──(compiler)──▶ App.dll (IL) ──(runtime + JIT)──▶ machine code ──▶ runs
```

> [!PYTHON]
> Python also compiles to bytecode (`.pyc`), but it checks types only while running. C#'s compiler checks the **whole program** before anything runs. A typo in a function you never call is still an error. That feels strict at first, and then it saves you hours.

> [!TIP]
> "The program compiled" means the types line up. It doesn't mean the logic is right. Run it, and test it.

## The project

```bash
dotnet new console -n Hello
cd Hello
```

| File | Purpose |
|---|---|
| `Hello.csproj` | the project file: target .NET version, settings, packages |
| `Program.cs` | your code; execution starts here |
| `bin/`, `obj/` | build output and scratch files; safe to delete, never edit |

| Command | Does |
|---|---|
| `dotnet build` | compile only |
| `dotnet run` | compile and run |
| `dotnet watch` | re-run on every save |
| `dotnet run -- a b` | run with command-line arguments `a` and `b` |

## Your first program

```csharp
// Program.cs
Console.WriteLine("Hello, C#!");
```

This single line is a complete program. It uses **top-level statements**: the compiler wraps your code in a hidden `Main` method for you. Older code (and many books) show the full form, which does exactly the same thing:

```csharp
namespace Hello;

class Program
{
    static void Main(string[] args)
    {
        Console.WriteLine("Hello, C#!");
    }
}
```

Only one file per project may use top-level statements. All your other files contain classes.

## Statements, blocks and comments

```csharp
// A single-line comment.
/* A block comment
   that spans lines. */

/// <summary>A documentation comment: editors show it when you hover the method.</summary>

Console.WriteLine("one");        // a statement ends with a semicolon
{                                // braces group statements into a block
    Console.WriteLine("two");
}
```

- Every statement ends with `;`.
- Whitespace and indentation don't matter to the compiler (unlike Python), but they matter a lot to people. Run `dotnet format` to keep it tidy.
- C# is **case-sensitive**: `console.writeline` doesn't exist.

## Output

```csharp
Console.WriteLine("Prints a line, then moves to the next line.");
Console.Write("No newline... ");
Console.Write("same line.\n");          // \n is a newline character
Console.WriteLine();                     // an empty line

string name = "Ada";
int age = 36;
Console.WriteLine($"{name} is {age}."); // string interpolation: $ + {expression}
Console.WriteLine("Tab\tseparated");    // \t = tab
Console.WriteLine("Quote: \"hi\"");     // \" = a quote inside a string
```

## Input

```csharp
Console.Write("What's your name? ");
string? name = Console.ReadLine();       // reads one line of text; never includes the newline
Console.WriteLine($"Hello, {name}!");
```

`ReadLine` returns `string?`: a string, or `null` if input has ended (for example when input is piped from a file, or the user presses Ctrl+D). The `?` means "might be null". Module 12 covers this fully. For now, handle it with `??`:

```csharp
string name = Console.ReadLine() ?? "";  // if it's null, use an empty string instead
```

> [!HINT]
> Input is **always text**. Even if the user types `42`, you get the string `"42"`. Turning it into a number is called *parsing*, and it's in Module 3.

## Naming conventions

| Kind | Style | Example |
|---|---|---|
| local variables, parameters | camelCase | `playerName`, `totalCost` |
| methods, properties, classes, namespaces | PascalCase | `CalculateTax`, `Program` |
| private fields | _camelCase | `_balance` |
| constants | PascalCase | `MaxRetries` |
| interfaces | I + PascalCase | `IComparable` |

Names can contain letters, digits and `_`, can't start with a digit, and can't be keywords (`class`, `int`…) unless prefixed with `@` (`@class`). Avoid that.

## Reading compiler errors

```text
Program.cs(3,1): error CS0103: The name 'Consle' does not exist in the current context
```

| Part | Meaning |
|---|---|
| `Program.cs(3,1)` | file, line 3, column 1 |
| `error` | the build failed (a `warning` lets the build pass) |
| `CS0103` | the error code; search it, or check the [compiler errors reference](/reference/compiler-errors) |
| the message | what the compiler couldn't make sense of |

> [!TIP]
> Fix the **first** error first. One missing `;` or `}` can cause a cascade of twenty confusing errors after it, and they all disappear when you fix the first.

## Practice

**1.** Print this exactly, using one `WriteLine` per line:

```text
Name:   Ada
Role:   "Engineer"
```

:::hint
Use `\t` or spaces for alignment, and `\"` for the quotes.
:::

:::solution
```csharp
Console.WriteLine("Name:   Ada");
Console.WriteLine("Role:   \"Engineer\"");
```
:::

**2.** Ask for the user's favorite language and reply `"<language> is a great choice!"`. What happens if you press Ctrl+D instead of typing?

:::solution
```csharp
Console.Write("Favorite language? ");
string language = Console.ReadLine() ?? "(nothing)";
Console.WriteLine($"{language} is a great choice!");
```
Ctrl+D ends input, so `ReadLine()` returns `null`, and `??` substitutes `"(nothing)"`.
:::

**3.** Break the program on purpose: remove a `;`, misspell `Console`, and remove a closing `"`. Read each error message and note its CS code.

## Project: Business card printer

> [!PROJECT]
> Write a program that asks for a name, job title, email and city, then prints a neat business card framed with `+`, `-` and `|`. Every line inside the frame should be the same width.

```text
+------------------------------+
| Ada Lovelace                 |
| Analytical Engineer          |
| ada@example.com              |
| London                       |
+------------------------------+
```

Steps:

1. Read the four values with `Console.ReadLine()`, using `?? ""` for each.
2. Print the top border.
3. Print each value padded to the same width.
4. Print the bottom border.

:::hint
`$"| {name,-28} |"` pads `name` with spaces on the right to 28 characters. The `,-28` is an alignment specifier: negative means left-aligned.
:::

:::hint Bonus hint: long values
If a value is longer than 28 characters, the frame breaks. `name.Length` gives the length. Can you cut it with `name[..28]` when it's too long? (Ranges come in Module 8; try it anyway.)
:::

:::solution Project solution
```csharp
const int Width = 28;

Console.Write("Name: ");
string name = Console.ReadLine() ?? "";
Console.Write("Job title: ");
string title = Console.ReadLine() ?? "";
Console.Write("Email: ");
string email = Console.ReadLine() ?? "";
Console.Write("City: ");
string city = Console.ReadLine() ?? "";

string border = "+" + new string('-', Width + 2) + "+";

Console.WriteLine();
Console.WriteLine(border);
Console.WriteLine($"| {Fit(name),-Width} |");
Console.WriteLine($"| {Fit(title),-Width} |");
Console.WriteLine($"| {Fit(email),-Width} |");
Console.WriteLine($"| {Fit(city),-Width} |");
Console.WriteLine(border);

// A local function (Module 7): trims text that's too long to fit the card.
static string Fit(string text) => text.Length > Width ? text[..(Width - 1)] + "…" : text;
```
`new string('-', 30)` makes a string of 30 dashes. Alignment widths must be constants, which is why `Width` is a `const`.
:::

## Quick reference

| Task | Code |
|---|---|
| print a line | `Console.WriteLine(x);` |
| print without newline | `Console.Write(x);` |
| read a line | `string s = Console.ReadLine() ?? "";` |
| insert values | `$"Hi {name}, you are {age}"` |
| newline / tab / quote | `\n` `\t` `\"` |
| pad left-aligned to 10 | `$"{s,-10}"` |
| repeat a character | `new string('-', 20)` |

## Self-check

**Q1.** What does the C# compiler produce, and who turns that into machine code?

:::answer
IL (Intermediate Language) inside a `.dll`. The runtime's JIT compiler turns IL into machine code as each method is first called.
:::

**Q2.** Why does `Console.ReadLine()` return `string?` and not `string`?

:::answer
Because when input has ended (end of file, Ctrl+D), there's no line to return, so it returns `null`. The `?` warns you to handle that.
:::

**Q3.** You get 15 errors after one edit. Where do you start?

:::answer
With the first one. Later errors are often caused by the first.
:::
