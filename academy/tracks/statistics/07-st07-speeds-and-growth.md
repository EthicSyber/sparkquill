---
title: "ST7: Speeds and growth"
group: "Unit 1: Data"
summary: The right average is the one that gives the same result in the end.
---
## What you'll learn

- why the plain mean is wrong for growth and for speeds
- what the geometric mean and the harmonic mean are
- one question that always leads to the right average

## Up 50%, down 50%

You put 100 dollars into something. In the first year it grows by 50%, and in the second year it shrinks by 50%. The mean of $`+50\%`$ and $`-50\%`$ is 0%. So you still have 100 dollars?

```math
100 \cdot 1.5 \cdot 0.5 = 75
```

You have 75. Growth multiplies, and so adding is the wrong way to average it.

Ask instead: **which growth, the same in both years, leads to the same end?** You're looking for a factor $`m`$ with $`m \cdot m = 1.5 \cdot 0.5`$:

```math
m = \sqrt{1.5 \cdot 0.5} = \sqrt{0.75} \approx 0.866
```

So you lose about 13.4% a year on average. This is the **geometric mean**: multiply all $`n`$ factors, and take the $`n`$-th root.

> **For things that multiply, use the geometric mean of the factors.**

*A town grows by 10%, 20% and 65% in three years. By how much on average?* The factors are 1.1, 1.2 and 1.65. Their product is $`1.1 \cdot 1.2 \cdot 1.65 = 2.178`$, and its third root is about 1.296. That's about 29.6% a year, and not $`\frac{10 + 20 + 65}{3} \approx 31.7`$.

> [!PITFALL]
> Average the **factors**, not the percentages. A growth of 10% is the factor 1.1, and a loss of 10% is the factor 0.9.

## There and back

You drive 120 kilometers at 60 kilometers per hour, and the same way back at 40. What's your average speed? Not 50.

The average speed is the whole way divided by the whole time. There, you need $`\frac{120}{60} = 2`$ hours. On the way back, you need $`\frac{120}{40} = 3`$ hours. So it's

```math
\frac{240}{2 + 3} = 48
```

You spend more time at the slow speed, so it counts more. The length of the way doesn't matter. For the same way at both speeds, you can calculate directly:

```math
\frac{2}{\frac{1}{60} + \frac{1}{40}} = 48
```

This is the **harmonic mean**: divide $`n`$ by the sum of one over each value.

```graph
alt: Two speeds on a number line, one fixed at 60 and one with a slider. The average speed over the same way is always closer to the slower one.
title: The slow way counts more
number line: 0..100
y: -0.8..1.6
slider v = 40 (5..95 step 5)
point (60, 0) "there"
point (v, 0) "back"
dashed segment (2/(1/60 + 1/v), 0) (2/(1/60 + 1/v), 0.9) "average speed"
show "plain mean" = (60 + v)/2
show "average speed" = 2/(1/60 + 1/v)
```

Even if you raced back at 1000 kilometers per hour, your average couldn't get above 120. The way there has already used up the time.

## The same way, or the same time?

If you drive **one hour** at 60 and **one hour** at 40, the plain mean is right: 100 kilometers in 2 hours is 50. It depends on what's equal, the time or the way.

So don't learn the names by heart. Ask this question: **what stays the same if I replace every value by the average?** The total, the product, or the time?

| What must stay the same | Average | 40 and 60 give |
|---|---|---|
| the total | the plain mean | 50 |
| the product | the geometric mean | about 49 |
| the time for the same ways | the harmonic mean | 48 |

For numbers above 0, the order is always the same: the harmonic mean is the smallest and the plain mean is the largest. They're only equal if all the values are.

> [!TIP]
> [`geomean(1.1, 1.2, 1.65)`](/math#geomean%281.1%2C%201.2%2C%201.65%29) and [`harmean(60, 40)`](/math#harmean%2860%2C%2040%29) do the work.

## Practice

1. Something grows by the factor 2 in one year and by the factor 8 in the next. What's the mean factor?
2. A price doubles, and then it halves. What's the mean factor?
3. Something grows by 44% in two years. By how many percent a year is that?
4. Find the geometric mean of 4 and 25.
5. You walk up a hill at 2 kilometers per hour, and down the same way at 6. What's your average speed, in kilometers per hour?
6. You walk for one hour at 2 kilometers per hour, and for one hour at 6. What's your average speed, in kilometers per hour?
7. Find the harmonic mean of 3 and 6.
8. You buy gas for 20 dollars at 2 dollars a liter, and for 20 dollars at 1 dollar a liter. What did a liter cost on average? Write it as a fraction.
9. A stock falls by 20%. By how many percent does it have to rise to be back where it was?

:::solution Answers
1. 4
2. 1
3. 20%, because $`1.2 \cdot 1.2 = 1.44`$.
4. 10
5. 3
6. 4
7. 4
8. $`\frac{4}{3}`$ dollars: 40 dollars for 30 liters
9. 25%, because $`0.8 \cdot 1.25 = 1`$.
:::

## Self-check

> [!CHECK]
> - Why does "plus 50%, minus 50%" not end where it started?
> - When is the plain mean of two speeds right?
> - Which question leads you to the right average?

## Checkpoint

You can say where the middle is, in more than one way. But a river that's one meter deep on average can still be dangerous. How far do the values spread? [ST8](/tracks/statistics/st08-four-quarters).
