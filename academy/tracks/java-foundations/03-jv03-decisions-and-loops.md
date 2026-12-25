---
title: "JV3: Decisions that fail safely"
group: "Part 1: First programs"
summary: Conditions, if, switch and loops, asking again until the answer is right, and a door that opens for everyone nobody thought of.
decks: [java]
---
## What you'll build

`doorlock`, which allows three tries for a PIN and then decides who may come in:

```text
$ java Doorlock.java
PIN (try 1 of 3): 1234
PIN (try 2 of 3): 4711
Role: guard
The door opens.
```

```text
$ java Doorlock.java
PIN (try 1 of 3): 1
PIN (try 2 of 3): 2
PIN (try 3 of 3): 3
Locked. Please ask at the front desk.
```

## What you'll learn

- Conditions with `&&`, `||` and `!`
- `if`, `else` and `switch`
- `while` and `for` loops, and how to leave them
- Asking again after bad input
- **Secure habit 4:** when in doubt, the answer is no

## Conditions

A condition is `true` or `false`:

| Write | Means |
|---|---|
| `a == b`, `a != b` | equal, not equal (numbers; text uses `equals`) |
| `a < b`, `a <= b` | smaller, smaller or equal |
| `x && y` | both are true |
| `x \|\| y` | at least one is true |
| `!x` | the opposite |

`&&` stops early: if the left side is false, the right side isn't even looked at. This makes it safe to write

```java
String name = null;
if (name != null && name.length() > 3) {
    IO.println("long name");
} else {
    IO.println("no name, or a short one");
}
```

```text
no name, or a short one
```

The other way round, `name.length()` would run first and stop the program.

## if, else if, else

The first condition that is true wins, and the rest is skipped:

```java
int score = 72;
if (score >= 90) {
    IO.println("excellent");
} else if (score >= 60) {
    IO.println("passed");
} else {
    IO.println("try again");
}
```

```text
passed
```

Always write the braces, even around a single line. Without them only the **next** line belongs to the `if`, whatever the indentation says. A doubled line without braces switched off a security check on millions of phones and computers in 2014.

For a choice between two values there's a short form, `condition ? whenTrue : whenFalse`:

```java
int mugs = 1;
IO.println(mugs + (mugs == 1 ? " mug" : " mugs"));
```

```text
1 mug
```

## switch

When you compare one value with several others, `switch` reads better. It hands back a value:

```java
String day = "sat";
String hours = switch (day) {
    case "sat" -> "10 to 14";
    case "sun" -> "closed";
    default -> "9 to 18";
};
IO.println(hours);
```

```text
10 to 14
```

`default` is for everything you didn't name. Leave it out here, and the compiler refuses, because it can't be sure that there's always a value.

## Loops

`while` repeats as long as its condition is true:

```java
int left = 3;
while (left > 0) {
    IO.println(left);
    left = left - 1;
}
IO.println("go");
```

```text
3
2
1
go
```

`for` puts the start, the condition and the step on one line. Use it when you count:

```java
for (int i = 1; i <= 3; i++) {
    IO.println("round " + i);
}
```

```text
round 1
round 2
round 3
```

`i++` adds one to `i`. `break` leaves a loop at once, and `continue` jumps to its next round.

To go through a text, count from 0 and stop **before** its length:

```java
String word = "ember";
int vowels = 0;
for (int i = 0; i < word.length(); i++) {
    if ("aeiou".indexOf(word.charAt(i)) >= 0) {
        vowels++;
    }
}
IO.println(vowels);
```

```text
2
```

> [!PITFALL]
> `i <= word.length()` goes one step too far, and the program stops with an exception. This is called an **off-by-one** error. The rule: start at 0 and use `<`.

## Ask again

Now you can treat a typing mistake better than in JV1. Check the text with a pattern, and repeat until it fits:

```java
int age = -1;
while (age < 0) {
    String typed = IO.readln("Age: ");
    if (typed == null) {
        return;
    }
    if (typed.matches("[0-9]{1,3}")) {
        age = Integer.parseInt(typed);
    } else {
        IO.println("Digits only, please.");
    }
}
```

`{1,3}` allows one to three digits, so `parseInt` can't fail any more.

## Break it: the open door

This program has a list of people who may **not** come in:

```java
void main() {
    String role = IO.readln("Role: ");
    boolean open = true;
    if (role.equals("guest")) {
        open = false;
    }
    if (role.equals("suspended")) {
        open = false;
    }
    IO.println(open ? "The door opens." : "No entry.");
}
```

```text
$ java Naive.java
Role: guest
No entry.
```

```text
$ java Naive.java
Role: Guest
The door opens.
```

A capital letter opens the door. So does a typing mistake, an empty line, or a role someone will invent next year. The program starts with `open = true` and looks for reasons to say no. Whatever it doesn't recognise gets in. Security people say that it **fails open**.

There's a second weak spot, in this loop:

```java
void main() {
    String pin = "";
    while (!pin.equals("4711")) {
        pin = IO.readln("PIN: ");
    }
    IO.println("Open.");
}
```

