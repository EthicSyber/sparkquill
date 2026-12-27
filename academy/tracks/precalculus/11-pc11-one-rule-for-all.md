---
title: "PC11: One rule for all"
group: "Unit 1: Conic sections"
summary: A point, a line, and one number. It makes every conic section.
---
## What you'll learn

- one definition for ellipse, parabola and hyperbola
- what the eccentricity really compares
- the equation of all conic sections in polar coordinates

## A point, a line, and a ratio

On a parabola, every point is **as far** from the focus as from the directrix. What if it's only half as far? Or twice as far? Try it:

```graph
alt: A focus F at the origin and a dashed directrix at x = 4. A slider changes the ratio e of the distance from the focus to the distance from the directrix. Below 1 the curve is an ellipse, at 1 a parabola, and above 1 a hyperbola.
title: The same ratio everywhere
size: equal
x: -12..8
y: -8..8
xstep: 2
ystep: 2
slider k = 0.5 (0.1..2 step 0.1)
curve (4*k*cos(t)/(1 + k*cos(t)), 4*k*sin(t)/(1 + k*cos(t))) for t in 0..2pi
dashed line (4, -1) (4, 1)
point F = (0, 0)
show "ratio" = k
```

Below 1, the curve closes: an ellipse. At exactly 1, it's a parabola. Above 1, a second branch appears on the other side of the line: a hyperbola. And this ratio is the number you already know, the eccentricity.

> **A conic section is made of all points whose distance from the focus is** $`e`$ **times the distance from the directrix.**

| $`e`$ | The curve |
|---|---|
| between 0 and 1 | ellipse |
| 1 | parabola |
| more than 1 | hyperbola |

A circle is the limit for $`e = 0`$. Its directrix would be infinitely far away.

## Check it with an ellipse

*Take all points that are half as far from $`(3, 0)`$ as from the line $`x = 12`$.* Square both distances. Half of the distance, squared, is a quarter:

```math
\begin{aligned}
(x - 3)^2 + y^2 &= \frac{1}{4}(x - 12)^2 \\
4x^2 - 24x + 36 + 4y^2 &= x^2 - 24x + 144 \\
3x^2 + 4y^2 &= 108 \\
\frac{x^2}{36} + \frac{y^2}{27} &= 1
\end{aligned}
```

It's an ellipse with $`a = 6`$ and $`c = \sqrt{36 - 27} = 3`$. So $`e = \frac{3}{6} = \frac{1}{2}`$, just as we wanted, and the focus is $`(3, 0)`$.

For an ellipse or a hyperbola around the origin, the directrix is at $`x = \frac{a^2}{c}`$. Here, that's $`\frac{36}{3} = 12`$. By symmetry, there's a second one at $`x = -12`$, for the other focus.

## In polar coordinates

Put the focus at the center of polar coordinates ([TR64](/tracks/trigonometry/tr64-curves-around-a-center)) and the directrix $`d`$ to the right of it. A point is $`r`$ from the focus and $`d - r\cos\theta`$ from the line:

```math
\begin{aligned}
r &= e(d - r\cos\theta) \\
r + er\cos\theta &= ed \\
r &= \frac{ed}{1 + e\cos\theta}
\end{aligned}
```

One short formula for all of them. That's how people calculate the orbits of planets and probes, with the sun at the center.

*Which curve is $`r = \frac{6}{2 + \cos\theta}`$?* The formula needs a 1 at the start of the denominator, so divide above and below by 2:

```math
r = \frac{3}{1 + \frac{1}{2}\cos\theta}
```

Now read off $`e = \frac{1}{2}`$. It's an ellipse. And $`ed = 3`$, so the directrix is $`d = 6`$ to the right.

> [!PITFALL]
> $`e`$ is the number in front of the cosine only if the denominator starts with 1.

With a minus, the directrix is on the left. With a sine, it's above or below, and the long axis is upright.

## The nearest point

At $`\theta = 0^\circ`$, the curve above has $`r = \frac{6}{3} = 2`$, and at $`180^\circ`$, it has $`r = \frac{6}{1} = 6`$. So the nearest point is 2 away and the farthest 6, and the long axis is $`2 + 6 = 8`$.

## Practice

Problems 1 to 3: which kind of curve is it?

1. $`r = \frac{5}{1 + \cos\theta}`$
2. $`r = \frac{12}{3 - 2\cos\theta}`$
3. $`r = \frac{4}{1 + 3\sin\theta}`$
4. What's the eccentricity of $`r = \frac{10}{5 + 4\cos\theta}`$?
5. How near does $`r = \frac{10}{4 + \cos\theta}`$ get to the center?
6. How long is the long axis of $`r = \frac{12}{3 - \cos\theta}`$?
7. All points are twice as far from $`(4, 0)`$ as from the line $`x = 1`$. What's the equation?
8. What's the directrix with positive $`x`$ of $`\frac{x^2}{25} + \frac{y^2}{9} = 1`$?
9. A conic section has $`e = \frac{2}{3}`$ and the directrix $`x = 9`$, with the focus at the origin. How far from the focus is it at $`\theta = 90^\circ`$?

:::solution Answers
1. A parabola, because $`e = 1`$.
2. An ellipse, because $`e = \frac{2}{3}`$.
3. A hyperbola, because $`e = 3`$.
4. $`\frac{4}{5}`$
5. $`2`$, at $`\theta = 0^\circ`$, where the cosine is largest.
6. $`9`$. The distances at 0° and 180° are 6 and 3.
7. $`\frac{x^2}{4} - \frac{y^2}{12} = 1`$, from $`(x - 4)^2 + y^2 = 4(x - 1)^2`$.
8. $`x = \frac{25}{4}`$, because $`c = 4`$.
9. $`6`$. The cosine is 0 there, so only $`ed`$ is left.
:::

## Self-check

> [!CHECK]
> - Which two distances does the eccentricity compare?
> - What does the denominator have to start with?
> - Why does a parabola have only one focus?

## Checkpoint

One curve is well understood. Now let two of them meet: [PC12](/tracks/precalculus/pc12-where-curves-meet).
