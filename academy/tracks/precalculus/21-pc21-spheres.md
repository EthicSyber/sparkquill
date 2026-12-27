---
title: "PC21: Spheres"
group: "Unit 2: Curves that move, points in space"
summary: The equation of a circle with one more square is a ball.
---
## What you'll learn

- the equation of a sphere
- how to find its center and its radius
- what you see when you cut one

## One more square

A circle is made of all points of the plane with the same distance from a center ([GE66](/tracks/geometry/ge66-the-equation-of-a-circle)). Do the same in space, and you get a **sphere**: the skin of a ball. Take the formula for the distance and square both sides. For the center $`(h, k, l)`$ and the radius $`r`$, it's

```math
(x - h)^2 + (y - k)^2 + (z - l)^2 = r^2
```

*The sphere around $`(1, -2, 3)`$ with the radius 4* is

```math
(x - 1)^2 + (y + 2)^2 + (z - 3)^2 = 16
```

> **Three squares, and on the right the square of the radius.**

Put in a point, and compare. For $`(1, 2, 3)`$, the left side is $`0 + 16 + 0 = 16`$, so it's on the sphere. With less than 16, a point is inside the ball, and with more, it's outside.

## Complete three squares

You know the trick from [PC1](/tracks/precalculus/pc01-the-circle-multiplied-out). *Which sphere is $`x^2 + y^2 + z^2 - 2x + 4z = 4`$?* There's no plain $`y`$, so only two squares are missing something:

```math
\begin{aligned}
x^2 - 2x + 1 + y^2 + z^2 + 4z + 4 &= 4 + 1 + 4 \\
(x - 1)^2 + y^2 + (z + 2)^2 &= 9
\end{aligned}
```

The center is $`(1, 0, -2)`$, and the radius is 3.

> [!TIP]
> [`sphere(x^2 + y^2 + z^2 - 2x + 4z = 4)`](/math#sphere%28x^2%20+%20y^2%20+%20z^2%20-%202x%20+%204z%20=%204%29) does it with all the steps, and `sphere((1, -2, 3), 4)` writes down the equation.

## Cut it

Cut an orange with a straight cut, and the edge is a circle, wherever you cut. The equation knows why. Take the sphere $`x^2 + y^2 + z^2 = 25`$ and cut it at the height $`z = 3`$:

```math
\begin{aligned}
x^2 + y^2 + 3^2 &= 25 \\
x^2 + y^2 &= 16
\end{aligned}
```

A circle with the radius 4. Move the cut up and down:

```graph
alt: A sphere with radius 5, seen from the side, and a cut at the height h. The cut is a circle, drawn as an ellipse. At the height 3, its radius is 4. The higher the cut, the smaller the circle.
title: Slices of a sphere
grid: none
x: -7..7
y: -6..6
slider h = 3 (-5..5 step 0.5)
curve (5*cos(t), 5*sin(t)) for t in 0..2pi
dashed curve (sqrt(25 - h^2)*cos(t), 0.92*h + 0.39*sqrt(25 - h^2)*sin(t)) for t in 0..pi
curve (sqrt(25 - h^2)*cos(t), 0.92*h + 0.39*sqrt(25 - h^2)*sin(t)) for t in pi..2pi
show "height of the cut" = h
show "radius of the circle" = sqrt(25 - h^2)
```

At $`z = 5`$, only one point is left, the north pole. And at $`z = 6`$, the equation says $`x^2 + y^2 = -11`$: the knife misses the orange.

The circles on a globe that go around parallel to the equator are exactly these cuts.

## Your phone does this

A satellite for navigation tells your phone how far away it is. So your phone sits somewhere on a sphere around this satellite. Two such spheres meet in a circle, and a third one meets this circle in two points. One of them is far out in space, so the other one is where you are. A fourth satellite corrects the clock of the phone.

## Practice

1. What's the center of $`(x - 2)^2 + (y + 5)^2 + z^2 = 36`$?
2. And its radius?
3. What's the equation of the sphere around $`(1, 0, -3)`$ with the radius 4?
4. What's the center of $`x^2 + y^2 + z^2 - 6x + 2y + 1 = 0`$?
5. And its radius?
6. Is $`(1, 2, 2)`$ on the sphere $`x^2 + y^2 + z^2 = 9`$?
7. You cut $`x^2 + y^2 + z^2 = 169`$ at the height $`z = 5`$. What's the radius of the circle?
8. A sphere has a diameter from $`(1, 1, 1)`$ to $`(5, 3, 5)`$. What's its center?
9. And its radius?

:::solution Answers
1. $`(2, -5, 0)`$
2. $`6`$
3. $`(x - 1)^2 + y^2 + (z + 3)^2 = 16`$
4. $`(3, -1, 0)`$
5. $`3`$, from $`9 + 1 - 1 = 9`$.
6. Yes, because $`1 + 4 + 4 = 9`$.
7. $`12`$, from $`169 - 25 = 144`$.
8. $`(3, 2, 3)`$, the midpoint.
9. $`3`$, half of $`\sqrt{16 + 4 + 16} = 6`$.
:::

## Self-check

> [!CHECK]
> - How do you see whether a point is inside a sphere?
> - Which shape do you get from any straight cut?
> - Where do two spheres meet?

## Checkpoint

Points are fine, but in space you mostly work with arrows: [PC22](/tracks/precalculus/pc22-arrows-in-space).
