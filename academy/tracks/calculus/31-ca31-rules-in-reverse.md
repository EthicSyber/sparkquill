---
title: "CA31: Rules in reverse"
group: "Unit 3: Integrals"
summary: Every rule for derivatives, read from right to left.
---
## What you'll learn

- the power rule backwards, and its one exception
- how to integrate sums and multiples
- a short table that is worth knowing by heart

## The power rule backwards

The derivative of a power: the exponent comes to the front, and then it gets 1 smaller. Backwards means the opposite steps in the opposite order: **the exponent gets 1 bigger, and then you divide by the new exponent.**

```math
\int x^n \, dx = \frac{x^{n+1}}{n+1} + C \qquad (n \ne -1)
```

For $`x^4`$ that gives $`\frac{x^5}{5} + C`$. It works for every exponent, so write roots and fractions as powers first, as in [CA3](/tracks/calculus/ca03-any-exponent-will-do):

```math
\begin{aligned}
\int \sqrt{x} \, dx &= \int x^{1/2} \, dx = \frac{x^{3/2}}{3/2} + C = \frac{2}{3} x^{3/2} + C \\
\int \frac{1}{x^3} \, dx &= \int x^{-3} \, dx = \frac{x^{-2}}{-2} + C = -\frac{1}{2x^2} + C
\end{aligned}
```

## The one exception

For $`n = -1`$ you'd divide by 0. But you've met a function whose slope is $`\frac{1}{x}`$, in [CA10](/tracks/calculus/ca10-the-slope-of-a-logarithm): the logarithm. The absolute value makes it work for negative numbers, too:

```math
\int \frac{1}{x} \, dx = \ln|x| + C
```

```graph
alt: The curve y = 1/x, and dashed the logarithm of the absolute value of x. For x above 0 the dashed curve climbs, more and more slowly. For x below 0 it falls, and there 1/x is negative.
title: 1/x, and the function with this slope (dashed)
x: -5..5
y: -4..4
xstep: 1
ystep: 1
y = 1/x
dashed curve (t, ln(abs(t))) for t in -5..-0.01
dashed curve (t, ln(abs(t))) for t in 0.01..5
```

## Sums and multiples

A sum is done term by term, and a number in front stays, just as for derivatives. One $`C`$ is enough for the whole sum:

```math
\int (6x^2 - 4x + 3) \, dx = 2x^3 - 2x^2 + 3x + C
```

There's **no** such rule for products or fractions. Often you can rewrite them so that a sum is left:

```math
\begin{aligned}
\int x(x + 2) \, dx &= \int (x^2 + 2x) \, dx = \frac{x^3}{3} + x^2 + C \\
\int \frac{x^2 + 1}{x} \, dx &= \int \left(x + \frac{1}{x}\right) dx = \frac{x^2}{2} + \ln|x| + C
\end{aligned}
```

## The table

| Function | Antiderivative |
|---|---|
| $`x^n`$ | $`\frac{x^{n+1}}{n+1}`$, if $`n \ne -1`$ |
| $`\frac{1}{x}`$ | $`\ln\left\vert x\right\vert`$ |
| $`e^x`$ | $`e^x`$ |
| $`a^x`$ | $`\frac{a^x}{\ln a}`$ |
| $`\sin x`$ | $`-\cos x`$ |
| $`\cos x`$ | $`\sin x`$ |
| $`\frac{1}{\cos^2 x}`$ | $`\tan x`$ |
| $`\frac{1}{1 + x^2}`$ | $`\arctan x`$ |
| $`\frac{1}{\sqrt{1 - x^2}}`$ | $`\arcsin x`$ |

> [!PITFALL]
> The minus sign belongs to the **antiderivative of the sine**. With derivatives it belongs to the cosine. If you're not sure, take the derivative of your answer.

> [!WARNING]
> $`\int x \cdot e^x \, dx`$ is not $`\frac{x^2}{2} \cdot e^x`$. The derivative of a product isn't the product of the derivatives, so this can't work backwards either.

## Practice

1. $`\int x^6 \, dx`$
2. $`\int (3x^2 - 8x + 5) \, dx`$
3. $`\int \dfrac{4}{x} \, dx`$
4. $`\int \dfrac{1}{x^2} \, dx`$
5. $`\int 6\sqrt{x} \, dx`$
6. $`\int (2\sin x + e^x) \, dx`$
7. $`\int (x + 3)^2 \, dx`$
8. $`\int \dfrac{x^3 - 2}{x^2} \, dx`$
9. $`\int 2^x \, dx`$

:::solution Answers
1. $`\dfrac{x^7}{7} + C`$
2. $`x^3 - 4x^2 + 5x + C`$
3. $`4\ln|x| + C`$
4. $`-\dfrac{1}{x} + C`$
5. $`4x^{3/2} + C`$
6. $`-2\cos x + e^x + C`$
7. $`\dfrac{x^3}{3} + 3x^2 + 9x + C`$. Multiply out first.
8. $`\dfrac{x^2}{2} + \dfrac{2}{x} + C`$
9. $`\dfrac{2^x}{\ln 2} + C`$
:::

## Self-check

> [!CHECK]
> - Which two steps make the power rule backwards?
> - Why does $`x^{-1}`$ need a rule of its own?
> - What do you do with a product?

## Checkpoint

And how do you find out what $`C`$ is? [CA32](/tracks/calculus/ca32-where-did-it-start).
