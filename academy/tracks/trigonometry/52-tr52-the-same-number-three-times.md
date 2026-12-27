---
title: "TR52: The same number three times"
group: "Unit 5: Triangles without a right angle"
summary: A side over its sine is a length that you can see: the diameter of the circle around the triangle.
---
## What you'll learn

- what the number in the law of sines means
- how to find the circle through three points
- how long a chord is

## Move a corner

Every triangle has a circle through its three corners ([GE49](/tracks/geometry/ge49-the-circles-of-a-triangle)). Keep $`B`$ and $`C`$, and move $`A`$ along the circle:

```graph
alt: A circle with the radius 5. The chord from B to C is fixed, and a slider moves A along the upper arc. The angle at A stays the same, about 53 degrees, and a divided by its sine stays 10.
title: One chord, one angle
size: equal
grid: none
x: -7..7
y: -5.8..5.8
slider k = 110 (0..180 step 5)
point O = (0, 0)
circle O 5
point B = (-4, -3)
point C = (4, -3)
point A = (5*cos(k*pi/180), 5*sin(k*pi/180))
polygon A B C
text (0, -3.6) "a"
show "a" = 8
show "Angle A in degrees" = asin(0.8)*180/pi
show "a / sin A" = 8/0.8
```

The angle at $`A`$ doesn't change, because all inscribed angles over the same chord are equal ([GE43](/tracks/geometry/ge43-inscribed-angles)). So $`\frac{a}{\sin A}`$ doesn't change, either.

Now move $`A`$ to the place where one side goes through the center. This side is a diameter, $`2R`$, so by Thales the triangle has a right angle at $`C`$. In a right triangle, the sine is easy: the side across, $`a`$, over the hypotenuse, $`2R`$.

```math
\sin A = \frac{a}{2R}
```

And that's the number:

```math
\frac{a}{\sin A} = \frac{b}{\sin B} = \frac{c}{\sin C} = 2R
```

> **Each side divided by the sine of its angle is the diameter of the circle around the triangle.**

For an obtuse angle, $`A`$ is on the other arc. There, the angle is 180° minus the first one, with the same sine.

## Use it

*A triangle has a side of 10 across from an angle of 30°. How large is the circle around it?*

```math
\begin{aligned}
2R &= \frac{10}{\sin 30^\circ} \\
2R &= 20 && \text{the sine is } \frac{1}{2} \\
R &= 10
\end{aligned}
```

You don't need the rest of the triangle. The other way around, you get the length of a **chord** from its inscribed angle:

```math
a = 2R\sin A
```

## From three sides

Put $`\sin C = \frac{c}{2R}`$ into the area $`\frac{1}{2}ab\sin C`$. Then the area is $`\frac{abc}{4R}`$. Solve that for the radius, with $`T`$ for the area:

```math
R = \frac{abc}{4T}
```

*For the sides 5, 6 and 7, Heron's formula gives $`T = 6\sqrt{6}`$. So the radius is*

```math
R = \frac{5 \cdot 6 \cdot 7}{4 \cdot 6\sqrt{6}} \approx 3.57
```

> [!NOTE]
> The circle **inside** has a formula of its own from [GE53](/tracks/geometry/ge53-triangles-without-a-height): its radius is the area divided by half of the perimeter. In the [math tools](/math#circumradius%285,%206,%207%29), they're `circumradius(5, 6, 7)` and `inradius(5, 6, 7)`.

## Practice

$`R`$ is the radius of the circle around the triangle.

1. In a triangle, $`a = 7`$ and $`A = 30^\circ`$. What is $`R`$?
2. In a triangle, $`R = 6`$ and $`A = 45^\circ`$. How long is $`a`$? Give the exact value.
3. A circle has the radius 8. How long is a chord with an inscribed angle of 60°? Give the exact value.
4. A triangle has the sides 3, 4 and 5. What is $`R`$?
5. A triangle has the sides 13, 14 and 15. What is $`R`$?
6. An equilateral triangle has the side 6. What is $`R`$? Give the exact value.
7. In a triangle, $`a = 7`$ and $`R = 7`$. How large can $`A`$ be?
8. In a triangle, $`a = 9`$ and $`\sin A = \frac{3}{4}`$, and $`b = 8`$. What is $`\sin B`$?
9. How long can the side of a triangle in a circle with the radius 5 be at most?

:::solution Answers
1. $`7`$, because $`7 \div \frac{1}{2} = 14`$, and that's the diameter.
2. $`6\sqrt{2}`$, from $`12\sin 45^\circ`$.
3. $`8\sqrt{3}`$, from $`16\sin 60^\circ`$.
4. $`2.5`$. It's a right triangle, and the hypotenuse is the diameter.
5. $`\frac{65}{8}`$, from $`\frac{13 \cdot 14 \cdot 15}{4 \cdot 84}`$.
6. $`2\sqrt{3}`$, from $`\frac{6}{2\sin 60^\circ}`$.
7. $`30^\circ`$ or $`150^\circ`$, because the sine is $`\frac{1}{2}`$.
8. $`\frac{2}{3}`$. The diameter is 12.
9. $`10`$, the diameter.
:::

## Self-check

> [!CHECK]
> - Which length is $`\frac{a}{\sin A}`$?
> - Why does the angle at $`A`$ stay the same while $`A`$ moves?
> - How do you get the radius from three sides?

## Checkpoint

In [GE53](/tracks/geometry/ge53-triangles-without-a-height), Heron's formula came without its proof, because that would have taken a page. Now it takes a few lines: [TR53](/tracks/trigonometry/tr53-where-herons-formula-comes-from).
