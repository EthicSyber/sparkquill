---
title: "MV64: Across the fence"
group: "Unit 5: Flux and the big theorems"
summary: How much flows through a border? Now the part across the curve counts.
---
## What you'll learn

- what flux across a curve is
- how to turn a velocity so that it points across
- which sign means out

## Along or across

In the last unit, you walked **along** a path and asked how much the wind helps. Now build a fence on the path, one that lets the wind through. How much air blows **across** it?

An arrow along the fence doesn't cross it. An arrow at a right angle crosses it fully. So take the arrow of length 1 that points straight across, the **normal** $`\vec{n}`$, and multiply:

> **The flux of $`\vec{F}`$ across a curve is $`\int_C \vec{F} \cdot \vec{n} \, ds`$.**

```graph
alt: The field (1, x/2) and a circle. At a point on the circle, one arrow shows the field and one points straight out. A slider moves the point around.
title: What crosses the circle
x: -3.4..3.4
y: -2.6..2.6
size: equal
slider b = 1.2 (0..6.2 step 0.1)
arrows (1, x/2)
curve (1.5cos(t), 1.5sin(t)) for t in 0..2pi
vector (1.5cos(b), 1.5sin(b)) (2.5cos(b), 2.5sin(b))
vector (1.5cos(b), 1.5sin(b)) (1.5cos(b) + 1, 1.5sin(b) + 0.75cos(b))
show "F times n" = cos(b) + 0.75*cos(b)*sin(b)
```

On the right side of the circle, the wind blows out, and $`\vec{F} \cdot \vec{n}`$ is positive. On the left side, it blows in.

## No root needed

If you go along $`(dx, dy)`$, turn this small arrow by a quarter to the right: $`(dy, -dx)`$. It points across, and it already has the length $`ds`$. So

```math
\int_C \vec{F} \cdot \vec{n} \, ds = \int_C P \, dy - Q \, dx
```

What crosses your way from left to right counts with a plus. If you walk around a region **counterclockwise**, the inside is on your left. So a plus means **out**.

## Three examples

**A steady wind.** $`\vec{F} = (2, 3)`$ and a fence from $`(0, 0)`$ to $`(4, 0)`$. There, $`dy = 0`$, so it's $`\int_0^4 -3 \, dx = -12`$. The wind blows upward, from right to left if you walk along the x-axis. That's the minus.

**A spring.** $`\vec{F} = (x, y)`$ and the circle with the radius 2. The field points straight out, with the length 2 everywhere. So the flux is $`2 \cdot 4\pi = 8\pi`$.

**A whirl.** $`\vec{F} = (-y, x)`$ and the same circle. The arrows run along the fence, and nothing crosses it. The flux is 0.

> [!PITFALL]
> Two integrals with nearly the same letters: along is $`P \, dx + Q \, dy`$, and across is $`P \, dy - Q \, dx`$. Ask yourself first: help on the way, or through the fence?

> [!TIP]
> `fluxacross((x, y), (2cos(t), 2sin(t)), (t, 0, 2pi))` ([try it](/math#fluxacross%28%28x%2C%20y%29%2C%20%282cos%28t%29%2C%202sin%28t%29%29%2C%20%28t%2C%200%2C%202pi%29%29)) turns the velocity and integrates. It takes points, too: `fluxacross((2, 3), (0, 0), (4, 0))` ([try it](/math#fluxacross%28%282%2C%203%29%2C%20%280%2C%200%29%2C%20%284%2C%200%29%29)).

## Practice

What crosses from left to right counts with a plus.

1. $`\vec{F} = (2, 3)`$, across the way from $`(0, 0)`$ to $`(0, 4)`$?
2. $`\vec{F} = (2, 3)`$, across the way from $`(0, 4)`$ to $`(0, 0)`$?
3. How much of $`(x, y)`$ flows out of the unit circle?
4. How much of $`(3, 0)`$ flows out of the unit circle?
5. How much of $`(x, 0)`$ flows out of the unit circle?
6. How much of $`(x, y)`$ flows out of the square with the corners $`(0, 0)`$, $`(1, 0)`$, $`(1, 1)`$ and $`(0, 1)`$?
7. $`\vec{F} = (x, y)`$, across $`(t, t^2)`$ from $`t = 0`$ to $`t = 1`$?
8. $`\vec{F} = (y, 0)`$, across the way from $`(1, 0)`$ to $`(1, 2)`$?
9. How much of $`(\frac{x}{x^2 + y^2}, \frac{y}{x^2 + y^2})`$ flows out of the circle with the radius 5?

:::solution Answers
1. $`8`$. $`\int_0^4 2 \, dy`$
2. $`-8`$. The other way around, left and right change places.
3. $`2\pi`$. The field has the length 1 there and points straight out.
4. $`0`$. What comes in on the left leaves on the right.
5. $`\pi`$. $`\int_0^{2\pi} \cos^2 t \, dt`$
6. $`2`$. 1 across the right side and 1 across the top
7. $`\frac{1}{3}`$. $`\int_0^1 (t \cdot 2t - t^2) \, dt`$
8. $`2`$. $`\int_0^2 y \, dy`$
9. $`2\pi`$. The length is $`\frac{1}{5}`$, and the way is $`10\pi`$.
:::

## Self-check

> [!CHECK]
> - What's the difference between work and flux?
> - How do you get from $`(dx, dy)`$ to an arrow that points across?
> - Which way around do you walk so that a plus means out?

## Checkpoint

You've walked around quite a few regions now. But the edge knows more than you'd think: it knows what's going on inside. [MV65](/tracks/multivariable-calculus/mv65-what-the-edge-knows).
