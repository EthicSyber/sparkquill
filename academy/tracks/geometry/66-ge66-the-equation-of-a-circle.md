---
title: "GE66: The equation of a circle"
group: "Unit 8: Coordinates and moving shapes"
summary: A circle is one distance. Write that distance down, and you're done.
---
## What you'll learn

- how to write a circle as an equation
- how to read off its center and its radius
- how to tell whether a point lies inside

## One distance, written down

A circle with the center $`(3, 2)`$ and the radius 5 is made of all points $`(x, y)`$ that are 5 away from $`(3, 2)`$. You know how to write a distance:

```math
\sqrt{(x - 3)^2 + (y - 2)^2} = 5
```

Square both sides, and the root is gone:

> **A circle with the center $`(h, k)`$ and the radius $`r`$ has the equation** $`(x - h)^2 + (y - k)^2 = r^2`$.

It's Pythagoras, once for every point of the circle. If the center is the origin, only $`x^2 + y^2 = r^2`$ is left.

```graph
alt: A circle with the center (3, 2) and the radius 5 on a grid, and a point P that you can drag. A value below shows the left side of the equation.
size: equal
x: -4..10
y: -4..8
xstep: 1
ystep: 1
circle (3, 2) 5
point (3, 2)
drag P = (6, 6) step 1
segment (3, 2) P
show "(x - 3)^2 + (y - 2)^2" = (P_x - 3)^2 + (P_y - 2)^2
```

Drag $`P`$ and watch the number. On the circle it's 25, inside it's less, and outside it's more. So the equation also answers the question whether a point is inside.

## Read it off

*$`(x - 4)^2 + (y + 1)^2 = 36`$:* the center is $`(4, -1)`$, and the radius is $`\sqrt{36} = 6`$.

> [!PITFALL]
> There are two traps. $`y + 1`$ is $`y - (-1)`$, so the center is at **minus** 1. And on the right stands the **square** of the radius: 6, not 36.

## Write it down

*A circle has a diameter from $`(1, 1)`$ to $`(7, 9)`$.* The center is the midpoint, $`(4, 5)`$. The radius is the distance from there to one end, $`\sqrt{3^2 + 4^2} = 5`$. So it's $`(x - 4)^2 + (y - 5)^2 = 25`$.

## Where does it meet a level line?

*Where is $`x^2 + y^2 = 100`$ at the height 6?* Put in $`y = 6`$. Then $`x^2 = 100 - 36`$, so $`x`$ is 8 or -8. There are two points, $`(8, 6)`$ and $`(-8, 6)`$. That's a chord, cut in half by the perpendicular from the center, just as in [GE41](/tracks/geometry/ge41-circles-and-chords).

## A tangent

The point $`(3, 4)`$ lies on $`x^2 + y^2 = 25`$. The radius to it has the slope $`\frac{4}{3}`$. A tangent is perpendicular to the radius ([GE45](/tracks/geometry/ge45-tangents)), so its slope is $`-\frac{3}{4}`$. With a point and a slope, you have the line.

> [!TIP]
> Sometimes the equation comes multiplied out, such as $`x^2 + y^2 - 6x + 4y = 12`$. Completing the square brings it back: $`(x - 3)^2 + (y + 2)^2 = 25`$. That's [AL59](/tracks/algebra/al59-complete-the-square) of the algebra track.

## Practice

1. What are the center and the radius of $`(x - 2)^2 + (y - 5)^2 = 49`$?
2. What are the center and the radius of $`(x + 4)^2 + y^2 = 10`$?
3. Which equation has the circle with the center $`(3, -1)`$ and the radius 6?
4. A circle around the origin goes through $`(5, 12)`$. What's its equation?
5. Does $`(4, 6)`$ lie inside, on or outside $`(x - 1)^2 + (y - 2)^2 = 25`$?
6. A circle has a diameter from $`(-2, 0)`$ to $`(6, 6)`$. What's its equation?
7. Where does $`x^2 + y^2 = 169`$ meet the line $`y = 5`$?
8. A radio mast at $`(2, 3)`$ reaches 4 km. A house stands at $`(5, 6)`$, in kilometers as well. Does the signal reach it?
9. What's the slope of the tangent to $`x^2 + y^2 = 169`$ at $`(5, 12)`$?

:::solution Answers
1. The center is $`(2, 5)`$, and the radius is $`\sqrt{49} = 7`$.
2. The center is $`(-4, 0)`$, and the radius is $`\sqrt{10}`$.
3. $`(x - 3)^2 + (y + 1)^2 = 36`$
4. $`x^2 + y^2 = 169`$, because $`5^2 + 12^2 = 169`$.
5. On it, because $`(4 - 1)^2 + (6 - 2)^2 = 25`$.
6. $`(x - 2)^2 + (y - 3)^2 = 25`$. The center is the midpoint, and the radius is $`\sqrt{4^2 + 3^2} = 5`$.
7. At $`(12, 5)`$ and $`(-12, 5)`$, because $`169 - 5^2 = 144`$.
8. No. $`(5 - 2)^2 + (6 - 3)^2 = 18`$, and that's more than $`4^2 = 16`$.
9. $`-\frac{5}{12}`$. The radius has the slope $`\frac{12}{5}`$, and the tangent is perpendicular to it.
:::

## Self-check

> [!CHECK]
> - Which theorem hides in the equation of a circle?
> - What stands on the right side?
> - How can you tell inside from outside?

## Checkpoint

So far, all shapes have kept still. Now they start to move: [GE67](/tracks/geometry/ge67-slides).
