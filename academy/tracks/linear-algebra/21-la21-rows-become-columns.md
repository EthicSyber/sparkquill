---
title: "LA21: Rows become columns"
group: "Unit 2: Matrices as machines"
summary: The transpose is the same table for the opposite question.
---
## What you'll learn

- what the transpose of a matrix is good for
- how to transpose a product
- which matrices are their own mirror image

## The same kitchen, another question

The table of the kitchen from [LA16](/tracks/linear-algebra/la16-a-machine-for-vectors) turns an order into a shopping list:

```math
A = \begin{bmatrix}3 & 2 \\ 2 & 1 \\ 1 & 3\end{bmatrix}
```

Now you know the prices: 100 grams of flour cost 10 cents, cheese 90 and tomatoes 30. What do the ingredients of one pizza cost? Go down the pizza column: $`3 \cdot 10 + 2 \cdot 90 + 1 \cdot 30 = 240`$. For pasta, it's $`2 \cdot 10 + 1 \cdot 90 + 3 \cdot 30 = 200`$.

This time the columns meet the prices. If you like "matrix times vector", turn the table on its side, so that the columns become rows. That's the **transpose** $`A^T`$:

```math
\begin{bmatrix}3 & 2 & 1 \\ 2 & 1 & 3\end{bmatrix} \begin{bmatrix}10 \\ 90 \\ 30\end{bmatrix} = \begin{bmatrix}240 \\ 200\end{bmatrix}
```

$`A`$ goes from meals to ingredients. $`A^T`$ goes back, but not with amounts: it takes **prices** of ingredients and returns prices of meals.

## The bill is the same

The order $`\vec{x} = (4, 5)`$ with the prices $`\vec{p} = (10, 90, 30)`$. You can pay by ingredients or by meals:

```math
\begin{aligned}
A\vec{x} \cdot \vec{p} &= (22, 13, 19) \cdot (10, 90, 30) = 1960 \\
\vec{x} \cdot (A^T\vec{p}) &= (4, 5) \cdot (240, 200) = 1960
\end{aligned}
```

> **In a dot product, a matrix can change sides if it gets transposed:** $`A\vec{x} \cdot \vec{p} = \vec{x} \cdot (A^T\vec{p})`$.

That's the real job of the transpose, and you'll need it in unit 4.

## Rules

- Twice is back again: $`(A^T)^T = A`$.
- Sums are easy: $`(A + B)^T = A^T + B^T`$.
- For a product, the order turns around: $`(AB)^T = B^T A^T`$.

The last one has to be like that, because of the sizes. If $`A`$ is 2 × 3 and $`B`$ is 3 × 4, then $`A^T`$ is 3 × 2 and $`B^T`$ is 4 × 3. Only $`B^T A^T`$ fits together.

## Symmetric matrices

If a matrix is equal to its transpose, it's called **symmetric**. The diagonal is the mirror. Every table of distances is symmetric, because it's as far from A to B as from B to A. The matrices for shadows and mirrors in [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines) are, too.

And here's a machine that makes symmetric matrices. Multiply any matrix by its transpose:

```math
A^T A = \begin{bmatrix}3 & 2 & 1 \\ 2 & 1 & 3\end{bmatrix} \begin{bmatrix}3 & 2 \\ 2 & 1 \\ 1 & 3\end{bmatrix} = \begin{bmatrix}14 & 11 \\ 11 & 14\end{bmatrix}
```

Each entry is a dot product of two columns of $`A`$. On the diagonal, every column meets itself, so there are the squares of the lengths. Next to it are the dot products of different columns, and it doesn't matter which one comes first.

> [!PITFALL]
> $`A^T`$ doesn't undo $`A`$. In the kitchen, it doesn't turn a shopping list back into an order. That would be the inverse, and a 3 × 2 matrix doesn't have one.

> [!TIP]
> On the site, type `transpose([[3, 2], [2, 1], [1, 3]])` ([try it](/math#transpose%28%5B%5B3%2C%202%5D%2C%20%5B2%2C%201%5D%2C%20%5B1%2C%203%5D%5D%29)).

## Practice

1. Write the transpose of $`\begin{bmatrix}1 & 2 \\ 3 & 4 \\ 5 & 6\end{bmatrix}`$.
2. $`A`$ has 7 rows and 2 columns. How many rows and columns does $`A^T`$ have? Write (rows, columns).
3. For which $`k`$ is $`\begin{bmatrix}1 & k \\ 6 & 2\end{bmatrix}`$ symmetric?
4. In the kitchen, flour costs 20 cents, cheese 50 and tomatoes 10. What do a pizza and a pasta cost? Write (pizza, pasta).

For problems 5 to 7, $`A = \begin{bmatrix}1 & 2 \\ 0 & 1\end{bmatrix}`$.

5. Write $`A^T A`$.
6. Write $`A A^T`$.
7. Write $`(A^T)^T`$.

Think it through.

8. $`A\vec{x} \cdot \vec{y} = 12`$. What's $`\vec{x} \cdot A^T\vec{y}`$?
9. The columns of $`A`$ are perpendicular, and each has the length 1. There are two of them. Write $`A^T A`$.

:::solution Answers
1. $`\begin{bmatrix}1 & 3 & 5 \\ 2 & 4 & 6\end{bmatrix}`$
2. $`(2, 7)`$
3. $`6`$
4. $`(170, 120)`$
5. $`\begin{bmatrix}1 & 2 \\ 2 & 5\end{bmatrix}`$
6. $`\begin{bmatrix}5 & 2 \\ 2 & 1\end{bmatrix}`$
7. $`\begin{bmatrix}1 & 2 \\ 0 & 1\end{bmatrix}`$
8. $`12`$
9. $`\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}`$. The lengths are on the diagonal, and the dot products next to it are 0.
:::

## Self-check

> [!CHECK]
> - What does the transpose of the kitchen table do?
> - Why does the order turn around in the transpose of a product?
> - What are the entries of A transposed times A?

## Checkpoint

You've made row moves by hand for a while now. Each of them is a machine, too: [LA22](/tracks/linear-algebra/la22-row-moves-are-machines).
