---
title: "LA35: Just enough"
group: "Unit 3: Spaces and bases"
summary: A basis reaches everything, and wastes nothing.
---
## What you'll learn

- what a basis is
- how to get one from too many or too few vectors
- why a basis gives every vector exactly one address

## Two demands

Choose vectors to describe a room. There are two ways to do it badly.

- **Too few**: some places can't be reached.
- **Too many**: one of them is a mix of the others, so there are several ways to the same place.

> **A basis of a space is a list of vectors that spans it and is independent.**

The best-known one is $`(1, 0)`$ and $`(0, 1)`$ for the plane. It's called the **standard basis**. But $`(2, 1)`$ and $`(-1, 2)`$ is a basis, too, and so are any two arrows that aren't parallel. A space has endlessly many bases.

## Exactly one way

Since a basis reaches everything, there's a way to mix each vector. And there's only one. Say there were two:

```math
2\vec{u} + 5\vec{v} = 3\vec{u} + c\vec{v}
```

Then you could bring everything to one side, and you'd have a mix that gives zero with $`-1`$ in front of $`\vec{u}`$. But independent vectors don't allow that.

So the weights are like an address: each place has one, and no two places share one. In [LA39](/tracks/linear-algebra/la39-your-own-directions), you'll work with these addresses.

## Throw away or add

**Too many?** Write the vectors as columns, eliminate, and keep the ones with a leading 1. That's [LA34](/tracks/linear-algebra/la34-what-can-come-out).

*Find a basis for the span of* $`(1, 1, 0)`$, $`(0, 1, 1)`$, $`(1, 2, 1)`$ *and* $`(1, 0, -1)`$.

```math
\begin{bmatrix}1 & 0 & 1 & 1 \\ 1 & 1 & 2 & 0 \\ 0 & 1 & 1 & -1\end{bmatrix}
```

It becomes

```math
\begin{bmatrix}1 & 0 & 1 & 1 \\ 0 & 1 & 1 & -1 \\ 0 & 0 & 0 & 0\end{bmatrix}
```

So the first two are a basis. You can even read off the rest: the third one is the sum of both, and the fourth one is the first less the second.

**Too few?** Add a vector that isn't in the span yet, until everything is reached. *Make a basis of space from* $`(1, 1, 0)`$ *and* $`(0, 1, 1)`$. They span a plane, and $`(1, 0, 0)`$ isn't in it. So these three do it.

## A basis for a plane in space

*Find a basis for* $`x + y + z = 0`$. That's one equation with three letters, so two of them are free. Solve it for $`x`$, so $`x = -y - z`$, and choose:

- $`y = 1`$, $`z = 0`$ gives $`(-1, 1, 0)`$.
- $`y = 0`$, $`z = 1`$ gives $`(-1, 0, 1)`$.

These two are a basis of the plane. $`(-5, 2, 3)`$ is on it, and its address is 2 and 3:

```math
2 \cdot (-1, 1, 0) + 3 \cdot (-1, 0, 1) = (-5, 2, 3)
```

> [!PITFALL]
> A basis isn't the space. It's a short list of 2 or 3 vectors, and the space has endlessly many.

> [!TIP]
> `basis([1, 1, 0], [0, 1, 1], [1, 2, 1], [1, 0, -1])` ([try it](/math#basis%28%5B1%2C%201%2C%200%5D%2C%20%5B0%2C%201%2C%201%5D%2C%20%5B1%2C%202%2C%201%5D%2C%20%5B1%2C%200%2C%20-1%5D%29)) says which ones to keep.

## Practice

Is it a basis of the plane?

1. $`(1, 2)`$ and $`(3, 5)`$
2. $`(1, 2)`$ and $`(2, 4)`$
3. $`(1, 0)`$, $`(0, 1)`$ and $`(1, 1)`$
4. $`(1, 7)`$ alone

Now in space.

5. Are $`(1, 0, 0)`$, $`(1, 1, 0)`$ and $`(1, 1, 1)`$ a basis of space?
6. How many vectors does a basis for the span of $`(1, 2, 3)`$, $`(2, 4, 6)`$ and $`(1, 0, 1)`$ have?
7. The plane $`x + 2y - z = 0`$ has a basis with $`(1, 0, 1)`$ and $`(0, 1, k)`$. What's $`k`$?
8. How do you mix $`(3, 4, 11)`$ from $`(1, 0, 1)`$ and $`(0, 1, 2)`$? Write the two weights as $`(a, b)`$.
9. For which $`k`$ are $`(2, 3)`$ and $`(k, 6)`$ **not** a basis of the plane?

:::solution Answers
1. Yes
2. No. They're parallel.
3. No. There's one too many.
4. No. It only spans a line.
5. Yes
6. $`2`$
7. $`2`$
8. $`(3, 4)`$
9. $`4`$
:::

## Self-check

> [!CHECK]
> - Which two demands does a basis fulfill?
> - Why is there exactly one way to mix each vector?
> - What do you do if you have too many vectors, or too few?

## Checkpoint

A space has endlessly many bases. But there's one thing that they all share: [LA36](/tracks/linear-algebra/la36-count-the-directions).
