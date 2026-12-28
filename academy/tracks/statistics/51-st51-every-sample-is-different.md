---
title: "ST51: Every sample is different"
group: "Unit 4: Samples and estimates"
summary: Take all possible samples, and look at what they say.
---
## What you'll learn

- how much samples differ, just by luck
- what a sampling distribution is
- why some estimates are too small on average

## A tiny population

You can't see everybody, so you'll never know how wrong your sample is. Unless you play with a population that's so small that you know everything about it.

Five children are 2, 4, 6, 8 and 10 years old. The true mean is $`\mu = 6`$. You don't know it, and draw two children. What do you get?

There are $`\binom{5}{2} = 10`$ samples. Here they all are:

| Sample | 2, 4 | 2, 6 | 2, 8 | 2, 10 | 4, 6 | 4, 8 | 4, 10 | 6, 8 | 6, 10 | 8, 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Mean | 3 | 4 | 5 | 6 | 5 | 6 | 7 | 7 | 8 | 9 |

```graph
alt: Dots for the ten possible sample means. One dot each at 3, 4, 8 and 9, and two dots each at 5, 6 and 7.
title: The means of all ten samples
number line: 2..10
dots 3, 4, 5, 5, 6, 6, 7, 7, 8, 9
```

Look at the picture for a while. It's the most important idea of the unit.

- Most samples are a bit wrong. Only 2 of 10 hit the 6 exactly.
- Many are close: 6 of 10 are at most 1 away.
- They're wrong **to both sides equally**. The mean of all ten means is $`\frac{60}{10} = 6`$, the truth.

> **The sampling distribution says what all possible samples would tell you, and how likely each result is.**

An estimate that's right on average is called **unbiased**. The mean of a random sample is unbiased, for any population. So is the share.

## Not every estimate is so nice

Take the **largest** age in your sample as a guess for the largest age of all, which is 10. The ten samples give 4, 6, 8, 10, 6, 8, 10, 8, 10 and 10. On average, that's $`\frac{80}{10} = 8`$. It's never too large, and often too small. So this estimate is biased, although you drew the sample fairly.

You've seen the same with the variance in [ST11](/tracks/statistics/st11-one-less). If you divide by $`n`$, it's too small on average, and $`n - 1`$ repairs that. For the largest value, there's a repair, too: [ST61](/tracks/statistics/st61-how-many-fish).

## With real sizes

In real life, there are more samples than atoms in the universe. Nobody writes them down. But a computer can draw some thousand of them. Here are 1000 samples from a town where people are 170 cm tall on average, with the standard deviation 8 cm. Each bar counts sample means. Change how many people are in each sample, and draw again:

```graph
alt: Bars for the means of 1000 random samples, with the shape of a bell around 170. One slider changes how many people are in each sample from 4 to 64, and the bell gets narrower. Another slider draws new samples.
title: The means of 1000 samples of n people
x: 160..180
y: -0.02..0.42
slider n = 16 (4..64 step 4)
slider k = 1 (1..50)
means 170, 8/sqrt(n) for 1000 from k
```

Two things happen. The bars look like a bell, thanks to the central limit theorem in [ST45](/tracks/statistics/st45-why-bells-are-everywhere). And with more people in each sample, the bell gets narrower. How much narrower? That's the next lesson.

> [!PITFALL]
> Two polls on the same day say 41% and 43%. That doesn't mean that one of them made a mistake. Different samples give different numbers. It would be strange if they always agreed.

> [!TIP]
> [`summary(3, 4, 5, 5, 6, 6, 7, 7, 8, 9)`](/math#summary%283%2C%204%2C%205%2C%205%2C%206%2C%206%2C%207%2C%207%2C%208%2C%209%29) shows the middle and the spread of the ten means.

## Practice

A population has only four values: 1, 3, 5 and 11. You draw two of them without putting back.

1. What's the mean of the population?
2. How many samples are there?
3. What's the smallest mean that a sample can have?
4. What's the largest one?
5. What's the mean of all the sample means?
6. How likely is it that the sample mean is at most 1 away from the truth?
7. Take the larger value of each sample. What's the mean of these?
8. Is the larger value of the sample a biased estimate for the largest value of all?

9. Yesterday a poll said 30%, and today another one says 32%. Do you know now that people changed their minds?

:::solution Answers
1. 5
2. 6
3. 2
4. 8
5. 5
6. $`\frac{1}{3}`$
7. $`\frac{23}{3}`$
8. Yes
9. No
:::

## Self-check

> [!CHECK]
> - What does a sampling distribution show?
> - What does unbiased mean?
> - Why is the largest value of a sample a biased estimate?

## Checkpoint

You've seen that means of samples spread. One short formula says how much. [ST52](/tracks/statistics/st52-the-standard-error).
