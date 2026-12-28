---
title: "LA52: Machines that keep lengths"
group: "Unit 4: Lengths and right angles"
summary: Turns and mirrors never stretch anything, and to undo them, you just swap rows and columns.
---
## What you'll learn

- how you recognize a machine that keeps all lengths
- why its inverse costs nothing
- why such machines never make errors larger

## Rigid motions

Pick up a book, turn it, look at it in a mirror. Its size doesn't change, and neither do its angles. Which matrices do that?

Look at the columns. They're the places where the unit vectors land ([LA18](/tracks/linear-algebra/la18-where-the-arrows-land)). The unit vectors have the length 1 and are perpendicular, so their images must be, too. Such a matrix has **orthonormal columns**, and it's usually called $`Q`$.

```math
Q = \frac{1}{5} \begin{bmatrix}3 & -4 \\ 4 & 3\end{bmatrix}
```

The first column has the length $`\frac{1}{5} \sqrt{9 + 16} = 1`$, and so does the second one. Their dot product is $`\frac{-12 + 12}{25} = 0`$. It's a turn.

## One short test

The entries of $`Q^T Q`$ are the dot products of the columns ([LA21](/tracks/linear-algebra/la21-rows-become-columns)). For orthonormal columns, they're 1 on the diagonal and 0 elsewhere:

```math
Q^T Q = I
```

A square matrix like that is called **orthogonal**. And you see something wonderful: $`Q^T`$ undoes $`Q`$. So **the inverse is the transpose**. No elimination, no division. You just swap rows and columns:

```math
\frac{1}{5} \begin{bmatrix}3 & 4 \\ -4 & 3\end{bmatrix} \cdot \frac{1}{5} \begin{bmatrix}3 & -4 \\ 4 & 3\end{bmatrix} = \begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}
```

## Lengths and angles stay

Why does it keep **every** length, and not only those of the unit vectors? Bring $`Q`$ to the other side of the dot product:

```math
(Q\vec{x}) \cdot (Q\vec{y}) = \vec{x} \cdot (Q^T Q\vec{y}) = \vec{x} \cdot \vec{y}
```

All dot products stay the same. Lengths and angles are made from dot products, so they stay, too.

## Turn or mirror

Volumes don't change either, so the determinant can only be 1 or $`-1`$. With 1, it's a turn. With $`-1`$, there's a mirror in it. In space, too:

```math
\frac{1}{3} \begin{bmatrix}2 & -1 & 2 \\ 2 & 2 & -1 \\ -1 & 2 & 2\end{bmatrix}
```

Each column has the length $`\frac{1}{3} \sqrt{4 + 4 + 1} = 1`$, and the dot product of any two is 0. The determinant is 1, so this is a turn around some axis. Your phone keeps such a matrix, and updates it many times a second, to know how you're holding it.

If you do two such motions in a row, the result keeps lengths, too: $`(PQ)^T PQ = Q^T P^T P Q = Q^T Q = I`$.

## Safe for computers

Every measurement and every rounded number has a small error. Most matrices make some errors larger. If you use one a million times, the error can be larger than the result. An orthogonal matrix turns the error around, but it never stretches it. That's why good programs build on them wherever they can.

> [!PITFALL]
> The columns need the length 1. $`\begin{bmatrix}1 & -1 \\ 1 & 1\end{bmatrix}`$ has perpendicular columns, but it makes everything $`\sqrt{2}`$ times as long. The name is a bit unlucky: an "orthogonal matrix" has **orthonormal** columns.

> [!TIP]
> To test a matrix, let the math tools multiply: `transpose([[3/5, -4/5], [4/5, 3/5]])*[[3/5, -4/5], [4/5, 3/5]]` ([try it](/math#transpose%28%5B%5B3%2F5%2C%20-4%2F5%5D%2C%20%5B4%2F5%2C%203%2F5%5D%5D%29%2A%5B%5B3%2F5%2C%20-4%2F5%5D%2C%20%5B4%2F5%2C%203%2F5%5D%5D))

## Practice

Does it keep all lengths?

1. $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}`$
3. $`\begin{bmatrix}2 & 0 \\ 0 & \frac{1}{2}\end{bmatrix}`$

Now some work.

4. What's the inverse of $`\frac{1}{13} \begin{bmatrix}5 & -12 \\ 12 & 5\end{bmatrix}`$? Write it with $`\frac{1}{13}`$ in front.
5. The columns of $`\begin{bmatrix}0.6 & a \\ 0.8 & 0.6\end{bmatrix}`$ are orthonormal. What's $`a`$?
6. $`Q`$ keeps lengths, and $`\vec{x} = (2, -1, 2)`$. How long is $`Q\vec{x}`$?
7. $`Q`$ keeps lengths, $`\vec{x} \cdot \vec{y} = 7`$. What's $`(Q\vec{x}) \cdot (Q\vec{y})`$?
8. What's the determinant of $`\frac{1}{5} \begin{bmatrix}3 & 4 \\ 4 & -3\end{bmatrix}`$?
9. How many times as long does $`\begin{bmatrix}1 & -1 \\ 1 & 1\end{bmatrix}`$ make a vector if you use it twice?

:::solution Answers
1. Yes. It's the mirror in the diagonal.
2. No. It's a shear, and $`(0, 1)`$ gets the length $`\sqrt{2}`$.
3. No. It keeps areas, but not lengths.
4. $`\frac{1}{13} \begin{bmatrix}5 & 12 \\ -12 & 5\end{bmatrix}`$
5. $`-0.8`$
6. $`3`$
7. $`7`$
8. $`-1`$. It's a mirror.
9. $`2`$, because $`\sqrt{2} \cdot \sqrt{2} = 2`$.
:::

## Self-check

> [!CHECK]
> - What do the columns of such a matrix look like?
> - Why is the transpose the inverse?
> - What does the sign of the determinant tell you?

## Checkpoint

You can straighten the columns of any matrix. Write down how you did it, and you've taken it apart in a new way: [LA53](/tracks/linear-algebra/la53-straight-times-triangle).
