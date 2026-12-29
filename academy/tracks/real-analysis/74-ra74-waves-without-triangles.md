---
title: "RA74: Waves without triangles"
group: "Unit 5: Sequences of functions"
summary: Sine and cosine as two power series. The circle, the number pi and all the formulas come out at the end.
---
## What you'll learn

- sine and cosine without angles and triangles
- how to prove the formulas from slopes alone
- what $`\pi`$ is, for somebody who has never seen a circle

## Two series

In [RA37](/tracks/real-analysis/ra37-build-new-ones), sine and cosine were borrowed from geometry. Geometry needs angles, angles need the length of an arc, and that needs integrals. Now you can start clean:

```math
S(x) = x - \frac{x^3}{3!} + \frac{x^5}{5!} - \dots, \qquad C(x) = 1 - \frac{x^2}{2!} + \frac{x^4}{4!} - \dots
```

Like the exponential, both converge for every $`x`$. Take the derivative term by term ([RA72](/tracks/real-analysis/ra72-power-series-are-smooth)):

```math
S' = C, \quad C' = -S, \quad S(0) = 0, \quad C(0) = 1
```

These four facts are all you need. Forget the series again.

## The circle appears

> [!NOTE]
> $`S(x)^2 + C(x)^2 = 1`$ for all $`x`$.

> **Why?** The derivative of the left side is $`2SC + 2C \cdot (-S) = 0`$. So it's constant ([RA54](/tracks/real-analysis/ra54-what-a-slope-tells)), and at 0, it's $`0 + 1 = 1`$. ∎

So the point $`(C(x), S(x))`$ is always on the circle with the radius 1. In particular, both sizes are at most 1. From the series, you wouldn't see that in a hundred years.

And how fast does the point move? Its velocity is $`(C', S') = (-S, C)`$, and the length of that is $`\sqrt{S^2 + C^2} = 1`$. So in the time $`x`$, the point goes exactly the way $`x`$ along the circle. That's what an angle in radians is. The geometry was right all along.

## Only one wave with this start

> [!NOTE]
> If $`f'' = -f`$ with $`f(0) = 0`$ and $`f'(0) = 0`$, then $`f`$ is 0 everywhere.

> **Why?** The derivative of $`f^2 + (f')^2`$ is $`2ff' + 2f'f'' = 2ff' - 2f'f = 0`$. So it's constant, and at 0, it's 0. A sum of two squares is only 0 if both are. ∎

This small lemma is a machine for formulas. To prove that two expressions are the same, check that both follow $`f'' = -f`$, and that they start with the same value and the same slope.

> [!NOTE]
> $`S(x + c) = S(x)C(c) + C(x)S(c)`$ and $`C(x + c) = C(x)C(c) - S(x)S(c)`$.

> **Why?** Fix $`c`$. As functions of $`x`$, both sides of the first line follow $`f'' = -f`$. At $`x = 0`$, both sides are $`S(c)`$, and both slopes are $`C(c)`$. So their difference is 0. The second line is the derivative of the first one. ∎

## Where pi comes from

$`C(0) = 1`$. Is $`C`$ ever 0? Look at $`x = 2`$:

```math
C(2) = 1 - \frac{4}{2} + \frac{16}{24} - \frac{64}{720} + \dots
```

From the second term on, the sizes fall, so the sum is below $`1 - 2 + \frac{2}{3} = -\frac{1}{3}`$. The sign changes between 0 and 2, so there's a zero ([RA42](/tracks/real-analysis/ra42-nothing-is-skipped)). Take the smallest one, and call it $`\frac{\pi}{2}`$.

> [!NOTE]
> **Definition.** $`\pi`$ is two times the smallest positive zero of $`C`$.

```graph
alt: The curves of cosine and sine from 0 to 7. The cosine starts at 1 and crosses the axis at about 1.57. There, the sine reaches 1.
title: Half of pi is where the cosine is 0 for the first time
x: 0..7
y: -1.5..1.5
xstep: 1
ystep: 1
y = cos(x)
y = sin(x)
point (1.5708, 0) "pi/2"
point (3.1416, 0) "pi"
```

Now walk on from there:

- Up to $`\frac{\pi}{2}`$, $`C`$ is above 0, so $`S`$ rises. And $`S(\frac{\pi}{2})^2 = 1 - 0`$, so $`S(\frac{\pi}{2}) = 1`$.
- The formulas for sums give $`S(x + \frac{\pi}{2}) = C(x)`$ and $`C(x + \frac{\pi}{2}) = -S(x)`$.
- Do that twice: $`S(x + \pi) = -S(x)`$. Four times: $`S(x + 2\pi) = S(x)`$. The wave repeats.

Nobody put a circle in. It came out.

## The most famous line

Allow $`i`$ with $`i^2 = -1`$ in the series of $`e^x`$. Everything about sizes and absolute convergence works the same for complex numbers. Sort the terms by even and odd:

```math
e^{ix} = 1 + ix - \frac{x^2}{2!} - \frac{ix^3}{3!} + \frac{x^4}{4!} + \dots = C(x) + iS(x)
```

With $`x = \pi`$: $`e^{i\pi} = -1`$. You know this line from [CA74](/tracks/calculus/ca74-five-numbers-in-one-line). Now each part of it has a definition, and nothing is borrowed any more.

> [!PITFALL]
> While you prove things about $`S`$ and $`C`$, don't use what you know from trigonometry. It would be a circle in the other sense of the word.

> [!TIP]
> `seriessolve([-1, 0], [0, 1], 7)` ([try it](/math#seriessolve%28%5B-1%2C%200%5D%2C%20%5B0%2C%201%5D%2C%207%29)) finds the series of the sine only from $`y'' = -y`$, $`y(0) = 0`$ and $`y'(0) = 1`$.

## Practice

Only use the facts from this lesson.

1. $`S(a) = \frac{3}{5}`$ and $`0 < a < \frac{\pi}{2}`$. What's $`C(a)`$?
2. In exercise 1: what's $`S(2a)`$?
3. What's $`S(\pi)`$?
4. What's $`C(\pi)`$?
5. What's the slope of $`S`$ at $`\frac{\pi}{2}`$?

And now:

6. What's the factor of $`x^5`$ in the series of $`S`$?
7. $`f'' = -f`$, $`f(0) = 3`$ and $`f'(0) = 0`$. What's $`f(\pi)`$?
8. $`f'' = -f`$, $`f(0) = 1`$ and $`f'(0) = 2`$. What's $`f(\frac{\pi}{2})`$?
9. $`f'' = -4f`$, $`f(0) = 0`$ and $`f'(0) = 2`$. What's the factor of $`x^3`$ in its series?

:::solution Answers
1. $`\frac{4}{5}`$. $`1 - \frac{9}{25} = \frac{16}{25}`$, and $`C`$ is above 0 there.
2. $`\frac{24}{25}`$. $`2 \cdot \frac{3}{5} \cdot \frac{4}{5}`$
3. $`0`$. $`S(\frac{\pi}{2} + \frac{\pi}{2}) = C(\frac{\pi}{2})`$
4. $`-1`$. $`-S(\frac{\pi}{2})`$
5. $`0`$. The slope is $`C`$.
6. $`\frac{1}{120}`$.
7. $`-3`$. It's $`3C(x)`$.
8. $`2`$. It's $`C(x) + 2S(x)`$.
9. $`-\frac{4}{3}`$. It's $`S(2x)`$, and $`-\frac{2^3}{3!} = -\frac{4}{3}`$.
:::
