---
title: "LA65: One equation for all"
group: "Unit 5: Eigenvalues"
summary: A determinant turns the search for directions into an equation with one unknown.
---
## What you'll learn

- how to find all eigenvalues of a matrix
- how to find the directions that belong to them
- two quick tests: the trace and the determinant

## Two unknowns, one trick

$`A\vec{v} = \lambda\vec{v}`$ has two unknown things, the number and the direction. Bring everything to one side:

```math
(A - \lambda I)\vec{v} = \vec{0}
```

So the machine $`A - \lambda I`$ loses a direction. And you know exactly when that happens: when its determinant is 0 ([LA25](/tracks/linear-algebra/la25-how-much-bigger)).

```math
\det(A - \lambda I) = 0
```

The direction is gone, and only $`\lambda`$ is left. This is the **characteristic equation**.

## An example

For $`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$, take $`\lambda`$ away on the diagonal:

```math
\det \begin{bmatrix}4 - \lambda & 1 \\ 2 & 3 - \lambda\end{bmatrix} = (4 - \lambda)(3 - \lambda) - 2 = \lambda^2 - 7\lambda + 10
```

That's $`(\lambda - 2)(\lambda - 5)`$, so the eigenvalues are 2 and 5. Now the directions. For $`\lambda = 5`$:

```math
\begin{bmatrix}4 - 5 & 1 \\ 2 & 3 - 5\end{bmatrix} = \begin{bmatrix}-1 & 1 \\ 2 & -2\end{bmatrix}
```

What does it send to zero? $`-x + y = 0`$, so $`(1, 1)`$. And for $`\lambda = 2`$, you get $`2x + y = 0`$, so $`(1, -2)`$.

If both rows say the same, everything is fine. If they don't, you've made a mistake, because the matrix **has to** lose a direction.

## Two quick tests

Look at the numbers in $`\lambda^2 - 7\lambda + 10`$. 7 is the sum of the diagonal, the trace, and 10 is the determinant. That's always so:

> **The eigenvalues add up to the trace, and their product is the determinant.**

For a 2 × 2 matrix, you can often see them without any work. Which two numbers have the sum 7 and the product 10?

```graph
alt: The parabola y = (a - x)(d - x) - b with sliders for the two numbers on the diagonal and for the product of the other two. Its zeros are the eigenvalues.
title: The zeros are the eigenvalues
x: -3..9
y: -6..14
xstep: 1
ystep: 2
slider a = 4 (0..6 step 1)
slider d = 3 (0..6 step 1)
slider b = 2 (-4..6 step 1)
y = (a - x)*(d - x) - b
show "trace" = a + d
show "determinant" = a*d - b
```

Here $`b`$ is the product of the two numbers beside the diagonal. Make it negative, and at some point the parabola doesn't touch the axis any more. Then no direction is left. You'll meet these machines in [LA71](/tracks/linear-algebra/la71-when-everything-turns).

## Larger matrices

A matrix with 3 rows gives an equation of degree 3, so there are at most three eigenvalues. For a matrix with $`n`$ rows, there are at most $`n`$.

For a triangle, you don't need to calculate at all. The determinant of $`A - \lambda I`$ is the product of its diagonal, so **the eigenvalues stand on the diagonal**.

> [!NOTE]
> For five rows or more, there's no formula for the zeros, and nobody will ever find one. That was proved 200 years ago. So a computer doesn't solve the characteristic equation. It gets closer to the eigenvalues step by step, and you'll see how in [LA76](/tracks/linear-algebra/la76-just-keep-multiplying).

> [!PITFALL]
> Don't simplify the matrix with row moves first. Row moves keep the solutions of a system, but they change the eigenvalues.

> [!TIP]
> `charpoly([[4, 1], [2, 3]])` ([try it](/math#charpoly%28%5B%5B4%2C%201%5D%2C%20%5B2%2C%203%5D%5D%29)) writes down the polynomial, and `eigen([[4, 1], [2, 3]])` ([try it](/math#eigen%28%5B%5B4%2C%201%5D%2C%20%5B2%2C%203%5D%5D%29)) shows every step.

## Practice

Work with $`A = \begin{bmatrix}1 & 2 \\ 3 & 2\end{bmatrix}`$.

1. What's $`\det(A - \lambda I)`$?
2. What's the larger eigenvalue?
3. What's the smaller one?
4. What's an eigenvector for the larger one?
5. And for the smaller one?

And without much work:

6. The trace is 9 and the determinant is 20. What's the larger eigenvalue?
7. One eigenvalue of $`\begin{bmatrix}6 & 2 \\ 2 & 3\end{bmatrix}`$ is 7. What's the other one?
8. What's the largest eigenvalue of $`\begin{bmatrix}2 & 7 & 1 \\ 0 & 3 & 5 \\ 0 & 0 & 8\end{bmatrix}`$?
9. The determinant of a matrix is 0. Which number is one of its eigenvalues for sure?

:::solution Answers
1. $`\lambda^2 - 3\lambda - 4`$
2. $`4`$
3. $`-1`$
4. $`(2, 3)`$ or any multiple of it, because $`-3x + 2y = 0`$.
5. $`(1, -1)`$ or any multiple of it, because $`x + y = 0`$.
6. $`5`$. The other one is 4.
7. $`2`$, because the trace is 9.
8. $`8`$. It's a triangle.
9. $`0`$. The product of the eigenvalues is 0.
:::

## Self-check

> [!CHECK]
> - Why does the determinant of $`A - \lambda I`$ have to be 0?
> - How do you find the direction if you know the eigenvalue?
> - What do the trace and the determinant say about the eigenvalues?

## Checkpoint

Now you have the directions. What if you use them as a basis? In [LA66](/tracks/linear-algebra/la66-a-machine-that-only-stretches), the whole machine falls apart into simple stretches.
