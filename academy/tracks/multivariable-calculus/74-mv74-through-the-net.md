---
title: "MV74: Through the net"
group: "Unit 5: Flux and the big theorems"
summary: Flux through a surface: how much of a field goes through it.
---
## What you'll learn

- how to calculate the flux through a surface
- why no root is left in the end
- when you can see the flux without calculating

## Only what goes straight through

Hold a net into a river. If you hold it across, a lot of water goes through. If you turn it along the stream, nothing does. Again, only the part along the normal counts:

> **The flux through a surface is $`\iint_S \vec{F} \cdot \vec{n} \, dS`$.**

Now something nice happens. $`\vec{n}`$ is $`\vec{r}_u \times \vec{r}_v`$, divided by its length. And $`dS`$ is $`du \, dv`$, times the same length. The length cancels:

```math
\iint \vec{F} \cdot (\vec{r}_u \times \vec{r}_v) \, du \, dv
```

No root anywhere. Flux is easier than area!

## An example

$`\vec{F} = (x, y, z)`$ through the part of the plane $`z = 1 - x - y`$ with $`x, y, z \ge 0`$, upward. The normal is $`(1, 1, 1)`$. On the plane, the dot product is $`x + y + (1 - x - y) = 1`$. So the flux is the area of the triangle on the ground: $`\frac{1}{2}`$.

## Look before you calculate

**Straight out.** $`(x, y, z)`$ on a sphere with the radius 2 points straight out, with the length 2. So the flux is $`2 \cdot 16\pi = 32\pi`$.

**Along the surface.** $`(-y, x, 0)`$ turns around the z-axis. On a sphere, it runs along the surface everywhere. So the flux is 0.

**A steady flow.** $`(0, 0, 1)`$ goes straight up. How much goes through the net $`(r\cos t, r\sin t, 1 - r^2)`$?

```graph
alt: A paraboloid as a net, and a steady flow from below, shown by upright arrows. All that goes through the net also goes through the disk below it.
title: Through the net
slider a = 35 (0..360 step 5)
view: a, 25
x: -1.9..1.9
y: -0.9..2.0
surface (v*cos(u), v*sin(u), 1 - v^2) for u in 0..2pi, v in 0..1
curve (cos(t), sin(t), 0) for t in 0..2pi
vector (0.5, 0, 0) (0.5, 0, 1.5)
vector (-0.5, 0, 0) (-0.5, 0, 1.5)
vector (0, 0.5, 0) (0, 0.5, 1.5)
vector (0, -0.5, 0) (0, -0.5, 1.5)
axes 1.6, 1.6, 1.9
```

All that goes through the net went through the disk below it before. So it's $`\pi`$, the area of the disk. In a steady flow, only the **shadow** counts.

> [!PITFALL]
> The sign belongs to the side. $`32\pi`$ out of the sphere is $`-32\pi`$ into it. Say which one you mean.

> [!TIP]
> `flux((x, y, z), (x, y, 1 - x - y), (y, 0, 1 - x), (x, 0, 1))` ([try it](/math#flux%28%28x%2C%20y%2C%20z%29%2C%20%28x%2C%20y%2C%201%20-%20x%20-%20y%29%2C%20%28y%2C%200%2C%201%20-%20x%29%2C%20%28x%2C%200%2C%201%29%29)) takes the letters in the order of the alphabet. The steps show the normal, so you can check the side.

## Practice

1. $`(0, 0, 3)`$ upward through a flat disk with the radius 2?
2. $`(x, y, z)`$ out of the unit sphere?
3. $`(x, y, 0)`$ out through the tube $`(\cos t, \sin t, z)`$ for $`z`$ from 0 to 2?
4. $`(0, 0, 1)`$ out through the same tube?
5. $`(0, 0, z)`$ upward through $`(r\cos t, r\sin t, r^2)`$ for $`r`$ from 0 to 1?
6. $`(y, -x, 0)`$ out of the unit sphere?
7. Rain falls with $`(0, 0, -5)`$. How much goes down through an umbrella that's the upper half of the unit sphere?
8. $`(x, 0, 0)`$ out of the unit sphere?
9. $`(1, 2, 3)`$ upward through the part of the plane $`z = 1 - x - y`$ with $`x, y, z \ge 0`$?

:::solution Answers
1. $`12\pi`$. $`3 \cdot 4\pi`$
2. $`4\pi`$. The length is 1, straight out.
3. $`4\pi`$. The length is 1, and the area is $`4\pi`$.
4. $`0`$. It runs along the tube.
5. $`\frac{\pi}{2}`$. $`2\pi \int_0^1 r^2 \cdot r \, dr`$
6. $`0`$. It turns along the sphere.
7. $`5\pi`$. Only the shadow counts, a disk with the area $`\pi`$.
8. $`\frac{4\pi}{3}`$. It's $`\iint x^2 \, dS`$, a third of the area.
9. $`3`$. $`(1 + 2 + 3) \cdot \frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - Which part of the field counts for the flux?
> - Why does the root disappear?
> - What does only depend on the shadow, and when?

## Checkpoint

You can walk around the edge of a surface, and you can count what goes through it. In the plane, Green put the two together. Now bend the plane. [MV75](/tracks/multivariable-calculus/mv75-the-soap-film).
