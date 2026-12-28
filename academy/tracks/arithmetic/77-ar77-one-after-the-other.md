---
title: "AR77: One after the other"
group: "Unit 5: Ratios and percentages"
summary: 20% up and 20% down: are you back where you started? No, and you'll know why.
---
## What you'll learn

- how to deal with several changes in a row
- why percentages can't be added
- how to compare offers with two discounts

## Not back home

*A bike costs 500 euros. The shop puts the price up by 20%, and later takes 20% off. What does it cost now?*

- Up: $`500 \times 1.2 = 600`$ euros
- Down: $`600 \times 0.8 = 480`$ euros

It's cheaper than before! The first 20% were taken from 500 euros, and the second 20% from 600 euros. That's more money.

> [!NOTE]
> Percentages in a row are **multiplied, not added**. Every change has its own 100%.

## All in one number

You can multiply the factors first:

```math
1.2 \times 0.8 = 0.96
```

0.96 means that 96% are left. So altogether, it's 4% less. And that's true for every price, not only for 500 euros.

| Changes | Factors | Together | Altogether |
|---|---|---|---|
| 20% up, 20% down | 1.2 × 0.8 | 0.96 | 4% less |
| 10% up, 10% up | 1.1 × 1.1 | 1.21 | 21% more |
| 50% off, 20% off | 0.5 × 0.8 | 0.4 | 60% less |
| 25% up, 20% down | 1.25 × 0.8 | 1 | no change |

> [!PITFALL]
> "50% off, and another 20% off on top!" isn't 70% off. The 20% count only for the half that's left. It's 60% off.

## The order doesn't matter

*Does the shop take the discount first, or add the tax first?* You pay the same:

```math
100 \times 0.9 \times 1.2 = 100 \times 1.2 \times 0.9 = 108
```

It's a product, and you may swap the numbers.

## Undo it

What undoes 25% more? Not 25% less. You multiplied by 1.25, so you have to divide by 1.25. And $`1 \div 1.25 = 0.8`$: that's 20% less.

What undoes 50% off? $`1 \div 0.5 = 2`$: 100% more. If your savings lose half, they have to **double** to get back.

> [!TIP]
> `afterpercent(500, 20, -20)` ([try it](/math#afterpercent%28500%2C%2020%2C%20-20%29)) shows every step, and what it comes to altogether.

## Practice

Find the new number:

1. 200, up by 10%, then down by 10%
2. 80, up by 50%, then up by 25%
3. 1000, down by 20%, then down by 5%

How many percent is it altogether? Write a minus if it gets less.

4. Up by 30%, then down by 30%
5. Down by 40%, then down by 50%
6. Up by 60%, then down by 25%
7. Up by 100%, three times in a row

Find the number of percent:

8. A shirt is 60% off. How many percent does the price have to go up, to be back where it was?
9. A price went up by 25%. How many percent does it have to go down, to be back where it was?

:::solution Answers
1. $`198`$: 220, and then 22 less
2. $`150`$: 120, and then a quarter more
3. $`760`$: 800, and then 40 less
4. $`-9\%`$: $`1.3 \times 0.7 = 0.91`$
5. $`-70\%`$: $`0.6 \times 0.5 = 0.3`$
6. $`20\%`$: $`1.6 \times 0.75 = 1.2`$
7. $`700\%`$: $`2 \times 2 \times 2 = 8`$ times as much, so 7 times more
8. $`150\%`$: $`1 \div 0.4 = 2.5`$
9. $`20\%`$: $`1 \div 1.25 = 0.8`$
:::

## Self-check

> [!CHECK]
> - Why aren't 20% up and 20% down the same as nothing?
> - Is 50% off and another 20% off the same as 70% off?
> - What undoes "50% off"?

## Checkpoint

The same percentage, again and again, does something surprising. Watch money grow in [AR78](/tracks/arithmetic/ar78-interest-on-interest).
