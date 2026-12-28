---
title: "LA22: Row moves are machines"
group: "Unit 2: Matrices as machines"
summary: Swap, stretch, subtract: each row move is a matrix from the left.
---
## What you'll learn

- which matrix does a row move
- how to undo it
- what a matrix does from the right

## A machine that subtracts

Eliminate in $`A = \begin{bmatrix}1 & 2 \\ 3 & 8\end{bmatrix}`$. The first move is "subtract 3 times row 1 from row 2". Is there a matrix that does exactly that? There is:

```math
\begin{bmatrix}1 & 0 \\ -3 & 1\end{bmatrix} \begin{bmatrix}1 & 2 \\ 3 & 8\end{bmatrix} = \begin{bmatrix}1 & 2 \\ 0 & 2\end{bmatrix}
```

How do you find it? Its rows say what the new rows are made of. The first row, $`(1, 0)`$, says "once the old row 1". The second one, $`(-3, 1)`$, says "$`-3`$ times the old row 1 and once the old row 2".

> **Do the row move on the identity, and you have the matrix that does it. It stands on the left.**

Why does this work? Call the matrix of the move $`E`$. Then $`EA`$ is $`A`$ after the move, whatever $`A`$ is. So take $`A = I`$: $`EI`$ is the identity after the move, and $`EI`$ is simply $`E`$.

## All three moves

| Move | Matrix, for two rows |
|---|---|
| Swap both rows | $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$ |
| Multiply row 1 by 5 | $`\begin{bmatrix}5 & 0 \\ 0 & 1\end{bmatrix}`$ |
| Add 4 times row 1 to row 2 | $`\begin{bmatrix}1 & 0 \\ 4 & 1\end{bmatrix}`$ |

With three rows, it's the same. "Subtract 2 times row 1 from row 3" is

```math
\begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0 \\ -2 & 0 & 1\end{bmatrix}
```

## Back again

Each move can be undone by the opposite move. If you've subtracted 3 times row 1, add it again:

```math
\begin{bmatrix}1 & 0 \\ 3 & 1\end{bmatrix} \begin{bmatrix}1 & 0 \\ -3 & 1\end{bmatrix} = \begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}
```

A swap undoes itself. And multiplying by 5 is undone by $`\frac{1}{5}`$. That's why multiplying a row by 0 isn't allowed: nothing could bring the row back.

## A whole elimination

If elimination takes three moves, then it's three machines, one after the other:

```math
E_3 E_2 E_1 A = U
```

$`U`$ stands for the upper triangle that's left at the end. Instead of "do this, then that, then that", the whole work is one matrix $`E = E_3 E_2 E_1`$. In the next lesson, this idea takes $`A`$ apart.

## From the right, it's the columns

What if the same matrix stands on the right?

```math
\begin{bmatrix}1 & 2 \\ 3 & 8\end{bmatrix} \begin{bmatrix}1 & 0 \\ -3 & 1\end{bmatrix} = \begin{bmatrix}-5 & 2 \\ -21 & 8\end{bmatrix}
```

Now 3 times **column** 2 was taken away from column 1. That fits what you know from [LA20](/tracks/linear-algebra/la20-one-after-the-other): the columns of a product are mixes of the columns of the left matrix.

> **From the left, a matrix mixes the rows. From the right, it mixes the columns.**

> [!PITFALL]
> Row moves keep the solutions of a system, but column moves don't. A column belongs to one letter, and you'd mix up the letters.

## Practice

For problems 1 to 5, $`A = \begin{bmatrix}1 & 4 \\ 2 & 11\end{bmatrix}`$.

1. Write the matrix $`E`$ that subtracts 2 times row 1 from row 2.
2. Write $`EA`$.
3. Write the matrix that undoes $`E`$.
4. Write $`\begin{bmatrix}1 & 0 \\ 0 & 5\end{bmatrix} A`$.
5. Write $`A \begin{bmatrix}1 & -4 \\ 0 & 1\end{bmatrix}`$.

And without $`A`$:

6. Write the matrix that swaps row 1 and row 3, if there are three rows.
7. Write $`\begin{bmatrix}1 & 0 \\ 2 & 1\end{bmatrix} \begin{bmatrix}1 & 0 \\ 3 & 1\end{bmatrix}`$.
8. Write $`\begin{bmatrix}1 & 0 \\ 3 & 1\end{bmatrix}^{10}`$.
9. A matrix has 4 rows and 4 columns. How many entries below the diagonal have to become 0?

:::solution Answers
1. $`\begin{bmatrix}1 & 0 \\ -2 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 4 \\ 0 & 3\end{bmatrix}`$
3. $`\begin{bmatrix}1 & 0 \\ 2 & 1\end{bmatrix}`$
4. $`\begin{bmatrix}1 & 4 \\ 10 & 55\end{bmatrix}`$
5. $`\begin{bmatrix}1 & 0 \\ 2 & 3\end{bmatrix}`$. It subtracts 4 times column 1 from column 2.
6. $`\begin{bmatrix}0 & 0 & 1 \\ 0 & 1 & 0 \\ 1 & 0 & 0\end{bmatrix}`$
7. $`\begin{bmatrix}1 & 0 \\ 5 & 1\end{bmatrix}`$. First 3 times row 1 is added, and then 2 times.
8. $`\begin{bmatrix}1 & 0 \\ 30 & 1\end{bmatrix}`$
9. $`6`$, because $`3 + 2 + 1 = 6`$.
:::

## Self-check

> [!CHECK]
> - How do you find the matrix of a row move?
> - How do you undo "subtract 3 times row 1 from row 2"?
> - What does a matrix do from the right?

## Checkpoint

If you undo all the moves of an elimination, you get the matrix back. That's more useful than it sounds: [LA23](/tracks/linear-algebra/la23-take-it-apart).
