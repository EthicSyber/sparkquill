---
title: "TR14: A quarter ahead"
group: "Unit 2: Waves"
summary: The cosine is the same wave as the sine. It only starts at the top.
---
## What you'll learn

- how the graph of the cosine looks
- how it's related to the sine
- which of the two waves is symmetric to the y-axis

## Start at the top

The cosine says how far **across** the point is. At the angle 0, the point is at the right end, so the cosine starts with 1:

| $`x`$ | $`0`$ | $`\frac{\pi}{2}`$ | $`\pi`$ | $`\frac{3\pi}{2}`$ | $`2\pi`$ |
|---|---|---|---|---|---|
| $`\cos x`$ | $`1`$ | $`0`$ | $`-1`$ | $`0`$ | $`1`$ |

Top, middle, bottom, middle, top. Here are both waves:

```graph
alt: Two waves between -1 and 1. The sine goes through the origin. The cosine is at its highest place, 1, at x = 0, and looks like the sine moved to the left by pi over 2.
title: The same wave twice
x: -3.6..9.5
y: -2..2
xstep: pi/2
ystep: 1
y = sin(x) "sin"
y = cos(x) "cos"
point (0, 1)
point (pi/2, 1)
```

## The same wave, a quarter turn earlier

The two curves have the same shape. The cosine does everything a quarter turn before the sine does it. You know the formula for that from [TR11](/tracks/trigonometry/tr11-mirrors-and-turns):

```math
\cos x = \sin\left(x + \frac{\pi}{2}\right)
```

And you know from [AT5](/tracks/algebra-2/at05-slide-a-graph) that $`x + \frac{\pi}{2}`$ moves a graph to the **left** by $`\frac{\pi}{2}`$. It fits. The other way round, the sine is the cosine moved to the right:

```math
\sin x = \cos\left(x - \frac{\pi}{2}\right)
```

> [!NOTE]
> Because the two are the same curve in two places, people call every wave of this shape a **sine wave** or a sinusoid, even when its formula has a cosine in it.

## Read it off

- **Domain and range** are the same as those of the sine.
- **Period:** $`2\pi`$ again.
- **Zeros:** at $`\frac{\pi}{2}`$ and every $`\pi`$ from there, so $`x = \frac{\pi}{2} + n\pi`$.
- **Highest places:** at the multiples of $`2\pi`$.
- **Symmetry:** the cosine is even. The y-axis is a mirror.

The symmetries are the formulas you've read off the circle, now as pictures:

```math
\begin{aligned}
\cos(-x) &= \cos x && \text{a mirror in the y-axis} \\
\sin(-x) &= -\sin x && \text{half a turn around the origin}
\end{aligned}
```

## Where do they meet?

*Where do the two waves cross between 0 and $`2\pi`$?* Sine and cosine are equal where the point on the circle is just as high as it is far across. That's on the line $`y = x`$ through the center, so at 45° and at 225°:

```math
x = \frac{\pi}{4} \qquad x = \frac{5\pi}{4}
```

At the first place, both are $`\frac{\sqrt{2}}{2}`$. At the second one, both are $`-\frac{\sqrt{2}}{2}`$.

## Practice

1. What is the value of $`y = \cos x`$ at $`x = \pi`$?
2. What is the value of $`y = \cos x`$ at $`x = 6\pi`$?
3. What is the value of $`y = \cos x`$ at $`x = \frac{\pi}{3}`$?
4. Which is the first zero of the cosine to the right of $`x = 2`$? Give the exact value.
5. Which is the first lowest place of the cosine to the right of $`x = 4`$? Give the exact value.
6. Write $`\cos\left(x - \frac{\pi}{2}\right)`$ as one function of $`x`$.
7. Write $`\sin\left(x + \frac{\pi}{2}\right)`$ as one function of $`x`$.
8. The cosine is about 0.54 at $`x = 1`$. How large is it at $`x = -1`$, rounded to two decimals?
9. The sine is at its lowest place at $`\frac{3\pi}{2}`$. How far to the left of it is the nearest lowest place of the cosine?
10. How many times do the sine and the cosine cross between $`0`$ and $`6\pi`$?

:::solution Answers
1. $`-1`$
2. $`1`$, after three full turns.
3. $`\frac{1}{2}`$
4. $`\frac{3\pi}{2}`$, about 4.71. The zero before it, $`\frac{\pi}{2}`$, is about 1.57.
5. $`3\pi`$, about 9.42. The one before it is at $`\pi`$.
6. $`\sin x`$
7. $`\cos x`$
8. $`0.54`$, because the cosine is even.
9. $`\frac{\pi}{2}`$. The cosine has it at $`\pi`$.
10. $`6`$, twice in each of the three periods.
:::

## Self-check

> [!CHECK]
> - Where does the cosine start, and why?
> - How do you get the cosine from the sine by moving it?
> - Which of the two waves is even, and which is odd?

## Checkpoint

Real waves aren't all between -1 and 1. Let's make them higher, and lift them up: [TR15](/tracks/trigonometry/tr15-how-high).
