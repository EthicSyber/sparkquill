---
title: "TR42: Unwrap it first"
group: "Unit 4: Inverse functions and equations"
summary: Treat the sine like a letter until it stands alone. Then you know what to do.
---
## What you'll learn

- how to get a sine or cosine alone on one side
- how to solve equations that are quadratic in a sine
- why you must not divide by a sine

## The sine is a letter for now

*Solve $`2\sin x + 1 = 0`$.* Nothing about this is new. First do what you'd do for $`2u + 1 = 0`$:

```math
\begin{aligned}
2\sin x + 1 &= 0 \\
2\sin x &= -1 && \text{subtract 1} \\
\sin x &= -\frac{1}{2} && \text{divide by 2} \\
x &= -\frac{\pi}{6} + 2\pi n && \text{the first angle} \\
x &= \frac{7\pi}{6} + 2\pi n && \text{the second one}
\end{aligned}
```

> **First the algebra, then the angle.** Don't look for angles before the sine stands alone.

## Squares

*Solve $`4\cos^2 x = 3`$ for $`0 \le x < 2\pi`$.* Divide by 4, and take the root. Now you need **both** roots ([AL58](/tracks/algebra/al58-take-the-root)):

```math
\begin{aligned}
4\cos^2 x &= 3 \\
\cos^2 x &= \frac{3}{4} && \text{divide by 4} \\
\cos x = \frac{\sqrt{3}}{2} &\text{ or } \cos x = -\frac{\sqrt{3}}{2} && \text{both roots}
\end{aligned}
```

The first one gives $`\frac{\pi}{6}`$ and $`\frac{11\pi}{6}`$, the second one $`\frac{5\pi}{6}`$ and $`\frac{7\pi}{6}`$. That makes four solutions.

## A whole quadratic equation

*Solve $`2\sin^2 x - \sin x - 1 = 0`$ for $`0 \le x < 2\pi`$.* Write $`u`$ for $`\sin x`$. Then it's $`2u^2 - u - 1 = 0`$, and you can factor that ([AL52](/tracks/algebra/al52-factor-with-a-leading-number)):

```math
\begin{aligned}
2\sin^2 x - \sin x - 1 &= 0 \\
(2\sin x + 1)(\sin x - 1) &= 0 && \text{factor} \\
\sin x = -\frac{1}{2} &\text{ or } \sin x = 1 && \text{one factor is 0} \\
x = \frac{7\pi}{6} \text{ or } x = \frac{11\pi}{6} &\text{ or } x = \frac{\pi}{2} && \text{the angles}
\end{aligned}
```

Look at the picture. The curve touches the axis once and crosses it twice:

```graph
alt: The graph of y = 2 sin squared x minus sin x minus 1 from 0 to 2 pi. It touches the axis at pi over 2 and crosses it at 7 pi over 6 and 11 pi over 6.
title: y = 2 sin²(x) - sin(x) - 1
x: -0.5..6.8
y: -2..3
xstep: pi/2
ystep: 1
y = 2sin(x)^2 - sin(x) - 1
point (pi/2, 0)
point (7pi/6, 0)
point (11pi/6, 0)
```

## Solutions that lead nowhere

*Solve $`\cos^2 x - 3\cos x + 2 = 0`$.* It factors to $`(\cos x - 1)(\cos x - 2) = 0`$. The second factor would need $`\cos x = 2`$, and there's no such angle. So only $`\cos x = 1`$ is left, and that's $`x = 2\pi n`$.

> [!NOTE]
> That isn't a mistake. The equation for $`u`$ has two solutions, but only one of them is the cosine of something.

## Never divide by a sine

*Solve $`\sin x \cos x = \sin x`$ for $`0 \le x < 2\pi`$.* It's tempting to divide both sides by $`\sin x`$. Then $`\cos x = 1`$ is left, and you only find 0. But look: at $`x = \pi`$, both sides are 0, so $`\pi`$ is a solution as well!

You divided by something that can be 0, and the solutions where it **is** 0 got lost. Bring everything to one side and factor:

```math
\begin{aligned}
\sin x \cos x &= \sin x \\
\sin x \cos x - \sin x &= 0 && \text{to one side} \\
\sin x(\cos x - 1) &= 0 && \text{factor} \\
\sin x = 0 &\text{ or } \cos x = 1 && \text{one factor is 0}
\end{aligned}
```

The solutions are 0 and $`\pi`$.

> [!PITFALL]
> Dividing by an expression with $`x`$ loses solutions. Factor it out instead. It's the same with $`x^2 = 5x`$ in [AL56](/tracks/algebra/al56-solve-by-factoring).

## Practice

1. Find all solutions of $`2\cos x - \sqrt{3} = 0`$.
2. Solve $`3\tan x + 5 = 2`$ for $`0 \le x < 2\pi`$.
3. Solve $`4\sin^2 x = 1`$ for $`0 \le x < 2\pi`$.
4. Find all solutions of $`\tan^2 x = 3`$.
5. Solve $`2\cos^2 x + \cos x - 1 = 0`$ for $`0 \le x < 2\pi`$.
6. Solve $`\sin^2 x + 3\sin x + 2 = 0`$ for $`0 \le x < 2\pi`$.
7. Solve $`2\sin x \cos x = \cos x`$ for $`0 \le x < 2\pi`$.
8. Solve $`\tan^2 x = \tan x`$ for $`0 \le x < \pi`$.
9. How many solutions does $`\sin^2 x - 4\sin x = 0`$ have for $`0 \le x < 2\pi`$?

:::solution Answers
1. $`x = \frac{\pi}{6} + 2\pi n`$ or $`x = -\frac{\pi}{6} + 2\pi n`$
2. $`x = \frac{3\pi}{4}`$ or $`x = \frac{7\pi}{4}`$, from $`\tan x = -1`$.
3. $`x = \frac{\pi}{6}`$ or $`x = \frac{5\pi}{6}`$ or $`x = \frac{7\pi}{6}`$ or $`x = \frac{11\pi}{6}`$
4. $`x = \frac{\pi}{3} + \pi n`$ or $`x = -\frac{\pi}{3} + \pi n`$
5. $`x = \frac{\pi}{3}`$ or $`x = \pi`$ or $`x = \frac{5\pi}{3}`$, from $`(2\cos x - 1)(\cos x + 1) = 0`$.
6. $`x = \frac{3\pi}{2}`$. The factor $`\sin x + 2`$ is never 0.
7. $`x = \frac{\pi}{6}`$ or $`x = \frac{\pi}{2}`$ or $`x = \frac{5\pi}{6}`$ or $`x = \frac{3\pi}{2}`$
8. $`x = 0`$ or $`x = \frac{\pi}{4}`$
9. $`2`$, at 0 and $`\pi`$. The other factor would need the sine 4.
:::

## Self-check

> [!CHECK]
> - What do you do first with $`5\cos x - 2 = 1`$?
> - Which solutions of the quadratic equation can you throw away?
> - What goes wrong if you divide by $`\sin x`$?

## Checkpoint

Here, every equation had only sines or only cosines after the first step. What if both are in it, or $`2x`$ next to $`x`$? [TR43](/tracks/trigonometry/tr43-only-one-function).
