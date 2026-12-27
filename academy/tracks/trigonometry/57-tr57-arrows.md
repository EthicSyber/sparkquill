---
title: "TR57: Arrows"
group: "Unit 6: Vectors and polar form"
summary: How far, and which way? Some quantities need both answers at once.
---
## What you'll learn

- what a vector is, and what it isn't
- how to write one with two numbers
- how to find its length

## Two answers in one

"The treasure is 5 km from here" doesn't help you much. You also need to know in **which direction**. A temperature or a price is one number and that's all. But a wind, a force or a walk has a size **and** a direction. Such a quantity is a **vector**, and you draw it as an arrow.

Walk 3 to the right and 4 up. The two steps describe the arrow completely, so write them as a pair:

```math
\vec{v} = (3, 4)
```

The little arrow above the letter says that $`\vec{v}`$ is a vector. 3 and 4 are its **components**. A negative one means to the left, or down.

## The same arrow everywhere

A point is a place. A vector is a **move**, and you can start a move anywhere:

```graph
alt: Three arrows with the same length and direction, each 3 to the right and 2 up. One starts at the origin, one at (-5, -1) and one at (1, -4).
title: Three arrows, one vector
x: -6..6
y: -5..5
xstep: 1
ystep: 1
size: equal
vector (0, 0) (3, 2) "v"
vector (-5, -1) (-2, 1) "v"
vector (1, -4) (4, -2) "v"
```

All three are the vector $`(3, 2)`$, because all three go 3 to the right and 2 up.

> **Two arrows are the same vector if they have the same length and the same direction.**

## From one point to another

*Which vector leads from $`A = (1, 2)`$ to $`B = (6, 5)`$?* To the right, it's $`6 - 1`$, and up, it's $`5 - 2`$:

```math
\vec{v} = (6 - 1, 5 - 2) = (5, 3)
```

> **The way from A to B is B minus A: where you end, minus where you start.**

> [!PITFALL]
> $`A - B`$ is the way **back**. It has the same length, but it points in the opposite direction.

## How long is it?

The components are the two short sides of a right triangle, and the arrow is the long one. So Pythagoras gives you the **length** of a vector, and you write it with bars, like the absolute value of a number:

```math
|\vec{v}| = \sqrt{v_x^2 + v_y^2}
```

Here, $`v_x`$ and $`v_y`$ are the two components. For the walk from the beginning:

```math
|(3, 4)| = \sqrt{3^2 + 4^2} = 5
```

Move the end of the arrow, and watch the numbers:

```graph
alt: An arrow from the point A to the point B. Both can be moved. The components and the length of the arrow are shown.
title: From A to B
x: -7..7
y: -5..5
xstep: 1
ystep: 1
size: equal
drag A = (-3, -1) step 1
drag B = (3, 3) step 1
vector A B "v"
dashed segment A (B_x, A_y)
dashed segment (B_x, A_y) B
show "to the right" = B_x - A_x
show "up" = B_y - A_y
show "length" = dist(A, B)
```

The vector with the length 0 is $`(0, 0)`$, the **zero vector**. It's the only one without a direction.

> [!TIP]
> The [math tools](/math#norm%28[5,%20-12]%29) know vectors as well: `norm([5, -12])` is the length, and you can also write `|[5, -12]|`.

## Practice

1. How long is the vector $`(5, 12)`$?
2. How long is the vector $`(-8, 6)`$?
3. How long is the vector $`(2, 2)`$? Give the exact length.
4. Which vector leads from $`(1, 2)`$ to $`(4, 6)`$?
5. Which vector leads from $`(5, -1)`$ to $`(2, 3)`$?
6. The vector $`(2, -3)`$ starts at the point $`(4, 4)`$. Where does it end?
7. The vector $`(3, -2)`$ ends at the point $`(7, 1)`$. Where does it start?
8. The vector $`(x, 8)`$ has the length 10, and it points to the right. What is $`x`$?

:::solution Answers
1. $`13`$, from $`\sqrt{25 + 144}`$.
2. $`10`$. The sign goes away with the square.
3. $`2\sqrt{2}`$, from $`\sqrt{8}`$.
4. $`(3, 4)`$
5. $`(-3, 4)`$, because $`2 - 5 = -3`$ and $`3 - (-1) = 4`$.
6. $`(6, 1)`$. Add the move to the start.
7. $`(4, 3)`$. Go back: $`7 - 3`$ and $`1 - (-2)`$.
8. $`6`$, because $`6^2 + 8^2 = 10^2`$. Without the hint about the direction, it could be -6, too.
:::

## Self-check

> [!CHECK]
> - What's the difference between a point and a vector?
> - Why can the same vector start in different places?
> - How do you get from two points to the vector between them?

## Checkpoint

You can describe an arrow by its components. People more often say "20 meters per second, at 35°". How do you get from one to the other? [TR58](/tracks/trigonometry/tr58-length-and-direction).
