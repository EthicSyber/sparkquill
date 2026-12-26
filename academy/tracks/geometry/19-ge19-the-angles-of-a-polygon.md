---
title: "GE19: The angles of a polygon"
group: "Unit 3: Four sides and more"
summary: Cut any shape into triangles, and you know what its angles add up to.
---
## What you'll learn

- what a polygon is
- how large its angles are together
- how large each angle of a regular polygon is

## Polygons

A **polygon** is a closed shape made of segments that only meet at their ends. A triangle is one, and so is every shape with four sides or more. It has as many corners as sides.

| Sides | Name | | Sides | Name |
|---|---|---|---|---|
| 3 | triangle | | 6 | hexagon |
| 4 | quadrilateral | | 8 | octagon |
| 5 | pentagon | | 10 | decagon |

You name a polygon by its corners, going **around**: $`ABCD`$ is a quadrilateral with the sides $`AB`$, $`BC`$, $`CD`$ and $`DA`$. A segment between two corners that isn't a side is a **diagonal**. $`ABCD`$ has two of them, $`AC`$ and $`BD`$.

In this unit no corner points inward. Such polygons are called **convex**.

## Cut it into triangles

What do the angles of a quadrilateral add up to? Draw one diagonal, and there are two triangles. Each has 180°, so together it's

```math
2 \cdot 180 = 360
```

Do the same with a pentagon. From one corner, you can draw two diagonals, and they cut it into three triangles.

```graph
alt: A pentagon A B C D E. The diagonals from A to C and from A to D cut it into three triangles.
title: Five sides, three triangles
grid: none
x: -3..7
y: -0.8..6
point A = (0, 0)
point B = (4, 0)
point C = (5.4, 3.2)
point D = (2.2, 5.2)
point E = (-1.2, 3)
polygon A B C D E
segment A C
segment A D
```

The angles of the triangles are exactly the angles of the pentagon, only some of them cut into pieces. So they add up to $`3 \cdot 180 = 540`$ degrees.

Every new side adds one more triangle. There are always **two fewer** triangles than sides:

| Sides | Triangles | Angles together |
|---|---|---|
| 3 | 1 | 180° |
| 4 | 2 | 360° |
| 5 | 3 | 540° |
| 6 | 4 | 720° |
| $`n`$ | $`n - 2`$ | $`(n - 2) \cdot 180^\circ`$ |

*Three angles of a quadrilateral are 80°, 95° and 110°. How large is the fourth?*

```math
360 - 80 - 95 - 110 = 75
```

## Regular polygons

A polygon is **regular** when all its sides are equal **and** all its angles are equal. Then you can share the sum evenly. In a regular hexagon, each angle is

```math
720 \div 6 = 120
```

degrees. Change the number of sides, and watch the angle grow:

```graph
alt: A regular polygon inside a circle. A slider changes the number of sides from 3 to 12. The more sides, the larger each angle, and the closer the shape comes to a circle.
grid: none
x: -4..4
y: -3.4..3.4
slider n = 6 (3..12 step 1)
circle (0, 0) 3
polygon (3, 0) (3*cos(360°/n), 3*sin(360°/n)) (3*cos((2+n-abs(2-n))/2*360°/n), 3*sin((2+n-abs(2-n))/2*360°/n)) (3*cos((3+n-abs(3-n))/2*360°/n), 3*sin((3+n-abs(3-n))/2*360°/n)) (3*cos((4+n-abs(4-n))/2*360°/n), 3*sin((4+n-abs(4-n))/2*360°/n)) (3*cos((5+n-abs(5-n))/2*360°/n), 3*sin((5+n-abs(5-n))/2*360°/n)) (3*cos((6+n-abs(6-n))/2*360°/n), 3*sin((6+n-abs(6-n))/2*360°/n)) (3*cos((7+n-abs(7-n))/2*360°/n), 3*sin((7+n-abs(7-n))/2*360°/n)) (3*cos((8+n-abs(8-n))/2*360°/n), 3*sin((8+n-abs(8-n))/2*360°/n)) (3*cos((9+n-abs(9-n))/2*360°/n), 3*sin((9+n-abs(9-n))/2*360°/n)) (3*cos((10+n-abs(10-n))/2*360°/n), 3*sin((10+n-abs(10-n))/2*360°/n)) (3*cos((11+n-abs(11-n))/2*360°/n), 3*sin((11+n-abs(11-n))/2*360°/n))
show "Sides" = n
show "All angles" = (n - 2)*180
show "Each angle" = (n - 2)*180/n
```

> [!PITFALL]
> Equal sides alone aren't enough. A square that's pushed over still has four equal sides, but two sharp and two wide angles. It isn't regular.

## Once around

Walk along the edge of a polygon. At every corner you turn a little, by the exterior angle. When you're back where you started, you look the same way as at the beginning, so you've turned once all the way around.

> **The exterior angles of a convex polygon, one at each corner, add up to 360°.** The number of sides doesn't matter.

*How large is each angle of a regular polygon with 12 sides?* Each exterior angle is $`360 \div 12 = 30`$ degrees, and the angle inside makes a line with it: $`180 - 30 = 150`$. That's quicker than the sum.

*Each angle of a regular polygon is 140°. How many sides does it have?* Each exterior angle is $`180 - 140 = 40`$ degrees, so there are $`360 \div 40 = 9`$ of them.

> [!TIP]
> When you know the number of sides, both ways work. When you know the **angle** and look for the sides, go over the exterior angle.

## Practice

1. What do the angles of an octagon add up to?
2. Four angles of a pentagon are 100°, 120°, 90° and 115°. How large is the fifth?
3. How large is each angle of a regular pentagon?
4. How large is each angle of a regular decagon?
5. Each exterior angle of a regular polygon is 24°. How many sides does it have?
6. Each angle of a regular polygon is 156°. How many sides does it have?
7. The angles of a quadrilateral are $`x`$, $`2x`$, $`x + 30`$ and 90. How large is the first one?
8. The angles of a polygon add up to 1260°. How many sides does it have?
9. Can each angle of a regular polygon be 130°?

:::solution Answers
1. 1080°, because $`(8 - 2) \cdot 180 = 1080`$.
2. 115°, because $`540 - 100 - 120 - 90 - 115 = 115`$.
3. 108°, because $`540 \div 5 = 108`$.
4. 144°, because $`360 \div 10 = 36`$ and $`180 - 36 = 144`$.
5. 15, because $`360 \div 24 = 15`$.
6. 15, because $`180 - 156 = 24`$ and $`360 \div 24 = 15`$.
7. 60°. From $`x + 2x + x + 30 + 90 = 360`$ comes $`x = 60`$.
8. 9. There are $`1260 \div 180 = 7`$ triangles, and $`7 + 2 = 9`$ sides.
9. No. Each exterior angle would be 50°, and $`360 \div 50 = 7.2`$ isn't a whole number.
:::

## Self-check

> [!CHECK]
> - Into how many triangles can you cut a polygon with 7 sides?
> - What does "regular" ask for?
> - Why do exterior angles always add up to 360°?

## Checkpoint

The quadrilaterals are the richest family of all. It begins with the one whose sides are parallel in pairs: [GE20](/tracks/geometry/ge20-parallelograms).
