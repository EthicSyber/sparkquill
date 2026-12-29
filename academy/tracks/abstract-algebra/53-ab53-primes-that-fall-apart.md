---
title: "AB53: Primes that fall apart"
group: "Unit 4: Rings and polynomials"
summary: 5 is a prime number, but with i, it's (2 + i)(2 - i). Which primes fall apart, and which numbers are sums of two squares?
---
## What you'll learn

- which prime numbers stay prime with $`i`$
- how to factor a Gaussian integer
- which numbers are a sum of two squares

## Some do, some don't

In $`\mathbb{Z}[i]`$, more numbers can be divisors. So some old primes aren't prime any more:

| Prime | With $`i`$ | Rest after dividing by 4 |
|---|---|---|
| 2 | $`(1 + i)(1 - i)`$ | 2 |
| 3 | stays | 3 |
| 5 | $`(2 + i)(2 - i)`$ | 1 |
| 7 | stays | 3 |
| 11 | stays | 3 |
| 13 | $`(3 + 2i)(3 - 2i)`$ | 1 |
| 17 | $`(4 + i)(4 - i)`$ | 1 |

> [!NOTE]
> A prime number $`p`$ stays prime in $`\mathbb{Z}[i]`$ if it leaves the rest 3 after dividing by 4. If it leaves the rest 1, it's a product $`(a + bi)(a - bi)`$ of two different primes, and $`p = a^2 + b^2`$.

> **Why?** If $`p`$ falls apart, both factors have the norm $`p`$, because $`N(p) = p^2`$. So $`p = a^2 + b^2`$. But squares leave the rest 0 or 1 after dividing by 4, and two of them never make 3. So those primes stay.
>
> Now let $`p`$ leave the rest 1. By [DM83](/tracks/discrete-math/dm83-one-number-makes-them-all), $`U_p`$ is a clock with $`p - 1`$ members, and 4 divides $`p - 1`$. So some $`k`$ has the order 4. Then $`k^2`$ has the order 2, so $`k^2 = -1`$ on the clock $`Z_p`$. In other words: $`p`$ divides $`k^2 + 1 = (k + i)(k - i)`$. It divides neither of the two, because $`\frac{k}{p}`$ isn't whole. By the last lesson, a prime would have to divide one of them. So $`p`$ isn't a prime in $`\mathbb{Z}[i]`$. ∎

That's a theorem about whole numbers that Fermat knew: every prime with the rest 1 is a sum of two squares. The proof took a detour through $`i`$ and through a group.

## Factor a Gaussian integer

Take $`7 + 3i`$. Its norm is $`58 = 2 \cdot 29`$. So there are two prime factors, with the norms 2 and 29. The first one is $`1 + i`$, up to a unit. Divide: $`\frac{7 + 3i}{1 + i} = 5 - 2i`$, and $`25 + 4 = 29`$. Done:

```math
7 + 3i = (1 + i)(5 - 2i)
```

The primes of $`\mathbb{Z}[i]`$ are, up to units: $`1 + i`$, the primes with the rest 3, and the two halves of each prime with the rest 1.

## Two squares

Which numbers $`n`$ are $`a^2 + b^2`$? The ones that are a norm. Norms multiply, so look at the primes: 2 and the primes with the rest 1 are norms. A prime $`q`$ with the rest 3 has the norm $`q^2`$, so it only comes in pairs.

> [!NOTE]
> $`n`$ is a sum of two squares exactly if every prime with the rest 3 after dividing by 4 divides it an even number of times.

$`45 = 3^2 \cdot 5 = 6^2 + 3^2`$ works, and $`21 = 3 \cdot 7`$ doesn't. $`65 = 5 \cdot 13`$ even works in two ways, because you can mix the halves differently: $`65 = 8^2 + 1^2 = 7^2 + 4^2`$.

> [!PITFALL]
> $`21`$ leaves the rest 1 after dividing by 4, but it isn't a sum of two squares. The rule is about its primes, not about the number itself.

> [!TIP]
> `gaussfactor(7 + 3i)` ([try it](/math#gaussfactor%287%20%2B%203i%29)) gives prime factors. They can look different from yours, because of the units. `twosquares(65)` ([try it](/math#twosquares%2865%29)) lists all ways.

## Practice

Does this prime number stay prime in $`\mathbb{Z}[i]`$?

1. $`23`$
2. $`29`$

Is it a sum of two squares?

3. $`98`$
4. $`75`$
5. $`221`$

And now:

6. $`41 = a^2 + b^2`$. What's the larger one of $`a`$ and $`b`$?
7. How many prime factors does $`30`$ have in $`\mathbb{Z}[i]`$, with repetition and without units?
8. In how many ways is 25 a sum of two squares, if the order doesn't matter and 0 is allowed?
9. How many prime numbers below 30 are a sum of two squares?

:::solution Answers
1. Yes. $`23 = 5 \cdot 4 + 3`$.
2. No. $`29 = 25 + 4`$, so it's $`(5 + 2i)(5 - 2i)`$.
3. Yes. $`98 = 2 \cdot 7^2`$, and $`49 + 49 = 98`$.
4. No. $`75 = 3 \cdot 5^2`$, and 3 is there once.
5. Yes. $`221 = 13 \cdot 17`$, and $`14^2 + 5^2 = 221`$.
6. $`5`$. $`25 + 16 = 41`$.
7. $`5`$. 2 gives two, 3 stays, and 5 gives two.
8. $`2`$. $`25 + 0`$ and $`16 + 9`$.
9. $`5`$. 2, 5, 13, 17 and 29.
:::

## Self-check

> [!CHECK]
> - Why can't $`a^2 + b^2`$ leave the rest 3 after dividing by 4?
> - Where does the proof use a group?
> - How do you see from its primes whether a number is a sum of two squares?
