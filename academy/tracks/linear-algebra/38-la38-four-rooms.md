---
title: "LA38: Four rooms"
group: "Unit 3: Spaces and bases"
summary: Each matrix has four rooms: two at the entrance and two at the exit, and each pair stands at a right angle.
---
## What you'll learn

- what the row space is
- why rows and columns have the same rank
- how the four rooms of a matrix fit together

## The rows see something

Each row of a matrix takes a dot product with the input. A row that points in the same direction as the input answers loudly, and a row that's perpendicular to it says 0. So the rows are what the machine **looks at**. Their span is the **row space**.

Now think of a vector $`\vec{x}`$ in the nullspace. $`A\vec{x} = \vec{0}`$ means that its dot product with **every** row is 0. So it's perpendicular to all rows, and to all their mixes.

> **The nullspace is everything that's perpendicular to the row space. A machine loses exactly what none of its rows look at.**

Take the matrix from [LA34](/tracks/linear-algebra/la34-what-can-come-out):

```math
A = \begin{bmatrix}1 & 2 & 0 \\ 2 & 4 & 1 \\ 3 & 6 & 1\end{bmatrix}
```

Its nullspace is the line along $`(-2, 1, 0)`$. Check the rows: $`1 \cdot (-2) + 2 \cdot 1 = 0`$, then $`2 \cdot (-2) + 4 \cdot 1 = 0`$, and $`3 \cdot (-2) + 6 \cdot 1 = 0`$.

## A basis for the rows

Row moves only mix rows, and each move can be undone. So the row space **stays the same** while you eliminate. At the end, take the rows that aren't all zeros:

```math
\begin{bmatrix}1 & 2 & 0 \\ 0 & 0 & 1 \\ 0 & 0 & 0\end{bmatrix}
```

$`(1, 2, 0)`$ and $`(0, 0, 1)`$ are a basis of the row space. Here, you may take them from the table at the **end**. For the columns, it's the other way around.

## The same rank

Each leading 1 stands in one row and in one column. Count the rows that have one, or the columns that have one: it's the same number.

> **The row space and the column space have the same dimension, the rank.**

That's a surprise, if you think about it. A table with 1000 rows and 5 columns can have at most 5 independent rows, and no matter how you fill it in, there are as many independent rows as columns.

## The fourth room

At the exit, there's the column space. What's perpendicular to it? These are the vectors that have the dot product 0 with every **column**, so the nullspace of $`A^T`$. For the matrix above, it's the line along $`(1, 1, -1)`$:

```math
(1, 1, -1) \cdot (1, 2, 3) = 0, \quad (1, 1, -1) \cdot (0, 1, 1) = 0
```

You know this vector already. In [LA34](/tracks/linear-algebra/la34-what-can-come-out), the column space was the plane $`z = x + y`$, and $`x + y - z = 0`$ is the same equation. The numbers in front of the letters are the fourth room.

## All four

For a matrix with $`m`$ rows, $`n`$ columns and the rank $`r`$:

| Room | Where | Dimension |
|---|---|---|
| Row space | entrance, $`\mathbb{R}^n`$ | $`r`$ |
| Nullspace | entrance, $`\mathbb{R}^n`$ | $`n - r`$ |
| Column space | exit, $`\mathbb{R}^m`$ | $`r`$ |
| Nullspace of $`A^T`$ | exit, $`\mathbb{R}^m`$ | $`m - r`$ |

The machine takes the row space to the column space, and nothing gets lost on that way. The nullspace goes to zero. And the fourth room is what never comes out.

> [!NOTE]
> In a system, a vector from the fourth room is a test: if $`\vec{b}`$ isn't perpendicular to it, $`A\vec{x} = \vec{b}`$ has no solution. With $`(1, 1, -1)`$, you see at once that $`(1, 1, 5)`$ is out of reach.

> [!TIP]
> `rowspace([[1, 2, 0], [2, 4, 1], [3, 6, 1]])` ([try it](/math#rowspace%28%5B%5B1%2C%202%2C%200%5D%2C%20%5B2%2C%204%2C%201%5D%2C%20%5B3%2C%206%2C%201%5D%5D%29)) gives a basis for the rows, and `nullspace`, `colspace` and `transpose` give you the other rooms.

## Practice

A matrix has 5 rows, 8 columns and the rank 3. What's the dimension of ...

1. ... the row space?
2. ... the nullspace?
3. ... the nullspace of its transpose?

Now $`\begin{bmatrix}1 & 0 & 4 \\ 0 & 1 & 5\end{bmatrix}`$.

4. Which vector with a 1 at the end spans the nullspace?
5. What's its dot product with the first row?
6. What's the dimension of the fourth room?

And some thoughts.

7. The row space of a matrix is the line along $`(3, 1)`$. Which vector $`(1, k)`$ is in the nullspace?
8. A table has 200 rows and 6 columns. At most how many independent rows does it have?
9. Can a vector other than $`\vec{0}`$ be in the row space and in the nullspace?

:::solution Answers
1. $`3`$
2. $`5`$
3. $`2`$
4. $`(-4, -5, 1)`$
5. $`0`$
6. $`0`$. The rank is 2, and there are 2 rows.
7. $`-3`$, so the vector is $`(1, -3)`$.
8. $`6`$
9. No. It would be perpendicular to itself, and then its length is 0.
:::

## Self-check

> [!CHECK]
> - Why is the nullspace perpendicular to the rows?
> - Why are there as many independent rows as independent columns?
> - What are the dimensions of the four rooms?

## Checkpoint

You know now what a basis is, and that there are many. So take one that fits your problem: [LA39](/tracks/linear-algebra/la39-your-own-directions).
