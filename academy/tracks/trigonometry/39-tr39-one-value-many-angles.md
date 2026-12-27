---
title: "TR39: One value, many angles"
group: "Unit 4: Inverse functions and equations"
summary: An equation such as sin x = 1/2 has solutions without end. Two short formulas hold them all.
---
## What you'll learn

- how to find every solution of $`\sin x = c`$
- what the letter $`n`$ does in an answer
- when there's only one solution per turn, or none

## Count the crossings

*Solve $`\sin x = \frac{1}{2}`$.* In a picture, you look for the places where the wave has the height $`\frac{1}{2}`$:

```graph
alt: The graph of the sine from minus 2 pi to 4 pi and a level line. A slider moves the line. At the height one half, it meets the wave twice in every period. Points mark the two places in the first period.
title: y = sin(x) and y = c
x: -6.3..12.6
y: -2..2
xstep: pi
ystep: 1
slider c = 0.5 (-1.4..1.4 step 0.1)
y = sin(x)
dashed line (0, c) (1, c)
point (asin(c), c)
point (pi - asin(c), c)
```

In every period, there are two of them. And because the wave never ends, there are infinitely many.

## Two angles, then full turns

1. **The first angle** comes from the inverse: $`\sin^{-1}\frac{1}{2} = \frac{\pi}{6}`$.
2. **The second angle** has the same height on the other side of the circle: $`\pi - \frac{\pi}{6} = \frac{5\pi}{6}`$.
3. **All the others** are full turns away from these two.

```math
\begin{aligned}
\sin x &= \frac{1}{2} \\
x &= \frac{\pi}{6} + 2\pi n && \text{the first angle} \\
x &= \frac{5\pi}{6} + 2\pi n && \text{the second one}
\end{aligned}
```

Here, $`n`$ stands for **any whole number**: 0, 1, 2 and so on, but also -1, -2 and so on. With $`n = 1`$, the first line gives $`\frac{13\pi}{6}`$, and with $`n = -1`$, it gives $`-\frac{11\pi}{6}`$. Two short lines, and all solutions are in there.

**These are all solutions of $`\sin x = c`$:**

```math
x = \sin^{-1} c + 2\pi n \qquad x = \pi - \sin^{-1} c + 2\pi n
```

> [!PITFALL]
> A calculator only gives you the first angle. If you stop there, you've lost half of the solutions.

## When the number isn't special

*Solve $`\sin x = 0.3`$.* Nothing changes. $`\sin^{-1} 0.3`$ is about 0.305, and that's the exact name for the angle:

```math
\begin{aligned}
\sin x &= 0.3 \\
x &= \sin^{-1} 0.3 + 2\pi n && \text{about } 0.305 \\
x &= \pi - \sin^{-1} 0.3 + 2\pi n && \text{about } 2.837
\end{aligned}
```

## At the ends, and in the middle

- $`\sin x = 1`$ has only **one** solution per turn, at the very top. Both formulas give the same: $`x = \frac{\pi}{2} + 2\pi n`$.
- $`\sin x = -1`$ has one, too: $`x = -\frac{\pi}{2} + 2\pi n`$.
- $`\sin x = 0`$ has two, 0 and $`\pi`$. They're half a turn apart, so one line is enough: $`x = \pi n`$.
- $`\sin x = 1.2`$ has **none**. The level line runs above the wave.

> [!NOTE]
> In degrees, write $`360^\circ n`$ instead of $`2\pi n`$: $`x = 30^\circ + 360^\circ n`$ or $`x = 150^\circ + 360^\circ n`$. Choose one unit, and don't mix them.

## How to check

Put a few numbers for $`n`$ into your answer, and take the sine. For $`\frac{\pi}{6} + 4\pi`$, it's $`\frac{1}{2}`$ again. In the [math tools](/math#solve%28sin%28x%29%20=%201/2%29), type `solve(sin(x) = 1/2)`.

## Practice

Find **all** solutions, with $`n`$ for any whole number.

1. Find all solutions of $`\sin x = \frac{\sqrt{2}}{2}`$.
2. Find all solutions of $`\sin x = \frac{\sqrt{3}}{2}`$.
3. Find all solutions of $`\sin x = -\frac{1}{2}`$.
4. Find all solutions of $`\sin x = -1`$.
5. Find all solutions of $`\sin x = 0`$.
6. Find all solutions of $`\sin x = \frac{2}{3}`$.
7. How many solutions does $`\sin x = \frac{1}{4}`$ have from 0 to $`6\pi`$?
8. How many solutions does $`\sin x = -\frac{5}{4}`$ have?

:::solution Answers
1. $`x = \frac{\pi}{4} + 2\pi n`$ or $`x = \frac{3\pi}{4} + 2\pi n`$
2. $`x = \frac{\pi}{3} + 2\pi n`$ or $`x = \frac{2\pi}{3} + 2\pi n`$
3. $`x = -\frac{\pi}{6} + 2\pi n`$ or $`x = \frac{7\pi}{6} + 2\pi n`$
4. $`x = -\frac{\pi}{2} + 2\pi n`$
5. $`x = \pi n`$
6. $`x = \sin^{-1}\frac{2}{3} + 2\pi n`$ or $`x = \pi - \sin^{-1}\frac{2}{3} + 2\pi n`$
7. $`6`$, two in each of the three turns.
8. $`0`$, because no sine is below -1.
:::

## Self-check

> [!CHECK]
> - Where does the second angle come from?
> - What does $`n`$ stand for?
> - Which values of $`c`$ give only one solution per turn?

## Checkpoint

For the cosine and the tangent, only the second step is different: [TR40](/tracks/trigonometry/tr40-mirrored-and-half-a-turn).
