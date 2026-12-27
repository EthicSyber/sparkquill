---
title: "PC33: How much it stretches"
group: "Unit 3: Systems and matrices"
summary: The determinant says by how much a matrix changes every area.
---
## What you'll learn

- how to calculate a determinant
- what it has to do with area
- what it means when it's 0

## The square becomes a parallelogram

A matrix sends the square with the corners $`(0, 0)`$, $`(1, 0)`$, $`(1, 1)`$ and $`(0, 1)`$ to a parallelogram. Its sides are the two columns $`(a, c)`$ and $`(b, d)`$. You know its area from the cross product ([PC23](/tracks/precalculus/pc23-the-cross-product)): multiply crosswise and subtract. This number is the **determinant**:

```math
\det \begin{bmatrix}a & b \\ c & d\end{bmatrix} = \begin{vmatrix}a & b \\ c & d\end{vmatrix} = ad - bc
```

*What does* $`\begin{bmatrix}3 & 1 \\ 1 & 2\end{bmatrix}`$ *do to areas?* $`3 \cdot 2 - 1 \cdot 1 = 5`$. Every area gets 5 times as large, that of the square, of a house or of a cat, because every shape is made of small squares.

```graph
alt: The unit square, dashed, and the parallelogram that a matrix makes of it. Its sides are the arrows (a, c) and (b, d). Sliders change the four numbers, and the determinant is shown.
title: What the unit square becomes
size: equal
x: -4..6
y: -3..5
xstep: 1
ystep: 1
slider a = 3 (-3..3 step 0.5)
slider b = 1 (-2..2 step 0.5)
slider c = 1 (-2..2 step 0.5)
slider d = 2 (-2..3 step 0.5)
dashed segment (0, 0) (1, 0)
dashed segment (1, 0) (1, 1)
dashed segment (1, 1) (0, 1)
dashed segment (0, 1) (0, 0)
vector (0, 0) (a, c)
vector (0, 0) (b, d)
segment (a, c) (a + b, c + d)
segment (b, d) (a + b, c + d)
show "determinant" = a*d - b*c
```

## The sign

Make the determinant negative with the sliders. The parallelogram has turned over, like a sheet of paper that you see from behind. A mirror has the determinant $`-1`$: it keeps the size, but left and right are swapped.

## Zero means flat

The columns of $`\begin{bmatrix}2 & 6 \\ 1 & 3\end{bmatrix}`$ point in the same direction, so the square is squashed into a segment. Its area is 0, and so is the determinant: $`2 \cdot 3 - 6 \cdot 1 = 0`$.

That's bad news for a system. Many points land on the same spot, and nobody can say where a point came from.

> **A system with as many equations as letters has exactly one solution if its determinant isn't 0. If it is 0, there's none, or endlessly many.**

## Three rows

For a 3 × 3 matrix, go along the first row. Leave out the row and the column of each number, and multiply it by the small determinant that's left. The signs are plus, minus, plus:

```math
\begin{vmatrix}2 & 0 & 1 \\ 1 & 3 & 2 \\ 1 & 1 & 4\end{vmatrix} = 2 \begin{vmatrix}3 & 2 \\ 1 & 4\end{vmatrix} - 0 \begin{vmatrix}1 & 2 \\ 1 & 4\end{vmatrix} + 1 \begin{vmatrix}1 & 3 \\ 1 & 1\end{vmatrix} = 2 \cdot 10 - 0 \cdot 2 + 1 \cdot (-2) = 18
```

It's the volume of the slanted box that the three columns make.

> [!PITFALL]
> The middle term gets a **minus**. If the number itself is negative, that makes a plus.

## Two moves, two factors

If one matrix makes areas 3 times as large and another one 5 times, both together make them 15 times as large. So $`\det(AB) = \det A \cdot \det B`$. You'd never see that from the formula, but with areas it's clear.

> [!TIP]
> In the [math tools](/math#det%28%5B%5B2,0,1%5D,%5B1,3,2%5D,%5B1,1,4%5D%5D%29), `det([[2, 0, 1], [1, 3, 2], [1, 1, 4]])` shows the small determinants.

## Practice

1. What's $`\begin{vmatrix}3 & 1 \\ 2 & 4\end{vmatrix}`$?
2. What's $`\begin{vmatrix}2 & 5 \\ 4 & 10\end{vmatrix}`$?
3. What's the area of the triangle $`(0, 0)`$, $`(4, 1)`$, $`(2, 5)`$? It's half of a parallelogram.
4. What's $`\begin{vmatrix}2 & 0 & 0 \\ 0 & 3 & 0 \\ 0 & 0 & 4\end{vmatrix}`$?
5. What's $`\begin{vmatrix}1 & 2 & 3 \\ 0 & 1 & 4 \\ 5 & 6 & 0\end{vmatrix}`$?
6. What's the determinant of a turn by 50°?
7. What's $`\begin{vmatrix}0 & 1 \\ 1 & 0\end{vmatrix}`$?
8. For which positive $`k`$ is $`\begin{vmatrix}k & 2 \\ 8 & k\end{vmatrix} = 0`$?
9. A matrix has the determinant 6. A garden of 20 m² is moved with it. How large is it then, in m²?

:::solution Answers
1. $`10`$
2. $`0`$. The rows point in the same direction.
3. $`9`$, half of $`4 \cdot 5 - 2 \cdot 1 = 18`$.
4. $`24`$
5. $`1`$, from $`-24 + 40 - 15`$.
6. $`1`$, because $`\cos^2\theta + \sin^2\theta = 1`$. A turn changes no area.
7. $`-1`$. It's a mirror.
8. $`4`$
9. $`120`$
:::

## Self-check

> [!CHECK]
> - What does a determinant of 1 tell you about areas?
> - What happened to the picture if the determinant is negative?
> - Why is a determinant of 0 bad for a system?

## Checkpoint

If nothing was squashed flat, every move can be undone: [PC34](/tracks/precalculus/pc34-undo-a-matrix).
