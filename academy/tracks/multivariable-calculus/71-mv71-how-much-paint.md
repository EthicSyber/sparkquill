---
title: "MV71: How much paint"
group: "Unit 5: Flux and the big theorems"
summary: The area of a bent surface: small slanted pieces, added up.
---
## What you'll learn

- how to find the area of a bent surface
- the short formula for a graph
- why a sphere has the area $`4\pi R^2`$

## A net of small pieces

A sphere can't be rolled out flat, and neither can a dome. So how much paint does it need? Cut it into tiny pieces, as with everything.

```graph
alt: The dome z = 2 - x² - y² covered with a net of small pieces. Further down, the pieces are steeper and larger.
title: A dome made of small pieces
slider a = 20 (0..360 step 5)
view: a, 25
x: -2.3..2.3
y: -1.1..2.6
surface (v*cos(u), v*sin(u), 2 - v^2) for u in 0..2pi, v in 0..1.4
polygon (0.8, 0, 1.36) (1.1, 0, 0.79) (1.1cos(0.5), 1.1sin(0.5), 0.79) (0.8cos(0.5), 0.8sin(0.5), 1.36)
curve (1.4cos(t), 1.4sin(t), 0) for t in 0..2pi
axes 2, 2, 2.6
```

If $`u`$ grows by $`du`$ and $`v`$ by $`dv`$, the piece between is a small parallelogram, with the sides $`\vec{r}_u \, du`$ and $`\vec{r}_v \, dv`$. And the area of a parallelogram is the length of the cross product ([PC23](/tracks/precalculus/pc23-the-cross-product)):

> **$`\text{Area} = \iint |\vec{r}_u \times \vec{r}_v| \, du \, dv`$**

So the arrow from [MV70](/tracks/multivariable-calculus/mv70-straight-out-of-the-surface) did two jobs at once. Its direction is the normal, and its length is the size.

## Above the ground

For a graph, the normal is $`(-f_x, -f_y, 1)`$. So the area is

```math
\iint \sqrt{1 + f_x^2 + f_y^2} \, dx \, dy
```

It looks like the length of a curve ([CA55](/tracks/calculus/ca55-how-long-is-a-curve)), with one slope more. The root says how many times larger the roof is than the floor below it. On level ground, it's 1.

**A plane.** $`z = 2x + 2y`$ has the factor $`\sqrt{1 + 4 + 4} = 3`$. Above each square meter of floor, there are three square meters of roof.

**A bowl.** $`(r\cos t, r\sin t, r^2)`$ for $`r`$ from 0 to 1. The length of the normal is $`r\sqrt{1 + 4r^2}`$:

```math
2\pi \int_0^1 r\sqrt{1 + 4r^2} \, dr = \frac{\pi}{6}(5\sqrt{5} - 1) \approx 5.33
```

The disk below it only has $`\pi \approx 3.14`$.

## The sphere

The normal of a sphere is $`R\sin p`$ times the point, and the point has the length $`R`$. So a small piece is $`R^2 \sin p \, dp \, dt`$, and the whole sphere is

```math
R^2 \int_0^{2\pi} \int_0^{\pi} \sin p \, dp \, dt = R^2 \cdot 2\pi \cdot 2 = 4\pi R^2
```

That's the formula from geometry ([GE60](/tracks/geometry/ge60-spheres)), and now you know why. For $`p`$ only from 0 to $`p_1`$, you get a cap with the area $`2\pi R^2 (1 - \cos p_1)`$.

> [!PITFALL]
> Don't leave out the factor. $`\iint du \, dv`$ is only the area of the letters on paper, not the one of the surface. It's the $`r`$ in polar coordinates again.

> [!TIP]
> `surfacearea((r*cos(t), r*sin(t), r^2), (r, 0, 1), (t, 0, 2pi))` ([try it](/math#surfacearea%28%28r%2Acos%28t%29%2C%20r%2Asin%28t%29%2C%20r%5E2%29%2C%20%28r%2C%200%2C%201%29%2C%20%28t%2C%200%2C%202pi%29%29)) shows both arrows, the normal, its length and the integral.

## Practice

1. How large is the roof $`z = 2x + 2y`$ above $`0 \le x \le 3`$, $`0 \le y \le 1`$?
2. How large is a tube with the radius 3 and the height 5, without its lids?
3. How large is the cone $`(r\cos t, r\sin t, r)`$ for $`r`$ from 0 to 1?
4. How large is a sphere with the radius 3?
5. How large is the cap of the unit sphere for $`p`$ from 0 to $`\frac{\pi}{3}`$?
6. What's the length of the normal of $`(x, y, xy)`$ at $`x = 2`$, $`y = 2`$?
7. How large is the part of the plane $`x + y + z = 1`$ with $`x, y, z \ge 0`$?
8. How large is the torus $`((3 + \cos p)\cos t, (3 + \cos p)\sin t, \sin p)`$? Its small pieces are $`(3 + \cos p) \, dp \, dt`$.
9. A flat roof is tilted by 60 degrees. The floor below has 50 square meters. How large is the roof?

:::solution Answers
1. $`9`$. 3 times the floor
2. $`30\pi`$. $`2\pi \cdot 3 \cdot 5`$. Roll it out!
3. $`\sqrt{2}\pi`$. The normal has the length $`\sqrt{2} \, r`$.
4. $`36\pi`$
5. $`\pi`$. $`2\pi \cdot (1 - \frac{1}{2})`$
6. $`3`$. $`\sqrt{1 + 4 + 4}`$
7. $`\frac{\sqrt{3}}{2}`$. $`\sqrt{3}`$ times the area $`\frac{1}{2}`$ below it
8. $`12\pi^2`$. $`2\pi \cdot 6\pi`$. The cosine gives 0.
9. $`100`$. $`50 \div \cos 60^\circ`$
:::

## Self-check

> [!CHECK]
> - What does the length of $`\vec{r}_u \times \vec{r}_v`$ tell you?
> - Why is a roof never smaller than the floor below it?
> - Where does the $`\sin p`$ on a sphere come from?

## Checkpoint

You can cover a surface with small pieces. Now put a number on each of them: a weight, a temperature, a height. [MV72](/tracks/multivariable-calculus/mv72-a-shell-with-weight).
