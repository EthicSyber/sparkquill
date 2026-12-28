---
title: "LA16: A machine for vectors"
group: "Unit 2: Matrices as machines"
summary: A vector goes in, and a mix of the columns comes out.
---
## What you'll learn

- what a matrix does with a vector
- why the result is a mix of the columns
- how many numbers go in, and how many come out

## A kitchen on one page

A small kitchen makes pizza and pasta. In units of 100 grams, this is what one portion needs:

| | Pizza | Pasta |
|---|---|---|
| Flour | 3 | 2 |
| Cheese | 2 | 1 |
| Tomatoes | 1 | 3 |

Somebody orders 4 pizzas and 5 pastas. What does the kitchen need? 4 times the first column, and 5 times the second one:

```math
4 \cdot \begin{bmatrix}3 \\ 2 \\ 1\end{bmatrix} + 5 \cdot \begin{bmatrix}2 \\ 1 \\ 3\end{bmatrix} = \begin{bmatrix}22 \\ 13 \\ 19\end{bmatrix}
```

That's a linear combination, as in [LA3](/tracks/linear-algebra/la03-mix-it). And it's the same as a matrix times a vector:

```math
\begin{bmatrix}3 & 2 \\ 2 & 1 \\ 1 & 3\end{bmatrix} \begin{bmatrix}4 \\ 5\end{bmatrix} = \begin{bmatrix}22 \\ 13 \\ 19\end{bmatrix}
```

So the table is a **machine**. An order goes in, and a shopping list comes out. Tomorrow another order goes in, and the machine stays the same.

> **A matrix times a vector is a mix of its columns. The vector holds the weights.**

## Two ways to get the same numbers

In [PC31](/tracks/precalculus/pc31-rows-times-columns), you took a row times a column. The first row says $`3 \cdot 4 + 2 \cdot 5 = 22`$, so that's all the flour. Both ways do the same multiplications, only in another order.

- **By rows**: one number of the result at a time. That's quick when you do it by hand.
- **By columns**: the whole result at once, as a mix. That shows what's going on, and this track uses it most of the time.

## What fits into the machine?

The matrix has 2 columns, so it takes vectors with 2 numbers. It has 3 rows, so vectors with 3 numbers come out. A machine with $`m`$ rows and $`n`$ columns takes a vector from $`\mathbb{R}^n`$ and gives you one from $`\mathbb{R}^m`$.

> [!PITFALL]
> The size says "rows × columns", but the input belongs to the **columns**. A 3 × 2 matrix takes 2 numbers and returns 3, so read its size from right to left.

## Old questions, new words

With the matrix $`A`$, everything from unit 1 fits into one short line: $`A\vec{x} = \vec{b}`$.

- Which $`\vec{b}`$ can come out at all? Exactly the vectors in the span of the columns ([LA6](/tracks/linear-algebra/la06-everything-you-can-reach)).
- Which input gives $`\vec{b}`$? That's the search for the weights ([LA4](/tracks/linear-algebra/la04-find-the-right-mix)).
- Can two different inputs give the same output? Only if the columns depend on each other ([LA8](/tracks/linear-algebra/la08-one-too-many)).

> [!TIP]
> `use([[3, 2], [2, 1], [1, 3]], [4, 5])` ([try it](/math#use%28%5B%5B3%2C%202%5D%2C%20%5B2%2C%201%5D%2C%20%5B1%2C%203%5D%5D%2C%20%5B4%2C%205%5D%29)) shows the mix of the columns, and `matmul` with the same numbers goes row by row.

## Practice

Which vector comes out?

1. $`\begin{bmatrix}2 & 1 \\ 0 & 3\end{bmatrix} \begin{bmatrix}4 \\ 1\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 0 & 2 \\ 3 & 1 & 0\end{bmatrix} \begin{bmatrix}1 \\ 5 \\ 2\end{bmatrix}`$
3. $`\begin{bmatrix}4 & 7 \\ 5 & 8 \\ 6 & 9\end{bmatrix} \begin{bmatrix}0 \\ 1\end{bmatrix}`$
4. The kitchen gets an order for 1 pizza and 6 pastas. Write (flour, cheese, tomatoes).

Think about the machine.

5. A matrix has 5 rows and 3 columns. How many numbers go in, and how many come out? Write (in, out).
6. What does a machine with 2 rows and 7 columns make of the zero vector?
7. Which input does $`\begin{bmatrix}1 & 2 \\ 3 & 4\end{bmatrix}`$ turn into $`(5, 11)`$?
8. A machine makes $`(a + b, c)`$ out of $`(a, b, c)`$. What's the first row of its matrix?
9. The columns of a matrix are $`(1, 2)`$ and $`(2, 4)`$. Can $`(3, 5)`$ come out?

:::solution Answers
1. $`(9, 3)`$
2. $`(5, 8)`$
3. $`(7, 8, 9)`$, simply the second column.
4. $`(15, 8, 19)`$
5. $`(3, 5)`$
6. $`(0, 0)`$. Zero times each column, and it returns 2 numbers.
7. $`(1, 2)`$
8. $`(1, 1, 0)`$
9. No. All outputs lie on the line of $`(1, 2)`$.
:::

## Self-check

> [!CHECK]
> - What are the weights in a matrix times a vector, and what gets mixed?
> - How do you see from the size what goes in and what comes out?
> - Which outputs are possible?

## Checkpoint

There are many machines for vectors, and only some of them are matrices. How do you recognize those? [LA17](/tracks/linear-algebra/la17-what-makes-it-linear).
