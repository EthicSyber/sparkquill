---
title: "ST87: A formula for the best line"
group: "Unit 6: Connections"
summary: No more trying. Two divisions, and there it is.
---
## What you'll learn

- how to work out the best line by hand
- why it goes through the point of both means
- how the slope and the correlation belong together

## Two steps

For the five players, you already have all the pieces from [ST82](/tracks/statistics/st82-moving-together) and [ST83](/tracks/statistics/st83-a-number-from-minus-one-to-one):

- the means: $`\bar{x} = 3`$ and $`\bar{y} = 4`$
- the sum of the products of the distances: 6
- the sum of the squared distances in $`x`$: 10

**Step 1: the slope.** Divide the products by the squares:

```math
m = \frac{\sum (x - \bar{x})(y - \bar{y})}{\sum (x - \bar{x})^2} = \frac{6}{10} = 0.6
```

**Step 2: the height at 0.** The line goes through the point of both means, here (3, 4). Go back from there:

```math
b = \bar{y} - m \bar{x} = 4 - 0.6 \cdot 3 = 2.2
```

> **The slope is the sum of products divided by the sum of squares in x. The line goes through the point of both means.**

So $`\hat{y} = 0.6x + 2.2`$: with every hour of practice, there's 0.6 of a hit more.

## Why is that the best one?

Move the cross of both means to 0, so you only count distances from there. A line through this point has only one number left: its slope $`m`$. The gap for each dot is $`dy - m \cdot dx`$. Square it, add up all five, and you get

```math
6 - 2m \cdot 6 + m^2 \cdot 10 = 10m^2 - 12m + 6
```

The first 6 is the sum of the squares in $`y`$, the second one the sum of the products, and the 10 the sum of the squares in $`x`$. That's a **parabola** in $`m`$! It opens upward, and you know where its lowest point is ([AL66](/tracks/algebra/al66-largest-and-smallest)): at $`\frac{12}{2 \cdot 10} = 0.6`$. And its height there is 2.4, exactly the smallest sum that you found with the sliders.

```graph
alt: A parabola for the sum of the squared gaps, depending on the slope. Its lowest point is at a slope of 0.6 with the height 2.4.
title: One lowest point
x: -0.35..1.6
y: -0.9..9
y = 10x^2 - 12x + 6
point (0.6, 2.4) "(0.6, 2.4)"
text (0.17, 8.4) "sum of squares"
text (1.45, 0.5) "slope"
```

Why does it go through the means? Take the gaps of any line. If their mean isn't 0, move the line up or down by that mean, and the squares get smaller. So for the best line, the gaps add up to 0, and that's only true if it goes through the point of both means.

## The slope and r

Both have the same top, and differ only in the bottom. If you put them together, you get

```math
m = r \cdot \frac{s_y}{s_x}
```

For the players: $`0.775 \cdot \frac{1.225}{1.581} \approx 0.6`$. So if $`x`$ goes up by **one standard deviation**, $`\hat{y}`$ goes up by only $`r`$ standard deviations. Remember this one. It has a big surprise in it, and that's [ST90](/tracks/statistics/st90-back-to-the-middle).

The slope and the correlation always have the same sign.

## The ice cream stand

The means are 23 and 57. The sum of the products is 588, and the sum of the squares in $`x`$ is 168. So $`m = \frac{588}{168} = 3.5`$ and $`b = 57 - 3.5 \cdot 23 = -23.5`$. That's exactly the line from [ST81](/tracks/statistics/st81-a-line-through-the-cloud). Your eye was good!

> [!PITFALL]
> $`x`$ and $`y`$ can't be swapped here. The best line to predict the hits from the hours isn't the best line to predict the hours from the hits. Always divide by the squares of the one you **know**.

> [!TIP]
> `linreg([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])` ([try it](/math#linreg%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%29)) finds the line with all the steps. `predict([1, 2, 3, 4, 5], [2, 4, 5, 4, 5], 3.5)` ([try it](/math#predict%28%5B1%2C%202%2C%203%2C%204%2C%205%5D%2C%20%5B2%2C%204%2C%205%2C%204%2C%205%5D%2C%203.5%29)) puts in a value right away.

## Practice

The sum of the products is 40, and the sum of the squares in $`x`$ is 20. The means are $`\bar{x} = 2`$ and $`\bar{y} = 7`$.

1. What's the slope?
2. What's the height at 0?
3. What does the line say for $`x = 2`$?

The dots are (1, 3), (2, 4) and (3, 8).

4. What's the sum of the squared distances in $`x`$?
5. What's the slope of the best line?

$`r = 0.5`$, $`s_x = 2`$ and $`s_y = 6`$.

6. What's the slope?

The best line is $`\hat{y} = 3x + b`$, and the means are 5 and 25.

7. What's $`b`$?
8. If $`\bar{y}`$ were 35 instead, what would $`b`$ be?

Think it through.

9. The correlation is -0.3. Is the slope positive or negative?

:::solution Answers
1. 2
2. 3
3. 7
4. 2
5. 2.5
6. 1.5
7. 10
8. 20
9. Negative
:::

## Self-check

> [!CHECK]
> - What do you divide to get the slope?
> - Which point is always on the best line?
> - How do you get the slope from $`r`$ and the standard deviations?

## Checkpoint

The best line still misses. And what it misses has a lot to tell. [ST88](/tracks/statistics/st88-whats-left-over).
