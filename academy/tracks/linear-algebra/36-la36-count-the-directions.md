---
title: "LA36: Count the directions"
group: "Unit 3: Spaces and bases"
summary: All bases of a space have the same size, and this number is its dimension.
---
## What you'll learn

- why all bases of a space are equally large
- what a dimension is
- how to count it for spaces that nobody can draw

## Can one basis be larger?

$`(1, 0)`$ and $`(0, 1)`$ are a basis of the plane, with 2 vectors. Could somebody else find a basis with 3? No. In [LA9](/tracks/linear-algebra/la09-only-zeros), you saw why: write the 3 vectors as columns, and there are only 2 rows for the leading numbers. One column stays without one, so the vectors depend on each other.

The same argument works in every space. If one basis has $`n`$ vectors, write any larger list with the weights in this basis. Each column has only $`n`$ places, so there are too many columns, and the list is dependent.

> **All bases of a space have the same number of vectors. This number is the dimension of the space.**

So "a line has one dimension, a plane has two" isn't just a way to speak any more. It's something that you can count.

## A shortcut

In a space with the dimension $`n`$:

- more than $`n`$ vectors are always dependent
- fewer than $`n`$ vectors never reach everything
- with exactly $`n`$ vectors, it's enough to check **one** of the two demands. If they're independent, they span the space, and the other way around.

*Are* $`(1, 2, 3)`$, $`(0, 1, 4)`$ *and* $`(0, 0, 5)`$ *a basis of space?* There are three of them, and they form a triangle with no 0 on the diagonal. So they're independent, and that's enough.

## Spaces that nobody can draw

A vector is anything that you can add and stretch, and so is a matrix.

*All 2 × 2 matrices.* You need four numbers for one of them, so four building blocks:

```math
\begin{bmatrix}1 & 0 \\ 0 & 0\end{bmatrix}, \quad \begin{bmatrix}0 & 1 \\ 0 & 0\end{bmatrix}, \quad \begin{bmatrix}0 & 0 \\ 1 & 0\end{bmatrix}, \quad \begin{bmatrix}0 & 0 \\ 0 & 1\end{bmatrix}
```

The dimension is 4.

*The symmetric ones among them.* The two numbers beside the diagonal are the same, so there are only three free choices:

```math
\begin{bmatrix}a & b \\ b & c\end{bmatrix} = a \begin{bmatrix}1 & 0 \\ 0 & 0\end{bmatrix} + b \begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix} + c \begin{bmatrix}0 & 0 \\ 0 & 1\end{bmatrix}
```

The dimension is 3.

> **The dimension is the number of free choices.**

## What you see

Your eye has three kinds of cells for colors. Light is a mix of endlessly many wavelengths, but your eye turns it into three numbers. That's why a screen needs only red, green and blue dots: colors, as people see them, have the dimension 3. For a dog it's 2, and for many birds 4. A television made for people would look wrong to a pigeon.

> [!NOTE]
> The space that holds only the zero vector has the dimension 0. Its basis is an empty list, because there's nothing to choose.

> [!PITFALL]
> Don't mix up the dimension of a subspace with the number of components. The plane $`x + y + z = 0`$ consists of vectors with 3 components, but its dimension is 2.

## Practice

What's the dimension?

1. $`\mathbb{R}^7`$
2. The line $`y = 5x`$ in the plane
3. All $`(x, y, z)`$ with $`x + y + z = 0`$
4. All matrices with 2 rows and 3 columns
5. All symmetric matrices with 3 rows and 3 columns
6. The span of $`(1, 1, 1)`$, $`(2, 2, 2)`$ and $`(0, 1, 5)`$
7. All matrices $`\begin{bmatrix}a & b \\ c & d\end{bmatrix}`$ with $`a + d = 0`$

Yes or no?

8. Can 4 vectors span $`\mathbb{R}^5`$?
9. You have 5 independent vectors in $`\mathbb{R}^5`$. Do they span it for sure?

:::solution Answers
1. $`7`$
2. $`1`$
3. $`2`$
4. $`6`$
5. $`6`$: three on the diagonal, and three above it.
6. $`2`$
7. $`3`$. As soon as you know $`a`$, you know $`d`$.
8. No
9. Yes
:::

## Self-check

> [!CHECK]
> - Why can't one basis of a space be larger than another one?
> - If you have exactly n vectors, what do you still have to check?
> - Why is the dimension of the symmetric 2 × 2 matrices 3?

## Checkpoint

Some directions get lost in a machine, and the others come out. Count them, and nothing is missing: [LA37](/tracks/linear-algebra/la37-nothing-disappears).
