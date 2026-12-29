---
title: "NM5: Sixty-four bits"
group: "Unit 1: Rounding and errors"
summary: Zeros and ones in 64 boxes: look inside a number that a computer keeps.
---
## What you'll learn

- how a number is packed into 64 bits
- where the 16 digits come from
- how large and how small a number can get

## Three parts in one box

Nearly all computers agree on how to store a number with a point. The rule is called IEEE 754, it's from 1985, and the usual size is **64 bits**: 64 places with a 0 or a 1. They're split up like this:

| Part | Bits | What it says |
|---|---|---|
| Sign | 1 | 0 for plus, 1 for minus |
| Exponent | 11 | where the point belongs |
| Digits | 52 | the digits after the first one |

As with your toy machine, the number is written with one digit in front of the point. In base 2, that digit can only be a 1. So it isn't even stored, and you get one digit for free:

> **A stored number is $`\pm 1.\text{digits} \cdot 2^e`$, with 52 digits in base 2 after the point.**

## Let's store 0.1

First, write 0.1 as a number from 1 to 2, times a power of two. Double until you get there:

```math
0.1 \to 0.2 \to 0.4 \to 0.8 \to 1.6
```

That's four times, so $`0.1 = 1.6 \cdot 2^{-4}`$.

- The **sign** is 0.
- The **exponent** is $`-4`$. To avoid minus signs, the computer adds 1023 and stores 1019, which is `01111111011`.
- The **digits** of 1.6 are `1.100110011…`, without end. The computer keeps 52 of them and rounds the last one.

What's left is 0.1000000000000000055511151231257827…, the number from the first lesson. It's too large by about $`5.6 \cdot 10^{-18}`$.

## How many digits is that?

With the free one, there are 53 digits in base 2. How many are that in base 10? $`2^{53}`$ is about $`9 \cdot 10^{15}`$, a number with 16 digits. So a computer keeps between 15 and 17 of the digits that you know.

There's also a smaller size with 32 bits, for graphics and sensors. It has 23 bits for the digits, and that's about 7 of ours. In machine learning, even 16 or 8 bits can be enough: there, being fast is worth more than being exact.

## The ends

The exponent goes from $`-1022`$ to $`1023`$. So the largest number is just below $`2^{1024}`$, about $`1.8 \cdot 10^{308}`$. In the whole universe that we can see, there are only about $`10^{80}`$ atoms, so that's enough room.

What happens beyond? The computer gives up and says **inf**, for infinity. And if a calculation makes no sense, like infinity minus infinity, it says **nan**: "not a number". You'll meet both again in [NM15](/tracks/numerical-methods/nm15-check-what-you-get).

> [!NOTE]
> The exponents 0 and 2047 are kept for special cases: for 0 itself, for inf, for nan, and for a few numbers very close to 0 that have fewer digits.

> [!TIP]
> `stored(0.1)` ([try it](/math#stored%280.1%29)) shows all 64 bits. Try `stored(0.75)` ([try it](/math#stored%280.75%29)), too, and find the two ones.

## Practice

1. How many bits does the sign need?
2. Write 6 as a number from 1 to 2, times a power of two. What's the exponent?
3. What's the exponent of 0.75?
4. Which number does the computer store for the exponent 3, after adding 1023?
5. A stored exponent is 1020. What's the real one?
6. The sign is 1, the real exponent is 1, and the digits are `1000…`. Which number is that?
7. Can a computer store $`2^{60}`$ exactly?
8. Can it store 0.3 exactly?
9. What does a computer say if you multiply $`10^{200}`$ by $`10^{200}`$?

:::solution Answers
1. $`1`$. There are only two signs.
2. $`2`$. $`6 = 1.5 \cdot 2^2`$
3. $`-1`$. $`0.75 = 1.5 \cdot 2^{-1}`$
4. $`1026`$. $`3 + 1023`$
5. $`-3`$. $`1020 - 1023`$
6. $`-3`$. It's $`-1.5 \cdot 2^1`$, because `1.1` is one and a half.
7. Yes. It's $`1 \cdot 2^{60}`$, and all the digits after the point are 0.
8. No. $`\frac{3}{10}`$ has a 5 in the bottom, so its digits never end.
9. inf. $`10^{400}`$ is far above the largest number.
:::

## Self-check

> [!CHECK]
> - What are the three parts of a stored number?
> - Why isn't the first digit stored?
> - Where do the 16 digits come from?

## Checkpoint

There are gaps between the numbers of a computer. How wide are they? [NM6](/tracks/numerical-methods/nm06-gaps-between-numbers).
