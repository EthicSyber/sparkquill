---
title: "LA0: A list with a meaning"
group: "Unit 1: Vectors and their combinations"
summary: A vector is a row of numbers where every place has its own meaning.
---
## What you'll learn

- what a vector is, and what it can stand for
- what its dimension is
- when two vectors are equal

## Three numbers for a color

Every dot on your screen is a mix of red, green and blue. Each of them gets a number from 0 (off) to 255 (as bright as possible). This is a warm orange:

```math
(255, 140, 0)
```

The first number is always red, the second one green, and the third one blue. That's the whole idea of a **vector**: a list of numbers in a fixed order, where every place has a meaning.

> **A vector is a list of numbers. The order counts, because every place stands for something.**

$`(255, 140, 0)`$ is orange, and $`(0, 140, 255)`$ is a bright blue. The same numbers, but another color.

## They're everywhere

| Vector | What its places mean |
|---|---|
| $`(3, -2)`$ | steps to the right and steps up |
| $`(52.5, 13.4)`$ | latitude and longitude of a city |
| $`(5, 1, 4, 2, 5)`$ | how many stars you gave to five movies |
| $`(200, 2, 100, 2)`$ | grams of flour, eggs, milliliters of milk, spoons of sugar |

In [TR57](/tracks/trigonometry/tr57-arrows), a vector was an arrow with two numbers, and in [PC22](/tracks/precalculus/pc22-arrows-in-space) one with three. Now there can be as many as you like. A small photo with 1000 dots is a vector with 3000 numbers. A computer that works with language turns each word into a vector with hundreds of numbers, and words with a similar meaning get similar vectors.

You can't draw an arrow in 3000 directions. But you can calculate with it exactly like with an arrow in the plane, and that's what this track is about. It's called **linear algebra**, and it's the math behind search engines, 3D games, quantum physics and artificial intelligence.

## The words you need

- A number in the list is called a **component** or an entry.
- The number of components is the **dimension** of the vector. The orange has the dimension 3.
- All vectors with $`n`$ real numbers together are called $`\mathbb{R}^n`$. You say "R n". The plane is $`\mathbb{R}^2`$, and space is $`\mathbb{R}^3`$.
- The vector with only zeros is the **zero vector**, $`\vec{0}`$. As a color, it's black.
- A plain number is called a **scalar**, when you want to tell it apart from a vector.

A vector can be written as a row or as a column. It's the same vector, and you take whatever is easier to read:

```math
\vec{v} = (2, 0, 5) = \begin{bmatrix}2 \\ 0 \\ 5\end{bmatrix}
```

Columns are useful as soon as a matrix comes along. On the site, type a vector in square brackets: `[2, 0, 5]`.

## When are they equal?

Two vectors are equal if they have the same dimension and **all** their components are equal, place by place. So one equation between vectors is several equations at once:

```math
(x, y + 1, 4) = (3, 6, 4)
```

says that $`x = 3`$ and $`y + 1 = 6`$, so $`y = 5`$.

> [!PITFALL]
> $`(1, 2)`$ and $`(1, 2, 0)`$ aren't equal. One is in the plane, and the other one is in space. You can't add them either.

## Practice

1. Which dimension does $`(4, 0, 0, 7, 1)`$ have?
2. What's the third component of $`(9, -2, 6, 1)`$?
3. Is $`(1, 2, 3)`$ equal to $`(3, 2, 1)`$?
4. Find $`x`$ if $`(x, 8) = (5, 8)`$.
5. Find $`y`$ if $`(2, 3y) = (2, 12)`$.
6. A photo is 40 dots wide and 30 dots high, and every dot has three numbers for its color. Which dimension does the vector of the photo have?
7. Write the zero vector of $`\mathbb{R}^3`$.
8. A recipe is (flour, eggs, milk). A cake needs 3 eggs, 250 grams of flour and no milk. Write it as a vector.
9. For which $`t`$ is $`(t^2, t) = (9, -3)`$?

:::solution Answers
1. $`5`$
2. $`6`$
3. No. The order counts.
4. $`5`$
5. $`4`$
6. $`3600`$, because $`40 \cdot 30 \cdot 3 = 3600`$.
7. $`(0, 0, 0)`$
8. $`(250, 3, 0)`$. The order is fixed, no matter how the sentence says it.
9. $`-3`$. With $`t = 3`$, only the first component would fit.
:::

## Self-check

> [!CHECK]
> - What makes a vector more than just a few numbers?
> - What does the dimension of a vector tell you?
> - When are two vectors equal?

## Checkpoint

A list of numbers alone isn't worth much. It gets interesting when you calculate with it, and you only need two moves: [LA1](/tracks/linear-algebra/la01-add-and-stretch).
