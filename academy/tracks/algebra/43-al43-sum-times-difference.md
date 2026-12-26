---
title: "AL43: A sum times a difference"
group: "Unit 5: Polynomials"
summary: Change one sign, and the middle cancels out. What's left is a square minus a square.
---
## What you'll learn

- why $`(a + b)(a - b)`$ has only two terms
- how to multiply 38 by 42 in your head
- how to tell the shortcuts apart

## The middle disappears

```math
\begin{aligned}
(x + 5)(x - 5) &= x^2 - 5x + 5x - 25 \\
&= x^2 - 25
\end{aligned}
```

The two middle products are the same, once with a minus sign and once without. It always happens when the sums differ in only one sign:

```math
(a + b)(a - b) = a^2 - b^2
```

**The square of the first minus the square of the second.** The order of the parentheses doesn't matter. What counts is which term changes its sign: that's the $`b`$.

```math
\begin{aligned}
(3x - 4)(3x + 4) &= (3x)^2 - 4^2 \\
&= 9x^2 - 16
\end{aligned}
```

## Cut and move

You can see it with paper. Cut a small square $`b^2`$ out of the corner of a large square $`a^2`$. What's left has the area $`a^2 - b^2`$. Now cut off the strip on the right and put it on top:

```graph
alt: Two shapes next to each other. On the left a square with the side a, and a small square with the side b is missing at the top right. A line cuts it into a wide piece and a narrow strip. On the right the same two pieces make a rectangle that is a - b wide and a + b high. It isn't drawn to scale.
title: a^2 - b^2 = (a + b)(a - b)
size: equal
x: -1..12
y: -1..9
xstep: 100
ystep: 100
polygon (0, 0) (4, 0) (4, 6) (0, 6) "1"
polygon (4, 0) (6, 0) (6, 4) (4, 4) "2"
polygon (7.5, 0) (11.5, 0) (11.5, 6) (7.5, 6) "1"
polygon (7.5, 6) (11.5, 6) (11.5, 8) (7.5, 8) "2"
```

The strip is $`b`$ wide and $`a - b`$ high. On its side it fits exactly on the first piece, which is $`a - b`$ wide. Together they are $`a + b`$ high.

## Products in your head

38 and 42 are both 2 away from 40:

```math
\begin{aligned}
38 \cdot 42 &= (40 - 2)(40 + 2) \\
&= 1600 - 4 \\
&= 1596
\end{aligned}
```

It also works backward. $`51^2 - 49^2`$ looks like work, but it's $`(51 + 49)(51 - 49) = 100 \cdot 2 = 200`$.

## Out from below the line

In [AL35](/tracks/algebra/al35-simplify-roots) you got a single root out of a denominator. With a sum down there, this rule helps, because it turns roots into squares:

```math
\begin{aligned}
\frac{2}{\sqrt{5} - 1} &= \frac{2(\sqrt{5} + 1)}{(\sqrt{5} - 1)(\sqrt{5} + 1)} \\
&= \frac{2(\sqrt{5} + 1)}{5 - 1} \\
&= \frac{\sqrt{5} + 1}{2}
\end{aligned}
```

## Which shortcut is it?

| You see | Middle term | Result |
|---|---|---|
| $`(x + 3)(x + 3)`$ | $`+6x`$ | $`x^2 + 6x + 9`$ |
| $`(x - 3)(x - 3)`$ | $`-6x`$ | $`x^2 - 6x + 9`$ |
| $`(x + 3)(x - 3)`$ | none | $`x^2 - 9`$ |
| $`(x + 3)(x - 2)`$ | $`+x`$ | $`x^2 + x - 6`$, no shortcut |

> [!PITFALL]
> $`(x - 3)^2`$ and $`x^2 - 3^2`$ are different things. The first is a square and has three terms, the second is a difference of squares and has two.

> [!NOTE]
> There's no such rule for $`a^2 + b^2`$. A sum of two squares can't be written as a product like this with real numbers.

## Practice

Multiply out 1 to 7, and work out 8 to 10 in your head.

1. $`(x + 8)(x - 8)`$
2. $`(2x - 1)(2x + 1)`$
3. $`(6 + x)(6 - x)`$
4. $`(x + 3y)(x - 3y)`$
5. $`(x^2 - 5)(x^2 + 5)`$
6. $`(\sqrt{x} + 2)(\sqrt{x} - 2)`$
7. $`(x - 1)(x + 1)(x^2 + 1)`$
8. $`19 \cdot 21`$
9. $`97 \cdot 103`$
10. $`26^2 - 24^2`$

:::solution Answers
1. $`x^2 - 64`$
2. $`4x^2 - 1`$
3. $`36 - x^2`$. Here the $`x`$ changes its sign.
4. $`x^2 - 9y^2`$
5. $`x^4 - 25`$
6. $`x - 4`$
7. $`x^4 - 1`$. Use the rule twice.
8. $`399`$, from $`400 - 1`$.
9. $`9991`$, from $`10000 - 9`$.
10. $`100`$, from $`50 \cdot 2`$.
:::

## Self-check

> [!CHECK]
> - Why does the middle cancel out?
> - What do you multiply $`x + 11`$ by to get $`x^2 - 121`$?
> - What's the difference between $`(x - 4)^2`$ and $`x^2 - 16`$?

## Checkpoint

Those were the shortcuts for two times two terms. In [AL44](/tracks/algebra/al44-longer-products) the sums get longer.
