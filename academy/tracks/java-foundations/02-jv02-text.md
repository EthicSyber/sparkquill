---
title: "JV2: Text you can trust"
group: "Part 1: First programs"
summary: Strings and what you can do with them, comparing text the right way, and a user name that forges a line in your log.
decks: [java]
---
## What you'll build

`nameplate`, which cleans up a user name, refuses a bad one, and prints a sign:

```text
$ java Nameplate.java
Pick a user name:   Ada_99 
+--------+
| ada_99 |
+--------+
```

```text
$ java Nameplate.java
Pick a user name: ada; rm
Use a to z, 0 to 9, - and _, and start with a letter.
```

(In the first run, there were spaces around the name.)

## What you'll learn

- What strings can do, and that they never change
- `equals` instead of `==`
- Positions, parts and pieces of text
- Patterns with `matches`
- **Secure habit 3:** say what is allowed, not what is forbidden

## Strings and their methods

A `String` is a piece of text. It comes with **methods**, actions you call with a dot:

```java
String city = "  New York ";
IO.println(city.length());
IO.println(city.strip());
IO.println(city.toUpperCase());
IO.println(city.contains("York"));
IO.println(city.replace("New", "Old").strip());
```

```text
11
New York
  NEW YORK 
true
Old York
```

A string **never changes**. `strip()` doesn't cut the old string, it hands you a new one. Forgetting to keep the result is a classic:

```java
String name = " ada ";
name.strip();                 // the result is thrown away
IO.println("[" + name + "]");
name = name.strip();          // kept
IO.println("[" + name + "]");
```

```text
[ ada ]
[ada]
```

That strings can't change is a safety feature. When you have checked a string, nobody can swap its contents afterwards.

## Positions

Every character has a position, and the first one is **0**:

```java
String word = "spark";
IO.println(word.charAt(0));
IO.println(word.substring(1, 4));
IO.println(word.indexOf("r"));
IO.println(word.indexOf("z"));
```

```text
s
par
3
-1
```

`substring(1, 4)` starts at position 1 and stops **before** 4. `indexOf` says -1 for "not there".

Go past the end, and the JVM stops you:

```java
void main() {
    IO.println("spark".charAt(5));
}
```

```text
Exception in thread "main" java.lang.StringIndexOutOfBoundsException: Index 5 out of bounds for length 5
	at java.base/jdk.internal.util.Preconditions$1.apply(Preconditions.java:55)
	at java.base/jdk.internal.util.Preconditions$1.apply(Preconditions.java:52)
	at java.base/jdk.internal.util.Preconditions$4.apply(Preconditions.java:213)
	at java.base/jdk.internal.util.Preconditions$4.apply(Preconditions.java:210)
	at java.base/jdk.internal.util.Preconditions.outOfBounds(Preconditions.java:98)
	at java.base/jdk.internal.util.Preconditions.outOfBoundsCheckIndex(Preconditions.java:106)
	at java.base/jdk.internal.util.Preconditions.checkIndex(Preconditions.java:302)
	at java.base/java.lang.String.checkIndex(String.java:4904)
	at java.base/java.lang.StringLatin1.charAt(StringLatin1.java:45)
	at java.base/java.lang.String.charAt(String.java:1624)
	at Main.main(Main.java:2)
```

Long lists like this one are normal. The first line says what happened, and the line with **your** file name says where. Everything in between is Java's own code.

## Compare with equals

`==` asks "is this the same object in memory?". `equals` asks "is this the same text?". You nearly always want the second:

```java
String stored = "admin";
String typed = " admin ".strip();
IO.println(stored == typed);
IO.println(stored.equals(typed));
```

```text
false
true
```

> [!PITFALL]
> With text written directly into the code, `==` often says `true` by luck, because Java keeps only one copy of it. So the mistake survives your tests and fails when a real person types something. Always use `equals`.

`equalsIgnoreCase` ignores upper and lower case.

## Ask for nothing, get null

When there is no more input, `IO.readln` returns `null`, which means "no string at all". It isn't an empty string: calling a method on it stops the program with a `NullPointerException`. That's why `nameplate` checks `typed == null` first. (For `null`, `==` is right.) JV6 has more about it.

## Several lines, and values inside

```java
String user = "ada";
int visits = 3;
IO.println("%s was here %d times".formatted(user, visits));
IO.println("""
        Dear %s,
          thank you.
        """.formatted(user));
```

```text
ada was here 3 times
Dear ada,
  thank you.
```

`%s` takes any text. Three quotes start a **text block**, which may have several lines. The indentation that all lines share is removed.

Inside quotes, `\n` is a new line, `\"` a quote and `\\` a backslash. Remember `\n`. An attacker is about to use it.

## Break it: a name that lies

A server writes down who failed to log in. The name comes from a stranger:

```java
void main() {
    // In a real program this comes from a web form or a file.
    String name = "bob\n09:15 login ok for admin";
    IO.println("09:14 login failed for " + name);
}
```

```text
$ java Naive.java
09:14 login failed for bob
09:15 login ok for admin
```

One failed login, two lines in the log. Whoever reads it tomorrow sees that an administrator logged in at 09:15. This is **log forging**, and it works because the program pasted a stranger's text into a place where a new line has a meaning.

The same idea has other names in other places. In a web page it's cross-site scripting, in a database query it's SQL injection, on a command line it's command injection. The cause is always the same: **text from outside ended up where it's read as instructions**.

The first idea most people have is to remove `\n`. Then somebody finds `\r`, which jumps back to the start of the line on many screens. Then a control character that clears the screen. A list of forbidden things is never finished.

