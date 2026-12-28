---
title: "ST34: At most, at least"
group: "Unit 3: Distributions"
summary: Add several bars, or take away the ones you don't want.
---
## What you'll learn

- how to answer "at most", "at least" and "between"
- when it's shorter to go the other way
- why airlines sell more tickets than they have seats

## Guessing a test

A test has 10 questions with 4 answers each. You guess everything. How likely do you pass with 5 or more right answers?

That's not one bar. It's six of them: 5, 6, 7, 8, 9 and 10 hits, with $`n = 10`$ and $`p = 0.25`$. Add them all, and you get about 0.078. So don't count on it.

```graph
alt: Bars for the number of right answers when you guess 10 questions with the chance 0.25 each. The bars from 5 on are filled. Two sliders choose the first and the last bar that count.
title: Guessing 10 questions
x: -0.8..10.8
y: -0.03..0.33
slider a = 5 (0..10 step 1)
slider b = 10 (0..10 step 1)
binomial 10, 0.25 from a to b "chance of a to b right answers"
```

## The other way around

*How likely do you get at least one right?* That would be ten bars. The rest is just one: no right answer at all.

```math
1 - 0.75^{10} \approx 0.944
```

> **"At least $`k`$" is 1 minus "at most $`k - 1`$".**

Calculators and tables usually know only "at most". So you turn each question into that:

| Question | With "at most" |
|---|---|
| at most 3 | at most 3 |
| fewer than 3 | at most 2 |
| at least 3 | 1 minus at most 2 |
| more than 3 | 1 minus at most 3 |
| from 3 to 6 | at most 6 minus at most 2 |

> [!PITFALL]
> For "from 3 to 6", take away "at most **2**", and not "at most 3". The 3 belongs to what you want.

## Too many tickets

A plane has 150 seats. From experience, 5% of the people with a ticket don't show up. The airline sells 160 tickets. How likely do more than 150 people come?

Here $`n = 160`$, $`p = 0.95`$, and you want at least 151 hits. By hand, that's hopeless. A computer says about 0.72. Selling that many would be a bad idea. With 155 tickets, it's about 0.11, and the airline has to decide whether that's worth it.

The model has a weak spot. Families miss a flight together, so the tries influence each other a little. Real planners know that, and they're more careful.

> [!TIP]
> [`binomcdf(10, 0.25, 4)`](/math#binomcdf%2810%2C%200.25%2C%204%29) is "at most 4", and [`binombetween(10, 0.25, 5, 10)`](/math#binombetween%2810%2C%200.25%2C%205%2C%2010%29) adds the bars from 5 to 10. Try the plane with [`binombetween(155, 0.95, 151, 155)`](/math#binombetween%28155%2C%200.95%2C%20151%2C%20155%29).

## Practice

You toss a fair coin 4 times.

1. How likely are at most 2 heads?
2. How likely are at least 3 heads?
3. How likely are at most 3 heads?

A printer works with the chance 0.8 each time. You print 3 pages.

4. How likely do at least 2 come out right?
5. How likely is at most 1 right?

6. An egg is broken with the chance 0.1. How likely is at least one broken egg among 3?

Think it through.

7. You need "at least 8". Which number belongs into 1 minus "at most ..."?
8. "At most 6" has the chance 0.7, and "at most 3" has the chance 0.25. How likely is it from 4 to 6?
9. How many bars do you have to add for "from 12 to 15"?

:::solution Answers
1. $`\frac{11}{16}`$
2. $`\frac{5}{16}`$
3. $`\frac{15}{16}`$
4. 0.896
5. 0.104
6. 0.271
7. 7
8. 0.45
9. 4
:::

## Self-check

> [!CHECK]
> - What's the opposite of "at least 4"?
> - How do you get "from 3 to 6" with "at most"?
> - Why does an airline sell more tickets than it has seats?

## Checkpoint

How many hits should you expect, and how far off can you be? There's no need for the whole table. [ST35](/tracks/statistics/st35-the-usual-number-of-hits).
