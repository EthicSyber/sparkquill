---
title: "PC28: Only the numbers"
group: "Unit 3: Systems and matrices"
summary: Leave out the letters, and a system becomes a table you can work on row by row.
---
## What you'll learn

- how to write a system as a table
- which three moves are allowed
- how a computer solves equations

## Leave out the letters

Here's the system from [PC27](/tracks/precalculus/pc27-three-unknowns), and next to it only its numbers. The columns belong to $`x`$, $`y`$ and $`z`$, and the bar stands for the equal signs:

```math
\begin{aligned}
x + y + z &= 6 \\
2x - y + z &= 3 \\
x + 2y - z &= 2
\end{aligned}
```

```math
\begin{bmatrix}1 & 1 & 1 & \mid & 6 \\ 2 & -1 & 1 & \mid & 3 \\ 1 & 2 & -1 & \mid & 2\end{bmatrix}
```

A table like this is called a **matrix**, and with the right side attached, it's an **augmented matrix**. If a letter is missing in an equation, write a 0.

## Three moves

Each row is an equation. So you may do with a row what you may do with an equation:

1. **Swap** two rows.
2. **Multiply** a row by a number that isn't 0.
3. **Add** a multiple of one row to another.

None of them changes the solutions, because each one can be undone.

## Build a staircase

The goal is a staircase of zeros in the lower left corner. First clear the column below the first 1. Subtract 2 times row 1 from row 2, and subtract row 1 from row 3:

```math
\begin{bmatrix}1 & 1 & 1 & \mid & 6 \\ 0 & -3 & -1 & \mid & -9 \\ 0 & 1 & -2 & \mid & -4\end{bmatrix}
```

A 1 is easier to work with than a -3, so swap rows 2 and 3. Then add 3 times row 2 to row 3:

```math
\begin{bmatrix}1 & 1 & 1 & \mid & 6 \\ 0 & 1 & -2 & \mid & -4 \\ 0 & 0 & -7 & \mid & -21\end{bmatrix}
```

That's the staircase. The last row says $`-7z = -21`$, so $`z = 3`$. The middle row says $`y - 2 \cdot 3 = -4`$, so $`y = 2`$. And the first one says $`x + 2 + 3 = 6`$, so $`x = 1`$.

> **Clear one column after the other, from left to right. Then read the rows from the bottom up.**

This is **Gaussian elimination**. It was in a Chinese book of mathematics about 2000 years ago, long before Gauss.

> [!PITFALL]
> Work on the whole row, right side included. Most mistakes come from a sign in the last column.

## Why computers love it

There's no idea needed any more, only a recipe, and a computer follows it with thousands of letters. For $`n`$ equations, it takes about $`\frac{2}{3}n^3`$ small calculations. Weather forecasts, bridges and streams of air around a wing all end in a table like this one.

> [!TIP]
> [`gauss(x + y + z = 6, 2x - y + z = 3, x + 2y - z = 2)`](/math#gauss%28x%20+%20y%20+%20z%20=%206,%202x%20-%20y%20+%20z%20=%203,%20x%20+%202y%20-%20z%20=%202%29) writes down every move. It goes on until each letter stands alone, as in the next lesson.

## Practice

1. Write $`2x + y = 5`$ and $`x - 3y = -1`$ as an augmented matrix.
2. Row 1 is $`(1, 3, 5)`$ and row 2 is $`(2, 1, 0)`$. What is row 2 after you subtract 2 times row 1?
3. What's the solution $`(x, y)`$ of $`\begin{bmatrix}1 & 2 & \mid & 7 \\ 0 & 1 & \mid & 3\end{bmatrix}`$?
4. What's the solution $`(x, y, z)`$ of $`\begin{bmatrix}1 & 1 & 1 & \mid & 6 \\ 0 & 1 & 2 & \mid & 5 \\ 0 & 0 & 3 & \mid & 6\end{bmatrix}`$?
5. Solve $`x + y + z = 2`$, $`x + 2y + 3z = 1`$, $`2x + y + z = 4`$.
6. Solve $`2x + 4y = 10`$, $`3x - y = 1`$. Divide the first row by 2 first.
7. Solve $`y + z = 5`$, $`x + z = 4`$, $`x + y = 3`$. Which move do you need first?
8. A computer gets 10 times as many equations. How many times as long does it take, about?

:::solution Answers
1. $`\begin{bmatrix}2 & 1 & \mid & 5 \\ 1 & -3 & \mid & -1\end{bmatrix}`$
2. $`(0, -5, -10)`$
3. $`(1, 3)`$
4. $`(3, 1, 2)`$. Read it from the bottom up: $`z = 2`$, $`y = 1`$, $`x = 3`$.
5. $`(2, 1, -1)`$
6. $`(1, 2)`$
7. $`(1, 2, 3)`$. Swap two rows first, because the first one has no $`x`$.
8. $`1000`$ times as long, because $`10^3 = 1000`$.
:::

## Self-check

> [!CHECK]
> - What does the bar in the table stand for?
> - Why may you swap two rows, but not two columns without a second thought?
> - Where do you start to read a staircase?

## Checkpoint

Sometimes a row disappears completely, or it says something that can't be true: [PC29](/tracks/precalculus/pc29-none-or-endless).
