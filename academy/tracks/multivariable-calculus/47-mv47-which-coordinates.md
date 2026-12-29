---
title: "MV47: Which coordinates"
group: "Unit 3: Double and triple integrals"
summary: One look at the region, one look at the function, and then the right tool.
---
## What you'll learn

- how to choose coordinates and an order
- how the same volume looks in two kinds of coordinates
- what this unit was all about

## Look twice

First look at the **region**, then at the **function**:

| What you see | What to take | Factor | Lesson |
|---|---|---|---|
| straight sides, or graphs of functions | $`x`$ and $`y`$, strokes | 1 | [MV35](/tracks/multivariable-calculus/mv35-borders-that-bend) |
| no antiderivative for the inner letter | the other order | 1 | [MV36](/tracks/multivariable-calculus/mv36-turn-it-around) |
| a disk, a ring, $`x^2 + y^2`$ | $`r`$ and $`t`$ | $`r`$ | [MV38](/tracks/multivariable-calculus/mv38-round-regions) |
| a solid with an axis: can, funnel, bowl | $`r`$, $`t`$ and $`z`$ | $`r`$ | [MV44](/tracks/multivariable-calculus/mv44-cans-and-cones) |
| a ball, a shell, a cone up to a sphere | $`r`$, $`p`$ and $`t`$ | $`r^2 \sin p`$ | [MV45](/tracks/multivariable-calculus/mv45-the-layers-of-a-ball) |
| an ellipse, a slanted region | $`u`$ and $`v`$ of your own | $`J`$, without its sign | [MV46](/tracks/multivariable-calculus/mv46-the-stretching-factor) |

And before anything else: **is there a symmetry?** If the function is $`x`$ and the region is the same on the left and on the right, the answer is 0, and you're done.

## One volume, two ways

A scoop of ice cream: above the funnel $`z = \sqrt{x^2 + y^2}`$ and inside the ball with the radius 2.

**Cylindrical.** The stroke goes in at $`z = r`$ and out at $`z = \sqrt{4 - r^2}`$. They meet where $`r = \sqrt{4 - r^2}`$, at $`r = \sqrt{2}`$:

```math
2\pi \int_0^{\sqrt{2}} \left( \sqrt{4 - r^2} - r \right) r \, dr = 2\pi \left( \frac{8 - 2\sqrt{2}}{3} - \frac{2\sqrt{2}}{3} \right) = \frac{2\pi(8 - 4\sqrt{2})}{3}
```

**Spherical.** It's a box: $`0 \le r \le 2`$, $`0 \le p \le \frac{\pi}{4}`$ and a full turn:

```math
2\pi \cdot \left( 1 - \frac{\sqrt{2}}{2} \right) \cdot \frac{8}{3} = \frac{2\pi(8 - 4\sqrt{2})}{3}
```

Both give about 4.91. The second one takes a third of the time.

> **Good coordinates turn the region into a box. Then the limits are numbers, and only the function is left to do.**

## A list for checking

1. Did you draw the region?
2. Is the factor there?
3. Are the outer limits numbers?
4. Is the size believable? Compare it with a box or a ball that's a bit larger.
5. Does the sign fit?

> [!PITFALL]
> $`r`$ means two different things: in cylindrical coordinates, it's the distance from the axis, and in spherical ones, the distance from the origin. Never mix them in one integral.

> [!TIP]
> Not sure? Do it with `insphere(1, (r, 0, 2), (p, 0, pi/4), (t, 0, 2pi))` ([try it](/math#insphere%281%2C%20%28r%2C%200%2C%202%29%2C%20%28p%2C%200%2C%20pi%2F4%29%2C%20%28t%2C%200%2C%202pi%29%29)) and with `incylinder(1, (z, r, sqrt(4 - r^2)), (r, 0, sqrt(2)), (t, 0, 2pi))` ([try it](/math#incylinder%281%2C%20%28z%2C%20r%2C%20sqrt%284%20-%20r%5E2%29%29%2C%20%28r%2C%200%2C%20sqrt%282%29%29%2C%20%28t%2C%200%2C%202pi%29%29)), and compare.

## Practice

Choose the coordinates yourself.

1. Integrate $`1 - x^2 - y^2`$ over the unit disk.
2. Integrate $`y`$ over the triangle with the corners $`(0, 0)`$, $`(2, 0)`$ and $`(2, 4)`$.
3. $`\int_0^1 \int_y^1 \sin(x^2) \, dx \, dy`$
4. How much space is between the bowl $`z = x^2 + y^2`$ and the cone $`z = 2\sqrt{x^2 + y^2}`$?
5. How much is between two spheres around the origin, with the radius 1 and the radius 2?
6. A ball with the radius 1 has the density $`r`$, the distance from its middle. How large is its mass?
7. Integrate $`xy`$ over the whole disk with the radius 5.
8. An upper half ball has the radius 4. How high are its points on average?
9. Integrate $`x^2`$ over the ellipse $`\frac{x^2}{4} + y^2 \le 1`$.

:::solution Answers
1. $`\frac{\pi}{2}`$. Polar: $`2\pi \int_0^1 (1 - r^2) r \, dr`$
2. $`\frac{16}{3}`$. Strokes from 0 to $`2x`$: $`\int_0^2 2x^2 \, dx`$
3. $`\frac{1 - \cos 1}{2}`$. The other order: $`\int_0^1 x\sin(x^2) \, dx`$
4. $`\frac{8\pi}{3}`$. Cylindrical: $`2\pi \int_0^2 (2r - r^2) r \, dr`$
5. $`\frac{28\pi}{3}`$. $`\frac{4\pi}{3}(8 - 1)`$
6. $`\pi`$. Spherical: $`4\pi \int_0^1 r^3 \, dr`$
7. $`0`$. Symmetry: left and right cancel each other out.
8. $`\frac{3}{2}`$. $`\frac{3}{8} \cdot 4`$, from $`2\pi \int_0^{\pi/2} \cos p \sin p \, dp \cdot \int_0^4 r^3 \, dr = 64\pi`$, divided by $`\frac{128\pi}{3}`$
9. $`2\pi`$. With $`x = 2u`$ and $`y = v`$, the factor is 2: $`2 \iint 4u^2 \, du \, dv = 8 \cdot \frac{\pi}{4}`$
:::

## Self-check

> [!CHECK]
> - What do you look at first?
> - What do good coordinates do to the limits?
> - Which question can save you the whole integral?

## Checkpoint

Until now, you added things up over areas and solids. But what does it cost to walk along a winding path, against a wind that's different everywhere? In the next unit, the integrals leave the ground plan and follow a **curve**, through a field full of arrows.
