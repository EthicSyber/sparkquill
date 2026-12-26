---
title: "AT3: What can come out"
group: "Unit 1: Functions"
summary: The range is every result a function can give. A graph shows it: look at its heights.
---
## What you'll learn

- what the range of a function is
- how to find it for parabolas, roots and absolute values
- how to prove that a number never comes out

## All the results

Whatever you put into $`f(x) = x^2`$, a negative number never comes out. But 0 does, and 9, and $`\frac{1}{2}`$, and every other number from 0 up.

> **The range of a function is the set of all numbers that can come out.**

The domain lives on the x-axis, and the range on the y-axis. So the range is written with $`y`$: here, it's $`y \ge 0`$.

On a graph, press the whole curve flat against the y-axis. The part it covers is the range.

```graph
alt: The parabola y = x² - 2x - 3 with its lowest point at (1, -4). The y-axis is thick from -4 upward.
title: f(x) = x² - 2x - 3
x: -4..6
y: -6..8
xstep: 1
ystep: 2
y = x^2 - 2x - 3
point (1, -4) "lowest point"
dashed segment (1, -4) (0, -4)
vector (0, -4) (0, 8)
```

## A parabola: ask the vertex

The vertex of $`f(x) = x^2 - 2x - 3`$ lies at $`x = 1`$, and $`f(1) = -4`$. The parabola opens upward, so nothing lies lower, and everything above it comes out. The range is $`y \ge -4`$.

Completing the square shows the same, as in [AL64](/tracks/algebra/al64-the-parabola):

```math
x^2 - 2x - 3 = (x - 1)^2 - 4
```

A square is never negative, so the result is never less than -4.

If the parabola opens downward, the vertex is the **highest** point. The range of $`-(x - 3)^2 + 7`$ is $`y \le 7`$.

## Roots and absolute values

They work the same way: ask how small the part can get, then follow the rest of the rule.

- $`\sqrt{x - 2} + 5`$: a root is 0 or more, so the range is $`y \ge 5`$.
- $`3 - |x|`$: an absolute value is 0 or more, and it's **subtracted**. So the range is $`y \le 3`$.
- $`2x + 7`$: a slanted line reaches every height, so the range is all real numbers.

> [!PITFALL]
> Don't put the ends of the domain in and stop there. For $`x^2`$ from -2 to 3, the ends give 4 and 9. But 0 comes out too, at $`x = 0`$. So the range is $`0 \le y \le 9`$. Always look at the vertex as well.

## Can this number come out?

*Is 1 in the range of $`f(x) = \dfrac{x + 3}{x - 2}`$?* Say it's possible, and try to find the $`x`$:

```math
\begin{aligned}
\frac{x + 3}{x - 2} &= 1 && \text{multiply by } x - 2 \\
x + 3 &= x - 2 && \text{subtract } x \\
3 &= -2
\end{aligned}
```

There's no such $`x`$, so 1 never comes out. And 2? Then $`x + 3 = 2x - 4`$, so $`x = 7`$. Yes, 2 is in the range.

> **A number is in the range exactly when $`f(x) =`$ that number has a solution.**

## Practice

1. What's the range of $`f(x) = x^2 + 6`$?
2. What's the range of $`f(x) = -x^2 + 1`$?
3. What's the range of $`f(x) = (x + 4)^2 - 9`$?
4. What's the range of $`f(x) = x^2 - 6x + 10`$?
5. What's the range of $`f(x) = \sqrt{x} - 2`$?
6. What's the range of $`f(x) = |x - 5| + 1`$?
7. What's the range of $`f(x) = 8 - 5x`$?
8. What's the range of $`f(x) = x^2`$, if the domain is only $`-1 \le x \le 4`$?
9. Is 3 in the range of $`f(x) = \frac{2x + 1}{x}`$? For which $`x`$?
10. Is 2 in the range of $`f(x) = \frac{2x + 1}{x}`$?

:::solution Answers
1. $`y \ge 6`$
2. $`y \le 1`$. The parabola opens downward.
3. $`y \ge -9`$. The vertex is $`(-4, -9)`$.
4. $`y \ge 1`$, from $`(x - 3)^2 + 1`$.
5. $`y \ge -2`$
6. $`y \ge 1`$
7. All real numbers. A slanted line reaches every height.
8. $`0 \le y \le 16`$. The smallest value lies at 0 and not at an end.
9. Yes, for $`x = 1`$: $`2x + 1 = 3x`$.
10. No. $`2x + 1 = 2x`$ has no solution.
:::

## Self-check

> [!CHECK]
> - On which axis do you find the range?
> - Why isn't it enough to look at the ends of the domain?
> - How do you prove that a number never comes out?

## Checkpoint

One rule for all numbers is convenient, but life often has several: [AT4](/tracks/algebra-2/at04-in-pieces).
