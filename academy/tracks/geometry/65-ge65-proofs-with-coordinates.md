---
title: "GE65: Proofs with coordinates"
group: "Unit 8: Coordinates and moving shapes"
summary: Put the shape where it's easiest, use letters for its corners, and calculate.
---
## What you'll learn

- how to place a shape so that the calculation stays short
- how to prove a rule with letters
- why numbers alone aren't a proof

## Choose the grid

A shape doesn't care where you draw the axes. So put them where they help: one corner at the origin, and one side along the x-axis. Then many coordinates are 0.

A parallelogram then looks like this. $`D`$ can be anywhere, so it gets two letters of its own. $`C`$ is as far from $`D`$ as $`B`$ is from $`A`$:

```graph
alt: A parallelogram with the corners A at the origin, B on the x-axis, D and C above. The two diagonals cross at M.
title: Letters for every parallelogram
grid: none
x: -2..10.8
y: -1.4..5.6
point A = (0, 0)
point B = (6, 0)
point C = (8.5, 4)
point D = (2.5, 4)
polygon A B C D
segment A C
segment B D
point M = (4.25, 2)
text (-0.5, -0.95) "(0, 0)"
text (5.5, -0.95) "(a, 0)"
text (7.7, 4.8) "(a+b, c)"
text (2, 4.8) "(b, c)"
```

## The diagonals bisect each other, again

In [GE20](/tracks/geometry/ge20-parallelograms) that took congruent triangles. Now it takes two midpoints.

- The midpoint of $`AC`$ is $`\left(\frac{a + b}{2}, \frac{c}{2}\right)`$.
- The midpoint of $`BD`$ is $`\left(\frac{a + b}{2}, \frac{c}{2}\right)`$.

It's the same point. So each diagonal goes through the middle of the other one. Nothing was measured, and $`a`$, $`b`$ and $`c`$ can be any numbers, so it's true for **every** parallelogram.

> [!PITFALL]
> With $`(0, 0)`$, $`(6, 0)`$, $`(8, 4)`$ and $`(2, 4)`$, you'd have checked one parallelogram. An example can show that a rule is false, but never that it's always true.

## A surprise

Draw any quadrilateral, as crooked as you like. Join the midpoints of its sides. Drag the corners:

```graph
alt: A quadrilateral with corners that you can drag. The midpoints of its sides are joined, and the shape inside always is a parallelogram.
grid: none
x: -6..6.5
y: -4.6..5
drag A = (-5, -3) step 1
drag B = (4, -4) step 1
drag C = (5, 2) step 1
drag D = (-2, 4) step 1
segment A B
segment B C
segment C D
segment D A
polygon ((A_x+B_x)/2, (A_y+B_y)/2) ((B_x+C_x)/2, (B_y+C_y)/2) ((C_x+D_x)/2, (C_y+D_y)/2) ((D_x+A_x)/2, (D_y+A_y)/2)
```

It's always a parallelogram. *Proof.* Give the corners the coordinates $`(0, 0)`$, $`(2a, 0)`$, $`(2b, 2c)`$ and $`(2d, 2e)`$. The twos avoid fractions. The midpoints of the sides, one after the other, are

- $`(a, 0)`$
- $`(a + b, c)`$
- $`(b + d, c + e)`$
- $`(d, e)`$

From the first to the second, you go $`b`$ to the right and $`c`$ up. From the fourth to the third, you go $`b`$ to the right and $`c`$ up as well. So these two sides are parallel and equally long, and that makes a parallelogram ([GE21](/tracks/geometry/ge21-is-it-a-parallelogram)).

> [!TIP]
> If midpoints are involved, start with $`2a`$ instead of $`a`$. You may, because every number is twice another one.

## With or without a grid?

- **Coordinates** are good for midpoints, parallels, right angles and lengths. You calculate, and don't need an idea.
- **Triangles and angles** are good for angles of 40° or $`x`$, and for circles. You need an idea, and in return you see *why*.

## Practice

1. Two corners of a square are $`(0, 0)`$ and $`(a, 0)`$, and it lies above the x-axis. Where are the two others?
2. A rectangle has the corners $`(0, 0)`$, $`(a, 0)`$, $`(a, b)`$ and $`(0, b)`$. Show that its diagonals are equally long.
3. An isosceles triangle has its base from $`(-a, 0)`$ to $`(a, 0)`$. Where can its third corner be?
4. A right triangle has the corners $`(0, 0)`$, $`(2a, 0)`$ and $`(0, 2b)`$. Show that the midpoint of the hypotenuse is equally far from all three corners.
5. Show that the diagonals of the square in 1 are perpendicular.
6. A triangle has the corners $`(0, 0)`$, $`(2a, 0)`$ and $`(2b, 2c)`$. Show that the segment between the midpoints of the two slanted sides is parallel to the base and half as long.
7. Somebody proves a rule about all triangles with the corners $`(0, 0)`$, $`(a, 0)`$ and $`(0, b)`$. What's wrong with that?
8. The midpoints of the sides of a rectangle are joined. Which shape do you get?

:::solution Answers
1. At $`(a, a)`$ and $`(0, a)`$.
2. Both have the length $`\sqrt{a^2 + b^2}`$.
3. At $`(0, h)`$, with any $`h`$ except 0. Both legs are then $`\sqrt{a^2 + h^2}`$ long.
4. The midpoint is $`(a, b)`$. To each corner, it's $`a`$ in one direction and $`b`$ in the other, so the distance is always $`\sqrt{a^2 + b^2}`$. You know this from Thales.
5. One goes from $`(0, 0)`$ to $`(a, a)`$ and has the slope 1. The other one goes from $`(a, 0)`$ to $`(0, a)`$ and has the slope -1. And $`1 \cdot (-1) = -1`$.
6. The midpoints are $`(b, c)`$ and $`(a + b, c)`$. They're level with each other, and $`a`$ apart. The base is level and $`2a`$ long.
7. That triangle has a right angle at the origin. The proof is only about right triangles.
8. A rhombus. Each side is the hypotenuse of a right triangle with half the width and half the height, so all four are equal.
:::

## Self-check

> [!CHECK]
> - Where do you put the corners of a triangle, and why there?
> - What makes a calculation with letters a proof?
> - Which rule would you rather prove with triangles?

## Checkpoint

A line has an equation. Does a circle have one, too? [GE66](/tracks/geometry/ge66-the-equation-of-a-circle).
