---
title: "AR12: Digit by digit"
group: "Unit 1: Whole numbers"
summary: Long division shares out the big bundles first, and breaks what's left into smaller ones.
---
## What you'll learn

- how to divide a long number, and what each step means
- when a 0 belongs in the answer
- how to check it

## Share the big bundles first

Three friends find 741 euros: 7 bills of 100, 4 of 10, and 1 coin. How do they share?

1. **Hundreds.** 7 bills for 3 people: 2 each, and 1 is left. Nobody tears it apart. They change it into 10 tens.
2. **Tens.** 10 and the 4 they had are 14. 4 each, and 2 are left. Change them into 20 coins.
3. **Ones.** 20 and 1 are 21. 7 each, and nothing is left.

So everybody gets 247. That's long division. On paper, it's the same story without the friends:

| | You have | 3 goes in | Take away | Left |
|---|---|---|---|---|
| hundreds | 7 | 2 | 6 | 1 |
| tens | 14 | 4 | 12 | 2 |
| ones | 21 | 7 | 21 | 0 |

Read the answer from the third column, from top to bottom: 247.

> [!NOTE]
> The same four moves, again and again:
> 1. **Divide**: how often does it go in?
> 2. **Multiply**: how much does that use up?
> 3. **Subtract**: what's left?
> 4. **Bring down** the next digit, and put it behind what's left.
>
> Stop when there's no digit left to bring down.

It's the only one of the four operations that starts at the **left**. What's left over there can still be broken into smaller pieces. The other way around, that wouldn't work.

## The zero that people forget

*$`1224 \div 12`$.* 12 doesn't go into 1, so start with 12.

- 12 goes into 12 **once**. 0 is left.
- Bring down the 2. 12 goes into 2 **0 times**. Write the 0!
- Bring down the 4. 12 goes into 24 **2 times**.

The answer is 102. Without the 0, you'd have 12, and that's far too small.

> [!PITFALL]
> After you start, **every digit that you bring down gives one digit of the answer**, even if it's a 0. An estimate helps: $`1200 \div 12 = 100`$, so the answer needs three digits.

## With two digits

If you divide by a number such as 23, there's no table for it. So guess with round numbers, try it, and correct it.

*$`851 \div 23`$.* How often does 23 go into 85? About as often as 20 into 85, so 4 times. But $`4 \times 23 = 92`$ is too much. So 3 times: $`85 - 69 = 16`$. Bring down the 1. How often does 23 go into 161? 20 goes into 160 8 times, but $`8 \times 23 = 184`$ is too much. $`7 \times 23 = 161`$. The answer is 37.

A wrong guess isn't a mistake. If what's left is larger than the number you divide by, guess higher. If you can't take it away, guess lower.

## Is it right?

Multiply back, and add the rest. $`7384 \div 6`$ is 1,230 with the rest 4, because

```math
1230 \times 6 + 4 = 7384
```

> [!TIP]
> `longdiv(7384, 6)` ([try it](/math#longdiv%287384%2C%206%29)) shows every move, and the check at the end.

## Practice

Do them on paper.

1. $`96 \div 4`$
2. $`735 \div 5`$
3. $`618 \div 6`$
4. $`2912 \div 8`$
5. What's the rest of $`1000 \div 7`$?
6. $`3672 \div 12`$
7. $`868 \div 31`$
8. How many digits does the answer of $`45000 \div 9`$ have?
9. 365 days are how many full weeks?

:::solution Answers
1. $`24`$
2. $`147`$: 5, then 23, then 35.
3. $`103`$. 6 doesn't go into the 1, so there's a 0 in the middle.
4. $`364`$: 29, then 51, then 32.
5. $`6`$. $`142 \times 7 = 994`$.
6. $`306`$. 36, then 7 with a 0, then 72.
7. $`28`$: $`2 \times 31 = 62`$, 24 is left, and $`248 = 8 \times 31`$.
8. $`4`$. It's 5,000.
9. $`52`$, and 1 day is left. That's why your birthday moves by one weekday each year, or by two after a February 29.
:::

## Self-check

> [!CHECK]
> - Why does long division start at the left?
> - When do you write a 0 in the answer?
> - 500 divided by 7 is 71 with the rest 3. How do you check that?

## Checkpoint

You have all four operations now. As soon as two of them stand in one line, a new question comes up: which one is first? [AR13](/tracks/arithmetic/ar13-what-comes-first)
