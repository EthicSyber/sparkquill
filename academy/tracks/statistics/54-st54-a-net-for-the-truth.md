---
title: "ST54: A net for the truth"
group: "Unit 4: Samples and estimates"
summary: You don't know the truth, but you know how to catch it.
---
## What you'll learn

- how to build a confidence interval for a mean
- why it works although you don't know the truth
- what the margin of error is

## Turn it around

A dog on a leash of two meters is never more than two meters away from its owner. So where's the owner, if you only see the dog? At most two meters from the dog.

The truth is the owner, and the mean of your sample is the dog. You know from [ST52](/tracks/statistics/st52-the-standard-error) that in 95% of all samples, the mean is within about two standard errors of the truth. So in 95% of all samples, the truth is within two standard errors of the mean!

You can't say where the truth is. But you can throw a net around your sample that usually catches it.

> **A 95% confidence interval goes 1.96 standard errors to both sides of the mean.**

```math
\bar{x} \pm 1.96 \cdot \frac{\sigma}{\sqrt{n}}
```

You found the 1.96 in [ST42](/tracks/statistics/st42-from-the-chance-to-the-value): the middle 95% of a bell curve lie between $`-1.96`$ and $`1.96`$. The part after $`\pm`$ is the **margin of error**.

## Step by step

*A machine fills bottles. It's known that the standard deviation is 4 ml. You check 25 bottles, and their mean is 498 ml. What does the machine fill on average?*

1. The standard error: $`\frac{4}{\sqrt{25}} = 0.8`$ ml
2. The margin of error: $`1.96 \cdot 0.8 = 1.568`$ ml
3. The net: from $`498 - 1.568 = 496.432`$ to $`498 + 1.568 = 499.568`$

So the machine fills between 496.4 and 499.6 ml on average. The label says 500 ml, and that isn't in the net. Better adjust the machine.

## Watch the nets

Here you play somebody who knows the truth: it's 170. Twenty people each draw their own sample, and throw their own net. A thick line is a net that missed. Draw again and again, and count:

```graph
alt: Twenty horizontal lines, one above the other. Each one is an interval around the mean of another random sample, and a vertical line marks the truth at 170. Nearly all the intervals cross it. A slider draws new samples.
title: Twenty samples, twenty nets
x: 158..182
y: -1.4..21
slider k = 4 (1..50)
nets 170, 2, 1.96 for 20 from k "Nets that caught the truth, of 20"
x = 170
```

On average, 19 of 20 nets catch the truth. And that's the catch: in real life, you have **one** net, and nobody tells you whether it's one of the 19 or the one that missed.

> [!PITFALL]
> The net is about the **mean**, and not about single things. "The mean is between 496.4 and 499.6 ml" doesn't say that every bottle is. Single bottles vary by about 4 ml, so many are outside.

> [!TIP]
> [`zinterval(498, 4, 25)`](/math#zinterval%28498%2C%204%2C%2025%29) goes through all three steps.

## Practice

100 values have the mean 52. The standard deviation is known to be 10. Use 1.96.

1. What's the standard error?
2. What's the margin of error?
3. Where does the 95% interval begin?
4. Where does it end?
5. Somebody claims that the true mean is 55. Does that fit with your interval?

6. 36 bags weigh 240 grams on average. The standard deviation is known to be 6 grams. Where does the 95% interval begin?

A report says: "The 95% interval goes from 18 to 26."

7. What was the mean of the sample?
8. What's the margin of error?
9. What would the margin be with four times as many values?

:::solution Answers
1. 1
2. 1.96
3. 50.04
4. 53.96
5. No
6. 238.04
7. 22
8. 4
9. 2
:::

## Self-check

> [!CHECK]
> - Why is the truth close to the mean, if the mean is close to the truth?
> - What are the three steps?
> - What does the net say about single bottles?

## Checkpoint

Why 95%, and not 90 or 100? And what exactly does it mean? [ST55](/tracks/statistics/st55-how-sure-is-sure).
