---
title: "ST45: Why bells are everywhere"
group: "Unit 3: Distributions"
summary: Add up enough luck of any kind, and it turns into a bell.
---
## What you'll learn

- the most important theorem of statistics
- why so many things follow a bell curve
- how to use it for means

## From flat to bell

One die is flat: six bars, all alike. The sum of two dice is a triangle. And here are three:

```graph
alt: Bars for the number of ways to get each sum with three dice, from 3 to 18: 1, 3, 6, 10, 15, 21, 25, 27, and then the same backwards. They look like a bell.
title: In how many ways do three dice give each sum?
x: 0.3..16.7
y: -3.5..30
bars 1, 3, 6, 10, 15, 21, 25, 27, 27, 25, 21, 15, 10, 6, 3, 1 "3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18"
```

With only three dice, the bell is already there. Nothing about a single die looks like a bell. It comes from the **adding**.

> **The central limit theorem: if you add many independent values of the same kind, the sum is close to a bell curve, whatever the single values look like.**

It works for dice, for coins, for the time of phone calls, and for the prices in a shopping cart. The single values can be flat, skewed or have two peaks. You only need enough of them, and a standard deviation that isn't infinite.

## Why it happens

For three dice, a sum of 3 comes in one way only: 1, 1, 1. A sum of 10 comes in 27 ways. To get an extreme sum, **all** the values have to be extreme in the same direction. For a sum in the middle, there are lots of ways: high and low ones cancel.

That's also why bells are everywhere in nature. Your height is the sum of the effects of many genes, food, sleep and more. The error of a measurement is the sum of many small shakes. Each one alone can have any shape. Together, they make a bell.

## The mean is a sum, too

The mean of $`n`$ values is their sum divided by $`n`$. So it follows a bell curve as well. You know its two numbers from [ST30](/tracks/statistics/st30-adding-up-luck):

> **The mean of $`n`$ independent values is close to normal, with the mean $`\mu`$ and the standard deviation $`\frac{\sigma}{\sqrt{n}}`$.**

*Phone calls take 4 minutes on average, with the standard deviation 4 minutes. That's strongly skewed. You take 64 calls. How likely is their mean above 5 minutes?*

The mean of 64 calls has the standard deviation $`\frac{4}{\sqrt{64}} = 0.5`$. So 5 minutes is $`\frac{5 - 4}{0.5} = 2`$ standard deviations above. That's about 0.023. A single call takes longer than 5 minutes quite often. A mean of 64 calls hardly ever does.

```graph
alt: A bell curve for the mean of n calls with the middle at 4 minutes. A slider changes n from 16 to 400, and the curve gets narrower and higher. The area above 5 minutes is filled.
title: The mean of n calls
x: 1..7
y: -0.15..2.2
slider n = 64 (16..400 step 4)
bell 4, 4/sqrt(n) from 5 to 99 "chance of a mean above 5 minutes"
```

## How many are enough?

If the single values are roughly symmetric, 10 are plenty. For skewed ones, people often take 30 as a rule of thumb. If they're extremely skewed, such as damages from storms, even 1000 may not be enough.

> [!PITFALL]
> The theorem is about sums and means, and **not** about the data. If you ask a million people for their income, the million numbers don't become a bell. They stay skewed for ever. What becomes a bell is the mean of many of them.

This theorem carries the rest of the track. Whatever you measure, the mean of a good sample follows a bell curve that you know. So you can say how far off it probably is.

## Practice

You roll three dice.

1. In how many ways do you get a sum of 6?
2. A sum of 11 is as likely as a sum of 10. How many ways are there for 11?

Trips to work take 40 minutes on average, with the standard deviation 5 minutes. You take the mean of 100 trips.

3. What's the standard deviation of that mean?
4. The mean of the 100 trips is 41 minutes. What's its z-score?
5. The area to the left of that z-score is 0.9772. How likely is a mean above 41 minutes?

6. One value has the standard deviation 30. What's the standard deviation of the mean of 36 values?

Yes or no?

7. You collect the incomes of a million people. Do the incomes follow a bell curve?
8. You take many samples of 200 people each, and write down the mean income of each sample. Do these means follow a bell curve, more or less?

9. How many values do you need for a mean with the standard deviation 1, if a single one has 10?

:::solution Answers
1. 10
2. 27
3. 0.5
4. 2
5. 0.0228
6. 5
7. No
8. Yes
9. 100
:::

## Self-check

> [!CHECK]
> - What has to be added so that a bell comes out?
> - Why are extreme sums rare?
> - What does the theorem not say about your data?

## Checkpoint

It's tempting to see bells everywhere now. [ST46](/tracks/statistics/st46-is-it-really-a-bell).
