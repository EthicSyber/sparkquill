---
title: "MV70: Straight out of the surface"
group: "Unit 5: Flux and the big theorems"
summary: Two arrows along the surface, and the cross product of them.
---
## What you'll learn

- how to find arrows that lie along a surface
- how to get the normal from them
- how to find the plane that touches

## Two arrows along the surface

On a surface $`\vec{r}(u, v)`$, let only $`u`$ grow. Then you run along a curve, and its velocity is the derivative $`\vec{r}_u`$. Do the same with $`v`$, and you get $`\vec{r}_v`$. Both arrows lie along the surface.

The cross product stands at a right angle to both of them ([PC23](/tracks/precalculus/pc23-the-cross-product)). So it stands at a right angle to the surface:

> **The normal is $`\vec{r}_u \times \vec{r}_v`$.**

```graph
alt: The dome z = 2 - x² - y², with two arrows along the surface at one point, and a third one that sticks straight out.
title: Two arrows along, one straight out
slider a = 55 (0..360 step 5)
view: a, 20
x: -2.6..2.6
y: -1.1..3.2
slider b = 0.6 (0..1.2 step 0.1)
surface (v*cos(u), v*sin(u), 2 - v^2) for u in 0..2pi, v in 0..1.4
point (b, 0, 2 - b^2)
vector (b, 0, 2 - b^2) (b + 0.7, 0, 2 - b^2 - 1.4b)
vector (b, 0, 2 - b^2) (b, 0.9, 2 - b^2)
vector (b, 0, 2 - b^2) (b + 2b*0.6, 0, 2 - b^2 + 0.6)
text (b + 0.95, 0, 2 - b^2 - 1.9b) "along r"
text (b, 1.25, 2 - b^2) "along t"
text (b + 1.6b, 0, 2 - b^2 + 0.85) "out"
axes 2.2, 2.2, 2.8
```

## The normal of a graph

For $`(x, y, f(x, y))`$, the arrows are $`(1, 0, f_x)`$ and $`(0, 1, f_y)`$. Their cross product is

```math
(-f_x, -f_y, 1)
```

That's worth remembering. The 1 at the end says that it always points up. On the ground, it points straight downhill, against the gradient.

## The normal of a sphere

$`(R\sin p\cos t, R\sin p\sin t, R\cos p)`$ has the arrows

- for $`p`$: $`(R\cos p\cos t, R\cos p\sin t, -R\sin p)`$
- for $`t`$: $`(-R\sin p\sin t, R\sin p\cos t, 0)`$

The cross product looks long, but in the end it's $`R\sin p`$ times the point itself. Of course: on a sphere, straight out is away from the middle.

## The plane that touches

A point and a normal are all you need for a plane ([PC24](/tracks/precalculus/pc24-planes)). On the bowl $`(x, y, x^2 + y^2)`$ above $`(1, 0)`$, the point is $`(1, 0, 1)`$, and the normal is $`(-2, 0, 1)`$. So the plane is $`-2x + z = -1`$. It's the tangent plane from [MV7](/tracks/multivariable-calculus/mv07-a-plane-that-touches), found in another way. But now it also works for spheres and tubes, where $`z`$ isn't a function.

> [!PITFALL]
> $`\vec{r}_u \times \vec{r}_v`$ and $`\vec{r}_v \times \vec{r}_u`$ point to opposite sides. Both are normals. For now, either will do, but soon the side will matter.

> [!TIP]
> `surfacenormal((r*cos(t), r*sin(t), r^2), (1, 0))` ([try it](/math#surfacenormal%28%28r%2Acos%28t%29%2C%20r%2Asin%28t%29%2C%20r%5E2%29%2C%20%281%2C%200%29%29)) gives the normal at one point, and the plane that touches there. It takes the letters in the order of the alphabet.

## Practice

Take the letters in the order of the alphabet.

1. What's the normal of $`(x, y, x^2 + y^2)`$?
2. And at $`x = 1`$, $`y = 2`$?
3. What's the normal of the tube $`(\cos t, \sin t, z)`$?
4. What's the normal of the cone $`(r\cos t, r\sin t, r)`$?
5. What's the normal of $`(x, y, 4 - x - 2y)`$?
6. What's the normal of $`(u + v, u - v, uv)`$ at $`u = 1`$, $`v = 2`$?
7. Which plane touches $`(x, y, x^2 + y^2)`$ at $`(1, 2, 5)`$?
8. How long is the normal of $`(x, y, 2x + 2y)`$?
9. What's the normal of the unit sphere $`(\sin p\cos t, \sin p\sin t, \cos p)`$ at $`p = \frac{\pi}{2}`$, $`t = 0`$?

:::solution Answers
1. $`(-2x, -2y, 1)`$
2. $`(-2, -4, 1)`$
3. $`(\cos t, \sin t, 0)`$. Away from the axis, and flat
4. $`(-r\cos t, -r\sin t, r)`$. It points up and in.
5. $`(1, 2, 1)`$. The same as in the equation $`x + 2y + z = 4`$
6. $`(3, 1, -2)`$. The arrows are $`(1, 1, 2)`$ and $`(1, -1, 1)`$.
7. $`2x + 4y - z = 5`$
8. $`3`$. $`\sqrt{4 + 4 + 1}`$
9. $`(1, 0, 0)`$. Straight out at the equator
:::

## Self-check

> [!CHECK]
> - How do you get two arrows that lie along a surface?
> - Why is their cross product a normal?
> - What's the normal of a graph?

## Checkpoint

The direction of this arrow says which way is out. But look at its length, too: it says how large a small piece of the surface is. [MV71](/tracks/multivariable-calculus/mv71-how-much-paint).
