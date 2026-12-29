---
title: "AB62: Split a ring"
group: "Unit 4: Rings and polynomials"
summary: Two small clocks show the same time as one large clock. This time, they multiply, too, and the trick also works for polynomials.
---
## What you'll learn

- when a ring splits into two smaller ones
- where the strange numbers with $`a^2 = a`$ come from
- why there's always one polynomial through given points

## Two clocks, one number

In [DM76](/tracks/discrete-math/dm76-two-clocks-at-once), you found a number from its rests on two clocks. In [AB14](/tracks/abstract-algebra/ab14-clocks-side-by-side), $`Z_{15}`$ and $`Z_3 \times Z_5`$ were the same group. They're even the same ring:

```math
x \quad \to \quad (x \bmod 3, \; x \bmod 5)
```

This map keeps plus and times. For example, $`7`$ goes to $`(1, 2)`$ and $`8`$ to $`(2, 3)`$. The product $`56`$ leaves 11 on the large clock, and that's $`(2, 1)`$. And $`(1 \cdot 2, 2 \cdot 3) = (2, 1)`$.

> [!NOTE]
> **Chinese remainder theorem:** if $`m`$ and $`n`$ share no factor, $`Z_{mn}`$ and $`Z_m \times Z_n`$ are the same ring.

> **Why?** The map is a homomorphism. Its kernel is 0: if $`m`$ and $`n`$ both divide $`x`$ and share no factor, $`mn`$ divides $`x`$. So no two numbers go to the same pair. There are $`mn`$ numbers and $`mn`$ pairs, so every pair gets hit. ∎

## What it explains

**Units.** A pair is a unit exactly if both parts are. So $`\varphi(mn) = \varphi(m) \cdot \varphi(n)`$.

**Zero divisors.** $`(1, 0) \cdot (0, 1) = (0, 0)`$. A product of two rings always has some.

**Numbers with $`a^2 = a`$.** In a pair, each part is 0 or 1. So $`Z_{15}`$ has four: $`(0, 0)`$, $`(1, 1)`$, $`(1, 0)`$ and $`(0, 1)`$. These are 0, 1, 10 and 6. With $`k`$ different primes, there are $`2^k`$. That's what [AB49](/tracks/abstract-algebra/ab49-nothing-from-something) promised.

**Building blocks.** 10 is $`(1, 0)`$ and 6 is $`(0, 1)`$. So the number with the rests $`a`$ and $`b`$ is $`10a + 6b`$. For the rests 2 and 4: $`20 + 24 = 44`$, and that's 14. Check: $`14 = 4 \cdot 3 + 2 = 2 \cdot 5 + 4`$.

A computer uses it, too: instead of one calculation with huge numbers, it does many small ones, and puts the result together at the end.

## The same for polynomials

The proof only needs that the two share no factor. So for polynomials $`f`$ and $`g`$ over a field $`K`$ without a common factor, $`K[x]/(fg)`$ is the same ring as $`K[x]/(f) \times K[x]/(g)`$.

Take $`x - 1`$ and $`x - 2`$. The rest after dividing by $`x - a`$ is the value at $`a`$. So the theorem says: for any two values, there's exactly one polynomial of degree 1 or less with $`p(1) = c`$ and $`p(2) = d`$. That's a line through two points!

> [!NOTE]
> For $`n`$ different places in a field and any $`n`$ values, there's exactly one polynomial with a degree below $`n`$ that has these values.

You've seen that in [NM33](/tracks/numerical-methods/nm33-everyone-gets-a-turn), where it filled the gaps in a table. The Chinese remainder theorem and the curve through given points are one theorem.

> [!PITFALL]
> $`m`$ and $`n`$ mustn't share a factor. $`Z_4`$ isn't $`Z_2 \times Z_2`$, and $`Z_{12}`$ is $`Z_4 \times Z_3`$, but not $`Z_2 \times Z_6`$.

> [!TIP]
> `idempotents(Z_30)` ([try it](/math#idempotents%28Z_30%29)) shows the numbers with $`a^2 = a`$ on each small clock, and `crt([2, 4], [3, 5])` ([try it](/math#crt%28%5B2%2C%204%5D%2C%20%5B3%2C%205%5D%29)) puts rests together.

## Practice

1. Which number from 0 to 14 belongs to $`(2, 0)`$ in $`Z_3 \times Z_5`$?
2. Which number from 0 to 34 has the rest 3 on $`Z_5`$ and 1 on $`Z_7`$?
3. $`17`$ is a member of $`Z_{35}`$. What's its rest on $`Z_7`$?
4. How many solutions does $`x^2 = 1`$ have on $`Z_{105}`$?
5. How many solutions does $`x^2 = x`$ have on $`Z_{72}`$?

Are they the same ring?

6. $`Z_{36}`$ and $`Z_4 \times Z_9`$
7. $`Z_{36}`$ and $`Z_6 \times Z_6`$

And now:

8. $`p`$ has a degree below 3 over $`\mathbb{Q}`$, with $`p(0) = 1`$, $`p(1) = 2`$ and $`p(2) = 5`$. What's $`p(3)`$?
9. Into how many fields does $`\mathbb{Q}[x]/(x^3 - x)`$ split?

:::solution Answers
1. $`5`$. $`5 = 3 + 2`$.
2. $`8`$. $`8 = 5 + 3 = 7 + 1`$.
3. $`3`$. $`17 = 2 \cdot 7 + 3`$.
4. $`8`$. 1 and $`-1`$ on each of $`Z_3`$, $`Z_5`$ and $`Z_7`$: $`2^3 = 8`$.
5. $`4`$. $`72 = 8 \cdot 9`$ has 2 different primes.
6. Yes. 4 and 9 share no factor.
7. No. In $`Z_6 \times Z_6`$, six times anything is 0. In $`Z_{36}`$, $`6 \cdot 1`$ isn't.
8. $`10`$. It's $`x^2 + 1`$.
9. $`3`$. $`x^3 - x = x(x - 1)(x + 1)`$, and each part gives $`\mathbb{Q}`$.
:::

## Self-check

> [!CHECK]
> - When is $`Z_{mn}`$ the same ring as $`Z_m \times Z_n`$?
> - Why does a product of two rings always have zero divisors?
> - What does the theorem have to do with a line through two points?
