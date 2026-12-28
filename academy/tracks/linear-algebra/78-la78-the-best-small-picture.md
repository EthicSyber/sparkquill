---
title: "LA78: The best small picture"
group: "Unit 5: Eigenvalues"
summary: Keep the largest singular values, throw away the rest, and nobody can do better with so few numbers.
---
## What you'll learn

- how to write a matrix as a sum of simple pieces
- how to find the best matrix of low rank
- what it's used for, from photos to films

## One piece after the other

$`A = USV^T`$ can also be written as a sum. Each singular value brings one piece, a column times a row:

```math
A = \sigma_1 \vec{u}_1 \vec{v}_1^T + \sigma_2 \vec{u}_2 \vec{v}_2^T + \ldots
```

For the matrix from [LA77](/tracks/linear-algebra/la77-turn-stretch-turn):

```math
\begin{bmatrix}3 & 0 \\ 4 & 5\end{bmatrix} = \begin{bmatrix}1.5 & 1.5 \\ 4.5 & 4.5\end{bmatrix} + \begin{bmatrix}1.5 & -1.5 \\ -0.5 & 0.5\end{bmatrix}
```

Each piece has the rank 1: all its columns point in the same direction. The first one is the large one, with $`\sigma_1^2 = 45`$. The second one has only $`\sigma_2^2 = 5`$.

What if you keep only the first piece? Then you've replaced the matrix by one of rank 1. In a picture, you've dropped its columns onto one line:

```graph
alt: The two columns of the matrix as points, (3, 4) and (0, 5), a line through the origin that can be turned, and the way from each point straight to the line. The sum of the squares of these ways is shown.
title: Turn the line until the gaps are smallest
size: equal
x: -2..8
y: -1..7
xstep: 1
ystep: 1
drag D = (2, 2) step 0.5
line (0, 0) D
point (3, 4)
point (0, 5)
dashed segment (3, 4) ((3*D_x + 4*D_y)/(D_x^2 + D_y^2)*D_x, (3*D_x + 4*D_y)/(D_x^2 + D_y^2)*D_y)
dashed segment (0, 5) (5*D_y/(D_x^2 + D_y^2)*D_x, 5*D_y/(D_x^2 + D_y^2)*D_y)
show "squares of the gaps" = 50 - ((3*D_x + 4*D_y)^2 + 25*D_y^2)/(D_x^2 + D_y^2)
```

The smallest value is 5, for a line along $`(1, 3)`$. And that's $`\sigma_2^2`$.

> **Keep the $`k`$ largest singular values, and you have the best matrix with the rank $`k`$. The squares of all the gaps add up to the squares of the singular values that you left out.**

Carl Eckart and Gale Young proved it in 1936. All the squares together are $`3^2 + 4^2 + 5^2 = 50`$, and $`45 + 5 = 50`$. So the first piece keeps 90%.

## Photos

A gray photo with 1000 × 1000 dots is a matrix with a million numbers. Neighboring dots are alike, so the singular values fall quickly. Keep 50 pieces. Each one needs a column, a row and a number:

```math
50 \cdot (1000 + 1000 + 1) = 100050
```

That's a tenth, and you hardly see a difference. This is what [LA47](/tracks/linear-algebra/la47-fewer-numbers-same-table) promised: how to find the best approximation.

## Films, words and noise

- **Films**: in the table of people and ratings, each piece is a direction of taste. The first few say what most people like, and with them, you can guess the ratings that are missing.
- **Texts**: count how often each word stands in each text. The first pieces are topics. Texts about the same thing end up close together, even if they use different words.
- **Noise**: the signal is in the few large pieces, and the noise is spread over all of them. Leave out the small ones, and the picture gets cleaner.
- **Neural networks**: large ones have tables with billions of numbers. When people teach them something new, they often change them only by a matrix of low rank, because that's enough and needs a small part of the memory.

> [!PITFALL]
> "Best" means the smallest squares of the gaps. That's not always what your eyes or your customers care about. A face with a small error in every dot looks fine, but one with a missing eye doesn't, even if the squares are the same.

> [!TIP]
> `lowrank([[3, 0], [4, 5]], 1)` ([try it](/math#lowrank%28%5B%5B3%2C%200%5D%2C%20%5B4%2C%205%5D%5D%2C%201%29)) finds the best matrix with the rank 1, and says how much it keeps.

## Practice

$`B = \begin{bmatrix}2 & 2 \\ -1 & 1\end{bmatrix}`$ has $`\sigma_1^2 = 8`$ with $`(1, 1)`$ and $`\sigma_2^2 = 2`$ with $`(1, -1)`$.

1. What's the best matrix with the rank 1?
2. What do the squares of the gaps add up to?
3. How many percent does it keep?

A matrix has the singular values 10, 5 and 1.

4. What do the squares of all its numbers add up to?
5. You keep two pieces. What do the squares of the gaps add up to?
6. How many percent does the first piece alone keep? Round to one decimal.

And a few more:

7. What's the column $`(1, 2)`$ times the row $`(3, 4)`$?
8. How many numbers do you need for 20 pieces of a photo with 600 × 400 dots?
9. A matrix has the rank 3. How large is the gap if you keep 3 pieces?

:::solution Answers
1. $`\begin{bmatrix}2 & 2 \\ 0 & 0\end{bmatrix}`$
2. $`2`$
3. $`80`$, because $`\frac{8}{10} = 0.8`$.
4. $`126`$
5. $`1`$
6. $`79.4`$
7. $`\begin{bmatrix}3 & 4 \\ 6 & 8\end{bmatrix}`$
8. $`20020`$, from $`20 \cdot (600 + 400 + 1)`$. The photo has 240,000.
9. $`0`$
:::

## Self-check

> [!CHECK]
> - What does one piece of the sum look like?
> - How do you know how large the error will be, before you calculate it?
> - Why can photos be stored with few pieces?

## Checkpoint

One lesson is left. It uses everything: means, right angles, symmetric matrices, eigenvalues and low rank. [LA79](/tracks/linear-algebra/la79-the-widest-direction)
