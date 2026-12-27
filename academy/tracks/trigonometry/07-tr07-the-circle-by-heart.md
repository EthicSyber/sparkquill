---
title: "TR7: The circle by heart"
group: "Unit 1: Angles and the unit circle"
summary: Sixteen points, made from three numbers. You only have to know a quarter of them.
---
## What you'll learn

- the sixteen points that everybody uses
- how to find one of them in a few seconds
- how to go back, from a value to the angles

## Sixteen points

The four ends of the axes, and in every quadrant the points with the reference angles 30°, 45° and 60°:

```graph
alt: The unit circle with 16 points: at every multiple of 30 degrees and every multiple of 45 degrees. The degrees are written next to them.
title: Sixteen angles
size: equal
grid: none
x: -1.75..1.75
y: -1.35..1.35
circle (0, 0) 1
dashed segment (-1.15, 0) (1.15, 0)
dashed segment (0, -1.15) (0, 1.15)
point (cos(0°), sin(0°)) "0°"
point (cos(30°), sin(30°)) "30°"
point (cos(45°), sin(45°)) "45°"
point (cos(60°), sin(60°)) "60°"
point (cos(90°), sin(90°)) "90°"
point (cos(120°), sin(120°)) "120°"
point (cos(135°), sin(135°)) "135°"
point (cos(150°), sin(150°)) "150°"
point (cos(180°), sin(180°)) "180°"
point (cos(210°), sin(210°)) "210°"
point (cos(225°), sin(225°)) "225°"
point (cos(240°), sin(240°)) "240°"
point (cos(270°), sin(270°)) "270°"
point (cos(300°), sin(300°)) "300°"
point (cos(315°), sin(315°)) "315°"
point (cos(330°), sin(330°)) "330°"
```

The first quadrant is all you have to know:

| Degrees | Radians | cos | sin |
|---|---|---|---|
| 0° | $`0`$ | $`1`$ | $`0`$ |
| 30° | $`\frac{\pi}{6}`$ | $`\frac{\sqrt{3}}{2}`$ | $`\frac{1}{2}`$ |
| 45° | $`\frac{\pi}{4}`$ | $`\frac{\sqrt{2}}{2}`$ | $`\frac{\sqrt{2}}{2}`$ |
| 60° | $`\frac{\pi}{3}`$ | $`\frac{1}{2}`$ | $`\frac{\sqrt{3}}{2}`$ |
| 90° | $`\frac{\pi}{2}`$ | $`0`$ | $`1`$ |

The sines are $`\frac{\sqrt{0}}{2}, \frac{\sqrt{1}}{2}, \frac{\sqrt{2}}{2}, \frac{\sqrt{3}}{2}, \frac{\sqrt{4}}{2}`$, from the bottom to the top. Here's how they look in decimals: 0, 0.5, 0.71, 0.87, 1. In your head, think of "nothing, half, about 70%, almost 90%, all".

## Read the radians

The bottom of the fraction gives you the reference angle at once, as long as the fraction is in lowest terms:

| Ends in | Reference angle |
|---|---|
| $`\frac{\dots\pi}{6}`$ | 30° |
| $`\frac{\dots\pi}{4}`$ | 45° |
| $`\frac{\dots\pi}{3}`$ | 60° |

*$`\cos \frac{5\pi}{4}`$:* the 4 says 45°, so the size is $`\frac{\sqrt{2}}{2}`$. $`\frac{5\pi}{4}`$ is a bit more than half a turn, so it's on the lower left. The cosine is negative:

```math
\cos \frac{5\pi}{4} = -\frac{\sqrt{2}}{2}
```

*$`\sin \frac{5\pi}{3}`$:* the 3 says 60°, so the size is $`\frac{\sqrt{3}}{2}`$. It's just before the full turn $`\frac{6\pi}{3}`$, so on the lower right:

```math
\sin \frac{5\pi}{3} = -\frac{\sqrt{3}}{2}
```

## Back from the value

*For which angles from 0 up to $`2\pi`$ is $`\sin \theta = \frac{1}{2}`$?* The sine is the height. The level line at the height $`\frac{1}{2}`$ meets the circle twice: on the right and on the left.

```graph
alt: The unit circle and a level line at the height one half. It meets the circle at 30 degrees and at 150 degrees.
title: sin = 1/2
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
circle (0, 0) 1
dashed line (0, 0.5) (1, 0.5)
segment (0, 0) (cos(30°), 0.5)
segment (0, 0) (cos(150°), 0.5)
point (cos(30°), 0.5) "30°"
point (cos(150°), 0.5) "150°"
```

The reference angle is $`\frac{\pi}{6}`$, and the sine is positive in the first and in the second quadrant. So there are two answers: $`\theta = \frac{\pi}{6}`$ and $`\theta = \pi - \frac{\pi}{6} = \frac{5\pi}{6}`$.

*And $`\cos \theta = -\frac{\sqrt{2}}{2}`$?* The size belongs to $`\frac{\pi}{4}`$, and the cosine is negative on the left, in the second and third quadrant: $`\theta = \pi - \frac{\pi}{4} = \frac{3\pi}{4}`$ and $`\theta = \pi + \frac{\pi}{4} = \frac{5\pi}{4}`$.

> [!PITFALL]
> A calculator only gives you one of the two. The other one is your job.

## Practice

1. What is $`\sin \frac{7\pi}{6}`$?
2. What is $`\cos \frac{2\pi}{3}`$?
3. What is $`\sin \frac{3\pi}{4}`$?
4. What is $`\cos \frac{7\pi}{4}`$?
5. What is $`\sin \frac{4\pi}{3}`$?
6. What is $`\cos \frac{13\pi}{6}`$?
7. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\cos \theta = \frac{1}{2}`$?
8. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\sin \theta = -\frac{\sqrt{2}}{2}`$?
9. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\sin \theta = -1`$?
10. For which $`\theta`$ from 0 up to $`2\pi`$ is $`\cos \theta = -\frac{\sqrt{3}}{2}`$?

:::solution Answers
1. $`-\frac{1}{2}`$
2. $`-\frac{1}{2}`$
3. $`\frac{\sqrt{2}}{2}`$
4. $`\frac{\sqrt{2}}{2}`$
5. $`-\frac{\sqrt{3}}{2}`$
6. $`\frac{\sqrt{3}}{2}`$. It's a full turn and $`\frac{\pi}{6}`$.
7. $`\theta = \frac{\pi}{3} \text{ or } \theta = \frac{5\pi}{3}`$. The right half: above and below.
8. $`\theta = \frac{5\pi}{4} \text{ or } \theta = \frac{7\pi}{4}`$. The lower half: left and right.
9. $`\theta = \frac{3\pi}{2}`$. The lowest point of the circle is only one.
10. $`\theta = \frac{5\pi}{6} \text{ or } \theta = \frac{7\pi}{6}`$. The left half: above and below.
:::

## Self-check

> [!CHECK]
> - What does a 3 at the bottom of the fraction tell you?
> - Why do most values of the sine belong to two angles in one turn?
> - Which values belong to only one?

## Checkpoint

Sine and cosine are lengths on the circle. The tangent is one, too: [TR8](/tracks/trigonometry/tr08-tangent-on-the-circle).
