---
title: "GE54: Regular polygons"
group: "Unit 7: Area and volume"
summary: Cut it like a pizza. Every slice is the same triangle.
---
## What you'll learn

- what an apothem is
- one formula for every regular polygon
- how to get everything from the length of one side

## Slices from the center

A regular polygon has equal sides and equal angles, and a center that's equally far from all corners. Join it to the corners, and you get as many congruent triangles as there are sides.

```graph
alt: A regular hexagon. Segments from the center cut it into six equal triangles. The dashed apothem goes from the center to the middle of the lower side.
title: Six equal triangles
grid: none
x: -5..5
y: -4.6..4.2
polygon (4, 0) (2, 3.464) (-2, 3.464) (-4, 0) (-2, -3.464) (2, -3.464)
segment (0, 0) (4, 0)
segment (0, 0) (2, 3.464)
segment (0, 0) (-2, 3.464)
segment (0, 0) (-4, 0)
segment (0, 0) (-2, -3.464)
segment (0, 0) (2, -3.464)
dashed segment (0, 0) (0, -3.464)
text (0.12, -2.2) "a"
text (-0.2, -4.3) "s"
```

The height of such a triangle has its own name: the **apothem** $`a`$. It goes from the center to the middle of a side, at a right angle. It's also the radius of the inscribed circle.

One triangle has $`\frac{1}{2} \cdot s \cdot a`$. With $`n`$ of them, the bases make up the whole perimeter $`p`$:

> **The area of a regular polygon is half of apothem times perimeter:** $`A = \frac{1}{2} \cdot a \cdot p`$.

*A regular octagon has sides of 10 and an apothem of about 12.07:*

```math
\frac{1}{2} \cdot 12.07 \cdot 8 \cdot 10 \approx 482.8
```

## The hexagon

In a hexagon, the angle of each slice is $`360 \div 6 = 60`$ degrees, so the slices are equilateral. Six of them make

```math
6 \cdot \frac{\sqrt{3}}{4} \cdot s^2 = \frac{3\sqrt{3}}{2} \cdot s^2
```

*With sides of 4:* $`\frac{3\sqrt{3}}{2} \cdot 4^2 = 24\sqrt{3}`$, about 41.57.

> [!TIP]
> Bees build hexagons for a reason. Only triangles, squares and hexagons fill a plane without gaps ([GE25](/tracks/geometry/ge25-tilings)), and of these three, the hexagon holds the most for the same amount of wall.

## All from one side

For other polygons, tangent finds the apothem. Half of a slice is a right triangle. Its angle at the center is $`180 \div n`$, and half the side lies opposite it.

*A regular pentagon has sides of 6.* The angle is $`180 \div 5 = 36`$ degrees, half the side is 3, and the apothem is adjacent:

```math
\frac{3}{\tan 36^\circ} \approx 4.129
```

The perimeter is 30, so the area is $`\frac{1}{2} \cdot 4.129 \cdot 30 \approx 61.94`$.

> [!PITFALL]
> Two lengths start at the center, and they're easy to mix up. The **apothem** goes to the middle of a side, and the **radius** goes to a corner. The radius is longer.

## Practice

1. A regular polygon has a perimeter of 40 and an apothem of 5.5. How large is its area?
2. A regular hexagon has sides of 2. How large is its area? Give a simplified root.
3. You join the center of a regular 12-gon to its corners. How large is each angle at the center?
4. A square has sides of 10. How long is its apothem?
5. A regular hexagon has sides of 10. How long is its apothem? Give a simplified root.
6. A regular octagon has sides of 4. How long is its apothem? Round to two decimals.
7. A regular decagon has an area of 77 and an apothem of 5. How long is its perimeter?
8. A regular hexagon has a perimeter of 48. How far is a corner from the center?
9. A nut has six sides and is 24 mm wide from flat side to flat side. How long is its apothem?

:::solution Answers
1. 110, because $`\frac{1}{2} \cdot 5.5 \cdot 40 = 110`$.
2. $`6\sqrt{3}`$, because $`\frac{3\sqrt{3}}{2} \cdot 2^2 = 6\sqrt{3}`$.
3. 30°. There's one triangle for each side, and $`360 \div 12 = 30`$.
4. 5, because it's half as long as a side: $`10 \div 2 = 5`$.
5. $`5\sqrt{3}`$, because it's the altitude of an equilateral triangle: $`\sqrt{10^2 - 5^2} = 5\sqrt{3}`$.
6. 4.83, because $`\frac{2}{\tan 22.5^\circ} \approx 4.83`$.
7. 30.8. From $`\frac{1}{2} \cdot 5 \cdot x = 77`$ comes $`x = 30.8`$.
8. 8. The slices are equilateral, so it's as long as a side: $`48 \div 6 = 8`$.
9. 12, in millimeters. Two apothems make the whole width: $`24 \div 2 = 12`$.
:::

## Self-check

> [!CHECK]
> - Where does the apothem start, and where does it end?
> - Why does the whole perimeter turn up in the formula?
> - What's special about the slices of a hexagon?

## Checkpoint

More and more sides, thinner and thinner slices. What do you get in the end? [GE55](/tracks/geometry/ge55-area-of-a-circle).
