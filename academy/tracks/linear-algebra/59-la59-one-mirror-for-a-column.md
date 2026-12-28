---
title: "LA59: One mirror for a column"
group: "Unit 4: Lengths and right angles"
summary: A single mirror can clear a whole column, and it never makes an error larger.
---
## What you'll learn

- how to build a mirror from a direction
- how to choose a mirror that makes zeros
- why computers prefer this to straightening

## A mirror from one arrow

In space, the easiest way to describe a mirror is by the arrow that sticks straight out of it, $`\vec{v}`$. What happens to a vector? The part along $`\vec{v}`$ changes its direction, and the rest stays. So take away the shadow on $`\vec{v}`$ once, and you're on the mirror. Take it away twice, and you're behind it:

```math
H = I - 2 \dfrac{\vec{v}\vec{v}^T}{\vec{v}^T\vec{v}}
```

*Which matrix belongs to* $`\vec{v} = (1, -2)`$*?*

```math
\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix} - \frac{2}{5} \begin{bmatrix}1 & -2 \\ -2 & 4\end{bmatrix} = \frac{1}{5} \begin{bmatrix}3 & 4 \\ 4 & -3\end{bmatrix}
```

You know this one from [LA41](/tracks/linear-algebra/la41-the-same-machine-in-other-words). It's the mirror in the line along $`(2, 1)`$, and $`(1, -2)`$ is perpendicular to it.

## Aim it

Now turn the question around. You have a vector $`\vec{a} = (3, 4)`$, and you want a mirror that sends it onto the x-axis. A mirror keeps lengths, so it must land at $`(5, 0)`$.

Where does the mirror stand? Exactly in the middle between the two, and the arrow that sticks out of it points from one to the other:

```math
\vec{v} = \vec{a} - (5, 0) = (-2, 4)
```

That's $`-2`$ times $`(1, -2)`$, so it's the mirror from above. Check it:

```math
\frac{1}{5} \begin{bmatrix}3 & 4 \\ 4 & -3\end{bmatrix} \begin{bmatrix}3 \\ 4\end{bmatrix} = \begin{bmatrix}5 \\ 0\end{bmatrix}
```

```graph
alt: The arrow a = (3, 4), its mirror image (5, 0) on the x-axis, the mirror as a line along (2, 1), and the dashed way between the two tips.
title: The mirror stands halfway
size: equal
x: -2..7
y: -2..5
xstep: 1
ystep: 1
line (0, 0) (2, 1)
vector (0, 0) (3, 4) "a"
vector (0, 0) (5, 0) "Ha"
dashed segment (3, 4) (5, 0)
```

## A whole column at once

It works in every dimension. *Send* $`(1, 2, 2)`$ *onto the x-axis.* The length is 3, so $`\vec{v} = (1, 2, 2) - (3, 0, 0) = (-2, 2, 2)`$, or simply $`(1, -1, -1)`$:

```math
H = \begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1\end{bmatrix} - \frac{2}{3} \begin{bmatrix}1 & -1 & -1 \\ -1 & 1 & 1 \\ -1 & 1 & 1\end{bmatrix} = \frac{1}{3} \begin{bmatrix}1 & 2 & 2 \\ 2 & 1 & -2 \\ 2 & -2 & 1\end{bmatrix}
```

And this mirror sends $`(1, 2, 2)`$ to $`(3, 0, 0)`$. One mirror has made **all** the zeros below the first number. With elimination, you'd need one row move for each.

So take a matrix. The first mirror clears the first column. The second one clears the second column below the diagonal, and leaves the first row alone. After a few mirrors, a triangle is left:

```math
H_3 H_2 H_1 A = R
```

And since each mirror undoes itself, $`A = H_1 H_2 H_3 R`$. The product of the mirrors keeps lengths, so that's $`A = QR`$ again, on another way.

## Why go to this trouble?

Straightening takes shadows away. If two columns are nearly parallel, almost everything is taken away, and what's left is mostly rounding errors. Then the "straight" vectors aren't perpendicular any more.

A mirror can't do that. It keeps every length, errors included, so nothing grows. That's why most programs find $`QR`$ and the best answers to large systems with mirrors. Alston Householder found this way in 1958.

> [!NOTE]
> A program doesn't write down the matrix $`H`$. It keeps only $`\vec{v}`$, and works out $`\vec{x} - 2 \frac{\vec{v} \cdot \vec{x}}{\vec{v} \cdot \vec{v}} \vec{v}`$. That's one dot product instead of a million multiplications.

> [!PITFALL]
> `mirror` and `flip` in the math tools take different arrows. `mirror` wants one that lies **in** the mirror, and works with lines. `flip` wants the one that sticks **out** of it, and works in every dimension.

> [!TIP]
> `flip([1, -1, -1])` ([try it](/math#flip%28%5B1%2C%20-1%2C%20-1%5D%29)) builds the matrix from above.

## Practice

What's the matrix of the mirror that $`\vec{v}`$ sticks out of?

1. $`\vec{v} = (1, 0)`$
2. $`\vec{v} = (1, 1)`$
3. $`\vec{v} = (0, 0, 1)`$

Where on the positive x-axis does a mirror send the vector?

4. $`(5, 12)`$
5. $`(2, 1, 2)`$

And which $`\vec{v}`$ belongs to it? Take $`\vec{a}`$ less the goal.

6. $`(5, 12)`$
7. $`(2, 1, 2)`$

Two more.

8. What's $`H^2`$ in the plane? Write the matrix.
9. What's the determinant of a mirror?

:::solution Answers
1. $`\begin{bmatrix}-1 & 0 \\ 0 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}0 & -1 \\ -1 & 0\end{bmatrix}`$
3. $`\begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & -1\end{bmatrix}`$
4. $`(13, 0)`$
5. $`(3, 0, 0)`$
6. $`(-8, 12)`$
7. $`(-1, 1, 2)`$
8. $`\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}`$. The second time undoes the first.
9. $`-1`$
:::

## Self-check

> [!CHECK]
> - Why do you take the shadow away twice?
> - How do you find the mirror that sends a vector onto an axis?
> - Why are mirrors safer than straightening?

## Checkpoint

Right angles don't need arrows. Even functions can be perpendicular: [LA60](/tracks/linear-algebra/la60-functions-at-right-angles).
