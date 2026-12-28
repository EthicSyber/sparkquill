---
title: "DM5: Logic in wires"
group: "Unit 1: Logic and proofs"
summary: A wire with or without current is true or false, so a machine can calculate with logic.
---
## What you'll learn

- what gates do
- how to build a circuit for any table
- how a computer adds two numbers

## Gates

In a chip, a wire has a high voltage or a low one. Call it 1 or 0, true or false. A **gate** is a tiny switch with one or two wires going in and one coming out:

| $`a`$ | $`b`$ | AND: $`a \land b`$ | OR: $`a \lor b`$ | XOR: $`a \oplus b`$ | NAND: $`\neg(a \land b)`$ |
|---|---|---|---|---|---|
| T | T | T | T | F | F |
| T | F | F | T | T | T |
| F | T | F | T | T | T |
| F | F | F | F | F | T |

XOR is the exclusive or from [DM1](/tracks/discrete-math/dm01-and-or-not): one of them, but not both.

## From a table to a circuit

Three people vote, and the light should go on if at least two of them press their button. Which statement is that?

Look at the rows where the light is on. There are four. Describe each of them with "and", and join the descriptions with "or":

```math
(a \land b \land c) \lor (a \land b \land \neg c) \lor (a \land \neg b \land c) \lor (\neg a \land b \land c)
```

This recipe always works, for every table you can think of. The result is called the **disjunctive normal form**, or DNF. So "and", "or" and "not" are enough for everything.

But it's long, and every gate costs space and power. Compare the first two brackets. They differ only in $`c`$, so $`c`$ doesn't matter there, and $`a \land b`$ is enough. The same happens with the other pairs:

```math
(a \land b) \lor (a \land c) \lor (b \land c)
```

In words: some two of them agree. You could have guessed that, but for a table with ten letters you'd want a method. Look for rows that differ in one letter, and cross that letter out.

## A machine that adds

In binary, there are only the digits 0 and 1. Adding two digits has four cases:

| $`a`$ | $`b`$ | Sum | Carry | Digit |
|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 1 | 1 | 0 | 1 |
| 1 | 0 | 1 | 0 | 1 |
| 1 | 1 | 10 | 1 | 0 |

The carry is $`a \land b`$. The digit is $`a \oplus b`$. Two gates, and your circuit can add. It's called a **half adder**.

In the middle of a long number, there's also the carry $`c`$ from the place before. So you have to add three digits. The new digit is $`a \oplus b \oplus c`$: it's 1 if an odd number of them is 1. And the new carry is 1 if at least two of them are 1. That's the voting machine!

Put 64 of these **full adders** in a row, and you can add numbers with 64 digits. This is really how your phone does it.

```graph
alt: Sliders for the digits a, b and the carry c. Three bars show the digit, the carry and the whole sum.
title: One place of an adder
x: 0..4
y: 0..4
xstep: 1
ystep: 1
slider a = 1 (0..1 step 1)
slider b = 1 (0..1 step 1)
slider c = 0 (0..1 step 1)
polygon (0.6, 0) (1.4, 0) (1.4, 2*floor((a + b + c)/2)) (0.6, 2*floor((a + b + c)/2)) "carry"
polygon (2.6, 0) (3.4, 0) (3.4, a + b + c - 2*floor((a + b + c)/2)) (2.6, a + b + c - 2*floor((a + b + c)/2)) "digit"
show "carry" = floor((a + b + c)/2)
show "digit" = a + b + c - 2*floor((a + b + c)/2)
```

A carry counts double, so its bar is twice as high.

## One gate for everything

NAND alone can do it all. Connect both wires of a NAND with the same input, and you have "not":

```math
\neg(a \land a) \equiv \neg a
```

And once you have "not", you get "and" and "or", too:

```math
\neg(\neg(a \land b)) \equiv a \land b
```

```math
\neg(\neg a \land \neg b) \equiv a \lor b
```

So a factory needs only one kind of gate. The computer of the first flights to the moon was built from thousands of copies of a single gate, NOR, which works just as well.

> [!PITFALL]
> The normal form is always right, but it's rarely the shortest one. Merge rows before you build anything.

> [!TIP]
> `dnf(a <-> b)` ([try it](/math#dnf%28a%20%3C-%3E%20b%29)) reads a statement off its table, and `minimize(a and b and c or a and b and not c or a and not b and c or not a and b and c)` ([try it](/math#minimize%28a%20and%20b%20and%20c%20or%20a%20and%20b%20and%20not%20c%20or%20a%20and%20not%20b%20and%20c%20or%20not%20a%20and%20b%20and%20c%29)) makes it as short as possible.

## Practice

What comes out for $`a = 1`$ and $`b = 0`$?

1. $`a \land b`$
2. $`a \oplus b`$
3. $`\neg(a \land b)`$

A light has two switches, and it's on if both are in the same position.

4. In how many rows is it on?
5. What's its DNF?

Merge the rows.

6. $`(a \land b) \lor (\neg a \land b)`$
7. $`(a \land b \land c) \lor (a \land \neg b \land c)`$

And for the adder:

8. All three digits are 1. What are the carry and the digit?
9. What's $`1011 + 0110`$ in binary?

:::solution Answers
1. $`0`$
2. $`1`$
3. $`1`$
4. $`2`$
5. $`(a \land b) \lor (\neg a \land \neg b)`$
6. $`b`$
7. $`a \land c`$
8. Both are 1, because three is 11 in binary.
9. $`10001`$. That's 11 + 6 = 17.
:::

## Self-check

> [!CHECK]
> - How do you get a statement from a table?
> - Which two gates add two digits?
> - Why can you leave out a letter if two rows differ only in it?

## Checkpoint

So far, every letter stood for one fact. But math talks about all the numbers at once. For that, you need two new words: [DM6](/tracks/discrete-math/dm06-for-all-there-is).
