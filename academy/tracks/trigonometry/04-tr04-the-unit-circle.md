---
title: "TR4: The unit circle"
group: "Unit 1: Angles and the unit circle"
summary: Walk along a circle with the radius 1. Your two coordinates are the cosine and the sine.
---
## What you'll learn

- a definition of sine and cosine that works for every angle
- why it agrees with the triangle
- the values at the four ends of the axes

## A circle with the radius 1

The **unit circle** has its center at the origin and the radius 1. Start at $`(1, 0)`$ and turn by the angle $`\theta`$. You arrive at a point $`P`$ on the circle.

If the angle is sharp, there's a right triangle under $`P`$. Its hypotenuse is the radius, 1. So the leg along the axis is $`\cos \theta`$, and the upright leg is $`\sin \theta`$. But those are just the coordinates of $`P`$.

And a point has coordinates everywhere, not only on the upper right. So that's the new definition:

> **The point at the angle $`\theta`$ on the unit circle is $`(\cos \theta, \sin \theta)`$.** The cosine is how far across, the sine is how far up.

```graph
alt: The unit circle. A slider turns a point around it from 0 to 360 degrees. Dashed lines show how far across and how far up the point lies, and the cosine and sine are shown as numbers.
title: Across and up
size: equal
x: -1.6..1.6
y: -1.3..1.3
xstep: 1
ystep: 1
slider w = 50 (0..360 step 5)
circle (0, 0) 1
vector (0, 0) (cos(w°), sin(w°))
dashed segment (cos(w°), sin(w°)) (cos(w°), 0)
dashed segment (cos(w°), sin(w°)) (0, sin(w°))
point (cos(w°), sin(w°)) "P"
show "Angle" = w
show "cos, across" = cos(w°)
show "sin, up" = sin(w°)
```

Now go past 90°. The point is on the left, so the cosine is negative. The sine is still positive. No triangle is needed. The Ferris wheel from [TR0](/tracks/trigonometry/tr00-where-triangles-stop) has its answer: the height above the center is $`10 \sin \theta`$, for **every** $`\theta`$.

## The four ends

At a quarter turn, the point lies on an axis, and you can read it off:

| Angle | Point | cos | sin |
|---|---|---|---|
| $`0`$ | $`(1, 0)`$ | 1 | 0 |
| $`90^\circ = \frac{\pi}{2}`$ | $`(0, 1)`$ | 0 | 1 |
| $`180^\circ = \pi`$ | $`(-1, 0)`$ | -1 | 0 |
| $`270^\circ = \frac{3\pi}{2}`$ | $`(0, -1)`$ | 0 | -1 |

You don't have to learn this table. Picture where the point is, and read.

## What you get for free

The point never leaves the circle. So neither coordinate can be larger than 1 or smaller than -1:

```math
-1 \le \sin \theta \le 1 \qquad -1 \le \cos \theta \le 1
```

Any angle may go in. So sine and cosine are functions with the domain of **all** real numbers and the range from -1 to 1.

And a full turn leads back to the same point, so everything repeats:

```math
\sin(\theta + 2\pi) = \sin \theta \qquad \cos(\theta + 2\pi) = \cos \theta
```

*What is $`\sin 450^\circ`$?* It's coterminal with 90°, so it's 1.

> [!NOTE]
> On a circle with another radius, everything grows with it. The point at the angle $`\theta`$ is then $`(r \cos \theta, r \sin \theta)`$. So $`\cos \theta = \frac{x}{r}`$ and $`\sin \theta = \frac{y}{r}`$ for any point on the terminal side.

*The terminal side of $`\theta`$ goes through $`(-3, 4)`$. What are its sine and cosine?* The distance from the origin is $`r = \sqrt{(-3)^2 + 4^2} = 5`$, so $`\sin \theta = \frac{4}{5}`$ and $`\cos \theta = -\frac{3}{5}`$.

## Practice

1. What is $`\cos 180^\circ`$?
2. What is $`\sin \frac{3\pi}{2}`$?
3. What is $`\cos \frac{\pi}{2}`$?
4. What is $`\sin 720^\circ`$?
5. What is $`\cos(-\pi)`$?
6. What is $`\sin 5\pi`$?
7. The terminal side of $`\theta`$ goes through $`(6, -8)`$. What is $`\sin \theta`$?
8. The terminal side of $`\theta`$ goes through $`(-5, -12)`$. What is $`\cos \theta`$?
9. Can $`\cos \theta`$ be $`\frac{5}{4}`$?
10. A Ferris wheel has a radius of 12 m, and its center is 14 m above the ground. How high are you after 270° from the level start, in meters?

:::solution Answers
1. $`-1`$
2. $`-1`$. Three quarters of a turn lead to the bottom.
3. $`0`$
4. $`0`$. Those are two full turns.
5. $`-1`$. Half a turn leads to the left, whichever way you go.
6. $`0`$. It's coterminal with $`\pi`$.
7. $`-\frac{4}{5}`$. The distance is 10, and $`\frac{-8}{10} = -\frac{4}{5}`$.
8. $`-\frac{5}{13}`$. The distance is 13.
9. No. It would lie outside the circle.
10. $`2`$, from $`14 + 12 \cdot (-1)`$. You're at the bottom.
:::

## Self-check

> [!CHECK]
> - Which coordinate is the sine?
> - Why do the new definition and the triangle agree for sharp angles?
> - Why does nothing change when you add $`2\pi`$?

## Checkpoint

Above or below, left or right: that alone already tells you a lot. [TR5](/tracks/trigonometry/tr05-four-quadrants) is about the signs.
