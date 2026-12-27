---
title: "PC19: Wheels and loops"
group: "Unit 2: Curves that move, points in space"
summary: Add two movements, and you get curves nobody could write as y = something.
---
## What you'll learn

- which curve a point on a rolling wheel draws
- how to build a curve from two movements
- what two waves draw together

## A light on a bicycle

Fix a small light to the tire of a bicycle, and let somebody ride past in the dark. What do you see? It isn't a circle, because the wheel moves on. It isn't a wave either.

Build it from two movements. The wheel has the radius $`r`$, and it has turned by the angle $`t`$, in radians.

**The center** rolls to the right. The wheel doesn't slip, so it moves on exactly as far as the arc that touched the ground: $`rt`$. It stays at the height $`r`$, so it's at $`(rt, r)`$.

**The light** starts at the bottom and turns clockwise around the center. From the center, it's at $`(-r\sin t, -r\cos t)`$.

Add them:

```math
x = rt - r\sin t \qquad y = r - r\cos t
```

> **This curve is called a cycloid.**

```graph
alt: A wheel with radius 1 rolls to the right. A point on its edge draws a cycloid: arches that are 2 high and 2 pi wide. A slider turns the wheel.
title: A light on a wheel
size: equal
x: -1..14
y: -1..4
xstep: pi
ystep: 1
slider s = 130 (0..720 step 10)
dashed curve (t - sin(t), 1 - cos(t)) for t in 0..4pi
curve (t - sin(t), 1 - cos(t)) for t in 0..s*pi/180
point M = (s*pi/180, 1)
point P = (s*pi/180 - sin(s°), 1 - cos(s°))
curve (s*pi/180 + cos(t), 1 + sin(t)) for t in 0..2pi
segment M P
show "turned by degrees" = s
```

## What the formulas tell you

- One arch is as wide as the way around the wheel, $`2\pi r`$, and $`2r`$ high.
- At the bottom, the light stands still for a moment. That's where the curve has its sharp tip. The part of a tire that touches the road doesn't move, however fast the bicycle is.
- At the top, the light is twice as fast as the bicycle.

The cycloid has a second life as a slide. Turn it upside down, and no other shape lets a ball roll from one point to a lower one in less time. The straight way is shorter, but slower.

> [!NOTE]
> You can't solve $`x = rt - r\sin t`$ for $`t`$, so there's no neat equation $`y = ...`$ for this curve. With a clock, it's two short lines.

## Two waves at once

Let a point swing sideways and up and down, each with its own beat:

```math
x = \cos(3t) \qquad y = \sin(2t)
```

Change the two numbers:

```graph
alt: A curve with x = cos of a times t and y = sin of b times t. Sliders change a and b from 1 to 5. For 1 and 1 it is a circle, and for other whole numbers a pattern of loops.
title: Two swings
size: equal
x: -1.6..1.6
y: -1.2..1.2
xstep: 1
ystep: 1
slider a = 3 (1..5 step 1)
slider b = 2 (1..5 step 1)
curve (cos(a*t), sin(b*t)) for t in 0..2pi
```

Engineers know these figures from the oscilloscope. They compare two signals with them: if the picture stands still, the two beats have a neat ratio such as $`3 : 2`$. In music, that's a fifth.

Sometimes the figure is a curve you know. For $`x = \cos t`$ and $`y = \cos(2t)`$, take the double angle from [TR30](/tracks/trigonometry/tr30-twice-the-angle): $`\cos(2t) = 2\cos^2 t - 1`$, and so

```math
y = 2x^2 - 1
```

It's a part of a parabola, and the point swings back and forth on it between $`x = -1`$ and $`x = 1`$.

## Practice

1. A wheel has the radius 30 cm. How high does a point on its edge get, in centimeters?
2. How wide is one arch of its cycloid, to one decimal?
3. A wheel with $`r = 2`$ makes half a turn. Where is the light that started at $`(0, 0)`$?
4. And where is it after a quarter of a turn?
5. A wheel has the radius 0.35 m. How many meters does it roll in 5 turns, to one decimal?
6. What's the equation of $`x = \sin t`$ and $`y = \cos(2t)`$?
7. After which time does $`x = \cos(3t)`$, $`y = \sin(2t)`$ start again from the beginning?
8. $`x = \sin(2t)`$ and $`y = \sin t`$ draw a figure eight. Where is the point at $`t = \frac{\pi}{6}`$?
9. After the start at $`t = 0`$, when is it back at the origin for the first time?

:::solution Answers
1. $`60`$, twice the radius.
2. $`188.5`$, from $`2\pi \cdot 30`$.
3. $`(2\pi, 4)`$, at $`t = \pi`$.
4. $`(\pi - 2, 2)`$, at $`t = \frac{\pi}{2}`$.
5. $`11.0`$, from $`5 \cdot 2\pi \cdot 0.35`$.
6. $`y = 1 - 2x^2`$, for $`x`$ from -1 to 1.
7. $`2\pi`$. The first wave starts again after $`\frac{2\pi}{3}`$ and the second one after $`\pi`$, and $`2\pi`$ is the first time that fits both.
8. $`\left(\frac{\sqrt{3}}{2}, \frac{1}{2}\right)`$
9. $`t = \pi`$. That's the crossing in the middle of the eight.
:::

## Self-check

> [!CHECK]
> - Which two movements make a cycloid?
> - How fast is the point of a tire that touches the road?
> - What do you see if both waves have the same beat?

## Checkpoint

So far, everything was flat. Now leave the paper: [PC20](/tracks/precalculus/pc20-a-third-direction).
