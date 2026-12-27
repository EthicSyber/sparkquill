---
title: "AT36: Two roots, and other powers"
group: "Unit 3: Polynomials, fractions and roots"
summary: Square twice, or find the quadratic that's hidden in the equation. After that, the whole unit on one page.
---
## What you'll learn

- how to solve an equation with two roots
- how to solve equations such as $`x^{2/3} = 4`$
- how to find a quadratic that's hidden

## Two roots

If there's nothing but one root on each side, one squaring is enough. $`\sqrt{3x - 2} = \sqrt{x + 6}`$ becomes $`3x - 2 = x + 6`$, so $`x = 4`$.

Otherwise you need two. *Solve $`\sqrt{x + 5} - \sqrt{x} = 1`$.* Put one root on each side, and square:

```math
\begin{aligned}
\sqrt{x + 5} &= 1 + \sqrt{x} \\
x + 5 &= 1 + 2\sqrt{x} + x \\
4 &= 2\sqrt{x} \\
2 &= \sqrt{x} \\
4 &= x
\end{aligned}
```

After the first squaring, one root is left. Get it alone, and square again. The test: $`\sqrt{9} - \sqrt{4} = 1`$.

> [!PITFALL]
> $`(1 + \sqrt{x})^2`$ isn't $`1 + x`$. The middle term $`2\sqrt{x}`$ is exactly what you need for the second step.

## Fractions as exponents

$`x^{2/3}`$ is $`(\sqrt[3]{x})^2`$, as you know from [AL36](/tracks/algebra/al36-roots-as-exponents). So undo one after the other, from the outside in. *Solve $`x^{2/3} = 4`$:*

```math
\begin{aligned}
(\sqrt[3]{x})^2 &= 4 \\
\sqrt[3]{x} &= 2 \text{ or } \sqrt[3]{x} = -2 \\
x &= 8 \text{ or } x = -8
\end{aligned}
```

There was a square, so there are two solutions. In $`x^{3/2} = 27`$ there's a square **root** instead. It's never negative, so there's only one: $`\sqrt{x} = 3`$, and $`x = 9`$.

## A hidden quadratic

*Solve $`x - 5\sqrt{x} + 4 = 0`$.* You could square. But look: $`x`$ is the square of $`\sqrt{x}`$. Write $`u`$ for $`\sqrt{x}`$, as you did with $`x^2`$ in [AT25](/tracks/algebra-2/at25-find-them-all):

```math
\begin{aligned}
u^2 - 5u + 4 &= 0 \\
(u - 1)(u - 4) &= 0 \\
u &= 1 \text{ or } u = 4
\end{aligned}
```

So $`\sqrt{x} = 1`$ or $`\sqrt{x} = 4`$, and that gives 1 and 16.

> [!TIP]
> Whenever one power is twice the other, there's a quadratic behind it: $`x^4`$ and $`x^2`$, $`x`$ and $`\sqrt{x}`$, $`x^{2/3}`$ and $`x^{1/3}`$.

## Practice

1. Solve $`\sqrt{5x - 4} = \sqrt{2x + 8}`$.
2. Solve $`\sqrt{x + 7} - \sqrt{x} = 1`$.
3. Solve $`\sqrt{x} + \sqrt{x + 5} = 5`$.
4. Solve $`\sqrt{x - 1} = \sqrt{2x + 3}`$.
5. Solve $`\sqrt{2x + 1} - \sqrt{x} = 1`$.
6. Solve $`x^{3/2} = 8`$.
7. Solve $`x^{2/3} = 9`$.
8. Solve $`(x - 1)^{2/3} = 4`$.
9. Solve $`x - 4\sqrt{x} + 3 = 0`$.
10. Solve $`x^{2/3} - x^{1/3} - 2 = 0`$.

:::solution Answers
1. $`x = 4`$
2. $`x = 9`$
3. $`x = 4`$
4. No solution. You get -4, and then there's a negative number under both roots.
5. $`x = 0 \text{ or } x = 4`$
6. $`x = 4`$
7. $`x = 27 \text{ or } x = -27`$
8. $`x = 9 \text{ or } x = -7`$
9. $`x = 1 \text{ or } x = 9`$
10. $`x = 8 \text{ or } x = -1`$
:::

## The whole unit on one page

| You want | Do this | Lesson |
|---|---|---|
| the number of zeros | the degree, with double ones counted twice | AT22 |
| the graph at a zero | odd: it crosses, even: it touches | AT23 |
| to divide by $`x - a`$ | synthetic division | AT24 |
| every zero | try, divide, then the quadratic formula | AT25 |
| a polynomial from its zeros | factors, and one point for $`a`$ | AT26 |
| where a polynomial is positive | one test number between the zeros | AT27 |
| a sum of fractions | the smallest common denominator | AT28 |
| no fractions in fractions | multiply above and below | AT29 |
| to solve with $`x`$ below | multiply by the common denominator, and compare | AT30, AT31 |
| the breaks of a graph | zeros of the denominator, after canceling | AT32 |
| the far ends | compare the degrees, or divide | AT33 |
| where a fraction is positive | zeros **and** breaks are borders | AT34 |
| to solve with a root | alone, square, test | AT35, AT36 |

## Self-check

> [!CHECK]
> - Why is one squaring not always enough?
> - Why does $`x^{2/3} = 4`$ have two solutions, and $`x^{3/2} = 27`$ only one?
> - How do you recognize a hidden quadratic?

## Checkpoint

That's unit 3. Play the [Zeros, fractions and roots](/decks/zeros-fractions-roots) deck, where you type the answers, and [Endless zeros and fractions](/decks/generate:rational), which has new numbers on every run.

So far, $`x`$ was always at the bottom of a power. In the next unit, it moves up into the exponent.
