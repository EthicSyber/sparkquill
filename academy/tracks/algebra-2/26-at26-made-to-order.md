---
title: "AT26: A polynomial made to order"
group: "Unit 3: Polynomials, fractions and roots"
summary: Zeros give the factors, and one more point gives the number in front. And a few points are enough to pin down the whole curve.
---
## What you'll learn

- how to build a polynomial from its zeros and one point
- how many points decide which polynomial it is

## The number in front

Zeros alone don't decide everything. $`(x + 1)(x - 2)^2`$ and $`5(x + 1)(x - 2)^2`$ have the same zeros. So start with a letter in front:

*A curve crosses the x-axis at -1, touches it at 2, and goes through $`(0, 8)`$. Which polynomial of degree 3 is it?*

```math
f(x) = a(x + 1)(x - 2)^2
```

The point says that $`f(0) = 8`$. Put it in:

```math
\begin{aligned}
a(0 + 1)(0 - 2)^2 &= 8 \\
4a &= 8 \\
a &= 2
\end{aligned}
```

So it's $`2(x + 1)(x - 2)^2`$.

> [!TIP]
> If the coefficients have to be real, give every complex zero its partner. For the zeros 3 and $`2i`$, start with $`a(x - 3)(x^2 + 4)`$.

## Points instead of zeros

Two points decide a line. How many decide a parabola? Three. *Find the parabola through $`(0, 3)`$, $`(1, 2)`$ and $`(3, 6)`$.* Put each point into $`y = ax^2 + bx + c`$:

- $`(0, 3)`$ gives $`c = 3`$.
- $`(1, 2)`$ gives $`a + b + 3 = 2`$, so $`a + b = -1`$.
- $`(3, 6)`$ gives $`9a + 3b + 3 = 6`$, so $`3a + b = 1`$.

Subtract the second line from the third: $`2a = 2`$. So $`a = 1`$ and $`b = -2`$, and the parabola is $`y = x^2 - 2x + 3`$.

```graph
alt: The parabola y = x^2 - 2x + 3 goes through the three marked points (0, 3), (1, 2) and (3, 6).
title: y = x^2 - 2x + 3
x: -3..5
y: 0..10
xstep: 1
ystep: 2
y = x^2 - 2x + 3
point (0, 3)
point (1, 2)
point (3, 6)
```

## Why there's only one

> **$`n + 1`$ points decide a polynomial of degree at most $`n`$.**

**Why?** Say that two polynomials, $`p`$ and $`q`$, go through the same $`n + 1`$ points. Then $`p - q`$ is 0 at $`n + 1`$ places. But its degree is at most $`n`$, so it can't have that many zeros. Unless it's 0 everywhere, and then $`p`$ and $`q`$ are the same.

> [!NOTE]
> This is used to protect data. A secret is hidden as $`f(0)`$ of a polynomial, and every person gets one point. For a polynomial of degree 2, any three of them can work out the secret together, and two learn nothing. It's called Shamir's secret sharing.

> [!PITFALL]
> The points need different places on the x-axis. No function goes through $`(1, 2)`$ and $`(1, 5)`$.

## Practice

Give the polynomial with the smallest possible degree.

1. The zeros are 1, -1 and 4, and the leading coefficient is 1. Multiply it out.
2. The zeros are 0, which counts twice, and 5. The leading coefficient is 1. Multiply it out.
3. The zeros are -3 and 2, and $`f(0) = 12`$.
4. The only zero is 1. It counts twice, and $`f(3) = 12`$.
5. The zeros are -2, 0 and 2, and $`f(1) = -6`$.
6. The coefficients are real, 2 and $`i`$ are zeros, and the leading coefficient is 1. Multiply it out.
7. The coefficients are real, $`1 + 3i`$ is a zero, and the leading coefficient is 1. Multiply it out.
8. The coefficients are real, 3 and $`2i`$ are zeros, and $`f(1) = 20`$.
9. A parabola goes through $`(0, 0)`$, $`(1, 3)`$ and $`(2, 10)`$. What's its equation?
10. How many points do you need for a polynomial of degree 4?

:::solution Answers
1. $`x^3 - 4x^2 - x + 4`$
2. $`x^3 - 5x^2`$
3. $`-2(x + 3)(x - 2)`$
4. $`3(x - 1)^2`$
5. $`2x(x + 2)(x - 2)`$
6. $`x^3 - 2x^2 + x - 2`$, from $`(x - 2)(x^2 + 1)`$.
7. $`x^2 - 2x + 10`$
8. $`-2(x - 3)(x^2 + 4)`$
9. $`y = 2x^2 + x`$
10. 5
:::

## Self-check

> [!CHECK]
> - Why aren't the zeros enough?
> - How does one point give you $`a`$?
> - Why can't two different parabolas share three points?

## Checkpoint

You know where a polynomial is 0. Where is it positive, and where negative? [AT27](/tracks/algebra-2/at27-above-or-below-zero).
