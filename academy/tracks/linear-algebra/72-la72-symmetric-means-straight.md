---
title: "LA72: Symmetric means straight"
group: "Unit 5: Eigenvalues"
summary: A symmetric matrix always has enough directions, and they meet at right angles.
---
## What you'll learn

- why symmetric matrices are the nicest of all
- how to write one as $`QDQ^T`$
- how to take one apart into shadows

## No bad surprises

A matrix is **symmetric** if the mirror image across its diagonal is the same: $`S^T = S`$. You've met many of them: $`A^T A`$ in least squares, the distances between towns, who is friends with whom.

For a symmetric matrix, nothing can go wrong:

> **All its eigenvalues are real, there are always enough eigenvectors, and they can be chosen perpendicular to each other.**

This is the **spectral theorem**. In the plane, you can check the first part yourself. For $`\begin{bmatrix}a & b \\ b & d\end{bmatrix}`$, the number under the root of the quadratic formula is

```math
(a + d)^2 - 4(ad - b^2) = (a - d)^2 + 4b^2
```

That's a sum of squares, so it's never negative.

## Why right angles?

Take two eigenvectors with $`S\vec{u} = \lambda\vec{u}`$ and $`S\vec{v} = \mu\vec{v}`$. A symmetric matrix may change sides in a dot product: $`(S\vec{u}) \cdot \vec{v} = \vec{u} \cdot (S\vec{v})`$. So

```math
\lambda (\vec{u} \cdot \vec{v}) = \mu (\vec{u} \cdot \vec{v})
```

If $`\lambda`$ and $`\mu`$ are different, this is only possible if $`\vec{u} \cdot \vec{v} = 0`$. That's the whole proof.

## An example

$`S = \begin{bmatrix}6 & 2 \\ 2 & 3\end{bmatrix}`$ has the trace 9 and the determinant 14, so the eigenvalues are 7 and 2. The directions are $`(2, 1)`$ and $`(1, -2)`$, and $`2 - 2 = 0`$.

A symmetric machine takes the unit circle and pulls it into an ellipse along its own directions, without any turning:

```graph
alt: The unit circle and the ellipse that a symmetric matrix makes of it, with sliders for the three numbers of the matrix. A point P can be moved, with its arrow before and after.
title: A circle, pulled straight
size: equal
x: -8..8
y: -5..5
xstep: 1
ystep: 1
slider a = 6 (-3..6 step 1)
slider b = 2 (-3..3 step 1)
slider d = 3 (-3..6 step 1)
dashed curve (cos(t), sin(t)) for t in 0..2pi
curve (a*cos(t) + b*sin(t), b*cos(t) + d*sin(t)) for t in 0..2pi
```

## Two ways to write it

Make the eigenvectors 1 long and put them into $`Q`$. Then $`Q`$ keeps lengths, and its inverse is just its transpose ([LA52](/tracks/linear-algebra/la52-machines-that-keep-lengths)):

```math
S = QDQ^T
```

Read from right to left: turn, stretch along the axes, turn back.

Or write it as a sum. $`\vec{u}`$ and $`\vec{v}`$ are the unit vectors, and $`\vec{u}\vec{u}^T`$ is the shadow machine from [LA57](/tracks/linear-algebra/la57-the-shadow-machine):

```math
S = 7 \, \vec{u}\vec{u}^T + 2 \, \vec{v}\vec{v}^T
```

With numbers:

```math
\begin{bmatrix}6 & 2 \\ 2 & 3\end{bmatrix} = \frac{7}{5} \begin{bmatrix}4 & 2 \\ 2 & 1\end{bmatrix} + \frac{2}{5} \begin{bmatrix}1 & -2 \\ -2 & 4\end{bmatrix}
```

A symmetric machine splits a vector into its shadows, stretches each one, and adds them up again.

> [!NOTE]
> When a steel beam is under load, there's a symmetric 3 × 3 matrix at each point, the stress. Its eigenvectors are the directions of pure pulling and pushing, and the largest eigenvalue says whether the beam holds. The shape of a thigh bone follows these directions, too.

> [!PITFALL]
> If an eigenvalue comes twice, there's a whole plane of eigenvectors for it, and two of them don't have to be perpendicular. But you can choose two that are. Straighten them as in [LA51](/tracks/linear-algebra/la51-straighten-them-up).

> [!TIP]
> `spectral([[6, 2], [2, 3]])` ([try it](/math#spectral%28%5B%5B6%2C%202%5D%2C%20%5B2%2C%203%5D%5D%29)) gives $`Q`$ and $`D`$.

## Practice

$`S = \begin{bmatrix}3 & 2 \\ 2 & 0\end{bmatrix}`$ stretches $`(2, 1)`$.

1. What's the eigenvalue of $`(2, 1)`$?
2. Which direction is the other eigenvector? Don't calculate much.
3. What's its eigenvalue?

And in general:

4. Can $`\begin{bmatrix}5 & 7 \\ 7 & 1\end{bmatrix}`$ have complex eigenvalues?
5. Is $`A^T A`$ always symmetric?
6. $`\vec{u}`$ and $`\vec{v}`$ are eigenvectors of a symmetric matrix, for 3 and 8. What's $`\vec{u} \cdot \vec{v}`$?
7. A symmetric matrix stretches $`(1, 1)`$ by 6 and $`(1, -1)`$ by 2. What's the matrix?
8. In space, $`(1, 1, 0)`$ and $`(0, 0, 1)`$ are eigenvectors of a symmetric matrix with three different eigenvalues. What's a third one?
9. What does $`QDQ^T`$ become if every eigenvalue is 1?

:::solution Answers
1. $`4`$, because it goes to $`(8, 4)`$.
2. $`(1, -2)`$ or any multiple of it. It's perpendicular to $`(2, 1)`$.
3. $`-1`$. The trace is 3.
4. No. It's symmetric.
5. Yes. $`(A^T A)^T = A^T A`$.
6. $`0`$
7. $`\begin{bmatrix}4 & 2 \\ 2 & 4\end{bmatrix}`$
8. $`(1, -1, 0)`$ or any multiple of it.
9. The identity, because $`QQ^T = I`$.
:::

## Self-check

> [!CHECK]
> - Why can't a symmetric 2 × 2 matrix have complex eigenvalues?
> - Why are the directions perpendicular?
> - What do the three factors of $`QDQ^T`$ do?

## Checkpoint

Symmetric matrices have a second job. They describe valleys, peaks and mountain passes: [LA73](/tracks/linear-algebra/la73-bowls-and-saddles).
