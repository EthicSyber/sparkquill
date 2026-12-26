---
title: "AL62: How many solutions?"
group: "Unit 7: Quadratic equations"
summary: One small number tells you how many solutions there are, before you solve anything.
---
## What you'll learn

- what the discriminant is
- how it counts the solutions
- how to find a number that gives exactly one solution

## The part under the root

In the formula, the part under the root decides everything. It has a name, the **discriminant**:

```math
b^2 - 4ac
```

| $`b^2 - 4ac`$ | The root | Solutions |
|---|---|---|
| positive | a number, added once and taken away once | two |
| 0 | 0, so $`\pm`$ changes nothing | one |
| negative | no real number | none |

You can see all three in one picture. These curves have the same shape, and only the last number is different:

```graph
alt: Three equal parabolas above each other. The lowest one, x^2 - 4x + 3, crosses the x-axis at 1 and at 3. The middle one, x^2 - 4x + 4, touches it at 2. The highest one, x^2 - 4x + 5, stays above it.
title: Two zeros, one zero, no zeros
x: -1..5
y: -2..6
xstep: 1
ystep: 1
y = x^2 - 4x + 3
y = x^2 - 4x + 4
y = x^2 - 4x + 5
```

- $`x^2 - 4x + 3`$: $`(-4)^2 - 4 \cdot 1 \cdot 3 = 4`$, so two zeros.
- $`x^2 - 4x + 4`$: $`(-4)^2 - 4 \cdot 1 \cdot 4 = 0`$, so one.
- $`x^2 - 4x + 5`$: $`(-4)^2 - 4 \cdot 1 \cdot 5 = -4`$, so none.

> [!NOTE]
> "None" means: no **real** number, no point on the number line. In algebra 2 you'll meet the complex numbers, where these equations have solutions too.

## Can it be factored?

If the discriminant is a **square number**, the root comes out even, and the solutions are fractions or whole numbers. Then the polynomial can be factored. If it isn't, you can stop looking for pairs.

- $`6x^2 + x - 12`$: $`1^2 - 4 \cdot 6 \cdot (-12) = 289`$, and that's $`17^2`$. It can be factored: $`(3x - 4)(2x + 3)`$.
- $`x^2 + 6x + 4`$: $`6^2 - 4 \cdot 1 \cdot 4 = 20`$. That isn't a square number, so no pair exists.

## Turn the question around

For which $`c`$ does $`x^2 - 6x + c = 0`$ have exactly one solution? The discriminant has to be 0:

```math
\begin{aligned}
36 - 4c &= 0 && \text{add } 4c \\
36 &= 4c && \text{divide by 4} \\
c &= 9
\end{aligned}
```

You know that number: it's the one that completes the square, $`(x - 3)^2`$. For a smaller $`c`$ the curve lies lower and there are two solutions, for a larger one there are none.

> [!PITFALL]
> $`c`$ takes its sign along. In $`x^2 + 3x - 5`$ the discriminant is $`9 + 20 = 29`$, not $`9 - 20`$. If $`a`$ and $`c`$ have different signs, it's always positive, so there are always two solutions.

## Practice

1. What is the discriminant of $`x^2 - 7x + 5`$?
2. How many solutions does $`x^2 + 3x + 1 = 0`$ have?
3. How many solutions does $`x^2 - 10x + 25 = 0`$ have?
4. How many solutions does $`2x^2 + x + 1 = 0`$ have?
5. How many solutions does $`-x^2 + 4x - 5 = 0`$ have?
6. How many solutions does $`3x^2 = x + 2`$ have?
7. Can $`8x^2 + 2x - 15`$ be factored with whole numbers?
8. For which $`c`$ does $`x^2 + 8x + c = 0`$ have exactly one solution?
9. For which $`k`$ does $`x^2 + kx + 9 = 0`$ have exactly one solution?

:::solution Answers
1. $`29`$
2. Two. The discriminant is $`5`$.
3. One. It's $`0`$.
4. None. It's $`-7`$.
5. None. It's $`-4`$.
6. Two. $`3x^2 - x - 2 = 0`$ has the discriminant $`25`$.
7. Yes. It's $`484`$, and that's $`22^2`$. The factors are $`(4x - 5)(2x + 3)`$.
8. $`c = 16`$
9. $`k = 6 \text{ or } k = -6`$, from $`k^2 - 36 = 0`$.
:::

## Self-check

> [!CHECK]
> - What does the graph do when the discriminant is 0?
> - What does a discriminant of 49 tell you?
> - Why does $`x^2 + 100x - 1 = 0`$ surely have two solutions?

## Checkpoint

You have four ways now. Which one is the quickest? [AL63](/tracks/algebra/al63-choose-your-way) helps you choose.
