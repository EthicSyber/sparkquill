---
title: "PC30: Tables that add"
group: "Unit 3: Systems and matrices"
summary: A matrix is a table of numbers that you can calculate with.
---
## What you'll learn

- how to describe the size of a matrix
- how to add matrices, and multiply them by a number
- how a photo is a matrix

## A table with a name

Two shops write down how many coffees, rolls and juices they sold on Monday. Each row is a shop, and each column is a product:

```math
A = \begin{bmatrix}12 & 8 & 5 \\ 9 & 14 & 3\end{bmatrix}
```

This matrix has 2 rows and 3 columns, so it's a **2 × 3 matrix**. Rows come first, always. The numbers are its **entries**, and $`a_{23}`$ is the one in row 2 and column 3. Here it's $`3`$.

## Add and stretch

On Tuesday, the table is

```math
B = \begin{bmatrix}10 & 7 & 6 \\ 11 & 12 & 4\end{bmatrix}
```

Both days together? Add what stands in the same place:

```math
A + B = \begin{bmatrix}12+10 & 8+7 & 5+6 \\ 9+11 & 14+12 & 3+4\end{bmatrix} = \begin{bmatrix}22 & 15 & 11 \\ 20 & 26 & 7\end{bmatrix}
```

Five days like Monday? Multiply every entry by 5:

```math
5A = \begin{bmatrix}60 & 40 & 25 \\ 45 & 70 & 15\end{bmatrix}
```

> **Matrices of the same size add place by place. A number in front multiplies every entry.**

You know this from vectors ([TR59](/tracks/trigonometry/tr59-add-arrows-stretch-arrows)). A vector is a matrix with only one column.

> [!PITFALL]
> A 2 × 3 matrix and a 3 × 2 matrix can't be added, although both have six entries. What should the product "juice" add to, if the other table has no such column?

## The old rules still work

$`A + B = B + A`$, and $`2(A + B) = 2A + 2B`$. The matrix with only zeros, written $`0`$, changes nothing when you add it. So you can solve equations with a whole matrix as the unknown:

```math
A + X = B \qquad X = B - A
```

## Your photos are matrices

A gray photo is a table with one number for each dot, from 0 for black to 255 for white. A phone photo has about 3000 rows and 4000 columns, and three such tables for color. What a photo app does is matrix arithmetic:

| In the app | In the matrix |
|---|---|
| Make it brighter | add 30 to every entry |
| More contrast | multiply every entry by 1.2 |
| Fade one photo into another | $`\frac{1}{2}A + \frac{1}{2}B`$ |

Halfway through a fade, each dot is the average of both. For two tiny photos with four dots:

```math
\frac{1}{2}\begin{bmatrix}200 & 40 \\ 0 & 100\end{bmatrix} + \frac{1}{2}\begin{bmatrix}100 & 80 \\ 60 & 20\end{bmatrix} = \begin{bmatrix}150 & 60 \\ 30 & 60\end{bmatrix}
```

## Turn rows into columns

If someone wants the products as rows and the shops as columns, write each row as a column. That's the **transpose**, with a small T:

```math
A^T = \begin{bmatrix}12 & 9 \\ 8 & 14 \\ 5 & 3\end{bmatrix}
```

## Practice

For problems 2 to 7, $`A = \begin{bmatrix}2 & -1 \\ 0 & 3\end{bmatrix}`$ and $`B = \begin{bmatrix}4 & 5 \\ -2 & 1\end{bmatrix}`$.

1. How many rows and columns does $`\begin{bmatrix}1 & 2 & 3 \\ 4 & 5 & 6\end{bmatrix}`$ have?
2. What's $`A + B`$?
3. What's $`3A`$?
4. What's $`A - B`$?
5. What's $`2A - B`$?
6. What's $`a_{12}`$?
7. $`A + X = B`$. What's $`X`$?
8. What's the transpose of $`\begin{bmatrix}1 & 2 & 3 \\ 4 & 5 & 6\end{bmatrix}`$?
9. Can you add a 2 × 3 matrix and a 3 × 2 matrix?

:::solution Answers
1. $`2`$ rows and $`3`$ columns.
2. $`\begin{bmatrix}6 & 4 \\ -2 & 4\end{bmatrix}`$
3. $`\begin{bmatrix}6 & -3 \\ 0 & 9\end{bmatrix}`$
4. $`\begin{bmatrix}-2 & -6 \\ 2 & 2\end{bmatrix}`$
5. $`\begin{bmatrix}0 & -7 \\ 2 & 5\end{bmatrix}`$
6. $`-1`$, in row 1 and column 2.
7. $`\begin{bmatrix}2 & 6 \\ -2 & -2\end{bmatrix}`$
8. $`\begin{bmatrix}1 & 4 \\ 2 & 5 \\ 3 & 6\end{bmatrix}`$
9. No. The sizes have to be the same.
:::

## Self-check

> [!CHECK]
> - Which number comes first in the size of a matrix?
> - What does a number in front of a matrix do?
> - How does an app fade one photo into another?

## Checkpoint

Adding was easy. Multiplying is stranger, and much more powerful: [PC31](/tracks/precalculus/pc31-rows-times-columns).
