---
title: "AL59: Complete the square"
group: "Unit 7: Quadratic equations"
summary: Add the one piece that's missing, and x stands in one place only.
---
## What you'll learn

- which number is missing from a square
- how to add it without changing the equation
- how to solve equations that can't be factored

## A square with a missing corner

From [AL42](/tracks/algebra/al42-the-square-of-a-sum) you know $`(x + 3)^2 = x^2 + 6x + 9`$. Now look at $`x^2 + 6x`$. Split the $`6x`$ into two strips of $`3x`$, and put them at two sides of the square:

```graph
alt: A large square made of four parts. A square x^2 at the bottom left, a strip 3x to its right, a strip 3x on top of it, and a small square with the number 9 in the top right corner. It isn't drawn to scale.
title: x^2 + 6x, and the missing 9
size: equal
x: -1..12
y: -1..11
xstep: 100
ystep: 100
polygon (0, 0) (7, 0) (7, 7) (0, 7) "x^2"
polygon (7, 0) (10, 0) (10, 7) (7, 7) "3x"
polygon (0, 7) (7, 7) (7, 10) (0, 10) "3x"
polygon (7, 7) (10, 7) (10, 10) (7, 10) "9"
```

Only the small corner is missing, 3 by 3, so 9. With it, you have the square of $`x + 3`$.

**The rule:** take half of the number in front of $`x`$, and square it.

| | Half | Its square | Together |
|---|---|---|---|
| $`x^2 + 6x`$ | 3 | 9 | $`(x + 3)^2`$ |
| $`x^2 - 10x`$ | -5 | 25 | $`(x - 5)^2`$ |
| $`x^2 + 3x`$ | $`\frac{3}{2}`$ | $`\frac{9}{4}`$ | $`\left(x + \frac{3}{2}\right)^2`$ |

## Solve with it

In [AL51](/tracks/algebra/al51-factor-x2-bx-c) you couldn't factor $`x^2 + 6x + 4`$. Now you can solve it. Move the 4 out of the way, and add the missing 9 **on both sides**:

```math
\begin{aligned}
x^2 + 6x + 4 &= 0 && \text{subtract 4} \\
x^2 + 6x &= -4 && \text{add 9} \\
x^2 + 6x + 9 &= 5 && \text{write the square} \\
(x + 3)^2 &= 5 && \text{take the root} \\
x + 3 &= \pm \sqrt{5} && \text{subtract 3} \\
x &= -3 \pm \sqrt{5}
\end{aligned}
```

That's why no pair of whole numbers fit: the solutions have $`\sqrt{5}`$ in them.

It works for equations you could factor too:

```math
\begin{aligned}
x^2 - 10x &= 11 && \text{add 25} \\
x^2 - 10x + 25 &= 36 && \text{write the square} \\
(x - 5)^2 &= 36 && \text{take the root} \\
x - 5 &= \pm 6 && \text{add 5} \\
x &= 11 \text{ or } x = -1
\end{aligned}
```

> [!PITFALL]
> What you add on the left, you must add on the right as well. If you forget it, the two sides aren't equal anymore.

## With an odd number

Half of 3 is $`\frac{3}{2}`$. Keep the fraction, it squares more easily than 1.5:

```math
\begin{aligned}
x^2 + 3x &= 1 && \text{add } \tfrac{9}{4} \\
x^2 + 3x + \frac{9}{4} &= \frac{13}{4} && \text{write the square} \\
\left(x + \frac{3}{2}\right)^2 &= \frac{13}{4} && \text{take the root} \\
x + \frac{3}{2} &= \pm \frac{\sqrt{13}}{2} && \text{subtract } \tfrac{3}{2} \\
x &= -\frac{3}{2} \pm \frac{\sqrt{13}}{2}
\end{aligned}
```

The root of a fraction is the root of the top over the root of the bottom, and $`\sqrt{4} = 2`$.

> [!NOTE]
> This idea is about 1,200 years old. Al-Khwarizmi, whose name gave us the word *algorithm*, explained it in Baghdad with exactly this picture. The word *algebra* comes from the title of his book.

## Practice

1. Which number completes $`x^2 + 14x`$ to a square?
2. Which number completes $`x^2 - 5x`$ to a square?
3. Solve $`x^2 + 4x = 1`$.
4. Solve $`x^2 - 8x + 3 = 0`$.
5. Solve $`x^2 + 2x = 15`$.
6. Solve $`x^2 - 12x + 30 = 0`$.
7. Solve $`x^2 + 6x + 9 = 2`$.
8. Solve $`x^2 + 4x + 9 = 0`$.
9. Solve $`x^2 - x = 1`$.
10. Solve $`x^2 + 5x + 2 = 0`$.

:::solution Answers
1. $`49`$
2. $`\frac{25}{4}`$
3. $`x = -2 \pm \sqrt{5}`$
4. $`x = 4 \pm \sqrt{13}`$
5. $`x = 3 \text{ or } x = -5`$, from $`(x + 1)^2 = 16`$.
6. $`x = 6 \pm \sqrt{6}`$
7. $`x = -3 \pm \sqrt{2}`$. The left side is a square already.
8. No solution, because $`(x + 2)^2`$ would have to be -5.
9. $`x = \frac{1}{2} \pm \frac{\sqrt{5}}{2}`$
10. $`x = -\frac{5}{2} \pm \frac{\sqrt{17}}{2}`$
:::

## Self-check

> [!CHECK]
> - Which number is missing in $`x^2 - 20x`$?
> - Why do you add it on both sides?
> - Where in the picture is the number you add?

## Checkpoint

So far $`x^2`$ stood alone. [AL60](/tracks/algebra/al60-with-a-number-in-front) shows what to do when it doesn't.
