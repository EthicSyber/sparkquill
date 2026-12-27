---
title: "TR36: The other two keys"
group: "Unit 4: Inverse functions and equations"
summary: The cosine keeps the upper half of the circle, and the tangent keeps one of its branches.
---
## What you'll learn

- which piece the inverse cosine uses
- which one the inverse tangent uses
- how to get the right angle when the quadrant doesn't fit

## The cosine needs another piece

From $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$, the cosine goes up **and** down again, so that piece is no good. But from 0 to $`\pi`$, it only goes down, from 1 to -1:

```graph
alt: A cosine wave, dashed, with a solid piece from 1 at 0 down to -1 at pi. A slider moves a level line, and a point marks where it meets the solid piece.
title: One piece of y = cos(x)
x: -4.8..7.9
y: -2..2
xstep: pi/2
ystep: 1
slider c = 0.5 (-1..1 step 0.1)
dashed curve (t, cos(t)) for t in -4.8..7.9
y = cos(x) for 0..3.1416
dashed line (0, c) (1, c)
point (acos(c), c)
show "Angle of the point" = acos(c)
```

> **$`\cos^{-1} x`$ is the angle from 0 to $`\pi`$ whose cosine is $`x`$.**

On the circle, that's the upper half. The cosine tells you how far across the point is, and the upper half has every "across" exactly once.

```math
\cos^{-1}\frac{1}{2} = \frac{\pi}{3} \qquad \cos^{-1} 0 = \frac{\pi}{2} \qquad \cos^{-1}(-1) = \pi
```

For a negative number, the angle is **blunt**, and not negative:

```math
\cos^{-1}\left(-\frac{1}{2}\right) = \pi - \frac{\pi}{3} = \frac{2\pi}{3}
```

## The tangent keeps one branch

The tangent climbs from the asymptote at $`-\frac{\pi}{2}`$ to the one at $`\frac{\pi}{2}`$ and takes every value on the way ([TR20](/tracks/trigonometry/tr20-the-graph-of-the-tangent)). That whole branch is the piece.

> **$`\tan^{-1} x`$ is the angle between $`-\frac{\pi}{2}`$ and $`\frac{\pi}{2}`$ whose tangent is $`x`$.** Here, $`x`$ can be any number.

```math
\tan^{-1} 1 = \frac{\pi}{4} \qquad \tan^{-1}\left(-\sqrt{3}\right) = -\frac{\pi}{3}
```

Its graph is the branch, mirrored. The upright asymptotes have become level ones:

```graph
alt: The graph of the inverse tangent. It climbs from left to right through the origin, and stays between two dashed level lines at minus pi over 2 and pi over 2.
title: y = the angle with the tangent x
x: -8..8
y: -2.5..2.5
xstep: 2
ystep: 1
y = atan(x)
dashed line (0, pi/2) (1, pi/2)
dashed line (0, -pi/2) (1, -pi/2)
text (-5, 1.95) "π/2"
text (5, -1.95) "-π/2"
```

So the steepest road there could be, with a slope of a million, still makes an angle of a little less than 90°.

## All three

| | takes in | gives back | on the circle |
|---|---|---|---|
| $`\sin^{-1} x`$ | -1 to 1 | $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ | the right half |
| $`\cos^{-1} x`$ | -1 to 1 | 0 to $`\pi`$ | the upper half |
| $`\tan^{-1} x`$ | every number | between $`-\frac{\pi}{2}`$ and $`\frac{\pi}{2}`$ | the right half, without its ends |

## When the point is on the left

*Which angle does the point $`(-3, 3)`$ belong to?* Its tangent is $`\frac{3}{-3} = -1`$, and $`\tan^{-1}(-1) = -\frac{\pi}{4}`$. But that's in the fourth quadrant, and the point is in the second. The tangent has the same value half a turn away, so add $`\pi`$:

```math
-\frac{\pi}{4} + \pi = \frac{3\pi}{4}
```

> [!PITFALL]
> $`\tan^{-1}`$ never leaves the right half. If your point has a negative $`x`$, add half a turn. Many programs have a function for that, `atan2(y, x)`. It takes both coordinates, so it knows the quadrant.

## Practice

Give the exact value in radians.

1. What is $`\cos^{-1}\frac{\sqrt{3}}{2}`$?
2. What is $`\cos^{-1} 1`$?
3. What is $`\cos^{-1}\left(-\frac{\sqrt{2}}{2}\right)`$?
4. What is $`\tan^{-1}\sqrt{3}`$?
5. What is $`\tan^{-1}\left(-\frac{\sqrt{3}}{3}\right)`$?
6. What is $`\tan^{-1} 0`$?
7. What is $`\sin^{-1}\frac{1}{2} + \cos^{-1}\frac{1}{2}`$?
8. What is $`\sin^{-1}\left(-1\right) + \cos^{-1}\left(-1\right)`$?
9. Which angle from 0 up to $`2\pi`$ belongs to the point $`(-1, -\sqrt{3})`$?

:::solution Answers
1. $`\frac{\pi}{6}`$
2. $`0`$
3. $`\frac{3\pi}{4}`$
4. $`\frac{\pi}{3}`$
5. $`-\frac{\pi}{6}`$
6. $`0`$
7. $`\frac{\pi}{2}`$. For every number from -1 to 1, the two add up to a quarter turn, because the sine of an angle is the cosine of its partner.
8. $`\frac{\pi}{2}`$, from $`-\frac{\pi}{2} + \pi`$.
9. $`\frac{4\pi}{3}`$. The tangent is $`\sqrt{3}`$, that's $`\frac{\pi}{3}`$, and the point is on the left, so add $`\pi`$.
:::

## Self-check

> [!CHECK]
> - Why doesn't the cosine use the same piece as the sine?
> - What does $`\cos^{-1}`$ of a negative number look like?
> - When do you add $`\pi`$ to an inverse tangent?

## Checkpoint

If you go there and back again, do you always end where you started? Not quite: [TR37](/tracks/trigonometry/tr37-there-and-back).
