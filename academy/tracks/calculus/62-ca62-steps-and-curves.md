---
title: "CA62: Steps and curves"
group: "Unit 5: Series"
summary: A sum is an area made of steps. Compare it with the area under a curve.
---
## What you'll learn

- how an integral decides whether a series converges
- which powers $`\frac{1}{k^p}`$ have a sum
- how much is missing when you stop

## Draw the sum

Each term of $`1 + \frac{1}{4} + \frac{1}{9} + \frac{1}{16} + \dots`$ is a rectangle: 1 wide and as high as the term. Lay them side by side, and put the curve $`y = \frac{1}{x^2}`$ on top:

```graph
alt: The curve 1 over x squared, falling from x = 1 on. Below it, rectangles of width 1 with the heights one quarter, one ninth, one sixteenth and so on touch the curve with their upper right corners.
title: From x = 1 on, the steps fit under the curve
x: -0.6..6.6
y: -0.18..1.45
xstep: 1
ystep: 0.5
y = 1/x^2 for 0.84..6.6
polygon (0, 0) (1, 0) (1, 1.0000) (0, 1.0000)
polygon (1, 0) (2, 0) (2, 0.2500) (1, 0.2500)
polygon (2, 0) (3, 0) (3, 0.1111) (2, 0.1111)
polygon (3, 0) (4, 0) (4, 0.0625) (3, 0.0625)
polygon (4, 0) (5, 0) (5, 0.0400) (4, 0.0400)
polygon (5, 0) (6, 0) (6, 0.0278) (5, 0.0278)
text (0.5, 0.5) "1"
text (1.5, 0.12) "1/4"
```

From $`x = 1`$ on, all the rectangles fit **under** the curve. The area there is finite ([CA51](/tracks/calculus/ca51-all-the-way-to-infinity)):

```math
\int_1^{\infty} \frac{1}{x^2} \, dx = 1
```

So the sum is at most $`1 + 1 = 2`$. The partial sums climb, but they can't get past 2. So they must settle somewhere.

For $`\frac{1}{x}`$, let each rectangle start where it touches the curve. Then the steps are **above** the curve, and

```math
1 + \frac{1}{2} + \dots + \frac{1}{n} > \int_1^{n + 1} \frac{1}{x} \, dx = \ln(n + 1)
```

The logarithm grows without end, so the sum does, too. This is the **integral test**:

> **Let $`f`$ be positive and falling. Then $`\sum_{k=1}^{\infty} f(k)`$ and $`\int_1^{\infty} f(x) \, dx`$ both converge, or both diverge.**

## The p-series

Now you get a whole family for free:

> **$`\sum_{k=1}^{\infty} \frac{1}{k^p}`$ converges if $`p > 1`$. If $`p \le 1`$, it diverges.**

The harmonic series, with $`p = 1`$, sits right on the border. $`\frac{1}{k^{1.001}}`$ is barely enough. And $`\frac{1}{k}`$ divided by a logarithm isn't:

```math
\int_2^{b} \frac{1}{x \ln x} \, dx = \ln(\ln b) - \ln(\ln 2)
```

That grows more slowly than nearly anything, but it grows. So $`\sum_{k=2}^{\infty} \frac{1}{k \ln k}`$ diverges.

## The value is another matter

The test says **whether**. It doesn't say **how much**: the area is 1, and the sum is not. For more than 80 years nobody could find it, until Leonhard Euler did in 1734, at the age of 27:

```math
\sum_{k=1}^{\infty} \frac{1}{k^2} = \frac{\pi^2}{6} \approx 1.6449
```

A sum of fractions, and there's a circle in it! For $`\frac{1}{k^3}`$ nobody knows such a formula to this day.

## How much is missing?

If you stop after $`n`$ terms, the rest is squeezed between two areas:

```math
\int_{n + 1}^{\infty} f(x) \, dx < \text{rest} < \int_n^{\infty} f(x) \, dx
```

The first 10 terms of $`\frac{1}{k^2}`$ give $`1.5498`$. The rest is between $`\frac{1}{11}`$ and $`\frac{1}{10}`$, so the whole is between $`1.6407`$ and $`1.6498`$. Ten terms, and you know Euler's number to two digits.

> [!PITFALL]
> The function has to be positive and falling, at least from some point on. For $`f(x) = \sin^2(\pi x)`$, all the terms are 0, but the area is infinite.

> [!TIP]
> [`converges(1/n^2)`](/math#converges%281%2Fn%5E2%29) knows the p-series, and [`converges(1/(n*ln(n)), n, 2)`](/math#converges%281%2F%28n%2Aln%28n%29%29%2C%20n%2C%202%29) uses the integral test. The 2 says where the sum starts.

## Practice

In problems 1 to 7, write "converges" or "diverges".

1. $`\sum_{k=1}^{\infty} \dfrac{1}{k^3}`$
2. $`\sum_{k=1}^{\infty} \dfrac{1}{\sqrt[3]{k}}`$
3. $`\sum_{k=1}^{\infty} \dfrac{1}{k \sqrt{k}}`$
4. $`\sum_{k=1}^{\infty} \dfrac{1}{k^2 + 1}`$
5. $`\sum_{k=2}^{\infty} \dfrac{1}{k (\ln k)^2}`$
6. $`\sum_{k=1}^{\infty} k e^{-k^2}`$
7. $`\sum_{k=1}^{\infty} \dfrac{\ln k}{k}`$
8. You stop $`\sum_{k=1}^{\infty} \dfrac{1}{k^3}`$ after 10 terms. What's the most that can be missing?
9. After how many terms of $`\sum_{k=1}^{\infty} \dfrac{1}{k^2}`$ can you be sure that less than $`0.001`$ is missing?

:::solution Answers
1. It converges, because $`p = 3`$.
2. It diverges, because $`p = \frac{1}{3}`$.
3. It converges, because $`p = \frac{3}{2}`$.
4. It converges. The area from 1 on is $`\frac{\pi}{4}`$.
5. It converges. The area from 2 on is $`\frac{1}{\ln 2}`$.
6. It converges. The area from 1 on is $`\frac{1}{2e}`$.
7. It diverges. The area up to $`b`$ is $`\frac{(\ln b)^2}{2}`$.
8. $`\dfrac{1}{200}`$, the area from 10 on.
9. $`1000`$ terms, because the rest is less than $`\frac{1}{n}`$.
:::

## Self-check

> [!CHECK]
> - Why do the steps fit under the curve?
> - Which exponents give a p-series that converges?
> - What does the integral test not tell you?

## Checkpoint

You don't have to integrate every time. Most series are close relatives of one you know: [CA63](/tracks/calculus/ca63-larger-or-smaller).
