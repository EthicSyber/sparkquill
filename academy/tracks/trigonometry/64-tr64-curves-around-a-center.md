---
title: "TR64: Curves around a center"
group: "Unit 6: Vectors and polar form"
summary: The circle has the shortest equation of all. And lines and circles change into each other's clothes.
---
## What you'll learn

- how to read an equation between a distance and an angle
- how to change an equation from polar to rectangular
- how to go back

## The shortest equations

An equation with $`r`$ and $`\theta`$ describes all points whose address fits. The two shortest say something about only one of them:

- $`r = 3`$: the distance is 3, in every direction. That's a **circle** around the center.
- $`\theta = 60^\circ`$: the direction is fixed, and the distance is free. With negative distances, that's a whole **line** through the center.

In rectangular coordinates, this circle needs two squares: $`x^2 + y^2 = 9`$. Whenever something turns around a center, polar coordinates are the shorter ones.

## Change the equation

Three facts do all the work:

```math
x = r\cos\theta \qquad y = r\sin\theta \qquad x^2 + y^2 = r^2
```

*Which curve is $`r = 4\cos\theta`$?* There's a cosine, but no $`r`$ next to it. So multiply both sides by $`r`$, and then replace:

```math
\begin{aligned}
r^2 &= 4r\cos\theta && \text{times } r \\
x^2 + y^2 &= 4x && \text{replace both} \\
x^2 - 4x + y^2 &= 0 \\
(x - 2)^2 + y^2 &= 4 && \text{complete the square}
\end{aligned}
```

That's a circle again, with the center $`(2, 0)`$ and the radius 2. It goes through the origin.

```graph
alt: A grid of circles and rays with the curve r = a cos t. It is a circle through the center of the grid, and a slider changes its diameter a.
title: r = a cos t
grid: polar
x: -5..5
y: -5..5
xstep: 1
slider a = 4 (-5..5 step 0.5)
r = a*cos(t) for t in 0..pi
point (a/2, 0)
show "radius" = abs(a)/2
```

> **$`r = a\cos\theta`$ is a circle through the origin with the diameter $`a`$ on the x-axis. With the sine, the diameter is on the y-axis.**

You may know why without any algebra. Every point of the circle sees the diameter at a right angle ([GE43](/tracks/geometry/ge43-inscribed-angles)). In this right triangle, $`r`$ is the side next to $`\theta`$, and $`a`$ is the long side. So $`r = a\cos\theta`$.

## Lines

*Which curve is $`r = \frac{2}{\cos\theta}`$?* Multiply by the cosine:

```math
r\cos\theta = 2
```

The left side is $`x`$. So it's $`x = 2`$, an upright line. Here the polar equation is the longer one.

## And back

Replace each $`x`$ by $`r\cos\theta`$ and each $`y`$ by $`r\sin\theta`$, and solve for $`r`$ if you can. *What is $`x^2 + y^2 = 6y`$ in polar coordinates?*

```math
\begin{aligned}
r^2 &= 6r\sin\theta \\
r &= 6\sin\theta
\end{aligned}
```

> [!PITFALL]
> When you divide by $`r`$, you may lose the point with $`r = 0`$. Here you don't: the curve still passes through the origin, at $`\theta = 0^\circ`$. Check it each time.

## Practice

1. What is $`r = 5`$ as an equation with $`x`$ and $`y`$?
2. What's the center of the circle $`r = 6\sin\theta`$, in rectangular coordinates?
3. What's the radius of the circle $`r = 10\cos\theta`$?
4. What is $`r`$ on the curve $`r = 10\cos\theta`$ at $`\theta = 60^\circ`$?
5. What is $`r = \frac{3}{\sin\theta}`$ as an equation with $`x`$ and $`y`$?
6. The line $`y = x`$ has the polar equation $`\theta = \alpha`$. What is $`\alpha`$, from 0° to 180°?
7. What is $`x^2 + y^2 = 8y`$ as an equation of the form $`r = \dots`$?
8. What is $`r = \frac{1}{\cos\theta + \sin\theta}`$ as an equation with $`x`$ and $`y`$?
9. What is $`x = 4`$ as an equation of the form $`r = \dots`$?

:::solution Answers
1. $`x^2 + y^2 = 25`$
2. $`(0, 3)`$. It's halfway up the diameter.
3. $`5`$. 10 is the diameter.
4. $`5`$
5. $`y = 3`$, a level line.
6. $`45^\circ`$
7. $`r = 8\sin\theta`$
8. $`x + y = 1`$. Multiply by the bottom.
9. $`r = \frac{4}{\cos\theta}`$
:::

## Self-check

> [!CHECK]
> - Why is $`r = 3`$ a circle?
> - Why do you multiply $`r = 4\cos\theta`$ by $`r`$ before you replace anything?
> - Which circles have the equation $`r = a\sin\theta`$?

## Checkpoint

Circles and lines are only the start. A few more letters, and there are hearts and flowers: [TR65](/tracks/trigonometry/tr65-hearts-roses-and-spirals).
