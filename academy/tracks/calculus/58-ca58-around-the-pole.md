---
title: "CA58: Around the pole"
group: "Unit 4: More ways to integrate"
summary: In polar coordinates, areas are cut like a pizza.
---
## What you'll learn

- the area inside a curve in polar coordinates
- the area between two of them, and their length
- the area below a curve that a moving point draws

## Slices of a pizza

In polar coordinates ([TR64](/tracks/trigonometry/tr64-curves-around-a-center)), a curve tells you how far away it is in each direction, $`r = f(\theta)`$. Upright strips are useless here. Cut from the center instead, like a pizza.

A slice with the tiny angle $`d\theta`$ is almost a triangle. Its long sides are $`r`$, and its short side is a tiny arc, $`r \, d\theta`$ long ([TR3](/tracks/trigonometry/tr03-arcs-and-sectors)). So its area is $`\frac{1}{2} \cdot r \cdot r \, d\theta`$:

```math
A = \int_{\alpha}^{\beta} \frac{r^2}{2} \, d\theta
```

Try it on a circle with the radius 3: $`\int_0^{2\pi} \frac{9}{2} \, d\theta = 9\pi`$. That's right.

## The heart

*How large is the heart $`r = 1 + \cos\theta`$?* Square it, and take care of the $`\cos^2\theta`$ as in [CA46](/tracks/calculus/ca46-powers-of-waves):

```graph
alt: A grid of circles and rays with the heart-shaped curve r = 1 + cos t. A thin slice, from the center to the curve, is drawn at about 40 degrees.
title: A slice from the center to the curve
grid: polar
x: -1.5..2.5
y: -1.8..1.8
xstep: 1
r = 1 + cos(t)
segment (0, 0) ((1 + cos(0.6))*cos(0.6), (1 + cos(0.6))*sin(0.6))
segment (0, 0) ((1 + cos(0.8))*cos(0.8), (1 + cos(0.8))*sin(0.8))
```

```math
\int_0^{2\pi} \frac{(1 + \cos\theta)^2}{2} \, d\theta = \int_0^{2\pi} \left(\frac{1}{2} + \cos\theta + \frac{\cos^2\theta}{2}\right) d\theta = \pi + 0 + \frac{\pi}{2} = \frac{3\pi}{2}
```

## One leaf

The rose $`r = \sin(2\theta)`$ ([TR65](/tracks/trigonometry/tr65-hearts-roses-and-spirals)) has four leaves. *How large is one of them?* A leaf starts and ends in the center, where $`r = 0`$. That's at $`\theta = 0`$ and at $`\theta = \frac{\pi}{2}`$:

```math
\int_0^{\pi/2} \frac{\sin^2(2\theta)}{2} \, d\theta = \left[\frac{\theta}{4} - \frac{\sin(4\theta)}{16}\right]_0^{\pi/2} = \frac{\pi}{8}
```

Finding the limits is the real work in these problems. Draw the curve first.

## Between two curves, and the length

For the area between two curves, subtract the squares, as you do for rings: outer minus inner, $`\int \frac{r_1^2 - r_2^2}{2} \, d\theta`$.

The length has a Pythagoras of its own. While the direction turns by $`d\theta`$, the point moves $`r \, d\theta`$ sideways and $`r' \, d\theta`$ outward:

```math
L = \int_{\alpha}^{\beta} \sqrt{r^2 + (r')^2} \, d\theta
```

For the heart, $`r^2 + (r')^2 = 2 + 2\cos\theta`$, which is $`4\cos^2\frac{\theta}{2}`$. All around, that makes 8.

## A point with a clock

For a curve $`x(t)`$, $`y(t)`$, use upright strips again. Their height is $`y`$, and $`dx`$ is $`x'(t) \, dt`$:

```math
A = \int_a^b y(t) \cdot x'(t) \, dt
```

One arch of the cycloid is $`x = t - \sin t`$, $`y = 1 - \cos t`$, so both $`y`$ and $`x'`$ are $`1 - \cos t`$:

```math
\int_0^{2\pi} (1 - \cos t)^2 \, dt = 3\pi
```

Three times the wheel. Galileo cut the arch out of metal and weighed it. He got close to 3, but he didn't trust it, because he couldn't prove it.

> [!PITFALL]
> Don't go around twice. The circle $`r = 2\cos\theta`$ is complete after half a turn. If you integrate from 0 to $`2\pi`$, you get twice its area.

> [!TIP]
> [`polararea(1 + cos(t), 0, 2pi)`](/math#polararea%281%20%2B%20cos%28t%29%2C%200%2C%202pi%29) uses $`t`$ for the angle.

## Practice

1. $`r = \theta`$, from 0 to $`\pi`$. How large is the area?
2. $`r = 2\cos\theta`$, from $`-\dfrac{\pi}{2}`$ to $`\dfrac{\pi}{2}`$. How large is the area?
3. $`r = \cos(2\theta)`$, from $`-\dfrac{\pi}{4}`$ to $`\dfrac{\pi}{4}`$. How large is this leaf?
4. $`r = 2 + \cos\theta`$, all around. How large is the area?
5. $`r = e^{\theta/2}`$, from 0 to 1. How large is the area?
6. How large is the area between $`r = 3`$ and $`r = 2`$, from 0 to $`\dfrac{\pi}{2}`$?
7. $`r = e^{\theta}`$, from 0 to 1. How **long** is the curve?
8. $`x = 4\cos t`$ and $`y = 3\sin t`$ draw an ellipse. How large is it?

:::solution Answers
1. $`\dfrac{\pi^3}{6}`$
2. $`\pi`$, a circle with the radius 1.
3. $`\dfrac{\pi}{8}`$
4. $`\dfrac{9\pi}{2}`$
5. $`\dfrac{e - 1}{2}`$
6. $`\dfrac{5\pi}{4}`$
7. $`\sqrt{2}(e - 1)`$
8. $`12\pi`$
:::

## Self-check

> [!CHECK]
> - Why is there a one half in the formula for the area?
> - How do you find the limits for one leaf of a rose?
> - What takes the place of $`dx`$ when a point moves with a clock?

## Checkpoint

That was a lot of integrals. Put them side by side: [CA59](/tracks/calculus/ca59-what-integrals-are-for).
