---
title: "ST6: Some count more"
group: "Unit 1: Data"
summary: When values don't count equally, each one gets a weight.
---
## What you'll learn

- what a weighted mean is
- how to join the means of two groups
- why the mean of the means is usually wrong

## Weights

Your final grade is made of homework, a project and an exam. The exam counts 50%, the project 30% and the homework 20%. You have 90 points for the homework, 80 for the project and 70 for the exam.

Give each value its **weight**, and add:

```math
90 \cdot 0.2 + 80 \cdot 0.3 + 70 \cdot 0.5 = 18 + 24 + 35 = 77
```

The plain mean would be 80. The result is lower, because your weakest part counts most.

> **weighted mean = total of value · weight ÷ total of the weights**

Here the weights add up to 1, so there's nothing left to divide by. In general, there is.

*You buy 2 kilograms of apples for 3 dollars a kilogram, and 6 kilograms for 2 dollars a kilogram. What did a kilogram cost on average?*

```math
\frac{2 \cdot 3 + 6 \cdot 2}{2 + 6} = \frac{18}{8} = 2.25
```

It's closer to 2 than to 3, because you bought more of the cheap ones.

```graph
alt: Two prices, 2 and 3 dollars, on a number line, with a slider for how many kilograms of the cheap ones you buy. The mean moves toward the price you buy more of.
title: 2 expensive kilograms, and k cheap ones
number line: 1..4
y: -0.8..1.5
slider k = 6 (0..10 step 1)
point (2, 0) "cheap"
point (3, 0) "expensive"
dashed segment ((2*3 + 2k)/(2 + k), 0) ((2*3 + 2k)/(2 + k), 1.1) "mean"
show "kilograms of the cheap ones" = k
show "mean price" = (2*3 + 2k)/(2 + k)
```

A weighted mean always lies between the smallest value and the largest. If yours doesn't, look for the mistake.

## Joining groups

Class A has 10 students with a mean of 90 points. Class B has 30 students with a mean of 70 points. What's the mean of all 40?

It's not 80. Go back to the totals. Class A has $`10 \cdot 90 = 900`$ points, and class B has $`30 \cdot 70 = 2100`$. So all together have

```math
\frac{900 + 2100}{40} = \frac{3000}{40} = 75
```

The size of each group is its weight. The mean of the two means is only right when both groups have the same size.

> [!PITFALL]
> "On average, a region has 5% without work" can be the mean of all regions, large and small, each counted once. The share of all people without work can be quite different. Ask what was counted.

## A strange thing with groups

In both parts of a hospital, treatment A works better than B. In the whole hospital, B works better than A. Can that be?

| | A | B |
|---|---|---|
| easy cases | 9 of 10, so 90% | 80 of 100, so 80% |
| hard cases | 30 of 100, so 30% | 2 of 10, so 20% |
| together | 39 of 110, about 35% | 82 of 110, about 75% |

It can. A got the hard cases, and B got the easy ones. The weights are so different that they turn the result around. This is called **Simpson's paradox**. Before you compare two totals, ask who is in them.

> [!TIP]
> `wmean([90, 70], [10, 30])` ([try it](/math#wmean%28%5B90%2C%2070%5D%2C%20%5B10%2C%2030%5D%29)) takes the values first, and then their weights.

## Practice

1. A test counts 60% and the homework 40%. You have 80 and 95 points. What's your grade?
2. Find the weighted mean of 5 with the weight 3, and 10 with the weight 2.
3. You drink 1 liter of juice with 12% sugar, and 3 liters with 4% sugar. What percentage of sugar is that on average?
4. 20 people have a mean age of 30, and 5 people have a mean age of 60. What's the mean age of all 25?
5. Two groups have the means 40 and 60. The mean of all is 50. What do you know about the sizes of the groups?
6. Two groups have the means 40 and 60. The mean of all is 42. Which group is larger?
7. A course gives 4 credits, and you got a 3.0. Another one gives 2 credits, and you got a 3.6. What's the mean, weighted by credits?
8. Can the weighted mean of 12, 15 and 19 be 20?
9. 30 students have a mean of 72. Without the best 10, whose mean is 90, what's the mean of the rest?

:::solution Answers
1. 86
2. 7
3. 6%
4. 36
5. They have the same size.
6. The one with the mean 40
7. 3.2
8. No. It can't be larger than 19.
9. 63
:::

## Self-check

> [!CHECK]
> - What does a weight say about a value?
> - When is the mean of two means the mean of all?
> - How can both parts say "A" and the whole say "B"?

## Checkpoint

There are things that you can't average by adding at all. Speeds are one of them: [ST7](/tracks/statistics/st07-speeds-and-growth).
