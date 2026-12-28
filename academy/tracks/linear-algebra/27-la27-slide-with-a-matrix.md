---
title: "LA27: Slide with a matrix"
group: "Unit 2: Matrices as machines"
summary: One more number, always 1, and suddenly a matrix can move the origin.
---
## What you'll learn

- how to slide a picture with a matrix
- how to turn it around any point
- why games use matrices with four rows

## The problem

"Move everything 3 to the right and 1 up" isn't linear, because $`(0, 0)`$ goes to $`(3, 1)`$. But a game wants to turn, stretch **and** slide, and to pack all of it into one matrix.

## The trick with the 1

Give every point a third number that's always 1. So $`(x, y)`$ becomes $`(x, y, 1)`$. Now look at this:

```math
\begin{bmatrix}1 & 0 & 3 \\ 0 & 1 & 1 \\ 0 & 0 & 1\end{bmatrix} \begin{bmatrix}x \\ y \\ 1\end{bmatrix} = \begin{bmatrix}x + 3 \\ y + 1 \\ 1\end{bmatrix}
```

The last column gets multiplied by 1, so it's simply added. The point slides, and the 1 at the end is still a 1, ready for the next machine.

> **Write a point as** $`(x, y, 1)`$**. Then the last column of the matrix is the slide, and the block at the top left is any linear machine.**

How can that be? In space, this matrix is a shear. It leaves the floor where it is, and pushes everything at the height 1 to the side. All our points live at the height 1, so for them, it looks like sliding.

## Turn around any point

A turn matrix always turns around the origin. How do you turn a door around its hinge at $`(2, 1)`$? In three steps:

1. Slide the hinge to the origin.
2. Turn.
3. Slide back.

For a turn by 90°, that's the chain, read from right to left:

```math
\begin{bmatrix}1 & 0 & 2 \\ 0 & 1 & 1 \\ 0 & 0 & 1\end{bmatrix} \begin{bmatrix}0 & -1 & 0 \\ 1 & 0 & 0 \\ 0 & 0 & 1\end{bmatrix} \begin{bmatrix}1 & 0 & -2 \\ 0 & 1 & -1 \\ 0 & 0 & 1\end{bmatrix} = \begin{bmatrix}0 & -1 & 3 \\ 1 & 0 & -1 \\ 0 & 0 & 1\end{bmatrix}
```

Check the hinge: $`(2, 1)`$ goes to $`(-1 + 3, 2 - 1) = (2, 1)`$. It stays, as a hinge should. Turn the flag around the ringed point, and drag that point, too:

```graph
alt: A point P that can be moved, a dashed flag, and the same flag turned around P. A slider chooses the angle in degrees.
title: Turn around P
size: equal
x: -4..8
y: -3..6
xstep: 1
ystep: 1
slider w = 90 (0..360 step 15)
drag P = (2, 1) step 1
dashed flag (1, 0) (0, 1) at (4, 1)
flag (cos(w*pi/180), sin(w*pi/180)) (-sin(w*pi/180), cos(w*pi/180)) at (P_x + (4 - P_x)*cos(w*pi/180) - (1 - P_y)*sin(w*pi/180), P_y + (4 - P_x)*sin(w*pi/180) + (1 - P_y)*cos(w*pi/180))
```

This pattern, "go there, do it, go back", works for everything: mirror in a line that passes by the origin, or zoom into a map around your finger.

## Four rows in space

For points in space, you write $`(x, y, z, 1)`$, and the matrices have 4 rows and 4 columns. Graphics cards are built to multiply exactly those, billions of times per second.

> [!PITFALL]
> A **direction** gets a 0 at the end, and not a 1. "North" is still north when the whole map slides. With $`(x, y, 0)`$, the last column is multiplied by 0, so directions turn, but they don't slide.

> [!TIP]
> `shift([2, 1]) * turn(90°, z) * shift([-2, -1])` ([try it](/math#shift%28%5B2%2C%201%5D%29%20%2A%20turn%2890%C2%B0%2C%20z%29%20%2A%20shift%28%5B-2%2C%20-1%5D%29)) does the hinge in one line. `turn(90°, z)` has three rows, so it fits.

## Practice

1. Write the matrix that slides by $`(5, -2)`$.
2. Where does it send the point $`(4, 4)`$?
3. Write the matrix that undoes it.
4. You slide by $`(5, -2)`$ and then by $`(1, 3)`$. By which vector do you slide in total?
5. You turn by 180° around $`(3, 1)`$. Where does $`(4, 4)`$ go?
6. Write the matrix for the turn in problem 5.
7. Write the matrix that makes everything twice as large, seen from the point $`(1, 1)`$, which stays where it is.
8. What's the determinant of a matrix that slides?
9. Points in space get a 1 as well. How many rows and columns do their matrices have? Write (rows, columns).

:::solution Answers
1. $`\begin{bmatrix}1 & 0 & 5 \\ 0 & 1 & -2 \\ 0 & 0 & 1\end{bmatrix}`$
2. $`(9, 2)`$
3. $`\begin{bmatrix}1 & 0 & -5 \\ 0 & 1 & 2 \\ 0 & 0 & 1\end{bmatrix}`$
4. $`(6, 1)`$
5. $`(2, -2)`$. From the center it was $`(1, 3)`$ away, and now it's $`(-1, -3)`$.
6. $`\begin{bmatrix}-1 & 0 & 6 \\ 0 & -1 & 2 \\ 0 & 0 & 1\end{bmatrix}`$
7. $`\begin{bmatrix}2 & 0 & -1 \\ 0 & 2 & -1 \\ 0 & 0 & 1\end{bmatrix}`$
8. $`1`$. It's a triangle with ones on the diagonal, so sliding changes no area.
9. $`(4, 4)`$
:::

## Self-check

> [!CHECK]
> - Why can't a 2 × 2 matrix slide a picture?
> - What does the last column of the 3 × 3 matrix do?
> - Which three steps turn a picture around any point?

## Checkpoint

With turns and slides in space, you can build a whole world. Now get it onto a flat screen: [LA28](/tracks/linear-algebra/la28-space-on-a-flat-screen).
