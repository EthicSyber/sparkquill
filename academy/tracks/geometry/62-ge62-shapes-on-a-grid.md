---
title: "GE62: Shapes on a grid"
group: "Unit 8: Coordinates and moving shapes"
summary: Give every corner two numbers, and you can calculate what you used to measure.
---
## What you'll learn

- how coordinates describe a shape
- how to find the middle between two points
- how to find the area of any triangle on a grid

## Two numbers for a place

On a grid, every point has an address: how far to the right, then how far up. $`A(4, 1)`$ is 4 to the right and 1 up. To the left and down, the numbers are negative. The point $`(0, 0)`$ is the **origin**, the level line through it is the **x-axis**, and the upright one is the **y-axis**.

You've used this once already: in [GE35](/tracks/geometry/ge35-find-the-right-triangle), the distance between two points came from Pythagoras. With distances alone, you can check a lot. *Which triangle has the corners $`(0, 0)`$, $`(4, 2)`$ and $`(1, 8)`$?* The squares of its sides are

- $`4^2 + 2^2 = 20`$
- $`3^2 + 6^2 = 45`$
- $`1^2 + 8^2 = 65`$

And $`20 + 45 = 65`$, so by the converse of Pythagoras, there's a right angle at $`(4, 2)`$. No protractor, no "it looks like it".

## The middle

The midpoint of a segment lies halfway to the right and halfway up. Halfway between two numbers is their average:

> **The midpoint of $`(x_1, y_1)`$ and $`(x_2, y_2)`$ is** $`\left(\frac{x_1 + x_2}{2}, \frac{y_1 + y_2}{2}\right)`$.

```graph
alt: A grid with two points A and B that you can drag. The point M in the middle between them moves along.
size: equal
x: -6..6
y: -4..5
xstep: 1
ystep: 1
drag A = (-4, -1) step 1
drag B = (4, 3) step 1
segment A B
point M = ((A_x + B_x)/2, (A_y + B_y)/2)
show "x of M" = (A_x + B_x)/2
show "y of M" = (A_y + B_y)/2
```

*The midpoint of $`(1, 7)`$ and $`(5, -3)`$:* $`(1 + 5) \div 2 = 3`$ and $`(7 - 3) \div 2 = 2`$, so it's $`(3, 2)`$.

> [!PITFALL]
> For the midpoint, you **add** and halve. For the distance, you **subtract** and square. If you mix them up, a sketch tells you at once.

## Area without a height

A slanted triangle has no side that's easy to use as a base. Put a box around it, and subtract what's too much:

```graph
alt: A triangle with the corners (1, 1), (7, 2) and (3, 5) inside a dashed box from (1, 1) to (7, 5). Three right triangles lie between the box and the triangle.
title: A box around the triangle
size: equal
x: 0..8
y: 0..6
xstep: 1
ystep: 1
polygon (1, 1) (7, 2) (3, 5)
dashed segment (1, 1) (7, 1)
dashed segment (7, 1) (7, 5)
dashed segment (7, 5) (1, 5)
dashed segment (1, 5) (1, 1)
point (1, 1)
text (0.85, 0.5) "(1, 1)"
point (7, 2) "(7, 2)"
point (3, 5) "(3, 5)"
```

The box is 6 by 4. The three corners that are too much are right triangles, with legs of 6 and 1, of 4 and 3, and of 2 and 4:

```math
6 \cdot 4 - \frac{1}{2} \cdot 6 \cdot 1 - \frac{1}{2} \cdot 4 \cdot 3 - \frac{1}{2} \cdot 2 \cdot 4 = 11
```

It works for every polygon with corners on a grid.

> [!TIP]
> When one side is level or upright, you don't need the box. Then that side is the base, and you read the height off the grid.

## Practice

1. What's the midpoint of $`(2, 3)`$ and $`(8, 7)`$?
2. What's the midpoint of $`(-3, 4)`$ and $`(5, -2)`$?
3. How far is it from $`(1, 1)`$ to $`(9, 7)`$?
4. $`(4, 1)`$ is the midpoint of $`(1, 3)`$ and another point. Which one?
5. A triangle has the corners $`(0, 0)`$, $`(6, 0)`$ and $`(2, 5)`$. How large is its area?
6. A triangle has the corners $`(1, 1)`$, $`(5, 2)`$ and $`(2, 6)`$. How large is its area?
7. Is the triangle with the corners $`(0, 0)`$, $`(6, 2)`$ and $`(2, 6)`$ isosceles?
8. A triangle has the corners $`(0, 0)`$, $`(3, 0)`$ and $`(3, 4)`$. How long is its perimeter?
9. Three corners of a rectangle are $`(1, 2)`$, $`(6, 2)`$ and $`(6, 5)`$. Which one is missing?

:::solution Answers
1. $`(5, 5)`$. Both averages: $`(2 + 8) \div 2 = 5`$ and $`(3 + 7) \div 2 = 5`$.
2. $`(1, 1)`$, because $`(-3 + 5) \div 2 = 1`$ and $`(4 - 2) \div 2 = 1`$.
3. 10, because $`\sqrt{8^2 + 6^2} = 10`$.
4. $`(7, -1)`$. From the first point to the middle it's 3 to the right and 2 down. Do that once more.
5. 15. The base of 6 is level, and the height is 5: $`\frac{1}{2} \cdot 6 \cdot 5 = 15`$.
6. 9.5. The box is 4 by 5: $`4 \cdot 5 - \frac{1}{2} \cdot 4 \cdot 1 - \frac{1}{2} \cdot 3 \cdot 4 - \frac{1}{2} \cdot 1 \cdot 5 = 9.5`$.
7. Yes. Two sides are equal: $`6^2 + 2^2 = 40`$ and $`2^2 + 6^2 = 40`$.
8. 12. The longest side is $`\sqrt{3^2 + 4^2} = 5`$, and $`3 + 4 + 5 = 12`$.
9. $`(1, 5)`$. It's above the first corner and level with the third.
:::

## Self-check

> [!CHECK]
> - What does each of the two numbers of a point say?
> - When do you add coordinates, and when do you subtract them?
> - What do you do with a triangle that has no level side?

## Checkpoint

You have distances and middles. What about angles? A single number tells you how a line lies: [GE63](/tracks/geometry/ge63-slope).
