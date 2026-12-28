---
title: "ST66: One side or two?"
group: "Unit 5: Tests"
summary: Too many heads would be strange. Too few would be, too.
---
## What you'll learn

- when to look at both ends
- how the p-value for both sides comes about
- why you have to decide before you see the data

## The other end

You toss a coin 20 times and get 16 heads. In the last lesson, you added the chances of 16 to 20 heads, and got 0.0059.

But what was the question? If it was "Is this coin **fair**?", then 4 heads would have been just as strange as 16. Both are 6 away from the middle. So "at least as extreme" means: 16 or more, **or** 4 or fewer.

```math
0.0059 + 0.0059 = 0.0118
```

> **A two-sided test counts both ends. A one-sided test counts only one.**

```graph
alt: The bars for 20 tosses of a fair coin. The bars up to 4 and the bars from 16 on are filled. They are the same size.
title: Just as far out, on both sides
x: -1..21
y: -0.016..0.2
binomial 20, 0.5 from 0 to 4 "4 or fewer"
binomial 20, 0.5 from 16 to 20 "16 or more"
```

The question decides which one you need:

| Question | Test |
|---|---|
| Is the coin fair? | two-sided |
| Is the new medicine different from the old one? | two-sided |
| Does the lady do better than guessing? | one-sided |
| Does the bag hold less than it says on it? | one-sided |

## If in doubt, both

For a symmetric curve, the two-sided p-value is twice as large. So it's harder to impress somebody with a two-sided test. Take 13 heads in 18 tosses:

- one side: 0.048
- both sides: 0.096

With one side, you'd be just below 5%. With both, you're far above it. That's tempting! First you see that there are many heads, and then you say: "I only wanted to know if there are **too many**." But if there had been many tails, you'd have asked the other question. So in truth you looked at both sides.

A one-sided test is honest only if

1. you chose it **before** you saw the data, and
2. a result on the other side would really mean nothing to you.

That's rarer than you'd think. A medicine that's *worse* than the old one is something you want to know, too. So most researchers test both sides, and so do SparkQuill's tools. They also show you the p-value for each side.

## When the sides don't match

A die shows a six 7 times in 20 throws. You'd expect $`\frac{20}{6} \approx 3.3`$. The chance of 7 or more is 0.037. What's "just as far out" on the other side? There, you can't even get further away than 0 sixes, and that has a chance of 0.026.

The usual rule: add everything that's **as unlikely as your result, or less likely**. Exactly 7 sixes have the chance 0.026, too, but a tiny bit less than 0 sixes. So the 0 doesn't count, and the p-value for both sides stays at 0.037.

> [!PITFALL]
> Don't choose the side after you've seen the result. It cuts the p-value in half, and nobody can see it from the number. That's cheating, even if you only cheat yourself.

> [!TIP]
> [`binomtest(7, 20, 1/6)`](/math#binomtest%287%2C%2020%2C%201%2F6%29) works for uneven chances, too. The table under the steps shows "more", "less" and "different".

## Practice

One-sided or two-sided?

1. You want to know if a new road changes the noise in your street.
2. A company promises that its lamps burn 1000 hours on average. You want to know if it's less.

You toss a coin 20 times, and 15 are heads. Round to four places.

3. How large is the p-value for "too many heads"?
4. How large is the p-value for "not fair"?
5. How many heads would give you the largest p-value of all?

Work it out.

6. The one-sided p-value of a symmetric test is 0.015. What's the two-sided one?
7. The two-sided one is 0.02. What's the one-sided one, on the side where the result is?
8. A bell-shaped test gives 0.04 for both sides, and the result lies above the claim. What's the p-value for "it's less"?
9. May you switch to one side after you've seen the data?

:::solution Answers
1. Two-sided
2. One-sided
3. 0.0207
4. 0.0414
5. 10
6. 0.03
7. 0.01
8. 0.98
9. No
:::

## Self-check

> [!CHECK]
> - When do you count both ends?
> - Why may you not choose the side after you've seen the data?
> - What does "as extreme" mean if the bars aren't symmetric?

## Checkpoint

0.0118 is small. 0.096 is not so small. But where's the border? [ST67](/tracks/statistics/st67-where-do-you-draw-the-line).
