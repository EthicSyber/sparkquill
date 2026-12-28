---
title: "LA54: No exact answer"
group: "Unit 4: Lengths and right angles"
summary: If the measurements contradict each other, look for the answer that's wrong by the least.
---
## What you'll learn

- what the best answer to an unsolvable system is
- how to find it with one multiplication
- why the error is perpendicular to the columns

## Two letters on a scale

You weigh a letter: 10 g. You weigh another one: 20 g. Then, to be sure, you put both on the scale: 33 g. That doesn't fit! The scale isn't exact.

As a system, it's

```math
\begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix} \begin{bmatrix}x \\ y\end{bmatrix} = \begin{bmatrix}10 \\ 20 \\ 33\end{bmatrix}
```

There's no solution. You could throw one measurement away, but which one? All three know something. It's better to look for an $`\vec{x}`$ that comes as close as possible to all of them.

## Drop it onto what can come out

$`A\vec{x}`$ is always in the column space of $`A`$. That's a plane here, and $`\vec{b} = (10, 20, 33)`$ is beside it. Which point of the plane is nearest? The shadow! And what's left is perpendicular to the plane, so to each column of $`A`$.

"The dot product with every column is 0" can be written with the transpose:

```math
A^T(\vec{b} - A\vec{x}) = \vec{0}
```

Sort it, and you get the **normal equations**:

```math
A^T A \, \vec{x} = A^T \vec{b}
```

Multiply both sides by $`A^T`$, and an unsolvable system turns into one that always has a solution.

## Back to the letters

```math
A^T A = \begin{bmatrix}1 & 0 & 1 \\ 0 & 1 & 1\end{bmatrix} \begin{bmatrix}1 & 0 \\ 0 & 1 \\ 1 & 1\end{bmatrix} = \begin{bmatrix}2 & 1 \\ 1 & 2\end{bmatrix}
```

```math
A^T \vec{b} = \begin{bmatrix}10 + 33 \\ 20 + 33\end{bmatrix} = \begin{bmatrix}43 \\ 53\end{bmatrix}
```

So $`2x + y = 43`$ and $`x + 2y = 53`$. The solution is $`x = 11`$ and $`y = 21`$.

Look at that: both letters get 1 g more, and together they weigh 32 g instead of 33. The error is shared fairly, 1 g for each measurement. The gaps are $`(10, 20, 33) - (11, 21, 32) = (-1, -1, 1)`$, and that's perpendicular to both columns.

## What does "best" mean?

You've made the **length** of the gap vector as small as possible, so the sum of the squares:

```math
(-1)^2 + (-1)^2 + 1^2 = 3
```

That's why it's called **least squares**. If you believe the first two weights, the squares add up to $`0 + 0 + 3^2 = 9`$, and that's worse.

## A lost planet

On January 1, 1801, an astronomer in Sicily found a new small planet, Ceres. It could be followed for only a few weeks before it disappeared behind the Sun. Where would it come out again? Nobody knew. Carl Friedrich Gauss, 24 years old, calculated an orbit that came as close as possible to all the measurements. At the end of the year, Ceres was found again, close to where he had said. Least squares was one of his tools.

## When is there exactly one?

If the columns of $`A`$ are independent, $`A^T A`$ has an inverse, and there's exactly one best answer. If they depend on each other, many answers are equally good. You'll choose one of them in [LA58](/tracks/linear-algebra/la58-the-shortest-answer).

With $`A = QR`$, it gets even easier: the best answer solves $`R\vec{x} = Q^T \vec{b}`$, just as in the last lesson.

> [!PITFALL]
> $`A^T A \vec{x} = A^T \vec{b}`$ isn't the same system as $`A\vec{x} = \vec{b}`$. You can't cancel $`A^T`$, because it usually isn't square. The gap disappears only if there was an exact answer from the start.

> [!TIP]
> `leastsquares([[1, 0], [0, 1], [1, 1]], [10, 20, 33])` ([try it](/math#leastsquares%28%5B%5B1%2C%200%5D%2C%20%5B0%2C%201%5D%2C%20%5B1%2C%201%5D%5D%2C%20%5B10%2C%2020%2C%2033%5D%29)) shows both products, the answer, and how far it's off.

## Practice

1. You measure a length three times: 12, 15 and 12. Write it as $`x = 12`$, $`x = 15`$, $`x = 12`$. What's the best $`x`$?
2. What's the general name for the best $`x`$ if you measure the same thing several times?

Take $`A = \begin{bmatrix}1 & 0 \\ 1 & 1 \\ 1 & 2\end{bmatrix}`$ and $`\vec{b} = (1, 0, 5)`$.

3. What's $`A^T A`$?
4. What's $`A^T \vec{b}`$?
5. What's the best $`\vec{x}`$?
6. What are the gaps $`\vec{b} - A\vec{x}`$?
7. What do their squares add up to?

And two more.

8. Two letters weigh 5 g and 9 g, and together 17 g. What are the best weights?
9. The best answer has the gap $`\vec{0}`$. What do you know about the system? Does it have an exact solution?

:::solution Answers
1. $`13`$, because $`3x = 39`$.
2. The mean
3. $`\begin{bmatrix}3 & 3 \\ 3 & 5\end{bmatrix}`$
4. $`(6, 10)`$
5. $`(0, 2)`$
6. $`(1, -2, 1)`$
7. $`6`$
8. $`(6, 10)`$. There are 3 g too much, so 1 g for each measurement.
9. Yes. Then $`\vec{b}`$ is in the column space.
:::

## Self-check

> [!CHECK]
> - Why is the gap perpendicular to the columns?
> - What are the normal equations?
> - What gets as small as possible?

## Checkpoint

The most famous use of it fits a line to a cloud of points: [LA55](/tracks/linear-algebra/la55-the-best-line).
