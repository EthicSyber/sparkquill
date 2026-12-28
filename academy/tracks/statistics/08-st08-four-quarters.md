---
title: "ST8: Four quarters"
group: "Unit 1: Data"
summary: Three cuts divide a list in order into four parts with the same number of values.
---
## What you'll learn

- how to describe spread with the range and the interquartile range
- how to find quartiles
- what a percentile says

## The middle isn't enough

Two towns have a mean temperature of 15°C. In the first one, it's between 12 and 18 degrees all year. In the second, it's between $`-20`$ and 40. You wouldn't pack the same suitcase. Besides the middle, you need to know the **spread**.

The simplest measure is the **range**: the highest value minus the lowest. For the towns, it's $`18 - 12 = 6`$ and $`40 - (-20) = 60`$. But the range only looks at two values, and those are the strangest ones. One outlier is enough to spoil it.

## Cut it into quarters

The median cuts a list in order into two halves. Cut each half in the middle again, and you have four quarters. The cuts are the **quartiles**.

12 people run a race. These are their minutes, in order:

> 12, 14, 16, 18, 20, 22, 24, 28, 30, 34, 41, 59

- The **median** is halfway between 22 and 24, so it's 23.
- The lower half is 12, 14, 16, 18, 20, 22. Its middle is 17. That's the **first quartile**, $`Q_1`$.
- The upper half is 24, 28, 30, 34, 41, 59. Its middle is 32. That's the **third quartile**, $`Q_3`$.

A quarter of the runners need less than 17 minutes, and a quarter need more than 32.

```graph
alt: Twelve dots on a number line and three dashed lines between them, at 17, 23 and 32. There are three dots in each of the four parts.
title: Three runners in each quarter
number line: 8..64
y: -0.8..1.6
dots 12, 14, 16, 18, 20, 22, 24, 28, 30, 34, 41, 59
dashed segment (17, 0) (17, 1.1) "Q1"
dashed segment (23, 0) (23, 1.1) "median"
dashed segment (32, 0) (32, 1.1) "Q3"
```

Together with the lowest and the highest value, you have the **five-number summary**: 12, 17, 23, 32, 59.

With an odd number of values, the median is one of them. Leave it out of both halves. In 1, 3, 4, 7, 9, 10, 15 the median is 7, the lower half is 1, 3, 4 with $`Q_1 = 3`$, and the upper half is 9, 10, 15 with $`Q_3 = 10`$.

> [!NOTE]
> There's more than one rule for quartiles. Some books keep the median in both halves, and spreadsheets calculate a value in between. For long lists, the results are nearly the same. This track always leaves the median out.

## The middle half

The distance from $`Q_1`$ to $`Q_3`$ is the **interquartile range**, or IQR:

```math
\text{IQR} = Q_3 - Q_1 = 32 - 17 = 15
```

The middle half of the runners fits into a stretch of 15 minutes. The slowest runner could need two hours, and the IQR would stay the same. So the IQR goes with the median: both are resistant.

## Percentiles

Quartiles cut into four parts. **Percentiles** cut into a hundred. A value is at the 90th percentile if at least 90% of all values are at or below it.

*What's the 80th percentile of the runners?* 80% of 12 is 9.6. You need at least that many, so round up and count to the 10th value: 34 minutes.

If a child is at the 70th percentile for height, 70% of the children of that age are as tall or shorter. It has nothing to do with 70% of a size, and it isn't a grade.

> [!PITFALL]
> The third quartile isn't "three quarters of the highest value". Quartiles count people, not minutes. Three quarters of 59 would be 44, but $`Q_3`$ is 32.

> [!TIP]
> [`quartiles(12, 14, 16, 18, 20, 22, 24, 28, 30, 34, 41, 59)`](/math#quartiles%2812%2C%2014%2C%2016%2C%2018%2C%2020%2C%2022%2C%2024%2C%2028%2C%2030%2C%2034%2C%2041%2C%2059%29), [`iqr(1, 3, 4, 7, 9, 10, 15)`](/math#iqr%281%2C%203%2C%204%2C%207%2C%209%2C%2010%2C%2015%29) and `percentile([12, 14, 16, 18, 20, 22, 24, 28, 30, 34, 41, 59], 80)` ([try it](/math#percentile%28%5B12%2C%2014%2C%2016%2C%2018%2C%2020%2C%2022%2C%2024%2C%2028%2C%2030%2C%2034%2C%2041%2C%2059%5D%2C%2080%29)) show each step.

## Practice

Take the list 2, 5, 6, 8, 9, 11, 14, 20.

1. What's the range?
2. What's the median?
3. What's the first quartile?
4. What's the third quartile?
5. What's the IQR?

Now take 3, 4, 6, 10, 11.

6. What's the first quartile?
7. What's the third quartile?

Think it through.

8. In a list of 200 different values, how many are above the third quartile?
9. What's the 25th percentile of 10, 20, 30, 40, 50, 60, 70, 80?
10. The highest value of a long list gets twice as large. Does the IQR change?

:::solution Answers
1. 18
2. 8.5
3. 5.5
4. 12.5
5. 7
6. 3.5
7. 10.5
8. 50
9. 20
10. No
:::

## Self-check

> [!CHECK]
> - What are the five numbers of the summary?
> - What does the IQR measure, and why does an outlier leave it alone?
> - What does "at the 90th percentile" mean?

## Checkpoint

Five numbers can be drawn as one small box: [ST9](/tracks/statistics/st09-boxes-and-strangers).
