---
title: "LA39: Your own directions"
group: "Unit 3: Spaces and bases"
summary: The same place gets other numbers as soon as you measure along other arrows.
---
## What you'll learn

- what coordinates in a basis are
- how to find them
- why the numbers change, but the vector doesn't

## Two ways to say where it is

In a town whose streets run straight north and east, "4 east and 7 north" is easy to follow. But the streets of this town are tilted: one direction is $`\vec{u} = (2, 1)`$, and the other one is $`\vec{v} = (-1, 2)`$. If you want to tell somebody the way to the place $`(4, 7)`$, say it in streets:

```math
(4, 7) = 3 \cdot (2, 1) + 2 \cdot (-1, 2)
```

"3 blocks along u, and 2 along v." The place is the same, only the words have changed.

> **The coordinates of a vector in a basis are the weights that you need to mix it from the basis vectors.**

Since it's a basis, there's exactly one pair of weights ([LA35](/tracks/linear-algebra/la35-just-enough)).

## Look at the grid

Choose the streets yourself, and count the boxes to $`P`$:

```graph
alt: A tilted grid of the arrows u and v, which can be moved, and the point (4, 7).
title: The same point in your own grid
size: equal
x: -5..8
y: -2..9
xstep: 1
ystep: 1
drag U = (2, 1) step 0.5
drag V = (-1, 2) step 0.5
lattice U V
vector (0, 0) U "u"
vector (0, 0) V "v"
point (4, 7) "P"
```

The usual coordinates are nothing special. They're the weights for the basis $`(1, 0)`$ and $`(0, 1)`$, and somebody has chosen it because it's handy.

## Find them

It's the search for the weights from [LA4](/tracks/linear-algebra/la04-find-the-right-mix). *Which coordinates does* $`(5, 1)`$ *have in the basis* $`(1, 1)`$ *and* $`(1, -1)`$*?*

```math
\begin{bmatrix}1 & 1 & \mid & 5 \\ 1 & -1 & \mid & 1\end{bmatrix}
```

Add both rows: $`2a = 6`$. So $`a = 3`$, and then $`b = 2`$. Check it: $`3 \cdot (1, 1) + 2 \cdot (1, -1) = (5, 1)`$.

## Why would you do that?

Because in a good basis, a problem gets easy.

- A crystal has its own directions, and its atoms sit at whole numbers of steps along them.
- For a car on a hill, "along the road" and "across it" are better than "sideways" and "up".
- A song isn't stored as one number for each moment, but as "so much of this tone, so much of that one". Many of these numbers are nearly 0, and you can leave them out. That's how a music file gets small.

> [!PITFALL]
> The order of the basis vectors counts. "3 and 2" for $`\vec{u}, \vec{v}`$ is "2 and 3" for $`\vec{v}, \vec{u}`$. And a pair of numbers without a basis says nothing.

> [!TIP]
> `coords([4, 7], [[2, 1], [-1, 2]])` ([try it](/math#coords%28%5B4%2C%207%5D%2C%20%5B%5B2%2C%201%5D%2C%20%5B-1%2C%202%5D%5D%29)) takes the vector first and then the basis.

## Practice

The basis is $`\vec{u} = (1, 1)`$ and $`\vec{v} = (1, -1)`$. What are the coordinates of ...

1. $`(4, 0)`$
2. $`(1, 5)`$
3. $`(1, 1)`$

... and which usual vector has these coordinates?

4. $`(2, 1)`$
5. $`(0, 3)`$

The basis is $`(1, 2)`$ and $`(3, 1)`$.

6. What are the coordinates of $`(9, 8)`$?
7. Which usual vector has the coordinates $`(-1, 2)`$?

And in space, the basis is $`(1, 0, 0)`$, $`(1, 1, 0)`$ and $`(1, 1, 1)`$.

8. What are the coordinates of $`(6, 5, 2)`$?
9. What are the coordinates of $`\vec{0}`$?

:::solution Answers
1. $`(2, 2)`$
2. $`(3, -2)`$
3. $`(1, 0)`$. It's $`\vec{u}`$ itself.
4. $`(3, 1)`$
5. $`(3, -3)`$
6. $`(3, 2)`$
7. $`(5, 0)`$
8. $`(1, 3, 2)`$
9. $`(0, 0, 0)`$, in every basis.
:::

## Self-check

> [!CHECK]
> - What are the coordinates of a vector in a basis?
> - Which basis do the usual coordinates belong to?
> - Why does a good basis save work?

## Checkpoint

Solving a system for each single vector is slow. A dictionary translates them all, and it's a matrix: [LA40](/tracks/linear-algebra/la40-a-dictionary-for-numbers).
