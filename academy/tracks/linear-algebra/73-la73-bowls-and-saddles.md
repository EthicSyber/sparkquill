---
title: "LA73: Bowls and saddles"
group: "Unit 5: Eigenvalues"
summary: Eigenvalues tell you whether a surface is a valley, a peak or a mountain pass.
---
## What you'll learn

- how squares and mixed terms hide a symmetric matrix
- how to tell a valley from a pass
- how to find the axes of a tilted ellipse

## A matrix in disguise

Look at this expression:

```math
q = 5x^2 + 4xy + 2y^2
```

Every term has the degree 2. This is a **quadratic form**. Is it ever negative? The mixed term $`4xy`$ makes it hard to see. But there's a matrix in it:

```math
q = \begin{bmatrix}x & y\end{bmatrix} \begin{bmatrix}5 & 2 \\ 2 & 2\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix}
```

The numbers of the squares go on the diagonal, and the number of the mixed term is split into two halves. In short: $`q = \vec{x}^T S \vec{x}`$.

The matrix is symmetric. So it has perpendicular directions, here $`(2, 1)`$ with 6 and $`(1, -2)`$ with 1. If you measure with $`u`$ and $`v`$ along these directions, in unit steps, the mixed term is gone:

```math
q = 6u^2 + v^2
```

Now you see it: it's never negative, and it's 0 only at the origin.

## The signs decide

Think of $`q`$ as a height over the plane.

| Eigenvalues | The surface | Name |
|---|---|---|
| all positive | a bowl | positive definite |
| all negative | a dome | negative definite |
| both signs | a saddle, like a mountain pass | indefinite |
| some are 0, the others positive | a valley with a flat floor | positive semidefinite |

For a 2 × 2 matrix, the determinant is a quick test, because it's the product of the eigenvalues. If it's negative, the signs are different, and it's a saddle. If it's positive, look at the top left number: positive means bowl, negative means dome.

## A tilted ellipse

All the points with $`5x^2 + 4xy + 2y^2 = 6`$ make an ellipse. In the new directions, that's $`6u^2 + v^2 = 6`$. So along $`(2, 1)`$, it reaches 1 far, and along $`(1, -2)`$, it reaches $`\sqrt{6}`$. **The large eigenvalue belongs to the short axis**, because it's steep there.

```graph
alt: A tilted ellipse through the points with 5x squared + 4xy + 2y squared = 6, with its short axis along (2, 1) and its long axis along (1, -2).
title: The axes are the eigenvectors
size: equal
x: -4..4
y: -3..3
xstep: 1
ystep: 1
slider c = 6 (1..12 step 1)
curve (sqrt(c/6)*cos(t)*2/sqrt(5) + sqrt(c)*sin(t)/sqrt(5), sqrt(c/6)*cos(t)/sqrt(5) - 2*sqrt(c)*sin(t)/sqrt(5)) for t in 0..2pi
vector (0, 0) (2*sqrt(c/30), sqrt(c/30)) "short"
vector (0, 0) (sqrt(c/5), -2*sqrt(c/5)) "long"
```

## Where is it needed?

Close to a flat place, every smooth surface looks like a quadratic form. If you're looking for the lowest cost or the smallest error, you find a place where all slopes are 0. Is it really a minimum? Write the second derivatives into a matrix, and look at the signs of its eigenvalues.

When a neural network learns, it walks downhill on a surface with millions of directions. Nearly all the flat places that it meets are saddles, and not valleys. For a valley, millions of eigenvalues would all have to be positive.

And for a unit vector, $`q`$ is never larger than the largest eigenvalue and never smaller than the smallest one. Remember that for [LA79](/tracks/linear-algebra/la79-the-widest-direction).

> [!NOTE]
> $`A^T A`$ is never a saddle, because $`\vec{x}^T A^T A \vec{x} = |A\vec{x}|^2`$, and that's never negative. So the squares of the gaps in least squares always make a bowl, and there's a best answer.

> [!PITFALL]
> Positive numbers in the matrix aren't enough. $`x^2 + 4xy + y^2`$ has only positive numbers, but at $`(1, -1)`$, it's $`-2`$.

> [!TIP]
> `quadform(5x^2 + 4x*y + 2y^2)` ([try it](/math#quadform%285x%5E2%20%2B%204x%2Ay%20%2B%202y%5E2%29)) writes down the matrix and says what the surface looks like.

## Practice

Take $`q = x^2 + 6xy + 2y^2`$.

1. What's its matrix?
2. What's the determinant?
3. Is it a bowl, a dome or a saddle?

Take $`q = 2x^2 + 2xy + 2y^2`$.

4. What's the larger eigenvalue?
5. What's the smaller one?
6. How long is the longer half axis of the ellipse with $`q = 1`$?

And a few more:

7. What's the largest value of $`5x^2 + 4xy + 2y^2`$ on the unit circle?
8. For which positive $`k`$ is $`x^2 + kxy + 4y^2`$ a valley with a flat floor?
9. The eigenvalues of the second derivatives are $`-3`$ and $`-1`$. Is the flat place a minimum or a maximum?

:::solution Answers
1. $`\begin{bmatrix}1 & 3 \\ 3 & 2\end{bmatrix}`$
2. $`-7`$
3. A saddle, because the determinant is negative.
4. $`3`$. The matrix is $`\begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}`$.
5. $`1`$
6. $`1`$, because along this axis, $`1 \cdot v^2 = 1`$.
7. $`6`$, the largest eigenvalue.
8. $`4`$. Then it's $`(x + 2y)^2`$.
9. A maximum. It goes down in all directions.
:::

## Self-check

> [!CHECK]
> - Where does the number of the mixed term go in the matrix?
> - How do you recognize a saddle from the determinant?
> - Why does the largest eigenvalue belong to the shortest axis?

## Checkpoint

Until now, everything happened in steps. But the world flows. What do eigenvalues say about motion without steps? [LA74](/tracks/linear-algebra/la74-motion-in-its-own-directions)
