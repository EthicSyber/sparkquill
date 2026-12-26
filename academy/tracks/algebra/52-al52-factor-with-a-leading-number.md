---
title: "AL52: Factor ax² + bx + c"
group: "Unit 6: Factoring"
summary: A number in front of the square changes the product you're looking for. After that it's grouping.
---
## What you'll learn

- how to factor when $`x^2`$ has a number in front
- why the product is now $`a \cdot c`$
- how to check quickly with the first and last numbers

## First look for a common factor

$`3x^2 + 9x - 12`$ is easy, because the 3 can be taken out: $`3 (x + 4)(x - 1)`$. Only if that doesn't work do you need this lesson.

## Split the middle

Factor $`6x^2 + 7x - 3`$. Now look for two numbers with the sum 7 and the product **of the first and the last number**: $`6 \cdot (-3) = -18`$.

Factors of 18 that are 7 apart: 9 and 2. The larger one is positive, so 9 and -2. Use them to split $`7x`$, and group:

```math
\begin{aligned}
6x^2 + 7x - 3 &= 6x^2 + 9x - 2x - 3 \\
&= 3x (2x + 3) - 1 (2x + 3) \\
&= (3x - 1)(2x + 3)
\end{aligned}
```

The order of the two doesn't matter. With $`-2x + 9x`$ you get $`2x (3x - 1) + 3 (3x - 1)`$, and that's the same result.

## Why a times c?

Multiply out with letters, and look at the middle:

```math
(px + r)(qx + s) = pq x^2 + (ps + qr) x + rs
```

The middle is made of two numbers, $`p s`$ and $`q r`$. Their product is $`p \cdot s \cdot q \cdot r`$. That's $`pq`$ times $`rs`$, so the first number times the last one. That's all there is to it.

In the last lesson, the first number was 1. So the rule there was the same one.

## Another example, with minus signs

$`4x^2 - 12x + 5`$: the product is 20, the sum is -12. Both are negative: -10 and -2.

```math
\begin{aligned}
4x^2 - 12x + 5 &= 4x^2 - 10x - 2x + 5 \\
&= 2x (2x - 5) - 1 (2x - 5) \\
&= (2x - 1)(2x - 5)
\end{aligned}
```

> [!PITFALL]
> If the two parentheses aren't the same after grouping, don't go on. Look at the signs of the second pair, that's where the mistake usually is.

## Or try it out

With small numbers you can also guess. For $`2x^2 + 7x + 3`$, the first terms have to be $`2x`$ and $`x`$, and the last ones 1 and 3. That leaves two ways:

- $`(2x + 3)(x + 1)`$ has the middle $`2x + 3x = 5x`$. No.
- $`(2x + 1)(x + 3)`$ has the middle $`6x + x = 7x`$. Yes.

> [!TIP]
> If the polynomial has no common factor, no parenthesis can have one either. So for $`6x^2 + 7x - 3`$ you never need to try $`3x + 3`$ or $`6x - 3`$.

## If no numbers fit

$`2x^2 + 3x + 5`$: the product is 10, the sum is 3. 1 and 10 give 11, 2 and 5 give 7, and negative ones are out. No pair, so it can't be factored with whole numbers. Fractions wouldn't help either. If it can be done with fractions, it can be done with whole numbers.

## Practice

Factor.

1. $`2x^2 + 7x + 3`$
2. $`3x^2 + 10x + 8`$
3. $`2x^2 - 9x + 10`$
4. $`5x^2 + 9x - 2`$
5. $`6x^2 - x - 2`$
6. $`4x^2 + 4x - 15`$
7. $`9x^2 - 9x + 2`$
8. $`6x^2 + 26x - 20`$
9. $`2x^2 + 5xy - 3y^2`$
10. $`-2x^2 + x + 6`$

:::solution Answers
1. $`(2x + 1)(x + 3)`$
2. $`(3x + 4)(x + 2)`$. Product 24, sum 10: 6 and 4.
3. $`(2x - 5)(x - 2)`$. Product 20, sum -9: -4 and -5.
4. $`(5x - 1)(x + 2)`$. Product -10, sum 9: 10 and -1.
5. $`(3x - 2)(2x + 1)`$. Product -12, sum -1: -4 and 3.
6. $`(2x + 5)(2x - 3)`$. Product -60, sum 4: 10 and -6.
7. $`(3x - 1)(3x - 2)`$
8. $`2(3x - 2)(x + 5)`$. Take out the 2 first.
9. $`(2x - y)(x + 3y)`$
10. $`-(2x + 3)(x - 2)`$, from $`-(2x^2 - x - 6)`$.
:::

## Self-check

> [!CHECK]
> - Which product do you look for with $`3x^2 + 2x - 8`$?
> - What do you do with the two numbers when you have them?
> - Why is $`(2x + 4)(3x - 1)`$ never a finished answer?

## Checkpoint

You can factor any quadratic that can be factored at all. For some of them there's a shortcut, and you already know it from the other direction: [AL53](/tracks/algebra/al53-special-forms).
