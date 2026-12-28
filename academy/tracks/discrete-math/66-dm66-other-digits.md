---
title: "DM66: Other digits"
group: "Unit 5: Whole numbers and primes"
summary: Two, ten or sixteen digits: the number stays the same, only its name changes.
---
## What you'll learn

- what the digits of a number stand for
- how to go from one base to another
- why computers use 2 and people who work with them use 16

## What 345 means

```math
345 = 3 \cdot 10^2 + 4 \cdot 10^1 + 5 \cdot 10^0
```

There's nothing special about 10, except that you have ten fingers. Take any **base** $`b`$ from 2 on. Then you need the digits from 0 to $`b - 1`$, and each place is worth $`b`$ times as much as the one to its right.

With base 2, there are only the digits 0 and 1. That's **binary**:

```math
1101_2 = 1 \cdot 2^3 + 1 \cdot 2^2 + 0 \cdot 2^1 + 1 \cdot 2^0 = 8 + 4 + 0 + 1 = 13
```

The small 2 tells you the base. Without it, you'd read "one thousand one hundred and one".

## From ten to another base

The last digit is the rest. That's all you need to know:

| Divide by 2 | Quotient | Rest |
|---|---|---|
| 13 | 6 | 1 |
| 6 | 3 | 0 |
| 3 | 1 | 1 |
| 1 | 0 | 1 |

Read the rests from the **bottom** to the top: 1101.

> *Why does it work?* If $`n = d_k b^k + \dots + d_1 b + d_0`$, then everything except for $`d_0`$ is a multiple of $`b`$. So $`d_0`$ is the rest, and the quotient is the same number without its last digit. Go on with that. The rest from [DM65](/tracks/discrete-math/dm65-whats-left-over) is the only one possible, so there's only one way to write $`n`$ in base $`b`$. ∎

## Sixteen digits

Binary numbers get long. So people write them in base 16, **hexadecimal**. It needs six more digits: A is 10, B is 11, C is 12, D is 13, E is 14 and F is 15.

```math
\text{2F}_{16} = 2 \cdot 16 + 15 = 47
```

The nice thing: $`16 = 2^4`$, so one hexadecimal digit is exactly four binary ones. You can translate digit by digit, without any division: 2 is 0010, F is 1111, so $`\text{2F}_{16} = 0010\,1111_2`$.

One byte has 8 binary digits, so it's two hexadecimal ones, from 00 to FF. That's 0 to 255. You've seen it in colors: `#FF8000` is 255 red, 128 green and 0 blue. And in IPv6 addresses, and in the MAC address of your network card.

## How long is a number?

With $`k`$ digits in base $`b`$, there are $`b^k`$ numbers, by the product rule: from 0 to $`b^k - 1`$. So 10 binary digits reach up to $`2^{10} - 1 = 1023`$. A number with 100 decimal digits has about 333 binary ones, because $`2^{10}`$ is a bit more than $`10^3`$.

> [!PITFALL]
> $`10_{16}`$ isn't ten. In every base $`b`$, "10" means $`b`$ itself. So $`10_{16} = 16`$ and $`10_2 = 2`$.

## Tests in other bases

The test for 9 works because $`10 - 1 = 9`$. In base 16, the sum of the digits tells you about 15, and in base $`b`$ about $`b - 1`$. So what looks like magic in base 10 is only a property of the base.

> [!TIP]
> `base(47, 16)` ([try it](/math#base%2847%2C%2016%29)) and `base(13, 2)` ([try it](/math#base%2813%2C%202%29)) show each step.

## Practice

Write it in base 10:

1. $`10110_2`$
2. $`\text{A7}_{16}`$
3. $`243_5`$

Write it in the other base:

4. 25 in base 2
5. 200 in base 16
6. 100 in base 7

Think:

7. How many numbers can you write with 6 binary digits?
8. A number in binary ends in 000. Which is the largest power of 2 that divides it for sure?
9. In which base is 10 written as 13?

:::solution Answers
1. $`22`$, because $`16 + 4 + 2 = 22`$.
2. $`167`$, because $`10 \cdot 16 + 7 = 167`$.
3. $`73`$, because $`2 \cdot 25 + 4 \cdot 5 + 3 = 73`$.
4. $`11001`$, because $`25 = 16 + 8 + 1`$.
5. C8, because $`200 = 12 \cdot 16 + 8`$.
6. $`202`$, because $`100 = 2 \cdot 49 + 2`$.
7. $`64`$, because $`2^6 = 64`$.
8. $`8`$, because $`2^3 = 8`$.
9. $`7`$, because $`1 \cdot 7 + 3 = 10`$.
:::

## Self-check

> [!CHECK]
> - Why is the last digit a rest?
> - Why can you translate between base 2 and base 16 digit by digit?
> - What does "10" mean in base $`b`$?

## Checkpoint

You can divide with a rest. More than 2000 years ago, Euclid noticed that you should do it **again** with the rest. [DM67](/tracks/discrete-math/dm67-euclids-shortcut) shows what comes out.
