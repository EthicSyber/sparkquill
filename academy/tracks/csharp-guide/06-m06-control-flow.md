---
title: "M6: Decisions and loops"
group: "Part 1: Foundations"
summary: if/else and guard clauses, switch statements and switch expressions with patterns, while, do/while, for, foreach, nested loops, break and continue.
decks: [csharp]
labs: [csharp-repl-basics]
---
## What you'll learn

- `if` / `else if` / `else`, and writing flat code with early exits
- `switch` statements and `switch` expressions with patterns
- The four loops, and how to pick one
- `break`, `continue`, and the switch-inside-a-loop trap
- Input loops that never crash

## if / else

```csharp
int temp = 18;

if (temp >= 30)
{
    Console.WriteLine("Hot");
}
else if (temp >= 15)
{
    Console.WriteLine("Mild");
}
else
{
    Console.WriteLine("Cold");
}
```

- The condition **must** be a `bool`. `if (count)` or `if (name)` doesn't compile: there's no "truthiness".
- Braces are optional for a single statement, but always using them prevents a classic bug: adding a second line that looks inside the `if` but isn't.

### Guard clauses: exit early, stay flat

```csharp
// Nested: hard to follow
if (user != null)
{
    if (user.IsActive)
    {
        if (user.Balance >= price)
        {
            Buy();
        }
    }
}

// Flat: each rule is one line, and the happy path is at the end
if (user == null) return;
if (!user.IsActive) return;
if (user.Balance < price) return;
Buy();
```

> [!HINT]
> If you're three `if`s deep, try inverting the conditions and returning (or `continue`-ing) early. It's the single most effective way to make beginner code readable.

## switch statements

Use a `switch` when you choose between several **fixed values**:

```csharp
switch (command)
{
    case "start":
        Start();
        break;
    case "stop":
    case "quit":                 // several labels can share one body
        Stop();
        break;
    default:
        Console.WriteLine($"Unknown command: {command}");
        break;
}
```

Each section must end with `break`, `return`, `continue` or `throw`. Unlike C or JavaScript, C# never falls through from one non-empty case into the next.

Case labels can use patterns:

```csharp
switch (score)
{
    case >= 90: grade = 'A'; break;
    case >= 80: grade = 'B'; break;
    case >= 70: grade = 'C'; break;
    default:    grade = 'F'; break;
}
```

## switch expressions

When each branch just **produces a value**, a switch expression is shorter and safer:

```csharp
char grade = score switch
{
    >= 90 => 'A',
    >= 80 => 'B',
    >= 70 => 'C',
    _     => 'F'      // _ means "anything else"
};

string size = (width, height) switch     // switch on a tuple of values
{
    (0, 0)                   => "empty",
    ( > 1000, _) or (_, > 1000) => "large",
    _                        => "normal"
};

string kind = input switch
{
    "y" or "yes" => "agree",
    "n" or "no"  => "disagree",
    null or ""   => "no answer",
    _            => "unclear"
};
```

Arms are checked **top to bottom**, and the first match wins. The [pattern matching reference](/reference/pattern-matching) lists every pattern.

> [!PITFALL]
> If no arm matches, a switch expression throws `SwitchExpressionException` at runtime. The compiler warns you (CS8509) when it can see a gap; add a `_ =>` arm, even if it just throws a clearer exception.

## Loops

| Loop | Use when | Runs at least once? |
|---|---|---|
| `for` | you know how many times, or need the index | no |
| `foreach` | going through every item in a collection | no |
| `while` | repeat until a condition changes | no |
| `do … while` | repeat, but always run the body once first (menus, input) | **yes** |

```csharp
for (int i = 0; i < 5; i++)          // start; keep going while; step
    Console.Write(i + " ");          // 0 1 2 3 4

for (int i = 10; i > 0; i -= 3)      // count down by 3
    Console.Write(i + " ");          // 10 7 4 1

foreach (string name in new[] { "Ada", "Grace", "Linus" })
    Console.WriteLine(name);

int lives = 3;
while (lives > 0)
{
    lives--;
}

string? answer;
do
{
    Console.Write("Continue? (y/n) ");
    answer = Console.ReadLine();
} while (answer != "y" && answer != "n");
```

> [!HINT]
> Off-by-one errors live in `for` headers. To loop over a collection, prefer `foreach`: it can't go out of bounds. If you need an index, the standard form is `for (int i = 0; i < items.Length; i++)`, with `<` and not `<=`.

