---
title: "AB54: Polynomials on a clock"
group: "Unit 4: Rings and polynomials"
summary: Take a polynomial, but let its numbers come from a clock. Suddenly, (x + 1) to the fifth is x to the fifth plus 1.
---
## What you'll learn

- how to calculate with polynomials over a clock
- why a famous mistake is sometimes right
- why a polynomial is more than its values

## A ring made from a ring

If $`R`$ is a commutative ring, the polynomials with numbers from $`R`$ are a ring again. It's called $`R[x]`$. You know $`\mathbb{Z}[x]`$ and $`\mathbb{Q}[x]`$ from school. Now take a clock.

On $`Z_5`$, add and multiply as always, and keep only the rests:

```math
(2x + 3)(4x + 1) = 8x^2 + 14x + 3 = 3x^2 + 4x + 3
```

The powers of $`x`$ aren't on the clock. $`x^5`$ doesn't become $`x^0`$. Only the numbers in front are.

## The dream

Everyone has written $`(x + y)^2 = x^2 + y^2`$ once. On $`Z_2`$, it's true, because the $`2xy`$ in the middle is 0.

> [!NOTE]
> If $`p`$ is a prime number, then $`(x + y)^p = x^p + y^p`$ over $`Z_p`$.

> **Why?** The numbers in between are $`\binom{p}{k} = \frac{p!}{k!(p - k)!}`$ with $`0 < k < p`$. $`p`$ divides the top, but not the bottom, because all factors there are smaller than $`p`$. So $`p`$ divides them, and they're 0. ∎

For example, $`(x + 1)^5 = x^5 + 1`$ over $`Z_5`$. For $`p = 4`$, it's wrong: 4 isn't a prime, and $`\binom{4}{2} = 6`$ leaves 2.

## Degrees

If you multiply, the degrees add up. But only if the first numbers don't make 0. Over $`Z_4`$:

```math
(2x + 1)(2x + 1) = 4x^2 + 4x + 1 = 1
```

So $`2x + 1`$ is even a unit there! Over a field, such things don't happen.

> [!NOTE]
> If $`R`$ is an integral domain, then $`R[x]`$ is one, too, and degrees add up when you multiply.

## More than its values

On $`Z_5`$, put all numbers into $`x^5 - x`$:

| $`x`$ | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| $`x^5`$ | 0 | 1 | 32 | 243 | 1024 |
| on the clock | 0 | 1 | 2 | 3 | 4 |

So $`x^5 - x`$ is always 0. That's Fermat's little theorem from [AB22](/tracks/abstract-algebra/ab22-every-member-fits-in). But the polynomial isn't 0. It has the degree 5.

> [!PITFALL]
> Over a finite ring, two different polynomials can have the same values everywhere. A polynomial is the list of its numbers, and not its graph.

There are only $`5^5 = 3125`$ functions from $`Z_5`$ to $`Z_5`$, but infinitely many polynomials. So some have to share a function.

> [!TIP]
> `polymod((2x + 3)(4x + 1), Z_5)` ([try it](/math#polymod%28%282x%20%2B%203%29%284x%20%2B%201%29%2C%20Z_5%29)) multiplies out over a clock.

## Practice

Multiply out over the clock, with numbers from 0 to $`n - 1`$.

1. $`(x + 3)(x + 5)`$ over $`Z_7`$
2. $`(x + 1)^2`$ over $`Z_2`$
3. $`(x + 2)^3`$ over $`Z_3`$
4. $`(3x + 1)(2x + 1)`$ over $`Z_6`$

And now:

5. What's the degree of $`(3x^2 + 1)(5x^3 + x)`$ over $`Z_{15}`$?
6. How many polynomials with a degree below 3 are there over $`Z_2`$, with 0?
7. What's the value of $`x^{100} + 1`$ at $`x = 2`$ on $`Z_3`$?
8. Is $`(x + y)^6 = x^6 + y^6`$ over $`Z_6`$?
9. How many units does $`Z_7[x]`$ have?

:::solution Answers
1. $`x^2 + x + 1`$. $`x^2 + 8x + 15`$, and 8 and 15 both leave 1.
2. $`x^2 + 1`$. $`2x`$ is 0.
3. $`x^3 + 2`$. $`x^3 + 2^3`$, and 8 leaves 2.
4. $`5x + 1`$. $`6x^2 + 5x + 1`$, and 6 is 0.
5. $`3`$. $`15x^5`$ is 0. The next one is $`3x^3 + 5x^3 = 8x^3`$.
6. $`8`$. Three numbers with 2 choices each.
7. $`2`$. $`2^{100} = (-1)^{100} = 1`$, and $`1 + 1 = 2`$.
8. No. $`\binom{6}{2} = 15`$ leaves 3.
9. $`6`$. The numbers 1 to 6. Over a field, no other polynomial has a partner.
:::

## Self-check

> [!CHECK]
> - What's on the clock in $`Z_5[x]`$, and what isn't?
> - Why is $`(x + y)^p = x^p + y^p`$ over $`Z_p`$?
> - How can two different polynomials have the same values?
