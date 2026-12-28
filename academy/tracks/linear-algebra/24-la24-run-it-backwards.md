---
title: "LA24: Run it backwards"
group: "Unit 2: Matrices as machines"
summary: A machine has a way back only if it never sends two vectors to the same place.
---
## What you'll learn

- when a machine can be undone
- why "matrix next to the identity" finds the inverse
- six ways to say the same thing about a square matrix

## Is there a way back?

A turn to the left is undone by a turn to the right, and a shear by sliding the other way. But the shadow from [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines) can't be undone. $`(3, 4)`$ and $`(4, 2)`$ have the same shadow, $`(4, 2)`$. If somebody shows you only the shadow, you can't tell where it came from.

> **A machine can be undone if each output comes from exactly one input. The matrix that does it is the inverse,** $`A^{-1}`$.

You met the inverse in [PC34](/tracks/precalculus/pc34-undo-a-matrix). First the machine, then its inverse, and you're back where you were:

```math
A^{-1}A = I
```

For a square matrix, it works from the other side as well, so $`AA^{-1} = I`$.

## Why the trick works

Write the identity next to $`A`$, and make row moves until the identity stands on the left. Then the inverse is on the right. Now you can see why. Every row move is a matrix from the left ([LA22](/tracks/linear-algebra/la22-row-moves-are-machines)). Take all of them together as one matrix $`E`$:

```math
E \cdot A = I
```

So $`E`$ **is** the inverse. And what happens to the identity on the right side, when the same moves work on it? It becomes $`E \cdot I = E`$.

```math
\begin{bmatrix}1 & 1 & 0 & \mid & 1 & 0 & 0 \\ 0 & 1 & 1 & \mid & 0 & 1 & 0 \\ 0 & 0 & 1 & \mid & 0 & 0 & 1\end{bmatrix}
```

Subtract row 3 from row 2, and then the new row 2 from row 1:

```math
\begin{bmatrix}1 & 0 & 0 & \mid & 1 & -1 & 1 \\ 0 & 1 & 0 & \mid & 0 & 1 & -1 \\ 0 & 0 & 1 & \mid & 0 & 0 & 1\end{bmatrix}
```

## Six ways to say the same

For a matrix with $`n`$ rows and $`n`$ columns, all of these are true together, or none of them is:

| About | It says |
|---|---|
| the machine | it can be undone |
| the columns | they're independent |
| the span | the columns reach all of $`\mathbb{R}^n`$ |
| the elimination | there are $`n`$ leading numbers |
| the system $`A\vec{x} = \vec{b}`$ | exactly one solution for each $`\vec{b}`$ |
| the determinant | it isn't 0 |

Why do they belong together? $`n`$ leading numbers mean one in each column, so the columns are independent ([LA9](/tracks/linear-algebra/la09-only-zeros)). They also mean one in each row, so no row can ever say "0 = something else", and every goal is reached ([LA7](/tracks/linear-algebra/la07-in-or-out)). You only need to check one line of the table, and you get the other five for free.

> [!PITFALL]
> This holds for square matrices only. A 3 × 2 machine turns a plane into a plane in space, and most points of the space are never reached. A 2 × 3 machine squeezes space into a plane, so many inputs share one output.

## Do you need the inverse?

Usually not. To solve $`A\vec{x} = \vec{b}`$, two triangles are faster than the inverse, and the rounding errors are smaller. The inverse is great for thinking: "$`\vec{x} = A^{-1}\vec{b}`$" says that there's one solution, and that it depends on $`\vec{b}`$ in a linear way. So keep it in your formulas, and leave it out of your programs.

> [!TIP]
> `inv([[1, 1, 0], [0, 1, 1], [0, 0, 1]])` ([try it](/math#inv%28%5B%5B1%2C%201%2C%200%5D%2C%20%5B0%2C%201%2C%201%5D%2C%20%5B0%2C%200%2C%201%5D%5D%29)) shows every row move.

## Practice

Write the inverse.

1. $`\begin{bmatrix}1 & 3 \\ 0 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}2 & 0 \\ 0 & 5\end{bmatrix}`$
3. $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$
4. $`\begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0 \\ 4 & 0 & 1\end{bmatrix}`$

Think about the machine.

5. Which turn to the left, between 0° and 360°, undoes a turn by 30°? Answer in degrees.
6. Does $`\begin{bmatrix}1 & 2 \\ 2 & 4\end{bmatrix}`$ have an inverse?
7. For which $`k`$ does $`\begin{bmatrix}3 & k \\ 2 & 4\end{bmatrix}`$ have no inverse?
8. $`A^{-1} = \begin{bmatrix}2 & 1 \\ 1 & 1\end{bmatrix}`$. Solve $`A\vec{x} = (3, 5)`$.
9. A matrix has 5 rows and 5 columns, and an inverse. How many leading numbers do you get when you eliminate?

:::solution Answers
1. $`\begin{bmatrix}1 & -3 \\ 0 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}\frac{1}{2} & 0 \\ 0 & \frac{1}{5}\end{bmatrix}`$
3. $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$. A mirror undoes itself.
4. $`\begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0 \\ -4 & 0 & 1\end{bmatrix}`$
5. $`330`$ degrees, or 30° to the right.
6. No. The columns are parallel.
7. $`6`$
8. $`(11, 8)`$
9. $`5`$
:::

## Self-check

> [!CHECK]
> - Why can't a shadow be undone?
> - Why does the inverse appear next to the identity?
> - Which six statements about a square matrix belong together?

## Checkpoint

One of the six lines was about the determinant. You know how to work it out. What does it really say? [LA25](/tracks/linear-algebra/la25-how-much-bigger).
