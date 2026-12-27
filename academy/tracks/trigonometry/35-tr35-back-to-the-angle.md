---
title: "TR35: Back to the angle"
group: "Unit 4: Inverse functions and equations"
summary: The sine turns an angle into a number. The inverse sine goes back, and it has to choose.
---
## What you'll learn

- why the sine has no inverse at first
- which part of the wave you keep
- what $`\sin^{-1}`$ takes in and gives back

## The question

Up to now, an angle went in, and a number came out. Often you need the other direction: *which angle has the sine $`\frac{1}{2}`$?*

In a right triangle, there was only one answer, 30° ([GE40](/tracks/geometry/ge40-find-an-angle)). On the unit circle, there are two in every turn, and without end if you keep turning. A function may give only **one** result, so somebody has to choose.

## Keep one piece of the wave

In [AT11](/tracks/algebra-2/at11-no-way-back), you made an inverse of $`x^2`$ possible by keeping half of the parabola. Do the same with the wave. The level line meets the whole wave again and again. But it meets the solid piece from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ exactly once:

```graph
alt: A sine wave, dashed, and on it a solid piece that climbs from -1 at minus pi over 2 to 1 at pi over 2. A slider moves a level line up and down. It meets the dashed wave many times, but the solid piece only once.
title: One piece of y = sin(x)
x: -6.5..6.5
y: -2..2
xstep: pi/2
ystep: 1
slider c = 0.5 (-1..1 step 0.1)
dashed curve (t, sin(t)) for t in -6.5..6.5
y = sin(x) for -1.5708..1.5708
dashed line (0, c) (1, c)
point (asin(c), c)
show "Angle of the point" = asin(c)
```

On that piece, the sine climbs from -1 to 1 without ever coming back. So every number from -1 to 1 belongs to exactly one angle there.

> **$`\sin^{-1} x`$ is the angle from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ whose sine is $`x`$.** It's called the inverse sine, or arcsine, and is also written $`\arcsin x`$.

## Read it as a question

$`\sin^{-1}\frac{1}{2}`$ asks: which angle from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ has the sine $`\frac{1}{2}`$? You know the values from [TR7](/tracks/trigonometry/tr07-the-circle-by-heart), so you can answer without a calculator:

```math
\sin^{-1}\frac{1}{2} = \frac{\pi}{6} \qquad \sin^{-1}(-1) = -\frac{\pi}{2} \qquad \sin^{-1} 0 = 0
```

In degrees, these are 30°, -90° and 0°. For a **negative** number, the angle is negative, too. It's the mirror image on the same piece:

```math
\sin^{-1}\left(-\frac{1}{2}\right) = -\frac{\pi}{6}
```

> [!PITFALL]
> $`\frac{5\pi}{6}`$ has the sine $`\frac{1}{2}`$ as well, but it's **not** $`\sin^{-1}\frac{1}{2}`$, because it isn't on the piece. $`\sin^{-1}`$ always gives the one angle it has chosen. Finding the others is your job, and [TR39](/tracks/trigonometry/tr39-one-value-many-angles) shows how.

## Numbers that don't fit

No angle has the sine 2. So $`\sin^{-1} 2`$ doesn't exist, and a calculator shows an error.

| | takes in | gives back |
|---|---|---|
| $`\sin x`$ on the piece | angles from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ | numbers from -1 to 1 |
| $`\sin^{-1} x`$ | numbers from -1 to 1 | angles from $`-\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$ |

As with every inverse, the two columns are swapped, and the graph is the mirror image over $`y = x`$:

```graph
alt: The solid piece of the sine from minus pi over 2 to pi over 2, the graph of the inverse sine, and the dashed line y = x between them. The inverse sine starts at -1 with the height minus pi over 2 and ends at 1 with the height pi over 2.
title: The piece and its mirror image
size: equal
x: -3..3
y: -2..2
xstep: 1
ystep: 1
y = sin(x) for -1.5708..1.5708 "sin"
curve (sin(t), t) for t in -1.5708..1.5708
dashed line (0, 0) (1, 1)
point (1, 1.5708)
point (-1, -1.5708)
text (0.55, 1.6) "inverse"
```

> [!TIP]
> For other numbers, take a calculator, and look first whether it's set to degrees or radians. In the [math tools](/math#degrees%28asin%280.3%29%29), write `asin(0.3)` for radians and `degrees(asin(0.3))` for degrees: $`\sin^{-1} 0.3 \approx 0.305`$.

## Practice

Give the exact value in radians.

1. What is $`\sin^{-1} 1`$?
2. What is $`\sin^{-1}\frac{\sqrt{3}}{2}`$?
3. What is $`\sin^{-1}\frac{\sqrt{2}}{2}`$?
4. What is $`\sin^{-1}\left(-\frac{\sqrt{2}}{2}\right)`$?
5. What is $`\sin^{-1}\left(-\frac{\sqrt{3}}{2}\right)`$?
6. What is $`\sin^{-1}\frac{1}{2} + \sin^{-1} 1`$?
7. What's the largest number that $`\sin^{-1}`$ takes in?
8. What's the largest value of $`\sin^{-1}`$?
9. What's the largest number that you can put into $`\sin^{-1}(2x)`$ for $`x`$?

:::solution Answers
1. $`\frac{\pi}{2}`$
2. $`\frac{\pi}{3}`$
3. $`\frac{\pi}{4}`$
4. $`-\frac{\pi}{4}`$
5. $`-\frac{\pi}{3}`$
6. $`\frac{2\pi}{3}`$, from $`\frac{\pi}{6} + \frac{\pi}{2}`$.
7. $`1`$
8. $`\frac{\pi}{2}`$
9. $`\frac{1}{2}`$, because $`2x`$ can't be more than 1.
:::

## Self-check

> [!CHECK]
> - Why does the whole wave have no inverse?
> - Which piece do you keep?
> - Why does $`\sin^{-1} 2`$ not exist?

## Checkpoint

The cosine and the tangent need a piece, too. For the cosine, it has to be another one: [TR36](/tracks/trigonometry/tr36-the-other-two-keys).
