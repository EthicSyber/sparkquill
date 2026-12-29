---
title: "MV72: A shell with weight"
group: "Unit 5: Flux and the big theorems"
summary: A function on a surface: value times a tiny piece of area.
---
## What you'll learn

- what an integral over a surface is
- how to find masses and averages on a shell
- how symmetry saves you most of the work

## From a wire to a shell

A wire has a density, and you added up density times length ([MV53](/tracks/multivariable-calculus/mv53-a-wire-with-weight)). A shell has one, too. Now it's density times area:

> **$`\iint_S f \, dS = \iint f(\vec{r}(u, v)) \, |\vec{r}_u \times \vec{r}_v| \, du \, dv`$**

There are three steps, always the same:

1. Give the surface two letters.
2. Put them into the function.
3. Multiply by the length of the normal, and integrate.

## The average height of a dome

Take the upper half of the unit sphere. How high is it on average? The height is $`z = \cos p`$, and a small piece is $`\sin p \, dp \, dt`$:

```math
\int_0^{2\pi} \int_0^{\pi/2} \cos p \sin p \, dp \, dt = 2\pi \cdot \frac{1}{2} = \pi
```

The dome has the area $`2\pi`$. So the average height is $`\frac{1}{2}`$, exactly half way up.

```graph
alt: The upper half of a sphere with the radius 2. A band runs around it at one height. A slider moves the band up and down.
title: A band around a dome
slider a = 35 (0..360 step 5)
view: a, 25
x: -3.2..3.2
y: -1.5..2.9
slider p = 60 (5..85 step 5)
surface (2cos(u)*sin(v), 2sin(u)*sin(v), 2cos(v)) for u in 0..2pi, v in 0..pi/2
curve (2sin(p*pi/180)*cos(t), 2sin(p*pi/180)*sin(t), 2cos(p*pi/180)) for t in 0..2pi
curve (2sin((p + 5)*pi/180)*cos(t), 2sin((p + 5)*pi/180)*sin(t), 2cos((p + 5)*pi/180)) for t in 0..2pi
axes 2.8
```

That's strange, isn't it? The dome gets narrower at the top. But there it's also flatter, so a band of the same height is wider. Both effects cancel: on a sphere, bands of the same height have the same area, no matter where. Archimedes was so proud of this that he wanted a sphere in a tube on his grave.

## Let symmetry work

What's $`\iint x \, dS`$ over a sphere around the origin? For each point with $`x`$, there's one with $`-x`$. So it's 0, without any integral.

And $`\iint z^2 \, dS`$ over the unit sphere? The sphere looks the same from all sides, so $`x^2`$, $`y^2`$ and $`z^2`$ give the same. Together they're $`x^2 + y^2 + z^2 = 1`$, and that gives the area $`4\pi`$. So each one is $`\frac{4\pi}{3}`$.

> [!PITFALL]
> $`f`$ has to be written with the letters of the surface. An $`x`$ that's left over in the integral means that a step is missing.

> [!TIP]
> `oversurface(z, (sin(p)*cos(t), sin(p)*sin(t), cos(p)), (p, 0, pi/2), (t, 0, 2pi))` ([try it](/math#oversurface%28z%2C%20%28sin%28p%29%2Acos%28t%29%2C%20sin%28p%29%2Asin%28t%29%2C%20cos%28p%29%29%2C%20%28p%2C%200%2C%20pi%2F2%29%2C%20%28t%2C%200%2C%202pi%29%29)) does all three steps.

## Practice

1. $`\iint 1 \, dS`$ over the unit sphere?
2. A tube with the radius 1 and the height 3 weighs 2 grams per square centimeter. All lengths are in centimeters. How heavy is it?
3. $`\iint z \, dS`$ over the tube $`(\cos t, \sin t, z)`$ for $`z`$ from 0 to 2?
4. How high is this tube on average?
5. $`\iint x \, dS`$ over the unit sphere?
6. $`\iint (x^2 + y^2) \, dS`$ over the unit sphere?
7. $`\iint (x + y + z) \, dS`$ over the part of the plane $`x + y + z = 1`$ with $`x, y, z \ge 0`$?
8. $`\iint z \, dS`$ over the cone $`(r\cos t, r\sin t, r)`$ for $`r`$ from 0 to 1?
9. How high is this cone on average?

:::solution Answers
1. $`4\pi`$. That's the area.
2. $`12\pi`$. $`2 \cdot 6\pi`$, in grams
3. $`4\pi`$. $`2\pi \int_0^2 z \, dz`$
4. $`1`$. $`4\pi \div 4\pi`$
5. $`0`$. Left and right cancel.
6. $`\frac{8\pi}{3}`$. Two of the three equal parts
7. $`\frac{\sqrt{3}}{2}`$. The function is 1 there, so it's the area.
8. $`\frac{2\sqrt{2}\pi}{3}`$. $`2\pi \int_0^1 r \cdot \sqrt{2} \, r \, dr`$
9. $`\frac{2}{3}`$. The area is $`\sqrt{2}\pi`$.
:::

## Self-check

> [!CHECK]
> - Which three steps does an integral over a surface have?
> - Why is the average height of a dome half its radius?
> - When does an integral over a sphere vanish?

## Checkpoint

So far, a surface was just there. For a flow through it, you have to choose: which side is the front? [MV73](/tracks/multivariable-calculus/mv73-which-side-is-out).
