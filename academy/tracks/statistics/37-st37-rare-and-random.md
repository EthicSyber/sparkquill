---
title: "ST37: Rare and random"
group: "Unit 3: Distributions"
summary: Many chances to happen, and each of them is tiny.
---
## What you'll learn

- how to count events that have no tries
- how to use the Poisson distribution
- what random really looks like

## Typing mistakes

A long book has 500 pages and 1500 typing mistakes. That's 3 per page on average. How many pages have none? Is there a page with 8?

You could call each letter a try. There are thousands of them on a page, and each one is wrong with a tiny chance. But you don't know $`n`$, and you don't know $`p`$. You only know the average: $`n \cdot p = 3`$.

It turns out that this is enough. Make $`n`$ larger and larger and $`p`$ smaller and smaller, so that $`n \cdot p`$ stays 3. The binomial distribution settles, and it settles at this:

> **If $`\mu`$ events come on average, exactly $`k`$ of them have this chance:**

```math
P(X = k) = e^{-\mu} \cdot \frac{\mu^k}{k!}
```

It's named after Siméon Denis Poisson, who published it in 1837. The $`e`$ is the one from [AT39](/tracks/algebra-2/at39-interest-and-the-number-e). It comes in because $`\left(1 - \frac{\mu}{n}\right)^n`$ gets close to $`e^{-\mu}`$. That's the chance of no event at all.

So a page has no mistake with the chance $`e^{-3} \approx 0.0498`$. That's about 25 of the 500 pages. And 8 mistakes?

```math
e^{-3} \cdot \frac{3^8}{8!} \approx 0.0081
```

That's about 4 pages. A page with 8 mistakes doesn't mean that the writer was asleep. Luck alone does that.

```graph
alt: Bars for the number of events when 3 come on average. A slider moves the average from 0.5 to 10. The hill moves to the right and gets wider.
title: How many events, if there are m on average?
x: -0.8..18.8
y: -0.05..0.62
slider m = 3 (0.5..10 step 0.5)
poisson m
```

## When does it fit?

- The events come one at a time, and independently of each other.
- The average rate stays the same.

Calls to a help line in an hour, bugs in 1000 lines of code, raisins in a slice of cake, stars in a small piece of the sky. All of these are close to a Poisson distribution.

A famous case: for 20 years, somebody counted how many soldiers of the Prussian cavalry were killed by the kick of a horse. In 200 yearly reports, there were 122 deaths, so 0.61 per report.

| Deaths in a report | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| Reports | 109 | 65 | 22 | 3 | 1 |
| Expected by the formula | 108.7 | 66.3 | 20.2 | 4.1 | 0.6 |

Nobody would have thought that luck is so regular.

## Mean and spread are linked

The variance of the hits is $`n \cdot p \cdot (1 - p)`$. If $`p`$ is tiny, $`1 - p`$ is nearly 1. So what's left is $`n \cdot p`$:

> **The variance is $`\mu`$, and the standard deviation is $`\sqrt{\mu}`$.**

If a shop has 100 customers an hour on average, expect 100, give or take 10.

## Another length of time

3 mistakes per page make 6 on two pages, and 1.5 on half a page. First stretch the average to the time or the place you're asking about. Then use the formula.

> [!PITFALL]
> Random things come in clusters. If accidents happen quite by chance, two of them in one week are nothing special. People see patterns there, and look for a cause. Before you do, work out how often luck would do the same.

> [!TIP]
> [`poissonpdf(3, 8)`](/math#poissonpdf%283%2C%208%29) is for exactly 8 events, and [`poissoncdf(3, 2)`](/math#poissoncdf%283%2C%202%29) for at most 2.

## Practice

A web page gets 2 visits a minute on average. Round to three decimals where you need to.

1. How likely is a minute without a visit?
2. How likely is a minute with exactly one visit?
3. How likely is a minute with at least 2 visits?
4. How many visits do you expect in 2 minutes?

A shop gets 9 complaints a week on average.

5. What's the standard deviation of the number of complaints in a week?

A street light fails 0.5 times a year on average.

6. How many failures do you expect in 6 years?
7. How likely is it that it doesn't fail once in 5 years?

Think it through.

8. A Poisson distribution has the variance 6. What's its mean?
9. The chance of exactly 1 event is half of the chance of no event. What's the average number of events?

:::solution Answers
1. 0.135
2. 0.271
3. 0.594
4. 4
5. 3
6. 3
7. 0.082
8. 6
9. $`\frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - Which single number does this distribution need?
> - What do you have to do if the question is about another length of time?
> - Why do random events come in clusters?

## Checkpoint

Until now, there were bars, one for each whole number. But a time or a height can be anything in between. [ST38](/tracks/statistics/st38-chances-as-areas).
