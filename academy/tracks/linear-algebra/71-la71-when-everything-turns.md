---
title: "LA71: When everything turns"
group: "Unit 5: Eigenvalues"
summary: A machine without its own directions has complex eigenvalues, and they say how it turns.
---
## What you'll learn

- what complex eigenvalues mean
- how to read a turn and a stretch from them
- when a spiral goes in and when it goes out

## No direction left

A quarter turn to the left moves every arrow away from its line:

```math
R = \begin{bmatrix}0 & -1 \\ 1 & 0\end{bmatrix}, \quad \det(R - \lambda I) = \lambda^2 + 1
```

$`\lambda^2 + 1 = 0`$ has no real solution, just as you'd expect. But it has two complex ones, $`i`$ and $`-i`$. And multiplying by $`i`$ **is** a quarter turn ([TR67](/tracks/trigonometry/tr67-angles-add)). The equation knows what the machine does.

## Turn and stretch

The matrix

```math
\begin{bmatrix}a & -b \\ b & a\end{bmatrix}
```

does the same to the arrow $`(x, y)`$ as multiplying by $`a + bi`$ does to the number $`x + yi`$. Its eigenvalues are $`a + bi`$ and $`a - bi`$. So you can read off everything:

- it stretches by $`r = \sqrt{a^2 + b^2}`$, the size of the eigenvalue
- it turns by the angle of $`a + bi`$

Take $`A = \begin{bmatrix}1 & -1 \\ 1 & 1\end{bmatrix}`$. The eigenvalues are $`1 \pm i`$, so it turns by 45° and stretches by $`\sqrt{2}`$. After 8 steps, that's a whole turn, and 16 times the length:

```math
A^8 = \begin{bmatrix}16 & 0 \\ 0 & 16\end{bmatrix}
```

## In or out?

Every real matrix with two complex eigenvalues turns, maybe not on circles, but on ellipses. The size of the eigenvalues says where it leads:

| Size | What happens |
|---|---|
| smaller than 1 | a spiral towards zero |
| exactly 1 | round and round |
| larger than 1 | a spiral out |

Here each step turns by 30° and stretches by $`s`$:

```graph
alt: Twelve points that go around the origin, each one turned by 30 degrees and stretched by a factor from a slider.
title: Twelve steps of a turn with a stretch
size: equal
x: -5..5
y: -5..5
xstep: 1
ystep: 1
slider s = 0.9 (0.8..1.1 step 0.05)
curve (2.5*s^(6t/pi)*cos(t), 2.5*s^(6t/pi)*sin(t)) for t in 0..2pi
point (2.5, 0) "start"
point (2.5*s*cos(pi/6), 2.5*s*sin(pi/6))
point (2.5*s^2*cos(pi/3), 2.5*s^2*sin(pi/3))
point (0, 2.5*s^3)
point (2.5*s^4*cos(2pi/3), 2.5*s^4*sin(2pi/3))
point (2.5*s^5*cos(5pi/6), 2.5*s^5*sin(5pi/6))
point (-2.5*s^6, 0)
point (2.5*s^7*cos(7pi/6), 2.5*s^7*sin(7pi/6))
point (2.5*s^8*cos(4pi/3), 2.5*s^8*sin(4pi/3))
point (0, -2.5*s^9)
point (2.5*s^10*cos(5pi/3), 2.5*s^10*sin(5pi/3))
point (2.5*s^11*cos(11pi/6), 2.5*s^11*sin(11pi/6))
point (2.5*s^12, 0)
```

## Always in pairs

If all the numbers in a matrix are real, complex eigenvalues come in pairs: with $`a + bi`$, there's always $`a - bi`$. So a real matrix with 3 rows can't have only complex ones. One is left over, and it's real.

That has a nice consequence. However you turn a ball in your hands, at the end, some line through its middle is where it was before. Every turn in space has an axis, and Leonhard Euler proved it in 1775.

And foxes and rabbits? Many rabbits make many foxes, many foxes make few rabbits, few rabbits make few foxes, and then the rabbits come back. The numbers go around in a circle. Behind such cycles, there's always a pair of complex eigenvalues.

> [!PITFALL]
> Only the size decides about growing, not the real part. $`0.6 + 0.8i`$ has a real part smaller than 1, but its size is $`\sqrt{0.36 + 0.64} = 1`$, so nothing shrinks.

> [!TIP]
> `eigen([[1, -1], [1, 1]])` ([try it](/math#eigen%28%5B%5B1%2C%20-1%5D%2C%20%5B1%2C%201%5D%5D%29)) says that there are no real eigenvalues, and names the complex ones.

## Practice

1. What are the eigenvalues of $`\begin{bmatrix}2 & -3 \\ 3 & 2\end{bmatrix}`$?
2. By how much does $`\begin{bmatrix}3 & -4 \\ 4 & 3\end{bmatrix}`$ stretch?
3. The trace of a matrix is 2 and its determinant is 5. What are the eigenvalues?
4. What's the size of the eigenvalues of $`\begin{bmatrix}0.6 & -0.8 \\ 0.8 & 0.6\end{bmatrix}`$?
5. A real matrix has the eigenvalue $`4 + i`$. Which other one does it have?

Work with $`B = \begin{bmatrix}1 & -2 \\ 1 & -1\end{bmatrix}`$.

6. What's $`B^2`$?
7. After how many steps is every point back at its start?

And two more:

8. The eigenvalues are $`0.5 \pm 0.5i`$. Does the spiral go in or out?
9. Does every real 5 × 5 matrix have a real eigenvalue?

:::solution Answers
1. $`2 + 3i`$ and $`2 - 3i`$
2. $`5`$
3. $`1 + 2i`$ and $`1 - 2i`$, from $`\lambda^2 - 2\lambda + 5 = 0`$.
4. $`1`$. It's a pure turn.
5. $`4 - i`$
6. $`\begin{bmatrix}-1 & 0 \\ 0 & -1\end{bmatrix}`$
7. $`4`$, because $`B^4 = I`$.
8. In. The size is $`\sqrt{0.5}`$, and that's less than 1.
9. Yes. The complex ones come in pairs, and 5 is odd.
:::

## Self-check

> [!CHECK]
> - Why does a turn have no real eigenvalues?
> - How do you read the stretch and the angle from $`a + bi`$?
> - Why does every turn in space have an axis?

## Checkpoint

You've seen all the troubles: missing directions, complex numbers. One large family of matrices never has any of them: [LA72](/tracks/linear-algebra/la72-symmetric-means-straight).
