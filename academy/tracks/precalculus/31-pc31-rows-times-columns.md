---
title: "PC31: Rows times columns"
group: "Unit 3: Systems and matrices"
summary: Each entry of a product is a row that meets a column.
---
## What you'll learn

- how to multiply two matrices
- when it works, and when it doesn't
- why the order matters

## A bill

Two customers buy coffees, rolls and juices. The prices are 3, 2 and 4:

```math
\begin{bmatrix}2 & 1 & 1 \\ 1 & 3 & 0\end{bmatrix} \begin{bmatrix}3 \\ 2 \\ 4\end{bmatrix} = \begin{bmatrix}12 \\ 9\end{bmatrix}
```

The first customer pays $`2 \cdot 3 + 1 \cdot 2 + 1 \cdot 4 = 12`$. That's the first row, times the prices, added up. It's a **dot product** ([TR61](/tracks/trigonometry/tr61-the-dot-product)). The second one pays $`1 \cdot 3 + 3 \cdot 2 + 0 \cdot 4 = 9`$.

Another café has the prices 4, 1 and 3. Put them into a second column, and you get a second column of bills:

```math
\begin{bmatrix}2 & 1 & 1 \\ 1 & 3 & 0\end{bmatrix} \begin{bmatrix}3 & 4 \\ 2 & 1 \\ 4 & 3\end{bmatrix} = \begin{bmatrix}12 & 12 \\ 9 & 7\end{bmatrix}
```

> **The entry in row 2 and column 1 is row 2 of the first matrix times column 1 of the second. All others work the same way.**

## Do the sizes fit?

A row of the first matrix has to be as long as a column of the second one. Write the sizes next to each other:

```math
(2 \times 3) \cdot (3 \times 2) \to 2 \times 2
```

The two numbers inside must be the same, and they disappear. The two outside are the size of the result.

## The order matters

```math
\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix} \begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix} = \begin{bmatrix}2 & 1 \\ 4 & 3\end{bmatrix}
```

```math
\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix} \begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix} = \begin{bmatrix}3 & 4 \\ 1 & 2\end{bmatrix}
```

From the right, this matrix swaps the columns. From the left, it swaps the rows.

> [!PITFALL]
> For matrices, $`AB`$ and $`BA`$ are usually different. So multiply an equation from the same side on both sides.

The other rules survive. $`(AB)C = A(BC)`$, and $`A(B + C) = AB + AC`$. One more surprise: a product can be 0 although neither factor is:

```math
\begin{bmatrix}1 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}1 & 1 \\ -1 & -1\end{bmatrix} = \begin{bmatrix}0 & 0 \\ 0 & 0\end{bmatrix}
```

## The matrix that does nothing

The number 1 changes nothing when you multiply. For matrices, that's the **identity matrix** $`I`$, with 1 on the diagonal and 0 everywhere else:

```math
\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix} \begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix} = \begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}
```

## A system in one line

Now you see why this rule for multiplying is the useful one. The equations $`2x + y = 5`$ and $`x - 3y = -1`$ are one single equation:

```math
\begin{bmatrix}2 & 1 \\ 1 & -3\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}5 \\ -1\end{bmatrix}
```

Whatever the size, a system is always $`A\vec{x} = \vec{b}`$. It looks like $`3x = 12`$, and in [PC34](/tracks/precalculus/pc34-undo-a-matrix) you'll solve it that way, too.

> [!TIP]
> In the [math tools](/math#matmul%28%5B%5B2,1,1%5D,%5B1,3,0%5D%5D,%5B3,2,4%5D%29), `matmul([[2, 1, 1], [1, 3, 0]], [3, 2, 4])` shows how each entry comes about. You can also simply type `[[1, 2], [3, 4]] * [[0, 1], [1, 0]]`.

## Practice

For problems 1 to 4, $`A = \begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}`$ and $`B = \begin{bmatrix}2 & 0 \\ 1 & 5\end{bmatrix}`$.

1. What's $`AB`$?
2. What's $`BA`$?
3. What's $`A\begin{bmatrix}5 \\ 6\end{bmatrix}`$?
4. What's $`A^2`$, so $`A \cdot A`$?
5. A 2 × 3 matrix times a 3 × 4 matrix: how many rows and columns does the result have?
6. Can you multiply a 2 × 3 matrix by a 2 × 3 matrix?
7. What's $`\begin{bmatrix}1 & 2 & 3\end{bmatrix} \begin{bmatrix}4 \\ 5 \\ 6\end{bmatrix}`$?
8. Which matrix belongs to $`4x - y = 1`$ and $`2x + 7y = 0`$?
9. What's $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix} \begin{bmatrix}1 & 2 \\ 0 & 1\end{bmatrix}`$?

:::solution Answers
1. $`\begin{bmatrix}4 & 10 \\ 10 & 20\end{bmatrix}`$
2. $`\begin{bmatrix}2 & 4 \\ 16 & 22\end{bmatrix}`$
3. $`\begin{bmatrix}17 \\ 39\end{bmatrix}`$
4. $`\begin{bmatrix}7 & 10 \\ 15 & 22\end{bmatrix}`$
5. $`2`$ rows and $`4`$ columns.
6. No. A row has 3 entries, and a column only 2.
7. $`32`$, from $`4 + 10 + 18`$.
8. $`\begin{bmatrix}4 & -1 \\ 2 & 7\end{bmatrix}`$
9. $`\begin{bmatrix}1 & 3 \\ 0 & 1\end{bmatrix}`$
:::

## Self-check

> [!CHECK]
> - Which row and which column make the entry in row 1 and column 2?
> - How do you see from the sizes whether a product exists?
> - What does the identity matrix do?

## Checkpoint

A matrix times a point is another point. So a matrix can move a whole picture: [PC32](/tracks/precalculus/pc32-matrices-move-things).
