---
title: "JV1: Numbers that don't lie"
group: "Part 1: First programs"
summary: Variables, whole numbers, decimals and money, turning typed text into numbers, and an order that makes a shop pay its customer.
decks: [java]
---
## What you'll build

`checkout`, a small till that works out an order and refuses one that makes no sense:

```text
$ java Checkout.java
How many mugs? 3
Total: 59.97
of which tax: 11.99
```

```text
$ java Checkout.java
How many mugs? 2000000
Please order between 1 and 100 mugs.
```

## What you'll learn

- Variables, `final` and `var`
- The number types, and how big each one gets
- Division, remainders and why money isn't a `double`
- Turning text into a number
- **Secure habit 2:** check the range before you calculate

## Variables

A variable has a **type**, a **name** and a **value**:

```java
int mugs = 3;
mugs = mugs + 1;
IO.println(mugs);
```

```text
4
```

`int` says "a whole number". The type never changes, and the compiler holds you to it:

```java
// does not compile
void main() {
    int mugs = 3;
    mugs = "four";
}
```

```text
Main.java:4: error: incompatible types: String cannot be converted to int
    mugs = "four";
           ^
1 error
```

Two words you'll see in front of variables:

- `final int max = 100;` can't be changed after this line. Use it for rules and limits. Nobody, including you in half a year, can change a `final` by accident.
- `var mugs = 3;` lets the compiler work out the type from the value. It's still an `int`, forever.

## The types you need first

| Type | Holds | Example |
|---|---|---|
| `int` | whole numbers from about -2.1 to 2.1 billion | `42` |
| `long` | whole numbers up to about 9.2 quintillion | `9_000_000_000L` |
| `double` | numbers with a decimal point, about 15 digits exact | `3.14` |
| `boolean` | `true` or `false` | `true` |
| `char` | one character (more in JV2) | `'A'` |
| `String` | text | `"mug"` |

The `_` in `9_000_000_000L` is only there for your eyes. The `L` says "this is a `long`".

## Calculate

```java
IO.println(7 + 2 * 3);
IO.println((7 + 2) * 3);
IO.println(7 / 2);
IO.println(7 % 2);
IO.println(7 / 2.0);
```

```text
13
27
3
1
3.5
```

The third line surprises everybody once: two whole numbers give a **whole** number, and the rest is dropped. `%` gives you that rest. As soon as one side is a `double`, you get decimals.

Dividing and taking the rest belong together. This is how you turn 135 minutes into hours and minutes:

```java
int minutes = 135;
IO.println(minutes / 60 + " h " + minutes % 60 + " min");
```

```text
2 h 15 min
```

## Money is not a double

```java
IO.println(0.1 + 0.2);
IO.println(1.10 * 3);
```

```text
0.30000000000000004
3.3000000000000003
```

A `double` stores fractions in halves, quarters, eighths and so on. One tenth doesn't fit into those exactly, just as one third doesn't fit into decimals. For the length of a road that's fine. For money it isn't, because a tiny error, repeated a million times, is an amount somebody notices or somebody steals.

So count money in its **smallest unit**, as a whole number: 1,999 cents instead of 19.99. Only add the point when you show it:

```java
long cents = 1_905;
IO.println("%d.%02d".formatted(cents / 100, cents % 100));
```

```text
19.05
```

In `formatted`, `%d` is a place for a whole number, and `%02d` one that is filled up to two digits with a zero. Without the `02` you'd get `19.5`.

> [!NOTE]
> When you need real decimals with exact digits, such as interest rates, Java has `BigDecimal`. Make one from text, `new BigDecimal("0.1")`, never from a `double`.

## From text to number

`IO.readln` always hands you text. `Integer.parseInt` turns it into an `int`:

```java
String typed = "3";
int mugs = Integer.parseInt(typed);
IO.println(mugs + 1);
```

```text
4
```

If the text isn't a number, `parseInt` refuses:

```java
void main() {
    int mugs = Integer.parseInt("three");
}
```

```text
Exception in thread "main" java.lang.NumberFormatException: For input string: "three"
	at java.base/java.lang.NumberFormatException.forInputString(NumberFormatException.java:67)
	at java.base/java.lang.Integer.parseInt(Integer.java:565)
	at java.base/java.lang.Integer.parseInt(Integer.java:662)
	at Main.main(Main.java:2)
```

For now, letting the program stop here is right. It's rude, but safe: it never guesses. In JV3 you'll ask again instead.

## Break it: the shop that pays you

Here is a first try at the till. Save it as `Naive.java`:

```java
void main() {
    int price = 1_999; // cents
    int quantity = Integer.parseInt(IO.readln("How many mugs? "));
    int total = price * quantity;
    IO.println("Please pay " + total + " cents.");
}
```

Three mugs work. Now order like an attacker:

```text
$ java Naive.java
How many mugs? 2000000
Please pay -296967296 cents.
```

The shop owes **you** almost three million. Nothing crashed, and no message appeared.

What happened? 1,999 × 2,000,000 is 3,998,000,000, and an `int` ends at 2,147,483,647. A number that goes over the end starts again at the lowest negative one, like a mileage counter that rolls over. This is called **integer overflow**. Real shops, games and banks have lost money to it, and it needs no special tools: only a big number in an ordinary field.

