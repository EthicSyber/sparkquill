---
title: "CA15: Every rule on one page"
group: "Unit 1: Derivatives"
summary: A handful of rules for all functions, a way to choose, and a mix of problems.
---
## What you'll learn

- how all the rules fit together
- how to find your way in a new problem
- what comes next

## The functions

| $`f(x)`$ | $`f'(x)`$ | Lesson |
|---|---|---|
| $`x^n`$ | $`n x^{n - 1}`$ | [CA1](/tracks/calculus/ca01-the-exponent-comes-down), [CA3](/tracks/calculus/ca03-any-exponent-will-do) |
| $`\sin x`$ | $`\cos x`$ | [CA6](/tracks/calculus/ca06-the-slope-of-a-wave) |
| $`\cos x`$ | $`-\sin x`$ | [CA6](/tracks/calculus/ca06-the-slope-of-a-wave) |
| $`\tan x`$ | $`\frac{1}{\cos^2 x}`$ | [CA6](/tracks/calculus/ca06-the-slope-of-a-wave) |
| $`e^x`$ | $`e^x`$ | [CA9](/tracks/calculus/ca09-its-own-slope) |
| $`a^x`$ | $`a^x \ln a`$ | [CA9](/tracks/calculus/ca09-its-own-slope) |
| $`\ln x`$ | $`\frac{1}{x}`$ | [CA10](/tracks/calculus/ca10-the-slope-of-a-logarithm) |
| $`\arcsin x`$ | $`\frac{1}{\sqrt{1 - x^2}}`$ | [CA12](/tracks/calculus/ca12-the-way-back-has-a-slope) |
| $`\arctan x`$ | $`\frac{1}{1 + x^2}`$ | [CA12](/tracks/calculus/ca12-the-way-back-has-a-slope) |

## The rules

```math
\begin{aligned}
(u + v)' &= u' + v' \\
(c \cdot u)' &= c \cdot u' \\
(u \cdot v)' &= u' \cdot v + u \cdot v' \\
\left(\frac{u}{v}\right)' &= \frac{u' \cdot v - u \cdot v'}{v^2} \\
f(g(x))' &= f'(g(x)) \cdot g'(x)
\end{aligned}
```

With these two tables, you can take the derivative of every function you can write down. No guessing, no tricks. That's rare in mathematics.

## Choose your way

| You see | Do this |
|---|---|
| a root or a fraction with one term below | write it with exponents |
| a logarithm of a product or a power | take it apart first |
| several rules at once | ask what you'd calculate last ([CA8](/tracks/calculus/ca08-rules-inside-rules)) |
| an equation with x and y | derivative of both sides ([CA11](/tracks/calculus/ca11-when-y-hides)) |
| x below and above, or a very long product | logarithm first ([CA13](/tracks/calculus/ca13-take-the-logarithm-first)) |

## Three typical slips

- **The forgotten inside.** $`\frac{d}{dx} e^{5x}`$ is $`5e^{5x}`$.
- **The wrong rule for the exponent.** The letter in $`2^x`$ is above, so there's no $`x \cdot 2^{x - 1}`$.
- **The product of the derivatives.** $`x \sin x`$ gives $`\sin x + x\cos x`$, and not only $`\cos x`$.

## What comes next

A rule that finds every slope is a strong tool. In the next unit you'll use it: to find the largest and the smallest values, to draw a curve from its equation, to see how one change drives another, and to solve equations that have no formula.

## Practice

A few from everywhere. Find the derivative in problems 1 to 7.

1. $`4x^3 - \dfrac{2}{x}`$
2. $`x^2 \ln x`$
3. $`\dfrac{x + 1}{x - 1}`$
4. $`\sin(x^2)`$
5. $`e^{-x}\cos x`$
6. $`\sqrt{x^2 + 4x}`$
7. $`\arctan 2x`$
8. $`x^2 + y^2 = 13`$. What's the slope at $`(2, 3)`$?
9. What's the tangent to $`y = x e^x`$ at $`x = 0`$? Answer with an equation.
10. $`f(x) = x^3 - 5x`$. What's $`f''(2)`$?

:::solution Answers
1. $`12x^2 + \dfrac{2}{x^2}`$
2. $`2x\ln x + x`$
3. $`-\dfrac{2}{(x - 1)^2}`$
4. $`2x\cos(x^2)`$
5. $`-e^{-x}\cos x - e^{-x}\sin x`$
6. $`\dfrac{x + 2}{\sqrt{x^2 + 4x}}`$
7. $`\dfrac{2}{1 + 4x^2}`$
8. $`-\dfrac{2}{3}`$
9. $`y = x`$
10. $`12`$
:::

## Self-check

> [!CHECK]
> - Which functions do you have to know by heart?
> - How do you choose the first rule?
> - Which slip happens to you most often?

## Checkpoint

Play the [Derivatives](/decks/derivatives) deck, where you type the answers, and [Endless derivatives](/decks/generate:derivatives) for new functions on every run. Then go through the [whole quiz](/decks/calculus-quiz) once more.
