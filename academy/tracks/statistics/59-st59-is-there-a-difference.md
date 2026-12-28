---
title: "ST59: Is there a difference?"
group: "Unit 4: Samples and estimates"
summary: Don't compare two nets. Make one net for the difference.
---
## What you'll learn

- how to compare the means of two groups
- how to compare two shares
- why the same people twice are better than two groups

## Two keyboards

100 people type on keyboard A, and reach 52 words a minute on average, with the standard deviation 10. 64 other people type on keyboard B. They reach 48, with the standard deviation 12. Is A really faster, or was it luck?

The difference is 4 words. How far is it usually off? Both means wobble, each with its own standard error: $`\frac{10}{\sqrt{100}} = 1`$ and $`\frac{12}{\sqrt{64}} = 1.5`$. From [ST30](/tracks/statistics/st30-adding-up-luck) you know that **variances** add, also for a difference. So

```math
SE = \sqrt{1^2 + 1.5^2} \approx 1.803
```

> **Square both standard errors, add them, and take the root. That's the standard error of the difference, like the long side of a right triangle.**

The rest is as always. The margin is $`1.96 \cdot 1.803 \approx 3.53`$, and the net for the difference goes from $`4 - 3.53 = 0.47`$ to $`4 + 3.53 = 7.53`$ words.

## Look for the zero

"No difference" means that the difference is 0. **Is 0 in the net?** Here it isn't, so luck alone hardly explains it: A is faster. How much? Anything from half a word to 7 words fits. So maybe it matters to you, and maybe it doesn't.

If 0 is in the net, that isn't proof that both are the same. It only says that your sample can't tell them apart. With more people, it might.

> [!PITFALL]
> Many people make a net for each group, and check whether they overlap. Here, A goes from 50.04 to 53.96, and B from 45.06 to 50.94. They overlap! And still there's a difference. Both groups would have to be off by a lot **at the same time**, and in opposite directions. That's rare, and only the net for the difference knows it.

```graph
alt: Three bars above a number line. The bars for keyboard A, from 50.04 to 53.96, and for keyboard B, from 45.06 to 50.94, overlap. The bar for the difference goes from 0.47 to 7.53 and doesn't reach 0.
title: Two nets overlap, but the difference isn't 0
grid: none
x: -3..61
y: -6..24
segment (-2, 0) (60, 0)
dashed segment (0, -1) (0, 22)
segment (50.04, 18) (53.96, 18)
segment (45.06, 12) (50.94, 12)
segment (0.47, 6) (7.53, 6)
point (52, 18)
point (48, 12)
point (4, 6)
text (52, 21) "A"
text (48, 15) "B"
text (13, 6) "A - B"
text (0, -3) "0"
text (20, -3) "20"
text (40, -3) "40"
text (60, -3) "60"
```

## Two shares

*A shop shows two versions of its page. 120 of 200 visitors buy with the first one, and 90 of 200 with the second one.*

The shares are 0.6 and 0.45, so the difference is 0.15. The standard error comes from both:

```math
\sqrt{\frac{0.6 \cdot 0.4}{200} + \frac{0.45 \cdot 0.55}{200}} \approx 0.0494
```

The margin is about 0.097, and the net goes from 0.053 to 0.247. 0 isn't in it. The first page is better. On the internet, this is called an A/B test, and it runs thousands of times a day.

## The same people twice

People differ a lot in how fast they type. That noise is in both groups, and it hides the difference. So let the **same** people try both keyboards! Then take the difference for each person, and you have **one** list. Five people were faster with A by 3, 1, 4, 2 and 5 words. That's a t interval for one group: the mean is 3, and the net goes from 1.04 to 4.96.

Five people have shown what 164 people barely could. This is called a **paired** sample. Let half of them begin with A and half with B, because everybody is faster the second time.

> [!TIP]
> [`meandiff(52, 10, 100, 48, 12, 64)`](/math#meandiff%2852%2C%2010%2C%20100%2C%2048%2C%2012%2C%2064%29) compares means, [`propdiff(120, 200, 90, 200)`](/math#propdiff%28120%2C%20200%2C%2090%2C%20200%29) compares shares, and `tinterval([3, 1, 4, 2, 5])` ([try it](/math#tinterval%28%5B3%2C%201%2C%204%2C%202%2C%205%5D%29)) does the pairs.

## Practice

The standard errors of two means are 3 and 4.

1. What's the standard error of the difference?
2. What's the margin of error for 95%? Use 1.96.
3. The means are 62 and 50. Where does the interval for the difference begin?
4. Is 0 in that interval?
5. And if the means were 58 and 50, would 0 be in the interval?

60 of 100 people like the old logo, and 50 of 100 other people like the new one.

6. What's the difference of the shares?
7. What's its standard error?
8. Is 0 in the 95% interval?

9. 10 people type on both keyboards. How many values does your list of differences have?

:::solution Answers
1. 5
2. 9.8
3. 2.2
4. No
5. Yes
6. 0.1
7. 0.07
8. Yes
9. 10
:::

## Self-check

> [!CHECK]
> - What do you do with the two standard errors?
> - What does it mean if 0 is in the net?
> - Why is a paired sample so strong?

## Checkpoint

All of this needs enough people. What if you have ten, or if nothing ever happened? [ST60](/tracks/statistics/st60-small-numbers).
