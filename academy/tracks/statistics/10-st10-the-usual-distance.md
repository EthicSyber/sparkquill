---
title: "ST10: The usual distance"
group: "Unit 1: Data"
summary: The standard deviation says how far the values usually are from the mean.
---
## What you'll learn

- why distances from the mean are squared
- how to find the variance and the standard deviation
- how to read a standard deviation

## How far from the mean?

Eight people do a puzzle. They need 2, 4, 4, 4, 5, 5, 7, 9 minutes. The mean is 5. How far are they usually from it?

The distances from the mean are $`-3`$, $`-1`$, $`-1`$, $`-1`$, 0, 0, 2 and 4. Their mean won't help, because they always add up to 0. You saw that in [ST3](/tracks/statistics/st03-equal-shares). The minus signs have to go. **Square** each distance:

| Value | Away from 5 | Squared |
|---|---|---|
| 2 | $`-3`$ | 9 |
| 4 | $`-1`$ | 1 |
| 4 | $`-1`$ | 1 |
| 4 | $`-1`$ | 1 |
| 5 | 0 | 0 |
| 5 | 0 | 0 |
| 7 | 2 | 4 |
| 9 | 4 | 16 |
| together | 0 | 32 |

The mean of the squares is $`\frac{32}{8} = 4`$. That's the **variance**. Its unit is square minutes, and nobody can imagine those. So take the square root: $`\sqrt{4} = 2`$ minutes. That's the **standard deviation**.

> **Distance, square, mean, root.** The standard deviation is the square root of the mean of the squared distances.

As a formula, with the Greek letter $`\sigma`$, sigma, for the standard deviation of a population:

```math
\sigma = \sqrt{\frac{\sum (x - \mu)^2}{N}}
```

So the people need 5 minutes, give or take 2.

## See it

The same mean, and a different spread:

```graph
alt: Two lists of dots with the mean 5. A slider pulls the dots apart. The further they are from the mean, the larger the standard deviation.
title: Pull them apart
number line: -1..11
y: -0.8..1.5
slider s = 1 (0..2.4 step 0.2)
dots 5 - 2s, 5 - s, 5 - s, 5, 5, 5, 5 + s, 5 + s, 5 + 2s
show "mean" = mean(5 - 2s, 5 - s, 5 - s, 5, 5, 5, 5 + s, 5 + s, 5 + 2s)
show "standard deviation" = pstdev(5 - 2s, 5 - s, 5 - s, 5, 5, 5, 5 + s, 5 + s, 5 + 2s)
```

If all values are the same, the standard deviation is 0. It can never be negative.

As a rough guide: in a list with one hill in the middle, about two thirds of the values are within one standard deviation of the mean, and nearly all are within two. In our list, it's from 3 to 7 for one step, and that's 6 of the 8 values.

## Why square?

You could take the distances without their signs, 3, 1, 1, 1, 0, 0, 2, 4, and find their mean, 1.5. This is called the mean absolute deviation, and it's a fine measure. But the squares have two advantages.

- They fit together with the mean. The sum of the squared distances is smallest exactly at the mean, just as a balance point should be.
- Variances of independent things simply add up, just like the squares of the sides in the theorem of Pythagoras, [GE34](/tracks/geometry/ge34-the-theorem-of-pythagoras). You'll need that very soon.

There's a price: large distances count a lot. One outlier can make the standard deviation huge. For skewed data, use the median and the IQR.

> [!PITFALL]
> Take the root at the end, not in between. The root of the mean of the squares isn't the mean of the distances: here it's 2, and not 1.5.

> [!TIP]
> [`pstdev(2, 4, 4, 4, 5, 5, 7, 9)`](/math#pstdev%282%2C%204%2C%204%2C%204%2C%205%2C%205%2C%207%2C%209%29) shows the table and every step. The p stands for population. Why there's another tool, `stdev`, is the subject of the next lesson.

## Practice

Find the variance.

1. 1, 5
2. 2, 4, 6
3. 3, 3, 3, 3

Find the standard deviation.

4. 10, 20
5. 1, 1, 7, 7
6. 0, 0, 0, 0, 5

Think it through.

7. The variance of some weights is 49 square kilograms. What's the standard deviation, in kilograms?
8. Which list has the larger standard deviation, 4, 5, 6 or 104, 105, 106?
9. Two lists have the mean 50. The standard deviation of the first is 3, and of the second it's 12. In which one are the values closer together?
10. The squared distances of 25 values from their mean add up to 225. What's the standard deviation?

:::solution Answers
1. 4
2. $`\frac{8}{3}`$
3. 0
4. 5
5. 3
6. 2
7. 7
8. They have the same: $`\sqrt{\frac{2}{3}}`$.
9. In the first one
10. 3
:::

## Self-check

> [!CHECK]
> - What are the four steps, in order?
> - Why isn't the variance enough?
> - Which measure of spread do you take for skewed data?

## Checkpoint

These eight people were everybody. If they're only a sample, something small has to change: [ST11](/tracks/statistics/st11-one-less).
