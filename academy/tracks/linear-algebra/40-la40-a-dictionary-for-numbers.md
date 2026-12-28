---
title: "LA40: A dictionary for numbers"
group: "Unit 3: Spaces and bases"
summary: One matrix translates from your own directions to the usual ones, and its inverse translates back.
---
## What you'll learn

- how a matrix translates coordinates
- in which direction it translates
- how to go from one basis to another one

## Left and right, middle and side

A song on headphones has two channels, left and right. Most of the time, both are nearly the same, because the singer stands in the middle. So many music formats store other numbers instead: the **middle** and the **side**.

```math
\begin{bmatrix}\text{left} \\ \text{right}\end{bmatrix} = \text{middle} \cdot \begin{bmatrix}1 \\ 1\end{bmatrix} + \text{side} \cdot \begin{bmatrix}1 \\ -1\end{bmatrix}
```

If both channels are the same, the side is 0, and there's nothing to store. That's a change of basis: the sound is the same, but it's described with $`(1, 1)`$ and $`(1, -1)`$.

## The dictionary

Take a basis and write its vectors as the columns of a matrix $`P`$. A matrix times a vector mixes the columns, so

> $`P`$ **times your coordinates gives the usual coordinates.**

For the basis $`(2, 1)`$ and $`(-1, 2)`$ and your coordinates $`(3, 2)`$:

```math
\begin{bmatrix}2 & -1 \\ 1 & 2\end{bmatrix} \begin{bmatrix}3 \\ 2\end{bmatrix} = \begin{bmatrix}4 \\ 7\end{bmatrix}
```

And back? With the inverse, of course:

> $`P^{-1}`$ **times the usual coordinates gives your coordinates.**

```math
\frac{1}{5} \begin{bmatrix}2 & 1 \\ -1 & 2\end{bmatrix} \begin{bmatrix}4 \\ 7\end{bmatrix} = \begin{bmatrix}3 \\ 2\end{bmatrix}
```

$`P`$ always has an inverse, because the columns of a basis are independent.

## Two foreign languages

Anna uses the basis $`(1, 1)`$ and $`(1, -1)`$, and Ben uses $`(2, 1)`$ and $`(1, 1)`$. Anna says "$`(3, 1)`$". What does Ben call the same place?

First from Anna to the usual numbers, and then to Ben's:

```math
\begin{bmatrix}1 & 1 \\ 1 & -1\end{bmatrix} \begin{bmatrix}3 \\ 1\end{bmatrix} = \begin{bmatrix}4 \\ 2\end{bmatrix}, \quad \begin{bmatrix}1 & -1 \\ -1 & 2\end{bmatrix} \begin{bmatrix}4 \\ 2\end{bmatrix} = \begin{bmatrix}2 \\ 0\end{bmatrix}
```

Ben says "$`(2, 0)`$". If Anna has a lot to tell, multiply both matrices once, and use the product for everything:

```math
\begin{bmatrix}1 & -1 \\ -1 & 2\end{bmatrix} \begin{bmatrix}1 & 1 \\ 1 & -1\end{bmatrix} = \begin{bmatrix}0 & 2 \\ 1 & -3\end{bmatrix}
```

```graph
alt: Two ways to the place P at (4, 2). Anna goes three times along (1, 1) and once along (1, -1). Ben goes twice along (2, 1).
title: Anna goes (3, 1), and Ben goes (2, 0)
size: equal
x: -1..6
y: -2..4
xstep: 1
ystep: 1
vector (0, 0) (1, 1)
vector (1, 1) (2, 2)
vector (2, 2) (3, 3)
vector (3, 3) (4, 2)
vector (0, 0) (2, 1)
vector (2, 1) (4, 2)
text (1, 2.2) "Anna"
text (2.6, 0.7) "Ben"
point (4, 2) "P"
```

> [!PITFALL]
> It's easy to mix up the direction. $`P`$ has the new basis vectors as columns, but it translates **from** the new coordinates **to** the usual ones. Test it with $`(1, 0)`$: that's "one step along the first basis vector", and $`P`$ gives exactly this vector.

> [!TIP]
> If the new arrows are twice as long, the numbers get half as large. That's like meters and centimeters: with a smaller unit, you get larger numbers.

## Practice

1. A song has left 7 and right 3. What are middle and side? Write $`(m, s)`$.
2. The middle is 4 and the side is $`-1`$. What are left and right?

The basis is $`(2, 1)`$ and $`(1, 1)`$.

3. Which matrix $`P`$ translates to the usual coordinates?
4. What's $`P^{-1}`$?
5. What are the coordinates of $`(5, 3)`$?
6. Which usual vector has the coordinates $`(1, 4)`$?

And three more.

7. The basis is $`(10, 0)`$ and $`(0, 10)`$. What are the coordinates of $`(30, 70)`$?
8. What does Ben call Anna's place $`(1, 1)`$? Use the product from above.
9. Which matrix translates from Ben's language to Anna's?

:::solution Answers
1. $`(5, 2)`$
2. $`(3, 5)`$
3. $`\begin{bmatrix}2 & 1 \\ 1 & 1\end{bmatrix}`$
4. $`\begin{bmatrix}1 & -1 \\ -1 & 2\end{bmatrix}`$
5. $`(2, 1)`$
6. $`(6, 5)`$
7. $`(3, 7)`$
8. $`(2, -2)`$
9. $`\begin{bmatrix}\frac{3}{2} & 1 \\ \frac{1}{2} & 0\end{bmatrix}`$, the inverse.
:::

## Self-check

> [!CHECK]
> - What are the columns of P?
> - In which direction does P translate, and how do you test it?
> - How do you get from one basis to another one?

## Checkpoint

A vector gets new numbers in a new basis. So does a machine: [LA41](/tracks/linear-algebra/la41-the-same-machine-in-other-words).
