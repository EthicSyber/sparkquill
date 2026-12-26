---
title: "AL44: Longer products"
group: "Unit 5: Polynomials"
summary: Three terms, three factors, any size. The rule stays the same, and a table keeps it tidy.
---
## What you'll learn

- how to multiply sums of any length
- how to multiply three sums
- where the numbers 1, 3, 3, 1 come from

## Every term with every term

Two terms times three terms are six products:

```math
\begin{aligned}
(x + 2)(x^2 - 3x + 5) &= x^3 - 3x^2 + 5x + 2x^2 - 6x + 10 \\
&= x^3 - x^2 - x + 10
\end{aligned}
```

First $`x`$ goes through the whole second sum, then the 2 does. Count before you collect: six products, six terms.

## In a table

With more terms, a table is the safest way:

| | $`x^2`$ | $`-3x`$ | $`5`$ |
|---|---|---|---|
| $`x`$ | $`x^3`$ | $`-3x^2`$ | $`5x`$ |
| $`2`$ | $`2x^2`$ | $`-6x`$ | $`10`$ |

If both sums are in standard form, like terms stand on the **diagonals**: $`-3x^2`$ and $`2x^2`$, then $`5x`$ and $`-6x`$. Collecting means adding along them. For a missing power, put a 0 in the table, and the diagonals stay right.

It's how you multiply 12 by 345 on paper. There, too, each row is one digit times the whole number, moved over by one place.

## Three factors

Multiply two of them, collect, and then go on with the third:

```math
\begin{aligned}
(x + 1)(x - 2)(x + 3) &= (x^2 - x - 2)(x + 3) \\
&= x^3 + 3x^2 - x^2 - 3x - 2x - 6 \\
&= x^3 + 2x^2 - 5x - 6
\end{aligned}
```

You may start with any two. If there's a shortcut among them, take those first.

> [!PITFALL]
> Don't give the third factor to both of the others. In $`(x + 1)(x - 2)(x + 3)`$, the $`x + 3`$ is used **once**. It's like $`2 \cdot 3 \cdot 5`$, which is 30 and not $`10 \cdot 15`$.

## Two quick checks

- **The degree.** The highest powers multiply, so the degrees add up. Degree 1 times degree 2 is degree 3.
- **The number 1.** For the first example: $`(1 + 2)(1 - 3 + 5) = 9`$, and the result gives $`1 - 1 - 1 + 10 = 9`$.

The constant is quick, too. It's the product of all the constants: $`1 \cdot (-2) \cdot 3 = -6`$.

## The third power of a sum

```math
\begin{aligned}
(a + b)^3 &= (a^2 + 2ab + b^2)(a + b) \\
&= a^3 + a^2 b + 2a^2 b + 2ab^2 + ab^2 + b^3 \\
&= a^3 + 3a^2 b + 3ab^2 + b^3
\end{aligned}
```

Look at the numbers in front:

| Power | Coefficients |
|---|---|
| $`(a + b)^1`$ | 1, 1 |
| $`(a + b)^2`$ | 1, 2, 1 |
| $`(a + b)^3`$ | 1, 3, 3, 1 |
| $`(a + b)^4`$ | 1, 4, 6, 4, 1 |

Each number is the sum of the two that stand above it, to the left and to the right. This is **Pascal's triangle**. Multiplying by $`a + b`$ makes two copies of a row, one of them moved over by one place, and adds them. So the pattern can't stop.

The powers go down for $`a`$ and up for $`b`$. That gives you $`(x + 2)^3`$ without multiplying out:

```math
\begin{aligned}
(x + 2)^3 &= x^3 + 3 \cdot x^2 \cdot 2 + 3 \cdot x \cdot 2^2 + 2^3 \\
&= x^3 + 6x^2 + 12x + 8
\end{aligned}
```

> [!TIP]
> The [math tools](/math) show every step: type `expand((x + 2)^3)`. Work it out yourself first, then compare line by line.

## Practice

Multiply out.

1. $`(x + 1)(x^2 + x + 1)`$
2. $`(x - 3)(x^2 + 2x - 4)`$
3. $`(2x + 1)(3x^2 - x + 2)`$
4. $`(x - 2)(x^2 + 2x + 4)`$
5. $`(x^2 + x + 1)(x^2 - x + 1)`$
6. $`x(x + 1)(x + 2)`$
7. $`(x - 1)(x + 4)(x - 2)`$
8. $`(x + 1)^3`$
9. $`(x - 2)^3`$
10. $`(x + 1)^4`$

:::solution Answers
1. $`x^3 + 2x^2 + 2x + 1`$
2. $`x^3 - x^2 - 10x + 12`$
3. $`6x^3 + x^2 + 3x + 2`$
4. $`x^3 - 8`$. Everything between cancels out.
5. $`x^4 + x^2 + 1`$
6. $`x^3 + 3x^2 + 2x`$
7. $`x^3 + x^2 - 10x + 8`$
8. $`x^3 + 3x^2 + 3x + 1`$
9. $`x^3 - 6x^2 + 12x - 8`$. The signs take turns.
10. $`x^4 + 4x^3 + 6x^2 + 4x + 1`$
:::

## Self-check

> [!CHECK]
> - How many products do three terms times four terms give?
> - Which degree does $`(x^2 + 1)(x^3 - x)`$ have?
> - What's the row after 1, 4, 6, 4, 1?

## Checkpoint

There's no product of polynomials left that you can't work out. Now backward: [AL45](/tracks/algebra/al45-divide-by-one-term) starts with dividing.
