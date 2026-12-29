---
title: "NM43: One sweep for every slope"
group: "Unit 3: Curves through points"
summary: The slopes of a spline come from a system that's almost empty.
---
## What you'll learn

- which equations the slopes of a spline have to fulfill
- how to solve them in one sweep
- what you can choose at the ends

## Only the slopes are missing

If you know the slope at each point, the rest is easy: every piece is a Hermite piece from [NM41](/tracks/numerical-methods/nm41-slopes-count-too). So don't look for four numbers per piece. Look for **one slope per point**.

The slope is already the same on both sides. The second derivative has to be the same, too. If you write that down with the formula for the pieces, and the points are 1 apart, you get this for each inner point:

```math
m_{k - 1} + 4m_k + m_{k + 1} = 3(d_{k - 1} + d_k)
```

Here, $`d_{k - 1}`$ and $`d_k`$ are the slopes of the straight ways before and after the point. For a natural spline, there's one more equation at each end:

```math
2m_0 + m_1 = 3d_0 \qquad m_{n - 1} + 2m_n = 3d_{n - 1}
```

## Four points

For $`(0, 0)`$, $`(1, 2)`$, $`(2, 1)`$ and $`(3, 3)`$, the straight slopes are 2, $`-1`$ and 2:

```math
\begin{aligned} 2m_0 + m_1 &= 6 \\ m_0 + 4m_1 + m_2 &= 3 \\ m_1 + 4m_2 + m_3 &= 3 \\ m_2 + 2m_3 &= 6 \end{aligned}
```

The solution is 3, 0, 0, 3. Put these slopes into the Hermite formula, and you get the three pieces of [NM42](/tracks/numerical-methods/nm42-a-ruler-that-bends).

## One sweep down, one sweep up

Each equation has only two or three unknowns, and they're neighbors. All other numbers in the matrix are 0. Such a matrix is called **tridiagonal**, because its numbers are on three diagonals.

Elimination is quick here. Each row only has to clean up the one right below it. After one sweep down, you know the last slope. Then you sweep up again, and each slope gives you the one before.

> **For $`n`$ points, that's about $`n`$ small steps, and not $`n^3`$ as for a full matrix.**

A thousand points take no time at all. And in each row, the number on the diagonal is larger than the others together. So you never have to swap rows, as you had to in [NM27](/tracks/numerical-methods/nm27-swap-before-you-divide), and the errors stay small.

## What happens at the ends?

"Natural" isn't always natural. The second derivative of a real curve is seldom 0 at the ends, and so a natural spline is less exact there. If you know the slopes at both ends, use them. That's a **clamped spline**: the strip of wood is held in a clamp. The first and the last equation just say what $`m_0`$ and $`m_n`$ are.

```graph
alt: Two splines through (0, 0), (1, 2) and (2, 1). The solid one is natural and runs out straight at both ends. The dashed one is clamped: it's flat at both ends, and rounder in between.
title: Natural and clamped
x: -0.4..2.4
y: -0.4..2.8
xstep: 1
ystep: 1
curve (t, 11/4*t - 3/4*t^3) for t in 0..1
curve (t, 2 + 1/2*(t - 1) - 9/4*(t - 1)^2 + 3/4*(t - 1)^3) for t in 1..2
dashed curve (t, 21/4*t^2 - 13/4*t^3) for t in 0..1
dashed curve (t, 11/4*t^3 - 51/4*t^2 + 18t - 6) for t in 1..2
point (0, 0)
point (1, 2)
point (2, 1)
```

Many programs know neither. Then they often ask that the first two pieces are one and the same cubic, and the last two as well. This is called "not a knot", and it's what `scipy` does if you say nothing.

> [!PITFALL]
> If the points aren't 1 apart, the numbers 1, 4 and 1 change with the distances. For even points with the step $`h`$, they stay, because the $`d`$ already have the distance in them.

> [!TIP]
> `spline([0, 0], [1, 2], [2, 1], [3, 3])` ([try it](/math#spline%28%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%201%5D%2C%20%5B3%2C%203%5D%29)) says the slopes in its last step. `clamped(0, 0, [0, 0], [1, 2], [2, 1])` ([try it](/math#clamped%280%2C%200%2C%20%5B0%2C%200%5D%2C%20%5B1%2C%202%5D%2C%20%5B2%2C%201%5D%29)) starts with the two slopes for the ends.

## Practice

Take the points $`(0, 0)`$, $`(1, 1)`$ and $`(2, 0)`$ with a natural spline.

1. What's the slope of the straight way from the second point to the third?
2. What's the right side of the middle equation?
3. The points are the same on both sides. What must the slope in the middle be?
4. What's the slope at the start? Write a fraction.
5. And at the end? Write a fraction.
6. Now clamp the points $`(0, 0)`$, $`(1, 2)`$ and $`(2, 1)`$ with the slope 0 at both ends. What's the slope in the middle? Write a fraction.
7. A spline goes through 100 points. How many slopes are unknown?
8. How many numbers that aren't 0 does a row of the matrix have at most?
9. The sweep takes 2 milliseconds for some points. About how long does it take for 10 times as many?

:::solution Answers
1. $`-1`$.
2. $`0`$. $`3(1 + (-1))`$
3. $`0`$. The curve has its top there.
4. $`\frac{3}{2}`$. $`2m_0 + 0 = 3`$
5. $`-\frac{3}{2}`$. $`0 + 2m_2 = -3`$
6. $`\frac{3}{4}`$. $`4m_1 = 3(2 - 1)`$
7. $`100`$. One for each point
8. $`3`$.
9. 20 milliseconds. It grows in step with the number of points.
:::

## Self-check

> [!CHECK]
> - Why is it enough to look for the slopes?
> - What makes a tridiagonal system so quick?
> - When is a clamped spline better than a natural one?

## Checkpoint

So far, every curve went through its points. Designers want something else. They want to pull at a curve until it looks right. For that, there are points that a curve never touches. [NM44](/tracks/numerical-methods/nm44-pull-dont-touch).