It never gives up. Four digits make 10,000 possible PINs, and a program that types for the attacker needs only moments to try them all. It's also not prepared for the end of the input. Here the input is empty from the start (on Windows, press Ctrl+Z and Enter instead):

```text
$ java Loop.java < /dev/null
PIN: Exception in thread "main" java.lang.NullPointerException: Cannot invoke "String.equals(Object)" because "<local1>" is null
	at Loop.main(Loop.java:3)
```

On a server, an ending like this can take down the service for everyone.

## Secure habit 4: when in doubt, no

> [!TIP]
> Start with "no". Only a reason you wrote down turns it into "yes". Everything unknown, missing or broken stays "no".

And give every loop that waits for somebody else a **limit**.

## Build doorlock

```java
void main() {
    final String secret = "4711";    // for practice only, see below
    final int maxTries = 3;

    boolean known = false;
    for (int attempt = 1; attempt <= maxTries && !known; attempt++) {
        String typed = IO.readln("PIN (try " + attempt + " of " + maxTries + "): ");
        if (typed == null) {
            break;
        }
        known = typed.strip().equals(secret);
    }
    if (!known) {
        IO.println("Locked. Please ask at the front desk.");
        return;
    }

    String typedRole = IO.readln("Role: ");
    String role = typedRole == null ? "" : typedRole.strip().toLowerCase(Locale.ROOT);
    boolean open = switch (role) {
        case "staff", "guard" -> true;
        case "cleaner" -> LocalTime.now().getHour() >= 18;
        default -> false;
    };
    IO.println(open ? "The door opens." : "No entry.");
}
```

Look at how it says no:

- `known` starts as `false`. Only the right PIN makes it `true`.
- The `for` loop ends after three tries, and also as soon as `known` is true: the condition has both.
- At the end of the input, `break` leaves the loop with `known` still false.
- The `switch` names who may come in. `default -> false` catches everybody else, including the roles of next year.
- `cleaner` shows that "yes" may come with a condition. `LocalTime.now().getHour()` is the current hour, from 0 to 23.

```text
$ java Doorlock.java
PIN (try 1 of 3): 4711
Role: Guest
No entry.
```

> [!PITFALL]
> The PIN stands in the code here so that you can practise. In a real program everyone who gets the file would know it, and Git would remember it forever. JV9 moves secrets out of the code, and JV17 stores them so that not even you can read them.

A program that ends after three tries can be started again, too. A real lock remembers the failures somewhere that outlives the program, for each account. You'll be able to build that after JV13.

## Practice

**1.** How many tries does it take to guess a PIN? Write a loop that goes through `0000` to `9999` until it finds `4711`, and print how many it needed.

:::hint
`"%04d".formatted(n)` turns 42 into `0042`.
:::

:::solution
```java
String secret = "4711";
int tries = 0;
for (int n = 0; n < 10_000; n++) {
    tries++;
    if ("%04d".formatted(n).equals(secret)) {
        break;
    }
}
IO.println("Found after " + tries + " tries");
```

```text
Found after 4712 tries
```

With three tries, a guesser has a chance of 3 in 10,000. The limit is worth more than the PIN.
:::

**2.** A shop sells spirits only to people aged 18 or older, between 8 and 20 o'clock, and never to someone who gave no age. Write it so that it fails safely, with `age` as -1 for "not given".

:::solution
```java
int age = -1;
int hour = 12;
boolean allowed = age >= 18 && hour >= 8 && hour < 20;
IO.println(allowed);
```

```text
false
```

One line that says when the answer is yes. An unknown age is never 18 or more. If `age` were 0 to 17 by default, that would work too, but a default of 99 would sell to everyone who left it out.
:::

**3.** Print a triangle of `#` with 4 rows: one in the first row, four in the last.

:::solution
```java
for (int row = 1; row <= 4; row++) {
    IO.println("#".repeat(row));
}
```

```text
#
##
###
####
```
:::

## Quick reference

| Task | How |
|---|---|
| Two outcomes | `if (...) { } else { }` |
| One value, many cases | `switch (x) { case "a" -> ...; default -> ...; }` |
| Repeat while true | `while (...) { }` |
| Count | `for (int i = 0; i < n; i++) { }` |
| Leave the loop | `break` |
| Next round | `continue` |
| Short choice | `ok ? "yes" : "no"` |

## Self-check

**Q1.** What does "fail open" mean, and how do you avoid it?

:::answer
When something unexpected happens, the program allows it. Start with "no", name the cases that are allowed, and let `default` say no.
:::

**Q2.** Why is `name != null && name.length() > 3` safe, but not the other way round?

:::answer
`&&` looks at the left side first, and skips the right side when the left is false. The other way round, `length()` is called on `null` before the check.
:::

**Q3.** A loop reads `for (int i = 0; i <= text.length(); i++)`. What goes wrong?

:::answer
The last round uses the position `text.length()`, which is one past the end, and `charAt` stops the program. It must be `<`.
:::

## Checkpoint

Your door says no to everything it doesn't know. Next: [methods and arrays](/tracks/java-foundations/jv04-methods-and-arrays), and passwords an attacker can work out.
