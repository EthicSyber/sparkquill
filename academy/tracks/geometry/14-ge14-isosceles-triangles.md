---
title: "GE14: Isosceles triangles"
group: "Unit 2: Congruent triangles"
summary: Two equal sides give two equal angles, and it works in both directions.
---
## What you'll learn

- why the base angles of an isosceles triangle are equal
- how to find all angles from one
- why equilateral triangles have 60° everywhere

## Fold it

An isosceles triangle has two sides of the same length, the **legs**. The third side is the **base**, and the two angles at the base are the **base angles**.

Fold such a triangle through the top, so that one leg lies on the other. The base angles land on each other. Drag the top up and down:

```graph
alt: An isosceles triangle with the base A B and a slider for its height. The legs A C and B C have the same stroke. The two base angles are always equal.
grid: none
x: -5..5
y: -1..5.5
slider h = 4 (1..5 step 0.5)
point A = (-3, 0)
point B = (3, 0)
point C = (0, h)
polygon A B C
equal A C
equal B C
angle B A C
angle C B A
show "Angle A" = angle(B, A, C)
show "Angle B" = angle(C, B, A)
show "Angle C" = angle(A, C, B)
```

> **If two sides of a triangle are equal, the angles opposite them are equal.**

## Why

*Given: $`AC = BC`$. Prove: $`\angle A = \angle B`$.* Draw the bisector of $`\angle C`$, and call the point where it hits the base $`D`$. That's the line you folded along.

```graph
alt: An isosceles triangle A B C with the bisector from C to the point D on the base. It cuts the angle at C into two equal angles.
title: The bisector makes two triangles
grid: none
x: -5..5
y: -0.9..5
point A = (-3, 0)
point B = (3, 0)
point C = (0, 4)
point D = (0, 0)
polygon A B C
segment C D
equal A C
equal B C
angle A C D
angle D C B
```

| Step | Reason |
|---|---|
| 1. $`AC = BC`$ | given |
| 2. $`\angle ACD = \angle BCD`$ | $`CD`$ bisects $`\angle C`$ |
| 3. $`CD = CD`$ | it belongs to both triangles |
| 4. $`\triangle ACD \cong \triangle BCD`$ | SAS |
| 5. $`\angle A = \angle B`$ | matching angles |

You get two more things for free. $`AD`$ and $`BD`$ match, so $`D`$ is the **midpoint** of the base. The two angles at $`D`$ match as well, and together they make a straight line, so each is 90°. In an isosceles triangle, the bisector from the top is also the perpendicular bisector of the base.

## Backwards

> **If two angles of a triangle are equal, the sides opposite them are equal.**

That's the converse, so it needs its own proof. Draw the bisector of $`\angle C`$ again. This time you know that $`\angle A = \angle B`$, and the two angles at $`C`$ are equal, and $`CD`$ belongs to both. That's AAS, so $`\triangle ACD \cong \triangle BCD`$, and $`AC = BC`$.

## Find the angles

*The angle at the top of an isosceles triangle is 40°. How large are the base angles?* For both of them together, $`180 - 40 = 140`$ is left, and they're equal:

```math
140 \div 2 = 70
```

*One base angle is 40°. How large is the angle at the top?* Then the other base angle is 40° too:

```math
180 - 40 - 40 = 100
```

> [!PITFALL]
> "An isosceles triangle has an angle of 40°" can mean two things: 40° at the top gives 40°, 70°, 70°, and 40° at the base gives 40°, 40°, 100°. If the question doesn't say where the angle is, there are two answers. With an angle of 90° or more there's only one, because it can't be a base angle.

## All sides equal

In an equilateral triangle, any two sides are equal, so any two angles are equal. All three are the same, and they add up to 180°:

```math
180 \div 3 = 60
```

> **Every angle of an equilateral triangle is 60°.**

And the other way around: a triangle with three angles of 60° is equilateral.

## With a letter

*The angle at the top of an isosceles triangle is 30° larger than a base angle.* Call a base angle $`x`$:

```math
\begin{aligned}
x + x + (x + 30) &= 180 && \text{add like terms} \\
3x + 30 &= 180 && \text{subtract 30} \\
3x &= 150 && \text{divide by 3} \\
x &= 50
\end{aligned}
```

The angles are 50°, 50° and 80°.

## Practice

In 1 to 5, the triangle is isosceles.

1. The angle at the top is 100°. How large is a base angle?
2. A base angle is 72°. How large is the angle at the top?
3. It has a right angle. How large are the other two angles?
4. A base angle is $`x`$, and the angle at the top is $`4x`$. How large is the angle at the top?
5. The legs are $`2x + 3`$ and $`4x - 9`$ long. How long is a leg?
6. An angle of an isosceles triangle is 80°. Which angles can the other two be?
7. A triangle has angles of 65° and 50°. Is it isosceles?
8. In the triangle $`ABC`$, $`\angle A`$ and $`\angle C`$ are equal. Which two sides are equal?
9. The exterior angle at the base of an isosceles triangle is 125°. How large is the angle at the top?

:::solution Answers
1. 40°, because $`180 - 100 = 80`$ and $`80 \div 2 = 40`$.
2. 36°, because $`180 - 72 - 72 = 36`$.
3. 45° each. The right angle is at the top, and $`90 \div 2 = 45`$.
4. 120°. From $`x + x + 4x = 180`$ comes $`x = 30`$, and $`4 \cdot 30 = 120`$.
5. 15. From $`2x + 3 = 4x - 9`$ comes $`x = 6`$, and $`2 \cdot 6 + 3 = 15`$.
6. If it's at the top, both others are 50°. If it's at the base, they're 80° and 20°.
7. Yes. The third angle is $`180 - 65 - 50 = 65`$ degrees, so two angles are equal.
8. $`BC`$ and $`AB`$, the sides opposite those angles.
9. 70°. A base angle is $`180 - 125 = 55`$ degrees, and $`180 - 55 - 55 = 70`$.
:::

## Self-check

> [!CHECK]
> - Which angles of an isosceles triangle are equal?
> - Which rule do you use for the proof, and which one for its converse?
> - Why is every angle of an equilateral triangle 60°?

## Checkpoint

Equal base angles are the missing piece for the last big rule, the one about three sides: [GE15](/tracks/geometry/ge15-three-sides).
