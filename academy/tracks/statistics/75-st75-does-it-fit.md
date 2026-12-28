---
title: "ST75: Does it fit?"
group: "Unit 5: Tests"
summary: One number for all six sides of the die.
---
## What you'll learn

- how to compare many counts with what you expect
- what chi-squared means
- how to read the chi-squared curve

## Sixty throws

You throw a die 60 times:

| Side | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| Seen | 8 | 12 | 9 | 11 | 6 | 14 |
| Expected | 10 | 10 | 10 | 10 | 10 | 10 |

14 sixes and only 6 fives. Is the die loaded? You could test every side on its own. But that would be six tests, and [ST77](/tracks/statistics/st77-many-tests-many-false-alarms) shows why that's a bad idea. You want **one** number that says how far off all of them are.

The differences are -2, 2, -1, 1, -4 and 4. Their sum is 0, as always. So square them. And divide by the expected number, because 4 too many mean a lot if you expect 10, and nothing if you expect 10,000:

```math
\frac{4}{10} + \frac{4}{10} + \frac{1}{10} + \frac{1}{10} + \frac{16}{10} + \frac{16}{10} = 4.2
```

> **Chi-squared adds up (seen − expected)² divided by expected, for all the groups:**

```math
\chi^2 = \sum \frac{(O - E)^2}{E}
```

It's the Greek letter chi, read like "kai". $`O`$ is what you've **observed**, and $`E`$ what you **expected**. 0 means a perfect fit. The larger it is, the worse the fit.

## How large is large?

Even a perfect die gives you some chi-squared. There's a curve for that, and it depends on the **degrees of freedom**: the number of groups minus 1. Why minus 1? If you know five of the counts, the sixth one is fixed, because all of them add up to 60.

```graph
alt: The chi-squared curve for 5 degrees of freedom. It starts at 0, has its top at 3, and falls slowly to the right. The part to the right of 4.2 is filled, about half of everything.
title: To the right of c, with n degrees of freedom
x: -1..20
y: -0.013..0.2
slider c = 4.2 (0..16 step 0.1)
slider n = 5 (3..10)
chisquare n from c to 200 "p-value"
```

For 4.2 and 5 degrees of freedom, 0.52 of the curve is further to the right. More than half of all good dice look worse than yours. There's nothing wrong with it.

Only the **right** end counts. Too large a chi-squared means a bad fit. A tiny one means a very good fit, and there's nothing wrong with that.

The lines at 5%:

| Degrees of freedom | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Suspicious from | 3.84 | 5.99 | 7.81 | 9.49 | 11.07 |

The first one is an old friend: $`1.96^2 \approx 3.84`$. With two groups, chi-squared is just $`z^2`$.

## Mendel's peas

The groups needn't be equally likely. In the 1860s, Gregor Mendel crossed peas, and expected four kinds in the ratio 9 : 3 : 3 : 1. He counted 556 peas:

| | Round, yellow | Round, green | Wrinkled, yellow | Wrinkled, green |
|---|---|---|---|---|
| Seen | 315 | 108 | 101 | 32 |
| Expected | 312.75 | 104.25 | 104.25 | 34.75 |

The first expected number is $`556 \cdot \frac{9}{16} = 312.75`$. Chi-squared is 0.47, with 3 degrees of freedom, and the p-value is 0.93. It fits very well.

Almost too well, by the way. Fisher added up all of Mendel's experiments later, and found that they fit much better than luck allows. People still argue about how that happened.

> [!PITFALL]
> Put in **counts**, never percents. 14 of 60 and 23% aren't the same thing here. And you should expect at least 5 in each group. If it's less, put small groups together.

> [!TIP]
> `chisqfit([8, 12, 9, 11, 6, 14])` ([try it](/math#chisqfit%28%5B8%2C%2012%2C%209%2C%2011%2C%206%2C%2014%5D%29)) if all groups are equally likely, `chisqfit([315, 108, 101, 32], [9, 3, 3, 1])` ([try it](/math#chisqfit%28%5B315%2C%20108%2C%20101%2C%2032%5D%2C%20%5B9%2C%203%2C%203%2C%201%5D%29)) if they aren't.

## Practice

You toss a coin 50 times, and get 30 heads and 20 tails.

1. How many heads do you expect?
2. What does the group "heads" add to chi-squared?
3. What does the group "tails" add?
4. How large is chi-squared?
5. How many degrees of freedom are there?
6. The line is at 3.84. Is the coin suspicious?

A bag of 120 candies should have red, green and blue ones in the ratio 1 : 2 : 1.

7. How many red ones do you expect?
8. You count 30 red, 48 green and 42 blue ones. How large is chi-squared?
9. The line for 2 degrees of freedom is at 5.99. Does the bag fit the ratio, at 5%?

:::solution Answers
1. 25
2. 1
3. 1
4. 2
5. 1
6. No
7. 30
8. 7.2
9. No
:::

## Self-check

> [!CHECK]
> - Why do you square the differences, and why do you divide?
> - How many degrees of freedom does a die have?
> - Why does only the right end of the curve count?

## Checkpoint

With one more trick, chi-squared can answer another kind of question: do two things have anything to do with each other? [ST76](/tracks/statistics/st76-are-they-connected).
