---
title: "ST15: The whole story"
group: "Unit 1: Data"
summary: Look, find the middle, measure the spread, check the strangers, and then say it in words.
---
## What you'll learn

- a plan for any list of numbers
- which numbers belong together
- what the next unit is about

## Two bus lines

You can take the bus with the number 1 or with the number 2. For twelve days, you write down how many minutes late each one is.

- **Line 1:** 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 29
- **Line 2:** 3, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 7

"Both are 5 minutes late on average", says the bus company. That's true. Is it the whole story?

## Step 1: Look

```graph
alt: Dots and a box plot for both lines. Line 1 has most of its dots between 0 and 6, and one far out at 29. Line 2 has all of its dots between 3 and 7.
title: Minutes late
number line: -1..31
y: -0.8..4.6
dots 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 29
boxplot 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 29 at 1.3 "line 1"
boxplot 3, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 7 at 2.8 "line 2"
```

One day stands out: 29 minutes, on line 1.

## Step 2: The middle

For both lines, the total is 60, so the mean is $`\frac{60}{12} = 5`$. The median of line 1 is 3, and the median of line 2 is 5. In line 1, the mean is larger than the median. It's skewed to the right.

## Step 3: The spread

| | Line 1 | Line 2 |
|---|---|---|
| Quartiles | 1.5 and 4.5 | 4.5 and 5.5 |
| IQR | 3 | 1 |
| Standard deviation | about 7.4 | 1 |

Line 2 is late in the same way every day. Line 1 isn't.

## Step 4: The strangers

For line 1, the upper fence is at $`4.5 + 1.5 \cdot 3 = 9`$, and 29 is far beyond it. You ask, and you hear that there was an accident on that day. It's a real value, so it stays in the list. But you may also say how it looks without it: then the mean is $`\frac{31}{11} \approx 2.8`$.

## Step 5: Say it

*"Line 1 is usually about 3 minutes late, but once in twelve days it was nearly half an hour. Line 2 is 5 minutes late, and you can rely on it."*

This sentence is worth more than any single number. Which line is better? If you have to catch a train, take line 2, and leave 7 minutes earlier. If you just want to get home, take line 1. **Statistics doesn't decide for you. It tells you what you're deciding about.**

## Numbers that belong together

| Shape | Middle | Spread |
|---|---|---|
| symmetric, no strangers | mean | standard deviation |
| skewed, or with strangers | median | IQR |
| categories | mode | none |

Don't mix the pairs. And whichever you take, draw a picture first. In 1973, Francis Anscombe published four sets of data that have the same means, the same variances and the same line of best fit, and look completely different when you draw them.

## All the formulas of this unit

| What | How |
|---|---|
| Mean | total ÷ how many |
| Weighted mean | total of value · weight ÷ total of the weights |
| Geometric mean | $`n`$-th root of the product |
| Harmonic mean | $`n`$ ÷ sum of one over each value |
| Median | the middle of the list in order |
| IQR | $`Q_3 - Q_1`$ |
| Fences | $`Q_1 - 1.5 \cdot \text{IQR}`$ and $`Q_3 + 1.5 \cdot \text{IQR}`$ |
| Variance of everybody | sum of the squared distances ÷ $`N`$ |
| Variance of a sample | sum of the squared distances ÷ $`(n - 1)`$ |
| z-score | (value − mean) ÷ standard deviation |

> [!TIP]
> [`summary(0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 6, 29)`](/math#summary%280%2C%201%2C%201%2C%202%2C%202%2C%203%2C%203%2C%204%2C%204%2C%205%2C%206%2C%2029%29) does steps 2 to 4 at once, and "Draw the graph" does step 1. Step 5 is up to you.

## Practice

Take the list 4, 5, 5, 6, 7, 9, 20.

1. What's the mean?
2. What's the median?
3. What's the mode?
4. What are the first and the third quartile?
5. Which values are outliers?
6. Which middle describes this list better?

Now a mix of everything.

7. A sample of 9 values has squared distances from the mean that add up to 72. What's its standard deviation?
8. A list has the mean 12 and the standard deviation 3. What's the z-score of 18?
9. 40 people wait 6 minutes on average, and 10 people wait 11 minutes on average. What's the mean of all 50, in minutes?
10. All prices rise by 10%. By how many percent does their standard deviation rise?

:::solution Answers
1. 8
2. 6
3. 5
4. 5 and 9
5. 20
6. The median
7. 3
8. 2
9. 7
10. 10%
:::

## Self-check

> [!CHECK]
> - What are the five steps?
> - Which measure of spread goes with the median?
> - What can a picture show that no number of this unit does?

## Checkpoint

So far, everything has already happened, and you've described it. But will the bus be late tomorrow? Nobody knows, and yet you can say something sensible about it. That's the subject of the next unit: chance.
