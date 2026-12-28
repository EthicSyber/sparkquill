---
title: "ST44: Bells from coins"
group: "Unit 3: Distributions"
summary: Many tries make the bars look like a bell, and that saves a lot of work.
---
## What you'll learn

- why a bell curve can replace a binomial distribution
- when it's good enough
- what the half does at the border

## Watch the bars

Take the binomial distribution, and let $`n`$ grow. Put the bell curve with the same mean and the same standard deviation on top:

```graph
alt: Bars for the hits in n tries, with a bell curve on top that has the same mean and the same standard deviation. One slider changes the number of tries, the other one the chance. For many tries, the curve fits the bars very well.
title: Hits, and the bell that fits
x: -1..41
y: -0.02..0.28
slider n = 20 (2..40 step 1)
slider p = 0.5 (0.05..0.95 step 0.05)
binomial n, p
bell n*p, sqrt(n*p*(1 - p))
```

With $`p = 0.5`$ it fits very early. With $`p = 0.05`$ the bars lean against the wall, and it takes many more tries.

> **If you expect at least 10 hits and at least 10 misses, the hits are close to a bell curve with $`\mu = n p`$ and $`\sigma = \sqrt{n p (1 - p)}`$.**

Abraham de Moivre found that in 1733, because adding up long rows of chances by hand took for ever.

## Use it

*A factory makes 400 lamps a day, and each one is bad with the chance 0.1. How likely are more than 50 bad ones?* The mean is 40, and the standard deviation is $`\sqrt{400 \cdot 0.1 \cdot 0.9} = 6`$. "More than 50" starts at 51, and the bar for 51 begins at 50.5:

```math
z = \frac{50.5 - 40}{6} = 1.75
```

To the right of that is about 0.04. The exact answer, from adding 350 bars, is 0.044. That's close.

## Why 50.5?

A bar has a width. The bar for 51 goes from 50.5 to 51.5. If you want the bars from 51 on, the area starts at 50.5.

Try it with 100 tosses of a coin, from 40 to 60 heads. Exactly, it's 0.9648. The bell curve from 40 to 60 gives 0.9545, because it cuts two bars in half. From 39.5 to 60.5 it gives 0.9643. That's nearly perfect.

> **Go half a step outward, so that every bar you want is in.** This is called the continuity correction.

For thousands of tries, a half more or less hardly matters, and people leave it out.

## Two steps, once more

Now you know where the quick test from [ST35](/tracks/statistics/st35-the-usual-number-of-hits) comes from. The hits are nearly normal, and a normal value is within two standard deviations 95% of the time.

> [!PITFALL]
> Don't use the bell curve for rare events. With $`n = 1000`$ and $`p = 0.002`$ you expect only 2 hits. The bars are far from symmetric, and the Poisson distribution from [ST37](/tracks/statistics/st37-rare-and-random) is the right tool.

> [!TIP]
> Compare [`binombetween(100, 0.5, 40, 60)`](/math#binombetween%28100%2C%200.5%2C%2040%2C%2060%29) with [`normbetween(39.5, 60.5, 50, 5)`](/math#normbetween%2839.5%2C%2060.5%2C%2050%2C%205%29).

## Practice

You toss a coin 100 times.

1. What's the mean of the number of heads?
2. What's its standard deviation?
3. "60 heads or more" starts at 59.5 on the bell curve. What's the z-score?
4. The area to the left of that is 0.9713. How likely are 60 heads or more?

Where does the area start or end, with the half step?

5. At least 60 hits: where does it start?
6. At most 74 hits: where does it end?

Can you use the bell curve? You need at least 10 expected hits and 10 expected misses.

7. 200 tries with the chance 0.1
8. 1000 tries with the chance 0.004

9. The hits have the mean 50, and each try has the chance 0.5. What's the **variance** of the number of hits?

:::solution Answers
1. 50
2. 5
3. 1.9
4. 0.0287
5. 59.5
6. 74.5
7. Yes
8. No
9. 25
:::

## Self-check

> [!CHECK]
> - When is the bell curve good enough for hits?
> - Why do you go half a step outward?
> - Which distribution do you take for rare events?

## Checkpoint

A sum of coin tosses becomes a bell. That's no accident, and it isn't about coins. [ST45](/tracks/statistics/st45-why-bells-are-everywhere).
