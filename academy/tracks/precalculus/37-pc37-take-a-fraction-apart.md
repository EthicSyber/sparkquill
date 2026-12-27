---
title: "PC37: Take a fraction apart"
group: "Unit 3: Systems and matrices"
summary: One complicated fraction becomes a sum of simple ones.
---
## What you'll learn

- how to undo the adding of two fractions
- a fast way to find the numbers on top
- how this adds up a hundred fractions at once

## Backward

Adding fractions is work you know ([AT28](/tracks/algebra-2/at28-a-common-denominator)):

```math
\frac{2}{x - 1} + \frac{3}{x + 1} = \frac{2(x + 1) + 3(x - 1)}{(x - 1)(x + 1)} = \frac{5x - 1}{x^2 - 1}
```

Now go backward. *Somebody gives you* $`\frac{x + 7}{x^2 - x - 6}`$. *Which simple fractions was it made of?* This is called **partial fractions**, and in calculus the simple ones are easy where the large one is hard.

First, factor the bottom: $`x^2 - x - 6 = (x - 3)(x + 2)`$. Each factor gets a fraction of its own, with an unknown number on top:

```math
\frac{x + 7}{(x - 3)(x + 2)} = \frac{A}{x - 3} + \frac{B}{x + 2}
```

Multiply by the whole bottom, and all fractions are gone:

```math
x + 7 = A(x + 2) + B(x - 3)
```

## Way 1: compare

The right side is $`(A + B)x + 2A - 3B`$. Both sides are the same for **every** $`x`$, so the numbers in front of $`x`$ are the same, and so are the numbers without $`x`$:

```math
\begin{aligned}
A + B &= 1 \\
2A - 3B &= 7
\end{aligned}
```

That's a system, and it gives $`A = 2`$ and $`B = -1`$.

## Way 2: put in a clever number

It's true for every $`x`$, so choose the ones that make a bracket 0. With $`x = 3`$, the $`B`$ disappears: $`10 = 5A`$, so $`A = 2`$. With $`x = -2`$, the $`A`$ disappears: $`5 = -5B`$, so $`B = -1`$. Done:

```math
\frac{x + 7}{(x - 3)(x + 2)} = \frac{2}{x - 3} - \frac{1}{x + 2}
```

> **Factor the bottom, give each factor a fraction, multiply by the bottom, and put in the numbers that make a bracket 0.**

> [!PITFALL]
> $`x = 3`$ is forbidden in the fractions, but not in the line without fractions. Two polynomials that agree everywhere else agree there, too.

It works the same way with three factors: three letters, and three clever numbers.

## A sum that folds up

What's $`\frac{1}{1 \cdot 2} + \frac{1}{2 \cdot 3} + \frac{1}{3 \cdot 4} + \dots + \frac{1}{99 \cdot 100}`$? Take one of them apart:

```math
\frac{1}{n(n + 1)} = \frac{1}{n} - \frac{1}{n + 1}
```

So the sum is $`1 - \frac{1}{2} + \frac{1}{2} - \frac{1}{3} + \frac{1}{3} - \dots - \frac{1}{100}`$. Everything in the middle cancels, and $`1 - \frac{1}{100} = \frac{99}{100}`$ is left. And if you never stop, you get 1, as in [AT58](/tracks/algebra-2/at58-sums-without-end).

> [!TIP]
> [`apart((x + 7)/(x^2 - x - 6))`](/math#apart%28%28x%20+%207%29%2F%28x^2%20-%20x%20-%206%29%29) shows the clever numbers, and `together(2/(x - 3) - 1/(x + 2))` goes back.

## Practice

Take these fractions apart in problems 1 to 7.

1. $`\dfrac{3x + 1}{(x - 1)(x + 3)}`$
2. $`\dfrac{1}{x(x + 1)}`$
3. $`\dfrac{x + 5}{x^2 + x - 2}`$
4. $`\dfrac{4}{x^2 - 4}`$
5. $`\dfrac{7x - 4}{x^2 - x}`$
6. $`\dfrac{6}{x(x - 1)(x + 2)}`$
7. $`\dfrac{1}{x^2 - 1}`$
8. What's $`\dfrac{1}{1 \cdot 2} + \dfrac{1}{2 \cdot 3} + \dots + \dfrac{1}{9 \cdot 10}`$?

:::solution Answers
1. $`\dfrac{1}{x - 1} + \dfrac{2}{x + 3}`$
2. $`\dfrac{1}{x} - \dfrac{1}{x + 1}`$
3. $`\dfrac{2}{x - 1} - \dfrac{1}{x + 2}`$
4. $`\dfrac{1}{x - 2} - \dfrac{1}{x + 2}`$
5. $`\dfrac{4}{x} + \dfrac{3}{x - 1}`$
6. $`-\dfrac{3}{x} + \dfrac{2}{x - 1} + \dfrac{1}{x + 2}`$
7. $`\dfrac{1}{2(x - 1)} - \dfrac{1}{2(x + 1)}`$
8. $`\dfrac{9}{10}`$
:::

## Self-check

> [!CHECK]
> - What does each factor of the bottom get?
> - Which numbers are clever to put in, and why?
> - Why do most parts of the long sum cancel?

## Checkpoint

Not every bottom falls into different, simple factors: [PC38](/tracks/precalculus/pc38-stubborn-bottoms).
