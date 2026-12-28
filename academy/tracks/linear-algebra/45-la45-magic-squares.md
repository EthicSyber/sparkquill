---
title: "LA45: Magic squares"
group: "Unit 3: Spaces and bases"
summary: The sum of two magic squares is magic again. So they form a space, and you can count its dimension.
---
## What you'll learn

- why magic squares form a space
- how to find its dimension and a basis
- how to build every 3 × 3 magic square

## The turtle's square

In a **magic square**, all rows, all columns and both diagonals have the same sum. The most famous one is Chinese, and in the legend, a turtle carried it out of a river:

```math
\begin{bmatrix}4 & 9 & 2 \\ 3 & 5 & 7 \\ 8 & 1 & 6\end{bmatrix}
```

Each row adds up to 15, and so do the columns and the diagonals.

Now forget that the numbers should be 1 to 9. Allow any numbers, also negative ones and fractions. Then add two magic squares, or stretch one. The sums stay equal! And the square with nine zeros is magic, too. So:

> **All 3 × 3 magic squares are a subspace of the space of all 3 × 3 matrices.**

That one has the dimension 9. What's the dimension of the magic ones?

## What the middle knows

Call the common sum $`s`$. Add up the four lines through the middle: the middle row, the middle column and both diagonals. That's $`4s`$. In it, you've counted each of the nine fields once, and the middle one three times more. All nine fields together are three rows, so $`3s`$. This gives

```math
4s = 3s + 3m
```

So $`s = 3m`$: **the sum is always three times the middle.** With 5 in the middle, it's 15.

## Free choices

So start with the middle, $`m`$. With each field that you choose, others are settled, because the lines have to add up. It turns out that two more choices are enough, and then everything else follows:

```math
\begin{bmatrix}m - b & m + a + b & m - a \\ m - a + b & m & m + a - b \\ m + a & m - a - b & m + b\end{bmatrix}
```

Check a row: $`(m - b) + (m + a + b) + (m - a) = 3m`$. The other rows, the columns and the diagonals work the same way.

Three free numbers, so **the dimension is 3**. A basis comes from choosing one letter as 1 and the others as 0:

```math
\begin{bmatrix}1 & 1 & 1 \\ 1 & 1 & 1 \\ 1 & 1 & 1\end{bmatrix}, \quad \begin{bmatrix}0 & 1 & -1 \\ -1 & 0 & 1 \\ 1 & -1 & 0\end{bmatrix}, \quad \begin{bmatrix}-1 & 1 & 0 \\ 1 & 0 & -1 \\ 0 & -1 & 1\end{bmatrix}
```

The turtle's square has the coordinates $`m = 5`$, $`a = 3`$ and $`b = 1`$. Nine numbers, but three say it all.

## With a matrix

You can also find the dimension by calculating. The nine fields are nine letters. "This line has the same sum as the first row" is an equation with 0 on the right side, and there are 7 other lines. So the magic squares are the nullspace of a matrix with 7 rows and 9 columns.

The dimension is 3, so the rank is $`9 - 3 = 6`$. One of the 7 equations is a mix of the others. It's hard to see which one, but the rank knows that it's there.

For 4 × 4 squares, the same way gives the dimension 8. That's why there are so many more of them.

> [!TIP]
> Do you want to surprise somebody with a magic square for their birthday? Choose the middle as a third of the sum that you want, and then any two numbers $`a`$ and $`b`$.

> [!PITFALL]
> The magic squares with the sum 15 are **not** a subspace. Two of them add up to a square with the sum 30.

## Practice

1. A 3 × 3 magic square has the sum 42. What's in the middle?
2. The middle is 10, $`a = 4`$ and $`b = 1`$. What's in the top row? Write it as $`(\ldots, \ldots, \ldots)`$.
3. And in the bottom row?
4. A magic square has the top row $`(4, 3, 8)`$. What's in the middle?
5. What's in the bottom right corner of it?
6. A magic square has the sum 12, and another one has the sum 30. What's the sum of the first one plus twice the second one?
7. A magic square has a 0 in the middle. What's the sum of its first row?
8. What's the dimension of the space of all 3 × 3 magic squares with a 0 in the middle?
9. Is the turtle's square times 0 magic?

:::solution Answers
1. $`14`$
2. $`(9, 15, 6)`$
3. $`(14, 5, 11)`$
4. $`5`$, a third of 15.
5. $`6`$, because the diagonal has to add up to 15, too.
6. $`72`$
7. $`0`$
8. $`2`$. Only $`a`$ and $`b`$ are free.
9. Yes. It's the zero vector of this space.
:::

## Self-check

> [!CHECK]
> - Why do the magic squares form a subspace?
> - Why is the sum three times the middle?
> - How do you read off the dimension from the form with letters?

## Checkpoint

A nullspace can do something useful as well. It finds the mistake in a message, and repairs it: [LA46](/tracks/linear-algebra/la46-a-code-that-heals).
