---
title: "ST11: One less"
group: "Unit 1: Data"
summary: A sample looks tidier than the population it comes from. Dividing by one less puts that right.
---
## What you'll learn

- why the spread of a sample is too small on average
- when to divide by n, and when by n − 1
- what "degrees of freedom" means

## A sample is too tidy

Usually you only have a sample, and you want to know the spread of the whole population. There's a catch. You measure the distances from the mean of the **sample**, because you don't know the real mean $`\mu`$. But the mean of the sample sits right in the middle of your values. It's closer to them than $`\mu`$ is. So the distances come out too small.

Try it with the smallest example. The population has only three values: 0, 3 and 6. Its mean is 3, and its variance is

```math
\sigma^2 = \frac{9 + 0 + 9}{3} = 6
```

Now draw a sample of two values, with putting back. There are 9 possible samples. For each, add up the squared distances from its own mean:

| Samples | Sum of squares | Divided by 2 | Divided by 1 |
|---|---|---|---|
| 0, 0 and 3, 3 and 6, 6 | 0 | 0 | 0 |
| 0, 3 and 3, 0 and 3, 6 and 6, 3 | 4.5 | 2.25 | 4.5 |
| 0, 6 and 6, 0 | 18 | 9 | 18 |
| mean of all 9 samples | 6 | 3 | 6 |

If you divide by $`n = 2`$, you get 3 on average, only half of the truth. If you divide by $`n - 1 = 1`$, you get 6 on average. **That's exactly right.** It isn't luck. It works for every population and for every size of sample.

> **For a sample, divide the sum of the squares by $`n - 1`$.**

## Two formulas

| | Everybody | Sample |
|---|---|---|
| Mean | $`\mu`$ | $`\bar{x}`$ |
| Divide by | $`N`$ | $`n - 1`$ |
| Standard deviation | $`\sigma`$ | $`s`$ |
| Math tool | `pstdev` | `stdev` |

```math
s = \sqrt{\frac{\sum (x - \bar{x})^2}{n - 1}}
```

Take the list from [ST10](/tracks/statistics/st10-the-usual-distance) once more: 2, 4, 4, 4, 5, 5, 7, 9. The squares add up to 32. If these are all the people you care about, the variance is $`\frac{32}{8} = 4`$. If they're a sample from a whole town, it's $`\frac{32}{7} \approx 4.57`$, and the standard deviation is about 2.14 in place of 2.

With 8 values you can see the difference. With 1000 values, it's hardly there: dividing by 1000 or by 999 is nearly the same.

```graph
alt: The ratio of the two standard deviations for samples of 2 to 30. It starts at 1.41 for two values and falls quickly toward 1.
title: How many times larger s is
x: 0..31
y: 0.9..1.5
xstep: 5
ystep: 0.1
y = sqrt(x/(x - 1)) for 2..31
point (2, sqrt(2)) "2 values"
point (8, sqrt(8/7)) "8 values"
point (30, sqrt(30/29)) "30 values"
```

## Free to choose

There's another way to see the $`n - 1`$. The distances from the mean add up to 0. So if you know all of them but one, the last one is settled. With 8 values, only 7 distances are free. People say: there are 7 **degrees of freedom**. That name will come back.

And with a sample of 1? Then you divide by 0, and that's not allowed. It makes sense: from a single value, you can't learn anything about spread.

> [!PITFALL]
> Don't use $`n - 1`$ for the mean. A sum of values is divided by $`n`$, always. Only the sum of the squared distances gets the smaller number.

> [!TIP]
> Not sure which key your calculator needs? Type in 0 and 6. The one that gives 3 divides by $`n`$, and the one that gives about 4.24 divides by $`n - 1`$. Compare [`pstdev(0, 6)`](/math#pstdev%280%2C%206%29) and [`stdev(0, 6)`](/math#stdev%280%2C%206%29).

## Practice

These are samples. Find the variance.

1. 1, 5
2. 2, 4, 6
3. 0, 0, 3, 5

These are samples. Find the standard deviation.

4. 6, 8, 10
5. 1, 1, 1, 1, 6

By $`n`$ or by $`n - 1`$?

6. The heights of all 12 players of your team, to describe the team
7. The heights of 12 players, to learn something about all players of the country

And two more.

8. The squared distances of 17 values in a sample add up to 64. What's the variance?
9. Four of the five distances from the mean are 2, $`-5`$, 1 and 4. What's the fifth?

:::solution Answers
1. 8
2. 4
3. 6
4. 2
5. $`\sqrt{5}`$
6. By $`n`$
7. By $`n - 1`$
8. 4
9. $`-2`$
:::

## Self-check

> [!CHECK]
> - Why are the distances in a sample too small on average?
> - When do you divide by n?
> - What does "7 degrees of freedom" mean for 8 values?

## Checkpoint

What happens to the mean and to the spread if you change the unit, from minutes to seconds or from Celsius to Fahrenheit? You don't have to start again: [ST12](/tracks/statistics/st12-move-and-stretch).
