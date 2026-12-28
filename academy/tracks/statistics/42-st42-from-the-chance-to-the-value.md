---
title: "ST42: From the chance to the value"
group: "Unit 3: Distributions"
summary: Which value has 90% below it?
---
## What you'll learn

- how to go from an area back to a value
- which z-scores people use all the time
- how to plan with a bell curve

## Read the table backwards

A door should be so high that 95% of the adults can walk through without bending down. In a town with the mean 170 cm and the standard deviation 8 cm, how high is that?

This time you know the area, 0.95, and look for the value. Go to the table and search for 0.95 **inside**. You find it at $`z \approx 1.645`$. So the door must be 1.645 standard deviations above the mean:

```math
170 + 1.645 \cdot 8 = 183.16
```

> **$`x = \mu + z \cdot \sigma`$. First the z for the area, then back to the real scale.**

That's the z-score formula, solved for $`x`$.

```graph
alt: A standard bell curve. A slider moves a border from the left to the right, and the area to its left is shown. It starts at 1.645 with the area 0.95.
title: Which z has 95% to its left?
x: -4..4
y: -0.04..0.45
slider z = 1.645 (-3..3 step 0.005)
bell 0, 1 from -9 to z "area to the left"
```

## The usual ones

You'll meet these numbers again and again, so here they are in one place:

| Area to the left | 0.9 | 0.95 | 0.975 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| z | 1.282 | 1.645 | 1.96 | 2.326 | 2.576 |

The one in the middle is the most famous. If 97.5% are to the left of 1.96, then 2.5% are to the right. By symmetry, another 2.5% are to the left of $`-1.96`$. So **exactly 95% lie between $`-1.96`$ and 1.96**. The "2" in the rule 68, 95, 99.7 is this number, rounded.

> [!PITFALL]
> "The middle 90%" is not "90% to the left". The middle 90% leaves 5% on each side, so look for the area 0.95, and not for 0.9.

## Below the middle

*The smallest 10% of the packs get sorted out. Where's the border?* The area to the left is 0.1, which is less than a half, so $`z`$ is negative. By symmetry it's $`-1.282`$. With the mean 500 and the standard deviation 20, the border is at $`500 - 1.282 \cdot 20 = 474.36`$ grams.

## Planning

A machine fills packs of coffee with a standard deviation of 4 grams. The label says 500 grams, and at most 1% of the packs may be lighter. Which mean should you set?

500 must be 2.326 standard deviations **below** the mean. So the mean is $`500 + 2.326 \cdot 4 \approx 509.3`$ grams. A more exact machine, with 1 gram instead of 4, needs only 502.3. That's 7 grams of coffee saved in every pack. This is why factories care so much about the standard deviation.

> [!TIP]
> [`norminv(0.95, 170, 8)`](/math#norminv%280.95%2C%20170%2C%208%29) finds the height of the door. The first number is always the area to the **left**.

## Practice

Use the table in this lesson.

1. Which z has 5% to its **right**?
2. The mean is 75 and the standard deviation is 40. Which value is one standard deviation above the mean?
3. Which z has 10% to its left?
4. The mean is 0 and the standard deviation is 10. Up to which value is it 97.5%?
5. How many percent lie between $`-1.96`$ and 1.96?

Test results follow a bell curve with the mean 100 and the standard deviation 10. Round to a whole number.

6. The best 0.5% get a prize. From how many points on?
7. The lowest 0.5% get extra help. Up to how many points?

Think it through.

8. Which positive z belongs to the middle 90%?
9. A value has the z-score 1.96, the mean is 40.2, and the value is 50. What's the standard deviation?

:::solution Answers
1. 1.645
2. 115
3. -1.282
4. 19.6
5. 95
6. 126
7. 74
8. 1.645
9. 5
:::

## Self-check

> [!CHECK]
> - What do you look up, and what do you calculate, when the area is given?
> - Which z belongs to the middle 95%?
> - When is z negative?

## Checkpoint

One bottle follows a bell curve. What about a whole crate? [ST43](/tracks/statistics/st43-adding-bells).
