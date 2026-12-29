---
title: "AB49: Nothing from something"
group: "Unit 4: Rings and polynomials"
summary: On a clock with 12 numbers, 3 times 4 is 0. Such numbers break rules that you've trusted for years.
---
## What you'll learn

- what zero divisors are
- when you may cancel
- which numbers are their own square

## Two numbers that make 0

> [!NOTE]
> $`a \ne 0`$ is a **zero divisor** if there's a $`b \ne 0`$ with $`ab = 0`$.

On $`Z_{12}`$, that's true for 2, 3, 4, 6, 8, 9 and 10. For example, $`8 \cdot 3 = 24`$, and that's 0. All of them share a factor with 12.

> **Why?** If $`a`$ and $`n`$ share the factor $`d > 1`$, then $`a \cdot \frac{n}{d} = \frac{a}{d} \cdot n`$ is 0 on the clock, and $`\frac{n}{d}`$ isn't 0. If they share no factor, $`n`$ divides $`ab`$ only if it divides $`b`$. ∎

A commutative ring without zero divisors is called an **integral domain**, if 1 isn't 0. The whole numbers are one, and so are the fractions and $`\mathbb{Z}[x]`$. A clock $`Z_n`$ is one exactly if $`n`$ is a prime number.

## Two old rules

**Cancel.** From $`3x = 3y`$, you conclude $`x = y`$. On $`Z_{12}`$, that's wrong: $`3 \cdot 1 = 3 \cdot 5`$. In truth, $`3(x - y) = 0`$, and that's true for $`x - y = 4`$, too.

> [!NOTE]
> You may cancel $`a \ne 0`$ in $`ax = ay`$ if $`a`$ isn't a zero divisor.

**Set each factor to zero.** $`x^2 - 5x + 6 = (x - 2)(x - 3) = 0`$ has the zeros 2 and 3. On $`Z_{12}`$, try all twelve numbers:

| $`x`$ | 2 | 3 | 6 | 11 |
|---|---|---|---|---|
| $`(x - 2)(x - 3)`$ | $`0 \cdot 1`$ | $`1 \cdot 0`$ | $`4 \cdot 3`$ | $`9 \cdot 8`$ |

All four are 0. A quadratic equation with four solutions!

## Some special numbers

On $`Z_{12}`$, $`4 \cdot 4 = 16`$, and that's 4 again. A number with $`a^2 = a`$ is called **idempotent**. 0 and 1 always are. If there's another one, then $`a(a - 1) = 0`$, and $`a`$ is a zero divisor.

And $`6 \cdot 6 = 36`$ is 0. A number with a power that's 0 is called **nilpotent**. On $`Z_8`$, 2, 4 and 6 are, because $`2^3 = 8`$.

If you know what $`n`$ is made of, you can see both:

- $`Z_n`$ has a nilpotent number besides 0 if some prime divides $`n`$ twice.
- With $`k`$ different primes in $`n`$, there are $`2^k`$ idempotent numbers. [AB62](/tracks/abstract-algebra/ab62-split-a-ring) shows why.

> [!PITFALL]
> 0 itself isn't called a zero divisor here. Some books see that differently.

> [!TIP]
> `zerodivisors(Z_12)` ([try it](/math#zerodivisors%28Z_12%29)) gives each one with a partner, and `zerosmod(x^2 - 5x + 6, Z_12)` ([try it](/math#zerosmod%28x%5E2%20-%205x%20%2B%206%2C%20Z_12%29)) finds the four zeros.

## Practice

1. How many zero divisors does $`Z_{10}`$ have?
2. How many does $`Z_{11}`$ have?
3. On $`Z_{15}`$, what's the smallest number above 0 that makes 0 with 6?
4. How many solutions does $`4x = 0`$ have on $`Z_{12}`$?
5. How many solutions does $`x^2 = 1`$ have on $`Z_8`$?
6. On $`Z_{10}`$, two numbers above 1 are their own square. One is 5. What's the other one?
7. How many nilpotent numbers does $`Z_{27}`$ have, with 0?
8. Is $`Z_{91}`$ an integral domain?
9. How many idempotent numbers does $`Z_{210}`$ have?

:::solution Answers
1. $`5`$. 2, 4, 5, 6 and 8.
2. $`0`$. 11 is a prime number.
3. $`5`$. $`6 \cdot 5 = 30`$.
4. $`4`$. 0, 3, 6 and 9.
5. $`4`$. 1, 3, 5 and 7.
6. $`6`$. $`36`$ ends with a 6.
7. $`9`$. All multiples of 3: $`3^3 = 27`$.
8. No. $`7 \cdot 13 = 91`$.
9. $`16`$. $`210 = 2 \cdot 3 \cdot 5 \cdot 7`$, and $`2^4 = 16`$.
:::

## Self-check

> [!CHECK]
> - Which numbers of a clock are zero divisors?
> - When may you cancel?
> - Why can a quadratic equation have four solutions?
