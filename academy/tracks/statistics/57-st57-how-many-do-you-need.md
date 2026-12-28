---
title: "ST57: How many do you need?"
group: "Unit 4: Samples and estimates"
summary: Choose the margin first, and then the size.
---
## What you'll learn

- how to find the size of a sample before you ask anybody
- why the last bit of precision is so expensive
- what to do about people who don't answer

## Start from the end

"How many people should we ask?" is a question about you, and not about mathematics: how exact do you need it? Once you know the margin $`E`$ that you can live with, solve the formula for $`n`$:

```math
E = z \cdot \frac{\sigma}{\sqrt{n}} \quad \text{gives} \quad n = \left( \frac{z \cdot \sigma}{E} \right)^2
```

*The bottles have the standard deviation 4 ml. You want to know the mean up to 1 ml, with 95%.*

```math
\left( \frac{1.96 \cdot 4}{1} \right)^2 \approx 61.5
```

> **Always round up.** With 61 bottles, the margin would be a tiny bit too large. So take 62.

You need a value for $`\sigma`$ before you start. Take it from an earlier study, or measure a few first. If you know nothing, a sixth of the distance from the smallest to the largest possible value is a rough start.

## For a share

For a share, $`\sigma^2`$ is $`p (1 - p)`$, so

```math
n = \frac{z^2 \cdot p (1 - p)}{E^2}
```

But $`p`$ is what you want to find out! So take the worst case, $`p = 0.5`$. Then it's enough whatever comes out.

| Margin | 10% | 5% | 3% | 2% | 1% |
|---|---|---|---|---|---|
| People | 97 | 385 | 1068 | 2401 | 9604 |

From 3 points to 1 point, you need nine times as many people. Most newspapers decide that 3 points are enough.

In your head, turn the rule of thumb around: $`n \approx \frac{1}{E^2}`$. For 5 points, that's $`\frac{1}{0.05^2} = 400`$. That's close to 385, and on the safe side.

If you already know that the share is small, say 10%, you need fewer: $`\frac{1.96^2 \cdot 0.1 \cdot 0.9}{0.03^2} \approx 384.2`$, so 385 people for 3 points, and not 1068.

```graph
alt: A curve for how many people you need for each margin of error from 1 to 10 percentage points. It rises extremely steeply for small margins. A slider moves a point along the curve.
title: People for each margin, in percentage points
x: 0..10.5
y: -700..10200
slider m = 3 (1..10 step 0.5)
y = 9604/x^2
point (m, 9604/m^2)
show "People" = 9604/m^2
```

## Silence costs

If only 40% of the people answer, you must write to more: for 1000 answers, $`\frac{1000}{0.4} = 2500`$ letters. That repairs the number, but not the bias. Those who don't answer may be different, as in [ST49](/tracks/statistics/st49-who-did-you-ask). It's often better to write to fewer people, and to ask each one of them twice.

> [!PITFALL]
> Decide on the size **before** you begin. If you look at the result after each person, and stop as soon as you like it, you're choosing your result. The 95% are gone then.

> [!TIP]
> [`meansize(1, 4)`](/math#meansize%281%2C%204%29) takes the margin and the standard deviation. [`propsize(0.03)`](/math#propsize%280.03%29) takes the margin of a share. For another level and a share that you expect, write [`propsize(0.03, 0.99, 0.1)`](/math#propsize%280.03%2C%200.99%2C%200.1%29).

## Practice

Use the rule of thumb for shares. How many people do you need

1. for a margin of 5 percentage points?
2. for a margin of 4 percentage points?

Now with the formula for means, 1.96 and 95%. How many values do you need?

3. The standard deviation is 10, and the margin should be 1.96.
4. The standard deviation is 15, and the margin should be 3.
5. The standard deviation is 15, and the margin should be 1.5.

And with the formula for shares, 95% and the worst case?

6. A margin of 5 percentage points
7. A margin of 2 percentage points

8. You want a third of the margin. How many times as many people do you need?
9. You need 600 answers, and 24% of the people answer. How many do you ask?

:::solution Answers
1. 400
2. 625
3. 100
4. 97
5. 385
6. 385
7. 2401
8. 9
9. 2500
:::

## Self-check

> [!CHECK]
> - What do you have to decide before you can find the size?
> - Why do you take 0.5 for the share?
> - Why do you round up?

## Checkpoint

Until now, somebody told you the true spread. Usually, nobody does. [ST58](/tracks/statistics/st58-when-you-dont-know-the-spread).
