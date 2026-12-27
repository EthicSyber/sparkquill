---
title: "CA67: Polynomials without an end"
group: "Unit 5: Series"
summary: A series with powers of x is a function, as long as it converges.
---
## What you'll learn

- what a power series is
- for which $`x`$ it converges, and how to find them
- why the two ends need a look of their own

## One series for every x

In the geometric series, let the factor be $`x`$:

```math
1 + x + x^2 + x^3 + \dots = \frac{1}{1 - x} \qquad \text{for } -1 < x < 1
```

Read it from right to left. A fraction turns into a polynomial that never stops! Each partial sum is an ordinary polynomial, and it follows the curve more and more closely, but only between $`-1`$ and 1:

```graph
alt: The curve 1 over 1 minus x, rising steeply toward x = 1, with two of its polynomials, of degree 2 and degree 5. Between minus 1 and 1 they stay close to the curve. Left of minus 1 they run away from it.
title: Inside, the copies get better. Outside, they get worse
x: -2.2..1.6
y: -1.6..5
xstep: 1
ystep: 1
y = 1/(1 - x) for -2.2..0.82
dashed curve (t, 1 + t + t^2) for t in -2.2..1.55
dashed curve (t, 1 + t + t^2 + t^3 + t^4 + t^5) for t in -1.5..0.97
text (-1.75, 3.1) "degree 2"
text (-0.92, -1.1) "degree 5"
```

> **A power series is $`\sum_{k=0}^{\infty} c_k (x - a)^k`$. The number $`a`$ is its center.**

## Where does it converge?

The ratio test decides, with $`x`$ as part of the terms. *For which $`x`$ does $`\sum_{k=1}^{\infty} \frac{(x - 2)^k}{k \cdot 3^k}`$ converge?*

```math
\left|\frac{(x - 2)^{k + 1}}{(k + 1) \cdot 3^{k + 1}} : \frac{(x - 2)^k}{k \cdot 3^k}\right| = \frac{|x - 2|}{3} \cdot \frac{k}{k + 1} \to \frac{|x - 2|}{3}
```

That's less than 1 when $`|x - 2| < 3`$. So the series converges between $`-1`$ and 5. The center is 2, and the distance to each end is 3. That's the **radius of convergence**.

At the two ends, the quotient goes to 1 and says nothing. Put them in, one at a time:

- $`x = 5`$ gives $`\sum_{k=1}^{\infty} \frac{1}{k}`$. That diverges.
- $`x = -1`$ gives $`\sum_{k=1}^{\infty} \frac{(-1)^k}{k}`$. That converges.

So the **interval of convergence** is $`-1 \le x < 5`$.

## Three kinds

Every power series does one of these:

- It converges **within a radius** of its center, and diverges outside.
- It converges for **every** $`x`$. An example is $`\sum_{k=0}^{\infty} \frac{x^k}{k!}`$, because $`\frac{|x|}{k + 1}`$ goes to 0, however large $`x`$ is.
- It converges **only at its center**. An example is $`\sum_{k=0}^{\infty} k! \, x^k`$, because $`(k + 1) \cdot |x|`$ grows without end.

It's never an odd collection of places. There's always one interval, with the center in the middle.

> [!PITFALL]
> Don't forget the ends, and don't guess. $`\sum_{k=1}^{\infty} \frac{x^k}{k^p}`$ always has the radius 1. But with $`p = 0`$ no end belongs to the interval, with $`p = 1`$ one does, and with $`p = 2`$ both do.

> [!TIP]
> [`interval((x-2)^n/(n*3^n), n, x)`](/math#interval%28%28x-2%29%5En%2F%28n%2A3%5En%29%2C%20n%2C%20x%29) finds the interval and checks both ends.

## Practice

For which $`x`$ does the series converge?

1. $`\sum_{k=0}^{\infty} \dfrac{x^k}{2^k}`$
2. $`\sum_{k=1}^{\infty} \dfrac{x^k}{k^2}`$
3. $`\sum_{k=1}^{\infty} k x^k`$
4. $`\sum_{k=1}^{\infty} \dfrac{(x - 3)^k}{k}`$
5. $`\sum_{k=0}^{\infty} \dfrac{(-1)^k x^{2k}}{(2k)!}`$
6. $`\sum_{k=1}^{\infty} \dfrac{(2x)^k}{k}`$
7. $`\sum_{k=0}^{\infty} \dfrac{(-1)^k x^{2k+1}}{2k + 1}`$
8. $`\sum_{k=0}^{\infty} k! \, (x - 1)^k`$
9. $`\sum_{k=1}^{\infty} \dfrac{(x + 2)^k}{k^2 \cdot 3^k}`$

:::solution Answers
1. $`-2 < x < 2`$
2. $`-1 \le x \le 1`$
3. $`-1 < x < 1`$
4. $`2 \le x < 4`$
5. For every $`x`$.
6. $`-\dfrac{1}{2} \le x < \dfrac{1}{2}`$
7. $`-1 \le x \le 1`$
8. Only for $`x = 1`$.
9. $`-5 \le x \le 1`$
:::

## Self-check

> [!CHECK]
> - How do you find the radius of convergence?
> - Why do you check the ends one by one?
> - What does a radius of infinity mean?

## Checkpoint

Inside its interval, you can treat a power series like a polynomial. That turns one series into many: [CA68](/tracks/calculus/ca68-one-series-many-more).
