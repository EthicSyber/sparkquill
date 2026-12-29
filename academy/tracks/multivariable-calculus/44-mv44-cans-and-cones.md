---
title: "MV44: Cans and cones"
group: "Unit 3: Double and triple integrals"
summary: Polar coordinates with a height: for everything that's round around an axis.
---
## What you'll learn

- how to use cylindrical coordinates
- how to find the volume of cones, bowls and drilled balls
- a surprising fact about a ball with a hole

## Polar with an elevator

Take polar coordinates for the ground, and leave the height as it is:

```math
x = r\cos t \qquad y = r\sin t \qquad z = z \qquad dV = r \, dz \, dr \, dt
```

These are **cylindrical coordinates**. Here, $`r`$ is the distance from the **z-axis**. The extra $`r`$ is the same as before, because the bottom of a small piece is the same as before.

Many surfaces get simpler:

| Surface | In $`x`$, $`y`$, $`z`$ | In $`r`$, $`t`$, $`z`$ |
|---|---|---|
| tube | $`x^2 + y^2 = 4`$ | $`r = 2`$ |
| cone | $`z = \sqrt{x^2 + y^2}`$ | $`z = r`$ |
| bowl | $`z = x^2 + y^2`$ | $`z = r^2`$ |
| sphere | $`x^2 + y^2 + z^2 = 9`$ | $`r^2 + z^2 = 9`$ |

## A funnel

How much fits into the funnel $`z = r`$, up to the height 2?

```graph
alt: A funnel z = r under a flat lid at the height 2. Its shadow on the ground is a disk with the radius 2.
slider a = 35 (0..360 step 5)
view: a, 25, 0.9
x: -3.0..3.0
y: -1.4..2.8
surface (v*cos(u), v*sin(u), v) for u in 0..2pi, v in 0..2
curve (2cos(t), 2sin(t), 2) for t in 0..2pi
axes 2.6, 2.6, 2.8
```

**The stroke** goes in at the funnel, $`z = r`$, and out at the lid, $`z = 2`$. **The shadow** is a disk with the radius 2.

```math
\int_0^{2\pi} \int_0^2 \int_r^2 r \, dz \, dr \, dt = 2\pi \int_0^2 (2r - r^2) \, dr = 2\pi \left( 4 - \frac{8}{3} \right) = \frac{8\pi}{3}
```

That's $`\frac{1}{3} \cdot \pi \cdot 2^2 \cdot 2`$, the formula from geometry ([GE59](/tracks/geometry/ge59-pyramids-and-cones)). It isn't a rule to learn by heart anymore. You can work it out.

## A ball with a hole

Drill a hole with the radius 3 straight through the middle of a ball with the radius 5. What's left?

A stroke goes from the lower half of the sphere, $`z = -\sqrt{25 - r^2}`$, to the upper half. The shadow is a ring from $`r = 3`$ to $`r = 5`$:

```math
2\pi \int_3^5 2\sqrt{25 - r^2} \; r \, dr = 2\pi \left[ -\frac{2}{3} (25 - r^2)^{3/2} \right]_3^5 = 2\pi \cdot \frac{2}{3} \cdot 64 = \frac{256\pi}{3}
```

The hole is $`2\sqrt{25 - 9} = 8`$ high, and only this 8 is left in the result: a ring of the height $`h`$ has the volume $`\frac{\pi h^3}{6}`$, **no matter how large the ball was**. If you drill an orange and the Earth so that both rings are 5 cm high, the same amount is left over.

> [!PITFALL]
> Look for the lower limit of $`z`$. It's tempting to start at 0. But inside the funnel, the stroke starts at the funnel's side, not on the ground. From 0 to $`r`$ is the space **below** the funnel.

> [!TIP]
> `incylinder(1, (z, r, 2), (r, 0, 2), (t, 0, 2pi))` ([try it](/math#incylinder%281%2C%20%28z%2C%20r%2C%202%29%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%202pi%29%29)) adds the $`r`$ for you.

## Practice

1. What's $`x^2 + y^2 + z`$ in cylindrical coordinates?
2. What's the upper half of the sphere $`x^2 + y^2 + z^2 = 9`$, as $`z = ...`$ with $`r`$?
3. How much space is between the bowl $`z = r^2`$ and the lid $`z = 9`$?
4. A cone has the radius 3 and the height 4. How large is its volume?
5. Integrate $`z`$ over a can with the radius 1, from $`z = 0`$ to $`z = 2`$.
6. A solid can has the radius 2, the height 3 and the density 1. How large is its moment of inertia around the z-axis?
7. How large is $`\iiint z \, dV`$ for the funnel from the lesson?
8. How high is the balance point of the funnel, if it's filled up to the lid?
9. A ball gets drilled, and the ring that's left is 6 cm high. How large is its volume, in cm³?

:::solution Answers
1. $`r^2 + z`$. $`z`$ stays as it is.
2. $`\sqrt{9 - r^2}`$. Solve for $`z`$.
3. $`\frac{81\pi}{2}`$. $`2\pi \int_0^3 (9 - r^2) r \, dr`$
4. $`12\pi`$. $`\frac{1}{3} \cdot 9\pi \cdot 4`$
5. $`2\pi`$. $`\pi \cdot \int_0^2 z \, dz`$
6. $`24\pi`$. $`3 \cdot 2\pi \int_0^2 r^3 \, dr = 3 \cdot 2\pi \cdot 4`$
7. $`4\pi`$. $`2\pi \int_0^2 \frac{4 - r^2}{2} \, r \, dr`$
8. $`\frac{3}{2}`$. $`4\pi`$ divided by $`\frac{8\pi}{3}`$. It's a quarter of the height below the lid.
9. $`36\pi`$. $`\frac{216\pi}{6}`$
:::

## Self-check

> [!CHECK]
> - What does $`r`$ mean in space?
> - Which two surfaces does the stroke meet in a funnel?
> - Why does the size of the drilled ball not matter?

## Checkpoint

Cylindrical coordinates are for things with an axis. A ball has no special axis, only a middle. It gets coordinates of its own: [MV45](/tracks/multivariable-calculus/mv45-the-layers-of-a-ball).
