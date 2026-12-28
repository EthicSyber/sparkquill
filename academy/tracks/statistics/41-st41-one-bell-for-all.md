---
title: "ST41: One bell for all"
group: "Unit 3: Distributions"
summary: Count in standard deviations, and every bell curve becomes the same one.
---
## What you'll learn

- how to find any area under any bell curve
- how to use the standard bell curve
- how to read a table of areas

## Back to the z-score

There are infinitely many bell curves, one for each $`\mu`$ and $`\sigma`$. You know how to make them alike, from [ST13](/tracks/statistics/st13-how-unusual-is-that): count how many standard deviations a value is from the mean.

```math
z = \frac{x - \mu}{\sigma}
```

> **The z-score turns every bell curve into the standard one, with the mean 0 and the standard deviation 1.**

So one table is enough for all of them. It lists the area to the **left** of $`z`$:

| z | 0 | 0.5 | 1 | 1.25 | 1.5 | 2 | 2.5 | 3 |
|---|---|---|---|---|---|---|---|---|
| Area to the left | 0.5 | 0.6915 | 0.8413 | 0.8944 | 0.9332 | 0.9772 | 0.9938 | 0.9987 |

## Three kinds of questions

The adults in a town are 170 cm tall on average, with the standard deviation 8 cm.

*How many are shorter than 180 cm?* The z-score is $`\frac{180 - 170}{8} = 1.25`$. The table says 0.8944, so 89%.

*How many are taller than 182 cm?* Now $`\frac{182 - 170}{8} = 1.5`$. To the left is 0.9332, so to the right is $`1 - 0.9332 = 0.0668`$. That's about 7%.

*How many are between 166 and 174 cm?* The z-scores are $`-0.5`$ and 0.5. A table often has no negative numbers, but the curve is symmetric. To the left of $`-0.5`$ is as much as to the right of 0.5: $`1 - 0.6915 = 0.3085`$. So between them is

```math
0.6915 - 0.3085 = 0.383
```

```graph
alt: A bell curve for heights with the mean 170 and the standard deviation 8. Two points on the axis can be dragged, and the share between them is shown. They start at 166 and 174.
title: Heights in a town
x: 142..198
y: -0.005..0.055
drag A = (166, 0) step 1
drag B = (174, 0) step 1
bell 170, 8 from A_x to B_x "share between A and B"
```

> **Left: read it. Right: 1 minus left. Between: left of the upper end minus left of the lower end.**

A small sketch helps more than any rule. Draw the bell, mark the mean, and shade what you want. Then you see at once whether your answer has to be more or less than a half.

> [!PITFALL]
> The table gives an area and not a height. And look at your table first: some of them start in the middle, so that $`z = 1`$ has 0.3413 instead of 0.8413.

## When there's no table

A tool takes the numbers as they are, and does the z-score by itself.

> [!TIP]
> [`normcdf(180, 170, 8)`](/math#normcdf%28180%2C%20170%2C%208%29) is the area to the left. [`normbetween(166, 174, 170, 8)`](/math#normbetween%28166%2C%20174%2C%20170%2C%208%29) is the area between, and both show the z-scores. Without the last two numbers, it's the standard curve: [`normcdf(1.25)`](/math#normcdf%281.25%29).

## Practice

Use the table in this lesson.

A machine fills bottles with 500 ml on average, and the standard deviation is 4 ml.

1. A bottle holds 506 ml. What's its z-score?
2. How likely does a bottle hold less than 506 ml?
3. How likely does it hold more than 506 ml?
4. How likely does it hold less than 496 ml?
5. How likely does it hold between 496 and 508 ml?

On the standard bell curve:

6. How large is the area from $`-2`$ to 2?
7. How large is the area to the right of 0?
8. How large is the area to the left of $`-2`$?
9. How large is the area from 1 to 2?

:::solution Answers
1. 1.5
2. 0.9332
3. 0.0668
4. 0.1587
5. 0.8185
6. 0.9544
7. 0.5
8. 0.0228
9. 0.1359
:::

## Self-check

> [!CHECK]
> - What does the z-score do to a bell curve?
> - How do you get the area to the right of a value?
> - How do you get the area to the left of a negative z-score?

## Checkpoint

Turn the question around: which height do only 10% reach? [ST42](/tracks/statistics/st42-from-the-chance-to-the-value).
