---
title: "AB70: Codes that turn"
group: "Unit 5: Fields and codes"
summary: Read a word as a polynomial. Then a good code is nothing but the multiples of one polynomial, and checking means dividing.
---
## What you'll learn

- how to turn words into polynomials
- why codes that turn are ideals
- what your network card does with every packet

## Words are polynomials

Write the bits of a word as numbers in front of powers, the constant first. So $`1101000`$ is $`1 + x + x^3`$.

Turn the word by one place to the right: $`0110100`$. That's $`x + x^2 + x^4`$, so it's the old polynomial times $`x`$. What if a 1 falls off the end? $`0000001`$ is $`x^6`$. Turned, it should be $`1000000`$, so $`x^7`$ has to be 1. That's the rule in $`Z_2[x]/(x^7 - 1)`$.

> [!NOTE]
> A linear code is **cyclic** if every turned word of the code is in the code, too. In $`Z_2[x]/(x^n - 1)`$, cyclic codes are exactly the ideals.

> **Why?** An ideal is closed under plus and under times $`x`$. So it's closed under sums and turns. The other way round, a polynomial is a sum of powers of $`x`$, so times any polynomial means: turn a few times and add. ∎

## One polynomial for a whole code

As in [AB60](/tracks/abstract-algebra/ab60-sets-that-swallow), such an ideal has one generator $`g`$, and you can choose a divisor of $`x^n - 1`$. So factor it. For $`n = 7`$:

```math
x^7 + 1 = (x + 1)(x^3 + x + 1)(x^3 + x^2 + 1)
```

There are $`2^3 = 8`$ divisors, so there are 8 cyclic codes with the length 7. If $`g`$ has the degree $`r`$, the words are the multiples $`g \cdot m`$ with a degree below $`n`$. So $`m`$ has $`n - r`$ free bits.

| $`g`$ | Free bits | Smallest distance |
|---|---|---|
| $`x + 1`$ | 6 | 2 |
| $`x^3 + x + 1`$ | 4 | 3 |
| $`x^4 + x^3 + x^2 + 1`$ | 3 | 4 |

The first one has all words with an even number of ones. The second one is Hamming's code with the places in another order!

Why does $`x^3 + x + 1`$ give the distance 3? In $`\mathbb{F}_8`$, $`x`$ is a zero of $`g`$. So a word $`w`$ is in the code exactly if $`w(x) = 0`$ there. A single flip adds $`x^i`$, and that's never 0. Two flips add $`x^i + x^j`$, and that isn't 0 either, because the seven powers of $`x`$ are all different.

## Check by dividing

To check a word, divide it by $`g`$. If the rest isn't 0, something is wrong. That's cheap: a chip needs only a few switches that shift bits.

Your network does it with every packet. It adds 32 bits, so that the whole packet is a multiple of a fixed polynomial of degree 32. The other side divides. It's called **CRC**, and ZIP files and hard drives use it, too. It doesn't repair, it asks for the packet again.

> **What does it notice?** All bursts up to 32 bits: if all flips are within 32 places in a row, the mistake is $`x^i \cdot e`$ with a degree of $`e`$ below 32. $`g`$ has a 1 at the end, so it shares nothing with $`x^i`$, and it can't divide the smaller $`e`$. ∎

> [!PITFALL]
> A CRC protects from accidents, not from attackers. Anybody can change a message and calculate the right rest again.

> [!TIP]
> `cycliccode(x^3 + x + 1, 7, Z_2)` ([try it](/math#cycliccode%28x%5E3%20%2B%20x%20%2B%201%2C%207%2C%20Z_2%29)) gives the three numbers of a code, and `dividemod(x^6 + x^2, x^3 + x + 1, Z_2)` ([try it](/math#dividemod%28x%5E6%20%2B%20x%5E2%2C%20x%5E3%20%2B%20x%20%2B%201%2C%20Z_2%29)) checks a word.

## Practice

1. Which word is $`1 + x^2 + x^3`$ with the length 7? Write its seven digits, the constant first.
2. Turn $`1101000`$ by two places to the right.
3. What's the rest of $`x^5`$ after dividing by $`x^3 + x + 1`$ over $`Z_2`$?
4. Is $`x^5 + x^2 + x + 1`$ a multiple of $`x^3 + x + 1`$ over $`Z_2`$?
5. Is $`x^6 + 1`$?

And now:

6. How many words does the code with $`g = x^4 + x^3 + x^2 + 1`$ and the length 7 have?
7. Over $`Z_2`$, $`x^5 + 1 = (x + 1)(x^4 + x^3 + x^2 + x + 1)`$. How many cyclic codes have the length 5?
8. $`g`$ has the degree 5, and the length is 31. How many free bits are there?
9. For $`g = x + 1`$ and the length 7: is $`1110000`$ a word of the code?

:::solution Answers
1. $`1011000`$. The powers 0, 2 and 3.
2. $`0011010`$. It's $`x^2 + x^3 + x^5`$.
3. $`x^2 + x + 1`$. $`x^3 = x + 1`$, $`x^4 = x^2 + x`$, and $`x^5 = x^3 + x^2`$.
4. Yes. $`x^5`$ leaves $`x^2 + x + 1`$, and the sum is 0.
5. No. $`x^6`$ leaves $`x^2 + 1`$, so $`x^2`$ is left.
6. $`8`$. $`7 - 4 = 3`$ free bits, and $`2^3 = 8`$.
7. $`4`$. $`2^2`$ divisors.
8. $`26`$. $`31 - 5 = 26`$.
9. No. It has three ones, and that's odd.
:::

## Self-check

> [!CHECK]
> - What does "times $`x`$" do to a word?
> - Why does a cyclic code need only one polynomial?
> - How does a CRC notice a mistake?
