---
title: "LA28: Space on a flat screen"
group: "Unit 2: Matrices as machines"
summary: Turn the world with matrices, and then divide by the distance.
---
## What you'll learn

- how to turn things in space
- how a point in space gets onto a screen
- why things look smaller when they're far away

## Turns in space

In the plane, there's one way to turn. In space, you need an axis. A turn around the z-axis leaves $`z`$ alone and turns $`x`$ and $`y`$ as before:

```math
\begin{bmatrix}\cos\theta & -\sin\theta & 0 \\ \sin\theta & \cos\theta & 0 \\ 0 & 0 & 1\end{bmatrix}
```

You can find each such matrix with the question from [LA18](/tracks/linear-algebra/la18-where-the-arrows-land): where do the unit vectors land? The axis stays where it is, so its column is the unit vector itself. The other two turn in their own plane.

*Turn by 90° around the z-axis: where does* $`(2, 3, 5)`$ *go?* To $`(-3, 2, 5)`$.

The order counts here, even for turns. Put a book in front of you. Turn it a quarter around one axis, and then a quarter around another one. Now start again, and swap both turns. It lies differently.

## The simple screen: leave one out

The easiest way to draw space on paper is to drop one number. If you look along the z-axis, just forget $`z`$:

```math
\begin{bmatrix}1 & 0 & 0 \\ 0 & 1 & 0\end{bmatrix} \begin{bmatrix}x \\ y \\ z\end{bmatrix} = \begin{bmatrix}x \\ y\end{bmatrix}
```

That's linear, and it's used for building plans. But it doesn't look real: a house a mile away is as large as one next to you.

## The real screen: divide

Put your eye at the origin, looking along the z-axis, with a screen at the distance $`d`$. A point $`(x, y, z)`$ sends a straight ray to your eye. Where does the ray hit the screen? The two triangles are similar ([GE31](/tracks/geometry/ge31-measure-from-far-away)), so everything shrinks by the factor $`\frac{d}{z}`$:

```math
(x, y, z) \to \left(\frac{d \cdot x}{z}, \frac{d \cdot y}{z}\right)
```

> **Far away means a large** $`z`$**, and you divide by** $`z`$**. That's all the magic of perspective.**

*A lamp hangs at* $`(3, 1, 6)`$, *and* $`d = 2`$. It appears at $`(1, \frac{1}{3})`$.

This is a cube, seen from the front. Walk closer with $`d`$, and to the side with $`h`$:

```graph
alt: A cube in perspective. The front side is drawn with solid lines, the smaller back side and the edges between them with dashed lines. One slider chooses how far away the cube is, and the other one moves the eye to the side.
title: A cube in perspective
size: equal
x: -5..5
y: -3..3
xstep: 1
ystep: 1
slider d = 3 (1.5..8 step 0.5)
slider h = 1.5 (-3..3 step 0.5)
dashed segment (4*(-1 - h)/(d + 2), -4/(d + 2)) (4*(1 - h)/(d + 2), -4/(d + 2))
dashed segment (4*(1 - h)/(d + 2), -4/(d + 2)) (4*(1 - h)/(d + 2), 4/(d + 2))
dashed segment (4*(1 - h)/(d + 2), 4/(d + 2)) (4*(-1 - h)/(d + 2), 4/(d + 2))
dashed segment (4*(-1 - h)/(d + 2), 4/(d + 2)) (4*(-1 - h)/(d + 2), -4/(d + 2))
segment (4*(-1 - h)/d, -4/d) (4*(1 - h)/d, -4/d)
segment (4*(1 - h)/d, -4/d) (4*(1 - h)/d, 4/d)
segment (4*(1 - h)/d, 4/d) (4*(-1 - h)/d, 4/d)
segment (4*(-1 - h)/d, 4/d) (4*(-1 - h)/d, -4/d)
dashed segment (4*(-1 - h)/d, -4/d) (4*(-1 - h)/(d + 2), -4/(d + 2))
dashed segment (4*(1 - h)/d, -4/d) (4*(1 - h)/(d + 2), -4/(d + 2))
dashed segment (4*(1 - h)/d, 4/d) (4*(1 - h)/(d + 2), 4/(d + 2))
dashed segment (4*(-1 - h)/d, 4/d) (4*(-1 - h)/(d + 2), 4/(d + 2))
```

Painters of the Renaissance found this rule in the 15th century, and before that, most pictures looked flat.

## Railroad tracks

Two rails run away from you, at $`(1, -1, z)`$ and $`(-1, -1, z)`$. They're always 2 apart. On the screen with $`d = 1`$, they're $`\frac{2}{z}`$ apart. For $`z = 2`$ that's 1, and for $`z = 200`$ it's 0.01. Both run toward the same point, $`(0, 0)`$, though they never meet in space. It's called the **vanishing point**.

## Is that a matrix?

Dividing by $`z`$ isn't linear. But with the fourth number from [LA27](/tracks/linear-algebra/la27-slide-with-a-matrix), there's a way: a matrix copies $`z`$ into the last place, and after all the matrices are done, one single rule divides by the last number. So $`(6, 9, 12, 3)`$ stands for the point $`(2, 3, 4)`$. That's how a graphics card packs turning, sliding and perspective into one matrix, and it divides only once at the end.

> [!PITFALL]
> Points behind your eye have a negative $`z`$. The formula still gives a place on the screen, upside down. So games have to cut away everything behind the camera before they divide.

> [!TIP]
> `turn(90°, z) * [2, 3, 5]` ([try it](/math#turn%2890%C2%B0%2C%20z%29%20%2A%20%5B2%2C%203%2C%205%5D)) turns the point, and `turn(30°, x)` gives you the matrix for another axis.

## Practice

1. Turn $`(1, 4, 7)`$ by 90° around the z-axis.
2. Turn $`(1, 2, 3)`$ by 180° around the x-axis.
3. Write the matrix that drops $`y`$, so $`(x, y, z) \to (x, z)`$.

The eye is at the origin, and the screen at the distance $`d`$.

4. $`d = 2`$. Where does $`(6, 4, 4)`$ appear on the screen?
5. $`d = 2`$. Where does $`(6, 4, 8)`$ appear?
6. $`d = 1`$. A person is 2 meters tall and stands at $`z = 10`$. How tall is the person on the screen, in meters?
7. The person walks to $`z = 20`$. By which factor does the height on the screen change?
8. Which point in space does $`(8, 2, 6, 2)`$ stand for, after you divide by the last number?
9. Which point on the screen do the pictures of $`(3, 5, z)`$ get close to when $`z`$ gets larger and larger?

:::solution Answers
1. $`(-4, 1, 7)`$
2. $`(1, -2, -3)`$
3. $`\begin{bmatrix}1 & 0 & 0 \\ 0 & 0 & 1\end{bmatrix}`$
4. $`(3, 2)`$
5. $`(\frac{3}{2}, 1)`$. Twice as far away, and half as large.
6. $`0.2`$ meters
7. $`\frac{1}{2}`$
8. $`(4, 1, 3)`$
9. $`(0, 0)`$, the vanishing point.
:::

## Self-check

> [!CHECK]
> - Which column of a turn in space is a unit vector?
> - Why do things look smaller when they're far away?
> - Why isn't perspective linear?

## Checkpoint

A matrix doesn't need a picture. It can also know who's friends with whom: [LA29](/tracks/linear-algebra/la29-friends-of-friends).
