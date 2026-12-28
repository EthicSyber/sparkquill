---
title: "LA77: Turn, stretch, turn"
group: "Unit 5: Eigenvalues"
summary: Every matrix, no matter which one, is a turn, a stretch along the axes, and another turn.
---
## What you'll learn

- what the singular values of a matrix are
- how to split any matrix into three simple ones
- how this finishes the picture of the four rooms

## Circles become ellipses

A shear has only one direction of its own. A matrix with 1000 rows and 3 columns has none, because what goes in and what comes out live in different spaces. But look at what a machine does with the unit circle: **it always becomes an ellipse.**

```math
A = \begin{bmatrix}3 & 0 \\ 4 & 5\end{bmatrix}
```

```graph
alt: The unit circle and the ellipse that the matrix makes of it. Two perpendicular unit arrows go to the long and the short axis of the ellipse.
title: Two perpendicular arrows stay perpendicular
size: equal
x: -8..8
y: -7..7
xstep: 2
ystep: 2
dashed curve (cos(t), sin(t)) for t in 0..2pi
curve (3*cos(t), 4*cos(t) + 5*sin(t)) for t in 0..2pi
vector (0, 0) (1/sqrt(2), 1/sqrt(2))
vector (0, 0) (1/sqrt(2), -1/sqrt(2))
vector (0, 0) (3/sqrt(2), 9/sqrt(2)) "long"
vector (0, 0) (3/sqrt(2), -1/sqrt(2)) "short"
```

An ellipse has two axes, and they're perpendicular. Where do they come from? From two arrows of the circle that are perpendicular, too. So there are always perpendicular directions that **stay perpendicular**:

```math
A\vec{v}_1 = \sigma_1 \vec{u}_1, \quad A\vec{v}_2 = \sigma_2 \vec{u}_2
```

$`\vec{v}_1`$ and $`\vec{v}_2`$ are unit vectors on the way in, and $`\vec{u}_1`$ and $`\vec{u}_2`$ are unit vectors on the way out. The numbers $`\sigma_1`$ and $`\sigma_2`$ ("sigma") are the **singular values**. They're the half axes of the ellipse, and never negative.

## How to find them

How long is $`A\vec{x}`$? The square of its length is $`\vec{x}^T A^T A \vec{x}`$, a quadratic form with the symmetric matrix $`A^T A`$. So its eigenvectors are the directions you need, and $`\sigma^2`$ is the eigenvalue:

```math
A^T A = \begin{bmatrix}25 & 20 \\ 20 & 25\end{bmatrix}
```

It has the eigenvalue 45 for $`(1, 1)`$ and 5 for $`(1, -1)`$. So

```math
\sigma_1 = \sqrt{45} \approx 6.71, \quad \sigma_2 = \sqrt{5} \approx 2.24
```

Now use $`A`$ on these directions: $`(1, 1)`$ goes to $`(3, 9)`$, and $`(1, -1)`$ goes to $`(3, -1)`$. The dot product is $`9 - 9 = 0`$. They're really perpendicular.

## The three factors

Write the $`\vec{v}`$ into $`V`$, the $`\vec{u}`$ into $`U`$, and the singular values on the diagonal of $`S`$. Then $`AV = US`$, and because $`V^T V = I`$:

```math
A = USV^T
```

This is the **singular value decomposition**, or SVD. From right to left: turn, stretch along the axes, turn again. (One of the turns can also be a mirror.) It works for **every** matrix, for tall ones, flat ones and ones that lose directions. Many people call it the most beautiful theorem of linear algebra.

## The four rooms, finished

In [LA38](/tracks/linear-algebra/la38-four-rooms), you saw the four rooms of a matrix. The SVD gives each one a basis with right angles:

- The number of singular values above 0 is the **rank** $`r`$.
- The first $`r`$ columns of $`V`$ span the row space, and the others the nullspace.
- The first $`r`$ columns of $`U`$ span the column space, and the others the room that nothing reaches.

And between the row space and the column space, the machine does nothing but stretch.

> [!NOTE]
> The largest singular value divided by the smallest one is the **condition number**. It says how much an error in the numbers can grow when you solve a system. If it's a million, you lose about six digits.

> [!PITFALL]
> Singular values aren't the sizes of the eigenvalues. The shear $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}`$ has only the eigenvalue 1, but its singular values are about 1.62 and 0.62. Only for symmetric matrices, it's the same up to the sign.

> [!TIP]
> `svd([[3, 0], [4, 5]])` ([try it](/math#svd%28%5B%5B3%2C%200%5D%2C%20%5B4%2C%205%5D%5D%29)) gives $`U`$, $`S`$ and $`V`$.

## Practice

Work with $`B = \begin{bmatrix}2 & 2 \\ -1 & 1\end{bmatrix}`$.

1. What's $`B^T B`$?
2. What's its larger eigenvalue?
3. What's the largest singular value of $`B`$?
4. And the other one?
5. What does $`B`$ make of $`(1, 1)`$, the first direction?

And in general:

6. What's the smaller singular value of $`\begin{bmatrix}3 & 0 \\ 0 & -2\end{bmatrix}`$?
7. A matrix has 3 rows, 5 columns and the rank 2. How many singular values above 0 does it have?
8. What are all the singular values of a turn?
9. The singular values are 100 and 0.5. What's the condition number?

:::solution Answers
1. $`\begin{bmatrix}5 & 3 \\ 3 & 5\end{bmatrix}`$
2. $`8`$. The other one is 2.
3. $`2\sqrt{2}`$, because $`\sqrt{8} = 2\sqrt{2}`$.
4. $`\sqrt{2}`$
5. $`(4, 0)`$
6. $`2`$. Singular values are never negative.
7. $`2`$
8. $`1`$. The circle stays a circle.
9. $`200`$
:::

## Self-check

> [!CHECK]
> - What does a matrix make of a circle?
> - Where do the singular values come from?
> - Why does the SVD work for every matrix?

## Checkpoint

The singular values are sorted by importance. What if you keep only the first few? [LA78](/tracks/linear-algebra/la78-the-best-small-picture)