## break and continue

```csharp
for (int i = 1; i <= 10; i++)
{
    if (i % 2 == 0) continue;    // skip the rest of this pass; go to the next i
    if (i > 7) break;            // leave the loop completely
    Console.Write(i + " ");      // 1 3 5 7
}
```

### The switch-inside-a-loop trap

```csharp
while (true)
{
    string cmd = Console.ReadLine() ?? "quit";
    switch (cmd)
    {
        case "quit":
            break;          // ❌ leaves only the SWITCH; the loop keeps going forever
        default:
            Console.WriteLine("...");
            break;
    }
}
```

`break` inside a `switch` belongs to the switch. To leave the loop, use a flag, move the loop into a method and `return`, or use a switch *expression* plus an `if`:

```csharp
bool running = true;
while (running)
{
    string cmd = Console.ReadLine() ?? "quit";
    switch (cmd)
    {
        case "quit":
            running = false;   // the loop condition sees this
            break;
        default:
            Console.WriteLine("...");
            break;
    }
}
```

## Nested loops

```csharp
for (int row = 1; row <= 3; row++)
{
    for (int col = 1; col <= 3; col++)
        Console.Write($"{row * col,4}");
    Console.WriteLine();
}
//    1   2   3
//    2   4   6
//    3   6   9
```

`break` only leaves the **innermost** loop. To stop both, put the loops in a method and `return`, or use a flag checked by the outer loop.

## The input loop pattern

You'll write this constantly: keep asking until the answer is valid.

```csharp
int age;
while (true)
{
    Console.Write("Age (0–120): ");
    if (int.TryParse(Console.ReadLine(), out age) && age is >= 0 and <= 120)
        break;
    Console.WriteLine("Please enter a whole number from 0 to 120.");
}
Console.WriteLine($"Thanks, {age}.");
```

> [!PITFALL]
> This loop has a hidden bug: if input **ends** (the user presses Ctrl+D, or input is piped from a file that runs out), `ReadLine()` returns `null` forever, `TryParse` fails forever, and the program spins in an endless loop. Robust input helpers check for it:
>
> ```csharp
> string? line = Console.ReadLine();
> if (line is null) Environment.Exit(0);   // no more input: stop the program
> ```
>
> The project solutions from here on include this check.

> [!PYTHON]
> `foreach (var x in items)` is `for x in items:`, and `for (int i = 0; i < n; i++)` is `for i in range(n):`. Python has no `do/while` and no switch fall-through rules. Python's `for/else` doesn't exist in C#; use a flag. C# needs braces where Python uses indentation.

## Practice

**1.** FizzBuzz from 1 to 30 using a switch expression on a tuple `(i % 3, i % 5)`.

:::solution
```csharp
for (int i = 1; i <= 30; i++)
{
    string output = (i % 3, i % 5) switch
    {
        (0, 0) => "FizzBuzz",
        (0, _) => "Fizz",
        (_, 0) => "Buzz",
        _      => i.ToString()
    };
    Console.WriteLine(output);
}
```
:::

**2.** Print a right triangle of `*` with a height the user picks (1–20).

:::hint
The outer loop picks the row; the inner loop prints `row` stars. Or skip the inner loop: `new string('*', row)`.
:::

:::solution
```csharp
int height;
do Console.Write("Height (1-20): ");
while (!int.TryParse(Console.ReadLine(), out height) || height is < 1 or > 20);

for (int row = 1; row <= height; row++)
    Console.WriteLine(new string('*', row));
```
:::

**3.** Find the first number above 1000 that is divisible by 7, 11 and 13, and stop as soon as you find it.

:::solution
```csharp
for (int n = 1001; ; n++)            // an empty condition loops forever...
{
    if (n % 7 == 0 && n % 11 == 0 && n % 13 == 0)
    {
        Console.WriteLine(n);        // 2002
        break;                       // ...until break
    }
}
```
:::

## Project: Number guessing game

> [!PROJECT]
> The computer picks a secret number. The player chooses a difficulty: Easy (1–50, 10 tries), Normal (1–100, 7 tries) or Hard (1–1000, 10 tries). After each guess, say "higher" or "lower", and add a "hot" hint when the guess is within 5% of the range. Invalid input doesn't use up a try. At the end, reveal the number, then ask to play again. When the player quits, show games played, games won, and the best (fewest) number of guesses.

