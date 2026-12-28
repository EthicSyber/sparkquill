---
title: "LA44: Through every point"
group: "Unit 3: Spaces and bases"
summary: Two points fix a line, three fix a parabola, and with enough of them you can even hide a secret.
---
## What you'll learn

- how to find a polynomial through given points
- why there's always exactly one
- how to share a secret with points

## Each point is an equation

*Which parabola goes through* $`(0, 1)`$, $`(1, 2)`$ *and* $`(2, 7)`$*?* You're looking for $`p(x) = a + bx + cx^2`$. Put in the points:

```math
\begin{aligned}
a &= 1 \\
a + b + c &= 2 \\
a + 2b + 4c &= 7
\end{aligned}
```

$`p(x)`$ isn't linear in $`x`$, but it's linear in $`a`$, $`b`$ and $`c`$, and these are the letters now. So it's a linear system:

```math
\begin{bmatrix}1 & 0 & 0 \\ 1 & 1 & 1 \\ 1 & 2 & 4\end{bmatrix} \begin{bmatrix}a \\ b \\ c\end{bmatrix} = \begin{bmatrix}1 \\ 2 \\ 7\end{bmatrix}
```

The solution is $`a = 1`$, $`b = -1`$ and $`c = 2`$, so $`p(x) = 2x^2 - x + 1`$. Check the last point: $`2 \cdot 4 - 2 + 1 = 7`$.

This is called **interpolation**: you fill in what's between the points.

```graph
alt: The parabola 2x squared minus x plus 1 through the points (0, 1), (1, 2) and (2, 7).
title: One parabola through three points
x: -2..3
y: -1..9
xstep: 1
ystep: 1
y = 2x^2 - x + 1
point (0, 1) "(0, 1)"
point (1, 2) "(1, 2)"
point (2, 7) "(2, 7)"
```

## Always exactly one

> **Through** $`n`$ **points with different** $`x`$ **goes exactly one polynomial of degree** $`n - 1`$ **or less.**

Why? The matrix is square, so by [LA37](/tracks/linear-algebra/la37-nothing-disappears), it's enough to show that nothing gets lost. Say that a polynomial of degree 2 or less is 0 at three places. A parabola has at most two zeros, so it can only be the zero polynomial. The nullspace holds nothing but $`\vec{0}`$, and that's all you need.

For three places $`r`$, $`s`$ and $`t`$, the determinant even has a nice form:

```math
\det \begin{bmatrix}1 & r & r^2 \\ 1 & s & s^2 \\ 1 & t & t^2\end{bmatrix} = (s - r)(t - r)(t - s)
```

It's only 0 if two of the places are the same.

## A basis made for the job

There's a way without any system. Choose a basis that fits the places 0, 1 and 2: three parabolas, each of them 1 at one place and 0 at the other two.

```math
\frac{(x - 1)(x - 2)}{2}, \quad -x(x - 2), \quad \frac{x(x - 1)}{2}
```

In this basis, the coordinates are simply the values 1, 2 and 7. Nothing to solve:

```math
1 \cdot \frac{(x - 1)(x - 2)}{2} - 2 \cdot x(x - 2) + 7 \cdot \frac{x(x - 1)}{2} = 2x^2 - x + 1
```

These are the **Lagrange polynomials**. They're a good example of what [LA39](/tracks/linear-algebra/la39-your-own-directions) was about.

## Share a secret

A company has a safe. Any **two** of five managers should be able to open it together, but nobody alone. Take a line whose height at $`x = 0`$ is the secret number, and give each manager another point on it.

Two points fix the line, so any two managers can find the height at 0. But with one point, any height is still possible, so one manager knows nothing at all. For "any three out of five", take a parabola.

This is a real method, and it protects important keys. It calculates with the remainders of a large prime number instead of ordinary numbers, so that not even the size of a point gives anything away.

> [!PITFALL]
> More points aren't always better. A polynomial of a high degree goes through all of them, but it may swing wildly in between. Don't trust it outside of the points at all. If the data has errors, a line that comes close is better than a curve that hits everything.

> [!TIP]
> `interpolate([0, 1], [1, 2], [2, 7])` ([try it](/math#interpolate%28%5B0%2C%201%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%207%5D%29)) shows the system and every row move.

## Practice

1. Which line $`y = mx + b`$ goes through $`(0, 3)`$ and $`(2, 7)`$?
2. Which parabola goes through $`(0, 0)`$, $`(1, 1)`$ and $`(2, 4)`$?
3. Which parabola goes through $`(0, 1)`$, $`(1, 0)`$ and $`(2, 3)`$?
4. At most which degree do you need for 6 points?
5. You look for a parabola through $`(0, 1)`$, $`(1, 3)`$ and $`(2, 5)`$. What do you get?
6. Two managers have the points $`(1, 12)`$ and $`(3, 20)`$ of the line. What's the secret?
7. What's the determinant for the places 1, 2 and 4?
8. Is there a polynomial through $`(1, 2)`$ and $`(1, 5)`$?
9. A Lagrange polynomial for the places 0 and 1 is 1 at $`x = 0`$ and 0 at $`x = 1`$. Which one is it?

:::solution Answers
1. $`y = 2x + 3`$
2. $`y = x^2`$
3. $`y = 2x^2 - 3x + 1`$
4. $`5`$
5. $`y = 2x + 1`$. The points are on a line, so the number in front of $`x^2`$ is 0.
6. $`8`$. The line is $`y = 4x + 8`$.
7. $`6`$, because $`1 \cdot 3 \cdot 2 = 6`$.
8. No. The same $`x`$ can't have two values.
9. $`1 - x`$
:::

## Self-check

> [!CHECK]
> - Which letters is the system about?
> - Why is there exactly one polynomial?
> - Why can't one manager alone find the secret?

## Checkpoint

Here's another space that you wouldn't expect. It's 4000 years old, so the legend says, and it came on the back of a turtle: [LA45](/tracks/linear-algebra/la45-magic-squares).
