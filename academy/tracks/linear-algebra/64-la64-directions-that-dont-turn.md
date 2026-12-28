---
title: "LA64: Directions that don't turn"
group: "Unit 5: Eigenvalues"
summary: Most vectors change their direction in a machine. A few special ones only get longer or shorter.
---
## What you'll learn

- what eigenvectors and eigenvalues are
- how to test whether a vector is one
- what they are for the machines you know

## Look for the calm in the storm

A machine moves nearly every arrow away from its line. But take this one:

```math
A = \begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}
```

It sends $`(1, 0)`$ to $`(2, 1)`$, which points somewhere else. But look at $`(1, 1)`$:

```math
\begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix} \begin{bmatrix}1 \\ 1\end{bmatrix} = \begin{bmatrix}3 \\ 3\end{bmatrix}
```

The direction is the same, and the arrow is 3 times as long. Move $`P`$ and look for all the places where both arrows are on one line:

```graph
alt: The arrow to a point P that can be moved, and the arrow to where the matrix sends it. On the two dashed diagonals, both arrows are on the same line.
title: When do both arrows line up?
size: equal
x: -6..6
y: -6..6
xstep: 1
ystep: 1
drag P = (3, -1) step 0.5
dashed line (0, 0) (1, 1)
dashed line (0, 0) (1, -1)
vector (0, 0) (2*P_x + P_y, P_x + 2*P_y) "after"
vector (0, 0) P "before"
```

There are two such lines. On the first one, everything is stretched by 3. On the other one, $`(1, -1)`$ stays as it is, so it's "stretched" by 1.

## The names

```math
A\vec{v} = \lambda\vec{v}
```

A vector $`\vec{v}`$ that isn't zero and that the machine only stretches is an **eigenvector**. The number $`\lambda`$ (the Greek letter "lambda") is its **eigenvalue**. *Eigen* is German for "own": these are the machine's own directions.

If $`\vec{v}`$ is an eigenvector, then so is $`5\vec{v}`$, with the same eigenvalue. So it's really about a line, and you may choose any arrow on it. Take one with nice numbers.

The zero vector doesn't count. $`A\vec{0} = \lambda\vec{0}`$ is true for every machine and every $`\lambda`$, so it says nothing.

## The test

To test a vector, use the machine and compare. For $`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$ and $`(1, -2)`$:

```math
\begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix} \begin{bmatrix}1 \\ -2\end{bmatrix} = \begin{bmatrix}2 \\ -4\end{bmatrix} = 2 \begin{bmatrix}1 \\ -2\end{bmatrix}
```

So the eigenvalue is 2.

## Machines you know

| Machine | Its own directions | Eigenvalues |
|---|---|---|
| mirror in a line | along the line, and perpendicular to it | 1 and $`-1`$ |
| drop onto a line | along the line, and what gets lost | 1 and 0 |
| stretch everything by 3 | all of them | 3 |
| shear along the x-axis | only the x-axis | 1 |
| quarter turn in the plane | none | none among the real numbers |
| turn in space | the axis | 1 |

The eigenvalue 0 is allowed. It means that a whole direction gets lost, so its eigenvectors are the nullspace.

> [!PITFALL]
> An eigenvalue can be negative. Then the arrow flips to the other side, but it stays on its line. That's still an eigenvector.

> [!TIP]
> `eigen([[2, 1], [1, 2]])` ([try it](/math#eigen%28%5B%5B2%2C%201%5D%2C%20%5B1%2C%202%5D%5D%29)) finds both directions. In the next lesson, you'll do it by hand.

## Practice

Work with $`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$.

1. What does $`A`$ make of $`(1, 1)`$?
2. So what's the eigenvalue of $`(1, 1)`$?
3. Is $`(1, 0)`$ an eigenvector?
4. What's the eigenvalue of $`(3, 3)`$?

And in general:

5. A machine mirrors in the x-axis. What's the eigenvalue of $`(0, 1)`$?
6. A globe turns around its axis. What's the eigenvalue of a vector along the axis?
7. A machine sends $`(3, 1)`$ to zero. What's the eigenvalue?
8. A machine stretches $`\vec{v}`$ by 3. By how much does it stretch $`\vec{v}`$ if you use it twice?
9. A machine sends $`(2, 4)`$ to $`(-1, -2)`$. What's the eigenvalue?

:::solution Answers
1. $`(5, 5)`$
2. $`5`$
3. No. It goes to $`(4, 2)`$, which is on another line.
4. $`5`$, because it's on the same line as $`(1, 1)`$.
5. $`-1`$
6. $`1`$
7. $`0`$
8. $`9`$
9. $`-\frac{1}{2}`$
:::

## Self-check

> [!CHECK]
> - What does a machine do with its eigenvectors?
> - Why doesn't the zero vector count?
> - What does the eigenvalue 0 tell you?

## Checkpoint

You can test a direction now. But you can't try out all of them. In [LA65](/tracks/linear-algebra/la65-one-equation-for-all), one equation finds them all.
