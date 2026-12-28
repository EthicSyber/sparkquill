---
title: "LA34: What can come out"
group: "Unit 3: Spaces and bases"
summary: The outputs of a machine fill a room of their own, and a few of the columns are enough to build it.
---
## What you'll learn

- what the column space is
- which columns you can leave out
- how to describe the column space with an equation

## All the outputs

A matrix times a vector is a mix of its columns ([LA16](/tracks/linear-algebra/la16-a-machine-for-vectors)). So all the outputs together are the span of the columns. That's the **column space**.

> **The system** $`A\vec{x} = \vec{b}`$ **has a solution exactly when** $`\vec{b}`$ **is in the column space of** $`A`$.

Here's a machine that takes 3 numbers and returns 3:

```math
A = \begin{bmatrix}1 & 2 & 0 \\ 2 & 4 & 1 \\ 3 & 6 & 1\end{bmatrix}
```

Can it reach everything in space? Look at the columns. The second one is twice the first one, so it brings nothing new.

## Which columns can go?

Here you see it at once. In general, eliminate:

```math
\begin{bmatrix}1 & 2 & 0 \\ 0 & 0 & 1 \\ 0 & 0 & 0\end{bmatrix}
```

The leading ones are in columns 1 and 3. So columns 1 and 3 **of the matrix at the start** are enough: $`(1, 2, 3)`$ and $`(0, 1, 1)`$. The column space is a plane.

Why does it work? Row moves change the columns, but they never change the relations between them. In the table at the end, column 2 is twice column 1, and so it was at the start. A column without a leading 1 is a mix of the ones before it, and its numbers are the weights.

> **Columns with a leading 1 are needed. The others can go.**

> [!PITFALL]
> Take the columns from the matrix at the **start**, and not from the table at the end. There, column 1 is $`(1, 0, 0)`$, and that isn't even in the column space.

## An equation for the outputs

Which $`(x, y, z)`$ can come out? Both columns fit into $`z = x + y`$:

```math
1 + 2 = 3, \quad 0 + 1 = 1
```

And so do all their mixes. How do you find such an equation? Eliminate with letters on the right side, as in [LA7](/tracks/linear-algebra/la07-in-or-out). The row that has only zeros on the left says what the right side has to fulfill.

So $`(1, 1, 2)`$ can come out, but $`(1, 1, 5)`$ can't. If somebody measures $`(1, 1, 2.1)`$ in an experiment, there's no exact solution, only a best one. In unit 4, you'll find it.

## Three machines

| Machine | What can come out |
|---|---|
| A turn in the plane | the whole plane |
| The shadow on a line | only this line |
| $`\begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix}`$ | the plane $`z = x + y`$ in space |

> [!TIP]
> `colspace([[1, 2, 0], [2, 4, 1], [3, 6, 1]])` ([try it](/math#colspace%28%5B%5B1%2C%202%2C%200%5D%2C%20%5B2%2C%204%2C%201%5D%2C%20%5B3%2C%206%2C%201%5D%5D%29)) does it with every step, and `basis` does the same for a list of vectors.

## Practice

For problems 1 to 4, use the matrix $`\begin{bmatrix}1 & 3 & 1 \\ 2 & 6 & 3\end{bmatrix}`$.

1. After eliminating, which column has no leading 1?
2. Column 2 is a multiple of column 1. Which number do you multiply by?
3. Does its column space fill the whole plane?
4. Is $`(100, -7)`$ in its column space?

Now $`B = \begin{bmatrix}1 & 0 \\ 0 & 1 \\ 2 & 3\end{bmatrix}`$.

5. Which $`k`$ puts $`(4, 1, k)`$ into the column space of $`B`$?
6. Is $`(1, 1, 6)`$ in it?
7. What does $`B`$ make of $`(5, -2)`$?

And two more.

8. A matrix has 4 rows and 6 columns, and 3 leading ones. How many columns can you leave out?
9. The columns of a matrix are $`(1, 1, 0)`$, $`(0, 1, 1)`$ and $`(1, 2, 1)`$. Which column is a mix of the ones before it?

:::solution Answers
1. $`2`$
2. $`3`$
3. Yes. $`(1, 2)`$ and $`(1, 3)`$ aren't parallel.
4. Yes. In the whole plane, everything is.
5. $`11`$, because $`4 \cdot 2 + 1 \cdot 3 = 11`$.
6. No. It would have to be 5 at the end.
7. $`(5, -2, 4)`$
8. $`3`$
9. $`3`$. It's the sum of the other two.
:::

## Self-check

> [!CHECK]
> - What does the column space have to do with solving a system?
> - Which columns do you keep, and from which table?
> - Why do row moves not change the relations between the columns?

## Checkpoint

You keep running into the same idea: enough vectors, but none too many. It deserves a name: [LA35](/tracks/linear-algebra/la35-just-enough).
