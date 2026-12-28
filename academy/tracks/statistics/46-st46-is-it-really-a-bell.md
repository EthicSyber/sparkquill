---
title: "ST46: Is it really a bell?"
group: "Unit 3: Distributions"
summary: How to check, and what goes wrong if you don't.
---
## What you'll learn

- how to check whether data follows a bell curve
- which data never does
- why heavy tails are dangerous

## Three quick checks

You have a list of numbers, and you'd like to use a bell curve. Look first.

- **Draw it.** One hill? Roughly symmetric? If there are two peaks or a long tail, stop.
- **Count.** Are about 68% of the values within one standard deviation, and about 95% within two?
- **Ask whether it can be.** Take the mean and go down two or three standard deviations. Do you end up with impossible values?

The last one is quick and catches a lot. *People in a town wait 20 minutes at the doctor's, with a standard deviation of 25 minutes.* If that were a bell curve, how many would wait less than 0 minutes? The z-score of 0 is $`\frac{0 - 20}{25} = -0.8`$, and to the left of that is 0.21. A fifth of all people would leave before they came. So it isn't a bell. It's skewed to the right.

```graph
alt: A bell curve with the mean 20 and the standard deviation 25. The part below 0 is filled, and it holds a fifth of the area. Waiting times can't be there.
title: Waiting times that can't be
x: -60..100
y: -0.0015..0.0185
xstep: 20
bell 20, 25 from -99 to 0 "share below 0"
```

## Things that aren't bells

- **Money**: incomes, house prices, the size of companies. A few are huge.
- **Waiting times**: many short ones, a few long ones.
- **Sizes of cities, files, storms and earthquakes.**
- **Mixtures**: the heights of adults and children together have two peaks.

What do the first ones have in common? They grow by **multiplying**, and not by adding. A rich person gains 5% of a lot. If you multiply many factors, the logarithm adds them up. So often it's the logarithm of the value that follows a bell. The value itself is then called **log-normal**.

## Heavy tails

A bell curve thinks that far away is impossible. Five standard deviations above the mean? Once in 3.5 million. Ten? Not even if you had tried once a second since the universe began.

Real life doesn't always listen. On October 19, 1987, share prices in the United States fell by about 20% in one day. Measured with the usual daily changes, that was about 20 standard deviations. With a bell curve, such a day can't happen. It did.

Distributions like that have **heavy tails**: most days are quiet, but the rare wild day is much wilder than a bell curve would ever allow. Banks have gone broke because their models were bells.

> [!PITFALL]
> A bell curve can fit well in the middle and be terribly wrong in the tails. For questions about the usual case, that's fine. For questions about disasters, it isn't.

## So when may you use it?

> **For sums and means of many independent values: yes, thanks to the central limit theorem. For single values: only after a look at the data.**

Heights within one group, errors of measurement, and the filling of machines are usually fine.

> [!TIP]
> Type your list into [`summary(3, 5, 5, 6, 6, 6, 7, 7, 9)`](/math#summary%283%2C%205%2C%205%2C%206%2C%206%2C%206%2C%207%2C%207%2C%209%29) and press "Draw the graph" for a first look. If the mean and the median are far apart, it isn't a bell.

## Practice

A shop says that its customers spend 30 dollars on average, with the standard deviation 20 dollars.

1. What's the z-score of 0 dollars?
2. If it were a bell curve, which share would spend less than 0 dollars? Use the table in [ST41](/tracks/statistics/st41-one-bell-for-all).
3. Can it be a bell curve?

Would you use a bell curve?

4. The number of followers of people on a social network
5. The errors of a good scale
6. The heights of all people in a primary school, children and teachers together

You have 50 values, and you want to check for a bell curve.

7. You find 80% of them within two standard deviations. How many values are that?
8. About how many percent should be within one standard deviation?
9. Does the list from problem 7 look like a bell curve?

:::solution Answers
1. -1.5
2. 0.0668
3. No
4. No
5. Yes
6. No
7. 40
8. 68
9. No
:::

## Self-check

> [!CHECK]
> - Which three quick checks do you do?
> - Why aren't incomes normal?
> - What is a heavy tail?

## Checkpoint

You know six distributions now. How do you choose? [ST47](/tracks/statistics/st47-which-distribution).
