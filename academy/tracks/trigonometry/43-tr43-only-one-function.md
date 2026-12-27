---
title: "TR43: Only one function"
group: "Unit 4: Inverse functions and equations"
summary: Two different functions in one equation are one too many. An identity turns one into the other.
---
## What you'll learn

- how to choose an identity for an equation
- how to deal with $`2x`$ next to $`x`$
- what to do with $`\sin x = \cos x`$

## What stops you

In $`2\cos^2 x + 3\sin x = 3`$, there's a cosine **and** a sine. You can't write $`u`$ for both. But you know how to turn a squared cosine into a sine: $`\cos^2 x = 1 - \sin^2 x`$.

*Solve it for $`0 \le x < 2\pi`$.*

```math
\begin{aligned}
2\cos^2 x + 3\sin x &= 3 \\
2(1 - \sin^2 x) + 3\sin x &= 3 && \text{Pythagoras} \\
2\sin^2 x - 3\sin x + 1 &= 0 && \text{to one side} \\
(2\sin x - 1)(\sin x - 1) &= 0 && \text{factor} \\
\sin x = \frac{1}{2} &\text{ or } \sin x = 1 && \text{one factor is 0}
\end{aligned}
```

The solutions are $`\frac{\pi}{6}`$, $`\frac{\pi}{2}`$ and $`\frac{5\pi}{6}`$.

> **Use an identity to get down to one function of one angle. Replace the one with the square.**

## 2x next to x

*Solve $`\sin 2x = \cos x`$ for $`0 \le x < 2\pi`$.* Two different angles are also one too many. The double angle ([TR30](/tracks/trigonometry/tr30-twice-the-angle)) turns $`2x`$ into $`x`$, and then there's a common factor:

```math
\begin{aligned}
\sin 2x &= \cos x \\
2\sin x \cos x &= \cos x && \text{double angle} \\
\cos x(2\sin x - 1) &= 0 && \text{to one side, factor} \\
\cos x = 0 &\text{ or } \sin x = \frac{1}{2} && \text{one factor is 0}
\end{aligned}
```

That gives $`\frac{\pi}{6}`$, $`\frac{\pi}{2}`$, $`\frac{5\pi}{6}`$ and $`\frac{3\pi}{2}`$. They're the four places where the two waves meet:

```graph
alt: The graphs of the sine of 2x and the cosine of x from 0 to 2 pi. They meet at pi over 6, pi over 2, 5 pi over 6 and 3 pi over 2.
title: Where two waves meet
x: -0.5..6.8
y: -2..2
xstep: pi/2
ystep: 1
y = sin(2x) "sin 2x"
y = cos(x) "cos x"
point (pi/6, cos(pi/6))
point (pi/2, 0)
point (5pi/6, cos(5pi/6))
point (3pi/2, 0)
```

For $`\cos 2x`$, there are three forms to choose from. Take the one that matches the rest: with $`\sin x`$ in the equation, it's $`\cos 2x = 1 - 2\sin^2 x`$.

## Sine equals cosine

*Solve $`\sin x = \cos x`$.* There's no square, so Pythagoras doesn't help. Divide by $`\cos x`$ instead:

```math
\begin{aligned}
\sin x &= \cos x \\
\tan x &= 1 && \text{divide by } \cos x \\
x &= \frac{\pi}{4} + \pi n
\end{aligned}
```

> [!NOTE]
> Didn't [TR42](/tracks/trigonometry/tr42-unwrap-it-first) forbid that? You may divide if you've made sure that nothing gets lost. Where $`\cos x`$ is 0, the sine is 1 or -1, so the two sides are different there. No solution is hiding.

That works for $`a\sin x = b\cos x`$ with any numbers.

## Which identity?

| You see | Use |
|---|---|
| $`\cos^2 x`$ and $`\sin x`$ | $`\cos^2 x = 1 - \sin^2 x`$ |
| $`\sin^2 x`$ and $`\cos x`$ | $`\sin^2 x = 1 - \cos^2 x`$ |
| $`\sin 2x`$ | $`\sin 2x = 2\sin x \cos x`$ |
| $`\cos 2x`$ and $`\sin x`$ | $`\cos 2x = 1 - 2\sin^2 x`$ |
| $`\cos 2x`$ and $`\cos x`$ | $`\cos 2x = 2\cos^2 x - 1`$ |
| $`\sec^2 x`$ and $`\tan x`$ | $`\sec^2 x = \tan^2 x + 1`$ |
| $`a\sin x = b\cos x`$ | divide by $`\cos x`$ |

## Practice

1. Solve $`2\sin^2 x + \cos x = 1`$ for $`0 \le x < 2\pi`$.
2. Solve $`\sin 2x = \sin x`$ for $`0 \le x < 2\pi`$.
3. Solve $`\cos 2x = \sin x`$ for $`0 \le x < 2\pi`$.
4. Solve $`\cos 2x + \cos x = 0`$ for $`0 \le x < 2\pi`$.
5. Find all solutions of $`\sin x = \sqrt{3}\cos x`$.
6. Find all solutions of $`\sin x + \cos x = 0`$.
7. Solve $`\sec^2 x = 2\tan x`$ for $`0 \le x < 2\pi`$.
8. Find all solutions of $`3\sin x = 4\cos x`$.
9. Solve $`\cos^2 x = 1 + \sin x`$ for $`0 \le x < 2\pi`$.

:::solution Answers
1. $`x = 0`$ or $`x = \frac{2\pi}{3}`$ or $`x = \frac{4\pi}{3}`$, from $`2\cos^2 x - \cos x - 1 = 0`$.
2. $`x = 0`$ or $`x = \frac{\pi}{3}`$ or $`x = \pi`$ or $`x = \frac{5\pi}{3}`$
3. $`x = \frac{\pi}{6}`$ or $`x = \frac{5\pi}{6}`$ or $`x = \frac{3\pi}{2}`$, from $`2\sin^2 x + \sin x - 1 = 0`$.
4. $`x = \frac{\pi}{3}`$ or $`x = \pi`$ or $`x = \frac{5\pi}{3}`$
5. $`x = \frac{\pi}{3} + \pi n`$, from $`\tan x = \sqrt{3}`$.
6. $`x = -\frac{\pi}{4} + \pi n`$
7. $`x = \frac{\pi}{4}`$ or $`x = \frac{5\pi}{4}`$, from $`(\tan x - 1)^2 = 0`$.
8. $`x = \tan^{-1}\frac{4}{3} + \pi n`$
9. $`x = 0`$ or $`x = \pi`$ or $`x = \frac{3\pi}{2}`$, from $`\sin x(\sin x + 1) = 0`$.
:::

## Self-check

> [!CHECK]
> - Which of the two functions do you replace if one has a square?
> - Which form of $`\cos 2x`$ do you take next to a cosine?
> - Why may you divide by $`\cos x`$ in $`\sin x = \cos x`$?

## Checkpoint

One kind is still missing: $`\sin x + \cos x = 1`$. Neither a square nor a common factor is in sight: [TR44](/tracks/trigonometry/tr44-check-what-comes-out).
