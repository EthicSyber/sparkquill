---
title: "DM72: Primes without end"
group: "Unit 5: Whole numbers and primes"
summary: Primes get rarer and rarer, but by a rule. And some simple questions about them are still open.
---
## What you'll learn

- how many primes there are up to a limit, roughly
- why there are gaps as long as you like
- which questions nobody can answer

## They never stop

In [DM11](/tracks/discrete-math/dm11-suppose-its-false), you proved it as Euclid did: multiply any list of primes and add 1. Every prime divisor of the result is missing from the list. So no list is complete.

But how are they spread? Let $`\pi(n)`$ be the number of primes up to $`n`$. (It has nothing to do with circles. It's only a letter.) So $`\pi(10) = 4`$, because of 2, 3, 5 and 7.

```graph
alt: One dot for each prime up to 60. Its height is the number of primes so far. The smooth curve x / ln(x) runs a bit below the dots.
x: 0..62
y: 0..18
point (2, 1)
point (3, 2)
point (5, 3)
point (7, 4)
point (11, 5)
point (13, 6)
point (17, 7)
point (19, 8)
point (23, 9)
point (29, 10)
point (31, 11)
point (37, 12)
point (41, 13)
point (43, 14)
point (47, 15)
point (53, 16)
point (59, 17)
y = x/ln(x) for x in 3..62
```

There's one dot for each prime, always 1 higher than the last one. Close by, there's no pattern in the gaps. From far away, the dots look nearly like a smooth curve.

## The rule behind the chaos

| $`n`$ | $`\pi(n)`$ | $`\frac{n}{\ln n}`$, rounded | Share of primes |
|---|---|---|---|
| 100 | 25 | 22 | 1 in 4 |
| 1000 | 168 | 145 | 1 in 6 |
| 10,000 | 1229 | 1086 | 1 in 8 |
| 1,000,000 | 78,498 | 72,382 | 1 in 13 |

> [!NOTE]
> **Prime number theorem:** the larger $`n`$ is, the closer $`\pi(n)`$ comes to $`\frac{n}{\ln n}`$, in percent.

So near $`n`$, about one number in $`\ln n`$ is prime. Gauss guessed it when he was about 15. It took another hundred years until somebody proved it, in 1896, and the proof is too hard for this lesson.

**What it's good for.** Your browser needs a prime with about 300 digits. $`\ln(10^{300})`$ is about 691. So it guesses numbers and tests each of them. After about 700 tries, there's a prime, and with only odd numbers after 350. Primes are rare up there, but not **that** rare.

## Long gaps

> [!NOTE]
> For every $`k`$, there are $`k`$ numbers in a row without a single prime.

> *Why?* Take $`N = (k+1)!`$. Then look at $`N + 2, N + 3, \dots, N + (k + 1)`$. 2 divides the first one, 3 divides the second one, and so on. That's $`k`$ composite numbers in a row. ∎

And still, sometimes two primes are next to each other, with only one number in between: 11 and 13, 29 and 31, 101 and 103. Those are **twin primes**.

## Nobody knows

You can explain these questions to a child. But no one on earth can answer them:

- **Goldbach:** is every even number from 4 on the sum of two primes? $`28 = 5 + 23 = 11 + 17`$. It has been checked beyond $`4 \cdot 10^{18}`$. That's not a proof, as you know from [DM6](/tracks/discrete-math/dm06-for-all-there-is).
- **Twin primes:** do they go on forever? Since 2013, it's known that some gap up to 70 million comes up again and again without end. By now, that's down to 246. But 2 is still open.
- **Squares plus 1:** are there infinitely many primes such as $`2, 5, 17, 37, 101`$, of the form $`n^2 + 1`$?
- **The Riemann hypothesis** says how far $`\pi(n)`$ can stray from its smooth curve. A proof is worth a million dollars.

> [!PITFALL]
> "Many examples" is no proof. For every number that anybody has checked, a certain smooth estimate of Gauss, a better one than $`\frac{n}{\ln n}`$, is larger than $`\pi(n)`$. It looked like a law. In 1914, Littlewood proved that it goes wrong infinitely often, far beyond every number that a computer has reached.

> [!TIP]
> `primecount(1000)` ([try it](/math#primecount%281000%29)) counts and compares, `goldbach(28)` ([try it](/math#goldbach%2828%29)) lists all the ways, and `nextprime(1000000)` ([try it](/math#nextprime%281000000%29)) goes over a gap.

## Practice

1. $`\pi(20)`$
2. $`\pi(30) - \pi(20)`$
3. How many ways are there to write 10 as a sum of two primes, without looking at the order?
4. $`\ln(10^6)`$ is about 13.8. About how many numbers do you have to try near a million until you find a prime? Round to a whole number.

True or false?

5. There are 1000 numbers in a row without a prime.
6. Except for 2 and 3, two neighbors are never both prime.
7. The share of primes gets smaller and smaller.

Think:

8. Why can't 3, 5, 7 come up again, three primes with steps of 2? Which prime always divides one of three such numbers?
9. Can an odd number be the sum of two primes? If so, which prime has to be there?

:::solution Answers
1. $`8`$: 2, 3, 5, 7, 11, 13, 17 and 19.
2. $`2`$: 23 and 29.
3. $`2`$: $`3 + 7`$ and $`5 + 5`$.
4. $`14`$, on average.
5. True. The numbers from $`1001! + 2`$ to $`1001! + 1001`$ are all composite.
6. True, because one of them is even.
7. True. It's about 1 in $`\ln n`$.
8. $`3`$. The rests for 3 of $`n`$, $`n + 2`$ and $`n + 4`$ are all different, so one of them is 0.
9. $`2`$. Odd means that one of the two is even.
:::

## Self-check

> [!CHECK]
> - What does the prime number theorem say, in one sentence?
> - How do you build a gap of length 100?
> - Which of the four open questions could you explain to a friend?

## Checkpoint

Now back to the rests from [DM65](/tracks/discrete-math/dm65-whats-left-over). They're about to become numbers that you can add and multiply, on a clock: [DM73](/tracks/discrete-math/dm73-around-the-clock).
