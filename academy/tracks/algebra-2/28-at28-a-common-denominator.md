---
title: "AT28: A common denominator"
group: "Unit 3: Polynomials, fractions and roots"
summary: Fractions with letters are added like any other fractions. Factoring shows you the smallest denominator that works.
---
## What you'll learn

- how to add and subtract fractions with letters
- how to find the smallest common denominator

## As with numbers

For $`\frac{1}{4} + \frac{1}{6}`$ you need a denominator that both 4 and 6 divide. It's the same with letters:

```math
\begin{aligned}
\frac{2}{x - 1} + \frac{3}{x + 2} &= \frac{2(x + 2)}{(x - 1)(x + 2)} + \frac{3(x - 1)}{(x - 1)(x + 2)} \\
&= \frac{2x + 4 + 3x - 3}{(x - 1)(x + 2)} \\
&= \frac{5x + 1}{(x - 1)(x + 2)}
\end{aligned}
```

Each fraction gets the factor that's missing below, **above and below**. Leave the denominator as a product. That way you can see at the end whether something cancels.

> [!PITFALL]
> You can't add the denominators. $`\frac{1}{x} + \frac{1}{2}`$ isn't $`\frac{2}{x + 2}`$. For $`x = 2`$, that would say that a half and a half make a half.

## Factor first

*Work out $`\dfrac{x}{x - 2} - \dfrac{4}{x^2 - 2x}`$.* The second denominator is $`x(x - 2)`$. So it already contains the first one, and only the $`x`$ is missing there:

```math
\begin{aligned}
\frac{x}{x - 2} - \frac{4}{x(x - 2)} &= \frac{x^2 - 4}{x(x - 2)} \\
&= \frac{(x - 2)(x + 2)}{x(x - 2)} \\
&= \frac{x + 2}{x}
\end{aligned}
```

> **The smallest common denominator has every factor as often as it appears in the denominator that needs it most.**

For $`\frac{1}{x^2}`$ and $`\frac{1}{x(x + 1)}`$, that's $`x^2 (x + 1)`$: the $`x`$ twice, because the first one needs it twice.

## Two traps with minus

**A minus in front of a fraction goes to the whole numerator:**

```math
\begin{aligned}
\frac{2x}{x + 1} - \frac{x - 3}{x + 1} &= \frac{2x - (x - 3)}{x + 1} \\
&= \frac{x + 3}{x + 1}
\end{aligned}
```

**Turned-around denominators** are almost the same. $`1 - x`$ is $`-(x - 1)`$, so move the minus sign to the front:

```math
\begin{aligned}
\frac{5}{x - 1} + \frac{2}{1 - x} &= \frac{5}{x - 1} - \frac{2}{x - 1} \\
&= \frac{3}{x - 1}
\end{aligned}
```

> [!TIP]
> Test your result with a number that's easy, such as $`x = 2`$. If both sides give the same value, you've almost certainly done it right.

## Practice

Write each one as a single fraction, as short as possible.

1. $`\dfrac{5}{x} + \dfrac{2}{x}`$
2. $`\dfrac{1}{x} + \dfrac{1}{x^2}`$
3. $`\dfrac{2}{3x} + \dfrac{1}{2x}`$
4. $`\dfrac{1}{x - 1} + \dfrac{1}{x + 1}`$
5. $`\dfrac{4}{x + 3} - \dfrac{1}{x}`$
6. $`\dfrac{x}{x - 5} - \dfrac{5}{x - 5}`$
7. $`\dfrac{3}{x - 2} + \dfrac{1}{2 - x}`$
8. $`x + \dfrac{1}{x}`$
9. $`\dfrac{1}{x^2 - 9} + \dfrac{1}{x + 3}`$
10. $`\dfrac{2}{x^2 - 1} - \dfrac{1}{x - 1}`$

:::solution Answers
1. $`\frac{7}{x}`$
2. $`\frac{x + 1}{x^2}`$
3. $`\frac{7}{6x}`$
4. $`\frac{2x}{(x - 1)(x + 1)}`$
5. $`\frac{3x - 3}{x(x + 3)}`$
6. $`1`$
7. $`\frac{2}{x - 2}`$
8. $`\frac{x^2 + 1}{x}`$
9. $`\frac{x - 2}{(x - 3)(x + 3)}`$
10. $`-\frac{1}{x + 1}`$, because $`2 - (x + 1) = -(x - 1)`$.
:::

## Self-check

> [!CHECK]
> - Why do you factor the denominators first?
> - What's the smallest common denominator of $`\frac{1}{x^3}`$ and $`\frac{1}{2x}`$?
> - Where do the parentheses go after a minus sign?

## Checkpoint

Fractions next to each other: done. Now fractions inside fractions: [AT29](/tracks/algebra-2/at29-fractions-in-fractions).
