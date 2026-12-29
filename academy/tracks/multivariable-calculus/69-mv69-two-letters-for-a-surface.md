---
title: "MV69: Two letters for a surface"
group: "Unit 5: Flux and the big theorems"
summary: A curve needs one letter. A surface needs two, like streets and avenues.
---
## What you'll learn

- how to describe a surface with two letters
- the most useful ones: graphs, tubes, cones, spheres
- how to find the letters for a new surface

## An address on a surface

For a curve, one number tells you where you are: the time. On a surface, you need two. On the Earth, they're called latitude and longitude. So a surface is a rule that turns two numbers into a point in space:

```math
\vec{r}(u, v) = (x(u, v), y(u, v), z(u, v))
```

Hold one letter still, and let the other one run. That draws a curve on the surface. All these curves together are a net, like streets and avenues.

```graph
alt: A torus, the shape of a bicycle tube. One circle on it runs the long way around, and another one the short way.
title: Two letters find every point
slider a = 35 (0..360 step 5)
view: a, 40
x: -4.6..4.6
y: -3.4..3.4
slider p = 60 (0..360 step 10)
slider q = 40 (0..360 step 10)
surface ((3 + cos(v))*cos(u), (3 + cos(v))*sin(u), sin(v)) for u in 0..2pi, v in 0..2pi
curve ((3 + cos(p*pi/180))*cos(t), (3 + cos(p*pi/180))*sin(t), sin(p*pi/180)) for t in 0..2pi
curve ((3 + cos(t))*cos(q*pi/180), (3 + cos(t))*sin(q*pi/180), sin(t)) for t in 0..2pi
point ((3 + cos(p*pi/180))*cos(q*pi/180), (3 + cos(p*pi/180))*sin(q*pi/180), sin(p*pi/180))
```

This is a **torus**: $`((3 + \cos p)\cos t, (3 + \cos p)\sin t, \sin p)`$. The angle $`t`$ takes you around the long way, and $`p`$ around the tube.

## A small collection

| Surface | With two letters |
|---|---|
| a graph $`z = f(x, y)`$ | $`(x, y, f(x, y))`$ |
| a tube around the z-axis, radius $`R`$ | $`(R\cos t, R\sin t, z)`$ |
| a cone $`z = r`$ | $`(r\cos t, r\sin t, r)`$ |
| a round bowl $`z = r^2`$ | $`(r\cos t, r\sin t, r^2)`$ |
| a sphere, radius $`R`$ | $`(R\sin p\cos t, R\sin p\sin t, R\cos p)`$ |

You know all the letters: they're the ones from polar, cylindrical and spherical coordinates ([MV44](/tracks/multivariable-calculus/mv44-cans-and-cones), [MV45](/tracks/multivariable-calculus/mv45-the-layers-of-a-ball)). For a tube, the distance $`r`$ is fixed. For a sphere, the distance from the middle is. Fix one of three letters, and two are left. That's a surface.

## A flat piece

A plane through a point with two arrows in it ([PC24](/tracks/precalculus/pc24-planes)) is a surface with two letters as well: start at the point, go $`u`$ times along the first arrow, and $`v`$ times along the second one.

**Example.** The plane through $`(1, 0, 0)`$, $`(0, 1, 0)`$ and $`(0, 0, 1)`$. The arrows from the first point are $`(-1, 1, 0)`$ and $`(-1, 0, 1)`$. So it's

```math
(1 - u - v, u, v)
```

## Which part of it?

The ranges of the letters cut out a piece. For $`p`$ from 0 to $`\frac{\pi}{2}`$, you get the upper half of a sphere, and for $`t`$ from 0 to $`\pi`$ the half with $`y \ge 0`$. This is why surfaces with letters are so handy: the borders are plain numbers.

> [!PITFALL]
> There are many ways to give the same surface letters, like there are many ways to run along a path. A surface isn't its formula. Look at the shape first.

> [!TIP]
> The [graph tool](/math) draws surfaces if there's a line such as `view: 35, 25`. Try `surface ((3 + cos(v))*cos(u), (3 + cos(v))*sin(u), sin(v)) for u in 0..2pi, v in 0..2pi`.

## Practice

1. Which point of $`(r\cos t, r\sin t, r^2)`$ belongs to $`r = 2`$ and $`t = \frac{\pi}{2}`$?
2. Write this surface as a formula for $`z`$, with $`x`$ and $`y`$.
3. Describe the tube around the z-axis with the radius 3. Use $`t`$ and $`z`$.
4. Which point of the sphere with the radius 2 belongs to $`p = \frac{\pi}{2}`$ and $`t = 0`$?
5. Describe the plane $`z = 4 - x - 2y`$ with $`x`$ and $`y`$.
6. Describe the cone $`z = \sqrt{x^2 + y^2}`$. Use $`r`$ and $`t`$.
7. A plane goes through $`(1, 0, 0)`$, $`(0, 2, 0)`$ and $`(0, 0, 3)`$. Start at the first point, and use $`u`$ for the arrow to the second one, and $`v`$ for the arrow to the third one.
8. On the unit sphere, you hold $`p = \frac{\pi}{6}`$ still, and $`t`$ runs. How large is the radius of this circle?
9. How far from the z-axis is the point of the torus above that's furthest away?

:::solution Answers
1. $`(0, 2, 4)`$
2. $`z = x^2 + y^2`$. $`r^2`$ is the square of the distance from the axis.
3. $`(3\cos t, 3\sin t, z)`$
4. $`(2, 0, 0)`$. On the equator
5. $`(x, y, 4 - x - 2y)`$
6. $`(r\cos t, r\sin t, r)`$
7. $`(1 - u - v, 2u, 3v)`$. The arrows are $`(-1, 2, 0)`$ and $`(-1, 0, 3)`$.
8. $`\frac{1}{2}`$. It's $`\sin p`$.
9. $`4`$. $`3 + 1`$
:::

## Self-check

> [!CHECK]
> - Why does a surface need two letters?
> - What do you see if you hold one of them still?
> - How do you get the letters for a sphere from spherical coordinates?

## Checkpoint

Hold one letter, move the other one: that gives an arrow along the surface. Two such arrows, one cross product, and you know which way is straight out. [MV70](/tracks/multivariable-calculus/mv70-straight-out-of-the-surface).
