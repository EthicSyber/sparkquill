---
title: "LA48: Streets at right angles"
group: "Unit 4: Lengths and right angles"
summary: If your directions are perpendicular, you can find each coordinate on its own.
---
## What you'll learn

- why perpendicular directions are easy to work with
- how to find coordinates with a dot product
- why perpendicular vectors are always independent

## Two towns

In [LA39](/tracks/linear-algebra/la39-your-own-directions), you gave directions in a town with tilted streets, $`\vec{u} = (2, 1)`$ and $`\vec{v} = (-1, 2)`$. For the place $`(4, 7)`$, you needed 3 blocks along $`\vec{u}`$ and 2 along $`\vec{v}`$, and you had to solve a system for that.

But look at the two streets again:

```math
(2, 1) \cdot (-1, 2) = 0
```

They cross at a right angle. And then there's a much shorter way.

## Let the dot product do it

You're looking for $`a`$ and $`b`$ in $`\vec{w} = a\vec{u} + b\vec{v}`$. Take the dot product of both sides with $`\vec{u}`$:

```math
\vec{w} \cdot \vec{u} = a (\vec{u} \cdot \vec{u}) + b (\vec{v} \cdot \vec{u})
```

The last part is 0, because the streets are perpendicular. So $`b`$ is gone, and only $`a`$ is left:

```math
a = \dfrac{\vec{w} \cdot \vec{u}}{\vec{u} \cdot \vec{u}}
```

The same goes for every other direction.

For $`\vec{w} = (4, 7)`$:

```math
a = \frac{4 \cdot 2 + 7 \cdot 1}{5} = 3, \quad b = \frac{4 \cdot (-1) + 7 \cdot 2}{5} = 2
```

No system, no elimination. Each coordinate is the shadow on its own street, and the other streets don't interfere.

```graph
alt: The arrows u = (2, 1) and v = (-1, 2) with their grid, the point P that can be moved, and its shadows on both streets.
title: Each street gets its own shadow
size: equal
x: -5..8
y: -2..9
xstep: 1
ystep: 1
drag P = (4, 7) step 1
lattice (2, 1) (-1, 2)
vector (0, 0) ((2*P_x + P_y)/5*2, (2*P_x + P_y)/5) "a"
vector (0, 0) (-(2*P_y - P_x)/5, (2*P_y - P_x)/5*2) "b"
dashed segment P ((2*P_x + P_y)/5*2, (2*P_x + P_y)/5)
dashed segment P (-(2*P_y - P_x)/5, (2*P_y - P_x)/5*2)
```

## Names

Vectors that are perpendicular to each other are called **orthogonal**. If they also have the length 1, they're **orthonormal**. Then $`\vec{u} \cdot \vec{u} = 1`$, and even the division is gone: $`a = \vec{w} \cdot \vec{u}`$.

The usual directions $`(1, 0)`$ and $`(0, 1)`$ are orthonormal. That's why you can simply read off the usual coordinates.

## In space, and further

$`(1, 1, 1)`$, $`(1, -1, 0)`$ and $`(1, 1, -2)`$ are orthogonal. *What are the coordinates of* $`(4, 0, 2)`$*?* Three dot products:

```math
\frac{4 + 0 + 2}{3} = 2, \quad \frac{4 - 0}{2} = 2, \quad \frac{4 + 0 - 4}{6} = 0
```

So $`(4, 0, 2) = 2 \cdot (1, 1, 1) + 2 \cdot (1, -1, 0)`$. With 1000 perpendicular directions, it would be 1000 dot products instead of a system with 1000 letters.

## Independent for free

Can perpendicular vectors depend on each other? Say $`a\vec{u} + b\vec{v} = \vec{0}`$. Take the dot product with $`\vec{u}`$, and only $`a(\vec{u} \cdot \vec{u}) = 0`$ is left. If $`\vec{u}`$ isn't the zero vector, then $`a = 0`$. The same goes for $`b`$.

> **Orthogonal vectors are independent, as long as none of them is the zero vector.**

And Pythagoras works, too. The square of the length is the sum of the parts: $`4^2 + 7^2 = 3^2 \cdot 5 + 2^2 \cdot 5`$.

> [!PITFALL]
> The short formula works **only** with right angles. For the basis $`(1, 0)`$ and $`(1, 1)`$, it gives wrong numbers, because the shadows overlap.

> [!TIP]
> `dot([2, 1], [-1, 2])` ([try it](/math#dot%28%5B2%2C%201%5D%2C%20%5B-1%2C%202%5D%29)) tests a right angle. For a whole list of vectors, test each pair.

## Practice

Are they orthogonal?

1. $`(3, -2)`$ and $`(4, 6)`$
2. $`(1, 2, 3)`$ and $`(3, 0, 1)`$

The basis is $`(1, 1)`$ and $`(1, -1)`$. Use dot products.

3. What are the coordinates of $`(9, 5)`$?
4. What are the coordinates of $`(0, 6)`$?

The basis is $`(2, 1, 2)`$, $`(1, 2, -2)`$ and $`(2, -2, -1)`$.

5. What's the first coordinate of $`(9, 0, 0)`$?
6. What are all three coordinates of $`(3, 3, 0)`$?

And a few more.

7. For which $`k`$ are $`(k, 4)`$ and $`(2, -3)`$ orthogonal?
8. $`\vec{u}`$ and $`\vec{v}`$ are orthonormal. How long is $`3\vec{u} + 4\vec{v}`$?
9. $`(0.6, 0.8)`$ and $`(-0.8, 0.6)`$ are orthonormal. What are the coordinates of $`(5, 10)`$?

:::solution Answers
1. Yes. $`12 - 12 = 0`$
2. No. The dot product is 6.
3. $`(7, 2)`$, from $`\frac{14}{2} = 7`$ and $`\frac{4}{2} = 2`$.
4. $`(3, -3)`$
5. $`2`$, because $`\frac{18}{9} = 2`$.
6. $`(1, 1, 0)`$
7. $`6`$
8. $`5`$, by Pythagoras.
9. $`(11, 2)`$. You don't even have to divide.
:::

## Self-check

> [!CHECK]
> - Why does everything except for one coordinate disappear in the dot product?
> - What's the difference between orthogonal and orthonormal?
> - Why can't orthogonal vectors depend on each other?

## Checkpoint

A shadow is more than a coordinate. It's also the answer to "How close can I get?": [LA49](/tracks/linear-algebra/la49-the-nearest-point).
