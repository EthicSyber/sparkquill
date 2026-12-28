---
title: "LA55: The best line"
group: "Unit 4: Lengths and right angles"
summary: The best line through many points is the shadow of one vector on a plane.
---
## What you'll learn

- how to write "a line through these points" as a system
- how to find the best line
- what a cloud of points looks like as a single vector

## Four points, no line

You heat a rod and measure how much longer it gets:

| Time in minutes | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Millimeters | 1 | 3 | 4 | 4 |

You expect a line $`y = c + mx`$. Each point gives one equation:

```math
\begin{bmatrix}1 & 0 \\ 1 & 1 \\ 1 & 2 \\ 1 & 3\end{bmatrix} \begin{bmatrix}c \\ m\end{bmatrix} = \begin{bmatrix}1 \\ 3 \\ 4 \\ 4\end{bmatrix}
```

Four equations and two letters. The points aren't on a line, so there's no solution. But you know what to do.

## The normal equations

```math
A^T A = \begin{bmatrix}4 & 6 \\ 6 & 14\end{bmatrix}, \quad A^T \vec{b} = \begin{bmatrix}12 \\ 23\end{bmatrix}
```

Look at the numbers: 4 is the number of points, 6 is the sum of all $`x`$, 14 is the sum of their squares, 12 is the sum of all $`y`$, and 23 is the sum of the products $`xy`$. You could fill them in for a million points, and it would still be a system with two letters.

From $`4c + 6m = 12`$ and $`6c + 14m = 23`$, you get $`m = 1`$ and $`c = 1.5`$. So the best line is

```math
y = x + 1.5
```

The gaps are $`-0.5`$, $`0.5`$, $`0.5`$ and $`-0.5`$, and their squares add up to 1. Try to find a better one:

```graph
alt: The points (0, 1), (1, 3), (2, 4) and (3, 4), the best line y = x + 1.5, and a line with sliders for the slope and the height.
title: Can you beat the dashed line?
x: -1..5
y: -1..7
xstep: 1
ystep: 1
slider m = 0.5 (-1..3 step 0.1)
slider c = 2 (-1..4 step 0.1)
dashed line (0, 1.5) (1, 2.5)
y = m*x + c
point (0, 1)
point (1, 3)
point (2, 4)
point (3, 4)
segment (0, 1) (0, c)
segment (1, 3) (1, m + c)
segment (2, 4) (2, 2*m + c)
segment (3, 4) (3, 3*m + c)
```

## Another picture

In the graph, there are four points in a plane. But linear algebra sees something else: **one** arrow, $`\vec{b} = (1, 3, 4, 4)`$, in a space with four dimensions. All the lines together, for every $`c`$ and $`m`$, are the span of $`(1, 1, 1, 1)`$ and $`(0, 1, 2, 3)`$, so a plane in this space.

The best line is the nearest point of the plane, $`(1.5, 2.5, 3.5, 4.5)`$. What's left, $`(-0.5, 0.5, 0.5, -0.5)`$, is perpendicular to both columns. In plain words:

- perpendicular to $`(1, 1, 1, 1)`$: the gaps add up to 0
- perpendicular to $`(0, 1, 2, 3)`$: the gaps don't go up or down with $`x`$, so there's no slope left in them

If you know the regression line from statistics ([ST81](/tracks/statistics/st81-a-line-through-the-cloud)), it's this one. There, it took two special formulas. Here, it's one more shadow.

## Right angles make it easier

The two columns aren't perpendicular. Straighten them: take the mean 1.5 away from each $`x`$, and you get $`(-1.5, -0.5, 0.5, 1.5)`$. That's perpendicular to $`(1, 1, 1, 1)`$, so now each number can be found alone:

```math
m = \frac{-1.5 \cdot 1 - 0.5 \cdot 3 + 0.5 \cdot 4 + 1.5 \cdot 4}{1.5^2 + 0.5^2 + 0.5^2 + 1.5^2} = \frac{5}{5} = 1
```

And the height in the middle is just the mean of the $`y`$, so 3. That's why the best line always goes through the point of the means, here $`(1.5, 3)`$.

> [!PITFALL]
> The gaps are measured straight **up and down**, and not at a right angle to the line in the graph. The right angle is in the space with four dimensions.

> [!TIP]
> `polyfit(1, [0, 1], [1, 3], [2, 4], [3, 4])` ([try it](/math#polyfit%281%2C%20%5B0%2C%201%5D%2C%20%5B1%2C%203%5D%2C%20%5B2%2C%204%5D%2C%20%5B3%2C%204%5D%29)) shows all the steps. The 1 stands for the degree: a line.

## Practice

You have the points $`(0, 2)`$, $`(1, 2)`$ and $`(2, 5)`$.

1. What's $`A^T A`$ if the columns are 1 and $`x`$?
2. What's $`A^T \vec{b}`$?
3. What's $`(c, m)`$ for the best line?
4. What are the three gaps?
5. What do the gaps add up to?

Now a few quick ones.

6. The mean of all $`x`$ is 4, and the mean of all $`y`$ is 10. The best line has the slope 2. What's its $`c`$?
7. 500 points, and a line. How many rows does $`A^T A`$ have?
8. All points are on the line $`y = 3x - 1`$. What's the sum of the squares of the gaps for the best line?
9. The line has to go through the origin, so $`y = mx`$. What's the best $`m`$ for $`(1, 2)`$, $`(2, 3)`$ and $`(3, 7)`$?

:::solution Answers
1. $`\begin{bmatrix}3 & 3 \\ 3 & 5\end{bmatrix}`$
2. $`(9, 12)`$
3. $`(1.5, 1.5)`$
4. $`(0.5, -1, 0.5)`$
5. $`0`$, as always.
6. $`2`$, because $`10 = 2 \cdot 4 + c`$.
7. $`2`$
8. $`0`$
9. $`\frac{29}{14}`$. There's only one column, $`(1, 2, 3)`$, so it's one shadow.
:::

## Self-check

> [!CHECK]
> - What are the two columns of the matrix?
> - Why do the gaps add up to 0?
> - Where's the right angle?

## Checkpoint

Nothing in it needs a line. Add a column, and you can fit almost anything: [LA56](/tracks/linear-algebra/la56-any-curve-you-like).
