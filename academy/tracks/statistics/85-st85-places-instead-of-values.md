---
title: "ST85: Places instead of values"
group: "Unit 6: Connections"
summary: First, second, third: that's often all you need.
---
## What you'll learn

- how to turn values into places
- how to work out the rank correlation
- when it's the better one

## Two judges

Two judges taste five cakes and put them in order.

| Cake | A | B | C | D | E |
|---|---|---|---|---|---|
| First judge | 1 | 2 | 3 | 4 | 5 |
| Second judge | 2 | 1 | 4 | 3 | 5 |

How well do they agree? These are only places, not values. Nobody says **how much** better the first cake was. But you can still work out the correlation of these two rows. It's called the **rank correlation**, and it comes from Charles Spearman.

For places without ties, there's a shortcut. You only need the difference $`d`$ of both places for each cake: 1, 1, 1, 1 and 0. The sum of their squares is 4.

```math
r_s = 1 - \frac{6 \sum d^2}{n(n^2 - 1)} = 1 - \frac{6 \cdot 4}{5 \cdot 24} = 0.8
```

If both agree completely, all the differences are 0, and $`r_s = 1`$. If one has exactly the opposite order, it's -1.

> **The rank correlation is the correlation of the places. It asks: does y always go up when x does? It doesn't matter by how much.**

## Bodies and brains

| Animal | Body (kg) | Brain (g) | Place | Place |
|---|---|---|---|---|
| Mouse | 0.023 | 0.4 | 1 | 1 |
| Cat | 3.3 | 25.6 | 2 | 2 |
| Sheep | 55.5 | 175 | 3 | 3 |
| Human | 62 | 1320 | 4 | 5 |
| Horse | 521 | 655 | 5 | 4 |
| Asian elephant | 2547 | 4603 | 6 | 6 |

The elephant is a stranger here, far away from all the others. It nearly makes the normal correlation on its own. It's 0.96 with the elephant, and only 0.31 without it!

With the places, the elephant is simply number 6. It can't pull more than anybody else. Only the human and the horse have swapped places, so $`\sum d^2 = 2`$:

```math
r_s = 1 - \frac{6 \cdot 2}{6 \cdot 35} \approx 0.94
```

Without the elephant, it's still 0.9. This number holds.

## Curves that only climb

A curve that always climbs, such as $`y = 2^x`$, has $`r_s = 1`$, too. The largest $`x`$ has the largest $`y`$, the second largest the second largest, and so on. The normal correlation stays below 1, because it's looking for a line.

| | Line | Curve that always climbs | Up and down again |
|---|---|---|---|
| $`r`$ | 1 | below 1 | may be 0 |
| $`r_s`$ | 1 | 1 | may be 0 |

## Ties

If two values are equal, they share their places. The hits of the five players from [ST82](/tracks/statistics/st82-moving-together) were 2, 4, 5, 4 and 5. The two fours would be second and third, so both get 2.5. The two fives get 4.5. Then don't use the shortcut. Work out the normal correlation of the places.

> [!PITFALL]
> Both lists need the same direction. If you count one from the best to the worst and the other one from the smallest to the largest, the sign is the wrong way round.

> [!TIP]
> `spearman([0.023, 3.3, 55.5, 62, 521, 2547], [0.4, 25.6, 175, 1320, 655, 4603])` ([try it](/math#spearman%28%5B0.023%2C%203.3%2C%2055.5%2C%2062%2C%20521%2C%202547%5D%2C%20%5B0.4%2C%2025.6%2C%20175%2C%201320%2C%20655%2C%204603%5D%29)) finds the places by itself, with ties, too.

## Practice

1. Two judges put ten cakes in the same order. What's $`r_s`$?
2. One judge has exactly the opposite order of the other one. What's $`r_s`$?

Four runners finish as number 1, 2, 3 and 4 in the first race. In the second race, the same four are number 2, 3, 1 and 4.

3. What's $`\sum d^2`$?
4. What's $`r_s`$?

The list is 7, 3, 9, 7.

5. What place do the two sevens get?
6. What place does the 9 get?

Think it through.

7. $`x`$ is 1, 2, 3, 4 and $`y`$ is 10, 100, 1000, 10000. What's $`r_s`$?
8. Is the normal correlation of these two lists 1, too?
9. You have a few wild values. Which correlation do you trust more, the normal one or Spearman's?

:::solution Answers
1. 1
2. -1
3. 6
4. 0.4
5. 2.5
6. 4
7. 1
8. No
9. Spearman
:::

## Self-check

> [!CHECK]
> - What does the rank correlation look at?
> - Why can't one wild value ruin it?
> - What place do two equal values get?

## Checkpoint

Enough of measuring clouds. Which line is the best one? [ST86](/tracks/statistics/st86-the-line-that-misses-least).
