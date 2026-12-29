---
title: "MV39: Petals and rings"
group: "Unit 3: Double and triple integrals"
summary: If the edge depends on the angle, the limit for r is a formula.
---
## What you'll learn

- how to integrate over a region with a polar edge
- how to describe a circle that doesn't sit on the origin
- how to find the limits with a turning ray

## A ray instead of a stroke

For a region in polar coordinates, let a **ray** turn around the origin. At each angle, ask: where does it go in, and where does it go out? That's the inner limit, and it may use $`t`$. Then ask at which angles the ray starts and stops to hit the region.

## One petal of a rose

The curve $`r = 2\cos 3t`$ is a flower with three petals ([TR65](/tracks/trigonometry/tr65-hearts-roses-and-spirals)). How large is one petal?

```graph
alt: The rose r = 2 cos(3t) with three petals. A ray turns with a slider. It runs from the origin to the edge of the petal.
x: -2.2..2.6
y: -2..2
size: equal
slider a = 15 (-30..30 step 5)
r = 2cos(3t) for t in 0..pi
segment (0, 0) (2cos(a*pi/60)*cos(a*pi/180), 2cos(a*pi/60)*sin(a*pi/180))
point (2cos(a*pi/60)*cos(a*pi/180), 2cos(a*pi/60)*sin(a*pi/180))
show "angle in degrees" = a
show "r at the edge" = 2cos(a*pi/60)
```

The ray goes from $`r = 0`$ to $`r = 2\cos 3t`$. The petal starts and ends where this is 0: $`3t = \pm\frac{\pi}{2}`$, so $`t = \pm\frac{\pi}{6}`$.

```math
\int_{-\pi/6}^{\pi/6} \int_0^{2\cos 3t} r \, dr \, dt = \int_{-\pi/6}^{\pi/6} 2\cos^2 3t \, dt = \frac{\pi}{3}
```

The inner integral is $`\frac{1}{2} r^2`$ at the edge, and that's the old formula for areas around a pole ([CA58](/tracks/calculus/ca58-around-the-pole)). Now you know where its $`\frac{1}{2}`$ comes from, and you can put any function inside.

## A circle next to the origin

The circle with the middle $`(1, 0)`$ and the radius 1 touches the origin. In $`x`$ and $`y`$, it's $`x^2 + y^2 = 2x`$. Translate it:

```math
r^2 = 2r\cos t \quad\Rightarrow\quad r = 2\cos t
```

The ray hits this circle from $`t = -\frac{\pi}{2}`$ to $`\frac{\pi}{2}`$. The average distance from the origin, over all its points, needs

```math
\int_{-\pi/2}^{\pi/2} \int_0^{2\cos t} r \cdot r \, dr \, dt = \int_{-\pi/2}^{\pi/2} \frac{8\cos^3 t}{3} \, dt = \frac{8}{3} \cdot \frac{4}{3} = \frac{32}{9}
```

divided by the area $`\pi`$: about 1.13.

## Straight lines

Even a straight edge can be written with $`r`$. The line $`x = 1`$ is $`r\cos t = 1`$, so $`r = \frac{1}{\cos t}`$. The triangle with the corners $`(0, 0)`$, $`(1, 0)`$ and $`(1, 1)`$ is $`0 \le t \le \frac{\pi}{4}`$ and $`0 \le r \le \frac{1}{\cos t}`$. That's helpful if the function is round, although the region isn't.

> [!PITFALL]
> $`r`$ is a distance here, so it can't be negative. For $`r = 2\cos 3t`$, the angles from $`\frac{\pi}{6}`$ to $`\frac{\pi}{2}`$ give negative numbers. Leave them out and take one petal three times, or the area comes out wrong.

> [!TIP]
> `inpolar(1, (r, 0, 2cos(3t)), (t, -pi/6, pi/6))` ([try it](/math#inpolar%281%2C%20%28r%2C%200%2C%202cos%283t%29%29%2C%20%28t%2C%20-pi%2F6%2C%20pi%2F6%29%29)) gives the area of one petal, and the graph tool draws it with the line `r = 2cos(3t)`.

## Practice

1. How large are all three petals together?
2. What's the edge of the circle $`x^2 + y^2 = 6y`$ in polar coordinates, as $`r = ...`$?
3. Between which angles does a ray hit it?
4. What's the line $`y = 2`$ in polar coordinates, as $`r = ...`$?
5. How large is the area inside the heart $`r = 1 + \cos t`$?
6. $`\int_0^{\pi/2} \int_0^{\sin t} r \, dr \, dt`$
7. How large is the area inside $`r = 3`$ and outside $`r = 1 + \cos t`$?
8. A spiral has the edge $`r = t`$, for $`0 \le t \le 2\pi`$. How large is the area between it and the x-axis?
9. $`\int_{-\pi/2}^{\pi/2} \int_0^{2\cos t} r\cos t \cdot r \, dr \, dt`$

:::solution Answers
1. $`\pi`$. $`3 \cdot \frac{\pi}{3}`$
2. $`6\sin t`$. $`r^2 = 6r\sin t`$
3. $`0`$ to $`\pi`$. The circle is above the x-axis.
4. $`\frac{2}{\sin t}`$. $`r\sin t = 2`$
5. $`\frac{3\pi}{2}`$. $`\frac{1}{2}\int_0^{2\pi} (1 + 2\cos t + \cos^2 t) \, dt = \frac{1}{2}(2\pi + \pi)`$
6. $`\frac{\pi}{8}`$. $`\frac{1}{2}\int_0^{\pi/2} \sin^2 t \, dt`$
7. $`\frac{15\pi}{2}`$. $`9\pi - \frac{3\pi}{2}`$, because the heart is completely inside
8. $`\frac{4\pi^3}{3}`$. $`\int_0^{2\pi} \frac{t^2}{2} \, dt = \frac{(2\pi)^3}{6}`$
9. $`\pi`$. It's the integral of $`x`$ over the circle around $`(1, 0)`$. On average, $`x`$ is 1 there, and the area is $`\pi`$.
:::

## Self-check

> [!CHECK]
> - Which two questions do you ask the turning ray?
> - How do you turn the equation of a circle into $`r = ...`$?
> - What goes wrong if $`r`$ gets negative?

## Checkpoint

Polar coordinates have one more trick, the most beautiful of this unit. They solve an integral that has nothing round in it at all: [MV40](/tracks/multivariable-calculus/mv40-the-secret-of-the-bell).
