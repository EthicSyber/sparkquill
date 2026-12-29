---
title: "MV75: The soap film"
group: "Unit 5: Flux and the big theorems"
summary: Stokes' theorem: Green's theorem on a bent surface.
---
## What you'll learn

- what Stokes' theorem says
- how to use it from both sides
- why it's Green's theorem once more

## Blow into the film

Dip a wire ring into soapy water, and there's a flat film in it. In the plane, you know what holds: the walk around the wire is the curl, added up inside ([MV65](/tracks/multivariable-calculus/mv65-what-the-edge-knows)). Now blow carefully. The film bulges, but the wire is still the same.

```graph
alt: A wire ring on the ground, and a soap film that bulges up from it like a dome. A slider changes how far it bulges.
title: One wire, many films
slider a = 35 (0..360 step 5)
view: a, 25
x: -2.6..2.6
y: -1.2..2.3
slider h = 1.2 (-1.5..1.5 step 0.1)
surface (1.5v*cos(u), 1.5v*sin(u), h*(1 - v^2)) for u in 0..2pi, v in 0..1
curve (1.5cos(t), 1.5sin(t), 0) for t in 0..2pi "wire"
axes 2.2
```

Cut the bent film into tiny boxes, and walk around each of them. In the middle, everything cancels again, and only the wire is left. For a tiny box in space, the walk around it is the curl along the normal: the little wheel sits **on the film**, with its axis straight out. So

> **Stokes' theorem: $`\oint_C \vec{F} \cdot d\vec{r} = \iint_S (\nabla \times \vec{F}) \cdot \vec{n} \, dS`$, where $`C`$ is the edge of $`S`$.**

On the left, there's the help on the way around the edge. On the right, there's the flux of the curl through the surface. The edge runs as in [MV73](/tracks/multivariable-calculus/mv73-which-side-is-out): head along the normal, surface on the left.

If the surface lies flat on the ground, the normal is $`(0, 0, 1)`$, and only $`Q_x - P_y`$ is left. That's Green's theorem.

## Check it on a dome

$`\vec{F} = (-y, x, z)`$ and the dome $`(r\cos t, r\sin t, 1 - r^2)`$, normal up.

**The edge** is the unit circle on the ground: $`(\cos t, \sin t, 0)`$. The field on it is the velocity, so the integral is the length, $`2\pi`$.

**The film.** The curl is $`(0, 0, 2)`$, a steady flow straight up. Only the shadow counts, a disk with the area $`\pi`$. So the flux is $`2\pi`$, too.

## Three sides in one go

$`\vec{F} = (z, x, y)`$ around the triangle with the corners $`(1, 0, 0)`$, $`(0, 1, 0)`$ and $`(0, 0, 1)`$. That's three straight ways. Or: the curl is $`(1, 1, 1)`$, the normal of the plane is $`(1, 1, 1)`$ as well, and the dot product is 3. Times the area $`\frac{1}{2}`$ on the ground, that's $`\frac{3}{2}`$.

> [!PITFALL]
> Stokes needs the flux of the **curl**, not the one of the field. And the edge has to be the **whole** edge: a tube without lids has two of them.

> [!TIP]
> `stokes((-y, x, z), (r*cos(t), r*sin(t), 1 - r^2), (r, 0, 1), (t, 0, 2pi))` ([try it](/math#stokes%28%28-y%2C%20x%2C%20z%29%2C%20%28r%2Acos%28t%29%2C%20r%2Asin%28t%29%2C%201%20-%20r%5E2%29%2C%20%28r%2C%200%2C%201%29%2C%20%28t%2C%200%2C%202pi%29%29)) finds the curl and its flux.

## Practice

How large is the integral once around the edge? Seen from above, it runs counterclockwise.

1. $`(-y, x, 0)`$, around the dome $`(r\cos t, r\sin t, 1 - r^2)`$ for $`r`$ from 0 to 1?
2. $`(2x, 2y, 2z)`$, around any film?
3. $`(-y, x, 0)`$, around the circle with the radius 3 at the height 4?
4. $`(y, z, x)`$, around the unit circle on the ground?
5. $`(-y^3, x^3, z^3)`$, around the unit circle on the ground?
6. $`(0, 0, xy)`$, around the unit circle on the ground?
7. The curl is $`(0, 0, 5)`$ everywhere. A loop on the ground has the area 2 inside?
8. The curl is $`(0, 0, 5)`$ everywhere. A loop in an upright wall has the area 2 inside?
9. $`(z, x, y)`$, around the triangle with the corners $`(2, 0, 0)`$, $`(0, 2, 0)`$ and $`(0, 0, 2)`$?

:::solution Answers
1. $`2\pi`$
2. $`0`$. It's a gradient, so it has no curl.
3. $`18\pi`$. The curl is $`(0, 0, 2)`$, and the disk has the area $`9\pi`$.
4. $`-\pi`$. The curl is $`(-1, -1, -1)`$, and the normal is $`(0, 0, 1)`$.
5. $`\frac{3\pi}{2}`$. The curl is $`(0, 0, 3x^2 + 3y^2)`$.
6. $`0`$. On the ground, the field is upright, at a right angle to the way.
7. $`10`$. $`5 \cdot 2`$
8. $`0`$. The normal lies flat, and nothing goes through.
9. $`6`$. The triangle is 4 times as large as the one above.
:::

## Self-check

> [!CHECK]
> - What's on the two sides of Stokes' theorem?
> - Why is Green's theorem a special case?
> - Which way does the edge run?

## Checkpoint

The film can bulge up, down or sideways, and the wire doesn't change. So every film gives the same? Yes, and that's a gift: [MV76](/tracks/multivariable-calculus/mv76-any-film-will-do).
