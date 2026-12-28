---
title: "DM77: Huge powers, small rests"
group: "Unit 5: Whole numbers and primes"
summary: The rest of 3 to the power of 1000 in ten steps, and why powers always go around in circles.
---
## What you'll learn

- how to find the rest of a huge power quickly
- why the rests of powers repeat
- how to get the last digits

## Square and multiply

What's the rest of $`3^{100}`$ for 7? The number has 48 digits. But you never need it. **Square** again and again, and keep only the rest:

| Power | Rest for 7 |
|---|---|
| $`3^1`$ | 3 |
| $`3^2`$ | 2, because $`9 \equiv 2`$ |
| $`3^4`$ | 4, because $`2^2 = 4`$ |
| $`3^8`$ | 2, because $`4^2 = 16 \equiv 2`$ |
| $`3^{16}`$ | 4 |
| $`3^{32}`$ | 2 |
| $`3^{64}`$ | 4 |

Now write 100 in binary: $`100 = 64 + 32 + 4`$. So

```math
3^{100} = 3^{64} \cdot 3^{32} \cdot 3^4 \equiv 4 \cdot 2 \cdot 4 = 32 \equiv 4 \pmod 7
```

That's 6 squarings and 2 multiplications instead of 99 multiplications. For an exponent with $`k`$ binary digits, it's never more than $`2k`$ steps. Even if the exponent has 600 digits, a computer is done in a few milliseconds. In Python, it's `pow(3, 100, 7)`.

> [!NOTE]
> **Fast powers:** square for every binary digit of the exponent, and multiply where the digit is 1. Take the rest after each step.

This is the engine of nearly all encryption. Going forward is easy. Going **back**, from the rest 4 to the exponent 100, seems to be terribly hard for large numbers. That's a function which is easy to do and hard to undo, as [DM24](/tracks/discrete-math/dm24-there-and-back) promised.

## Around in circles

Look at the powers of 3 for 7, one after the other: 3, 2, 6, 4, 5, 1, and then 3, 2, 6 again.

```graph
alt: Six dots in a circle with the rests 3, 2, 6, 4, 5 and 1. An arrow goes from each one to the next, and from 1 back to 3.
grid: none
x: -3..3
y: -2.8..2.8
vector (0.12, 1.93) (1.61, 1.07)
vector (1.73, 0.86) (1.73, -0.86)
vector (1.61, -1.07) (0.12, -1.93)
vector (-0.12, -1.93) (-1.61, -1.07)
vector (-1.73, -0.86) (-1.73, 0.86)
vector (-1.61, 1.07) (-0.12, 1.93)
point (0.0, 2.0) "3"
point (1.73, 1.0) "2"
point (1.73, -1.0) "6"
point (0.0, -2.0) "4"
point (-1.73, -1.0) "5"
point (-1.73, 1.0) "1"
```

It has to repeat: there are only 7 possible rests, so by the pigeonhole principle, some rest comes back, and from there everything is the same again.

> [!NOTE]
> The **order** of $`a`$ modulo $`n`$ is the smallest $`k \ge 1`$ with $`a^k \equiv 1 \pmod n`$. There is one exactly when $`a`$ and $`n`$ are coprime.

The order of 3 modulo 7 is 6. The order of 2 modulo 7 is only 3, because $`2^3 = 8 \equiv 1`$.

And once you know the order, you only need the **rest of the exponent**, for the order: $`100 \equiv 4 \pmod 6`$, so $`3^{100} \equiv 3^4 = 81 \equiv 4 \pmod 7`$. The same result, in one line.

## Last digits

The last digit is the rest for 10. For 7, it goes 7, 9, 3, 1, and then around again. The circle has 4 steps. *What's the last digit of $`7^{2026}`$?* $`2026 \equiv 2 \pmod 4`$, so it's the second one: 9.

For the last **two** digits, work with 100. $`7^4 = 2401 \equiv 1 \pmod{100}`$. So the last two digits of $`7^{2026}`$ are 49.

> [!PITFALL]
> The exponent's clock isn't the clock of the number. Modulo 7, the exponent goes around every **6** steps or fewer, not every 7. $`3^7 \equiv 3`$, and not $`3^0 = 1`$.

> [!PITFALL]
> If $`a`$ and $`n`$ share a factor, the powers never come back to 1. For 2 and 10, it's 2, 4, 8, 6, 2, 4, … It still goes around, but the 1 isn't on the circle.

> [!TIP]
> `powmod(3, 100, 7)` ([try it](/math#powmod%283%2C%20100%2C%207%29)) shows the table with the squares, and `order(3, 7)` ([try it](/math#order%283%2C%207%29)) walks once around the circle.

## Practice

What's the rest?

1. $`2^{10}`$ for 11
2. $`5^{16}`$ for 6
3. $`2^{50}`$ for 7
4. $`4^{33}`$ for 9

The last digit:

5. of $`3^{40}`$
6. of $`2^{103}`$
7. of $`6^{999}`$

Think:

8. What's the order of 10 modulo 11?
9. How many **squarings** do you need for $`a^{1024}`$?

:::solution Answers
1. $`1`$, because $`1024 = 93 \cdot 11 + 1`$.
2. $`1`$, because $`5 \equiv -1`$.
3. $`4`$, because the order is 3, and $`50 \equiv 2 \pmod 3`$.
4. $`1`$, because the order is 3, and 3 divides 33.
5. $`1`$. The circle is 3, 9, 7, 1, and 4 divides 40.
6. $`8`$. The circle is 2, 4, 8, 6, and $`103 \equiv 3 \pmod 4`$.
7. $`6`$, because $`6 \cdot 6 = 36`$ ends in 6 again.
8. $`2`$, because $`10 \equiv -1`$.
9. $`10`$, because $`2^{10} = 1024`$.
:::

## Self-check

> [!CHECK]
> - Why does the binary form of the exponent tell you which squares you need?
> - Why do the rests of powers have to repeat?
> - Which clock does the exponent live on?

## Checkpoint

For 7, the circle had 6 steps, or 3. For 11, it's 10, 5, 2 or 1. Is that a coincidence? Fermat says no: [DM78](/tracks/discrete-math/dm78-fermats-little-theorem).
