---
title: "ST67: Where do you draw the line?"
group: "Unit 5: Tests"
summary: 5% is a habit, not a law of nature.
---
## What you'll learn

- what a significance level is
- how the line turns into a rule for the data
- why "significant" doesn't mean "proved"

## A line before the game starts

A p-value is a number between 0 and 1. In the end, you often need a yes or a no. Do we use the new medicine? Do we send the machine to repair? So you choose a line: if the p-value is at most that, you no longer believe in luck.

The line is called the **significance level**, written $`\alpha`$, the Greek letter alpha. The most common one is $`\alpha = 0.05`$.

> **If $`p \le \alpha`$, you reject the null hypothesis, and call the result significant. If $`p > \alpha`$, you don't reject it.**

Why 5%? Ronald Fisher wrote in 1925 that one in twenty is convenient. That's all. Others use other lines:

| Line | Where |
|---|---|
| 10% | a first look, if a miss would be worse than a false alarm |
| 5% | most studies |
| 1% | if a mistake is expensive |
| 0.00003% | physics, before anybody says "we've discovered a new particle" |

The bigger the claim, the stricter the line. That makes sense: you need more to believe in a new particle than in a slightly better cookie recipe.

## From the line to a rule

You can turn the question around. Which results would be below the line? For 20 tosses of a coin, two-sided:

| Heads | p-value | At 5% |
|---|---|---|
| 14 or 6 | 0.115 | not significant |
| 15 or 5 | 0.041 | significant |
| 16 or 4 | 0.012 | significant |

So the rule is: 5 heads or fewer, or 15 heads or more. These results are the **rejection region**. You know the rule before the first toss.

With a bell curve, the rule is even simpler. You met these numbers in [ST55](/tracks/statistics/st55-how-sure-is-sure):

| $`\alpha`$, two-sided | The result is further away than |
|---|---|
| 0.1 | 1.645 standard errors |
| 0.05 | 1.96 standard errors |
| 0.01 | 2.576 standard errors |

```graph
alt: A bell curve around 0. Both ends are filled, from the slider's value outward. At 1.96 each end has 2.5 percent.
title: Where the line is on a bell curve
x: -4..4
y: -0.035..0.45
slider z = 1.96 (0.5..3.5 step 0.01)
bell 0, 1 from -9 to -z "Left end"
bell 0, 1 from z to 9 "Right end"
```

Move the slider to 1.65 and to 2.58, and add the two ends.

## 0.049 and 0.051

One study gets 0.049, another one 0.051. The first one is "significant", the second one isn't. Do they say different things? No. They're almost the same result.

So don't only report the verdict. Give the p-value itself, too. Your readers may have another line than you.

"Significant" is an unlucky word. In daily life, it means "large" or "important". In statistics, it only means "hard to explain by luck". [ST78](/tracks/statistics/st78-significant-or-important) is about that difference.

> [!PITFALL]
> "Not significant" doesn't mean "there's no difference". It means "I couldn't see one". If you look for a mouse with a dirty flashlight and find none, that says more about the flashlight.

> [!TIP]
> Write the line down **before** you look at the data. Moving it afterwards is like painting the target around the arrow.

## Practice

The line is at 5%. Is the result significant?

1. The p-value is 0.03.
2. The p-value is 0.08.
3. The p-value is 0.03, but the line is at 1%.

Find the rule.

4. How many standard errors away must a result be, two-sided at 5%?
5. You toss a coin 20 times, and test both sides at 5%. From how many heads on do you say "too many"?
6. Now the line is at 1%, and you get 16 heads. The p-value is 0.0118. Is that significant?
7. The result is 2.3 standard errors away. Is it significant at 5%, two-sided?
8. Is it significant at 1%?
9. What's the smallest line at which 16 heads of 20 would still count? Give the p-value.

:::solution Answers
1. Yes
2. No
3. No
4. 1.96
5. 15
6. No
7. Yes
8. No
9. 0.0118
:::

## Self-check

> [!CHECK]
> - What do you do if the p-value is at most alpha?
> - Where does the 5% come from?
> - Why should you report the p-value, and not only the verdict?

## Checkpoint

Whatever line you choose, you'll sometimes be wrong. And there are two very different ways to be wrong. [ST68](/tracks/statistics/st68-two-ways-to-be-wrong).
