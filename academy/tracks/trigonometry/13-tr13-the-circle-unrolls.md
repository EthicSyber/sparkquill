---
title: "TR13: The circle unrolls"
group: "Unit 2: Waves"
summary: Let a point run around the circle and write down its height. The result is a wave.
---
## What you'll learn

- how the graph of the sine comes from the circle
- the five points that hold the wave up
- what a period is

## Write down the height

A point runs around the unit circle, and its height is the sine ([TR4](/tracks/trigonometry/tr04-the-unit-circle)). Now let a pencil write that height on a strip of paper, with the angle to the right. Move the slider:

```graph
alt: On the left a unit circle with a moving point. On the right a curve that shows the height of the point for every angle up to the one on the slider. A dashed line joins the point and the end of the curve.
title: The circle unrolls
size: equal
x: -3..6.8
y: -1.6..1.6
xstep: pi/2
ystep: 1
slider w = 130 (0..360 step 5)
point P = (-1.7 + cos(w°), sin(w°))
circle (-1.7, 0) 1
segment (-1.7, 0) P
curve (t*w*pi/180, sin(t*w*pi/180)) for t in 0..1
dashed segment P (w*pi/180, sin(w°))
point (w*pi/180, sin(w°))
show "Angle in degrees" = w
show "Height" = sin(w°)
```

The curve is the graph of $`y = \sin x`$. The angle has become the $`x`$, and it's measured in **radians**. So one turn ends at $`2\pi \approx 6.28`$.

> [!NOTE]
> Up to now, $`x`$ and $`y`$ were the two coordinates of the point on the circle. From here on, $`x`$ is the angle, and $`y`$ is the value of the function, as in every other graph.

## Five points are enough

After each quarter turn, the point is at one of the four ends of the circle. That gives you five points of the wave:

| $`x`$ | $`0`$ | $`\frac{\pi}{2}`$ | $`\pi`$ | $`\frac{3\pi}{2}`$ | $`2\pi`$ |
|---|---|---|---|---|---|
| $`\sin x`$ | $`0`$ | $`1`$ | $`0`$ | $`-1`$ | $`0`$ |

Middle, top, middle, bottom, middle. Mark them, and join them with a smooth curve. It's steep where it crosses the middle, and flat at the top and at the bottom. On the circle, you see why: near the right end, the point moves almost straight up. Near the top, it moves almost sideways.

## And again, and again

The next turn goes through the same points. So the wave repeats, to the right without end, and to the left, too:

```graph
alt: The graph of the sine from -3 pi to 3 pi. It goes through the origin, up to 1 at pi over 2, through 0 at pi, down to -1 at 3 pi over 2 and back to 0 at 2 pi. The stretch from 0 to 2 pi has a marked start and end.
title: y = sin(x)
x: -9.4..9.4
y: -2..2
xstep: pi
ystep: 1
y = sin(x)
point (0, 0)
point (2pi, 0)
```

> **The period of a function is the shortest stretch after which its graph starts again.** The sine has the period $`2\pi`$.

In a formula, that's the full turn you know from [TR11](/tracks/trigonometry/tr11-mirrors-and-turns):

```math
\sin(x + 2\pi) = \sin x
```

The rest you can read off:

- **Domain:** all real numbers. You can turn as far as you like.
- **Range:** $`-1 \le y \le 1`$.
- **Zeros:** at every multiple of $`\pi`$, so $`x = n\pi`$ with any whole number $`n`$.
- **Highest places:** at $`\frac{\pi}{2}`$, and a period later or earlier each time.
- **Symmetry:** the sine is odd ([AT7](/tracks/algebra-2/at07-even-and-odd)). Half a turn around the origin maps the wave onto itself.

> [!PITFALL]
> A graphing calculator that's set to degrees draws $`y = \sin x`$ as an almost straight line, because $`x = 6`$ is only 6° then. Set it to radians.

## Practice

1. What is the value of $`y = \sin x`$ at $`x = \frac{3\pi}{2}`$?
2. What is the value of $`y = \sin x`$ at $`x = 5\pi`$?
3. What is the value of $`y = \sin x`$ at $`x = \frac{5\pi}{2}`$?
4. What is the value of $`y = \sin x`$ at $`x = \frac{\pi}{6}`$?
5. Which is the first zero to the right of $`x = 7`$? Give the exact value.
6. Which is the first highest place to the right of $`x = 5`$? Give the exact value.
7. How many full waves does the sine make between $`0`$ and $`12\pi`$?
8. How many zeros does the sine have from $`0`$ to $`4\pi`$, with both ends?
9. The sine is about 0.84 at $`x = 1`$. How large is it at $`x = -1`$, rounded to two decimals?
10. The sine is about 0.84 at $`x = 1`$. How large is it at $`x = 1 + 2\pi`$, rounded to two decimals?

:::solution Answers
1. $`-1`$, the bottom of the wave.
2. $`0`$, because it's a multiple of $`\pi`$.
3. $`1`$. That's a full turn after $`\frac{\pi}{2}`$.
4. $`\frac{1}{2}`$
5. $`3\pi`$, about 9.42. The zero before it, $`2\pi`$, is about 6.28.
6. $`\frac{5\pi}{2}`$, about 7.85.
7. $`6`$, from $`12\pi \div 2\pi`$.
8. $`5`$: at 0, $`\pi`$, $`2\pi`$, $`3\pi`$ and $`4\pi`$.
9. $`-0.84`$, because the sine is odd.
10. $`0.84`$. A full period changes nothing.
:::

## Self-check

> [!CHECK]
> - What do the two axes of the wave show, in terms of the circle?
> - Which five points do you need for one wave?
> - What is a period?

## Checkpoint

The height of the point gives one wave. How far across it is gives another: [TR14](/tracks/trigonometry/tr14-a-quarter-ahead).
