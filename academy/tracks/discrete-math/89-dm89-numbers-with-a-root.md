---
title: "DM89: Numbers with a root"
group: "Unit 6: The math behind encryption"
summary: Which rests are squares, how to tell quickly, and what four roots have to do with splitting numbers.
---
## What you'll learn

- which numbers are squares on a clock
- how one power tells you
- why square roots modulo $`pq`$ are as hard as splitting $`pq`$

## Half of them

Square all numbers from 1 to 10 modulo 11:

| $`x`$ | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| $`x^2`$ | 1 | 4 | 9 | 5 | 3 | 3 | 5 | 9 | 4 | 1 |

The row is the same from both ends, because $`(-x)^2 = x^2`$. So only 1, 3, 4, 5 and 9 come up, and each one twice.

> [!NOTE]
> A number $`a \not\equiv 0`$ is a **quadratic residue** modulo $`n`$ if $`x^2 \equiv a \pmod n`$ has a solution. In plain words: it's a square on this clock.

> [!NOTE]
> For an odd prime $`p`$, exactly half of the numbers from 1 to $`p - 1`$ are squares, and each square has exactly two roots, $`x`$ and $`-x`$.

> *Why not more roots?* If $`x^2 \equiv y^2`$, then $`p`$ divides $`(x - y)(x + y)`$. So it divides one of them, and $`y \equiv x`$ or $`y \equiv -x`$. ∎

## Euler's test

You don't need the table. Look at $`a^{(p-1)/2}`$. Its square is $`a^{p-1} \equiv 1`$, so it's 1 or $`-1`$ itself.

> [!NOTE]
> **Euler's criterion:**
>
> ```math
> a^{\frac{p-1}{2}} \equiv \begin{cases} 1 & a \text{ is a square} \\ -1 & a \text{ isn't a square} \end{cases} \pmod p
> ```

*Is 3 a square modulo 11?* $`3^5 = 243 = 22 \cdot 11 + 1`$. Yes: $`5^2 = 25 \equiv 3`$. *And 2?* $`2^5 = 32 \equiv -1`$. No.

> *Why?* If $`a \equiv x^2`$, then $`a^{(p-1)/2} \equiv x^{p-1} \equiv 1`$ by Fermat. For the others, write $`a = g^k`$ with a primitive root. $`k`$ is odd, or $`g^{k/2}`$ would be a root. So the power is $`(g^{(p-1)/2})^k \equiv (-1)^k = -1`$. ∎

The value 1 or $`-1`$ is called the **Legendre symbol**. The proof shows how it behaves: square times square is a square, square times non-square isn't, and **two non-squares** make a square. As with signs.

## When is −1 a square?

$`(-1)^{(p-1)/2}`$ is 1 exactly when $`\frac{p-1}{2}`$ is even, so when $`p \equiv 1 \pmod 4`$. Modulo 13, $`5^2 = 25 \equiv -1`$ ✓. Modulo 11, no number has the square $`-1`$.

## Find the root

If $`p \equiv 3 \pmod 4`$, there's a formula: $`x \equiv a^{(p+1)/4}`$.

> *Why?* $`x^2 \equiv a^{(p+1)/2} = a \cdot a^{(p-1)/2} \equiv a \cdot 1`$, because $`a`$ is a square. ∎

For 11 and 3: $`3^{12/4} = 3^3 = 27 \equiv 5`$ ✓. The other root is $`-5 \equiv 6`$.

## Four roots, and a secret

Now modulo $`77 = 7 \cdot 11`$. $`x^2 \equiv 4`$ has **four** solutions: 2, 9, 68 and 75. That's two roots modulo 7 times two roots modulo 11, put together with the Chinese remainder theorem.

Say you know 2 and 9, which aren't the same apart from the sign. $`9^2 - 2^2 = (9 - 2)(9 + 2) = 7 \cdot 11`$. There are the primes!

> [!NOTE]
> Whoever can find square roots modulo $`n = pq`$ can split $`n`$. So it's just as hard.

You can flip a coin over the phone with this. Ada picks $`p`$ and $`q`$ and tells Ben only $`n`$. Ben picks $`x`$ and sends $`x^2 \bmod n`$. Ada finds all four roots, $`\pm x`$ and $`\pm y`$, and guesses one pair. If she names $`y`$, Ben can split $`n`$ and prove that she guessed wrong. If she names $`x`$, he learns nothing new, and she wins. That's a fair coin.

> [!PITFALL]
> For a modulus that isn't prime, $`a^{(n-1)/2}`$ says nothing reliable, and there can be more than two roots.

> [!TIP]
> `squarerests(11)` ([try it](/math#squarerests%2811%29)) lists the squares, `legendre(3, 11)` ([try it](/math#legendre%283%2C%2011%29)) does Euler's test, and `sqrtmod(4, 77)` ([try it](/math#sqrtmod%284%2C%2077%29)) finds all the roots.

## Practice

1. How many of the numbers from 1 to 18 are squares modulo 19?
2. What's the smallest number from 2 up that is a square modulo 7?
3. Is 2 a square modulo 17?
4. Is 5 a square modulo 7?
5. $`x^2 \equiv 2 \pmod 7`$. What's the smaller root?

Think:

6. Is $`-1`$ a square modulo 103?
7. 2 and 7 aren't squares modulo 11. Is 14 one?
8. $`x^2 \equiv 5 \pmod{19}`$. Use the formula for $`p \equiv 3 \pmod 4`$. What's $`x`$?
9. $`12^2 \equiv 1 \pmod{143}`$. Which prime divisor of 143 is $`\gcd(12 - 1, 143)`$?

:::solution Answers
1. $`9`$, half of them.
2. $`2`$, because $`3^2 = 9 \equiv 2`$.
3. Yes, because $`6^2 = 36 = 2 \cdot 17 + 2`$.
4. No. The squares are 1, 2 and 4.
5. $`3`$. The other one is 4.
6. No, because $`103 \equiv 3 \pmod 4`$.
7. Yes. Two non-squares make a square. And $`14 \equiv 3`$ ✓.
8. $`9`$, because $`5^5 = 3125 = 164 \cdot 19 + 9`$. Check: $`81 = 4 \cdot 19 + 5`$ ✓. $`-9 \equiv 10`$ is right, too.
9. $`11`$. And $`\gcd(13, 143) = 13`$ is the other one.
:::

## Self-check

> [!CHECK]
> - Why is exactly half of the numbers a square?
> - What does Euler's criterion tell you?
> - How do two different roots split a number?

## Checkpoint

"Find two squares, and split the number" is the idea behind the best methods for large numbers. See how far they get in [DM90](/tracks/discrete-math/dm90-split-it-if-you-can).
