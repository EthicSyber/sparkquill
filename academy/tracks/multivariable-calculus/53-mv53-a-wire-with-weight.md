---
title: "MV53: A wire with weight"
group: "Unit 4: Curves and vector fields"
summary: Integrate along a curve: value times a tiny piece of the way.
---
## What you'll learn

- what an integral along a curve is
- how to turn it into a normal integral
- how to find masses and averages on a wire

## A curved ground line

The integral $`\int f(x) \, dx`$ adds up heights along a straight axis. Now bend the axis into a curve $`C`$ on the ground, and put the heights on top. That's a curtain:

```graph
alt: A curtain stands on a half circle on the ground. Its upper edge goes up and down. The line integral is the area of the curtain.
title: A curtain on a curve
slider a = 300 (0..360 step 5)
view: a, 25
x: -3.5..3.5
y: -1.6..3.1
surface (2cos(u), 2sin(u), v) for u in 0..pi, v in 0..1 + sin(u)^2
curve (2cos(t), 2sin(t), 0) for t in 0..pi
curve (2cos(t), 2sin(t), 1 + sin(t)^2) for t in 0..pi
axes 3
```

Its area is the sum of height times width, for lots of narrow strips. The width of a strip is a tiny piece of the **curve**, called $`ds`$:

```math
\int_C f(x, y) \, ds
```

If $`f`$ is the density of a wire in grams per meter, you get its mass. If $`f = 1`$, you get its length.

## How to calculate it

Walk along the curve with $`\vec{r}(t)`$. In a tiny time $`dt`$, you go speed times $`dt`$:

> **$`ds = |\vec{v}| \, dt`$, so $`\int_C f \, ds = \int_a^b f(\vec{r}(t)) \cdot |\vec{v}(t)| \, dt`$**

Three steps: put the curve into the function, multiply by the speed, and integrate.

**Example.** The straight wire from $`(0, 0)`$ to $`(3, 4)`$ has the density $`x + 1`$. Take $`(3t, 4t)`$ with $`t`$ from 0 to 1. The speed is 5, and the density on the way is $`3t + 1`$:

```math
\int_0^1 (3t + 1) \cdot 5 \, dt = 5 \cdot \left( \frac{3}{2} + 1 \right) = \frac{25}{2}
```

**Around a half circle.** What's the integral of $`y`$ over the upper half of the unit circle? With $`(\cos t, \sin t)`$, the speed is 1:

```math
\int_0^{\pi} \sin t \, dt = 2
```

The half circle has the length $`\pi`$, so its average height is $`\frac{2}{\pi} \approx 0.64`$. A half **disk** has its balance point at $`\frac{4}{3\pi} \approx 0.42`$ ([MV41](/tracks/multivariable-calculus/mv41-where-it-balances)). For a wire, it's higher, because all of its mass is at the edge.

## Path or trip?

Go faster, and you get larger steps for a shorter time. Go backward, and the speed is still positive. So this integral only depends on the **path**, like the length. The mass of a wire doesn't care how you look along it.

> [!PITFALL]
> Don't forget the speed. $`\int_0^1 f(3t, 4t) \, dt`$ is 5 times too small. It's the same story as the $`r`$ in polar coordinates: a new letter needs a factor.

> [!TIP]
> `alongcurve(x*y, (cos(t), sin(t)), (t, 0, pi/2))` ([try it](/math#alongcurve%28x%2Ay%2C%20%28cos%28t%29%2C%20sin%28t%29%29%2C%20%28t%2C%200%2C%20pi%2F2%29%29)) takes the function, the curve and the range. In space, it works with three coordinates.

## Practice

1. $`\int_C 1 \, ds`$ for a circle with the radius 3?
2. A wire goes from $`(0, 0)`$ to $`(3, 4)`$ and has the density 2 everywhere. How heavy is it?
3. $`\int_C x \, ds`$ over the same wire?
4. $`\int_C xy \, ds`$ over the quarter of the unit circle with $`x \ge 0`$ and $`y \ge 0`$?
5. $`\int_C (x^2 + y^2) \, ds`$ over the whole circle with the radius 2?
6. $`\int_C y \, ds`$ along the line from $`(0, 0)`$ to $`(1, 1)`$?
7. $`\int_C z \, ds`$ over one turn of the helix $`(\cos t, \sin t, t)`$?
8. What's the average height of that turn?
9. A curtain hangs over the quarter circle from problem 4. At each place, it's $`2 + x`$ high. How large is its area?

:::solution Answers
1. $`6\pi`$. It's the length.
2. $`10`$. The length is 5.
3. $`\frac{15}{2}`$. $`\int_0^1 3t \cdot 5 \, dt`$
4. $`\frac{1}{2}`$. $`\int_0^{\pi/2} \cos t \sin t \, dt`$
5. $`16\pi`$. The function is 4 on the whole circle, and the length is $`4\pi`$.
6. $`\frac{\sqrt{2}}{2}`$. $`\int_0^1 t \cdot \sqrt{2} \, dt`$
7. $`2\sqrt{2}\pi^2`$. $`\int_0^{2\pi} t \sqrt{2} \, dt`$
8. $`\pi`$. Divide by the length $`2\sqrt{2}\pi`$.
9. $`\pi + 1`$. $`\int_0^{\pi/2} (2 + \cos t) \, dt`$
:::

## Self-check

> [!CHECK]
> - What is $`ds`$, and how do you write it with $`dt`$?
> - What happens to the integral if you walk the other way?
> - Why is the average height of the wire larger than the one of the disk?

## Checkpoint

So far, each point had a number: a height, a density. Now each point gets an **arrow**. [MV54](/tracks/multivariable-calculus/mv54-arrows-everywhere).
