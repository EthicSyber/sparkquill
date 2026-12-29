---
title: "MV40: The secret of the bell"
group: "Unit 3: Double and triple integrals"
summary: A curve with no antiderivative, and a detour through space that finds its area.
---
## What you'll learn

- how to find the area under the bell curve
- how a second dimension can make a problem easier
- where the $`\sqrt{2\pi}`$ in statistics comes from

## The missing number

The bell curve is everywhere in statistics ([ST40](/tracks/statistics/st40-the-bell-curve)). At its heart is $`e^{-x^2}`$. This function has no antiderivative that can be written down. And still, the area under the whole curve is an exact number:

```math
I = \int_{-\infty}^{\infty} e^{-x^2} \, dx
```

How do you find it, if the usual way is blocked? You leave the plane.

## Square it

It doesn't matter what the letter is called, so $`I`$ is also $`\int e^{-y^2} \, dy`$. Multiply the two. A product of two single integrals is a double integral ([MV34](/tracks/multivariable-calculus/mv34-either-way-around)):

```math
I^2 = \int_{-\infty}^{\infty} e^{-x^2} \, dx \cdot \int_{-\infty}^{\infty} e^{-y^2} \, dy = \iint e^{-x^2 - y^2} \, dA
```

over the whole plane. That's the volume of this hill:

```graph
alt: The surface z = e^(-x² - y²) in space: one round, smooth hill with the height 1, which gets flat quickly on every side.
slider a = 35 (0..360 step 5)
view: a, 25, 1.6
x: -3.6..3.6
y: -1.6..2.3
surface e^(-x^2 - y^2) for x in -2.2..2.2, y in -2.2..2.2
axes 2.8, 2.8, 1.4
```

And look, it's **round**. The function only depends on $`x^2 + y^2 = r^2`$.

## Turn it into polar coordinates

```math
I^2 = \int_0^{2\pi} \int_0^{\infty} e^{-r^2} \, r \, dr \, dt
```

There's the extra $`r`$, and this time, it isn't a nuisance. It's exactly what was missing. Now there is an antiderivative:

```math
\int_0^{\infty} r e^{-r^2} \, dr = \left[ -\frac{1}{2} e^{-r^2} \right]_0^{\infty} = \frac{1}{2}
```

So $`I^2 = 2\pi \cdot \frac{1}{2} = \pi`$, and

> $`\int_{-\infty}^{\infty} e^{-x^2} \, dx = \sqrt{\pi} \approx 1.772`$

There's no circle anywhere in $`e^{-x^2}`$. The $`\pi`$ comes from the round hill above it.

## The bell in statistics

The standard bell curve uses $`e^{-x^2/2}`$. The same way, with $`\int_0^{\infty} r e^{-r^2/2} \, dr = 1`$, the square is $`2\pi`$, and the area is $`\sqrt{2\pi}`$. Chances have to add up to 1, so it gets divided by that:

```math
\varphi(x) = \frac{1}{\sqrt{2\pi}} \, e^{-x^2/2}
```

If you've ever wondered why there's a $`\pi`$ in the formula for body heights and exam results: that's why.

> [!NOTE]
> The mathematician Lord Kelvin is said to have written this integral on the blackboard and told his class: a mathematician is one to whom this is as obvious as two times two is four.

> [!PITFALL]
> The trick needs the whole plane, or at least a round region. From 0 to 1, $`\int_0^1 e^{-x^2} \, dx`$ gives a square after squaring, and a square isn't round. That one is about 0.7468, and there's no formula for it.

> [!TIP]
> `inpolar(e^(-x^2 - y^2), (r, 0, inf), (t, 0, 2pi))` ([try it](/math#inpolar%28e%5E%28-x%5E2%20-%20y%5E2%29%2C%20%28r%2C%200%2C%20inf%29%2C%20%28t%2C%200%2C%202pi%29%29)) gives $`\pi`$. The tool knows `inf` for infinity.

## Practice

1. $`\int_0^{\infty} e^{-x^2} \, dx`$, only the right half
2. $`\int_0^{\infty} r e^{-r^2/2} \, dr`$
3. $`\int_{-\infty}^{\infty} e^{-x^2/2} \, dx`$
4. How much of the volume of the hill $`e^{-x^2 - y^2}`$ is above the unit disk?
5. How large is the whole volume under $`e^{-(x^2 + y^2)/4}`$?
6. So what's $`\int_{-\infty}^{\infty} e^{-x^2/4} \, dx`$?
7. $`\int_{-\infty}^{\infty} e^{-(x - 3)^2} \, dx`$
8. $`\int_{-\infty}^{\infty} x e^{-x^2} \, dx`$
9. Darts land around the middle of a board. The density is $`\frac{1}{\pi} e^{-r^2}`$, with $`r`$ in decimeters. What's the chance that a dart lands within $`r \le 1`$?

:::solution Answers
1. $`\frac{\sqrt{\pi}}{2}`$. The curve has two equal halves.
2. $`1`$. $`\left[ -e^{-r^2/2} \right]_0^{\infty}`$
3. $`\sqrt{2\pi}`$. The square is $`2\pi \cdot 1`$.
4. $`\pi(1 - e^{-1})`$. $`2\pi \left[ -\frac{1}{2}e^{-r^2} \right]_0^1`$, about 1.99
5. $`4\pi`$. $`2\pi \int_0^{\infty} r e^{-r^2/4} \, dr = 2\pi \cdot 2`$
6. $`2\sqrt{\pi}`$. The root of the volume
7. $`\sqrt{\pi}`$. Moving the curve to the side doesn't change its area.
8. $`0`$. The left half is the negative of the right half.
9. $`1 - e^{-1}`$. About 63 percent: number 4, divided by $`\pi`$
:::

## Self-check

> [!CHECK]
> - Why is it allowed to rename $`x`$ to $`y`$?
> - Which step brings in the circle?
> - What does the extra $`r`$ do for the antiderivative?

## Checkpoint

That was mathematics for its beauty. Now back to things that you can hold in your hand. Where do you put your finger so that a plate doesn't fall? [MV41](/tracks/multivariable-calculus/mv41-where-it-balances).
