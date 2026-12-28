---
title: "LA23: Take it apart"
group: "Unit 2: Matrices as machines"
summary: Every elimination hides two triangles, and with them each new system is quick.
---
## What you'll learn

- how to write a matrix as L times U
- how to solve a system with two triangles
- why computers do it this way

## Nothing gets lost

Eliminate in this matrix, and write down each number that you multiply a row by:

```math
A = \begin{bmatrix}2 & 1 & 1 \\ 4 & 3 & 3 \\ 8 & 7 & 9\end{bmatrix}
```

- Subtract **2** times row 1 from row 2.
- Subtract **4** times row 1 from row 3.
- Subtract **3** times row 2 from row 3.

What's left is an upper triangle, $`U`$. And the three numbers go into a lower triangle, $`L`$, each one at the place where it made the zero. The diagonal gets ones:

```math
L = \begin{bmatrix}1 & 0 & 0 \\ 2 & 1 & 0 \\ 4 & 3 & 1\end{bmatrix}, \quad U = \begin{bmatrix}2 & 1 & 1 \\ 0 & 1 & 1 \\ 0 & 0 & 2\end{bmatrix}
```

Now multiply them:

```math
\begin{bmatrix}1 & 0 & 0 \\ 2 & 1 & 0 \\ 4 & 3 & 1\end{bmatrix} \begin{bmatrix}2 & 1 & 1 \\ 0 & 1 & 1 \\ 0 & 0 & 2\end{bmatrix} = \begin{bmatrix}2 & 1 & 1 \\ 4 & 3 & 3 \\ 8 & 7 & 9\end{bmatrix}
```

It's $`A`$ again! Look at row 3 to see why. While you eliminated, you took away 4 times row 1 of $`U`$ and 3 times row 2 of $`U`$, and row 3 of $`U`$ was left. So the old row 3 is all of that together: $`4, 3, 1`$ are its weights.

> $`A = LU`$**: the lower triangle remembers the moves, and the upper one is what's left.**

## Two easy systems

A triangle is solved line by line. So split $`A\vec{x} = \vec{b}`$ into two steps. First find $`\vec{y}`$ with $`L\vec{y} = \vec{b}`$, and then $`\vec{x}`$ with $`U\vec{x} = \vec{y}`$.

*Solve it for* $`\vec{b} = (3, 7, 13)`$. From the top down:

```math
\begin{aligned}
y_1 &= 3 \\
y_2 &= 7 - 2 \cdot 3 = 1 \\
y_3 &= 13 - 4 \cdot 3 - 3 \cdot 1 = -2
\end{aligned}
```

Now $`U\vec{x} = (3, 1, -2)`$, from the bottom up:

```math
\begin{aligned}
x_3 &= \frac{-2}{2} = -1 \\
x_2 &= 1 - (-1) = 2 \\
x_1 &= \frac{3 - 2 - (-1)}{2} = 1
\end{aligned}
```

So $`\vec{x} = (1, 2, -1)`$.

## Why bother?

For one system, it's the same work as before. But think of a bridge with 1000 equations. The bridge stays the same, and only the weight on it changes: a truck here, the wind from there. That's the same $`A`$ with a hundred different $`\vec{b}`$.

| Work with 1000 equations | Multiplications, about |
|---|---|
| Eliminate, so find $`L`$ and $`U`$ | 333 000 000 |
| Solve both triangles | 1 000 000 |

So the hard part is done once, and each new $`\vec{b}`$ is more than 300 times cheaper. When a program on your computer solves a system, it nearly always works like this inside.

> [!PITFALL]
> If a 0 stands where you need a leading number, you have to swap two rows first. Then $`LU`$ is the matrix **with its rows swapped**. Computers also swap when the number is very small, because dividing by tiny numbers makes rounding errors large.

> [!TIP]
> `lu([[2, 1, 1], [4, 3, 3], [8, 7, 9]])` ([try it](/math#lu%28%5B%5B2%2C%201%2C%201%5D%2C%20%5B4%2C%203%2C%203%5D%2C%20%5B8%2C%207%2C%209%5D%5D%29)) shows all moves and both triangles.

## Practice

For problems 1 to 4, $`A = \begin{bmatrix}1 & 2 \\ 3 & 10\end{bmatrix}`$.

1. Write $`L`$.
2. Write $`U`$.
3. Solve $`L\vec{y} = (2, 10)`$.
4. Then solve $`U\vec{x} = \vec{y}`$.

And now others.

5. $`L = \begin{bmatrix}1 & 0 \\ 2 & 1\end{bmatrix}`$ and $`U = \begin{bmatrix}3 & 1 \\ 0 & 5\end{bmatrix}`$. Which matrix was taken apart?
6. Write $`U`$ for $`\begin{bmatrix}2 & 1 \\ 6 & 8\end{bmatrix}`$.
7. What's the number at the bottom left of $`L`$ in problem 6?
8. Can you take $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}`$ apart without swapping rows?
9. Solving both triangles takes about $`n^2`$ multiplications. How many are that for $`n = 300`$?

:::solution Answers
1. $`\begin{bmatrix}1 & 0 \\ 3 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 2 \\ 0 & 4\end{bmatrix}`$
3. $`(2, 4)`$
4. $`(0, 1)`$
5. $`\begin{bmatrix}3 & 1 \\ 6 & 7\end{bmatrix}`$
6. $`\begin{bmatrix}2 & 1 \\ 0 & 5\end{bmatrix}`$
7. $`3`$
8. No. At the top left there's a 0, and no multiple of it removes the 1 below.
9. $`90000`$
:::

## Self-check

> [!CHECK]
> - Which numbers go into L, and where?
> - In which order do you solve the two triangles?
> - When does LU save a lot of work?

## Checkpoint

You can chain machines and take them apart. Can you also run them backwards? Not always: [LA24](/tracks/linear-algebra/la24-run-it-backwards).
