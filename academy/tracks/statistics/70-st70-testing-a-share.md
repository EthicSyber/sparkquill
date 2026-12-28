---
title: "ST70: Testing a share"
group: "Unit 5: Tests"
summary: 90% arrive on time, says the company. Do they?
---
## What you'll learn

- how to test a claim about a share
- why the standard error comes from the claim
- when the bell curve is good enough

## The promise

"90% of our parcels arrive on time", says a company. You look at 200 parcels, and 170 of them were on time. That's only 85%. Is the promise wrong, or did you have bad luck?

**1. The null hypothesis.** The company is right: $`p = 0.9`$.

**2. The standard error**, if it's right. You know the formula from [ST53](/tracks/statistics/st53-the-spread-of-a-share):

```math
\sqrt{\frac{0.9 \cdot 0.1}{200}} \approx 0.0212
```

**3. How far off is it?** Count in standard errors:

```math
z = \frac{0.85 - 0.9}{0.0212} \approx -2.36
```

**4. How rare is that?** On a bell curve, about 0.009 lie to the left of -2.36. With both sides, that's 0.018.

**5. The verdict.** 0.018 is less than 0.05. If the promise were true, you'd rarely see so many late parcels. So you don't believe it.

> **To test a share, take the distance from the claim, and divide it by the standard error that belongs to the claim:**

```math
z = \frac{\hat{p} - p}{\sqrt{\frac{p (1 - p)}{n}}}
```

```graph
alt: A bell curve around 90 percent, for the shares you'd see if the promise is true. The part up to 85 percent is filled, and the same part on the other side.
title: If 90% are on time, in percent
x: 82..98
y: -0.017..0.21
bell 90, 2.12 from 60 to 85 "85% or less"
bell 90, 2.12 from 95 to 120 "95% or more"
```

## Which share goes under the root?

In [ST56](/tracks/statistics/st56-shares-with-a-margin), you used the share from your sample, because you had no other one. Here, you do have one. The test asks what happens **if the claim is true**. So the claim goes under the root, 0.9 and not 0.85.

That's the pattern of every test: pretend that the null hypothesis is true, and work out everything from there.

## Is the bell good enough?

Shares are bars, and the bell is only an approximation. It's fine if you'd expect at least 10 hits **and** at least 10 misses under the claim. Here, you'd expect 180 and 20. Good.

If there are fewer, count exactly, with the binomial distribution:

*A game promises a prize in 1 of 4 boxes. You open 12 and win nothing. Is that a lie?* You'd expect only 3 prizes, so the bell is too rough. But $`0.75^{12} \approx 0.032`$ is exact. That's the p-value for "too few prizes".

## The same share, more data

You toss a coin and get 54% heads. Is it loaded?

| Tosses | Heads | $`z`$ | p-value |
|---|---|---|---|
| 100 | 54 | 0.8 | 0.42 |
| 1000 | 540 | 2.53 | 0.011 |
| 10000 | 5400 | 8 | almost 0 |

54% can be nothing or a lot. It depends on how often you tossed.

> [!PITFALL]
> "170 of 200" and "85%" aren't the same information. Whoever tells you only the percent hides how much you may trust it.

> [!TIP]
> [`proptest(170, 200, 0.9)`](/math#proptest%28170%2C%20200%2C%200.9%29) does it with the bell curve, and [`binomtest(170, 200, 0.9)`](/math#binomtest%28170%2C%20200%2C%200.9%29) counts exactly. If they disagree, believe the second one.

## Practice

A coin is tossed 100 times, and shows heads 60 times. The null hypothesis is that it's fair.

1. What's the standard error under the null hypothesis?
2. How many standard errors is the result away?
3. A bell curve has 0.023 to the right of 2. What's the two-sided p-value?
4. Is that significant at 5%?

A school says that half of its students walk. You ask 64, and 35 of them do. That's 0.55, rounded.

5. How many standard errors is that away? Use 0.55, and the standard error 0.0625.
6. The p-value is 0.42. Does the sample speak against the school?
7. How many of the 64 would have to walk for a result 2 standard errors above one half?

A claim says 2%. You check 50 pieces.

8. How many hits would you expect?
9. Is the bell curve good enough here?

:::solution Answers
1. 0.05
2. 2
3. 0.046
4. Yes
5. 0.8
6. No
7. 40
8. 1
9. No
:::

## Self-check

> [!CHECK]
> - Which share goes under the root in a test, and why?
> - When is the bell curve good enough for a share?
> - Why can 54% be nothing in one study, and a lot in another?

## Checkpoint

Shares are yes or no. Next come things that you measure. [ST71](/tracks/statistics/st71-testing-a-mean).
