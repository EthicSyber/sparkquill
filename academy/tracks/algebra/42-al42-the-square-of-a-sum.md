---
title: "AL42: The square of a sum"
group: "Unit 5: Polynomials"
summary: At last: what (x + 3)^2 is. Two squares, and twice the product between them.
---
## What you'll learn

- what $`(a + b)^2`$ and $`(a - b)^2`$ are
- how to square 41 in your head
- how to recognize such a square

## The missing pieces

In [AL31](/tracks/algebra/al31-powers-of-powers) you saw that $`(x + 3)^2`$ isn't $`x^2 + 9`$. Now you can work out what it is:

```math
\begin{aligned}
(x + 3)^2 &= (x + 3)(x + 3) \\
&= x^2 + 3x + 3x + 9 \\
&= x^2 + 6x + 9
\end{aligned}
```

The $`6x`$ are the two rectangles at the sides of the square. With letters for both parts:

```graph
alt: A square with the side a + b, cut into a square a^2, a smaller square b^2 and two equal rectangles a times b. It isn't drawn to scale.
title: (a + b)^2
size: equal
x: -1..9
y: -1..9
xstep: 100
ystep: 100
polygon (0, 0) (5, 0) (5, 5) (0, 5) "a^2"
polygon (5, 5) (8, 5) (8, 8) (5, 8) "b^2"
polygon (5, 0) (8, 0) (8, 5) (5, 5) "ab"
polygon (0, 5) (5, 5) (5, 8) (0, 8) "ab"
```

```math
(a + b)^2 = a^2 + 2ab + b^2
```

In words: **square the first, square the second, and add twice their product.**

## With a minus sign

A difference is a sum with a negative number. $`-b`$ squared is $`b^2`$, so only the middle changes:

```math
(a - b)^2 = a^2 - 2ab + b^2
```

```math
\begin{aligned}
(2x - 5)^2 &= (2x)^2 - 2 \cdot 2x \cdot 5 + 5^2 \\
&= 4x^2 - 20x + 25
\end{aligned}
```

$`a`$ is all of $`2x`$, so the 2 is squared too.

> [!PITFALL]
> The last sign is always plus. $`(x - 4)^2`$ is $`x^2 - 8x + 16`$, and $`x^2 - 8x - 16`$ can't be right: a square is never negative, but for $`x = 4`$ this would be $`-32`$.

## Squares in your head

41 is $`40 + 1`$, and 39 is $`40 - 1`$:

- $`41^2 = 1600 + 80 + 1 = 1681`$
- $`39^2 = 1600 - 80 + 1 = 1521`$

You see something else there. Next to a large number, the square of a small one hardly counts. $`1.01^2`$ is 1.0201, about 1.02. That's why two raises of 1% make almost exactly 2%, and still a bit more.

## Recognize one

Read the rule backward. Is $`x^2 + 10x + 25`$ a square?

1. The first and the last term are squares: of $`x`$ and of 5.
2. Twice their product is $`2 \cdot x \cdot 5 = 10x`$, and that's the middle.

So it's $`(x + 5)^2`$. But $`x^2 + 8x + 25`$ isn't one, because the middle would have to be $`10x`$.

What do you have to add to $`x^2 + 12x`$ to get a square? Half of 12 is 6, so $`6^2 = 36`$: $`x^2 + 12x + 36 = (x + 6)^2`$. Remember that trick. It will solve every quadratic equation there is.

> [!TIP]
> If you forget the rule, write the square as a product and multiply out. It's one line more, and it can't go wrong.

## In a longer calculation

First the square, in parentheses, then what stands in front of it:

```math
\begin{aligned}
x^2 - (x - 3)^2 &= x^2 - (x^2 - 6x + 9) \\
&= x^2 - x^2 + 6x - 9 \\
&= 6x - 9
\end{aligned}
```

## Practice

Multiply out 1 to 8, and solve 9 and 10.

1. $`(x + 6)^2`$
2. $`(x - 7)^2`$
3. $`(3x + 1)^2`$
4. $`(5 - 2x)^2`$
5. $`\left(x + \frac{1}{2}\right)^2`$
6. $`(x - 2y)^2`$
7. $`3(x + 2)^2`$
8. $`(x + 4)^2 - (x - 4)^2`$
9. $`(x + 3)^2 = x^2 + 15`$
10. $`(x - 1)^2 = (x + 5)^2`$

:::solution Answers
1. $`x^2 + 12x + 36`$
2. $`x^2 - 14x + 49`$
3. $`9x^2 + 6x + 1`$
4. $`4x^2 - 20x + 25`$. The same as $`(2x - 5)^2`$.
5. $`x^2 + x + \frac{1}{4}`$
6. $`x^2 - 4xy + 4y^2`$
7. $`3x^2 + 12x + 12`$. The square comes first, then the 3.
8. $`16x`$. Only the middle terms are left.
9. $`x = 1`$, from $`6x + 9 = 15`$.
10. $`x = -2`$, from $`-2x + 1 = 10x + 25`$.
:::

## Self-check

> [!CHECK]
> - What's the middle term of $`(x + 9)^2`$?
> - Why are $`(5 - 2x)^2`$ and $`(2x - 5)^2`$ the same?
> - Which number makes $`x^2 + 20x`$ a square?

## Checkpoint

A square has a middle term. In [AL43](/tracks/algebra/al43-sum-times-difference) the middle term disappears.
