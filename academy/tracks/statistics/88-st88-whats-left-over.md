---
title: "ST88: What's left over"
group: "Unit 6: Connections"
summary: The gaps are where the news is.
---
## What you'll learn

- how to read a picture of the residuals
- when a line is the wrong shape
- how large a usual gap is

## The gaps of the best line

The best line for the five players is $`\hat{y} = 0.6x + 2.2`$.

| $`x`$ | $`y`$ | The line says | Gap |
|---|---|---|---|
| 1 | 2 | 2.8 | -0.8 |
| 2 | 4 | 3.4 | 0.6 |
| 3 | 5 | 4 | 1 |
| 4 | 4 | 4.6 | -0.6 |
| 5 | 5 | 5.2 | -0.2 |

The gaps are called **residuals**, what's left over. For the best line, they always add up to 0. A plus means: better than the line expected. Cem practiced for three hours and hit once more than you'd expect. Ana hit 0.8 less.

> **Residual = what happened, less what the line says.**

## Turn the picture

Here's a stone that falls. After 0, 1, 2, 3, 4, 5 and 6 tenths of a second, somebody measures how far it has gone, in steps of about 5 cm, and puts a line through the dots: $`\hat{y} = 6x - 5`$. The correlation is 0.96. Sounds perfect!

Now don't draw the values, but only the **gaps**, each above its $`x`$:

```graph
alt: Seven dots for the gaps: 5, 0, -3, -4, -3, 0 and 5. They make a bowl, high at both ends and low in the middle.
title: The gaps of the falling stone
x: -0.8..6.8
y: -6..6.5
gaps 0 to (0, 5) (1, 0) (2, -3) (3, -4) (4, -3) (5, 0) (6, 5)
scatter (0, 5) (1, 0) (2, -3) (3, -4) (4, -3) (5, 0) (6, 5)
```

That's a bowl! Above the line at both ends, below it in the middle. A line that fits leaves only luck behind, and luck doesn't draw bowls. The real rule is a parabola: the distances were 0, 1, 4, 9, 16, 25 and 36.

Three things to look for:

| The gaps look like | What it means |
|---|---|
| a shapeless band around 0 | the line fits |
| a bowl or a hill | the connection is a curve |
| a funnel that opens | the line fits, but it gets less exact for large $`x`$ |

> **If you can see a pattern in the gaps, the line has missed something.**

## The usual gap

How far off is the line usually? You square the gaps, add them up, and divide. By what? With the variance, it was $`n - 1`$, because the mean was already taken from the data. A line takes **two** numbers from the data, its slope and its height. So divide by $`n - 2`$:

```math
s = \sqrt{\frac{\sum \text{gap}^2}{n - 2}} = \sqrt{\frac{2.4}{3}} \approx 0.89
```

The line usually misses by about 0.9 hits. For the ice cream stand, the squares add up to 50, and there are 8 days. So $`s = \sqrt{\frac{50}{6}} \approx 2.9`$ ice creams. That's quite exact.

Through **two** points, there's always a line without any gaps. That's why it says nothing about how good the line is: $`n - 2 = 0`$, and you can't divide.

> [!PITFALL]
> A high correlation doesn't prove that a line is the right shape. The stone has 0.96. Draw the gaps, and you'll see it.

> [!TIP]
> `residuals([0, 1, 2, 3, 4, 5, 6], [0, 1, 4, 9, 16, 25, 36])` ([try it](/math#residuals%28%5B0%2C%201%2C%202%2C%203%2C%204%2C%205%2C%206%5D%2C%20%5B0%2C%201%2C%204%2C%209%2C%2016%2C%2025%2C%2036%5D%29)) lists the gaps of the stone.

## Practice

A line is $`\hat{y} = 2x + 1`$.

1. What does it say for $`x = 3`$?
2. The dot is (3, 8). What's the residual?
3. The dot is (5, 9). What's the residual?
4. Is the dot (5, 9) above or below the line?

Work it out.

5. What do all the residuals of the best line add up to?
6. The squares of the gaps add up to 72, and there are 10 pairs. What's $`s`$?

Think it through.

7. The gaps make a hill: below 0 at both ends, above 0 in the middle. Is the real connection a line or a curve?
8. The gaps get larger and larger to the right. Are the predictions for large $`x`$ less exact?
9. The residual is 3, and the line says 7. What was $`y`$?

:::solution Answers
1. 7
2. 1
3. -2
4. Below
5. 0
6. 3
7. Curve
8. Yes
9. 10
:::

## Self-check

> [!CHECK]
> - What's a residual?
> - What does a bowl in the gaps tell you?
> - Why do you divide by $`n - 2`$?

## Checkpoint

So the line leaves something over. How much has it explained, then? [ST89](/tracks/statistics/st89-how-much-is-explained).
