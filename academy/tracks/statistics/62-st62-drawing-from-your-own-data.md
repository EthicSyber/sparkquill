---
title: "ST62: Drawing from your own data"
group: "Unit 4: Samples and estimates"
summary: No formula? Let your sample play the population.
---
## What you'll learn

- how to get an interval without any formula
- how the bootstrap works, and why
- what it can't do

## A list without a formula

*Ten people waited 3, 5, 6, 8, 8, 9, 12, 15, 21 and 40 minutes. How long is the wait on average?*

The mean is 12.7 minutes. And the net? A t interval wants values that look like a bell. These don't: most are small, and one is huge. And what if you want an interval for the **median**, or for some other number that has no formula?

If you could, you'd draw many new samples from all people, and look at how much the result jumps. But you only have this one sample.

## Pull yourself up

In 1979, Bradley Efron had an idea that sounds like cheating:

> **Your sample is the best picture of the population that you have. So draw new samples from your sample.**

Draw 10 values from your list, and **put each one back** before the next. So some come twice, and some not at all. Take the mean. Do that 1000 times, sort the results, and cut off 2.5% at each end. What's left is a 95% interval.

It's called the **bootstrap**, after the story of somebody who pulls themselves out of a swamp by their own boots.

For the ten people, 1000 draws give about 7.3 to 19.5 minutes. It goes 5.4 down, but 6.8 up. The interval noticed by itself that the data is lopsided. The t interval would go from 4.9 to 20.5, the same way to both sides.

## A case you can check by hand

Take a list with only three values: 1, 2 and 6. There are $`3^3 = 27`$ ways to draw three of them with putting back. Here are the sums of all 27:

```graph
alt: Bars for how often each sum comes up among the 27 draws from 1, 2 and 6. The sum 3 comes once, 4 three times, 5 three times, 6 once, 8 three times, 9 six times, 10 three times, 13 three times, 14 three times and 18 once.
title: Sums of all 27 draws
x: 0.3..10.7
y: -0.8..6.8
bars 1, 3, 3, 1, 3, 6, 3, 3, 3, 1 "3, 4, 5, 6, 8, 9, 10, 13, 14, 18"
```

The mean of all these draws is 3, just like the mean of 1, 2 and 6. The picture isn't about finding a better mean. It shows how much the mean **jumps**. With 10 values, there are $`10^{10}`$ ways, so nobody lists them. 1000 random ones are enough for a good picture.

## What it can't do

- It doesn't make your data better. If the sample is biased, all the new ones are, too.
- It needs a sample that isn't tiny. With 5 values, the net is usually too narrow. From 20 or 30 values on, it's fine.
- It's bad at extremes. No new draw can ever have a value above 40, so don't use it for the largest value of all.

> [!PITFALL]
> 10,000 draws instead of 1000 make the ends of the interval smoother. They don't make it narrower, because they add no information. Only more **people** do that.

> [!TIP]
> `bootstrap([3, 5, 6, 8, 8, 9, 12, 15, 21, 40], 1000, 1)` ([try it](/math#bootstrap%28%5B3%2C%205%2C%206%2C%208%2C%208%2C%209%2C%2012%2C%2015%2C%2021%2C%2040%5D%2C%201000%2C%201%29)) does it. Change the last number, and you get other luck.

## Practice

Your sample is 2, 4 and 9. You draw three values with putting back.

1. How many ways are there?
2. Can you draw 2, 2 and 9?
3. Can you draw 2, 4 and 5?
4. What's the mean of the draw 4, 9, 9?
5. What's the smallest mean that a draw can have?
6. How likely is it that the 9 isn't in the draw at all?

7. How many ways are there for a sample of 4 different values?
8. You have 1000 means in order, and you want the middle 90%. How many do you cut off at each end?
9. You draw 100,000 times instead of 1000. Does that tell you more about the people you didn't ask?

:::solution Answers
1. 27
2. Yes
3. No
4. $`\frac{22}{3}`$
5. 2
6. $`\frac{8}{27}`$
7. 256
8. 50
9. No
:::

## Self-check

> [!CHECK]
> - Why do you put each value back?
> - How do 1000 means turn into an interval?
> - Why don't more draws make the interval narrower?

## Checkpoint

You have all the tools now. Use them on the numbers in the news. [ST63](/tracks/statistics/st63-reading-a-poll).
