---
title: "ST71: Testing a mean"
group: "Unit 5: Tests"
summary: It says 500 grams on the bag. Weigh a few.
---
## What you'll learn

- how to test a claim about a mean
- when you need the t curve
- what to write in the end

## The bags

A machine fills coffee into bags. Each bag should hold 500 grams on average. From long experience, you know the standard deviation: 12 grams. You weigh 36 bags. Their mean is 496 grams. Is something wrong with the machine?

The null hypothesis says $`\mu = 500`$. The standard error is

```math
\frac{12}{\sqrt{36}} = 2
```

So 496 is this many standard errors away:

```math
z = \frac{496 - 500}{2} = -2
```

On both sides together, a bell curve has 0.0455 beyond 2. That's below 5%. Luck alone would do this in 1 of 22 samples. So it's time to check the machine.

> **To test a mean, divide its distance from the claim by the standard error:**

```math
z = \frac{\bar{x} - \mu}{\sigma / \sqrt{n}}
```

## If you don't know the spread

Most of the time, nobody tells you $`\sigma`$. You have only your values, and take their standard deviation $`s`$. As in [ST58](/tracks/statistics/st58-when-you-dont-know-the-spread), that adds uncertainty, and you need the **t curve** with $`n - 1`$ degrees of freedom. The test is called a **t-test**.

*A bus is supposed to take 11 minutes. You take it five times: 12, 15, 11, 14 and 13 minutes. Does it really take longer?*

The mean is 13, and the standard deviation is $`\sqrt{2.5} \approx 1.58`$. So the standard error is

```math
\frac{1.58}{\sqrt{5}} \approx 0.707
```

and the result is this many of them away:

```math
t = \frac{13 - 11}{0.707} \approx 2.83
```

The t curve with 4 degrees of freedom has 0.047 beyond that, on both sides together. Just below 5%. With a bell curve, you'd have got 0.005, ten times less! Five values are few, and the t curve knows it.

```graph
alt: A t curve with 4 degrees of freedom and a bell curve. The ends of the t curve beyond 2.83 are filled. They are much thicker than those of the bell curve.
title: Beyond 2.83, with n degrees of freedom
x: -6..6
y: -0.035..0.45
slider n = 4 (1..40)
student n from -90 to -2.83 "Left end"
student n from 2.83 to 90 "Right end"
bell 0, 1
```

## What the result may say

A verdict is one sentence with three parts: what you found, how sure you are, and what it means.

> The five trips took 13 minutes on average, 2 more than promised ($`t = 2.83`$, 4 degrees of freedom, $`p = 0.047`$). That speaks against the timetable.

## When may you do that?

- The values must be **independent**. Five trips in the same traffic jam are really only one.
- With few values, they should look roughly like a bell. With 30 or more, the mean does that by itself, as in [ST45](/tracks/statistics/st45-why-bells-are-everywhere).
- One wild value can ruin everything. It moves the mean, and makes the spread huge. Look at the data first.

> [!PITFALL]
> Don't mix up the standard deviation and the standard error. 496 grams is only a third of a **standard deviation** away from 500. For a single bag, that's nothing. For the mean of 36 bags, it's a lot.

> [!TIP]
> [`ztest(496, 500, 12, 36)`](/math#ztest%28496%2C%20500%2C%2012%2C%2036%29) if you know the spread, `ttest([12, 15, 11, 14, 13], 11)` ([try it](/math#ttest%28%5B12%2C%2015%2C%2011%2C%2014%2C%2013%5D%2C%2011%29)) for a list, and [`ttest(13, 11, 1.58, 5)`](/math#ttest%2813%2C%2011%2C%201.58%2C%205%29) if you only have the mean, the standard deviation and the number.

## Practice

A test has a mean of 100 points and a standard deviation of 15. A class of 100 students gets 103 points on average.

1. What's the standard error?
2. How many standard errors is the class away from 100?
3. Is that significant at 5%, two-sided?
4. Is it significant at 1%?

16 lamps burn 52 hours on average, with a standard deviation of 5 hours in the sample. The company promises 50.

5. Which curve do you need: z or t?
6. How many degrees of freedom are there?
7. How many standard errors is the result away?
8. The line for 15 degrees of freedom is at 2.13. Is the result significant at 5%?
9. The line is at 2.13, and the standard error is 1.25. How far from 50 must the mean at least be to be significant? Round to a whole number of hours.

:::solution Answers
1. 1.5
2. 2
3. Yes
4. No
5. t
6. 15
7. 1.6
8. No
9. 3
:::

## Self-check

> [!CHECK]
> - When do you need the t curve?
> - How many degrees of freedom does a t-test with one list have?
> - What three things belong in a good verdict?

## Checkpoint

One group against a number is rare. Mostly you want to know which of **two** things is better. [ST72](/tracks/statistics/st72-comparing-two-groups).
