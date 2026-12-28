---
title: "LA56: Any curve you like"
group: "Unit 4: Lengths and right angles"
summary: Add a column for each ingredient, and the same three steps fit parabolas, waves and house prices.
---
## What you'll learn

- how to fit a parabola or a wave to data
- what "linear" really means here
- why more columns aren't always better

## One more column

A ball flies, a price rises and falls, a plant grows and then stops. A line won't do. Try a parabola, $`y = a + bx + cx^2`$, through these points:

| $`x`$ | $`-2`$ | $`-1`$ | 0 | 1 | 2 |
|---|---|---|---|---|---|
| $`y`$ | 4 | $`-1`$ | 1 | 5 | 6 |

Each point is one equation for $`a`$, $`b`$ and $`c`$. So the matrix gets a third column, with the squares:

```math
A = \begin{bmatrix}1 & -2 & 4 \\ 1 & -1 & 1 \\ 1 & 0 & 0 \\ 1 & 1 & 1 \\ 1 & 2 & 4\end{bmatrix}
```

The rest is as before:

```math
A^T A = \begin{bmatrix}5 & 0 & 10 \\ 0 & 10 & 0 \\ 10 & 0 & 34\end{bmatrix}, \quad A^T \vec{b} = \begin{bmatrix}15 \\ 10 \\ 44\end{bmatrix}
```

The middle row says $`b = 1`$. The other two, $`5a + 10c = 15`$ and $`10a + 34c = 44`$, give $`c = 1`$ and $`a = 1`$. So the best parabola is $`y = x^2 + x + 1`$.

```graph
alt: Five points and the best parabola, y = x squared + x + 1, which runs between them.
title: The best parabola
x: -3..3
y: -2..8
xstep: 1
ystep: 1
y = x^2 + x + 1
point (-2, 4)
point (-1, -1)
point (0, 1)
point (1, 5)
point (2, 6)
```

## Linear in what?

A parabola isn't a line. So why does linear algebra work? Because the **letters that you look for** are $`a`$, $`b`$ and $`c`$, and these are only stretched and added. What stands in the columns is just numbers.

So the columns may hold whatever you like:

- $`1`$ and $`x`$ for a line
- $`1`$, $`x`$ and $`x^2`$ for a parabola
- $`1`$, $`\cos(\omega t)`$ and $`\sin(\omega t)`$ for the height of the tide, if you know how fast the wave runs
- $`1`$, the area, the number of rooms and the age for the price of a house

That last one has nothing to do with a curve any more. Each house is a row, and the best weights say what one more room is worth, if everything else stays the same.

> **If the model is a mix of known columns, least squares finds the best weights.**

It doesn't work directly for $`y = a \cdot 2^{bx}`$, because $`b`$ stands in the exponent. But sometimes a logarithm helps: $`\log_2 y = \log_2 a + bx`$ is linear in $`\log_2 a`$ and $`b`$.

## Too many columns

With as many columns as points, you hit every point ([LA44](/tracks/linear-algebra/la44-through-every-point)). The gaps are all 0. Is that the best model? Hardly. The points have errors, and a curve that follows every error will swing in between and predict nonsense.

A good test: hide some of the points, fit the curve to the others, and look at how well it does on the hidden ones. If a further column makes the gaps smaller only for the points that the curve knows, leave it out. The same thing happens when a neural network learns its examples by heart.

> [!PITFALL]
> A column that depends on the others breaks the method. If you use the area in square meters **and** in square feet, there are endlessly many best answers. Nobody can say which of the two is responsible.

> [!TIP]
> `polyfit(2, [-2, 4], [-1, -1], [0, 1], [1, 5], [2, 6])` ([try it](/math#polyfit%282%2C%20%5B-2%2C%204%5D%2C%20%5B-1%2C%20-1%5D%2C%20%5B0%2C%201%5D%2C%20%5B1%2C%205%5D%2C%20%5B2%2C%206%5D%29)) fits the parabola. For other columns, write the matrix yourself and use `leastsquares`.

## Practice

You fit $`y = a + bx + cx^2`$.

1. What's the row of the matrix for the point $`(3, 7)`$? Write it as $`(\ldots, \ldots, \ldots)`$.
2. You have 20 points. How many rows does $`A^T A`$ have?
3. What's the gap at $`(1, 5)`$ for the parabola above?
4. What do the squares of all five gaps add up to?

You fit $`y = a + bx^2`$ to $`(0, 1)`$, $`(1, 2)`$ and $`(2, 9)`$.

5. What are the two columns' dot products with themselves and each other? Write $`A^T A`$.
6. What's $`A^T \vec{b}`$?

Yes or no: can you find the best numbers with least squares directly?

7. $`y = a + b \sin x`$, for $`a`$ and $`b`$
8. $`y = \sin(ax)`$, for $`a`$
9. $`y = ax + \frac{b}{x}`$, for $`a`$ and $`b`$

:::solution Answers
1. $`(1, 3, 9)`$
2. $`3`$
3. $`2`$, because the parabola has the height 3 there.
4. $`10`$. The gaps are 1, $`-2`$, 0, 2 and $`-1`$.
5. $`\begin{bmatrix}3 & 5 \\ 5 & 17\end{bmatrix}`$
6. $`(12, 38)`$
7. Yes
8. No. $`a`$ stands inside the sine.
9. Yes. The columns are $`x`$ and $`\frac{1}{x}`$.
:::

## Self-check

> [!CHECK]
> - Why can linear algebra find a parabola?
> - What may the columns be?
> - How do you notice that a model has too many columns?

## Checkpoint

You've dropped many vectors onto many planes by now. It's time to look at the machine that does it: [LA57](/tracks/linear-algebra/la57-the-shadow-machine).
