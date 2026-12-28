---
title: "ST13: How unusual is that?"
group: "Unit 1: Data"
summary: Count in standard deviations, and you can compare points, meters and seconds.
---
## What you'll learn

- what a z-score is
- how to compare values from different lists
- how many values can be far from the mean, whatever the shape

## 82 or 88?

Ada has 82 points in math and 88 in history. Where did she do better? It depends on the others.

| | Mean | Standard deviation | Ada |
|---|---|---|---|
| Math | 70 | 8 | 82 |
| History | 80 | 10 | 88 |

In math, she's 12 points above the mean, and in history only 8. But points in history aren't worth the same: they're spread more widely. So use the standard deviation as your ruler:

```math
z = \frac{x - \mu}{\sigma}
```

In math, it's $`\frac{82 - 70}{8} = 1.5`$. In history, it's $`\frac{88 - 80}{10} = 0.8`$. Compared with the others, Ada was better in math.

> **The z-score says how many standard deviations a value is above the mean.** If it's negative, the value is below.

## A ruler without a unit

Points divided by points: the unit is gone. That's why you can compare a z-score for height with one for weight or for speed.

If you turn a whole list into z-scores, you move it by the mean and shrink it by the standard deviation. By the rules from [ST12](/tracks/statistics/st12-move-and-stretch), the new mean is 0 and the new standard deviation is 1. The shape stays the same.

```graph
alt: A number line in points with the mean 70, and marks at every standard deviation of 8. A value you can move shows its z-score.
title: One dashed line for each standard deviation
number line: 42..98
y: -0.8..1.4
xstep: 8
drag A = (82, 0) step 1
dashed segment (70, 0) (70, 0.9) "mean"
dashed segment (62, 0) (62, 0.5)
dashed segment (78, 0) (78, 0.5)
dashed segment (54, 0) (54, 0.5)
dashed segment (86, 0) (86, 0.5)
show "points" = A_x
show "z" = (A_x - 70)/8
```

It works backwards, too: $`x = \mu + z \cdot \sigma`$. The value with $`z = -2`$ in math is $`70 - 2 \cdot 8 = 54`$.

## What counts as unusual?

As a rule of thumb, a value with a z-score beyond 2 or below $`-2`$ is unusual, and beyond 3 it's very unusual. How often that happens depends on the shape. But there's a limit that holds for **every** list, whatever it looks like. It's called **Chebyshev's inequality**:

> **At least $`1 - \frac{1}{k^2}`$ of the values are within $`k`$ standard deviations of the mean.**

| k | At least this share is within k standard deviations |
|---|---|
| 2 | $`\frac{3}{4}`$, so 75% |
| 3 | $`\frac{8}{9}`$, about 89% |
| 5 | $`\frac{24}{25}`$, so 96% |

The reason is short. A value that's more than $`k`$ standard deviations away adds more than $`k^2 \sigma^2`$ to the sum of squares. If more than $`\frac{1}{k^2}`$ of all $`N`$ values did that, the sum would be larger than $`N \sigma^2`$. But that's exactly what the sum is.

For data with one hill and two even sides, the shares are much higher: about 95% within two standard deviations. You'll find out why in the unit about distributions.

> [!PITFALL]
> A z-score of 1.5 isn't "one and a half times as good". It's a place, not a factor. And unusual doesn't mean wrong: among 1000 people, some are bound to be unusual.

> [!TIP]
> [`zscore(82, 70, 8)`](/math#zscore%2882%2C%2070%2C%208%29) takes the value, the mean and the standard deviation.

## Practice

The mean is 50, and the standard deviation is 4.

1. What's the z-score of 58?
2. What's the z-score of 47?
3. What's the z-score of 50?
4. Which value has the z-score 2.5?
5. Which value has the z-score $`-1.5`$?

Compare.

6. Ben runs 100 meters in 13 seconds, and the mean is 15 with a standard deviation of 1. He jumps 4.6 meters, and the mean is 4 with a standard deviation of 0.5. In which one was he better, compared with the others?
7. A value of 90 has the z-score 2, and the mean is 70. What's the standard deviation?
8. What does Chebyshev's inequality say for $`k = 4`$? Give the share as a fraction.
9. A list has the mean 100 and the standard deviation 10. At least what percentage of the values lies between 80 and 120?

:::solution Answers
1. 2
2. $`-0.75`$
3. 0
4. 60
5. 44
6. In running. He's 2 standard deviations faster than the mean, and in jumping only 1.2 above it.
7. 10
8. $`\frac{15}{16}`$
9. 75%
:::

## Self-check

> [!CHECK]
> - What does a z-score of $`-1`$ say?
> - Why does a z-score have no unit?
> - What can you say about any list at all, without knowing its shape?

## Checkpoint

You now know how to describe data well. It's just as useful to notice when somebody does it badly, or on purpose: [ST14](/tracks/statistics/st14-pictures-that-mislead).
