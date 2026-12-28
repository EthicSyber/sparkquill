---
title: "LA76: Just keep multiplying"
group: "Unit 5: Eigenvalues"
summary: Use a machine again and again, and the most important direction shows up on its own.
---
## What you'll learn

- how to find the largest eigenvalue by multiplying
- how fast that works
- how a computer finds all the others

## Take any arrow

In the long run, the largest eigenvalue wins ([LA67](/tracks/linear-algebra/la67-a-thousand-steps-at-once)). So don't look for it. Let it come to you.

Take $`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$ and any start, for example $`(1, 0)`$. In each step:

1. Use the machine.
2. Divide by the largest number, so that the arrow stays short. Write this number down.

```math
\begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix} \begin{bmatrix}1 \\ 0\end{bmatrix} = \begin{bmatrix}4 \\ 2\end{bmatrix} = 4 \begin{bmatrix}1 \\ 0.5\end{bmatrix}
```

```math
\begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix} \begin{bmatrix}1 \\ 0.5\end{bmatrix} = \begin{bmatrix}4.5 \\ 3.5\end{bmatrix} \approx 4.5 \begin{bmatrix}1 \\ 0.778\end{bmatrix}
```

| Step | Arrow | Factor |
|---|---|---|
| 0 | $`(1, 0)`$ | |
| 1 | $`(1, 0.5)`$ | 4 |
| 2 | $`(1, 0.778)`$ | 4.5 |
| 3 | $`(1, 0.907)`$ | 4.778 |
| 4 | $`(1, 0.962)`$ | 4.907 |

The arrow turns to $`(1, 1)`$, and the factor gets closer to 5. That's the eigenvector and its eigenvalue, found without any equation. This is the **power method**.

```graph
alt: The first five arrows of the power method: (1, 0), (1, 0.5), (1, 0.778), (1, 0.907) and (1, 0.962). They turn towards the dashed line y = x.
title: The arrow turns into the right direction
size: equal
x: -0.3..1.6
y: -0.3..1.3
xstep: 0.5
ystep: 0.5
dashed line (0, 0) (1, 1)
vector (0, 0) (1, 0) "0"
vector (0, 0) (1, 0.5) "1"
vector (0, 0) (1, 0.778) "2"
vector (0, 0) (1, 0.907) "3"
vector (0, 0) (1, 0.962)
```

## How fast?

The start is a mix of all directions. In each step, the best one grows by $`\lambda_1`$, and the second best by $`\lambda_2`$. So the unwanted rest shrinks by

```math
\dfrac{|\lambda_2|}{|\lambda_1|}
```

Here that's $`\frac{2}{5} = 0.4`$, and after 10 steps, almost nothing is left: $`0.4^{10} \approx 0.0001`$. If the two are 100 and 99, it takes hundreds of steps.

What if the start has nothing of the best direction in it? That hardly ever happens with a random start. And even then, small rounding errors bring in a little of it.

## The smallest, and any other

- **The smallest one**: $`A^{-1}`$ has the same directions, and its eigenvalues are $`\frac{1}{\lambda}`$. The smallest one becomes the largest. So use $`A^{-1}`$ again and again. That's how you find the slow modes of a bridge.
- **The one near a number** $`s`$: do the same with $`A - sI`$. Its eigenvalues are $`\lambda - s`$, so the one closest to $`s`$ becomes the smallest.

## All of them at once

How does your computer find all eigenvalues? It splits the matrix into a straight one and a triangle ([LA53](/tracks/linear-algebra/la53-straight-times-triangle)), and multiplies them in the wrong order:

```math
A = QR, \quad A_1 = RQ
```

$`A_1 = Q^T A Q`$, so it's the same machine in another basis, with the same eigenvalues. Do that again and again, and the numbers below the diagonal get smaller and smaller. In the end, there's a triangle, and the eigenvalues stand on its diagonal. This **QR algorithm** from around 1960 is one of the most important ones of the 20th century.

> [!PITFALL]
> If the two largest eigenvalues have the same size, for example 3 and $`-3`$ or a complex pair, the power method never settles down. The arrow jumps or turns for ever.

> [!TIP]
> `powermethod([[4, 1], [2, 3]], [1, 0], 10)` ([try it](/math#powermethod%28%5B%5B4%2C%201%5D%2C%20%5B2%2C%203%5D%5D%2C%20%5B1%2C%200%5D%2C%2010%29)) shows every step in a table.

## Practice

Work with $`A = \begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}`$ and the start $`(1, 0)`$.

1. What does $`A`$ make of it?
2. Divide by the largest number. What's the arrow?
3. What does $`A`$ make of this arrow?
4. What's the factor of this second step?
5. Which number do the factors get close to?

And in general:

6. The eigenvalues are 10 and 9. By which factor does the unwanted rest shrink in each step?
7. The eigenvalues of $`A`$ are 5 and 2. What's the largest eigenvalue of $`A^{-1}`$?
8. The eigenvalues of $`A`$ are 5 and 2. Which one does the power method find with $`A - 6I`$?
9. The eigenvalues are 3 and $`-3`$. Does the power method settle down?

:::solution Answers
1. $`(2, 1)`$
2. $`\left(1, \frac{1}{2}\right)`$
3. $`\left(\frac{5}{2}, 2\right)`$
4. $`\frac{5}{2}`$
5. $`3`$
6. $`0.9`$. That's slow.
7. $`\frac{1}{2}`$
8. $`2`$. The eigenvalues of $`A - 6I`$ are $`-1`$ and $`-4`$, and $`-4`$ has the larger size.
9. No. Neither of the two wins.
:::

## Self-check

> [!CHECK]
> - Why does the arrow turn to the eigenvector with the largest eigenvalue?
> - Why do you divide in each step?
> - How do you find the smallest eigenvalue?

## Checkpoint

Eigenvalues need a square matrix. But most tables aren't square. There's something even better that works for all of them: [LA77](/tracks/linear-algebra/la77-turn-stretch-turn).
