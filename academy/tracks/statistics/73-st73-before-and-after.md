---
title: "ST73: Before and after"
group: "Unit 5: Tests"
summary: Compare everybody with themselves.
---
## What you'll learn

- what paired data are
- why pairs find small effects
- a test that only counts plus and minus

## The typing course

Six people take a typing course. How many words per minute do they type?

| | Ana | Ben | Cem | Dia | Eli | Fay |
|---|---|---|---|---|---|---|
| Before | 70 | 82 | 64 | 87 | 74 | 67 |
| After | 72 | 85 | 64 | 90 | 78 | 69 |
| Change | 2 | 3 | 0 | 3 | 4 | 2 |

If you test the two rows like two separate groups, you get a p-value of 0.68. Nothing to see. No wonder: the people are very different. The fast ones type 20 words more than the slow ones, and the few words from the course drown in that.

But look at the last row. Nobody got worse, and five of six got better!

> **If the values come in pairs, take the difference in each pair first. Then test if the mean of the differences is 0.**

## One list instead of two

The differences are 2, 3, 0, 3, 4 and 2. Their mean is $`\frac{14}{6} \approx 2.33`$, and their standard deviation is about 1.37. So

```math
t = \frac{2.33 - 0}{1.37 / \sqrt{6}} \approx 4.17
```

With 5 degrees of freedom, the p-value is 0.0086. The same numbers, the same six people, but now the effect is clear.

You've removed the largest source of noise: the differences **between** the people. Everybody is their own comparison.

```graph
alt: Six lines from before to after. The lines start at very different heights, but nearly all of them go up a little.
title: Words per minute, one line for each person
x: 0.4..2.6
y: 58..95
segment (1, 70) (2, 72)
segment (1, 82) (2, 85)
segment (1, 64) (2, 64)
segment (1, 87) (2, 90)
segment (1, 74) (2, 78)
segment (1, 67) (2, 69)
text (1, 92.5) "before"
text (2, 93.5) "after"
```

Pairs are everywhere: the left and the right eye, twins, the same road before and after a new speed limit, the same photo judged by two people.

## Only plus or minus

Sometimes you can't measure the difference, but only see its direction. Ten people try two cookies, and 9 like the new one better. If there's no difference, each of them is like a coin toss. So count the plus signs:

```math
2 \cdot \frac{\binom{10}{9} + \binom{10}{10}}{2^{10}} = \frac{22}{1024} \approx 0.021
```

This is the **sign test**. If somebody sees no difference at all, leave them out. It needs no bell curve and no standard deviation, and wild values don't disturb it. The price: it throws away **how large** the differences are. For the typing course, it would have 5 plus signs of 5, and a p-value of 0.0625. The t-test saw more.

## Is it really the course?

They got better after the course. Because of it? Maybe they'd have got better anyway, by typing every day. Or they knew the test the second time.

There's one more reason, and it fools even doctors. People often look for help when things are at their worst. Afterwards, it mostly gets better by itself, with or without help. This is **regression to the mean**: after something extreme, something more normal usually follows.

So the best plan has both: a before and an after, **and** a second group without the course.

> [!PITFALL]
> The other way round is wrong, too. If there's nothing that ties a value in the first list to one in the second list, you may not subtract them line by line.

> [!TIP]
> `ttest([2, 3, 0, 3, 4, 2])` ([try it](/math#ttest%28%5B2%2C%203%2C%200%2C%203%2C%204%2C%202%5D%29)) tests the differences against 0. [`binomtest(9, 10, 1/2)`](/math#binomtest%289%2C%2010%2C%201%2F2%29) is the sign test.

## Practice

Paired, or two separate groups?

1. The blood pressure of 20 patients, before and after a pill
2. The grades of 20 students in one town, and of 20 students in another town
3. The time that 15 people need with the left hand, and with the right hand

The differences of seven people are 1, 3, 2, 0, 4, 1 and 3.

4. What's their mean?
5. How many degrees of freedom does the t-test have?
6. Take 0.5 for the standard error of the mean. How many standard errors is the mean away from 0?
7. For a sign test, how many plus signs are there?

Now the sign test.

8. Eight people try something, and one sees no difference. The other 7 all find it better. What's the two-sided p-value, as a fraction?
9. A player has the best day of the season, and is on the cover of a magazine. The week after, the player is worse. Was it the magazine?

:::solution Answers
1. Paired
2. Two groups
3. Paired
4. 2
5. 6
6. 4
7. 6
8. $`\dfrac{2}{128}`$
9. No
:::

## Self-check

> [!CHECK]
> - When are data paired?
> - Why does a paired test see more?
> - What's regression to the mean?

## Checkpoint

The sign test needs no bell curve. There's an even better idea like that, and it only needs a pile of cards. [ST74](/tracks/statistics/st74-shuffle-the-labels).
