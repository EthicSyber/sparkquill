---
title: "LA9: Only zeros?"
group: "Unit 1: Vectors and their combinations"
summary: Look for a mix that gives nothing. If only zeros do it, the vectors are independent.
---
## What you'll learn

- how to test any number of vectors for independence
- what the leading ones in the table count
- why five vectors in a room with four dimensions always depend on each other

## The test

Are $`\vec{u} = (1, 0, 1)`$, $`\vec{v} = (2, 1, 0)`$ and $`\vec{w} = (1, 1, -1)`$ independent? Look for weights with

```math
a\vec{u} + b\vec{v} + c\vec{w} = \vec{0}
```

There's one solution that always works, $`a = b = c = 0`$. It's called the trivial one. The question is if there's **another** one. The vectors go into the columns. The right side is all zeros and stays like that, so you can leave it out:

```math
\begin{bmatrix}1 & 2 & 1 \\ 0 & 1 & 1 \\ 1 & 0 & -1\end{bmatrix}
```

Take row 1 away from row 3, and then add twice row 2 to row 3:

```math
\begin{bmatrix}1 & 2 & 1 \\ 0 & 1 & 1 \\ 0 & 0 & 0\end{bmatrix}
```

Columns 1 and 2 have a leading 1, but column 3 doesn't. So $`c`$ is free. Choose $`c = 1`$. Row 2 says $`b = -1`$, and row 1 says $`a - 2 + 1 = 0`$, so $`a = 1`$:

```math
\vec{u} - \vec{v} + \vec{w} = \vec{0}
```

They're dependent, and here's the relation that proves it.

> **Write the vectors as columns and eliminate. A leading number in every column means independent. A column without one means dependent.**

## The other result

Change the last number, and take $`\vec{w} = (1, 1, 1)`$. The same moves lead to:

```math
\begin{bmatrix}1 & 2 & 1 \\ 0 & 1 & 1 \\ 0 & 0 & 2\end{bmatrix}
```

Now each column has a leading number. The last row says $`2c = 0`$, so $`c = 0`$. Then $`b = 0`$, and $`a = 0`$. Only zeros work, so the vectors are independent.

A column with a leading number is called a **pivot column**. The number of pivots is the **rank**. It counts how many of the vectors really bring something new, so it's the dimension of the span.

## More vectors than places

Each row can have only one leading number. If you have 5 vectors with 4 components each, there are 5 columns, but only 4 rows. So at least one column stays without a leading number.

> **More vectors than components are always dependent.**

That's a strong statement. Take any 4 colors: since a color has only three numbers, one of them is a mix of the others, if negative weights are allowed. Nobody has to look at the numbers for that.

The other way around, it isn't true. Two vectors in space can depend on each other, too. They only have to be parallel.

> [!TIP]
> `independent([1, 0, 1], [2, 1, 0], [1, 1, -1])` ([try it](/math#independent%28%5B1%2C%200%2C%201%5D%2C%20%5B2%2C%201%2C%200%5D%2C%20%5B1%2C%201%2C%20-1%5D%29)) does the test, and `relation([1, 0, 1], [2, 1, 0], [1, 1, -1])` ([try it](/math#relation%28%5B1%2C%200%2C%201%5D%2C%20%5B2%2C%201%2C%200%5D%2C%20%5B1%2C%201%2C%20-1%5D%29)) finds the mix that gives zero.

> [!PITFALL]
> The question isn't if zeros solve the equation. They always do. The question is if **only** zeros do.

## Practice

Are the vectors independent?

1. $`(1, 0, 2)`$, $`(0, 1, 3)`$ and $`(1, 1, 5)`$
2. $`(1, 0, 2)`$, $`(0, 1, 3)`$ and $`(1, 1, 4)`$
3. $`(1, 1, 1, 1)`$ and $`(1, 2, 3, 4)`$
4. $`(3, 1)`$, $`(4, 1)`$ and $`(5, 9)`$
5. $`(1, 2, 0)`$, $`(0, 1, 2)`$ and $`(2, 0, 1)`$

Work it out.

6. The table for 4 vectors has 3 pivots. What's the dimension of their span?
7. At most how many independent vectors can there be in $`\mathbb{R}^7`$?
8. Find the weights $`(a, b, c)`$ with $`a \cdot (1, 0, 2) + b \cdot (0, 1, 3) + c \cdot (1, 1, 5) = \vec{0}`$ and $`c = -1`$.
9. For which $`k`$ are $`(1, 0, 1)`$, $`(0, 1, 1)`$ and $`(2, 3, k)`$ dependent?

:::solution Answers
1. No. The third one is the sum of the first two.
2. Yes
3. Yes. They aren't parallel.
4. No. That's three vectors in the plane.
5. Yes. All three columns have a leading number.
6. $`3`$
7. $`7`$
8. $`(1, 1, -1)`$
9. $`5`$, because then the last one is 2 times the first one plus 3 times the second one.
:::

## Self-check

> [!CHECK]
> - What does a column without a leading number tell you?
> - Why are 5 vectors in four dimensions always dependent?
> - What does the rank count?

## Checkpoint

A relation is a mix that gives zero. In a chemistry lab, that's exactly what you need, because no atom may disappear: [LA10](/tracks/linear-algebra/la10-balance-a-reaction).
