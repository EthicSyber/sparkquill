---
title: "LA42: Polynomials are vectors"
group: "Unit 3: Spaces and bases"
summary: You can add polynomials and stretch them. So everything from this unit works for them, too.
---
## What you'll learn

- why a polynomial is a vector
- how to find a basis and coordinates for polynomials
- how to test whether functions are independent

## Two moves are enough

What makes a vector a vector? Not that it's an arrow, and not that it's a list. You can **add** two of them and **stretch** one, and the usual rules hold. That works for polynomials:

```math
(3x^2 - x + 2) + (x^2 + 5x) = 4x^2 + 4x + 2
```

```math
2 \cdot (3x^2 - x + 2) = 6x^2 - 2x + 4
```

So all polynomials of degree 2 or less form a space, and so do the ones of degree 3 or less, and so on. The zero vector is the polynomial that's 0 everywhere.

## Basis and coordinates

Every polynomial of degree 2 or less is a mix of $`1`$, $`x`$ and $`x^2`$, and there's only one way to do it. So these three are a basis, and the dimension is **3**. One more than the degree, because the plain number counts, too.

The coordinates are the numbers in front. If you always start with the plain number, then

```math
2 - x + 3x^2 \quad \text{has the coordinates} \quad \begin{bmatrix}2 \\ -1 \\ 3\end{bmatrix}
```

From now on, you can calculate with columns, and everything is as before. *Are* $`1 + x`$, $`x + x^2`$ *and* $`1 + 2x + x^2`$ *independent?* Write the coordinates as columns:

```math
\begin{bmatrix}1 & 0 & 1 \\ 1 & 1 & 2 \\ 0 & 1 & 1\end{bmatrix}
```

The third column is the sum of the other two. So they aren't, and $`1 + 2x + x^2`$ is $`(1 + x) + (x + x^2)`$.

## Another basis

What if you're interested in what happens near $`x = 1`$? Then use the basis $`1`$, $`x - 1`$, $`(x - 1)^2`$. *What are the coordinates of* $`x^2`$ *in it?*

Write out $`(x - 1)^2 = 1 - 2x + x^2`$, and look for the weights:

```math
\begin{bmatrix}1 & -1 & 1 \\ 0 & 1 & -2 \\ 0 & 0 & 1\end{bmatrix} \begin{bmatrix}1 \\ 2 \\ 1\end{bmatrix} = \begin{bmatrix}0 \\ 0 \\ 1\end{bmatrix}
```

So

```math
x^2 = 1 + 2(x - 1) + (x - 1)^2
```

You can read a lot from this at once. Near $`x = 1`$, the value is 1, the slope is 2, and the curve is the tangent $`1 + 2(x - 1)`$ plus something tiny. A Taylor polynomial ([CA70](/tracks/calculus/ca70-everything-from-one-point)) is a change of basis.

## Rooms inside

All polynomials of degree 2 or less with $`p(1) = 0`$ are a subspace: if two of them are 0 at 1, then so is their sum. That's one equation for three numbers, $`a + b + c = 0`$, so the dimension is 2. A basis is $`x - 1`$ and $`x^2 - 1`$.

## Other functions

The same idea works for all functions. Are $`\sin x`$ and $`\cos x`$ independent? Say that $`a \sin x + b \cos x`$ is 0 for **every** $`x`$. Put in $`x = 0`$: then $`b = 0`$. Put in $`x = \frac{\pi}{2}`$: then $`a = 0`$. So yes.

But $`1`$, $`\sin^2 x`$ and $`\cos^2 x`$ depend on each other. You know the relation already:

```math
\sin^2 x + \cos^2 x = 1
```

> [!NOTE]
> The space of **all** polynomials has no finite basis. You need $`1, x, x^2, x^3`$ and so on forever. Its dimension is infinite.

> [!PITFALL]
> The polynomials with the degree **exactly** 2 aren't a space. $`x^2`$ and $`-x^2 + x`$ are among them, but their sum $`x`$ isn't.

## Practice

The coordinates go with $`1`$, $`x`$, $`x^2`$ and so on, in this order.

1. What are the coordinates of $`5 - 4x + x^2`$?
2. What are the coordinates of $`3x^2 - 7`$?
3. Which polynomial has the coordinates $`(1, 0, -2)`$?
4. What's the dimension of the space of all polynomials of degree 5 or less?
5. Are $`1 + x`$ and $`1 - x`$ a basis for the polynomials of degree 1 or less?
6. What are the coordinates of $`5 + x`$ in the basis $`1 + x`$, $`1 - x`$?
7. Are $`x^2 + 1`$, $`x^2 - 1`$ and $`5`$ independent?
8. What are the coordinates of $`x^2 + x`$ in the basis $`1`$, $`x - 1`$, $`(x - 1)^2`$?
9. What's the dimension of the space of polynomials of degree 3 or less with $`p(0) = 0`$?

:::solution Answers
1. $`(5, -4, 1)`$
2. $`(-7, 0, 3)`$. Don't forget the 0 for $`x`$.
3. $`1 - 2x^2`$
4. $`6`$
5. Yes
6. $`(3, 2)`$
7. No. The first less the second is 2, and that's a multiple of 5.
8. $`(2, 3, 1)`$
9. $`3`$. The plain number has to be 0, and the other three are free.
:::

## Self-check

> [!CHECK]
> - What does something need so that you can treat it as a vector?
> - Why is the dimension one more than the degree?
> - How do you test whether polynomials are independent?

## Checkpoint

If polynomials are vectors, then there are machines for them. You know one of the best from calculus: [LA43](/tracks/linear-algebra/la43-the-derivative-is-a-matrix).
