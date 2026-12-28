---
title: "DM70: One way only"
group: "Unit 5: Whole numbers and primes"
summary: Every number is a product of primes, and there's only one way to do it.
---
## What you'll learn

- the main theorem about whole numbers
- why "only one way" needs a proof
- how to read the gcd and the lcm from the primes

## Take it apart

360 is $`10 \cdot 36`$. 10 is $`2 \cdot 5`$, and 36 is $`4 \cdot 9`$. Go on until there's nothing left to split:

```graph
alt: A tree. 360 splits into 10 and 36. 10 splits into 2 and 5, 36 splits into 4 and 9. 4 splits into 2 and 2, and 9 into 3 and 3.
grid: none
x: -3.2..3.6
y: -2.3..2.5
segment (-0.02, 1.79) (-1.68, 0.71)
segment (0.02, 1.79) (1.68, 0.71)
segment (-1.71, 0.68) (-2.39, -0.48)
segment (-1.69, 0.68) (-1.01, -0.48)
segment (1.69, 0.68) (0.91, -0.48)
segment (1.71, 0.68) (2.49, -0.48)
segment (0.89, -0.52) (0.51, -1.68)
segment (0.91, -0.52) (1.29, -1.68)
segment (2.49, -0.52) (2.11, -1.68)
segment (2.51, -0.52) (2.89, -1.68)
point (0, 1.8) "360"
point (-1.7, 0.7) "10"
point (1.7, 0.7) "36"
point (-2.4, -0.5) "2"
point (-1, -0.5) "5"
point (0.9, -0.5) "4"
point (2.5, -0.5) "9"
point (0.5, -1.7) "2"
point (1.3, -1.7) "2"
point (2.1, -1.7) "3"
point (2.9, -1.7) "3"
```

At the ends, there are only primes: $`360 = 2 \cdot 2 \cdot 2 \cdot 3 \cdot 3 \cdot 5 = 2^3 \cdot 3^2 \cdot 5`$. If you had started with $`360 = 8 \cdot 45`$, the tree would look different. But the ends would be the same.

> [!NOTE]
> **Fundamental theorem of arithmetic:** every whole number from 2 on is a product of primes, and apart from the order, there's only **one** way to write it.

## The first half

You proved in [DM14](/tracks/discrete-math/dm14-more-dominoes) that there's always a way: if the number isn't prime, split it, and the two smaller parts have a way already.

## The second half

Why should there be only one? Couldn't a huge number be $`p \cdot q`$ and also $`r \cdot s`$ with four different primes? Here's a world in which it happens. Take only the **even** numbers. In this world, 6, 10, 30 and 2 can't be split into two even numbers, so they're "prime". And $`60 = 6 \cdot 10 = 2 \cdot 30`$. Two ways!

So it isn't obvious. What saves the real numbers is Euclid's lemma from [DM68](/tracks/discrete-math/dm68-two-jugs-of-water). For a prime $`p`$, it says:

> If $`p \mid ab`$, then $`p \mid a`$ or $`p \mid b`$.

(If $`p`$ doesn't divide $`a`$, the two are coprime, because $`p`$ has no other divisors. Then the lemma says $`p \mid b`$.)

> *The proof.* Say a number has two ways: $`p_1 p_2 \cdots p_k = q_1 q_2 \cdots q_m`$. $`p_1`$ divides the left side, so it divides the right side. By the lemma, it divides one of the $`q`$, and since that's a prime, too, they're **equal**. Cross out both. Now do the same with $`p_2`$, and so on. In the end, nothing is left on either side. So both ways had the same primes. ∎

## Read it from the exponents

Now you see numbers with other eyes. A number is a list of exponents:

| Number | 2 | 3 | 5 | 7 |
|---|---|---|---|---|
| 360 | 3 | 2 | 1 | 0 |
| 84 | 2 | 1 | 0 | 1 |
| gcd: the smaller one | 2 | 1 | 0 | 0 |
| lcm: the larger one | 3 | 2 | 1 | 1 |

So $`\gcd(360, 84) = 2^2 \cdot 3 = 12`$, and $`\text{lcm}(360, 84) = 2^3 \cdot 3^2 \cdot 5 \cdot 7 = 2520`$.

- **Multiplying** numbers adds the exponents.
- $`a \mid b`$ means: no exponent of $`a`$ is larger than the one of $`b`$.
- A number is a **square** exactly when all its exponents are even.

And because the smaller and the larger exponent together are just both of them, $`\gcd(a, b) \cdot \text{lcm}(a, b) = a \cdot b`$. That's the formula from [DM67](/tracks/discrete-math/dm67-euclids-shortcut).

## Roots that aren't fractions

In [DM11](/tracks/discrete-math/dm11-suppose-its-false), you proved that $`\sqrt{2}`$ isn't a fraction. Now it takes one line, and it works for every number that isn't a square: if $`a^2 = 2b^2`$, the exponent of 2 is even on the left and odd on the right. But there's only one way to write a number. ∎

> [!PITFALL]
> For the **gcd**, Euclid's algorithm is much quicker than primes. Taking a number apart is hard. With 600 digits, nobody can do it, and Unit 6 lives on that.

> [!TIP]
> `primefactors(360)` ([try it](/math#primefactors%28360%29)) takes a number apart, one prime after the other.

## Practice

Write it with primes:

1. 84
2. 1000
3. 1001

Calculate:

4. $`\gcd(2^4 \cdot 3 \cdot 7, 2^2 \cdot 3^3 \cdot 5)`$
5. $`\text{lcm}(2^2 \cdot 3, 2 \cdot 5)`$
6. What's the smallest number that you can multiply 360 by to get a square?

Think:

7. $`n^2`$ is divisible by 12. Which is the largest number that divides $`n`$ for sure?
8. $`2^a \cdot 3^b = 648`$. What's $`a + b`$?
9. 100! is written with primes. What's the largest prime in it?

:::solution Answers
1. $`2^2 \cdot 3 \cdot 7`$
2. $`2^3 \cdot 5^3`$, because $`1000 = 10^3`$.
3. $`7 \cdot 11 \cdot 13`$
4. $`12`$, because $`2^2 \cdot 3 = 12`$.
5. $`60`$, because $`2^2 \cdot 3 \cdot 5 = 60`$.
6. $`10`$. The exponents of 2 and 5 are odd, and $`3600 = 60^2`$.
7. $`6`$. $`n^2`$ needs 2 and 3, so $`n`$ has both. $`n = 6`$ shows that it's no more.
8. $`7`$, because $`648 = 2^3 \cdot 3^4`$.
9. $`97`$, the largest prime up to 100.
:::

## Self-check

> [!CHECK]
> - Which two things does the theorem say?
> - Where does the proof use Euclid's lemma?
> - How do you see from the exponents that a number is a square?

## Checkpoint

Once you know the primes of a number, you know all its divisors, without looking for them. [DM71](/tracks/discrete-math/dm71-every-divisor) counts them and adds them up.
