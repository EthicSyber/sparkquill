---
title: "GE44: Four points on a circle"
group: "Unit 6: Circles"
summary: Through three points there's always a circle. A fourth one has to earn its place.
---
## What you'll learn

- what a cyclic quadrilateral is
- why its opposite angles add up to 180°
- how to tell whether four points lie on one circle

## Opposite angles

Three points that don't lie on a line always have a circle through them. With four points that's special. A quadrilateral whose corners all lie on one circle is called **cyclic**.

```graph
alt: A quadrilateral A B C D with its corners on a circle. The angles at A and C are marked with one arc, and the ones at B and D with two.
title: All four corners on the circle
grid: none
x: -5.6..5.6
y: -4.8..4.8
point O = (0, 0)
circle O 4
point A = (4*cos(200°), 4*sin(200°))
point B = (4*cos(310°), 4*sin(310°))
point C = (4*cos(35°), 4*sin(35°))
point D = (4*cos(110°), 4*sin(110°))
polygon A B C D
angle D A B
angle B C D
angle 2 A B C
angle 2 C D A
```

$`\angle A`$ cuts off the arc from $`B`$ over $`C`$ to $`D`$, and it's half of that. $`\angle C`$ cuts off the other arc, from $`D`$ over $`A`$ to $`B`$, and it's half of that one. Together, the two arcs are the whole circle. So the two angles are half of 360°:

> **Opposite angles of a cyclic quadrilateral add up to 180°.**

*$`\angle A`$ is 76° and $`\angle B`$ is 103°. How large are $`\angle C`$ and $`\angle D`$?* $`180 - 76 = 104`$ and $`180 - 103 = 77`$ degrees.

> [!PITFALL]
> In a **parallelogram**, opposite angles are **equal**. In a cyclic quadrilateral, they make **180° together**. Both at once is only possible with four right angles.

## The other way around

> **If two opposite angles of a quadrilateral add up to 180°, its corners lie on one circle.**

*Why?* Draw the circle through $`A`$, $`B`$ and $`D`$. If $`C`$ were inside it, move $`C`$ straight away from $`A`$ to the circle, and the angle there gets smaller. On the circle it's exactly $`180^\circ - \angle A`$. So from inside, it would be larger than that, and from outside smaller. Only **on** the circle does it fit.

So every rectangle is cyclic, and every isosceles trapezoid. A rhombus that isn't a square never is.

```graph
alt: Four points on a circle, A, B, C and D. You can drag the point C. When it lies on the circle, the angles at A and C make 180 degrees together.
grid: none
x: -5.6..5.6
y: -4.8..5.4
point O = (0, 0)
circle O 4
point A = (-4, 0)
point B = (0, -4)
point D = (0, 4)
drag C = (2, 2) step 1
polygon A B C D
show "Angle A" = angle(D, A, B)
show "Angle C" = angle(B, C, D)
show "Together" = angle(D, A, B) + angle(B, C, D)
```

Pull $`C`$ to $`(4, 0)`$ and look at the sum.

## Two equal angles over a side

There's a second test, and it comes from [GE43](/tracks/geometry/ge43-inscribed-angles): if two points on the same side of $`AB`$ see it at the **same** angle, all four points lie on one circle.

*In a quadrilateral $`ABCD`$, $`\angle ACB`$ is 40° and $`\angle ADB`$ is 40°. $`\angle CAB`$ is 65°. How large is $`\angle CDB`$?* $`C`$ and $`D`$ see $`AB`$ at the same angle, so there's a circle through all four. And in this circle, $`\angle CAB`$ and $`\angle CDB`$ cut off the same arc, $`BC`$. So $`\angle CDB`$ is 65°, too.

> [!TIP]
> Two right angles over the same segment are a cyclic quadrilateral in disguise: the segment is a diameter. That happens whenever a drawing has two altitudes.

## Practice

$`ABCD`$ is cyclic in 1 to 5.

1. $`\angle A`$ is 88°. How large is $`\angle C`$?
2. $`\angle B`$ is 3 times as large as $`\angle D`$. How large is $`\angle D`$?
3. $`\angle A`$ is $`2x + 10`$, and $`\angle C`$ is $`3x + 20`$. How large is $`\angle A`$?
4. The arc from $`B`$ over $`C`$ to $`D`$ is 170°. How large is $`\angle C`$?
5. $`AC`$ is a diameter, and $`\angle BAC`$ is 33°. How large is $`\angle BCA`$?
6. The angles of a quadrilateral are 70°, 95°, 110° and 85°, in this order. Is it cyclic?
7. The angles of a quadrilateral are 80°, 100°, 80° and 100°, in this order. Is it cyclic?
8. An isosceles trapezoid has a base angle of 65°. Show that it's cyclic.
9. A cyclic quadrilateral has an exterior angle of 72° at $`A`$. How large is $`\angle C`$?

:::solution Answers
1. 92°, because $`180 - 88 = 92`$.
2. 45°. From $`3x + x = 180`$ comes $`x = 45`$.
3. 70°. From $`2x + 10 + 3x + 20 = 180`$ comes $`x = 30`$, and $`2 \cdot 30 + 10 = 70`$.
4. 95°. $`\angle A`$ is half of the arc, 85°, and $`180 - 85 = 95`$.
5. 57°. The angle at $`B`$ is a right angle, so $`90 - 33 = 57`$.
6. Yes. 70° and 110° are opposite and make 180° together, and so do 95° and 85°.
7. No. Opposite angles make 160° and 200°.
8. Its angles are 65°, 65°, 115° and 115°. Each 65° lies opposite a 115°, and $`65 + 115 = 180`$.
9. 72°. $`\angle A`$ is $`180 - 72 = 108`$ degrees, and $`180 - 108 = 72`$.
:::

## Self-check

> [!CHECK]
> - Why do opposite angles make 180° together?
> - How many points always lie on a circle, and from which number on is it special?
> - What do a rectangle and an isosceles trapezoid have in common?

## Checkpoint

So far, every line has cut the circle twice. What about one that only touches it? [GE45](/tracks/geometry/ge45-tangents).
