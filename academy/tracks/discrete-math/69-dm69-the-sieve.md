---
title: "DM69: The sieve"
group: "Unit 5: Whole numbers and primes"
summary: Cross out all the multiples, and what's left are the primes.
---
## What you'll learn

- what a prime is, and why 1 isn't one
- how to find all primes up to a limit
- how far you have to try

## Only two divisors

> [!NOTE]
> A **prime number** is a whole number with exactly two positive divisors: 1 and itself. A larger number that isn't prime is **composite**.

The primes start with 2, 3, 5, 7, 11, 13, 17, 19, 23, 29. You know a few facts about them already: [DM11](/tracks/discrete-math/dm11-suppose-its-false) proved that they never end.

**Is 1 a prime?** No. It has only one divisor. That isn't just picky. In [DM70](/tracks/discrete-math/dm70-one-way-only), every number gets **one** way to be written with primes, such as $`12 = 2 \cdot 2 \cdot 3`$. If 1 were prime, you could write $`1 \cdot 2 \cdot 2 \cdot 3`$, too, and $`1 \cdot 1 \cdot 2 \cdot 2 \cdot 3`$, and so on.

**Is 2 a prime?** Yes, and it's the only even one.

## The sieve of Eratosthenes

Eratosthenes lived in Alexandria, about 2250 years ago. His method doesn't test numbers. It throws out the wrong ones:

1. Write down the numbers from 2 up to your limit.
2. The first one that isn't crossed out is a prime. Cross out all its other multiples.
3. Repeat step 2 with the next number.

Up to 30, it looks like this. The table says which prime crosses a number out first:

| Prime | Crosses out |
|---|---|
| 2 | 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30 |
| 3 | 9, 15, 21, 27 |
| 5 | 25 |

Left over: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29. That's 10 primes.

Look at the first number in each row: 4, 9, 25. It's always the **square** of the prime. Smaller multiples, such as $`5 \cdot 3`$, are gone already. So for a limit of 30, you can stop after 5, because $`7^2 = 49`$ is too large.

## How far do you have to try?

> [!NOTE]
> If $`n`$ is composite, it has a prime divisor $`p`$ with $`p \le \sqrt{n}`$.

> *Why?* Say $`n = a \cdot b`$ with $`a`$ and $`b`$ larger than 1. If both were larger than $`\sqrt{n}`$, their product would be larger than $`n`$. So one of them is at most $`\sqrt{n}`$, and so is each of its prime divisors. ∎

*Is 97 prime?* $`\sqrt{97}`$ is a bit less than 10. So try 2, 3, 5 and 7. None of them divides 97, and you're done. *Is 91 prime?* It looks like it, but $`91 = 7 \cdot 13`$.

As a program, the sieve is short, and it finds all primes up to a million in a moment:

```python
def primes_up_to(n):
    keep = [True] * (n + 1)
    keep[0:2] = [False, False]
    p = 2
    while p * p <= n:
        if keep[p]:
            for k in range(p * p, n + 1, p):
                keep[k] = False
        p += 1
    return [k for k in range(n + 1) if keep[k]]
```

## For huge numbers

For a number with 100 digits, neither the sieve nor trying works. $`\sqrt{n}`$ has 50 digits, and even the fastest computer would need longer than the universe is old. Still, your browser finds primes with 300 digits in less than a second! How it can **know** that a number is prime without looking for divisors is a story for Unit 6. The key to it comes in [DM78](/tracks/discrete-math/dm78-fermats-little-theorem).

> [!PITFALL]
> To test **one** number, don't sieve. Divide by the primes up to the root. To get **all** primes up to a limit, don't test each one. Sieve.

> [!TIP]
> `primes(2, 30)` ([try it](/math#primes%282%2C%2030%29)) lists primes, `isprime(97)` ([try it](/math#isprime%2897%29)) tests a number and says why, and `nextprime(1000)` ([try it](/math#nextprime%281000%29)) finds the next one.

## Practice

Is it prime?

1. 51
2. 53
3. 119
4. 211

Think:

5. Up to which prime do you have to try if you test 400?
6. How many primes are there between 30 and 50?
7. Which prime crosses out 77 first?
8. $`p`$ and $`p + 1`$ are both prime. What's $`p`$?
9. A prime above 3 is divided by 6. How many different rests are possible?

:::solution Answers
1. No, because $`51 = 3 \cdot 17`$.
2. Yes. 2, 3, 5 and 7 don't divide it.
3. No, because $`119 = 7 \cdot 17`$.
4. Yes. You have to try up to 13.
5. $`19`$, because the root is 20.
6. $`5`$: 31, 37, 41, 43 and 47.
7. $`7`$, because $`77 = 7 \cdot 11`$.
8. $`2`$. One of two neighbors is always even.
9. $`2`$: 1 and 5. With the rests 0, 2, 3 and 4, it would be divisible by 2 or 3.
:::

## Self-check

> [!CHECK]
> - Why isn't 1 a prime?
> - Why does crossing out start at $`p^2`$?
> - Why is it enough to try up to the root?

## Checkpoint

Primes are the building blocks. Is there only **one** way to build a number from them? It sounds obvious, and it isn't. [DM70](/tracks/discrete-math/dm70-one-way-only) proves it.
