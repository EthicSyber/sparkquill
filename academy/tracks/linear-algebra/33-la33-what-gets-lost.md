---
title: "LA33: What gets lost"
group: "Unit 3: Spaces and bases"
summary: Some vectors go into the machine, and only zero comes out. They tell you what the machine can't see.
---
## What you'll learn

- what the nullspace of a matrix is
- how to find all of it
- what it says about the solutions of a system

## From color to gray

A black-and-white copier takes a color, so red, green and blue, and makes one number out of it: how bright it is. Your eye sees green best and blue worst, so the machine is about

```math
A = \begin{bmatrix}0.3 & 0.6 & 0.1\end{bmatrix}
```

Give a color 20 more of red and 10 less of green. The brightness changes by $`0.3 \cdot 20 - 0.6 \cdot 10 = 0`$. So the two colors look different, but their gray copies are the same. The change $`(20, -10, 0)`$ gets lost.

> **The nullspace of** $`A`$ **is the set of all vectors that** $`A`$ **sends to zero.**

It's also called the **kernel**. In the last lesson, you saw that it's a subspace.

## Find all of it

Solve $`A\vec{x} = \vec{0}`$. Take this matrix:

```math
\begin{bmatrix}1 & 2 & 1 & 4 \\ 1 & 2 & 2 & 7\end{bmatrix}
```

Eliminate until every leading number is 1 and stands alone in its column:

```math
\begin{bmatrix}1 & 2 & 0 & 1 \\ 0 & 0 & 1 & 3\end{bmatrix}
```

Columns 1 and 3 have a leading 1. Columns 2 and 4 don't, so $`x_2`$ and $`x_4`$ are **free**: you can choose them. Choose as simply as you can, one free letter at a time.

- $`x_2 = 1`$ and $`x_4 = 0`$: then $`x_1 = -2`$ and $`x_3 = 0`$. That's $`(-2, 1, 0, 0)`$.
- $`x_2 = 0`$ and $`x_4 = 1`$: then $`x_1 = -1`$ and $`x_3 = -3`$. That's $`(-1, 0, -3, 1)`$.

Every other solution is a mix of these two, with the values of $`x_2`$ and $`x_4`$ as the weights.

> **Each free letter gives one vector. Together, they span the nullspace.**

## What it tells you

*Two inputs with the same output.* If $`A\vec{u} = A\vec{v}`$, then $`A(\vec{u} - \vec{v}) = \vec{0}`$. So their difference is in the nullspace. The other way around, you can add anything from the nullspace to an input, and nobody will notice at the output.

*All solutions.* That's why you got "one solution plus every mix that gives zero" in [LA15](/tracks/linear-algebra/la15-traffic-that-adds-up). If you know one $`\vec{p}`$ with $`A\vec{p} = \vec{b}`$, all solutions are $`\vec{p}`$ plus the nullspace.

*Nothing lost.* If only $`\vec{0}`$ goes to zero, the machine never confuses two inputs. Then the columns are independent.

## A picture

The shadow on the line along $`(2, 1)`$ sends everything on the line across it to zero. So its nullspace is the line along $`(-1, 2)`$. Slide the point along the dashed line: its shadow doesn't move.

```graph
alt: The line along (2, 1) and a dashed line across it. The point u moves along the dashed line, and its shadow (4, 2) stays the same.
title: The shadow doesn't notice
size: equal
x: -3..8
y: -3..7
xstep: 1
ystep: 1
slider s = 1.5 (-2..2 step 0.25)
line (0, 0) (2, 1)
dashed line (4, 2) (3, 4)
vector (0, 0) (4 - s, 2 + 2*s) "u"
point (4, 2) "shadow"
```

> [!PITFALL]
> A row of zeros doesn't make a letter free. A **column** without a leading number does.

> [!TIP]
> `nullspace([[1, 2, 1, 4], [1, 2, 2, 7]])` ([try it](/math#nullspace%28%5B%5B1%2C%202%2C%201%2C%204%5D%2C%20%5B1%2C%202%2C%202%2C%207%5D%5D%29)) shows the row moves, the free letters and the vectors.

## Practice

Which vector spans the nullspace? Take the one whose last number is 1.

1. $`\begin{bmatrix}1 & 3\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 0 & 2 \\ 0 & 1 & -5\end{bmatrix}`$
3. $`\begin{bmatrix}1 & 1 & 3 \\ 1 & 2 & 5\end{bmatrix}`$
4. $`\begin{bmatrix}2 & 4 \\ 3 & 6\end{bmatrix}`$

Think about it.

5. $`\begin{bmatrix}1 & 2 & 3 \\ 0 & 0 & 0\end{bmatrix}`$: how many letters are free?
6. Does $`\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}`$ lose anything except the zero vector?
7. $`A\vec{u} = (4, 1)`$, and $`\vec{n}`$ is in the nullspace of $`A`$. What's $`A(\vec{u} + 5\vec{n})`$?
8. $`(3, 1, 1)`$ solves a system, and $`(1, -1, 2)`$ spans the nullspace. Which solution has the first number 5?
9. The copier from above gets $`(1, 0, k)`$, and the copy is black, so 0. What's $`k`$?

:::solution Answers
1. $`(-3, 1)`$
2. $`(-2, 5, 1)`$
3. $`(-1, -2, 1)`$
4. $`(-2, 1)`$
5. $`2`$
6. No. The columns aren't parallel.
7. $`(4, 1)`$. The machine doesn't notice $`5\vec{n}`$.
8. $`(5, -1, 5)`$, with 2 times the vector from the nullspace.
9. $`-3`$. It's not a real color, but it's a real change of one.
:::

## Self-check

> [!CHECK]
> - What is the nullspace of a matrix?
> - How many vectors do you need for it, and how do you find them?
> - What do two inputs with the same output have to do with it?

## Checkpoint

That was the way in. Now the way out: which vectors can the machine make at all? [LA34](/tracks/linear-algebra/la34-what-can-come-out).
