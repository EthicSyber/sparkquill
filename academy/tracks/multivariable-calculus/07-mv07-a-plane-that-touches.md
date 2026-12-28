---
title: "MV7: A plane that touches"
group: "Unit 1: Surfaces and slopes"
summary: The tangent becomes a tangent plane, and two slopes are all you need for it.
---
## What you'll learn

- the equation of a tangent plane
- where its parts come from
- which arrow is perpendicular to it

## From a line to a plane

A curve has a tangent at a point. Look closely enough, and the curve and its tangent are the same ([CA25](/tracks/calculus/ca25-close-enough)). A smooth surface looks **flat** if you look closely enough. That's why people took the earth for a disk. The flat thing that touches it is the **tangent plane**.

```graph
alt: The hill z = 4 - x² - y² and the plane that touches it above the point (0.5, 0.5). Close to that point, the two are almost the same.
slider a = 35 (0..360 step 5)
view: a, 25, 0.6
x: -2.8..2.8
y: -1.9..3.3
surface 4 - x^2 - y^2 for x in -1.5..1.6, y in -1.5..1.6
axes 2.4, 2.4, 5
surface 4.5 - x - y for x in -0.3..1.3, y in -0.3..1.3
point (0.5, 0.5, 3.5)
```

## Build it

A plane needs a height to start from, and two slopes. You have all three:

- the height at the point: $`f(a, b)`$
- the slope along $`x`$: $`f_x(a, b)`$
- the slope along $`y`$: $`f_y(a, b)`$

Start at the point. A step along $`x`$ is $`x - a`$ long, and it brings you up by slope times way. The same goes for $`y`$:

```math
z = f(a, b) + f_x(a, b) \cdot (x - a) + f_y(a, b) \cdot (y - b)
```

Leave out the last part, and it's the formula for the tangent of a curve. There's just one more direction to go.

## An example

*Which plane touches $`z = x^2 + y^2`$ above the point $`(1, 2)`$?*

1. The height: $`f(1, 2) = 5`$.
2. The slopes: $`f_x = 2x`$, so 2 at this point. $`f_y = 2y`$, so 4.
3. Put it together:

```math
\begin{aligned}
z &= 5 + 2(x - 1) + 4(y - 2) \\
&= 2x + 4y - 5
\end{aligned}
```

Test it: at $`(1, 2)`$, you get $`2 + 8 - 5 = 5`$. That's the right height.

> [!PITFALL]
> Put the numbers into the slopes **before** you write the plane. $`z = 5 + 2x(x - 1) + 2y(y - 2)`$ isn't a plane at all. A plane has numbers in front of $`x`$ and $`y`$, and no squares.

## The arrow that stands on it

Bring everything to one side: $`2x + 4y - z = 5`$. As in [PC24](/tracks/precalculus/pc24-planes), the numbers in front of the letters are an arrow that's perpendicular to the plane: $`(2, 4, -1)`$. In general:

```math
\vec{n} = (f_x, f_y, -1)
```

It's called the **normal vector** of the surface. Computer games need it for every tiny piece of a scene, because it decides how bright the piece looks: if the arrow points to the lamp, it's bright, and if it points away, it's dark.

## Flat spots

At a peak, both slopes are 0. Then the tangent plane is level: $`z = f(a, b)`$. For the saddle $`z = x^2 - y^2`$, it's level in the middle, too, even though that's no peak. And there, the plane even cuts through the surface. "Touching" only means that they fit together at this point better than with any other plane.

> [!TIP]
> `tangentplane(x^2 + y^2, (1, 2))` ([try it](/math#tangentplane%28x%5E2%20%2B%20y%5E2%2C%20%281%2C%202%29%29)) does all the steps, and names the perpendicular arrow.

## Practice

Which plane touches the surface? Write $`z = \ldots`$ in problems 1 to 6.

1. $`z = x^2 + y^2`$ above $`(1, 1)`$
2. $`z = xy`$ above $`(2, 3)`$
3. $`z = x^2 - y^2`$ above $`(2, 1)`$
4. $`z = x^2 y`$ above $`(1, 2)`$
5. $`z = e^{x + y}`$ above $`(0, 0)`$
6. $`z = 5 + 2x - y`$ above $`(3, 3)`$
7. How high is the plane from problem 1 above the point $`(2, 1)`$?
8. Which arrow $`(f_x, f_y, -1)`$ is perpendicular to $`z = xy`$ above $`(2, 3)`$?
9. A surface has a peak above $`(4, 7)`$, and it's 12 high there. What's the equation of its tangent plane?

:::solution Answers
1. $`z = 2x + 2y - 2`$. $`2 + 2(x - 1) + 2(y - 1)`$
2. $`z = 3x + 2y - 6`$. $`6 + 3(x - 2) + 2(y - 3)`$
3. $`z = 4x - 2y - 3`$. $`3 + 4(x - 2) - 2(y - 1)`$
4. $`z = 4x + y - 4`$. $`2 + 4(x - 1) + 1(y - 2)`$
5. $`z = x + y + 1`$. The height and both slopes are 1.
6. $`z = 2x - y + 5`$. A plane is its own tangent plane.
7. $`4`$. The surface itself is at 5 there.
8. $`(3, 2, -1)`$
9. $`z = 12`$. Both slopes are 0.
:::

## Self-check

> [!CHECK]
> - Which three numbers do you need for a tangent plane?
> - What's wrong with an equation that has an $`x^2`$ in it?
> - What does the plane look like at a peak?

## Checkpoint

A plane is much easier to calculate with than a surface. Close to the point, it's almost as good: [MV8](/tracks/multivariable-calculus/mv08-good-enough-nearby).
