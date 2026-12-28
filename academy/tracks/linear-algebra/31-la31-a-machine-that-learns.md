---
title: "LA31: A machine that learns"
group: "Unit 2: Matrices as machines"
summary: Matrix, bend, matrix: that's a neural network, and here's one that you can check by hand.
---
## What you'll learn

- what a layer of a neural network does
- why it needs a bend
- how a tiny network solves a problem that no matrix can solve

## A layer

A **neural network** is a chain of machines, and you already know its parts. One layer does three things with a vector $`\vec{x}`$:

1. Multiply by a matrix $`W`$.
2. Slide by a vector $`\vec{b}`$.
3. **Bend**: replace every negative number with 0.

```math
\vec{x} \to \text{bend}(W\vec{x} + \vec{b})
```

The bend works on each number alone: $`\text{bend}(3) = 3`$ and $`\text{bend}(-2) = 0`$. In books it's called ReLU. It's the simplest function that isn't linear:

```graph
alt: The graph of the bend: it's 0 for all negative x, and from 0 on it climbs with the slope 1.
title: The bend
x: -4..4
y: -1..4
xstep: 1
ystep: 1
y = (x + abs(x))/2
```

## Why not leave the bend out?

Because then all the layers would be for nothing. Two matrices in a row are one matrix ([LA20](/tracks/linear-algebra/la20-one-after-the-other)). A hundred matrices in a row are still only one. A chain of linear machines can't do more than a single one.

> **Without a bend, a deep network is just one matrix. The bend is what makes the depth count.**

## A lamp with two switches

There are two switches, $`x_1`$ and $`x_2`$, and each of them is 0 or 1. The lamp in a stairway is on if **exactly one** of them is on:

| $`x_1`$ | $`x_2`$ | Lamp |
|---|---|---|
| 0 | 0 | 0 |
| 1 | 0 | 1 |
| 0 | 1 | 1 |
| 1 | 1 | 0 |

No linear machine can do that. It would have to give $`T(1, 1) = T(1, 0) + T(0, 1) = 1 + 1 = 2`$, and not 0. But one layer with a bend, and one more row of numbers, can. The first layer is

```math
W = \begin{bmatrix}1 & 1 \\ 1 & 1\end{bmatrix}, \quad \vec{b} = \begin{bmatrix}0 \\ -1\end{bmatrix}
```

and at the end, you multiply what comes out by the row $`(1, -2)`$. Go through all four cases:

| Switches | $`W\vec{x} + \vec{b}`$ | After the bend | Times $`(1, -2)`$ |
|---|---|---|---|
| $`(0, 0)`$ | $`(0, -1)`$ | $`(0, 0)`$ | 0 |
| $`(1, 0)`$ | $`(1, 0)`$ | $`(1, 0)`$ | 1 |
| $`(0, 1)`$ | $`(1, 0)`$ | $`(1, 0)`$ | 1 |
| $`(1, 1)`$ | $`(2, 1)`$ | $`(2, 1)`$ | 0 |

It works. The first number counts the switches that are on. The second one wakes up only if there are two, and then it pulls the result down again. As a graph over the number of switches, two bends together make a tent:

```graph
alt: The result of the network for the number of switches s. It's 0 up to s = 0, climbs to 1 at s = 1, falls to 0 at s = 2 and goes on falling.
title: Two bends make a tent
x: -1..3
y: -1..2
xstep: 1
ystep: 1
y = (x + abs(x))/2 - (x - 1 + abs(x - 1))
point (0, 0)
point (1, 1)
point (2, 0)
```

With more bends, you can put together any curve you like from short straight pieces. That's why networks can learn almost anything.

## Where do the numbers come from?

Here, somebody has chosen the 8 numbers by hand. In a real network, there are millions or billions of them, and nobody chooses them. They start at random. Then the network looks at an example, and a program measures how wrong the answer is. The derivative ([CA0](/tracks/calculus/ca00-two-questions)) tells for each number in which direction it should move a little, so that the answer gets better. Do that with millions of examples, and it has learned.

All of this is matrices times vectors. So the chips for artificial intelligence are above all one thing: very fast at multiplying matrices.

> [!NOTE]
> The question with the two switches is famous. In 1969, a book showed that a single layer can't solve it, and many people lost interest in neural networks for years. One more layer was enough.

> [!PITFALL]
> Slide first, then bend. If you bend first and slide afterward, you get other numbers: $`\text{bend}(-3) + 5 = 5`$, but $`\text{bend}(-3 + 5) = 2`$.

## Practice

1. What does the bend make of $`(-3, 5, 0)`$?
2. $`W = \begin{bmatrix}1 & -1 \\ 2 & 0\end{bmatrix}`$, $`\vec{b} = (1, -3)`$ and $`\vec{x} = (2, 5)`$. What's $`W\vec{x} + \vec{b}`$?
3. And after the bend?
4. In the network for the lamp, what comes out for $`(1, 1)`$ if the last row is $`(1, -1)`$ instead of $`(1, -2)`$?
5. A layer takes 10 numbers and returns 4. How many numbers does it have in $`W`$ and $`\vec{b}`$ together?
6. A layer takes a picture with 784 dots and returns 100 numbers. How many numbers are in $`W`$?
7. Two layers without a bend: first $`\begin{bmatrix}2 & 0 \\ 0 & 3\end{bmatrix}`$, then $`\begin{bmatrix}1 & 1 \\ 0 & 1\end{bmatrix}`$. Which single matrix does the same?
8. Is the bend linear?
9. $`T`$ is linear, with $`T(1, 0) = 4`$ and $`T(0, 1) = 4`$. What does it have to give for $`(1, 1)`$?

:::solution Answers
1. $`(0, 5, 0)`$
2. $`(-2, 1)`$
3. $`(0, 1)`$
4. $`1`$, from $`2 - 1`$. Now the lamp is on if at least one switch is on.
5. $`44`$, because $`4 \cdot 10 + 4 = 44`$.
6. $`78400`$
7. $`\begin{bmatrix}2 & 3 \\ 0 & 3\end{bmatrix}`$
8. No. The bends of 1 and $`-1`$ add up to 1, but the bend of $`1 + (-1)`$ is 0.
9. $`8`$
:::

## Self-check

> [!CHECK]
> - What are the three steps of a layer?
> - Why is a deep network without bends only one matrix?
> - Why can't a linear machine switch the lamp in the stairway?

## Checkpoint

That's unit 2. A matrix isn't a table of numbers for you any more, but a machine that you can build, chain, take apart and sometimes run backwards. The [practice deck](/decks/matrices-as-machines) has more problems. In the next unit, you'll look at what a machine loses and what it can reach, and you'll choose your own directions to measure with. It starts with [LA32](/tracks/linear-algebra/la32-rooms-inside-rooms).
