---
title: "LA26: Determinants without pain"
group: "Unit 2: Matrices as machines"
summary: Three rules and a triangle beat the long formula by 77 years.
---
## What you'll learn

- how row moves change a determinant
- how to get a large determinant from a triangle
- why the formula with small determinants is hopeless for large ones

## Three rules

Each row move does something simple to the determinant. You know why from the last lesson: it's a volume.

| Row move | The determinant |
|---|---|
| Swap two rows | changes its sign |
| Multiply a row by $`c`$ | gets $`c`$ times as large |
| Add a multiple of one row to another | **stays the same** |

The last one is the shear: it pushes the box to the side, and the volume doesn't care. And that's exactly the move that eliminates.

## A triangle is easy

In a triangle, only the diagonal matters:

```math
\det \begin{bmatrix}2 & 7 & 1 \\ 0 & 3 & 5 \\ 0 & 0 & 4\end{bmatrix} = 2 \cdot 3 \cdot 4 = 24
```

Why? Shears can turn the numbers above the diagonal into zeros without changing the volume. Then it's a plain box with the sides 2, 3 and 4.

> **Eliminate down to a triangle, and multiply the diagonal. For each swap, change the sign once.**

## Four rows

```math
A = \begin{bmatrix}1 & 2 & 1 & 0 \\ 2 & 5 & 3 & 1 \\ 0 & 1 & 3 & 2 \\ 1 & 2 & 3 & 4\end{bmatrix}
```

Subtract 2 times row 1 from row 2, and row 1 from row 4. Then row 2 from row 3, and at last row 3 from row 4:

```math
\begin{bmatrix}1 & 2 & 1 & 0 \\ 0 & 1 & 1 & 1 \\ 0 & 0 & 2 & 1 \\ 0 & 0 & 0 & 3\end{bmatrix}
```

There was no swap, so $`\det A = 1 \cdot 1 \cdot 2 \cdot 3 = 6`$.

## 77 years or a blink

The formula from [PC33](/tracks/precalculus/pc33-how-much-it-stretches) goes along the first row and needs a smaller determinant for each entry. For 3 rows, that's fine: it adds up $`3! = 6`$ products. For $`n`$ rows, it's $`n!`$ products. For 20 rows:

```math
20! = 2432902008176640000
```

A computer that does a billion of them per second would be busy for 77 years. With elimination, it's about $`\frac{20^3}{3} \approx 2667`$ multiplications, and that's done before you blink.

The long formula is still good for something: it shows that a determinant is made only of sums and products of the entries. So it changes smoothly when the entries do, and if they're whole numbers, the determinant is a whole number, too.

## Columns, too

Rows and columns play the same role here: $`\det(A^T) = \det A`$. So all three rules hold for columns as well. And a matrix with two equal rows or two equal columns has the determinant 0. Swap the two: the sign has to change, but the matrix is still the same. Only 0 is its own opposite.

> [!PITFALL]
> "Replace row 2 with 3 times row 2 less row 1" isn't the harmless move. It also multiplies row 2 by 3, so the determinant gets 3 times as large.

> [!TIP]
> With 4 rows or more, `det([[1, 2, 1, 0], [2, 5, 3, 1], [0, 1, 3, 2], [1, 2, 3, 4]])` ([try it](/math#det%28%5B%5B1%2C%202%2C%201%2C%200%5D%2C%20%5B2%2C%205%2C%203%2C%201%5D%2C%20%5B0%2C%201%2C%203%2C%202%5D%2C%20%5B1%2C%202%2C%203%2C%204%5D%5D%29)) shows the way down to the triangle.

## Practice

$`\det A = 5`$. What's the determinant after this move?

1. Swap two rows of $`A`$.
2. Multiply one row by 3.
3. Add 7 times row 1 to row 2.
4. Turn the rows into columns.

Work it out.

5. $`\det \begin{bmatrix}3 & 8 & 9 \\ 0 & 2 & 7 \\ 0 & 0 & 5\end{bmatrix}`$
6. $`\det \begin{bmatrix}0 & 0 & 2 \\ 0 & 3 & 0 \\ 4 & 0 & 0\end{bmatrix}`$
7. $`\det \begin{bmatrix}1 & 1 & 1 \\ 1 & 2 & 3 \\ 1 & 3 & 6\end{bmatrix}`$
8. $`\det \begin{bmatrix}1 & 0 & 0 & 2 \\ 0 & 1 & 0 & 0 \\ 0 & 0 & 1 & 0 \\ 3 & 0 & 0 & 1\end{bmatrix}`$
9. $`\det \begin{bmatrix}1 & 2 & 3 \\ 4 & 5 & 6 \\ 1 & 2 & 3\end{bmatrix}`$

:::solution Answers
1. $`-5`$
2. $`15`$
3. $`5`$
4. $`5`$
5. $`30`$
6. $`-24`$. One swap makes it a triangle.
7. $`1`$
8. $`-5`$. Subtract 3 times row 1 from row 4, and the last number is $`1 - 6 = -5`$.
9. $`0`$. Two rows are the same.
:::

## Self-check

> [!CHECK]
> - Which row move doesn't change a determinant, and why?
> - How do you get the determinant from a triangle?
> - Why is a determinant 0 if two rows are the same?

## Checkpoint

A linear machine never moves the origin. But a car in a game has to drive away from it. The trick is one more dimension: [LA27](/tracks/linear-algebra/la27-slide-with-a-matrix).
