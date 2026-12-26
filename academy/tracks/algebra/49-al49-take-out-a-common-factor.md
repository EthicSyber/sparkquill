---
title: "AL49: Take out a common factor"
group: "Unit 6: Factoring"
summary: The distributive property, read from right to left. It's the first step in every factoring.
---
## What you'll learn

- how to find the largest common factor
- what's left of each term
- how a whole parenthesis can be the common factor

## Backward through the parentheses

Multiplying out gives one factor to every term. So if every term **has** the same factor, you can take it out again:

```math
\begin{aligned}
6x^2 + 9x &= 3x \cdot 2x + 3x \cdot 3 \\
&= 3x (2x + 3)
\end{aligned}
```

## Find the largest one

Look at the numbers and at each letter separately.

- **Numbers:** the largest one that divides all of them. For 12, 18 and 30 that's 6.
- **Letters:** the **lowest** power that occurs. $`x^4`$, $`x^3`$ and $`x^2`$ all contain $`x^2`$, but not all contain $`x^3`$. If a letter is missing in one term, it can't be taken out.

```math
\begin{aligned}
12x^4 - 18x^3 + 30x^2 &= 6x^2 (2x^2 - 3x + 5)
\end{aligned}
```

To get what's left in the parentheses, divide every term by the factor, as in [AL45](/tracks/algebra/al45-divide-by-one-term).

If you take out too little, it isn't wrong, only unfinished. $`2x (6x^3 - 9x^2 + 15x)`$ still has $`3x`$ in every term. Take it out as well, and you arrive at the same place.

> [!PITFALL]
> A term that comes out completely leaves a **1** behind: $`5x^2 + 5x = 5x (x + 1)`$, not $`5x (x)`$. Count: two terms before, two terms in the parentheses.

## A minus sign in front

If the highest power has a minus sign, take that out too. All the signs turn around:

```math
-2x^2 + 8x - 6 = -2 (x^2 - 4x + 3)
```

That looks like a small thing, but what's in the parentheses is much easier to factor further.

## With fractions

Take out the fraction, and only whole numbers are left:

```math
\frac{1}{2} x^2 - 3x = \frac{1}{2} x (x - 6)
```

Check the second term: $`\frac{1}{2} \cdot 6 = 3`$.

## A parenthesis as the common factor

What do $`x (x + 5)`$ and $`3 (x + 5)`$ have in common? The whole $`x + 5`$. Call it $`p`$ for a moment: $`x p + 3 p`$ is $`(x + 3) p`$.

```math
x (x + 5) + 3 (x + 5) = (x + 3)(x + 5)
```

You'll need this in the next lesson. And sometimes one of them is turned around. Then $`2 - x = -(x - 2)`$ helps:

```math
\begin{aligned}
x (x - 2) + 7 (2 - x) &= x (x - 2) - 7 (x - 2) \\
&= (x - 7)(x - 2)
\end{aligned}
```

> [!TIP]
> Before you try anything else, look for a common factor. It makes all the numbers smaller, and many exercises that look hard are easy after that.

## Practice

Factor.

1. $`4x + 20`$
2. $`x^2 - 8x`$
3. $`10x^3 + 15x^2`$
4. $`7x^2 + 7x`$
5. $`8x^4 - 12x^3 + 4x^2`$
6. $`-3x^2 - 12x`$
7. $`6x^2 y - 9x y^2`$
8. $`\frac{1}{3} x^2 + 2x`$
9. $`x(x - 1) + 4(x - 1)`$
10. $`2x(x - 6) - 5(6 - x)`$

:::solution Answers
1. $`4(x + 5)`$
2. $`x(x - 8)`$
3. $`5x^2 (2x + 3)`$
4. $`7x(x + 1)`$. The second term leaves a 1.
5. $`4x^2 (2x - 1)(x - 1)`$. Taking out gives $`4x^2 (2x^2 - 3x + 1)`$. You'll learn in [AL52](/tracks/algebra/al52-factor-with-a-leading-number) how to go on from there.
6. $`-3x(x + 4)`$
7. $`3xy(2x - 3y)`$
8. $`\frac{1}{3} x (x + 6)`$
9. $`(x - 1)(x + 4)`$
10. $`(x - 6)(2x + 5)`$, because $`-5(6 - x) = 5(x - 6)`$.
:::

## Self-check

> [!CHECK]
> - Which power of $`x`$ can you take out of $`x^5 + x^3`$?
> - What's left of a term when all of it is taken out?
> - How do you write $`4 - x`$ with $`x - 4`$?

## Checkpoint

A common factor is quickly found when every term has it. In [AL50](/tracks/algebra/al50-factor-by-grouping) only some of them do.
