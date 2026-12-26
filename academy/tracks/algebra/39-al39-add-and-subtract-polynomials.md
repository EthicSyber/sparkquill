---
title: "AL39: Add and subtract polynomials"
group: "Unit 5: Polynomials"
summary: Hundreds with hundreds, tens with tens. The only trap is the minus sign in front of the parentheses.
---
## What you'll learn

- how to add polynomials, side by side and in columns
- why a minus sign changes every sign after it
- how to find a mistake in seconds

## Like terms go together

You add 347 and 251 by place: hundreds with hundreds, tens with tens, ones with ones. With polynomials the places are the powers:

```math
\begin{aligned}
(3x^2 + 4x + 7) + (2x^2 + 5x + 1) &= 3x^2 + 2x^2 + 4x + 5x + 7 + 1 \\
&= 5x^2 + 9x + 8
\end{aligned}
```

With 10 for $`x`$ this says $`347 + 251 = 598`$.

The exponents don't change. $`3x^2 + 2x^2`$ is 3 of something plus 2 of the same thing.

And nothing is carried. $`8x + 7x`$ is $`15x`$, and it stays that way, because nobody knows how many $`x`$ make an $`x^2`$.

## In columns

For long ones, write one below the other. Leave a place free, or write a 0, where a power is missing:

| | $`x^3`$ | $`x^2`$ | $`x`$ | 1 |
|---|---|---|---|---|
| $`2x^3 - 5x + 1`$ | 2 | 0 | -5 | 1 |
| $`x^3 + 4x^2 + 5x - 6`$ | 1 | 4 | 5 | -6 |
| Sum | 3 | 4 | 0 | -5 |

The sum is $`3x^3 + 4x^2 - 5`$. The $`x`$ is gone, and that's fine.

## Subtract: every sign changes

Subtracting means taking away **the whole thing**. As in [AL2](/tracks/algebra/al02-like-terms-and-parentheses), the minus sign belongs to every term in the parentheses:

```math
\begin{aligned}
(5x^2 - 2x + 3) - (2x^2 - 6x + 4) &= 5x^2 - 2x + 3 - 2x^2 + 6x - 4 \\
&= 3x^2 + 4x - 1
\end{aligned}
```

Drop the parentheses first and change the signs. Only then collect. Those who do both at once get the second or third sign wrong.

> [!PITFALL]
> $`x^2 - (3x + 2)`$ isn't $`x^2 - 3x + 2`$. The 2 is taken away as well: $`x^2 - 3x - 2`$.

## A number in front

A number in front of the parentheses multiplies every term:

```math
\begin{aligned}
2(x^2 + 3x) - 3(x^2 - x + 1) &= 2x^2 + 6x - 3x^2 + 3x - 3 \\
&= -x^2 + 9x - 3
\end{aligned}
```

## Check with one number

Put the same number into the question and into the result. If they differ, something is wrong. 1 is the quickest, because you only add the coefficients.

For the subtraction above: $`(5 - 2 + 3) - (2 - 6 + 4) = 6`$ and $`3 + 4 - 1 = 6`$. They agree.

> [!NOTE]
> One number can't prove a result, because a wrong one can agree by chance. But it finds most mistakes, and it takes five seconds. A second number, such as 2, finds nearly all the others.

## Where you need it

A rectangle is $`2x + 3`$ long and $`x - 1`$ wide. What's its perimeter? All four sides, added up:

```math
\begin{aligned}
2(2x + 3) + 2(x - 1) &= 4x + 6 + 2x - 2 \\
&= 6x + 4
\end{aligned}
```

## Practice

Write each one in standard form.

1. $`(x^2 + 5x + 2) + (3x^2 - 2x + 6)`$
2. $`(4x^3 - x) + (2x^2 + x - 9)`$
3. $`(7x^2 + 3x) - (2x^2 + x)`$
4. $`(x^2 - 4x + 1) - (x^2 + 2x - 5)`$
5. $`(6 - x^2) - (3x - 2)`$
6. $`3(x^2 - 2x) + 2(4x - 1)`$
7. $`5(x^2 + 1) - 2(x^2 - x + 3)`$
8. $`(x^3 + x^2) - (x^2 + x) - (x + 1)`$
9. $`(2x^2 + 3xy - y^2) - (x^2 - xy + 2y^2)`$

:::solution Answers
1. $`4x^2 + 3x + 8`$
2. $`4x^3 + 2x^2 - 9`$
3. $`5x^2 + 2x`$
4. $`-6x + 6`$. The squares cancel out.
5. $`-x^2 - 3x + 8`$
6. $`3x^2 + 2x - 2`$
7. $`3x^2 + 2x - 1`$
8. $`x^3 - 2x - 1`$
9. $`x^2 + 4xy - 3y^2`$
:::

## Self-check

> [!CHECK]
> - Why does nothing get carried?
> - What's $`-(x^2 - 7)`$ without parentheses?
> - How do you check a result with the number 1?

## Checkpoint

Adding is sorting. Next comes multiplying, first with a single term: [AL40](/tracks/algebra/al40-multiply-by-one-term).
