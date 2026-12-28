---
title: "LA66: A machine that only stretches"
group: "Unit 5: Eigenvalues"
summary: Written in its own directions, a matrix has numbers only on the diagonal.
---
## What you'll learn

- how to split a matrix into $`PDP^{-1}`$
- what the three factors do
- when it works, and when it doesn't

## All at once

$`A = \begin{bmatrix}1 & 1 \\ -2 & 4\end{bmatrix}`$ stretches $`(1, 1)`$ by 2 and $`(1, 2)`$ by 3. Write both facts into one line, with the vectors as the columns of a matrix $`P`$:

```math
\begin{bmatrix}1 & 1 \\ -2 & 4\end{bmatrix} \begin{bmatrix}1 & 1 \\ 1 & 2\end{bmatrix} = \begin{bmatrix}2 & 3 \\ 2 & 6\end{bmatrix} = \begin{bmatrix}1 & 1 \\ 1 & 2\end{bmatrix} \begin{bmatrix}2 & 0 \\ 0 & 3\end{bmatrix}
```

In short, $`AP = PD`$. $`D`$ has the eigenvalues on its diagonal and zeros everywhere else. If $`P`$ has an inverse, multiply by it from the right:

```math
A = PDP^{-1}
```

You've **diagonalized** the matrix.

## Read it from right to left

1. $`P^{-1}`$ is the dictionary: it turns a vector into its coordinates along the eigenvectors.
2. $`D`$ stretches each coordinate on its own.
3. $`P`$ translates back.

That's what [LA41](/tracks/linear-algebra/la41-the-same-machine-in-other-words) was about: the same machine in other words. And these are the best words there are.

```graph
alt: The grid along the directions (1, 1) and (1, 2), a point P that can be moved, its two parts along these directions, and the parts after the machine, twice and three times as long.
title: Split, stretch, and put together
x: -1..11
y: -2..16
xstep: 1
ystep: 2
drag P = (2, 3) step 1
lattice (1, 1) (1, 2)
vector (0, 0) (P_x + P_y, -2*P_x + 4*P_y) "after"
vector (0, 0) P "before"
dashed segment (0, 0) (2*(2*P_x - P_y), 2*(2*P_x - P_y))
dashed segment (2*(2*P_x - P_y), 2*(2*P_x - P_y)) (P_x + P_y, -2*P_x + 4*P_y)
```

## When does it work?

You need a basis of eigenvectors, so with $`n`$ rows, you need $`n`$ independent ones. Here's good news:

> **Eigenvectors with different eigenvalues are always independent.**

Why? If $`\vec{v}`$ and $`\vec{w}`$ were on the same line, the machine would stretch both by the same number. For more vectors, it takes a few more lines, but the idea is the same.

So a matrix with $`n`$ different eigenvalues can always be diagonalized. If one comes twice, you have to look. $`\begin{bmatrix}4 & 0 \\ 0 & 4\end{bmatrix}`$ has the eigenvalue 4 twice, and every direction belongs to it. But the shear

```math
S = \begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}
```

has the eigenvalue 1 twice, and only one direction. One arrow is no basis for the plane, so there's no $`P`$. Such matrices are rare. Change any number a little, and the two eigenvalues are different.

> [!PITFALL]
> The order counts. The first number of $`D`$ belongs to the first column of $`P`$. You may swap the columns, but then swap the numbers, too.

> [!TIP]
> `diagonalize([[1, 1], [-2, 4]])` ([try it](/math#diagonalize%28%5B%5B1%2C%201%5D%2C%20%5B-2%2C%204%5D%5D%29)) gives $`P`$ and $`D`$, with the steps.

## Practice

$`P = \begin{bmatrix}1 & 1 \\ 1 & -1\end{bmatrix}`$ and $`D = \begin{bmatrix}5 & 0 \\ 0 & 3\end{bmatrix}`$.

1. By which number does $`PDP^{-1}`$ stretch $`(1, -1)`$?
2. What's $`P^{-1}`$?
3. What's $`PDP^{-1}`$?
4. What are the coordinates of $`(6, 2)`$ in the basis $`(1, 1)`$, $`(1, -1)`$?
5. What does the machine make of $`(6, 2)`$?

And in general:

6. A 3 × 3 matrix has the eigenvalues 1, 2 and 5. Can you diagonalize it?
7. Can you diagonalize $`\begin{bmatrix}3 & 1 \\ 0 & 3\end{bmatrix}`$?
8. A 2 × 2 matrix has only the eigenvalue 7, and you can diagonalize it. What's the matrix?
9. What's the determinant of $`PDP^{-1}`$ if $`D`$ has 2, 3 and 4 on its diagonal?

:::solution Answers
1. $`3`$, because it's the second column.
2. $`\begin{bmatrix}0.5 & 0.5 \\ 0.5 & -0.5\end{bmatrix}`$
3. $`\begin{bmatrix}4 & 1 \\ 1 & 4\end{bmatrix}`$
4. $`(4, 2)`$
5. $`(26, 14)`$, from $`20 \cdot (1, 1) + 6 \cdot (1, -1)`$.
6. Yes. They're all different.
7. No. It has only one direction, $`(1, 0)`$.
8. $`\begin{bmatrix}7 & 0 \\ 0 & 7\end{bmatrix}`$, because $`P \cdot 7I \cdot P^{-1} = 7I`$.
9. $`24`$
:::

## Self-check

> [!CHECK]
> - What do $`P^{-1}`$, $`D`$ and $`P`$ do, in this order?
> - Why can't two directions with different eigenvalues be the same?
> - What's missing in a shear?

## Checkpoint

Why go to all this trouble? Because of what happens when you use the machine again and again: [LA67](/tracks/linear-algebra/la67-a-thousand-steps-at-once).
