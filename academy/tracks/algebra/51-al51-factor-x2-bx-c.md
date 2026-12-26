---
title: "AL51: Factor x² + bx + c"
group: "Unit 6: Factoring"
summary: Two numbers with the right product and the right sum. A short list always finds them.
---
## What you'll learn

- which two numbers you're looking for
- how to find them without guessing around
- what the signs tell you beforehand

## A sum and a product

In [AL41](/tracks/algebra/al41-multiply-two-binomials) you saw what happens when you multiply:

```math
(x + r)(x + s) = x^2 + (r + s) x + r \cdot s
```

So to factor $`x^2 + 7x + 12`$, you need two numbers with the **product 12** and the **sum 7**.

Start with the product, because there are only a few ways to make it:

| Product 12 | Sum |
|---|---|
| $`1 \cdot 12`$ | 13 |
| $`2 \cdot 6`$ | 8 |
| $`3 \cdot 4`$ | **7** |

It's 3 and 4, so $`x^2 + 7x + 12 = (x + 3)(x + 4)`$.

If you started with the sum, you'd never finish: 1 and 6, 0 and 7, -1 and 8, and so on without end.

## The signs tell you a lot

| Product | Sum | The two numbers |
|---|---|---|
| plus | plus | both positive |
| plus | minus | both negative |
| minus | plus | different signs, the larger one is positive |
| minus | minus | different signs, the larger one is negative |

**Product plus, sum minus:** $`x^2 - 9x + 20`$. Both are negative, so look among -1 and -20, -2 and -10, -4 and -5. The last pair has the sum -9:

```math
x^2 - 9x + 20 = (x - 4)(x - 5)
```

**Product minus:** $`x^2 + 3x - 10`$. The signs differ, so the sum is really a **difference**. Which factors of 10 are 3 apart? 5 and 2. The larger one is positive:

```math
x^2 + 3x - 10 = (x + 5)(x - 2)
```

> [!PITFALL]
> $`x^2 - 5x - 6`$ isn't $`(x - 2)(x - 3)`$. That has the product $`+6`$. With a minus sign at the end, the signs differ: $`(x - 6)(x + 1)`$.

## A sorted list for large numbers

What about $`x^2 - 4x - 96`$? Go through the factors of 96 in order, and write down how far apart they are:

| Factors of 96 | Difference |
|---|---|
| 1, 96 | 95 |
| 2, 48 | 46 |
| 3, 32 | 29 |
| 4, 24 | 20 |
| 6, 16 | 10 |
| 8, 12 | **4** |

The larger one is negative: $`(x + 8)(x - 12)`$. The difference gets smaller from line to line, so you know when you can stop.

## When there's no such pair

$`x^2 + 5x + 3`$: the only ways to make 3 are $`1 \cdot 3`$ and $`(-1) \cdot (-3)`$, with the sums 4 and -4. No pair fits, so it can't be factored with whole numbers. That's a result too, and the list has proved it.

That doesn't mean there are no zeros. They just aren't whole numbers. The next unit has a formula for them.

## With two letters, or something in front

If the last term has a $`y^2`$, both numbers get a $`y`$:

```math
x^2 + 8xy + 15y^2 = (x + 3y)(x + 5y)
```

And if all terms share a factor, take it out **first**:

```math
\begin{aligned}
3x^2 - 3x - 60 &= 3 (x^2 - x - 20) \\
&= 3 (x + 4)(x - 5)
\end{aligned}
```

> [!TIP]
> Check only the middle: outer product plus inner product. In $`(x + 4)(x - 5)`$ that's $`-5x + 4x = -x`$.

## Practice

Factor.

1. $`x^2 + 8x + 15`$
2. $`x^2 - 7x + 10`$
3. $`x^2 + 4x - 21`$
4. $`x^2 - x - 30`$
5. $`x^2 - 13x + 36`$
6. $`x^2 + 11x - 42`$
7. $`x^2 - 5xy + 6y^2`$
8. $`2x^2 + 14x + 24`$
9. $`-x^2 + 6x + 16`$
10. Can $`x^2 + 6x + 4`$ be factored with whole numbers?

:::solution Answers
1. $`(x + 3)(x + 5)`$
2. $`(x - 2)(x - 5)`$
3. $`(x + 7)(x - 3)`$
4. $`(x + 5)(x - 6)`$
5. $`(x - 4)(x - 9)`$
6. $`(x + 14)(x - 3)`$
7. $`(x - 2y)(x - 3y)`$
8. $`2(x + 3)(x + 4)`$. Take out the 2 first.
9. $`-(x - 8)(x + 2)`$, from $`-(x^2 - 6x - 16)`$.
10. No. The product 4 only allows the sums 5 and 4, and their negatives.
:::

## Self-check

> [!CHECK]
> - Why do you start with the product, and not with the sum?
> - Which signs do the two numbers have for $`x^2 - 8x + 12`$?
> - What do you do first with $`5x^2 - 20x + 15`$?

## Checkpoint

This works as long as $`x^2`$ stands alone. With a number in front there's one more step: [AL52](/tracks/algebra/al52-factor-with-a-leading-number).
