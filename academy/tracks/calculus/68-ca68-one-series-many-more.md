---
title: "CA68: One series, many more"
group: "Unit 5: Series"
summary: Take the slope or the area of each term, and you get a new series.
---
## What you'll learn

- how to get new series from the geometric one
- series for a logarithm and an arctangent
- how to find the value of a series with $`k`$ in front

## Put something in

Inside its interval, a power series behaves like a polynomial. The first trick is to put something else in for $`x`$. In $`\frac{1}{1 - x}`$, write $`-x^2`$ instead of $`x`$:

```math
\frac{1}{1 + x^2} = 1 - x^2 + x^4 - x^6 + \dots = \sum_{k=0}^{\infty} (-1)^k x^{2k}
```

It converges as long as $`x^2 < 1`$, so again between $`-1`$ and 1.

If there's another number at the bottom, take it out first. $`\frac{1}{3 - x} = \frac{1}{3} \cdot \frac{1}{1 - \frac{x}{3}}`$, so

```math
\frac{1}{3 - x} = \sum_{k=0}^{\infty} \frac{x^k}{3^{k+1}} \qquad \text{for } |x| < 3
```

## Slopes, term by term

You can take the derivative of each term, and the radius stays the same. From $`1 + x + x^2 + x^3 + \dots`$ you get

```math
\frac{1}{(1 - x)^2} = 1 + 2x + 3x^2 + 4x^3 + \dots = \sum_{k=1}^{\infty} k x^{k-1}
```

*What's $`\frac{1}{2} + \frac{2}{4} + \frac{3}{8} + \frac{4}{16} + \dots`$?* Multiply by $`x`$, and put in $`\frac{1}{2}`$:

```math
\sum_{k=1}^{\infty} k x^k = \frac{x}{(1 - x)^2} \qquad \sum_{k=1}^{\infty} \frac{k}{2^k} = \frac{1/2}{1/4} = 2
```

If you toss a coin until it shows heads, that's how many tosses you need on average.

## Areas, term by term

Integrating works as well. From 0 to $`x`$, the geometric series becomes

```math
-\ln(1 - x) = x + \frac{x^2}{2} + \frac{x^3}{3} + \dots = \sum_{k=1}^{\infty} \frac{x^k}{k}
```

Put in $`-x`$, and you have a logarithm made of nothing but powers:

```math
\ln(1 + x) = x - \frac{x^2}{2} + \frac{x^3}{3} - \frac{x^4}{4} + \dots
```

At $`x = 1`$ it's the alternating harmonic series. So that's where $`\ln 2`$ in [CA64](/tracks/calculus/ca64-plus-minus-plus) comes from.

Do the same with $`\frac{1}{1 + x^2}`$. Its area from 0 to $`x`$ is the arctangent:

```math
\arctan x = x - \frac{x^3}{3} + \frac{x^5}{5} - \frac{x^7}{7} + \dots
```

And because $`\arctan 1 = \frac{\pi}{4}`$, there's $`\pi`$, made of odd numbers:

```math
\frac{\pi}{4} = 1 - \frac{1}{3} + \frac{1}{5} - \frac{1}{7} + \dots
```

Madhava knew this in India around 1400, and Leibniz found it again in 1674. It's beautiful, and useless for computing: after 1000 terms, only three digits of $`\pi`$ are right. Madhava knew that, too. He put in $`\frac{1}{\sqrt{3}}`$ instead, where the powers shrink fast, and got 11 digits.

```graph
alt: The arctangent as an S-shaped curve, with its polynomials of degree 3 and degree 9. Between minus 1 and 1, they lie nearly on the curve. Beyond that, they shoot away.
title: The arctangent has no wall at 1, but its series does
x: -2.6..2.6
y: -2.2..2.2
xstep: 1
ystep: 1
y = atan(x)
dashed curve (t, t - t^3/3) for t in -2.4..2.4
dashed curve (t, t - t^3/3 + t^5/5 - t^7/7 + t^9/9) for t in -1.45..1.45
text (2.02, -0.42) "degree 3"
text (0.7, 1.7) "degree 9"
```

> [!PITFALL]
> The radius stays the same, but the **ends** can change. $`\sum_{k=0}^{\infty} x^k`$ diverges at $`-1`$. Its integral $`\sum_{k=1}^{\infty} \frac{x^k}{k}`$ converges there.

> [!TIP]
> [`powerseries(1/(1+x^2))`](/math#powerseries%281%2F%281%2Bx%5E2%29%29) writes a function as a series, and [`sum(n*x^n, n, 1, inf)`](/math#sum%28n%2Ax%5En%2C%20n%2C%201%2C%20inf%29) goes the other way.

## Practice

In problems 1 to 5, write the function as a power series with the center 0.

1. $`\dfrac{1}{1 + x}`$
2. $`\dfrac{1}{1 - 3x}`$
3. $`\dfrac{x}{1 - x^2}`$
4. $`\dfrac{1}{4 + x}`$
5. $`\ln(1 + x^2)`$
6. Which function is $`\sum_{k=0}^{\infty} (k + 1) x^k`$?
7. What's $`\sum_{k=1}^{\infty} \dfrac{k}{3^k}`$?
8. What's $`\sum_{k=1}^{\infty} \dfrac{1}{k \cdot 2^k}`$?
9. What's $`\sum_{k=0}^{\infty} \dfrac{(-1)^k}{(2k + 1) \cdot 3^k}`$?

:::solution Answers
1. $`\sum_{k=0}^{\infty} (-1)^k x^k`$
2. $`\sum_{k=0}^{\infty} 3^k x^k`$
3. $`\sum_{k=0}^{\infty} x^{2k+1}`$
4. $`\sum_{k=0}^{\infty} \dfrac{(-1)^k x^k}{4^{k+1}}`$
5. $`\sum_{k=1}^{\infty} \dfrac{(-1)^{k+1} x^{2k}}{k}`$
6. $`\dfrac{1}{(1 - x)^2}`$
7. $`\dfrac{3}{4}`$
8. $`\ln 2`$, because it's $`-\ln\left(1 - \frac{1}{2}\right)`$.
9. $`\dfrac{\pi \sqrt{3}}{6}`$, which is $`\sqrt{3} \cdot \arctan \frac{1}{\sqrt{3}}`$.
:::

## Self-check

> [!CHECK]
> - What three things can you do with the geometric series?
> - How do you get $`k`$ in front of $`x^k`$?
> - What can change when you integrate a series?

## Checkpoint

These functions are all relatives of a fraction. But what about a sine, or $`e^x`$? For that, you build the polynomial yourself: [CA69](/tracks/calculus/ca69-copy-a-function).
