---
title: "NM61: Too many corners"
group: "Unit 4: Slopes and areas from numbers"
summary: With every new letter, the work is multiplied.
---
## What you'll learn

- how to turn a rule for areas into a rule for volumes
- why this gets hopeless with many letters
- why a box with many letters is almost all corners

## Two letters: a grid

In [MV32](/tracks/multivariable-calculus/mv32-under-the-roof), you filled the space below a surface with thin boxes. Each box stands on a small square, and it's as high as the surface in the middle of the square. That's the midpoint rule, once for $`x`$ and once for $`y`$.

You can do this with every rule. Take Simpson's numbers 1, 4, 1 in both directions and multiply them:

| | 1 | 4 | 1 |
|---|---|---|---|
| **1** | $`1`$ | $`4`$ | $`1`$ |
| **4** | $`4`$ | $`16`$ | $`4`$ |
| **1** | $`1`$ | $`4`$ | $`1`$ |

They add up to 36. So the volume above a rectangle is about its area, times the sum of these products, divided by 36.

## Count the places

With 10 places in each direction, you need

| Letters | Places |
|---|---|
| 1 | $`10`$ |
| 2 | $`100`$ |
| 3 | $`1000`$ |
| 6 | $`10^6`$ |
| 10 | $`10^{10}`$ |
| 20 | $`10^{20}`$ |

A computer that does a billion places per second needs 10 seconds for ten letters. For 20 letters, it needs about 3000 years. And 10 places per direction isn't even much.

Are there problems with 20 letters? Many. The average of something over all positions of 7 particles has 21. A price that depends on every month of the next 30 years has 360.

Mathematicians call this the **curse of dimensionality**. A dimension is a direction, so each letter is one.

## The same work, less and less precision

Look at it the other way around. You can afford a million places. How fine is your grid?

- with 1 letter, a million places in the direction
- with 2 letters, 1000 in each
- with 6 letters, only 10 in each

A rule with the order 2 has an error like $`\frac{1}{n^2}`$, where $`n`$ is the number of places **per direction**. With $`N`$ places in total and $`d`$ letters, $`n`$ is only the $`d`$-th root of $`N`$.

## A box is all corners

Here's another surprise. Put a circle into a square. It fills $`\frac{\pi}{4}`$ of it. That's about 79%.

```graph
alt: A square with the side 2 and the circle that just fits into it. The four corners are outside the circle.
title: The circle fills 79% of the square
x: -1.4..1.4
y: -1.4..1.4
grid: none
size: equal
polygon (-1, -1) (1, -1) (1, 1) (-1, 1)
curve (cos(t), sin(t)) for t in 0..2pi
segment (0, 0) (1, 0)
text (0.5, 0.1) "1"
point (0, 0)
```

Put a ball into a cube, and it's only 52%. A "ball" with ten letters is everything with a distance of at most 1 from the middle, as in [LA11](/tracks/linear-algebra/la11-how-far-apart). It fills just **0.25%** of its box. All the rest is in the corners, and there are $`2^{10} = 1024`$ of them.

So if something only happens near the middle, almost all places of your grid are wasted.

> [!NOTE]
> The curse doesn't say that a problem is impossible. It says that a **grid** is the wrong tool.

> [!TIP]
> `gridsum(x^2*y, (x, 0, 2, 4), (y, 0, 1, 4))` ([try it](/math#gridsum%28x%5E2%2Ay%2C%20%28x%2C%200%2C%202%2C%204%29%2C%20%28y%2C%200%2C%201%2C%204%29%29)) adds up boxes over a rectangle. The last number of each range is the number of strips.

## Practice

1. How many places does a grid with 5 places per direction have for 3 letters?
2. And for 4 letters?
3. You double the number of places per direction. By which factor does the work grow with 3 letters?
4. You can afford 10,000 places. How many are that per direction with 4 letters?
5. $`f(x, y) = xy`$ over $`0 \le x \le 2`$ and $`0 \le y \le 2`$. What does the midpoint rule with one single box say?
6. What does it say for $`x^2 + y`$ over the square from 0 to 1, with one box? Write a decimal.
7. How many corners does a box with 6 letters have?
8. A square has the side 2. The circle inside has the area π. How much is outside, rounded to 2 decimals?
9. Simpson's numbers for three letters are products of three numbers. What's the largest one?

:::solution Answers
1. $`125`$. $`5^3`$
2. $`625`$. $`5^4`$
3. $`8`$. $`2^3`$
4. $`10`$. $`10^4 = 10000`$
5. $`4`$. $`2 \cdot 2 \cdot 1 \cdot 1`$, and that's exact.
6. $`0.75`$. $`0.5^2 + 0.5`$. The true value is $`\frac{5}{6}`$.
7. $`64`$. $`2^6`$
8. $`0.86`$. $`4 - 3.14`$
9. $`64`$. $`4 \cdot 4 \cdot 4`$
:::

## Self-check

> [!CHECK]
> - Why does the work multiply with every letter?
> - What happens to the grid if the number of places is fixed?
> - Where is almost all the space of a box with many letters?

## Checkpoint

A grid is hopeless. The way out sounds like a joke: don't choose the places at all. Close your eyes and throw darts. [NM62](/tracks/numerical-methods/nm62-throw-darts).
