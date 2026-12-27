---
title: "TR56: Cut it into triangles"
group: "Unit 5: Triangles without a right angle"
summary: A diagonal turns four corners into two triangles, and you can solve those.
---
## What you'll learn

- how to measure a piece of land with four corners
- how the diagonals of a parallelogram belong to its sides
- how all tools of the unit fit together

## Four sides aren't enough

Three sides fix a triangle. Four sides fix nothing: push a square frame at one corner, and it becomes a rhombus. You need one more part, an angle or a **diagonal**. And a diagonal cuts the shape into two triangles.

*A piece of land has the sides 50 m, 40 m, 45 m and 60 m, in this order. The angle between the first two is 100°. How large is it?*

```graph
alt: A piece of land with the four corners A, B, C and D. A B is 50, B C is 40, C D is 45 and D A is 60 meters long. The angle at B is 100 degrees. The dashed diagonal from A to C cuts it into two triangles.
title: Five parts, two triangles
size: equal
grid: none
x: -8..68
y: -46..50
point A = (0, 0)
point C = (sqrt(4100 - 4000*cos(100°)), 0)
point B = ((50^2 + 4100 - 4000*cos(100°) - 40^2)/(2*sqrt(4100 - 4000*cos(100°))), sqrt(50^2 - ((50^2 + 4100 - 4000*cos(100°) - 40^2)/(2*sqrt(4100 - 4000*cos(100°))))^2))
point D = ((60^2 + 4100 - 4000*cos(100°) - 45^2)/(2*sqrt(4100 - 4000*cos(100°))), -sqrt(60^2 - ((60^2 + 4100 - 4000*cos(100°) - 45^2)/(2*sqrt(4100 - 4000*cos(100°))))^2))
polygon A B C D
dashed segment A C "e"
angle A B C "100°"
text (17, 20) "50 m"
text (57, 19) "40 m"
text (61, -21) "45 m"
text (15, -23) "60 m"
```

The upper triangle has two sides and the angle between them. That gives its area, and the diagonal $`e`$:

```math
\frac{1}{2} \cdot 50 \cdot 40 \cdot \sin 100^\circ \approx 984.81
```

```math
\begin{aligned}
e^2 &= 50^2 + 40^2 - 2 \cdot 50 \cdot 40 \cdot \cos 100^\circ \\
e^2 &\approx 4794.59 \\
e &\approx 69.24
\end{aligned}
```

Now the lower triangle has three sides: 45, 60 and 69.24. Half of its perimeter is 87.12, and Heron does the rest:

```math
\sqrt{87.12 \cdot 42.12 \cdot 27.12 \cdot 17.88} \approx 1333.93
```

Together, that's about 2319 square meters.

> **Every shape with straight sides can be cut into triangles. If you can solve a triangle, you can solve them all.**

## The parallelogram

A parallelogram has only two angles, $`C`$ and $`180^\circ - C`$. Their cosines are opposite numbers. So one diagonal gets the correction with a minus, and the other one with a plus:

```math
\begin{aligned}
e^2 &= a^2 + b^2 - 2ab\cos C \\
f^2 &= a^2 + b^2 + 2ab\cos C
\end{aligned}
```

Add the two lines, and the cosines are gone:

```math
e^2 + f^2 = 2(a^2 + b^2)
```

*A parallelogram has the sides 6 and 10 and an angle of 60°.* The short diagonal is $`\sqrt{136 - 60} \approx 8.72`$, and the long one is $`\sqrt{136 + 60} = 14`$. Its area is two triangles, $`ab\sin C`$, so $`60\sin 60^\circ \approx 51.96`$.

## The whole unit on one page

| You want | Tool | From |
|---|---|---|
| a side or an angle, and you have a pair | $`\frac{a}{\sin A} = \frac{b}{\sin B}`$ | [TR47](/tracks/trigonometry/tr47-the-law-of-sines) |
| to know how many triangles there are | compare $`a`$ with $`b\sin A`$ and with $`b`$ | [TR48](/tracks/trigonometry/tr48-two-triangles-one-or-none) |
| the third side | $`c^2 = a^2 + b^2 - 2ab\cos C`$ | [TR49](/tracks/trigonometry/tr49-the-law-of-cosines) |
| an angle from three sides | $`\cos C = \frac{a^2 + b^2 - c^2}{2ab}`$ | [TR50](/tracks/trigonometry/tr50-three-sides-three-angles) |
| the circle around it | $`2R = \frac{a}{\sin A}`$ | [TR52](/tracks/trigonometry/tr52-the-same-number-three-times) |
| the area | $`T = \frac{1}{2}ab\sin C`$, or Heron | [TR53](/tracks/trigonometry/tr53-where-herons-formula-comes-from) |

## Practice

Round to two decimals if the value isn't exact.

1. A parallelogram has the sides 5 and 8 and an angle of 60°. How long is the short diagonal?
2. A parallelogram has the sides 5 and 8 and an angle of 60°. How long is the long diagonal?
3. A parallelogram has the sides 5 and 8 and an angle of 30°. What is its area?
4. A parallelogram has the sides 7 and 9, and one diagonal is 8. How long is the other one?
5. A rhombus has the side 10 and an angle of 40°. What is its area?
6. A regular pentagon has a circle with the radius 6 around it. What is its area?
7. In a four-sided shape $`ABCD`$, $`AB = 9`$, $`BC = 12`$, and there's a right angle at $`B`$. How long is the diagonal $`AC`$?
8. In the shape of problem 7, $`CD = 13`$ and $`DA = 14`$. What is its area?
9. The diagonals of a four-sided shape are 10 and 12 long and cross at an angle of 30°. What is its area?

:::solution Answers
1. $`7`$, because $`25 + 64 - 40 = 49`$.
2. $`11.36`$, because $`25 + 64 + 40 = 129`$.
3. $`20`$, from $`5 \cdot 8 \cdot \sin 30^\circ`$.
4. $`14`$, because $`2(49 + 81) - 64 = 196`$.
5. $`64.28`$, from $`100\sin 40^\circ`$.
6. $`85.6`$. It's five triangles with two sides of 6 and an angle of 72° between them.
7. $`15`$, by Pythagoras.
8. $`138`$. The right triangle has 54, and the one with 13, 14 and 15 has 84.
9. $`30`$. The diagonals make four triangles, and together they are $`\frac{1}{2} \cdot 10 \cdot 12 \cdot \sin 30^\circ`$.
:::

## Self-check

> [!CHECK]
> - Why don't four sides fix a shape?
> - What does a diagonal give you?
> - Where do the cosines go when you add the squares of the two diagonals?

## Checkpoint

That's unit 5. Test yourself with [Triangles without a right angle](/decks/triangles-without-a-right-angle), where you type the answers, or practice without end with [Endless triangles](/decks/generate:triangles).
