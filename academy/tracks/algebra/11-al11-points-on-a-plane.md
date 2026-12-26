---
title: "AL11: Points on a plane"
group: "Unit 2: Lines and systems"
summary: Give every place on a flat surface an address of two numbers, and see all the solutions of an equation with two letters at once.
---
## What you'll learn

- how two numbers describe a place
- what a solution of an equation with two letters is
- how to draw the graph of an equation from a table

## Two numbers, one place

One number is enough for a place on a line. On a flat surface you need two: how far **right**, then how far **up**.

$`(3, 2)`$ means: start in the middle, go 3 to the right, then 2 up. Negative numbers go left and down. The middle, $`(0, 0)`$, is called the **origin**. The first number is the **x-coordinate**, the second one the **y-coordinate**.

Drag the point, or select it and use the arrow keys:

```graph
alt: A plane with two axes. The point P can be moved, and its two coordinates are shown.
x: -6..6
y: -5..5
xstep: 1
ystep: 1
drag P = (3, 2) step 1
segment (P_x, 0) P
segment (0, P_y) P
show "Right (x)" = P_x
show "Up (y)" = P_y
```

Move it to $`(-4, 1)`$, then to $`(1, -4)`$. They're different places, so the order matters.

> [!PITFALL]
> Right or left always comes first, then up or down. A point with $`x = 0`$ is on the **upright** axis, because it goes neither right nor left. $`(0, 3)`$ is 3 up, not 3 to the right.

The axes cut the plane into four parts, the **quadrants**. They're numbered against the clock, starting at the top right:

| Quadrant | x | y | Example |
|---|---|---|---|
| 1, top right | positive | positive | $`(2, 5)`$ |
| 2, top left | negative | positive | $`(-2, 5)`$ |
| 3, bottom left | negative | negative | $`(-2, -5)`$ |
| 4, bottom right | positive | negative | $`(2, -5)`$ |

## An equation with two letters

In unit 1, an equation usually had one solution. What about this one?

```math
x + y = 5
```

$`x = 2`$ and $`y = 3`$ make it true. So do 1 and 4, 0 and 5, and also -3 and 8. A solution is now a **pair** of numbers, and there are endlessly many pairs. You can't list them, but you can **draw** them, because every pair is a point.

To test whether a point is a solution, put both numbers in. Is $`(4, 1)`$ a solution of $`2x - y = 7`$? The left side is $`2 \cdot 4 - 1 = 7`$, so yes.

## Draw it from a table

Take $`y = 2x - 1`$. Choose a few values for $`x`$ and work out $`y`$:

| $`x`$ | $`2x - 1`$ | Point |
|---|---|---|
| -1 | $`2 \cdot (-1) - 1 = -3`$ | $`(-1, -3)`$ |
| 0 | $`2 \cdot 0 - 1 = -1`$ | $`(0, -1)`$ |
| 1 | $`2 \cdot 1 - 1 = 1`$ | $`(1, 1)`$ |
| 2 | $`2 \cdot 2 - 1 = 3`$ | $`(2, 3)`$ |

```graph
alt: The points (-1, -3), (0, -1), (1, 1) and (2, 3) lie on one straight line. A slider moves another point along the line.
x: -4..4
y: -6..6
xstep: 1
ystep: 1
slider k = 3 (-2..3 step 0.5)
y = 2x - 1
point (-1, -3)
point (0, -1)
point (1, 1)
point (2, 3)
point (k, 2*k - 1) "x = k"
show "x" = k
show "y = 2x - 1" = 2*k - 1
```

The points lie on a straight line. Between them there are more solutions, such as $`(0.5, 0)`$, and together they fill the line without a gap.

> **The graph of an equation is the set of all its solutions.** A point is on the graph exactly when its numbers make the equation true.

This works in both directions, and the rest of this unit is built on it.

An equation is **linear** when its letters are only multiplied by numbers and added, with no powers and no letter times a letter. Its graph is a straight line, which is where the name comes from. Two points are enough to draw it. Work out a third one anyway: if it isn't on the line, you made a mistake somewhere.

## Practice

1. Go 4 to the left and 3 up from the origin. Which point is it?
2. In which quadrant is $`(5, -2)`$?
3. On which axis is $`(0, -6)`$?
4. Is $`(3, -1)`$ a solution of $`x + 2y = 1`$?
5. Is $`(-2, 5)`$ a solution of $`y = 3x + 1`$?
6. For $`y = 4 - x`$, what is $`y`$ when $`x = -3`$?
7. The point $`(a, 7)`$ is on the graph of $`y = 2x + 1`$. What is $`a`$?
8. Find two solutions of $`3x + y = 6`$.

:::solution Answers
1. $`(-4, 3)`$. Left makes the first number negative.
2. Quadrant 4, bottom right.
3. The y-axis, because the x-coordinate is 0.
4. Yes: $`3 + 2 \cdot (-1) = 1`$.
5. No: $`3 \cdot (-2) + 1 = -5`$, not 5.
6. $`y = 7`$, because $`4 - (-3) = 7`$.
7. $`a = 3`$. Solve $`2a + 1 = 7`$.
8. For example $`(0, 6)`$ and $`(2, 0)`$. Choose any $`x`$, and $`y = 6 - 3x`$ gives the other number.
:::

## Self-check

> [!CHECK]
> - What's the difference between $`(2, 5)`$ and $`(5, 2)`$?
> - What does it mean when a point is on the graph of an equation?
> - Why do you work out three points for a line if two are enough?

## Checkpoint

You can turn an equation into a picture. Next: [AL12](/tracks/algebra/al12-slope), where you measure how steep a line is.
