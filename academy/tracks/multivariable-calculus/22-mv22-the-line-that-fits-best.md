---
title: "MV22: The line that fits best"
group: "Unit 2: Peaks and valleys"
summary: Every line has an error. The best one is the bottom of a valley.
---
## What you'll learn

- how to turn "fits best" into a function of two letters
- how to find the best line with two equations
- why there's always just one

## A cloud and a line

Here are four measurements: $`(0, 1)`$, $`(1, 3)`$, $`(2, 4)`$ and $`(3, 4)`$. No line goes through all of them. Which one comes closest?

```graph
alt: Four points and a line. Two points can be moved, and the line that fits best moves along. The sum of the squares of the gaps is shown.
x: -0.5..4
y: 0..6
drag A = (1, 3) step 0.5
drag B = (3, 4) step 0.5
scatter (0, 1) A (2, 4) B
fit (0, 1) A (2, 4) B "r"
```

In statistics, you got a formula for that ([ST87](/tracks/statistics/st87-a-formula-for-the-best-line)). Now you can see where it comes from.

A line is $`y = mx + b`$. For each point, the gap is $`mx + b - y`$. Square the gaps, so that they don't cancel, and add them:

```math
S(m, b) = (b - 1)^2 + (m + b - 3)^2 + (2m + b - 4)^2 + (3m + b - 4)^2
```

Look at what happened. The points are fixed numbers now. The letters are $`m`$ and $`b`$! **Every line is a point $`(m, b)`$ on a map, and $`S`$ is the height there.** The best line is the lowest point.

```graph
alt: A map of the error S for each slope m and each height b. The level curves are long, thin ellipses around the point m = 1, b = 1.5.
x: -0.6..2.6
y: -1.2..4.2
levels 14x^2 + 12x*y + 4y^2 - 46x - 24y + 42 at 3, 6, 12, 24
point (1, 1.5) "best"
text (2.35, -0.9) "m"
text (-0.45, 3.9) "b"
```

## To the bottom

Both slopes have to be 0. With the chain rule, each square brings a 2 and the number in front of the letter:

```math
\begin{aligned}
S_m &= 2(m + b - 3) \cdot 1 + 2(2m + b - 4) \cdot 2 + 2(3m + b - 4) \cdot 3 = 0 \\
S_b &= 2(b - 1) + 2(m + b - 3) + 2(2m + b - 4) + 2(3m + b - 4) = 0
\end{aligned}
```

Divide by 2 and collect the letters:

```math
\begin{aligned}
14m + 6b &= 23 \\
6m + 4b &= 12
\end{aligned}
```

The solution is $`m = 1`$ and $`b = 1.5`$. The best line is $`y = x + 1.5`$. The gaps are $`0.5`$, $`-0.5`$, $`-0.5`$ and $`0.5`$, so $`S = 4 \cdot 0.25 = 1`$.

## The recipe

Where do 14, 6, 23 and 12 come from? They are sums over the points:

```math
\begin{aligned}
m \sum x^2 + b \sum x &= \sum xy \\
m \sum x + b \, n &= \sum y
\end{aligned}
```

Here $`n`$ is the number of points. So you only need a table with four sums:

| | $`x`$ | $`y`$ | $`x^2`$ | $`xy`$ |
|---|---|---|---|---|
| | 0 | 1 | 0 | 0 |
| | 1 | 3 | 1 | 3 |
| | 2 | 4 | 4 | 8 |
| | 3 | 4 | 9 | 12 |
| sum | **6** | **12** | **14** | **23** |

## Is it really a valley?

$`S_{mm} = 2 \sum x^2 = 28`$, $`S_{bb} = 2n = 8`$ and $`S_{mb} = 2 \sum x = 12`$. So $`D = 28 \cdot 8 - 12^2 = 80`$. That's above 0, and so is $`S_{mm}`$: a valley. It's like this for any points, unless all of them have the same $`x`$.

> [!NOTE]
> Linear algebra gets the same two equations without any derivative, from a right angle ([LA55](/tracks/linear-algebra/la55-the-best-line)). It's rare and beautiful when two such different ways meet.

> [!TIP]
> `linreg([0, 1, 2, 3], [1, 3, 4, 4])` ([try it](/math#linreg%28%5B0%2C%201%2C%202%2C%203%5D%2C%20%5B1%2C%203%2C%204%2C%204%5D%29)) finds the line, and `critical((y - 1)^2 + (x + y - 3)^2 + (2x + y - 4)^2 + (3x + y - 4)^2)` ([try it](/math#critical%28%28y%20-%201%29%5E2%20%2B%20%28x%20%2B%20y%20-%203%29%5E2%20%2B%20%282x%20%2B%20y%20-%204%29%5E2%20%2B%20%283x%20%2B%20y%20-%204%29%5E2%29)) finds the bottom of the valley, with $`x`$ for $`m`$ and $`y`$ for $`b`$.

## Practice

The points are $`(0, 0)`$, $`(1, 1)`$ and $`(2, 5)`$.

1. How large is $`\sum x^2`$?
2. How large is $`\sum xy`$?
3. Which slope $`m`$ does the best line have?
4. Which $`b`$?
5. What does the line say for $`x = 3`$?
6. How large is $`D`$ for these points?

Now two simpler models.

7. You want one single number $`c`$ that's as close as possible to 2, 3 and 7, with the smallest sum of squares. Which one?
8. How large is that sum?
9. A line through the origin, $`y = mx`$, should fit $`(1, 2)`$ and $`(2, 3)`$. Which $`m`$ is best?

:::solution Answers
1. $`5`$. $`0 + 1 + 4`$
2. $`11`$. $`0 + 1 + 10`$
3. $`2.5`$. From $`5m + 3b = 11`$ and $`3m + 3b = 6`$
4. $`-0.5`$. $`m + b = 2`$
5. $`7`$. $`7.5 - 0.5`$
6. $`24`$. $`10 \cdot 6 - 6^2`$
7. $`4`$. It's the mean! The derivative of the sum of squares is 0 exactly there.
8. $`14`$. $`4 + 1 + 9`$
9. $`1.6`$. $`2(m - 2) + 4(2m - 3) = 0`$, so $`10m = 16`$.
:::

## Self-check

> [!CHECK]
> - What are the letters of $`S`$, and what are the fixed numbers?
> - Why are the gaps squared?
> - What does a point on the map of $`S`$ stand for?

## Checkpoint

This is how machines learn from data: write down the error, and look for the bottom. Next, a question that every map app asks: [MV23](/tracks/multivariable-calculus/mv23-the-closest-point).
