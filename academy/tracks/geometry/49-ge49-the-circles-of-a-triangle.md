---
title: "GE49: The circles of a triangle"
group: "Unit 6: Circles"
summary: One goes through its corners, the other touches its sides. And three lines meet in one point, twice.
---
## What you'll learn

- how to find the circle through three points
- how to find the largest circle that fits into a triangle
- why three lines meet in one point

## Through the corners

*Three villages want to share a school that's equally far from all of them. Where does it go?*

A point that's equally far from $`A`$ and $`B`$ lies on the perpendicular bisector of $`AB`$. A point that's equally far from $`B`$ and $`C`$ lies on the one of $`BC`$. Where these two cross, all three distances are equal. So the point is also equally far from $`A`$ and $`C`$, and the **third** bisector goes through it as well.

```graph
alt: A triangle A B C. The perpendicular bisectors of its sides meet at O. The circle around O goes through all three corners.
title: The circumscribed circle
grid: none
x: -5.4..5.4
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(205°), 4*sin(205°))
point B = (4*cos(335°), 4*sin(335°))
point C = (4*cos(70°), 4*sin(70°))
polygon A B C
segment O A
segment O B
segment O C
point K = ((A_x + B_x)/2, (A_y + B_y)/2)
point L = ((B_x + C_x)/2, (B_y + C_y)/2)
point M = ((A_x + C_x)/2, (A_y + C_y)/2)
segment O K
segment O L
segment O M
angle O K B
angle O L C
angle O M A
```

> **The perpendicular bisectors of a triangle meet in one point.** It's the center of the circle through all three corners, the **circumscribed circle**.

So any three points that don't lie on a line have exactly one circle through them. In a right triangle, its center is the midpoint of the hypotenuse, as Thales says. In an obtuse one, it lies outside.

## Touching the sides

*You want to cut the largest possible round table top out of a triangular board.* Its center must be equally far from all three **sides**.

A point is equally far from both sides of an angle when it lies on the bisector ([GE16](/tracks/geometry/ge16-put-it-to-use)). So take two bisectors. Where they cross, the distances to all three sides are equal, and the third bisector goes through that point, too.

```graph
alt: A right triangle A B C with sides of 6, 8 and 10. The bisectors of its angles meet at I. The circle around I with a radius of 2 touches all three sides.
title: The inscribed circle
grid: none
x: -1..9
y: -0.9..6.9
point C = (0, 0)
point A = (8, 0)
point B = (0, 6)
polygon A B C
point I = (2, 2)
circle I 2
segment I A
segment I B
segment I C
angle A C B
```

> **The angle bisectors of a triangle meet in one point.** It's the center of the circle that touches all three sides, the **inscribed circle**.

## How large is the inscribed circle?

*The right triangle in the drawing has legs of 6 and 8 and a hypotenuse of 10.* At the right angle, the tangents are as long as the radius $`r`$, because there's a small square. The rest of the legs, $`6 - r`$ and $`8 - r`$, are tangents as well, and they come again on the hypotenuse:

```math
\begin{aligned}
(6 - r) + (8 - r) &= 10 && \text{add like terms} \\
14 - 2r &= 10 && \text{subtract 14} \\
-2r &= -4 && \text{divide by -2} \\
r &= 2
\end{aligned}
```

The unit about area has a formula for every triangle.

> [!PITFALL]
> Don't mix them up. **Bisectors of the sides** go to the circle through the corners, and **bisectors of the angles** go to the circle inside.

## Two more points

- The three **altitudes** of a triangle meet in one point, too.
- So do the three **medians**, the segments from each corner to the midpoint of the opposite side. That point cuts each median in the ratio 2 to 1, with the longer part at the corner. It's the point on which a cardboard triangle balances on a pencil.

