---
title: "MV61: Sources and sinks"
group: "Unit 4: Curves and vector fields"
summary: Divergence: does more flow out of a small spot than into it?
---
## What you'll learn

- what the divergence of a field is
- how to calculate it in one line
- what sources and sinks are

## A tiny box in a stream

The field says how water flows. Put a tiny box somewhere into it, one that lets the water through. Does more flow out than in?

```graph
alt: The field (x²/2, 0) and a small box that can be moved. The arrows on its right side are longer than the ones on its left side if it's on the right.
title: More out than in?
x: -3..3
y: -1.6..1.6
size: equal
slider b = 1.4 (-2.4..2.4 step 0.1)
arrows (x^2/2, 0)
polygon (b - 0.4, -0.4) (b + 0.4, -0.4) (b + 0.4, 0.4) (b - 0.4, 0.4)
vector (b + 0.4, 0) (b + 0.4 + (b + 0.4)^2/4, 0)
vector (b - 0.4, 0) (b - 0.4 + (b - 0.4)^2/4, 0)
show "divergence" = b
```

Here, everything flows to the right, faster and faster the further it is from the middle. For $`x > 0`$, the water leaves the box faster than it comes in. So there has to be a tap inside. For $`x < 0`$, it comes in faster than it leaves. There's a drain.

## The formula

Take a box with the sides $`dx`$ and $`dy`$, and the field $`(P, Q)`$. Through the right side, $`P`$ flows out, and through the left side, $`P`$ flows in. The difference is $`P_x \, dx`$, along a side with the length $`dy`$. The top and the bottom do the same with $`Q`$. Together, that's $`(P_x + Q_y) \, dx \, dy`$. Per area:

> **The divergence is $`P_x + Q_y`$, and in space $`P_x + Q_y + R_z`$. It says how much more flows out of a spot than into it.**

It's a **number** at each place, not an arrow. If it's positive, there's a **source**, and if it's negative, a **sink**.

- $`(x, y)`$ has $`1 + 1 = 2`$: a source, everywhere. Not only in the middle! The arrows get longer all the way out.
- $`(-y, x)`$ has $`0 + 0 = 0`$. A whirl moves water around, but none is added.
- $`(x, -y)`$ has $`1 - 1 = 0`$. What comes in from above leaves to the sides.

## A short way to write it

Write $`\nabla`$ as if it were an arrow of derivatives. Then the divergence looks like a dot product:

```math
\nabla \cdot \vec{F} = P_x + Q_y + R_z
```

## Where you meet it

- **Water** can hardly be pressed together. So its flow has the divergence 0, away from taps and drains.
- **Air** can. Where the wind has a positive divergence near the ground, air has to come down from above, and the sky clears up.
- **Electric fields** have the divergence 0 in empty space. Their sources are charges.
- **Heat** flows against the gradient of the temperature. The divergence of $`\nabla f`$ is $`f_{xx} + f_{yy}`$, the **Laplacian**. It says whether a place gets warmer.

> [!PITFALL]
> Each part gets the derivative for its **own** letter. $`Q_x`$ and $`P_y`$ don't belong here. And long arrows don't mean a source: $`(5, 0)`$ flows fast, but as much goes in as out.

> [!TIP]
> `divergence((x*y, y^2, z), (1, 2, 3))` ([try it](/math#divergence%28%28x%2Ay%2C%20y%5E2%2C%20z%29%2C%20%281%2C%202%2C%203%29%29)) gives the formula, and the number at a point.

## Practice

1. What's the divergence of $`(x, y, z)`$?
2. What's the divergence of $`(-y, x)`$?
3. What's the divergence of $`(3x, -5y)`$?
4. Is $`(3x, -5y)`$ a source or a sink?
5. What's the divergence of $`(x^2, y)`$, as a formula?
6. What's the divergence of $`(x^3, y^3)`$?
7. $`\vec{F} = (xy, y^2, z)`$. How large is the divergence at $`(1, 2, 3)`$?
8. For which $`k`$ has $`(2x + y, kx + ky)`$ the divergence 0?
9. What's the divergence of the gradient of $`x^2 + 3y^2`$?

:::solution Answers
1. $`3`$. $`1 + 1 + 1`$
2. $`0`$
3. $`-2`$
4. A sink. More flows in than out, everywhere.
5. $`2x + 1`$
6. $`3x^2 + 3y^2`$
7. $`7`$. $`y + 2y + 1`$ with $`y = 2`$
8. $`-2`$. $`2 + k = 0`$
9. $`8`$. The gradient is $`(2x, 6y)`$.
:::

## Self-check

> [!CHECK]
> - What does a divergence of 0 mean?
> - Is the divergence a number or an arrow?
> - Why is a fast stream not a source?

## Checkpoint

The whirl has the divergence 0. But something is going on there. Put a little wheel into the water: [MV62](/tracks/multivariable-calculus/mv62-the-little-wheel).
