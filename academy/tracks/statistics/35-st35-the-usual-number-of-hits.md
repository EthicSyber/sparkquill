---
title: "ST35: The usual number of hits"
group: "Unit 3: Distributions"
summary: Two short formulas say where the hill is and how wide it is.
---
## What you'll learn

- how many hits to expect
- how far off you usually are
- how to spot a number of hits that's hard to believe

## Zeros and ones again

You know the trick from [ST30](/tracks/statistics/st30-adding-up-luck): write 1 for a hit and 0 for a miss, and add. One try has the expected value $`p`$. So $`n`$ tries together have

> **Expected number of hits: $`\mu = n \cdot p`$**

That's what you'd have guessed. 60 rolls with the chance $`\frac{1}{6}`$ give 10 sixes on average.

What about the variance of one try? The values are 1 and 0, and their squares are 1 and 0, too. So the mean of the squares is also $`p`$, and the variance is $`p - p^2 = p \cdot (1 - p)`$. The tries are independent, so the variances add:

> **Standard deviation of the hits: $`\sigma = \sqrt{n \cdot p \cdot (1 - p)}`$**

For 60 rolls:

```math
\sqrt{60 \cdot \frac{1}{6} \cdot \frac{5}{6}} = \sqrt{\frac{25}{3}} \approx 2.89
```

So expect 10 sixes, give or take 3.

## Two steps are a lot

For large $`n`$, about 95% of the time the number of hits is within two standard deviations of the expected value. You'll see soon where that comes from. It gives you a quick test for strange results.

*A coin shows heads 60 times in 100 tosses. Is it fair?* With a fair coin, you expect 50, with the standard deviation $`\sqrt{100 \cdot 0.5 \cdot 0.5} = 5`$. So 60 is exactly two steps away. That's unusual, but it happens. 70 would be four steps, and then you shouldn't believe in the coin any more.

```graph
alt: Bars for the number of heads in 100 tosses. The bars from 40 to 60 are filled, and they hold about 96 percent.
title: Heads in 100 tosses
x: 28..72
y: -0.008..0.092
slider d = 10 (0..20 step 1)
binomial 100, 0.5 from 50 - d to 50 + d "chance of at most d away from 50"
```

## Where the spread is largest

Look at $`p \cdot (1 - p)`$. For $`p = 0.5`$ it's 0.25, and for $`p = 0.1`$ or $`p = 0.9`$ it's 0.09. A coin is as uncertain as it gets. Something that nearly always works leaves little room for surprises.

> [!PITFALL]
> 100 times as many tries make the spread 10 times as large, and not 100 times. With 10000 tosses, the standard deviation is 50. So 6000 heads are 20 steps away, although 60% sounds the same as 60 out of 100.

> [!TIP]
> [`binomial(60, 1/6)`](/math#binomial%2860%2C%201%2F6%29) gives the expected value, the standard deviation and the whole table.

## Practice

You try something 100 times with the chance 0.2.

1. How many hits do you expect?
2. What's the standard deviation?

A dentist has 40 patients a day, and 15% of them come late.

3. How many late ones do you expect?

A machine makes 100 screws, and each one is good with the chance 0.9.

4. How many good ones do you expect?
5. What's the standard deviation?

6. You expect 18 hits in 36 tries. What's $`p`$?
7. A die shows 40 sixes in 120 rolls. Is that more than two standard deviations above the expected number?

Think it through.

8. For which $`p`$ is the number of hits hardest to predict?
9. You expect 20 hits, and the variance is 16. How many tries are there?

:::solution Answers
1. 20
2. 4
3. 6
4. 90
5. 3
6. $`\frac{1}{2}`$
7. Yes
8. 0.5
9. 100
:::

## Self-check

> [!CHECK]
> - Why is the variance of one try p times 1 minus p?
> - How many steps away from the expected value is unusual?
> - For which p is the spread largest?

## Checkpoint

Until now, you fixed the number of tries and counted the hits. Turn that around: how many tries until the first hit? [ST36](/tracks/statistics/st36-waiting-for-the-first).
