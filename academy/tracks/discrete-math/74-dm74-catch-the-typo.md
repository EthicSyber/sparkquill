---
title: "DM74: Catch the typo"
group: "Unit 5: Whole numbers and primes"
summary: One more digit at the end, and a shop notices at once that you mistyped the number.
---
## What you'll learn

- where the tests for 9, 11 and 7 come from
- how the last digit of a bar code and a card number is made
- which mistakes they catch, and which they don't

## Tests from the clock

On the clock with 9 hours, $`10 \equiv 1`$. So every power of 10 is 1 as well, and a number is just the sum of its digits:

```math
4752 = 4 \cdot 10^3 + 7 \cdot 10^2 + 5 \cdot 10 + 2 \equiv 4 + 7 + 5 + 2 = 18 \equiv 0 \pmod 9
```

On the clock with 11 hours, $`10 \equiv -1`$. So the powers of 10 are 1, -1, 1, -1, and so on, from the right:

> [!NOTE]
> A number has the same rest for 11 as its digits, added and subtracted **in turns**, starting with plus on the right.

918,082: $`2 - 8 + 0 - 8 + 1 - 9 = -22`$, and 11 divides that. So 11 divides the number.

For 7, 11 and 13 at once, use $`1001 = 7 \cdot 11 \cdot 13`$. So $`1000 \equiv -1`$, and you can do the same with groups of **three** digits. 123,123: $`123 - 123 = 0`$, so it's divisible by all three of them.

## A digit that only checks

Look at the bar code on a bottle or a book. It has 13 digits, and the last one tells you nothing about the product. It's a **check digit**.

> [!NOTE]
> **Bar code (EAN-13):** count the digits in turns once and three times, starting on the left with once. With the check digit, the sum has to be divisible by 10.

For 400638133393?, that's

```math
4 + 0 + 0 + 18 + 3 + 24 + 1 + 9 + 3 + 9 + 9 + 9 = 89
```

So the last digit is 1, because $`89 + 1 = 90`$.

**Which typos does it catch?** Say you type one digit wrong, and it's off by $`d`$. Then the sum is off by $`d`$ or $`3d`$. Neither of them is a multiple of 10, because $`d`$ is between 1 and 9, and 3 and 10 are coprime. So **every** single wrong digit is caught.

And if you swap two neighbors $`a`$ and $`b`$? The sum changes by $`2(a - b)`$. That's a multiple of 10 if $`a`$ and $`b`$ are 5 apart. So 1 and 6 can change places and nobody notices.

## Card numbers

Card numbers use the **Luhn algorithm**, named after Hans Peter Luhn of IBM. Go from the right. Every second digit is **doubled**, and if that's more than 9, take away 9. The check digit itself is counted once. The sum has to be divisible by 10.

*Is 79927398713 all right?* From the right, with the doubled ones in bold:

| Digit | 3 | 1 | 7 | 8 | 9 | 3 | 7 | 2 | 9 | 9 | 7 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Counts | 3 | **2** | 7 | **7** | 9 | **6** | 7 | **4** | 9 | **9** | 7 |

Together, that's 70. Yes. ✓

This rule catches every single wrong digit, and every swap of neighbors except for 09 and 90.

## With a prime, it's perfect

Old books have an ISBN with ten digits. It uses the clock with 11 hours: count the digits 10 times, 9 times, 8 times, down to once, and the sum has to be divisible by 11. Because 11 is a **prime**, it catches every wrong digit and **every** swap, not only of neighbors. The price: the check digit can be 10. Then it's written as X.

> [!PITFALL]
> A check digit is no protection against people who cheat. Everybody can work it out. It finds typos, nothing more. Against tampering, you need the tools of Unit 6. And a number that passes the test doesn't have to exist.

> [!TIP]
> `ean(400638133393)` ([try it](/math#ean%28400638133393%29)) and `luhn(7992739871)` ([try it](/math#luhn%287992739871%29)) work out the missing digit and show how each digit counts.

## Practice

1. Which rest does 12,345 leave for 9?
2. Which rest does 12,345 leave for 11?
3. Which digit makes 47? 2 divisible by 9, if it stands between the 7 and the 2?
4. Is 616 divisible by 11?

Check digits:

5. A bar code starts with 978014310594. What's the check digit?
6. Which digit completes 1234567 with the Luhn algorithm?
7. In a bar code, somebody types 38 instead of 83. Is it caught?
8. And 27 instead of 72?

Think:

9. A code adds up all digits without any factors. Which common typo does it never catch: a wrong digit, or a swap?

:::solution Answers
1. $`6`$, because $`1 + 2 + 3 + 4 + 5 = 15`$.
2. $`3`$, because $`5 - 4 + 3 - 2 + 1 = 3`$.
3. $`5`$, because $`4 + 7 + 5 + 2 = 18`$.
4. Yes, because $`6 - 1 + 6 = 11`$.
5. $`7`$. The sum of the others is 93.
6. $`4`$. The sum of the others is 26.
7. No. 8 and 3 are 5 apart.
8. No. 7 and 2 are 5 apart, too.
9. A swap, because the sum doesn't care about the order.
:::

## Self-check

> [!CHECK]
> - Why do the digits alternate in the test for 11?
> - Why does the factor 3 in a bar code catch every wrong digit, and why wouldn't a 5?
> - What's better about a prime modulus?

## Checkpoint

3 works as a factor, and 5 doesn't. It's about whether you can **undo** a multiplication on the clock. That's [DM75](/tracks/discrete-math/dm75-divide-on-a-clock).
