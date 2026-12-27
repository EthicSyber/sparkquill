---
title: "CA69: Copy a function"
group: "Unit 5: Series"
summary: Build a polynomial with the same value, slope and bend at one point.
---
## What you'll learn

- how to imitate a function with a polynomial
- where the factorials come from
- how to choose a good center

## Better than a tangent

Near a point, a function looks like its tangent ([CA25](/tracks/calculus/ca25-close-enough)). The tangent has the right value and the right slope. But it's straight, and most functions bend. So take a parabola that also has the right **bend**, which is the second derivative. Then go on: a cubic with the right third derivative, and so on.

*Copy $`e^x`$ at 0.* All its derivatives are $`e^x`$, and at 0 they're all 1. Look for a polynomial $`p(x) = c_0 + c_1 x + c_2 x^2 + c_3 x^3`$ with the same derivatives there:

```math
\begin{aligned}
p(0) &= c_0 = 1 \\
p'(0) &= c_1 = 1 \\
p''(0) &= 2 c_2 = 1 \\
p'''(0) &= 6 c_3 = 1
\end{aligned}
```

Each time you take a derivative, an exponent comes down. So $`x^3`$ collects $`3 \cdot 2 \cdot 1 = 3!`$. You have to divide by that:

```math
p(x) = 1 + x + \frac{x^2}{2} + \frac{x^3}{6}
```

```graph
alt: The curve e to the x with three copies: the tangent 1 plus x, a parabola, and a cubic. All of them touch the curve at 0, and each one stays with it for longer.
title: Each copy stays with the curve for longer
x: -3.2..2.6
y: -1.4..6.6
xstep: 1
ystep: 1
y = e^x
dashed curve (t, 1 + t) for t in -2.3..2.6
dashed curve (t, 1 + t + t^2/2) for t in -3.2..2.45
dashed curve (t, 1 + t + t^2/2 + t^3/6) for t in -3..2.2
point (0, 1)
text (2.05, 2.55) "degree 1"
text (-2.35, 2.35) "degree 2"
text (-1.75, -0.95) "degree 3"
```

## The formula

**The Taylor polynomial of degree $`n`$ at the center $`a`$ is**

```math
T_n(x) = \sum_{k=0}^{n} \frac{f^{(k)}(a)}{k!} (x - a)^k
```

Here, $`f^{(k)}`$ is the $`k`$th derivative, and $`f^{(0)}`$ is the function itself. It's named after Brook Taylor. A table keeps things tidy. For $`\cos x`$ at 0:

| k | Derivative | At 0 | Divided by k! |
|---|---|---|---|
| 0 | $`\cos x`$ | $`1`$ | $`1`$ |
| 1 | $`-\sin x`$ | $`0`$ | $`0`$ |
| 2 | $`-\cos x`$ | $`-1`$ | $`-\frac{1}{2}`$ |
| 3 | $`\sin x`$ | $`0`$ | $`0`$ |
| 4 | $`\cos x`$ | $`1`$ | $`\frac{1}{24}`$ |

So $`\cos x \approx 1 - \frac{x^2}{2} + \frac{x^4}{24}`$. At $`x = 0.5`$ that's $`0.877604`$, and a calculator says $`0.877583`$.

## Choose the center

Take a point where you know the derivatives, close to where you need the value. *What's $`\sqrt{4.2}`$?* The center 0 is no good, because the root has no slope there. Take 4:

```math
f(4) = 2 \qquad f'(4) = \frac{1}{4} \qquad f''(4) = -\frac{1}{32}
```

```math
\sqrt{x} \approx 2 + \frac{x - 4}{4} - \frac{(x - 4)^2}{64}
```

With $`x - 4 = 0.2`$, you get $`2 + 0.05 - 0.000625 = 2.049375`$. The right value is $`2.049390`$.

> [!PITFALL]
> Put the center into the derivatives **before** you build the polynomial. $`1 + e^x \cdot x + \dots`$ isn't a polynomial. The numbers in front must be numbers.

> [!TIP]
> [`taylor(cos(x), 0, 4)`](/math#taylor%28cos%28x%29%2C%200%2C%204%29) shows the whole table. The 0 is the center and the 4 is the degree.

## Practice

Find the Taylor polynomial.

1. $`e^x`$ at 0, degree 4
2. $`\sin x`$ at 0, degree 5
3. $`\cos(2x)`$ at 0, degree 4
4. $`\ln(1 + x)`$ at 0, degree 3
5. $`\sqrt{x}`$ at 1, degree 2
6. $`\ln x`$ at 1, degree 3
7. $`\tan x`$ at 0, degree 3
8. $`\dfrac{1}{x}`$ at 2, degree 2
9. A function has $`f(0) = 2`$, $`f'(0) = 3`$ and $`f''(0) = 8`$. What's its Taylor polynomial of degree 2 at 0?

:::solution Answers
1. $`1 + x + \dfrac{x^2}{2} + \dfrac{x^3}{6} + \dfrac{x^4}{24}`$
2. $`x - \dfrac{x^3}{6} + \dfrac{x^5}{120}`$
3. $`1 - 2x^2 + \dfrac{2x^4}{3}`$
4. $`x - \dfrac{x^2}{2} + \dfrac{x^3}{3}`$
5. $`1 + \dfrac{x - 1}{2} - \dfrac{(x - 1)^2}{8}`$
6. $`(x - 1) - \dfrac{(x - 1)^2}{2} + \dfrac{(x - 1)^3}{3}`$
7. $`x + \dfrac{x^3}{3}`$
8. $`\dfrac{1}{2} - \dfrac{x - 2}{4} + \dfrac{(x - 2)^2}{8}`$
9. $`2 + 3x + 4x^2`$
:::

## Self-check

> [!CHECK]
> - What do a function and its Taylor polynomial have in common at the center?
> - Why do you divide by $`k!`$?
> - What makes a good center?

## Checkpoint

*What happens if you never stop?* The copy becomes the original: [CA70](/tracks/calculus/ca70-everything-from-one-point).
