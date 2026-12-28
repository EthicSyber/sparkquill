---
title: "LA20: One after the other"
group: "Unit 2: Matrices as machines"
summary: Two machines in a row are one machine, and its matrix is the product.
---
## What you'll learn

- why matrices are multiplied the way they are
- why the order counts
- how a formula from trigonometry falls out for free

## A chain of two

First $`A`$ gets the vector, and then $`B`$ gets what came out. Together that's $`B(A\vec{u})`$. If both are linear, the whole chain is linear, too. So it has a matrix, and you know how to find it: where do the unit vectors land?

$`A`$ sends $`\vec{e_1}`$ to its own first column. Then $`B`$ takes this column and moves it on. So:

> **The columns of** $`BA`$ **are** $`B`$ **times the columns of** $`A`$. **The machine on the right works first.**

That's the whole reason for the strange rule "row times column" from [PC31](/tracks/precalculus/pc31-rows-times-columns).

## The order counts

Take a shear $`S`$ and a turn by 90°, $`R`$:

```math
S = \begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}, \quad R = \begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix}
```

*First shear, then turn.* $`R`$ moves the columns of $`S`$: $`(1, 0)`$ goes to $`(0, 1)`$, and $`(1, 1)`$ to $`(-1, 1)`$.

```math
RS = \begin{bmatrix}0 & -1 \\ 1 & 1\end{bmatrix}
```

*First turn, then shear.* Now $`S`$ moves the columns of $`R`$:

```math
SR = \begin{bmatrix}1 & -1 \\ 1 & 0\end{bmatrix}
```

```graph
alt: Three flags at the origin. The dashed one is where it starts. One was first sheared and then turned, and the other one was first turned and then sheared. They point in different directions.
title: The same two machines, in both orders
size: equal
x: -5..4
y: -1..4
xstep: 1
ystep: 1
dashed flag (1, 0) (0, 1)
flag (0, 1) (-1, 1) "shear first"
flag (1, 1) (-1, 0) "turn first"
```

It's like getting dressed. Socks and then shoes isn't the same as shoes and then socks.

## Brackets don't count

$`C(BA) = (CB)A`$. As a table of numbers, that's a lot of work to check. As a chain of machines, there's nothing to check: first $`A`$, then $`B`$, then $`C`$, no matter which two you've put into one box.

That saves time. If a game turns, stretches and tilts a million points, it multiplies the three matrices once and then uses only one for all points.

## Two turns in a row

Turn by $`\alpha`$, and then by $`\beta`$. That's a turn by $`\alpha + \beta`$. Now multiply the two matrices, and look only at the entry at the top left:

```math
\cos(\alpha + \beta) = \cos\beta \cos\alpha - \sin\beta \sin\alpha
```

That's the formula from [TR28](/tracks/trigonometry/tr28-sums-of-angles), and you get it without any drawing. If you ever forget it, multiply two turns.

> [!PITFALL]
> $`BA`$ is read from right to left. "First $`A`$" stands on the right, next to the vector.

> [!NOTE]
> The sizes tell you what fits: if $`A`$ returns 3 numbers, $`B`$ has to take 3. So $`B`$ needs as many columns as $`A`$ has rows.

## Practice

For problems 1 and 2, $`A = \begin{bmatrix}2 & 0 \\ 0 & 1\end{bmatrix}`$ and $`B = \begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}`$.

1. First $`A`$, then $`B`$. Write the matrix of both.
2. First $`B`$, then $`A`$. Write the matrix of both.
3. You turn by 20° and then by 70°. Write the matrix of both.
4. You mirror twice in the same line. Write the matrix of both.
5. How many turns by 120° give the identity, at least?
6. $`A`$ takes 4 numbers and returns 2. $`B`$ takes 2 and returns 5. How many rows and columns does $`BA`$ have? Write (rows, columns).
7. Write $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}^7`$.
8. First you mirror in the x-axis, and then in the y-axis. Write the matrix of both.
9. The machine from problem 8 is a turn. By how many degrees?

:::solution Answers
1. $`\begin{bmatrix}2 & 1 \\ 0 & 1\end{bmatrix}`$, the product $`BA`$.
2. $`\begin{bmatrix}2 & 2 \\ 0 & 1\end{bmatrix}`$
3. $`\begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix}`$, a turn by 90°.
4. $`\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}`$
5. $`3`$
6. $`(5, 4)`$
7. $`\begin{bmatrix}1 & 7 \\ 0 & 1\end{bmatrix}`$. Each shear slides the top by 1 more.
8. $`\begin{bmatrix}-1 & 0 \\ 0 & -1\end{bmatrix}`$
9. $`180`$ degrees
:::

## Self-check

> [!CHECK]
> - What are the columns of BA?
> - Which machine works first in BA?
> - Why do the brackets in C(BA) not matter?

## Checkpoint

A table can also be read the other way around, and suddenly the same numbers answer another question: [LA21](/tracks/linear-algebra/la21-rows-become-columns).
