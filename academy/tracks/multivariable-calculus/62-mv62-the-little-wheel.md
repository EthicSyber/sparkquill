---
title: "MV62: The little wheel"
group: "Unit 4: Curves and vector fields"
summary: Curl: does the field make a small wheel spin?
---
## What you'll learn

- what the curl of a field is
- how to calculate it in the plane and in space
- how it fits together with gradients

## A wheel in the water

Put a tiny paddle wheel into a stream, with its axis fixed. The water pushes its paddles. If it pushes harder on one side than on the other, the wheel spins.

```graph
alt: The field (y, 0): layers that slide over each other. A small wheel on the axis is pushed to the right above and to the left below, so it spins clockwise.
title: Straight water, spinning wheel
x: -3..3
y: -2.2..2.2
size: equal
slider b = 0 (0..360 step 10)
arrows (y, 0)
curve (0.7cos(t), 0.7sin(t)) for t in 0..2pi
segment (0.7cos(b*pi/180), -0.7sin(b*pi/180)) (-0.7cos(b*pi/180), 0.7sin(b*pi/180))
segment (0.7sin(b*pi/180), 0.7cos(b*pi/180)) (-0.7sin(b*pi/180), -0.7cos(b*pi/180))
```

All the water here flows straight, to the right or to the left. And still, the wheel spins, because the water above is faster than the water below. So "it goes around" and "it spins" are two different things.

## In the plane

When does a wheel spin counterclockwise? If the upward push grows to the right ($`Q_x > 0`$), and if the push to the right gets smaller upward ($`P_y < 0`$):

> **In the plane, the curl is $`Q_x - P_y`$. If it's positive, a small wheel spins counterclockwise.**

You know this number. It's the difference from the cross test ([MV58](/tracks/multivariable-calculus/mv58-the-cross-test)). A gradient has the curl 0, everywhere.

- $`(-y, x)`$: $`1 - (-1) = 2`$. A turning disk. The wheel spins the same everywhere, not only in the middle.
- $`(y, 0)`$: $`0 - 1 = -1`$. The wheel spins clockwise.
- $`(x, y)`$: $`0 - 0 = 0`$. The water spreads, but nothing spins.

A point on a disk that turns with the angular speed $`w`$ has the velocity $`(-wy, wx)`$. The curl is $`2w`$: **twice the angular speed**.

## In space

A wheel can have its axis in any direction. So the curl is an **arrow**: hold the axis along it, and the wheel spins fastest. Its direction follows the right-hand rule ([PC23](/tracks/precalculus/pc23-the-cross-product)). Written with $`\nabla`$, it's a cross product:

```math
\nabla \times \vec{F} = (R_y - Q_z, P_z - R_x, Q_x - P_y)
```

The last part is the one from the plane: the axis points up. The other two are the same for the other axes.

**Example.** $`\vec{F} = (yz, x^2, xz)`$. The parts are $`0 - 0`$, $`y - z`$ and $`2x - z`$. So the curl is $`(0, y - z, 2x - z)`$.

## Two rules worth knowing

- **The curl of a gradient is 0.** A hill has no whirls.
- **The divergence of a curl is 0.** Whirls have no sources.

Both come from the same fact: the order of two derivatives doesn't matter ([MV6](/tracks/multivariable-calculus/mv06-slopes-of-slopes)).

> [!PITFALL]
> A field can go around in circles and have the curl 0. In $`(\frac{-y}{x^2 + y^2}, \frac{x}{x^2 + y^2})`$, the water runs around the origin, but a small wheel only drifts along and doesn't spin. The inner side is faster, and the bend is just right to make up for it. All the spinning is in the hole.

> [!TIP]
> `curl((y*z, x^2, x*z))` ([try it](/math#curl%28%28y%2Az%2C%20x%5E2%2C%20x%2Az%29%29)) shows the three parts, and `curl((-y, x))` ([try it](/math#curl%28%28-y%2C%20x%29%29)) gives the number in the plane.

## Practice

1. What's the curl of $`(-y, x)`$?
2. What's the curl of $`(3y, x)`$?
3. What's the curl of $`(x^2, y^2)`$?
4. What's the curl of $`(xy, x^2)`$, as a formula?
5. A disk turns so that the velocity is $`(-3y, 3x)`$. How large is the curl?
6. What's the curl of $`(-y, x, 0)`$ in space?
7. What's the curl of $`(z, x, y)`$?
8. What's the curl of $`(0, 0, xy)`$?
9. What's the curl of the gradient of $`x^2 yz`$?

:::solution Answers
1. $`2`$
2. $`-2`$. $`1 - 3`$. It spins clockwise.
3. $`0`$. It's a gradient.
4. $`x`$. $`2x - x`$
5. $`6`$. Twice the angular speed
6. $`(0, 0, 2)`$. The axis points up.
7. $`(1, 1, 1)`$
8. $`(x, -y, 0)`$
9. $`(0, 0, 0)`$. It's 0 for every gradient.
:::

## Self-check

> [!CHECK]
> - Why does the wheel spin in water that flows straight?
> - Why is the curl a number in the plane, and an arrow in space?
> - What's the curl of a gradient, and why?

## Checkpoint

Derivatives of a field, integrals along a curve, potentials: time to sort them. [MV63](/tracks/multivariable-calculus/mv63-read-a-field).
