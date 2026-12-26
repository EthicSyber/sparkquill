---
title: "AL32: Zero and negative exponents"
group: "Unit 4: Powers and roots"
summary: You can't multiply minus two factors. But if the rules are to keep working, there's only one thing such a power can mean.
---
## What you'll learn

- why $`x^0`$ is 1 and not 0
- what a negative exponent says
- how to move a factor across the fraction line

## Keep the pattern going

Go down one step at a time. Each line is the one above it, divided by 2:

| Power | Value |
|---|---|
| $`2^3`$ | 8 |
| $`2^2`$ | 4 |
| $`2^1`$ | 2 |
| $`2^0`$ | 1 |
| $`2^{-1}`$ | $`\frac{1}{2}`$ |
| $`2^{-2}`$ | $`\frac{1}{4}`$ |
| $`2^{-3}`$ | $`\frac{1}{8}`$ |

Nothing happens to the pattern at zero. It just goes on.

## The rules leave no choice

The rule for dividing says: subtract the exponents. Try it where you already know the result.

- $`\frac{x^3}{x^3}`$ is 1, because anything divided by itself is 1. The rule says $`x^{3 - 3} = x^0`$. So $`x^0 = 1`$.
- $`\frac{x^2}{x^5}`$ is $`\frac{1}{x^3}`$, as you saw in [AL30](/tracks/algebra/al30-multiply-and-divide-powers). The rule says $`x^{2 - 5} = x^{-3}`$. So $`x^{-3} = \frac{1}{x^3}`$.

```math
x^{-n} = \frac{1}{x^n}
```

This and $`x^0 = 1`$ are true for every $`x`$ except 0.

> [!PITFALL]
> A negative exponent doesn't make a number negative. $`2^{-3}`$ is $`\frac{1}{8}`$: small, but above zero. The minus sign says "divide by it", not "below zero".

## Moving across the line

A negative exponent means that a factor stands on the wrong side of the fraction line. Move it, and the sign of its **exponent** changes:

```math
\begin{aligned}
\frac{3x^{-2}}{y^{-4}} &= \frac{3y^4}{x^2}
\end{aligned}
```

The 3 has no negative exponent, so it stays.

For a fraction, that turns the whole thing over:

```math
\begin{aligned}
\left(\frac{2}{5}\right)^{-2} &= \left(\frac{5}{2}\right)^2 \\
&= \frac{25}{4}
\end{aligned}
```

> [!PITFALL]
> In $`5x^{-2}`$ the exponent belongs only to the $`x`$. It's $`\frac{5}{x^2}`$, not $`\frac{1}{5x^2}`$. With parentheses, $`(5x)^{-2} = \frac{1}{25x^2}`$.

## All rules still work

That's the point of the whole definition. You add, subtract and multiply exponents as before, with negative numbers too:

```math
\begin{aligned}
x^{-3} \cdot x^5 &= x^{-3 + 5} \\
&= x^2
\end{aligned}
```

```math
\begin{aligned}
(2x^{-3})^2 &= 2^2 \cdot x^{-6} \\
&= \frac{4}{x^6}
\end{aligned}
```

```math
\begin{aligned}
\frac{6x^2}{2x^{-1}} &= 3x^{2 - (-1)} \\
&= 3x^3
\end{aligned}
```

> [!TIP]
> A finished answer has no negative exponents, unless the question asks for them. Clean up in the last step, not on the way.

## Practice

Write each one without negative exponents, as short as possible.

1. $`7^0`$
2. $`4^{-2}`$
3. $`(-2)^{-3}`$
4. $`\left(\frac{3}{4}\right)^{-1}`$
5. $`x^{-5}`$
6. $`3x^{-2}`$
7. $`x^4 \cdot x^{-7}`$
8. $`(3x)^{-2}`$
9. $`\frac{x^2}{x^{-3}}`$
10. $`\frac{8x^{-3} y^2}{4x^2 y^{-1}}`$

:::solution Answers
1. $`1`$
2. $`\frac{1}{16}`$
3. $`-\frac{1}{8}`$. The minus sign comes from the base and the odd exponent, not from the $`-3`$.
4. $`\frac{4}{3}`$
5. $`\frac{1}{x^5}`$
6. $`\frac{3}{x^2}`$
7. $`\frac{1}{x^3}`$, from $`x^{-3}`$.
8. $`\frac{1}{9x^2}`$
9. $`x^5`$, because $`2 - (-3) = 5`$.
10. $`\frac{2y^3}{x^5}`$, from $`2x^{-5} y^3`$.
:::

## Self-check

> [!CHECK]
> - Why is $`x^0`$ equal to 1? Show it with a fraction.
> - Is $`3^{-4}`$ less than zero?
> - What's the difference between $`2x^{-1}`$ and $`(2x)^{-1}`$?

## Checkpoint

Every whole number can be an exponent now. Next: [AL33](/tracks/algebra/al33-scientific-notation), where powers of ten tame numbers that are too long to read.
