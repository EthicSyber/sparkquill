---
title: "LA53: Straight times triangle"
group: "Unit 4: Lengths and right angles"
summary: Straighten the columns of a matrix, write down what you did, and every system becomes easy.
---
## What you'll learn

- how to write a matrix as a straight one times a triangle
- how to solve a system with it
- what the triangle says about the volume

## Straighten the columns

In [LA23](/tracks/linear-algebra/la23-take-it-apart), elimination took a matrix apart into two triangles. Straightening does it in another way. Take

```math
A = \begin{bmatrix}3 & 1 \\ 4 & 3\end{bmatrix}
```

The first column is $`(3, 4)`$, with the length 5. So the first straight direction is $`(\frac{3}{5}, \frac{4}{5})`$.

From the second column, take away its shadow: $`(1, 3) - \frac{15}{25} \cdot (3, 4) = (-\frac{4}{5}, \frac{3}{5})`$. It has the length 1 already.

So the straight columns are

```math
Q = \frac{1}{5} \begin{bmatrix}3 & -4 \\ 4 & 3\end{bmatrix}
```

## Write down the way back

How do you mix the old columns from the new ones? With right angles, the weights are dot products. The first column is 5 times the first direction. The second one is $`\frac{3}{5} + \frac{12}{5} = 3`$ times the first one plus 1 times the second one. Write these weights as columns:

```math
R = \begin{bmatrix}5 & 3 \\ 0 & 1\end{bmatrix}
```

Then $`A = QR`$:

```math
\begin{bmatrix}3 & 1 \\ 4 & 3\end{bmatrix} = \frac{1}{5} \begin{bmatrix}3 & -4 \\ 4 & 3\end{bmatrix} \begin{bmatrix}5 & 3 \\ 0 & 1\end{bmatrix}
```

Why is $`R`$ a triangle? The first old column needs only the first direction, the second one needs two, the third one three. You've built them in this order.

> **Every matrix with independent columns is** $`A = QR`$**, with orthonormal columns in** $`Q`$ **and a triangle** $`R`$**.**

## Find R quickly

Since $`Q^T Q = I`$, multiply $`A = QR`$ from the left by $`Q^T`$:

```math
R = Q^T A
```

So once you have $`Q`$, the triangle is one multiplication.

## Solve a system

$`A\vec{x} = \vec{b}`$ becomes $`QR\vec{x} = \vec{b}`$, and then

```math
R\vec{x} = Q^T \vec{b}
```

One multiplication, and a triangle that you solve from the bottom up. *For* $`\vec{b} = (5, 10)`$:

```math
Q^T \vec{b} = \frac{1}{5} \begin{bmatrix}3 & 4 \\ -4 & 3\end{bmatrix} \begin{bmatrix}5 \\ 10\end{bmatrix} = \begin{bmatrix}11 \\ 2\end{bmatrix}
```

So $`x_2 = 2`$, and $`5x_1 + 3 \cdot 2 = 11`$ gives $`x_1 = 1`$. Check it: $`3 \cdot 1 + 1 \cdot 2 = 5`$ and $`4 \cdot 1 + 3 \cdot 2 = 10`$.

For an exact square system, $`LU`$ takes only half as much work. But $`QR`$ is safer with rounded numbers, and it also helps when there's no exact answer. That's coming soon.

## The volume

$`Q`$ doesn't change any area. So the factor for the areas comes from $`R`$ alone, and that's the product of its diagonal: $`5 \cdot 1 = 5`$. And $`\det A = 3 \cdot 3 - 1 \cdot 4 = 5`$.

You can see it, too. The diagonal holds the lengths of the straightened columns. Straightening is a shear, so a crooked box becomes a straight one with the same volume, and that's length times width times height.

> [!NOTE]
> $`Q`$ doesn't have to be square. For a matrix with 100 rows and 3 independent columns, $`Q`$ has 100 rows and 3 columns, and $`R`$ is a small 3 × 3 triangle.

> [!PITFALL]
> The diagonal of $`R`$ holds the lengths, so it's positive. Some programs give you negative numbers there, because they turn a direction around. Both are right.

> [!TIP]
> `qr([[3, 1], [4, 3]])` ([try it](/math#qr%28%5B%5B3%2C%201%5D%2C%20%5B4%2C%203%5D%5D%29)) shows how the columns get straightened.

## Practice

Take $`A = \begin{bmatrix}4 & 11 \\ 3 & 2\end{bmatrix}`$.

1. How long is the first column?
2. What's the first column of $`Q`$?
3. What's the dot product of this direction with the second column of $`A`$?
4. What's left of the second column?
5. What's $`R`$?

And then:

6. Solve $`\begin{bmatrix}2 & 1 \\ 0 & 3\end{bmatrix} \vec{x} = \begin{bmatrix}7 \\ 9\end{bmatrix}`$.
7. $`Q^T \vec{b} = (8, 6)`$ and $`R = \begin{bmatrix}2 & 1 \\ 0 & 2\end{bmatrix}`$. What's $`\vec{x}`$?
8. $`R`$ has 2, 5 and 3 on its diagonal. How large is the volume of the box that the columns of $`A`$ make?
9. $`A`$ has 50 rows and 4 independent columns. How many rows does $`R`$ have?

:::solution Answers
1. $`5`$
2. $`(\frac{4}{5}, \frac{3}{5})`$
3. $`10`$, because $`\frac{44 + 6}{5} = 10`$.
4. $`(3, -4)`$
5. $`\begin{bmatrix}5 & 10 \\ 0 & 5\end{bmatrix}`$
6. $`(2, 3)`$
7. $`(2.5, 3)`$
8. $`30`$
9. $`4`$
:::

## Self-check

> [!CHECK]
> - What do Q and R hold?
> - Why is R a triangle?
> - How do you solve a system with Q and R?

## Checkpoint

So far, every system had an exact answer or none. In real life, "none" isn't good enough: [LA54](/tracks/linear-algebra/la54-no-exact-answer).
