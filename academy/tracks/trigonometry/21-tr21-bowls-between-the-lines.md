---
title: "TR21: Bowls between the lines"
group: "Unit 2: Waves"
summary: Secant, cosecant and cotangent are one over something. So their graphs grow out of the graphs you know.
---
## What you'll learn

- how to draw the secant from the cosine, and the cosecant from the sine
- how the cotangent looks next to the tangent

## One over the cosine

The secant is $`\frac{1}{\cos x}`$ ([TR9](/tracks/trigonometry/tr09-three-upside-down)). So draw the cosine first, and turn over every height:

- Where the cosine is 1, the secant is 1, too. The graphs **touch**. The same happens at -1.
- Where the cosine gets smaller, the secant gets larger. One over a half is 2, and one over a tenth is 10.
- Where the cosine is 0, the secant has an **asymptote**.

```graph
alt: A cosine wave between -1 and 1, and the secant. Between two dashed upright lines the secant is a bowl. The bowls take turns: one opens upward from the height 1, the next one opens downward from the height -1. They touch the wave at its tops and bottoms.
title: y = sec(x) sits on y = cos(x)
x: -4.7..7.8
y: -5..5
xstep: pi/2
ystep: 1
y = cos(x)
y = 1/cos(x)
dashed line (-pi/2, 0) (-pi/2, 1)
dashed line (pi/2, 0) (pi/2, 1)
dashed line (3pi/2, 0) (3pi/2, 1)
point (0, 1)
point (pi, -1)
point (2pi, 1)
```

A row of bowls, up and down in turns. The bowl of the secant is **not** a parabola, because it stays between two upright lines.

The heights between -1 and 1 are missing. Nothing in there is one over a cosine:

> **The range of the secant and of the cosecant is $`y \le -1`$ or $`y \ge 1`$.** Their period is $`2\pi`$.

## One over the sine

The cosecant does the same with the sine. Its asymptotes are where the sine is 0, at $`x = n\pi`$. And because the sine is the cosine a quarter turn later, the cosecant is the secant, moved to the right by $`\frac{\pi}{2}`$:

```math
\csc x = \sec\left(x - \frac{\pi}{2}\right)
```

## The cotangent falls

The cotangent is $`\frac{\cos x}{\sin x}`$. Its asymptotes are where the **sine** is 0, and its zeros are where the cosine is 0. So the two sets of places swap, compared with the tangent. And where the tangent rises, one over it falls:

```graph
alt: The graph of the cotangent. In each strip between two dashed upright lines, at 0, pi and 2 pi, it falls from far above to far below and crosses the x-axis in the middle of the strip.
title: y = cot(x)
x: -3.6..7.8
y: -5..5
xstep: pi/2
ystep: 1
y = cos(x)/sin(x)
dashed line (-pi, 0) (-pi, 1)
dashed line (pi, 0) (pi, 1)
dashed line (2pi, 0) (2pi, 1)
point (pi/2, 0)
point (3pi/2, 0)
```

All six on one page:

| Function | Period | Zeros | Asymptotes |
|---|---|---|---|
| $`\sin x`$ | $`2\pi`$ | $`n\pi`$ | none |
| $`\cos x`$ | $`2\pi`$ | $`\frac{\pi}{2} + n\pi`$ | none |
| $`\tan x`$ | $`\pi`$ | $`n\pi`$ | $`\frac{\pi}{2} + n\pi`$ |
| $`\cot x`$ | $`\pi`$ | $`\frac{\pi}{2} + n\pi`$ | $`n\pi`$ |
| $`\sec x`$ | $`2\pi`$ | none | $`\frac{\pi}{2} + n\pi`$ |
| $`\csc x`$ | $`2\pi`$ | none | $`n\pi`$ |

You don't have to learn it. Every line follows from the two waves at the top.

## With numbers in it

*Describe $`y = 2\sec 3x`$.* Draw the wave $`y = 2\cos 3x`$ with a thin line. The bowls sit on its tops and bottoms, at the heights 2 and -2. The asymptotes go through its zeros, and the period is $`\frac{2\pi}{3}`$.

> [!NOTE]
> The [math tools](/math#asymptotes%282sec%283x%29%29) find these lines, too: `asymptotes(2sec(3x))`.

## Practice

1. What is the value of $`y = \sec x`$ at $`x = \pi`$?
2. What is the value of $`y = \csc x`$ at $`x = \frac{\pi}{6}`$?
3. What is the value of $`y = \cot x`$ at $`x = \frac{\pi}{2}`$?
4. What's the period of $`y = \csc 5x`$?
5. What's the period of $`y = \cot 2x`$?
6. Which is the first asymptote of $`y = \csc x`$ to the right of $`x = 1`$?
7. Which is the first asymptote of $`y = \sec 2x`$ to the right of $`x = 0`$?
8. Which is the first asymptote of $`y = \cot \frac{x}{3}`$ to the right of $`x = 0`$?
9. What's the lowest height of the bowls of $`y = 4\sec x`$ that open upward?
10. For which heights $`c`$ does the line $`y = c`$ never meet the graph of $`y = \sec x`$?

:::solution Answers
1. $`-1`$
2. $`2`$, one over a half.
3. $`0`$, because the cosine is 0 there.
4. $`\frac{2\pi}{5}`$
5. $`\frac{\pi}{2}`$, because the cotangent has the period $`\pi`$.
6. $`x = \pi`$
7. $`x = \frac{\pi}{4}`$
8. $`x = 3\pi`$
9. $`4`$, where the cosine is 1.
10. For $`-1 < c < 1`$.
:::

## Self-check

> [!CHECK]
> - Where do the graphs of cosine and secant touch?
> - Where does the cotangent have asymptotes?
> - Which heights does the secant never reach?

## Checkpoint

Enough of drawing. What are all these waves good for? [TR22](/tracks/trigonometry/tr22-tides-wheels-and-long-days).
