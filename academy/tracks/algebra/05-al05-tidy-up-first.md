---
title: "AL5: Tidy up first"
group: "Unit 1: Solving equations"
summary: Solve equations with parentheses and several terms by making each side simple before you move anything.
---
## What you'll learn

- a plan that works for every equation with the letter on one side
- when dividing first is quicker than multiplying out
- how to find the line with the mistake

## The plan

1. **Multiply out** the parentheses.
2. **Collect like terms** on each side.
3. **Undo** the adding and subtracting, then the multiplying.
4. **Test** the answer in the first equation.

Steps 1 and 2 are from [AL2](/tracks/algebra/al02-like-terms-and-parentheses), and step 3 is from [AL4](/tracks/algebra/al04-two-steps). Nothing is new except putting them together.

```math
\begin{aligned}
3(x - 2) + 4x &= 22 && \text{multiply out} \\
3x - 6 + 4x &= 22 && \text{collect like terms} \\
7x - 6 &= 22 && \text{add 6 to both sides} \\
7x &= 28 && \text{divide both sides by 7} \\
x &= 4
\end{aligned}
```

Test: $`3 \cdot (4 - 2) + 4 \cdot 4 = 6 + 16 = 22`$.

> [!NOTE]
> Multiplying out and collecting terms change how **one** side is written, not its value, so you don't do them "to both sides". Only the steps that change the value have to be done to both.

## With a minus in front

This is where most mistakes happen. Write the line with all the signs before you collect anything:

```math
\begin{aligned}
8x - 2(3x - 5) &= 4 && \text{multiply out: } (-2) \cdot (-5) = 10 \\
8x - 6x + 10 &= 4 && \text{collect like terms} \\
2x + 10 &= 4 && \text{subtract 10 from both sides} \\
2x &= -6 && \text{divide both sides by 2} \\
x &= -3
\end{aligned}
```

Test: $`8 \cdot (-3) - 2 \cdot (3 \cdot (-3) - 5) = -24 - 2 \cdot (-14) = -24 + 28 = 4`$.

## The shortcut

When one side is **only** a number times parentheses, you can divide first:

```math
\begin{aligned}
5(x + 3) &= 40 && \text{divide both sides by 5} \\
x + 3 &= 8 && \text{subtract 3 from both sides} \\
x &= 5
\end{aligned}
```

It's quicker when the number divides evenly. For $`5(x + 3) = 41`$ multiply out as usual. And in $`5(x + 3) + 2 = 42`$, subtract the 2 first, because the side isn't only a product yet.

## Find the mistake

Here is someone's work. The answer fails the test, so one line is wrong. Which one?

```text
Line 1:   4(x - 3) - (x - 7) = 10
Line 2:   4x - 12 - x - 7 = 10
Line 3:   3x - 19 = 10
Line 4:   3x = 29
Line 5:   x = 29/3
```

:::answer Show the mistake
Line 2. The minus sign in front of $`(x - 7)`$ turns around both signs inside, so it should be $`+ 7`$. Put right:

```math
\begin{aligned}
4(x - 3) - (x - 7) &= 10 \\
4x - 12 - x + 7 &= 10 \\
3x - 5 &= 10 \\
3x &= 15 \\
x &= 5
\end{aligned}
```

Everything after line 2 was done correctly, but on the wrong equation.
:::

> [!TIP]
> To find the wrong line in your own work, put the right solution, or any number, into each line. Lines that say the same thing are true for the same number. The first line where that changes is the one to fix.

## Practice

Solve, and test each answer.

1. $`2x + 5x - 3 = 18`$
2. $`4(x + 1) = 24`$
3. $`3(2x - 1) + 5 = 20`$
4. $`9 - 2(x + 4) = 7`$
5. $`6x - (2x - 9) = 1`$
6. $`2(x - 3) + 3(x + 2) = 35`$
7. $`-3(4 - x) = 6`$
8. $`10 = 4(x - 2) - 2(x - 5)`$

:::solution Answers
1. $`x = 3`$. $`7x - 3 = 18`$
2. $`x = 5`$. Divide by 4 first: $`x + 1 = 6`$
3. $`x = 3`$. $`6x + 2 = 20`$
4. $`x = -3`$. $`9 - 2x - 8 = 7`$, so $`1 - 2x = 7`$
5. $`x = -2`$. $`4x + 9 = 1`$
6. $`x = 7`$. The -6 and the 6 cancel: $`5x = 35`$
7. $`x = 6`$. $`-12 + 3x = 6`$
8. $`x = 4`$. $`10 = 2x + 2`$
:::

## Self-check

> [!CHECK]
> - What are the four steps of the plan?
> - When may you divide before multiplying out?
> - Why don't you have to collect terms "on both sides"?

## Checkpoint

You can solve any equation with the letter on one side. Next: [AL6](/tracks/algebra/al06-letters-on-both-sides), where it's on both.
