---
title: "DM82: Is it really a prime?"
group: "Unit 6: The math behind encryption"
summary: A better test than Fermat's: no composite number can fool it for long.
---
## What you'll learn

- which numbers fool the test from the little theorem
- how the Miller–Rabin test works
- how your computer finds a prime with 300 digits

## The cheats

In [DM78](/tracks/discrete-math/dm78-fermats-little-theorem), you turned the little theorem into a test: if $`a^{n-1} \not\equiv 1 \pmod n`$, then $`n`$ is composite. The number 341 passes it for $`a = 2`$, but not for $`a = 3`$.

And 561 is worse. $`561 = 3 \cdot 11 \cdot 17`$, but it passes for **every** $`a`$ that is coprime to it.

> *Why?* 3 − 1 = 2, 11 − 1 = 10 and 17 − 1 = 16 all divide 560. So by Fermat, $`a^{560} \equiv 1`$ for 3, for 11 and for 17. By the Chinese remainder theorem, it's 1 for 561, too. ∎

Such numbers are called **Carmichael numbers**. The next ones are 1105 and 1729, and there are infinitely many of them. So you need a better question.

## Look at the square roots

> [!NOTE]
> If $`p`$ is an odd prime, then $`x^2 \equiv 1 \pmod p`$ has only two solutions: $`1`$ and $`-1`$.

> *Why?* $`p`$ divides $`x^2 - 1 = (x - 1)(x + 1)`$. A prime that divides a product divides one of the factors, as in [DM70](/tracks/discrete-math/dm70-one-way-only). ∎

For a composite number, there can be more: $`4^2 = 16 \equiv 1 \pmod{15}`$, and 4 is neither 1 nor $`-1`$.

So don't jump to $`a^{n-1}`$. Go there in small steps, and look at what comes just before the 1.

## The Miller–Rabin test

*Is 561 prime?* Take the factors 2 out of 560: $`560 = 2^4 \cdot 35`$. Start with $`2^{35}`$, and square:

| Exponent | Rest for 561 |
|---|---|
| 35 | 263 |
| 70 | 166 |
| 140 | 67 |
| 280 | 1 |

There! $`67^2 \equiv 1`$, but 67 isn't 1 and not $`-1`$, which would be 560. A prime can't do that. So 561 is composite.

> [!NOTE]
> **Miller–Rabin:** write $`n - 1 = 2^s \cdot d`$ with an odd $`d`$. Take the row $`a^d, a^{2d}, a^{4d}, \ldots`$, with $`s`$ numbers. For a prime, it **starts with 1**, or **$`-1`$ is in it**. If neither is true, $`n`$ is composite.

*Try the prime 97 with $`a = 5`$:* $`96 = 2^5 \cdot 3`$. The row is $`5^3 \equiv 28`$, then 8, 64, 22, 96. And $`96 \equiv -1`$ ✓.

## How sure is it?

A composite number can pass by luck. For 221, that's $`13 \cdot 17`$, the number 174 is fooled: the row is 47, 220. But it can't happen often:

> [!NOTE]
> A composite number passes for **at most one quarter** of all choices of $`a`$.

So take 40 random numbers. A composite number passes all of them with a chance of at most $`\left(\frac{1}{4}\right)^{40} = \frac{1}{2^{80}}`$. It's far more likely that your computer makes a mistake because a particle from space hits it.

If the answer is "composite", it's **certain**. If it's "prime", it's "probably prime", with a chance of error as small as you like.

## Making a prime

By [DM72](/tracks/discrete-math/dm72-primes-without-end), about one in $`\ln(n)`$ numbers near $`n`$ is prime. For 300 digits, that's 1 in 691, or 1 in 345 if you only take odd numbers. So your computer picks a random odd number, tests it, and takes the next one. After a few hundred tries, it has its prime. That's done in well under a second.

> [!PITFALL]
> Don't always take the same $`a`$. Whoever knows it can build a composite number that passes. For 2 alone, the first one is 2047.

> [!TIP]
> `millerrabin(561, 2)` ([try it](/math#millerrabin%28561%2C%202%29)) writes down the row, and `fermattest(341, 3)` ([try it](/math#fermattest%28341%2C%203%29)) does the older test.

## Practice

Write $`n - 1 = 2^s \cdot d`$. What's $`d`$?

1. $`n = 41`$
2. $`n = 113`$
3. $`n = 65`$

Do the test with $`a = 2`$. Which rest does the row start with?

4. $`n = 13`$
5. $`n = 25`$

Think:

6. Which numbers from 1 to 7 solve $`x^2 \equiv 1 \pmod 8`$? How many are there?
7. In the row of a number above 30, a 25 comes right before a 1. Can the number be prime?
8. A test with one $`a`$ is wrong with a chance of at most $`\frac{1}{4}`$. How many tests do you need for at most $`\frac{1}{1000}`$?
9. Your test says "composite". Can the number still be prime?

:::solution Answers
1. $`5`$, because $`40 = 2^3 \cdot 5`$.
2. $`7`$, because $`112 = 2^4 \cdot 7`$.
3. $`1`$, because $`64 = 2^6`$.
4. $`8`$, because $`12 = 2^2 \cdot 3`$ and $`2^3 = 8`$. The next one is $`64 \equiv -1`$.
5. $`8`$, because $`24 = 2^3 \cdot 3`$. Then come 14 and 21, and never $`-1`$, so 25 is composite.
6. $`4`$: 1, 3, 5 and 7.
7. No. $`25^2 \equiv 1`$, but 25 is neither 1 nor $`-1`$.
8. $`5`$, because $`4^5 = 1024`$.
9. No. This answer is certain.
:::

## Self-check

> [!CHECK]
> - Why does 561 fool the test from the little theorem?
> - Which square roots of 1 does a prime have?
> - Why is "probably prime" good enough?

## Checkpoint

You can find huge primes now. On the clock of a prime, there's always a number that reaches all the others by its powers alone: [DM83](/tracks/discrete-math/dm83-one-number-makes-them-all).
