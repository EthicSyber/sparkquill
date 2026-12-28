---
title: "ST58: When you don't know the spread"
group: "Unit 4: Samples and estimates"
summary: A brewer, five barrels, and a curve with thicker tails.
---
## What you'll learn

- why 1.96 is too small for small samples
- how to use the t distribution
- when a small sample is good enough

## A problem with beer

Around 1900, William Gosset worked for the Guinness brewery in Dublin. He had to judge barley and beer from only a few tests, because each one was expensive. With so few values, he noticed, his intervals missed far more often than 5% of the time.

The reason: he didn't know $`\sigma`$, and took the standard deviation $`s`$ of his sample instead. With 1000 values, that's nearly the same. With 5 values, $`s`$ is a wild guess. If it's too small by luck, the net is too narrow. So you're unsure twice: about the mean, and about the spread.

Gosset worked out what to do. The brewery didn't let him use his name, so in 1908 he published it as "Student".

## A bell with thicker tails

> **If you use $`s`$ instead of $`\sigma`$, take the t distribution with $`n - 1`$ degrees of freedom instead of the bell curve.**

The **degrees of freedom** are the $`n - 1`$ from [ST11](/tracks/statistics/st11-one-less). With few of them, the tails are thick. With more, the curve turns into the bell.

```graph
alt: Two curves around 0: a bell curve, and a t curve that's lower in the middle and higher in the tails. A slider changes the degrees of freedom from 1 to 40, and the t curve moves closer and closer to the bell.
title: A t curve, and the bell
x: -5..5
y: -0.03..0.45
slider d = 2 (1..40)
bell 0, 1
student d from -1.96 to 1.96 "t curve between -1.96 and 1.96"
```

Between $`-1.96`$ and 1.96, the bell has 95%. The t curve with 2 degrees of freedom has only 81%. So you must go further out:

| Values | 2 | 3 | 5 | 10 | 20 | 30 | 100 | endless |
|---|---|---|---|---|---|---|---|---|
| Degrees of freedom | 1 | 2 | 4 | 9 | 19 | 29 | 99 | |
| $`t`$ for 95% | 12.71 | 4.303 | 2.776 | 2.262 | 2.093 | 2.045 | 1.984 | 1.96 |

From about 30 values on, there's hardly a difference. With two values, there's a huge one.

## Five trips

*Five trips to work took 12, 15, 11, 14 and 13 minutes. How long does it take on average?*

1. The mean is 13, and $`s = \sqrt{\frac{10}{4}} \approx 1.581`$.
2. The standard error: $`\frac{1.581}{\sqrt{5}} \approx 0.707`$
3. Four degrees of freedom, so $`t = 2.776`$. The margin: $`2.776 \cdot 0.707 \approx 1.963`$
4. The net: from 11.04 to 14.96 minutes

With 1.96, you'd have got a margin of 1.39, and too much confidence.

## What a small sample needs

The t distribution fixes the problem with the spread. But it still expects that the single values come from something like a bell curve. With 5 values and one wild outlier, no formula helps. With 40 values, the central limit theorem takes care of the shape.

> [!PITFALL]
> Use $`n - 1`$ for the degrees of freedom, and $`n`$ for the root. Five values: $`t`$ with **4**, but $`\sqrt{5}`$.

> [!TIP]
> Give your list to `tinterval([12, 15, 11, 14, 13])` ([try it](/math#tinterval%28%5B12%2C%2015%2C%2011%2C%2014%2C%2013%5D%29)). If you only know the mean, the standard deviation and the number, write [`tinterval(40, 10, 25)`](/math#tinterval%2840%2C%2010%2C%2025%29). And [`tinv(0.975, 4)`](/math#tinv%280.975%2C%204%29) finds the 2.776.

## Practice

Three values: 4, 6 and 8.

1. What's the mean?
2. What's the standard deviation of the sample?
3. How many degrees of freedom are there?
4. How large is the margin of error for 95%? Use $`t = 4.303`$, and round to two decimals.
5. What would the margin be with 1.96? Round to two decimals.

25 people sleep 40 hours in a work week on average, with $`s = 10`$.

6. What's the standard error?
7. For 24 degrees of freedom, $`t = 2.064`$. Where does the 95% interval begin? Round to two decimals.

Think it through.

8. For 1000 values, are the t distribution and the bell curve nearly the same?
9. One sample has 5 values, and another one has 10. Both have the same mean and the same $`s`$. Which one has the wider interval, the one with 5 or the one with 10?

:::solution Answers
1. 6
2. 2
3. 2
4. 4.97
5. 2.26
6. 2
7. 35.87
8. Yes
9. 5
:::

## Self-check

> [!CHECK]
> - Why is 1.96 too small if you have only a few values?
> - How many degrees of freedom do 12 values have?
> - What happens to the t curve with more and more values?

## Checkpoint

One group is done. But the most interesting questions compare two. [ST59](/tracks/statistics/st59-is-there-a-difference).
