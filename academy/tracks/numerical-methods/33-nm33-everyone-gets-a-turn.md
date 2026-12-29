---
title: "NM33: Everyone gets a turn"
group: "Unit 3: Curves through points"
summary: Lagrange's polynomial goes through all points, and you can write it down at once.
---
## What you'll learn

- how to build a polynomial that's 1 at one place and 0 at others
- how these building blocks make a curve through any points
- why there's only one such curve

## A curve that's 0 where you want

You're looking for a curve through $`(0, 1)`$, $`(1, 3)`$ and $`(2, 2)`$. Start with a smaller question: what's 0 at 1 and at 2? You know this from [AL47](/tracks/algebra/al47-graphs-and-zeros). A factor for each zero does it:

```math
(x - 1)(x - 2)
```

At 0, it's $`(-1) \cdot (-2) = 2`$. Divide by this 2, and it's exactly 1 there. So you've built a polynomial that's **1 at its own place and 0 at the others**:

| Place | 0 at the others | Value at its own place | Building block |
|---|---|---|---|
| 0 | $`(x - 1)(x - 2)`$ | $`2`$ | $`\frac{(x - 1)(x - 2)}{2}`$ |
| 1 | $`x(x - 2)`$ | $`-1`$ | $`-x(x - 2)`$ |
| 2 | $`x(x - 1)`$ | $`2`$ | $`\frac{x(x - 1)}{2}`$ |

```graph
alt: Three parabolas over the places 0, 1 and 2. Each one is 1 at its own place and 0 at the other two.
title: One for each place
x: -0.4..2.4
y: -0.6..1.5
xstep: 1
ystep: 1
y = (x - 1)(x - 2)/2 for x in -0.2..2.2
y = -x(x - 2) for x in -0.2..2.2
y = x(x - 1)/2 for x in -0.2..2.2
point (0, 1)
point (1, 1)
point (2, 1)
hollow point (0, 0)
hollow point (1, 0)
hollow point (2, 0)
```

## Put them together

Now multiply each block by the value that you want at its place, and add them all up:

```math
p(x) = 1 \cdot \frac{(x - 1)(x - 2)}{2} - 3 \cdot x(x - 2) + 2 \cdot \frac{x(x - 1)}{2}
```

What's $`p(1)`$? The first and the last block are 0 there. Only the middle one speaks, and it says 3. At each place, one block has its turn, and all others are quiet. Multiplied out, it's

```math
p(x) = -\frac{3}{2}x^2 + \frac{7}{2}x + 1
```

```graph
alt: The parabola through the points (0, 1), (1, 3) and (2, 2).
title: One curve through all three
x: -0.6..2.8
y: -1.5..4
xstep: 1
ystep: 1
y = 1 + 7/2*x - 3/2*x^2 for x in -0.5..2.7
point (0, 1)
point (1, 3)
point (2, 2)
```

This is called the **Lagrange form**. You don't have to solve anything.

## There's only one

Could there be another curve through the same three points? Another parabola, or a line? Suppose that $`p`$ and $`q`$ both do it, and both have at most $`x^2`$. Then $`p - q`$ also has at most $`x^2`$, but it's 0 at three places. A parabola can't do that. So $`p - q`$ is 0 everywhere, and the two are the same.

> **Through $`n`$ points with different places, there's exactly one polynomial with a degree of at most $`n - 1`$.**

It doesn't matter how you find it. Lagrange, a linear system or the next lesson: they all lead to the same curve.

## Weights that make 1

What if all values are 5? Then the curve is the flat line at 5. So the blocks always add up to 1, at every place. The value of $`p`$ is a mix of the given values, as in [NM32](/tracks/numerical-methods/nm32-between-two-measurements). But here, some weights can be negative.

> [!NOTE]
> The degree can be smaller than $`n - 1`$. Three points on a line give the line, and the $`x^2`$ cancels.

> [!TIP]
> `turns([0, 1], [1, 3], [2, 2])` ([try it](/math#turns%28%5B0%2C%201%5D%2C%20%5B1%2C%203%5D%2C%20%5B2%2C%202%5D%29)) shows the building blocks and the result.

## Practice

Take the places 0, 1 and 3.

1. Which value does $`(x - 1)(x - 3)`$ have at 0?
2. Which value does $`x(x - 3)`$ have at 1?
3. Which value does $`x(x - 1)`$ have at 3?
4. What's the building block for the place 0 worth at $`x = 2`$? Write a fraction.
5. The values at 0, 1 and 3 are 3, 2 and 6. What's $`p(2)`$?
6. What does the block for the place 1 say at 3?
7. What do all three blocks add up to at $`x = 2`$?
8. Six points have different places. What's the largest degree that you need?
9. Which polynomial goes through $`(0, 0)`$, $`(1, 1)`$, $`(2, 2)`$ and $`(3, 3)`$? Its degree is at most 3.

:::solution Answers
1. $`3`$. $`(-1) \cdot (-3)`$
2. $`-2`$. $`1 \cdot (-2)`$
3. $`6`$. $`3 \cdot 2`$
4. $`-\frac{1}{3}`$. $`\frac{(2 - 1)(2 - 3)}{3}`$
5. $`3`$. The blocks are worth $`-\frac{1}{3}`$, 1 and $`\frac{1}{3}`$. So it's $`-1 + 2 + 2`$.
6. $`0`$. It's only 1 at its own place.
7. $`1`$. That's true everywhere.
8. $`5`$. One less than the number of points
9. $`x`$. The line does it, and there's only one.
:::

## Self-check

> [!CHECK]
> - How do you build a polynomial that's 0 at given places?
> - Why do you divide by its value at its own place?
> - Why can't there be two different curves of the same small degree?

## Checkpoint

You can draw a curve through any points. But if one more point comes in, all your blocks change, and you start from the beginning. Isaac Newton had a better idea. [NM34](/tracks/numerical-methods/nm34-one-more-point).
