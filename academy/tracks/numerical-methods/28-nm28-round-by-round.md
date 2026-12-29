---
title: "NM28: Round by round"
group: "Unit 2: Solving equations step by step"
summary: Solve a huge system without elimination: guess all the unknowns, and make each one better.
---
## What you'll learn

- how to solve a linear system by guessing
- the difference between Jacobi and Gauss-Seidel
- when you can be sure that it works

## Each row knows its own unknown

```math
\begin{aligned} 4x + y &= 9 \\ x + 3y &= 5 \end{aligned}
```

Solve the first row for $`x`$ and the second one for $`y`$:

```math
x = \frac{9 - y}{4} \qquad y = \frac{5 - x}{3}
```

That's not a solution yet, because $`x`$ needs $`y`$ and $`y`$ needs $`x`$. But it's a fixed-point iteration, with two numbers instead of one. Start with zeros, put them in, and take what comes out:

| Round | $`x`$ | $`y`$ |
|---|---|---|
| 0 | $`0`$ | $`0`$ |
| 1 | $`2.25`$ | $`1.6667`$ |
| 2 | $`1.8333`$ | $`0.9167`$ |
| 3 | $`2.0208`$ | $`1.0556`$ |
| 4 | $`1.9861`$ | $`0.9931`$ |

It settles at $`x = 2`$ and $`y = 1`$. This is **Jacobi's method**.

## Use it at once

In round 1, you already know the new $`x = 2.25`$ when you work out $`y`$. Why use the old 0? Take the new one:

| Round | $`x`$ | $`y`$ |
|---|---|---|
| 1 | $`2.25`$ | $`0.9167`$ |
| 2 | $`2.0208`$ | $`0.9931`$ |
| 3 | $`2.0017`$ | $`0.9994`$ |

That's the **Gauss-Seidel method**. Here, one of its rounds is worth two rounds of Jacobi. You don't even have to store the old numbers.

But Jacobi has an advantage, too. All the new numbers depend only on old ones, so a thousand processors can work on them at the same time.

## When does it work?

It doesn't always settle. If you swap the two equations and solve the first one for $`x`$, you get $`x = 5 - 3y`$ and $`y = 9 - 4x`$. The factors 3 and 4 make every error larger, and the numbers run away.

There's a simple test. Look at each row: is the number on the diagonal larger than all the others in its row together?

> **If in every row the diagonal is larger in size than the sum of the sizes of all the others, both methods settle, wherever you start.**

Such a matrix is called **diagonally dominant**. If the test fails, the methods may still work. You just don't have a promise.

## The hot end of the rod

Where do such systems come from? Heat one end of a metal rod to 100 degrees and keep the other end at 0. Mark three points in between. After a while, each point has the mean temperature of its two neighbors:

```math
a = \frac{0 + b}{2} \qquad b = \frac{a + c}{2} \qquad c = \frac{b + 100}{2}
```

That's already the form that you need. Go round and round, and the numbers settle at 25, 50 and 75. In each row, there are only three numbers that aren't 0, even if there are a million points. Elimination would fill the whole table with numbers. Here, a round costs only a few steps for each point.

That's how heat, air and stress in a bridge are calculated.

> [!PITFALL]
> The order of the equations matters. Before you start, sort them so that the largest number of each row is on the diagonal.

> [!TIP]
> `jacobi([[4, 1], [1, 3]], [9, 5])` ([try it](/math#jacobi%28%5B%5B4%2C%201%5D%2C%20%5B1%2C%203%5D%5D%2C%20%5B9%2C%205%5D%29)) and `seidel([[4, 1], [1, 3]], [9, 5])` ([try it](/math#seidel%28%5B%5B4%2C%201%5D%2C%20%5B1%2C%203%5D%5D%2C%20%5B9%2C%205%5D%29)) show every round, and `dominant([[4, 1], [1, 3]])` ([try it](/math#dominant%28%5B%5B4%2C%201%5D%2C%20%5B1%2C%203%5D%5D%29)) does the test.

## Practice

The system is $`5x + y = 12`$ and $`x + 4y = 10`$. Start with zeros.

1. Jacobi, round 1: what's $`x`$?
2. Jacobi, round 1: what's $`y`$?
3. Jacobi, round 2: what's $`x`$?
4. Gauss-Seidel, round 1: what's $`y`$?
5. What's the exact solution? Give the pair.

And now:

6. Is the matrix with the rows 5, 2, 1 and 1, 4, 2 and 2, 2, 5 diagonally dominant?
7. Is the matrix with the rows 3, 3 and 1, 2 diagonally dominant?
8. On the rod, all three points start at 0. What's $`c`$ after one round of Jacobi?
9. And after three rounds?

:::solution Answers
1. $`2.4`$. $`\frac{12 - 0}{5}`$
2. $`2.5`$. $`\frac{10 - 0}{4}`$
3. $`1.9`$. $`\frac{12 - 2.5}{5}`$
4. $`1.9`$. $`\frac{10 - 2.4}{4}`$
5. $`(2, 2)`$. $`5 \cdot 2 + 2 = 12`$ and $`2 + 4 \cdot 2 = 10`$
6. Yes. $`5 > 3`$, $`4 > 3`$ and $`5 > 4`$
7. No. In the first row, 3 isn't larger than 3.
8. $`50`$. $`\frac{0 + 100}{2}`$
9. $`62.5`$. After round 2, $`b = 25`$, so it's $`\frac{25 + 100}{2}`$.
:::

## Self-check

> [!CHECK]
> - How do you turn a linear system into a fixed-point iteration?
> - What does Gauss-Seidel do differently?
> - What does "diagonally dominant" promise?

## Checkpoint

Linear systems can be solved by going round and round. But what if the equations aren't linear, like a circle and a hyperbola? Then Newton comes back, with a tangent for each of them. [NM29](/tracks/numerical-methods/nm29-newton-for-two).
