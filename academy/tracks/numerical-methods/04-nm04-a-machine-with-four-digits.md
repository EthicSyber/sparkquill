---
title: "NM4: A machine with four digits"
group: "Unit 1: Rounding and errors"
summary: Build a tiny computer that keeps four digits, and watch it work.
---
## What you'll learn

- how a computer moves the point so that no digit is wasted
- what mantissa and exponent mean
- how to calculate like a machine that keeps only a few digits

## Where to put the point?

Suppose a machine has room for four digits. Where should the point be? If it's always in the middle, as in 12.34, then 0.0012 becomes 0.00, and 5000 doesn't fit at all.

Better: keep the four digits that count, and write down separately where the point belongs. You know this from [NM2](/tracks/numerical-methods/nm02-digits-that-count):

```math
0.0012 = 1.200 \cdot 10^{-3} \qquad 5000 = 5.000 \cdot 10^{3}
```

> **A floating-point number is made of a sign, a few digits and an exponent. The point floats to the place where it's needed.**

The digits are called the **mantissa**. The exponent says how far to move the point.

## Our machine

From now on, we'll often use a toy machine. It has two rules:

1. It keeps **4 significant digits** of every number.
2. It rounds after **every** step, not only at the end.

Let it calculate $`\frac{1}{3} + 25.68`$. First, the machine divides: $`0.3333`$. Then it adds and rounds:

```math
25.68 + 0.3333 = 26.0133 \to 26.01
```

The arrow means "rounded to". Most digits of the third are lost. They're too small to matter next to 25.68.

## Large and small

Now $`5000 + 0.4`$. The exact sum is 5000.4, but that has five digits. So the machine says 5000. As far as it can tell, adding 0.4 to 5000 does **nothing**.

In a product, the sizes don't matter that much: $`5000 \cdot 0.4 = 2000`$ is exact, and $`1.234 \cdot 5.678 = 7.006652 \to 7.007`$ is off by only 0.005%.

> **When you multiply, you lose a little. When you add, a small number can get lost completely.**

## All its numbers

There are only finitely many of them. To see them all, take an even smaller machine that works in base 2 and keeps three digits, with an exponent from 0 to 2, and 8 as the last number. Here's everything it knows from 1 on:

```graph
alt: A number line from 0 to 8.5. The numbers 1, 1.25, 1.5 and 1.75 are close together, 2, 2.5, 3 and 3.5 are twice as far apart, and 4, 5, 6, 7 and 8 again twice as far.
title: All numbers of a tiny machine
x: -0.3..8.6
y: -1.2..1.2
grid: none
segment (0, 0) (8.5, 0)
point (1, 0)
point (1.25, 0)
point (1.5, 0)
point (1.75, 0)
point (2, 0)
point (2.5, 0)
point (3, 0)
point (3.5, 0)
point (4, 0)
point (5, 0)
point (6, 0)
point (7, 0)
point (8, 0)
text (1, -0.55) "1"
text (2, -0.55) "2"
text (4, -0.55) "4"
text (8, -0.55) "8"
```

Between 1 and 2, there are as many numbers as between 2 and 4, and as many as between 4 and 8. Close to zero, the machine sees sharply. Far away, it's coarse.

> [!PITFALL]
> "Four digits" doesn't mean "four places after the point". 0.00001234 is a fine number for our machine, and it's exact. 1.2345 isn't.

> [!TIP]
> `fewdigits(1/3 + 25.68, 4)` ([try it](/math#fewdigits%281%2F3%20%2B%2025.68%2C%204%29)) works like our machine: it rounds after every step and compares the result with the true value.

## Practice

The machine keeps 4 significant digits, and it rounds after every step. What does it say?

1. $`\frac{2}{3}`$
2. $`1234 + 5.67`$
3. $`20000 + 3`$
4. $`3.1416`$, just stored
5. $`0.001 \cdot 0.001`$
6. $`99.99 + 0.02`$
7. $`\frac{1}{3} \cdot 3`$
8. $`(\frac{1}{7} + 100) - 100`$
9. In the drawing above, how many numbers are there from 1 to 8, with both ends?

:::solution Answers
1. $`0.6667`$. The last 6 is rounded up.
2. $`1240`$. $`1239.67`$ has six digits.
3. $`20000`$. The 3 gets lost.
4. $`3.142`$. Just storing a number can round it, too.
5. $`0.000001`$. One digit that counts, and an exponent of $`-6`$
6. $`100`$. $`100.01`$ has five digits.
7. $`0.9999`$. $`0.3333 \cdot 3`$
8. $`0.1`$. $`100.1429 \to 100.1`$, and then only one good digit is left.
9. $`13`$. Four, four, four and the 8 at the end
:::

## Self-check

> [!CHECK]
> - What's the point of a floating point?
> - What can happen to a small number in a sum?
> - Why does problem 8 end so badly?

## Checkpoint

Your toy machine and a real computer work in the same way. A real one just has more digits, and they're in base 2. [NM5](/tracks/numerical-methods/nm05-sixty-four-bits).
