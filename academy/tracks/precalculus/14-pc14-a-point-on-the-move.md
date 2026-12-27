---
title: "PC14: A point on the move"
group: "Unit 2: Curves that move, points in space"
summary: Two small formulas say where something is at every moment.
---
## What you'll learn

- how to describe a movement with a clock
- how to draw it from a table
- what such a curve can do that a function can't

## Where is it now?

A ladybug walks over a sheet of graph paper. At every moment $`t`$, you want to know where it is. That takes two answers: how far to the right, and how far up. So you need two formulas:

```math
x = t^2 - 2t \qquad y = t + 1
```

Put in a time, and you get a place. At $`t = 3`$, it's $`x = 9 - 6 = 3`$ and $`y = 4`$, so the ladybug is at $`(3, 4)`$.

> **Two formulas with the same letter make a parametric curve. The letter is the parameter, and you can think of it as the time.**

## Draw it

Make a table with one row for each moment, and connect the points in the order of the time:

| $`t`$ | $`x`$ | $`y`$ |
|---|---|---|
| 0 | 0 | 1 |
| 1 | -1 | 2 |
| 2 | 0 | 3 |
| 3 | 3 | 4 |
| 4 | 8 | 5 |

Move the time, and watch the ladybug:

```graph
alt: The curve of a ladybug with x = t squared minus 2t and y = t + 1, for t from 0 to 4. It starts at (0, 1), goes left to (-1, 2) and then to the right to (8, 5). A slider moves the point along the curve.
title: The walk of a ladybug
size: equal
x: -2..9
y: 0..6
xstep: 1
ystep: 1
slider s = 3 (0..4 step 0.25)
dashed curve (t^2 - 2t, t + 1) for t in 0..4
point L = (s^2 - 2s, s + 1)
show "time" = s
show "x" = s^2 - 2s
show "y" = s + 1
```

The clock itself isn't in the drawing. That's why an arrow or a few times next to the points help.

## More than a function can do

The curve passes $`x = 0`$ twice: at $`t = 0`$ and at $`t = 2`$. As a function of $`x`$, that's forbidden, because each $`x`$ may have only one $`y`$. A parametric curve doesn't care. It can turn around, cross itself, and run in circles.

And it tells you more. A graph only shows you the way. Two formulas also tell you **when** the ladybug was where, and in which direction it went.

## When is it there?

*When does the ladybug cross the y-axis?* There, $`x`$ is 0:

```math
\begin{aligned}
t^2 - 2t &= 0 \\
t(t - 2) &= 0
\end{aligned}
```

So it's at $`t = 0`$ and at $`t = 2`$. For the place, put these times into the other formula: $`(0, 1)`$ and $`(0, 3)`$.

> [!PITFALL]
> $`t`$ is not a coordinate. The answer to "when" is a time, and the answer to "where" is a point.

> [!TIP]
> In a graph of your own in SparkQuill, one line draws such a curve: `curve (t^2 - 2t, t + 1) for t in 0..4`.

## Practice

For problems 1 to 4, a point moves with $`x = 2t + 1`$ and $`y = t^2 - 4`$.

1. Where is it at $`t = 3`$?
2. Where is it at $`t = -2`$?
3. When does it cross the y-axis?
4. At which positive time is it on the x-axis?
5. Another point has $`x = t^2`$ and $`y = t^3`$. Where is it at $`t = -2`$?
6. An ant has $`x = 10 - 2t`$ and $`y = 3t`$, in centimeters and seconds. How far from the origin does it start?
7. When is the ant exactly above the origin?
8. And where is it then?
9. At which times is $`x = t^2 - 4t`$ equal to 5?

:::solution Answers
1. $`(7, 5)`$
2. $`(-3, 0)`$
3. $`t = -\frac{1}{2}`$, from $`2t + 1 = 0`$.
4. $`t = 2`$, from $`t^2 = 4`$.
5. $`(4, -8)`$
6. $`10`$ centimeters
7. $`t = 5`$, because then $`x = 0`$.
8. $`(0, 15)`$
9. $`t = 5`$ and $`t = -1`$, from $`(t - 5)(t + 1) = 0`$.
:::

## Self-check

> [!CHECK]
> - Why do you need two formulas for one point?
> - What does a parametric curve tell you that a graph doesn't?
> - How do you find out when a point crosses an axis?

## Checkpoint

Sometimes you only want the way, and not the time. Take out the clock: [PC15](/tracks/precalculus/pc15-stop-the-clock).
