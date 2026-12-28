---
title: "LA51: Straighten them up"
group: "Unit 4: Lengths and right angles"
summary: Take away from each vector what the ones before it already cover, and a crooked basis becomes a straight one.
---
## What you'll learn

- how to turn any basis into an orthogonal one
- why the span stays the same
- what happens to vectors that depend on others

## Keep only what's new

You have two directions, $`\vec{a} = (3, 1)`$ and $`\vec{b} = (2, 4)`$. They aren't perpendicular. But $`\vec{b}`$ has a part that points along $`\vec{a}`$, its shadow, and a part that doesn't. Take the shadow away:

```math
\vec{b} - \frac{\vec{b} \cdot \vec{a}}{\vec{a} \cdot \vec{a}} \vec{a} = (2, 4) - \frac{10}{10} \cdot (3, 1) = (-1, 3)
```

What's left is perpendicular to $`\vec{a}`$. And $`(3, 1)`$ and $`(-1, 3)`$ span the same as before, because you've only added a multiple of one vector to the other.

```graph
alt: The fixed arrow a = (3, 1), an arrow b that can be moved, its shadow on a, and what's left of b, which is always perpendicular to a.
title: Take the shadow away
size: equal
x: -4..7
y: -2..6
xstep: 1
ystep: 1
drag B = (2, 4) step 0.5
dashed line (0, 0) (3, 1)
vector (0, 0) (3, 1) "a"
vector (0, 0) B "b"
vector (0, 0) (B_x - (3*B_x + B_y)/10*3, B_y - (3*B_x + B_y)/10) "new"
dashed segment B ((3*B_x + B_y)/10*3, (3*B_x + B_y)/10)
```

## One after the other

With more vectors, go through the list. From each one, take away its shadow on **every** straight vector that you have already:

*Straighten* $`(1, 1, 0)`$, $`(2, 0, 1)`$ *and* $`(4, 0, -1)`$.

1. The first one stays: $`\vec{u} = (1, 1, 0)`$.
2. The second one has the dot product 2 with $`\vec{u}`$, and $`\vec{u} \cdot \vec{u} = 2`$:

```math
\vec{v} = (2, 0, 1) - \frac{2}{2} \cdot (1, 1, 0) = (1, -1, 1)
```

3. From the third one, take away two shadows:

```math
(4, 0, -1) - \frac{4}{2} \cdot (1, 1, 0) - \frac{3}{3} \cdot (1, -1, 1) = (1, -1, -2)
```

So $`(1, 1, 0)`$, $`(1, -1, 1)`$ and $`(1, -1, -2)`$ are orthogonal, and they span the same space.

> **From each vector, take away its shadows on the straight ones before it. What's left is the next straight vector.**

This is the method of **Gram and Schmidt**. At each step, the first vectors span the same as before. If you need the length 1, divide each one by its length at the end. That's where the roots come in, so do it last.

## If nothing is left

*Straighten* $`(1, 2)`$ *and* $`(3, 6)`$. The shadow of the second one is $`(3, 6)`$ itself, and $`(0, 0)`$ is left. That means it depends on the first one, so throw it away. The method finds a basis, too, just as elimination does.

## Is there always a straight basis?

Yes. Take any basis of a space, and straighten it. So every space with a finite dimension has an orthonormal basis, even a space of polynomials or of pictures. Work with that one, and coordinates are just dot products.

> [!PITFALL]
> Take the shadows on the **straight** vectors, and not on the ones at the start. Otherwise, you take some part away twice.

> [!NOTE]
> A computer calculates with rounded numbers, and with many vectors, small errors add up until the angles aren't right any more. So programs straighten twice, or they use the mirrors from [LA59](/tracks/linear-algebra/la59-one-mirror-for-a-column).

> [!TIP]
> `straighten([1, 1, 0], [2, 0, 1], [4, 0, -1])` ([try it](/math#straighten%28%5B1%2C%201%2C%200%5D%2C%20%5B2%2C%200%2C%201%5D%2C%20%5B4%2C%200%2C%20-1%5D%29)) shows each step, and `orthonormal` also divides by the lengths.

## Practice

What's left of the second vector after you've taken its shadow away?

1. $`(1, 1)`$ and $`(4, 2)`$
2. $`(1, 2)`$ and $`(5, 0)`$
3. $`(1, 0, 1)`$ and $`(3, 5, 1)`$
4. $`(2, 1)`$ and $`(6, 3)`$

Straighten $`(1, 1, 1)`$, $`(3, 0, 0)`$ and $`(0, 0, 4)`$.

5. What's the second straight vector?
6. What's the third one?

And some thoughts.

7. Divide $`(1, -2, 2)`$ by its length. What do you get?
8. You straighten five vectors, and two times nothing is left. What's the dimension of the span?
9. You start with $`(4, 2)`$ and then take $`(1, 1)`$, so the other way around than in problem 1. What's the second straight vector?

:::solution Answers
1. $`(1, -1)`$, because the shadow is $`(3, 3)`$.
2. $`(4, -2)`$
3. $`(1, 5, -1)`$
4. $`(0, 0)`$. They're parallel.
5. $`(2, -1, -1)`$
6. $`(0, -2, 2)`$. First $`\frac{4}{3}`$ of $`(1, 1, 1)`$, then $`-\frac{4}{6}`$ of $`(2, -1, -1)`$.
7. $`(\frac{1}{3}, -\frac{2}{3}, \frac{2}{3})`$
8. $`3`$
9. $`(-\frac{1}{5}, \frac{2}{5})`$. The order counts.
:::

## Self-check

> [!CHECK]
> - What do you take away from each vector?
> - Why does the span stay the same?
> - What does it mean if nothing is left?

## Checkpoint

Write perpendicular vectors of the length 1 into the columns of a matrix, and you get a very well-behaved machine: [LA52](/tracks/linear-algebra/la52-machines-that-keep-lengths).
