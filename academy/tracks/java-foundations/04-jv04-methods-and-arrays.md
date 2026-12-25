---
title: "JV4: Methods, arrays and real randomness"
group: "Part 1: First programs"
summary: Split a program into methods, keep many values in an array, and build a password generator after breaking one that looked random.
decks: [java]
---
## What you'll build

`emberpass`, a password generator you can really use:

```text
$ java Emberpass.java
ug9hazVUdSwh5vy5TXcz
```

```text
$ java Emberpass.java 32
tFJ6LCzX656e2ANnguCsQsR7zzrccDrm
```

It also checks itself:

```text
$ java Emberpass.java --check
ok    the shortest length
ok    the longest length
ok    two passwords differ
ok    only allowed characters
ok    reads 20
ok    refuses 11
ok    refuses 65
ok    refuses -20
ok    refuses nothing
```

## What you'll learn

- Write methods that take values and hand one back
- Keep many values in an array, and what happens at its edges
- Why two variables can share one array
- Read arguments from the command line
- **Secure habit 5:** secrets need `SecureRandom`

## Methods

A **method** is a piece of program with a name. You write it once and use it often:

```java
int area(int width, int height) {
    return width * height;
}

void main() {
    IO.println(area(3, 4));
    IO.println(area(10, 2));
}
```

```text
12
20
```

- `int` in front: what it hands back. `void` means "nothing".
- `(int width, int height)`: the **parameters**, the values it needs.
- `return` hands back the result and leaves the method.

A variable made inside a method exists only there. That's a good thing: `area` can't disturb anything in `main`, so you can understand each method by itself.

Good methods do **one** thing and have a name that says which. When you're about to write "and" in the name, make two.

> [!TIP]
> A check that is a method of its own can't be forgotten in one of five places. Write the rule once, and call it everywhere.

## Arrays

An **array** holds a fixed number of values of one type:

```java
int[] tries = {3, 0, 7, 1};
IO.println(tries.length);
IO.println(tries[0]);
tries[1] = 5;

int sum = 0;
for (int t : tries) {
    sum += t;
}
IO.println(sum);
```

```text
4
3
16
```

`for (int t : tries)` reads "for each `t` in `tries`". Use it whenever you don't need the position, because then there's no position to get wrong. `sum += t` is short for `sum = sum + t`.

`new int[5]` makes an array of five zeros. Its size never changes.

Reach past the end, and Java stops you:

```java
void main() {
    int[] tries = {3, 0, 7, 1};
    IO.println(tries[4]);
}
```

```text
Exception in thread "main" java.lang.ArrayIndexOutOfBoundsException: Index 4 out of bounds for length 4
	at Main.main(Main.java:3)
```

Four values have the positions 0 to 3. In languages without this check, position 4 would show you whatever is stored behind the array, and that's how passwords and keys have leaked out of servers.

## Two names, one array

Copying a number copies the number. Copying an array variable doesn't copy the array:

```java
int[] mine = {1, 2, 3};
int[] yours = mine;
yours[0] = 99;
IO.println(mine[0]);

int[] copy = mine.clone();
copy[0] = 5;
IO.println(mine[0]);
```

```text
99
99
```

`mine` and `yours` are two names for the same array. The same happens when you give an array to a method: the method can change yours. `clone()` makes a real copy. Remember this for JV5, where it opens a hole in a purse.

## Arguments

Words after the file name arrive in `main` as an array of text:

```java
void main(String[] args) {
    IO.println("arguments: " + args.length);
}
```

```text
arguments: 0
```

They come from outside, so they get the same distrust as any other input. Always look at `args.length` before you use `args[0]`.

> [!PITFALL]
> Never take a password or a key as an argument. Your shell keeps a history of commands, and on many systems other users can see the arguments of running programs.

## Break it: random isn't always random

Java's `Random` makes numbers that *look* random. In truth it calculates each one from the one before, starting at a number called the **seed**. The same seed gives the same numbers, every time:

```java
Random a = new Random(42);
Random b = new Random(42);
IO.println(a.nextInt(100) + " " + a.nextInt(100) + " " + a.nextInt(100));
IO.println(b.nextInt(100) + " " + b.nextInt(100) + " " + b.nextInt(100));
```

