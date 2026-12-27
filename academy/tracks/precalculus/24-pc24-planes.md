---
title: "PC24: Planes"
group: "Unit 2: Curves that move, points in space"
summary: One arrow that sticks out says how a whole plane lies in space.
---
## What you'll learn

- how to describe a plane with one equation
- how to find the plane through three points
- how two planes lie to each other

## The arrow that sticks out

How do you say how a table top lies in space? You can't walk along it in one direction, there are too many. But there's one direction that is special: straight out of the table. An arrow perpendicular to a plane is called a **normal** of the plane, or $`\vec{n}`$.

Take a point $`P_0`$ on the plane. Another point $`P`$ is on it too if the way from $`P_0`$ to $`P`$ lies in the plane, and so is perpendicular to $`\vec{n}`$. And perpendicular means: the dot product is 0.

*The plane through $`(2, 1, 3)`$ with the normal $`(4, 5, 2)`$:*

```math
\begin{aligned}
4(x - 2) + 5(y - 1) + 2(z - 3) &= 0 \\
4x + 5y + 2z &= 19
\end{aligned}
```

> **In $`ax + by + cz = d`$, the numbers $`(a, b, c)`$ are the normal.** The $`d`$ comes from any point on the plane.

So an equation in $`x`$, $`y`$ and $`z`$ without squares is a **plane** in space, not a line. You can read off the normal at once, and to see whether a point is on the plane, put it in.

## Draw one

Find out where the plane cuts the axes. *For $`2x + 3y + 4z = 12`$*, put in 0 for two of the letters each time: $`(6, 0, 0)`$, $`(0, 4, 0)`$ and $`(0, 0, 3)`$. Connect these three points, and you see how the plane lies in the corner of the room:

```graph
alt: The plane 2x + 3y + 4z = 12 in the corner of a room. It cuts the axes at (6, 0, 0), (0, 4, 0) and (0, 0, 3), and these three points make a triangle. An arrow from the triangle shows the normal. A slider turns the view.
title: A plane in a corner
grid: none
x: -6.5..6
y: -3.5..5
slider w = 35 (0..90 step 5)
dashed segment (0, 0) (-7*sin(w°), -2.73*cos(w°)) "x"
dashed segment (0, 0) (5.5*cos(w°), -2.145*sin(w°)) "y"
dashed segment (0, 0) (0, 3.956) "z"
point A = (-6*sin(w°), -2.34*cos(w°))
point B = (4*cos(w°), -1.56*sin(w°))
point C = (0, 2.76)
polygon A B C
vector (-2*sin(w°) + 1.33333*cos(w°), 0.92 - 0.78*cos(w°) - 0.52*sin(w°)) (-3*sin(w°) + 2.83333*cos(w°), 2.76 - 1.17*cos(w°) - 1.105*sin(w°)) "n"
```

## Through three points

A stool with three legs never wobbles, because three points fix a plane, if they aren't on one line. *Which plane goes through $`A = (1, 0, 0)`$, $`B = (0, 2, 0)`$ and $`C = (0, 0, 3)`$?*

1. Two arrows in the plane: $`B - A = (-1, 2, 0)`$ and $`C - A = (-1, 0, 3)`$.
2. Their cross product is perpendicular to both, so it's the normal: $`(6, 3, 2)`$.
3. Put in $`A`$ for the right side: $`6 \cdot 1 + 3 \cdot 0 + 2 \cdot 0 = 6`$.

```math
6x + 3y + 2z = 6
```

Check it with $`B`$ and $`C`$: $`3 \cdot 2 = 6`$, and $`2 \cdot 3 = 6`$.

> [!TIP]
> [`plane((1, 0, 0), (0, 2, 0), (0, 0, 3))`](/math#plane%28%281,%200,%200%29,%20%280,%202,%200%29,%20%280,%200,%203%29%29) goes through these steps. `plane((2, 1, 3), [4, 5, 2])` takes a point and a normal.

## Two planes

Look at their normals:

| The normals | The planes |
|---|---|
| point in the same direction, or in the opposite one | are parallel |
| are perpendicular | are perpendicular, like the floor and a wall |
| anything else | cross in a line, at the angle between the normals |

*$`x + y + z = 1`$ and $`2x + 2y + 2z = 9`$* are parallel, because $`(2, 2, 2)`$ is twice $`(1, 1, 1)`$. They never meet, because half of 9 isn't 1.

> [!PITFALL]
> If the angle between the normals is more than 90°, take what's missing to 180°. The angle between two planes is never larger than 90°.

## Practice

1. What's a normal of $`3x - y + 2z = 7`$? Read it off.
2. Is $`(1, 2, 3)`$ on this plane?
3. What's the plane through $`(2, 1, 0)`$ with the normal $`(1, 4, -2)`$?
4. Where does $`2x + 3y + 6z = 12`$ cut the z-axis?
5. What's the plane through $`(3, 0, 0)`$, $`(0, 3, 0)`$ and $`(0, 0, 1)`$?
6. What's the plane through $`(1, 0, 0)`$, $`(0, 2, 0)`$ and $`(0, 0, 4)`$?
7. Which plane is parallel to $`2x - y + z = 3`$ and goes through the origin?
8. Are $`x + 2y - z = 4`$ and $`3x - y + z = 1`$ perpendicular?
9. What's the angle between $`x + y = 2`$ and $`y + z = 1`$, in degrees?

:::solution Answers
1. $`(3, -1, 2)`$
2. Yes, because $`3 - 2 + 6 = 7`$.
3. $`x + 4y - 2z = 6`$
4. $`(0, 0, 2)`$
5. $`x + y + 3z = 3`$
6. $`4x + 2y + z = 4`$
7. $`2x - y + z = 0`$
8. Yes, because $`3 - 2 - 1 = 0`$.
9. $`60^\circ`$, because the cosine is $`\frac{1}{\sqrt{2} \cdot \sqrt{2}} = \frac{1}{2}`$.
:::

## Self-check

> [!CHECK]
> - What do the numbers in front of $`x`$, $`y`$ and $`z`$ tell you?
> - Why do you need a cross product for three points?
> - How do you see that two planes are parallel?

## Checkpoint

Two planes cross in a line. How do you write a line in space? [PC25](/tracks/precalculus/pc25-lines-in-space).
