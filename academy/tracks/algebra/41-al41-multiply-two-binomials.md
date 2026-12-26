---
title: "AL41: Multiply two binomials"
group: "Unit 5: Polynomials"
summary: Every term of the first with every term of the second. Four small areas make one large one.
---
## What you'll learn

- why two sums of two give four products
- how to keep track of the signs
- how to read the middle number at a glance

## Four rooms

A room is $`x + 4`$ long and $`x + 3`$ wide. How large is it?

```graph
alt: A rectangle x + 4 wide and x + 3 high, cut into four pieces: x^2 at the bottom left, 4x at the bottom right, 3x at the top left and 12 at the top right. It isn't drawn to scale.
title: (x + 4)(x + 3)
size: equal
x: -1..11
y: -1..9
xstep: 100
ystep: 100
polygon (0, 0) (6, 0) (6, 5) (0, 5) "x^2"
polygon (6, 0) (10, 0) (10, 5) (6, 5) "4x"
polygon (0, 5) (6, 5) (6, 8) (0, 8) "3x"
polygon (6, 5) (10, 5) (10, 8) (6, 8) "12"
```

Four pieces, so four products. Two of them are alike:

```math
\begin{aligned}
(x + 4)(x + 3) &= x^2 + 3x + 4x + 12 \\
&= x^2 + 7x + 12
\end{aligned}
```

## Why it works without a picture

You only need the distributive property, twice. First treat $`x + 3`$ as a single thing and give it to both terms of the other sum:

```math
\begin{aligned}
(x + 4)(x + 3) &= x (x + 3) + 4 (x + 3) \\
&= x^2 + 3x + 4x + 12
\end{aligned}
```

So the rule is: **every term of the first sum times every term of the second.** It's true for negative numbers too, where no room could show it.

> [!NOTE]
> You may have heard of FOIL: first, outer, inner, last. That's an order for these four products. It only works for two times two terms, while "every term with every term" always works.

## With signs

Each term takes its sign along:

```math
\begin{aligned}
(2x - 5)(x + 3) &= 2x \cdot x + 2x \cdot 3 - 5 \cdot x - 5 \cdot 3 \\
&= 2x^2 + 6x - 5x - 15 \\
&= 2x^2 + x - 15
\end{aligned}
```

If you lose track, put the products in a table. The terms of one sum go on top, those of the other on the left:

| | $`2x`$ | $`-5`$ |
|---|---|---|
| $`x`$ | $`2x^2`$ | $`-5x`$ |
| $`3`$ | $`6x`$ | $`-15`$ |

> [!PITFALL]
> $`(x + 4)(x + 3)`$ isn't $`x^2 + 12`$. That's only two of the four rooms. Test it with 1: $`5 \cdot 4 = 20`$, and $`1 + 12 = 13`$.

## The middle number is a sum, the last one a product

Look at these results when both sums start with $`x`$:

- $`(x + 4)(x + 3) = x^2 + 7x + 12`$, and $`4 + 3 = 7`$, $`4 \cdot 3 = 12`$
- $`(x - 2)(x - 5) = x^2 - 7x + 10`$, and $`-2 - 5 = -7`$, $`-2 \cdot (-5) = 10`$
- $`(x + 6)(x - 1) = x^2 + 5x - 6`$, and $`6 - 1 = 5`$, $`6 \cdot (-1) = -6`$

That's no accident:

```math
(x + a)(x + b) = x^2 + (a + b) x + a \cdot b
```

With it you can do such products in your head. In the next unit you'll go the other way: from 7 and 12 back to 4 and 3.

## Solve with it

```math
\begin{aligned}
(x + 2)(x + 3) &= x^2 + 16 && \text{multiply out} \\
x^2 + 5x + 6 &= x^2 + 16 && \text{subtract } x^2 \text{ from both sides} \\
5x + 6 &= 16 && \text{subtract 6 from both sides} \\
5x &= 10 && \text{divide both sides by 5} \\
x &= 2
\end{aligned}
```

## Practice

Multiply out 1 to 8, and solve 9 and 10.

1. $`(x + 2)(x + 5)`$
2. $`(x - 3)(x + 7)`$
3. $`(x - 4)(x - 6)`$
4. $`(2x + 1)(x + 4)`$
5. $`(3x - 2)(2x - 5)`$
6. $`(4 - x)(x + 1)`$
7. $`(x + y)(x - 3y)`$
8. $`(x^2 + 1)(x - 2)`$
9. $`(x + 1)(x + 4) = x^2 + 19`$
10. $`(x - 2)(x + 6) = x(x + 1)`$

:::solution Answers
1. $`x^2 + 7x + 10`$
2. $`x^2 + 4x - 21`$
3. $`x^2 - 10x + 24`$
4. $`2x^2 + 9x + 4`$
5. $`6x^2 - 19x + 10`$
6. $`-x^2 + 3x + 4`$
7. $`x^2 - 2xy - 3y^2`$
8. $`x^3 - 2x^2 + x - 2`$. Nothing can be collected.
9. $`x = 3`$, from $`5x + 4 = 19`$.
10. $`x = 4`$, from $`4x - 12 = x`$.
:::

## Self-check

> [!CHECK]
> - How many products are there before you collect?
> - What are the middle and the last number of $`(x + 8)(x - 3)`$?
> - Which two rooms does $`x^2 + 12`$ forget?

## Checkpoint

You can multiply two sums. Two cases come up so often that they deserve a shortcut. The first one: [AL42](/tracks/algebra/al42-the-square-of-a-sum).
