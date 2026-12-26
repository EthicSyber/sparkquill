---
title: "AL53: Recognize special forms"
group: "Unit 6: Factoring"
summary: Squares and cubes have a pattern. If you see it, you can write down the answer at once.
---
## What you'll learn

- how to spot a difference of squares
- how to spot the square of a sum
- how to factor cubes

## A difference of squares

From [AL43](/tracks/algebra/al43-sum-times-difference), read from right to left:

```math
a^2 - b^2 = (a + b)(a - b)
```

You need two things: **two terms with a minus sign between them, and both are squares.** Then take the root of each:

- $`x^2 - 36 = (x + 6)(x - 6)`$
- $`9x^2 - 25 = (3x + 5)(3x - 5)`$
- $`x^2 - 4y^2 = (x + 2y)(x - 2y)`$
- $`x^6 - 1 = (x^3 + 1)(x^3 - 1)`$, since $`x^6 = (x^3)^2`$. This one isn't finished yet.

What does a square look like? The number is a square number, and every exponent is **even**.

> [!PITFALL]
> $`x^2 + 36`$ is a sum, and it can't be factored. $`(x + 6)^2`$ would have a middle term. A quick proof: $`x^2 + 36`$ is never 0, but every factor such as $`x + 6`$ would have a zero.

## The square of a sum or a difference

From [AL42](/tracks/algebra/al42-the-square-of-a-sum):

```math
a^2 + 2ab + b^2 = (a + b)^2
```

Check three things for $`4x^2 - 20x + 25`$:

1. The first term is a square: $`(2x)^2`$.
2. The last term is a square, **with a plus sign**: $`5^2`$.
3. The middle is twice the product: $`2 \cdot 2x \cdot 5 = 20x`$.

All three are true, and the middle has a minus sign, so it's $`(2x - 5)^2`$.

If you don't notice, nothing is lost. The way from [AL52](/tracks/algebra/al52-factor-with-a-leading-number) leads to $`(2x - 5)(2x - 5)`$ too. The pattern is only faster.

## Sums and differences of cubes

A sum of squares doesn't work, but a sum of **cubes** does:

```math
a^3 + b^3 = (a + b)(a^2 - ab + b^2)
```

```math
a^3 - b^3 = (a - b)(a^2 + ab + b^2)
```

Multiply the first one out, and see why. Nearly everything cancels:

```math
\begin{aligned}
(a + b)(a^2 - ab + b^2) &= a^3 - a^2 b + ab^2 + a^2 b - ab^2 + b^3 \\
&= a^3 + b^3
\end{aligned}
```

For example, $`8x^3 - 27`$ is $`(2x)^3 - 3^3`$:

```math
8x^3 - 27 = (2x - 3)(4x^2 + 6x + 9)
```

> [!TIP]
> For the signs: the first parenthesis has the **same** sign as the cubes, the next sign is the **opposite**, and the last one is always **plus**. The middle has no 2 in it, so the long factor isn't a square. With a plain $`x`$ in it, it never splits any further.

## Something else in the place of x

A pattern doesn't care what $`a`$ is. It can be a whole parenthesis:

```math
\begin{aligned}
(x + 1)^2 - 16 &= (x + 1 + 4)(x + 1 - 4) \\
&= (x + 5)(x - 3)
\end{aligned}
```

## At a glance

| You see | Form | Example |
|---|---|---|
| two squares, minus | $`(a + b)(a - b)`$ | $`x^2 - 49`$ |
| two squares, plus | nothing | $`x^2 + 49`$ |
| three terms, squares outside, twice the product inside | $`(a \pm b)^2`$ | $`x^2 + 14x + 49`$ |
| two cubes | one short and one long factor | $`x^3 + 64`$ |

## Practice

Factor.

1. $`x^2 - 81`$
2. $`16x^2 - 9`$
3. $`x^2 + 12x + 36`$
4. $`9x^2 - 6x + 1`$
5. $`49 - x^2`$
6. $`x^3 + 27`$
7. $`x^3 - 64`$
8. $`25x^2 - 4y^2`$
9. $`(x - 2)^2 - 9`$
10. Can $`x^2 + 10x - 25`$ be the square of a sum?

:::solution Answers
1. $`(x + 9)(x - 9)`$
2. $`(4x + 3)(4x - 3)`$
3. $`(x + 6)^2`$
4. $`(3x - 1)^2`$
5. $`(7 + x)(7 - x)`$
6. $`(x + 3)(x^2 - 3x + 9)`$
7. $`(x - 4)(x^2 + 4x + 16)`$
8. $`(5x + 2y)(5x - 2y)`$
9. $`(x + 1)(x - 5)`$
10. No. The last term has a minus sign, and a square is never negative.
:::

## Self-check

> [!CHECK]
> - Is $`x^8`$ a square? Is it a cube?
> - Which three things make a square of a sum?
> - Why can't $`x^2 + 1`$ have a factor like $`x + 1`$?

## Checkpoint

You have all the tools for polynomials up to degree 2, and some for higher ones. Which one do you take first? [AL54](/tracks/algebra/al54-factor-completely) gives you a plan.
