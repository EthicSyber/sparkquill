---
title: "NM3: Base two, after the point"
group: "Unit 1: Rounding and errors"
summary: Halves, quarters, eighths: how a computer writes fractions, and why 0.1 never ends.
---
## What you'll learn

- how to read a number in base 2 with digits after the point
- how to turn a fraction into base 2
- which fractions end, and which ones go on forever

## Places after the point

In base 10, each place after the point is worth a tenth of the one before: 0.375 is 3 tenths, 7 hundredths and 5 thousandths. You know whole numbers in base 2 from [DM66](/tracks/discrete-math/dm66-other-digits) or from computers: the places are worth 1, 2, 4, 8 and so on. After the point, it goes on in the same way, with halves:

| Place | 4 | 2 | 1 | . | 1/2 | 1/4 | 1/8 |
|---|---|---|---|---|---|---|---|
| Digit | 1 | 0 | 1 | . | 0 | 1 | 1 |

So `101.011` in base 2 is

```math
4 + 1 + \frac{1}{4} + \frac{1}{8} = 5.375
```

## The other way: double it

How do you write 0.375 in base 2? Double it, again and again. Each time, what's in front of the point is your next digit:

1. $`2 \cdot 0.375 = 0.75`$. In front of the point is a **0**.
2. $`2 \cdot 0.75 = 1.5`$. A **1**. Take it away, and 0.5 is left.
3. $`2 \cdot 0.5 = 1`$. A **1**, and nothing is left.

So 0.375 is `0.011`. It works because doubling moves the point by one place, as times ten does in base 10.

## Now one tenth

| Left | Doubled | Digit |
|---|---|---|
| 0.1 | 0.2 | 0 |
| 0.2 | 0.4 | 0 |
| 0.4 | 0.8 | 0 |
| 0.8 | 1.6 | 1 |
| 0.6 | 1.2 | 1 |
| 0.2 | | |

Stop. 0.2 was there before, so from here on, everything repeats: `0.0001100110011…`, without end.

> **One tenth has no end in base 2, just as one third has no end in base 10.**

That's the whole secret of $`0.1 + 0.2`$. The computer has to stop somewhere, and what it keeps isn't quite 0.1.

## Which fractions end?

In base 10, a fraction ends if its bottom only has the primes 2 and 5 in it, because 10 is $`2 \cdot 5`$. In base 2, there's only the 2:

> **In base 2, a shortened fraction ends if its bottom is 1, 2, 4, 8, 16 and so on.**

So $`\frac{5}{8}`$ ends and $`\frac{1}{5}`$ doesn't. Of the prices from 0.01 to 0.99, only three end: 0.25, 0.50 and 0.75. All the others are stored a tiny bit wrong. That's why programs that handle money count whole cents.

> [!PITFALL]
> Whatever ends in base 2 also ends in base 10, because each half can be written as five tenths. The other direction is wrong, and that's the direction you type your numbers in.

> [!TIP]
> `binary(0.1)` ([try it](/math#binary%280.1%29)) doubles for you until something repeats. `frombinary(101.011)` ([try it](/math#frombinary%28101.011%29)) goes back.

## Practice

1. How much is `0.1` in base 2, as a decimal?
2. How much is `11.01`?
3. How much is `0.111`?
4. Write 0.625 in base 2.
5. Write 6.5 in base 2.
6. Write $`\frac{3}{16}`$ in base 2.
7. Does $`\frac{7}{20}`$ end in base 2?
8. Does $`\frac{9}{12}`$ end in base 2?
9. In base 2, one third is `0.010101…`. How much are the first four digits after the point worth, as a fraction?

:::solution Answers
1. $`0.5`$. The first place after the point is worth a half.
2. $`3.25`$. $`2 + 1 + \frac{1}{4}`$
3. $`0.875`$. $`\frac{1}{2} + \frac{1}{4} + \frac{1}{8}`$
4. `0.101`. Doubling gives 1.25, 0.5 and 1.
5. `110.1`. 6 is `110`, and the half is `0.1`.
6. `0.0011`. $`\frac{3}{16} = \frac{1}{8} + \frac{1}{16}`$
7. No. There's a 5 in the bottom.
8. Yes. Shortened, it's $`\frac{3}{4}`$.
9. $`\frac{5}{16}`$. $`\frac{1}{4} + \frac{1}{16}`$
:::

## Self-check

> [!CHECK]
> - What are the places after the point worth in base 2?
> - Why does doubling find the digits?
> - Which prices does a computer store exactly?

## Checkpoint

You know why digits get lost. To see what that does to a calculation, build a small machine that keeps only four of them. [NM4](/tracks/numerical-methods/nm04-a-machine-with-four-digits).
