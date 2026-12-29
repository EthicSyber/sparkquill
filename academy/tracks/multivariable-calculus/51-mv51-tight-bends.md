---
title: "MV51: Tight bends"
group: "Unit 4: Curves and vector fields"
summary: A number for how sharply a curve turns, and the circle that fits best.
---
## What you'll learn

- what the curvature of a path is
- how to calculate it in the plane and in space
- how large the circle is that fits best

## A circle at every place

How sharp is a bend? Compare it with circles. A small circle bends a lot, a large one only a little. So say: a circle with the radius $`R`$ has the **curvature** $`\frac{1}{R}`$.

For any other curve, find the circle that fits best at one point: the same place, the same direction, the same bend.

```graph
alt: The parabola y = x²/2 and the circle that fits best at a point. A slider moves the point. The circle is smallest at the bottom of the curve and grows quickly on the way up.
x: -5..5
y: -1..6.5
size: equal
slider b = 0 (-1.4..1.4 step 0.1)
curve (t, t^2/2) for t in -3.5..3.5
curve (-b^3 + (1 + b^2)^1.5*cos(t), 1 + 1.5b^2 + (1 + b^2)^1.5*sin(t)) for t in 0..2pi
point (b, b^2/2)
show "radius" = (1 + b^2)^1.5
show "curvature" = 1/(1 + b^2)^1.5
```

> **The curvature $`\kappa`$ (kappa) is 1 divided by the radius of the circle that fits best. A straight line has the curvature 0.**

## The formula

How much does the direction change per meter of way? The acceleration knows how the velocity changes. Only its sideways part turns the arrow, and a cross product picks out exactly that ([PC23](/tracks/precalculus/pc23-the-cross-product)):

```math
\kappa = \frac{|\vec{v} \times \vec{a}|}{|\vec{v}|^3}
```

The speed to the power of 3 takes the clock out again. In the plane, the cross product is just one number:

```math
\kappa = \frac{|x'y'' - y'x''|}{|\vec{v}|^3}
```

And for a graph $`y = f(x)`$, take $`x`$ as the clock:

```math
\kappa = \frac{|f''|}{(1 + (f')^2)^{3/2}}
```

## Try it

**A circle.** $`(R\cos t, R\sin t)`$ has $`x'y'' - y'x'' = R^2`$ and the speed $`R`$. So $`\kappa = \frac{R^2}{R^3} = \frac{1}{R}`$. It fits.

**A parabola.** For $`y = \frac{x^2}{2}`$, the curvature is $`\frac{1}{(1 + x^2)^{3/2}}`$. At the bottom, it's 1. Further up, the curve gets straighter and straighter.

**A helix.** For $`(\cos t, \sin t, t)`$, the cross product has the length $`\sqrt{2}`$, and the speed is $`\sqrt{2}`$, too. That gives $`\frac{\sqrt{2}}{(\sqrt{2})^3} = \frac{1}{2}`$. Climbing makes the circle look twice as large.

## Why roads don't have circles

If a road went from a straight line right into a circle, the curvature would jump from 0 to $`\frac{1}{R}`$, and you'd have to turn the wheel in no time. So engineers put a curve in between, with a curvature that grows evenly.

> [!PITFALL]
> The second derivative alone isn't the curvature. $`y = x^2`$ has $`y'' = 2`$ everywhere, but only at the bottom, where it's level, is the curvature 2.

> [!TIP]
> `curvature((t, t^2), 0)` ([try it](/math#curvature%28%28t%2C%20t%5E2%29%2C%200%29)) gives the curvature at one place. Leave out the last number for a formula.

## Practice

1. What's the curvature of a circle with the radius 4?
2. What's the curvature of $`y = x^2`$ at $`x = 0`$?
3. And the radius of the circle that fits best there?
4. What's the curvature of $`y = x^2`$ at $`x = 1`$?
5. What's the curvature of $`(2t, 3t + 1)`$?
6. What's the curvature of the ellipse $`(2\cos t, \sin t)`$ at $`t = 0`$, at the tip?
7. And at $`t = \frac{\pi}{2}`$, on the flat side?
8. What's the curvature of $`y = \sin x`$ at $`x = \frac{\pi}{2}`$?
9. How large is the curvature of $`(t, t^2, t^3)`$ at $`t = 0`$?

:::solution Answers
1. $`\frac{1}{4}`$
2. $`2`$. The slope is 0 and $`y'' = 2`$.
3. $`\frac{1}{2}`$
4. $`\frac{2}{5\sqrt{5}}`$. The slope is 2, so divide by $`5^{3/2}`$.
5. $`0`$. It's a straight line.
6. $`2`$. The velocity is $`(0, 1)`$, the acceleration $`(-2, 0)`$.
7. $`\frac{1}{4}`$. The velocity is $`(-2, 0)`$, the acceleration $`(0, -1)`$, so it's $`\frac{2}{8}`$.
8. $`1`$. It's level there, and $`y'' = -1`$.
9. $`2`$. $`(1, 0, 0) \times (0, 2, 0) = (0, 0, 2)`$, and the speed is 1.
:::

## Self-check

> [!CHECK]
> - What does a curvature of $`\frac{1}{50}`$ mean on a road in meters?
> - Why is there a third power in the formula?
> - Where is a parabola the most curved?

## Checkpoint

In a bend, something pulls you to the side. How strong is it, and what does it have to do with your speed? [MV52](/tracks/multivariable-calculus/mv52-what-pushes-you).
