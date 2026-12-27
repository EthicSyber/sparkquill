---
title: "PC36: Again and again"
group: "Unit 3: Systems and matrices"
summary: Use the same matrix step after step, and see where it leads.
---
## What you'll learn

- how to describe a change from day to day with a matrix
- what a power of a matrix means
- how to find the state where nothing changes any more

## Will the sun shine?

In a small town, the weather has a habit. After a sunny day, the next day is sunny with a chance of 80%. After a rainy day, it's sunny with a chance of 40%. Each column belongs to today, and each row to tomorrow, sunny first:

```math
P = \begin{bmatrix}0.8 & 0.4 \\ 0.2 & 0.6\end{bmatrix}
```

Each column adds up to 1, because tomorrow has to be something. Today it's sunny, so the state is $`(1, 0)`$. Tomorrow:

```math
\begin{bmatrix}0.8 & 0.4 \\ 0.2 & 0.6\end{bmatrix} \begin{bmatrix}1 \\ 0\end{bmatrix} = \begin{bmatrix}0.8 \\ 0.2\end{bmatrix}
```

And the day after tomorrow, use the same matrix again:

```math
\begin{bmatrix}0.8 & 0.4 \\ 0.2 & 0.6\end{bmatrix} \begin{bmatrix}0.8 \\ 0.2\end{bmatrix} = \begin{bmatrix}0.72 \\ 0.28\end{bmatrix}
```

> **n steps are the matrix used n times: the state after n steps is the start times a power of the matrix.**

With $`P^2 = P \cdot P`$, you can jump two days at once:

```math
\begin{bmatrix}0.8 & 0.4 \\ 0.2 & 0.6\end{bmatrix}^2 = \begin{bmatrix}0.72 & 0.56 \\ 0.28 & 0.44\end{bmatrix}
```

The first column is what you just found. The second one is for a rainy start.

## Where does it end?

| Days | Sunny, after a sunny day | Sunny, after a rainy day |
|---|---|---|
| 1 | 0.8 | 0.4 |
| 2 | 0.72 | 0.56 |
| 3 | 0.688 | 0.624 |
| 4 | 0.6752 | 0.6496 |

```graph
alt: The chance of sun after 0 to 8 days. One row of points starts at 1 and falls, the other one starts at 0 and rises, and both get close to the dashed line at two thirds.
title: Both starts, the same end
x: -0.5..8.5
y: -0.1..1.1
xstep: 1
ystep: 0.2
dashed segment (0, 2/3) (8.5, 2/3)
point (0, 1)
point (0, 0)
point (1, 0.8)
point (1, 0.4)
point (2, 0.72)
point (2, 0.56)
point (3, 0.688)
point (3, 0.624)
point (4, 0.6752)
point (4, 0.6496)
point (5, 0.6701)
point (5, 0.6598)
point (6, 0.668)
point (6, 0.6639)
point (7, 0.6672)
point (7, 0.6656)
point (8, 0.6669)
point (8, 0.6662)
```

Both columns run toward the same number. After a while, the weather has forgotten how it started. To find this **steady state**, look for shares $`s`$ and $`r`$ that don't change. The sun loses 20% of its days and gets 40% of the rainy ones, and both have to be the same:

```math
0.2s = 0.4r
```

So $`s = 2r`$, and with $`s + r = 1`$, that's $`s = \frac{2}{3}`$ and $`r = \frac{1}{3}`$. In the long run, two days out of three are sunny.

> [!NOTE]
> A search engine started like this. Imagine someone who clicks on links at random, forever. The matrix has a row and a column for every page of the web, and the steady state says how often each page gets a visit. That was the first ranking of Google.

## Other powers

A power can also tell you something without any chances. A tilt, done 10 times, is one large tilt:

```math
\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}^{10} = \begin{bmatrix}1 & 10 \\ 0 & 1\end{bmatrix}
```

A turn by 30°, done 12 times, is a full turn, so $`R^{12} = I`$. And this small matrix makes Fibonacci's numbers ([AT50](/tracks/algebra-2/at50-from-one-to-the-next)):

```math
\begin{bmatrix}1 & 1 \\ 1 & 0\end{bmatrix}^6 = \begin{bmatrix}13 & 8 \\ 8 & 5\end{bmatrix}
```

> [!PITFALL]
> A power is **not** the power of each entry. Only a matrix with zeros everywhere but on the diagonal works that way.

> [!TIP]
> In the [math tools](/math#%5B%5B4%2F5,2%2F5%5D,%5B1%2F5,3%2F5%5D%5D%5E4), `[[4/5, 2/5], [1/5, 3/5]]^4` gives you all chances after four days as exact fractions.

## Practice

Problems 1 and 2 are about the weather above.

1. Today it rains. What's the chance of sun tomorrow?
2. Today it rains. What's the chance of sun the day after tomorrow?
3. Another town has $`\begin{bmatrix}0.9 & 0.5 \\ 0.1 & 0.5\end{bmatrix}`$. What share of its days is sunny in the long run?
4. How often do you have to turn by 45° until you're back at the start?
5. What's $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}^5`$?
6. What's $`\begin{bmatrix}2 & 0 \\ 0 & 3\end{bmatrix}^4`$?
7. What's $`\begin{bmatrix}0 & 1 \\ 1 & 0\end{bmatrix}^2`$?
8. Each year, 10% of the people in town move to the country, and 20% of those in the country move to town. Now, 100 live in town and 200 in the country. How many live in town after a year?
9. And in the long run?

:::solution Answers
1. $`0.4`$
2. $`0.56`$, from $`0.8 \cdot 0.4 + 0.4 \cdot 0.6`$.
3. $`\frac{5}{6}`$. In the steady state, $`0.1s = 0.5r`$.
4. $`8`$ times.
5. $`\begin{bmatrix}1 & 5 \\ 0 & 1\end{bmatrix}`$
6. $`\begin{bmatrix}16 & 0 \\ 0 & 81\end{bmatrix}`$
7. $`\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}`$. A mirror, used twice, does nothing.
8. $`130`$, from $`90 + 40`$.
9. $`200`$. Then 20 leave and 20 come every year.
:::

## Self-check

> [!CHECK]
> - Why does each column of such a matrix add up to 1?
> - What does the second power of the matrix tell you?
> - How do you find the state that doesn't change any more?

## Checkpoint

There's one more job for systems, and calculus will need it: [PC37](/tracks/precalculus/pc37-take-a-fraction-apart).
