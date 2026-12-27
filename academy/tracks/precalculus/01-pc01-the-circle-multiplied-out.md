---
title: "PC1: The circle, multiplied out"
group: "Unit 1: Conic sections"
summary: The center and the radius are still there. Two completed squares bring them back.
---
## What you'll learn

- how to find the center and the radius of any circle
- when such an equation draws a single point, or nothing
- how to find the circle through three points

## Hidden in plain sight

Take the circle with the center $`(3, -2)`$ and the radius 5, and multiply everything out:

```math
\begin{aligned}
(x - 3)^2 + (y + 2)^2 &= 25 \\
x^2 - 6x + 9 + y^2 + 4y + 4 &= 25 \\
x^2 + y^2 - 6x + 4y - 12 &= 0
\end{aligned}
```

The last line is the **general form**. It's a fine equation, but you can't see the center anymore.

## Complete two squares

To go back, sort by letters, and complete the square for each one ([AL59](/tracks/algebra/al59-complete-the-square)). Half of the number in front of $`x`$, squared, is what's missing.

*Which circle is $`x^2 + y^2 + 8x - 2y - 8 = 0`$?*

```math
\begin{aligned}
x^2 + 8x + y^2 - 2y &= 8 \\
x^2 + 8x + 16 + y^2 - 2y + 1 &= 8 + 16 + 1 \\
(x + 4)^2 + (y - 1)^2 &= 25
\end{aligned}
```

The center is $`(-4, 1)`$, and the radius is 5.

> **What you add on the left to complete a square, you add on the right as well.**

> [!PITFALL]
> If there's a number in front of both squares, divide by it first. $`2x^2 + 2y^2 - 12x = 14`$ becomes $`x^2 + y^2 - 6x = 7`$. If the two numbers are different, it's no circle.

## A point, or nothing

The right side is the square of the radius. What if it isn't positive?

- $`(x - 1)^2 + (y - 2)^2 = 0`$ is only true at $`(1, 2)`$. It's a circle that has shrunk to a **point**.
- $`(x - 1)^2 + (y - 2)^2 = -4`$ is never true. Squares don't add up to a negative number.

You only see which one it is after you've completed the squares. Move the last number, and watch the circle disappear:

```graph
alt: The curve x squared plus y squared minus 4x minus 2y plus f equals 0, with a slider for f from -11 to 5. The center stays at (2, 1), and the circle shrinks as f grows. At 5, only the center is left.
title: x² + y² − 4x − 2y + f = 0
size: equal
x: -4..8
y: -4..6
xstep: 1
ystep: 1
slider f = -4 (-11..5 step 1)
curve (2 + sqrt(5 - f)*cos(t), 1 + sqrt(5 - f)*sin(t)) for t in 0..2pi
point (2, 1)
show "square of the radius" = 5 - f
```

## Three points make a circle

*Which circle goes through $`(0, 0)`$, $`(6, 0)`$ and $`(0, 8)`$?* Put each point into $`x^2 + y^2 + Dx + Ey + F = 0`$:

- $`(0, 0)`$ gives $`F = 0`$.
- $`(6, 0)`$ gives $`36 + 6D = 0`$, so $`D = -6`$.
- $`(0, 8)`$ gives $`64 + 8E = 0`$, so $`E = -8`$.

The circle is $`x^2 + y^2 - 6x - 8y = 0`$, and completing the squares shows its center $`(3, 4)`$ and its radius 5. In general, you get three equations for $`D`$, $`E`$ and $`F`$. They're all linear, so you can always solve them, as long as the points aren't on one line.

> [!TIP]
> [`circle(x^2 + y^2 + 8x - 2y = 8)`](/math#circle%28x^2%20+%20y^2%20+%208x%20-%202y%20=%208%29) in the math tools shows the way, and `circle((0, 0), (6, 0), (0, 8))` finds the circle through three points.

## Practice

1. What's the center of $`x^2 + y^2 - 10x + 6y = 2`$?
2. What's the radius of $`x^2 + y^2 - 10x + 6y = 2`$?
3. What's the radius of $`x^2 + y^2 + 4x = 0`$?
4. What's the center of $`3x^2 + 3y^2 - 6x + 24y = 0`$?
5. What's the radius of $`x^2 + y^2 - 2x - 2y = 1`$, exactly?
6. For which $`f`$ is $`x^2 + y^2 - 8x + 6y + f = 0`$ only a point?
7. How many points fit $`x^2 + y^2 + 2x + 4y + 9 = 0`$?
8. A circle goes through $`(0, 0)`$, $`(10, 0)`$ and $`(0, 24)`$. What's its radius?
9. Write the circle with the center $`(-1, 4)`$ and the radius 3 as an equation with no brackets.

:::solution Answers
1. $`(5, -3)`$
2. $`6`$, because $`2 + 25 + 9 = 36`$.
3. $`2`$, because it's $`(x + 2)^2 + y^2 = 4`$.
4. $`(1, -4)`$. Divide by 3 first.
5. $`\sqrt{3}`$, because $`1 + 1 + 1 = 3`$.
6. $`25`$, because $`16 + 9 = 25`$ has to cancel it.
7. $`0`$, because it's $`(x + 1)^2 + (y + 2)^2 = -4`$.
8. $`13`$. The center is $`(5, 12)`$.
9. $`x^2 + y^2 + 2x - 8y + 8 = 0`$
:::

## Self-check

> [!CHECK]
> - What do you add on both sides to complete the square of $`x^2 - 10x`$?
> - How can an equation that looks like a circle have no points?
> - How do you see at once that an equation is no circle?

## Checkpoint

A circle keeps its distance from one point. A parabola keeps a balance between a point and a line: [PC2](/tracks/precalculus/pc02-the-parabola-and-its-focus).
