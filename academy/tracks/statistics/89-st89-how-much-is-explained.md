---
title: "ST89: How much is explained?"
group: "Unit 6: Connections"
summary: Why isn't everybody the same? The line knows part of the answer.
---
## What you'll learn

- what $`r^2`$ means
- how to compare two correlations
- which sentences about $`r^2`$ are wrong

## With and without the line

The five players hit 2, 4, 5, 4 and 5 times. Why not all the same? Somebody should guess how often a player hits.

**Without** knowing how long they practiced, the best guess is always the mean, 4. The squares of the mistakes add up to

```math
(-2)^2 + 0^2 + 1^2 + 0^2 + 1^2 = 6
```

**With** the hours and the best line, they add up to 2.4. So $`6 - 2.4 = 3.6`$ is gone. As a share:

```math
r^2 = 1 - \frac{2.4}{6} = 0.6
```

And that's exactly the square of the correlation: $`0.775^2 \approx 0.6`$. The practice explains 60% of the differences. The other 40% are talent, luck, sleep, and everything else.

```graph
alt: Two bars. Without the line, the squares of the mistakes add up to 6, with the line to 2.4.
title: Squares of the mistakes
x: 0.2..2.8
y: -0.9..7
bars 6, 2.4 "just the mean, with the line"
```

> **$`r^2`$ is the share of the spread in y that the line explains.**

Another name for it is the **coefficient of determination**, or simply "R squared".

## Why it always works

The best line has the slope $`m = \frac{S_{xy}}{S_{xx}}`$, if you write $`S_{xy}`$ for the sum of the products and $`S_{xx}`$ and $`S_{yy}`$ for the sums of squares. The lowest point of the parabola from [ST87](/tracks/statistics/st87-a-formula-for-the-best-line) is

```math
S_{yy} - \frac{S_{xy}^2}{S_{xx}}
```

Divide by $`S_{yy}`$, and take it away from 1:

```math
\frac{S_{xy}^2}{S_{xx} \cdot S_{yy}} = r^2
```

It can't be larger than 1, because a sum of squares is never below 0. So $`r`$ is between -1 and 1. Now you've proved that, too.

## Compare correlations

With $`r^2`$, you can finally compare:

| $`r`$ | $`r^2`$ | Explained |
|---|---|---|
| 0.2 | 0.04 | 4% |
| 0.4 | 0.16 | 16% |
| 0.5 | 0.25 | 25% |
| 0.8 | 0.64 | 64% |
| 0.95 | 0.9 | 90% |

0.8 explains **four** times as much as 0.4, and not twice as much. And at 0.5, three quarters of the spread is still open. The height of one parent explains about a quarter of the differences between the children.

The ice cream stand has $`r^2 = 1 - \frac{50}{2108} \approx 0.98`$. For the sales, the weather is nearly everything.

## "Explained" is a big word

It only means: if you know $`x`$, your guess gets better by that much. It doesn't say that $`x`$ is the **reason**. The number of storks explains quite a bit of the number of babies in Europe, too.

> [!PITFALL]
> $`r^2 = 0.6`$ doesn't mean that the line is right in 60% of the cases. And a small $`r^2`$ isn't worthless. If a pill explains 1% of the heart attacks in a large country, that's thousands of people.

> [!TIP]
> `rsquared([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#rsquared%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) works it out from the squares.

## Practice

1. $`r = 0.9`$. What's $`r^2`$?
2. $`r = -0.3`$. What's $`r^2`$?
3. Around the mean, the squares add up to 80. Around the line, they add up to 20. What's $`r^2`$?
4. How many times as much does $`r = 0.9`$ explain as $`r = 0.3`$?
5. $`r^2 = 0.49`$, and the line falls. What's $`r`$?
6. A line explains 64% of the spread. What share is left?

Think it through.

7. $`r = -0.9`$ and $`r = 0.9`$. Do they explain the same share?
8. All the dots lie exactly on a line that isn't flat. What's $`r^2`$?
9. $`r^2 = 0.95`$ for ice cream and sunburn. Does ice cream cause the sunburn?

:::solution Answers
1. 0.81
2. 0.09
3. 0.75
4. 9
5. -0.7
6. 0.36
7. Yes
8. 1
9. No
:::

## Self-check

> [!CHECK]
> - What does $`r^2`$ compare?
> - How much better is $`r = 0.8`$ than $`r = 0.4`$?
> - What does "explained" not mean?

## Checkpoint

Tall parents have tall children, but not quite as tall. Is mankind shrinking to the middle? [ST90](/tracks/statistics/st90-back-to-the-middle).
