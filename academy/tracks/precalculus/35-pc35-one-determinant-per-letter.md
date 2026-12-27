---
title: "PC35: One determinant per letter"
group: "Unit 3: Systems and matrices"
summary: Cramer's rule finds a single letter without the others.
---
## What you'll learn

- how to write a solution with determinants
- how to find only one letter
- when this is a good idea, and when it isn't

## Solve it once, for all numbers

Take two equations with letters for all the numbers:

```math
\begin{aligned}
ax + by &= p \\
cx + dy &= q
\end{aligned}
```

Multiply the first one by $`d`$ and the second one by $`b`$, and subtract. The $`y`$ is gone:

```math
(ad - bc)x = pd - bq
```

On the left stands the determinant of the system. And on the right stands a determinant, too, one where $`p`$ and $`q`$ have taken the place of the first column:

```math
x = \frac{\begin{vmatrix}p & b \\ q & d\end{vmatrix}}{\begin{vmatrix}a & b \\ c & d\end{vmatrix}}
```

```math
y = \frac{\begin{vmatrix}a & p \\ c & q\end{vmatrix}}{\begin{vmatrix}a & b \\ c & d\end{vmatrix}}
```

> **To find a letter, put the right side into its column. Divide this determinant by the determinant of the system.**

This is **Cramer's rule**.

## Try it

*Solve* $`2x + y = 5`$ *and* $`x - 3y = -1`$.

```math
\begin{vmatrix}2 & 1 \\ 1 & -3\end{vmatrix} = -7
```

```math
\begin{vmatrix}5 & 1 \\ -1 & -3\end{vmatrix} = -14
```

```math
\begin{vmatrix}2 & 5 \\ 1 & -1\end{vmatrix} = -7
```

So $`x = \frac{-14}{-7} = 2`$ and $`y = \frac{-7}{-7} = 1`$.

## Only one letter, please

The rule works for any number of letters. In the system of [PC27](/tracks/precalculus/pc27-three-unknowns), *what's* $`z`$*?* You don't need $`x`$ and $`y`$ for it:

```math
\begin{vmatrix}1 & 1 & 1 \\ 2 & -1 & 1 \\ 1 & 2 & -1\end{vmatrix} = 7
```

```math
\begin{vmatrix}1 & 1 & 6 \\ 2 & -1 & 3 \\ 1 & 2 & 2\end{vmatrix} = 21
```

$`z = \frac{21}{7} = 3`$, as before.

## Good or bad?

- **Good** if you need one letter only, or if the system has letters in place of numbers, as in the formulas of physics.
- **Bad** if there are many equations. With elimination, a computer solves 30 equations in an instant. If it worked out the determinants of Cramer's rule term by term, it would need far longer than the universe exists.

> [!PITFALL]
> If the determinant of the system is 0, the rule says nothing. There's no solution, or there are endlessly many, and only elimination tells you which.

> [!TIP]
> [`cramer(2x + y = 5, x - 3y = -1)`](/math#cramer%282x%20+%20y%20=%205,%20x%20-%203y%20=%20-1%29) shows each determinant.

## Practice

Problems 1 to 3 are about $`3x + 2y = 7`$ and $`x + 4y = 9`$.

1. What's the determinant of the system?
2. What's the determinant with the right side in the column of $`x`$?
3. What's the solution $`(x, y)`$?
4. Solve $`5x - 2y = 4`$ and $`3x + y = 9`$.
5. $`x + z = 5`$, $`y + z = 3`$, $`x + y = 4`$. What's $`z`$?
6. For which positive $`k`$ does $`kx + 2y = 1`$, $`8x + ky = 3`$ not have exactly one solution?
7. $`x + y = p`$ and $`x - y = q`$. What's $`x`$?
8. How many determinants do you need for all the letters of a system with four letters?

:::solution Answers
1. $`10`$, from $`3 \cdot 4 - 2 \cdot 1`$.
2. $`10`$, from $`7 \cdot 4 - 2 \cdot 9`$.
3. $`(1, 2)`$
4. $`(2, 3)`$. The determinants are 11, 22 and 33.
5. $`2`$
6. $`4`$, because $`k^2 - 16 = 0`$.
7. $`\frac{p + q}{2}`$
8. $`5`$, one for the system and one for each letter.
:::

## Self-check

> [!CHECK]
> - Which column does the right side replace?
> - When does Cramer's rule save you work?
> - What do you do when the determinant below is 0?

## Checkpoint

A matrix can also be used again and again on its own result, and that can look into the future: [PC36](/tracks/precalculus/pc36-again-and-again).
