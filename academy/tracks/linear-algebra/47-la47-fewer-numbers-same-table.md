---
title: "LA47: Fewer numbers, same table"
group: "Unit 3: Spaces and bases"
summary: A table of low rank says the same thing over and over. Write it down once.
---
## What you'll learn

- how to write a matrix as its needed columns times a recipe
- how much space a low rank saves
- how the parts of this unit fit together

## The needed columns and a recipe

In [LA34](/tracks/linear-algebra/la34-what-can-come-out), you kept the columns that are needed and left out the others. But where does the rest go? Into a second matrix, which says how to mix it:

```math
\begin{bmatrix}1 & 2 & 0 \\ 2 & 4 & 1 \\ 3 & 6 & 1\end{bmatrix} = \begin{bmatrix}1 & 0 \\ 2 & 1 \\ 3 & 1\end{bmatrix} \begin{bmatrix}1 & 2 & 0 \\ 0 & 0 & 1\end{bmatrix}
```

Read it column by column. The middle column of the second factor is $`(2, 0)`$: "take 2 times the first needed column and nothing of the second one".

> **Every matrix is** $`A = CR`$. $`C`$ **holds the needed columns, and** $`R`$ **holds the rows of the reduced form that aren't zero.**

You have nothing more to calculate. Eliminate once, and you can read off both.

It also shows once more why rows and columns have the same rank: $`C`$ has $`r`$ columns, $`R`$ has $`r`$ rows, and it's the same $`r`$.

## Count the numbers

A matrix with $`m`$ rows and $`n`$ columns has $`m \cdot n`$ numbers. The two factors have

```math
r \cdot m + r \cdot n = r(m + n)
```

For a small matrix, you save nothing. But take a table with 1000 rows, 1000 columns and the rank 20. It has 1,000,000 numbers, and the factors have $`20 \cdot 2000 = 40000`$. That's 4%.

## A flag with rank 1

Look at a picture as a matrix, with one number for each dot. A flag with stripes has the same column again and again. So its rank is 1, no matter how large it is: one column, and one row that says how much of it.

A checkered pattern has the rank 2: there are only two different columns.

A photo has nearly the full rank, because of small irregular things like grass and grain. But it's **almost** a picture of low rank. The best approximation keeps 50 out of 1000, and you hardly see a difference. In unit 5, you'll learn how to find it.

## What do you want to watch?

A film service has a table with one row for each person and one column for each film, and the numbers are the ratings. Most fields are empty, because nobody has seen everything.

But taste isn't completely wild. If somebody likes science fiction and doesn't mind violence, you can guess a lot. So the full table should have a low rank, for example 50 directions of taste. Then you look for two thin matrices that fit the known ratings, multiply them, and the product fills in the empty fields. That's a prediction for films that nobody has rated yet.

## What this unit was about

| Question | Answer |
|---|---|
| What's lost? | the nullspace |
| What can come out? | the column space |
| What does the machine look at? | the row space |
| How do you describe a room briefly? | with a basis |
| How large is it? | its dimension |
| How do they fit together? | rank + nullity = number of columns |
| Which directions do you measure with? | the ones that make it easy |

> [!TIP]
> `cr([[1, 2, 0], [2, 4, 1], [3, 6, 1]])` ([try it](/math#cr%28%5B%5B1%2C%202%2C%200%5D%2C%20%5B2%2C%204%2C%201%5D%2C%20%5B3%2C%206%2C%201%5D%5D%29)) takes a matrix apart like this.

> [!PITFALL]
> $`C`$ comes from the matrix at the start, and $`R`$ from the table at the end. If you take both from the end, the product is wrong.

## Practice

1. $`\begin{bmatrix}2 & 6 \\ 1 & 3\end{bmatrix} = \begin{bmatrix}2 \\ 1\end{bmatrix} R`$. What's $`R`$?
2. What's $`\begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}1 & 0 & 4 \\ 0 & 1 & 2\end{bmatrix}`$?
3. What's the rank of this product?
4. A matrix has 500 rows, 200 columns and the rank 10. How many numbers do $`C`$ and $`R`$ have together?
5. And how many does the matrix have?
6. A flag has three horizontal stripes: red, white and red. What's the rank of its matrix if red is 1 and white is 0?
7. The rank of a 4 × 4 matrix is 4. How many numbers do $`C`$ and $`R`$ have together?
8. The rank of $`\begin{bmatrix}1 & 2 \\ 3 & k\end{bmatrix}`$ is 1. What's $`k`$?
9. A table of ratings has the rank 1. Person A gave $`(1, 2, 4)`$, and person B gave 2 to the first film. What did B give to the third one?

:::solution Answers
1. $`\begin{bmatrix}1 & 3\end{bmatrix}`$
2. $`\begin{bmatrix}1 & 0 & 4 \\ 0 & 1 & 2 \\ 1 & 1 & 6\end{bmatrix}`$
3. $`2`$
4. $`7000`$
5. $`100000`$
6. $`1`$. All columns are the same.
7. $`32`$, which is twice as many as before.
8. $`6`$
9. $`8`$. Row B is a multiple of row A, and it's 2 times as large.
:::

## Self-check

> [!CHECK]
> - Where do C and R come from?
> - When do you save space, and when don't you?
> - Why does a table of ratings have a low rank?

## Checkpoint

That's unit 3. You know now what a machine loses and what it reaches, you can count directions, and you can choose your own. The [practice deck](/decks/spaces-and-bases) has more problems. Most of your bases were tilted so far. In the next unit, you'll make them stand at right angles, and then you can find the best answer to a system that has no exact one. It starts with [LA48](/tracks/linear-algebra/la48-streets-at-right-angles).
