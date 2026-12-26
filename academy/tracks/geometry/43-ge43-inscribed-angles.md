---
title: "GE43: Inscribed angles"
group: "Unit 6: Circles"
summary: Move the corner along the circle, and the angle doesn't change at all.
---
## What you'll learn

- what an inscribed angle is
- why it's half as large as its arc
- why every angle in a half circle is a right angle

## Half of the arc

An angle is **inscribed** when its corner lies on the circle, and its sides are chords. The arc inside the angle is the arc it **cuts off**. Move the corner $`P`$ and watch:

```graph
alt: A circle with the points A and B below. A slider moves the point P along the upper arc. The angle at P stays the same, and it is always half as large as the central angle.
grid: none
x: -5.6..5.6
y: -4.8..4.8
slider w = 100 (0..180 step 5)
point O = (0, 0)
circle O 4
point A = (4*cos(210°), 4*sin(210°))
point B = (4*cos(330°), 4*sin(330°))
point P = (4*cos(w°), 4*sin(w°))
segment P A
segment P B
segment O A
segment O B
show "Angle at P" = angle(A, P, B)
show "Angle at O" = angle(A, O, B)
```

> **An inscribed angle is half as large as the central angle over the same arc**, and so it's half as large as the arc.

## Why

Start with the easiest case: one side of the angle goes through the center.

```graph
alt: A circle with the center O. The chord P B goes through O. The segment O A is a radius, so the triangle O P A is isosceles, and its angles at P and A are equal.
title: One side through the center
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point P = (4*cos(160°), 4*sin(160°))
point B = (4*cos(340°), 4*sin(340°))
point A = (4*cos(268°), 4*sin(268°))
segment P B
segment P A
segment O A
equal O P
equal O A
angle O P A
angle P A O
angle 2 A O B
```

$`OP`$ and $`OA`$ are radii, so $`\triangle OPA`$ is isosceles. Its angles at $`P`$ and $`A`$ are equal. $`\angle AOB`$ is an exterior angle of that triangle, so it's as large as both together: twice the angle at $`P`$.

What if the center lies somewhere else? Draw the diameter from $`P`$. It splits the angle into two of the easy kind, and each is half of its arc. If the center lies inside the angle, add them. If it lies outside, subtract them. Either way, the whole is half of the whole arc.

## Two gifts

**The same arc, the same angle.** All inscribed angles over the same arc are half of it, so they're all equal. Every seat in a round theater, along the same arc, sees the stage at the same angle.

**The half circle.** If $`AB`$ is a diameter, the arc is 180°. Half of that is 90°:

> **Every angle inscribed in a half circle is a right angle.** This is called **Thales' theorem**.

```graph
alt: A half circle over the diameter A B. The point P on it is joined to A and B, and the angle at P is a right angle.
title: Always a right angle
grid: none
x: -5.6..5.6
y: -1..5
slider w = 110 (15..165 step 5)
point O = (0, 0)
point A = (-4, 0)
point B = (4, 0)
circle O 4
point P = (4*cos(w°), 4*sin(w°))
polygon A B P
show "Angle at P" = angle(A, P, B)
```

It also works backwards: when a triangle has a right angle, its hypotenuse is the diameter of the circle through its three corners. So the midpoint of the hypotenuse is equally far from all three.

> [!TIP]
> Lay the corner of a sheet of paper on a circle. Where its edges cross the circle, you have the two ends of a diameter. Do it twice, and you've found the center.

## Use it

*An arc has 84°. How large is an inscribed angle over it?* $`84 \div 2 = 42`$ degrees.

*An inscribed angle is $`2x + 5`$, and the central angle over the same arc is $`5x - 10`$.*

```math
\begin{aligned}
2(2x + 5) &= 5x - 10 && \text{multiply out} \\
4x + 10 &= 5x - 10 && \text{subtract } 4x \\
10 &= x - 10 && \text{add 10} \\
20 &= x
\end{aligned}
```

The inscribed angle is $`2 \cdot 20 + 5 = 45`$ degrees, and the central one is $`5 \cdot 20 - 10 = 90`$.

> [!PITFALL]
> Look at which arc the angle cuts off. If $`P`$ sits on the short arc itself, the angle opens toward the **long** one, and it's half of that. With a short arc of 120°, it isn't 60° but $`240 \div 2 = 120`$.

## Practice

$`O`$ is the center, and $`A`$, $`B`$ and $`P`$ lie on the circle.

1. The arc $`AB`$ is 112°, and $`P`$ is on the major arc. How large is $`\angle APB`$?
2. $`\angle APB`$ is 37°. How large is $`\angle AOB`$?
3. $`AB`$ is a diameter, and $`\angle PAB`$ is 28°. How large is $`\angle PBA`$?
4. $`AB`$ is a diameter of 10, and $`PA`$ is 6 long. How long is $`PB`$?
5. $`\angle AOB`$ is 100°, and $`P`$ lies on the minor arc. How large is $`\angle APB`$?
6. A triangle has its corners on a circle. They cut it into arcs of 100°, 120° and 140°. How large is its smallest angle?
7. $`\angle APB`$ is $`x + 12`$, and $`\angle AOB`$ is $`3x - 6`$. How large is $`\angle APB`$?
8. A right triangle has legs of 9 and 12. How long is the radius of the circle through its corners?
9. $`Q`$ is another point on the same arc as $`P`$, and $`\angle APB`$ is 51°. How large is $`\angle AQB`$?

:::solution Answers
1. 56°, because $`112 \div 2 = 56`$.
2. 74°, because $`2 \cdot 37 = 74`$.
3. 62°. The angle at $`P`$ is a right angle, so $`90 - 28 = 62`$.
4. 8, because the angle at $`P`$ is a right angle, and $`\sqrt{10^2 - 6^2} = 8`$.
5. 130°. It's half of the major arc, and $`(360 - 100) \div 2 = 130`$.
6. 50°, because $`100 \div 2 = 50`$.
7. 42°. From $`2(x + 12) = 3x - 6`$ comes $`x = 30`$, and $`30 + 12 = 42`$.
8. 7.5. The hypotenuse is 15, and it's a diameter: $`15 \div 2 = 7.5`$.
9. 51°. Both are half of the same arc.
:::

## Self-check

> [!CHECK]
> - Which triangle does the proof start with?
> - What happens to an inscribed angle when you move its corner along the arc?
> - What do you know about a triangle whose longest side is a diameter?

## Checkpoint

Put four points on a circle and join them. Their angles know about each other: [GE44](/tracks/geometry/ge44-four-points-on-a-circle).
