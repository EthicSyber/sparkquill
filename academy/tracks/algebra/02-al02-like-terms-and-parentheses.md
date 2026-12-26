---
title: "AL2: Like terms and parentheses"
group: "Unit 1: Solving equations"
summary: Make an expression shorter without changing its value, by collecting like terms and multiplying out parentheses.
---
## What you'll learn

- what terms are, and which ones you can add
- how to multiply out parentheses, and a picture of why it works
- what a minus sign in front of parentheses does
- how to test whether two expressions are really the same

## Terms

A **term** is a piece of an expression between plus and minus signs. The sign in front belongs to the term. $`5x - 3 + 2x`$ has three terms: $`5x`$, $`-3`$ and $`2x`$.

**Like terms** have the same letter with the same power. You can add them the way you add things with a name: 5 apples and 2 apples are 7 apples.

```math
5x + 2x = 7x
```

5 apples and 3 pears are not 8 of anything, and in the same way these can't be made shorter:

- $`5x + 3`$: a term with $`x`$ and a plain number
- $`5x + 3y`$: different letters
- $`5x + 3x^2`$: different powers

> [!PITFALL]
> $`5x + 3`$ is not $`8x`$. Test it with $`x = 1`$, which gives 8 and 8, and then with $`x = 2`$, which gives 13 and 16. One number that fits proves nothing. One that doesn't fit proves they're different.

## Collect like terms

Put like terms next to each other, each with its own sign, then add:

```math
\begin{aligned}
4x - 7 + 3x + 2 - x &= 4x + 3x - x - 7 + 2 \\
&= 6x - 5
\end{aligned}
```

Remember that $`x`$ alone is $`1x`$, so $`4x + 3x - x`$ is $`(4 + 3 - 1)x`$.

## Multiply out parentheses

A rectangle is 3 high. Its width is made of two parts, $`x`$ and 2. How big is it?

```graph
alt: A rectangle 3 high and x + 2 wide, split into one part that is x wide and one part that is 2 wide.
x: 0..10
y: 0..5
slider w = 5 (1..7 step 1)
polygon (0, 0) (w, 0) (w, 3) (0, 3)
polygon (w, 0) (w + 2, 0) (w + 2, 3) (w, 3)
text (w/2, 1.5) "3 · x"
text (w + 1, 1.5) "3 · 2"
show "x" = w
show "3(x + 2)" = 3*(w + 2)
show "3x + 6" = 3*w + 6
```

As one piece, it's $`3(x + 2)`$. As two pieces, it's $`3x + 6`$. It's the same rectangle, so both are always equal:

```math
3(x + 2) = 3x + 6
```

The number outside multiplies **every** term inside. This is the **distributive property**, and it works with any number of terms and with negative ones:

```math
\begin{aligned}
-2(4x - 5) &= (-2) \cdot 4x + (-2) \cdot (-5) \\
&= -8x + 10
\end{aligned}
```

> [!PITFALL]
> The most common mistake in algebra is to multiply only the first term: $`3(x + 2)`$ is not $`3x + 2`$. The second one is missing a part of the rectangle.

## A minus sign in front

$`-(x - 4)`$ means $`(-1) \cdot (x - 4)`$, so **every** sign inside turns around:

```math
-(x - 4) = -x + 4
```

Now everything together:

```math
\begin{aligned}
5(2x - 1) - (3x - 8) &= 10x - 5 - 3x + 8 \\
&= 7x + 3
\end{aligned}
```

## Are they the same?

Two expressions are **equivalent** when they have the same value for every number. To check your work, put in a number that isn't 0 or 1, because those two hide many mistakes. For the example above with $`x = 2`$:

- before: $`5 \cdot (4 - 1) - (6 - 8) = 15 + 2 = 17`$
- after: $`7 \cdot 2 + 3 = 17`$

The [math tools](/math#5%282x-1%29-%283x-8%29%20=%207x+3) can check it for every number at once. Put an equals sign between the two: `5(2x-1)-(3x-8) = 7x+3`. The answer "all real numbers" means that they're always the same.

## Practice

Make each one as short as you can.

1. $`3x + 8x`$
2. $`9x - 4 - 2x + 10`$
3. $`y - 6y + 3`$
4. $`4(x + 5)`$
5. $`-3(2x - 7)`$
6. $`2(3x + 1) + 4x`$
7. $`8 - (x + 3)`$
8. $`6(x - 2) - 2(x - 5)`$

:::solution Answers
1. $`11x`$
2. $`7x + 6`$
3. $`-5y + 3`$, because $`y`$ is $`1y`$.
4. $`4x + 20`$
5. $`-6x + 21`$. Negative times negative is positive.
6. $`10x + 2`$
7. $`5 - x`$. Both signs in the parentheses turn around: $`8 - x - 3`$.
8. $`4x - 2`$. Multiplied out it's $`6x - 12 - 2x + 10`$.
:::

## Self-check

> [!CHECK]
> - Which of these are like terms: $`3x`$, $`3`$, $`-x`$, $`x^2`$?
> - Explain with a rectangle why $`3(x + 2) = 3x + 6`$.
> - Why is 0 a poor number for testing whether two expressions are the same?

## Checkpoint

You can tidy up any expression of this kind. Next: [AL3](/tracks/algebra/al03-keep-the-balance), where you solve your first equations.