```text
Difficulty: 1) Easy  2) Normal  3) Hard > 2
I'm thinking of a number from 1 to 100. You have 7 tries.
Guess 1/7: 50
  Higher!
Guess 2/7: 80
  Lower! (hot)
...
Played 3, won 2, best: 5 guesses
```

:::hint
`Random.Shared.Next(1, max + 1)` gives 1 to `max` inclusive (the upper bound is exclusive).
:::

:::hint
Use a switch expression on the difficulty choice that returns a tuple: `(int max, int tries) = choice switch { 1 => (50, 10), ... };`. A tuple is a quick way to return two values (more in Module 7).
:::

:::hint
"Within 5%" means `Math.Abs(guess - secret) <= max / 20`.
:::

:::solution Project solution
```csharp
int played = 0, won = 0, best = int.MaxValue;

do
{
    int choice = ReadInt("Difficulty: 1) Easy  2) Normal  3) Hard > ", 1, 3);
    (int max, int tries) = choice switch
    {
        1 => (50, 10),
        2 => (100, 7),
        _ => (1000, 10)
    };

    int secret = Random.Shared.Next(1, max + 1);
    int hotRange = Math.Max(1, max / 20);
    bool guessed = false;
    played++;

    Console.WriteLine($"I'm thinking of a number from 1 to {max}. You have {tries} tries.");

    for (int attempt = 1; attempt <= tries; attempt++)
    {
        int guess = ReadInt($"Guess {attempt}/{tries}: ", 1, max);   // bad input never costs a try

        if (guess == secret)
        {
            Console.WriteLine($"  Correct in {attempt}!");
            guessed = true;
            won++;
            best = Math.Min(best, attempt);
            break;
        }

        string direction = guess < secret ? "Higher!" : "Lower!";
        string heat = Math.Abs(guess - secret) <= hotRange ? " (hot)" : "";
        Console.WriteLine($"  {direction}{heat}");
    }

    if (!guessed) Console.WriteLine($"  Out of tries. It was {secret}.");

    Console.Write("Play again? (y/n): ");
} while ((Console.ReadLine() ?? "").Trim().ToLowerInvariant() is "y" or "yes");

string bestText = best == int.MaxValue ? "none" : $"{best} guesses";
Console.WriteLine($"Played {played}, won {won}, best: {bestText}");

static int ReadInt(string prompt, int min, int max)
{
    while (true)
    {
        Console.Write(prompt);
        string? line = Console.ReadLine();
        if (line is null) Environment.Exit(0);   // input ended (Ctrl+D): stop, don't loop forever
        if (int.TryParse(line, out int n) && n >= min && n <= max) return n;
        Console.WriteLine($"  Enter a whole number from {min} to {max}.");
    }
}
```
With a perfect strategy (always guess the middle, i.e. binary search), 1–100 takes at most 7 guesses and 1–1000 at most 10. That's why those try counts are fair.
:::

> [!CHALLENGE]
> Add a "computer guesses" mode: *you* pick a number, and the computer finds it with binary search while you answer `h`/`l`/`c`.

## Quick reference

| Task | Code |
|---|---|
| branch | `if (cond) { } else if (cond) { } else { }` |
| exit early | `if (bad) return;` / `continue;` |
| choose a value | `x switch { 1 => "a", >= 2 and < 5 => "b", _ => "c" }` |
| fixed number of times | `for (int i = 0; i < n; i++)` |
| every item | `foreach (var x in items)` |
| until a condition | `while (cond) { }` |
| at least once | `do { } while (cond);` |
| skip / stop | `continue;` / `break;` |
| leave a loop from inside a switch | a flag, or `return` from a method |

## Self-check

**Q1.** When would you pick `do/while` over `while`?

:::answer
When the body must run at least once before the condition makes sense, e.g. showing a menu or asking for input and then checking it.
:::

**Q2.** Inside a `switch` inside a `for` loop, what do `break` and `continue` each do?

:::answer
`break` exits the switch only. `continue` jumps to the next iteration of the `for` loop.
:::

**Q3.** What's the difference between a switch *statement* and a switch *expression*?

:::answer
A statement runs blocks of code (and needs `break` etc.); an expression produces a single value from `pattern => value` arms and throws if nothing matches.
:::
