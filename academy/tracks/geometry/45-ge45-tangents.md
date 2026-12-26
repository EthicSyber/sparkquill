---
title: "GE45: Tangents"
group: "Unit 6: Circles"
summary: A line that touches the circle once stands at a right angle to the radius.
---
## What you'll learn

- what a tangent is
- why it's perpendicular to the radius
- why two tangents from one point are equally long

## Once is enough

A line can miss a circle, cut it twice, or touch it at exactly one point. A line that cuts it twice is a **secant**. A line that touches it once is a **tangent**, and the point where it does is the **point of tangency**.

```graph
alt: A circle with the center O. A level line above touches it at T, and the radius O T meets it at a right angle. A second line cuts the circle twice.
title: A tangent and a secant
grid: none
x: -6.4..6.4
y: -4.8..5.2
point O = (0, 0)
circle O 4
point T = (0, 4)
line (-5, 4) (5, 4)
segment O T
angle O T (5, 4)
line (-5, -3) (5, 0)
```

> **A tangent is perpendicular to the radius at the point of tangency.**

*Why?* Let the line touch the circle at $`T`$. All its other points lie outside the circle, so they're farther from $`O`$ than $`T`$ is. So $`OT`$ is the **shortest** way from $`O`$ to the line. And the shortest way is the perpendicular ([GE5](/tracks/geometry/ge05-halves-and-right-angles)).

The converse is true, too: a line through a point of the circle, perpendicular to the radius there, is a tangent.

## A right triangle for free

*A circle has a radius of 5. $`P`$ is 13 away from its center. How long is the tangent from $`P`$ to the circle?* The radius and the tangent make a right angle, so $`OP`$ is the hypotenuse:

```math
\begin{aligned}
x^2 + 5^2 &= 13^2 && \text{subtract } 5^2 \\
x^2 &= 144
\end{aligned}
```

It's 12 long.

*How far can you see from a tower of 100 m by the sea?* Your line of sight touches the earth. With a radius of 6,371,000 m, the hypotenuse is 6,371,100 m, and $`\sqrt{6371100^2 - 6371000^2} \approx 35696`$. That's almost 36 km.

## Two tangents

From a point outside, there are always two tangents.

```graph
alt: A circle with the center O and a point P outside. Two tangents go from P to the circle and touch it at A and B. The radii O A and O B meet them at right angles. The tangents are equally long.
title: Two tangents from P
grid: none
x: -3.6..9.4
y: -3.8..3.8
point O = (0, 0)
circle O 3
point P = (7.5, 0)
point A = (1.2, 0.6*sqrt(21))
point B = (1.2, -0.6*sqrt(21))
segment P A
segment P B
segment O A
segment O B
segment O P
equal P A
equal P B
equal 2 O A
equal 2 O B
angle O A P
angle P B O
```

> **Both tangents from a point to a circle are equally long, and the line to the center bisects the angle between them.**

| Step | Reason |
|---|---|
| 1. $`\angle OAP`$ and $`\angle OBP`$ are right angles | radius and tangent |
| 2. $`OA = OB`$ | radii |
| 3. $`OP = OP`$ | it belongs to both triangles |
| 4. $`\triangle OAP \cong \triangle OBP`$ | HL |
| 5. $`PA = PB`$ and $`\angle APO = \angle BPO`$ | matching parts |

And the angles at $`P`$ and at $`O`$? In the quadrilateral $`OAPB`$, two angles are right angles. The other two are left with $`360 - 90 - 90 = 180`$ degrees.

> [!TIP]
> When you see a tangent, draw the radius to where it touches. When you see two, draw the line to the center as well. The right triangles are what you need.

## Around a circle

A polygon is **circumscribed** about a circle when all its sides are tangents. *The sides of a triangle touch a circle. The tangents from its corners are 3, 5 and 8 long. How long are its sides together?* Each corner has two equal tangents:

```math
2 \cdot 3 + 2 \cdot 5 + 2 \cdot 8 = 32
```

> [!PITFALL]
> The points of tangency usually aren't the midpoints of the sides. Only the two pieces at the same **corner** are equal.

## Practice

$`PA`$ and $`PB`$ are tangents to a circle with the center $`O`$, and they touch it at $`A`$ and $`B`$.

1. The radius is 8, and $`OP`$ is 17. How long is $`PA`$?
2. $`PA`$ is 24, and the radius is 7. How long is $`OP`$?
3. $`PA`$ is $`3x + 4`$ long, and $`PB`$ is $`5x - 8`$. How long is $`PA`$?
4. $`\angle APB`$ is 50°. How large is $`\angle AOB`$?
5. $`\angle APB`$ is 50°. How large is $`\angle PAB`$?
6. $`\angle AOP`$ is 62°. How large is $`\angle APO`$?
7. The radius is 6, and $`\angle APB`$ is 60°. How long is $`OP`$?
8. A triangle with sides of 7, 8 and 9 has a circle inside that touches all sides. How long is the tangent from the corner between 7 and 8?
9. All four sides of a quadrilateral touch a circle. Three of them, in order, are 5, 9 and 10 long. How long is the fourth?

:::solution Answers
1. 15, because $`\sqrt{17^2 - 8^2} = 15`$.
2. 25, because $`\sqrt{24^2 + 7^2} = 25`$.
3. 22. From $`3x + 4 = 5x - 8`$ comes $`x = 6`$, and $`3 \cdot 6 + 4 = 22`$.
4. 130°, because $`180 - 50 = 130`$.
5. 65°. $`\triangle PAB`$ is isosceles, and $`(180 - 50) \div 2 = 65`$.
6. 28°, because $`90 - 62 = 28`$.
7. 12. $`\angle APO`$ is 30°, so the hypotenuse is twice the radius, and $`2 \cdot 6 = 12`$.
8. 3. The three tangents together are half of $`7 + 8 + 9 = 24`$. The two others make up the side of 9, and $`12 - 9 = 3`$.
9. 6. Opposite sides are made of the same four pieces, so $`5 + 10 - 9 = 6`$.
:::

## Self-check

> [!CHECK]
> - Why is the radius perpendicular to the tangent?
> - Which rule shows that two tangents are equally long?
> - What do the angles at $`P`$ and $`O`$ add up to?

## Checkpoint

You know the angle at the center and the one on the circle. What if the corner lies anywhere? [GE46](/tracks/geometry/ge46-where-lines-cross).
