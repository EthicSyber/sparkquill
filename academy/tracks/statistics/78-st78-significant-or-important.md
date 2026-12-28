---
title: "ST78: Significant or important?"
group: "Unit 5: Tests"
summary: With enough data, everything is significant.
---
## What you'll learn

- why a tiny p-value can belong to a tiny effect
- how to measure how large an effect is
- why an interval often says more than a test

## The diet that works

*"Scientifically proven: with our tea, you lose weight! p = 0.025."* True. 100,000 people drank the tea, 100,000 didn't. The difference was 50 grams.

Look at the calculation. The weights vary by 5 kilograms. The standard error of the difference is

```math
\sqrt{\frac{5^2}{100000} + \frac{5^2}{100000}} \approx 0.0224
```

kilograms. The 0.05 kilograms are more than 2 of these, so it's significant. It's hardly luck. But that's three sips of water.

> **The p-value says if an effect is there. It doesn't say if it's large enough to care.**

It depends on two things at once: on the size of the effect **and** on the size of the sample. With enough data, even the smallest crumb gets below 5%. And with too little data, even a mountain doesn't.

## How large is it?

The first answer is always the plain one: 50 grams, 3 points, 2 minutes. If everybody knows the unit, that's the best answer.

If not, for example for the points in some test, compare the effect with the spread. This is **Cohen's d**:

```math
d = \frac{\bar{x}_1 - \bar{x}_2}{s}
```

It's a z-score as in [ST13](/tracks/statistics/st13-how-unusual-is-that), but for a difference. There's no $`n`$ in it, so it doesn't grow with the sample. Jacob Cohen suggested these words, for want of better ones:

| $`d`$ | Effect | A random person of the better group beats one of the other in |
|---|---|---|
| 0.2 | small | 56% of all cases |
| 0.5 | medium | 64% |
| 0.8 | large | 71% |

For the tea, it's $`\frac{0.05}{5} = 0.01`$. In that case you'd have 50.3%. A coin toss.

```graph
alt: Two bell curves next to each other. A slider moves the second one away. At 0.5 they still overlap very much.
title: How much do two groups overlap, if they're d apart?
x: -4..6
y: -0.035..0.45
slider d = 0.5 (0..3 step 0.1)
bell 0, 1
bell d, 1
```

Even at 0.8, a "large" effect, the groups overlap a lot. "Men are taller than women" is true, with $`d \approx 2`$, and you still know many exceptions. So never use an average to judge a single person.

## The interval says both

Which of these tells you more?

- "The difference is significant ($`p = 0.03`$)."
- "The difference is 4 points, and the 95% net goes from 0.4 to 7.6."

The second one. It shows how large the effect is, and how sure you are. And the test is in there, too:

> **If 0 is outside the 95% net, the difference is significant at 5%. If 0 is inside, it isn't.**

That's no accident. A test asks: is the claim far from my result? A net collects all the claims that aren't too far. It's the same 1.96, seen from the other side.

Now look at these four results, always with the net:

| Net for the difference | What it means |
|---|---|
| from 0.04 to 0.06 | It's there, but it's tiny. |
| from 2 to 30 | It's there, but you hardly know how large. |
| from -0.1 to 0.1 | If there's something, it's tiny. That's a good answer, too! |
| from -20 to 30 | You know nothing. Get more data. |

The last two are both "not significant". But one of them is an answer, and the other one isn't.

> [!PITFALL]
> "Highly significant, $`p < 0.001`$" sounds like "highly important". It isn't. Ask for the size.

> [!TIP]
> [`meandiff(54, 8, 100, 50, 8, 100)`](/math#meandiff%2854%2C%208%2C%20100%2C%2050%2C%208%2C%20100%29) gives you the net, and [`ztest(54, 8, 100, 50, 8, 100)`](/math#ztest%2854%2C%208%2C%20100%2C%2050%2C%208%2C%20100%29) the test for the same data.

## Practice

1. Two groups have the means 54 and 50, and the standard deviation is 8. How large is Cohen's d?
2. In another study, the means are 100.5 and 99, and the standard deviation is 15. How large is d?

The 95% net for a difference is given. Is it significant at 5%?

3. from 1 to 7
4. from -2 to 9
5. from -8 to -3

Think it through.

6. Two studies both find $`p = 0.04`$. One had 10 people, the other 10,000. Where's the effect larger?
7. The difference is 2 points, and the standard deviation is 8. How large is d?
8. The sample gets four times as large, and everything else stays. Does d get larger, on average?
9. A 95% net for a difference ends exactly at a number, and the p-value is exactly 0.05. Which number is it?

:::solution Answers
1. 0.5
2. 0.1
3. Yes
4. No
5. Yes
6. The one with 10 people
7. 0.25
8. No
9. 0
:::

## Self-check

> [!CHECK]
> - Why can a tiny effect be significant?
> - What does Cohen's d measure?
> - How do you see from an interval if a difference is significant?

## Checkpoint

You have all the tools now. Last question of this unit: which one do you take? [ST79](/tracks/statistics/st79-from-the-question-to-the-verdict).
