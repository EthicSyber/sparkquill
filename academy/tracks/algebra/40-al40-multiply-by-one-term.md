---
title: "AL40: Multiply by one term"
group: "Unit 5: Polynomials"
summary: The distributive property and the rule for powers, both at once. An area shows why no term may be left out.
---
## What you'll learn

- how to multiply a polynomial by a single term
- how a rectangle shows it
- how to solve equations where the squares cancel out

## One term with one term

You know this from [AL30](/tracks/algebra/al30-multiply-and-divide-powers): multiply the numbers, add the exponents.

```math
3x^2 \cdot 5x = 15x^3
```

## One term with a whole sum

The distributive property says that every part of the sum is multiplied:

```math
\begin{aligned}
3x \cdot (2x + 5) &= 3x \cdot 2x + 3x \cdot 5 \\
&= 6x^2 + 15x
\end{aligned}
```

You can see it as an area. The rectangle is $`3x`$ high and $`2x + 5`$ wide, and it's made of two pieces:

```graph
alt: A rectangle that is 3x high. A line from top to bottom splits it into a left piece that is 2x wide, with the area 6x^2, and a right piece that is 5 wide, with the area 15x. It isn't drawn to scale.
title: 3x * (2x + 5)
size: equal
x: -1..11
y: -1..5
xstep: 100
ystep: 100
polygon (0, 0) (6, 0) (6, 4) (0, 4) "6x^2"
polygon (6, 0) (10, 0) (10, 4) (6, 4) "15x"
```

Leave out the 5, and the right piece is missing.

## Longer sums, and signs

Go through the sum from left to right, and take each term with its sign:

```math
\begin{aligned}
-2x^2 (x^2 - 4x + 3) &= -2x^2 \cdot x^2 + 2x^2 \cdot 4x - 2x^2 \cdot 3 \\
&= -2x^4 + 8x^3 - 6x^2
\end{aligned}
```

A sum of three terms gives a result of three terms. Count them, and you'll notice when one is missing.

> [!PITFALL]
> $`x \cdot (x + 4)`$ is $`x^2 + 4x`$, not $`x^2 + 4`$. The $`x`$ meets **both** terms.

> [!TIP]
> The degrees add up. A term of degree 2 times a polynomial of degree 2 has the degree 4. If your result says something else, look again.

## Several products

Multiply first, then collect:

```math
\begin{aligned}
x(x + 6) - 2x(x - 1) &= x^2 + 6x - 2x^2 + 2x \\
&= -x^2 + 8x
\end{aligned}
```

## Equations where the square disappears

An equation with $`x^2`$ can still be an ordinary one. Multiply out, and see what is left:

```math
\begin{aligned}
x(x + 5) &= x^2 + 30 && \text{multiply out} \\
x^2 + 5x &= x^2 + 30 && \text{subtract } x^2 \text{ from both sides} \\
5x &= 30 && \text{divide both sides by 5} \\
x &= 6
\end{aligned}
```

Taking away $`x^2`$ is allowed for the same reason as taking away 3: it's the same number on both sides, whatever $`x`$ is.

## Practice

Multiply out 1 to 7, and solve 8 to 10.

1. $`x(x + 7)`$
2. $`4x(2x - 3)`$
3. $`-x(5 - x)`$
4. $`3x^2 (x^2 + 2x - 1)`$
5. $`\frac{1}{2} x (6x - 10)`$
6. $`2x(x + 3) + x(x - 6)`$
7. $`xy(x - 2y)`$
8. $`x(x - 3) = x^2 + 12`$
9. $`2x(x + 1) = 2x^2 - 8`$
10. $`x(x + 4) - x(x - 2) = 18`$

:::solution Answers
1. $`x^2 + 7x`$
2. $`8x^2 - 12x`$
3. $`x^2 - 5x`$. Minus times minus is plus.
4. $`3x^4 + 6x^3 - 3x^2`$
5. $`3x^2 - 5x`$
6. $`3x^2`$. The terms with $`x`$ cancel out.
7. $`x^2 y - 2xy^2`$
8. $`x = -4`$, from $`-3x = 12`$.
9. $`x = -4`$, from $`2x = -8`$.
10. $`x = 3`$, from $`6x = 18`$.
:::

## Self-check

> [!CHECK]
> - How many terms does $`5x (x^3 - x + 2)`$ have when it's multiplied out?
> - Why may you take away $`x^2`$ on both sides?
> - Which piece of the rectangle is missing when somebody writes $`3x (2x + 5) = 6x^2 + 5`$?

## Checkpoint

One term meets every term of the sum. In [AL41](/tracks/algebra/al41-multiply-two-binomials) both sides of the product are sums.
