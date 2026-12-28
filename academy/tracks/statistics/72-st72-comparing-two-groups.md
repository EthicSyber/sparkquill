---
title: "ST72: Comparing two groups"
group: "Unit 5: Tests"
summary: Half of the people see the red button. The others see the blue one.
---
## What you'll learn

- how to test two shares against each other
- how to test two means
- why chance should deal out the groups

## The red button

A shop on the internet wants to know if a red button sells more than a blue one. Chance decides for each visitor which one they see.

| | Visitors | Buyers | Share |
|---|---|---|---|
| Red | 1000 | 150 | 15% |
| Blue | 1000 | 120 | 12% |

Three points more! Is that the button, or luck?

**The null hypothesis:** the color doesn't matter. Then both groups are really **one** group, with one share. The best guess for it takes everybody together:

```math
\frac{150 + 120}{1000 + 1000} = 0.135
```

This is the **pooled** share. It goes under the root of the standard error, once for each group:

```math
\sqrt{0.135 \cdot 0.865 \cdot \left( \frac{1}{1000} + \frac{1}{1000} \right)} \approx 0.0153
```

And the difference, counted in standard errors:

```math
z = \frac{0.15 - 0.12}{0.0153} \approx 1.96
```

The p-value is 0.0496. That's just below the line, by a hair. A careful shop lets the experiment run on with new visitors, before it paints everything red.

> **If two groups are really the same, their difference should be near 0. The test counts how many standard errors it's away from 0.**

## Two means

It's the same idea with things you measure. Two kinds of tomatoes, and the weight per plant in kilograms:

- with the new soil: 12, 15, 14, 17. The mean is 14.5.
- with the old soil: 9, 11, 12, 10. The mean is 10.5.

You know the standard error of a difference from [ST59](/tracks/statistics/st59-is-there-a-difference): the two errors add like the sides of a right triangle. Here they're 1.04 and 0.65:

```math
\sqrt{1.04^2 + 0.65^2} \approx 1.23
```

The difference of 4 kilograms is more than 3 standard errors. You've found both spreads from the data, so it's the t curve again. The p-value is 0.022.

The degrees of freedom come from a long formula by Bernard Welch. That's work for a computer. By hand, you take the smaller group minus 1, and you're on the safe side.

```graph
alt: Two rows of dots for the weights. The upper row, new soil, lies at 12, 14, 15 and 17. The lower row, old soil, at 9, 10, 11 and 12.
title: Kilograms per plant
x: 7.5..18.5
y: -0.4..3.4
grid: none
segment (8, 2) (18, 2)
segment (8, 0.7) (18, 0.7)
text (9.3, 2.4) "new soil"
text (16.5, 1.1) "old soil"
point (12, 2)
point (14, 2)
point (15, 2)
point (17, 2)
point (9, 0.7)
point (10, 0.7)
point (11, 0.7)
point (12, 0.7)
dashed segment (14.5, 1.6) (14.5, 2.9)
dashed segment (10.5, 0.3) (10.5, 1.6)
text (14.5, 3.15) "14.5"
text (10.5, 0) "10.5"
```

## Who deals out the groups?

Imagine that visitors could **choose** the color. Or that the red button was shown on weekends, and the blue one on other days. Then a difference could come from the people or from the day, and not from the button.

If chance deals out the groups, everything else is spread evenly, too: age, mood, weather, even the things you've never thought of. That's a **randomized experiment**. In medicine, the ones who get no real treatment take a **placebo**, a pill without any effect. Ideally, neither the patients nor the doctors know who's got what.

Only then may you say "the button **causes** it". The best formula doesn't help if the groups were different from the start.

> [!PITFALL]
> Don't test each group on its own, and then compare the verdicts. "Red is significant, blue isn't" doesn't mean that red and blue differ. Test the **difference**.

> [!TIP]
> [`proptest(150, 1000, 120, 1000)`](/math#proptest%28150%2C%201000%2C%20120%2C%201000%29) compares two shares, and `ttest([12, 15, 14, 17], [9, 11, 12, 10])` ([try it](/math#ttest%28%5B12%2C%2015%2C%2014%2C%2017%5D%2C%20%5B9%2C%2011%2C%2012%2C%2010%5D%29)) two lists.

## Practice

Two versions of an email go to 1000 people each. 60 answer the first one, and 40 the second one.

1. What's the share for the first one?
2. What's the share for the second one?
3. What's the pooled share?
4. How large is the difference of the shares?
5. The standard error is 0.00975. How many standard errors is the difference? Round to a whole number.
6. Is it significant at 5%?

Two groups have the means 23 and 15. Their standard errors are 3 and 4.

7. What's the standard error of the difference?
8. One group has 5 values, the other one has 9. How many degrees of freedom do you take by hand, to be on the safe side?
9. People who drink tea are healthier than people who don't. Was this a randomized experiment?

:::solution Answers
1. 0.06
2. 0.04
3. 0.05
4. 0.02
5. 2
6. Yes
7. 5
8. 4
9. No
:::

## Self-check

> [!CHECK]
> - What does the null hypothesis say about two groups?
> - What's a pooled share?
> - Why should chance deal out the groups?

## Checkpoint

The tomatoes in one group had nothing to do with those in the other one. But what if you measure the same people twice? [ST73](/tracks/statistics/st73-before-and-after).