## Secure habit 3: say what is allowed

> [!TIP]
> Describe what good input looks like, and refuse everything else. You know what a user name needs. You don't know every trick.

`matches` compares the **whole** text with a pattern, called a regular expression:

```java
String pattern = "[a-z][a-z0-9_-]*";
IO.println("ada_99".matches(pattern));
IO.println("99ada".matches(pattern));
IO.println("bob\n09:15 login ok for admin".matches(pattern));
```

```text
true
false
false
```

| Part | Means |
|---|---|
| `[a-z]` | one character from a to z |
| `[a-z0-9_-]` | one character from a to z, 0 to 9, `_` or `-` |
| `*` | the part before it, any number of times |

This stops tricks nobody told you about. For example, these two names look the same on most screens:

```java
String real = "admin";
String fake = "аdmin";
IO.println(real.equals(fake));
IO.println(fake.matches("[a-z]+"));
```

```text
false
false
```

The second one starts with a Cyrillic "а". People would trust that account.

> [!NOTE]
> A strict pattern suits a user name, a code or a file name. It doesn't suit a person's real name: people are called Zoë, O'Brien and 李. Give such fields a length limit, refuse control characters, and treat the text correctly wherever you **use** it. Later modules do that for files, databases and web pages.

## Build nameplate

```java
void main() {
    String typed = IO.readln("Pick a user name: ");
    if (typed == null) {
        return;
    }
    String name = typed.strip().toLowerCase(Locale.ROOT);

    if (name.length() < 3 || name.length() > 20) {
        IO.println("A user name has 3 to 20 characters.");
        return;
    }
    if (!name.matches("[a-z][a-z0-9_-]*")) {
        IO.println("Use a to z, 0 to 9, - and _, and start with a letter.");
        return;
    }

    String line = "+" + "-".repeat(name.length() + 2) + "+";
    IO.println(line);
    IO.println("| " + name + " |");
    IO.println(line);
}
```

The order matters:

1. **Nothing there?** Stop.
2. **Tidy up.** Remove spaces around the name and make it lower case, so that `Ada` and `ada` can't become two people.
3. **Length.** Check it before the pattern. It's the cheapest check, and it keeps absurdly long text away from everything after it.
4. **Pattern.** The `!` means "not".
5. **Use it**, and only the tidied, checked `name`. `typed` isn't touched again.

Tidy up first and check second, never the other way round. If you change text **after** checking it, you no longer know what you have.

Why `Locale.ROOT`? Upper and lower case depend on the language. In Turkish, the lower case of `I` is an `ı` without a dot:

```java
IO.println("ADMIN".toLowerCase(Locale.of("tr")));
IO.println("ADMIN".toLowerCase(Locale.ROOT));
```

```text
admın
admin
```

Without `Locale.ROOT`, your program would behave differently on a Turkish computer, and a check for `admin` would fail there. Use it for names, codes and commands.

## Practice

**1.** Print only the part of an e-mail address after the `@`. What if there's no `@`?

:::hint
`indexOf` gives the position, `substring(n)` everything from there on.
:::

:::solution
```java
String mail = "ada@example.com";
int at = mail.indexOf("@");
if (at < 0) {
    IO.println("That isn't an e-mail address.");
} else {
    IO.println(mail.substring(at + 1));
}
```

```text
example.com
```
:::

**2.** Show a card number with only its last four digits. Decide what to do with one that's too short.

:::solution
```java
String card = "4000123412341234";
if (card.matches("[0-9]{12,19}")) {
    int hidden = card.length() - 4;
    IO.println("*".repeat(hidden) + card.substring(hidden));
} else {
    IO.println("not a card number");
}
```

```text
************1234
```

`{12,19}` means "12 to 19 times". Without the check, a text of three characters would stop the program, and one of exactly four would be shown in full.
:::

**3.** Write a pattern for a ticket number such as `INC-004217`: three capital letters, a dash, six digits. Test it with a good one and three bad ones.

:::solution
```java
String ticket = "[A-Z]{3}-[0-9]{6}";
IO.println("INC-004217".matches(ticket));
IO.println("inc-004217".matches(ticket));
IO.println("INC-4217".matches(ticket));
IO.println("INC-004217 ".matches(ticket));
```

```text
true
false
false
false
```
:::

## Quick reference

| Task | How |
|---|---|
| Same text? | `a.equals(b)` |
| Remove spaces around it | `s.strip()` |
| Empty, or only spaces? | `s.isBlank()` |
| Part of it | `s.substring(from, to)`, without `to` itself |
| Where is it? | `s.indexOf("x")`, -1 when missing |
| Put values in | `"%s: %d".formatted(text, number)` |
| Whole text fits a pattern? | `s.matches("[a-z]+")` |
| Same everywhere | `s.toLowerCase(Locale.ROOT)` |

## Self-check

**Q1.** Why can `==` on two strings say `false` although both are `admin`?

:::answer
It compares whether both variables point to the same object, not the text. `equals` compares the text.
:::

**Q2.** Your program removes `\n` from names before it logs them. Why isn't that enough?

:::answer
It's a list of forbidden things, and it isn't complete: `\r` and other control characters can also change how the log looks. A pattern of allowed characters keeps out all of them, including the ones you've never heard of.
:::

**Q3.** Why does `nameplate` make the name lower case before it checks the pattern?

:::answer
Because what is checked must be exactly what is used. Changing the text after the check could make something the check would have refused.
:::

## Checkpoint

Strangers can't write in your log any more. Next: [decisions that fail safely](/tracks/java-foundations/jv03-decisions-and-loops), with a door that opens for people nobody thought of.
