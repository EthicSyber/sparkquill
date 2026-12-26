---
title: "AL54: Factor completely"
group: "Unit 6: Factoring"
summary: Four questions, always in the same order. And after every step, look again.
---
## What you'll learn

- in which order to try things
- how to see that you're not finished
- how a power like $`x^4`$ can hide a quadratic

## The plan

1. **Is there a common factor?** Take it out, with the minus sign if the first term has one.
2. **How many terms are left?**
   - Two: a difference of squares, or cubes?
   - Three: a square of a sum? If not, look for the two numbers.
   - Four: group in pairs.
3. **Look at every factor again.** Can one of them be split?
4. **Multiply out** to check.

Step 3 is the one people forget.

## Through the plan

```math
\begin{aligned}
2x^4 - 32 &= 2 (x^4 - 16) \\
&= 2 (x^2 + 4)(x^2 - 4) \\
&= 2 (x^2 + 4)(x + 2)(x - 2)
\end{aligned}
```

A common factor, then a difference of squares. Looking again shows another one. $`x^2 + 4`$ is a sum of squares and stays.

Four terms:

```math
\begin{aligned}
x^3 + 2x^2 - 9x - 18 &= x^2 (x + 2) - 9 (x + 2) \\
&= (x^2 - 9)(x + 2) \\
&= (x + 3)(x - 3)(x + 2)
\end{aligned}
```

A common factor with a letter:

```math
\begin{aligned}
-5x^3 + 10x^2 + 15x &= -5x (x^2 - 2x - 3) \\
&= -5x (x + 1)(x - 3)
\end{aligned}
```

> [!PITFALL]
> What you take out must stay until the end. $`2x^2 - 18`$ is $`2 (x + 3)(x - 3)`$. Without the 2 it's only half as large.

## A quadratic in disguise

$`x^4 - 5x^2 + 4`$ has the degree 4. But look at the exponents: 4, 2 and 0. If you write $`u`$ for $`x^2`$, it's $`u^2 - 5u + 4`$, and that's ordinary:

```math
\begin{aligned}
x^4 - 5x^2 + 4 &= (x^2 - 1)(x^2 - 4) \\
&= (x + 1)(x - 1)(x + 2)(x - 2)
\end{aligned}
```

It works whenever the first exponent is twice the second: $`x^6 + 9x^3 + 8`$ is a quadratic in $`x^3`$.

## Which comes first, squares or cubes?

$`x^6 - 1`$ is both a difference of squares and one of cubes. Take the squares first. Then the cubes follow by themselves:

```math
\begin{aligned}
x^6 - 1 &= (x^3 + 1)(x^3 - 1) \\
&= (x + 1)(x^2 - x + 1)(x - 1)(x^2 + x + 1)
\end{aligned}
```

> [!NOTE]
> How do you know that a quadratic is finished? Go through the list of pairs from [AL51](/tracks/algebra/al51-factor-x2-bx-c). If none fits, it can't be split. For linear factors such as $`2x + 3`$ there's nothing to check.

## Practice

Factor completely.

1. $`3x^2 - 75`$
2. $`x^3 - 6x^2 + 9x`$
3. $`4x^2 + 8x - 60`$
4. $`x^4 - 81`$
5. $`x^3 + x^2 - 4x - 4`$
6. $`x^4 - 13x^2 + 36`$
7. $`2x^3 + 16`$
8. $`-x^3 + 5x^2 - 6x`$
9. $`x^3 y - 25x y^3`$
10. $`x^4 + 3x^2 - 4`$

:::solution Answers
1. $`3(x + 5)(x - 5)`$
2. $`x(x - 3)^2`$
3. $`4(x + 5)(x - 3)`$
4. $`(x^2 + 9)(x + 3)(x - 3)`$
5. $`(x + 2)(x - 2)(x + 1)`$
6. $`(x + 2)(x - 2)(x + 3)(x - 3)`$
7. $`2(x + 2)(x^2 - 2x + 4)`$
8. $`-x(x - 2)(x - 3)`$
9. $`xy(x + 5y)(x - 5y)`$
10. $`(x^2 + 4)(x + 1)(x - 1)`$
:::

## Self-check

> [!CHECK]
> - What's always the first question?
> - What do you do with four terms?
> - In which power is $`x^{10} - 3x^5 + 2`$ a quadratic?

## Checkpoint

The plan gets you far, but not through $`x^3 - 7x + 6`$. No common factor, no pairs, no pattern. For that you need a zero: [AL55](/tracks/algebra/al55-find-a-zero-first).
