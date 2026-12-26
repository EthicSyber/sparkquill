---
title: "GE68: Reflections"
group: "Unit 8: Coordinates and moving shapes"
summary: The mirror stands exactly in the middle between a point and its image.
---
## What you'll learn

- what a reflection does to a point
- the rules for the axes and the line $`y = x`$
- what a mirror changes, and what it doesn't

## The mirror in the middle

Hold your hand 10 cm in front of a mirror, and your image seems to be 10 cm behind it. In a flat drawing, the mirror is a line:

> **A reflection takes $`A`$ to $`A'`$ so that the mirror line is the perpendicular bisector of $`AA'`$.** Points on the mirror stay where they are.

```graph
alt: A triangle to the left of the y-axis with corners that you can drag, and its mirror image to the right. Dashed segments join the corners to their images and cross the axis at right angles.
size: equal
x: -6..6
y: -4..5
xstep: 1
ystep: 1
drag A = (-5, -2) step 1
drag B = (-2, -3) step 1
drag C = (-1, 3) step 1
polygon A B C
polygon (-A_x, A_y) (-B_x, B_y) (-C_x, C_y)
dashed segment A (-A_x, A_y)
dashed segment B (-B_x, B_y)
dashed segment C (-C_x, C_y)
```

You know everything you need for this from the perpendicular bisector in [GE5](/tracks/geometry/ge05-halves-and-right-angles).

## Three rules

| Mirror | $`(x, y)`$ goes to | |
|---|---|---|
| the x-axis | $`(x, -y)`$ | the height changes its sign |
| the y-axis | $`(-x, y)`$ | left and right are swapped |
| the line $`y = x`$ | $`(y, x)`$ | the two numbers change places |

*Why the last one?* The midpoint of $`(a, b)`$ and $`(b, a)`$ has two equal coordinates, so it lies on the line $`y = x`$. And the slope between them is $`\frac{a - b}{b - a} = -1`$, so the segment is perpendicular to the mirror.

> [!PITFALL]
> "Over the x-axis" doesn't change $`x`$. It changes the **height**, because the x-axis lies level like the surface of a lake.

## Another mirror

*Reflect $`(1, 4)`$ over the line $`x = 3`$.* The mirror is upright, so the height stays. The point is 2 to the left of the mirror, so its image is 2 to the right: $`(5, 4)`$.

> [!TIP]
> Count the way to the mirror, then go the same way once more.

## What changes

A reflection keeps lengths and angles, so the image is congruent. You can see it with right triangles that have the mirror as a common leg.

But one thing is different. Read the corners of the original in the order $`A`$, $`B`$, $`C`$. If you go around counterclockwise there, you go around **clockwise** in the image. A right hand turns into a left one. That's how you recognize a reflection.

## Practice

1. The point $`(4, -7)`$ is reflected over the x-axis. Where does it land?
2. The point $`(-3, 5)`$ is reflected over the y-axis. Where does it land?
3. The point $`(2, 9)`$ is reflected over the line $`y = x`$. Where does it land?
4. The point $`(1, 4)`$ is reflected over the line $`x = 4`$. Where does it land?
5. The point $`(6, 2)`$ is reflected over the line $`y = 5`$. Where does it land?
6. A reflection takes $`(-2, 3)`$ to $`(-2, -3)`$. Which line is the mirror?
7. A point is 7 away from the mirror. How far is it from its image?
8. Which of the letters A, F, H and R look the same in a mirror that stands next to them?
9. A point is reflected over the y-axis, and then over the y-axis again. Where does it end up?

:::solution Answers
1. $`(4, 7)`$. Only the height changes its sign.
2. $`(3, 5)`$. Only the first number changes its sign.
3. $`(9, 2)`$. The numbers change places.
4. $`(7, 4)`$. It's 3 to the left of the mirror, so the image is 3 to the right.
5. $`(6, 8)`$. It's 3 below the mirror, so the image is 3 above.
6. The x-axis.
7. 14, because the mirror is in the middle: $`2 \cdot 7 = 14`$.
8. A and H. Their left half is the image of their right half.
9. Where it was. Every reflection undoes itself.
:::

## Self-check

> [!CHECK]
> - What is the mirror line for the segment from a point to its image?
> - Which number changes when you reflect over the x-axis?
> - How do you tell a reflection from a slide?

## Checkpoint

Next, hold one point fixed with a needle and turn the paper: [GE69](/tracks/geometry/ge69-turns).
