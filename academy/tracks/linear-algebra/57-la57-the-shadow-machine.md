---
title: "LA57: The shadow machine"
group: "Unit 4: Lengths and right angles"
summary: One matrix drops everything onto a plane, and doing it twice changes nothing.
---
## What you'll learn

- how to build the matrix of a projection
- how to recognize one
- why taking the mean is a projection

## Build it

For the best answer, you solve $`A^T A\vec{x} = A^T \vec{b}`$. The nearest point is $`A\vec{x}`$. Put both together, and you have a machine that takes $`\vec{b}`$ and returns its shadow:

```math
P = A(A^T A)^{-1} A^T
```

For a single column $`\vec{a}`$, that's $`P = \frac{\vec{a}\vec{a}^T}{\vec{a}^T\vec{a}}`$, the shadow from [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines). And if the columns are orthonormal, the middle part is the identity, and only $`P = QQ^T`$ is left.

*Drop everything onto the plane of* $`(1, 0, 1)`$ *and* $`(0, 1, 0)`$. They're perpendicular, so add the two shadows:

```math
\frac{1}{2} \begin{bmatrix}1 & 0 & 1 \\ 0 & 0 & 0 \\ 1 & 0 & 1\end{bmatrix} + \begin{bmatrix}0 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 0\end{bmatrix} = \begin{bmatrix}\frac{1}{2} & 0 & \frac{1}{2} \\ 0 & 1 & 0 \\ \frac{1}{2} & 0 & \frac{1}{2}\end{bmatrix}
```

## Two marks

How do you recognize such a machine?

1. $`P^2 = P`$. A point that's in the plane already stays where it is, so the second time changes nothing.
2. $`P^T = P`$. It's symmetric. That's what makes the drop go straight down, and not at an angle.

> **A matrix is a projection straight onto a subspace exactly when** $`P^2 = P`$ **and** $`P^T = P`$**.**

The sum of the diagonal tells you the dimension of the subspace. Above, it's $`\frac{1}{2} + 1 + \frac{1}{2} = 2`$, so a plane.

## The other half

What's left is $`\vec{b} - P\vec{b} = (I - P)\vec{b}`$. So $`I - P`$ is a machine, too. It drops everything onto the complement. Do both in a row, and nothing remains: $`P(I - P) = P - P^2`$, and that's the zero matrix.

And if you go through the plane to the other side, you get a mirror: $`I - 2(I - P) = 2P - I`$. You've seen that for lines in [LA19](/tracks/linear-algebra/la19-a-gallery-of-machines).

## The mean is a shadow

Take $`\vec{a} = (1, 1, 1)`$. Its shadow machine is

```math
P = \frac{1}{3} \begin{bmatrix}1 & 1 & 1 \\ 1 & 1 & 1 \\ 1 & 1 & 1\end{bmatrix}
```

Give it $`(2, 3, 7)`$, and you get $`(4, 4, 4)`$. It replaces each number by the **mean**! The vectors with equal numbers form a line, and the mean is the nearest point on it.

What's left is $`(-2, -1, 3)`$, how far each number is from the mean. The square of its length is $`4 + 1 + 9 = 14`$, and if you divide that by the number of values, you have the variance. Pythagoras says:

```math
2^2 + 3^2 + 7^2 = 3 \cdot 4^2 + 14
```

So statistics is full of right angles. The mean and the deviations are two perpendicular parts of the same list ([ST10](/tracks/statistics/st10-the-usual-distance)).

> [!PITFALL]
> $`P`$ has no inverse, unless it's the identity. A shadow doesn't tell you how high the thing was.

> [!NOTE]
> Don't simplify $`(A^T A)^{-1}`$ to $`A^{-1}(A^T)^{-1}`$. If $`A`$ isn't square, these two don't exist. And if it is, and has an inverse, then $`P = I`$: everything is in the span already.

> [!TIP]
> `projector([1, 0, 1], [0, 1, 0])` ([try it](/math#projector%28%5B1%2C%200%2C%201%5D%2C%20%5B0%2C%201%2C%200%5D%29)) builds the matrix for any span.

## Practice

Is it a projection straight onto a subspace?

1. $`\begin{bmatrix}1 & 0 \\ 0 & 0\end{bmatrix}`$
2. $`\begin{bmatrix}2 & 0 \\ 0 & 0\end{bmatrix}`$
3. $`\begin{bmatrix}1 & 1 \\ 0 & 0\end{bmatrix}`$
4. $`\frac{1}{5} \begin{bmatrix}4 & 2 \\ 2 & 1\end{bmatrix}`$

Now build some.

5. What's the matrix for the line along $`(1, 3)`$?
6. What's $`I - P`$ for problem 5?
7. The diagonal of a projection adds up to 3, and it has 8 rows. What's the dimension of the complement?
8. What does the machine for the mean make of $`(1, 5, 9)`$?
9. $`P\vec{b} = (2, 0, 1)`$. What's $`P^{10}\vec{b}`$?

:::solution Answers
1. Yes. It drops everything onto the x-axis.
2. No. Its square has a 4.
3. No. $`P^2 = P`$, but it isn't symmetric. It drops at an angle.
4. Yes. It's the shadow on $`(2, 1)`$.
5. $`\frac{1}{10} \begin{bmatrix}1 & 3 \\ 3 & 9\end{bmatrix}`$
6. $`\frac{1}{10} \begin{bmatrix}9 & -3 \\ -3 & 1\end{bmatrix}`$
7. $`5`$
8. $`(5, 5, 5)`$
9. $`(2, 0, 1)`$
:::

## Self-check

> [!CHECK]
> - What do the two marks of a projection mean?
> - What does I − P do?
> - Why is the mean a projection?

## Checkpoint

So far, there were too many equations. What if there are too few? Then choose the shortest answer: [LA58](/tracks/linear-algebra/la58-the-shortest-answer).
