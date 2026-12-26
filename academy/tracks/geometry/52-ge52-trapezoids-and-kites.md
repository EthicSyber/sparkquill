---
title: "GE52: Trapezoids, rhombuses and kites"
group: "Unit 7: Area and volume"
summary: Two shapes, two diagonals, and no new idea at all: only triangles.
---
## What you'll learn

- the area of a trapezoid
- the area of a kite and a rhombus from the diagonals
- how to find the area of any polygon

## One diagonal, two triangles

A trapezoid has two parallel sides, $`a`$ and $`b`$. A diagonal cuts it into two triangles. They have different bases, but the **same** height, the distance between the parallels.

```graph
alt: A trapezoid with the lower base a and the upper base b. A dashed diagonal cuts it into two triangles. The height h is the distance between the bases.
title: Two triangles with one height
grid: none
x: -1..10
y: -1.2..5.2
polygon (0, 0) (9, 0) (6, 4) (2, 4)
dashed segment (0, 0) (6, 4)
dashed segment (2, 0) (2, 4)
text (4.6, -0.8) "a"
text (3.9, 4.25) "b"
text (2.15, 0.5) "h"
```

The first triangle has $`\frac{1}{2} \cdot a \cdot h`$, and the second has $`\frac{1}{2} \cdot b \cdot h`$. Together:

> **The area of a trapezoid is half the sum of the bases, times the height:** $`A = \frac{1}{2}(a + b) \cdot h`$.

*The bases are 9 and 4, and the height is 4:*

```math
\frac{1}{2} \cdot (9 + 4) \cdot 4 = 26
```

Half the sum of the bases is the midsegment ([GE24](/tracks/geometry/ge24-the-midsegment)). So the area is also midsegment times height, as if you had straightened the trapezoid into a rectangle.

> [!TIP]
> Put in $`b = 0`$, and you get the triangle. Put in $`b = a`$, and you get the parallelogram. One formula holds all three.

## Diagonals at right angles

In a kite and in a rhombus, the diagonals are perpendicular. Draw a rectangle around it, with sides parallel to the diagonals $`e`$ and $`f`$:

```graph
alt: A kite inside a dashed rectangle. Its diagonals are perpendicular, and the rectangle is as wide and as high as the diagonals are long.
title: Half of the rectangle
grid: none
x: -1..9
y: -1..5.6
polygon (0, 2.5) (3, 0) (8, 2.5) (3, 5)
segment (0, 2.5) (8, 2.5)
segment (3, 0) (3, 5)
dashed segment (0, 0) (8, 0)
dashed segment (8, 0) (8, 5)
dashed segment (8, 5) (0, 5)
dashed segment (0, 5) (0, 0)
text (5.6, 2.65) "e"
text (3.15, 1.2) "f"
```

The diagonals cut the rectangle into four smaller ones, and the sides of the kite cut each of those in half. So:

> **The area of a kite or a rhombus is half the product of its diagonals:** $`A = \frac{1}{2} \cdot e \cdot f`$.

*A rhombus has diagonals of 16 and 12.* Its area is $`\frac{1}{2} \cdot 16 \cdot 12 = 96`$. And its side? Half the diagonals are 8 and 6, so it's $`\sqrt{8^2 + 6^2} = 10`$.

A rhombus is also a parallelogram, so base times height works as well. From $`10x = 96`$ you get its height: 9.6.

> [!PITFALL]
> This rule needs a right angle between the diagonals. It's wrong for most other shapes, even for a rectangle that isn't a square.

## Any polygon

Land isn't shaped like a textbook. Surveyors cut it into triangles, measure each one, and add. That always works, because every polygon can be cut into triangles ([GE19](/tracks/geometry/ge19-the-angles-of-a-polygon)).

*A garden has a side of 20 m. On one side of it lies a triangle with a height of 9 m, and on the other a rectangle, 20 m by 12 m.*

```math
\frac{1}{2} \cdot 20 \cdot 9 + 20 \cdot 12 = 330
```

It has 330 m².

## Practice

1. A trapezoid has bases of 12 and 8 and a height of 5. How large is its area?
2. A kite has diagonals of 9 and 14. How large is its area?
3. A trapezoid has a midsegment of 15 and a height of 6. How large is its area?
4. A trapezoid has an area of 60 and bases of 7 and 13. How large is its height?
5. A rhombus has a side of 13 and a diagonal of 10. How large is its area?
6. An isosceles trapezoid has bases of 16 and 10, and its legs are 5. How large is its area?
7. A square has a diagonal of 10. How large is its area?
8. A trapezoid has an area of 54, a height of 6, and one base is 7. How long is the other one?
9. A dam is 4 m wide at the top, 20 m wide at the bottom, and 6 m high. How large is its cross-section?

:::solution Answers
1. 50, because $`\frac{1}{2} \cdot (12 + 8) \cdot 5 = 50`$.
2. 63, because $`\frac{1}{2} \cdot 9 \cdot 14 = 63`$.
3. 90, because $`15 \cdot 6 = 90`$.
4. 6. From $`\frac{1}{2} \cdot (7 + 13) \cdot x = 60`$ comes $`x = 6`$.
5. 120. Half of the other diagonal is $`\sqrt{13^2 - 5^2} = 12`$, so it's 24, and $`\frac{1}{2} \cdot 10 \cdot 24 = 120`$.
6. 52. The long base sticks out by 3 on each side, so the height is $`\sqrt{5^2 - 3^2} = 4`$, and $`\frac{1}{2} \cdot (16 + 10) \cdot 4 = 52`$.
7. 50. A square is a rhombus: $`\frac{1}{2} \cdot 10 \cdot 10 = 50`$.
8. 11. From $`\frac{1}{2} \cdot (7 + x) \cdot 6 = 54`$ comes $`x = 11`$.
9. 72 m², because $`\frac{1}{2} \cdot (4 + 20) \cdot 6 = 72`$.
:::

## Self-check

> [!CHECK]
> - Why do both triangles in a trapezoid have the same height?
> - What has to be true before you multiply the diagonals?
> - How would you measure a field with five corners?

## Checkpoint

Sometimes nobody tells you the height of a triangle. Then its sides and angles have to do: [GE53](/tracks/geometry/ge53-triangles-without-a-height).
