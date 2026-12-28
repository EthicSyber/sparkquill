---
title: "ST3: Equal shares"
group: "Unit 1: Data"
summary: The mean is what everybody would get if all shared equally, and it's where the data balances.
---
## What you'll learn

- what the mean is, and two ways to think about it
- why the distances from the mean cancel out
- how to find a missing value

## Share it out

Five friends have read 2, 3, 5, 6 and 9 books this year. If all of them had read the same number, and just as many together, how many would that be? Put all the books on one pile, and share them out equally:

```math
\frac{2 + 3 + 5 + 6 + 9}{5} = \frac{25}{5} = 5
```

That's the **mean**. In everyday life, people call it the average.

> **mean = total ÷ how many**

For a sample, it's written $`\bar{x}`$, and people say "x bar". The Greek letter $`\sum`$ from [AT54](/tracks/algebra-2/at54-the-big-sigma) keeps the formula short:

```math
\bar{x} = \frac{\sum x}{n}
```

For a whole population, the mean is called $`\mu`$, the Greek letter mu. The calculation is the same.

## The point of balance

Think of the number line as a board without weight, and put a stone on it for each value. Where do you have to hold the board so that it stays level? At the mean.

```graph
alt: Five stones on a number line, at 2, 3, 5, 6 and at a point you can move. A line marks the mean, where the line would balance.
title: Move one stone, and the balance moves
number line: 0..15
y: -0.8..1.5
drag A = (9, 0) step 1
dots 2, 3, 5, 6, A_x
dashed segment (mean(2, 3, 5, 6, A_x), -0.3) (mean(2, 3, 5, 6, A_x), 1.2) "mean"
show "mean" = mean(2, 3, 5, 6, A_x)
```

You can check that with the distances from the mean, 5:

| Value | Away from the mean |
|---|---|
| 2 | $`-3`$ |
| 3 | $`-2`$ |
| 5 | 0 |
| 6 | 1 |
| 9 | 4 |

On the left it's 5 in all, and on the right it's 5, too. **The distances from the mean always add up to 0.** That's no accident. If you take $`\bar{x}`$ away from each of the $`n`$ values, you take away $`n \cdot \bar{x}`$, and that's exactly the total.

If you move the stone at 9 by 5 to the right, the mean moves by 1 only. The change is shared by all five.

## From the mean back to the total

The formula works backwards as well: **total = mean · how many**. That's often the way in.

*After four tests, your mean is 82. What do you need in the fifth test for a mean of 84?* You need $`5 \cdot 84 = 420`$ points in all. You have $`4 \cdot 82 = 328`$. So you need $`420 - 328 = 92`$.

> [!PITFALL]
> The mean doesn't have to be one of the values. A family can have 1.7 children on average, and no family has 1.7 children. Don't round it away: the mean is a share, not a person.

> [!TIP]
> [`mean(2, 3, 5, 6, 9)`](/math#mean%282%2C%203%2C%205%2C%206%2C%209%29) shows both steps. The balance point of a shape in [CA57](/tracks/calculus/ca57-the-point-of-balance) is the same idea with an integral.

## Practice

Find the mean.

1. 4, 8, 9
2. 10, 10, 10, 50
3. $`-3`$, 0, 1, 6
4. 2.5, 3.5, 4.5

Think with totals.

5. The mean of 6 numbers is 7. What's their total?
6. The mean of 4 numbers is 10. Three of them are 8, 9 and 11. What's the fourth?
7. Your mean in three tests is 70. What do you need in the fourth for a mean of 75?
8. The distances of four values from their mean are $`-4`$, $`-1`$ and 2, and one more. What is it?
9. Ten people have 30 dollars on average. A person with 250 dollars joins them. What's the new mean, in dollars?

:::solution Answers
1. 7
2. 20
3. 1
4. 3.5
5. 42
6. 12
7. 90
8. 3
9. 50
:::

## Self-check

> [!CHECK]
> - What does "equal shares" have to do with the mean?
> - Why do the distances from the mean add up to 0?
> - How do you get from a mean to a total?

## Checkpoint

One rich person was enough to pull the mean from 30 to 50. There's another kind of middle that doesn't let itself be pulled: [ST4](/tracks/statistics/st04-the-one-in-the-middle).
