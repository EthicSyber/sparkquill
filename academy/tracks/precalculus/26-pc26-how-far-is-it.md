---
title: "PC26: How far is it?"
group: "Unit 2: Curves that move, points in space"
summary: The shortest way to a plane or a line is always the perpendicular one.
---
## What you'll learn

- how far a point is from a plane or from a line
- how to find the nearest point
- how everything in this unit fits together

## Straight down

*You hover above a sloping roof. How far away is it?* The shortest way to a plane goes along its normal ([GE18](/tracks/geometry/ge18-the-longest-side) says why: any other way would be the longest side of a right triangle).

Take the plane $`2x + 2y + z = 9`$ and the point $`P = (5, 4, 6)`$. Start at $`P`$ and go along the normal $`(2, 2, 1)`$, as in [PC25](/tracks/precalculus/pc25-lines-in-space). The place is $`(5 + 2t, 4 + 2t, 6 + t)`$:

```math
\begin{aligned}
2(5 + 2t) + 2(4 + 2t) + (6 + t) &= 9 \\
24 + 9t &= 9 \\
t &= -\frac{5}{3}
\end{aligned}
```

So you go $`\frac{5}{3}`$ times the normal, backward. The normal is $`\sqrt{4 + 4 + 1} = 3`$ long, and the way is $`\frac{5}{3} \cdot 3 = 5`$.

## The short way to the same answer

Look at the numbers again. 24 is what you get when you put $`P`$ into the left side. $`24 - 9 = 15`$ says how far you're off, and then you divide by the length of the normal: $`\frac{15}{3} = 5`$. That's always so:

```math
d = \frac{|ax_0 + by_0 + cz_0 - d_0|}{\sqrt{a^2 + b^2 + c^2}}
```

Here, $`(x_0, y_0, z_0)`$ is the point, and $`d_0`$ is the right side of the plane.

> **Put the point in, subtract the right side, and divide by the length of the normal.**

Without the bars, the sign tells you on which side of the plane you are. That's how a game knows whether you're in front of a wall or behind it.

The same rule works on paper, for a point and a line $`ax + by = c`$. *From $`(3, 5)`$ to $`3x + 4y = 4`$:*

```math
\frac{|3 \cdot 3 + 4 \cdot 5 - 4|}{\sqrt{3^2 + 4^2}} = \frac{25}{5} = 5
```

## From a point to a line in space

A line in space has no single normal. But two arrows make a parallelogram, and its area is one side times the height. The height is what you're looking for. With a point $`A`$ on the line, its arrow $`\vec{v}`$, and $`\vec{w} = P - A`$:

```math
d = \frac{|\vec{v} \times \vec{w}|}{|\vec{v}|}
```

*How far is $`(0, 0, 5)`$ from the line through the origin along $`(3, 0, 4)`$?* The cross product $`(3, 0, 4) \times (0, 0, 5)`$ is $`(0, -15, 0)`$, so it's $`\frac{15}{5} = 3`$.

```graph
alt: A line from the origin along v = (3, 0, 4) and the point P = (0, 0, 5), drawn in the xz-plane. A point F moves along the line with a slider. The distance from P to F is smallest, 3, when the segment is perpendicular to the line, at (2.4, 0, 3.2).
title: The shortest way
grid: none
x: -1..7
y: -1..7
slider s = 0.3 (0..1.4 step 0.05)
point A = (0, 0)
point V = (3, 4)
point P = (0, 5)
point F = (3s, 4s)
ray A V
segment P F
dashed segment A P
show "from P to F" = dist(P, F)
```

> [!TIP]
> [`dist((5, 4, 6), 2x + 2y + z = 9)`](/math#dist%28%285,%204,%206%29,%202x%20+%202y%20+%20z%20=%209%29) finds the distance to a plane, and `dist((3, 5), 3x + 4y = 4)` to a line on paper.

## The whole unit on one page

| You want | You take |
|---|---|
| a movement | two or three formulas with one clock |
| only the way, not the time | solve for t, or use $`\cos^2 t + \sin^2 t = 1`$ |
| a line, on paper or in space | a start and t times an arrow |
| a distance between points | Pythagoras, with one square for each direction |
| a sphere | three squares, and the radius squared |
| an angle | the dot product and the two lengths |
| a perpendicular arrow, or an area | the cross product |
| a plane | a normal and one point |
| a distance to a plane | put the point in, divide by the length of the normal |

## Practice

1. How far is $`(1, 2, 3)`$ from the plane $`2x + 2y + z = 0`$?
2. How far is the origin from $`2x - 3y + 6z = 14`$?
3. How far is $`(3, 1, 2)`$ from the plane $`z = -4`$?
4. On paper: how far is $`(1, 2)`$ from the line $`3x + 4y = 1`$?
5. How far apart are the parallel planes $`x + 2y + 2z = 3`$ and $`x + 2y + 2z = 9`$?
6. Which point of $`2x + 2y + z = 9`$ is nearest to the origin?
7. How far is $`(0, 5, 0)`$ from the line through the origin along $`(4, 3, 0)`$?
8. A sphere around $`(1, 1, 1)`$ just touches the plane $`x + 2y + 2z = 14`$. What's its radius?
9. The plane $`2x + 2y + z = 12`$ cuts the sphere $`x^2 + y^2 + z^2 = 25`$. What's the radius of the circle?

:::solution Answers
1. $`3`$, from $`\frac{9}{3}`$.
2. $`2`$, from $`\frac{14}{7}`$.
3. $`6`$
4. $`2`$, from $`\frac{10}{5}`$.
5. $`2`$. Take a point of the first one, such as $`(3, 0, 0)`$: $`\frac{|3 - 9|}{3}`$.
6. $`(2, 2, 1)`$. Go along the normal: $`4t + 4t + t = 9`$, so $`t = 1`$.
7. $`4`$, from $`\frac{20}{5}`$.
8. $`3`$, from $`\frac{|5 - 14|}{3}`$.
9. $`3`$. The plane is 4 away from the center, and $`5^2 - 4^2 = 3^2`$.
:::

## Self-check

> [!CHECK]
> - Why is the shortest way perpendicular?
> - What does the sign tell you, if you leave out the bars?
> - Which product do you need for a point and a line in space?

## Checkpoint

That's space. You've finished unit 2. Play the [Curves and space](/decks/curves-and-space) deck, where you type the answers, and [Endless curves and space](/decks/generate:space) for new numbers on every run.
