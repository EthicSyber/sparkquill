---
title: "LA25: How much bigger?"
group: "Unit 2: Matrices as machines"
summary: A determinant is one number for the whole machine: how much larger things get, and if they flip.
---
## What you'll learn

- why one number works for every shape
- what the sign and a zero tell you
- how determinants act on chains, inverses and stretches

## One factor for everything

In [PC33](/tracks/precalculus/pc33-how-much-it-stretches), you saw that a matrix turns the unit square into a parallelogram with the area $`ad - bc`$. Because a grid stays a grid, every other box of the grid grows by the same factor. And any shape, even a cat, is made of lots of tiny boxes. So the determinant is one factor for all areas.

*What's the area of an ellipse that is 6 wide and 4 high?* It's a circle with the radius 1, sent through this machine:

```math
\det \begin{bmatrix}3 & 0 \\ 0 & 2\end{bmatrix} = 6
```

The circle has the area $`\pi`$, so the ellipse has $`6\pi`$. No integral, just one factor.

> **The determinant says how many times as large every area gets. In space it's every volume.**

## Sliding costs nothing

Why is it $`ad - bc`$, and not just $`ad`$? Push the top side of the parallelogram along itself. Its height stays the same, and its bottom side, too. So the area stays the same:

```graph
alt: A parallelogram with the sides (3, 0) and (k, 2). A slider moves its top side, and the determinant below stays 6.
title: Push the top, and the area stays
size: equal
x: -4..8
y: -1..4
xstep: 1
ystep: 1
slider k = 1 (-3..4 step 0.5)
polygon (0, 0) (3, 0) (3 + k, 2) (k, 2)
vector (0, 0) (3, 0) "u"
vector (0, 0) (k, 2) "v"
show "determinant" = 3*2 - k*0
```

So a shear doesn't change any area. That's the reason for the rules in the next lesson.

## The sign and the zero

- **Negative**: the machine flips the picture. A left shoe becomes a right shoe. Every mirror has the determinant $`-1`$.
- **Zero**: the machine squashes everything flat, onto a line or a point. That happens exactly when the columns depend on each other. Nothing can blow it up again, so there's no inverse.

## Chains, ways back and stretches

If $`A`$ makes areas 4 times as large, and $`B`$ makes them 3 times as large, then both together make them 12 times as large:

```math
\det(BA) = \det B \cdot \det A
```

The way back has to shrink what the machine has blown up:

```math
\det(A^{-1}) = \frac{1}{\det A}
```

And if you double **every** entry of a matrix, each side of the box gets twice as long. In the plane, the area gets $`2^2 = 4`$ times as large, and in space, the volume gets $`2^3 = 8`$ times as large. In $`n`$ dimensions:

```math
\det(cA) = c^n \det A
```

> [!PITFALL]
> $`\det(A + B)`$ isn't $`\det A + \det B`$. Take $`A = B = I`$ in the plane: $`\det(2I) = 4`$, and not 2. The determinant isn't linear.

> [!TIP]
> Type `det([[3, 1], [1, 2]])` ([try it](/math#det%28%5B%5B3%2C%201%5D%2C%20%5B1%2C%202%5D%5D%29)) and press "Draw the graph": you'll see what becomes of the unit square.

## Practice

1. $`\det A = -3`$. A shape with the area 5 goes through the machine. How large is it then?
2. What's the determinant of $`\begin{bmatrix}5 & 0 \\ 0 & 2\end{bmatrix}`$, and so the factor for the area of a circle that goes through it?
3. $`\det A = 4`$ and $`\det B = -2`$. What's $`\det(AB)`$?
4. $`\det A = 4`$. What's $`\det(A^{-1})`$?
5. $`A`$ is a 2 × 2 matrix with $`\det A = 7`$. What's $`\det(2A)`$?
6. $`A`$ is a 3 × 3 matrix with $`\det A = 7`$. What's $`\det(2A)`$?
7. What's the determinant of a shadow in the plane?
8. What's $`\det \left(\begin{bmatrix}1 & 5 \\ 0 & 1\end{bmatrix}^{20}\right)`$?
9. A triangle has the corners $`(0, 0)`$, $`(2, 1)`$ and $`(1, 3)`$. What's its area?

:::solution Answers
1. $`15`$. The sign says that it's flipped, too.
2. $`10`$
3. $`-8`$
4. $`\frac{1}{4}`$
5. $`28`$, because $`2^2 \cdot 7 = 28`$.
6. $`56`$, because $`2^3 \cdot 7 = 56`$.
7. $`0`$. Everything lands on one line.
8. $`1`$. A shear changes no area, no matter how often.
9. $`\frac{5}{2}`$, half of the parallelogram: $`2 \cdot 3 - 1 \cdot 1 = 5`$.
:::

## Self-check

> [!CHECK]
> - Why is one factor enough for all shapes?
> - What do a negative determinant and a zero tell you?
> - Why is the determinant of 2A not twice the one of A?

## Checkpoint

For a 2 × 2 matrix, you multiply crosswise. With 20 rows, the formula you know would take longer than your life. There's a way out: [LA26](/tracks/linear-algebra/la26-determinants-without-pain).
