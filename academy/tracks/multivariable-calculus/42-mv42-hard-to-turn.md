---
title: "MV42: Hard to turn"
group: "Unit 3: Double and triple integrals"
summary: Mass counts more, the further out it is: the moment of inertia.
---
## What you'll learn

- why it's the square of the distance that counts
- how to find the moment of inertia of a plate
- what happens if the axis is somewhere else

## The skater

A figure skater spins with stretched arms, pulls them in, and suddenly spins much faster. The mass is the same. Only its distance from the axis has changed.

A small mass $`m`$ at the distance $`r`$ from the axis moves in a circle. If it spins twice as far out, it's twice as fast, and four times the energy is in it, because energy goes with the square of the speed. So what counts is $`m r^2`$. Add it up over a whole plate:

> **moment of inertia:** $`I = \iint_D r^2 \rho \, dA`$**, where $`r`$ is the distance from the axis**

If the plate spins around the origin, then $`r^2 = x^2 + y^2`$.

## A disk and a ring

A disk with the radius $`R`$ and the density 1:

```math
I = \int_0^{2\pi} \int_0^R r^2 \cdot r \, dr \, dt = 2\pi \cdot \frac{R^4}{4} = \frac{\pi R^4}{2}
```

Its mass is $`M = \pi R^2`$, so $`I = \frac{1}{2} M R^2`$.

For a thin ring, the whole mass is at the distance $`R`$, and $`I = M R^2`$. That's twice as much. If both roll down a ramp, the disk wins, no matter how heavy or how large they are.

## Why beams stand upright

Put a wooden board across a ditch. Lying flat, it bends when you step on it. Standing on its narrow side, it hardly moves. An integral says how much. It uses the distance from the middle line of the board, the x-axis:

```math
I_x = \int_{-b/2}^{b/2} \int_{-h/2}^{h/2} y^2 \, dy \, dx = \frac{b h^3}{12}
```

The width $`b`$ counts once, but the height $`h`$ counts three times. A board of 20 cm by 4 cm has $`\frac{20 \cdot 64}{12} \approx 107`$ lying down, and $`\frac{4 \cdot 8000}{12} \approx 2667`$ standing up: 25 times as stiff.

## A different axis

Spinning is easiest around the center of mass. If the axis is a distance $`d`$ away from it, you need more:

> $`I = I_{\text{center}} + M d^2`$

This rule is named after Jakob Steiner. It saves you a new integral for every axis. A disk that turns around a point of its edge has $`\frac{1}{2}MR^2 + MR^2 = \frac{3}{2}MR^2`$.

> [!PITFALL]
> In polar coordinates, there are now **three** $`r`$ under the integral: two from the distance, and one from $`dA`$. Don't lose one of them.

> [!TIP]
> `inertia(1, (r, 0, 2), (t, 0, 2pi))` ([try it](/math#inertia%281%2C%20%28r%2C%200%2C%202%29%2C%20%28t%2C%200%2C%202pi%29%29)) takes the density and the region, and also tells you the radius of a ring that turns just as hard.

## Practice

1. A disk has 2 kg and the radius 3 m. What's its moment of inertia, in kg m²?
2. A thin ring has the same mass and the same radius. And now?
3. The square from $`(-1, -1)`$ to $`(1, 1)`$ has the density 1 and spins around the origin. How large is $`I`$?
4. A board is 2 wide and 3 high. How large is $`I_x = \frac{bh^3}{12}`$?
5. The same board lies on its side, 3 wide and 2 high. How large is it now?
6. The disk from number 1 turns around a point of its edge. How large is $`I`$?
7. A disk with the radius 1 has the density $`\rho = r`$. How large is $`I`$ around its middle?
8. How large is $`\frac{I}{M}`$ for this disk?
9. A full can and an empty one roll down a ramp. Take the full one as solid, and the empty one as a thin ring. Which one is faster?

:::solution Answers
1. $`9`$. $`\frac{1}{2} \cdot 2 \cdot 9`$
2. $`18`$. $`2 \cdot 9`$
3. $`\frac{8}{3}`$. $`\iint x^2 \, dA = \frac{2}{3} \cdot 2`$, and the same for $`y^2`$
4. $`4.5`$. $`\frac{2 \cdot 27}{12}`$
5. $`2`$. $`\frac{3 \cdot 8}{12}`$
6. $`27`$. $`9 + 2 \cdot 3^2`$
7. $`\frac{2\pi}{5}`$. $`2\pi \int_0^1 r^2 \cdot r \cdot r \, dr`$
8. $`\frac{3}{5}`$. The mass is $`2\pi \int_0^1 r^2 \, dr = \frac{2\pi}{3}`$. It's more than $`\frac{1}{2}`$, because the outside is heavier.
9. The full one. For the ring, more of the energy goes into spinning.
:::

## Self-check

> [!CHECK]
> - Why is the distance squared?
> - Why is a ring harder to turn than a disk with the same mass?
> - How do you get from one axis to another?

## Checkpoint

Plates are thin. Real things have three dimensions, and that takes one more integral. Nothing else changes: [MV43](/tracks/multivariable-calculus/mv43-one-more-letter).
