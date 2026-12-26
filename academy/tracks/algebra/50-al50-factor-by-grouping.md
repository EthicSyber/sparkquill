---
title: "AL50: Factor by grouping"
group: "Unit 6: Factoring"
summary: No factor for all, but one for each pair. With a little luck, the same parenthesis appears twice.
---
## What you'll learn

- how to factor four terms in pairs
- how to choose the pairs
- what to do about a minus sign in the middle

## Two and two

$`x^3 + 2x^2 + 5x + 10`$ has no common factor. But the first two terms have one, and the last two have another:

```math
\begin{aligned}
x^3 + 2x^2 + 5x + 10 &= x^2 (x + 2) + 5 (x + 2) \\
&= (x^2 + 5)(x + 2)
\end{aligned}
```

After the first line, $`x + 2`$ stands in both parts, so you can take it out like any common factor.

## Where it comes from

Multiply $`(a + b)(x + y)`$ out, and you get four terms:

```math
(a + b)(x + y) = ax + ay + bx + by
```

The first two still have the $`a`$, the last two the $`b`$. Grouping just walks back the same way. In the picture you put four rooms together into one:

```graph
alt: A rectangle cut into four pieces. The two at the bottom are labeled ax and ay, the two on top bx and by. It isn't drawn to scale.
title: ax + ay + bx + by
size: equal
x: -1..11
y: -1..8
xstep: 100
ystep: 100
polygon (0, 0) (6, 0) (6, 4) (0, 4) "ax"
polygon (6, 0) (10, 0) (10, 4) (6, 4) "ay"
polygon (0, 4) (6, 4) (6, 7) (0, 7) "bx"
polygon (6, 4) (10, 4) (10, 7) (6, 7) "by"
```

## Watch the sign in the middle

If the third term has a minus sign, take the minus sign out with it. Then the fourth term turns around:

```math
\begin{aligned}
x^3 - 4x^2 - 3x + 12 &= x^2 (x - 4) - 3 (x - 4) \\
&= (x^2 - 3)(x - 4)
\end{aligned}
```

> [!PITFALL]
> $`-3x + 12`$ is $`-3 (x - 4)`$, not $`-3 (x + 4)`$. Multiply back in your head: $`-3 \cdot (-4) = 12`$.

Sometimes a pair has nothing in common. Then take out a 1, so that you see the parenthesis:

```math
\begin{aligned}
2x^3 + 6x^2 + x + 3 &= 2x^2 (x + 3) + 1 (x + 3) \\
&= (2x^2 + 1)(x + 3)
\end{aligned}
```

## When the pairs don't fit

In $`xy + 6 + 2x + 3y`$ the first two terms share nothing. Put them in another order:

```math
\begin{aligned}
xy + 6 + 2x + 3y &= xy + 2x + 3y + 6 \\
&= x (y + 2) + 3 (y + 2) \\
&= (x + 3)(y + 2)
\end{aligned}
```

There are only three ways to make two pairs out of four terms. If none of them gives the same parenthesis twice, grouping doesn't work here.

> [!TIP]
> For $`ax^3 + bx^2 + cx + d`$ there's a quick test. Grouping works exactly when $`a \cdot d = b \cdot c`$. In the first example: $`1 \cdot 10 = 2 \cdot 5`$.

> [!NOTE]
> The end of a grouping isn't always the end of the work. $`(x^2 - 9)(x + 2)`$ can go on, because $`x^2 - 9`$ is a difference of squares.

## Practice

Factor.

1. $`x^3 + 3x^2 + 2x + 6`$
2. $`x^3 - x^2 + 7x - 7`$
3. $`2x^3 + x^2 + 10x + 5`$
4. $`x^3 + 5x^2 - 2x - 10`$
5. $`3x^3 - 6x^2 - x + 2`$
6. $`ax + 2a + bx + 2b`$
7. $`xy - 4x + 5y - 20`$
8. $`xy + 1 + x + y`$
9. $`x^2 + 3x + 4x + 12`$

:::solution Answers
1. $`(x^2 + 2)(x + 3)`$
2. $`(x^2 + 7)(x - 1)`$
3. $`(x^2 + 5)(2x + 1)`$
4. $`(x^2 - 2)(x + 5)`$
5. $`(3x^2 - 1)(x - 2)`$, from $`3x^2 (x - 2) - 1 (x - 2)`$.
6. $`(a + b)(x + 2)`$
7. $`(x + 5)(y - 4)`$
8. $`(x + 1)(y + 1)`$. Sort first: $`xy + x + y + 1`$.
9. $`(x + 3)(x + 4)`$. Remember this one, it leads to the next lesson.
:::

## Self-check

> [!CHECK]
> - What has to happen after the first step?
> - What's $`-5x + 15`$ with $`-5`$ taken out?
> - How can you tell quickly whether grouping will work?

## Checkpoint

In the last exercise somebody had already split $`7x`$ into $`3x + 4x`$ for you. How do you find these two numbers yourself? That's [AL51](/tracks/algebra/al51-factor-x2-bx-c).
