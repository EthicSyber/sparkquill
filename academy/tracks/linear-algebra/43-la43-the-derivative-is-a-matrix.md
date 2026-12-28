---
title: "LA43: The derivative is a matrix"
group: "Unit 3: Spaces and bases"
summary: Taking the derivative is linear. So for polynomials, you can write it as a table of numbers.
---
## What you'll learn

- how to write the derivative as a matrix
- what its nullspace and its column space mean
- why sine and cosine turn into each other

## A linear machine

This lesson uses the derivatives of $`x^2`$ and $`x^3`$ ([CA2](/tracks/calculus/ca02-term-by-term)). If you haven't met them yet, go on to [LA44](/tracks/linear-algebra/la44-through-every-point) and come back later.

Two rules of calculus sound familiar now:

```math
(f + g)' = f' + g', \quad (cf)' = c \cdot f'
```

That's exactly the definition of linear ([LA17](/tracks/linear-algebra/la17-what-makes-it-linear)). So for polynomials of degree 3 or less, the derivative has a matrix. You find it as always: look at what happens to the basis vectors $`1`$, $`x`$, $`x^2`$, $`x^3`$, and write the results as columns.

| Goes in | Comes out | Coordinates |
|---|---|---|
| $`1`$ | $`0`$ | $`(0, 0, 0, 0)`$ |
| $`x`$ | $`1`$ | $`(1, 0, 0, 0)`$ |
| $`x^2`$ | $`2x`$ | $`(0, 2, 0, 0)`$ |
| $`x^3`$ | $`3x^2`$ | $`(0, 0, 3, 0)`$ |

```math
D = \begin{bmatrix}0 & 1 & 0 & 0 \\ 0 & 0 & 2 & 0 \\ 0 & 0 & 0 & 3 \\ 0 & 0 & 0 & 0\end{bmatrix}
```

Try it with $`5 + 4x - x^2 + 2x^3`$:

```math
\begin{bmatrix}0 & 1 & 0 & 0 \\ 0 & 0 & 2 & 0 \\ 0 & 0 & 0 & 3 \\ 0 & 0 & 0 & 0\end{bmatrix} \begin{bmatrix}5 \\ 4 \\ -1 \\ 2\end{bmatrix} = \begin{bmatrix}4 \\ -2 \\ 6 \\ 0\end{bmatrix}
```

That's $`4 - 2x + 6x^2`$, and it's right.

## Look inside

*What gets lost?* The nullspace is everything with the derivative 0: the plain numbers. That's the reason for the $`+ C`$ when you integrate. All solutions of $`f' = g`$ are one solution plus the nullspace, exactly as in [LA33](/tracks/linear-algebra/la33-what-gets-lost).

*What can come out?* Only polynomials of degree 2 or less. The rank is 3, the nullity is 1, and $`3 + 1 = 4`$.

*Do it again.* $`D^2`$ is the second derivative. And $`D^4`$ is the zero matrix, because the fourth derivative of any polynomial of degree 3 is 0.

## Integrate

The way back can't be an exact inverse, since the plain number is lost. But you can choose the one with $`C = 0`$. From degree 2 to degree 3:

```math
J = \begin{bmatrix}0 & 0 & 0 \\ 1 & 0 & 0 \\ 0 & \frac{1}{2} & 0 \\ 0 & 0 & \frac{1}{3}\end{bmatrix}
```

If you integrate first and take the derivative then, you get what you had before. The other way around, the plain number is gone.

## A turn in disguise

Now take the space of all mixes of $`\cos x`$ and $`\sin x`$, with these two as the basis. The derivative of $`\cos x`$ is $`-\sin x`$, and the derivative of $`\sin x`$ is $`\cos x`$. So the columns are $`(0, -1)`$ and $`(1, 0)`$:

```math
\begin{bmatrix}0 & 1 \\ -1 & 0\end{bmatrix}
```

You know this matrix. It's a quarter turn, clockwise. Do it four times, and you're back where you started, and that's true for the derivatives of the sine as well. Here, nothing gets lost, so this matrix has an inverse, and you can integrate $`\sin x`$ and $`\cos x`$ just by turning back.

> [!TIP]
> This is how computer algebra programs work with many functions: they write the derivative as a matrix on a small space, and then an integral or a differential equation is just a linear system.

> [!PITFALL]
> The matrix depends on the basis **and** on its order. If you start with $`x^3`$ and end with 1, the numbers stand somewhere else.

## Practice

Use $`D`$ from above.

1. What does $`D`$ make of the coordinates $`(7, 1, 3, 0)`$?
2. Which polynomial is that?
3. What's the dimension of the nullspace of $`D`$?
4. What's in row 1 and column 3 of $`D^2`$?
5. What does $`J`$ make of $`(4, 6, 3)`$?

Now with other machines on polynomials of degree 2 or less, in the basis $`1`$, $`x`$, $`x^2`$.

6. The machine "put in 2" sends $`p`$ to the number $`p(2)`$. What's its matrix? It has one row.
7. The machine "shift" sends $`p(x)`$ to $`p(x + 1)`$. What are the coordinates of the result for $`x^2`$?
8. Is "square the polynomial" linear?
9. In the basis $`\cos x`$, $`\sin x`$, what are the coordinates of the derivative of $`3 \cos x + 5 \sin x`$?

:::solution Answers
1. $`(1, 6, 0, 0)`$
2. $`1 + 6x`$
3. $`1`$
4. $`2`$, because the second derivative of $`x^2`$ is 2.
5. $`(0, 4, 3, 1)`$
6. $`\begin{bmatrix}1 & 2 & 4\end{bmatrix}`$
7. $`(1, 2, 1)`$
8. No. Twice the polynomial gives four times the square.
9. $`(5, -3)`$
:::

## Self-check

> [!CHECK]
> - How do you find the matrix of the derivative?
> - What does its nullspace have to do with the + C?
> - Why is the derivative of sine and cosine a turn?

## Checkpoint

Turn the question around. You know some values of a polynomial, and you want its coordinates: [LA44](/tracks/linear-algebra/la44-through-every-point).