```text
30 63 48
30 63 48
```

That's great for a game level you want to play again. Now think of a website that makes passwords this way, with the current time in milliseconds as the seed. Many programs have done exactly that. The password has 16 characters, so there are more possibilities than anyone could ever try.

But the attacker doesn't guess passwords. The attacker guesses the **seed**. If the account was made between 9 and 10 o'clock, there are only 3.6 million milliseconds to try:

```java
final char[] LETTERS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789".toCharArray();

String weakPassword(long seed) {
    Random random = new Random(seed);
    char[] result = new char[16];
    for (int i = 0; i < result.length; i++) {
        result[i] = LETTERS[random.nextInt(LETTERS.length)];
    }
    return new String(result);
}

void main() {
    long hourStart = 1_766_700_000_000L;              // the attacker knows the hour
    String victim = weakPassword(hourStart + 2_345_678); // but not the millisecond
    IO.println("The password: " + victim);

    long began = System.nanoTime();
    for (long seed = hourStart; seed < hourStart + 3_600_000; seed++) {
        if (weakPassword(seed).equals(victim)) {
            IO.println("Found:        " + weakPassword(seed));
            IO.println("Guesses: " + (seed - hourStart + 1));
            break;
        }
    }
    IO.println("Seconds: " + (System.nanoTime() - began) / 1_000_000_000.0);
}
```

```text
$ java Guess.java
The password: wCeJ7x5WrJb4uxVa
Found:        wCeJ7x5WrJb4uxVa
Guesses: 2345679
Seconds: 0.511052238
```

A 16-character password, found in a moment. The length didn't help, because the secret was never the password. It was the time, and the time isn't a secret.

> [!NOTE]
> `new Random()` without a seed isn't safe either. It has a better starting point, but from a few of its numbers one can work out all that follow.

## Secure habit 5: secrets need SecureRandom

> [!TIP]
> Passwords, reset links, session numbers, keys: anything nobody may guess comes from `java.security.SecureRandom`. `Random` and `Math.random()` are for games and simulations.

`SecureRandom` gets its start from the operating system, which collects real chance from the hardware. You use it in the same way, and you **don't give it a seed**.

## Build emberpass

```java
import java.security.SecureRandom;

final int MIN_LENGTH = 12;
final int MAX_LENGTH = 64;
final char[] LETTERS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789".toCharArray();
final SecureRandom RANDOM = new SecureRandom();

/** Makes a password of the given length. */
String password(int length) {
    if (length < MIN_LENGTH || length > MAX_LENGTH) {
        throw new IllegalArgumentException("length must be " + MIN_LENGTH + " to " + MAX_LENGTH);
    }
    char[] result = new char[length];
    for (int i = 0; i < result.length; i++) {
        result[i] = LETTERS[RANDOM.nextInt(LETTERS.length)];
    }
    return new String(result);
}

/** Reads a length, or returns -1 when the text isn't an allowed one. */
int readLength(String text) {
    if (!text.matches("[0-9]{1,3}")) {
        return -1;
    }
    int length = Integer.parseInt(text);
    return length >= MIN_LENGTH && length <= MAX_LENGTH ? length : -1;
}

void check(boolean ok, String what) {
    IO.println((ok ? "ok    " : "WRONG ") + what);
}

void runChecks() {
    check(password(12).length() == 12, "the shortest length");
    check(password(64).length() == 64, "the longest length");
    check(!password(20).equals(password(20)), "two passwords differ");
    check(password(64).matches("[a-zA-Z2-9]*"), "only allowed characters");
    check(readLength("20") == 20, "reads 20");
    check(readLength("11") == -1, "refuses 11");
    check(readLength("65") == -1, "refuses 65");
    check(readLength("-20") == -1, "refuses -20");
    check(readLength("") == -1, "refuses nothing");
}

void main(String[] args) {
    if (args.length == 1 && args[0].equals("--check")) {
        runChecks();
        return;
    }
    int length = args.length == 0 ? 20 : readLength(args[0]);
    if (length == -1 || args.length > 1) {
        IO.println("Usage: java Emberpass.java [length from " + MIN_LENGTH + " to " + MAX_LENGTH + "]");
        return;
    }
    IO.println(password(length));
}
```

