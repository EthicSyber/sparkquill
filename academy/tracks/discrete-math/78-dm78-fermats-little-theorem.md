---
title: "DM78: Fermat's little theorem"
group: "Unit 5: Whole numbers and primes"
summary: For a prime p, every number to the power of p - 1 leaves the rest 1. That's a test for primes, too.
---
## What you'll learn

- what the little theorem says, and why it's true
- how it makes huge powers small
- how to see that a number isn't prime without finding a divisor

## A pattern

Here are the rests of $`a^6`$ for 7, and of $`a^5`$ for 6:

| $`a`$ | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| $`a^6 \bmod 7`$ | 1 | 1 | 1 | 1 | 1 | 1 |
| $`a^5 \bmod 6`$ | 1 | 2 | 3 | 4 | 5 | 0 |

For the prime 7, there are only ones. For 6, there aren't.

> [!NOTE]
> **Fermat's little theorem:** if $`p`$ is prime and doesn't divide $`a`$, then
>
> ```math
> a^{p-1} \equiv 1 \pmod p
> ```

Multiply by $`a`$, and you get a version that's true for **every** $`a`$: $`a^p \equiv a \pmod p`$.

## A proof with a shuffled row

Take $`p = 7`$ and $`a = 3`$. Multiply all the rests 1, 2, 3, 4, 5, 6 by 3:

```math
3, 6, 9, 12, 15, 18 \equiv 3, 6, 2, 5, 1, 4 \pmod 7
```

The same numbers, only shuffled! It's a row of the times table from [DM75](/tracks/discrete-math/dm75-divide-on-a-clock), and there, each number comes up once. So both rows have the same **product**:

```math
3^6 \cdot (1 \cdot 2 \cdot 3 \cdot 4 \cdot 5 \cdot 6) \equiv 1 \cdot 2 \cdot 3 \cdot 4 \cdot 5 \cdot 6 \pmod 7
```

7 is prime and divides none of the factors on the right, so you may cancel them. $`3^6 \equiv 1`$ is left. And nothing in it was special about 3 and 7. ∎

## Make the exponent small

*What's the rest of $`5^{1000}`$ for 13?* By Fermat, $`5^{12} \equiv 1`$. And $`1000 = 83 \cdot 12 + 4`$. So $`5^{1000} \equiv 5^4 = 25^2 \equiv (-1)^2 = 1 \pmod{13}`$.

> [!NOTE]
> In the exponent, you may take the rest for $`p - 1`$.

So the order of $`a`$ always divides $`p - 1`$. For 7, only 1, 2, 3 and 6 are possible.

You also get inverses for free: $`a \cdot a^{p-2} = a^{p-1} \equiv 1`$. So $`a^{-1} \equiv a^{p-2} \pmod p`$.

## Is it prime?

Turn the theorem around, as in [DM10](/tracks/discrete-math/dm10-from-the-other-side): if $`a^{n-1} \not\equiv 1 \pmod n`$ for some $`a`$ that $`n`$ doesn't divide, then $`n`$ is **not** prime.

*Is 91 prime?* $`2^{90} \equiv 64 \pmod{91}`$. That's not 1, so it isn't prime. And you don't know a single divisor! With fast powers, this works for numbers with thousands of digits. That's how you can know that a number is composite, although nobody can take it apart.

What if the result **is** 1? Then $`n`$ is **probably** prime. But $`341 = 11 \cdot 31`$ also has $`2^{340} \equiv 1`$. It fools the 2. With $`a = 3`$, it's found out: $`3^{340} \equiv 56`$. There are even numbers that fool every $`a`$ coprime to them. The smallest one is 561. Unit 6 has a better test, one that no number can fool for long.

> [!PITFALL]
> The theorem is an "if … then". From $`a^{n-1} \equiv 1`$, it does **not** follow that $`n`$ is prime.

> [!TIP]
> `powmod(2, 90, 91)` ([try it](/math#powmod%282%2C%2090%2C%2091%29)) does the test for 91.

## Practice

What's the rest?

1. $`4^{10}`$ for 11
2. $`2^{35}`$ for 7
3. $`3^{100}`$ for 17
4. $`10^{23}`$ for 23
5. $`7^{62}`$ for 31

Think:

6. The inverse of 2 modulo 13 is $`2^{11}`$. Which number from 1 to 12 is that?
7. Which orders are possible modulo 5? How many different ones?
8. $`2^{14} \equiv 4 \pmod{15}`$. Is 15 prime, going only by this?
9. $`2^{1000} \equiv 562 \pmod{1001}`$. Is 1001 prime?

:::solution Answers
1. $`1`$, by Fermat.
2. $`4`$, because $`35 \equiv 5 \pmod 6`$, and $`2^5 = 32 \equiv 4`$.
3. $`13`$, because $`100 \equiv 4 \pmod{16}`$, and $`3^4 = 81 \equiv 13`$.
4. $`10`$, because $`a^p \equiv a`$.
5. $`18`$, because $`62 \equiv 2 \pmod{30}`$, and $`49 \equiv 18`$.
6. $`7`$, because $`2 \cdot 7 = 14 \equiv 1`$.
7. $`3`$: 1, 2 and 4, the divisors of 4.
8. No. For a prime, the rest would be 1.
9. No, for the same reason. In fact, $`1001 = 7 \cdot 11 \cdot 13`$.
:::

## Self-check

> [!CHECK]
> - Why is the row of multiples only shuffled?
> - Where does the proof need that $`p`$ is a prime?
> - What do you know if $`a^{n-1} \equiv 1 \pmod n`$?

## Checkpoint

And if the modulus isn't a prime? Euler found the exponent that works for every $`n`$. You only have to count: [DM79](/tracks/discrete-math/dm79-strangers-to-n).
