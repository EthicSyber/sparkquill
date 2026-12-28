---
title: "LA37: Nothing disappears"
group: "Unit 3: Spaces and bases"
summary: What's lost and what comes out always add up to what went in.
---
## What you'll learn

- how the rank and the nullspace belong together
- how to use this to count solutions
- why square matrices are special

## A balance

Eliminate in any matrix, and look at its columns. Each one either has a leading 1 or it hasn't.

- A column **with** a leading 1 is needed for the column space ([LA34](/tracks/linear-algebra/la34-what-can-come-out)).
- A column **without** one gives a free letter, and so a vector of the nullspace ([LA33](/tracks/linear-algebra/la33-what-gets-lost)).

There's nothing else. The number of leading ones is the **rank**, and the dimension of the nullspace is called the **nullity**. So:

> **rank + nullity = number of columns**

In words: of all the directions that go in, some come out, and the others are lost. No direction disappears without being counted.

## Four machines

| Machine | Goes in | Comes out | Lost |
|---|---|---|---|
| A turn in the plane | 2 | 2 | 0 |
| The shadow on a line in the plane | 2 | 1 | 1 |
| Color to gray | 3 | 1 | 2 |
| Everything to zero, in space | 3 | 0 | 3 |

## What you can say without calculating

*A system with 5 letters and 3 equations, all with 0 on the right side.* The matrix has 3 rows, so the rank is at most 3. So at least $`5 - 3 = 2`$ directions are lost, and there are endlessly many solutions. You know that before you've seen a single number.

*A machine from* $`\mathbb{R}^3`$ *to* $`\mathbb{R}^2`$*.* It must lose at least one direction. That's why no flat photo can keep all of space: with one eye closed, you can't tell a small thing nearby from a large one far away.

*A machine from* $`\mathbb{R}^2`$ *to* $`\mathbb{R}^3`$*.* The rank is at most 2, so it can't fill space.

## Square matrices

If as many numbers come out as go in, something special happens. For $`n`$ rows and $`n`$ columns:

```math
\text{nullity} = n - \text{rank}
```

So "nothing gets lost" and "everything can be reached" are the same thing. If one of them is true, you get the other one for free. That's the reason behind the six lines from [LA24](/tracks/linear-algebra/la24-run-it-backwards).

## Chains

Put two machines in a row. What the first one has lost, the second one can't bring back. So the rank of a product is never larger than the rank of each part. A chain is as thin as its thinnest part:

```math
\begin{bmatrix}1 \\ 2 \\ 3\end{bmatrix} \begin{bmatrix}1 & 1 & 1\end{bmatrix} = \begin{bmatrix}1 & 1 & 1 \\ 2 & 2 & 2 \\ 3 & 3 & 3\end{bmatrix}
```

Three numbers go in, get squeezed into one, and are spread over three again. The product has 9 entries, but its rank is only 1.

> [!PITFALL]
> It's the number of **columns**, not of rows. The columns count what goes in, and the balance is about what happens to the input.

> [!TIP]
> `nullity([[1, 2, 1, 4], [1, 2, 2, 7]])` ([try it](/math#nullity%28%5B%5B1%2C%202%2C%201%2C%204%5D%2C%20%5B1%2C%202%2C%202%2C%207%5D%5D%29)) counts what's lost, and `rank` counts what comes out.

## Practice

1. A matrix has 9 columns and the rank 6. What's the dimension of its nullspace?
2. A matrix has 4 rows and 7 columns. At least how many directions get lost?
3. A matrix has 7 rows and 4 columns, and nothing gets lost. What's its rank?
4. A machine takes 5 numbers and loses 5 directions. What's its rank?
5. A 6 × 6 matrix has the determinant 0. At most how large is its rank?

What's the rank?

6. $`\begin{bmatrix}1 & 2 & 3 \\ 2 & 4 & 6\end{bmatrix}`$
7. $`\begin{bmatrix}1 & 0 & 2 \\ 0 & 1 & 1 \\ 1 & 1 & 3\end{bmatrix}`$

Yes or no?

8. $`A`$ is square, and $`A\vec{x} = \vec{0}`$ has only one solution. Does $`A\vec{x} = \vec{b}`$ have a solution for every $`\vec{b}`$?
9. $`A`$ has the rank 2 and $`B`$ has the rank 5. Can $`AB`$ have the rank 3?

:::solution Answers
1. $`3`$
2. $`3`$. The rank is at most 4.
3. $`4`$
4. $`0`$. It sends everything to zero.
5. $`5`$
6. $`1`$
7. $`2`$. Row 3 is the sum of the other two.
8. Yes
9. No. It's at most 2.
:::

## Self-check

> [!CHECK]
> - Why does each column count either for the rank or for the nullspace?
> - Why does a system with more letters than equations never have exactly one solution?
> - What's special about square matrices?

## Checkpoint

So far, it was all about the columns. The rows have a room of their own, and it stands at a right angle to what gets lost: [LA38](/tracks/linear-algebra/la38-four-rooms).