What to notice:

- **`final` in capitals.** Values that are the same for the whole program stand at the top, outside all methods. Every method can read them.
- **`import`** at the top fetches `SecureRandom` from its **package**, `java.security`. The most common packages come by themselves in a small program like this one, and the line does no harm where it isn't needed.
- **No lookalikes.** `l`, `i`, `o`, `I`, `O`, `0` and `1` are missing from the list, so people can copy a password from paper.
- **`nextInt(LETTERS.length)`** gives a number from 0 up to, but not including, the length. These are exactly the positions of the array, and each is equally likely.
- **Two guards.** `readLength` is polite to people. `password` protects itself: `throw` stops the program with an exception if any other part of the code ever asks for a password of three characters. JV8 has more about `throw`.
- **`/** ... */`** is a comment that describes a method. Editors show it when you use the method.

How strong is it? Each character is one of 55. For 20 characters there are 55 to the power of 20 possibilities, a number with 35 digits. A program that tries a million million passwords every second would need far longer than the universe has existed.

## Check yourself, automatically

`runChecks` tries the program at its edges: the shortest, the longest, one too short, one too long. Run it after every change. It takes a second, and it never gets bored. In JV10 you'll use a real testing tool, but the idea is this one.

Try it: change `<` to `<=` in the loop of `password`, and run the checks.

## Practice

**1.** Write a method `max` that returns the largest value in an `int[]`. What should it do with an empty array?

:::hint
Start with the first value, and replace it whenever you find a larger one.
:::

:::solution
```java
int max(int[] values) {
    if (values.length == 0) {
        throw new IllegalArgumentException("no values");
    }
    int best = values[0];
    for (int v : values) {
        if (v > best) {
            best = v;
        }
    }
    return best;
}

void main() {
    IO.println(max(new int[] {3, 9, 4}));
    IO.println(max(new int[] {-3, -9, -4}));
}
```

```text
9
-3
```

Starting with `best = 0` would be wrong for the second array. And an empty array has no largest value, so the honest answer is to refuse.
:::

**2.** Make a six-digit code, like the ones you get by text message. `000042` is a valid code too.

:::solution
```java
void main() {
    var random = new java.security.SecureRandom();
    String code = "%06d".formatted(random.nextInt(1_000_000));
    if (code.length() != 6) {
        IO.println("wrong");
    }
}
```

Print `code` instead of checking it. There are only a million codes, so such a code also needs a limit on tries (JV3) and has to run out after a few minutes.
:::

**3.** Write a method that turns an array around, without changing the one it was given.

:::solution
```java
int[] reversed(int[] values) {
    int[] result = new int[values.length];
    for (int i = 0; i < values.length; i++) {
        result[values.length - 1 - i] = values[i];
    }
    return result;
}

void main() {
    int[] original = {1, 2, 3};
    IO.println(Arrays.toString(reversed(original)));
    IO.println(Arrays.toString(original));
}
```

```text
[3, 2, 1]
[1, 2, 3]
```
:::

## Quick reference

| Task | How |
|---|---|
| Method with a result | `int area(int w, int h) { return w * h; }` |
| Array with values | `int[] a = {1, 2, 3};` |
| Empty array of 10 | `new int[10]` |
| First, last | `a[0]`, `a[a.length - 1]` |
| Go through it | `for (int x : a) { }` |
| Real copy | `a.clone()` |
| Print it | `Arrays.toString(a)` |
| Number nobody can guess | `new SecureRandom().nextInt(n)` |
| Refuse a value | `throw new IllegalArgumentException("why")` |

## Self-check

**Q1.** An array has 10 values. Which is the last position?

:::answer
9. The positions go from 0 to `length - 1`.
:::

**Q2.** A method gets an array and sets its first value to 0. Does the caller notice?

:::answer
Yes. Both have the same array. If that isn't wanted, the method works on a copy.
:::

**Q3.** Why didn't the length of the password help against `Guess`?

:::answer
The whole password followed from the seed, and there were only 3.6 million possible seeds. The attacker tried those, not the passwords.
:::

## Checkpoint

You have a password generator that you can really use, and you know why most home-made ones are broken. Next: [classes](/tracks/java-foundations/jv05-classes), and a purse with a hole.
