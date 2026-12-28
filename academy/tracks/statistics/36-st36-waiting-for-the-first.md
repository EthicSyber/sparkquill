---
title: "ST36: Waiting for the first"
group: "Unit 3: Distributions"
summary: How long does it take until it works?
---
## What you'll learn

- how likely the first hit comes on a certain try
- how long you wait on average
- why a long wait doesn't make you due

## Roll until you get a six

Many board games start with it: you need a six to leave home. How likely does it come on **exactly the third** roll?

Then the first two were misses, and the third was a hit. There's only one order, so there's nothing to count:

```math
\frac{5}{6} \cdot \frac{5}{6} \cdot \frac{1}{6} = \frac{25}{216} \approx 0.116
```

> **The first hit comes on try $`k`$ with this chance:**

```math
P(X = k) = (1 - p)^{k - 1} \cdot p
```

This is the **geometric distribution**. Each bar is the one before it times $`1 - p`$, like the geometric sequences in [AT52](/tracks/algebra-2/at52-the-same-factor).

```graph
alt: Bars for the try on which the first hit comes. The first bar is the highest, and each bar after it is lower by the same factor. A slider changes the chance of a hit.
title: On which try does the first hit come?
x: 0.2..20.8
y: -0.035..0.4
slider p = 0.17 (0.05..0.35 step 0.01)
geometric p
```

Look closely. The most likely single result is the **first** try, always. Yet most of the time it takes longer, because all the other bars together weigh more.

## Longer than that

*How likely do you still wait after 6 rolls?* Then all six were misses: $`\left(\frac{5}{6}\right)^6 \approx 0.335`$. One player in three is still at home. After 12 rolls it's $`\left(\frac{5}{6}\right)^{12} \approx 0.112`$.

> **No hit in $`k`$ tries: $`(1 - p)^k`$. A hit by then: $`1 - (1 - p)^k`$**

That's "at least once" from [ST21](/tracks/statistics/st21-at-least-once), seen from the other side.

## How long on average?

If 1 of 6 rolls is a six, then a six comes every 6 rolls on average. So the average wait is 6 rolls.

> **On average, the first hit comes on try number $`\frac{1}{p}`$.**

Here's a neat reason. Call the average wait $`w`$. You always need the first try. With the chance $`1 - p`$ it's a miss, and then you're back at the start, with $`w`$ more tries ahead of you on average. So $`w = 1 + (1 - p) \cdot w`$, and that gives $`p \cdot w = 1`$.

## Still not due

You've waited for ten rolls without a six. How long do you have to wait from now on, on average? Six rolls. The same as at the start.

> [!PITFALL]
> The past doesn't count. $`P(\text{four more} | \text{ten already})`$ is the same as $`P(\text{four})`$. This distribution has **no memory**, because the die has none.

> [!TIP]
> [`geompdf(1/6, 3)`](/math#geompdf%281%2F6%2C%203%29) is for exactly the third try, and [`geomcdf(1/6, 4)`](/math#geomcdf%281%2F6%2C%204%29) for the fourth or earlier.

## Practice

You toss a coin until you get heads.

1. How likely does it take exactly 3 tosses?
2. How likely does it take at most 3?
3. How many tosses does it take on average?

A trick works with the chance 0.2 each time.

4. How likely does it work for the first time on the third try?
5. How likely does it work within 3 tries?
6. How many tries do you need on average?

7. A phone call goes through with the chance 0.7. How likely do you need more than 3 calls?

Think it through.

8. One cereal box in 20 has a prize. How many do you open on average until you find one?
9. You've opened 12 cans without a prize, and one in 8 has one. How many more do you need on average?

:::solution Answers
1. $`\frac{1}{8}`$
2. $`\frac{7}{8}`$
3. 2
4. 0.128
5. 0.488
6. 5
7. 0.027
8. 20
9. 8
:::

## Self-check

> [!CHECK]
> - Why is there nothing to count in this formula?
> - Which try is the most likely one for the first hit?
> - Why is the average wait 1 divided by p?

## Checkpoint

Some things don't come in tries at all. They just happen, now and then. [ST37](/tracks/statistics/st37-rare-and-random).
