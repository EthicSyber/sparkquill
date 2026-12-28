---
title: "ST74: Shuffle the labels"
group: "Unit 5: Tests"
summary: If the groups don't matter, you can deal them out again.
---
## What you'll learn

- how to test with nothing but shuffling
- what a permutation test is
- why very small groups can never be significant

## Six cards

Three plants got music, and three didn't. They grew this many centimeters:

- with music: 5, 9, 8. The mean is $`\frac{22}{3} \approx 7.33`$.
- without: 4, 6, 2. The mean is 4.

The difference is 3.33 centimeters. Is it the music?

The null hypothesis says: the music does nothing. Then the plant with 9 centimeters would have grown 9 centimeters **anyway**. It's in the music group only because chance put it there.

So write the six numbers on cards, shuffle them, and deal three of them into the "music" pile. Do that in every possible way. There are

```math
\binom{6}{3} = 20
```

ways. How often is the difference as large as yours, just from dealing?

> **If the groups don't matter, every way to deal them out is as likely as any other. The p-value is the share of ways with a difference at least as large as yours.**

The sum of all six is 34. Your music pile has 22. Which piles of three have 22 or more?

- 9, 8 and 6, with the sum 23
- 9, 8 and 5, with the sum 22. That's yours.

And on the other side, just as far away, the sums of 12 or less:

- 2, 4 and 5, with the sum 11
- 2, 4 and 6, with the sum 12

4 of 20 ways, so the p-value is $`\frac{4}{20} = 0.2`$. Shuffling alone does this one time in five. There's no reason to buy your plants a radio.

```graph
alt: Bars for the sums of all 20 ways to choose three of the six numbers. They go from 11 to 23. The sums 11, 12, 22 and 23 have one way each.
title: The 20 ways, by the sum of the music pile
x: 0..14
y: -0.35..3.6
bars 1, 1, 1, 1, 3, 2, 2, 2, 3, 1, 1, 1, 1 "11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23"
```

## Why this is so good

This is a **permutation test**. Look at what you didn't need: no bell curve, no standard error, no table. It works for means, for medians, for anything you can calculate. And you can explain it to a child.

In fact, you've seen it before. Fisher's cups of tea in [ST64](/tracks/statistics/st64-could-it-be-luck) are the same idea: shuffle the labels, and count.

With more values, there are too many ways to list. 20 values in each group give about 138 billion. Then you let a computer shuffle a few thousand times, and count how often the difference is as large. That's enough for a good p-value, like the drawing in [ST62](/tracks/statistics/st62-drawing-from-your-own-data).

## The smallest possible p-value

Say that all three music plants had grown more than all the others: 7, 8, 9 against 1, 2, 3. It can't get any clearer. But still, there are 20 ways, and 2 of them are that extreme: yours, and its mirror image. So the p-value is 0.1.

With three against three, you can **never** get below 5%, whatever happens. You can know that before you've bought a single plant.

| Each group | Ways | Smallest two-sided p-value |
|---|---|---|
| 3 | 20 | 0.1 |
| 4 | 70 | 0.029 |
| 5 | 252 | 0.008 |

> [!PITFALL]
> The shuffling only makes sense if chance dealt out the groups in the first place, or if they could just as well have been the other way round. If the music plants stood at the window, no test in the world can tell the music from the light.

> [!TIP]
> `shuffle([5, 9, 8], [4, 6, 2])` ([try it](/math#shuffle%28%5B5%2C%209%2C%208%5D%2C%20%5B4%2C%206%2C%202%5D%29)) lists all the ways. If there are more than 5000, it shuffles at random. For yes and no in two groups, [`fisher(4, 0, 0, 4)`](/math#fisher%284%2C%200%2C%200%2C%204%29) does the same thing exactly.

## Practice

Two plants with fertilizer grew 7 and 4 centimeters. Two plants without it grew 1 and 2.

1. How many ways are there to choose two of the four?
2. What's the mean with fertilizer?
3. How large is the difference of the means?
4. What's the smallest sum that two of the four can have?
5. How many of the 6 ways are as extreme as yours, on both sides?
6. So what's the p-value? Write a fraction.

Four against four.

7. How many ways are there?
8. What's the smallest possible two-sided p-value? Write a fraction.
9. A computer shuffles 3000 times, and 39 differences are at least as large as yours. What's the p-value?

:::solution Answers
1. 6
2. 5.5
3. 4
4. 3
5. 2
6. $`\dfrac{1}{3}`$
7. 70
8. $`\dfrac{1}{35}`$
9. 0.013
:::

## Self-check

> [!CHECK]
> - What does a permutation test shuffle, and why may it do that?
> - Which p-value do you get from 4 of 20 ways?
> - Why can three against three never be significant at 5%?

## Checkpoint

So far, you've compared two groups. But a die has six sides, and there are more than two kinds of candy in the bag. [ST75](/tracks/statistics/st75-does-it-fit).