```graph
alt: A triangle A B C that you can drag. Its three medians always meet in one point, G.
grid: none
x: -5.6..6.6
y: -3.4..5.4
drag A = (-4, -2) step 1
drag B = (5, -2) step 1
drag C = (1, 4) step 1
polygon A B C
point K = ((A_x + B_x)/2, (A_y + B_y)/2)
point L = ((B_x + C_x)/2, (B_y + C_y)/2)
point M = ((A_x + C_x)/2, (A_y + C_y)/2)
segment C K
segment A L
segment B M
point G = ((A_x + B_x + C_x)/3, (A_y + B_y + C_y)/3)
show "CG" = dist(C, G)
show "GK" = dist(G, K)
```

*Why 2 to 1?* $`KL`$, between the midpoints of $`AB`$ and $`BC`$, is a midsegment: parallel to $`AC`$ and half as long. So $`\triangle ACG \sim \triangle LKG`$, with the factor 2. $`CG`$ is twice as long as $`GK`$.

> [!TIP]
> In an equilateral triangle, all four points are the same one. Then the radius of the outer circle is exactly twice that of the inner one.

## Practice

1. Which lines do you draw to find the center of the circle through three points?
2. Which lines do you draw to find the center of the circle that touches all three sides?
3. A right triangle has a hypotenuse of 26. How long is the radius of its circumscribed circle?
4. A right triangle has legs of 5 and 12. How long is the radius of its inscribed circle?
5. In $`\triangle ABC`$, the bisectors meet at $`I`$. $`\angle A`$ is 50° and $`\angle B`$ is 70°. How large is $`\angle AIB`$?
6. A median is 15 long. How far is the point where the medians meet from the corner?
7. $`O`$ is the center of the circumscribed circle of $`\triangle ABC`$, and $`\angle C`$ is 40°. How large is $`\angle AOB`$?
8. An equilateral triangle has an altitude of 9. How long is the radius of its inscribed circle?
9. Where does the center of the circumscribed circle lie in an obtuse triangle?

:::solution Answers
1. The perpendicular bisectors of two sides. The third is only a check.
2. The bisectors of two angles.
3. 13, because the hypotenuse is a diameter, and $`26 \div 2 = 13`$.
4. 2. From $`(5 - x) + (12 - x) = 13`$ comes $`x = 2`$.
5. 120°. Half of each angle is left at $`A`$ and $`B`$, and $`180 - 25 - 35 = 120`$.
6. 10. It's two thirds of the median, and $`15 \div 3 \cdot 2 = 10`$.
7. 80°. It's the central angle over the same arc, and $`2 \cdot 40 = 80`$.
8. 3. The center is also where the medians meet, and the altitude is a median: $`9 \div 3 = 3`$.
9. Outside, beyond the longest side.
:::

## Self-check

> [!CHECK]
> - Why does the third bisector go through the same point as the first two?
> - What is each of the two circles good for?
> - Where does a triangle balance?

## The whole unit on one page

| Rule | From |
|---|---|
| the perpendicular from the center halves a chord | [GE41](/tracks/geometry/ge41-circles-and-chords) |
| an arc has as many degrees as its central angle | [GE42](/tracks/geometry/ge42-arcs-and-angles) |
| an inscribed angle is half of its arc, and 90° in a half circle | [GE43](/tracks/geometry/ge43-inscribed-angles) |
| four points on a circle: opposite angles make 180° | [GE44](/tracks/geometry/ge44-four-points-on-a-circle) |
| a tangent is perpendicular to the radius, and two are equal | [GE45](/tracks/geometry/ge45-tangents) |
| corner inside: half the sum, outside: half the difference | [GE46](/tracks/geometry/ge46-where-lines-cross) |
| $`PA \cdot PB = PC \cdot PD`$, and $`PT^2 = PA \cdot PB`$ | [GE47](/tracks/geometry/ge47-products-of-pieces) |
| $`C = 2\pi r`$, and an arc is its share of that | [GE48](/tracks/geometry/ge48-pi) |
| perpendicular bisectors: outer circle, angle bisectors: inner circle | this lesson |

## Checkpoint

That's unit 6. Test yourself with [Circles](/decks/circles), or practice without end with [Endless circles](/decks/generate:circles). The next unit measures surfaces and bodies: area and volume.
