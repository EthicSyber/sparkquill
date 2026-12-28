---
title: "DM83: One number makes them all"
group: "Unit 6: The math behind encryption"
summary: On the clock of a prime, the powers of one well-chosen number are all the numbers from 1 to p - 1.
---
## What you'll learn

- what a primitive root is
- how to test for one quickly
- how powers turn multiplying into adding

## Around the whole clock

Take the powers of 2 modulo 11:

```math
2, 4, 8, 5, 10, 9, 7, 3, 6, 1
```

All numbers from 1 to 10 come up, each one once. The powers of 3 only give 3, 9, 5, 4, 1, and then it starts again.

```graph
alt: The numbers 1, 2, 4, 8, 5, 10, 9, 7, 3 and 6 in a circle. An arrow goes from each one to the next, because each one is twice the last one modulo 11.
grid: none
x: -3..3
y: -2.8..2.8
vector (0.13, 1.96) (1.05, 1.66)
vector (1.26, 1.51) (1.82, 0.73)
vector (1.9, 0.48) (1.9, -0.48)
vector (1.82, -0.73) (1.26, -1.51)
vector (1.05, -1.66) (0.13, -1.96)
vector (-0.13, -1.96) (-1.05, -1.66)
vector (-1.26, -1.51) (-1.82, -0.73)
vector (-1.9, -0.48) (-1.9, 0.48)
vector (-1.82, 0.73) (-1.26, 1.51)
vector (-1.05, 1.66) (-0.13, 1.96)
point (0.0, 2.0) "1"
point (1.18, 1.62) "2"
point (1.9, 0.62) "4"
point (1.9, -0.62) "8"
point (1.18, -1.62) "5"
point (0.0, -2.0) "10"
point (-1.18, -1.62) "9"
point (-1.9, -0.62) "7"
point (-1.9, 0.62) "3"
point (-1.18, 1.62) "6"
```

> [!NOTE]
> $`g`$ is a **primitive root** modulo $`p`$ if its powers give every number from 1 to $`p - 1`$. That's the same as saying: the order of $`g`$ is $`p - 1`$, the largest order that's possible.

2 is a primitive root modulo 11, and 3 isn't, because its order is 5.

> [!NOTE]
> For every prime, there's a primitive root. There are even $`\varphi(p - 1)`$ of them.

For 11, that's $`\varphi(10) = 4`$: 2, 6, 7 and 8.

## A quick test

You don't have to go around the whole clock. By [DM78](/tracks/discrete-math/dm78-fermats-little-theorem), the order divides $`p - 1`$. If it's smaller than $`p - 1`$, it divides $`\frac{p-1}{q}`$ for one of the prime divisors $`q`$ of $`p - 1`$. So you only try these:

*Is 5 a primitive root modulo 23?* $`22 = 2 \cdot 11`$. So test the exponents $`\frac{22}{2} = 11`$ and $`\frac{22}{11} = 2`$:

- $`5^2 = 25 \equiv 2`$, not 1 ✓
- $`5^{11} \equiv 22`$, not 1 ✓

So the order is 22, and 5 is a primitive root. Two powers were enough instead of 22.

## Logarithms on a clock

If $`g`$ is a primitive root, you can write every number as a power of it. So multiplying becomes **adding the exponents**, as with logarithms:

*What's $`8 \cdot 9`$ modulo 11?* $`8 = 2^3`$ and $`9 \equiv 2^6`$. So the product is $`2^9 \equiv 6`$. Check: $`72 = 6 \cdot 11 + 6`$ ✓.

The exponents live on the clock with $`p - 1`$ places. So the numbers from 1 to $`p - 1`$ with multiplication look exactly like the clock 0 to $`p - 2`$ with addition. Only the names are shuffled.

With that, you also see all orders at once:

> [!NOTE]
> If $`g`$ is a primitive root modulo $`p`$, then $`g^k`$ has the order $`\frac{p-1}{\gcd(k, p-1)}`$.

For 11 and $`4 = 2^2`$: the order is $`\frac{10}{2} = 5`$ ✓. And $`g^k`$ is a primitive root itself exactly when $`k`$ is coprime to $`p - 1`$. That's why there are $`\varphi(p-1)`$.

> [!PITFALL]
> Not every modulus has a primitive root. Modulo 8, the squares of 1, 3, 5 and 7 are all 1, so no order is larger than 2. It works for 2, 4, for powers of odd primes, and for twice such a power, and for nothing else.

> [!TIP]
> `primroot(11)` ([try it](/math#primroot%2811%29)) finds the smallest primitive root, and `order(3, 11)` ([try it](/math#order%283%2C%2011%29)) goes around the clock.

## Practice

1. What's the order of 2 modulo 7?
2. What's the smallest primitive root modulo 7?
3. How many primitive roots does 13 have?
4. How many primitive roots does 23 have?
5. 3 is a primitive root modulo 17. What's the order of $`3^4`$?

Think:

6. You want to know if $`g`$ is a primitive root modulo 31. Which exponents do you test? How many are there?
7. Modulo 11, $`7 \equiv 2^7`$ and $`5 \equiv 2^4`$. Which power of 2, from $`2^0`$ to $`2^9`$, is their product? Name the exponent.
8. $`g`$ is a primitive root modulo $`p > 2`$. Which number from 1 to $`p - 1`$ is $`g^{(p-1)/2}`$, for $`p = 101`$?
9. Is there a primitive root modulo 12?

:::solution Answers
1. $`3`$, because $`2^3 = 8 \equiv 1`$.
2. $`3`$, because 2 has only the order 3.
3. $`4`$, because $`\varphi(12) = 4`$. They're 2, 6, 7 and 11.
4. $`10`$, because $`\varphi(22) = 10`$.
5. $`4`$, because $`\frac{16}{\gcd(4, 16)} = 4`$.
6. $`3`$ exponents: 15, 10 and 6, because $`30 = 2 \cdot 3 \cdot 5`$.
7. $`1`$, because $`7 + 4 = 11 \equiv 1 \pmod{10}`$. And $`35 \equiv 2`$ ✓.
8. $`100`$, which is $`-1`$. Its square is 1, but it can't be 1 itself.
9. No. The coprime numbers are 1, 5, 7 and 11, and each has a square of 1.
:::

## Self-check

> [!CHECK]
> - What does a primitive root do?
> - Why is it enough to test the exponents $`\frac{p-1}{q}`$?
> - On which clock do the exponents live?

## Checkpoint

From the exponent to the power, it's a short way. From the power back to the exponent, nobody knows a short way. That's what [DM84](/tracks/discrete-math/dm84-easy-there-hard-back) is about.
