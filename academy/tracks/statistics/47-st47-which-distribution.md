---
title: "ST47: Which distribution?"
group: "Unit 3: Distributions"
summary: Six shapes, and the questions that lead to the right one.
---
## What you'll learn

- how to choose a distribution
- how they're all related
- how to go through a problem from start to finish

## Do you count or measure?

That's the first question. Hits, customers and mistakes are counted, and they have bars. Times, lengths and weights are measured, and they have a curve.

| You want | It's | The usual value | Lesson |
|---|---|---|---|
| hits in $`n`$ tries | binomial | $`np`$ | [ST33](/tracks/statistics/st33-hits-in-n-tries) |
| the try with the first hit | geometric | $`\frac{1}{p}`$ | [ST36](/tracks/statistics/st36-waiting-for-the-first) |
| events in a time or a place | Poisson | $`\mu`$ | [ST37](/tracks/statistics/st37-rare-and-random) |
| a value where all places are alike | uniform | the middle | [ST38](/tracks/statistics/st38-chances-as-areas) |
| the time until the next event | exponential | $`\mu`$ | [ST39](/tracks/statistics/st39-how-long-until-the-next) |
| a sum or a mean of many things | normal | $`\mu`$ | [ST40](/tracks/statistics/st40-the-bell-curve) |

And one from the last unit: hits in a few draws **without** putting back, [ST27](/tracks/statistics/st27-counting-for-chance).

## A family

They aren't six strangers.

- Many tries with a tiny chance: the binomial distribution turns into **Poisson**.
- Many tries with enough hits: it turns into a **bell**.
- A Poisson distribution with a large mean is nearly a bell, too.
- The wait between two events of a Poisson distribution is **exponential**.
- The geometric distribution is the same wait, counted in tries.

## One problem from start to finish

*A web shop gets 90 orders an hour on average. 2% of the orders come back. How likely are there no returns among the next 90 orders? How likely are more than 110 orders in an hour?*

**No returns.** There are 90 tries with the chance 0.02, so it's binomial, and none of them hits: $`0.98^{90} \approx 0.162`$. With Poisson, the mean is $`90 \cdot 0.02 = 1.8`$, and $`e^{-1.8} \approx 0.165`$. That's close, and faster.

**More than 110 orders.** Now you count events in an hour, so it's Poisson with the mean 90. That's large, so take a bell curve with the standard deviation $`\sqrt{90} \approx 9.49`$. "More than 110" starts at 110.5:

```math
\frac{110.5 - 90}{9.49} \approx 2.16
```

To the right of that is about 0.015. Exactly, it's 0.018. So it happens about once in 60 hours.

```graph
alt: Bars for the number of orders in an hour with 90 on average, and a bell curve on top with the standard deviation root 90. Both agree very well. The bars from 111 on are filled.
title: Orders in an hour
x: 55..127
y: -0.004..0.048
poisson 90 from 111 to 200 "chance of more than 110"
bell 90, sqrt(90)
```

Then look back. Do orders really come independently? In the week before a holiday, surely not, because the average itself changes. Every model leaves something out. A good one leaves out what doesn't matter for your question.

> [!PITFALL]
> Don't start with a formula. Start with one sentence: "I count ... in ..." or "I measure ...". Once that sentence is right, the formula chooses itself.

> [!TIP]
> [`poissoncdf(1.8, 0)`](/math#poissoncdf%281.8%2C%200%29) for the returns, [`normcdf(110.5, 90, sqrt(90))`](/math#normcdf%28110.5%2C%2090%2C%20sqrt%2890%29%29) for the orders. In the [math tools](/math), "Draw the graph" shows the bars or the curve for each of them.

## Practice

Which distribution fits: binomial, geometric, Poisson, uniform, exponential or normal?

1. The number of sixes in 30 rolls
2. The time until the next earthquake
3. The number of raisins in a slice of cake
4. The number of job interviews until the first offer, if each one has the same chance
5. The mean weight of 200 apples
6. The place where a spinning pointer stops on a round dial

A few numbers.

7. A road has 0.1 accidents a day on average. How likely is a day without one? Round to three decimals.
8. A game is won with the chance 0.05. How many games do you play on average until the first win?
9. A Poisson distribution has the mean 4. What's its standard deviation?

:::solution Answers
1. Binomial
2. Exponential
3. Poisson
4. Geometric
5. Normal
6. Uniform
7. 0.905
8. 20
9. 2
:::

## Self-check

> [!CHECK]
> - What's the first question when you choose a distribution?
> - When does a binomial distribution turn into Poisson, and when into a bell?
> - Which sentence do you write down before you calculate?

## Checkpoint

You know what chance likes to do. The next unit uses that on real samples: how much does a small group tell you about everybody? Until then, take the quiz and the [Distributions](/decks/distributions) deck.
