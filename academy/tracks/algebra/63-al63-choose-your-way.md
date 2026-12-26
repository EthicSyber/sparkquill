---
title: "AL63: Choose your way"
group: "Unit 7: Quadratic equations"
summary: Root, factoring, completing the square or the formula. A short look tells you which one.
---
## What you'll learn

- which way fits which equation
- how to see it at a glance
- what to do when it isn't in shape yet

## Four ways

All of them give the same solutions. They differ in how much work they are:

| You see | Take | Example |
|---|---|---|
| $`x`$ only inside a square | the root on both sides | $`(x - 7)^2 = 11`$ |
| no plain number | take out $`x`$ | $`x^2 + 9x = 0`$ |
| small whole numbers, and a pair fits | factoring | $`x^2 - 3x - 28 = 0`$ |
| $`x^2`$ alone, and an even number in front of $`x`$ | completing the square | $`x^2 + 8x - 5 = 0`$ |
| anything else | the formula | $`3x^2 + 4x - 5 = 0`$ |

The formula always works, so you're never stuck. The others are shortcuts.

> [!TIP]
> Give factoring about ten seconds. If you don't see the pair by then, take the formula. If you want to be sure first, look at the discriminant: a square number means that factoring works.

## The same equation, three ways

$`x^2 + 2x - 8 = 0`$ by factoring:

```math
\begin{aligned}
x^2 + 2x - 8 &= 0 \\
(x + 4)(x - 2) &= 0 \\
x &= -4 \text{ or } x = 2
\end{aligned}
```

By completing the square:

```math
\begin{aligned}
x^2 + 2x - 8 &= 0 \\
(x + 1)^2 &= 9 \\
x &= -1 \pm 3
\end{aligned}
```

With the formula:

```math
\begin{aligned}
x^2 + 2x - 8 &= 0 \\
x &= \frac{-2 \pm \sqrt{36}}{2} \\
x &= -4 \text{ or } x = 2
\end{aligned}
```

If you aren't sure about a result, solve it a second time in another way. Two different ways rarely make the same mistake.

## Bring it into shape first

Before you choose, tidy up:

1. **Multiply out**, unless $`x`$ is only in one square, or a product is 0 already.
2. **Bring everything to one side.**
3. **Divide** by a common factor, and by -1 if the first term is negative.

```math
\begin{aligned}
(x + 2)(x - 3) &= 2 && \text{multiply out} \\
x^2 - x - 6 &= 2 && \text{subtract 2} \\
x^2 - x - 8 &= 0 && \text{use the formula} \\
x &= \frac{1 \pm \sqrt{33}}{2}
\end{aligned}
```

> [!PITFALL]
> Look for the easy form **before** you multiply out. Whoever multiplies out $`(x - 7)^2 = 11`$ turns two lines into six.

## Quadratics in disguise

As in [AL54](/tracks/algebra/al54-factor-completely), $`x^4 - 5x^2 - 36 = 0`$ is a quadratic in $`x^2`$:

```math
\begin{aligned}
x^4 - 5x^2 - 36 &= 0 \\
(x^2 - 9)(x^2 + 4) &= 0 \\
x &= 3 \text{ or } x = -3
\end{aligned}
```

$`x^2 = 9`$ gives two solutions, and $`x^2 = -4`$ gives none.

## Practice

Choose a way, and solve.

1. $`(x - 7)^2 = 11`$
2. $`x^2 + 9x = 0`$
3. $`x^2 - 3x - 28 = 0`$
4. $`x^2 + 8x - 5 = 0`$
5. $`3x^2 + 4x - 5 = 0`$
6. $`4x^2 = 100`$
7. $`x^2 + 10x + 25 = 0`$
8. $`2x^2 - x + 3 = 0`$
9. $`x(x - 4) = 3x - 10`$
10. $`x^4 - 3x^2 - 4 = 0`$

:::solution Answers
1. $`x = 7 \pm \sqrt{11}`$, by taking the root.
2. $`x = 0 \text{ or } x = -9`$, by taking out $`x`$.
3. $`x = 7 \text{ or } x = -4`$, by factoring.
4. $`x = -4 \pm \sqrt{21}`$, by completing the square.
5. $`x = \frac{-2 \pm \sqrt{19}}{3}`$, with the formula.
6. $`x = \pm 5`$. Divide by 4, and take the root.
7. $`x = -5`$. It's the square of $`x + 5`$.
8. No solution. The discriminant is -23.
9. $`x = 2 \text{ or } x = 5`$, from $`x^2 - 7x + 10 = 0`$.
10. $`x = 2 \text{ or } x = -2`$, from $`(x^2 - 4)(x^2 + 1) = 0`$.
:::

## Self-check

> [!CHECK]
> - Which way always works?
> - Which way fits $`x^2 - 12x + 5 = 0`$, and why?
> - What do you check before you multiply out?

## Checkpoint

You've solved these equations with numbers. Now look at their curve, and you'll see what completing the square is really good for: [AL64](/tracks/algebra/al64-the-parabola).
