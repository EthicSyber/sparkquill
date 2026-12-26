---
title: "AL25: Absolute value is a distance"
group: "Unit 3: Inequalities"
summary: The bars around a number ask how far it is from zero. That's why an equation with them usually has two answers.
---
## What you'll learn

- what $`|x|`$ and $`|x - 3|`$ measure
- how to split an equation with bars into two without them
- how to spot answers that don't work

## How far from zero?

The **absolute value** of a number is its distance from zero on the number line. It's written with two bars:

```math
\begin{aligned}
|5| &= 5 \\
|-5| &= 5 \\
|0| &= 0
\end{aligned}
```

A distance has no direction, so it's never negative. Read the other way round, $`|x| = 5`$ asks: **which numbers are 5 away from zero?** There are two, one on each side.

```graph
alt: A number line with two filled points, at -5 and at 5.
title: |x| = 5
number line: -8..8
mark x = -5 or x = 5
```

## Two cases

Whatever stands between the bars works the same way. If $`|x - 3| = 5`$, then what's inside is 5 away from zero, so it **is** 5 or $`-5`$:

```math
\begin{aligned}
|x - 3| &= 5 && \text{what's inside is 5 or } -5 \\
x - 3 &= 5 \text{ or } x - 3 = -5 && \text{add 3 to both sides, in each part} \\
x &= 8 \text{ or } x = -2
\end{aligned}
```

Test both: $`|8 - 3| = 5`$ and $`|-2 - 3| = 5`$.

Look at the two answers: 8 and $`-2`$ are both 5 away from **3**. That's no accident. $`|x - 3|`$ is the distance between x and 3, and in general $`|a - b|`$ is the distance between $`a`$ and $`b`$. Move the middle and the distance:

```graph
alt: A number line with two filled points that are the distance d away from a middle m, one on each side.
number line: -12..12
slider m = 3 (-5..5 step 1)
slider d = 5 (0..6 step 1)
mark x = m - d or x = m + d
text (m, 0.5) "m"
show "Left" = m - d
show "Right" = m + d
```

## Bars alone first

Treat the bars like a pair of parentheses with something unknown inside. Get them alone on one side, **then** split:

```math
\begin{aligned}
2|x + 1| - 3 &= 9 && \text{add 3 to both sides} \\
2|x + 1| &= 12 && \text{divide both sides by 2} \\
|x + 1| &= 6 && \text{what's inside is 6 or } -6 \\
x + 1 &= 6 \text{ or } x + 1 = -6 && \text{subtract 1, in each part} \\
x &= 5 \text{ or } x = -7
\end{aligned}
```

> [!PITFALL]
> Don't just drop the bars and solve once. That finds only one of the two answers. And don't multiply the 2 into the bars and flip signs there: isolate first, and there's nothing to get wrong.

## One answer, or none

- $`|x - 4| = 0`$: only zero is 0 away from zero, so $`x - 4 = 0`$, and $`x = 4`$ is the only answer.
- $`|x - 4| = -2`$: a distance is never negative. There's no solution, and you can stop right there.

## x outside the bars too

```math
\begin{aligned}
|x - 1| &= 2x
\end{aligned}
```

Two cases again: $`x - 1 = 2x`$ gives $`x = -1`$, and $`x - 1 = -2x`$ gives $`x = \frac{1}{3}`$. Now test, because the right side isn't allowed to be negative:

- For $`-1`$: the left side is $`|-1 - 1| = 2`$ and the right side is $`-2`$. It **doesn't work**.
- For $`\frac{1}{3}`$: both sides are $`\frac{2}{3}`$. It works.

So $`x = \frac{1}{3}`$ is the only solution. When x stands outside the bars, testing isn't optional: it's part of the solution.

> [!TIP]
> With bars on both sides, like $`|2x - 1| = |x + 4|`$, two numbers are equally far from zero. So they're the same, or opposite: $`2x - 1 = x + 4`$ or $`2x - 1 = -(x + 4)`$.

## Practice

Solve, and test every answer.

1. $`|x| = 7`$
2. $`|x + 2| = 6`$
3. $`|x - 5| = 0`$
4. $`|3x| = 12`$
5. $`|2x - 1| = 9`$
6. $`|x + 3| = -1`$
7. $`3|x - 2| = 15`$
8. $`|x + 4| + 5 = 8`$
9. $`|2x - 1| = |x + 4|`$
10. $`|x - 6| = 2x`$

:::solution Answers
1. $`x = 7 \text{ or } x = -7`$
2. $`x = 4 \text{ or } x = -8`$
3. $`x = 5`$, the only one.
4. $`x = 4 \text{ or } x = -4`$
5. $`x = 5 \text{ or } x = -4`$, from $`2x = 10`$ and $`2x = -8`$.
6. No solution. A distance is never negative.
7. $`x = 7 \text{ or } x = -3`$. First $`|x - 2| = 5`$.
8. $`x = -1 \text{ or } x = -7`$. First $`|x + 4| = 3`$.
9. $`x = 5 \text{ or } x = -1`$. The second case is $`2x - 1 = -x - 4`$.
10. $`x = 2`$. The other case gives $`-6`$, and there the right side is $`-12`$, so it doesn't work.
:::

## Self-check

> [!CHECK]
> - What does $`|x - 7|`$ measure? And $`|x + 7|`$?
> - Why do you get the bars alone before you split?
> - How can you see without any work that $`|4x - 9| = -3`$ has no solution?

## Checkpoint

You can solve equations with absolute values, and you know what they measure. Next: [AL26](/tracks/algebra/al26-absolute-value-inequalities): not exactly 5 away, but closer than 5, or further.
