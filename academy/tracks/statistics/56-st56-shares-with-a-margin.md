---
title: "ST56: Shares with a margin"
group: "Unit 4: Samples and estimates"
summary: Where the "plus or minus 3 points" in the news come from.
---
## What you'll learn

- how to build an interval for a share
- a rule of thumb that you can do in your head
- when a majority is really a majority

## The plus or minus

*1000 people are asked, and 540 want the new park. Does the majority of the town want it?*

The share is $`\hat{p} = 0.54`$. You don't know the true share, so put your estimate into the standard error from [ST53](/tracks/statistics/st53-the-spread-of-a-share):

```math
\hat{p} \pm 1.96 \cdot \sqrt{\frac{\hat{p} (1 - \hat{p})}{n}}
```

1. The standard error: $`\sqrt{\frac{0.54 \cdot 0.46}{1000}} \approx 0.0158`$
2. The margin of error: $`1.96 \cdot 0.0158 \approx 0.031`$
3. The net: from $`0.54 - 0.031 = 0.509`$ to $`0.54 + 0.031 = 0.571`$

So between 50.9% and 57.1% want the park. The whole net is above one half. Yes, it's a majority, although maybe a small one.

If 520 had said yes, the net would go from 48.9% to 55.1%. That's still "probably a majority", but the sample can't prove it.

## In your head

For a share near one half, $`\sqrt{\hat{p} (1 - \hat{p})}`$ is about 0.5, and 1.96 is nearly 2. Multiply them, and all that's left is:

> **The margin of error of a share is about 1 divided by the root of how many you ask:**

```math
\frac{1}{\sqrt{n}}
```

| People | 100 | 400 | 1000 | 2500 | 10000 |
|---|---|---|---|---|---|
| Margin | 10% | 5% | 3.2% | 2% | 1% |

Now you know why the news says "plus or minus 3 points" so often. They ask about 1000 people. For shares far from one half, the real margin is smaller, so you're on the safe side.

```graph
alt: A bar on a number line from 0 to 1: the interval for the share of yes. One slider changes the share in the sample, the other one how many people were asked. With more people, the bar gets shorter.
title: The net for a share
number line: 0..1
y: -0.8..1.4
slider h = 0.54 (0.1..0.9 step 0.01)
slider n = 1000 (50..3000 step 50)
segment (h - 1.96*sqrt(h*(1 - h)/n), 0.6) (h + 1.96*sqrt(h*(1 - h)/n), 0.6)
point (h, 0.6)
show "from" = h - 1.96*sqrt(h*(1 - h)/n)
show "to" = h + 1.96*sqrt(h*(1 - h)/n)
```

## Does a big city need more people?

A sample of 1000 has the margin 3.2 points in a town with 20,000 people, and the same margin in a city with 2 million. The formula has no place for the size of the population. If you've read that far into the track, you're ahead of many people who write about polls.

## Check first

The bell has to fit: count **at least 10 yes and 10 no** in the sample. If 2 of 30 say yes, this formula gives nonsense, and [ST60](/tracks/statistics/st60-small-numbers) has a better one.

> [!PITFALL]
> The margin covers only the luck of the draw. It doesn't know about people who hang up, people who lie, or a question that pushes. The real error of a poll is often about twice as large as the printed margin.

> [!TIP]
> [`propinterval(540, 1000)`](/math#propinterval%28540%2C%201000%29) takes the hits and the number of people. Add 0.99 for another level.

## Practice

What does the rule of thumb say for the margin of a share?

1. 400 people
2. 2500 people

3. 100 people are asked, and 50 say yes. What's the exact margin of error for 95%? Use 1.96.

320 of 400 customers would come again.

4. What's the share?
5. What's its standard error?
6. What's the margin of error for 95%?
7. Where does the interval begin?

8. A poll says: "52% for the plan, plus or minus 3 points." Is it sure that the majority is for the plan?
9. 1000 people are asked in a small town, and 1000 in a city of a million. Is the margin in the city much larger?

:::solution Answers
1. 0.05
2. 0.02
3. 0.098
4. 0.8
5. 0.02
6. 0.0392
7. 0.7608
8. No
9. No
:::

## Self-check

> [!CHECK]
> - What are the three steps for a share?
> - What's the rule of thumb for the margin?
> - What doesn't the margin know about?

## Checkpoint

You know the margin for a sample that you have. Now plan one that you don't have yet. [ST57](/tracks/statistics/st57-how-many-do-you-need).
