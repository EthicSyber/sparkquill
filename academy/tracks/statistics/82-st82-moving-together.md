---
title: "ST82: Moving together"
group: "Unit 6: Connections"
summary: Is one large when the other one is? Multiply, and you'll know.
---
## What you'll learn

- how four fields around the middle show a connection
- how to work out the covariance
- why its size says so little

## Five players

Five friends practice for a basketball game. Everybody then gets six shots.

| | Ana | Ben | Cem | Dia | Eli |
|---|---|---|---|---|---|
| Hours of practice, $`x`$ | 1 | 2 | 3 | 4 | 5 |
| Hits, $`y`$ | 2 | 4 | 5 | 4 | 5 |

The means are 3 hours and 4 hits. Draw a cross through that point. It cuts the picture into four fields.

```graph
alt: Five dots, with a dashed cross through the means 3 and 4. The upper right and the lower left field are marked with a plus, the other two with a minus.
title: Four fields around the means
x: -0.4..6.4
y: -0.4..7
scatter (1, 2) (2, 4) (3, 5) (4, 4) (5, 5)
dashed line (3, 0) (3, 1)
dashed line (0, 4) (1, 4)
text (5.7, 6.3) "+"
text (0.6, 0.7) "+"
text (0.6, 6.3) "-"
text (5.7, 0.7) "-"
```

If the two lists grow together, most dots are in the upper right field (both above their mean) or in the lower left one (both below). If one grows while the other shrinks, they're in the other two.

## Multiply the distances

How far is each value from its mean? You've done that since [ST10](/tracks/statistics/st10-the-usual-distance). Now do it for both lists, and **multiply** the two distances:

| | $`x - 3`$ | $`y - 4`$ | product |
|---|---|---|---|
| Ana | -2 | -2 | 4 |
| Ben | -1 | 0 | 0 |
| Cem | 0 | 1 | 0 |
| Dia | 1 | 0 | 0 |
| Eli | 2 | 1 | 2 |

Look at the signs. Plus times plus is plus, and minus times minus is plus as well. So the dots in the two good fields add something. The dots in the other two fields take something away. The sum here is $`4 + 2 = 6`$, so more goes up than down.

Like the variance, you divide by one less than the number of pairs. This is the **covariance**:

```math
s_{xy} = \frac{\sum (x - \bar{x})(y - \bar{y})}{n - 1} = \frac{6}{4} = 1.5
```

> **The covariance is the average product of the distances from both means. Above 0, the lists grow together. Below 0, one shrinks while the other one grows.**

What's the covariance of a list with itself? You multiply each distance by itself. That's the variance!

## What does 1.5 mean?

Is 1.5 a lot? Nobody can say. Its unit is "hours times hits". And if you write the practice in **minutes** instead of hours, every distance in $`x`$ gets 60 times as large. The covariance is now 90. But the friends haven't practiced any more than before!

So the sign tells you something, and the size doesn't. In the next lesson, you'll get rid of the units.

> [!PITFALL]
> A covariance of 0 doesn't mean that there's no connection. It means that the pluses and the minuses cancel out. That happens with a curve, too.

> [!TIP]
> `cov([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#cov%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) shows the table with all the products.

## Practice

Three pairs: $`x`$ is 1, 2, 3 and $`y`$ is 6, 4, 2.

1. What's the mean of $`x`$?
2. What's the mean of $`y`$?
3. What's the product of the distances for the first pair?
4. What's the sum of all three products?
5. Is the connection positive or negative?

The covariance of two lists is 4.

6. What's the covariance if you add 100 to every $`x`$?
7. What's the covariance if you multiply every $`x`$ by 100?

Think it through.

8. A dot is below both means. Does it add a plus or a minus?
9. All the $`y`$ are the same. What's the covariance?

:::solution Answers
1. 2
2. 4
3. -2
4. -4
5. Negative
6. 4
7. 400
8. Plus
9. 0
:::

## Self-check

> [!CHECK]
> - Which two fields speak for growing together?
> - How do you work out the covariance?
> - Why does its size say so little?

## Checkpoint

Hours, minutes, dollars, cents: the covariance changes with all of them. There's a way to get a number that doesn't. [ST83](/tracks/statistics/st83-a-number-from-minus-one-to-one).
