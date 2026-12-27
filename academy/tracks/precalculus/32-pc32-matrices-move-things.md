---
title: "PC32: Matrices move things"
group: "Unit 3: Systems and matrices"
summary: A small matrix can turn, stretch, mirror and tilt a whole picture.
---
## What you'll learn

- how to move every point of a picture with one matrix
- how to build the matrix for a move
- how to do two moves at once

## A machine for points

Write a point as a column, and multiply:

```math
\begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix} \begin{bmatrix}3 \\ 1\end{bmatrix} = \begin{bmatrix}-1 \\ 3\end{bmatrix}
```

The point $`(3, 1)`$ went to $`(-1, 3)`$. That's a turn by 90° ([GE69](/tracks/geometry/ge69-turns)). And it does the same with every other point.

## Look at the columns

What does a matrix do with $`(1, 0)`$ and $`(0, 1)`$?

```math
\begin{bmatrix}a & b \\ c & d\end{bmatrix} \begin{bmatrix}1 \\ 0\end{bmatrix} = \begin{bmatrix}a \\ c\end{bmatrix}
```

```math
\begin{bmatrix}a & b \\ c & d\end{bmatrix} \begin{bmatrix}0 \\ 1\end{bmatrix} = \begin{bmatrix}b \\ d\end{bmatrix}
```

> **The first column is the place where (1, 0) goes, and the second column is where (0, 1) goes.**

So you can **build** a matrix without a formula. A mirror in the x-axis leaves $`(1, 0)`$ where it is and sends $`(0, 1)`$ to $`(0, -1)`$. Write these two as columns, and you're done.

| Move | Matrix |
|---|---|
| Stretch everything by 2 | $`\begin{bmatrix}2 & 0 \\ 0 & 2\end{bmatrix}`$ |
| Stretch only to the side | $`\begin{bmatrix}2 & 0 \\ 0 & 1\end{bmatrix}`$ |
| Mirror in the x-axis | $`\begin{bmatrix}1 & 0 \\ 0 & -1\end{bmatrix}`$ |
| Mirror in the line $`y = x`$ | $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$ |
| Tilt, like italic letters | $`\begin{bmatrix}1 & 0.3 \\ 0 & 1\end{bmatrix}`$ |

Change the four numbers and watch the house. The dashed one is where it started, and lines of the same color belong together:

```graph
alt: A house with the corners (0, 0), (2, 0), (2, 2), (1, 3) and (0, 2) as a dashed outline, and the same house after a matrix moved it. Four sliders change the entries a, b, c and d of the matrix.
title: The house and its picture
size: equal
x: -6..6
y: -4..6
xstep: 1
ystep: 1
slider a = 1 (-2..2 step 0.5)
slider b = 0.5 (-2..2 step 0.5)
slider c = 0 (-2..2 step 0.5)
slider d = 1 (-2..2 step 0.5)
dashed segment (0, 0) (2, 0)
dashed segment (2, 0) (2, 2)
dashed segment (2, 2) (1, 3)
dashed segment (1, 3) (0, 2)
dashed segment (0, 2) (0, 0)
segment (0, 0) (2*a, 2*c)
segment (2*a, 2*c) (2*a + 2*b, 2*c + 2*d)
segment (2*a + 2*b, 2*c + 2*d) (a + 3*b, c + 3*d)
segment (a + 3*b, c + 3*d) (2*b, 2*d)
segment (2*b, 2*d) (0, 0)
```

## Turn by any angle

A turn by $`\theta`$ sends $`(1, 0)`$ to $`(\cos\theta, \sin\theta)`$, by the unit circle ([TR4](/tracks/trigonometry/tr04-the-unit-circle)). And $`(0, 1)`$ is a quarter turn ahead, so it goes to $`(-\sin\theta, \cos\theta)`$:

```math
R = \begin{bmatrix}\cos\theta & -\sin\theta \\ \sin\theta & \cos\theta\end{bmatrix}
```

*Where does* $`(2, 0)`$ *go when you turn it by 60°?* To $`(2\cos 60^\circ, 2\sin 60^\circ) = (1, \sqrt{3})`$.

## Two moves in one matrix

First mirror in the x-axis, then turn by 90°. The point meets the mirror first, so the mirror stands **next to the point**, on the right:

```math
\begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix} \begin{bmatrix}1 & 0 \\ 0 & -1\end{bmatrix} = \begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}
```

Both together are the mirror in the line $`y = x`$. That's what the strange rule for products is made for: **the product of two matrices does both moves**.

> [!PITFALL]
> Read a product of moves from right to left. The one on the right happens first.

Each picture in a 3D game works like this. The computer multiplies the matrices for turning, moving and looking once, and then sends millions of points through one single matrix, sixty times a second.

> [!NOTE]
> A 2 × 2 matrix never moves the origin. To slide a picture, too, games add one more row and column.

## Practice

1. Where does $`\begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix}`$ send $`(2, 5)`$?
2. Where does $`\begin{bmatrix}3 & 1 \\ 2 & 4\end{bmatrix}`$ send $`(1, 0)`$?
3. Which matrix mirrors in the y-axis?
4. Which matrix makes everything 3 times as large?
5. Which matrix turns by 180°?
6. Where does a turn by 30° send $`(4, 0)`$?
7. Which matrix sends $`(1, 0)`$ to $`(2, 1)`$ and $`(0, 1)`$ to $`(-1, 3)`$?
8. First turn by 90°, then mirror in the x-axis. Which matrix does both?
9. Where does the matrix of problem 8 send $`(1, 2)`$?

:::solution Answers
1. $`(-5, 2)`$
2. $`(3, 2)`$, the first column.
3. $`\begin{bmatrix}-1 & 0 \\ 0 & 1\end{bmatrix}`$
4. $`\begin{bmatrix}3 & 0 \\ 0 & 3\end{bmatrix}`$
5. $`\begin{bmatrix}-1 & 0 \\ 0 & -1\end{bmatrix}`$
6. $`(2\sqrt{3}, 2)`$
7. $`\begin{bmatrix}2 & -1 \\ 1 & 3\end{bmatrix}`$
8. $`\begin{bmatrix}0 & -1 \\ -1 & 0\end{bmatrix}`$. It's the other order than above, and another result.
9. $`(-2, -1)`$
:::

## Self-check

> [!CHECK]
> - What do the two columns of a matrix tell you?
> - Which of two moves stands on the right?
> - Which point does no 2 × 2 matrix move?

## Checkpoint

The house got larger, smaller, or was squashed flat. One number says how much: [PC33](/tracks/precalculus/pc33-how-much-it-stretches).
