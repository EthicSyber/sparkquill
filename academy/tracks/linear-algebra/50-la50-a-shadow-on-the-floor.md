---
title: "LA50: A shadow on the floor"
group: "Unit 4: Lengths and right angles"
summary: The nearest point of a plane is the sum of two shadows, if the directions are perpendicular.
---
## What you'll learn

- how to find the nearest point in a plane, or in any span
- why you may add shadows only at right angles
- how to split each vector into two parts

## Two shadows, one point

A lamp hangs at $`\vec{w} = (4, 0, -1)`$, and a plane goes through the origin. It's the span of $`\vec{u} = (1, 1, 0)`$ and $`\vec{v} = (1, -1, 1)`$. Which point of the plane is nearest to the lamp?

First a look at the directions: $`\vec{u} \cdot \vec{v} = 1 - 1 + 0 = 0`$. They're perpendicular. So find the shadow on each of them, and add:

```math
\frac{4}{2} \cdot (1, 1, 0) + \frac{3}{3} \cdot (1, -1, 1) = (2, 2, 0) + (1, -1, 1) = (3, 1, 1)
```

Check what's left: $`(4, 0, -1) - (3, 1, 1) = (1, -1, -2)`$. It's perpendicular to both directions:

```math
(1, -1, -2) \cdot (1, 1, 0) = 0, \quad (1, -1, -2) \cdot (1, -1, 1) = 0
```

Then it's perpendicular to the whole plane, because every vector in the plane is a mix of the two. By Pythagoras, no other point of the plane is nearer. The distance is $`\sqrt{1 + 1 + 4} = \sqrt{6}`$.

> **If** $`\vec{u}_1, \vec{u}_2, \ldots`$ **are orthogonal, the nearest point in their span is the sum of the shadows on each of them.**

This is called the **projection** onto the span.

## Only at right angles

Try it with $`(1, 0)`$ and $`(1, 1)`$, which aren't perpendicular. Their span is the whole plane, so the nearest point to $`(1, 0)`$ is $`(1, 0)`$ itself. But the shadows add up to

```math
(1, 0) + \frac{1}{2} \cdot (1, 1) = (1.5, 0.5)
```

That's wrong. The two directions share something, and you've counted it twice.

## Every vector has two parts

Choose any subspace. Then every vector splits into a part **in** the subspace and a part **perpendicular** to it:

```math
(4, 0, -1) = (3, 1, 1) + (1, -1, -2)
```

There's only one way to do this. All the vectors that are perpendicular to a subspace form a subspace, too, the **orthogonal complement**. You've met such a pair in [LA38](/tracks/linear-algebra/la38-four-rooms): the row space and the nullspace. For a plane in space, the complement is a line, and the dimensions always add up: $`2 + 1 = 3`$.

## The distance to a plane

If you know a direction that's perpendicular to the plane, there's a shortcut. The plane above is $`x - y - 2z = 0`$, so $`(1, -1, -2)`$ is perpendicular to it. What's left of $`\vec{w}`$ is just the shadow on this direction:

```math
\frac{4 - 0 + 2}{6} \cdot (1, -1, -2) = (1, -1, -2)
```

One shadow instead of two. And then the nearest point is $`\vec{w}`$ less this part.

> [!TIP]
> If the subspace is large, work with its complement. In space, a plane has two directions, but only one that's perpendicular to it.

> [!PITFALL]
> "Perpendicular to the plane" means perpendicular to **every** direction in it. One dot product isn't enough, you need one for each basis vector.

The math tools do it for any list of vectors, with right angles or without: `onto([4, 0, -1], [[1, 1, 0], [1, -1, 1]])` ([try it](/math#onto%28%5B4%2C%200%2C%20-1%5D%2C%20%5B%5B1%2C%201%2C%200%5D%2C%20%5B1%2C%20-1%2C%201%5D%5D%29)). And `perp` finds the complement.

## Practice

The plane is the span of $`(1, 0, 1)`$ and $`(0, 1, 0)`$. What's the nearest point to ...

1. $`(4, 5, 2)`$
2. $`(1, 7, -1)`$
3. $`(3, 2, 3)`$

And with other spaces:

4. How far is $`(4, 5, 2)`$ from the plane above?
5. Which point of the plane $`x + y + z = 0`$ is nearest to $`(1, 2, 6)`$?
6. How far is $`(1, 2, 6)`$ from this plane?
7. Which vector with a 1 at the end is perpendicular to $`(1, 0, 2)`$ and to $`(0, 1, -3)`$?
8. What's the dimension of the complement of a plane in $`\mathbb{R}^5`$?
9. The span is $`(1, 1, 1, 1)`$ and $`(1, 1, -1, -1)`$. What's the nearest point to $`(8, 4, 1, 3)`$?

:::solution Answers
1. $`(3, 5, 3)`$
2. $`(0, 7, 0)`$
3. $`(3, 2, 3)`$. It's in the plane already.
4. $`\sqrt{2}`$, the length of $`(1, 0, -1)`$.
5. $`(-2, -1, 3)`$. Take away the shadow on $`(1, 1, 1)`$, which is $`(3, 3, 3)`$.
6. $`3\sqrt{3}`$
7. $`(-2, 3, 1)`$
8. $`3`$
9. $`(6, 6, 2, 2)`$, from $`4 \cdot (1, 1, 1, 1) + 2 \cdot (1, 1, -1, -1)`$.
:::

## Self-check

> [!CHECK]
> - When may you add the shadows?
> - Into which two parts does every vector split?
> - When is it easier to work with the complement?

## Checkpoint

Most bases don't have right angles. But every basis can be given some: [LA51](/tracks/linear-algebra/la51-straighten-them-up).
