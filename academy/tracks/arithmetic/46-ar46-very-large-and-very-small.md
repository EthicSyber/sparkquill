---
title: "AR46: Very large, very small"
group: "Unit 3: Decimals"
summary: Write long numbers in a short way, and see why a computer thinks that 0.1 + 0.2 isn't 0.3.
---
## What you'll learn

- how to write 3.2 million with digits
- how to write very large and very small numbers with powers of ten
- why computers make tiny mistakes with decimals

## 3.2 million

In the news, you read "a city with 3.2 million people". That's $`3.2 \times 1000000 = 3200000`$. The point moves 6 places to the right.

| Word | Power of ten | Zeros |
|---|---|---|
| thousand | 10^3 | 3 |
| million | 10^6 | 6 |
| billion | 10^9 | 9 |
| trillion | 10^12 | 12 |

> [!PITFALL]
> 3.2 million isn't 3 million and 2. It's 3 million and **2 tenths of a million**, so 200,000 more. And watch out in other languages: the German "Billion" is a trillion in English.

## Powers of ten

The Sun is about 150,000,000 km away. Who wants to count these zeros? Write it as a small number times a power of ten:

```math
150000000 = 1.5 \times 10^{8}
```

> [!NOTE]
> In **scientific notation**, a number from 1 up to 10 stands in front, followed by a power of ten. The exponent says **how many places the point moves to the right**.

To find the exponent, put a point after the first digit and count the places to the end. In 45,000, that's 4 places: $`4.5 \times 10^{4}`$.

It's easy to compare them, too: first the exponents, then the numbers in front. $`2 \times 10^{9}`$ is more than $`9 \times 10^{8}`$.

## Very small

A hair is about 0.00007 m thick. For small numbers, the point moves to the **left**, and the exponent gets a minus: $`7 \times 10^{-5}`$. The first digit that isn't a 0 stands at the fifth place after the point.

You'll learn more about the minus in the next unit, and in algebra, [AL33](/tracks/algebra/al33-scientific-notation) shows how to calculate with these numbers.

Some calculators and spreadsheets write 1.5E8. The E means "times ten to the power of".

## Why a computer gets 0.1 + 0.2 wrong

Type 0.1 + 0.2 into the console of a browser, and you get 0.30000000000000004. Is it broken?

No. A computer calculates with 2 digits, 0 and 1, so its places after the point are halves, quarters and eighths. You know from [AR38](/tracks/arithmetic/ar38-digits-that-never-stop) when a decimal ends: only if the bottom is made of the right numbers. With ten digits, these are 2 and 5. With two digits, it's only the 2. The bottom of $`\frac{1}{10}`$ has a 5 in it. So for a computer, 0.1 is a number that **repeats without end**, and it has to cut it off.

That's why programs count money in whole cents. The math tools here use exact fractions, so they get it right.

> [!TIP]
> `0.1 + 0.2` ([try it](/math#0.1%20%2B%200.2)) is exactly 3/10 here. `scientific(45000)` ([try it](/math#scientific%2845000%29)) writes a number with a power of ten.

## Practice

Write it with all its digits:

1. 4.7 million
2. 0.6 billion
3. $`3 \times 10^4`$
4. $`2.05 \times 10^6`$
5. $`6 \times 10^{-3}`$

Which exponent is missing?

6. $`800000 = 8 \times 10^{\square}`$
7. $`37000 = 3.7 \times 10^{\square}`$
8. $`0.0004 = 4 \times 10^{-\square}`$

Find the number:

9. A country has 5.4 million people, and a third of them live in the capital. How many people live there?

:::solution Answers
1. $`4700000`$
2. $`600000000`$, or 600 million
3. $`30000`$
4. $`2050000`$
5. $`0.006`$
6. $`5`$
7. $`4`$
8. $`4`$. The 4 is at the fourth place after the point.
9. $`1800000`$: $`5.4 \div 3 = 1.8`$, so 1.8 million
:::

## Self-check

> [!CHECK]
> - How many zeros does a billion have?
> - What does the exponent tell you about the point?
> - Why can't a computer write 0.1 exactly?

## Checkpoint

You've seen the largest and the smallest numbers. In [AR47](/tracks/arithmetic/ar47-decimals-in-words), you go back to the shop, with everything from this unit.
