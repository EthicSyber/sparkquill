---
title: "AL31: Powers of powers and products"
group: "Unit 4: Powers and roots"
summary: A power of a power multiplies the exponents, and a power of a product reaches every factor. A power of a sum does neither.
---
## What you'll learn

- how to take a power of a power
- how an exponent reaches everything in a product or a fraction
- the one place where it must not

## A power of a power

$`(x^2)^3`$ says: three factors, and each of them is $`x^2`$.

```math
\begin{aligned}
(x^2)^3 &= x^2 \cdot x^2 \cdot x^2 \\
&= x^6
\end{aligned}
```

Three groups of two factors are six factors, so the exponents are **multiplied**:

```math
(x^a)^b = x^{a \cdot b}
```

Compare it with the rule before: $`x^2 \cdot x^3 = x^5`$, but $`(x^2)^3 = x^6`$. Side by side adds, one on top of the other multiplies.

## A power of a product

```math
\begin{aligned}
(2x)^3 &= 2x \cdot 2x \cdot 2x \\
&= 2 \cdot 2 \cdot 2 \cdot x \cdot x \cdot x \\
&= 8x^3
\end{aligned}
```

Every factor in the parentheses gets the exponent, **the number too**. The same goes for a fraction, above and below the line:

```math
\begin{aligned}
\left(\frac{x}{3}\right)^2 &= \frac{x}{3} \cdot \frac{x}{3} \\
&= \frac{x^2}{9}
\end{aligned}
```

Both rules together:

```math
\begin{aligned}
(3x^2 y)^4 &= 3^4 \cdot (x^2)^4 \cdot y^4 \\
&= 81x^8 y^4
\end{aligned}
```

> [!PITFALL]
> $`(3x^2)^4`$ isn't $`3x^8`$, and it isn't $`12x^8`$ either. The 3 is a factor like the others: $`3^4 = 81`$.

## A power of a sum

This works for products because the factors can be put in a new order. A sum has no factors to sort. $`(x + 3)^2`$ is $`(x + 3) \cdot (x + 3)`$, and that isn't $`x^2 + 9`$. Test it with $`x = 1`$: $`4^2 = 16`$, but $`1 + 9 = 10`$.

The picture shows what's missing. The whole square is $`x + 3`$ wide and high:

```graph
alt: A large square cut into four parts: a square x by x, a square 3 by 3, and two rectangles x by 3. It isn't drawn to scale.
title: (x + 3)^2
size: equal
x: -1..9
y: -1..9
xstep: 100
ystep: 100
polygon (0, 0) (5, 0) (5, 5) (0, 5) "x^2"
polygon (5, 5) (8, 5) (8, 8) (5, 8) "9"
polygon (5, 0) (8, 0) (8, 5) (5, 5) "3x"
polygon (0, 5) (5, 5) (5, 8) (0, 8) "3x"
```

$`x^2`$ and 9 are only two of the four parts. How to get all of them quickly is a topic for the next unit. Until then, leave a power of a sum alone.

## The rules on one line each

| You see | Do this with the exponents |
|---|---|
| $`x^a \cdot x^b`$ | add |
| $`\frac{x^a}{x^b}`$ | subtract |
| $`(x^a)^b`$ | multiply |
| $`(x \cdot y)^a`$ | give it to every factor |
| $`(x + y)^a`$ | nothing, leave it |

## In the right order

The inside first, then the outside, then what stands next to it:

```math
\begin{aligned}
(2x^3)^2 \cdot 5x &= 4x^6 \cdot 5x \\
&= 20x^7
\end{aligned}
```

## Practice

Write each one as short as possible.

1. $`(x^4)^3`$
2. $`(5x)^2`$
3. $`(-2x)^3`$
4. $`(x^2 y^3)^5`$
5. $`(4x^3)^2`$
6. $`\left(\frac{x}{2}\right)^4`$
7. $`(3x^2)^3 \cdot x^4`$
8. $`\frac{(2x^4)^3}{4x^5}`$
9. $`(-x^2)^2`$
10. $`(x^3)^2 + (x^2)^3`$

:::solution Answers
1. $`x^{12}`$
2. $`25x^2`$
3. $`-8x^3`$. Three minus signs: one is left over.
4. $`x^{10} y^{15}`$
5. $`16x^6`$
6. $`\frac{x^4}{16}`$
7. $`27x^{10}`$, from $`27x^6 \cdot x^4`$.
8. $`2x^7`$, from $`\frac{8x^{12}}{4x^5}`$.
9. $`x^4`$. The minus sign is inside the parentheses, so it's squared too.
10. $`2x^6`$. Both are $`x^6`$.
:::

## Self-check

> [!CHECK]
> - When do you add exponents, and when do you multiply them?
> - What happens to the 5 in $`(5x)^3`$?
> - Which number shows quickly that $`(x + 3)^2`$ isn't $`x^2 + 9`$?

## Checkpoint

You have all the rules, and each one is only counting. Next: [AL32](/tracks/algebra/al32-zero-and-negative-exponents), where there's nothing left to count.
