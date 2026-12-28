---
title: "LA17: What makes it linear?"
group: "Unit 2: Matrices as machines"
summary: Two fair rules, and every machine that follows them is a matrix.
---
## What you'll learn

- which two rules a linear machine follows
- how to show that a machine isn't linear
- why every linear machine has a matrix

## Two orders at once

Two tables order in the kitchen from [LA16](/tracks/linear-algebra/la16-a-machine-for-vectors). You can add both orders first and then write one shopping list, or you write a list for each table and add the lists. It's the same. And three times the order needs three times as much of everything. In short, for a matrix $`A`$:

```math
\begin{aligned}
A(\vec{u} + \vec{v}) &= A\vec{u} + A\vec{v} \\
A(c\vec{u}) &= c \cdot A\vec{u}
\end{aligned}
```

> **A machine is linear if it doesn't matter whether you add and stretch before it or after it.**

You've seen such rules before. The derivative of a sum is the sum of the derivatives, and the mean of a list is linear, too. The largest number of a list isn't: the largest ones of $`(3, 0)`$ and $`(0, 2)`$ are 3 and 2, but the largest one of the sum $`(3, 2)`$ is still 3, and not 5.

## What it looks like

Because of these rules, a grid stays a grid. Lines stay straight, boxes of the same size stay the same size, and the origin stays where it is. Drag the two arrows, and see what happens to the flag:

```graph
alt: The grid that the arrows u and v make, a small dashed flag on ordinary paper, and the same flag on the tilted grid. The tips of u and v can be moved.
title: Whatever you do, it stays a grid
size: equal
x: -5..6
y: -3..5
xstep: 1
ystep: 1
drag U = (2, 1) step 0.5
drag V = (-1, 1.5) step 0.5
lattice U V
dashed flag (1, 0) (0, 1)
flag U V
vector (0, 0) U "u"
vector (0, 0) V "v"
```

A machine that bends lines or moves the origin isn't linear.

## Is it linear?

One quick test comes first: **the zero vector has to go to the zero vector**, because 0 times anything is $`\vec{0}`$.

- $`(x, y) \to (2x, x + y)`$ is linear.
- $`(x, y) \to (x + 1, y)`$ isn't. It sends $`(0, 0)`$ to $`(1, 0)`$.
- $`(x, y) \to (x^2, y)`$ passes the quick test, but it isn't linear. Stretch $`(1, 0)`$ by 2, and you get $`(4, 0)`$ instead of $`(2, 0)`$.

One example that goes wrong is enough for a "no". In a linear machine, each output is a sum of numbers times the letters: no powers, no products of letters, and nothing added at the end.

> [!PITFALL]
> In school, $`y = 2x + 3`$ is called a linear function, because its graph is a line. As a machine, it isn't linear: it sends 0 to 3. Only $`y = 2x`$ is.

## Every linear machine is a matrix

Take any linear machine $`T`$, and look at what it does with $`(1, 0)`$ and $`(0, 1)`$. Say $`T(1, 0) = (2, 1)`$ and $`T(0, 1) = (0, 5)`$. Then you know everything, because each vector is a mix of these two:

```math
T(3, -1) = 3 \cdot T(1, 0) - 1 \cdot T(0, 1) = 3 \cdot (2, 1) - (0, 5) = (6, -2)
```

That's exactly a matrix times a vector, with $`T(1, 0)`$ and $`T(0, 1)`$ as the columns.

> **Linear machines and matrices are the same thing.**

## Practice

Is the machine linear?

1. $`(x, y) \to (3x, -y)`$
2. $`(x, y) \to (x + 2, y + 2)`$
3. $`(x, y) \to (y, x)`$
4. $`(x, y) \to (xy, y)`$
5. $`(x, y, z) \to x + y + z`$

$`T`$ is linear.

6. $`T(\vec{u}) = (1, 4)`$ and $`T(\vec{v}) = (2, 0)`$. What's $`T(2\vec{u} + 3\vec{v})`$?
7. $`T(4, 6) = (10, 2)`$. What's $`T(2, 3)`$?
8. $`T(1, 0) = (1, 1)`$ and $`T(0, 1) = (-2, 3)`$. What's $`T(5, 2)`$?
9. $`T`$ takes three numbers and returns two. What's $`T(0, 0, 0)`$?

:::solution Answers
1. Yes
2. No. The zero vector goes to $`(2, 2)`$.
3. Yes
4. No. Twice the input gives four times the first number.
5. Yes. The sum of a list is linear.
6. $`(8, 8)`$
7. $`(5, 1)`$, half of it.
8. $`(1, 11)`$
9. $`(0, 0)`$
:::

## Self-check

> [!CHECK]
> - Which two rules does a linear machine follow?
> - Which quick test can show that a machine isn't linear?
> - Why is it enough to know what happens to (1, 0) and (0, 1)?

## Checkpoint

So you can build a machine just by saying where a few arrows should land: [LA18](/tracks/linear-algebra/la18-where-the-arrows-land).
