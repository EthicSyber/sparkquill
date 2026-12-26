---
title: "AL56: Solve equations by factoring"
group: "Unit 6: Factoring"
summary: Bring everything to one side, factor, and read off the solutions. Dividing by x would lose one.
---
## What you'll learn

- how to solve an equation with $`x^2`$ and $`x`$ in it
- why one side has to be 0
- how to turn a question into such an equation

## Why the old way gets stuck

$`x^2 = 49`$ is no problem, you take the root. But in $`x^2 = 5x - 6`$ you can't get $`x`$ alone. Take the root, and the right side becomes a mess. Subtract $`5x`$, and $`x`$ stands in two places.

Factoring gets around that, because of one fact: **a product is 0 only if one of its factors is 0.**

## Three steps

1. **Bring everything to one side**, so that 0 is on the other.
2. **Factor** it.
3. **Set each factor to 0.**

```math
\begin{aligned}
x^2 &= 5x - 6 && \text{bring everything to the left} \\
x^2 - 5x + 6 &= 0 && \text{factor} \\
(x - 2)(x - 3) &= 0 && \text{one factor is 0} \\
x &= 2 \text{ or } x = 3
\end{aligned}
```

Check both: $`2^2 = 4`$ and $`5 \cdot 2 - 6 = 4`$. And $`3^2 = 9`$ and $`5 \cdot 3 - 6 = 9`$.

In the graph, the solutions are where the parabola and the line meet:

```graph
alt: The parabola y = x^2 and the line y = 5x - 6. They meet at two points, (2, 4) and (3, 9). Between them the line is just above the parabola.
title: x^2 = 5x - 6
x: -1..5
y: -4..14
xstep: 1
ystep: 2
y = x^2
y = 5x - 6
point (2, 4)
point (3, 9)
```

## Never divide by x

Solve $`x^2 = 7x`$. It's tempting to divide by $`x`$ and get $`x = 7`$. But 0 is a solution too, and it's gone. You divided by $`x`$ without knowing whether it's 0.

```math
\begin{aligned}
x^2 &= 7x && \text{bring everything to the left} \\
x^2 - 7x &= 0 && \text{take out } x \\
x (x - 7) &= 0 && \text{one factor is 0} \\
x &= 0 \text{ or } x = 7
\end{aligned}
```

> [!PITFALL]
> Dividing by a **number** is fine: $`2x^2 - 10x + 12 = 0`$ becomes $`x^2 - 5x + 6 = 0`$. Dividing by something with $`x`$ in it can lose solutions.

## The other side must be 0

$`(x - 1)(x + 2) = 10`$ is already a product, but that's no use here. Two numbers can have the product 10 in endless ways. Multiply out, and start again:

```math
\begin{aligned}
(x - 1)(x + 2) &= 10 && \text{multiply out} \\
x^2 + x - 2 &= 10 && \text{subtract 10} \\
x^2 + x - 12 &= 0 && \text{factor} \\
(x + 4)(x - 3) &= 0 && \text{one factor is 0} \\
x &= -4 \text{ or } x = 3
\end{aligned}
```

## Higher degrees

The same three steps work for every degree. More factors, more solutions:

```math
\begin{aligned}
x^3 &= 9x && \text{bring everything to the left} \\
x^3 - 9x &= 0 && \text{factor completely} \\
x (x + 3)(x - 3) &= 0 && \text{one factor is 0} \\
x &= 0 \text{ or } x = -3 \text{ or } x = 3
\end{aligned}
```

## From words

A garden is 3 meters longer than it's wide, and has an area of 40 square meters. How wide is it?

Call the width $`x`$. Then the length is $`x + 3`$:

```math
\begin{aligned}
x (x + 3) &= 40 && \text{multiply out, subtract 40} \\
x^2 + 3x - 40 &= 0 && \text{factor} \\
(x + 8)(x - 5) &= 0 && \text{one factor is 0} \\
x &= -8 \text{ or } x = 5
\end{aligned}
```

Both solve the equation, but no garden is -8 meters wide. So it's 5 meters wide and 8 meters long. The equation doesn't know what $`x`$ stands for. You do.

> [!TIP]
> If you can't factor the equation, that doesn't mean it has no solution. In the next unit you'll get a formula that always works.

## Practice

Solve.

1. $`x^2 - 8x + 15 = 0`$
2. $`x^2 = 4x`$
3. $`x^2 + 2x = 24`$
4. $`2x^2 - 5x - 3 = 0`$
5. $`x^2 + 9 = 6x`$
6. $`(x + 1)(x - 4) = 6`$
7. $`3x^2 = 12x + 36`$
8. $`x^3 - 4x^2 - 5x = 0`$
9. $`x^4 - 10x^2 + 9 = 0`$
10. Two numbers that follow each other have the product 72. Which ones can they be?

:::solution Answers
1. $`x = 3 \text{ or } x = 5`$
2. $`x = 0 \text{ or } x = 4`$. Don't lose the 0.
3. $`x = -6 \text{ or } x = 4`$
4. $`x = -\frac{1}{2} \text{ or } x = 3`$
5. $`x = 3`$. It's a double zero.
6. $`x = 5 \text{ or } x = -2`$, from $`x^2 - 3x - 10 = 0`$.
7. $`x = -2 \text{ or } x = 6`$. Divide by 3 first.
8. $`x = 0 \text{ or } x = 5 \text{ or } x = -1`$
9. $`x = 1 \text{ or } x = -1 \text{ or } x = 3 \text{ or } x = -3`$
10. 8 and 9, or -9 and -8, from $`n(n + 1) = 72`$, so $`n = 8 \text{ or } n = -9`$.
:::

## Self-check

> [!CHECK]
> - Why does one side have to be 0?
> - What do you lose when you divide by $`x`$?
> - What do you do with a solution that makes no sense in the question?

## Checkpoint

Factoring solves equations. The second big use is fractions: [AL57](/tracks/algebra/al57-shorten-fractions).
