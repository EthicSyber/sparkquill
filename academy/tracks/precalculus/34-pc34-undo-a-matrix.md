---
title: "PC34: Undo a matrix"
group: "Unit 3: Systems and matrices"
summary: The inverse matrix takes every point back to where it came from.
---
## What you'll learn

- how to find the inverse of a matrix
- how to solve a system with it
- how a matrix hides a message, and why that isn't safe

## Dividing without dividing

To solve $`3x = 12`$, you multiply by $`\frac{1}{3}`$, because $`\frac{1}{3} \cdot 3 = 1`$. For a matrix, 1 is the identity $`I`$. The **inverse** $`A^{-1}`$ is the matrix that makes

```math
A^{-1}A = I
```

A turn to the left has a turn to the right as its inverse. For a 2 × 2 matrix, there's a rule:

```math
\begin{bmatrix}a & b \\ c & d\end{bmatrix}^{-1} = \frac{1}{ad - bc} \begin{bmatrix}d & -b \\ -c & a\end{bmatrix}
```

> **Swap the two numbers on the diagonal, change the sign of the other two, and divide by the determinant.**

*What's the inverse of* $`\begin{bmatrix}2 & 1 \\ 5 & 3\end{bmatrix}`$*?* The determinant is $`2 \cdot 3 - 1 \cdot 5 = 1`$, so it's $`\begin{bmatrix}3 & -1 \\ -5 & 2\end{bmatrix}`$. Check it:

```math
\begin{bmatrix}3 & -1 \\ -5 & 2\end{bmatrix} \begin{bmatrix}2 & 1 \\ 5 & 3\end{bmatrix} = \begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}
```

If the determinant is 0, you'd have to divide by 0. **Then there's no inverse**, just as there's no $`\frac{1}{0}`$.

## Solve a system in one line

```math
\begin{aligned}
2x + y &= 4 \\
5x + 3y &= 11
\end{aligned}
```

As a matrix equation, that's $`A\vec{x} = \vec{b}`$. Multiply both sides by $`A^{-1}`$ **from the left**, and $`\vec{x}`$ stands alone:

```math
\begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}3 & -1 \\ -5 & 2\end{bmatrix} \begin{bmatrix}4 \\ 11\end{bmatrix} = \begin{bmatrix}1 \\ 2\end{bmatrix}
```

Is that faster than elimination? Not for one system. But if the right side changes every day and the left side stays, you find the inverse once and only multiply after that.

## Larger ones

Write the identity next to the matrix, and use the row moves of [PC28](/tracks/precalculus/pc28-only-the-numbers) until the identity is on the left:

```math
\begin{bmatrix}1 & 0 & 2 & \mid & 1 & 0 & 0 \\ 0 & 1 & 0 & \mid & 0 & 1 & 0 \\ 1 & 0 & 3 & \mid & 0 & 0 & 1\end{bmatrix}
```

Subtract row 1 from row 3, and then 2 times row 3 from row 1:

```math
\begin{bmatrix}1 & 0 & 0 & \mid & 3 & 0 & -2 \\ 0 & 1 & 0 & \mid & 0 & 1 & 0 \\ 0 & 0 & 1 & \mid & -1 & 0 & 1\end{bmatrix}
```

The right half is the inverse. The same moves that turn $`A`$ into $`I`$ turn $`I`$ into $`A^{-1}`$.

## Socks and shoes

You put on socks, then shoes. To undo it, the shoes come off first. Matrices do the same:

```math
(AB)^{-1} = B^{-1}A^{-1}
```

## A secret message

Number the letters: A is 1, B is 2, and so on. "HI" is $`(8, 9)`$. Multiply by the key $`\begin{bmatrix}2 & 1 \\ 5 & 3\end{bmatrix}`$:

```math
\begin{bmatrix}2 & 1 \\ 5 & 3\end{bmatrix} \begin{bmatrix}8 \\ 9\end{bmatrix} = \begin{bmatrix}25 \\ 67\end{bmatrix}
```

Send 25 and 67. Whoever knows the key uses the inverse: $`3 \cdot 25 - 67 = 8`$ and $`-5 \cdot 25 + 2 \cdot 67 = 9`$. That's HI again.

> [!WARNING]
> This is the Hill cipher of 1929, and it isn't safe. If an attacker guesses a few letters of the message, the key is only a system of linear equations, and you've just learned to solve those. Modern ciphers such as AES also multiply by matrices, but they mix in steps that no linear equation can describe. Never use a cipher that you made yourself for real secrets.

## Practice

1. What's the inverse of $`\begin{bmatrix}1 & 2 \\ 3 & 7\end{bmatrix}`$?
2. What's the inverse of $`\begin{bmatrix}4 & 0 \\ 0 & 2\end{bmatrix}`$?
3. What's the inverse of $`\begin{bmatrix}3 & 4 \\ 1 & 2\end{bmatrix}`$?
4. Does $`\begin{bmatrix}2 & 4 \\ 1 & 2\end{bmatrix}`$ have an inverse?
5. Solve $`x + 2y = 5`$ and $`3x + 7y = 17`$ with problem 1.
6. What's the inverse of the turn $`\begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix}`$?
7. You get the numbers 29 and 80, made with the key $`\begin{bmatrix}2 & 1 \\ 5 & 3\end{bmatrix}`$. Which two numbers were sent?
8. $`\det A = 4`$. What's $`\det A^{-1}`$?
9. What's the inverse of $`\begin{bmatrix}1 & 0 & 2 \\ 0 & 1 & 0 \\ 0 & 0 & 1\end{bmatrix}`$?

:::solution Answers
1. $`\begin{bmatrix}7 & -2 \\ -3 & 1\end{bmatrix}`$
2. $`\begin{bmatrix}\frac{1}{4} & 0 \\ 0 & \frac{1}{2}\end{bmatrix}`$
3. $`\begin{bmatrix}1 & -2 \\ -\frac{1}{2} & \frac{3}{2}\end{bmatrix}`$
4. No. Its determinant is 0.
5. $`(1, 2)`$
6. $`\begin{bmatrix}0 & 1 \\ -1 & 0\end{bmatrix}`$, the turn in the other direction.
7. $`(7, 15)`$, and that's GO.
8. $`\frac{1}{4}`$, because $`\det A \cdot \det A^{-1} = \det I = 1`$.
9. $`\begin{bmatrix}1 & 0 & -2 \\ 0 & 1 & 0 \\ 0 & 0 & 1\end{bmatrix}`$
:::

## Self-check

> [!CHECK]
> - Which matrices have no inverse?
> - Why do you have to multiply from the left?
> - Why is a cipher made of one matrix easy to break?

## Checkpoint

Sometimes you only want one of the letters, not all of them. Determinants can do that: [PC35](/tracks/precalculus/pc35-one-determinant-per-letter).
