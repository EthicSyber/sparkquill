---
title: "ST65: The p-value"
group: "Unit 5: Tests"
summary: How rare would that be, if nothing were going on?
---
## What you'll learn

- what a p-value is
- why you count "at least as extreme", and not just "exactly"
- what a p-value doesn't tell you

## 16 of 20

You toss a coin 20 times, and get 16 heads. Is the coin loaded? The null hypothesis says that it's fair. Then you'd expect 10 heads, and the number of heads is binomial, as in [ST33](/tracks/statistics/st33-hits-in-n-tries).

The chance of **exactly** 16 heads is

```math
\binom{20}{16} \cdot 0.5^{20} \approx 0.0046
```

But that isn't a good measure. If you toss a coin 1000 times, exactly 500 heads has a chance of only 2.5%, and that's the most ordinary result there is. Every single result is rare if there are many of them.

So you ask another question: how likely is a result **at least as far out** as this one? If 16 heads make you suspicious, then 17, 18, 19 and 20 would do so even more. Add them all:

```math
P(X \ge 16) \approx 0.0059
```

> **The p-value is the chance of a result at least as extreme as yours, if the null hypothesis is true.**

```graph
alt: The bars for the number of heads in 20 tosses of a fair coin. The bars from the slider's value up to 20 are filled. For 16 they are tiny.
title: How likely are at least k heads?
x: -1..21
y: -0.016..0.2
slider k = 16 (10..20)
binomial 20, 0.5 from k to 20 "p"
```

## How to read it

- A **small** p-value says: if it were just luck, this would be rare. So luck is a bad explanation.
- A **large** p-value says: luck alone does this all the time. So you have no reason to believe in more.

0.0059 means about 6 times in 1000. If 1000 people each toss a fair coin 20 times, about 6 of them get 16 heads or more. You may be one of them. But you wouldn't bet on it.

For 12 heads, the p-value is 0.25. One in four people gets that with a fair coin.

## What it doesn't say

This is the most misunderstood number in statistics. A p-value of 0.0059 does **not** mean:

- "The coin is fair with a chance of 0.59%." The p-value starts with a fair coin. It can't tell you how likely that is.
- "The coin is loaded with a chance of 99.41%." That's the same mistake.
- "The coin is badly loaded." A tiny unfairness gives you a tiny p-value, too, if you toss often enough.

It's the same trap as in [ST24](/tracks/statistics/st24-turn-it-around). The chance of the **result, if it's luck** isn't the chance that **it was luck, given the result**. If you find the coin in a shop for magic tricks, 16 heads mean something else than with a coin from the bank.

> [!PITFALL]
> Say it in full, with the "if": "**If** the coin is fair, 16 or more heads have the chance 0.6%." Whoever drops the "if" turns the sentence around.

> [!TIP]
> [`binomcdf(20, 1/2, 15)`](/math#binomcdf%2820%2C%201%2F2%2C%2015%29) is the chance of at most 15 heads. 1 minus that is the p-value here. [`binomtest(16, 20, 1/2)`](/math#binomtest%2816%2C%2020%2C%201%2F2%29) does it in one step, and shows both sides.

## Practice

You toss a coin 10 times. The null hypothesis says that it's fair. Write the chances as fractions.

1. How likely are 10 heads?
2. How likely are 9 heads or more?
3. How likely are 8 heads or more?
4. Write the last answer as a decimal. Round to three places.
5. From how many heads on is the chance of "that many or more" below 5%?

True or not?

6. A p-value of 0.03 means that the null hypothesis is true with a chance of 3%.
7. A large p-value proves that the null hypothesis is true.

Compare.

8. How likely are 5 heads or more in 6 tosses? Round to four places.
9. What speaks more against a fair coin: 5 heads of 6, or 9 heads of 10?

:::solution Answers
1. $`\dfrac{1}{1024}`$
2. $`\dfrac{11}{1024}`$
3. $`\dfrac{56}{1024}`$
4. 0.055
5. 9
6. No
7. No
8. 0.1094
9. The 9 of 10
:::

## Self-check

> [!CHECK]
> - What's a p-value, in one sentence with an "if"?
> - Why do you count the results that are further out, too?
> - Why isn't the p-value the chance that it was luck?

## Checkpoint

You looked only at many heads. But many tails would have made you suspicious, too. [ST66](/tracks/statistics/st66-one-side-or-two).
