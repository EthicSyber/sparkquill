---
title: "ST52: The standard error"
group: "Unit 4: Samples and estimates"
summary: How far is the mean of a sample usually off?
---
## What you'll learn

- how to find the standard error of a mean
- why you need four times as many people for half the error
- the difference between standard deviation and standard error

## The spread of the means

In the last lesson, you watched 1000 means spread around the truth. Their usual distance from the truth has its own name: the **standard error**. You know the formula from [ST30](/tracks/statistics/st30-adding-up-luck):

```math
SE = \frac{\sigma}{\sqrt{n}}
```

> **The standard error of a mean is the standard deviation of one value, divided by the root of how many values you have.**

*People in a town have the standard deviation 8 cm. How far is the mean of 16 people usually off?*

```math
\frac{8}{\sqrt{16}} = 2
```

About 2 cm. One person alone is usually 8 cm off. 16 of them together do four times better, because the tall ones and the short ones cancel.

## The law of the root

| People | 1 | 4 | 16 | 64 | 100 | 1600 |
|---|---|---|---|---|---|---|
| Standard error | 8 cm | 4 cm | 2 cm | 1 cm | 0.8 cm | 0.2 cm |

Follow the first four. Each time, you ask four times as many people, and the error gets half as large.

> **Half the error costs four times as much. A tenth of the error costs a hundred times as much.**

That's why samples stop somewhere around 1000. The first hundred people teach you a lot, and the last hundred nearly nothing.

```graph
alt: A curve for the standard error of n people with the standard deviation 8. It falls steeply at first and then flattens out. A point can be moved along the curve.
title: The standard error falls more and more slowly
x: 0..105
y: -0.6..8.5
y = 8/sqrt(x)
slider n = 16 (1..100)
point (n, 8/sqrt(n))
show "Standard error in cm" = 8/sqrt(n)
```

## What it's good for

The means follow a bell curve, and the standard error is its standard deviation. So you can use everything from [ST41](/tracks/statistics/st41-one-bell-for-all).

*The true mean is 170 cm. How likely is it that 16 people have a mean above 174 cm?*

That's $`\frac{174 - 170}{2} = 2`$ standard errors above, so about 0.023. About 95% of all samples land within two standard errors of the truth, from 166 to 174.

## But I don't know the standard deviation

True, usually nobody tells you $`\sigma`$. Then take the standard deviation $`s`$ of your sample. *You write down how long you sleep for 36 nights, with $`s = 1.2`$ hours.* The standard error of the mean is $`\frac{1.2}{\sqrt{36}} = 0.2`$ hours. For small samples that needs some care, and [ST58](/tracks/statistics/st58-when-you-dont-know-the-spread) is about that.

> [!PITFALL]
> Don't mix up the two. The **standard deviation** says how different people are. It doesn't get smaller if you ask more of them. The **standard error** says how unsure the mean is. It gets as small as you can pay for. Reports sometimes print the smaller one without saying which it is.

## If you draw a large part of everybody

The formula thinks of a large population. If your sample is more than about a tenth of all, you know more than it says. Then multiply by $`\sqrt{\frac{N - n}{N - 1}}`$, where $`N`$ is the size of the population. For the five children and samples of two, $`\sigma = \sqrt{8}`$, and

```math
\frac{\sqrt{8}}{\sqrt{2}} \cdot \sqrt{\frac{5 - 2}{5 - 1}} = \sqrt{3} \approx 1.73
```

That's exactly the standard deviation of the ten means from [ST51](/tracks/statistics/st51-every-sample-is-different). And if you ask everybody, $`N - n = 0`$, and there's no error left.

> [!TIP]
> [`meanerror(8, 16)`](/math#meanerror%288%2C%2016%29) works it out. With [`normcdf(174, 170, meanerror(8, 16))`](/math#normcdf%28174%2C%20170%2C%20meanerror%288%2C%2016%29%29) you get the share of samples below 174.

## Practice

Values have the standard deviation 15. What's the standard error of the mean of

1. 25 values?
2. 100 values?
3. 900 values?

4. The standard deviation is 12, and you want the standard error 2. How many values do you need?
5. You have 50 values. How many do you need for half the standard error?
6. How many times as many values do you need for a third of the standard error?
7. A machine fills bags with 500 grams on average, with the standard deviation 6 grams. How likely is it that the mean of 36 bags is below 498 grams? (The area to the left of -2 is 0.0228.)
8. 64 people wait at a doctor's. Their waiting times have the standard deviation 2.4 minutes. What's the standard error of the mean?
9. You ask more and more people for their height. Does the standard deviation of the heights go to 0?

:::solution Answers
1. 3
2. 1.5
3. 0.5
4. 36
5. 200
6. 9
7. 0.0228
8. 0.3
9. No
:::

## Self-check

> [!CHECK]
> - What does the standard error tell you?
> - What happens to it if you ask four times as many people?
> - What's the difference between standard deviation and standard error?

## Checkpoint

The mean is done. But most polls ask for a share: how many percent say yes? [ST53](/tracks/statistics/st53-the-spread-of-a-share).
