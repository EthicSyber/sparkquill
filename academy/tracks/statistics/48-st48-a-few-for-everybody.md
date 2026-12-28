---
title: "ST48: A few for everybody"
group: "Unit 4: Samples and estimates"
summary: Taste one spoon, and you know the soup. If you stirred it first.
---
## What you'll learn

- what a population and a sample are
- how a sample gives you an estimate for everybody
- why the size of the population hardly matters

## One spoon of soup

You want to know if the soup needs salt. You don't eat the whole pot. You stir, take one spoon, and taste.

Statistics works the same way. Everything you want to know about is the **population**: all the soup, all voters of a country, all lamps that a factory makes. What you really look at is the **sample**: one spoon, 1000 voters, 50 lamps.

Why not look at everything? It can cost too much or take too long. And sometimes it would destroy what you check. If you test how long lamps burn, a lamp is broken after the test. A factory that tests them all has nothing left to sell.

## From the sample to everybody

*A town has 40,000 homes. You ask 200 of them, and 62 have a cat. How many homes in the town have one?*

The share in the sample is $`\frac{62}{200} = 0.31`$. If the sample is like the town, the share there is about the same. So your best guess is

```math
0.31 \cdot 40000 = 12400
```

> **An estimate takes a number from the sample, and uses it for the whole population.**

The two numbers have different names and letters, because they're different things. A number about the population is a **parameter**. It's fixed, but you don't know it. A number from the sample is a **statistic**. You know it, but with another sample it would be another number.

| | Population | Sample |
|---|---|---|
| Mean | $`\mu`$ | $`\bar{x}`$ |
| Standard deviation | $`\sigma`$ | $`s`$ |
| Share | $`p`$ | $`\hat{p}`$ |

$`\hat{p}`$ is read "p hat". The hat says: that's only an estimate.

## A bigger pot doesn't need a bigger spoon

Does a large country need a larger sample than a small one? It feels like it should. But think of the soup. If it's well stirred, one spoon tells you as much about a pot for a hundred people as about a pot for four.

What counts is **how many you ask**, and not which part of the population that is. 1000 people say as much about 300 million as about 300 thousand. You'll see the reason in [ST53](/tracks/statistics/st53-the-spread-of-a-share).

> [!PITFALL]
> The spoon only works because you stirred. If all the salt lies at the bottom, a spoon from the top is wrong, and ten spoons from the top are wrong, too. The next lesson is about soup that nobody stirred.

> [!TIP]
> Before you believe a number about "everybody", ask two questions: who's the population, and who was in the sample?

## Practice

A company has 3000 workers. You ask 120 of them, and 45 come to work by bike.

1. How large is the population?
2. How large is the sample?
3. What's the share of bikes in the sample?
4. How many of all workers come by bike? Give your best guess.

5. You weigh 50 apples from a harvest of 8000. Their mean is 160 grams. How many kilograms does the whole harvest weigh, about?

Parameter or statistic?

6. The mean income of all people in a country
7. The share of yes among 500 people who were asked in the street

Think it through.

8. A company wants to know how hard you must pull until its ropes tear. Does it test all of them, or a sample?
9. The pot is twice as large, but the soup is well stirred. Do you need two spoons?

:::solution Answers
1. 3000
2. 120
3. 0.375
4. 1125
5. 1280
6. Parameter
7. Statistic
8. A sample
9. No
:::

## Self-check

> [!CHECK]
> - What's the difference between a population and a sample?
> - What's the difference between a parameter and a statistic?
> - Why doesn't a large country need a larger sample?

## Checkpoint

A sample stands for everybody only if it's like everybody. Often it isn't. [ST49](/tracks/statistics/st49-who-did-you-ask).
