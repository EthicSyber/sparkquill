---
title: "ST53: The spread of a share"
group: "Unit 4: Samples and estimates"
summary: Yes and no are just 1 and 0.
---
## What you'll learn

- how far a share in a sample is usually off
- why one half is the hardest case
- when the bell curve fits

## A share is a mean

600 people say yes or no. Write 1 for each yes, and 0 for each no. The mean of these numbers is the number of yes, divided by 600. So a share is a mean, and you can use the last lesson. All you need is the standard deviation of a single answer.

You've met it in [ST35](/tracks/statistics/st35-the-usual-number-of-hits). One try has the variance $`p (1 - p)`$. So the standard deviation is its root, and

```math
SE = \sqrt{\frac{p (1 - p)}{n}}
```

> **The standard error of a share needs only the share and how many you ask.**

*In a town, 40% want a swimming pool. You ask 600 people. How far off is your share usually?*

```math
\sqrt{\frac{0.4 \cdot 0.6}{600}} = 0.02
```

So about 2 percentage points. 95% of all such samples say something between 36% and 44%.

And look at what's **not** in the formula: the size of the town. That's the reason why a big pot doesn't need a bigger spoon.

## One half is the hardest

Ask 100 people, and change the true share:

| $`p`$ | 0.1 | 0.2 | 0.5 | 0.8 | 0.9 |
|---|---|---|---|---|---|
| Standard error | 0.03 | 0.04 | 0.05 | 0.04 | 0.03 |

If nearly everybody agrees, almost any sample tells you so. If the town is split down the middle, luck has the most to say. And from 0.3 to 0.7 it hardly changes, so 0.5 is a good choice if you don't know anything yet.

```graph
alt: Half an ellipse: the standard error for each share from 0 to 1. It's highest at one half. A slider changes how many people you ask from 25 to 1000, and the curve gets flatter.
title: The standard error for each share
x: -0.04..1.04
y: -0.009..0.108
slider n = 100 (25..1000 step 25)
y = sqrt(x*(1 - x)/n)
show "Highest standard error" = 0.5/sqrt(n)
```

## How likely is a wrong picture?

*You ask 600 people in that town. How likely does your sample show more than 45% for the pool?*

45% is $`\frac{0.45 - 0.4}{0.02} = 2.5`$ standard errors above the truth. The area to the right of that is about 0.0062. So it happens once in 160 samples.

## When does the bell fit?

A share comes from a number of hits, and that's binomial. As in [ST44](/tracks/statistics/st44-bells-from-coins), it's close to a bell if you expect **at least 10 hits and 10 misses**: $`n p \ge 10`$ and $`n (1 - p) \ge 10`$. For rare things, you need many people, or the methods in [ST60](/tracks/statistics/st60-small-numbers).

> [!PITFALL]
> Percent and percentage points again. A share of 40% that's off by 2 **percentage points** is 38% or 42%. If it were off by 2 **percent**, it would be 39.2% or 40.8%.

> [!TIP]
> [`properror(0.4, 600)`](/math#properror%280.4%2C%20600%29) shows both steps.

## Practice

What's the standard error of the share?

1. $`p = 0.5`$, 100 people
2. $`p = 0.5`$, 400 people
3. $`p = 0.2`$, 400 people
4. $`p = 0.9`$, 900 people
5. $`p = 0.36`$, 64 people

6. Go two standard errors down from the share in problem 5. Where are you?
7. The true share is 0.5, and you want the standard error 0.01. How many people do you ask?
8. 2% of all screws are bad, and you take 200. Does a bell curve fit the share of bad ones well?
9. For which $`p`$ is the standard error largest?

:::solution Answers
1. 0.05
2. 0.025
3. 0.02
4. 0.01
5. 0.06
6. 0.24
7. 2500
8. No
9. 0.5
:::

## Self-check

> [!CHECK]
> - Why is a share a kind of mean?
> - For which share is the standard error largest?
> - Does the size of the population matter?

## Checkpoint

So far, you knew the truth and asked what samples do. In real life, it's the other way around. [ST54](/tracks/statistics/st54-a-net-for-the-truth).