A bigger type alone is not the cure. A `long` overflows too, only later. You need two things.

**1. Make overflow loud.** `Math.multiplyExact` and `Math.addExact` calculate the same, but stop with an exception when the result doesn't fit:

```java
void main() {
    int total = Math.multiplyExact(1_999, 2_000_000);
}
```

```text
Exception in thread "main" java.lang.ArithmeticException: integer overflow
	at java.base/java.lang.Math.multiplyExact(Math.java:996)
	at Main.main(Main.java:2)
```

**2. Refuse numbers that make no sense.** Nobody orders two million mugs, and nobody orders minus five. (What would the naive till do with `-5`? Try it.) That's a rule of the shop, so write it down as code.

## Secure habit 2: check the range before you calculate

> [!TIP]
> Every number from outside has a smallest and a largest value that make sense. Check both, at the moment it comes in, before you use it for anything.

People remember the largest and forget the smallest. A negative amount in a transfer takes money out of the other person's account.

## Build checkout

An `if` runs a block only when its condition is true. `||` means "or", and `return` leaves `main`, so the program ends there:

```java
void main() {
    final long price = 1_999;       // cents
    final int maxQuantity = 100;    // a rule of the shop

    int quantity = Integer.parseInt(IO.readln("How many mugs? "));
    if (quantity < 1 || quantity > maxQuantity) {
        IO.println("Please order between 1 and " + maxQuantity + " mugs.");
        return;
    }

    long total = Math.multiplyExact(price, quantity);
    long tax = total * 25 / 125;    // the 25% tax that is inside the price
    IO.println("Total: %d.%02d".formatted(total / 100, total % 100));
    IO.println("of which tax: %d.%02d".formatted(tax / 100, tax % 100));
}
```

Go through it with the habit in mind:

1. `parseInt` refuses everything that isn't a whole number an `int` can hold.
2. The `if` refuses what the shop doesn't allow. It says what *is* allowed, so an honest customer can fix the mistake.
3. Only then does it calculate. With at most 100 mugs, the total can't overflow. `multiplyExact` stays anyway: if someone changes the limit or the price next year, a mistake will be loud.

The tax line multiplies first and divides last. `total / 125 * 25` would drop the rest too early and be wrong by up to 24 cents.

Try the edges, not only the middle. Mistakes live there: `1`, `100`, `0`, `101`, `-5`, `three`, and `99999999999`.

```text
$ java Checkout.java
How many mugs? 101
Please order between 1 and 100 mugs.
```

```text
$ java Checkout.java
How many mugs? -5
Please order between 1 and 100 mugs.
```

## Practice

**1.** Split a bill of 10,000 cents between 3 people. Nobody may lose a cent: print what each person pays, and how many cents are left over.

:::hint
`/` gives the share, `%` gives what's left.
:::

:::solution
```java
long bill = 10_000;
int people = 3;
IO.println("Each pays " + bill / people + " cents");
IO.println("Left over: " + bill % people + " cent(s)");
```

```text
Each pays 3333 cents
Left over: 1 cent(s)
```

What if `people` comes from outside? Then `0` gives `/ by zero`, so its range starts at 1.
:::

**2.** What does this print, and why is it dangerous? Guess, then run it.

```java
long big = 3_000_000_000L;
int small = (int) big;
IO.println(small);
```

:::answer
```java
long big = 3_000_000_000L;
int small = (int) big;
IO.println(small);
```

```text
-1294967296
```

`(int)` is a **cast**: you order the compiler to squeeze the value into an `int`, and it cuts off what doesn't fit without a word. Use `Math.toIntExact(big)`, which stops with an exception instead.
:::

**3.** Add shipping to `checkout`: 495 cents, free from 5,000 cents on.

:::solution
Add this after the line that works out `total`, and print `total + shipping`:

```java
long total = 3_998;
long shipping = 495;
if (total >= 5_000) {
    shipping = 0;
}
IO.println(Math.addExact(total, shipping));
```

```text
4493
```
:::

## Quick reference

| Task | How |
|---|---|
| Whole number, big whole number | `int`, `long` with an `L` at the end |
| Text to number | `Integer.parseInt(s)`, `Long.parseLong(s)` |
| Rest of a division | `a % b` |
| Loud arithmetic | `Math.addExact`, `Math.multiplyExact`, `Math.toIntExact` |
| Two digits | `"%02d".formatted(n)` |
| Biggest `int` | `Integer.MAX_VALUE` |
| Never changes | `final` |

## Self-check

**Q1.** What is `9 / 10` in Java, and how do you get 0.9?

:::answer
`0`, because both are whole numbers. `9 / 10.0` gives 0.9.
:::

**Q2.** A program uses `long` everywhere. Does it still have to check ranges?

:::answer
Yes. A `long` overflows too, and a negative or absurd number is wrong even if it fits.
:::

**Q3.** Why do `if` and `multiplyExact` both stay in `checkout`?

:::answer
They catch different mistakes. The `if` refuses input that breaks the shop's rules. `multiplyExact` catches the programmer who changes a price or limit later so that the total no longer fits.
:::

## Checkpoint

Your till can't be talked into paying out. Next: [text you can trust](/tracks/java-foundations/jv02-text), where a user name writes its own line into your log.
