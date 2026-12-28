---
title: "LA41: The same machine in other words"
group: "Unit 3: Spaces and bases"
summary: In a basis that fits, a complicated matrix turns into a simple one.
---
## What you'll learn

- how to write a machine in another basis
- what stays the same when you do
- how this makes high powers easy

## A mirror, seen from the mirror

This matrix mirrors the plane at the line along $`(2, 1)`$:

```math
A = \frac{1}{5} \begin{bmatrix}3 & 4 \\ 4 & -3\end{bmatrix}
```

Nobody sees that from the numbers. But somebody who stands at the mirror measures "along the mirror" with $`(2, 1)`$ and "away from it" with $`(-1, 2)`$. For them, the machine is easy: the first number stays, and the second one changes its sign.

```math
B = \begin{bmatrix}1 & 0 \\ 0 & -1\end{bmatrix}
```

$`A`$ and $`B`$ are the same machine, described in two languages.

## Translate, work, translate back

Somebody who only knows the usual numbers can still use your coordinates $`\vec{c}`$:

1. Translate them: $`P\vec{c}`$
2. Let the machine work: $`AP\vec{c}`$
3. Translate back: $`P^{-1}AP\vec{c}`$

So in the new basis, the machine has the matrix

```math
B = P^{-1} A P
```

As always, you read it from right to left. Two matrices that belong together like this are called **similar**.

## An example

*What does* $`A = \begin{bmatrix}4 & 1 \\ 2 & 3\end{bmatrix}`$ *look like in the basis* $`(1, 1)`$ *and* $`(1, -2)`$*?*

There's a way without $`P`$. The columns of $`B`$ say what happens to the basis vectors, written in the basis itself.

```math
A \begin{bmatrix}1 \\ 1\end{bmatrix} = \begin{bmatrix}5 \\ 5\end{bmatrix}, \quad A \begin{bmatrix}1 \\ -2\end{bmatrix} = \begin{bmatrix}2 \\ -4\end{bmatrix}
```

The first one is just stretched by 5, and the second one by 2. So the coordinates of the results are $`(5, 0)`$ and $`(0, 2)`$:

```math
B = \begin{bmatrix}5 & 0 \\ 0 & 2\end{bmatrix}
```

In these directions, the machine only stretches.

## Powers without work

*What does* $`A`$ *make of* $`(3, 0)`$ *if you use it three times in a row?* In the new basis, $`(3, 0) = 2 \cdot (1, 1) + 1 \cdot (1, -2)`$. Each use multiplies the first part by 5 and the second one by 2, so after three times:

```math
2 \cdot 5^3 \cdot (1, 1) + 1 \cdot 2^3 \cdot (1, -2) = (258, 234)
```

A hundred times would be just as easy. How do you find such directions? That's the question of unit 5.

## What stays the same

The numbers in the matrix change, but the machine doesn't. So everything that belongs to the machine stays:

- the **determinant**, because the areas grow by the same factor: $`4 \cdot 3 - 1 \cdot 2 = 10`$, and $`5 \cdot 2 = 10`$
- the **rank** and the nullity
- the sum of the diagonal, which is called the **trace**: $`4 + 3 = 7`$, and $`5 + 2 = 7`$

> [!PITFALL]
> These three are only a quick test. If one of them is different, the matrices aren't similar. If all are the same, they may still not be: $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}`$ and $`I`$ agree in all three, but $`P^{-1}IP`$ is always $`I`$.

> [!TIP]
> `inbasis([[4, 1], [2, 3]], [[1, 1], [1, -2]])` ([try it](/math#inbasis%28%5B%5B4%2C%201%5D%2C%20%5B2%2C%203%5D%5D%2C%20%5B%5B1%2C%201%5D%2C%20%5B1%2C%20-2%5D%5D%29)) takes the matrix first and then the basis.

## Practice

1. $`A`$ stretches $`(1, 2)`$ by 3 and $`(1, 0)`$ by 7. What's its matrix in the basis $`(1, 2)`$, $`(1, 0)`$?
2. What are the trace and the determinant of $`\begin{bmatrix}5 & 2 \\ 1 & 4\end{bmatrix}`$? Write them as a pair.
3. Can $`\begin{bmatrix}5 & 2 \\ 1 & 4\end{bmatrix}`$ and $`\begin{bmatrix}6 & 0 \\ 0 & 3\end{bmatrix}`$ be similar, going by these two numbers?
4. And $`\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}`$ and $`\begin{bmatrix}1 & 0 \\ 0 & 4\end{bmatrix}`$?

Work with $`A = \begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}`$ and the basis $`(1, 1)`$, $`(1, -1)`$.

5. What's $`A`$ times $`(1, 1)`$?
6. What's $`A`$ times $`(1, -1)`$?
7. What's its matrix in this basis?
8. What are the coordinates of $`(2, 0)`$ in this basis?
9. What does $`A`$ make of $`(2, 0)`$ if you use it four times in a row?

:::solution Answers
1. $`\begin{bmatrix}3 & 0 \\ 0 & 7\end{bmatrix}`$
2. $`(9, 18)`$
3. Yes. The trace is 9 and the determinant is 18 for both.
4. No. The determinants are $`-2`$ and 4.
5. $`(3, 3)`$
6. $`(1, -1)`$. It stays as it is.
7. $`\begin{bmatrix}3 & 0 \\ 0 & 1\end{bmatrix}`$
8. $`(1, 1)`$
9. $`(82, 80)`$, from $`81 \cdot (1, 1) + (1, -1)`$.
:::

## Self-check

> [!CHECK]
> - What do the three factors of the new matrix do, from right to left?
> - Which numbers stay the same in every basis?
> - Why are powers easy if a machine only stretches?

## Checkpoint

All of this works for anything that you can add and stretch. So leave the arrows behind for a while: [LA42](/tracks/linear-algebra/la42-polynomials-are-vectors).
