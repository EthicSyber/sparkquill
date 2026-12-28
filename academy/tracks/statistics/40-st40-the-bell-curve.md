---
title: "ST40: The bell curve"
group: "Unit 3: Distributions"
summary: One shape that turns up everywhere, and three numbers you should know by heart.
---
## What you'll learn

- what a normal distribution looks like
- what its two numbers do
- the rule 68, 95, 99.7

## The shape

Measure the height of thousands of adults, the weight of loaves of bread, or the errors of a good scale. Again and again, you get the same shape: one hill, symmetric, with thin tails on both sides. It's called the **normal distribution**, or the **bell curve**.

```graph
alt: A bell curve. One slider moves its middle, and another one makes it wide and flat or narrow and high.
title: The mean and the standard deviation
x: 135..205
y: -0.008..0.105
slider m = 170 (150..190 step 1)
slider s = 8 (4..15 step 1)
bell m, s
dashed line (m, 0) (m, 1)
```

Two numbers say everything:

- The mean $`\mu`$ is where the middle is. It's the median and the highest point, too.
- The standard deviation $`\sigma`$ is how wide it is. A wide curve is lower, because the area under it is always 1.

At one standard deviation from the middle, the curve changes its bend. Before that, it's like a hill, and after that, like a valley.

## Three numbers to know by heart

Whatever $`\mu`$ and $`\sigma`$ are, the areas are always these:

> **About 68% lie within 1 standard deviation of the mean, 95% within 2, and 99.7% within 3.**

```graph
alt: A bell curve with the middle at 0 and one unit for each standard deviation. A slider chooses how far to go to both sides, and the area is shown: 0.683 for 1, 0.954 for 2, and 0.997 for 3.
title: How much is within k standard deviations?
x: -4..4
y: -0.04..0.45
slider k = 1 (0..3.5 step 0.5)
bell 0, 1 from -k to k "share within k standard deviations"
```

*Adults in a town are 170 cm tall on average, with a standard deviation of 8 cm.* So about 68% are between 162 and 178 cm, about 95% between 154 and 186 cm, and nearly everybody between 146 and 194 cm.

Use the symmetry for the rest. *How many are taller than 186 cm?* 95% are within two steps, so 5% are outside. Half of them are on the right: about 2.5%.

> [!PITFALL]
> 95% within 2 steps leaves 5% for **both** tails together. For one tail, take half of it.

## The formula

You won't need to calculate with it, but it's worth a look:

```math
f(x) = \frac{1}{\sigma \sqrt{2 \pi}} \cdot e^{-\frac{(x - \mu)^2}{2 \sigma^2}}
```

The exponent is minus a square, so the curve is highest at the mean and the same on both sides. The factor in front makes the area 1. And yes, that's the $`\pi`$ from the circle.

There's no simple formula for the area under it. That's why there have always been tables for it, and why there are tools today.

> [!TIP]
> [`normbetween(162, 178, 170, 8)`](/math#normbetween%28162%2C%20178%2C%20170%2C%208%29) gives the share between two heights. The mean and the standard deviation come at the end.

## Practice

Use 68%, 95% and 99.7%. Give your answers as percentages, unless the question asks for something else.

Packs of flour weigh 1000 grams on average, with a standard deviation of 5 grams. The weights follow a bell curve.

1. How many percent weigh between 995 and 1005 grams?
2. How many percent weigh more than 1005 grams?
3. How many percent weigh less than 990 grams?
4. How many percent weigh less than 1005 grams?
5. How many percent weigh between 990 and 1010 grams?
6. How likely is a pack above the mean? Type a fraction.

7. 95% of the values lie between 38 and 62. What's the standard deviation?
8. How many percent of all values are more than 3 standard deviations **above** the mean?
9. How many percent lie between 1 and 2 standard deviations above the mean?

:::solution Answers
1. 68
2. 16
3. 2.5
4. 84
5. 95
6. $`\frac{1}{2}`$
7. 6
8. 0.15
9. 13.5
:::

## Self-check

> [!CHECK]
> - What are the two numbers of a normal distribution?
> - Which three shares should you know by heart?
> - How do you get from both tails to one tail?

## Checkpoint

What if you're 1.3 standard deviations away? [ST41](/tracks/statistics/st41-one-bell-for-all).
