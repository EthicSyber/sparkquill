---
title: "TR69: All the roots"
group: "Unit 6: Vectors and polar form"
summary: The equation z³ = 8 has three solutions. They sit on a circle, like the numbers of a clock.
---
## What you'll learn

- how to find every root of a complex number
- why there are always exactly $`n`$ of them
- how the roots divide a circle

## Read it backwards

*Solve $`z^3 = 8i`$.* Say $`z`$ has the size $`r`$ and the angle $`\theta`$. Then $`z^3`$ has the size $`r^3`$ and the angle $`3\theta`$. And $`8i`$ has the size 8 and the angle 90°. So

- $`r^3 = 8`$, and that means $`r = 2`$,
- $`3\theta`$ has to be the direction 90°.

But 90°, 450° and 810° are all **the same direction**! Divide each by 3:

```math
\theta = 30^\circ, 150^\circ, 270^\circ
```

The next one, 1170°, gives 390°, and that's 30° again. So there are exactly three solutions:

```math
z = \sqrt{3} + i \text{ or } z = -\sqrt{3} + i \text{ or } z = -2i
```

> **A number other than 0 has exactly n different n-th roots. They all have the same size, and they're 360° divided by n apart.**

That's the same trap as in [TR41](/tracks/trigonometry/tr41-more-turns-inside): with $`3\theta`$ inside, look through three full turns, or you lose solutions.

## A regular shape

The same size means that they lie on a circle. The same distance between the angles means that they're the corners of a regular polygon:

```graph
alt: The unit circle in the complex plane. The solutions of z to the power n equals 1 are the corners of a regular polygon in it. One corner is always at 1. A slider changes n from 3 to 12.
title: The solutions of zⁿ = 1
x: -1.8..1.8
y: -1.4..1.4
xstep: 1
ystep: 1
size: equal
slider n = 5 (3..12 step 1)
circle (0, 0) 1
point (1, 0) "1"
point (cos(2pi/n), sin(2pi/n)) "first"
curve (cos(pi/n)/cos(t - 2pi/n*floor(t*n/(2pi)) - pi/n)*cos(t), cos(pi/n)/cos(t - 2pi/n*floor(t*n/(2pi)) - pi/n)*sin(t)) for t in 0..2pi
show "degrees apart" = 360/n
```

The solutions of $`z^n = 1`$ are the **roots of unity**. One of them is always 1. The first one after it, $`\cos\frac{360^\circ}{n} + i\sin\frac{360^\circ}{n}`$, makes all the others: they're its powers.

*Solve $`z^4 = 1`$.* The angles are 0°, 90°, 180° and 270°:

```math
z = 1 \text{ or } z = i \text{ or } z = -1 \text{ or } z = -i
```

In the real numbers, you only saw 1 and -1. The other two were always there, a quarter turn away.

## One is enough

If you know one root, you get the others by turning. *Solve $`z^3 = -27`$.* You see one solution right away: $`-3`$. It has the angle 180°. The others are 120° away, at 60° and 300°, with the same size 3:

```math
z = -3 \text{ or } z = \frac{3}{2} + \frac{3\sqrt{3}}{2}i \text{ or } z = \frac{3}{2} - \frac{3\sqrt{3}}{2}i
```

> [!PITFALL]
> The equation $`z^2 = 9`$ has two solutions, 3 and -3. The sign $`\sqrt{9}`$ still means only 3. "The roots of a number" and "the root sign" aren't the same thing.

> [!TIP]
> [`roots(8i, 3)`](/math#roots%288i,%203%29) finds all of them, for any number and up to the 24th root.

## Add them all up

What's the sum of all solutions of $`z^n = 1`$, for $`n`$ above 1? Think of them as arrows from the center. They pull in all directions equally, like people around a round table. Nothing moves, so the sum is **0**.

## Practice

1. Solve $`z^2 = i`$.
2. Solve $`z^3 = 1`$.
3. Solve $`z^4 = -16`$.
4. Solve $`z^3 = -8i`$.
5. By how many degrees are neighbors among the solutions of $`z^{12} = 5`$ apart?
6. Solve $`z^2 = 3 + 4i`$. One solution is $`2 + i`$.
7. How many **real** solutions does $`z^6 = 64`$ have?
8. One solution of $`z^5 = w`$ has the angle 10°. What's the largest angle of a solution, from 0° to 360°?
9. What's the sum of all solutions of $`z^7 = 1`$?

:::solution Answers
1. $`z = \frac{\sqrt{2}}{2} + \frac{\sqrt{2}}{2}i \text{ or } z = -\frac{\sqrt{2}}{2} - \frac{\sqrt{2}}{2}i`$. The angles are 45° and 225°.
2. $`z = 1 \text{ or } z = -\frac{1}{2} + \frac{\sqrt{3}}{2}i \text{ or } z = -\frac{1}{2} - \frac{\sqrt{3}}{2}i`$
3. $`z = \sqrt{2} + \sqrt{2}i \text{ or } z = -\sqrt{2} + \sqrt{2}i \text{ or } z = -\sqrt{2} - \sqrt{2}i \text{ or } z = \sqrt{2} - \sqrt{2}i`$. The first angle is 45°, a quarter of 180°.
4. $`z = 2i \text{ or } z = -\sqrt{3} - i \text{ or } z = \sqrt{3} - i`$. The angles are 90°, 210° and 330°.
5. $`30^\circ`$
6. $`z = 2 + i \text{ or } z = -2 - i`$. Two roots lie opposite each other.
7. $`2`$. They're 2 and -2, at 0° and 180°.
8. $`298^\circ`$, from $`10^\circ + 4 \cdot 72^\circ`$.
9. $`0`$
:::

## Self-check

> [!CHECK]
> - Why does $`z^3 = 8i`$ have three solutions and not one?
> - Which shape do the solutions make?
> - How do you get all roots from a single one?

## Checkpoint

That was the last new idea of this track. Time to look back, and to look ahead: [TR70](/tracks/trigonometry/tr70-the-whole-of-trigonometry).
