---
title: "MV77: Shut the box"
group: "Unit 5: Flux and the big theorems"
summary: Gauss's theorem: what flows out of a solid comes from inside.
---
## What you'll learn

- what Gauss's theorem says
- how it turns six integrals into one
- how to find a volume from its surface

## Boxes again

The flux out of a tiny box is the divergence, times its volume ([MV61](/tracks/multivariable-calculus/mv61-sources-and-sinks)). Put two boxes side by side. What leaves one through the wall in the middle enters the other one.

```graph
alt: Two boxes side by side. Arrows go out of both. On the side that they share, the two arrows point against each other.
title: What leaves one box enters the next
slider a = 20 (0..360 step 5)
view: a, 25
x: -3.2..3.2
y: -1.2..2.4
polygon (0, 0, 0) (1, 0, 0) (1, 1, 0) (0, 1, 0)
polygon (0, 0, 0) (1, 0, 0) (1, 0, 1) (0, 0, 1)
polygon (0, 0, 1) (1, 0, 1) (1, 1, 1) (0, 1, 1)
polygon (0, 1, 0) (1, 1, 0) (1, 1, 1) (0, 1, 1)
polygon (0, 1, 0) (1, 1, 0) (1, 2, 0) (0, 2, 0)
polygon (0, 1, 1) (1, 1, 1) (1, 2, 1) (0, 2, 1)
polygon (0, 2, 0) (1, 2, 0) (1, 2, 1) (0, 2, 1)
vector (0.5, 0.7, 0.35) (0.5, 1.25, 0.35)
vector (0.5, 1.3, 0.65) (0.5, 0.75, 0.65)
vector (0.5, 2, 0.5) (0.5, 2.7, 0.5)
vector (0.5, 0, 0.5) (0.5, -0.7, 0.5)
vector (0.5, 0.5, 1) (0.5, 0.5, 1.6)
vector (0.5, 1.5, 1) (0.5, 1.5, 1.6)
```

It cancels, as always. Only the outside of the whole pile is left. A million tiny boxes make any solid you like:

> **Gauss's theorem: $`\iint_S \vec{F} \cdot \vec{n} \, dS = \iiint_V (P_x + Q_y + R_z) \, dV`$, where $`S`$ is the whole surface of $`V`$, with the normal pointing out.**

It's also called the **divergence theorem**. It's the flux form of Green's theorem ([MV67](/tracks/multivariable-calculus/mv67-count-the-taps)), one dimension higher.

## Six sides, one integral

$`\vec{F} = (x^2, y^2, z^2)`$ out of the cube with $`0 \le x, y, z \le 1`$. A cube has six sides, so there are six integrals. Or just one: the divergence is $`2x + 2y + 2z`$. Each part gives $`\int_0^1 2x \, dx = 1`$, so it's 3.

## A ball

$`\vec{F} = (x^3, y^3, z^3)`$ out of the unit ball. The divergence is $`3(x^2 + y^2 + z^2) = 3r^2`$. In spherical coordinates, that's

```math
\int_0^{2\pi} \int_0^{\pi} \int_0^1 3r^2 \cdot r^2 \sin p \, dr \, dp \, dt = 4\pi \cdot \frac{3}{5} = \frac{12\pi}{5}
```

## The volume from the outside

$`(x, y, z)`$ has the divergence 3. So the flux out of any solid is three times its volume:

```math
V = \frac{1}{3} \iint_S (x, y, z) \cdot \vec{n} \, dS
```

It's the planimeter in space. A computer that knows only the triangles on the surface of a 3D model finds the volume like that: a 3D printer needs to know how much plastic it takes.

## Close it first

The theorem needs a **closed** surface. If you want the flux through a dome without a floor, close it with a disk, use Gauss, and take away what goes through the disk. Often that's still easier.

> [!PITFALL]
> A tube without lids isn't closed. Neither is the graph of a function. If there's an edge, Gauss doesn't work yet.

> [!TIP]
> `outflow((x^2, y^2, z^2), (z, 0, 1), (y, 0, 1), (x, 0, 1))` ([try it](/math#outflow%28%28x%5E2%2C%20y%5E2%2C%20z%5E2%29%2C%20%28z%2C%200%2C%201%29%2C%20%28y%2C%200%2C%201%29%2C%20%28x%2C%200%2C%201%29%29)) works with a box, and with round coordinates: `outflow((x^3, y^3, z^3), (r, 0, 1), (p, 0, pi), (t, 0, 2pi))` ([try it](/math#outflow%28%28x%5E3%2C%20y%5E3%2C%20z%5E3%29%2C%20%28r%2C%200%2C%201%29%2C%20%28p%2C%200%2C%20pi%29%2C%20%28t%2C%200%2C%202pi%29%29)).

## Practice

How much flows out?

1. $`(x, y, z)`$ and the ball with the radius 2?
2. $`(x, y, z)`$ and a cube with the side 1?
3. $`(-y, x, 5)`$ and any solid?
4. $`(x, y, z^2)`$ and the can with the radius 2, from $`z = 0`$ to $`z = 3`$?
5. $`(0, 0, z)`$ and the solid with the corners $`(0, 0, 0)`$, $`(1, 0, 0)`$, $`(0, 1, 0)`$ and $`(0, 0, 1)`$?
6. $`(xy, yz, zx)`$ and the cube with $`0 \le x, y, z \le 1`$?
7. $`(x, y, z)`$ has the flux 12 out of a solid. How large is its volume?
8. $`(x, y, z)`$ and a can with the radius 1, from $`z = 0`$ to $`z = 1`$?
9. How much of it goes through the side of this can, without the lid and the bottom?

:::solution Answers
1. $`32\pi`$. $`3 \cdot \frac{4}{3}\pi \cdot 8`$
2. $`3`$
3. $`0`$. The divergence is 0.
4. $`60\pi`$. $`\int_0^3 (2 + 2z) \, dz = 15`$, times the area $`4\pi`$
5. $`\frac{1}{6}`$. The divergence is 1, so it's the volume.
6. $`\frac{3}{2}`$. $`y + z + x`$, and each part gives $`\frac{1}{2}`$.
7. $`4`$. $`12 \div 3`$
8. $`3\pi`$
9. $`2\pi`$. Through the lid goes $`1 \cdot \pi`$, and through the bottom nothing.
:::

## Self-check

> [!CHECK]
> - Why does nothing count at a wall between two boxes?
> - What do you do if the surface isn't closed?
> - How do you find a volume with a flux?

## Checkpoint

One field is waiting for this theorem: the one of gravity and electric charges. It has a hole in the middle. [MV78](/tracks/multivariable-calculus/mv78-only-whats-inside-counts).
