---
title: "CA54: Rings and shells"
group: "Unit 4: More ways to integrate"
summary: A hole makes discs into rings, and sometimes it's easier to peel than to slice.
---
## What you'll learn

- the volume of a solid with a hole
- a second way, with shells instead of slices
- how to choose between the two

## Rings

The area between $`y = x`$ and $`y = x^2`$ spins around the x-axis. The lower curve cuts a hole. So each slice is a **ring**: a disc with the outer radius $`x`$, minus a disc with the inner radius $`x^2`$.

```math
V = \int_a^b \pi \left(\text{outer}^2 - \text{inner}^2\right) dx
```

The curves cross at 0 and 1:

```math
V = \int_0^1 \pi \left(x^2 - x^4\right) dx = \pi \left[\frac{x^3}{3} - \frac{x^5}{5}\right]_0^1 = \frac{2\pi}{15}
```

## Shells

Now spin the area below $`y = x^2`$, from 0 to 2, around the **y-axis**. You could slice it into flat rings again, but then you'd need everything in terms of $`y`$. There's another way: peel it like an onion.

An upright strip at the place $`x`$ sweeps out a thin **shell**, like a tin can without top and bottom. Cut it open and roll it flat. It's a rectangle: $`2\pi x`$ long, as high as the curve, and $`dx`$ thick.

```graph
alt: The curve x squared from 0 to 2 and its mirror image to the left. An upright strip at x = 1.4 and its mirror image are joined by flat ellipses at the bottom and at the top: together they make a thin shell, like a tin can.
title: A strip that spins becomes a shell
x: -2.7..2.9
y: -0.9..4.8
xstep: 1
ystep: 1
y = x^2 for 0..2
dashed curve (t, t^2) for t in -2..0
segment (2, 0) (2, 4)
dashed segment (-2, 0) (-2, 4)
segment (1.4, 0) (1.4, 1.96)
segment (-1.4, 0) (-1.4, 1.96)
curve (1.4*cos(t), 0.25*sin(t)) for t in 0..2pi
curve (1.4*cos(t), 1.96 + 0.25*sin(t)) for t in 0..2pi
text (0.7, -0.55) "x"
text (1.62, 0.95) "x²"
```

```math
V = \int_a^b 2\pi x \cdot f(x) \, dx
```

For the example:

```math
V = \int_0^2 2\pi x \cdot x^2 \, dx = 2\pi \left[\frac{x^4}{4}\right]_0^2 = 8\pi
```

Check it with rings. At the height $`y`$, from 0 to 4, the outer radius is 2 and the inner one is $`\sqrt{y}`$:

```math
V = \int_0^4 \pi \left(4 - y\right) dy = 16\pi - 8\pi = 8\pi
```

## Which one?

| | Slices | Shells |
|---|---|---|
| The strip is | at a right angle to the axis | parallel to the axis |
| It makes | a disc or a ring | a tin can |
| Around the x-axis | with $`dx`$ | with $`dy`$ |
| Around the y-axis | with $`dy`$ | with $`dx`$ |

Take the one that leaves you with the easier function. For the area below $`y = \sin x`$, around the y-axis, slices would need $`\arcsin y`$ twice. Shells need one integration by parts.

If the axis is somewhere else, only the radius changes. Around the line $`y = -1`$, every radius is longer by 1.

> [!PITFALL]
> $`\text{outer}^2 - \text{inner}^2`$ is **not** $`(\text{outer} - \text{inner})^2`$. Square both first. A ring with the radii 5 and 4 has the area $`9\pi`$, not $`\pi`$.

> [!TIP]
> [`volume(x, x^2)`](/math#volume%28x%2C%20x%5E2%29) spins the area between two curves around the x-axis, [`shells(x^2, 0, 2)`](/math#shells%28x%5E2%2C%200%2C%202%29) spins the area below a curve around the y-axis.

## Practice

1. The area between $`y = \sqrt{x}`$ and $`y = x`$ spins around the x-axis. What's the volume?
2. The same for the area between $`y = 4`$ and $`y = x^2`$.
3. The area between $`y = x`$ and $`y = x^2`$ spins around the **y-axis**. What's the volume?
4. The area below $`y = \sin x`$ from 0 to $`\pi`$ spins around the y-axis. What's the volume?
5. The same for $`y = \dfrac{1}{x}`$ from 1 to 3.
6. The same for $`y = e^{-x^2}`$ from 0 to 1.
7. The area below $`y = x^2`$ from 0 to 1 spins around the line $`y = -1`$. What's the volume?
8. A hole with the radius 3 is drilled through the center of a ball with the radius 5. How much is left?

:::solution Answers
1. $`\dfrac{\pi}{6}`$
2. $`\dfrac{256\pi}{5}`$
3. $`\dfrac{\pi}{6}`$
4. $`2\pi^2`$
5. $`4\pi`$
6. $`\pi\left(1 - \dfrac{1}{e}\right)`$
7. $`\dfrac{13\pi}{15}`$, from the outer radius $`x^2 + 1`$ and the inner radius 1.
8. $`\dfrac{256\pi}{3}`$, from shells with the height $`2\sqrt{25 - x^2}`$.
:::

## Self-check

> [!CHECK]
> - What does a strip that's parallel to the axis sweep out?
> - Where does the $`2\pi x`$ come from?
> - Why do you square the radii before you subtract?

## Checkpoint

You've measured areas and volumes. Next, take a ruler to a curve: [CA55](/tracks/calculus/ca55-how-long-is-a-curve).
