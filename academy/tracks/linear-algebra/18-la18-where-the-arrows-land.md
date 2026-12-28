---
title: "LA18: Where the arrows land"
group: "Unit 2: Matrices as machines"
summary: Write the places where the unit vectors land as columns, and the matrix is done.
---
## What you'll learn

- how to write the matrix for a machine
- how to find it when you know other arrows than the unit vectors
- how many facts you need

## The columns are the landing places

$`A`$ times $`(1, 0)`$ takes the first column once and the second one not at all. So the first column **is** the place where $`\vec{e_1} = (1, 0)`$ lands, and the second column the one where $`\vec{e_2} = (0, 1)`$ lands.

*A machine doubles* $`x`$ *and adds* $`x`$ *to* $`y`$. *What's its matrix?* $`(1, 0)`$ goes to $`(2, 1)`$, and $`(0, 1)`$ stays at $`(0, 1)`$:

```math
\begin{bmatrix}2 & 0 \\ 1 & 1\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}2x \\ x + y\end{bmatrix}
```

> **Where does each unit vector land? Write these places as columns, one next to the other.**

## Into another room

The landing places don't have to be in the plane. Send $`(1, 0)`$ to $`(1, 0, 1)`$ and $`(0, 1)`$ to $`(0, 1, 1)`$, and the matrix has 3 rows:

```math
\begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}x \\ y \\ x + y\end{bmatrix}
```

This machine lays a flat drawing onto a slanted plane in space. That's how a poster gets onto a roof in a 3D game.

## When you know other arrows

Sometimes you know what happens to other vectors. A linear machine $`T`$ makes $`(1, 1) \to (3, 1)`$ and $`(1, -1) \to (1, 5)`$. What does it do with the unit vectors? Mix them from what you know:

```math
\begin{aligned}
(1, 0) &= \frac{1}{2} \cdot (1, 1) + \frac{1}{2} \cdot (1, -1) \\
T(1, 0) &= \frac{1}{2} \cdot (3, 1) + \frac{1}{2} \cdot (1, 5) = (2, 3)
\end{aligned}
```

In the same way, $`(0, 1)`$ is half of the first one less half of the second one, so $`T(0, 1) = \frac{1}{2} \cdot (3, 1) - \frac{1}{2} \cdot (1, 5) = (1, -2)`$. The matrix is

```math
\begin{bmatrix}2 & 1 \\ 3 & -2\end{bmatrix}
```

Check it with the first fact: $`2 \cdot 1 + 1 \cdot 1 = 3`$ and $`3 \cdot 1 - 2 \cdot 1 = 1`$. It fits.

## How many facts are enough?

In the plane, you need two starts that aren't parallel. With $`(1, 1)`$ and $`(2, 2)`$, the second one tells you nothing new. And with three starts, the third one is a mix of the others, so you can't choose freely where it goes.

> **In** $`\mathbb{R}^n`$**, a linear machine is fixed by what it does to** $`n`$ **independent vectors, and you may choose their landing places freely.**

> [!NOTE]
> Animators work like this. They drag a few corners of a picture to new places, and the computer finds the matrix that carries everything else along.

> [!TIP]
> `sends([[1, 1], [1, -1]], [[3, 1], [1, 5]])` ([try it](/math#sends%28%5B%5B1%2C%201%5D%2C%20%5B1%2C%20-1%5D%5D%2C%20%5B%5B3%2C%201%5D%2C%20%5B1%2C%205%5D%5D%29)) takes the starts first and then the goals, in the same order, and finds the matrix.

> [!PITFALL]
> Landing places are **columns**. If you write them as rows, you get another machine.

## Practice

Write the matrix.

1. $`(1, 0)`$ lands at $`(3, 1)`$, and $`(0, 1)`$ at $`(-2, 4)`$.
2. The machine swaps $`x`$ and $`y`$.
3. $`(x, y) \to (x + y, x - y)`$
4. $`(x, y, z) \to (z, x)`$

$`T`$ is linear.

5. $`T(1, 0) = (1, 2)`$ and $`T(1, 1) = (4, 3)`$. What's $`T(0, 1)`$?
6. Write the matrix of $`T`$ from problem 5.
7. $`T(2, 0) = (6, 2)`$ and $`T(0, 3) = (3, 9)`$. Write the matrix.
8. $`T(1, 2) = (5, 0)`$. What's $`T(3, 6)`$?
9. How many independent starts fix a linear machine that takes 6 numbers?

:::solution Answers
1. $`\begin{bmatrix}3 & -2 \\ 1 & 4\end{bmatrix}`$
2. $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$
3. $`\begin{bmatrix}1 & 1 \\ 1 & -1\end{bmatrix}`$
4. $`\begin{bmatrix}0 & 0 & 1 \\ 1 & 0 & 0\end{bmatrix}`$
5. $`(3, 1)`$, because $`(0, 1) = (1, 1) - (1, 0)`$.
6. $`\begin{bmatrix}1 & 3 \\ 2 & 1\end{bmatrix}`$
7. $`\begin{bmatrix}3 & 1 \\ 1 & 3\end{bmatrix}`$
8. $`(15, 0)`$
9. $`6`$
:::

## Self-check

> [!CHECK]
> - What do the columns of a matrix tell you?
> - How do you find T(1, 0) if you only know T(1, 1) and T(1, -1)?
> - Why do two parallel starts not fix a machine in the plane?

## Checkpoint

Now you can build machines on demand. The most useful ones deserve a name: [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines).
