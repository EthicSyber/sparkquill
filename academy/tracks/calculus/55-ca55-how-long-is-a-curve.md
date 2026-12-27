---
title: "CA55: How long is a curve?"
group: "Unit 4: More ways to integrate"
summary: Tiny straight pieces, each from the theorem of Pythagoras, make any length.
---
## What you'll learn

- how to measure the length of a curve
- the same for a point on the move
- the outside of a solid that was spun

## Tiny triangles

You can't lay a ruler on a curve. But a tiny piece of it is nearly straight. It goes $`dx`$ to the right and $`dy`$ up, so Pythagoras gives its length:

```math
\sqrt{(dx)^2 + (dy)^2} = \sqrt{1 + \left(\frac{dy}{dx}\right)^2} \, dx
```

Add up all the pieces:

```math
L = \int_a^b \sqrt{1 + \left(f'(x)\right)^2} \, dx
```

```graph
alt: The curve x to the power three halves from 0 to 4, with a small right triangle at one place. Its short sides are called dx and dy, and its long side lies along the curve.
title: Each tiny piece is the long side of a triangle
x: -0.6..5
y: -0.8..8.6
xstep: 1
ystep: 2
y = x^(3/2) for 0..4
segment (2.2, 2.2^(3/2)) (3, 2.2^(3/2))
segment (3, 2.2^(3/2)) (3, 3^(3/2))
segment (2.2, 2.2^(3/2)) (3, 3^(3/2))
text (2.6, 2.7) "dx"
text (3.25, 4.1) "dy"
point (0, 0)
point (4, 8)
```

*How long is $`y = x^{3/2}`$ from 0 to 4?* The slope is $`\frac{3}{2}\sqrt{x}`$, and its square is $`\frac{9x}{4}`$:

```math
L = \int_0^4 \sqrt{1 + \frac{9x}{4}} \, dx = \left[\frac{8}{27}\left(1 + \frac{9x}{4}\right)^{3/2}\right]_0^4 = \frac{80\sqrt{10} - 8}{27} \approx 9.07
```

The straight way from $`(0, 0)`$ to $`(4, 8)`$ is $`\sqrt{80} \approx 8.94`$. The curve is a bit longer, as it should be.

## Most roots are stubborn

This went well only because the root was kind. For the plain sine curve, there's already no formula. Then you use [CA50](/tracks/calculus/ca50-when-no-formula-helps): one hill is about $`3.82`$ long.

A hanging chain is one of the kind ones. Its shape is $`y = \frac{e^x + e^{-x}}{2}`$. With its slope, $`\frac{e^x - e^{-x}}{2}`$, the sum under the root is a square:

```math
1 + \left(\frac{e^x - e^{-x}}{2}\right)^2 = \left(\frac{e^x + e^{-x}}{2}\right)^2
```

So the chain from $`-1`$ to 1 has the length

```math
L = \int_{-1}^1 \frac{e^x + e^{-x}}{2} \, dx = e - \frac{1}{e}
```

## A point on the move

If a point moves with a clock ([PC14](/tracks/precalculus/pc14-a-point-on-the-move)), a tiny piece is its speed times $`dt`$:

```math
L = \int_a^b \sqrt{\left(x'(t)\right)^2 + \left(y'(t)\right)^2} \, dt
```

*How far does a point on a wheel travel in one turn?* On the cycloid ([PC19](/tracks/precalculus/pc19-wheels-and-loops)), $`x' = 1 - \cos t`$ and $`y' = \sin t`$. The sum of the squares is $`2 - 2\cos t`$, and that's $`4\sin^2\frac{t}{2}`$:

```math
L = \int_0^{2\pi} 2\sin\frac{t}{2} \, dt = \left[-4\cos\frac{t}{2}\right]_0^{2\pi} = 8
```

Exactly 8 times the radius. No $`\pi`$ anywhere, even though a wheel is round.

## Paint it

Spin a curve around the x-axis. Each tiny piece sweeps out a thin ring, $`2\pi`$ times the radius long and as wide as the piece. So the outside, the **surface**, is:

```math
S = \int_a^b 2\pi f(x) \sqrt{1 + \left(f'(x)\right)^2} \, dx
```

Now back to the endless trumpet from [CA53](/tracks/calculus/ca53-slice-by-slice), the curve $`\frac{1}{x}`$ from 1 on. The root is more than 1, so its surface is more than $`\int_1^{\infty} \frac{2\pi}{x} \, dx`$, and that diverges. The trumpet has the volume $`\pi`$, but an infinite surface. You can fill it with paint, but you can't paint it.

How can that be? A coat of paint has a thickness, and far out the trumpet is thinner than any coat. The puzzle mixes up an area with a volume.

> [!PITFALL]
> $`\sqrt{1 + (f')^2}`$ is **not** $`1 + f'`$. A root doesn't go term by term.

> [!TIP]
> [`arclength(x^(3/2), 0, 4)`](/math#arclength%28x%5E%283%2F2%29%2C%200%2C%204%29) measures a graph, [`arclength(t - sin(t), 1 - cos(t), 0, 2pi)`](/math#arclength%28t%20-%20sin%28t%29%2C%201%20-%20cos%28t%29%2C%200%2C%202pi%29) a point on the move, and [`surface(sqrt(x), 0, 2)`](/math#surface%28sqrt%28x%29%2C%200%2C%202%29) the outside of a solid.

## Practice

1. How long is $`y = 2x + 1`$ from 0 to 3?
2. How long is $`y = \dfrac{2}{3} x^{3/2}`$ from 0 to 3?
3. How long is $`y = \ln(\cos x)`$ from 0 to $`\dfrac{\pi}{4}`$?
4. A point moves on $`x = 3\cos t`$, $`y = 3\sin t`$, for $`t`$ from 0 to $`\pi`$. How far?
5. The same for $`x = t^2`$, $`y = t^3`$, for $`t`$ from 0 to 1.
6. How long is $`y = \dfrac{x^3}{6} + \dfrac{1}{2x}`$ from 1 to 2?
7. $`y = x`$ from 0 to 1 spins around the x-axis. How large is the surface?
8. The same for $`y = x^3`$ from 0 to 1.

:::solution Answers
1. $`3\sqrt{5}`$
2. $`\dfrac{14}{3}`$
3. $`\ln(1 + \sqrt{2})`$
4. $`3\pi`$, half of a circle.
5. $`\dfrac{13\sqrt{13} - 8}{27}`$
6. $`\dfrac{17}{12}`$, because the sum under the root is a square.
7. $`\sqrt{2}\pi`$
8. $`\dfrac{\pi(10\sqrt{10} - 1)}{27}`$
:::

## Self-check

> [!CHECK]
> - Which theorem is hidden in the formula for the length?
> - What do you do when the root has no antiderivative?
> - What does a tiny piece of a curve sweep out when it spins?

## Checkpoint

Next, something you can feel in your arms: [CA56](/tracks/calculus/ca56-heavy-lifting).
