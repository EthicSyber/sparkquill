---
title: "GE53: A triangle without a height"
group: "Unit 7: Area and volume"
summary: Three sides, or two sides and an angle: that fixes the triangle, so it fixes the area.
---
## What you'll learn

- the area from two sides and the angle between them
- the area from three sides
- how the inscribed circle comes in

By SAS and SSS, two sides with the angle between them, or three sides, leave only one triangle. So its area is fixed too, and there has to be a way to work it out.

## Two sides and the angle

The height you're missing is part of a right triangle:

```graph
alt: A triangle with a base b and a side a that starts at the corner C. The dashed height is opposite the angle at C.
title: The height from an angle
grid: none
x: -1..9
y: -1.2..5.2
point C = (0, 0)
point A = (8, 0)
point B = (3, 4)
point H = (3, 0)
polygon C A B
dashed segment B H
angle A C B
angle B H A
text (1.1, 2.3) "a"
text (4, -0.8) "b"
text (3.2, 1.5) "h"
```

$`\sin C`$ is the opposite side over the hypotenuse, $`h \div a`$. So $`h = a \cdot \sin C`$, and with that:

> **The area is half the product of two sides, times the sine of the angle between them:** $`A = \frac{1}{2} \cdot a \cdot b \cdot \sin C`$.

*Two sides are 8 and 11, with 40° between them:*

```math
\frac{1}{2} \cdot 8 \cdot 11 \cdot \sin 40^\circ \approx 28.28
```

> [!PITFALL]
> It has to be the angle **between** the two sides. If you know another one, find this one first: the three make 180°.

A special case you'll meet all the time is the **equilateral** triangle. All sides are $`a`$, and the angle is 60°, with $`\sin 60^\circ = \frac{\sqrt{3}}{2}`$. So:

> **An equilateral triangle has the area** $`A = \frac{\sqrt{3}}{4} \cdot a^2`$.

## Three sides

*A triangle has sides of 13, 14 and 15. How large is it?* Drop the altitude on the side of 14. It cuts off a piece, $`x`$, and leaves $`14 - x`$. Pythagoras knows the height twice:

```math
\begin{aligned}
13^2 - x^2 &= 15^2 - (14 - x)^2 && \text{multiply out} \\
169 - x^2 &= 29 + 28x - x^2 && \text{add } x^2 \\
169 &= 29 + 28x && \text{subtract 29} \\
140 &= 28x && \text{divide by 28} \\
5 &= x
\end{aligned}
```

The height is $`\sqrt{13^2 - 5^2} = 12`$, and the area is $`\frac{1}{2} \cdot 14 \cdot 12 = 84`$.

You can do the same once with letters, and never again. It takes a page, and this is what's left at the end, **Heron's formula**. First take half the perimeter, $`s`$:

```math
s = \frac{a + b + c}{2}
```

```math
A = \sqrt{s(s - a)(s - b)(s - c)}
```

For the triangle above, $`s = 21`$, and the formula agrees:

```math
\sqrt{21 \cdot (21 - 13) \cdot (21 - 14) \cdot (21 - 15)} = 84
```

> [!TIP]
> If one of the brackets is 0 or less, you haven't miscalculated: there's no such triangle. One side is as long as the two others together, or longer ([GE18](/tracks/geometry/ge18-the-longest-side)).

## The circle inside

Join the center of the inscribed circle to the three corners. That makes three triangles. The base of each is a side, and the height of each is the radius $`r`$, because the circle touches the sides at a right angle.

```graph
alt: A triangle with its inscribed circle. Segments join the center I to the three corners and cut the triangle into three.
title: Three triangles with the height r
grid: none
x: -1..15
y: -1.2..13
point A = (0, 0)
point B = (14, 0)
point C = (5, 12)
polygon A B C
point I = (6, 4)
circle I 4
segment I A
segment I B
segment I C
point H = (6, 0)
dashed segment I H
text (6.3, 1.6) "r"
```

Together: $`A = \frac{1}{2} \cdot r \cdot (a + b + c)`$, or shorter, $`A = r \cdot s`$. That's the formula [GE49](/tracks/geometry/ge49-the-circles-of-a-triangle) promised.

*For the triangle of 13, 14 and 15:* from $`21x = 84`$ comes $`x = 4`$. The largest circle in it has a radius of 4.

## Practice

1. Two sides of a triangle are 6 and 10, with 30° between them. How large is its area?
2. Two sides are 7 and 12, with 65° between them. How large is the area? Round to two decimals.
3. An equilateral triangle has sides of 6. How large is its area? Give a simplified root.
4. A triangle has sides of 5, 5 and 6. How large is its area?
5. A triangle has sides of 7, 15 and 20. How large is its area?
6. A triangle has sides of 9, 10 and 17. How large is its area?
7. How large is the radius of the inscribed circle of the triangle with sides of 9, 10 and 17?
8. A parallelogram has sides of 9 and 4, and an angle of 30°. How large is its area?
9. What does Heron's formula give for 3, 4 and 7, and what does that mean?

:::solution Answers
1. 15. The sine of 30° is one half: $`\frac{1}{2} \cdot 6 \cdot 10 \cdot \frac{1}{2} = 15`$.
2. 38.06, because $`\frac{1}{2} \cdot 7 \cdot 12 \cdot \sin 65^\circ \approx 38.06`$.
3. $`9\sqrt{3}`$, because $`\frac{\sqrt{3}}{4} \cdot 6^2 = 9\sqrt{3}`$.
4. 12, because $`s`$ is 8, and $`\sqrt{8 \cdot 3 \cdot 3 \cdot 2} = 12`$.
5. 42, because $`s`$ is 21, and $`\sqrt{21 \cdot 14 \cdot 6 \cdot 1} = 42`$.
6. 36, because $`s`$ is 18, and $`\sqrt{18 \cdot 9 \cdot 8 \cdot 1} = 36`$.
7. 2. From $`18x = 36`$ comes $`x = 2`$.
8. 18. It's two triangles, so there's no "half": $`9 \cdot 4 \cdot \frac{1}{2} = 18`$.
9. 0, because $`s`$ is 7, and $`\sqrt{7 \cdot 4 \cdot 3 \cdot 0} = 0`$. The two short sides lie flat on the long one.
:::

## Self-check

> [!CHECK]
> - Where does the sine come from in the first formula?
> - What is $`s`$ in Heron's formula?
> - Why is the radius of the inscribed circle a height?

## Checkpoint

The trick with the circle inside works for more than three sides: [GE54](/tracks/geometry/ge54-regular-polygons).
