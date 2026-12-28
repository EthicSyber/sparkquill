---
title: "DM71: Every divisor"
group: "Unit 5: Whole numbers and primes"
summary: From the primes of a number, you can count its divisors, add them up, and find perfect numbers.
---
## What you'll learn

- how to count divisors without listing them
- how to add them up in one go
- what a perfect number is

## Choose the exponents

What are the divisors of $`360 = 2^3 \cdot 3^2 \cdot 5`$? A divisor may only use these primes, and none of them more often than 360 does. So choose:

- 0, 1, 2 or 3 times the 2: that's 4 choices
- 0, 1 or 2 times the 3: 3 choices
- 0 or 1 times the 5: 2 choices

By the product rule from [DM32](/tracks/discrete-math/dm32-multiply-or-add), there are $`4 \cdot 3 \cdot 2 = 24`$ divisors.

> [!NOTE]
> If $`n = p_1^{k_1} \cdot p_2^{k_2} \cdots`$, then $`n`$ has
>
> ```math
> d(n) = (k_1 + 1)(k_2 + 1) \cdots
> ```
>
> divisors.

## Odd and even

Divisors come in pairs: if $`d`$ divides 36, then so does $`\frac{36}{d}`$. 1 and 36, 2 and 18, 3 and 12, 4 and 9. Only 6 is its own partner, because $`6 \cdot 6 = 36`$. So a number has an **odd** number of divisors exactly when it's a square.

> [!INTERVIEW]
> *There are 100 closed doors in a row, and 100 people. The first one changes every door, the second one every second door, the third one every third door, and so on. Which doors are open in the end?*
>
> Door $`n`$ is changed once for each divisor of $`n`$. It ends up open if that's an odd number. So it's the squares: 1, 4, 9, 16, 25, 36, 49, 64, 81 and 100.

## Add them up

What do all the divisors of 28 add up to? $`28 = 2^2 \cdot 7`$. Look at this product:

```math
(1 + 2 + 4)(1 + 7) = 1 + 2 + 4 + 7 + 14 + 28 = 56
```

If you multiply out the brackets, you choose one number from each of them. So every divisor comes up exactly once. The sum is called $`\sigma(n)`$, "sigma of n".

For a long bracket, there's the geometric series: $`1 + 2 + 4 + \dots + 2^k = 2^{k+1} - 1`$.

## Perfect numbers

Without 28 itself, the divisors of 28 add up to $`56 - 28 = 28`$. A number like that is **perfect**. The first ones are 6, 28, 496 and 8128, and the Greeks knew them.

> [!NOTE]
> If $`2^p - 1`$ is a prime, then $`2^{p-1} \cdot (2^p - 1)`$ is perfect.

> *Why?* Let $`q = 2^p - 1`$. The divisors of $`2^{p-1} \cdot q`$ add up to $`(2^p - 1)(1 + q) = q \cdot 2^p`$. That's twice the number. ∎

Euclid proved this. 2000 years later, Euler proved the other direction: **every even** perfect number looks like this. Is there an odd one? Nobody has found one, and nobody has proved that there's none. It may be the oldest open question of all.

Primes of the form $`2^p - 1`$ are called **Mersenne primes**. The largest known primes are nearly always of this kind, because there's a quick test for them. The record from 2024 is $`2^{136279841} - 1`$, with more than 41 million digits.

> [!PITFALL]
> $`2^p - 1`$ isn't prime for every prime $`p`$. $`2^{11} - 1 = 2047 = 23 \cdot 89`$.

> [!TIP]
> `divisorcount(360)` ([try it](/math#divisorcount%28360%29)) counts, and `divisorsum(28)` ([try it](/math#divisorsum%2828%29)) adds up and tells you whether the number is perfect.

## Practice

How many divisors does it have?

1. $`2^5`$
2. $`100`$
3. $`3 \cdot 5 \cdot 7 \cdot 11`$

Calculate:

4. What do the divisors of 12 add up to?
5. What do the divisors of 100 add up to?
6. How many **odd** divisors does 360 have?

Think:

7. What's the smallest number with exactly 5 divisors?
8. And the smallest one with exactly 6?
9. Which perfect number belongs to $`p = 5`$?

:::solution Answers
1. $`6`$, because $`5 + 1 = 6`$.
2. $`9`$, because $`100 = 2^2 \cdot 5^2`$.
3. $`16`$, because $`2^4 = 16`$.
4. $`28`$, because $`(1 + 2 + 4)(1 + 3) = 28`$.
5. $`217`$, because $`(1 + 2 + 4)(1 + 5 + 25) = 7 \cdot 31 = 217`$.
6. $`6`$. Don't choose a 2, and $`3 \cdot 2 = 6`$ choices are left.
7. $`16`$, because $`5`$ is prime, so the number is $`p^4`$.
8. $`12`$, because $`2^2 \cdot 3`$ is smaller than $`2^5`$.
9. $`496`$, because $`16 \cdot 31 = 496`$.
:::

## Self-check

> [!CHECK]
> - Why is it "exponent **plus one**"?
> - Which numbers have an odd number of divisors?
> - What makes a number perfect?

## Checkpoint

You know the primes inside a number. But where are they on the number line? They look like chaos, and still there's a law behind them. [DM72](/tracks/discrete-math/dm72-primes-without-end) shows both.
