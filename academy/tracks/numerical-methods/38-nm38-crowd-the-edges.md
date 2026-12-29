---
title: "NM38: Crowd the edges"
group: "Unit 3: Curves through points"
summary: Chebyshev's places come from a circle, and they tame the swings.
---
## What you'll learn

- how to find the best places for the points
- why they come from a circle
- how to stretch them to any range

## Look at a circle from above

If you may choose where to measure, don't take even distances on the line. Take even distances **on a half circle**, and look at them from above:

```graph
alt: A half circle over the line from -1 to 1. Five points sit on it, in the middle of five equal arcs. Dashed lines drop from them to the axis. The places there are close together near both ends and farther apart in the middle.
title: Even on the circle, crowded at the edges
size: equal
x: -1.2..1.2
y: -0.3..1.2
xstep: 1
ystep: 1
curve (cos(t), sin(t)) for t in 0..pi
dashed segment (0.9511, 0.3090) (0.9511, 0)
point (0.9511, 0)
hollow point (0.9511, 0.3090)
dashed segment (0.5878, 0.8090) (0.5878, 0)
point (0.5878, 0)
hollow point (0.5878, 0.8090)
dashed segment (0, 1.0000) (0, 0)
point (0, 0)
hollow point (0, 1.0000)
dashed segment (-0.5878, 0.8090) (-0.5878, 0)
point (-0.5878, 0)
hollow point (-0.5878, 0.8090)
dashed segment (-0.9511, 0.3090) (-0.9511, 0)
point (-0.9511, 0)
hollow point (-0.9511, 0.3090)
```

Cut the half circle into $`n`$ equal arcs, and take the middle of each one. Then drop the points down to the axis. In the middle, they're far apart, and near the edges, they're crowded. As a formula for the range from $`-1`$ to 1:

```math
x_k = \cos \frac{(2k - 1) \cdot \pi}{2n} \quad \text{for } k = 1, 2, \ldots, n
```

These are the **Chebyshev places**, after Pafnuty Chebyshev. For $`n = 2`$, the angles are 45° and 135°, so the places are $`\frac{\sqrt{2}}{2}`$ and $`-\frac{\sqrt{2}}{2}`$.

## Why they're the best

In the error formula, you can't change the derivative. That's up to the function. But you choose the places, and so you choose the product of the distances. Here's its largest size from $`-1`$ to 1:

| Points | Even places | Chebyshev's places |
|---|---|---|
| 3 | $`0.385`$ | $`0.25`$ |
| 5 | $`0.113`$ | $`0.0625`$ |
| 11 | $`0.00853`$ | $`0.00098`$ |

The last column is always $`\frac{1}{2^{n - 1}}`$. And that's the smallest number possible: no other choice of $`n`$ places does better.

## Runge's hill again

And here's the largest error for $`\frac{1}{1 + 25x^2}`$, the hill that broke the polynomial in [NM37](/tracks/numerical-methods/nm37-more-points-more-trouble):

| Points | Even places | Chebyshev's places |
|---|---|---|
| 11 | $`1.92`$ | $`0.109`$ |
| 15 | $`7.19`$ | $`0.0465`$ |
| 19 | $`29.1`$ | $`0.0224`$ |

Same function, same number of points, same kind of curve. Only the places changed. Now more points help.

## Any range you like

For a range from $`a`$ to $`b`$, start in the middle and stretch:

```math
x = \frac{a + b}{2} + \frac{b - a}{2} \cdot x_k
```

This is how programs store functions that take long to work out: a few values at Chebyshev's places, and one polynomial through them.

> [!PITFALL]
> You need the freedom to choose. If a weather station writes down the temperature once per hour, the places are even, and you can't change them afterwards. Then use pieces, as in [NM40](/tracks/numerical-methods/nm40-dot-to-dot).

> [!TIP]
> `chebyshev(5, -1, 1)` ([try it](/math#chebyshev%285%2C%20-1%2C%201%29)) finds the places. The last number is the end of the range, so `chebyshev(5, 0, 10)` ([try it](/math#chebyshev%285%2C%200%2C%2010%29)) stretches them.

## Practice

1. $`n = 1`$, range from $`-1`$ to 1. Where's the only place?
2. $`n = 2`$. What's the larger place? Write it with a root.
3. $`n = 3`$. What's the largest place? Write it with a root.
4. Stretch the three places to the range from 0 to 10. What's the middle one?
5. $`n = 4`$. What's the largest product of the distances?
6. And for $`n = 6`$?
7. For the even places $`-1`$, 0 and 1, how large is the product at $`x = 0.5`$? Leave the sign out.
8. Are the ends $`-1`$ and 1 themselves among Chebyshev's places?
9. A sensor writes down a value every minute. Can you use Chebyshev's places?

:::solution Answers
1. $`0`$. $`\cos 90^\circ`$
2. $`\frac{\sqrt{2}}{2}`$. $`\cos 45^\circ`$
3. $`\frac{\sqrt{3}}{2}`$. $`\cos 30^\circ`$
4. $`5`$. The middle of the range
5. $`\frac{1}{8}`$. $`\frac{1}{2^3}`$
6. $`\frac{1}{32}`$. $`\frac{1}{2^5}`$
7. $`0.375`$. $`1.5 \cdot 0.5 \cdot 0.5`$. That's more than Chebyshev's largest, $`\frac{1}{4}`$.
8. No. The outermost points are in the middle of the first and the last arc.
9. No. The places are already fixed.
:::

## Self-check

> [!CHECK]
> - Where are the places close together, and where are they far apart?
> - Which part of the error formula gets smaller?
> - What do you need so that you can use them?

## Checkpoint

You've tamed the edges. But what about the land beyond the last point? People want to know the future, not only what was in between. There, even good curves tell wild stories. [NM39](/tracks/numerical-methods/nm39-dont-trust-the-outside).
