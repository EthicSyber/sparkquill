---
title: "NM27: Swap before you divide"
group: "Unit 2: Solving equations step by step"
summary: Elimination can fail with harmless numbers. One swap of two rows saves it.
---
## What you'll learn

- how rounding can ruin a linear system
- what a pivot is, and why it should be large
- how much work elimination is

## Two harmless equations

You know elimination from [LA22](/tracks/linear-algebra/la22-row-moves-are-machines) and from the first linear systems that you solved. Here's a small one:

```math
\begin{aligned} 0.0001x + y &= 1 \\ x + y &= 2 \end{aligned}
```

The solution is nearly $`x = 1`$ and $`y = 1`$. More exactly, it's 1.0001 and 0.9999. Give it to a machine that keeps **3 digits**, and do what you always do: get rid of $`x`$ in the second row. For that, take away 10000 times the first one.

```math
\begin{aligned} (1 - 10000) y &= 2 - 10000 \\ -9999y &= -9998 \end{aligned}
```

With 3 digits, both numbers become $`-10000`$. So the machine says $`y = 1`$. That's fine. Now back into the first row: $`0.0001x + 1 = 1`$, so $`x = 0`$.

That's completely wrong. And every single step was right to 3 digits.

## What went wrong

The machine divided by 0.0001. That made the factor huge: 10000. The numbers 1 and 2 of the second row were added to something in the ten thousands, and they fell off at the end. The second row was **wiped out**, and with it, everything that it knew about $`x`$.

Swap the rows first:

```math
\begin{aligned} x + y &= 2 \\ 0.0001x + y &= 1 \end{aligned}
```

Now the factor is only 0.0001. Take it away: $`(1 - 0.0001) y = 1 - 0.0002`$. With 3 digits, that's $`y = 1`$. Back into the first row: $`x = 2 - 1 = 1`$. Now both are right.

## The rule

The number that you divide by is called the **pivot**.

> **In each column, look for the entry with the largest size, and swap its row to the top. Then every factor is between $`-1`$ and 1.**

This is called **partial pivoting**. It costs almost nothing, and every good program does it. If it finds nothing but zeros in a column, it knows that the system has no single solution.

In exact arithmetic, you only have to swap if the pivot is 0. With rounding, "almost 0" is just as dangerous.

## How much work is it?

For $`n`$ equations, elimination takes about $`\frac{n^3}{3}`$ multiplications:

| Equations | Multiplications |
|---|---|
| 10 | about 330 |
| 100 | about 330 thousand |
| 1000 | about 330 million |
| 10000 | about 330 billion |

Ten times as many equations are a thousand times as much work. If you have to solve the same system for many right sides, you save the factors and use them again. That's the LU decomposition from [LA23](/tracks/linear-algebra/la23-take-it-apart). Each new right side costs only about $`n^2`$.

> [!PITFALL]
> Pivoting repairs a bad **method**, but not a touchy **question**. If two rows are almost the same, a tiny change of a number changes the solution a lot, whatever you do.

> [!TIP]
> `fewdigits((2 - 10000)/(1 - 10000), 3)` ([try it](/math#fewdigits%28%282%20-%2010000%29%2F%281%20-%2010000%29%2C%203%29)) shows how the 3 digits wipe out the second row, and `gauss(0.0001x + y = 1, x + y = 2)` ([try it](/math#gauss%280.0001x%20%2B%20y%20%3D%201%2C%20x%20%2B%20y%20%3D%202%29)) solves the system exactly.

## Practice

1. The first column is 0.5, $`-8`$, 3. Which of these numbers becomes the pivot?
2. You take the pivot from problem 1. What's the factor for the row with 3? Give a fraction with its sign.
3. A machine keeps 3 digits. What's $`2 - 10000`$ for it?
4. What's the largest size that a factor can have with partial pivoting?
5. For $`n = 30`$, about how many multiplications are $`\frac{n^3}{3}`$?
6. A system with 1000 equations takes 2 seconds. How many seconds does one with 2000 take?
7. $`0.001x + y = 1`$ and $`x + y = 3`$, exactly: what's the factor for the second row, without a swap?
8. In problem 7, a machine with 2 digits doesn't swap. It gets $`y = 1`$. What does it get for $`x`$ from the first row?
9. In the same problem, it swaps. It gets $`y = 1`$ again. What does it get for $`x`$ from $`x + y = 3`$?

:::solution Answers
1. $`-8`$. Its size is the largest. The sign doesn't matter.
2. $`-\frac{3}{8}`$. $`\frac{3}{-8}`$
3. $`-10000`$. $`-9998`$ has four digits.
4. $`1`$. You divide by the number with the largest size.
5. $`9000`$. $`\frac{27000}{3}`$
6. $`16`$. Twice as many equations are $`2^3 = 8`$ times as much work.
7. $`1000`$. $`\frac{1}{0.001}`$
8. $`0`$. $`0.001x = 1 - 1`$
9. $`2`$. $`3 - 1`$, and the true value is close to 2.002.
:::

## Self-check

> [!CHECK]
> - Why is a small pivot dangerous?
> - What does partial pivoting do?
> - What happens to the work if you double the number of equations?

## Checkpoint

A thousand equations are no problem. But a model of the air around a wing has a hundred million. Then $`n^3`$ is hopeless, and guessing comes back. [NM28](/tracks/numerical-methods/nm28-round-by-round).
